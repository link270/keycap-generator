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

Project row numbering: 0 function row, 1 number row, 2 QWERTY row, 3 home row, 4 ZXCV row, 5 bottom modifiers. Phase 1 uses only row 3; Phase 3 now supplies all six rows (see docs/ansi104.md). These are project identifiers, not an assertion that all manufacturers use this row convention. One key unit is provisionally 19.05 mm; Phase 1 uses 1u; Phase 3 adds quarter-unit widths through 6.25u and 1x2u numpad keys.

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

The Phase 1 calibration batch uses one printable ASCII glyph. Phase 3 adds fitted ASCII text (see docs/ansi104.md). The recess follows the dish rather than cutting a flat pocket. A central safety window prevents unusual font outlines from cutting through the side walls; unusual glyphs/fonts may be clipped and must be previewed. A/B/O/8 islands remain attached through the backing; no stencil bridges are added. Fine features may disappear in the slicer even when the STL contains them.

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

## Phase 2 multicolor evidence (2026-10-08)

The five keys in `configs/multicolor.json` export as paired body/legend STLs. The preset uses a 1.2 mm colored layer and a 2.0 mm roof (0.8 mm remaining backing), while the Phase 1 preset stays unchanged. No assembly clearance or stencil bridges are added. Body/legend volume sums match the blank with the same roof, and sampled rays verify a flush outer surface and matching interface. Bodies are connected; the exclamation mark has two closed legend components. Recheck switch travel with the thicker roof during physical calibration.

All five pairs passed generic PrusaSlicer 2.9.3 CLI checks at 0.4 mm nozzle / 0.2 mm layers, three perimeters, no supports, and 3 mm brim. An indexed AMF test fixture preserves the STL coordinates and assigns body to material 1 and legend to material 2. Round-tripped 3MF contains one object with two model parts, matching bounds, and no reported mesh repairs. This checks the import pipeline, not GUI operation or a hardware-specific printer profile. The actual STL assembly was also visually inspected in an OpenSCAD preview.

| Sample | Legend volume (mm3) | Slicer legend filament (mm, 1.75 mm diameter) | Layers with legend paths | Material switches |
| --- | ---: | ---: | ---: | ---: |
| A | 11.7857 | 4.46 | 24 | 24 |
| B | 15.9286 | 6.10 | 24 | 24 |
| O | 14.0197 | 5.18 | 24 | 24 |
| 8 | 12.4948 | 4.64 | 24 | 24 |
| Small ! | 2.2666 | 0.64 | 17 | 18 |

These are generic toolpath estimates without a purge tower, not printer-ready material/time estimates. The bar and dot of `!` each have extrusion paths (13 and 4 distinct layers respectively). Tiny features still lose detail: the punctuation's calculated deposition is roughly 68% of its mesh volume, versus roughly 89-92% for the larger letters. Inspect its readability in the actual slicer preview and print; increase its font size if necessary. Material switching, purge waste, surface finish, opacity, and inter-material bonding remain physically unmeasured.

Trial history: the initial 0.6 mm legend layer with 1.6 mm roof retained substantially less detail; with the corrected import fixture, A used about 1.17 mm of legend filament and the small `!` only 0.01 mm. Increasing layer depth to 1.2 mm improved both, with 0.8 mm backing preserved. An earlier AMF fixture wrote duplicate rather than shared vertex indices and produced misleading toolpaths; those results are invalid and were rerun after indexing the vertices. Direct STL exports were unaffected. Classic-perimeter trials reported stability warnings; the validated baseline uses PrusaSlicer's Arachne default. Do not claim support-free physical success from the warning-free baseline.

Final exports and source hashes: `output/multicolor/`. Generic AMF/3MF, slicing logs, G-code, and measured report: `work/multicolor-slicer/`. These remain ignored. See [multicolor guide](multicolor.md) for physical import and validation steps.

## Phase 3 ANSI 104 evidence (2026-10-08)

The user approved conventional ANSI 104 as a provisional preset. `configs/ansi104.json` contains all 104 keys; `configs/profiles/cherry-like.json` supplies approximate row geometry. See [ANSI guide](ansi104.md) for dimensions, nominal stabilizer sources, text fitting, and physical gates. No actual stabilizers have been measured.

All 104 recessed/blank STLs exported with OpenSCAD 2021.01 and passed closed-edge, winding, connected-body, positive-volume, actual-width, and bed-placement checks. Source hashes match the current configuration/profile/SCAD. Geometry regressions verify actual width/depth and all three blind socket positions on Enter, spacebar, and vertical numpad Enter. Multicolor Enter body/legend volumes sum to the matching blank; sampled rays verify matching interfaces and 1.2 mm legend depth. The full and focused test runs together pass 20 unit, 7 render, and 1 slicer integration tests. An initial new-test probe touched the entry chamfer; moving the probe clear of it fixed the test without changing geometry.

All 104 STLs sliced without fatal errors at the generic 0.4 mm nozzle / 0.2 mm layer baseline, supports off, and 3 mm outer brim. This includes 18 keys with stability warnings:

| Warning | Key identifiers |
| --- | --- |
| Collapsing overhang and loose extrusions | backspace, caps-lock, enter, shift-right, ctrl-left, win-left, alt-left, space, alt-right, win-right, menu, ctrl-right, num-0 |
| Loose extrusions | tab, backslash, shift-left |
| Low bed adhesion | num-plus, num-enter |

The other 86 keys have no reported stability warnings. A follow-up on numpad Enter at 0.2 mm with a **5 mm outer brim** cleared its adhesion warning. This was not repeated on numpad + and is not physical evidence. Brims cannot resolve the wider-key overhang warnings. Inspect these paths and use support where needed for initial calibration; do not add internal ribs without checking switch/stabilizer housing and full-travel clearance.

Escape, Backspace, spacebar, and numpad Enter also slice at both 0.15 and 0.3 mm layer heights. Escape has no stability warnings; Backspace/spacebar retain overhang/loose-extrusion warnings and numpad Enter retains the adhesion warning with the 3 mm brim. Changing layer height alone did not resolve these warnings.

Four multicolor text samples were exported as eight aligned STLs and sliced via the indexed AMF fixture. Each has both material toolpaths:

| Key | Legend volume (mm3) | Legend filament (mm, 1.75 mm diameter) | Stability warning |
| --- | ---: | ---: | --- |
| enter | 22.3197 | 8.34 | Collapsing overhang / loose extrusions |
| num-enter | 14.4729 | 5.38 | Low bed adhesion |
| f12 | 13.7526 | 5.21 | None |
| tab | 13.2468 | 5.01 | Collapsing overhang / loose extrusions |

These toolpath quantities exclude a purge tower and do not establish small-text readability, color quality, or physical strength. The full multicolor layout has not been rendered; the four pairs exercise ordinary fitted text, rows, a wide key, and a vertical key. A full-keyboard overview assembled from the actual 104 single-material STLs was visually inspected.

Exports/manifests: `output/ansi104/` and `output/ansi104-multicolor-samples/`. Generic slicing logs, G-code, and reports: `work/phase3-full/`, `work/phase3-layers/`, `work/phase3-multicolor/`, and `work/phase3-prototypes/`. All generated evidence remains ignored. Physical fit, neighboring-key clearance, row feel, stabilizer travel, spacebar warping, and support-free quality remain pending. Print the original socket-fit batch before stabilized samples and a full set.

## Phase 4 separate assembly evidence (2026-10-08)

Phase 3 was committed as `fe9dfc8` before starting this implementation. The Phase 4 batch in `configs/split.json` contains 12 shell/carrier pairs (24 STLs) and 12 assembly-reference SCAD files. See [split assembly guide](split.md) for the print/assembly distinction, parameters, and physical procedure.

The provisional seat uses 0.15 mm per-side XY clearance, 0.10 mm axial glue allowance, a 1.0 mm carrier plate, and a 0.8 mm perimeter seating rim. The rear-right clipped corner locates orientation. Additional O samples use 0.10/0.20 mm XY clearance without changing socket compensation. Insert/window legends use 4 mm font size; island samples use 0.8 mm stencil bars at 2.4 mm pitch. Window I disables bridges. These dimensions are design/calibration choices, not measured FDM fits.

All 24 parts rendered without OpenSCAD warnings and passed closed edges, winding, one connected component, positive volume, and bed-placement checks. All 12 shells are connected, including A/B/O/8 islands. The split geometry regressions verify flush curved insert surfaces, actual clearance gaps, continuous window backing, unchanged socket depth across assembly tolerances, and volume preservation between assembly and print orientations. Imported shell/carrier geometry has no intersections at four sampled insertion positions below the seat; at the seated position only the intended zero-thickness stop contact remains. The straight extruded posts and downward-widening pocket provide a modeled insertion path; actual insertion force and surface roughness are untested.

The full regression run passed 34 tests; the subsequent targeted run passed all seven assembly tests, including the added erased-insert check. Together these cover 22 unit/export tests, 12 rendered-geometry tests, and one existing multicolor slicer integration test (35 tests). A final targeted configuration check also covers custom legends approaching the keyed corner. An unbridged O is correctly rejected as a disconnected shell, and a deliberately erased tiny insert is rejected instead of exporting a plain carrier. The insertion test initially treated intended planar seating contact as a collision; it now tests the approach separately and limits seated contact to a zero-thickness sheet. No geometry was changed to hide the result.

The six auxiliary/central sockets on the exported split Enter and spacebar carriers were also checked at their explicit centers and 3.8 mm blind depth. Actual assembled previews and an exploded view were inspected. Existing recessed and same-print multicolor regressions still pass; bridges are confined to insert/window modes.

Every part sliced in PrusaSlicer 2.9.3 using `configs/slicer-check.ini`: 0.4 mm nozzle, 0.2 mm layers, no supports, three perimeters, 20% infill, and a 3 mm brim. Seventeen parts have no reported stability warnings. The seven warning-bearing parts are:

| Part | Warning |
| --- | --- |
| insert-a.carrier, insert-o.carrier, insert-8.carrier | Loose extrusions |
| insert-b.carrier | Low bed adhesion and loose extrusions |
| clearance-010.carrier, clearance-020.carrier | Loose extrusions |
| split-space.shell | Collapsing overhang and loose extrusions |

The blank/recessed/window pairs and split Enter pair are warning-free in this generic check. Insert carriers print on a narrow plate edge and require close inspection of unsupported stem/post paths; support may be needed. Other carriers print roof-side down, which removed the need for their side-oriented stems in the calibration preset. A preliminary side-oriented A/B/O/8 trial produced the same carrier warnings, while their shells were warning-free; preserve this result. No physical support-free claim follows from either result.

Pending physical work: start with the original switch-fit samples, then dry-fit split-blank/window-i and compare the three O assembly clearances. Measure seating, seam width, flushness, full switch travel, glue strength, and stencil/post durability. The flat carrier plate occupies more of the cavity than the original dished underside and needs a fresh housing-clearance test. Test a contrasting carrier for two-tone appearance and a translucent carrier for illumination; the central stem, infill, material, and adhesive may block/attenuate light. Check stabilized Enter/space separately before a full layout. Phase 4 optical behavior, physical fit, and 0.15/0.30 mm print performance have not been validated.

Exports and manifests: `output/split/`. Generic slicer reports/logs/G-code and previews: `work/phase4-validation/`; first orientation trial: `work/phase4-first/`. These files are ignored, and the generic G-code must not be used as printer-ready instructions. Phase 4 is committed with this evidence at the user's request; physical phase-completion gates remain open.

## Phase 5 presets and customization evidence (2026-10-08)

Phase 4 was committed as `483a38b` before this work. Phase 5 adds OSA-inspired and uniform spherical presets, an editable custom profile, CLI profile selection, cylindrical/spherical/flat surfaces, round/chamfered corners, and raised legends. All preset dimensions are project design values, not measurements of commercial keycaps. See [profile guide](profiles.md) for sources, exact parameter semantics, precedence, and usage.

All **44 tests passed in one full regression run**: 26 unit/export tests, 17 rendered-geometry tests, and one existing multicolor slicer integration test. New geometry checks measure spherical curvature on both axes, center depression, vertical roof thickness, raised relief without removed backing, actual chamfered corners, complementary spherical multicolor volumes, grounded split raised shells, and surviving spherical insert posts. Existing MX socket, stabilizer, multicolor, split insertion/clearance, failure-atomic export, and mesh-validation tests still pass. Settings checks cover every preset against all 104 layout keys, custom file paths, row availability, override precedence, and invalid combinations.

Both new presets were exported through the actual helper in four isolated 26-key batches per preset, then consolidated into `output/ansi104-osa/` and `output/ansi104-uniform/`. **All 208 STLs** passed closed edges, winding, positive volume, single-body connectedness, bed placement, and actual width checks; configuration/profile/SCAD source hashes were verified. Batch/per-key overrides remain active: spacebar stays flat and vertical numpad keys retain their explicit height and tilt. These exports establish digital compatibility, not physical row feel, commercial profile accuracy, or switch clearance.

`configs/customization.json` exported 11 keys as 13 STLs (nine individual caps, one aligned multicolor pair, one separate window pair). `configs/profiles/custom-example.json` also exported a blank through the same helper. All 14 sample STLs passed mesh checks with no OpenSCAD warnings. The sample batch's actual assembled geometry was visually inspected in a rendered reference image.

Generic slicing used PrusaSlicer 2.9.3, 0.4 mm nozzle, 0.2 mm layers, three perimeters, 20% infill, supports off, and a 3 mm outer brim. All 12 customization slicing jobs succeeded. `row-3`, `row-5`, `raised`, and `flat` report **collapsing overhang** warnings. The other eight jobs, including the combined multicolor object and both separate window parts, are warning-free. The multicolor O has extrusion for both materials; calculated legend deposition exceeds half of its mesh volume. The separate custom-profile blank also slices without warnings. None of this establishes actual print quality.

Ten additional representative layout samples sliced successfully:

| Preset | Key | Stability warning |
| --- | --- | --- |
| osa-like | escape | None |
| osa-like | a | Collapsing overhang |
| osa-like | enter, space | Collapsing overhang and loose extrusions |
| osa-like | num-enter | Low bed adhesion |
| uniform-spherical | escape, a | None |
| uniform-spherical | enter | Loose extrusions |
| uniform-spherical | space | Collapsing overhang and loose extrusions |
| uniform-spherical | num-enter | Low bed adhesion |

Only these ten layout samples were sliced for Phase 5; do not treat the complete 208-key exports as fully slicer-validated sets. The new presets were not checked at 0.15/0.30 mm layers. Resolve warnings with the actual machine/material profile and inspect supports and fragile paths before printing. Raised legends may affect finger feel; new profiles also need neighboring-key clearance, full travel, stabilizer, and light-transmission checks as applicable.

Development note: a dense radial spherical cutter was slow and produced a degenerate triangle in an initial row trial. It was replaced with a compact, even-grid spherical height-field cutter. All final samples, full-layout exports, and the regression run above use that final cutter. Early interrupted exports are not validation evidence. The inner and outer cutter surfaces remain identical apart from the vertical roof offset.

Final sample exports: `output/customization/` and `output/custom-example/`. Full-layout validation batches: `work/phase5-full-final/`. Generic slicing reports/logs/G-code: `work/phase5-slicer/` and `work/phase5-layout-slicer/`; full regression log: `work/phase5-regression.log`. Generated files remain ignored. Physical calibration and exact preset fidelity remain pending; Phase 6 UI work is the next software phase. No printer-ready G-code is packaged.


## Phase 6 interface evidence (2026-10-08)

Phase 5 was committed as `fd0dc93`. The interface uses Python's existing Tkinter toolkit (Python 3.13.5 / Tk 8.6.15 verified on Windows), the shared configuration resolver, the original OpenSCAD model, and the CLI exporter. No geometry, preset dimensions, or slicing settings changed. See [UI guide](ui.md) for launch and usage.

All **55 tests passed in one full regression run** with KEYCAP_UI_TESTS, KEYCAP_RENDER_TESTS, and KEYCAP_SLICER_TESTS enabled: the previous 44 tests plus seven document/helper tests and four actual Tk interaction/integration tests. The additions cover mixed selections and unchanged-field preservation, invalid-edit recovery without lost selection, preset switching, save/load in another directory, relative profile paths, atomic save failures, duplicate IDs and key counts, persistent input snapshots, and background error/control recovery. A raised key was previewed and exported through the actual UI actions, inspected by the existing mesh validator, and protected against an accidental overwrite on a second export. Error details reached the UI log, with the prior STL unchanged.

Additional integration checks generated assembled/body/legend previews and exported the multicolor O pair, then generated assembled/shell/carrier previews and exported the split window O pair through the same job helpers. All four exported STLs passed the normal exporter checks. An actual generated multicolor preview was inspected. The window's widget dimensions were checked at the default size; form tabs scroll when resized, and preview images fit their pane. These are programmatic interaction/layout checks, not a claim of manual usability testing across desktop environments.

Final full regression log: `work/phase6-regression.log`. Additional preview inputs/PNGs: `work/phase6-integration/`; paired outputs: `output/ui-phase6-multicolor/` and `output/ui-phase6-split/`. Actual interface job snapshots and previews persist under ignored `work/ui/<job-id>/`, including the exact copied profile/configuration used for export. All generated evidence remains ignored.

Phase 6 adds no physical validation and does not resolve earlier overhang/adhesion warnings. The PNG preview is not a toolpath or mesh check. Filament assignment, slicing with the actual machine/material profile, support decisions, MX/stabilizer fit, full travel, and assembly/light-transmission tests remain user calibration work. All six planned software phases are implemented; those physical completion gates remain open.
