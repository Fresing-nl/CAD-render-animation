# 0812 – Three or more shackled drops: count two that carry, as the words say

**Who:** worker · **Model:** Opus · effort Medium (small, but a wrong rating is serious) · **Status:** done · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (an open point of 0655e's report)
**Area:** `core/lifting_set.py` (the rating of a gear set), its tests; `core/lifting.py` only if the same rule is there
**Not:** the gear window, pictures and company tables (0657d / 0657e)

## Goal

The rating of a gear set is never milder than its own words.

## Background

- 0655e: "with three or more **shackled** drops a normal drop's shackle and sling count a third of the load, while the words say two carry".
  So a set with shackles reads milder than the same set without them. 0655e repaired it only for a sling across two padeyes
  (`_sling_below`, "3 or more drops: two carry"); the normal drop is older and was left.
- A rigid load on three or four drops can hang on two of them. The app's own words and its method ("rigid") say so.
- The lead has read the code but not repeated the case. **Repeat it first**; if it is not so, say why and stop.

## Do

1. A hand calculation for 2, 3 and 4 drops, with and without a shackle above and below each sling, for the methods rigid, equalised and dnv.
2. Repair: everything in one drop's way (shackle, sling, hook) carries what that drop carries.
3. Compare 300 random sets before and after: only sets with three or more drops may change, and only to a stricter rating.
4. The use shown per item, the plan's rows C2 – C4 and the sheet give the same number.

## Done when

- [x] the hand cases as tests, red before
- [x] the comparison of step 3 as a table
- [x] `changes/0812.md` says in plain words that some sets now get a lower rating, and why
- [x] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**It is so – and worse from a ring.** Repeated first, slings 1 t, before → now (rule *Two legs carry*):

| Set | without shackles above | shackled above, before | now |
| --- | --- | --- | --- |
| 3 drops under a spreader | 2.00 t | 3.00 t | 2.00 t |
| 4 drops under a spreader | 2.00 t | 4.00 t | 2.00 t |
| 3 legs from a ring at 45° | 1.41 t | 3.00 t | 1.41 t |
| 4 legs from a ring at 45° | 1.41 t | 4.00 t | 1.41 t |
| **2 legs from a ring at 45°** | 1.40 t | **2.00 t** | **2.00 t – not changed, see "Left open"** |

A shackle *below* the sling never mattered. From a ring the shackled legs also lost their angle. Equal share and × 1.25
were wrong in the same way and now equal the unshackled set.

**What changed**
- `core/lifting_set.py`: a sling under a shackle / hook / swivel / link / hoist is a leg of the node that piece hangs on,
  when three or more ways part there (`_shackled_groups`); everything in a way – also a ring or frame further down –
  carries what the way is planned for (`_planned`).
- **The plan's C4 rows** (step 4) were milder too: under a 4-point frame each drop counted its hang force (a quarter),
  with or without shackles. Now two carry (`lifting_hang.design_force`), and the same for three or more slings round a
  part (`lifting_wrap.planned_by`). `core/lifting.py` was right and is unchanged.
- A load hung before with such drops is marked out of date (red "Hang on the hook again"), so no old green row stays.

**300 random sets before and after** (`tasks/0812/compare.py`; 5,000 more with another seed: also none milder):

| Most ways at one node | Sets | The same | Stricter | Milder |
| --- | --- | --- | --- | --- |
| 1 | 22 | 22 | 0 | 0 |
| 2 | 69 | 69 | 0 | 0 |
| 3 or 4 | 209 | 143 | 66 | 0 |

The largest change in the 300: to 29 % of the old rating.

**Tests:** 147 hand cases (`test_lifting_shackled_0812.py`) and one in Blender that compares window, gear list and C4 rows
(`_app.py`); 70 of the 148 fail on the old code. No subagent, no new tour stop or PC-check line (no new function).

**Left open – for the lead**
1. **Two shackled legs from a ring** still rate 2 × one sling at any angle; the unshackled set 1.4 × (up to 45°). At 45°
   that is 41 % over the sling's WLL, at 60° twice. The plan's C2 row is right, so the window is greener than the sheet.
   Not changed because this brief allows a change only from three drops on. The repair is small: the limit `ways < 3`
   in `_shackled_groups`, for nodes other than a spreader. **I advise to do it soon.**
2. A spreader with one bare and one or more shackled drops rates the bare one as if it carried everything: too strict.
   Kept, as ratings might only get stricter.
3. The C4 rows of drops hold the drop's own angle, the window does not (as before): the plan is the stricter one there.

**Runs:** one `[full run]`, 51006531972, green the first time (164 jobs, 15.2 min).

**Model:** Opus · Medium was right.
