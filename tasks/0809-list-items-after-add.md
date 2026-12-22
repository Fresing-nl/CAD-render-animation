# 0809 – Duplicate step stops the app, and three smaller faults of the crash hunt

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** running · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (findings F1, F2, F4, F5 of 0724, `tasks/0724/results/findings.md`)
**Area:** `blender/ops_motion.py` (`FRESING_OT_block_duplicate` only), `blender/email_clip.py` (`_shot`), `blender/tools.py` (`copy_row`),
`pccheck/lines/scene.py` (the line that reads `fly` after `a.blocks.add()`), `blender/ops_workspace.py`, `blender/lock.py`, `blender/xviews.py`, their tests
**Not:** `machining.py` (0810) · `logic.py` (0811). 0798 waits on the merge train with changes in `ops_motion.py`: only your function there.

## Goal

Duplicate step never stops the app. Ctrl+Z takes back what the owner just did, not the exploded view or the Client view.

## Background

- **F1, crash:** on the public ship project the first press of Duplicate step stopped the app, 3 of 3 times. `b` is read before
  `a.blocks.add()` and used after it. Adding to a Blender list can move the whole list in memory, so `b` then points at freed memory. A
  short list (one step) shows nothing. Read again by the lead: `ops_motion.py`, `execute` of `FRESING_OT_block_duplicate`; also `block_end(b)` after the loop.
- **F5:** the same mistake in the other three places, no crash seen.
- **F4:** leave the Client view, press Ctrl+Z: the project is locked in the Client view again and only Unlock helps.
- **F2:** a project saved with its exploded view shown; one change, Ctrl+Z: the change **and** the exploded view are gone.
- Repeats: `tasks/0724/repro/duplicate_step.json`, `list_item_after_add.json`, `client_view_undo.json`, `exploded_view_first_undo.json`; the harness is `tasks/0724/hunt_driver.py`.

## Do

1. F1 and F5: after an `add()` take every item again by its index. Then look for the same pattern in the whole package and **make the rule a
   test** that reads the code (`tasks/0724/scan_items.py` is a start; 0722's undo rule test is the example).
2. F4: Ctrl+Z after leaving the Client view must never lock the project again. Undoing work done before the lock must still work.
3. F2: the first Ctrl+Z after opening takes back only the change. The exploded view stays shown.
4. Repeat each case on the real app before and after.

## Done when

- [ ] F1: 0 of 10 on the ship project; the copy has every setting of its step (all step kinds, a test)
- [ ] F2, F4: a real-app test each, red before, green after
- [ ] the rule test is green and finds a planted mistake
- [ ] `changes/0809.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
