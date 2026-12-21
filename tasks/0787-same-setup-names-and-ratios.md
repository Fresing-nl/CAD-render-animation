# 0787 – "Use this set-up on…": copies named by place, each its own ratio

**Who:** worker · **Status:** open – can start · **Branch:** `task/0787-same-setup-names-and-ratios`
**Started by:** lead, 21 Dec 2026 (0764's app gap 5, after 0769) · **Model:** Opus · effort Medium
**Area:** `blender/same_setup.py`, its tests. **Not:** the drums (0768), lead motions (0786).
**Independent check:** the second AI's review after merge.

## Goal

When one roller's set-up is put on the identical rollers, each copy is named by where it is and gets the ratio its own
radius needs – not the source's.

## What happens (0764's words, general)

"Use this set-up on…" names the copies "… (PART) (2)" (not by place) and gives all of them the source's ratio, also to
those at another radius: on 33 rollers, 10 needed another ratio.

## Do

1. A test model with identical rollers at two radii on one cable (invented); a test that fails today.
2. Names by place as the app names other copies (side, row, number from the base outwards – follow 0767's camera naming
   pattern and say which rule you used); the ratio worked out per copy from what it drives (cable speed over its own
   radius), the source's only where the radius is the same; a copy whose ratio cannot be worked out is listed by name.
3. One undo step stays; `changes/0787.md`.

## Done when

- [ ] the two-radius case right in the real app (picture); 0769's tests still green
- [ ] merged after a green run; report filled in (model and effort, right or not)

---

## Report (filled in by the chat that did the task)
