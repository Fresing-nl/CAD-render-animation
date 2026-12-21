# 0776 – Review RV0: ids that last and the review folder

**Who:** worker · **Status:** running (21 Dec 2026) · **Branch:** `claude/stoic-meitner-cudoia`
**Started by:** lead, 21 Dec 2026 (study 0749's RV0; owner's picks 13, 14 – review in the main window, motions first)
· **Model:** Opus · effort High (touches what a saved project holds and the model update)
**Area:** new `core/review_things.py`, `core/review_store.py`, `blender/review_things.py`, their tests; edits:
`joints.py` / `cylinders.py` (their descriptions carry the id), the paste, the model update's carry-over,
`tests/data/compat/fields.json` (new kinds), the travel check's row. **One stamp `fr_review` in the project; the rest
lives beside it in `<project>_review/`.**
**Not:** the try (0777), the checks (0778), any UI (0779), notes on the film (RV4), the change list (RV7).
**Independent check:** a **Claude breaker subagent** (it touches saved projects and the model update – CLAUDE.md §2
"Saving usage") plus the second AI's review after the merge.

## Goal

Every joint, cylinder, mechanism, lead motion (and its rows), camera and part gets an id that survives a rename, a model
update, a copy and an undo, and a review folder beside the project holds records, marks and notes – the base every
later review and AI task writes to.

## Background (read only these)

- `tasks/0749/DESIGN.md` sections 2, 3, 8 and their version 2 / version 3 changes (sections 11, 12), and the repair
  round at the end.
- The prototype on the branch `claude/confident-mccarthy-3m80u6`: `tasks/0749/proto/review/things.py`, `store.py`,
  `things_bpy.py`, `tests/test_things.py`, `tests/test_break.py` – start from them.
- `tasks/0749-study-review-mode.md` table "found by the independent tester" (the rename / model-update cases).
- CLAUDE.md section 6 (backward compatibility, `fields.json` kinds).

## Do

1. **Ids:** late ids (a name is enough to show, never to write – v3); the model update carries a joint's, cylinder's,
   mechanism's and lead motion's id; a cylinder keeps its own when the app rebuilds it; a lead motion's rows get one; a
   pasted label and a duplicated camera get a new one; a part link by id + CAD place.
2. **The folder** `<project>_review/` as in §8: `project.json`, one append-only `.frreview` file per writer, `in/`,
   `pictures/`; whole lines only on read; the fold of all files by counter, time, writer. The record line shape of §3
   (v3) – `core/review_store.py` owns it; 0774's proposals become records here (0780 connects them).
3. **What a customer never gets:** the travel check lists the folder when it lies inside something that is sent; the
   Client view reads nothing from it yet.
4. **Old projects** open unchanged and get ids at first save; `fields.json` kinds for the new saved fields.
5. Tests from the prototype plus the breaker's cases (renames into each other's names + model update; a copy; undo).

## Done when

- [ ] ids survive rename, model update, copy, undo – tests for each, on the crane, gantry and stress model
- [ ] the folder: written, read, folded; two writers on one folder never overwrite each other
- [ ] old projects open the same; compatibility tests green; `fields.json` kinds
- [ ] the breaker subagent's findings fixed or listed; merged after a green full run; report below filled in (model
      and effort used and whether that was right)

## Not in this task

UI of any kind; `handlers.py`, `animation.py`, `render.py`, `queue.py` (0777).

---

## Report (filled in by the chat that did the task)
