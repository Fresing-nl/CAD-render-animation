# 0824 – Two slings in one line: the lower sling keeps its angle

**Who:** worker · **Model:** Opus · effort Medium (small, but a wrong rating is serious) · **Status:** open – can start · **Branch:** the session's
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

- [ ] the hand cases are tests, red before and green now; 0812's and 0816's tests unchanged and green
- [ ] the comparison table is in the report
- [ ] `changes/0824.md` says in plain words that some sets get a lower rating, and why old plans need a second look
- [ ] a subagent that did not write it tried to get a set rated milder than by hand
- [ ] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
