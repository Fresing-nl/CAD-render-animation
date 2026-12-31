# Review of task 0861c – The look of the live ground (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed

## Faults (most serious first)

1. **Dust can vanish in the render.** `fresing_render/core/soil_air.py:231–232,255–266,289–295` fits all sources into 32 vertical cells from the lowest one. `blender/soil_air.py:23–24,171–175` halves the cell size for a render. I tried dry sand at 25 fps, sea at zero, dust 50%, sight 2 m. At frame zero give `Air` two sources of 0.05 m³ at (0, 0, 0.2) and (5, 0, −6), IDs 1 and 2. Both puffs exist. The view's 0.28 m grid reaches +2.24 m and contains dust. The render's 0.14 m grid ends at **−1.96 m**. All the dust is dropped. A deep dig beside a dry one can therefore change the film.
2. **The underwater cloud comes out into the air.** `core/soil_air.py:112–117,133–139,179–181` lifts new puffs before applying any ceiling. At sea level zero, clay 5 cm under water, dust off, sight 2 m, 32 sources at (0, 0, −0.05) of 0.001 m³ each, IDs 0–31, I got **25 of 32** centres above water at birth, highest +0.2445 m. Next frame all centres were at −0.08 m, but 25% of summed grid density was still above zero. The blur crosses the surface. `blender/soil_air.py:76–110` uses sea level for colour only. This happens even with flat water.

## Smaller points

- `tests/test_soil_look.py:144–154` calls the obstacle test a cloud test but leaves water at None and sets wind. It tests dust. I repeated it with 1.6 m of water and a 4 m/s current. At frame 59 the pile reduced the count inside from 88 to zero, with 350 past it.
- `blender/soil_air.py:208–221` includes digging shapes, skips pressing shapes and accepts extra obstacles. I found no registration of the wader's legs. The pile test supplies its own obstacle.

## Done when, line by line

1. Five distinct materials and blends into terrain and seabed are present. The owner also requested shells and stones. The extra floor and tile changes are documented. I found no private equipment in the changes.
2. Crumbs, uneven ridges and camera limits are present. Exact repeatability alone cannot establish that the ridges look natural.
3. Track and tyre prints are present. Narrow walls remain incomplete. `blender/soil_look.py:211` reads `fr_slot`. I found no soil or ground-cut writer for it on main. The matching chip attribute belongs to machining.
4. Soft wetness and damp spoil are implemented. The heap uses nearby tool depths (`core/soil_look.py:424–474`), so distinct dry soil over wet spoil is unproven.
5. Dust, wind, automatic cloud, current and controls are present. See both faults. The early handover is in cdf74cb71.
6. Both budgets were missed in the reported cases. About 6 ms extra with crumbs beside 11,228 parts against 3 ms requested, and 20–30% extra at about 2 m against 15%. Dust or cloud cost 2–3 times as much. Jump and reopen tests compare stored picture data.
- The report records the five-soil sheets at 3 and 20 m, both stills, the six-second film, owner approval and green full run. Guide, warning, tour and PC check are present. Queued and landed with 0874 (d25095b99, f128418a4).

## What I could not check (and why)

Checked main at 366cc7669 including 48a565420, 7d910d589 and d5be456e9. All 29 soil look and seabed finds tests passed. The original approval media went through chat. I tested the volume data, not final pixels. I could not compare two PCs or the owner's GPU and did not rerun the queue, engine comparisons or large-model timings.
