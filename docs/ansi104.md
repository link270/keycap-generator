# ANSI 104 layout and Phase 3 calibration

The provisional ANSI 104 preset uses a conventional 6.25u spacebar, seven 1.25u bottom-row modifiers, horizontal Cherry-style stabilizers, and two vertical 1x2u numpad keys. This layout was selected by the user. It is not a fit guarantee for an unspecified keyboard.

## Export

```powershell
# Validate all 104 definitions.
python scripts/export.py --config configs/ansi104.json --dry-run
# Export the full recessed set (spacebar is blank).
python scripts/export.py --config configs/ansi104.json
# Start with representative keys.
python scripts/export.py --config configs/ansi104.json --keys escape q a z ctrl-left backspace enter num-enter space --output output/row-fit
# Multicolor text samples; each nonblank key exports an aligned pair.
python scripts/export.py --config configs/ansi104.json --keys enter num-enter f12 tab --legend-mode multicolor --output output/ansi104-multicolor-samples
# Blank copies of selected shapes.
python scripts/export.py --config configs/ansi104.json --keys space enter --legend-mode blank --output output/blanks
```

Keys have stable identifiers, explicit row/width/depth values, and per-key settings in `configs/ansi104.json`. `expected_count` checks the complete configuration before `--keys` filters it. The multicolor override keeps intentionally blank keys blank and raises legend depth/roof to at least 1.2/2.0 mm. The exporter does not lay out a print plate: arrange whole keys in your slicer, preserving each multipart assembly. A complete multicolor export therefore contains 103 pairs plus one blank spacebar (207 STL files).

## Dimensions and rows

Base/top width and depth settings remain **1u dimensions**. Actual width is `base_width + (width_u - 1) * key_pitch`; top width and both depth dimensions follow the same rule. This adds key pitch without scaling socket dimensions or wall thickness. Supported widths are quarter units from 1 to 6.25; depth is 1u, or 2u for a 1u-wide vertical key. ISO Enter and nonrectangular shapes are unsupported.

The JSON profile resolves row geometry before batch and per-key overrides. The standalone SCAD `row` parameter labels the row; when working directly in OpenSCAD, set height/tilt using the table or your own measurements. JSON export applies the row table automatically.

| Project row | Assignment | Rim center height (mm) | Rear tilt (degrees) |
| --- | --- | ---: | ---: |
| 0 | Function/system | 11.4 | -4 |
| 1 | Number/navigation/numpad top | 10.8 | -3 |
| 2 | QWERTY | 9.8 | 0 |
| 3 | Home | 9.4 | 5 |
| 4 | ZXCV | 10.0 | 9 |
| 5 | Bottom modifiers/arrows | 10.4 | 5 |

These are project design values, **not measured commercial Cherry dimensions**. Row 3 retains the original profile. The 6.25u spacebar has a flat top and zero tilt; it is not a commercial convex spacebar reproduction. Vertical numpad keys use 10.2 mm height and zero tilt so a single long cap spans two rows. The cylindrical dish spans the actual key width; wide keys use finer cylinder tessellation to retain surface accuracy.

## Stabilizer mounts

Each stabilized key has a center switch socket and two auxiliary MX-style sockets. Spacing is explicitly configured in millimeters, rather than inferred by the geometry engine from a key's label:

| Keys | Axis | Auxiliary socket center spacing |
| --- | --- | ---: |
| Backspace, Enter, both Shifts, numpad 0 | X | 23.8 mm |
| Numpad + and Enter | Y | 23.8 mm |
| 6.25u spacebar | X | 100 mm |

The short spacing follows the historical [Cherry MX mechanism drawing](https://www.smcelectronics.com/DOWNLOADS/CHERRYMX.PDF); the provisional 100 mm spacebar convention is corroborated by the [KeyV2 project's explicit +/-50 mm mount positions](https://github.com/rsheldiii/KeyV2/blob/master/src/settings.scad). Only dimensional references were used; no third-party geometry was copied. These are nominal conventions, not measurements of your stabilizers. Confirm your hardware before a full physical print run.

`stabilizer_spacing=0` disables auxiliary mounts. `stabilizer_axis` chooses X/Y, and `stabilizer_fit` adjusts auxiliary socket span/arm thickness separately from the center `socket_fit`. Both are total dimensional additions, not per-side offsets. The mounts share `stem_diameter`, `stem_bottom`, `socket_depth`, and entry chamfer. Guards reject mounts that overlap each other or cavity walls and check minimum material around sockets and below the legend. Actual housing interference and travel need hardware tests.

## Legends

Legends support 1-12 printable ASCII characters, including spaces. Set a positive `legend_width` for multi-character text: OpenSCAD resizes the outline to that width and `legend_size` height. This is an explicit fitted box and may change letter proportions. Single glyphs with width zero preserve Phase 1 font sizing. A safety window clips unusual outlines before they can cut sidewalls; inspect new fonts.

The supplied layout uses primary legends, ASCII punctuation, and abbreviations such as Back, PrtSc, PgUp, and Ent. It uses words for arrows and Win/Menu instead of font-dependent symbols. Shifted secondary legends, Unicode icons, and tactile homing marks are not supplied. Inspect small fitted text at the actual nozzle/layer settings; a valid mesh does not establish readability.

## Physical gate

Print a stabilized modifier and spacebar before printing the whole set, then check row samples and the vertical numpad keys. Verify:

- Each central/auxiliary socket fits without force, all three seat together, and the cap returns freely through full switch travel.
- Housing clearance, stabilizer wire clearance, neighboring-key clearance, and usable typing contour.
- Large-key twist/warping, mount strength, underside sagging, first-layer adhesion, and text readability.
- 0.15 and 0.3 mm layer heights only after the 0.2 mm baseline works physically.

The complete digital set is available for inspection before this physical gate; it has not been physically qualified. Generic slicing of wide stabilized keys reports collapsing-overhang/loose-extrusion warnings, and the vertical numpad sample reports low adhesion even with the initial 3 mm brim. A follow-up using a 5 mm brim cleared the numpad Enter adhesion warning at 0.2 mm; begin its physical adhesion trial there. A brim does not fix unsupported geometry. Inspect toolpaths, use appropriate support where needed for calibration, and record physical evidence before changing interior material that could interfere with switch/stabilizer travel. Do not print the full set expecting confirmed support-free results.

See `docs/calibration.md` for actual automated evidence and pending physical results. Generated scratch G-code uses a generic profile and must not be sent directly to a printer.
