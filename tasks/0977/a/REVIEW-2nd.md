# Review of task 0977a – The way through (second AI, GPT-6, 29 Dec 2026)

**Verdict after 0952 — the queued first picture, the cable pose and PC queue retry now pass.**
A short film check still calculates labels over the full length. The cable guide needs the slide selection.
The revised arm kept its movement and printed with a working hinge in the file.

## Recheck after 0952 landed during the lesson review

On `4bc365a2a` (0.2.722) I repeated the three stills. Frame 1 matched the original direct render at every RGB pixel (192 × 108). At frame 100 the new queue path `states.show_film_frame` kept both cable ends at 27.047 and −24.200 m. The PC queue retry under First reused both completed frames. Each had the same inode in both folders, whereas the old run had four distinct inodes. The old folder stays by design. Both 0952 tests for a new name and cable in the ground passed. I did not repeat the separate background retry or the whole film. The full-length label call remains at `queue.py:3236`.

## Original run on `61f97f6c1`

1. **Fixed in 0952 — Current view opened the ground too soon.** Steps 1–5 below. At frame 1 the view and **Render image** show grass. **7 Render queue > Current view** shows the cut and chain. Of 20,736 pixels, 1,072 differ by over 40 in at least one RGB channel. At (8,90) from top left, grass (176,176,106) becomes earth (79,62,47). In the reopened file, applying the queue's saved scene and returning to frame 1 took the measured opening from 0 to 11 m. Under `fresing_render/blender/`, `queue.py:2843–2853` calls `states.py:930` which clears the film. Without it `ground_cut.py:550–554` uses the Open slider (100%). `tests/test_ground_cut_queue.py` compares the last **animation** picture, missing the first **still**.

2. **An 11-frame check works out labels for all 500 frames.** After step 8 add step 10's cable model at Y +20 m on the existing terrain. Build, save, reopen, tick **From – to** 2.00–2.44 s and queue the animation. 11 pictures (51–61), then “Working out where the labels go” 26 times (start plus every 20 frames). Last PNG at 63.33 s, first encoder frame at 116.86 s. `queue.py:3211–3218` passes the whole length to `callouts.py:357–365`, which sets every frame before the queue discards 489. A short check gets slower as the full film grows.

## 0950a recheck, by original number

- **1 failed then, PC retry now passes.** Use step 10's slide alone over 0.4 s. Start unsaved. Save as First after picture 1, **Stop after this frame**, **Render again**. In both the background and PC queues, two completed pictures stayed under test_ground_cables. First got all 11, same job ID, byte-identical fingerprint and first PNG. See `queue.py:218–225,1715,2974–2981,3127`. This and 3 belong to 0952.
- **2, 4, 5 passed together.** After Update, four exclusions of three parts each (both tubes and rods). Luff was the only printed joint. No hidden slide instructions. Read back 3,612 triangles in three STLs, the same count in the plate and 4,798 in the gap test. Zero repeated corners in any triangle.
- **3 failed then, now passes.** Frame 100 in step 10. The cable ends' X coordinates changed from 27.047 and −24.200 m to 28.511 and −22.737 m after the queue's saved scene was applied. No warning.
- **6 passed.** Selecting the cylinder model's ARM.ASM with all children gave “4 parts put in Blue arm”. Four manual assignments remained after sorting and Update.
- **7 half done.** `docs/guide/110-animation/150-queue-time-test.md:4` now lists Very small. `090-motion/060-cables.md:403` still leaves the slide selection out. The model row gave “The whole model cannot be a moving part”. See step 10.

## 4 January checklist

Operator seconds on four Linux CPU cores with other checks running. Excludes reading, picking and typing. Draft imports, Z up, All functions. Plain files in `tests/data/`. For 4 January save first and choose an empty output folder.

1. **1 Import > Import STEP…** → `test_ground_cut.step` (9.18 s). **4 Motion > Joints > Add slide joint** on TRENCHER.ASM along +X. Add rotate joint on BOOM.ASM about the boom pin, +Y. Leave it down.
2. Hide CHAIN, BOOM, CABLE GUIDE and CABLE 1–3 while making an 80 × 60 m terrain under the tracks, then show them. **Look into the ground > Digs** → CHAIN, **Cut the ground open**, **Length** 11 m, **Depth line to** → CABLE 1.
3. **6 Animation** at 25 fps, end hold 0. **Move joint** 7,000 mm linear over 19.96 s. **Add step > Cut the ground** from 0 to 100%, start 1.66 s, duration 6.65 s. Steps 1 after import through 3 took 19.45 s together.
4. **5 Scene & Render** → Front, 32 mm, camera at (−1.2, −11.9, 4.9) m looking at (2.5, 0, −0.45) m. Draft, Custom size 384 × 216 (0.03 s). **Build & play** (0.96 s). Expect 500 pictures including both ends. **Check for clashes** gave none (36.94 s on reopening).
5. **7 Render queue > Current view** at 1, 251 and 500 (0.77, 1.33, 0.95 s). Opening should measure 0, 11, 11 m. **Animation** → Very small, Draft, MP4. Save (1.29 s), **Start queue** (0.98 s). Three different 192 × 108 PNGs after 21.42, 31.80 and 41.46 s. Direct first picture took 11.66 s.
6. Reopen Film while rendering (1.78 s). Stop the built animation, turn off the cut. Import `test_chains.step`, move +15,000 mm X (0.57 s cached). **Make a track** on each TRACK BLOCK, **Set up a tracked machine…** on DECK (0.88 s). **Make a digging chain** on HEAD WHEEL then NOSE WHEEL (0.42 s).
7. Import `test_cylinder_a.step` (0.24 s cached). Expand this model's ARM.ASM (the chains file has another). **3 Looks > +** Blue arm, **Put selected in**, RAL 5010, **Sort parts into groups** (0.11 s). **Add rotate joint** at ARM.PIN +Y, −5° to 0°. **Add cylinder** for each matching CYL.BARREL and CYL.ROD between BASE.PIN and ARM.ROD.PIN (0.36 s).
8. Move arm model −14,000 mm X. **Add a label** Pin on ARM.ROD.PIN. Label the drive Trench, enable captions and music with a local WAV. Move arm to −5° over 0–2 s. **Camera > Ride along** on TRENCHER.ASM from 2 s for 17.96 s. Turn the cut back on (0.61 s). Build (4.62 s), save. **Update to new revision…** → `test_cylinder_b.step` (27 kept, lamp added, 5.37 s including prior save), Build again (3.88 s). Save and reopen both versions. At 1, 26, 51, 251 and 500 the pin box corners and two camera points agreed within 0.002 mm. Label, caption switch and music path survived.
9. Stop animation. Show only the cylinder model and hide its telescope (1.24 s including save). **File > Model for 3D printing…** 1 ∶ 100, **Make** (5.22 s). Expect three pieces on one bed and one moving joint.
10. Separate cable check. Import `test_ground_cables.step` (2.15 s). Select CARRIER.ASM, GUIDE.ASM and OVERHEAD.ASM together, **Add slide joint** +X (0.05 s). **Surroundings maker > Beach…** along 120 m, sea 100 m, slope 1 in 12, bars 0 (5.71 s). **Cables and paths > Cable from the ground…** power 100 mm, wheel at Y +1.04 m, Enter, guide top then foot. **Depth > Typed** 0.8 m, **Lies ahead** 12 m (1.40 s). Top camera, slide 2,000 mm from 2 to 5 s, Build (2.05 s). The guide foot warning said 0.88 m high.
11. In a fresh project repeat step 10's cable setup on the three quadrants at Y +0.52, 0 and −0.52 m with 120, 60 and 120 mm cables. Import `test_cable_rack.step`, place AT-40 at (3, −11, 0) m. **6 Animation > + > Lift a cable over > Cable, rack, hook, quadrant…**, then **Next cable…** twice. Fetch 4, 3.5, 3.5 s, each lift 5 s. Drive 6 m afterwards. Setup through Build and saves took 116.96 s. The app tests checked handoff, reopen and Stop.
12. Separately import `test_wading.step` (6.98 s). Set up its tracks on HIGH DECK. Make a 120 m beach with 90 m sea, no bars, slope 1 in 12, North Sea force 3. **Drive along a path** from 2.4 m before the waterline for 9.6 m at 1.2 m/s. **Moves the water** on machine, **Moves the ground** on SHARE, Wet sand. Slide TOOL.ASM down 1,350 mm over 2.5 s from 4.4 s (setup 85.35 s). Build (63.01 s), prepare water and soil (146.57 s). End → start → end (2.31 s) reproduced all 50 depths at 100 mm intervals behind the share, deepest 0.852 m.
13. Step 5's queue finished in 602.14 s. Decoded 500 H.264 frames at 25 fps, 20.000 s. Applied captions and a WAV to those frames with the queue encoder (13.15 s), confirmed 440 Hz in 20.010 s of AAC. The separate PC queue piece in fault 2 took 120.68 s and correctly omitted music.

## Scope and limits

- 103 passed in `test_carried.py`, `test_cable_lift_app.py`, `test_wading_app.py` and `test_wading_moved_0963.py`, including 100 poses against fresh clearance checks.
- Main `61f97f6c1`, Blender 5.2.3 through Python. Used operators and example helpers, including direct picks. Saved just before starting the long queue, opened in a second process while the first stayed alive. Checked first save and retry separately. Film used the repository's test scale (48 × 28, piece 120 × 68). No full-size quality or speed claim.
- The cut, tracks, arm, Update, print and later cable piece shared a project. Separate plain setups for beach cable, lift and sea. No Windows, GPU, visible wait indicators, mouse aim, server or physical print. No private inputs or pictures in the review.
- Carried soil has calculations only on this main. 0898b's controls await approval. The guide (`090-motion/087-live-ground.md:46`) correctly limits the live bucket to pushing.
- Codex GPT-6. The brief's Medium assignment was reasonable. The exact picker label and runtime effort were unavailable.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Guard frame 1 of a shut cut against regression | `tests/test_ground_cut_queue.py` | S |
| Name the slide selection in the guide | `docs/guide/090-motion/060-cables.md` | S |
| Track labels only over the requested frames, preserving film time | `blender/queue.py`, `blender/callouts.py`, `tests/test_film_piece.py` | S |
