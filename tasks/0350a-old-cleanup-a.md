# 0350a – Old-project cleanup, round a: Machining, Motion, Scene & Render, Start & learn, Way-cover

**Who:** worker · **Status:** open – can start with the files 0381a does not hold; **`handlers.py`, `joints.py` and
`machining.py` only after 0381a has merged** (update your branch to `main` first) · **Branch:** `task/0350a-old-cleanup-a`
**Started by:** lead, 29 Nov 2026 (0350 row; 0352's findings, list (i) "Kind (c) rows by lane") · **Model:** Opus ·
effort Medium (removal touches load paths – read before cutting)
**Area:** the load-time upgrade code of five lanes only: `blender/gcode.py` (`upgrade_accel`), `blender/toolchange.py`
(`upgrade`), `blender/machining.py` (only the **load-time** call of `lock_interface` – the function stays, it is used
elsewhere), `blender/joints.py` (`upgrade_drivers`), `blender/props_scale.py` (`upgrade` / `fr_prop_ver`),
`blender/weather.py` + its spot in `props.py` (`fr_wx_v`, read at Build), `blender/workspaces.py` (`ensure`'s pre-0.2.152
and tour / demo pre-0.2.164 branches), `blender/waycover.py` + `ops_waycover.py` (`migrate`, the leftover
`scene.fresing.waycover` group in `props.py`), the matching lines in `handlers.py`; the tests that build or open such old
projects for these rows. **Not:** Looks, Import, Sea, Lifting and Flex rows of list (i) (later rounds – their lanes are
busy), list (ii) derived data (a later round per lane), `core/compat.py`'s chain itself.

## Why

CLAUDE.md section 6 "Old projects – the baseline": full backward compatibility starts at the baseline; before it a
project only has to **open without a crash or say "re-import"**. 0352 sorted every load-time action; kind (c) is code
that only exists for projects older than the baseline. Each removed row makes `_on_load` shorter and the baseline
cleaner.

## Read first

`tasks/0352-compatibility-kit.md` – Table 1 (load-time actions; the rows of your lanes and their kind), lists (i) and
(ii), and its report; CLAUDE.md section 6.

## Do

1. **Per row** of list (i) in your five lanes: confirm it is kind (c) by reading the code (not only the table); remove
   the upgrade and its call; where the code is also used for new projects (e.g. `lock_interface`, `workspaces.ensure`),
   remove only the old-version branch. A row that turns out not to be (c): keep it and say why.
2. **What an old project does now** for each removed row: opens without a crash, and where the old data would now be
   wrong, says "re-import" (0352's newer-project / older-project message) – a test per lane with
   `tests/data/old_project_0_2_195.blend` (and a tiny made old project if a row needs one).
3. **Tests:** remove or rewrite only the old-project tests of these rows (list each file in the report); every other
   test passes untouched.
4. **Load time:** `_on_load` time on the demo and on the stress model before / after (best of 3).
5. A short line per removed row in CHANGELOG ("Older projects than 0.2.x: re-import …"); no guide change unless a
   visible message changed.

## Done when

- [ ] Every row done or a report line saying why; the list of removed functions / tests in the report
- [ ] `old_project_0_2_195.blend` and 0352's compat test projects open without an error; full suite green (also on
      GitHub, incl. the Windows install and the tour)
- [ ] Report filled in (the rows left for 0350b …), merged with the version claim, released

**Running beside it (29 Nov 22:3x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0357** assets P3 (`ui_settings.py`, `prefs.py`, `assets.py`, `ops_assets.py`, `ui_assets.py`,
`core/assets_view.py`, `tour.py`, `gpu_choice.py`, `__init__.py`) – holds the version claim · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`,
`lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) – done, waits for the claim ·
**0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) – done,
waits for the claim · **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) · **0399** small follow-ups
(`setup_crane.py`, `ops_motion.py`, `tools/make_test_mill.py` + the test-mill STEPs, `tools/machine_parts.py`) ·
**0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done, waits for the claim · **0397 → 0401** Sea S0 / S1
(`surroundings.py`, `core/sea.py`) after 0381a · this wave: **0408** cable-lay sea side (`core/catenary.py`,
`paths_sea.py`, `paths.py`, `core/paths.py`, `core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`,
`paths.py` drum entry) · **0410** picker names (`ui_material_picker.py`) · **0411** hunt 10 (no code) · **0412** Lifting
L7 (new `lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a**
old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`,
`ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0359** assets P6 (`assets.py`,
`ops_assets.py`, `ui_assets.py`, `assets_looks.py`) after 0357 · **0358** assets P4 (`installer/`, `tools/build_release.py`,
`tools/release_tools.py`, new `assets_install` files; workflows after 0400). **On Monday 30 Nov 0340** (import + looks:
`importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 29–30 Nov 2026, branch `claude/amazing-cannon-9n70kp` (the session's own
branch name; the brief named `task/0350a-old-cleanup-a`).

**State (30 Nov 02:48, not finished):** removed in the files 0381a does not hold – `gcode.upgrade_accel` / `mark_accel`,
`toolchange.upgrade`, `props_scale.upgrade`, the weather steps' `fr_wx_v` (`upgrade_step`, `NEW_STEP_FIELDS`,
`_wx_new_field`), `workspaces.ensure`'s tour / demo branch, `waycover.migrate` + its load handler and the leftover
`scene.fresing.waycover`; their old-project tests changed or removed; `tests/test_old_cleanup_a.py` (the 0.2.195
project, one test per lane); the guide's two "projects from before" notes. **Left until 0381a is on `main`:**
`handlers.py` (`_upgrade_steps` entries acceleration / joint drivers / tool changer, the props block),
`joints.upgrade_drivers`, `machining._on_load`'s `lock_interface` loop – until then `test_old_cleanup_a.py`'s first two
tests fail on purpose. CHANGELOG lines drafted (not committed). Before timings (main's code, bpy module, best of 3):
demo all Fresing load handlers 97 ms (`handlers._on_load` 9.5), stress model 113 ms (`handlers._on_load` 82.7).
0381a waits for the claim held by 0382 since 30 Nov 00:26 with no push for over 2 h.

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
