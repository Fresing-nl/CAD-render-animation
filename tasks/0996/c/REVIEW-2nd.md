# 0996c – Packing line, 29 December 2026

**A quote from Whole model would be short 399 rollers.** The guide recommends light copies for identical motion (070-structure.md:344–347). Its exceptions at 373–374 omit Parts list. The Count definition in 010-layout.md:439 led me to expect all placements.

Main f6ec2b79b, GPT-6, effort setting unavailable. Linux Blender 5.2.3 bpy. Times in seconds for the controls together, excluding reading and typing.

1. Empty project, 0.22 s. Made a disposable four-part line.step, 3.0 s. Two 40 m side rails, one Ø72 × 800 mm roller along Y at X 0, one sealing head at X 5 m.
2. Import, Rotate Y on Roller, tick Motor, Pattern → Light copies → Row X, 400 at 100 mm between middles. “399 light copies of 'Roller' (row).” Make → Parts list (CSV) → Whole model. “Saved: 4 rows, 4 parts”. Together 1.74 s.
3. Read back in 0.009 s. Roller count 1, mass each and total both 0.02547 t. Expected 400 rollers and 403 parts at this point. No omission mentioned in the save message.

## Three stations and the film

4. Slide Z on Sealer. Pattern, three light placements, X pitch 15 m. Export again with Hidden parts too, add animation and Run motor, 0.10 s. Still four parts. Now missing 401. I would stop using the CSV for purchasing.
5. Motor 60 rpm over 6 s, Hold at end 0. Three cycles by six Move joint steps starting at 0 through 5 s, each 1 s, alternating −300 and 0 mm. Build and scrub, 0.07 s. I wanted to set the pair to repeat three times. The head bottom alternated between 1225 and 925 mm.
6. Two saved views (coordinates supplied in background) at X 0 and 40, Y −5, Z 3 m, looking across the line, 25 mm. Camera → Move to, Constant speed over the same six seconds. Build and sample, 0.17 s. Motor still on Smooth with half-second ramps, half a turn short of closing. Picked Constant speed on the motor too, rebuilt and exported, 0.06 s. Still “Saved: 4 rows, 4 parts”.
7. Check eight frames and save Line, 0.06 s. At frames 1, 7, 26, 51, 76, 101, 126 and 151 Blender evaluated 400 rollers at the correct pitch. X direction cosine matched across all 400, 1 at the ends and 0.063 at frame 7. All three heads down at 26, 76 and 126, back at 51, 101 and 151. Camera X 0, 20, 40 m at 1, 76, 151. The machinery loops. The travelling camera ends at the far end.
8. Render frames 1–150 in Cycles, 15.64 s. FFmpeg 0.24 s, verified 150 frames at 25 fps, 6.000 s. Pictures 19, 76 and 132 each show a sealing head near centre. Hard to see rotation on plain round steel. This was a noisy 320 × 180 proof, no live playback or queue test.

## Getting the count back

9. Save a separate Quote copy and try changing the station row's kind through the operator, 0.05 s. Still “2 light copies”. I did not verify which choices the edit window enables.
10. Fresh cached import and **Working copies** from the outset, same pitches, no joints. Heads and CSV 0.73 s, rollers and CSV 0.35 s. “Saved: 405 rows, 405 parts”. Read the three CSVs in 0.018 s. Counts by Name now correct, 400 Roller, 3 Sealer and two rails. Estimated total 22.25889 t versus about 10.33 t on the moving project.
11. **405 different parts** is misleading too. One STEP produced 402 different File values. Sealer appears once under line.step, once under Sealer (2), once under Sealer (3). These last two are copy names. For this one-file model I can group by Name. That would be risky across several suppliers. In fresing_render/blender/parts_list.py:103–106 Whole model walks part objects, missing light instances. Lines 126–138 fall back to the copy root name for File.

## Five things that would help most

1. Count visible light placements and their masses in Whole model — fresing_render/blender/parts_list.py.
2. Keep the STEP source for grouping identical working copies — fresing_render/blender/parts_list.py.
3. Show the number excluded before saving a partial list — fresing_render/blender/parts_list.py.
4. Explain the two copy types beside the quote instructions — docs/guide/010-layout.md.
5. Let me repeat a pair of joint moves a given number of times — fresing_render/blender/animation.py.
