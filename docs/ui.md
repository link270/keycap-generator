# Desktop interface

Launch from the project folder with Python 3.10+ and Tkinter:

```powershell
python scripts/ui.py
# Or open the complete layout immediately:
python scripts/ui.py --config configs/ansi104.json
```

OpenSCAD must be installed for previews and exports. The interface tries the same executable discovery as the CLI; use the OpenSCAD Browse button when needed. On Windows, select `openscad.com`. Tkinter normally ships with desktop Python; it was verified here with Python 3.13.5 / Tk 8.6.15. Some Linux installations need their distribution's Tk package. No pip packages or separate rendering engine are required.

## Typical workflow

1. Load a preset batch or open an existing configuration. The initial batch is `calibration`. Choose `ansi104` for the complete provisional layout or `numpad` for its 17 numpad keys.
2. Choose a profile preset or use **Custom profile** to open a profile JSON file. Profile changes preserve batch/per-key overrides, including the ANSI spacebar and vertical numpad safeguards.
3. Select keys in the list. Use Ctrl/Shift for several keys, or **Select all** for the whole configuration.
4. Edit settings in the Key & legend, Shape, Switch fit, and Assembly tabs. Each tab scrolls if the window is small. Only changed fields apply to selected keys; fields with differing values display `<mixed>`.
5. Choose **Apply edits**, or select another key to apply pending edits automatically. Invalid edits keep the old selection and the pending values so you can correct them. **Reset pending edits** discards only the unapplied form changes; it does not remove existing per-key overrides.
6. Generate a preview of the first selected key. Choose assembled geometry or an available individual part. Upright preview shows the assembled reference; uncheck it to use the key's configured print orientation. Changing settings, selection, or preview controls invalidates the old image.
7. Use **Save as** to save the whole configuration, including every key, to JSON. Profiles remain external JSON references, rebased relative to the saved configuration when possible. Keep a custom profile alongside the saved file when transferring it to another machine. Unsaved changes are protected when opening another configuration or closing the window.
8. Choose an export destination and click **Export selected keys**. The exporter automatically includes millimeter 3MF files alongside STL fallbacks; no additional UI setting is needed. The progress indicator and log update while rendering in the background. Existing output is protected unless the replacement checkbox is selected. Replacement occurs only after the exporter finishes rendering all requested parts successfully. Selected keys update incrementally: other keys and their manifest records remain, while the selected keys' previously tracked obsolete parts/logs/assembly references are retired.

**Duplicate** copies one selected key under a new safe ID. **Remove selected** removes keys from the configuration without deleting already exported files; at least one key must remain. Changes are reversible by reopening the previous saved configuration.

Saving and exporting are separate actions. You can export unsaved edits, but save the configuration to keep it as an editable project. Export destination, executable choice, selection, replacement checkbox, and preview view are session controls; they are not saved into the geometry configuration. Selection does not remove other keys when saving.

## Material modes and fit

The interface uses the same validator and configuration rules as the CLI. It does not silently change related dimensions when you choose a mode:

- For blank, recessed, or raised caps, choose the corresponding legend mode. Raised height defaults to 0.6 mm.
- For same-print multicolor, use single construction. The existing multicolor preset supplies the tested 1.2 mm legend depth and 2.0 mm roof. When changing another batch manually, set both fields for that baseline. Open the exported `<key>.3mf`: it keeps body/legend as one object with two named parts and explicit millimeter units. Verify actual filament assignments in your slicer. For STL fallback, import the pair together as parts and decline inches conversion.
- For separately printed inserts or backed windows, use split construction. Begin with the split preset, which includes the smaller legend and stencil bridges needed for enclosed islands. Print shell and carrier separately; the generated assembly SCAD is a reference only.
- Fit compensation remains independent of the keycap shape. The interface labels and saves socket, stabilizer, and assembly settings, but does not establish that a fit has been physically calibrated. Use the original 0/.1/.2 mm MX fit samples first.

See [profile settings](profiles.md), [multicolor instructions](multicolor.md), and [split assembly instructions](split.md) for dimensions and printing details. All profiles remain approximate. Slicer warnings and physical calibration gates from earlier phases still apply.

## Progress, errors, and limits

Preview and export run outside the UI thread. Editing is disabled during a job, and closing waits for that job to finish. This first interface does not include cancellation. Individual OpenSCAD previews/renders have a 180-second timeout; full batches can take longer. Render progress identifies the current key/part rather than predicting a percentage or remaining time.

The log retains exporter diagnostics, including the offending key, invalid setting, unavailable executable, or protected output filename. For an output conflict, choose a different folder or deliberately enable replacement. Rendering failures leave prior exports intact. Publication failures restore prior exports; if recovery is also blocked, the log identifies retained backups to restore manually. See the [export behavior and recovery notes](../README.md#run-it). Save failures keep the existing configuration intact.

Every job saves its configuration and profile snapshot under ignored `work/ui/<job-id>/`; export manifests hash these persistent inputs. Preview PNGs live there too. These snapshots make unsaved exports auditable and are not auto-deleted. Saving a configuration does not copy a profile; job snapshots do.

OpenSCAD-generated PNG previews are illustrative. They are not mesh validation, a slicer preview, a material assignment, or evidence of physical printability. Export still performs the existing mesh checks. This UI does not change the model, presets, or printing baseline.

## Validation

The Phase 6 tests cover round-trip configuration saving in a different directory, profile references, retained per-key overrides, mixed selection, invalid-edit recovery, duplication/removal, failed-save preservation, stable job snapshots, background error recovery, real OpenSCAD preview/export through the Tk interface, and protected-output failures. Additional integration checks preview and export multicolor and split parts through the same job helpers. See [calibration notes](calibration.md) for final results and remaining physical work.

```powershell
$env:KEYCAP_UI_TESTS = '1'
$env:KEYCAP_RENDER_TESTS = '1'
$env:KEYCAP_SLICER_TESTS = '1'
python -m unittest discover -s tests -v
```

Tk tests require a desktop display. The remaining unit tests run without launching the interface.
