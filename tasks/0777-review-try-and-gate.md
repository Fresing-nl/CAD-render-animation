# 0777 – Review RV1: a try and its gate

**Who:** worker · **Status:** open – waits for 0776 · **Branch:** `task/0777-review-try-and-gate`
**Started by:** lead, 21 Dec 2026 (study 0749's RV1) · **Model:** Opus · effort High (a tried value must never reach a
saved project)
**Area:** new `blender/review_try.py` and tests; shared: `handlers.py`, `animation.py`, `render.py`, `queue.py`, the
exports (each one call to `review.blocked()`, as `compat.blocked()`) – a full run.
**Not:** the checks (0778), the UI (0779), the change list (RV7).
**Waits for:** 0776 merged (the ids and the folder). Runs beside 0778.
**Independent check:** a **Claude breaker subagent** (saving, undo, autosave) plus the second AI's review after merge.

## Goal

A value can be tried on the model (a limit, an axis, a speed) to see the motion, and nothing counts until Apply: Save,
Build, render, the queue and every export refuse while a try is open; Ctrl+Z, the timer autosave and a crash never leave
a tried value in a saved file.

## Background (read only these)

- `tasks/0749/DESIGN.md` section 4 and its v2 / v3 changes; the prototype `tasks/0749/proto/changes_bpy.py`,
  `tests/test_break.py` on the branch `claude/confident-mccarthy-3m80u6`.
- The tester's table in `tasks/0749-study-review-mode.md` (a try that reached a saved project after a rename; Duplicate
  on a tried step; the change list's words).
- `compat.blocked()` as the pattern.

## Do

1. One open try at a time; a try locks its **thing**, not only its value (renames, Duplicate, every button that copies
   or reads the tried thing asks the gate).
2. `review.blocked()` asked by Save, Build, render, queue, exports; a plain sentence names the open try and offers
   Apply / Reset.
3. The repair at opening: a file that still holds a try (crash, old build) opens with the value before the try and a
   line saying so.
4. One undo step at open, Apply and Reset. A real-app test with Ctrl+Z and the timer autosave (as 0749 emulated).
5. Each Apply writes its record into the review folder (0776) with the value read back.

## Done when

- [ ] every case of the tester's table is a test that passes; a real-app Ctrl+Z + autosave test
- [ ] nothing tried reaches a saved file (test with save, autosave, crash-reopen)
- [ ] breaker findings fixed or listed; merged after a green full run; report filled in (model and effort, right or not)

## Not in this task

Any panel or card (0779 shows the try); the checks' words (0778).

---

## Report (filled in by the chat that did the task)
