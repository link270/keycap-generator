# Project working notes

- Read docs/IMPLEMENTATION.md before continuing work. It is the source of truth for phase status, printing constraints, decisions, and handoff notes.
- Keep changes small. Use OpenSCAD for geometry and a simple Python helper for batch exports. Add the UI only after the base workflow works.
- Preserve user changes. Check Git status before editing. Do not create commits unless explicitly requested.
- Update the implementation checklist and handoff notes after meaningful work. Separate implemented, exported, slicer-checked, and physically printed results.
- Do not invent profile dimensions, switch/stabilizer specifications, successful print results, or universal fit claims. Record dimensional sources and label approximations.
- Target a 0.4 mm nozzle and initially 0.2 mm layers. Support-free printing is a validation goal, not an assumed property.
- Keep generated models and temporary files in ignored output/work directories. Keep reusable configurations and useful calibration records in version control.
