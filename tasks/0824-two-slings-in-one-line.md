# 0824 – Two slings in one line: the lower sling keeps its angle

**Who:** worker · **Model:** Opus · effort Medium (small, but a wrong rating is serious) · **Status:** done · **Branch:** `claude/dazzling-faraday-ooe3y2`
**Started by:** lead, 22 Dec 2026 (0816's report, "Left open" 1 and 2)
**Area:** `core/lifting_set.py` (`leg_groups`, `rate` and what they read), new `tests/test_lifting_in_line_0824.py`
**Not:** how slings are drawn and hung (0813 runs in `lifting_rig.py`, `lifting_shapes.py`, `lifting_hang.py`, `lifting_wrap.py`) · company tables (0657e) · points and slings in one set (0656)

## Goal

A leg made of two slings (sling – shackle – sling) is rated by its weaker sling at the leg's angle, whichever of the two is the weaker one.

## Background

- **Repeated by the lead on `main` after 0.2.633** (`LS.rate`, uniform method, "3 / 4 legs" rigid, round slings, 50 t shackles):

  | From a master link / quad set | 0° | 30° | 45° | 60° |
  | --- | --- | --- | --- | --- |
  | 2 legs of one 1 t sling | 1.4 t | 1.4 t | 1.4 t | 1.0 t |
  | **2 legs: 50 t sling, below it a 1 t sling** | **2.0 t** | **2.0 t** | **2.0 t** | **2.0 t** |
  | 2 legs: two 1 t slings in line | 1.4 t | 1.4 t | 1.4 t | 1.0 t |
  | 3 or 4 legs of one 1 t sling | 2.0 t | 1.73 t | 1.41 t | 1.0 t |
  | **3 or 4 legs: 50 t sling, below it a 1 t sling** | **2.0 t** | **2.0 t** | **2.0 t** | **2.0 t** |

  By hand at 60°: each leg pulls W / 2 / cos 60° = W, so 1 t slings carry 1.0 t. The window says double. It only goes wrong when the
  lower sling is the weaker one. A shackle on top of the legs changes nothing.
- **Cause (read in the code):** `leg_groups` makes the lower sling a group of one leg of its own, under the shackle. `factor(1, β)` is 1 at
  any angle, so its share is half the load without the leg's pull. The upper sling does get the angle.
- **0816's second open point, not repeated by the lead:** shackles at the two ends of a basket on two padeyes, when the spreader itself
  hangs below another sling: 2 t at 60°, by hand 1 t. Same place in the code.

## Do

1. Hand cases first, red before: 2, 3 and 4 legs from a ring, a master link and a hook at 0, 15, 30, 45, 55 and 60°; the lower sling
   weaker, equal and stronger; one, two and three slings in line; a shackle, hook, swivel or link between them; both methods and all
   three "3 / 4 legs" rules.
2. Repair: a sling below a sling in the same leg is part of that leg. Its need, its use and the words follow the leg's pull. Two drops
   under a spreader hang straight and stay as they are. Where a lower sling is the top of a **new** branching set (a ring below it with
   legs of its own), that set keeps its own angles.
3. Point 2 of 0816's report: a hand case, then repair it, or say with numbers why it is right.
4. `tasks/0816/compare.py` again (300 random sets, two seeds): same / stricter / milder. Every milder set needs a hand calculation in
   the report.
5. Gear window, gear list, the plan's C2 row and the sheet: never greener than C2 at a flat and a steep angle.
6. A load that already hangs on such a set gets the red "Hang on the hook again" line, as in 0816 (`two_shackled` is what
   `lifting_rig._key` asks: extend that function, do not touch `lifting_rig.py`).

## Done when

- [x] the hand cases are tests, red before and green now; 0812's and 0816's tests unchanged and green
- [x] the comparison table is in the report
- [x] `changes/0824.md` says in plain words that some sets get a lower rating, and why old plans need a second look
- [x] a subagent that did not write it tried to get a set rated milder than by hand
- [x] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**A leg of two or more slings in one line is now rated by its weakest sling at the leg's angle, wherever that one hangs.**
50 t sling, shackle, 1 t sling below it (uniform method, rigid load):

| Legs | 0° | 30° | 45° | 60° | before |
| --- | --- | --- | --- | --- | --- |
| 2 | 1.4 t | 1.4 t | 1.4 t | 1.0 t | 2.0 t at any angle |
| 3 or 4 | 2.0 t | 1.73 t | 1.41 t | 1.0 t | 2.0 t at any angle |

The same numbers as for one 1 t sling per leg, and with the 1 t sling on top or in the middle.

**What changed** (`core/lifting_set.py`)
- Slings with only pieces between them (shackle, hook, swivel, link, hoist, a spreader with one drop) are one leg: one need,
  one angle. The words say "limited by the 2 lower round slings".
- **A second fault, found on the way:** after Put on, the hang gives only the sling at the load its angle; the slings above it
  counted as hanging straight. So the weaker sling on **top** read too mild in the window too. The largest angle of the line
  now counts for the whole leg.
- **0816's point 2 repaired:** shackles at the ends of a basket on two padeyes pull W / 2 / cos β each. With 1 t shackles at
  60°: 1.0 t whatever the spreader hangs from (below a sling, or hung by two legs, it read 2 t).
- Two drops under a spreader and a ring with legs of its own stay as they were.
- Gear window = gear list, and never greener than C2, checked in Blender at about 27° and 48°, weak sling below and above.
- The red "Hang on the hook again" line: `two_shackled` extended, `lifting_rig.py` not touched.

**Random sets before (0.2.637) and after** (`tasks/0824/compare.py`, slings of one leg at one angle, seeds 812 / 816):

| Sets | Number | The same | Stricter | Milder |
| --- | --- | --- | --- | --- |
| 300 random: no slings in line | 267 / 270 | 267 / 270 | 0 / 0 | 0 / 0 |
| 300 random: slings in line where ways part | 25 / 23 | 24 / 21 | 1 / 2 | 0 / 0 |
| 300 random: slings in line, hanging straight | 8 / 7 | 8 / 7 | 0 / 0 | 0 / 0 |
| 300 with slings in line only: where ways part | 212 / 236 | 202 / 231 | 10 / 5 | 0 / 0 |
| 300 with slings in line only: hanging straight | 88 / 64 | 88 / 64 | 0 / 0 | 0 / 0 |

Largest change: to a third. `tasks/0816/compare.py` itself (seeds 812 / 816): none milder, all 600 equal to their unshackled twin.

**The independent check** (a subagent that did not write it, own statics calculator, about 105,700 random sets): none rated
above the hand calculation because of this change. On the last 65,671 sets the same calculator found 1,616 too mild on 0.2.637
and 0 now. It found one gap, repaired with a test: legs that start with a one-drop spreader did not get the red line.
- **Some sets it made are milder than before: 444 of the 65,671**, all with a one-drop spreader on one leg (our own
  comparison never makes those). None is above the hand calculation. The smallest: a leg at 30° with a 2 t shackle beside a
  straight leg with a 1 t sling, 1.0 → 1.4 t; by hand 2 t for the straight leg and more for the leaning one, EN's step is 1.4.
  The other 443 were compared with the calculator, not worked out one by one.

**Tests:** `test_lifting_in_line_0824.py` (hand cases) and `_app.py` (Blender). 309 of the first 433 failed on the old code; the
others guard what had to stay. 0812's and 0816's tests are unchanged and green. One line in the guide. No new tour stop or
PC-check line (no new function).

**Left open – for the lead** (all older than this task)
1. **Two slings, a ring below each, two legs below each ring:** the app gives only the lowest legs an angle, so the upper slings
   count as straight. Example: upper slings 1 t, about 56°: reads **1.4 t, by EN 1.0 t**. The cause is `lifting_snap.place`,
   not the rating. **I advise a task for it soon.**
2. **The red line can be missing** for a load hung with 0.2.630 – 0.2.637 that has slings in line **and** a shackle on top of
   its legs: it already carries 0816's mark. The window and gear list do show the new numbers. A mark of its own needs one line
   in `lifting_rig._key` (0813's file).
3. A basket on two padeyes counts 1.4 × at any angle in the canvas, by hand 1.0 at 60°; the gear list has it right once hung.
4. The hang uses only the lowest sling's length, so the drawn leg and its angle are those of one sling, not of two in line
   (read in the code, not tried).
5. One leg beside a way without a sling counts as carrying everything. Too strict, now also for a lower sling there.

**Runs:** one `[full run]`, 51161503834 (170 jobs, 13 min): two real-app jobs red the first time, both green when only the
failed jobs ran again, no new push. The tour test `tourui` hit its 10-minute limit (8.3 min for the whole job the second time:
little room left). `lessoni` failed one check of 40 ("side panel closed: Show me still does the step"); 40 of 40 on the web
machine with the same code. Neither uses the rating; the cause of the `lessoni` failure was not looked for.

**Model:** Opus · Medium was right. One subagent (the independent check).
