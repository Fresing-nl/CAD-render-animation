# 0585g – Wave 1: step kinds registry – one file per step kind in `blender/steps/`

**Who:** worker · **Status:** open – can start (brief on `main` 13 Dec 2026) ·
**Branch:** `task/0585g-step-kinds`
**Started by:** lead, 13 Dec 2026 (owner's 0585 picks 10 Dec 17:57, all ★ – pick 4: "step kinds before the Screen step";
owner 13 Dec 13:1x: "brief 0585g") · **Model:** Opus · effort High
**Area:** new `fresing_render/blender/steps/` (a package: the registry + one module per kind),
`blender/props.py` (only `BLOCK_KINDS` – built from the registry), `blender/animation.py`, `blender/ui_motion.py`,
`blender/ops_motion.py` (their per-kind branches become calls into the registry), new tests, CLAUDE.md sections 3 / 6.
**Not:** any change in what a step does, shows or saves; the ~30 `kind ==` lines in other files (`web3d_film.py`,
`rebake.py`, `video.py`, `lead_motions.py`, the tour sets, lessons, PC check … – they keep working on the ids, which do
not change; list them in the report); new step kinds (the Screen step is **0579d**, after this task); the panel slots
of 2 Structure / What's next (**0585h**).
**Running beside it (13 Dec 23:4x):** **0621f** (`task/0621f-looks-tab` – `ui_maker_looks.py`, `tour_sets/maker.py`,
`core/functions/scene.py`, `pccheck/lines/scene.py`, `docs/guide/100-scene/…`; waits for the owner's OK on pictures) –
no shared files. Nothing else is running. Whoever merges second merges `main` first.

## Goal

Study 0585 section 2 row J (`tasks/0585-study-many-small-tasks.md`): every new step kind today edits the same lines in
four big files – `props.BLOCK_KINDS`, the `kind ==` chains in `animation.py` (`_bake` 20, `block_label` 16, …),
`ui_motion.py` (`FRESING_PT_animation.draw` 22, `_KIND_ICON`, …) and `ops_motion.py` (`FRESING_OT_block_add` 15,
`FRESING_OT_queue_add` 9, …) – about 130 branches. After this task **a new step kind is one new file**
`blender/steps/<kind>.py` with the next free number; the four files ask the registry. **A pure move: every step bakes,
draws, labels and saves exactly as before.**

## Facts on `main` (lead, 13 Dec 23:4x – check, don't trust)

- `props.BLOCK_KINDS` (`props.py` ~line 1216): 17 kinds, **explicit numbers 0 – 16** (JOINT 0, POSE 1, CAMERA 2, SHOW 3,
  HIDE 4, MOTOR 5, CYLINDER 6, MECHANISM 7, GCODE 8, FADE_OUT 9, FADE_IN 10, SEQUENCE 11, WEATHER 12, CAD 13, VESSEL 14,
  LEAD 15, XVIEW 16). `FRAnimBlock.kind` (`props.py` ~1622) uses it; `ops_motion.py` ~987 builds a menu from it;
  `core/anim_presets.py` names kinds by id. `tests/data/compat/fields.json` freezes `FRAnimBlock` fields; check whether it
  holds `kind`'s enum numbers – if not, record them (`tools/compat_fields.py --record`).
- `animation.MOTION_KINDS` (~193), `is_instant` (~85), `block_label` (~103), `apart_before` (~196), `_bake` (~2220, the
  per-kind dispatch near ~2600 – 2665), `_id_of`, `ease`, `fade_ends`, `motor_speed` branch on the kind.
- `ui_motion._KIND_ICON` (~950) repeats the icons of `BLOCK_KINDS`; `FRESING_PT_animation.draw` holds the step box per
  kind; `_draw_joints`, `_draw_fade`, `_ratio_hint` … branch too.
- The baseline is not set (`core/compat.BASELINE_FORMAT = None`), but the enum ids and numbers must stay as they are
  (CLAUDE.md section 6: enum items keep explicit numbers, new ones at the end – 0480f's XVIEW = 16).
- `blender/registry.py` (0585e) already finds modules by file name – reuse its way (text scan, sorted, deterministic)
  for `blender/steps/` if it fits.

## Do

1. Read study 0585 section 2 row J and section 3 (cutting rules), CLAUDE.md section 6 (enums, saved data) and section 8's
   lessons on registration order and `EnumProperty` items.
2. **First, from `main`, before any change – the dump that proves the move:** a script that bakes every test-tour set /
   PC-check case that has steps (at least one step of each of the 17 kinds; add a small invented project if a kind has
   none) and writes, per step, its label, icon, `is_instant`, its keys (object / data path / frames / values, rounded)
   and the step box's drawn rows (labels / props in order, from a fake layout). Commit the dump from `main`
   (`tests/data/steps_0585g/`); the moved code must give the same dump.
3. **The registry:** `blender/steps/__init__.py` with a `StepKind` (id, number, label, description, icon, and the
   per-kind functions the four files need – e.g. `label(b, scene)`, `bake(…)`, `draw(box, context, b)`, `add(op, context,
   b)`, flags such as `instant`, `motion`) and `register(kind)` / `get(id)` / `all()` (by number). Modules found by file
   name. **`BLOCK_KINDS` is built from `all()`** in number order, same tuples as today. Decide the names from what the
   four files really need – fewer, plain functions are better than a big class; write the interface in the task file
   ("Design") before moving code.
4. **Move kind by kind:** each kind's branches into `blender/steps/<kind>.py` (SHOW / HIDE and FADE_OUT / FADE_IN may share
   a module, two registrations); the four files keep what is common to all kinds and dispatch. Cross-kind rules
   (`MOTION_KINDS`, `apart_before`, bake order) become flags / one place – the bake order must not change.
5. **Circular imports:** `props.py` needs the table at import time, before the step modules may import `props` – keep
   the table part importable without `bpy` types (or load the bake / draw functions lazily). Say in the report how.
6. **Tests:** (a) the dump equals the one from `main`; (b) the enum ids and numbers equal `fields.json` (a guard: a
   renumber or an insert fails); (c) **a new kind needs one file only** – a test registers a dummy kind (number 99, test
   only) and shows it in the Add menu, bakes it and draws its box without touching the four files; (d) a duplicate
   number or id is refused at register.
7. **An independent agent** (did not write the code) tries to break it: every kind added, edited, duplicated, baked,
   Stopped, undone; old projects from the test tour opened and Built again (CLAUDE.md section 2, "Subagents").
8. CLAUDE.md section 3 (`blender/steps/`) and section 6 ("A new step kind = one file in `blender/steps/`, the next free
   number, never a renumber; its fields still go at the end of `FRAnimBlock` in `props.py`"). Version per CLAUDE.md
   (inner change – no guide, tour or function-list change; the PC check and tour must stay green).
9. **Report "For the lead":** the paste line for **0579d** (the Screen step = `blender/steps/screen.py`, number 17,
   fields appended to `FRAnimBlock`), the list of `kind ==` lines left in other files and whether any should move later.

## Done when

- [ ] `blender/steps/` holds all 17 kinds; `BLOCK_KINDS` built from it; ids and numbers unchanged (test vs `fields.json`)
- [ ] the dump from `main` and from the branch are equal; the dummy-kind test proves "one new file"
- [ ] the independent agent's findings fixed or listed; PC check Quick + the tour green in the real app
- [ ] lane runs, one `[full run]` green; claim, merge, release; report with the 0579d paste line

---

## Report (filled in by the chat that did the task)

**Done 14 Dec 2026 – version 0.2.524** (branch `claude/cad-render-task-0585g-6j36u5`, fast-forwarded to `main` at
b351483).

**What changed**
- `fresing_render/blender/steps/`: `__init__.py` = the registry (`Kind`, `register` refuses a used id or number,
  `get`, `all`, `ids(**flags)`, `enum_items`, `icon`; kind files found by a line `KINDS =`, like `registry.py`),
  `_common.py` (target row, Use selected, easing row) and 15 kind files for the 17 kinds: joint, pose, camera,
  show_hide (SHOW, HIDE), motor, cylinder, mechanism, gcode, fade (FADE_OUT, FADE_IN), sequence, weather, cad, vessel,
  lead, xview. Each has its label, bake (on `animation.Bake` = the keys, states and shared moves of one bake), its box
  in 6 Animation, Add / Duplicate / Use selected.
- `props.BLOCK_KINDS = steps.enum_items()` (identical tuples, numbers 0–16 as in `fields.json`); the Add step menu,
  `MOTION_KINDS`, `is_instant`, `block_label`, the list row's icon / alert and the timing rows ask the kind.
  `animation.fade_ends` moved to `steps/fade.ends` (nothing else used it; the private kit's `uses` names only the
  module).
- No `kind ==` branch on a step kind left in `ui_motion.py` / `ops_motion.py`; in `animation.py` 4 lines that read
  ANOTHER step in a shared helper stay: `apart_before` (2: CAD looks back at a SEQUENCE), `_cameras_of` (CAMERA),
  `_joints_only` (JOINT) – a test caps them at 4.
- Side fixes the move needed: `core/functions/__init__.read_repo` reads the settings drawn in `blender/steps/` (else the
  precheck: "unknown setting wx_preset / vw_mode"); `tools/colour_inventory.py` names `steps/cylinder` and
  `steps/mechanism` among the alert-only files.
- CLAUDE.md section 3 (`steps/`) and section 6 ("A new step kind").

**For 0579d (paste line):** the Screen step = one new file `fresing_render/blender/steps/screen.py` with
`KINDS = (Kind("SCREEN", 17, ...),)` and its hooks; number 17 (the next free one – never a renumber); its fields go at
the end of `FRAnimBlock` in `props.py`.

**`kind ==` lines on a step kind left in other files (not touched, as the brief said):** gcode.py (11),
lead_motions.py (9), lifting_multi.py (5), weather.py (3), ui_lead_motions.py (3), part_rows.py (3),
ops_camera_path.py (3), ops_anim_presets.py (3), props.py (2: the camera path's update callbacks), vessel_work.py (2),
clamps.py (2), camera_path.py (2), anim_bars.py (2), ops_gcode.py (2), tour sets crane (2), sequenceframe (2),
basics, productvideo, sequence, tools, weather, workshop_crane, maker_doors (1 each), lessons crane (2), mill (2),
basics, lay, weather (1 each), and 1 each in tour.py, web3d_film.py, video.py, rebake.py, remove.py, demo.py,
email_clip.py, core/email_clip.py, turntable.py, toolpath.py, toolchange.py, machining.py, linkages.py, xview_trails.py,
workspaces.py, ui_weather.py, ui_setup.py, ops_tracks.py, ops_scene.py, product_video.py, pccheck/lines/scene.py,
pccheck/heavy.py.

**Tests and proof**
- `tools/steps_dump_0585g.py` (bpy module): 16 tour sets, each with an animation of all 17 kinds added by the + →
  settings, label, instant, end, list row and box drawn into a recording layout, Build's warnings, frames and every
  keyed curve (hashed). Made on `main` before the move (`tests/data/steps_0585g/dump.json.gz`); the moved code gives
  0 differences (~1 m 45 s). Sensitivity: a motor key moved by 1e-4 made it differ.
- `tests/test_step_kinds_0585g.py` (8): ids / numbers = `fields.json`, enum and menu from the registry, flags = the old
  lists, a used id / number refused, the kind files import only the registry / `_common` / the standard library at
  their top, no kind chains left, **a dummy kind in a copied package = one new file** (menu, enum, add, label, bake,
  box), the dump test.
- Locally: 36 related test files, 618 passed + test_undo_steps (run from the root) and the new file.
- GitHub: 3 full runs (+1 push that started none): 1st push carried `[skip ci]` (work in progress), the `[full run]`
  commit after it changed only the task file, so no run started → a small code change (Add step with a kind whose
  file is missing keeps a 2 s duration, the reviewer's note 4) carried `[full run]`: red in one piece
  (`test_colour_inventory`: the two moved boxes with an alert row needed their row); fixed → green full run (148
  jobs, 11.3 min) incl. the PC check Full + Heavy and the test tour in the real app. Merge of `main` (tasks only) +
  version: a docs run, green; fast-forward = reuse.

**Subagents:** one independent tester (did not write the code; stopped once at the usage limit, resumed): built 8 tour
sets with the OLD code, added ~41–44 steps each covering settings the dump does not (every camera mode, path
duplicate, fades x-ray / 50 % / no target, sequence apart / together + CAD after it, motor ramps, missing joints /
poses / cylinders / mechanisms, disabled steps), dumped old vs new: identical; save + reopen: kinds and builds the
same; import order from every entry point; packaging includes `steps/`. **No behaviour faults.** Its notes: a wrong
test file name in the Design (fixed); a kind whose file is missing now reads "Step", draws no target row, bakes
nothing (only possible if a file is deleted); a kind file that fails to import breaks the add-on (by design: each kind
file is now critical); `Add step` with no kind found (guarded); `steps.all` shadows the built-in inside the package
(on purpose).

**Open:** the real app's undo of each kind was not tried by hand (bpy module has no undo; the full run's real-app
tests passed). 0585h (panel slots) can use the per-kind `draw`.

## Design (worker, 13 Dec 2026 – written before the move)

**The proof first:** `tools/steps_dump_0585g.py` (bpy module) builds 16 test-tour sets that hold steps, adds in each
an animation "Steps 0585g" with one step of every kind (the + of 6 Animation), and writes per step its settings, label,
`is_instant`, end, the list row and the whole 6 Animation panel as drawn into a recording layout (every call and every
setting, in order), and per animation Build & play's warnings, frame range and every keyed curve (owner, path, index,
key count, hash of the keys rounded to 5 decimals). Run on `main` before any change → `tests/data/steps_0585g/`
(gzip); `tests/test_step_kinds_0585g.py` (`test_the_dump_equals_the_one_made_on_main_before_the_move`) runs it on the moved code and compares.

**`fresing_render/blender/steps/`** – a package:
- `__init__.py` (no `bpy` at import): `Kind` (a frozen dataclass) – `id`, `number`, `label`, `description`, `icon`,
  `add_label` (the + menu's words when other than `label`), flags `motion` (moves joints or parts: a Back to CAD step
  looks past the others – was `animation.MOTION_KINDS`), `picks_joint` (JOINT, MOTOR), `target` (picks a subassembly
  with "Use selected"), `length` (`"LASTS"` default, `"PROGRAM"` = G-code: from the program, `"PARTS"` = sequence:
  from the parts), `new_duration` (2 s; Show / Hide 0, fades 1), `own_limits_line` (JOINT: the clamp line is said on
  its Limits row); functions (all optional, plain module functions of the kind's file): `label(b)`, `instant(b)`,
  `bake(k, b, f0, f1)`, `draw(context, box, col, scene, a, b)`, `draw_motion(col, b)` (the rows under "Lasts"; default
  the easing), `add(context, a, b)` (the +), `duplicate(context, a, src, nb)`, `picked(context, b)` (Use selected).
  `register(kind)` refuses a used id or number; `get(id)`, `all()` (by number), `enum_items()` = `BLOCK_KINDS`'s
  tuples, `ids(**flags)`. Kind modules are found by name like `registry.py` (any `steps/*.py` not starting with `_`
  whose text has a line `KINDS =`), imported in name order, each `KINDS` tuple registered.
- one file per kind: `joint`, `pose`, `camera`, `show_hide` (SHOW, HIDE), `motor`, `cylinder`, `mechanism`, `gcode`,
  `fade` (FADE_OUT, FADE_IN), `sequence`, `weather`, `cad`, `vessel`, `lead`, `xview`; `_common.py` = what several
  kinds share (the subassembly row, "Use selected" on add).
- **Import order:** `props.py` imports `steps` at its top to build `BLOCK_KINDS`; a kind file imports only `steps` at
  its top (no `bpy`, no `props`), everything else inside its functions – so `props` → `steps` → kind files never comes
  back to `props`.
- **The bake:** `animation._bake` keeps every shared piece (the state, `joint_move`, `object_move`, `free_joint`,
  `place_now`, `differs`, the lists of camera / weather / vessel steps keyed after the loop) and hands them to the kind
  as one object `k` (`animation.Bake`); the loop is `steps.get(b.kind).bake(k, b, f0, f1)`. The order between kinds
  does not change: the steps are still baked in start order, camera / weather / vessel after the loop as before.
- `animation.is_instant`, `block_label`, `MOTION_KINDS`, the step's `own_length`; `ui_motion`'s icon, list row and step
  box; `ops_motion`'s + (`block_add`), Duplicate and Use selected ask the registry.
- Shared helpers stay where they are and are called from the kind files (`animation.motor_total`, `cad_targets`,
  `apart_before`, `_Reversed`, `ui_motion._beyond_limits` …) – tests and other modules name them.
