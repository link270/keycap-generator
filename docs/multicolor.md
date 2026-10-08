# Flush multicolor keycaps

Phase 2 supplies five provisional 1u home-row keys: A, B, O, 8, and a small exclamation mark. Each exports one multipart 3MF plus a body STL and matching legend STL for fallback use. They are intended to print together as one multicolor object; separately printed inserts with glue clearance use the [Phase 4 split workflow](split.md).

## Generate

From the repository folder:

```powershell
python scripts/export.py --config configs/multicolor.json
# Or generate one key:
python scripts/export.py --config configs/multicolor.json --keys color-a --output output/color-a
```

The default destination is `output/multicolor/`. Add `--force` only to replace existing exports. Copy the configuration and change `legend`, font/size/position, or socket fit as needed. This calibration preset uses 1u row 3 and single glyphs. Phase 3 adds rows, wide keys, and fitted ASCII text; see the [ANSI guide](ansi104.md) for those exports and their slicing warnings.

The preset uses `legend_depth: 1.2` and `roof: 2.0` in millimeters. Depth follows the dished surface along the key's upright Z axis; it is not slicer layer height. The 0.8 mm body backing retains letter islands. Body and legend share exact boundaries without an assembly gap. Slicing checks favored this over the initial thinner colored layer; physical calibration is pending.

## Import and print

1. Select the correct printer, 0.4 mm nozzle, and a configuration with two filament slots. Use the real machine and filament settings, including its material-change and purge configuration.
2. Open **one `<key>.3mf`**, such as `color-a.3mf`. It contains one object with named `body` and `legend` volumes, in their shared front-down coordinates, and explicitly declares millimeters. It suggests filament slots 1 and 2 but carries no printer/process/filament profiles or G-code; verify assignments against your actual setup. Do not also import the fallback STLs, which would duplicate the key.
3. Confirm the object list shows one key with body and legend parts. Assign your desired filament to each part. Move/arrange the entire key; do not independently center, arrange, or drop the legend to the bed. Do not split the dot from its legend part.
4. Start at 0.2 mm layers, three perimeters, supports off, and a 3 mm outer brim. The generic PrusaSlicer check used Arachne perimeter generation. Inspect the sliced preview by filament: the complete symbol, its enclosed body islands, and the dot of `!` must remain visible. Check overhangs, socket paths, adhesion, and brim removal too.
5. Print A and the small `!` after the Phase 1 socket-fit samples. Inspect flushness, readability, backing strength, color bleed, and full switch travel. Record actual machine/material settings, time, purge consumption, and failures in `docs/calibration.md`.

STL fallback: select one matching `.body.stl` / `.legend.stl` pair and import both together as **one object with multiple parts**, then assign filaments. This is the [PrusaSlicer multipart import workflow](https://help.prusa3d.com/article/importing-multi-material-model_121191).

All model dimensions already use millimeters (apart from explicit key-unit widths/depths and angles). STL has no unit declaration. If PrusaSlicer guesses a small legend uses inches, choose **No** to conversion; accepting it multiplies dimensions by 25.4. If already converted or repositioned, remove that import and open the new 3MF. A default 1u cap is 18.2 mm wide, not 462.28 mm. The 3MF writer preserves all STL vertex coordinates without scaling. One shared build translation places the complete object 10 mm inside positive bed X/Y; it never repositions the body and legend independently. Arrange the whole key on your actual plate as needed.

The 3MF uses the [3MF core millimeter model](https://github.com/3MFConsortium/spec_core/blob/master/3MF%20Core%20Specification.md) plus named volume ranges in `Metadata/Slic3r_PE_model.config`. Its truthful Application marker, `Keycap Generator (PrusaSlicer-compatible)`, directs Bambu Studio to its Prusa-compatible volume reader; keep this marker when modifying the writer. See [PrusaSlicer's importer](https://github.com/prusa3d/PrusaSlicer/blob/version_2.9.3/src/libslic3r/Format/3mf.cpp) and [Bambu's routing/volume importer](https://github.com/bambulab/BambuStudio/blob/master/src/libslic3r/Format/3mf.cpp). This is a geometry package with slicer-compatible part metadata, not a configured printer project. Other readers may ignore the part metadata.

PrusaSlicer 2.9.3 is exercised by the automated import/slicing test. Bambu Studio is not installed on this machine: compatibility was checked against importer source, but actual GUI import, filament selection, and slicing remain to be verified on the user's installation. The small punctuation is a stress sample; increase its font size if your slicer drops detail.

## What has been checked

All ten STLs render without warnings and pass closed-mesh/winding/volume checks. Geometry tests verify the shared transform, matching interfaces, flush surfaces, and connected body backing. The legend's detached components are valid closed solids. Generic PrusaSlicer CLI import now tests the production 3MF packages directly, including a 3MF round-trip: one object, two material assignments, matching bounds, no mesh repairs, and both materials in the generated toolpaths. Both punctuation components produce paths.

Physical fit, support-free printing, bond strength, color opacity, and finish are still pending. The generic slicing configuration and scratch G-code are for verification only. Use your actual printer profile to generate printable G-code. Every export now includes production 3MF packaging; actual filament assignments must still be verified in your slicer.
