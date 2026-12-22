# 0777 – Review RV1: a try and its gate

**Who:** worker · **Status:** done (0.2.618) · **Branch:** `claude/gallant-dijkstra-bg5jz2`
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

- [x] every case of the tester's table is a test that passes; a real-app Ctrl+Z + autosave test
- [x] nothing tried reaches a saved file (test with save, autosave, crash-reopen)
- [x] breaker findings fixed or listed; merged after a green full run; report filled in (model and effort, right or not)

## Not in this task

Any panel or card (0779 shows the try); the checks' words (0778).

---

## Report (filled in by the chat that did the task)

**What changed.** New `blender/review_try.py` + `core/review_try.py` (no Blender). API for 0779 / RV7:
`open_try(scene, kind, ref, field, value, inside)` → the try (`said` = an open try reset first, `remarks`);
`apply_try(scene, store=None)` → the record (`title`, `before`, `tried`, `written` read back, `not_written` when the
project was never saved); `reset_try(scene)` → its one line; `blocked(scene)` → "A try is open: Boom highest angle 80°
– Apply or Reset" ('' = none); `try_on(scene, kind, id, name, field="")` → the question every other writer asks
(field "" = the thing is locked); `gate(scene, what)` raises `TryOpen`; `fields(scene, kind, ref)` = what a card may
offer. Buttons `fresing.review_try` (thing = a 0776 link as JSON, field, value as JSON), `fresing.review_try_apply`,
`fresing.review_try_reset`: one undo step each (pushed by `ops_panels.undo_step`). Kinds: joint (value, limits on / off,
the four limits, flip, axis, coupling ratio / offset), mechanism (its driving joint's value and limits), cylinder
(full stroke, closed length), lead motion (seconds), lead row (v0, v1, start, end, motion), step (target, start when
"at", seconds when its own, motion, on / off). The stamp `fr_try` on the scene names every value by kind + lasting id +
name + field (+ the animation / lead it is in); a stamp naming any other field reads as broken (`core.STORED`).
- **The gate:** `panels.install` puts `review_try.guard` round every `fresing.*` button with `UNDO` or `fr_try_gate`
  (563 + 28 buttons), unless the class says `fr_with_try = "<why>"` (34: looking, selecting, hiding, poses). Function
  level, as `compat.blocked()`: `animation.bake`, `render.prepare_still`, `queue.start` (both), the queue's copy of the
  project, `web3d.Job`, `ops_export_mesh.why_not`, `backups.wait_reason`. A refused button reports the line and opens a
  small window with Apply / Reset.
- **Saving:** save_pre takes every try out (all scenes read first, then put back; exact copies of every place when an
  axis / flip is tried), save_post / save_post_fail put them back exactly, one frame per save (a save inside another
  save's handlers keeps its own); `load_post` repairs a file that still carries a try (timer autosave, crash file) and
  says so once in `last_message`. New saved keys `fr_try`, `fr_try_saving` marked "stamp" in `fields.json`.
- **Not added:** a PC-check line, tour stop, function entry or guide section – there is nothing for the owner to click
  yet (the card is 0779's); 0779 adds them with the button.

**Tested.** `tests/test_review_try.py` (27, the study's B / r2 table ported: renames, an other joint renamed into the
tried name, a moved step, a name with `|` and quotes, NaN / inf, a removed joint, a hand edit under the try, a model
update under the try, one try at a time, put-back on every field of the crane, gantry and linkage within 0.01 mm, save
/ copy / failed save, a stamped file repaired, the gate on Build, render, export, backup, Duplicate step, Save),
`tests/test_review_try_core.py` (8), the breaker's `tests/test_review_try_break.py` (57). Real app
`tools/ui_test_review_try.py` (26 checks, 94 s): Ctrl+Z / Ctrl+Shift+Z take the try and its value together, the app's
Save and Build & play refuse, **Blender's real timer autosave** (1 minute) written with the try open opens with the old
value and one line, Reset and Apply one undo step each, Apply's record read back (70°). Also run: undo rule, Client
view, form window, registration, usage, backups, export, project name, travel check, panels, CI tools, function list.

**Breaker subagent** (Claude, worktree; saving, undo, autosave): 13 findings, 12 fixed and kept as tests – a NaN
elsewhere in the project left a tried value with no stamp; an axis / flip try with an exploded view shown put parts
back 3.69 m / 2.28 m off (now refused, and showing a view waits during a try); "Show every function" let through
(it adds steps); each save with an axis try drifted ~0.5 µm (29 µm after 60 saves; now exact); a Linked Copy scene lost
the tried pose at a save; a save inside another save_pre handler wrote the try into the outer file; a hand-edited
stamp could rename a joint or make it follow another; two tries open in two scenes. **Listed, not fixed (for RV7):**
Ctrl+Z after Apply brings the try back but the review folder keeps the "applied" record (it lies beside the project;
undo cannot reach it) – the record holds the value read back, so the change list can tell the project no longer
holds it.

**Runs:** first `[full run]` red on one test (`test_tour`'s stand-in context: the gate asked a non-scene for the
mark) – fixed; second `[full run]` red on one piece only (`test_tour`'s build time box, which main's own code
fails on the web machine too) – that job re-run alone: green. Claimed 0.2.618; the land's push ran full (14 min,
green); main had moved by task files only – merged, then fast-forwarded. 4 runs in all.

**Model and effort:** Opus · High – right: the save / undo / autosave interplay needed it; the breaker found what the
author's tests did not.
