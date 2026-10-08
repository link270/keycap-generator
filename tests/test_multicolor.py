"""Multicolor export and actual rendered/sliced assembly regressions."""
import contextlib
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from test_geometry import export, triangles, surfaces


class MulticolorExportTests(unittest.TestCase):
    def test_modes_and_backing(self):
        p = export.DEFAULTS | {"legend_mode": "multicolor"}
        export.validate(p)
        self.assertEqual(export.export_parts("a", p), {"body": "a.body.stl", "legend": "a.legend.stl"})
        self.assertEqual(export.export_parts("a", export.DEFAULTS), {"assembled": "a.stl"})
        with self.assertRaises(ValueError):
            export.validate(p | {"legend_depth": 1})
        keys, _ = export.load_keys(export.ROOT / "configs/multicolor.json")
        self.assertEqual(len(keys), 5)
        self.assertTrue(all(p["legend_mode"] == "multicolor" for p in keys.values()))

    def test_second_part_failure_preserves_existing_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for role in ("body", "legend"):
                (folder / f"color-a.{role}.stl").write_bytes(role.encode())
            def render(executable, params, destination):
                if params["part"] == "legend":
                    raise ValueError("legend failed")
                destination.write_bytes(b"new body")
                return {}, ""
            with patch.object(export, "find_openscad", return_value="openscad"), \
                 patch.object(export.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "test", "")), \
                 patch.object(export, "render", side_effect=render), \
                 patch.object(export, "write_3mf", side_effect=lambda dest, parts, name: dest.write_text(name)), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = export.main(["--config", str(export.ROOT / "configs/multicolor.json"),
                                    "--keys", "color-a", "--output", str(folder), "--force"])
            self.assertEqual(code, 1)
            for role in ("body", "legend"):
                self.assertEqual((folder / f"color-a.{role}.stl").read_bytes(), role.encode())
            self.assertFalse(any(folder.glob(".export-*")))


    def test_mixed_batch_manifest_preserves_single_and_paired_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            config = folder / "mixed.json"
            config.write_text(json.dumps({"schema_version": 1,
                "profile": str(export.ROOT / "configs/profiles/cherry-like.json"),
                "keys": [{"id": "plain", "settings": {"legend_mode": "blank"}},
                         {"id": "color", "settings": {"legend_mode": "multicolor"}}]}))
            def render(executable, params, destination):
                destination.write_bytes(params["part"].encode())
                return {"closed": True}, ""
            with patch.object(export, "find_openscad", return_value="openscad"), \
                 patch.object(export.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "test", "")), \
                 patch.object(export, "render", side_effect=render), \
                 patch.object(export, "write_3mf", side_effect=lambda dest, parts, name: dest.write_text(name)), contextlib.redirect_stdout(io.StringIO()):
                code = export.main(["--config", str(config), "--output", str(folder / "output")])
            self.assertEqual(code, 0)
            keys = json.loads((folder / "output/manifest.json").read_text())["keys"]
            self.assertEqual(keys["plain"]["file"], "plain.stl")
            self.assertEqual(set(keys["color"]["parts"]), {"body", "legend"})
            for role, part in keys["color"]["parts"].items():
                self.assertEqual((folder / "output" / part["file"]).read_text(), role)


def upright(mesh, p):
    theta = math.radians(90) + math.atan((p["base_depth"]-p["top_depth"])/2 /
                (p["height"]-math.tan(math.radians(p["top_tilt"]))*p["top_depth"]/2))
    c, s = math.cos(theta), math.sin(theta)
    offset = p["base_depth"]/2*s
    return [[(x, c*y+s*(z-offset), -s*y+c*(z-offset)) for x, y, z in tri] for tri in mesh]


@unittest.skipUnless(os.environ.get("KEYCAP_RENDER_TESTS") == "1", "Set KEYCAP_RENDER_TESTS=1")
class MulticolorRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="keycap-color-tests-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.folder = Path(cls.temp.name)
        cls.keys, _ = export.load_keys(export.ROOT / "configs/multicolor.json")
        cls.metrics, cls.models = {}, {}
        executable = export.find_openscad()
        for name, p in cls.keys.items():
            for part in ("body", "legend"):
                path = cls.folder / f"{name}.{part}.stl"
                cls.metrics[name, part], _ = export.render(executable, p | {"part": part}, path)
                cls.models[name, part] = upright(triangles(path), p)
        p = next(iter(cls.keys.values())) | {"legend_mode": "blank", "orientation": "upright"}
        path = cls.folder / "blank.stl"
        cls.blank_metrics, _ = export.render(executable, p, path)
        cls.blank = triangles(path)

    def test_complementary_flush_volumes_and_backed_islands(self):
        for name, p in self.keys.items():
            with self.subTest(key=name):
                body, legend = self.metrics[name, "body"], self.metrics[name, "legend"]
                self.assertEqual(body["components"], 1)
                self.assertEqual(legend["components"], 2 if name == "color-fine" else 1)
                self.assertGreater(legend["bounds_mm"][0][2], 0)
                self.assertAlmostEqual(body["volume_mm3"]+legend["volume_mm3"], self.blank_metrics["volume_mm3"], delta=.003)
                hits = 0
                for i in range(-12, 13):
                    for j in range(-12, 13):
                        x, y = i*.23+.013, j*.23+.017
                        colored = surfaces(self.models[name, "legend"], x, y)
                        if not colored:
                            continue
                        self.assertEqual(len(colored), 2)
                        shell = surfaces(self.models[name, "body"], x, y)
                        original = surfaces(self.blank, x, y)
                        self.assertAlmostEqual(colored[-1], original[-1], delta=.002)
                        self.assertAlmostEqual(colored[0], shell[-1], delta=.002)
                        self.assertAlmostEqual(colored[-1]-colored[0], p["legend_depth"], delta=.002)
                        self.assertGreaterEqual(shell[-1]-shell[-2], .798)
                        hits += 1
                self.assertGreater(hits, 5)

    @unittest.skipUnless(os.environ.get("KEYCAP_SLICER_TESTS") == "1", "Set KEYCAP_SLICER_TESTS=1")
    def test_slicer_preserves_parts_alignment_and_material_assignment(self):
        executable = os.environ.get("PRUSASLICER", r"C:\Program Files\Prusa3D\PrusaSlicer\prusa-slicer-console.exe")
        ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
        for name in self.keys:
            with self.subTest(key=name):
                package = self.folder / f"{name}.input.3mf"
                export.write_3mf(package, {role: self.folder / f"{name}.{role}.stl" for role in ("body", "legend")}, name)
                for action, suffix in (("--export-3mf", "3mf"), ("--export-gcode", "gcode")):
                    result = subprocess.run([executable, "--load", str(export.ROOT / "configs/slicer-check.ini"),
                        "--nozzle-diameter", "0.4,0.4", "--single-extruder-multi-material", action,
                        "--output", str(self.folder / f"{name}.{suffix}"), str(package)],
                        capture_output=True, text=True, timeout=180)
                    self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
                    self.assertNotRegex(result.stdout+result.stderr, r"(?i)warning|error|collapsing|loose extrusion")
                with zipfile.ZipFile(self.folder / f"{name}.3mf") as archive:
                    config = ET.fromstring(archive.read("Metadata/Slic3r_PE_model.config"))
                    model = ET.fromstring(archive.read("3D/3dmodel.model"))
                self.assertEqual(model.get("unit"), "millimeter")
                self.assertEqual(len(config.findall("object")), 1)
                volumes = config.findall(".//volume")
                self.assertEqual(len(volumes), 2)
                vertices = [tuple(float(v.get(a)) for a in "xyz") for v in model.findall(".//m:vertex", ns)]
                faces = [tuple(int(t.get(a)) for a in ("v1", "v2", "v3")) for t in model.findall(".//m:triangle", ns)]
                for index, (role, volume) in enumerate(zip(("body", "legend"), volumes), 1):
                    metadata = {m.get("key"): m.get("value") for m in volume.findall("metadata")}
                    self.assertEqual(metadata["name"], role)
                    self.assertEqual(metadata["extruder"], str(index))
                    self.assertEqual(metadata["volume_type"], "ModelPart")
                    self.assertTrue(all(int(v) == 0 for v in volume.find("mesh").attrib.values()))
                    points = [vertices[i] for face in faces[int(volume.get("firstid")):int(volume.get("lastid"))+1] for i in face]
                    actual = [[f(p[a] for p in points) for a in range(3)] for f in (min, max)]
                    for bound, expected in zip(actual, self.metrics[name, role]["bounds_mm"]):
                        for a, b in zip(bound, expected):
                            self.assertAlmostEqual(a, b, delta=.002)
                gcode = (self.folder / f"{name}.gcode").read_text()
                filament = re.search(r"^; filament used \[mm\] = ([\d.]+), ([\d.]+)", gcode, re.M)
                self.assertIsNotNone(filament)
                # Catch material loss seen with the initial 0.6 mm layer in front-down printing (no purge tower).
                deposited_volume = float(filament[2])*math.pi*(1.75/2)**2
                self.assertGreater(deposited_volume, self.metrics[name, "legend"]["volume_mm3"]*.5)


if __name__ == "__main__":
    unittest.main()
