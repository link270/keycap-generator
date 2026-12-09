"""Export single-material keys or aligned multicolor keycap parts. Python 3.10+, standard library only."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

from mesh import inspect_stl
from package_3mf import write_3mf

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "scad" / "keycap.scad"
DEFAULTS = {
    "width_u": 1, "depth_u": 1, "row": 3, "key_pitch": 19.05,
    "base_width": 18.2, "base_depth": 18.2, "top_width": 13.8, "top_depth": 14.4,
    "height": 9.4, "top_tilt": 5, "corner_radius": 0.8, "wall": 1.2, "roof": 1.6,
    "dish_shape": "cylindrical", "corner_shape": "round", "dish_depth": 0.7, "stem_diameter": 6.2, "stem_bottom": 0,
    "socket_span": 4.1, "socket_arm": 1.17, "socket_depth": 3.8, "socket_fit": 0.1,
    "stabilizer_spacing": 0, "stabilizer_axis": "x", "stabilizer_fit": 0.1,
    "construction": "single", "assembly_clearance": .15, "glue_gap": .1,
    "carrier_thickness": 1.0, "bridge_width": 0, "bridge_pitch": 2.4,
    "entry_chamfer": 0.15, "legend_mode": "recessed", "legend": "A",
    "legend_font": "Liberation Sans:style=Bold", "legend_size": 5, "legend_width": 0, "legend_depth": 0.6,
    "legend_height": 0.6, "legend_x": 0, "legend_y": 0, "orientation": "front",
}
RESERVED = {"con", "prn", "aux", "nul", *(f"{p}{i}" for p in ("com", "lpt") for i in range(1, 10))}


def read_json(path):
    def reject_constant(value):
        raise ValueError(f"Nonfinite JSON value: {value}")
    return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=reject_constant)


def fields(value, allowed, label):
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be an object")
    unknown = value.keys() - allowed
    if unknown:
        raise ValueError(f"{label}: unknown fields {', '.join(sorted(unknown))}")
    return value


def settings(value, label):
    return fields(value, DEFAULTS.keys(), label)


def validate(p):
    for name, default in DEFAULTS.items():
        value = p[name]
        if isinstance(default, str):
            if not isinstance(value, str) or any(ord(c) < 32 for c in value):
                raise ValueError(f"{name} must be text without control characters")
        elif isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number")
    def require(condition, message):
        if not condition:
            raise ValueError(message)
    require(p["row"] in range(6), "Row must be 0 through 5")
    require(1 <= p["width_u"] <= 6.25 and p["width_u"]*4 == int(p["width_u"]*4), "Width must be quarter units from 1 to 6.25")
    require(p["depth_u"] == 1 or (p["depth_u"] == 2 and p["width_u"] == 1), "Only 1u-deep or 1x2u keys are supported")
    tw = p["top_width"]+(p["width_u"]-1)*p["key_pitch"]
    td = p["top_depth"]+(p["depth_u"]-1)*p["key_pitch"]
    require(p["stabilizer_axis"] in ("x", "y") and p["stabilizer_spacing"] >= 0, "Invalid stabilizer placement")
    if p["stabilizer_spacing"]:
        require(2*p["stem_diameter"] < p["stabilizer_spacing"] < (tw if p["stabilizer_axis"] == "x" else td)-p["stem_diameter"]-2*p["wall"], "Stabilizers intersect mounts or walls")
        stab_span, stab_arm = p["socket_span"]+p["stabilizer_fit"], p["socket_arm"]+p["stabilizer_fit"]
        require(stab_span > stab_arm > 0 and p["stem_diameter"]/2-math.hypot(stab_span/2+p["entry_chamfer"], stab_arm/2+p["entry_chamfer"]) >= .6, "Invalid stabilizer fit/wall")
    require(p["orientation"] in ("front", "upright"), "Unsupported orientation")
    require(p["construction"] in ("single", "split"), "Unsupported construction")
    require(p["legend_mode"] in ("blank", "recessed", "raised", "multicolor", "insert", "window"), "Unsupported legend mode")
    split_legend = p["legend_mode"] in ("insert", "window")
    require(not split_legend or p["construction"] == "split", "Insert/window require split construction")
    require(p["construction"] != "split" or p["legend_mode"] != "multicolor", "Use insert for separately printed colors")
    require(.05 <= p["assembly_clearance"] <= .4 and 0 <= p["glue_gap"] <= .3 and .8 <= p["carrier_thickness"] <= 2, "Invalid assembly clearance/plate")
    require(p["bridge_width"] == 0 or (.8 <= p["bridge_width"] and p["bridge_width"]+1.2 <= p["bridge_pitch"] <= 10), "Invalid stencil grid")
    require(15 <= p["key_pitch"] <= 25, "key_pitch must be between 15 and 25 mm")
    for axis in ("width", "depth"):
        require(8 <= p[f"top_{axis}"] < p[f"base_{axis}"] < p["key_pitch"], f"Invalid tapered {axis}")
    require(6 <= p["height"] <= 15 and abs(p["top_tilt"]) <= 12, "Invalid height or tilt")
    top_min = min(p["top_width"], p["top_depth"])
    require(p["corner_shape"] in ("round", "chamfered"), "Unsupported corner shape")
    require(p["dish_shape"] in ("cylindrical", "spherical"), "Unsupported dish shape; use dish_depth=0 for flat")
    require(p["dish_shape"] != "spherical" or p["dish_depth"] <= top_min/4, "Spherical dish is too deep")
    require(.2 <= p["legend_height"] <= 1.2, "Raised legend height must be 0.2 to 1.2 mm")
    require(0 < p["corner_radius"] < top_min / 2, "Invalid corner radius")
    require(0.8 <= p["wall"] < top_min / 4 and p["roof"] >= 0.8, "Invalid wall/roof thickness")
    require(0 <= p["dish_depth"] < p["top_width"] / 2, "Invalid dish depth")
    slope = math.tan(math.radians(p["top_tilt"]))
    require(p["height"] - abs(slope)*td/2 > p["roof"]+p["dish_depth"]+1,
            "Insufficient rim height for the requested roof/dish")
    span, arm = p["socket_span"] + p["socket_fit"], p["socket_arm"] + p["socket_fit"]
    require(p["socket_span"] > 0 and p["socket_arm"] > 0 and span > arm > 0, "Invalid socket cross")
    require(p["stem_bottom"] >= 0 and p["socket_depth"] > 0, "Invalid mount depth")
    require(0 <= p["entry_chamfer"] <= 0.3, "entry_chamfer must be between 0 and 0.3 mm")
    require(p["socket_depth"] > p["entry_chamfer"]+.01, "Socket must be deeper than the entry chamfer")
    require(p["stem_diameter"]/2-math.hypot(span/2+p["entry_chamfer"], arm/2+p["entry_chamfer"]) >= 0.6,
            "Socket leaves less than 0.6 mm of mount wall")
    require(p["stem_diameter"]+2*p["wall"] < top_min, "Mount intersects cavity walls")
    top_minimum = p["height"]-p["dish_depth"]-abs(slope)*(p["stem_diameter"]/2+(p["stabilizer_spacing"]/2 if p["stabilizer_axis"] == "y" else 0))
    require(p["stem_bottom"]+p["socket_depth"]+0.8 < top_minimum-(p["legend_depth"] if p["legend_mode"] in ("recessed", "multicolor") else 0),
            "Socket is too deep to retain a closed top below the legend")
    require(p["stem_bottom"] < top_minimum-p["roof"], "Mount cannot connect to roof")
    require(0 < p["legend_size"] <= 6 and len(p["legend_font"]) in range(1, 161), "Invalid legend size/font")
    require(p["legend_width"] >= 0, "Invalid legend width")
    lx = p["legend_width"]/2 if p["legend_width"] else p["legend_size"]
    ly = p["legend_size"]/2 if p["legend_width"] else p["legend_size"]
    require(abs(p["legend_x"])+lx < tw/2-p["corner_radius"]-.5 and
            abs(p["legend_y"])+ly < td/2-p["corner_radius"]-.5, "Legend outside safe area")
    if p["construction"] == "split":
        require(p["corner_radius"] <= p["wall"], "Split keyed pocket requires corner_radius <= wall")
        split_z = p["height"]-p["dish_depth"]-abs(slope)*td/2-p["roof"]
        require(split_z-p["glue_gap"]-p["carrier_thickness"] > p["stem_bottom"]+p["socket_depth"]+.8, "Carrier too low for blind sockets")
        require((tw if p["stabilizer_axis"] == "x" else td)/2-p["wall"]-p["assembly_clearance"] > p["stabilizer_spacing"]/2+p["stem_diameter"]/2+.8, "Carrier too small for mounts")
        if split_legend:
            require(abs(p["legend_x"])+lx < tw/2-p["wall"]-p["assembly_clearance"]-1 and
                    abs(p["legend_y"])+ly < td/2-p["wall"]-p["assembly_clearance"]-1, "Legend must stay inside carrier bonding rim")
            require(p["legend_x"]+lx+p["legend_y"]+ly < (tw+td)/2-2*p["wall"]-2-math.sqrt(2)*(p["assembly_clearance"]+.8), "Legend overlaps keyed corner bonding rim")
    if p["legend_mode"] != "blank":
        require(1 <= len(p["legend"]) <= 12 and p["legend"].strip() and all(32 <= ord(c) <= 126 for c in p["legend"]), "Use 1-12 printable ASCII characters")
        require(len(p["legend"]) == 1 or p["legend_width"] > 0, "Text legends require an explicit legend_width")
        require(split_legend or p["legend_mode"] == "raised" or (p["legend_depth"] > 0 and p["roof"]-p["legend_depth"] >= 0.8),
                "Legend must leave at least 0.8 mm of roof backing")
    return p


def resolve_profile(value):
    """Bare preset names use configs/profiles; explicit JSON paths use the caller's cwd."""
    candidate = ROOT / "configs/profiles" / f"{value}.json"
    if re.fullmatch(r"[a-z0-9][a-z0-9_-]*", value) and candidate.is_file():
        return candidate.resolve()
    return Path(value).resolve()


def load_keys(path, profile_override=None):
    config = fields(read_json(path), {"schema_version", "profile", "settings", "keys", "expected_count"}, "config")
    if type(config.get("schema_version")) is not int or config["schema_version"] != 1:
        raise ValueError("schema_version must be 1")
    if not isinstance(config.get("profile"), str) or not config["profile"]:
        raise ValueError("profile must name a JSON file relative to the config")
    profile_path = Path(profile_override).resolve() if profile_override is not None else (path.parent / config["profile"]).resolve()
    return resolve_keys(config, read_json(profile_path)), profile_path


def resolve_keys(config, profile):
    """Resolve an in-memory configuration using the same validation as CLI exports."""
    config = fields(config, {"schema_version", "profile", "settings", "keys", "expected_count"}, "config")
    if type(config.get("schema_version")) is not int or config["schema_version"] != 1:
        raise ValueError("schema_version must be 1")
    if not isinstance(config.get("profile"), str) or not config["profile"]:
        raise ValueError("profile must name a JSON file relative to the config")
    profile = fields(profile, {"name", "description", "settings", "rows"}, "profile")
    rows = fields(profile.get("rows"), {str(i) for i in range(6)}, "profile.rows")
    base = DEFAULTS | settings(profile.get("settings", {}), "profile.settings")
    batch = settings(config.get("settings", {}), "config.settings")
    entries = config.get("keys")
    if not isinstance(entries, list) or not entries:
        raise ValueError("keys must be a nonempty list")
    if "expected_count" in config and (type(config["expected_count"]) is not int or config["expected_count"] != len(entries)):
        raise ValueError("Key count does not match expected_count")
    result = {}
    for entry in entries:
        fields(entry, {"id", "settings"}, "key")
        key = entry.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", key) or key in RESERVED:
            raise ValueError(f"Invalid key id: {key!r}; use safe lowercase filenames")
        if key in result:
            raise ValueError(f"Duplicate key id: {key}")
        try:
            overrides = settings(entry.get("settings", {}), f"{key}.settings")
            row = overrides.get("row", batch.get("row", base["row"]))
            if type(row) is not int or str(row) not in rows:
                raise ValueError(f"Profile has no row {row}")
            row_settings = settings(rows[str(row)], f"profile.rows.{row}")
            if "row" in row_settings:
                raise ValueError("Profile row settings cannot change the row identifier")
            result[key] = validate(base | row_settings | batch | overrides | {"row": row})
        except ValueError as exc:
            raise ValueError(f"{key}: {exc}") from exc
    return result


def find_openscad(explicit=None):
    if explicit:
        candidate = shutil.which(explicit) or (str(Path(explicit).resolve()) if Path(explicit).is_file() else None)
        if candidate:
            return candidate
        raise ValueError(f"OpenSCAD executable not found: {explicit}")
    for name in ("openscad.com", "openscad"):
        candidate = shutil.which(name)
        if candidate:
            return candidate
    if os.name == "nt":
        candidate = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "OpenSCAD/openscad.com"
        if candidate.is_file():
            return str(candidate)
    raise ValueError("OpenSCAD not found; supply --openscad PATH")


def render_stl(command, destination, timeout):
    result = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=timeout)
    log = result.stdout + result.stderr
    # OpenSCAD 2021 can return success after an assertion error; inspect diagnostics too.
    if result.returncode or re.search(r"\b(?:ERROR|WARNING):", log):
        raise ValueError(f"OpenSCAD failed for {destination.name}:\n{log.strip()}")
    if not destination.is_file():
        raise ValueError(f"OpenSCAD produced no STL for {destination.name}:\n{log.strip()}")
    return log


def render(executable, params, destination, timeout=180):
    command = [executable, "--hardwarnings", "--export-format", "binstl", "-o", str(destination)]
    for name, value in params.items():
        command += ["-D", f"{name}={json.dumps(value, ensure_ascii=True, allow_nan=False)}"]
    command.append(str(MODEL))
    log = render_stl(command, destination, timeout)
    is_legend = params.get("part") == "legend" and params["legend_mode"] == "multicolor"
    reference_carrier = params["construction"] == "split" and params.get("part") == "carrier" and params["orientation"] == "upright"
    try:
        mesh = inspect_stl(destination, require_connected=not is_legend, require_on_bed=not (is_legend or reference_carrier))
    except ValueError as exc:
        if params["construction"] == "split":
            raise ValueError(f"{exc}. Split parts must be connected; enable/adjust stencil bridges to retain letter islands.") from exc
        if params["legend_mode"] == "multicolor" or "Top level object is a 3D object (manifold):" not in log:
            raise
        # Retry only one-piece caps so paired volumes always use the same backend.
        destination.unlink()
        retry_log = render_stl([executable, "--backend=CGAL", *command[1:]], destination, timeout)
        mesh = inspect_stl(destination)
        log += f"\nRetrying with CGAL after mesh validation failed: {exc}\n{retry_log}"
    if params["construction"] == "split" and params.get("part") == "carrier" and params["legend_mode"] == "insert":
        td = params["top_depth"]+(params["depth_u"]-1)*params["key_pitch"]
        split_z = params["height"]-params["dish_depth"]-abs(math.tan(math.radians(params["top_tilt"])))*td/2-params["roof"]
        highest = mesh["bounds_mm"][1][2] if params["orientation"] == "upright" else -mesh["bounds_mm"][0][1]
        if highest <= split_z+.01:
            raise ValueError("Insert vanished after stencil/clearance cuts; enlarge the legend or reduce clearance/bridges")
    if params["construction"] == "split" and params.get("part") == "shell" and params["legend_mode"] == "window":
        # Mesh validity alone cannot distinguish a window from an untouched shell.
        with tempfile.TemporaryDirectory(prefix=".window-check-", dir=destination.parent) as folder:
            blank, _ = render(executable, params | {"legend_mode": "blank"}, Path(folder) / "blank.stl", timeout)
        if blank["volume_mm3"] - mesh["volume_mm3"] <= .0001:
            raise ValueError("Window vanished after stencil cuts; enlarge the legend or reduce bridges")
    return mesh, log


def export_parts(key, params):
    if params["construction"] == "split":
        return {"shell": f"{key}.shell.stl", "carrier": f"{key}.carrier.stl"}
    if params["legend_mode"] == "multicolor":
        return {"body": f"{key}.body.stl", "legend": f"{key}.legend.stl"}
    return {"assembled": f"{key}.stl"}


def export_packages(key, params):
    if params["construction"] == "split":
        return {role: f"{key}.{role}.3mf" for role in ("shell", "carrier")}
    return {"assembled": f"{key}.3mf"}


def assembly_preview(params, parts):
    """Invert independent print transforms to restore the upright assembly."""
    p = params
    bd = p["base_depth"]+(p["depth_u"]-1)*p["key_pitch"]
    td = p["top_depth"]+(p["depth_u"]-1)*p["key_pitch"]
    angle = 90+math.degrees(math.atan((bd-td)/2/(p["height"]-math.tan(math.radians(p["top_tilt"]))*td/2)))
    lines = ['// Assembly reference only. Print the shell/carrier STLs separately.']
    for role, filename in parts.items():
        color = "SlateGray" if role == "shell" else "Ivory"
        transform = ""
        if p["orientation"] == "front":
            if role == "shell":
                rotation, offset = angle, bd/2*math.sin(math.radians(angle))
            elif p["legend_mode"] == "insert":
                rotation, offset = 90, (td-2*p["wall"])/2-p["assembly_clearance"]
            else:
                rotation = 180
                offset = p["height"]-p["dish_depth"]-abs(math.tan(math.radians(p["top_tilt"])))*td/2-p["roof"]
            transform = f"rotate([{-rotation},0,0]) translate([0,0,{-offset}]) "
        lines.append(f'color("{color}") {transform}import("{filename}");')
    return "\n".join(lines)+"\n"


def manifest_files(key, entry):
    """Accept only exporter-owned filenames; never use unchecked manifest paths."""
    if not isinstance(key, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", key) or key in RESERVED or not isinstance(entry, dict):
        raise ValueError("Invalid existing manifest key; choose a new output folder")
    if "parts" in entry:
        parts = entry["parts"]
        if not isinstance(parts, dict) or set(parts) not in ({"body", "legend"}, {"shell", "carrier"}):
            raise ValueError(f"Invalid existing manifest parts for {key}")
        stls = []
        for role, part in parts.items():
            name = f"{key}.{role}.stl"
            if not isinstance(part, dict) or part.get("file") != name:
                raise ValueError(f"Invalid existing manifest filename for {key}")
            stls.append(name)
    else:
        stls = [f"{key}.stl"]
        if entry.get("file") != stls[0]:
            raise ValueError(f"Invalid existing manifest filename for {key}")
    names = set(stls) | {str(Path(name).with_suffix(".log")) for name in stls}
    if "assembly_preview" in entry:
        if entry["assembly_preview"] != f"{key}.assembly.scad":
            raise ValueError(f"Invalid existing manifest preview for {key}")
        names.add(entry["assembly_preview"])
    if "packages" in entry:
        packages = entry["packages"]
        allowed = ({"shell": f"{key}.shell.3mf", "carrier": f"{key}.carrier.3mf"}
                   if "parts" in entry and set(entry["parts"]) == {"shell", "carrier"}
                   else {"assembled": f"{key}.3mf"})
        if packages != allowed:
            raise ValueError(f"Invalid existing manifest packages for {key}")
        names.update(packages.values())
    return names


def previous_export(output):
    path = output / "manifest.json"
    if not path.exists():
        return {}, {}
    previous = read_json(path)
    if not isinstance(previous, dict) or not isinstance(previous.get("keys"), dict):
        raise ValueError("Invalid existing manifest; choose a new output folder")
    files = {key: manifest_files(key, entry) for key, entry in previous["keys"].items()}
    # Older manifests recorded provenance only at the batch level.
    provenance = {field: previous[field] for field in ("generated_utc", "openscad", "sources") if field in previous}
    for entry in previous["keys"].values():
        entry.setdefault("provenance", provenance)
    return previous["keys"], files


def publish(stage, output, names, obsolete):
    """Roll back handled filesystem failures; retain backups if rollback also fails."""
    backup = Path(tempfile.mkdtemp(prefix=".export-backup-", dir=output))
    moved, installed = [], []
    try:
        # Secure all previous files before installing any new ones. A locked
        # destination fails here, while its old contents are still untouched.
        for name in dict.fromkeys([*names, *sorted(obsolete)]):
            target = output / name
            if target.exists():
                if not target.is_file() or target.is_symlink():
                    raise ValueError(f"Refusing to replace non-regular export: {target}")
                target.replace(backup / name)
                moved.append(name)
        for name in names:
            (stage / name).replace(output / name)
            installed.append(name)
    except (OSError, ValueError) as exc:
        failures = []
        for name in reversed(installed):
            try:
                (output / name).unlink()
            except OSError as error:
                failures.append(str(error))
        for name in reversed(moved):
            try:
                (backup / name).replace(output / name)
            except OSError as error:
                failures.append(str(error))
        if failures:
            raise ValueError(f"Export failed ({exc}); rollback incomplete. Recover previous files from {backup}. "
                             + "; ".join(failures)) from exc
        shutil.rmtree(backup)
        raise
    shutil.rmtree(backup)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/calibration.json")
    parser.add_argument("--profile", help="Override profile with a built-in name or JSON path relative to the current directory")
    parser.add_argument("--output", type=Path, help="Default: project/output/<config stem>")
    parser.add_argument("--keys", nargs="+", help="Export only these key IDs")
    parser.add_argument("--orientation", choices=("front", "upright"))
    parser.add_argument("--legend-mode", choices=("blank", "recessed", "raised", "multicolor"), help="Override nonblank legends; multicolor uses at least 1.2 mm color / 2 mm roof")
    parser.add_argument("--openscad", help="OpenSCAD executable; prefer openscad.com on Windows")
    parser.add_argument("--dry-run", action="store_true", help="Validate and list keys without OpenSCAD")
    parser.add_argument("--force", action="store_true", help="Update selected keys, retiring their tracked obsolete files after all renders succeed")
    args = parser.parse_args(argv)
    try:
        config = args.config.resolve()
        keys, profile = load_keys(config, resolve_profile(args.profile) if args.profile else None)
        if args.keys:
            missing = set(args.keys) - keys.keys()
            if missing:
                raise ValueError(f"Unknown key IDs: {', '.join(sorted(missing))}")
            keys = {key: keys[key] for key in dict.fromkeys(args.keys)}
        if args.orientation:
            for p in keys.values():
                p["orientation"] = args.orientation
        if args.legend_mode:
            for p in keys.values():
                if p["legend_mode"] != "blank" or args.legend_mode == "blank":
                    p["legend_mode"] = args.legend_mode
                    if args.legend_mode == "multicolor":
                        p["legend_depth"] = max(1.2, p["legend_depth"])
                        p["roof"] = max(p["roof"], p["legend_depth"]+.8)
                    validate(p)
        if args.dry_run:
            for key, p in keys.items():
                print(f"{key}: {p['legend_mode']}, fit +{p['socket_fit']:g} mm, {p['orientation']}")
            return 0
        executable = find_openscad(args.openscad)
        version_result = subprocess.run([executable, "--version"], capture_output=True, text=True, timeout=15)
        if version_result.returncode:
            raise ValueError("OpenSCAD --version failed")
        version = (version_result.stdout + version_result.stderr).strip()
        output = (args.output or ROOT / "output" / config.stem).resolve()
        jobs = {key: export_parts(key, p) for key, p in keys.items()}
        stls = [name for parts in jobs.values() for name in parts.values()]
        packages = {key: export_packages(key, p) for key, p in keys.items()}
        package_names = [name for group in packages.values() for name in group.values()]
        previews = {key: f"{key}.assembly.scad" for key, p in keys.items() if p["construction"] == "split"}
        names = list(previews.values()) + stls + package_names + [str(Path(name).with_suffix(".log")) for name in stls] + ["manifest.json"]
        conflicts = [name for name in names if (output / name).exists()]
        if conflicts and not args.force:
            raise ValueError(f"Output exists ({', '.join(conflicts)}); choose another folder or --force")
        retained, tracked = previous_export(output)
        obsolete = set().union(*(tracked.get(key, set()) for key in keys)) - set(names)
        for key in keys:
            retained.pop(key, None)
        output.mkdir(parents=True, exist_ok=True)
        manifest = {"generated_utc": datetime.now(timezone.utc).isoformat(), "openscad": version,
                    "units": "millimeter", "physical_validation": "pending", "slicer_validation": "not performed by exporter",
                    "sources": {str(p.relative_to(ROOT)) if p.is_relative_to(ROOT) else str(p):
                                hashlib.sha256(p.read_bytes()).hexdigest() for p in (config, profile, MODEL, Path(__file__).resolve(), ROOT / "scripts/package_3mf.py")}, "keys": retained,
                    "metadata_scope": "Top-level provenance describes the latest update; each key retains its own provenance."}
        provenance = {field: manifest[field] for field in ("generated_utc", "openscad", "sources")}
        with tempfile.TemporaryDirectory(prefix=".export-", dir=output) as staging:
            stage = Path(staging)
            for key, p in keys.items():
                parts = {}
                for role, filename in jobs[key].items():
                    print(f"Rendering {key} / {role}...", flush=True)
                    mesh, log = render(executable, p | {"part": role}, stage / filename)
                    (stage / Path(filename).with_suffix(".log")).write_text(log, encoding="utf-8")
                    parts[role] = {"file": filename, "mesh": mesh}
                if p["construction"] == "split":
                    (stage / previews[key]).write_text(assembly_preview(p, jobs[key]), encoding="utf-8")
                    manifest["keys"][key] = {"settings": p, "parts": parts, "assembly_preview": previews[key],
                        "import": "Print separately in their supplied orientations; do not import as a multicolor object. Dry fit the keyed carrier from below, then glue. Preview restores assembly coordinates."}
                elif p["legend_mode"] == "multicolor":
                    manifest["keys"][key] = {"settings": p, "parts": parts,
                        "import": "Open the 3MF as one object with body and legend parts, in millimeters. Verify filament 1/2 assignments. STL fallback: import the pair together as parts; decline inches conversion."}
                else:
                    manifest["keys"][key] = {"settings": p, **parts["assembled"]}
                for role, filename in packages[key].items():
                    sources = ({role: stage / jobs[key][role]} if p["construction"] == "split"
                               else {part: stage / stl for part, stl in jobs[key].items()})
                    write_3mf(stage / filename, sources, key if role == "assembled" else f"{key}.{role}")
                manifest["keys"][key].update(packages=packages[key], units="millimeter", provenance=provenance)
            (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            publish(stage, output, names, obsolete)
        print(f"Exported {len(keys)} keys ({len(stls)} STL files, {len(package_names)} 3MF files; millimeters) to {output}\nMesh checks passed; physical fit and support-free printing remain unverified.")
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
