# Review of task 0656a – Lift points and slings round a part in one set (second AI, GPT-6 Codex, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed

## Faults (most serious first)

- `blender/lifting_wrap.py:609,634–638` – Hang draws a shackle the set never had. In the 0.85 t beam test, connect the chain straight to the lift point with the 18 mm hole. Put on draws no shackle. Hang adds “FR shackle Beam 1” with a 30 mm pin. The pin cannot fit. C4 says “Within entered limits” because it checks only the sling here (`blender/lifting_rig.py:1193`).
- `core/lifting_mixed.py:380–386,420` – The recommended lengths can leave the load tilted. Repeat `tests/test_lifting_mixed_check.py:210` with Distances explicitly set to two decimals. The solver tries 2.025 and 2.146 m (0.10°). The message promises 2.02 and 2.15 m will level it. Hanging those gives **2.27°**. The units setting rounds the lengths again after the check (`core/units_text.py:19`).
- `core/gear_points.py:121`, `blender/gear_window.py:791` – Put on cannot find a spreader saved in the project. Keep the example LB-6 beam with Use once. Hang sling A and a point from separate bottom padeyes. The project lookup finds both at ±3 m and the set passes validation. Put on checks without that lookup and says “The spreader has no bottom padeye 1”. The same refusal affects sets with only slings round a part.
- `blender/lifting_rig.py:1189–1205` – A slack leg gets a green C4 row. On the 0.85 t beam, place the choke at −1 m and points at 1.2 and 1.6 m on the centreline. Press Put on, set Leg 2 to 4 m and hang. Rigging says “slack – it carries nothing” but marks the leg and Lift points “Within entered limits”. The solver gives the required amber warning (`core/lifting_mixed.py:521`).

## Smaller points

- `blender/props.py:6666` describes Leg as measured to the pin. A mixed set uses the sling's eye-to-eye length (`core/lifting_mixed.py:181`).
- `tests/test_lifting_mixed_check.py:170–171` accepts an empty message for no shackle and zero WLL. The height cases only look for the letter “l”.
- Outside the brief, the task corrected a guide sentence, restored pick settings in two tests, changed the exploded-view check and shortened Windows test jobs. I found no private material in the task changes.

## Done when, line by line

I ran 223 tests across the three mixed-set files and the five files with earlier refusals. All passed on Linux with Blender 5.2.3 as a Python module at `fb3d50be7`.

1. The hook, SB-10, LF-20 with two of each kind, basket, strap, clicks, chain length, model update and intended refusals passed. The exceptions above affect drawing, warnings and project gear.
2. Vertical forces met 1% in the cases that check the sum. Some hangs, including the strap retest, omit that assertion.
3. All three planning choices passed the force and use comparisons tested.
4. Existing single-kind numerical checks passed. The project beam refusal is a regression.
5. The independent statics and C3 checks passed.
6. Put on under SB-10 took 0.83 s alone and 1.18 s during concurrent work here. The author reported 0.58–0.92 s on the target machine.
7. The report records green run 52287659082. I verified the change note, report, queue and landing in 0.2.697.

## What I could not check (and why)

This Linux session did not cover Windows, interactive undo, old project files or large assemblies. I did not repeat the full GitHub run.
