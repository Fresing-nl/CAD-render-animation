# Review 0959a – water, film, printing and wet sand (second AI, GPT-6, 29 Dec 2026)

## In short

**Verdict – faults, follow-up needed.** Print replacement can lose a file. A submerged deck can read 3.3 m clear and a disconnected load can read OK.
A resumed film can mix two versions. On the beach, a wave covers ground that How deep calls dry.
Checked `main` at `6dfc1e0f3` with the registered app in Blender 5.2.3 as a Python module on Linux. Paths start in `fresing_render/`.

## Findings

1. **0935 · Make deletes a user file.** Make Block at 1 : 100. Put `mine.3mf` and `mine.3mf.part` beside its plates. Neither is in `print.json`. Cancel 1 : 200 after the worker exits, before placement. The old set stays. Finish the retry. Only `mine.3mf` survives beside the new set. `core/print_set.py:201–210` deletes by suffix even outside the list.

2. **0935 · A full disk at the last flush still replaces the good set.** Write Block at 1 : 100, then 1 : 200 with `os.fsync` raising `ENOSPC` for BLOCK.stl alone. `core/print_model.py:902` calls `core/print_set.py:118–126`, which ignores the error. The writer reported success. Only 1 : 200 remained. I simulated the flush failure. I did not test physical disk corruption.

3. **0934 · A submerged deck reads 3.3 m clear.** Import `test_wading.step`, run `wading_example.set_up` with 5 s and before = −1.2, sync the shore and read How deep. Use Place to lower HIGH DECK alone by 3.5 m. The line still said 3.3 m clear and no wave in five minutes. Save and reopen. It now says 0.2 m under and contact at 0 m (calculated clearance −0.239 m). `blender/wading_machine.py:169–176,224–227` remembers the deck name but misses its position.

4. **0937 · Moving a load under a wheel leaves its wire marked OK.** On `test_hoist.step` draw Hoist ending on PORTAL as in `tests/test_draw_wire_0851e.py:212`. Use Place to move PUMP UNIT +3 m in X. Add a vertical slide, Keep tight, read status, then Place it back −3 m. Lift 1 m. Status still said OK with 0.00 m payout. Clearing only `route_help`’s cache produced WARN, naming the missed load. `blender/route_help.py:215–225,235–241,272–294` checks the axis but misses the positions used to decide what hangs below the wheel.

5. **0934 × 0842c · “Stays on dry ground” under the wash.** On “A beach” with the tour crane, give `core/wading.py:493–498,528–529` a level 1 × 0.5 m deck 10 cm above the ground at its centre, nine underside points, feet directly below. Step from X = −12 to −7 m every 0.5 m at Y = 73.5 m. All feet are above still water, so no wave is checked. At frame 55 the app’s `waves.at` gives −1.470 m at (−10.5, 73.25), **15 cm above** the underside at −1.624 m.

6. **0937 · The film can change halfway through.** In the PC queue use `test_crane_a.step`, Boom up, six draft PNGs at 32 × 32. Stop after three. In each case below I resumed the same job and compared all six PNGs with a fresh run of the changed scene.

   - Move a visible cube into an existing collection with rendering off. Frames 1–3 kept the cube. Only 4–6 matched the new render. `blender/film_stamp.py:431–434,445–452` records the disabled collection but misses which objects belong to it.
   - Instead, move the cube’s vertices 4 m in X in its active shape key (weight 1), leaving Basis alone. Same split. `blender/film_stamp.py:305–310` reads the key’s weight and name but skips its coordinates.
   - On the crane alone, set Exposure to +2. Simulate a file in use by raising `PermissionError` only when removing frame 2. The queue said it would render all six again. Frame 2 alone kept the old exposure. `blender/queue.py:3386–3393,3160–3161` accepts the new comparison even when deletion fails, then skips the surviving PNG.
   - With a textured board, overwrite a 3,172-byte PNG in place, red to blue. Restore its modification time (older than 3 s). In the PC file check, hold creation time constant to simulate Windows Python 3.13 `st_ctime_ns`. Only 4–6 matched a fresh render. `core/file_marks.py:19–20,79–81` reused the old result when size and both times matched. This was a Windows stand-in on Linux.

7. **0934 × 0842c · Dry dust under a breaking wave.** On the reopened “A beach” scene, frame 55, feed one dry-sand source (0.05 m³, ID 1) at ground level at (−9, 74) m, dust 50%, sight 2 m. The ground was 3 cm above still water but 22 cm under the wave. In the app’s volume, 28% of the view’s summed dust density and 34% of the render’s lay between bed and wave. Both peaks were submerged. `core/soil_air.py:111–119,372` chooses dust by still level and clips only the underwater cloud to the waves.

8. **0937 · Testing another server loses a pending Stop.** With two local `render_farm.Farm` receivers and stand-in workers, end A’s sender after two frames and run `sender.leave`. One stop was pending. Test B’s connection using the same settings file, then A’s. B’s “no such run” emptied the list. A had no stop flag and made all 12 frames and the video. `server/sender.py:93–120,594–602` stores only the run ID.

9. **0937 · Overlap discards good frames.** In the same cube film change only Lead motion → Overlap from 10% to 20%, without applying it. The queue rendered all three again. All three PNGs were byte-identical to the originals. `blender/film_stamp.py:479–492` counts `lead_overlap` even before it is applied (`blender/ops_lead_motions.py:718`).

## Checks against the briefs

- **0842c** – Imported the tour crane and built “A beach”. Sand, gravel and rock gave different shine. Saved at frame 112, reopened and used Lower six times at (−8, 74.5) m, radius 10 m, strength 1. The cut was 3.00 m. The waves changed, 97,196 wet-sand samples changed and the queue rejected the old frames. Heights and all four sand channels matched exactly after both reopens. On a separate five-second “Into the sea” film a 3 m cut also triggered the warning about old wet marks.
