# 0871 – A scale model for the 3D printer

**Who:** worker · **Model:** Opus · effort High (a bad file is only seen after hours of printing) · **Status:** done (24 Dec) · **Branch:** the session's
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

## Report (24 Dec 2026)

File > **Model for 3D printing…** is in the app. The invented tracked machine (`test_print.step`, ten joints) comes out at 1 : 100
and 1 : 150 with every joint working: four track sets tilt, the digging boom and the cable guide go up and down, the crane
slews, lifts and bends, the hook hangs on a thread. Pictures: `tasks/0871/poses.jpg` (two poses of the 1 : 100 model),
`tasks/0871/sheet.jpg` (the picture sheet that comes with the files).

**How it works:** exact solids (no voxels) in a program of its own beside the app, so Blender stays usable, with progress and Cancel.
A hinge is a tongue between two cheeks with a pin (M2 screw ★, 1.75 mm filament, 2 mm rod, or printed in place), a track set a loose
pivot that also leans 3°, a slewing joint a turntable with a screw, a slide a tongue in a slot, a hook two eyes and a thread.
The limits are stops. What is made thicker, left out or too small stands in the window before anything is made.

| Asked | Measured (4-core web machine) |
| --- | --- |
| Every joint through its whole range, gap 0.2 mm | least room 0.187 – 0.200 mm in all nine pinned joints at both scales; the independent tester measured the same with its own code |
| Eyes thicker than the scale | 1 : 100: 5.4 – 7.6 mm, the CAD's own size is enough; 1 : 150: at least 5.2 mm (the scale gives 4.0 – 5.6) |
| Stands by itself | in every pose: 36 mm to spare at 1 : 100, 24 mm at 1 : 150 |
| Closed, sliced without a warning | PrusaSlicer 2.7.2 (no window) and trimesh: every file at both scales, by colour group and by sub-assembly (15 + 15 + 33 + 24 pieces), base plate with trench too |
| 2,000 parts in 5 min | 217 s for a worst case (2,000 parts strewn through each other; 1,207 s before the test), 14 s for an orderly one; 10,000 copies on a deck 48 s |
| Memory at 300 mm | 582 MB, 35 s (1 : 108). There is no fineness in mm: solids are exact, only surfaces are thinned by at most 0.025 mm (0.06 with 1,200 parts and more). The worst case above took 1.5 GB |

**Makers' numbers used.** Bambu Lab H2S 340 × 320 × 340, the strip its maker keeps free left out, layer 0.04 – 0.14 with the 0.2 nozzle: the maker's
[own profile](https://raw.githubusercontent.com/bambulab/BambuStudio/master/resources/profiles/BBL/machine/Bambu%20Lab%20H2S%200.4%20nozzle.json),
[product page](https://bambulab.com/en-gb/h2s), [line width](https://wiki.bambulab.com/en/software/bambu-studio/parameter/line-width) ·
resin: Formlabs [Form 4 design guide](https://formlabs.com/asia/blog/design-guide-form4) and
[specifications](https://formlabs.com/global/support/Design-specifications-for-3D-models-Form-4-generation/) ·
powder: Formlabs [Fuse SLS guide](https://formlabs.com/white-papers/fuse-series-sls-design-guide/),
[HP MJF handbook](https://www.protolabs.com/media/sq1l5it2/hp_mjf_handbook.pdf). The build spaces of the resin and powder printers
are common round sizes, **not** a maker's number.

**The independent tester** (a subagent that did not write the code) found 16 faults while my own tests were green. Mended, each main
one with a test (`tests/test_print_pieces.py`, `test_print_joints.py`): room for a hinge could cut the boom off its own eye without a
word · pieces that touch nothing were not named (now a small bridge, or a line "nothing holds it") · pockets left films of
0.1 mm · two joints on one pin were made into each other · a table that turns only ±30° was refused · control characters in a
name stopped the export · two pieces with one file name on Windows · a 2 mm band in which a piece was neither cut nor laid ·
crumbs inside a file · corners that fall together in an STL's 32 bits · text on a plate too small for it · the CAD's pin
missing at a joint that stays stiff · and the speed above. What held: 100,000 parts under 2 mm (5 s), open plates, a part inside
out, a mirrored one, shared faces, a 1 mm wire at 1 : 200, letters in the base plate.

**Not tried, and only you can:** Bambu Studio itself (the 3MF was built after the maker's own reader and opens in PrusaSlicer
and trimesh with names and colours) · a real print: every gap and pin comes from numbers, not from plastic · the Windows app by
hand (GitHub runs the PC-check line there).

**Left open**
- Films under 0.3 mm stay on 10 – 40 mm² of a few pieces (the digging chain at 1 : 150 the most); the printer may leave them open there.
- The crane's knuckle runs against its own boom at −80°, as in the CAD: the sheet says so.
- Hoses, cables and cylinders between two parts that move are left out: a print cannot make them follow.
- The belts do not run (as asked), and colours come out as one filament each.
- A model where everything runs through everything comes out in few pieces: what cannot be put in is printed in one.

**For you, in this order:** 1. "Gap test - print this first": type the gap that turned well in the window. 2. One track set with its pivot, and
the crane. 3. The big pieces.

**Runs on GitHub:** four full runs. The first was red: my own – the result window drawn before anything was made,
the guide section in a file of its own, a recorded list – and two not from this task (the workshop generator's time box, the crane
set-up window after a fixed 3 s); the second green (174 jobs, 14.4 min). It also brings the search word "sea waves", whose guide test
turned train 0.2.661 red. **Sent back once** by the train (24 Dec): this task's lines in section 3 of `CLAUDE.md` met other tasks'.
`main` merged, its `CLAUDE.md` taken, the lines moved to `tasks/layout/0871.md`. Third full run 51619845343 (merged code) red: `heavy.web3d_turn`
(Chromium did not start in 30 s; green when run again) and the real-app test `locations`, twice – a real cause, not chance: `liftingmake` leaves its
temporary folder in the settings, and this task's new tests made the planner put it before `locations`. `tools/ci_real_app.py` now gives
`locations` a first start of its own, as `start` has; fourth full run 51628743819 green (175 jobs; 54 min, GitHub was busy). **Subagents:** one (the tester). **Model · effort:** Opus · High, right for this one (new geometry).
