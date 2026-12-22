# 0816 – Two shackled legs from a ring: rate them as two legs, not as two times one sling

**Who:** worker · **Model:** Opus · effort Medium (small, but a wrong rating is serious) · **Status:** done · **Branch:** `claude/adoring-noether-1rn6zz`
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

- [x] the hand cases are tests, red on 0.2.628 and green now; 0812's tests unchanged and green
- [x] the comparison table is in the report
- [x] `changes/0816.md` says in plain words that some sets get a lower rating, and why old plans need a second look
- [x] a subagent that did not write it tried to get a set rated milder than its unshackled twin
- [x] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**Two slings on a ring now get the same rating with shackles as without.** Slings 1 t, uniform load method, any "3 / 4 legs" rule:

| Two legs from a ring, master link or hook | 0 – 45° | 55 and 60° | before |
| --- | --- | --- | --- |
| no shackles above | 1.4 t | 1.0 t | the same |
| both shackled above (or swivel, hook, link, hoist) | 1.4 t | 1.0 t | 2.0 t at any angle |
| one shackled, one not | 1.4 t | 1.0 t | 1.0 t |

**One shackled, one not** was raised because the hand case proves it: each leg pulls W / 2 / cos β whatever sits on top of
it, 1.4 ≤ 2 cos 45° and 1.0 = 2 cos 60°. Two drops under a spreader stay 2.0 t.

**What changed** (`core/lifting_set.py`)
- Two ways at a hook or ring are read as legs through their shackles; pieces on top carry the leg's pull. One shackled
  sling beside a way without a sling is rated as without its shackle (as if it carried all).
- A subagent that did not write it tried to break it (about 85,000 random sets of its own). It found no set milder than its
  twin, but two older faults that this repair would have let decide the rating. Both are repaired here:
  1. a shackle on top of legs that hang **below another sling or a frame** lost the angle (one set: 2.8 t, by hand 2.0 t);
  2. a basket **straight on two padeyes** of a spreader counted as half a drop (one set: 5 t, by hand 4 t). With exactly
     one other drop it was too strict: 3 t, by hand 4 t (2 drops × 2 t) – that set reads milder now.
- A load hung before with any such set shows the red "Hang on the hook again" line (`lifting_rig._key`, the only place
  touched there). Some sets whose numbers did not change get it too.
- Gear window, gear list and C2 row checked in Blender at a flat and a steep angle, for none, one and two shackles. The
  window equals the gear list. C2 has the pure leg force and reads the same or lower: the window follows EN's steps
  (1.4 / 1.0), so it is never greener than the sheet's C2 row.

**Random sets before and after** (`tasks/0816/compare.py`, 300 sets, seeds 812 / 816):

| At a hook or ring | Sets | The same | Stricter | Milder |
| --- | --- | --- | --- | --- |
| two legs, both shackled | 36 / 31 | 22 / 21 | 14 / 10 | 0 / 0 |
| two legs, one shackled | 46 / 41 | 28 / 25 | 11 / 7 | 7 / 9 |
| both kinds in one set | 3 / 3 | 1 / 1 | 2 / 1 | 0 / 1 |
| a shackled leg beside another way | 21 / 20 | 10 / 9 | 11 / 11 | 0 / 0 |
| shackled legs only below another sling or a frame | 86 / 91 | 85 / 91 | 1 / 0 | 0 / 0 |
| none of these | 108 / 114 | 108 / 114 | 0 / 0 | 0 / 0 |

All 600 equal their unshackled twin; so did 8,000 more (seeds 1 and 2, before the basket repair). Largest changes: to half, and
to double.

**The 17 milder sets by hand.** All have one leg shackled and one not, or are below such a pair. f = 1.4 (uniform, up to
45°) or 2 cos β (trig); the deciding piece's WLL × f ÷ the part of the load that reaches its node:

| Seed | Before → now | By hand |
| --- | --- | --- |
| 812 | 1.00 → 1.40 t | wire 1 t × 1.4 |
| 812 | 1.00 → 1.41 t | shackle 1 t × 2 cos 45° |
| 812 | 2.00 → 2.80 t | hoist 2 t × 1.4 |
| 812 | 2.00 → 2.83 t | chain 1 t, one of 3 drops (half of a half): cos 45° ÷ ¼ |
| 812 | 1.15 → 1.41 t | chain 1 t above the pair, in a drop of a half: cos 45° ÷ ½ |
| 812 | 1.00 → 1.41 t | shackle 2 t under one leg at 45°: 2 × cos 45° |
| 812 | 0.57 → 1.15 t | swivel 1 t × 2 cos 55° |
| 816 | 1.88 → 2.83 t | swivel 2 t × 2 cos 45° |
| 816 | 0.71 → 1.15 t | sling 1 t × 2 cos 55° |
| 816 | 2.00 → 2.80 t | wire 2 t × 1.4 |
| 816 | 1.00 → 1.40 t | shackle 1 t × 1.4 |
| 816 | 1.00 → 1.40 t | chain 1 t × 1.4 |
| 816 | 0.94 → 1.15 t | swivel 1 t under a leg at 55° in a half: cos 55° ÷ ½ |
| 816 | 1.00 → 1.40 t | wire 1 t × 1.4 |
| 816 | 3.00 → 3.76 t | wire 1 t, 3 legs at 20° in a half: 2 cos 20° ÷ ½ |
| 816 | 0.94 → 1.15 t | sling 1 t × 2 cos 55° |
| 816 | 2.00 → 2.80 t | hook 1 t in a drop of a half: 1.4 ÷ ½ |

**Tests:** `test_lifting_shackled_0816.py` (hand cases, the two extra faults, 1,000 random sets against their twins) and
`_app.py` in Blender. 260 of the first 267 failed on the old code; the other 7 guard what had to stay. 0812's tests are unchanged and
green. No new tour stop or PC-check line (no new function).

**Left open – for the lead** (old, the same with and without shackles on top, not changed here)
1. **Two slings in one line** (leg = sling – shackle – sling): the lower sling loses the angle. Two such legs with lower
   slings of 1 t at 60° read **2 t, by hand 1 t**. This is as serious as this task was, and **I advise a task for it soon.**
2. Shackles at the two ends of a basket on two padeyes, when the spreader itself hangs below another sling: 2 t at 60°, by
   hand 1 t. Rare; the same place in the code.
3. Before **Put on** the gear window assumes 30° for every leg, so a steeper set reads greener until then.
4. 3 or 4 legs of which only some are shackled are still rated too strict (0812's open point 2, also from a ring).

**Runs:** one `[full run]`, 51066738445, green the first time (168 jobs, 12.5 min).

**Model:** Opus · Medium was right. One subagent (the independent check, two rounds); it found both extra faults.
