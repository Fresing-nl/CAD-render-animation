# 0572b – Lead motions L2: the app – a lead motion's row may run another lead motion (saved fields, the lookup, children follow, rename / Delete, the step "to stop")

**Who:** worker · **Status:** done – 0.2.427 (claude/task-0572b-cad-render-f68fo9) · **Branch:** your own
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

- [x] the saved fields with explicit enum numbers, recorded in `fields.json`; old projects play bit for bit the same
- [x] the lookup everywhere the core takes `lib`; `leaf_joints` at every "joints it moves" place
- [x] children follow; rename and Delete (with its question and undo); missing children skipped with the problem line
- [x] the LEAD step "to stop" (one row in the step's panel, Build, label, warning)
- [x] the drag ms in the report; tests green on GitHub; merged with a version (CLAUDE.md 7)
- [x] report: "In short", "For 0572c" (the functions the window calls: stop rename helper, Delete question, the lookup,
      where the warning line reads from), "For 0572e" (what `web3d_lead` now gets), "Open points"
- [x] TASKS.md: this row done; **0572c** "brief by the lead (0572b done)"; **0572e** the same

## Report (filled in by the chat that did the task)

**Done 8 Dec 2026** (web session, 4 cores, Opus). Files: `blender/props.py` (the fields), `blender/lead_motions.py`
(`to_core`, `lib_of`, `all_core`, `leaf_joints`, `usable`, `left_out`, `child_problem`, `problems`, children follow,
`add_child_row`, `set_stops`, `child_renamed`, `stop_renamed`, `used_in`, `remove`, `delete_question`, `step_to`),
`ops_lead_motions.py` (Delete's question, Use where it is), `ui_lead_motions.py` (read side + the step's stop row),
`web3d_lead.py`, `part_rows.py` (the highlight of a lead motion / a child row: its leaf joints – a small addition
outside the brief's list), `tests/data/compat/fields.json`, `tests/test_lead_motions_composite.py` (new, 12 tests),
`tools/ui_test_lead_composite.py` (new real-app test, group motion, 17 checks), `tools/measure_lead_motions.py`
(`usable` now gives joints).

### In short

- **Saved fields** as the study's table: `FRLeadRow.kind` (JOINT = 0 default, LEAD = 1), `child`, `child_from` 0,
  `child_to` 100; `FRLeadStop` (`name`, `at`) and `FRLeadMotion.stops`; `FRLeadMotion.in_menu` True;
  `FRAnimBlock.lead_stop` "". Recorded with `tools/compat_fields.py --record`, all marked choice. A new child row
  (`add_child_row`) is LINEAR; the enum default stays SMOOTH.
- **A joint-only lead motion goes exactly today's path:** `to_core` gives the same `core.LeadMotion` (`==`), its values
  at 201 positions and its Build keys are `==` to before, also after save + reopen (the new fields read their
  defaults – a file saved before this task has none of them, which is the same thing). The 69 existing lead-motion
  tests and 104 of the web page / part rows / compat / model update / form window files pass unchanged.
- **The lookup:** `lib_of(scene)` = a function name → core lead motion, each read once per lookup (one per drag event,
  Build step, note); a joint-only lead motion never asks it. Measured against a dict of all lead motions built per
  event (`all_core`), 10 children + 20 other lead motions in the project: 0.28 vs 0.40 ms per event – the lazy one is
  used. `all_core` (a dict) only where the core looks upwards (loop / too deep, `used_in`).
- **`leaf_joints` / `usable`** (now a list of joint items) at every "joints it moves" place: `apply`, `status` /
  `moved_by`, `places_before`, `step_start`, `bake_step`, `_moves`, `show_every_function`, the step panel's lines and
  `_same_joint_steps`, `web3d_lead`'s usable sets, the part highlight. Per-row places (`set_rows`, `add_row`,
  `joint_renamed`, Use where it is, the row label) skip or handle LEAD rows.
- **Children follow** (pick 8): `apply` writes each child's slider (`core.child_positions`, nested too) as a plain
  value – the child's update does not run. A child moved by hand afterwards: the composite says "moved by <child>"
  (0309's rule and text; tested in pytest and the real app).
- **Rename / Delete:** a renamed lead motion is followed in every row that runs it; a renamed stop in every step that
  goes to it (`FRLeadStop.name`'s update, through `stop_renamed`). Delete asks "“Boom up” is used in Set up – remove
  its bars there too?" (Remove / Cancel) when others run it; their bars go, the other rows keep their windows (the
  places stay as pauses); one Undo brings both back (real app). A missing / looping / too deep child plays as skipped
  and its row shows 0572a's sentence word for word.
- **The step "to stop":** one row in the step's panel – To % greyed when a stop is picked, the stop search beside it
  (shown when the lead motion has stops or the step names one; red when the stop is gone). Build resolves it with
  `core.stop_named`; label "Set up: where it is → Boom done"; a gone stop: "the stop “…” of “…” is no longer there –
  the step goes to <To> %" (the brief said 100 %: the step goes to its To value, which is 100 % unless the user set
  another – the sentence says the real number).
- **Model update:** the crane updated to revision B, then the child's joint removed (as the existing 0309 test does –
  revision B keeps every joint): the composite keeps both rows, resolves to one joint, `left_out` names "Trolley:
  missing", the slider and Build work, Build warns.

### Speed (stress model, 11,228 placed parts, Draft, Blender as a Python module, web session 4 cores)

100 rotate joints on parts spread over the model; "before" = one lead motion of the same 100 joint rows (what a lead
motion was before this task), "after" = a composite of 10 children × 10 joints. Per drag event (slider set + `apply` +
`view_layer.update()`, no drawing), median of 40, two rounds each:

| Lead motion | ms per drag event | slowest | of it in Python (`apply`) | values + positions alone |
| --- | --- | --- | --- | --- |
| plain, 100 joint rows (before) | 42.2 / 54.3 | 64–73 | 2.3 / 2.8 | 0.20 |
| composite 10 × 10 (after) | 47.0 / 55.2 | 72–77 | 2.7 / 2.8 | 0.47–0.48 |
| composite, children's sliders not written | 54.3 / 55.1 | 62–74 | 2.8 / 3.4 | 0.37–0.47 |

Blender's own scene update of the 11,500 objects is ~40–50 ms of every event and swings ±7 ms between identical rounds;
the composite adds ~0.3 ms of Python; writing the children's sliders costs nothing measurable. The test bound (values +
positions ≤ 5 ms, crane scene): 0.27 ms. Real app (crane, the slider's setter): 0.10 ms median.

### For 0572c (the edit window)

- **The lookup:** `lead_motions.lib_of(scene)` for any core call; `lead_motions.all_core(scene)` when the core must
  look upwards (`core.can_hold`, `core.used_in`, `core.warnings` for the depth check).
- **Add:** `lead_motions.add_child_row(scene, lm, child, start, end, p_from, p_to)` – refuses with 0572a's sentence
  (RuntimeError), sets LINEAR, moves the model. For the Add list's greyed entries call `core.can_hold(lm.name, name,
  all_core(scene))`.
- **Bars from the core's buttons:** `core.set_windows(to_core(lm), …)` gives windows – write them back with
  `lead_motions.set_rows(lm, rows)` (takes `core.Row` and `core.ChildRow`) or set `start` / `end` inside
  `lead_motions.quiet()`; `set_stops(lm, stops)` for "Stops at the bar ends"; Make the way back:
  `lead_motions.add(scene, name)` + `set_rows` / `set_stops` with `core.way_back(to_core(lm))`.
- **Stops:** rename one by setting `stop.name` (its update calls `stop_renamed`), or call
  `lead_motions.stop_renamed(scene, lm_name, old, new)` directly.
- **Delete:** `lead_motions.delete_question(scene, name)` ('' = no question) and `lead_motions.remove(scene, index)`;
  `fresing.lead_remove` already asks.
- **The warning line** reads `core.warnings(to_core(lm), all_core(scene), unit_of=lambda j, v:
  lead_motions.unit_text(scene, j, v))`; the bad rows alone: `lead_motions.problems(scene, lm)`, one row:
  `lead_motions.row_problem(scene, row, lm)`; what Build leaves out: `lead_motions.left_out(scene, lm)`.
- Today's editor shows a LEAD row as its child's name with "from → to %  window  stage" and, picked, a Lead motion
  search with From / To – a stand-in until the bars.

### For 0572e (the 3D page)

`web3d_lead.read` now takes each lead motion's usable **leaf** joints, but keeps only **joint rows** in the page data:
a composite's child rows are left out (a composite with only child rows is not on the page; its children are, with
their own sliders and clips). No new page data. 0572e adds the child rows (`{"m": k, …}`), `menu` and the stops, and
can use `lib_of` for `position_of(…, lib=)`.

### Tests and runs

- `tests/test_lead_motions_composite.py` (12 tests, ~13 s): fields + enum numbers, `to_core` round trip both ways
  (+ `to_data` / `from_data`), a composite dragged at 6 positions = the core's values and children's positions, "moved
  by" after a child moved by hand, nested two levels + a joint row beside children + loop / itself refused, a missing
  child, rename of a child and of a stop + save / reopen, Delete's question and its bars, the step to a stop (keys,
  label, the gone stop's warning), From where it is / notes through the lookup, the model update, a joint-only lead
  motion `==` before and after save + reopen, the drag bound.
- `tools/ui_test_lead_composite.py` (real app, 17 checks, ~20 s): drag 0 → 100 % (joints and children's sliders),
  "moved by", Delete + one Undo, Build of a step to a stop (keys, label), save + reopen.
- Locally also: `test_lead_motions.py`, `_compose`, `_core`, `test_web3d_lead*.py`, `test_part_rows.py`,
  `test_compat_projects.py`, `test_compat_fields.py`, `test_update_keeps_objects.py`, `test_form_window.py`; tooltip
  check strict (0 missing); `ci_precheck.py`.
- GitHub: 2 runs, both full and green on the first try – the branch's `[full run]` (48043658208) and, after the
  merge of `main`, the version push 0.2.427 (48080468860; full, not a catch-up: `main` brought `props.py` changes of
  other tasks). One conflict when merging `main`: `tools/ci_real_app.py` (0553a's clickpick, 0564's viewnav and this
  task's leadcomposite all in the motion group; kept all three). The claim took ~2.5 h of waiting behind 0508, 0575 and
  0566.
- Subagents: none. Independent review: skipped (no Windows code; every existing answer unchanged and tested).

### Open points

- No UI makes a child row or a stop yet (0572c); the drop-down still lists every lead motion – `in_menu` is saved but
  not read (0572d).
- `row_problem` of a LEAD row builds the core form of every lead motion (the depth check looks upwards): fine for the
  editor's few rows; 0572c's strip should call `core.warnings` once per redraw-worthy change, not per row per redraw.
- "Too deep" counts the lead motions above the parent, as `core.problems` does: a lead motion that plays fine alone
  shows the problem when something above it makes the chain 5 deep.
- `usable()` now returns joint items, not (row, joint) pairs – the only callers outside the lane's files were
  `tools/measure_lead_motions.py` (changed) and none in `pccheck/` or `tour.py`.
