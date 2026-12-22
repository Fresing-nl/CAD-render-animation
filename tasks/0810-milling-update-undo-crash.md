# 0810 – Milling, Update model, Ctrl+Z twice, redo: the app stops

**Who:** worker · **Model:** Opus · effort High (undo and live meshes; a wrong fix is hard to see) · **Status:** running · **Branch:** claude/magical-maxwell-gj44kd
**Started by:** lead, 22 Dec 2026 (finding F7 of 0724)
**Area:** `blender/machining.py` (`refresh`, `_ensure_own_mesh`), its frame / depsgraph handler; if the cause is there, the milling part of `blender/reimport.py`; their tests
**Not:** the cutting itself (`core/machining.py`, `core/heightmap.py`) · `ops_motion.py` (0809) · `logic.py` (0811)

## Goal

A project with milling survives a model update followed by undo and redo.

## Background

- Steps: tour project "Milling a slot" → Update model with the same file → add a camera → Ctrl+Z twice → Ctrl+Shift+Z. The app stops: 4 of 4
  plain runs through the button. With trace lines in the code it does not, so it depends on the moment.
- With `machining.refresh` off after the update, or milling off, no crash (one run each). The crane project with the same steps is fine.
- 0724's reading: the live update of the milled workpiece works on its mesh outside an undo step, after an undo. Same rule as **0682** (crashes C3, C4):
  a live update never gives an object a new datablock. **Not settled:** which line drops the milled mesh between the update and the undo.
- Repeats: `tasks/0724/repro/mill_update_undo_redo.json`, `update_undo_redo.json`, `update_undo_redo_who.json`, `update_undo_redo_direct.json`.

## Do

1. Repeat it. Find the line; say in the report how you know.
2. Repair it after 0682's pattern: the milled mesh is rewritten in place, never swapped by a live update.
3. Try the neighbours the same way: chips, coolant liquid, tool changes, the toolpath, a 4th axis; undo during playing.
4. The cut must look exactly as before (existing tests; one picture before and after).

## Done when

- [ ] the case 0 of 10, and 0 of 3 for each neighbour in step 3
- [ ] a real-app test of the case, red before, green after
- [ ] cost of one live update before and after, on the test mill
- [ ] `changes/0810.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
