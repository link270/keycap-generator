# Keycap Generator

An OpenSCAD keycap generator for FDM calibration with a 0.4 mm nozzle. Phase 1 implements a hollow 1u Cherry-like home-row cap, an adjustable MX-style cross socket, and blank or recessed single-character legends. This provisional profile is not an exact commercial Cherry reproduction.

## Run it

Tested with OpenSCAD 2021.01 and Python 3.13.5 on Windows. Python 3.10+ and no third-party Python packages are required. Run these commands from the project folder:

```powershell
# Validate the batch without rendering.
python scripts/export.py --dry-run

# Export all nine calibration keys into output/calibration/.
python scripts/export.py

# Export just the fit samples to a different directory.
python scripts/export.py --keys fit-000 fit-010 fit-020 --output output/fit-test

# Compare an upright key with the default front-face-down orientation.
python scripts/export.py --keys blank --orientation upright --output output/upright

# Select OpenSCAD explicitly if it is not on PATH.
python scripts/export.py --openscad 'C:\Program Files\OpenSCAD\openscad.com'
```

The initial batch is already generated locally. Add `--force` to replace matching exports; existing files are otherwise protected. Each batch contains STL files, render logs, and a manifest recording resolved settings, source hashes, OpenSCAD version, and mesh checks. A failed render does not replace existing exports.

You can also open `scad/keycap.scad` directly in OpenSCAD, adjust its parameters, render with F6, and export an STL. The Python helper invokes OpenSCAD's [documented command-line export interface](https://files.openscad.org/documentation/manual/Using_OpenSCAD_in_a_command_line_environment.html).

## Configure keys

Edit `configs/calibration.json` or copy it to another JSON file beside it and pass `--config`. Settings resolve from defaults, profile, profile row, batch settings, and finally each key's settings. The profile path is relative to the batch file. Key IDs become filenames.

Phase 1 accepts row 3, width 1u, and one printable ASCII character per recessed legend. Unsupported rows, sizes, and material modes are rejected. Change `legend`, `legend_size`, `legend_depth`, `legend_x`, `legend_y`, `legend_font`, `socket_fit`, `wall`, or `roof` through a key's `settings`. The full setting list is at the top of the SCAD file. Font availability is local; the tested font is `Liberation Sans:style=Bold`. Inspect changed fonts for substitution or clipped outlines.

`socket_fit` adds a total amount to the socket span and arm thickness, without scaling the cap. It is not per-side clearance. Start with the loosest sample, `fit-020`, then compare `fit-010` and `fit-000`. Their recessed labels are 2, 1, and 0 respectively.

## Print and validate

Start with 0.4 mm nozzle, 0.2 mm layers, three perimeters, and a 3 mm outer brim in the exported orientation. The batch passed generic PrusaSlicer 2.9.3 slicing with supports disabled, but this is not a physical print guarantee. Use the actual printer/material profile in your slicer; the generic check configuration and scratch G-code are not printer-ready instructions.

Calibration targets are the Prusa MK3S+ or Bambu Lab P1S using PLA or PETG and MX-style cross switches. The STL geometry is not tied to these printers. Other machines/materials need their own fit and print checks.

See [calibration notes](docs/calibration.md) for dimensions, caveats, validation evidence, and the physical test procedure. See [implementation progress](docs/IMPLEMENTATION.md) for remaining phases and handoff notes.

## Tests

```powershell
python -m unittest discover -s tests -v

# Also render test models and inspect their actual geometry.
$env:KEYCAP_RENDER_TESTS = '1'
python -m unittest discover -s tests -v
```

The exporter checks closed edges, consistent winding, connectedness, positive volume, and bed placement. Geometry regressions additionally check socket size/depth, roof thickness, recess depth, and orientation. These checks cannot establish real switch clearance, durability, or print quality.
