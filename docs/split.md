# Separate shells, carriers, and shine-through windows

Phase 4 supplies a two-piece assembly for single-material printers: an outer shell and a carrier containing the switch/stabilizer sockets. Print them separately, dry fit them, and glue them together. Physical assembly, switch travel, strength, and light transmission are still unverified.

## Generate and preview

From the repository folder:

```powershell
python scripts/export.py --config configs/split.json --dry-run
# All 12 calibration definitions: 24 printable STLs.
python scripts/export.py --config configs/split.json
# Start with an ordinary split shell and a backed window.
python scripts/export.py --config configs/split.json --keys split-blank window-i --output output/split-start
# Three per-side clearance values: 0.10, 0.15, and 0.20 mm.
python scripts/export.py --config configs/split.json --keys clearance-010 insert-o clearance-020 --output output/assembly-fit
# Common upright coordinates for assembly inspection, not automatic print placement.
python scripts/export.py --config configs/split.json --keys insert-o --orientation upright --output output/split-reference
```

Each key exports `<id>.shell.stl`, `<id>.carrier.stl`, render logs, and `<id>.assembly.scad`. Open the assembly SCAD file beside its two STLs for a colored assembly reference. It reverses the independent print transforms. The manifest records the resolved settings and source hashes.

**Print the two STLs as separate objects.** They do not use the aligned multicolor workflow from Phase 2. With the default `front` orientation, the shell rests on its front face; an insert carrier rests on its flat front plate edge, while a plain/recessed/window carrier rests roof-side down with sockets facing up. The latter starts on its seating rim; inspect the small first-layer transition across the glue gap. `upright` keeps assembly coordinates and may require reorientation/support for printing. Never generate print instructions from the assembly preview as though it were a single printed part.

For direct OpenSCAD use, set `construction="split"`, choose a supported legend mode, and select `part="shell"`, `part="carrier"`, or `part="assembled"`. Use `orientation="upright"` for the assembly view. The existing `construction="single"` default preserves the Phase 1-3 geometry and same-print multicolor workflow.

## Modes and materials

| Split legend mode | Geometry and intended use |
| --- | --- |
| `blank` / `recessed` | Solid shell roof, separate socket carrier. Recessed legends retain their usual backing. |
| `insert` | Carrier includes straight legend posts, ending flush with the curved typing face. Use a contrasting opaque carrier for two-tone keys, or a translucent carrier for filled shine-through legends. |
| `window` | Through-cut/stenciled shell with a continuous carrier behind it. Use a translucent carrier for recessed shine-through windows; an opaque contrasting carrier gives recessed color. |

Material transparency is a printing choice, not encoded in STL. A backed window is not an open hole through the assembled cap. The switch mount remains part of the carrier and can attenuate illumination; LED position, filament translucency, infill, glue, and carrier thickness need physical optical tests. This phase does not model an LED or promise uniform illumination.

## Seat, fit, and glue

The carrier slides straight **up along the cap's original Z axis through its underside**. Its rear-right corner is clipped by 2 mm to match a keyed pocket. The pocket widens toward the open bottom, and the insert posts have straight walls with no barbs or undercuts. Do not rotate the carrier to force it into the seat.

`roof` is the minimum vertical shell thickness above a planar seat in split construction. The seat height is `height - dish_depth - abs(tan(top_tilt))*actual_top_depth/2 - roof`. A 0.8 mm perimeter rim on the carrier contacts that seat and fixes its height. The remaining upper plate face has the specified axial glue gap. This flat interface changes internal clearance compared with the original dished underside; full switch/stabilizer travel must be checked again.

| Setting | Baseline | Meaning |
| --- | ---: | --- |
| `assembly_clearance` | 0.15 mm | **Per-side XY** clearance around the keyed carrier and inset legend posts. Calibration variants use 0.10/0.20 mm. |
| `glue_gap` | 0.10 mm | Axial gap between the plate face and shell ceiling, outside the seating rim. Allowed 0-0.30 mm. |
| `carrier_thickness` | 1.0 mm | Continuous backing plate thickness. Allowed 0.8-2.0 mm; socket clearance guards may reject larger values. |
| `socket_fit` | +0.10 mm | Total addition to switch cross dimensions; independent of assembly clearance. |
| `stabilizer_fit` | +0.10 mm | Total addition to auxiliary cross dimensions; also independent. |

A positive clearance means a fine seam surrounds flush inserts; this is a glue-fit approximation of doubleshot construction. The parts have real clearance instead of sharing a material boundary. The plate and roof provide bonding surfaces; keep glue out of sockets, visible seams, seating stops, and light windows. Use an adhesive compatible with the chosen plastics, following its instructions. No glue formulation or joint strength has been calibrated.

## Letter islands and stencil bridges

Only `insert` and `window` modes use the optional stencil grid. `bridge_width=0` disables it; otherwise `bridge_width` sets full-height horizontal/vertical bars across the text, with `bridge_pitch` spacing. The supplied island samples use 0.8 mm bars at 2.4 mm pitch. Full-height bars keep the shell's enclosed islands connected and allow the carrier posts to slide past them from below. They visibly interrupt the legend, as shown in the assembly preview.

Ordinary recessed and same-print multicolor legends do not gain bridges. The `window-i` sample demonstrates a through-cut glyph with bridges disabled. An unbridged O produces a disconnected shell and is rejected by the exporter, with an instruction to adjust the stencil. Other fonts/glyphs can need different settings. Excessive clearance or bridges can erase an insert or window. A completely erased insert is rejected; window shell exports are compared with a blank shell and rejected when no cutout remains (within 0.0001 mm3 mesh-volume precision). This adds a blank-shell render for window exports. Partial loss and slicer loss still require inspection. Keep the glyph inside the carrier bonding rim; the preset uses 4 mm font size for single-glyph insert/window samples.

## Calibration batch and current evidence

The batch includes blank/recessed shells, A/B/O/8 inserts, bridged O and unbridged I windows, two additional O clearances, a stabilized Enter, and a flat 6.25u spacebar. All 24 parts pass closed-mesh, winding, connected-component, volume, and print-bed checks. Geometric tests cover flush posts, continuous window backing, independent socket fit, grounded orientations, and insertion clearance. The complete set was sliced in PrusaSlicer 2.9.3 with a generic 0.4 mm nozzle / 0.2 mm layer profile, no supports, and a 3 mm brim.

- 17 parts have no reported stability warnings, including both parts of blank/recessed/window samples and split Enter.
- All six insert carriers report loose extrusions; the B carrier also reports low bed adhesion.
- The spacebar shell reports collapsing overhang and loose extrusions. Its carrier has no reported stability warnings.

These are calibration prototypes. Inspect warning locations, fine post toolpaths, and first layers using the actual printer/material profile. Support may be necessary for the insert carriers and spacebar shell. A brim can address adhesion but cannot fix unsupported extrusions. No Phase 4 part has been physically printed; 0.15/0.30 mm layers have not been checked for these assemblies.

Start with the original MX fit samples, then `split-blank` and `window-i`. Dry fit before applying glue, confirm the keyed seat and full switch return, and check for roof/housing interference. Compare all three O clearances next, then print and glue a contrasting insert or translucent window. Record assembly force, flushness, seam width, bond strength, readability, illumination, and full travel. Recheck the stabilized Enter and spacebar separately. See [calibration notes](calibration.md) for the pending physical results.

Exports also include `<key>.shell.3mf` and `<key>.carrier.3mf`, each with explicit millimeter units and the same independent print orientation as its STL. Open each separately for printing; these are not a same-print multicolor assembly. The `.assembly.scad` remains a reference view.
