# 0553a – Click pick T1: the part under the pointer, the level rule in one place, a click again = one level deeper

**Who:** worker · **Status:** running (7 Dec 2026, branch task/0553a-click-pick-rule) · **Branch:** your own
(`task/0553a-click-pick-rule` or the session's)
**Started by:** lead, 7 Dec 2026 19:4x (study 0553 picked 15:37, all ★; owner's box 19:3x "yes, push") · **Model:** Opus ·
effort High
**Area:** `blender/logic.py` (the chain helpers + `subassembly_for_pick(…, level=)`), new `blender/pick.py` (the app's
own left click: its keymap items, the "same spot again" memory), the five callers of the pick rule (`handlers.py`
`_on_change` widening, `context_menu.target_of`, `panel_cache.py`, `ops_motion.py` ~l. 77 – one call each), one
`register` line in `fresing_render/__init__.py`, `lock.py` (only a line in `ALLOWED` / the Client view's keys if the
new operator needs one), tests, the guide, the function list, the tour stop, one PC-check line.
**Not:** the level row in the header, the breadcrumb, Page Up / Page Down, the per-user file and 2 Structure's row
going away (all **0553b**); Alt+click "Pick from list" (**0553c**); making very big selections fast (**0553d** – but
measure them, see step 4); `hover.py` (**0561** is in it – call `hover.pick`, don't change it); `xviews.py` (its click
already goes through `context_menu.target_of` – one call, nothing to change there; check it).

## Read first

- `tasks/0553-study-click-pick.md`: the owner's words, his picks table (q2 = deeper, q6 = under), the report's
  sections 2, 4, 5, 6. The prototypes `tasks/0553/proto_pick.py` + `run_proto.sh` (A, B – registered at run time) are
  your starting point; the probe `tasks/0553/probe_clicks.py` measures what you build.
- The owner's words (6 Dec 23:5x): *"Selecting a part selects the single part or a whole assembly, and not the
  subassemblies in between and such. And when trying to select a specific part, first it picks the entire assembly and
  the second click is the part, but often it selects a part behind the one I'm trying to click."*

## Facts on `main` (lead, 7 Dec 19:4x – check, don't trust)

- The pick rule today: `logic.subassembly_for_pick(ob, tree)` (~l. 380) walks the CAD chain and returns the child of
  the top level (always level 1). Its callers: `handlers.py` ~l. 164–176 (the widening after Blender's click, read
  `scene.fresing.pick_mode`), `context_menu.target_of` ~l. 85 (used by the right-click menu and by 0480c's Exploded
  views window – `xviews.py` ~l. 931 "the app's pick rule – one call"), `panel_cache.py` ~l. 84, `ops_motion.py` ~l. 76.
- `logic.cached_tree(scene)` ~l. 333; **0556 (0.2.406) keeps the part tree over a click** (row click 0.49 → 0.013 s on
  the 100k ship) – build `chain_of` / `node_at` on that tree, never a whole-model walk per click.
- `props.pick_mode` ~l. 5624 ("Click selects": Subassembly / Part), drawn in `ui.py` ~l. 522 (2 Structure). It stays in
  this task: **Part = level "part", Subassembly = level 1** – 0553b replaces it with the header row.
- `hover.pick(context, event)` (~l. 506) = the same ray and part as the hover highlight; `handlers.ignore_next(ob)` for
  operators that set the active object.
- Blender's click cycling (study §2): a click without moving takes the next object by depth after the active one;
  Blender's pick takes the nearest object in a box of a few pixels – 6 of 8 first clicks on dense models took a part
  beside the one under the pixel.
- `lock._add_keys` adds `PRESS` keys only; 0564 (running) keeps its middle-mouse items in its own module
  `blender/view_nav.py` – do the same for the left click in `blender/pick.py` (`wm.keyconfigs.addon`, removed at
  unregister).

## The work

1. **The rule in one place** (`logic.py`): `chain_of(ob, tree)` (part → … → top level, one walk on the cached tree),
   `node_at(ob, level, tree)` (level = `"part"`, 1, 2, 3 … or `"top"`; deeper than the chain = the part; a model with
   one level = its top), and `subassembly_for_pick(ob, tree=None, level=1)` keeping its old answer for level 1. The five
   callers ask one function for "the level the user picks with" (today from `pick_mode`; 0553b points it at the
   header row) – no caller keeps its own copy of the rule. pytest on a small invented tree: every level, a part at the
   top, a chain shorter than the level, a part with no CAD parent.
2. **The app's own left click** (`blender/pick.py`, q6): in the 3D view in Object Mode a plain left click takes **the
   front part under the pixel** with `hover.pick` (never Blender's pick box, never its cycling) and selects the level
   of its chain with the clicked part active (`ignore_next`), the 2 Structure list following (`tree.follow_view`).
   Keep everything else Blender's: drag = box select, Shift+click = add / remove (at the level), Ctrl+click as today,
   a click on empty space = deselect as today, clicks on gizmos (the move arrows, the app's own drag arrows, Measure,
   Place, People, Paint faces – every modal that takes clicks) reach them first. A Blender user whose keymap is
   right-click select keeps Blender's (as `context_menu` does). **Prove each in the real-app test.** Client view: the
   click works there too (read-only selection).
3. **A click again = one level deeper (q2):** the same part again within ~4 px and without another click in between
   goes one level deeper, down to the part, then back to the start level; never a part behind. Moving the pointer to
   another part starts again at the start level.
4. **Speed (big models, owner 1 Dec):** measure with `tasks/0553/probe_clicks.py` on the crane, the stress topside
   (`tools/make_test_stress.py`) and 0465's 100k ship (generator on `claude/study-whole-ship-cad-hwl39x`): click → done
   at level part / 1 / top, and again-deeper. **Profile `hover.pick` on the 100k ship** (129–190 ms in the study – what
   takes the time, what 0561 changed); make the click ≤ 50 ms on the stress model; on the ship say where the time goes
   and what 0553d must do. Select object by object (the study: `select_grouped(CHILDREN_RECURSIVE)` is 100× slower).
5. **Every visible change** (CLAUDE.md 6): the guide (a short "What a click picks" with anchor `click-pick`; the
   2 Structure row's text says a click again goes deeper), tooltips, the function list (`structure.click_pick`
   since=), the tour stop (one step: click a part, click again), **PC check `app.click_pick`** (the click's ms on the
   open model at level 1 and again-deeper; the picked part = the one under a scripted pointer). Nothing stored in
   projects (CLAUDE.md 6).

## Tests

- pytest `tests/test_click_pick.py` (the rule, the levels, again-deeper's memory as a pure function).
- real-app `tools/ui_test_click_pick.py` (group: the lightest in `GROUPS`): on the crane a click on a part behind
  another's edge takes the front one; 12 repeat clicks never take a part behind; again goes deeper and wraps; drag,
  Shift+click, Measure / Place / Paint faces clicks, a gizmo drag, the right-click menu and the Exploded views window's
  click still work; Client view click.
- lane runs; **one `[full run]`** green; version claim; merged; released.

## Done when

- [x] one rule in `logic.py`, all five callers use it; level 1 = today's answer (a test says so)
- [x] a click takes the part under the pointer, never Blender's cycling; again = one level deeper, then back
- [x] the click's ms on crane / stress / 100k ship in the report, `hover.pick` profiled, what 0553d must do
- [x] guide, tooltips, function list, tour stop, PC check `app.click_pick`
- [x] report with an **"Owner's check"** (≤ 5 steps: click a part deep in a sub-assembly, click again twice, click a
      part half behind another) and the PC-check line to read
- [x] TASKS.md: this row done; **0553b**'s and **0553d**'s Status lines "brief by the lead (0553a done)"

**Running beside it (lead 7 Dec 19:4x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- **0476b** (`claude/fervent-mccarthy-em1hbp`) adds 2 lines to `logic.py` (the `Tree` class); **0555**
  (`task/0555-build-stop-hooks`) 4 lines to `handlers.py` – different places; whoever merges second merges `main`.
- **0561** (`task/0561-stress-hover-ray`) is in `hover.py` – call `hover.pick`, read its report's tie rule when it
  merges (merge `main` after it before your `[full run]`).
- **0564** (`claude/keen-meitner-c7ldv8`) adds middle-mouse / wheel / Home items in its own `blender/view_nav.py` –
  your left click must not swallow its double-click or its drag starts; test both after it merges.
- `ops_motion.py` (0559, 0551a, 0558), `lock.py` (0559, 0480g, 0563, 0551a, 0508, 0546), `__init__.py`,
  `core/functions.py`, `pccheck/checks.py`, `blender/tour.py`, `docs/USER-GUIDE.md`, `tools/ci_real_app.py`: your one
  line / your own places; whoever merges later merges `main` first.
- `context_menu.py`, `panel_cache.py`, `logic.py`'s pick functions: no running branch.
- **GitHub is very full tonight** (~13 full runs waiting): build with lane runs, push your `[full run]` once.

## Report (worker, 7–8 Dec 2026) – 0.2.423

**What changed**
- **One rule** in `logic.py`: `chain_of(ob, tree)` (top level → … → part, on the cached part tree, wrappers with one
  child skipped as `top_level` does), `node_at(ob, level)`, `pick_level(scene)` (today 2 Structure's Click selects:
  Subassembly = level 1, Part = the part), `pick_target(scene, ob)` – the level a click picked last while its selection
  stands (`logic.PICKED`), else the user's level. `subassembly_for_pick(ob, tree, level=1)` = `node_at`. The callers:
  the widening after Blender's own select (`handlers._on_active_changed`), the right-click menu (`context_menu.target_of`,
  which Exploded views' click uses), the Explodes line (`panel_cache.explodes_target`), the motion panel
  (`ops_motion._target_subassembly`). Level 1 = the old answer on every object of a test tree (a test compares them).
- **The app's own left click** (`blender/pick.py`, `core/pick.py`): two items at the head of the add-on keymap
  "3D View" (LEFTMOUSE CLICK, plain and Shift) – the part under the pointer from `hover.pick` (the hover's ray), never
  Blender's pick (a box of pixels + click cycling to the part behind). A click again on the same part within 4 px goes
  one level deeper; past the part back to the start level; another part, 5 px away, or a selection changed meanwhile
  = a new pick. Shift adds / takes away. Not a part (empty space, floor, label, person), a part that cannot be
  selected, Ctrl / Alt, a drag (box select), a right-click-select keymap → Blender's own. Gizmos and running tools get
  the click first. Client view: nothing is selected, `lock.LAST_PICK` tells Measure the part. Selection object by
  object, the 2 Structure list follows. Not counted by the usage tracker; in `lock.ALLOWED`. Nothing stored in projects.
- Guide "What a click picks" (`click-pick`), 2 Structure's row text "A click selects (again = deeper):" and tooltips,
  function `structure.click_pick`, tour stop `click_pick` (crane set), PC-check line **`app.click_pick`**.
- Not touched: `hover.py` (0561), `xviews.py` (it asks `context_menu.target_of`: follows; the real-app test checks it).

**Tests:** `tests/test_click_pick.py` (14: levels, short chains, no parent, a joint empty in the chain, level 1 = the
old rule, every caller, the widening, the deeper level seen by the callers); with the neighbours' tests 312 passed
locally. Real app `tools/ui_test_click_pick.py` (group motion, **42/42** locally): 8 edge pixels and 12 repeat clicks
all take the front part (the app's ray = Blender's own first hit); Subassembly → TROLLEY.ASM, again → WHEEL, again →
TROLLEY.ASM, 2 Structure follows; start level Top; another part; Shift add / remove; Ctrl and a drag stay Blender's
(box select, nothing moved); empty space deselects; Measure and Paint faces take their clicks; a drag on Place's X arrow
moves the boom 649 mm and the app's click does not run; the right-click menu and Exploded views follow the deeper
click; the Client view selects nothing. Tour stop + PC-check line run locally (bpy module).

**Speed** (`tasks/0553a/measure_clicks.py`, bpy module, web machine 4 cores, no graphics card; 30 parts each, a ray
from outside the model; median / max ms; "update" = Blender's own depsgraph update after the selection changed, which
every selection change pays – Blender's own click too):

| Model (objects) | ray | click: part | level 1 | level 1 again | top | Blender's update |
| --- | --- | --- | --- | --- | --- | --- |
| crane draft (27) | 0.33 | 0.07 | 0.07 | 0.11 | 0.14 | 0.3 |
| stress topside Normal (11,542) | 0.28 / 31 | 7.1 / 69 | 13 / 23 (3,699 sel.) | 13 / 25 | 39 / 67 (11,540) | ~105 |
| 100k ship draft (101,782) | 1.7 / 135 | 78 / 1,270 | 100 / 240 (25,782) | 77 / 160 | 361 / 604 (101,780) | ~960 |

- **Stress: the click's own work ≤ 50 ms** at every level (median; top's max 67). Click → done ≈ 120 ms at level 1,
  of which ~105 ms is Blender's update after any selection change (also 108 ms when the selection is 1 part).
- **`hover.pick` profiled on the 100k ship:** a ray is 1.7 ms (box crossing 2 ms of numpy, one `ray_cast` per box
  hit); the first ray after a load builds the box index – 0.85 s at 100k (0.13 s on stress), `BoxIndex.__init__` 0.53 s
  of Python over 98,934 parts + `_mesh_box` 0.11 s. 0561's tie rule does not change these times.
- **On the ship the time goes:** Blender's update ~0.96 s (the floor 0498 measured: ~0.85 s per selection change at
  100k); selecting object by object 0.4 s for the whole model, 0.1 s for level 1; `descendants` 0.27 s for the whole
  model; deselecting a big earlier selection ~75 ms; the first click after the part tree was dropped 0.69 s.
- **What 0553d must do:** (1) a kept member list per node (no `descendants` walk per click); (2) a faster select /
  deselect than `select_set` per object for 25k–100k objects – or no selection at all for a big level (0476's
  finding: show it as an overlay, select only the part) – that is the only way under Blender's ~1 s floor;
  (3) build the hover box index after a load / in idle time (`hover._prewarm_start` runs only when a picker starts):
  the first click otherwise pays 0.85 s; (4) measure the redraw of a big selection on the owner's PC.

**Runs:** 3 full runs (GitHub very full on 7–8 Dec: each ran 2–3 jobs at a time, ~3 h). Run 1 red: the crane set's
tour record (`tests/data/tour_versions.json`) must be written while building, not at the claim. Run 2 (after merging
main with 0560) red: a PC-check line may not name a later version than the app's until the version is raised
(`test_pccheck.py`) – the stamps now say the current version and are raised with it. Run 3 green
(47956897219). The claim took ~6 h (eight other tasks merged first); the merge with main + version 0.2.423 ran full
(main brought shared files) at full width, green in 37 min (48035818346); main fast-forwarded to it plus two merges of
task files only.

**Owner's check** (on the test crane, 2 Structure > Click selects: Subassembly):
1. Click a wheel of the trolley: the whole trolley turns orange and 2 Structure shows TROLLEY.ASM.
2. Click the same spot again: only the wheel. Once more: the whole trolley again.
3. Click many times on the edge of a part that stands in front of another: always the front part, never the one
   behind.
4. Shift+click the boom: it is added; drag on empty space: a box select as before.
5. Read the PC-check line **`app.click_pick`**: OK, "picked TROLLEY.ASM, again WHEEL, again TROLLEY.ASM", with the
   ms of the ray and the two clicks.

**Subagents:** none (the independent review was skipped: no Windows-only code).
