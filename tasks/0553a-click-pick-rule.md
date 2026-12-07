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

- [ ] one rule in `logic.py`, all five callers use it; level 1 = today's answer (a test says so)
- [ ] a click takes the part under the pointer, never Blender's cycling; again = one level deeper, then back
- [ ] the click's ms on crane / stress / 100k ship in the report, `hover.pick` profiled, what 0553d must do
- [ ] guide, tooltips, function list, tour stop, PC check `app.click_pick`
- [ ] report with an **"Owner's check"** (≤ 5 steps: click a part deep in a sub-assembly, click again twice, click a
      part half behind another) and the PC-check line to read
- [ ] TASKS.md: this row done; **0553b**'s and **0553d**'s Status lines "brief by the lead (0553a done)"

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
