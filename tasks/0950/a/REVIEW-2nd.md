# Review of task 0950a – A film from nothing (second AI, GPT-6, 29 Dec 2026)

**In progress** on main at `4f787dd94`. One project, separate plain examples from `tests/data`.
I will time the buttons on Linux (four CPU cores), compare the queue with its files and check what survives reopening and a STEP update.

## Faults

**The cylinder ends up on the printed base.** Set up the first cylinder by selecting the two subassemblies as in 4 Motion, update A to B and show only the arm model. Hide the other two cylinders. In 4 Motion limit the arm to −5° through 0°. In File > Model for 3D printing… leave only the arm joint on, 1 : 100, H2S. Make once, then select the cylinder's parts, Hide and Make to a second folder. Both prints have a working hinge in the file. The first includes the tube and rod fixed to the base. Nine source parts printed versus seven. BASE.stl measures 13.38 versus 5.95 mm in Z. The guide says the cylinder is left out (`060-import.md:444–445`). `blender/print_model.py:106–119,192–200` skips the names of two assembly containers, missing their six parts.

**The file check accepts flattened triangles.** After Update, Show only the arm model, leave all cylinders visible and Make at 1 : 100 with defaults. In two runs, identical Blue arm.stl, two of 1,630 triangles with two corners at the same point (zero-based 264 and 266). Four such triangles on the 3MF plate (260, 261, 264, 266). Read with `core/print_files.read_stl` and `read_3mf`, compare each triangle's three positions. `sound` returns false but `print.json` reports no errors. `core/print_model.py:849–870` uses `print_files.check`, which drops triangles with repeated indices in `open_edges` and misses coincident positions with different indices (`core/print_files.py:150–164,173–190`). A slicer may have to repair these. I did not test a printer.

**First save strands finished frames.** Start a video before saving. Save as Film in the same output folder, close, reopen, **Stop after this frame**, then **Render again**. The renderer kept going across close. It stopped with eight good PNGs, then rendered frame 1 again instead of 9. Same job ID, same 480 × 270 Draft, identical `fingerprint.txt` in both folders. The first eight remain on disk. A long render could cost another night.

`fresing_render/blender/queue.py:218–225,1715,2971–2979,3124–3148` names the working folder after the model first, then the saved file. The retry checks only that new folder. The guide promises continuation (`docs/guide/120-queue.md:75–83`). Save under the final name before starting to avoid this.

## Smaller point

- **Put selected in counts the same part twice.** Import `test_cylinder_a.step`, select ARM.ASM as a subassembly, add a group Blue arm in 3 Looks and press **Put selected in**. “8 parts put in Blue arm”, but the group says 4 and only four meshes have that material. Repeated with `select_subassembly` then `group_assign`. `fresing_render/blender/ops_main.py:363–370` counts each selected child again under its selected parent.

## Steps so far

Normal import 2.18 s. Blue arm, RAL 5010, 0.02 s. Rotate on the arm pin 0.026 s. Add barrel and rod, then cylinder on its pins 0.033 s.
Import `test_chains.step` 1.46 s. Place at +11 m X, make two tracks from the blocks (64 links each) and set up from the deck, 0.55 s.
Import the same file again 0.05 s. Make a digging chain on that copy from the head and nose wheels, 0.16 s, 63 links.

Import `test_ground_cables.step` 1.49 s. Move −12 m X, slide the three assemblies together 0.04 s. Make beach with sea 1.78 s. One 100 mm cable over one wheel through the guide 0.72 s.
Two cameras and a saved scene 0.05 s. Build 1.16 s, check 6.96 s (eight clashes). Added two labels, captions and a WAV. Queued three stills at frames 1, 40 and 100 plus a video. Three PNGs made. First save 0.87 s, fresh process opened the file in 3.10 s. Colour, cylinder, all 11 joints, three chains including tracks, cable, beach, cameras, steps, labels and sound setting still there.

Update to `test_cylinder_b.step` 7.45 s while rendering. 27 kept, one new. Build 1.90 s. Across frames 1, 26, 51, 80 and 125, positions of arm, rod pin, barrel, rod, head wheel, chassis and cable changed by under 0.002 mm. Camera matrices agreed. Show only 0.55 s, Make at 1 : 100 8.78 s, repeated 8.70 s. Three STLs, one plate, gap test and sheet.
