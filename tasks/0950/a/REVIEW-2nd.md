# Review of task 0950a – A film from nothing (second AI, GPT-6, 29 Dec 2026)

## In short

**Verdict — faults, follow-up needed.** Main at `4f787dd94`, Linux, Blender 5.2.3 LTS, four CPU cores.
Save under the final name before starting the queue. Otherwise a retry can ignore all completed frames.
A queued still moved one cable end 1.56 m. Check that shot against **Render image**.
For printing, hide the moving cylinder by hand. The automatic omission failed for two subassemblies.
The queue made three stills and a five-second film. The video took 18 min 47 s on CPU.
Reopening and updating the arm kept the project’s colours, movement, cameras, labels and music setting.

## Faults, worst first

Paths below start in `fresing_render/`. The numbered steps at the end give the settings.

1. **Render again starts over after the first save.** Start the video unsaved. Save as Film in the same output folder, close, reopen, **Stop after this frame**, **Render again**. Eight PNGs finished. Same job ID, size and identical `fingerprint.txt`, yet the log says “Rendering picture 1 of 126”. The first eight remain in the folder starting with `test_cylinder_a`. The retry spends the time again in one starting with `Film`. `blender/queue.py:218–225,1715,2971–2979,3124–3148` derives the folder from the current name before checking for old frames. See the promise in `docs/guide/120-queue.md:75–83`.

2. **The scale model includes a cylinder fixed to the base.** After step 16, hide the second cylinder and the telescopic one. Limit the arm to −5° through 0°. Leave just its joint ticked for printing. Make once, then **Cylinders > Set-up > Select parts**, **Hide** and Make to another folder. Both files have one hinge. The first includes the tube and rod in the base, nine source parts printed versus seven. BASE.stl measures 13.38 versus 5.95 mm in Z. `blender/print_model.py:106–119,192–200` skips the names of two assembly containers, missing their six parts. The guide says the cylinder is left out (`060-import.md:444–445`).

3. **Current view moves the end of the cable.** Repeat steps 8–12 with **Lies ahead** 12 m. Select the first tracks model, add **Top** on Selection and cut to it at 0 s instead of riding. At frame 100 compare **Render image** with **7 Render queue > Current view**. In the 192 × 108 PNGs the dark cable starts at column 68 versus 48 on row 57 (count from zero). At render start its end was at X 14.448 versus 16.009 m. All three background repeats gave column 48. The queued shot clears the animation, then solves a stationary cable from the current pose (`blender/queue.py:2843–2853`, `states.py:930–949`, `paths_ground.py:580–610`). Even with **Lies ahead** 0, the original frame 100 lost 1.46 m off the buried end. Its camera and chassis matched. See `120-queue.md:51–54`.

4. **The file check accepts flattened triangles.** Repeat step 16 with defaults. Two runs gave byte-identical Blue arm.stl. Read with `core/print_files.read_stl` and `read_3mf`. Count triangles with two equal corner positions. Two of 1,630 in the STL (zero-based 264 and 266), four in the 3MF arm (260, 261, 264, 266). `sound` returns false but `print.json` reports no errors. `core/print_model.py:849–870` uses `print_files.check`. Its edge check discards repeated indices and misses different indices at one position (`core/print_files.py:150–164,173–190`). A slicer may need to repair these.

## Smaller points

5. **A hidden machine gets print instructions.** Step 16 shows 28 parts, all from the arm. The hidden slide has zero parts in the print job, yet the result says both “made for 20 mm of travel” and “fixed in the pose shown – nothing is left of what it moves”. `blender/print_model.py:58–64,236–248` takes joints from the entire project. `core/print_model.py:331–337` then finds an empty body.
6. **Put selected in counts twice.** Step 2 says “8 parts put in Blue arm”. The group has four meshes. **Back to the rules** says four, then assigning again says eight. `blender/ops_main.py:363–370` counts the selected children again under the selected parent.
7. **Two missing directions.** `docs/guide/090-motion/060-cables.md:395–404` suggests sliding the machine. Selecting its top row and **Add slide joint** gives “The whole model cannot be a moving part” (`blender/joints.py:2437`). Step 6 gives the selection that worked. `110-animation/150-queue-time-test.md:4` starts Size at 960 × 540. **Very small (480 × 270)** works for the whole film (`blender/ui_motion.py:1374`, `props.py:2899`).

## Done when, line by line

- One project from public STEP files to stills, film and print files. Steps 1–17 and 20 give the route. Steps 18–19 are repeat checks.
- Guide and button names followed. Step 6 needed trial and error. The two missing directions are in point 7.
- Close and reopen, keep rendering, then Update. The running job continued. Retrying it wasted frames (point 1). The sampled movement survived Update (step 18).
- Waits and messages checked in the logs. The first status took just over ten seconds. Point 5 gives the contradictory instructions.
- Findings and repeat steps above, limits below, then one fix row per point and the timed checklist.

## What I could not check

I ran the registered operators in Blender’s Python module with the PC queue and its separate renderer. I supplied selections, pin coordinates and the ground cable picker's clicks directly. The first save used Blender’s save operator because its file browser requires a window. No Windows, GPU, physical printing, mouse targeting or visible progress bars. The first queue took 10.11 s from launch to its first renderer status (`queue.json` and `status.json` start times). I could not tell whether the window looked stuck. Later frames had progress messages. No private inputs, models or pictures added.

## Fix rows

| # | Title | Files | Size |
|---|---|---|---|
| 1 | Find completed frames by job across a first save | `blender/queue.py`, `core/queue_store.py` | M |
| 2 | Omit the parts inside a moving cylinder's assemblies | `blender/print_model.py` | S |
| 3 | Keep the built cable at the queued frame | `blender/ops_motion.py`, `blender/queue.py`, `blender/paths_ground.py` | M |
| 4 | Check triangle corners after writing both formats | `core/print_files.py`, `core/print_model.py`, `core/print_pieces.py` | M |
| 5 | Leave hidden joints out of the print notes | `blender/print_model.py`, `blender/ops_print_model.py` | S |
| 6 | Count each selected part once | `blender/ops_main.py` | S |
| 7 | Show the slide selection and smallest video size | `090-motion/060-cables.md`, `110-animation/150-queue-time-test.md` under `docs/guide/` | S |

## Steps and times

Operator wall times in seconds, including view-layer updates. Reading, choosing and typing excluded. Use a fresh output folder, Z up, Normal, default paint. Files are in `tests/data/`. Keep the examples separate in one project.

| # | Clicks and result | Seconds |
|---|---|---:|
| 1 | **1 Import > Import STEP…** → `test_cylinder_a.step`, Continue. Switch Workspace to **All functions**. | 2.18 |
| 2 | **2 Structure** select ARM.ASM. **3 Looks > +** Blue arm, **Put selected in**, Paint satin, RAL 5010. Later **Sort parts into groups** kept all four blue, 70 parts in 25 groups. | 0.02 + 0.03 |
| 3 | **4 Motion > Joints > Add rotate joint** on ARM.ASM, pivot ARM.PIN (+Y). **Cylinders > Add selected** on the first CYL.BARREL and CYL.ROD, **Add cylinder**, BASE.PIN then ARM.ROD.PIN. | 0.03 + 0.03 |
| 4 | Import `test_chains.step`. Unlock its top row, **Place > Move by** +11,000 mm X. **Tracks and belts > Make a track** on each block. **Machines on track sets > Set up a tracked machine…**, DECK, **Use clicked**, **Set it up**. Two sets, 64 links each. | 1.46 + 0.55 |
| 5 | Import the same file again. On the second copy **Make a digging chain**, HEAD WHEEL then NOSE WHEEL, Enter. 63 links. | 0.05 + 0.16 |
| 6 | Import `test_ground_cables.step`. Unlock and move −12,000 mm X. Select CARRIER.ASM, GUIDE.ASM and OVERHEAD.ASM together. **Add slide joint**, +X. | 1.49 + 0.05 |
| 7 | **Fresing > Surroundings maker… > Outdoor > Ground area > Beach…**. No dunes or bars, width 80, sea 100, land 50, along 120 m. Hard track, plants and coast beyond off. **Make beach** gives sea and explains the increase to 88 m. | 1.78 |
| 8 | **Cables and paths > From / into the ground**. Power, 100 mm, **Cable from the ground…**, first wheel at Y +1.04 m, Enter, guide top and foot. Set **Depth > Typed** 0.8 m. | 0.72 to add |
| 9 | **5 Scene & Render** custom 384 × 216, Draft. Camera **Selection**, carrier **3/4 hero, high**, arm model **Front**. With Front active, **Saved scenes > +** Stand. | 0.05 |
| 10 | **6 Animation > +**, Stand, 25 fps, hold 0. **Move joint** arm to −5° over 0–2 s, slide to 2,000 mm over 2–5 s. **Camera > Ride along**, CARRIER.ASM, **Use selected**, high seat camera over 2–5 s. | 0.02 |
| 11 | **Build & play**, then **Check for clashes**. The guide foot is 0.98 m high relative to the buried cable. Six cable/arm intervals and two rod-pin contacts. Only one cylinder was rigged. | 1.16 + 6.96 |
| 12 | **Add a label** on ARM and ARM.ROD.PIN. Label the steps Raise arm and Lay cable. **Finishing > Captions from the step labels**, **Music under the video**, a local six-second WAV chord. | <0.01 for labels |
| 13 | **7 Render queue > Current view** at frames 1, 40, 100. Add **Animation**, MP4 Draft 480 × 270. **Start queue**, accept clashes for this test. Three distinct 192 × 108 PNGs finished 15.03, 19.75 and 24.73 s after launch. | 0.14 + 0.57 |
| 14 | **Save As** Film, close the process, open Film in a fresh process. Video continued. **Stop after this frame**, **Render again** (point 1). | 0.87 save, 3.10 open, 0.57 retry |
| 15 | Stop again. The 5 s end includes both endpoints, 126 frames. Set slide and ride to **2.96 s** each for exactly 125. Build, check again, save, Render again. | 1.74 + 7.13 + 0.61 + 0.55 |
| 16 | While the queue runs, **Update to new revision…** on the arm → `test_cylinder_b.step` (27 kept, lamp added), Build. Select the model top row, **Show only**, **File > Model for 3D printing…** 1 ∶ 100, H2S, **Make**. Three STLs, one plate, gap test and sheet. Default arm printed stiff, reason given. | 7.45 + 1.90 + 0.55 + 8.78 |
| 17 | Repeat Make in a fresh folder. Compare with the limited arm in point 2, cylinder shown then hidden. | 8.70, 6.57, 4.72 |
| 18 | Extra motion check from the save. Slide MACHINE.ASM +1 m and **Add a Run motor step** on the other copy's chain at 1.5 m/s, both 0–2 s. Build, update the arm, Build. At frames 1, 26, 51, 80 and 125 the two tracks, chain, deck and head wheel agreed within 0.002 mm. In the first film so did the arm, rod pin, barrel, rod, chassis and cable. Camera matrices agreed. | 3.20 + 5.23 + 3.91 |
| 19 | Repeat frame 100 from above as in point 3. Compare Render image and the queue's still renderer. | 5.28 + 6.50 |
| 20 | Let the queue from step 15 finish. Decode the MP4. 125 H.264 frames at 25 fps, 480 × 270, 5.000 s. Frame 25 shows the blue arm, Arm and Pin labels and Raise arm. Frames 82 and 122 show the carrier with Lay cable fading by the end. AAC lasts 5.013 s, with the three test tones near 440, 554 and 659 Hz. | 1,126.57 from launch to Done, overlaps steps 16–19 |
