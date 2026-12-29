# Review 0959a – water, film, printing and wet sand (second AI, GPT-6, 29 Dec 2026)

## In short

**Verdict – faults, follow-up needed.** Print replacement can delete a user file. A submerged deck read 3.3 m clear. A wire that missed its load read OK.
A resumed film can mix two versions. On the beach, waves covered ground that How deep called dry.
I ran the registered app in Blender 5.2.3 as a Python module on Linux, `main` at `6dfc1e0f3`, with follow-up checks at `4045c1c90`. Paths start in `fresing_render/`.

## Findings

1. **0935 · Make deletes files it did not create.** Use Block at 1 : 100, output “Block for 3D printing”.

   - Start with only `slicer.3mf` and an unrelated `print.json` containing `{"files":["slicer.3mf"]}`. Make deleted the slicer project. `core/print_set.py:32–39,75–88,201–210` accepts any files list as an old set.
   - Beside a genuine set put `mine.3mf` and `mine.3mf.part`. Cancel 1 : 200 after the worker exits, before placement. The old set stays. Finish the retry → only `mine.3mf` survives. Line 209 deletes by suffix even outside the list.

2. **0935 · A full disk at the last flush still replaces the good set.** Write Block at 1 : 100, then 1 : 200. Simulate `ENOSPC` from `os.fsync` for BLOCK.stl alone. The writer reported success and only 1 : 200 remained. `core/print_model.py:902` calls `core/print_set.py:118–126`, which ignores the error.

3. **0934 · Submerged deck reads clear.** With `test_wading.step`, `wading_example.set_up` (5 s, before −1.2), sync the shore. Read How deep. Use Place to lower HIGH DECK alone by 3.5 m. Still 3.3 m clear and no wave in five minutes. Save and reopen → 0.2 m under, contact at 0 m (clearance −0.239 m). `blender/wading_machine.py:169–176,224–227` checks the deck name but misses its position.

4. **0937 · Misplaced wire still OK.** Draw Hoist ending on PORTAL (`tests/test_draw_wire_0851e.py:212`). Place PUMP UNIT +3 m in X. Add a vertical slide, Keep tight, read status, then Place it back −3 m. Lift 1 m → OK, 0.00 m payout. Clearing only `route_help`’s cache gave WARN and named the missed load. `blender/route_help.py:215–225,235–241,272–294` checks the axis but misses the positions.

5. **0934 × 0842c · “Stays on dry ground” under the wash.** On “A beach” with the tour crane, give `core/wading.py:493–498,528–529` a level 1 × 0.5 m deck 10 cm above the ground at its centre, nine underside points, feet directly below. Step from X = −12 to −7 m every 0.5 m at Y = 73.5 m. All feet are above still water, so no wave is checked. At frame 55 the app’s `waves.at` gives −1.470 m at (−10.5, 73.25), **15 cm above** the underside at −1.624 m.

6. **0937 · Old and new pictures in one film.** In the PC queue use `test_crane_a.step`, Boom up, six draft PNGs at 32 × 32. Stop after three, change one thing, resume and compare with a fresh render.

   - Move a visible cube into an existing collection with rendering off. Frames 1–3 kept the cube. Only 4–6 matched. `blender/film_stamp.py:431–434,445–452` records the disabled collection but misses membership.
   - Instead, move the cube’s vertices 4 m in X in its active shape key (weight 1), leaving Basis alone. Same split. Lines 305–310 skip key coordinates.
   - Set Exposure to +2. Raise `PermissionError` only when removing frame 2. The queue announced six new frames but frame 2 kept the old exposure. `blender/queue.py:3386–3393,3160–3161` saves the new comparison even after failed deletion.
   - Overwrite a board’s 3,172-byte PNG in place, red to blue. Restore its modification time (older than 3 s). Hold `st_ctime_ns` constant to simulate Windows Python 3.13 creation time. Only 4–6 matched. `core/file_marks.py:19–20,79–81` reused the old result.

7. **0934 × 0842c · Dry dust under a breaking wave.** On the beach in finding 5, at frame 55 feed one dry-sand source (0.05 m³, ID 1) at ground level at (−9, 74) m, dust 50%, sight 2 m. The ground was 3 cm above still water but 22 cm under the wave. Between bed and wave I measured 28% of summed dust density in the view grid and 34% in the render grid. Both peaks were submerged. `core/soil_air.py:111–119,372` chooses dust by still level and clips only the underwater cloud to the waves.

8. **0937 · Testing another server loses a pending Stop.** With two local `render_farm.Farm` receivers and stand-in workers, end A’s sender after two frames and run `sender.leave`. One stop was pending. Test B then A using the same settings file. B’s “no such run” emptied the list. A had no stop flag and made all 12 frames and the video. `server/sender.py:93–120,594–602` stores only the run ID.

9. **0937 · Overlap discards good frames.** In the cube film, change only Lead motion → Overlap from 10% to 20% without applying it. The queue remade three byte-identical PNGs. `blender/film_stamp.py:479–492` counts `lead_overlap` before Order by stages is pressed (`blender/ops_lead_motions.py:718`).

10. **0935 · Cancel can say the old set is in place when its folder is missing.** Simulate interruption just after the first rename (`core/print_set.py:156`). Start Make again, then cancel. “The last one is as it was”, but the whole set was still under `~old-…`. The app waits until placement to recover the folder (lines 138–142). `blender/print_model.py:548–550` trusts the plan. `tests/test_print_set.py:127–138` calls recovery itself.

## Checks against the briefs

All 264 selected tests passed across two runs. The sandbox blocked the local receiver in the combined run (263 passed). All nine server tests passed with loopback access.

- **0935** – The late cancel, other project, scale warning, moving guide and five cables on the four-track machine passed, including the 1 : 100 print job.
- **0934** – The pitched underside, ground change, selective track sinking, short dip, first contact, rotating wet mark and separate deep and dry sources passed. The 0934 report measures frame cost and checks both clouds in the view grid. It also covers the extra fix for widely spaced sources.
- **0842c** – Tour crane, “A beach”, saved at frame 112. Reopen, Lower six times at (−8, 74.5) m, radius 10 m, strength 1. The cut was 3.00 m. Waves and 97,196 wet-sand samples changed. Heights and all four channels survived both reopens exactly. Two unchanged renders of frame 1 matched pixel for pixel. The cut changed both picture and queue comparison. A separate 3 m cut in “Into the sea” triggered the old wet marks warning. The dry hill, sand, gravel and rock checks passed. The tour, guide and extra coast beyond the tiles are present.
- **0937** – The longer-arm clash, wire axis, ground cut, image changes, same-server Stop and numbered names passed. With 500 external 3840 × 2160 JPEGs of 4.99 MB each, the queue comparison took 0.63 s first, 0.09–0.11 s warm on four Linux cores. A separate run during a render took 1.38 s first. The 0937 report covers the slower packed images.

## What I could not check

No Windows, physical slicer, real disk failure, GPU or manual viewport comparison. I simulated file refusal and Windows timestamps. The dust source and low deck were controlled inputs on the app’s actual shore. I did not repeat the long approval clips or the packed-image timing. I found no private equipment in the reviewed changes.

## Fix rows

| # | Title | Files | Size |
| --- | --- | --- | --- |
| 1–2, 10 | Verify print ownership, handle flush failures and restore before Make | `core/print_set.py`, `blender/print_model.py` | M |
| 3 | Recheck clearance after moving the deck | `blender/wading_machine.py` | S |
| 4 | Refresh wire status when the load moves | `blender/route_help.py` | S |
| 5, 7 | Count the wash for deck contact and dry dust | `core/wading.py`, `core/soil_air.py`, `blender/soil_air.py` | M |
| 6, 9 | Compare collection membership, shape keys and image contents, skip unapplied Overlap | `blender/film_stamp.py`, `core/file_marks.py` | M |
| 6 | Stop a retry if stale frames cannot be removed | `blender/queue.py` | S |
| 8 | Keep pending stops per server and user | `server/sender.py`, `blender/server_link.py` | S |
