# Review 0959a – water, film, printing and wet sand (second AI, GPT-6, 29 Dec 2026)

**Verdict** – follow-up needed. Tested main `6dfc1e0f3` with the registered app in Blender 5.2.3 on Linux.

## Findings

1. **0935 · Make deletes an unrelated file.** Make Block at 1 : 100. Put `mine.3mf` and `mine.3mf.part` beside its plates. Neither is in `print.json`. Cancel the 1 : 200 job after its worker exits, before the app places it. The 1 : 100 set stays. Make again and let it finish. The 1 : 200 set and `mine.3mf` are there, but `mine.3mf.part` is gone from both folders. `core/print_set.py:201–210` deletes by suffix even for files outside the list.

2. **0935 · A full disk at the last flush still replaces the good set.** Write Block at 1 : 100, then 1 : 200 with `os.fsync` raising `ENOSPC` for BLOCK.stl alone. `core/print_model.py:902` calls `core/print_set.py:118–126`, which ignores the error. Make reported success. Only 1 : 200 remained. This proves loss of the fallback, not actual corruption on disk.

3. **0934 · The drive keeps an old clearance.** Import `test_wading.step`, run `wading_example.set_up` with 5 s and before = −1.2, sync the shore and read How deep. Lower HIGH DECK alone by 3 m in world Z and update the view layer. The panel still said 3.3 m. A fresh calculation gave 0.261 m and saving and reopening showed 0.3 m. `blender/wading_machine.py:169–176,224–227` checks the deck’s name but misses its position relative to the machine.

4. **0937 · The film can change halfway through.** In the PC queue use `test_crane_a.step`, Boom up, six draft PNGs at 32 × 32. Stop after three. In each case below I resumed the same job and compared all six PNGs with a fresh run of the changed scene.

- Move a visible cube into an existing collection with rendering off. Frames 1–3 kept the cube. Only 4–6 matched the new render. `blender/film_stamp.py:431–434,445–452` records the disabled collection but misses which objects belong to it.
- Instead, move the cube’s vertices 4 m in X in its active shape key (weight 1), leaving Basis alone. Same split. `blender/film_stamp.py:305–310` reads the key’s weight and name but skips its coordinates.
- On the crane alone, set Exposure to +2. Simulate a file in use by raising `PermissionError` only when removing frame 2. The queue said it would render all six again. Frame 2 alone kept the old exposure. `blender/queue.py:3386–3393,3160–3162` accepts the new comparison even when deletion fails, then skips the surviving PNG.

5. **0934 × 0842c · Dry dust under a breaking wave.** On the reopened “A beach” scene, frame 55, feed one dry-sand source (0.05 m³, ID 1) at ground level at (−9, 74) m, dust 50%, sight 2 m. The ground was 3 cm above still water but 22 cm under the wave. In the app’s volume, 28% of the view’s summed dust density and 34% of the render’s lay between bed and wave. Both peaks were submerged. `core/soil_air.py:111–119,372` chooses dust by still level and clips only the underwater cloud to the waves.

6. **0937 · Overlap discards good frames.** In the same cube film change only Lead motion → Overlap from 10% to 20%, without applying it. The queue rendered all three again. All three PNGs were byte-identical to the originals. `blender/film_stamp.py:479–492` counts `lead_overlap` even before it is applied (`blender/ops_lead_motions.py:718`).
