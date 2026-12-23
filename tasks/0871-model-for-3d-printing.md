# 0871 – A scale model for the 3D printer

**Who:** worker · **Model:** Opus · effort High (a bad file is only seen after hours of printing) · **Status:** open – **can start** · **Branch:** the session's
**Started by:** lead, 23 Dec 2026 · **In the app by 2 January 2027.** The rules of 0868 hold.
**Area:** new `core/print_model.py`, `blender/print_model.py`, `ops_print_model.py`, their window; one entry in the File menu beside Export mesh (0395); reads `core/hidden_inside.py`

## Goal

A machine of 10 – 100 m becomes a model of 200 – 300 mm that a printer can make: File > **Model for 3D printing…**

## Do

1. **Size:** longest side in mm, or a scale (1 : 50, 100, 150, 200, own). Shows the size both ways and says what gets too thin at this scale before anything is made.
2. **Printer:** build space and smallest wall. **The first one, and what a new project starts with: Bambu Lab H2S** (the printer for the first job, 23 Dec): 340 × 320 × 340 mm, filament, one nozzle, 0.4 mm standard, 0.2 mm for fine parts. The 3MF must open in Bambu Studio with its pieces, names and colours: check its form against the maker's own files; what could not be tried there, say so. Ready: filament 0.4 mm nozzle, resin, powder (SLS / MJF), own numbers. Use makers' published numbers, with links in the report.
3. **Thin things get thicker:** plates, railings, cables and wires up to the smallest wall, outwards and visibly still themselves. Bolts, holes and gaps under a set size go. Parts hidden inside are left out.
4. **Closed bodies:** each piece is one watertight solid, normals right, no loose crumbs, nothing left out unseen: list what was left out or changed.
5. **Pieces:** ★ by what is on the model (groups or sub-assemblies, for colours and painting) · by build space (cuts with pins and holes, a gap to choose, 0.2 mm at first) · all in one. Each piece turned with its best flat side down.
6. **What moves:** chosen joints print as separate pieces with a pin, so that a boom can be set by hand. The pose is the one shown in the view.
7. **Base plate** with a name, a scale and an own logo, raised or sunk; a stretch of ground with a trench as an option.
8. **Out:** 3MF (with names and colours per piece) and STL per piece, plus a picture sheet with sizes, weight per material and the order to glue. Check by reading the files again: closed, right size, inside the build space.
9. Progress, Cancel, no longer than 5 minutes for 2,000 parts on the web machine. Memory at 300 mm and 0.15 mm fineness measured.

**An independent tester** (did not write the code): open plates without thickness, a part inside out, two parts that share a face, a wire of 1 mm at 1 : 200, a model of 100,000 parts, a mirrored part, letters in a base plate. Opens the files with a second program (a free slicer without a window, or trimesh) and slices one piece.

**Done when:** an invented tracked machine at 1 : 100 and 1 : 150: closed, sliced without a warning, pictures in the report · guide "Print your machine", tour stop, PC-check line · one green `[full run]`, `changes/0871.md`, queued.

**For the owner afterwards:** one small piece printed before the big ones.
