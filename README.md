# Keycap Generator

An OpenSCAD keycap generator for FDM calibration with a 0.4 mm nozzle. Phases 1-6 implement a provisional Cherry-like ANSI 104 set, adjustable MX-style switch/stabilizer sockets, blank, recessed, or flush multicolor text legends, and separately printed shell/carrier assemblies with inserts or backed windows. Additional OSA-inspired and uniform spherical presets, custom profiles, chamfered corners, and raised legends share the same generator. All presets are approximate and uncalibrated.

## Desktop interface

Run `python scripts/ui.py` from the project folder to select keys/profiles, edit legends and fit settings, save configurations, preview with OpenSCAD, and export selected keys. Use `python scripts/ui.py --config configs/ansi104.json` to start with the full layout. Python's Tkinter toolkit is required; no third-party Python packages are needed. See the [UI guide](docs/ui.md) for workflows and limitations.

## Run it

Tested with OpenSCAD 2021.01 and Python 3.13.5 on Windows. Python 3.10+ and no third-party Python packages are required. Run these commands from the project folder:

```powershell
# Validate the batch without rendering.
python scripts/export.py --dry-run

# Export all nine calibration keys into output/calibration/.
python scripts/export.py

# Export the complete provisional ANSI 104 set.
python scripts/export.py --config configs/ansi104.json

# Export just the 17 ANSI numpad keys.
python scripts/export.py --config configs/numpad.json

# Export 12 separate shell/carrier assemblies (24 STLs).
python scripts/export.py --config configs/split.json

# Export five multicolor keys as ten aligned body/legend STLs.
python scripts/export.py --config configs/multicolor.json

# Export just the fit samples to a different directory.
python scripts/export.py --keys fit-000 fit-010 fit-020 --output output/fit-test

# Compare an upright key with the default front-face-down orientation.
python scripts/export.py --keys blank --orientation upright --output output/upright

# Select OpenSCAD explicitly if it is not on PATH.
python scripts/export.py --openscad 'C:\Program Files\OpenSCAD\openscad.com'
```

The initial batch is already generated locally. Add `--force` to update selected keys in an existing output folder; existing files are otherwise protected. Updates preserve other keys and their manifest records, and retire only previously tracked obsolete files for the selected keys (including old parts, logs, and assembly references when construction changes). Untracked files are preserved unless their names match the new export. All geometry uses millimeters. Exports include explicit-millimeter 3MF files alongside unitless STL fallbacks: one 3MF per single/multicolor key, or one per independently printed split part. Decline any inches-conversion prompt for these STLs. Each key records its own settings, source hashes, OpenSCAD version, and mesh checks; top-level provenance describes the latest update.

All requested parts render before publication. Existing affected files are backed up before new files are installed, and handled publication failures roll back the update. If rollback itself fails, the error identifies a retained `.export-backup-*` folder for recovery; restore those files before reusing the destination. This is not a crash/power-loss transaction. Use one export process per output folder and wait for it to finish before importing its files. A fresh output folder is appropriate when replacing an entire collection, because unselected keys are deliberately retained.

You can also open `scad/keycap.scad` directly in OpenSCAD, adjust its parameters, render with F6, and export an STL. The Python helper invokes OpenSCAD's [documented command-line export interface](https://files.openscad.org/documentation/manual/Using_OpenSCAD_in_a_command_line_environment.html).

## Configure keys

Edit `configs/calibration.json` or copy it to another JSON file beside it and pass `--config`. Settings resolve from defaults, profile, profile row, batch settings, and finally each key's settings. The profile path is relative to the batch file. Key IDs become filenames.

Supports rows 0-5, quarter-unit widths from 1 to 6.25, and 1x2u vertical numpad keys. Legends accept 1-12 printable ASCII characters; multi-character text requires an explicit `legend_width` fitting box. Unsupported shapes and material modes are rejected. Change `legend`, `legend_size`, `legend_depth`, `legend_x`, `legend_y`, `legend_font`, `socket_fit`, `wall`, or `roof` through a key's `settings`. Also use `width_u`, `depth_u`, `stabilizer_spacing`, `stabilizer_axis`, and `stabilizer_fit` for wider keys. Base/top dimensions remain 1u values; the exporter does not scale switch sockets with key width. The full setting list is at the top of the SCAD file. Font availability is local; the tested font is `Liberation Sans:style=Bold`. Inspect changed fonts for substitution or clipped outlines.

`socket_fit` adds a total amount to the socket span and arm thickness, without scaling the cap. It is not per-side clearance. Start with the loosest sample, `fit-020`, then compare `fit-010` and `fit-000`. Their recessed labels are 2, 1, and 0 respectively.

## Profiles and customization

Select a preset with `--profile cherry-like`, `--profile osa-like`, or `--profile uniform-spherical`, or pass your own profile JSON path. Existing batch/per-key overrides keep precedence. `configs/customization.json` demonstrates the new surfaces and appearance modes; `configs/profiles/custom-example.json` is an editable starting point.

Use `dish_shape="spherical"` for curvature across both axes, `dish_depth=0` for a flat surface, `corner_shape="chamfered"` for clipped corners, or `legend_mode="raised"` with `legend_height` for relief. See the [profile and customization guide](docs/profiles.md) for settings, precedence, sources, examples, and validation limits. OSA-inspired dimensions are project design values, not measured commercial dimensions.

## ANSI 104 layout

`configs/ansi104.json` defines all 104 keys, including a 6.25u flat-top spacebar, 1.25u bottom modifiers, and vertical numpad +/Enter. The profile supplies provisional row heights and tilts. Stabilizers use explicit 23.8 mm or 100 mm center spacing and need hardware validation. Select any subset with `--keys`; `--legend-mode blank` or `--legend-mode multicolor` can override the supplied recessed legends. Intentional blank keys remain blank in multicolor mode.

See the [ANSI layout guide](docs/ansi104.md) for dimensions, sources, abbreviations, and calibration steps. Wide-key slicing reports overhang/loose-extrusion warnings; vertical numpad samples report adhesion warnings. Physically test a stabilized modifier and spacebar before printing the complete set. Support-free performance for these new shapes is unresolved.

## Flush multicolor keys

Use `configs/multicolor.json` for A, B, O, 8, and a small exclamation mark. Open `<id>.3mf` as **one object with two named parts**, `body` and `legend`. Their alignment and millimeter units are preserved; verify filament slots 1 and 2. The package contains geometry and part assignments, with no printer profile or G-code. Fallback `<id>.body.stl` and `<id>.legend.stl` files are also exported; import that pair together as parts only if using STLs. Do not drop the legend onto the bed or arrange the parts independently. STL files contain geometry, not color assignments.

The multicolor preset uses a 1.2 mm colored surface layer and a 2.0 mm roof, leaving 0.8 mm backing; the recessed preset keeps its original 0.6/1.6 mm values. These are same-print material boundaries with no assembly gap. For separately printed, glued parts use the Phase 4 split workflow below. See the [multicolor guide](docs/multicolor.md) for import steps and test evidence.

In OpenSCAD, set `legend_mode="multicolor"` and use `part="assembled"` for an F5 color preview, or `part="body"` / `part="legend"` for separate exports. Exporting the assembled model to STL combines the geometry and loses material separation. The helper exports the correct pair automatically.

## Separate shell and carrier

Use `configs/split.json` to generate separate outer shells and socket carriers. The carrier slides into a keyed seat from below, with independent assembly clearance, glue allowance, and seating stops. `legend_mode="insert"` adds flush carrier posts for glued two-tone keys; `legend_mode="window"` cuts the shell over a continuous carrier backing for recessed shine-through. Choose a translucent carrier material in your slicer. Optional stencil bridges retain enclosed shell islands in these two modes.

Each key exports separate `.shell.3mf` / `.carrier.3mf` files with explicit millimeter units, matching STL fallbacks, and an `.assembly.scad` reference. **Print shell/carrier parts separately in their own orientations**; the assembly preview restores their assembled coordinates. These are not the aligned same-print multicolor parts. See the [split assembly guide](docs/split.md) for configuration, printing, glue-fit calibration, and limitations. Insert carriers and the spacebar shell have documented slicing warnings; actual assembly, full travel, and light transmission remain unverified.

## Print and validate

Start with 0.4 mm nozzle, 0.2 mm layers, three perimeters, and a 3 mm outer brim in the exported orientation. The original 1u calibration batches passed generic PrusaSlicer 2.9.3 slicing with supports disabled. Several Phase 3 shapes report warnings as noted above; neither result is a physical print guarantee. Use the actual printer/material profile in your slicer; the generic check configuration and scratch G-code are not printer-ready instructions.

Calibration targets are the Prusa MK3S+ or Bambu Lab P1S using PLA or PETG and MX-style cross switches. The STL geometry is not tied to these printers. Other machines/materials need their own fit and print checks.

See [calibration notes](docs/calibration.md) for dimensions, caveats, validation evidence, and the physical test procedure. See [implementation progress](docs/IMPLEMENTATION.md) for remaining phases and handoff notes.

## Tests

```powershell
python -m unittest discover -s tests -v

# Also render test models and inspect their actual geometry.
$env:KEYCAP_RENDER_TESTS = '1'
python -m unittest discover -s tests -v

# Also exercise the desktop editor and preview/export jobs.
$env:KEYCAP_UI_TESTS = '1'

# Also check multipart import and toolpaths in PrusaSlicer.
$env:KEYCAP_SLICER_TESTS = '1'
# Optional: $env:PRUSASLICER = 'path/to/prusa-slicer'
python -m unittest discover -s tests -v
```

The exporter checks closed edges, consistent winding, positive volume for every component, and bed placement. Bodies must be connected and touch the bed; legend parts may contain detached glyph components and intentionally float at their assembly coordinates. Geometry regressions additionally check socket size/depth, roof thickness, recess depth, and orientation. These checks cannot establish real switch clearance, durability, or print quality.
