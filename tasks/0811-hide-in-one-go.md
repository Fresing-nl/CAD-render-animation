# 0811 – Hide, Show all, Exclude and Bring back in one go on a big model

**Who:** worker · **Model:** Opus · effort High (performance work on a function 18 places call) · **Status:** done · **Branch:** `claude/gifted-franklin-x544s4`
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

- [x] table before / after for the four actions, on the ship and on the stress model
- [x] a test that compares old and new way part by part (nested sub-assemblies, a keyed part, a decal, an already hidden part)
- [x] a time limit on the yardstick, so it cannot come back
- [x] `changes/0811.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**Result.** Hide, Show all, Remove for good ("Exclude") and Restore ("Bring back") on 11,000 parts take about 3 seconds.

**Measured** (`tasks/0811/measure.py`, 4-core web machine, Blender 5.2.3 in the background, seconds; not on the owner's PC):

| | Ship, 24,934 objects, a block of 11,059: before → after | Stress model, 11,558 objects, the whole model: before → after |
| --- | --- | --- |
| Hide | 35.0 → 2.5 | 19.4 → 0.7 |
| Show all | 33.5 → 2.8 | 20.2 → 1.1 |
| Exclude | 43.0 → 2.5 | 22.6 → 0.9 |
| Bring back | 50.9 → 2.9 | 21.0 → 1.0 |

The ship's numbers after are the middle of 3 rounds (all between 2.2 and 3.4 s); before was measured once. About 0.8 s is ours; the rest is Blender's one update of the scene. 0724's 106 – 137 s were in the app with a
window, where each switch costs about 3 x more; I did not measure the big ship again with a window.

**How.** `logic.set_visible_flags_many` (with `set_hidden_many`, `set_eyes`, `show_every`): the two switches are written with
`foreach_set` and Blender is told once; the eyes go through Blender's own Hide / Show hidden, the selection and active part put back.
Up to 100 eyes go one by one, which is quicker there (measured). No 3D view, or the app is at work in a scene no window shows: one by one.

**Remove and Update model.** Remove (33.6 → 32.8 s) has nothing of this function in it: 13 s is Blender deleting the objects, most of the
rest the joints taken apart and put together. Update model has none either while nothing is hidden (46 s). With the block hidden it hid it
again part by part: 187 → 51 s, as long as with nothing hidden; that part is repaired.

**Callers moved:** Hide, Show all, Exclude, Restore, the eye of a row in 2 Structure, Show only and back, poses and saved scenes, Build and
Stop's put-back, model update, copies, the rope off a crane, drawn hoses' picking, the right-click menu, the Client view's hides.
**Stay as they were:** one part at a time – `lessons/winch.py`, `machining.py`'s single parts (0810's file), `tour_sets/flex_drawn.py`; eyes
of a few helper markers, no parts – `cylinders.show`, "Show joint arrows", `linkages`, `joints`, `animation`'s graph helpers, `lifting.aside`;
`tour.py`'s Go (tiny projects, also runs while saving); `pccheck/stress.py`'s `stress.drag_hidden` (its text is frozen in the PC-check dump).

**Tests.** `tests/test_hide_in_one_go.py` (23): 13 actions and 4 random runs give the same for every part as the old way (nested
sub-assemblies, already hidden, keyed, excluded, decals, unclickable, hidden collections, selection, active part); the live handlers see the
hide and not its half-way states; a count and a time limit (1.5 s on the yardstick for 8,000 parts; ~0.2 s now). With the old way put back both
fail (32,004 single switches; 9.1 s). Real app `tools/ui_test_hide.py` 15 / 15: one Ctrl+Z per action, redo, selection, a window without a 3D view.
The 58 test files that hide or show parts, run with the new way forced for every count: 1,609 tests. That run found the crash below; after
the fix 1,604 passed, and the 5 others passed when run again (4 had missed the `site/` folder in my test copy, 1 is a clock test on renaming).

**Found on the way:** Blender crashed when its Hide ran while a crane was being put down (the app then works in a scene of its own, the
window shows another). The app never does that now; it was never in a version.

**Open for the lead**
- The same cost per part is in loops that switch parts off for a moment: `flex.read_places`, `machining.sample`, `camera_path`, `trails`,
  `animation.clear_keys`. `logic._write_switches` would do it; not in this task.
- Remove's 33 s on a ship is the next thing to look at (joints apart and together ~14 s, deleting 13 s).
- No new function, so no tour stop, PC-check line or guide change. The guide says nothing about how long hiding takes.

Model and effort: Opus · High, right for this one (the crash and the half-way states needed it). No helper agent. GitHub: one `[full run]`, green the first time
(run 51013354510, 158 jobs OK, 13.8 min), then a short documents run for corrected texts.
