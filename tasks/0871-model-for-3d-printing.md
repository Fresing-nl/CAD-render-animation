# 0871 – A scale model for the 3D printer

**Who:** worker · **Model:** Opus · effort High (a bad file is only seen after hours of printing) · **Status:** running · **Branch:** the session's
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
6. **The whole model moves** (owner, 23 Dec: the tracks tilt and other parts move too, not just the crane). The joints he ticks stay working joints in the print. **All of these must work, none is an extra:**
   - **Track sets tilt:** each on its own pivot in the middle, forwards and backwards and a little left and right (★ a small ball joint, or a pin with play), loose enough that the sets follow uneven ground by themselves, with stops at their limits. The belts themselves do not have to run.
   - **Crane:** slews, boom up and down, a second boom or knuckle bends, the hook hangs on a thread.
   - **Digging boom with its chain** up and down to any depth and it stays there; **the cable guide** behind it goes along or has its own joint.
   - Any other joint of the model that is ticked. One too small to work at this scale is named, with the smallest scale at which it would.
   - **Read from the app's joints:** turning joint = a hinge or a turntable, sliding joint = a slide; their limits become stops. What is not ticked is fused in the pose shown.
   - **How a hinge is made at small scale:** ★ separate pieces with a bought pin – an M2 screw with nut (its tightness holds the boom in any pose) or a pin cut from 1.75 mm filament or 2 mm rod · printed in place where there is room. The eyes round a hole get thicker than the scale says, so they do not break; say by how much.
   - **It stands by itself:** crane and booms keep the pose they are put in, the track sets move freely, and the model does not tip over with the crane out or the digging boom down.
   - **Gap test first:** one small strip with hinges and gaps from 0.1 to 0.5 mm, about 30 minutes of printing; the owner types the gap that turned well, and all joints use it.
   - Every piece laid down so that its layers do not run across a pin or a thin eye. A list of the bought parts and how to put it together, with pictures.
   - Checked in the numbers: every ticked joint goes through its whole range without its pieces touching, at the chosen gap.
7. **Base plate** with a name, a scale and an own logo, raised or sunk; a stretch of ground with a trench as an option, uneven on one side so that the track sets are seen tilting.
8. **Out:** 3MF (with names and colours per piece) and STL per piece, plus a picture sheet with sizes, weight per material and the order to glue. Check by reading the files again: closed, right size, inside the build space.
9. Progress, Cancel, no longer than 5 minutes for 2,000 parts on the web machine. Memory at 300 mm and 0.15 mm fineness measured.

**An independent tester** (did not write the code): open plates without thickness, a part inside out, two parts that share a face, a wire of 1 mm at 1 : 200, a model of 100,000 parts, a mirrored part, letters in a base plate. Opens the files with a second program (a free slicer without a window, or trimesh) and slices one piece.

**Done when:** an invented tracked machine at 1 : 100 and 1 : 150: with tilting track sets, a digging boom that goes up and down and a crane that slews, lifts and bends, closed, sliced without a warning, pictures in the report · guide "Print your machine", tour stop, PC-check line · one green `[full run]`, `changes/0871.md`, queued.

**For the owner afterwards:** the gap test strip, then one track set with its pivot and the crane, then the big pieces.
