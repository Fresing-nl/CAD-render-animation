# 0480i – Realistic take-apart: each part's own way out, in order, worked out in helper processes (0480 pick I + 0305's L)

**Who:** worker · **Status:** open – can start (0480c merged 0.2.380) · **Branch:** `task/0480i-realistic`
**Started by:** lead, 6 Dec 2026 23:5x (study 0480 picked 4 Dec 20:35 – all ★) · **Model:** Opus · effort High
**Area:** new `fresing_render/core/freeways.py` (no Blender: free ways and the order), new `core/freeways_pool.py`
(helper processes, as 0474's clash helpers), new `blender/freeways.py` (meshes in, results back), `core/xviews.py`
(a kind **REALISTIC appended at the end** of the view kinds and its plan), `blender/ui_xviews.py` (the kind in the list
+ the part row's "Leaves together with…"), `blender/props.py` (additions only); new `tests/test_freeways.py`; appends
(`pccheck/checks.py`, `pccheck/heavy.py`, `core/functions.py`, `blender/tour.py` spindle + mill sets,
`tests/data/compat/fields.json`, `docs/USER-GUIDE.md` 4 Motion > Exploded views).
**Not:** screws unscrewing (0480j, after this task – leave a clean place for it: a fastener's way is its axis); the
animation step (0480f – a view of this kind plays through it like any view); the web page (0480g).

## Owner's picks (4 Dec 2026 20:35)

**I ★** – a realistic take-apart: each part leaves along its own free way (the direction it can move without hitting its
neighbours), in an order that works (outer parts first, fasteners before what they hold), each piece its own window on
the slider (start %, end %, like a lead-motion row). **0305's L** folds into the window's part row: Keep in place, Reset
this part, its way, **"Leaves together with…"** (a group that leaves as one).

## Today (lead's check on `main` 0.2.389)

- The 0305 study's prototype: `tasks/0305_proto/freeways.py` and `tasks/0305_page/freeways.json` on branch
  `task/0305-study-animation-exploded` (read it first: how it finds free ways, what it cost, where it failed).
- The 0480 study's sketch (`tasks/0480-study-exploded-views-window.md` ~l. 308 and its build table row 10): kind
  REALISTIC appended; the window's row; Heavy line `heavy.freeways` (expected / shown); spindle + mill tour stops.
- 0480c's `core/xviews.py` (`plan`, `explode_offsets`, `Row`, `rows_from_moves`) and `blender/xviews.py` (`big`, the
  stand-ins above ~20,000 objects); the kinds come from `_xv_kinds()` in `props.py` (~l. 5400) – add at the end,
  explicit numbers, an old saved kind reads the same (test).
- 0474's helper processes for the clash check (`core/clash*.py` + its pool) – the pattern to follow for heavy pure
  maths (owner 1 Dec: heavy calculation to helpers; Blender's own work stays on its main thread).

## Do

1. `core/freeways.py`: per piece the free directions (its round axis, ±X Y Z of its parent and the contact normals
   first), blocked by which neighbours; an order (outer / fasteners first, then what they freed); a per-piece window on
   the slider. Pure, tested on invented boxes / cylinders (a shaft in a housing, a cover held by bolts, a stuck part
   that has no free way → "no way out – stays", in words).
2. `core/freeways_pool.py`: the same in helper processes for big sub-assemblies; the main thread stays responsive;
   cancellable.
3. The window: kind **Realistic** in the Kind list; each part row shows its way + window, "Leaves together with…" picks
   a group; Keep in place / Reset this part as 0480c.
4. Measure on the spindle and mill test models, the stress model's sub-assemblies and one 100k-ship sub-assembly:
   time to work out, how many pieces got a way, how many are "stays" – and look at it: pictures 2560 px + 100 % crops
   at 0 / 50 / 100 %.
5. Fields: new names only; compat fields recorded.
6. PC-check line `motion.realistic` (Full), Heavy line `heavy.freeways`, tour stops in the spindle and mill sets,
   guide, function entry, tooltips.

## Done when

- [ ] free ways + order + windows, pure and tested; helpers on big sub-assemblies
- [ ] the window's kind + row; old views read the same
- [ ] times and "stays" counts measured; pictures in `tasks/img/0480i_*`
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done; **0480j** (unscrew) can be briefed (lead)

**Running beside it now (lead 6 Dec 23:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green / merging: **0526** (`material_picker.py` 6 lines, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`, `ui.py`
  4 lines) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – waits for the owner's OK on its pictures
- started 6 Dec 23:4x: **0476a** (new `part_show` files; `joint_show.py`, `prefs.py`, `ui_settings.py` Colours tab) ·
  **0508** (`material_picker.py`, `ops_material_picker.py`, `ui_material_picker.py`, `core/libraries.py`,
  `blender/libraries.py`, `world.py`, `ui.py` strips) · **0516** (new `core/outputs.py`, `render.py`, `video.py`,
  `queue.py` output path, `ops_web3d.py`, `web3d.py`, `web3d_film.py`, `ui_web3d.py`, `core/web3d.py`, `web/fr_page.js`) ·
  **0524** (`ops_copy.py`, `copy.py`) · **0512** (new `travel_check` files, one call in `ops_web3d.py` and the
  save-for-sending places)
- this wave (briefed 6 Dec 23:5x): **0532b** (`blender/paths.py`, `core/paths.py`, new `tools/make_test_lay.py` + its
  test data) · **0480d** (new `anim_bars.py`, `ops_anim_bars.py`; reads `animation.py`) · **0480f** (`animation.py` a
  kind at the end, `states.py`, `turntable.py`, `sequence.py`, `ui_motion.py` step box, `props.py` additions) · **0480i**
  (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py` one row, `props.py` an item at the end of the view
  kinds) · **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks /
  welds / import / house / clash / measure files) · studies **0550–0553** (`tasks/` only)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Owner's check:**

**Open points / follow-up tasks:**
