# 0810 – Milling, Update model, Ctrl+Z twice, redo: the app stops

**Who:** worker · **Model:** Opus · effort High (undo and live meshes; a wrong fix is hard to see) · **Status:** done, for the merge train · **Branch:** claude/magical-maxwell-gj44kd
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

- [x] the case 0 of 10, and 0 of 3 for each neighbour in step 3
- [x] a real-app test of the case, red before, green after
- [x] cost of one live update before and after, on the test mill
- [x] `changes/0810.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**Result.** The case no longer stops the app. Undo and redo after a model update work with milling, chips, tool changes, coolant, coolant liquid,
the app's own toolpath and a 4th axis, also while the animation plays. The cut looks exactly as before.

**The cause (step 1).** Repeated on 0.2.624: the app stopped in 4 of 4 runs (exit 139), at a redo. It is not the milled mesh, as 0724 thought, but the
**chips**: `chips._ensure_shapes`, called by the milling's timer 0.3 s after the update (`_check_timer` → `update_if_needed` → `refresh` → `chips.show`).
It took the "FR chip 000 …" shapes out of their collection and made them new, after the last undo step. Undo keeps a collection that is the same in both
steps as it is in memory, so after the redo it pointed at freed objects. How I know:
- a check of every pointer: 0 bad ones before the redo, exactly one after it: collection "FR Chip shapes", object 5;
- `_ensure_shapes` off: no crash; chips off: no crash; writing the milled mesh off: still a crash.
`reimport.py` has no part in it. Trace lines hid it because it depends on the timer's moment.

**The repair (step 2).**
- The chip shapes are written into the objects that are there; none is removed (`chips.py`).
- What a live update has to make (the first chips, coolant jets, the cut's material) is noted by the new `blender/live_made.py`, taken out just before an
  undo or redo loads and drawn again right after it. No undo step of its own: after a Ctrl+Z the live update would add one again, and the user would
  never get further back. Used by milling, chips, coolant and coolant liquid; none of them writes while an undo loads.

**Tried (web machine, real app under xvfb).** After every undo and redo every object pointer was checked: 0 bad ones in all runs with the repair.

| Project | Today's code (1 run each, the mill 4) | Repaired: the case | the case, update while playing | undo while playing |
| --- | --- | --- | --- | --- |
| Milling a slot (chips) | crash 4 of 4 | 0 of 15 | 0 of 3 | 0 of 3 |
| Tool changes | crash | 0 of 3 | 0 of 3 | 0 of 3 |
| Coolant | crash | 0 of 3 | 0 of 3 | 0 of 3 |
| The app makes the toolpath | crash | 0 of 3 | 0 of 3 | 0 of 3 |
| 4th axis | crash | 0 of 3 | 0 of 3 | 0 of 3 |
| Coolant liquid | no crash | 0 of 3 | 0 of 3 | 0 of 3 |
| Coolant liquid on a 4th axis | no crash | 0 of 3 | 0 of 3 | 0 of 3 |

My first "undo while playing" runs of tool changes, coolant, toolpath and 4th axis had no built animation, so nothing was cut; the 0 of 3 above are
the runs repeated with Build animation first.

**The cut as before (step 4).** One frame of "Milling a slot" rendered with the old and the new code (960 x 540): 0 pixels differ.

![before (left) and after (right)](img/0810_cut_before_after.png)

After undoing a model update the number of chips can differ by one to four (coolant: 163 for 159); the old code does the same.

**Cost of one live update** ("Milling a slot", test mill, 61 frames, web machine, 3 runs each, alternating):

| | before | after |
| --- | --- | --- |
| one frame, chips on | 6.5–6.6 ms | 6.5 ms |
| the cut and chips written again (processor time) | 4.5–4.7 ms | 4.7 ms |
| new: taken out before an undo / drawn again after it | – | 1 ms / 15 ms per undo |

**Tests.** `tools/ui_test_mill_undo.py` (new, real app, real Ctrl+Z keys; the case three times, tool changes, coolant while it plays, 4th axis): old code
stops in round 1, new code 28 of 28. `tests/test_live_undo_0810.py` (new, 7). Run here and green: chips, coolant, coolant liquid (+ rotary), milling
(+ fixes, shows), tool changes, G-code, rotary, air, 0682's hoses, undo steps, undo rule.

**Full run:** 51015354347 – green at the first try, 15.7 min, 164 jobs, new test included. One run needed.

**Left open.** Nothing from this task. The other live updates (cables, hoses, sea) were 0682's and not touched.

**Way of working.** Opus · High was right: 0724's guess pointed at the wrong datablock. No helper agent (the brief does not ask for one); the second AI's
review after the merge is the independent check. Tried on Linux only, not on Windows by hand.
