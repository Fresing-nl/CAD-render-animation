# 0572b – Lead motions L2: the app – a lead motion's row may run another lead motion (saved fields, the lookup, children follow, rename / Delete, the step "to stop")

**Who:** worker · **Status:** running (claude/task-0572b-cad-render-f68fo9, 8 Dec) · **Branch:** your own
(`task/0572b-lead-motions-app` or the session's)
**Started by:** lead, 8 Dec 2026 (study 0572 picked 7 Dec 21:46, all ★; 0572a's report "For 0572b") · **Model:** Opus ·
effort High
**Area:** `fresing_render/blender/props.py` (`FRLeadRow`, `FRLeadMotion`, a new `FRLeadStop`, `FRAnimBlock`, the
`_renamer("lead")` branch), `blender/lead_motions.py` (`to_core`, a lookup, `leaf_joints`, every `r.joint` place in it),
`blender/ops_lead_motions.py` (`fresing.lead_remove`'s question, `fresing.lead_row_here` l. ~492), the `r.joint` places
in `blender/ui_lead_motions.py` (l. ~138–146, 271–272, 300–303 – **read-side only**, no new UI) and
`blender/web3d_lead.py` (l. ~106–108, 171 – leaf joints only, no new page data), `blender/animation.py` (the LEAD
step: `lead_stop` at Build, its label), `tests/data/compat/fields.json` (`tools/compat_fields.py --record`), tests.
**Not:** `core/lead_motions.py` (0572a's – call it, don't change it; a real bug there: fix it in the smallest way and
say so in the report); the edit window with bars, the buttons (All at once / One after another / Add pause / Put it
after / Make the way back / Record's UI), the warning line, guide section, tour stop, PC-check line, function entry =
**0572c**; ◆ in the drop-down, stop chips, Show in the menu, Show every function's leave-out, Client view = **0572d**;
the 3D page's child rows / menu / stops (`core/web3d_lead.py`, `fr_page.js`) = **0572e**; the clash check along the
slider = later (pick 11).

## Read first

- `tasks/0572-study-lead-motions-of-lead-motions.md`: **the owner's picks table at the top**, report section 1 (the
  data table + rules, renamed / deleted child, model update), 5 (Animation step, 3D page, Client view), 7 (you are B2).
- `tasks/0572a-lead-motions-core.md` **Report**: "The API", "For 0572b", "Words for 0572c" (the sentences you show in
  this task's problem lines), "Open points".
- CLAUDE.md section 6 (old projects, saved data small, enum numbers explicit).

## Facts on `main` (lead, 8 Dec 11:3x – check, don't trust)

- `blender/lead_motions.to_core(lm)` (l. 84) builds `core.Row(r.joint, …)` from every row; `values_at` (l. 138) calls
  `core.values(to_core(lm), pct)` without a lookup.
- `r.joint` read directly: `lead_motions.py` l. 85, 92 (`row_problem`), 155 (`apply`), 310 (`status` / `moved_by`), 348
  (`set_rows`), 428 (`add_row`), 448–449 (`joint_renamed`), 506–512, 546–553, 646 (`bake_step`'s warning);
  `ui_lead_motions.py` 138, 145–146, 271–272, 300–303; `ops_lead_motions.py` 492; `web3d_lead.py` 106–108, 171.
  `usable(scene, lm)` (l. 102) returns `(row, joint)` pairs.
- `FRLeadRow` (props l. ~1466): `joint`, `v0`/`v1` (+ angle / dist views), `start`, `end`, `easing` (EASE_ITEMS,
  default SMOOTH), `stage`. `FRLeadMotion` (l. ~1498): `name` (`update=_renamer("lead")`), `description`, `seconds`,
  `position`, `rows`, `rows_index`. `FRAnimBlock`: `lead`, `lead_use_from`, `lead_from`, `lead_to` (l. ~1959–1965).
- `reimport.py` has no lead-motion code (the study grepped it 7 Dec).
- No open branch touched `blender/lead_motions.py`, `ops_lead_motions.py`, `ui_lead_motions.py`, `web3d_lead.py` or
  `animation.py` at 11:3x. `props.py`: 0553a (merging now), 0551h and 0551b add their own fields – whoever merges
  second merges main and keeps both. `fields.json`: 0508, 0575 record theirs – the same.

## The work

1. **Saved fields** (all new names, enum numbers explicit, defaults = today's behaviour – the study's table):
   `FRLeadRow.kind` enum `JOINT` = 0 (default), `LEAD` = 1 · `FRLeadRow.child` string · `FRLeadRow.child_from`,
   `child_to` float PERCENTAGE 0 / 100 (to < from = backwards) · new `FRLeadStop` (`name`, `at` %) and
   `FRLeadMotion.stops` (collection) · `FRLeadMotion.in_menu` bool True · `FRAnimBlock.lead_stop` string "" (empty =
   `lead_to` as today). A new child row sets easing LINEAR in code (the enum default stays SMOOTH). `v0` / `v1` unused
   for LEAD rows. Record them with `tools/compat_fields.py --record`, marked "choice"; a test that a project saved
   before this task (a joint-only lead motion) loads and plays bit for bit the same.
2. **The lookup and `to_core`:** `to_core(lm)` writes `core.ChildRow` for LEAD rows, stops and `in_menu`; one helper
   (e.g. `lib_of(scene)` → `lambda n: to_core(s.lead_motions.get(n))` or a dict built once per call – measure which is
   cheaper on the slider drag) passed to **every** core call that takes `lib` (`values`, `joints_of`, `position_of`,
   `start_from`, `step_values*`, `samples`). A joint-only lead motion goes through exactly today's path.
3. **`leaf_joints(scene, lm)`** (= `core.joints_of(to_core(lm), lib)`) and use it at **every** `r.joint` place above
   that means "the joints this lead motion moves" (`apply`, `usable`, `status` / `moved_by`, `bake_step`'s warning,
   the UI's moved-set lines, `web3d_lead`'s usable sets). Places that mean "this row's own joint" (`set_rows`,
   `add_row`, `joint_renamed`, the row label) stay per row and skip LEAD rows. A LEAD row's problem line comes from
   `core.problems(lm, lib)` (missing / itself / loop / too deep – 0572a's sentences word for word).
4. **Children follow** (pick 8): dragging or playing a composite sets each child's slider to
   `core.child_positions(lm, pct, lib)` (nested too) without starting the child's own update loop; the child's
   "moved by" keeps 0309's text and rule (`moved_by` unchanged). A child moved by hand afterwards: the composite shows
   "moved by" as today.
5. **Rename / Delete:** `_renamer("lead")` also renames `child` in every LEAD row, and stops named in a step
   (`lead_stop`) when a stop is renamed (a small helper 0572c's window will call). `fresing.lead_remove` on a lead
   motion that others run (`core.used_in`) asks: "“Boom up” is used in Set up for work, Rig up – remove its bars there
   too?" – Remove (its bars go, their places stay as pauses) / Cancel; undo brings both back. A child missing anyway
   plays as skipped (never an error) and shows the problem line.
6. **The LEAD step "to stop":** with `lead_stop` set, Build resolves it via `core.stop_named` (missing stop: the
   step's warning line "the stop “…” of “…” is no longer there – the step goes to 100 %", today's warning style);
   the step's label "Boom up: where it is → After Outriggers"; "From where it is" and `bake_step` go through the
   lookup. A field to pick the stop in the step's panel: **one** row (a search / drop-down of the stops; empty = the
   % field as today) – nothing more in the UI.
7. **Model update:** a check (test) that after a model update that removes a child's joint, the composite resolves to
   fewer joints and shows that row's problem (no crash, no lost rows).
8. **Speed:** the slider drag of a composite with 10 children × 10 joints on the stress model: ms per drag event before
   / after (Blender's own redraw excluded) – the report; the bound in a test: ≤ 5 ms for the values + positions in
   Python on the web machine.

## Tests

- pytest: fields (defaults, enum numbers), `to_core` round trip for joint and LEAD rows, the lookup with a missing /
  renamed child, `leaf_joints`, Delete's question + undo, rename, `lead_stop` resolution and its warning, old project
  bit for bit, the drag bound.
- real app (the lane's motion group): a composite of two children dragged 0 → 100 % moves the children's joints as
  the core says and sets their sliders; Build of a LEAD step "to stop" keys the right values; save + reopen keeps
  kind / child / range / stops / in_menu / lead_stop.
- Run the existing `test_lead_motions*.py`, `test_web3d_lead*.py`, and the animation lane's tests unchanged and green.

## Done when

- [ ] the saved fields with explicit enum numbers, recorded in `fields.json`; old projects play bit for bit the same
- [ ] the lookup everywhere the core takes `lib`; `leaf_joints` at every "joints it moves" place
- [ ] children follow; rename and Delete (with its question and undo); missing children skipped with the problem line
- [ ] the LEAD step "to stop" (one row in the step's panel, Build, label, warning)
- [ ] the drag ms in the report; tests green on GitHub; merged with a version (CLAUDE.md 7)
- [ ] report: "In short", "For 0572c" (the functions the window calls: stop rename helper, Delete question, the lookup,
      where the warning line reads from), "For 0572e" (what `web3d_lead` now gets), "Open points"
- [ ] TASKS.md: this row done; **0572c** "brief by the lead (0572b done)"; **0572e** the same

## Report (filled in by the chat that did the task)
