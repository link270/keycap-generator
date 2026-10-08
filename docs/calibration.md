# Keycap calibration notes

Phase 1 supplies a provisional 1u home-row keycap and nine test models. Software validation is complete for the baseline below; physical printing and switch fit remain pending. Record actual results here before promoting a setting to a calibrated preset.

## Hardware and baseline

| Item | Target or recorded value |
| --- | --- |
| Printer | Prusa MK3S+ or Bambu Lab P1S; actual test machine pending |
| Material | PLA or PETG; brand, temperatures, and actual material pending |
| Switch | Standard MX-style cross; specific manufacturer/model pending |
| Nozzle and layer height | 0.4 mm and 0.2 mm baseline |
| Orientation | Front face on bed; upright available for comparison |
| Initial slicing | 3 perimeters, 20% infill, no supports, 3 mm outer brim |
| OpenSCAD | 2021.01, binary STL output |
| Python | 3.13.5 used for tests; helper targets 3.10+ |
| Generic slicing check | PrusaSlicer 2.9.3; actual print slicer/profile pending |
| Font | Liberation Sans:style=Bold, resolved by the local OpenSCAD font system |

Use the correct machine and filament profile for physical prints. `configs/slicer-check.ini` is only a generic geometry-check configuration; scratch G-code under `work/` must not be sent to a printer. A brim is an adhesion aid, not model support. Compatibility with other printers/materials is a design goal, not a fit guarantee.

## Coordinates and initial dimensions

The unrotated model uses millimeters, X right, Y rear, and Z up, with the skirt bottom at Z=0. Looking down from above, legends face the front edge at negative Y. Front-down export rotates around X using the actual front-wall slope and places that planar face at Z=0; it does not change dimensions. The baseline front contact area is checked to exceed 100 square millimeters.

Project row numbering: 0 function row, 1 number row, 2 QWERTY row, 3 home row, 4 ZXCV row, 5 bottom modifiers. Only row 3 exists in Phase 1. These are project identifiers, not an assertion that all manufacturers use this row convention. One key unit is provisionally 19.05 mm; width values other than 1u are currently rejected.

| Parameter | Initial value and meaning |
| --- | --- |
| Outer base | 18.2 x 18.2 mm |
| Top contour | 13.8 x 14.4 mm, 0.8 mm corner radius |
| Height and tilt | 9.4 mm at the virtual rim center; rear raised by 5 degrees |
| Dish | Cylindrical across X, 0.7 mm center depth; radius derived from width/depth |
| Wall and roof | 1.2 mm horizontal cavity inset; 1.6 mm vertical roof thickness |
| Mount outside | 6.2 mm diameter, bottom flush with skirt at Z=0 |
| Nominal cross socket | 4.1 mm full span, 1.17 mm arm thickness, 3.8 mm blind depth |
| Socket compensation | +0.00, +0.10, and +0.20 mm added to both full cross dimensions |
| Entry chamfer | 0.15 mm, only at the socket mouth |
| Recess | 0.6 mm measured vertically from the dished surface; at least 0.8 mm backing required |
| Legend size | 5 mm font size, except the 3.5 mm punctuation sample |

Shell dimensions, tilt, mount outside diameter, insertion depth, chamfer, and compensation are project starting values, not measured commercial-profile dimensions. Nominal cross dimensions are based on the [original Cherry keycap drawing, hosted by Deskthority](https://deskthority.net/wiki/images/c/c8/Cherry_MX_1%C3%971_keycap_specification_(1983).pdf). Its molded-part dimensions are not FDM tolerances. The [Cherry MX series data sheet](https://www.jw-shop.com/pdf/cherryMXseries.pdf) is reference material for future housing/travel checks, not a validated collision model. Neither source establishes fit for every MX-compatible switch.

The socket floor closes below the typing surface. Enlarging `socket_fit` changes only the socket, not the cap or mount outside. `stem_bottom` can recess the mount, but doing so changes clearance and print behavior; keep it at zero for the initial batch. No ribs span the switch housing cavity. Actual bottom-out, housing clearance, and neighboring-key clearance still require real hardware.

Legends are deliberately limited to one printable ASCII glyph at this stage. The recess follows the dish rather than cutting a flat pocket. A central safety window prevents unusual font outlines from cutting through the side walls; unusual glyphs/fonts may be clipped and must be previewed. A/B/O/8 islands remain attached through the backing; no stencil bridges are added. Fine features may disappear in the slicer even when the STL contains them.

## Batch and physical procedure

| File ID | Purpose |
| --- | --- |
| blank | Shell, surface, and mount baseline |
| fit-000 / fit-010 / fit-020 | Socket compensation comparison, labeled 0 / 1 / 2 |
| legend-a / legend-b / legend-o / legend-8 | Enclosed islands and surface-following recesses |
| legend-fine | Small exclamation mark and detached dot |

1. Slice the fit samples and blank using the actual printer/material profile, 0.4 mm nozzle, 0.2 mm layers, supports off, and the initial brim. Preserve orientation. Inspect the socket, first layers, bridges, overhangs, and thin legend paths.
2. Print a small subset first. Remove the brim cleanly, especially around the front skirt. Try fit-020 first; do not force a tight cap onto a switch. Compare the other fits and record insertion/removal behavior.
3. Check the full switch stroke, return, housing contact, wobble, mount cracking, and interference beside an ordinary keycap. A cap that clips onto the cross but obstructs full travel has failed calibration.
4. Print the remaining legend samples with the selected fit. Inspect readability, retained letter islands, recess depth, underside sagging, and the stem mouth. Compare upright orientation if front-down has defects.
5. Repeat relevant fit/strength samples when changing printer, material, or important slicer settings. Validate 0.15 and 0.3 mm layers after the baseline works; neither endpoint has been physically tested.

Record each run below, including unsuccessful ones. Do not replace old failures with a claim that all settings now work.

| Date / run | Model IDs and manifest | Printer / material / slicer | Settings changed | Fit / travel / print result | Next action |
| --- | --- | --- | --- | --- | --- |
| Pending | Initial batch | Pending | None | Not physically printed | Start with fit samples and blank |

## Software validation on 2026 10 08

- All nine baseline models rendered through OpenSCAD 2021.01. Export logs contain no warnings/errors or nonplanar-face fallback messages.
- Every STL passed checks for closed edges, consistent winding, one connected surface, positive volume, and bed placement. The manifest stores dimensions, volumes, settings, and input hashes.
- Unit and actual-render tests cover configuration precedence/rejection, protected outputs, render failures, socket size/depth, cavity and roof thickness, surface-following recess depth, and front orientation/contact area.
- All nine final models sliced successfully in PrusaSlicer 2.9.3 at the baseline settings with supports disabled and a 3 mm outer brim, without reported stability warnings. This is an automated slicing check, not proof of physical success. Toolpaths still contain overhang/bridge regions and need inspection on the chosen machine profile.
- Top and underside render previews were inspected for shell, mount, and recessed legend geometry. Physical fit, switch travel, material strength, dimensional accuracy, and appearance remain unverified.

Earlier trial: a recessed mount bottom (0.8 mm above the skirt) and the initial shell tessellation produced collapsing-overhang/loose-extrusion warnings in the front-down slicing check. The final model uses a flush mount and explicit triangular faces. A no-brim check on the revised geometry still warned about adhesion; the 3 mm outer brim removed the reported warning. Keep these changes unless a new slicing/physical comparison justifies revisiting them. This comparison changed more than one variable, so it does not isolate a single cause.

Generated STL/render evidence is under `output/calibration/`; temporary slicing logs and generic G-code are under `work/slicer-check/`. Both are ignored. Preserve measured physical results and reusable settings here and in versioned JSON configurations.
