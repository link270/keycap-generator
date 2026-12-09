# Keycap Generator implementation plan

Build a configurable OpenSCAD generator that produces printable keycaps, starting with a small calibration batch and expanding to a complete keyboard set. Prioritize usable switch fit, readable legends, and support-free FDM printing. This checklist tracks implementation separately from slicer and physical validation.

## Current status

- [x] Create the project folder and initialize local Git on main.
- [x] Add README, project instructions, and Git housekeeping files.
- [x] Record the implementation phases and agreed constraints.
- [x] Create a private GitHub repository and configure origin.
- [x] Implement Phase 1 geometry/export and generate the calibration batch.
- [x] Run software, mesh, and automated slicer checks.
- [x] Implement Phase 2 aligned multicolor parts and verify five paired samples.
- [x] Implement Phase 3 rows, text, and provisional ANSI 104; export and slice the full set.
- [x] Implement Phase 4 separate shells/carriers, flush inserts, and backed stencil windows; export and slice 12 pairs.
- [x] Implement Phase 5 presets, custom profile selection, spherical/chamfered geometry, and raised legends.
- [x] Implement Phase 6 Tkinter editing, configuration persistence, OpenSCAD previews, and background exports.
- [x] Add a standalone 17-key ANSI numpad preset for the desktop UI and CLI.
- [ ] Physically print and validate switch fit, travel, and print quality.

As of 2026-10-08, all six software phases are implemented. Phase 6 adds a small Tkinter interface using the existing JSON resolver, OpenSCAD geometry, and CLI exporter. All 55 tests pass, including actual Tk preview/export jobs and the existing geometry/slicer regressions. Physical validation remains pending for every phase; software checks do not close physical completion gates. Phase 5 is committed locally as `fd0dc93`; Phase 6 is committed with this documentation at the user's request. No push has been requested.

## Post-review fixes (2026-10-08)

- Export publication now backs up all affected existing files before installing new ones, restores them on handled write failures, and retains a recovery folder if rollback also fails. This does not promise crash/power-loss atomicity; export to each destination from one process at a time.
- Output folders update incrementally. Selected keys replace their own records and retire only manifest-tracked obsolete files; other keys retain their files and per-key provenance. Older manifests inherit their original batch provenance. Untracked unrelated files remain untouched. Use a fresh folder for a replacement collection.
- Window shell exports compare against a blank-shell render to reject completely erased stencil windows. Partial glyph loss, slicer loss, and physical readability still need inspection.
- Validation: all 63 tests pass with render, slicer, and Tk UI checks enabled (177.487 seconds). Eight new regressions cover incremental updates, retired split references, protected outputs, publication/rollback failures, an actual Windows exclusive file lock, manifest path safety, and vanished/visible windows in both orientations. No physical print claims changed.

## Millimeter 3MF packaging (2026-10-08)

- CLI and UI exports automatically include 3MF files alongside STLs: one per single/multicolor key, and separate shell/carrier packages for split printing. Multicolor packages preserve shared coordinates and name body/legend with suggested filament slots 1/2. No printer/process profiles or G-code are embedded.
- All geometry was already modeled in millimeters. 3MF and manifests now declare units explicitly; STL cannot. Decline slicer inches-conversion guesses for small legends. No geometry scaling was introduced.
- `scripts/package_3mf.py` uses stdlib ZIP/XML and preserves binary STL coordinates and per-part indexed topology. It writes Prusa-compatible volume metadata; its Application compatibility marker is required for Bambu's importer routing. See docs/multicolor.md for primary source references. Do not replace it with an unverified generic component hierarchy: slicers differ in whether they treat components as separate objects.
- Packaging participates in staging, rollback, file protection, and incremental cleanup; old manifests without packages remain supported. Source hashes include the exporter and packaging implementation.
- Validation: all 69 tests pass with render, slicer, and Tk UI checks enabled (177.753 seconds). Production packages for all five multicolor glyphs pass one-object/two-part import, part-name/filament preservation, unchanged dimensions, zero mesh repairs, and both-material toolpaths. A 1 mm single-part round-trip and actual split shell/carrier export pass. Test coverage includes package failure rollback and protected package paths. PrusaSlicer 2.9.3 is installed; Bambu Studio is not installed, so its actual import/slicing remains a user check despite source compatibility review. Physical tests remain pending. This addition is committed with this documentation at the user's request.

## Decisions to preserve

- Target a 0.4 mm nozzle. Start at 0.2 mm layer height; test 0.15 and 0.3 mm later rather than promising the full range immediately.
- Prefer the actual front face flat on the bed. Derive orientation from that face's slope and translate the result onto the bed. Small flat contact areas, chamfers, and internal slopes are acceptable if key feel, spacing, strength, and full switch travel remain functional.
- Treat support-free printing as a measured goal. Inspect internal roofs, horizontal mount openings, bridging, contact area, and seams. A brim may help adhesion but does not solve unsupported geometry.
- Start with a configurable Cherry MX-style cross mount. Separate nominal interface dimensions from measured printing compensation; avoid one global scale factor that also changes the outside of the cap.
- Start with one Cherry-like sculpted profile. This is a proposed initial preset, not a claim of exact commercial geometry. Record reliable dimensions or measurements before claiming fidelity. Phase 5 adds approximate OSA-inspired and uniform spherical presets; no commercial dimensional fidelity is claimed.
- User-selected provisional layout: conventional ANSI 104, 6.25u spacebar, seven 1.25u bottom modifiers, and Cherry-style cross stabilizers. Nominal spacings are documented in docs/ansi104.md; actual hardware dimensions and fit still need confirmation before printing the full set.
- Standard recessed legends and flush multicolor legends should not require visible stencil bridges. Retain sufficient backing beneath recesses and support letter islands through the cap/carrier where needed.
- Prefer translucent inserts or backing for shine-through. Keep open cutouts optional, with bridges where necessary; do not default to fully open holes.
- Keep the OpenSCAD geometry usable without the UI. Use a small Python export helper and one consistent configuration format for both batch and later UI use.

## Minimal implementation structure

Create these files only as their phase needs them:

- `scad/keycap.scad`: the public parameter entry point and part selection. Split shell, mount, and legend helpers only when that improves clarity.
- `configs/`: JSON definitions for calibration batches, profile presets, and eventually keyboard layouts. Use millimeters for geometry and key units for layout widths, with an explicit conversion.
- `scripts/export.py`: validate configuration, resolve settings, invoke OpenSCAD, and export selected keys/parts into `output/`.
- `scripts/ui.py` and `scripts/ui_model.py`: Tkinter editor plus transactional document/job helpers; reuse the exporter and geometry.
- `docs/calibration.md`: print settings, configuration identifiers, measured fit, failures, photos when useful, and resulting decisions.

Resolve settings in one order: defaults, profile/row, batch or layout, then per-key overrides. A key definition should identify its key, row, width, legend, legend mode, and mount settings. Add split assembly and insert options when implemented. Reject unsupported settings instead of silently substituting a different mode.

## Phase 1  Geometry and a basic calibration batch

- [x] Establish coordinates, row numbering, units, provisional dimensions and sources; record OpenSCAD 2021.01 and the user's printer/material targets in docs/calibration.md.
- [ ] Record the exact printer/material/slicer profile and switch used for the first physical test.
- [x] Build a hollow 1u shell with a dished top, tunable wall/roof thickness, and independently adjustable cross socket; verify exported geometry.
- [ ] Verify actual switch housing clearance and full travel on hardware.
- [x] Add blank/recessed single-character legends with font, size, position, and depth controls; guard backing and test surface-following recess depth.
- [x] Add front-face-down and upright export orientations. Test actual front contact area, triangulate the tapered shell, and make the mount flush with the skirt. All nine models slice without stability warnings using no supports and a 3 mm brim; physical support-free printing remains pending.
- [x] Implement the Python exporter with configuration validation, explicit executable selection, key filtering, safe filenames, protected outputs, render failure handling, mesh checks, and export manifests.
- [x] Generate nine models: blank, three socket-fit variants, A/B/O/8, and a small exclamation mark. Validate all meshes and run automated generic slicing checks.
- [ ] Slice and physically print the batch at 0.2 mm layers. Record insertion/removal fit, mount strength, full travel, legend readability, surface quality, and any required supports.

Completion: export succeeds, slicer inspection is documented, and at least one baseline is physically usable. Related Phase 2 work can proceed while awaiting prints, but untested fit must remain labeled provisional.

## Phase 2  Flush multicolor legends

- [x] Derive complementary body and legend volumes from the same geometry so the legend follows the dished surface without protruding or leaving unintended gaps.
- [x] Export body and legend as aligned STL parts using the same origin and print transform. Do not center or arrange each part independently.
- [x] Verify one-object/two-part import and material assignment using PrusaSlicer 2.9.3 CLI through an indexed AMF test fixture and 3MF round-trip. GUI import on the actual machine profile remains a user check. STL itself carries no filament/color assignment; production 3MF packaging has since been added; see the packaging handoff above.
- [x] Test A/B/O/8 and small punctuation in geometry and generic slicing. Bodies remain connected through backing; both exclamation-mark components produce legend toolpaths. Physical strength remains unverified.
- [x] Set the multicolor batch to 1.2 mm legend depth / 2.0 mm roof after the 0.6 mm layer lost fine detail in slicing. Keep Phase 1 defaults unchanged.
- [ ] Print representative multicolor samples and record both quality and material-change cost. Keep same-print material boundaries separate from assembly clearances for independently printed parts.

Completion: a slicer-recognized multicolor key has a flush legend and prints successfully with the chosen baseline settings.

## Phase 3  Rows and a complete keyboard set

- [x] Extend the initial profile to all required rows, wide modifiers, and the spacebar. Encode explicit row assignments and key widths rather than guessing them from legends.
- [x] Add tunable stabilizer mounts using documented nominal 23.8/100 mm spacing. Render and measure a stabilized modifier, vertical numpad key, and spacebar before full digital export.
- [ ] Physically validate a stabilized modifier and spacebar before a full print run. Digital exports are provisional and available for inspection ahead of this physical gate.
- [x] Support selecting keys by identifier, batches, and the complete layout. Include ordinary text legends and a deliberate approach for symbols/font coverage.
- [x] Generate all 104 configured keys; check counts, filenames, mesh validity, dimensions, and bed placement. Slice every key at 0.2 mm; 18 have documented warnings. Verify four multicolor text pairs and geometry alignment on Enter.
- [x] Slice Escape, Backspace, spacebar, and numpad Enter at 0.15 and 0.3 mm; warnings persist on the challenging shapes. These endpoints are not physically tested.
- [ ] Physically verify row samples, neighboring-key clearance, wide-key travel, stabilizer fit, and spacebar warping. Test 0.15 and 0.3 mm layers on representative challenging samples.

Completion: the selected layout exports completely, with a documented usable profile and explicit limits on physically validated keys/settings.

## Phase 4  Separate shell and carrier and shine through

- [x] Split the shell from a keyed, socket-bearing carrier. Add a straight underside insertion path, 0.15 mm per-side clearance, 0.10 mm axial glue allowance, a 1 mm backing plate, and perimeter seating stops/bonding surfaces.
- [x] Export independently oriented shell/carrier STLs plus an assembly SCAD reference that reverses their print transforms. Insert carriers print on a plate edge; other carriers print roof-side down; shells remain front-down.
- [x] Add flush carrier posts and continuous window backing. Full-height optional stencil bridges retain shell islands without undercuts. Test modeled insertion clearance and flush curved surfaces; actual fit/damage checks remain physical work.
- [x] Provide independent 0.10/0.15/0.20 mm assembly clearance samples while holding switch fit fixed.
- [ ] Physically calibrate assembly clearance, adhesive, opaque two-color assemblies, and translucent inserts/windows. Check light attenuation at the central stem and recheck switch housing clearance with the lower flat carrier plate.
- [x] Offer through-cut shell windows with optional stencil bridges and solid carrier backing. Reject disconnected islands and erased inserts. Standard recessed/multicolor geometry remains bridge-free.
- [ ] Physically verify island strength, insert readability, light transmission, and support needs; no fully open hole through the assembled cap is supplied.

Completion: separately printed parts assemble repeatably, retain full key function, and produce a useful two-tone or shine-through sample.

## Phase 5  Presets and user customization

- [x] Add OSA-inspired and uniform spherical profiles, with all numeric dimensions clearly labeled project design values rather than commercial measurements. Record primary conceptual references and the remaining fidelity limitation.
- [x] Expose row height/tilt, cylindrical/spherical/flat dishes, wall/roof thickness, round/chamfered corners, legend settings, and supported MX mount adjustments through the existing configuration path.
- [x] Support CLI preset/custom-profile selection, preserve per-key appearance overrides, and add raised surface-following legends. Supply a mixed calibration batch and an editable custom profile.
- [x] Validate unsupported shapes, raised relief, spherical depth, and keyed-seat corner limits alongside existing wall/backing/mount guards. Run rendered geometry regressions and full-layout exports. Do not add alternate switch connections without a concrete target and fit test.

Completion: presets and custom settings share the same generation path; invalid combinations produce errors. Software implementation is complete. Preset fidelity, physical fit, readability, and support-free print quality remain unverified. See [profile guide](profiles.md) and [calibration evidence](calibration.md).

## Phase 6  Small Python interface

- [x] Build a Tkinter UI for selecting/duplicating/removing keys, presets/custom profiles, legends, material modes, shape, and calibrated fit values. All supported parameters have controls; mixed selections apply only changed fields.
- [x] Reuse the JSON resolver and existing CLI exporter. Generate PNG previews through the actual OpenSCAD model, with assembled/individual-part and upright/print-orientation views.
- [x] Support atomic configuration Save as, loading, relative profile references, unsaved-change protection, background progress/logs, actionable render errors, and export destination/replacement controls.
- [x] Verify document transactions and persistence, actual Tk interactions, real preview/export jobs, protected-output failure recovery, and separate multicolor/split integration cases. Run all 55 regressions successfully.

Completion: common configuration and export tasks work without hand-editing JSON. Launch `python scripts/ui.py`; see [UI guide](ui.md). Python 3.13.5 / Tk 8.6.15 and OpenSCAD 2021.01 were exercised on Windows. Other desktop environments remain untested. The initial UI has no cancellation; it keeps editing disabled and waits for active jobs before closing. Physical print validation remains outstanding.

## Validation and handoff practice

For each meaningful change, record which checks actually passed: configuration validation, OpenSCAD render/export, mesh/slicer inspection, or physical print. Use small regression batches for changed geometry, with a full configured-set export after layout-wide changes. Never treat a successful render as evidence of switch fit or support-free printing.

Record configuration, OpenSCAD version, font, printer, material, nozzle, layer height, slicer, orientation, and relevant measurements for physical tests. Set minimum strokes, walls, overhang limits, and clearances from those results; do not assume a nominal 0.4 mm nozzle guarantees every 0.4 mm feature is printable. Keep generated exports in ignored directories and reusable configurations and calibration evidence in Git. Avoid bundling third-party fonts or geometry without checking their licenses.

At the end of a work session, update completed checkboxes, decisions that changed, evidence, remaining blockers, and the next concrete action. Preserve failed calibration results that explain why a setting was rejected.

## Handoff notes

- Numpad preset: `configs/numpad.json` contains the 17 numpad keys from `configs/ansi104.json`, including the 2u zero and vertical 2u plus and Enter. Verified that the desktop preset picker loads all 17 keys and their resolved settings match ANSI 104. The CLI exported 17 mesh-checked STLs and 17 millimeter 3MFs to `output/numpad/`. This export has yet to be sliced or physically printed. The original ANSI slicing warnings for these definitions are recorded in docs/calibration.md.
- OpenSCAD 2026.11-RC1 produced STL topology errors for six ANSI numpad keys with its default Manifold backend. The exporter retries failed mesh checks with CGAL for one-piece caps, then checks the replacement mesh before publishing. The render logs record each retry. Paired part exports use their original shared backend. The test run with Tk controls enabled passed 49 tests with 21 opt-in integration checks skipped.
- Current phase: all six software phases and millimeter 3MF packaging are implemented; all 69 tests pass. Prior export/window fixes are committed as c4aca61. The 3MF addition is committed with this documentation at the user's request. Physical calibration pending. See docs/calibration.md for settings, trial history, and measured-result template.
- Next action: slice and physically print blank plus fit-000/010/020 on the selected machine/material. Start with fit-020, compare fit and full travel, then print the recessed samples. Import a multicolor pair using docs/multicolor.md, inspect both filament paths, and print A plus the small exclamation mark. Recheck clearance with the thicker multicolor roof. Then test a stabilized modifier, spacebar, representative rows, and vertical numpad keys using docs/ansi104.md. Resolve overhang/adhesion warnings on the actual machine profile before a full print run; a 5 mm brim cleared the generic numpad Enter adhesion warning. For Phase 4 start with split-blank/window-i, then the three O assembly clearances; dry fit before gluing. Inspect insert carrier and spacebar warnings, then check flushness, full travel, joint strength, and light transmission. See docs/split.md. Record results before declaring any baseline calibrated.
- Hardware targets: Prusa MK3S+ or Bambu Lab P1S, PLA or PETG, and standard MX-style cross switches. Exact machine/material profile and switch model remain to be recorded for each physical run. Other printers/materials can use the STL/configuration workflow with their own calibration.
- Verification: all 55 tests pass: the previous 44 plus seven document/helper tests and four Tk interaction/integration tests. Real raised-key preview/export and multicolor/split helper integration checks passed. See docs/ui.md and docs/calibration.md. Phase 5's 11-key batch exports 13 STLs; its 12 slicer jobs complete, with collapsing-overhang warnings on row-3, row-5, raised, and flat. The custom-profile blank exports and slices without warnings. Full-layout preset evidence is recorded in docs/calibration.md. Earlier phases retain their documented warnings and physical gates.
- Scope limits: all presets are approximate; rectangular ANSI sizes, a flat spacebar, and ASCII legends. No secondary shifted legends, tactile homing marks, Unicode icons, ISO Enter or alternate switch families. The UI has static OpenSCAD previews, no slicing/material assignment, and no job cancellation. Split assemblies support blank/recessed/raised/insert/window modes; same-print multicolor remains separate. Multicolor parts share one print transform; never independently ground the legend. Production 3MF geometry packages now accompany STLs; verify suggested filament assignments in the slicer. Direct SCAD use requires explicit height/tilt; Python resolves profile rows.
- Phase 5 handoff: `--profile` accepts a preset name or cwd-relative JSON path. Config-relative profile paths still work. Batch/per-key overrides retain precedence, including the ANSI spacebar/vertical-numpad safeguards. Use `configs/customization.json` and `configs/profiles/custom-example.json`; see docs/profiles.md for the parameter reference. Keep spherical inside/outside cutters identical apart from the roof offset. The keyed split pocket requires corner_radius <= wall. Physical calibration remains the next validation action; all planned software phases are now implemented.
- Phase 6 handoff: launch scripts/ui.py (optionally --config configs/ansi104.json). UI edits create per-key overrides and preserve unedited fields. Save as writes the full configuration, rebasing its external profile reference; job snapshots copy both config/profile into ignored work/ui/<job-id>. Export uses the unchanged CLI rendering/mesh path. Keep Tk widget access on the main thread; queue worker messages. Preview images are illustrative, and actual filament assignment remains in the slicer. Export destination/executable/view/selection are session-only controls.
- Needed before full-set printing: measure actual stabilizers, validate socket fit/full travel, and resolve recorded overhang/adhesion warnings. The user approved ANSI 104 as a provisional preset.
- Repository: local main branch initialized; origin is https://github.com/link270/keycap-generator.git and private visibility was verified. Phase 1 baseline committed locally as `8a622df` at the user's request; Phase 2 committed as `dbadf7b`; Phase 3 committed as `fe9dfc8`; Phase 4 committed as `483a38b`; Phase 5 committed as `fd0dc93`; Phase 6 is committed with this update. No push requested; the remote remains empty.
