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
- [ ] Physically print and validate switch fit, travel, and print quality.

As of 2026-10-08, Phases 1-3 software are implemented. Phase 3 adds 104 single-material keys and four multicolor sample pairs, all exported and sliced. Eighteen full-set keys have slicer stability warnings; support-free printing is unresolved for the new shapes. Physical validation is pending for all phases, so their physical completion gates remain open. Phases 4-6 and the UI are not implemented. Phase 1 is committed locally as `8a622df`; Phase 2 is committed locally as `dbadf7b`; Phase 3 is uncommitted. No push has been requested.

## Decisions to preserve

- Target a 0.4 mm nozzle. Start at 0.2 mm layer height; test 0.15 and 0.3 mm later rather than promising the full range immediately.
- Prefer the actual front face flat on the bed. Derive orientation from that face's slope and translate the result onto the bed. Small flat contact areas, chamfers, and internal slopes are acceptable if key feel, spacing, strength, and full switch travel remain functional.
- Treat support-free printing as a measured goal. Inspect internal roofs, horizontal mount openings, bridging, contact area, and seams. A brim may help adhesion but does not solve unsupported geometry.
- Start with a configurable Cherry MX-style cross mount. Separate nominal interface dimensions from measured printing compensation; avoid one global scale factor that also changes the outside of the cap.
- Start with one Cherry-like sculpted profile. This is a proposed initial preset, not a claim of exact commercial geometry. Record reliable dimensions or measurements before claiming fidelity. OSA and additional presets come later.
- User-selected provisional layout: conventional ANSI 104, 6.25u spacebar, seven 1.25u bottom modifiers, and Cherry-style cross stabilizers. Nominal spacings are documented in docs/ansi104.md; actual hardware dimensions and fit still need confirmation before printing the full set.
- Standard recessed legends and flush multicolor legends should not require visible stencil bridges. Retain sufficient backing beneath recesses and support letter islands through the cap/carrier where needed.
- Prefer translucent inserts or backing for shine-through. Keep open cutouts optional, with bridges where necessary; do not default to fully open holes.
- Keep the OpenSCAD geometry usable without the future UI. Use a small Python export helper and one consistent configuration format for both batch and later UI use.

## Minimal implementation structure

Create these files only as their phase needs them:

- `scad/keycap.scad`: the public parameter entry point and part selection. Split shell, mount, and legend helpers only when that improves clarity.
- `configs/`: JSON definitions for calibration batches, profile presets, and eventually keyboard layouts. Use millimeters for geometry and key units for layout widths, with an explicit conversion.
- `scripts/export.py`: validate configuration, resolve settings, invoke OpenSCAD, and export selected keys/parts into `output/`.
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
- [x] Verify one-object/two-part import and material assignment using PrusaSlicer 2.9.3 CLI through an indexed AMF test fixture and 3MF round-trip. GUI import on the actual machine profile remains a user check. STL itself carries no filament/color assignment; direct 3MF packaging is optional later work.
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

- [ ] Split the outer shell from the internal carrier holding the switch mount. Add locating features, an assembly path, glue allowance, and adequate bonding surfaces.
- [ ] Give each separately printed part its own useful orientation. Preserve a separate assembly view and alignment convention.
- [ ] Add a carrier/backing that supports legend inserts and letter islands through the shell. Verify that parts can actually be inserted into the curved cap without trapping or damaging them.
- [ ] Calibrate assembly clearance independently from switch fit. Test opaque two-color assemblies on a single-material printer and translucent inserts for illumination.
- [ ] Offer through-cut/stencil options where suitable. Keep bridges optional and confined to modes needing them; verify island retention and light transmission.

Completion: separately printed parts assemble repeatably, retain full key function, and produce a useful two-tone or shine-through sample.

## Phase 5  Presets and user customization

- [ ] Add additional profiles, including OSA if dimensions are available, with clearly labeled measured versus approximate presets.
- [ ] Expose row height/tilt, dish shape/depth, wall thickness, corner shape, legend settings, and supported mount adjustments through configuration.
- [ ] Support per-key appearance choices and custom profile definitions. Add raised legends if useful once the core modes are stable.
- [ ] Validate parameter combinations that could cause thin walls, exposed recesses, intersecting mounts, or unprintable features. Add alternate switch connections only against a concrete target and fit test.

Completion: presets and custom settings share the same generation path, with invalid combinations reported clearly.

## Phase 6  Small Python interface

- [ ] Build a minimal UI for selecting keys, profiles, legends, material modes, and calibrated fit settings.
- [ ] Reuse the existing JSON configuration and exporter. Start with OpenSCAD-generated previews instead of building a second geometry engine.
- [ ] Support saving/loading settings, progress, actionable render errors, and export destination selection.

Completion: common configuration and export tasks work without hand-editing files. Choose the UI toolkit when this phase begins.

## Validation and handoff practice

For each meaningful change, record which checks actually passed: configuration validation, OpenSCAD render/export, mesh/slicer inspection, or physical print. Use small regression batches for changed geometry, with a full configured-set export after layout-wide changes. Never treat a successful render as evidence of switch fit or support-free printing.

Record configuration, OpenSCAD version, font, printer, material, nozzle, layer height, slicer, orientation, and relevant measurements for physical tests. Set minimum strokes, walls, overhang limits, and clearances from those results; do not assume a nominal 0.4 mm nozzle guarantees every 0.4 mm feature is printable. Keep generated exports in ignored directories and reusable configurations and calibration evidence in Git. Avoid bundling third-party fonts or geometry without checking their licenses.

At the end of a work session, update completed checkboxes, decisions that changed, evidence, remaining blockers, and the next concrete action. Preserve failed calibration results that explain why a setting was rejected.

## Handoff notes

- Current phase: Phases 1-3 software complete; physical calibration pending. See docs/calibration.md for settings, trial history, and measured-result template.
- Next action: slice and physically print blank plus fit-000/010/020 on the selected machine/material. Start with fit-020, compare fit and full travel, then print the recessed samples. Import a multicolor pair using docs/multicolor.md, inspect both filament paths, and print A plus the small exclamation mark. Recheck clearance with the thicker multicolor roof. Then test a stabilized modifier, spacebar, representative rows, and vertical numpad keys using docs/ansi104.md. Resolve overhang/adhesion warnings on the actual machine profile before a full print run; a 5 mm brim cleared the generic numpad Enter adhesion warning. Record results before declaring any baseline calibrated.
- Hardware targets: Prusa MK3S+ or Bambu Lab P1S, PLA or PETG, and standard MX-style cross switches. Exact machine/material profile and switch model remain to be recorded for each physical run. Other printers/materials can use the STL/configuration workflow with their own calibration.
- Verification: 20 unit tests, 7 actual-render geometry tests, and 1 multipart slicer integration test passed across full and targeted runs. All 104 Phase 3 STLs passed mesh/dimension/bed checks and sliced at 0.2 mm; 18 keys have stability warnings (16 overhang/loose-extrusion, two adhesion). Four new text pairs have both material toolpaths. Earlier nine single-material samples and five pairs retain their documented evidence. No physical prints have been performed.
- Scope limits: one approximate six-row profile; rectangular ANSI sizes, a flat spacebar, and blank/recessed/multicolor ASCII text. No secondary shifted legends, tactile homing marks, Unicode icons, ISO Enter, split inserts, or UI. Multicolor exports share one print transform; never independently ground the legend. No production 3MF exporter yet. Direct SCAD use needs manual row height/tilt; the JSON helper resolves row presets.
- Needed before full-set printing: measure actual stabilizers, validate socket fit/full travel, and resolve recorded overhang/adhesion warnings. The user approved ANSI 104 as a provisional preset.
- Repository: local main branch initialized; origin is https://github.com/link270/keycap-generator.git and private visibility was verified. Phase 1 baseline committed locally as `8a622df` at the user's request; Phase 2 committed as `dbadf7b`; Phase 3 changes are uncommitted. No push requested; the remote remains empty.
