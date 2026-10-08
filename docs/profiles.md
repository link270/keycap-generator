# Profiles and customization

Phase 5 uses the same JSON resolver and OpenSCAD model for presets, custom profiles, and per-key choices. All presets remain uncalibrated design starting points.

## Select a profile

```powershell
python scripts/export.py --config configs/ansi104.json --profile osa-like --output output/ansi104-osa
python scripts/export.py --config configs/calibration.json --profile uniform-spherical --keys blank --output output/uniform
python scripts/export.py --config configs/customization.json
python scripts/export.py --config configs/ansi104.json --profile configs/profiles/custom-example.json --keys a enter --output output/custom
python scripts/export.py --config configs/ansi104.json --keys a --legend-mode raised --output output/raised
```

`--profile` accepts a built-in filename stem or a JSON path relative to your current directory. Without it, the configuration's `profile` path is relative to the configuration file. Use a separate output directory when comparing presets. `--dry-run` validates every configured key before selecting `--keys`; it does not inspect geometry or printability. The export manifest records resolved settings and hashes the selected profile.

| Preset | Surface and rows | Dimensional status |
| --- | --- | --- |
| `cherry-like` | Cylindrical, six sculpted rows | Original project approximation; not measured Cherry geometry |
| `osa-like` | Spherical, six taller sculpted rows | OSA-inspired project approximation; not measured Keychron OSA geometry |
| `uniform-spherical` | Spherical, identical 9.8 mm reference height and zero tilt in every row | Project design; no claimed commercial equivalent |
| `custom-example` | Spherical, uniform rows, chamfered corners | Editable demonstration, not a calibrated preset |

Keychron describes OSA as OEM-height with a spherical angled appearance in its [official product description](https://www.keychron.com/products/double-shot-pbt-osa-full-set-keycap-set), and publishes [OSA design files](https://www.keychron.com/pages/osa-profile-keycaps-file). These references establish the intended family of shapes only. **No numerical measurements or third-party geometry from those files are incorporated here.** Our heights, angles, dish, outlines, and mount positions are independently chosen provisional design values. Exact OSA reproduction requires verified dimensional comparison and physical fit tests.

OSA-inspired row `height` / `top_tilt` values are: 0: 12/-4, 1: 11.6/-3, 2: 10.8/0, 3: 10.4/5, 4: 11/9, 5: 11.4/5 (mm/degrees). Rows follow the existing [ANSI assignment](ansi104.md). Height is the center of the **undished reference plane**, not the highest point of the finished key. Tilt and dish change the actual height.

## Create your own profile

Copy `configs/profiles/custom-example.json`, change its name/description and settings, then select the copied file with `--profile`. Profiles contain `settings` plus `rows`, with row IDs `"0"` through `"5"`. Each used row must exist; an empty row object inherits profile settings. Row objects cannot reassign their own row identifier. Keep all six rows for full ANSI compatibility.

Resolution order is: built-in defaults, profile settings, selected profile row, batch settings, per-key settings. The selected row comes from the per-key settings, then batch, then profile/default. Unknown settings, missing rows, and invalid combinations produce errors with the affected key ID. There is no profile inheritance layer.

**A profile override preserves layout and per-key overrides.** In ANSI 104, the spacebar remains flat at its explicit height, and vertical numpad keys retain their explicit height and zero tilt. Edit those entries deliberately if you need different geometry; selecting a uniform profile alone does not erase those layout safeguards.

`configs/customization.json` demonstrates six rows plus raised, chamfered, flat, multicolor, and split-window keys in one batch. Appearance and mount settings can be overridden inside any key's `settings` object. A profile describes shared geometry; it does not require every key to share a material mode.

## Parameters

Dimensions are millimeters unless stated otherwise. Existing defaults are unchanged.

| Settings | Meaning and constraints |
| --- | --- |
| `row`, `width_u`, `depth_u`, `key_pitch` | Row 0-5; width 1-6.25 in quarter units; depth 1 or 2 for 1x2u keys; pitch 15-25 mm |
| `base_width`, `base_depth`, `top_width`, `top_depth` | 1u dimensions; wider keys add pitch, without scaling mounts. Top must be at least 8 mm and smaller than base, which must be smaller than pitch |
| `height`, `top_tilt` | Undished reference-plane center height 6-15 mm; tilt +/-12 degrees about X, positive raising the rear |
| `dish_shape`, `dish_depth` | `cylindrical` curves across X; `spherical` curves across X/Y. Set depth 0 for flat. Depth is upright-Z depression at the center |
| `corner_shape`, `corner_radius` | `round` or `chamfered`; radius is the rounded radius or chamfer leg inset. Same outline style is used through the tapered shell |
| `wall`, `roof` | Nominal XY wall inset (minimum .8) and vertical roof thickness (minimum .8); neither guarantees minimum thickness normal to every sloping face |
| `legend_mode`, `legend` | `blank`, `recessed`, `raised`, `multicolor`, `insert`, `window`; nonblank text uses 1-12 printable ASCII characters |
| `legend_font`, `legend_size`, `legend_width` | Local font; size up to 6. Positive width fits text into width x size; required for multi-character text |
| `legend_x`, `legend_y` | Legend offset; conservative bounding-box guards keep it inside the top. Actual font substitution, strokes, and clipping need inspection |
| `legend_depth`, `legend_height` | Depth for recessed/multicolor; height for raised (default .6, allowed .2-1.2). Both follow the surface along upright Z. Recesses retain at least .8 roof backing |
| `stem_diameter`, `stem_bottom` | Outer mount diameter and bottom height; stem must meet the roof, clear the walls, and leave room for a blind socket |
| `socket_span`, `socket_arm`, `socket_depth` | Nominal MX-style cross span/arm and blind depth; independent of cap dimensions |
| `socket_fit`, `entry_chamfer` | Total cross-dimension compensation, not per side; entry chamfer 0-.3. At least .6 radial mount wall and .8 above blind sockets are guarded |
| `stabilizer_spacing`, `stabilizer_axis`, `stabilizer_fit` | Auxiliary MX cross centers: 0 disables; X or Y axis; independent fit compensation. See ANSI guide for provisional spacings |
| `construction` | `single` or `split`; insert/window require split, same-print multicolor requires single |
| `assembly_clearance`, `glue_gap`, `carrier_thickness` | Split XY clearance per side .05-.4; axial glue gap 0-.3; carrier plate .8-2. See [split guide](split.md) |
| `bridge_width`, `bridge_pitch` | Optional full-height stencil grid for insert/window only; disabled at 0, otherwise width >=.8 and pitch >=width+1.2, <=10 |
| `orientation` | `front` for independent print orientations, or `upright` for assembled coordinates |

The SCAD-only `part` parameter selects assembled/body/legend or assembled/shell/carrier; the helper chooses the correct export parts. Direct SCAD users must also set row heights/tilts manually; JSON profiles are resolved by Python.

Spherical radius uses the expanded top diagonal as its reference rim, so wider keys have gentler curvature. It is a spherical cap sheared with the row tilt, not a scan of a commercial dish. Cylindrical radius retains the existing width-based behavior. Both cavity and exterior use the same cutter with a vertical offset to preserve roof thickness. The finite spherical tessellation targets small sub-layer approximation error; exact rays are tested for the baseline samples.

The keyed split pocket requires `corner_radius <= wall` to keep its rectangular seat safely inside the outer corner. Other guards reject excessive spherical depth, intersecting stabilizers, sockets approaching the top, insufficient backing, and legends outside bonding rims. Mesh inspection catches disconnected islands, erased inserts, open meshes, and below-bed geometry after rendering. These guards cannot detect every unsupported overhang, thin font stroke, or missing slicer toolpath.

Raised legends are joined to the shell above its surface, with no backing removed. They export as a single-material cap (or a split shell plus carrier); they are not a new aligned multicolor part mode. Raised surfaces may affect finger feel and side-down print quality. Blank keys stay blank under a CLI appearance override. No alternate switch connector is added without a concrete target and fit test.

## Validation and next print

All 44 regression tests pass. The 11-key customization batch produces 13 STLs and completes all 12 slicing jobs. Four samples (row-3, row-5, raised, flat) report collapsing-overhang warnings at the generic baseline; the editable custom-profile blank is warning-free. See [calibration notes](calibration.md) for the detailed evidence. Start with one row, raised relief, and the custom corner example after calibrating MX fit. Use 0.4 mm nozzle / 0.2 mm layers and inspect the actual printer/material toolpaths. Support-free printing, readability, neighboring-key clearance, and all dimensional fidelity remain physical tests. The desktop interface is described in the [UI guide](ui.md).
