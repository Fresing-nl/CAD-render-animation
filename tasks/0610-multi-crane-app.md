# 0610 – Multi-crane lift M2: in the app – the lift item, the generated lead motions, the master slider

**Who:** worker · **Status:** running (11 Dec, branch `claude/exciting-bohr-rpzya5`) · **Branch:** `task/0610-multi-crane-app`
**Started by:** lead, 11 Dec 2026 (study 0573 picked 10 Dec 21:55, all ★; prep P0610 `tasks/0610_prep/`) · **Model:**
Opus · effort High
**Area:** new `fresing_render/blender/lifting_multi.py`, `lifting_multi_table.py`, `lifting_multi_sets.py`,
`ui_lifting_multi.py`, `tests/test_lifting_multi_app.py`, `test_lifting_multi_table.py`, `test_lifting_multi_sets.py`,
`test_lifting_multi_break.py`, `tools/ui_test_lifting_multi.py`; additive: `props.py` (4 classes, `FRLeadMotion.made_by`,
`FRLifting.multi_lifts` / `multi_index`), `tests/data/compat/fields.json`, `ui_lead_motions.py` (ONE call in
`draw_menu`), `lifting.py` (`after_model_update`, load hook), `lifting_rig.py` (Hang on the hook refuses a load in a
lift), `handlers.py` (one call), a `CLASSES` tuple per new module (0585e); **`core/lifting_multi.py`: only `set_plan`**
(the lead's answer 5); appends to `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `docs/USER-GUIDE.md` (one
paragraph).
**Not:** the rest of `core/lifting_multi.py` (0609's – call it); `core/lifting_set.py`, `blender/lifting_gear.py`,
`gear_window.py` (0602 / 0605 / 0604); the drop-down's ◆, stop chips and `in_menu` filtering (**0572d**); the
"Multi-crane lift…" window, its tour stop, function entry and lesson step (**0611**); plan sheets (0612); the 3D page
(0613).

## Lead's answers to the prep's questions (DESIGN §10, 11 Dec)

1. **Hang on the hook refuses** a load that is in a multi-crane lift, in one sentence that names the lift – as the
   prototype. Taking the load over is not wanted.
2. **0610 walks the set graph itself, read-only** (`holds_from_set`), and does not change `lifting_set.problems` (0605's
   lane). Two starts in one gear-window set stay refused there until 0611 / a follow-up asks for it.
3. **The PC-check line `lifting.multi_slider` is in 0610** (owner's rule: what he can see gets its line in the same
   task); the tour stop comes with 0611's window.
4. **Deleting the master in the lead-motion editor** asks first ("This deletes the multi-crane lift …") and then deletes
   the lift.
5. **`set_plan`:** 0609 merged without it – 0610 adds the public `Lift.set_plan(poses, lowered=None)` in
   `core/lifting_multi.py` (about 5 lines + a test), nothing else in that file.

## Design (worker, 11 Dec – the subagents' brief)

Base: the prototype (`prep/0610-multi-crane-app`) taken over; `Lift.set_plan` added to 0609's core (lead's answer 5).

**Files and owners** (one owner per file; subagents never push, merge, bump the version or touch `TASKS.md`):

| Piece | Files | Owner |
| --- | --- | --- |
| A | `blender/lifting_multi.py` (item, core lift, Propose / Check / Delete, `master_of` / `slider_of` by tag, `problems`, hooks, operators `fresing.multi_propose` / `multi_check` / `multi_remove`), `props.py`, `core/lifting_multi.py` (`set_plan` only), `fields.json`, `tests/test_lifting_multi_app.py`, the hooks in `lifting.py`, `lifting_rig.py`, `ops_lifting_rig.py`, `ops_lead_motions.py` | worker |
| B | `blender/lifting_multi_table.py`, `tests/test_lifting_multi_table.py` | subagent B (Opus) |
| C | `blender/lifting_multi_sets.py`, `tests/test_lifting_multi_sets.py` | subagent C (Opus) |
| D | `blender/ui_lifting_multi.py`, the one line in `ui_lead_motions.draw_menu`, `tools/ui_test_lifting_multi.py` | worker |
| E | `tests/test_lifting_multi_break.py` | subagent E (did not write A–D) |

**Interfaces between them** (units: slider %, kg, degrees for rope angles, metres in the world):

- `lifting_multi` (A) → B / C / D: `lifts(scene)`, `find`, `by_uid`, `of_load`, `core_lift(scene, it, with_motions=True)`
  (`lift.plan` None = not playable), `master_of(scene, it)`, `slider_of(scene, it)` (the joint; its `motion` is the
  driver source), `body_objects(scene, it)` → `[[body 0 objects], [body 1 objects] …]`, `problems(scene, it)` → words,
  `touched(scene, it)`.
- `lifting_multi_table` (B) → A / D: `drive(scene, it, lift, pr=None)` (inline: table + 7 drivers per body + attach +
  bars), `remake(scene, it)` → bool, `schedule(scene, it)` (a job in the UI – modal timer, ~10 samples a step, progress;
  inline in a background Blender), `working(scene, it)` → bool / progress, `readout(scene, it, pct)` →
  `[(crane, share kg, use 0–1, rope °, status)]` from the cache (`[]` before the table is there), `ready(it)`,
  `attach` / `detach(scene, it)`, `hang_empty(scene, it, body)`, `hang_empties`, `tagged(it)`, `remove_objects`,
  `forget(uid=None)`, `load_matrix(scene, it, body=0)`. Constants `TAG`, `HANG`, `CON`.
- `lifting_multi_sets` (C) → A / B: `core_parts(scene, it, load)` → `(holds, spreaders, links)` for `MM.Lift` when the
  load hangs from a gear-window set whose starts are given to cranes (`FRMultiLiftCrane.start` = the start node's id),
  else None (Rigging's sling: the hold rows); `holds_from_set(scene, it)` → `[(point name, crane)]` walked read-only
  from each start down to the lift points (`FRLiftPoint.node`); `spreader_objects(scene, it)` → the objects each
  spreader body's hang empty carries. Never edits `core/lifting_set.py` / `gear_window.py` (lead's answer 2).
- `ui_lifting_multi` (D): `draw_shares(layout, scene, lm)` – nothing unless `lm` is a lift's master; per crane share t +
  %, use %, rope °, status colour; "Working out the lift…" while `working`; the lift's first problem in words.

**Decisions taken:** the slider joint sits on its own tagged empty "FR multi slider <lift>" (not a crane's root: taking
a crane out leaves the slider); a crane taken out → the load comes off its hang (plays nothing) and `problems` says so;
a model update → loads detached before (`before_model_update`), re-attached and the table re-made after; a reopen →
the drivers came with the file, the bars' table is re-made by `schedule`.

## Read first

- `tasks/0610_prep/DESIGN.md` (**the design: the slider joint + table drivers, the saved fields, the interfaces 0611
  needs, the pieces**) and `measure_table.txt`, `prototype_run.log`.
- The prototype on **`prep/0610-multi-crane-app`**: `blender/lifting_multi.py`, the `props.py` classes,
  `tests/test_lifting_multi_app.py` (1/1 green, 7 s), `fields.json` kinds. Take them (DESIGN §8), don't re-invent.
- `tasks/0609/MULTI-LIFT-API.md` (units, `start_values`, `plan_share` vs `moment`, problem sentences, §5 fields).
- Study 0573 report §2 (picks), §3 (the window – what 0611 will ask of you), §5 (events).
- 0572b's report (`lead_motions.add / set_rows / set_stops / apply / remove`); 0232's `lifting_rig.py` (Child Of hang).

## The owner's picks this task builds (10 Dec 21:55)

1 a multi-crane lift is one item in the plan · 4 played live: the load hangs where the cranes put it · 6 events found
and named, the user's names kept · 13 one master slider in the Lead motions drop-down and the Client view, with each
crane's share.

## The work

1. **0609's core on `main`**; add (or ask 0609's follow-up for) a public `Lift.set_plan(poses, lowered=None)` – the
   prototype used the private `MM._Plan` after a reopen. Say in the report which.
2. **Piece A – the item and Propose** (worker): the props classes and `blender/lifting_multi.py` from the prototype;
   `master_of` / `slider_of` by tag, not only by stored name; operators `fresing.multi_propose`, `multi_check`,
   `multi_remove` (undo steps; Ctrl+Z after Propose tried in the real app – CLAUDE.md §8, 0565); `fields.json`
   re-recorded + marked (DESIGN §2).
3. **Piece B – the table job** (`lifting_multi_table.py`): the played hang every 1 % + keys + events → 7 table drivers
   per load body (one empty per body: a spreader too) + the readout cache; a modal job (progress, ~10 samples a step)
   after a reopen, a touch-up and a model update; inline after Propose when the lift is small. Optional: refine where
   two samples' load places differ by > 5 mm.
4. **Piece C – sets** (`lifting_multi_sets.py`): a crane row's start node in a gear-window set; `holds_from_set` walks
   the graph read-only (DESIGN §5; question 2).
5. **Piece D – the bars** (`ui_lifting_multi.draw_shares`): under the master's slider in the drop-down and read-only in
   the Client view: per crane share t + %, use %, rope °, status colour; "working out…" while the table is made. One
   line in `ui_lead_motions.draw_menu` calls it (0572d owns the rest of that file). A real-app test drags the slider.
6. **Hooks:** Hang on the hook refuses a load in a lift (one sentence); a crane removed → the lift says so and plays
   nothing; a model update moves the Child Of to the new part objects; deleting the master in the editor asks and
   deletes the lift (question 4).
7. **Piece E – independent tests** by an agent that did not write A–D (DESIGN §7).
8. **PC-check line** `lifting.multi_slider` (question 3), `MIN_LINES_FULL` + 1. Guide: one paragraph under Lead
   motions ("A multi-crane lift's slider"); the window's section comes with 0611.

**Pieces and models:** A Opus · High (worker) → B Opus · High, C Opus · Medium, D Sonnet · Medium side by side → E Opus
· Medium. At most 3 subagents at a time.

## Done when

- [ ] Two library cranes + a load: Propose gives one lead motion per crane phase (not in the menu) + one master; the
      master slider moves the cranes as 0609 proposed and the load within 1 mm of the played hang (≤ 5 mm after Build)
- [ ] The load follows with scripts off (simple-expression drivers only) – in the queue and the Client view too
- [ ] Check: events on the master as stops; a renamed event keeps its name after a new Check and a reopen
- [ ] Reopen: the same shares (within 0.1 %); the table re-made by itself
- [ ] A generated motion edited → "touched"; deleted → said; the master renamed → still found
- [ ] Delete the lift → its motions, slider joint, empty and constraints are gone, the load back where it stood
- [ ] Share bars in the drop-down and read-only in the Client view, < 1 ms a draw
- [ ] `fields.json` recorded and marked (no "guess")
- [ ] Tests added; full suite passes; PC-check line; guide paragraph
- [ ] Report below filled in (subagents named, what was re-done)

## Not in this task

The window (0611), the drop-down's ◆ / stop chips / `in_menu` (0572d), plan sheets (0612), the page (0613), overhead
cranes (0614), hoists (0615), `core/lifting_set.py` (0602 / 0605).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
