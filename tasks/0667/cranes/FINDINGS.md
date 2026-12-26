# 0667 – cranes and multi-crane lifts (0609, 0617, 0610, 0612, 0661, 0660): findings

Reviewer agent "cranes", 14 Dec 2026, 4-core web machine, Blender 5.2.3 as a Python module (no real-app run was needed
for the findings below). Proofs and what they printed: `proofs/README.md` (the worker re-ran the two FAIL proofs of #1
and #2: both fail on `main`). Line numbers on today's `main`.

#### 0610 multi-crane lift: one slider for the whole lift (0.2.467)
1. **W** `blender/lifting_multi.py:263` (`core_load`: the load's mass × contingency) + `:220` (`core_crane`: each crane's
   `Plan` from `lifting_path.numbers`, which carries `contingency=load.contingency` and `rigging_kg=` the WHOLE rigging) →
   `core/lifting_multi.py:494–503` (`Crane.rows` / `readout`: `Checks.at` multiplies the share by the contingency again
   and adds all the rigging to every crane). Each crane's hook load, chart use (C1), Tandem limit row, the share bars' use
   and the sheets' "Use of chart" / worst table are too high: contingency squared and the rigging counted once per
   crane. 12 t beam on two AT-100s, contingency 1.10, a 2-leg chain sling (67.8 kg): share 6 600 kg each (right), gross
   8 327.8 kg each – by hand 6 600 + 33.9 + 1 000 (hook block) = 7 633.9 kg (+9 %). Conservative, but the printed number
   is wrong and a planner may refuse a lift that is fine. With contingency 1.0 and no sling (every test, the PC-check
   lines) it does not show. **Proven** (`proofs/test_hook_load_contingency.py`, FAILS).
2. **W / K** `blender/lifting_multi_table.py:88–90` `_use`: `m.row(k, "TANDEM") or m.row(k, "C1")` – the TANDEM row is
   always there, so the chart fallback never runs: with no tandem limit entered the share bar says "use –", while
   `ui_lifting_multi`'s docstring and the guide (`docs/guide/090-motion/110-lead-motions.md:116–117`: "of its chart when
   no limit was entered") promise the chart use. West: bar use nan, chart use 36.5 %. **Proven**
   (`proofs/test_bar_use_without_limit.py`, FAILS; also seen in `proofs/old_project_open.py`).
3. **S** `blender/lifting_multi.py:227–239` `_rest_box`: `ob.children_recursive` per top object of the load (a search of
   the whole file each, CLAUDE.md "Things learned"). A load of 1,170 separate parts in an 11,336-object project:
   `_rest_box` 3.25 s, `core_load` 2.74 s – paid at every `core_lift`: Propose, Check, the table job, the sheets,
   `ML.moment`. A load of one sub-assembly costs one call (fine). Fix: one `tree_maps` map per operation. **Proven**
   (`proofs/core_load_cost.py`).
4. **K** The multi-crane lift cannot be made by a user yet: `fresing.multi_propose` / `multi_check` / `multi_remove` are on
   no button (only `pccheck/lines/lifting.py:430` calls `lifting_multi.add`; the window is 0611), but the guide describes
   it as there – "Propose again to have them worked out" (`docs/guide/090-motion/110-lead-motions.md:113–124`) and
   0612's section (`docs/guide/130-lifting.md:545–`). Say "comes with the Multi-crane lift window (0611)" until then.
   Reading (grep).
5. **U (suspected)** `blender/lifting_multi_table.py:430–433, 544–571`: the table job writes the hang empties' drivers and
   the Child Of constraints from a timer (after a reopen, a model update, a touch-up, a big Propose's full table) with no
   undo step of its own – the shape of the 0565 rule (IDs changed after the last undo step). No crash found: the job
   creates no new ID that undo could free, and the next look re-makes a stale table. Reading.
6. **T** `tests/test_lifting_multi_break.py:633` "a model update" calls `before_model_update` / `after_model_update` by
   hand; in the app `lifting_multi.before_model_update` runs inside `lifting.after_model_update`
   (`blender/lifting.py:1223`), after the update has read the parts. A REAL update works all the same (checked fine
   below), so this is only a test that does not test the app's order. Reading + proof.

Checked and fine: the saved fields (`FRMultiLift*`, `FRLeadMotion.made_by`) are all in `fields.json` as choices
(`tests/test_compat_fields.py` 17 passed; no enum); a 0.2.455 project opens, adds, proposes, checks and writes its sheets
with no traceback (`proofs/old_project_*.py`); a real model update with the slider at 50 % (pump skid on two AT-100s: 27
parts kept, rest places 0.0 mm, the load 0.0 mm from the played hang – `proofs/test_multi_model_update.py`); the operators
carry `UNDO` and no `fr_client_view` (refused in the Client view; the share bars only read); 4 cranes and a second lift
on one load are refused in words; the share bars' 0.5 s look reads only the lift's own top objects.

#### 0609 groundwork for lifts with two or three cranes (0.2.456)
No findings of its own: every number checked by hand agrees (tables below), and its rows and words are right in metric
and imperial. Finding 1 comes from the app side handing it a `Plan` with a contingency and rigging the core does not
expect. The API document (§1) says `Crane.plan.load_kg` is set by the core, but not that the plan's contingency must be
1 and its rigging only that crane's; one line there would have avoided it.

#### 0612 plan sheets for a multi-crane lift (0.2.502)
No findings of its own. The sheets print what the core gives (so finding 1's chart use shows on them). Share, chart
capacity, gross, radius, limits and the band in metric and imperial = hand (`proofs/sheet_numbers.py`). Checked and fine:
`data` runs `gather` inside `units.using(project units)`, so the rows' words and the page agree; "not entered" in red and
"cannot be signed" without a tandem limit; the DXF names replace only this lift's files.

#### 0660 a crane moves smoothly; its drawing on the ground has a button (0.2.508)
7. **S** `blender/lifting_zones.py:347–368` `_scene_part` (+ `SAME_LOOK = 0.1` at `:322`): with the crane standing STILL,
   every live look more than 0.1 s after the last pass walks every object again. `W["at"]` is set to the time BEFORE the
   walk, so on a big model, where one walk takes longer than 0.1 s, the "one pass a look" dedupe fails inside one redraw.
   AT-500 + 11,169 objects, 8 redraws 0.25 s apart (an orbit of the view, a hover over the panel) with the crane still:
   ground off 1 pass a redraw (the hook bar's live rows, 145 ms a redraw), ground on 3 passes a redraw (383 ms a redraw);
   one pass 120 ms. At 2,169 objects: one pass a redraw either way. So orbiting the view beside a 10,000-part model
   stutters with the drawing on (and with it off, from the hook bar): dragging is smooth, standing still is not. The
   Heavy line `heavy.crane_drag` times only drag steps, and the guide (`docs/guide/130-lifting.md:466–468`) promises it
   stays smooth "also next to a big model" (measured with 1,170 parts). Fix: no pass when nothing changed since the last
   one (a depsgraph-update counter, as `handlers._keep_or_drop`), and take the "at" time after the walk. **Proven**
   (`proofs/still_crane_walks.py`).

Checked and fine: `FRLifting.show_ground` (default off, no `update=`) is recorded as a choice; an older project opens with
it off; `fresing.lifting_ground` has `UNDO`, one step, and its Client view reason on the class; button off = nothing of the
drawing worked out (0 views, 0 outlines in the proof); a drag defers the pass as promised.

#### 0661 no more white screen after an import into a crane project (0.2.507)
No findings of its own: the kept part tree, the obstacles seen from above and the merged load outline hold (finding 7 is
the per-redraw cost that is left, in 0660's file). `_support_of` keys a mesh by `session_uid` + vertex count, so a mesh
edited in Edit mode with the same count keeps its old outline; no case found where the app does that. Reading.

#### 0617 an overhead crane made by the app (0.2.465)
No findings. It is not a lifting-plan crane: no chart, no SWL use, no wheel loads printed; the wheel load only picks the
wheels, rail and runway beam. Its saved data is one JSON text on the root (recorded). It has no operator, so there is no
undo, Client view or old-project path to check beyond `crane_of`'s safe defaults.

## Extra checks: hand calculations

Core numbers (`core/lifting_multi.py`), plumb ropes unless said; CC-300 cranes; gross = share + hook block 3 200 kg.

| Case | App | Hand | Formula |
| --- | --- | --- | --- |
| A: 20 t beam, lift points ±6 m, CoG at +2 m – shares | 6 666.7 / 13 333.3 kg (live, exact, plan) | 6 666.7 / 13 333.3 | lever rule W·(6−2)/12, W·(2+6)/12 |
| A at 70 %: C2 radius 14.675 m, chart row | 51 000 kg at 16 m | next longer radius 16 m: 51 000 | `lookup`, never interpolated |
| A at 70 %: C2 gross / chart use / TANDEM use | 16 533 kg / 32.4 % / 43.2 % | 16 533 / 0.3242 / 0.3242÷0.75 = 0.4322 | (share + hook block) / capacity |
| A, imperial | "14 697 lb", "29 395 lb", "39.4 ft apart", "9.8 ft needed, amber below 13.1 ft" | 14 697 / 29 395 lb; 12.0 m; 3.0 m; 3.0÷0.75 = 4.0 m | kg ÷ 0.45359237; m ÷ 0.3048 |
| A, fixed hooks 1 m outside the points, CoG in the middle, 5 m legs | rope 11.537° off plumb, tension 10 206.2 kg a leg, shares 10 000 each | asin(1/5) = 11.537°, 10 000 / cos 11.537° = 10 206.2 | statics of two symmetric legs |
| A turned 5° (hooks plumb over the turned points) – shares / tilt | 6 520.9 / 13 479.1 kg, tilt 5.000° | x₁ = −6c − s, x₂ = 6c − s, x_G = 2c: 6 520.9 / 13 479.1, 5° | lever rule on the turned points |
| B: 30 t skid on three cranes, points (0,0), (10,0), (4,6), CoG (5,2) | 9 000 / 11 000 / 10 000 kg (3-D hang) | f₃ = W·2/6 = 10 t, f₂ = (5W − 4f₃)/10 = 11 t, f₁ = 9 t | three equations |
| B: chart use K1 / K2 / K3 | 19.1 / 20.8 / 20.7 % | 12 200/63 800, 14 200/68 300, 13 200/63 800 | gross / capacity at the next longer radius |
| App: 12 t beam, contingency 1.10, sling 67.8 kg – each crane's gross | **8 327.8 kg** | 6 600 + 33.9 + 1 000 = **7 633.9** | finding 1 |
| Sheet (case A, C2) metric / imperial | "up to 13.33 t (67 %)", worst C1 16.53 t, 51.00 t at 16 m / 29 395 lb, 36 450 lb, 112 436 lb at 52.5 ft | the same | the sheet prints the core's numbers |

Overhead crane (`core/workshop_crane.sizes`; the wheel load only picks sizes – nothing is printed):

| Crane | App | Hand | Formula |
| --- | --- | --- | --- |
| 15 m · 10 t · double | wheel 315 mm, rope 14 mm, 4 falls | crab 2.674 t, bridge 7.128 t, wheel load 12.674·(14/15)/2 + 7.128/4 = 7.70 t → ≤ 10 t: 315 mm; pull 10 000·9.81/(4·0.97) = 25 283 N, 0.085·√pull = 13.5 → 14 mm | max wheel load, trolley 1 m from the end carriage |
| 28 m · 32 t · double | wheel 630 mm, 8 falls, 18 mm | crab 8.07 t, bridge 25.8 t, wheel load 40.07·(27/28)/2 + 6.45 = 25.8 t → ≤ 36 t: 630 mm | the same |

Other extra checks: big-model rule – a slider drag sets only the lift's cranes' joints, the load follows by drivers, the
share bars read a table (fine); left: #3 (per action) and #7 (per redraw of a still crane). Ctrl+Z – the multi operators
and `lifting_ground` have `UNDO` and change the project only in `execute` (no modal); the timer job is #5. Client view –
the multi operators are refused; the ground button changes only `show_ground`. Units – metric and imperial above.

## Fix rows

| Files | Findings | Model · effort |
| --- | --- | --- |
| `blender/lifting_multi.py` (`core_crane`: plan contingency 1.0 and rigging per crane, or `core_load` without the contingency; `_rest_box` with one `tree_maps` map), `blender/lifting_multi_table.py` (`_use` falls back to C1), tests with contingency 1.1 + a sling and with no limit; the note in `tasks/0609/MULTI-LIFT-API.md` | 1, 2, 3 | Opus · Medium |
| `blender/lifting_zones.py` (`_scene_part`: no pass while nothing changed, `at` after the walk), `pccheck/heavy.py` (`heavy.crane_drag` also times redraws of a still crane), the guide sentence | 7 | Opus · Medium |
| `docs/guide/090-motion/110-lead-motions.md`, `docs/guide/130-lifting.md` (the lift is made in the coming window) – or fold into 0611 | 4 | Sonnet · Low |
| `tests/test_lifting_multi_break.py` (a real `import_step(update_root=…)`); the timer job's undo (#5) for 0611's real-app test | 5, 6 | Sonnet · Medium |
