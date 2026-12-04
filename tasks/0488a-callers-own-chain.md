# 0488a – Big models: the other joint callers pose only their own chain; the part tree kept through a joint

**Who:** worker · **Status:** open – can start · **Branch:** `task/0488a-callers-own-chain`
**Started by:** lead, 4 Dec 2026 15:4x (0488's report: "callers follow-up" row, row 7; 0482's open point) ·
**Model:** Opus · effort Medium
**Area:** the `cad_pose` callers – `blender/cylinders.py`, `ops_cylinders.py`, `linkages.py`, `ops_linkages.py`,
`place.py`, `copy.py`, `lifting_rig_out.py`, `setup_crane.py`, `ops_setup_crane.py`; in `blender/joints.py` only
`remove` ~1627 and `set_base` ~1670; `blender/handlers.py` (keep the part tree, row 7); `blender/logic.py`
(`cached_tree` ~327 – its key only); their tests.
**Not:** `animation.py`, `lead_motions.py`, `tree.py` (0498 – call `animation.clear_keys` as it is); `lifting.py`,
`lifting_path.py`, `lifting_rig.py`, `ops_lifting*.py`, `ui_lifting*.py` (0490 merging now, then 0500);
`reimport.py` and `build.py` beyond one `ensure_bases` line each; the rest of `joints.py` (0488's, done – change only
what `remove` / `set_base` need).

## Why

0488 (0.2.350) made a joint's create / axis / members / swap / kind pose only its own chain – the wheel-hub joint on the
100k test ship went from minutes to under a second. **Every other caller still poses the whole model: ~3 s at 25k,
~12 s at 100k per call** (0468 / 0488): add or edit a cylinder, build a linkage, move or turn a model, copy, the
lifting rig's output, set up a crane, remove a joint, change a joint's base. And `handlers.py` drops the part tree at
every transform update (~86–90), so the next click builds it again: **0.07–0.08 s at 25k, 0.30–0.32 s at 100k** (0488
row 7). 0482's open point: `logic.cached_tree`'s key costs ~13 ms at 100k (two Blender counts).

## Read first

`tasks/0488-joint-own-chain.md` (all – esp. how `chain_reason` and `objs=` work, and "Open points"),
`tasks/0482-panel-no-whole-passes.md` (open points: the key, the one-in-one-out case),
`tasks/0468-study-big-model-actions.md` (fix B, row 7), `tasks/0469-joint-show-what-it-moves.md` (T1's keys).

## Do

1. Each caller above uses `cad_pose(scene, objs=…)` with the chain it touches and `chain_reason`, as 0488 did. A caller
   whose chain is not in its CAD pose (a joint not at 0, a free move, Drive mode) keeps the old way – right, slower –
   with a one-line comment. `ensure_bases` once, not at every call (0488's open point 3).
2. `handlers.py`: keep the part tree when only joint empties or other non-part objects moved; drop it on a re-parent, a
   new or removed object, an import, a model update. Keyed on the tree's generation – a stale tree must be impossible
   (tests: a re-parent, a model update that keeps the object count, 0482's one-in-one-out case).
3. `logic.cached_tree`: a cheaper key if one is safe; if not, say so with the numbers.
4. Tests: per caller, the objects posed do not grow with the parts it does not touch (0488's test style); stacks,
   couplings, mechanisms, vessel motion and the Client view still right (0488's test list).
5. Before / after per caller at 25k and 100k (0465's generator from `claude/study-whole-ship-cad-hwl39x`, in a
   worktree) in the report.

## Done when

- [ ] every caller above limited (or its comment why not); the part tree kept through a joint, never stale
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (the 100k test ship: add a cylinder, copy
      a sub-assembly, move a model – times on his PC)
- [ ] TASKS.md: this row done; the Big models lane line updated

**Running beside it now (lead 4 Dec 15:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.354): **0490** `blender/lifting.py`, `lifting_path.py`, `lifting_rig.py`, `ops_lifting.py`,
  `ops_lifting_rig.py`, `ops_lifting_make.py`, `ui_lifting.py`, `ui_lifting_make.py`, `props.py` (its box text),
  `tools/ui_test_lifting.py`
- green, the claim queue in this order: **0385** `.github/workflows/assets-release.yml`, `tests/test_site.py`,
  `docs/ASSETS-RELEASE.md` · **0492** `blender/spool.py`, `props.py` (`FRSpool` only) · **0497** `blender/lock.py`,
  `ops_tour.py` (the tester entry's label), `ui_topbar.py`, `ui_tour.py` (the stops panel's `poll`)
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py` (the sea part), `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py`
  (the sea rows), `ui_vessel_motion.py`, `blender/locations.py`, `form_window.py`, `tools/sea_types_pictures.py`,
  `ui_test_sea.py`, `tools/ci_real_app.py`
- running (started 4 Dec afternoon): **0487** `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`,
  `tools/ui_test_render_stop.py`, `tools/ci_times.json`, `tools/ci_groups.py` (`PYTEST_GROUPS`); `decals.py` /
  `reimport.py` only for a real fault
- briefed, waiting: **0360** (after 0287) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave (lead 4 Dec 15:4x): **0498** `blender/animation.py`, `lead_motions.py`, `tree.py` · **0488a**
  `blender/cylinders.py`, `ops_cylinders.py`, `linkages.py`, `ops_linkages.py`, `place.py`, `copy.py`,
  `lifting_rig_out.py`, `setup_crane.py`, `ops_setup_crane.py`, `joints.py` (`remove`, `set_base` only), `handlers.py`,
  `logic.py` (`cached_tree`'s key only) · **0499** `blender/tour.py`, `hub_progress.py`, `ops_tour.py` (after 0497),
  `ops_toolbox.py`, `tools/tour_versions.py` · **0500** (after 0490) `blender/lifting_zones.py`, `lifting_plan.py`,
  `core/lifting_zones.py`, `ops_lifting_make.py` (the chart CSV window only) · **0501** (after 0492) `blender/spool.py`,
  `ui_spool.py`, `paths.py` (`_lay_down` only)
- after the owner's picks (briefs tonight, not yet on `main`): 0477a, 0476's builds (a row click – `tree.py` after
  0498), 0478 / G2, 0480's and 0481's builds, 0286's builds.
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `pccheck/stress.py`, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge
  time. `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Runs:**

**Open points / follow-up tasks:**

**Owner's check:**
