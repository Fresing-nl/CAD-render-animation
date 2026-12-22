# 0811 – Hide, Show all, Exclude and Bring back in one go on a big model

**Who:** worker · **Model:** Opus · effort High (performance work on a function 18 places call) · **Status:** running · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (finding F6 of 0724)
**Area:** `blender/logic.py` (`set_visible_flags` and a new version for many parts), its callers in `blender/`, their tests
**Not:** `ops_motion.py`'s Duplicate step (0809) · `machining.py` (0810). 0798 waits on the merge train with changes in `logic.py`: whoever merges second merges `main`.

## Goal

Hiding a big part of a ship takes a few seconds, not two minutes.

## Background

- Measured by 0724 on a 4-core web machine, invented ship of 24,934 objects, one block of 11,058 parts: Hide 123 s, Show all 106 s, Exclude 137 s,
  Bring back 131 s. Meanwhile the app answers nothing. Measure again before you change anything.
- About 97 % is `set_visible_flags`, one part at a time: each `hide_set` costs 7 – 9 ms with 25,000 objects in the scene.
- In one go: `object.hide_view_set` on a selection 0.58 s, `foreach_set("hide_viewport")` 0.07 s. Repeats: `tasks/0724/repro/hide_two_ways.json`, `hide_in_one_go.json`.
- The owner's rule: an action works only on the parts it touches.

## Do

1. One function that takes a list of parts and sets all three switches in one go. The owner's selection and active part are the same afterwards.
2. Keep what `set_visible_flags` guarantees: the eye in the Outliner in step, parts with keys on their visibility left alone, decals that hide
   with their part (`_driven_children`), one undo step, hidden parts' places right when shown again (0381a's note).
3. Move every caller that handles more than one part to it. List the ones that stay and why.
4. Look at Remove (43 s) and Update model (64 s) on the same model: what of it is this function? Repair only that.

## Done when

- [ ] table before / after for the four actions, on the ship and on the stress model
- [ ] a test that compares old and new way part by part (nested sub-assemblies, a keyed part, a decal, an already hidden part)
- [ ] a time limit on the yardstick, so it cannot come back
- [ ] `changes/0811.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
