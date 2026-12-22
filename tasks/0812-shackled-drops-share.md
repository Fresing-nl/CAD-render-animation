# 0812 – Three or more shackled drops: count two that carry, as the words say

**Who:** worker · **Model:** Opus · effort Medium (small, but a wrong rating is serious) · **Status:** running · **Branch:** the session's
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

- [ ] the hand cases as tests, red before
- [ ] the comparison of step 3 as a table
- [ ] `changes/0812.md` says in plain words that some sets now get a lower rating, and why
- [ ] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
