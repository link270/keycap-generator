# Flush multicolor keycaps

Phase 2 supplies five provisional 1u home-row keys: A, B, O, 8, and a small exclamation mark. Each has a body STL and a matching legend STL. They are intended to print together as one multicolor object; separately printed inserts with glue clearance use the [Phase 4 split workflow](split.md).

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

1. Select the correct printer, 0.4 mm nozzle, and a configuration that supports two filaments. Use the real machine and filament settings, including its material-change and purge configuration.
2. Select one matching pair, such as `color-a.body.stl` and `color-a.legend.stl`, and import both together. In PrusaSlicer, accept the prompt to load them as one object with multiple parts. This is the [documented multipart import workflow](https://help.prusa3d.com/article/importing-multi-material-model_121191).
3. Confirm the object list shows one key with body and legend parts. Assign a different filament to each part. Keep the entire key in the exported front-face-down orientation. Do not independently center, arrange, or drop the legend to the bed: it intentionally floats in the common assembly coordinates. Do not split the dot from its legend part.
4. Start at 0.2 mm layers, three perimeters, supports off, and a 3 mm outer brim. The generic PrusaSlicer check used Arachne perimeter generation. Inspect the sliced preview by filament: the complete symbol, its enclosed body islands, and the dot of `!` must remain visible. Check overhangs, socket paths, adhesion, and brim removal too.
5. Print A and the small `!` after the Phase 1 socket-fit samples. Inspect flushness, readability, backing strength, color bleed, and full switch travel. Record actual machine/material settings, time, purge consumption, and failures in `docs/calibration.md`.

The same aligned STL-pair approach can be used in other slicers that support multipart objects, but only PrusaSlicer 2.9.3 has been checked here. Bambu Studio import and actual Prusa/Bambu hardware profiles still need verification. The small punctuation is a stress sample; increase its font size if your slicer drops detail.

## What has been checked

All ten STLs render without warnings and pass closed-mesh/winding/volume checks. Geometry tests verify the shared transform, matching interfaces, flush surfaces, and connected body backing. The legend's detached components are valid closed solids. Generic PrusaSlicer CLI import was checked through an indexed AMF fixture and 3MF round-trip: one object, two material assignments, matching bounds, no mesh repairs, and both materials in the generated toolpaths. Both punctuation components produce paths.

Physical fit, support-free printing, bond strength, color opacity, and finish are still pending. The generic slicing configuration and scratch G-code are for verification only. Use your actual printer profile to generate printable G-code. No production 3MF exporter is included; material assignments must be made in your slicer.
