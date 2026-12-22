# 0816 – Two shackled legs from a ring: rate them as two legs, not as two times one sling

**Who:** worker · **Model:** Opus · effort Medium (small, but a wrong rating is serious) · **Status:** running · **Branch:** `claude/adoring-noether-1rn6zz`
**Started by:** lead, 22 Dec 2026 (0812's report, "Left open" 1; owner 22 Dec: write the brief)
**Area:** `core/lifting_set.py` (`_shackled_groups` and what reads it), `tests/test_lifting_shackled_0812.py`
**Not:** how slings are drawn (0813 runs in `lifting_rig.py`) · the gear window's look · company tables (0657e) · loads at sea (0817)

## Goal

A set of two slings on a ring gets the same rating with shackles as without them.

## Background

- **Repeated by the lead on 0.2.628** (`LS.rate`, slings 1 t, all three "3 / 4 legs" rules give the same):

  | Two legs from a ring | 15° | 30° | 45° | 60° |
  | --- | --- | --- | --- | --- |
  | no shackles above | 1.4 t | 1.4 t | 1.4 t | 1.0 t |
  | **both legs shackled above** | **2.0 t** | **2.0 t** | **2.0 t** | **2.0 t** |
  | one shackled, one not | 1.0 t | 1.0 t | 1.0 t | 1.0 t |

  So the window rates 41 % too high at 45° and double at 60°. The plan's row C2 is right (0812's report).
- **Cause:** `_shackled_groups` skips a node with `ways < 3`, so the two legs are not seen as legs of the ring and lose their angle.
  0812 left it because its brief allowed a change only from three drops on.
- **Tried by the lead, not tested further:** a limit of 2 for every node that is not a spreader gives 1.4 / 1.4 / 1.4 / 1.0 t. Two drops
  under a spreader stay 2.0 t, which is right: they hang straight.

## Do

1. Hand cases first, red before: two legs from a ring, a master link and a hook, at 0, 15, 30, 45, 55 and 60°, with a shackle, swivel, link or hoist above one or both legs.
2. Repair. Two shackled legs = the same set without shackles, in the rating, in the use of every item and in the words.
3. **One shackled, one not** is rated too low today (1.0 t). Bring it to the unshackled set's number only if your hand cases prove it; else leave it and say so.
4. 0812's comparison again (`tasks/0812/compare.py`, 300 random sets and a second seed): a table of same / stricter / milder. Every milder set needs a hand calculation in the report.
5. Gear window, gear list, the plan's C2 row and the sheet show the same number (as `test_lifting_shackled_0812_app.py` does for three).
6. A load that already hangs on such a set gets the red "Hang on the hook again" line, as in 0812.

## Done when

- [ ] the hand cases are tests, red on 0.2.628 and green now; 0812's tests unchanged and green
- [ ] the comparison table is in the report
- [ ] `changes/0816.md` says in plain words that some sets get a lower rating, and why old plans need a second look
- [ ] a subagent that did not write it tried to get a set rated milder than its unshackled twin
- [ ] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
