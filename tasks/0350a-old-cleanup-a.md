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

- [x] Every row done or a report line saying why; the list of removed functions / tests in the report
- [x] `old_project_0_2_195.blend` and 0352's compat test projects open without an error; full suite green (also on
      GitHub, incl. the Windows install and the tour)
- [x] Report filled in (the rows left for 0350b …), merged with the version claim, released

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

**What changed** (every row of the brief done):
- **Machining:** `gcode.upgrade_accel`, `mark_accel`, `ACCEL_MARK` (`fr_accel_v`) and their calls; `toolchange.upgrade`;
  the load-time `lock_interface` loop in `machining._on_load` (`lock_interface` itself stays: set-up and Build use it).
- **Motion:** `joints.upgrade_drivers` (`driver_biased` stays: `_write_one` uses it).
- **Scene & Render:** `props_scale.upgrade` and its block in `handlers._on_load`; the weather steps' `fr_wx_v`
  (`weather.upgrade_step`, `NEW_STEP_FIELDS`, `STEP_VERSION`, `props._wx_new_field` on five step fields).
- **Start & learn:** `workspaces.ensure`'s branch for tour / demo projects of before 0.2.164 (a project with no
  workspace now always gets the user's default, as a new one does; that general branch stays – new projects need it).
- **Way covers:** `waycover.migrate`, `_legacy`, `_copy`, `_has_content`, its load handler and register calls, the
  six `migrate` calls in `ops_waycover.py`, the leftover `FRSceneSettings.waycover` pointer (`FRWayCover` stays for
  the list).
- `handlers._upgrade_steps`: "acceleration", "joint drivers", "tool changer" taken out (rows of other lanes stay).
- `tests/data/compat/fields.json` re-recorded (`fr_accel_v`, `fr_wx_v`, `FRSceneSettings.waycover` gone); CLAUDE.md's
  three mentions; the guide's two "projects from before 0.2.45 / 0.2.124" notes. CHANGELOG lines for the merge train:
  `tasks/0350a-changelog-draft.md` (one line per removed row, no heading – the version is the train's).
- **Tests removed / changed:** `test_old_joint_drivers_are_upgraded` (removed), `test_an_old_project_keeps_its_timing`
  → `test_the_acceleration_switch_is_kept_through_saving`, the tool-changer upgrade test → plays at every M6 with ATC
  set directly, `test_old_projects_get_the_new_look_in_place` → `test_old_project_props_open_as_they_were`,
  `test_a_step_from_before_keeps_the_weather_before_it_for_the_new_values` (removed), the parametrized
  `test_an_older_tour_or_demo_project_opens_unlocked_whatever_the_default` (removed),
  `test_old_one_cover_project_opens_as_the_first_cover` → `test_the_first_cover_goes_straight_into_the_list`.
  **New:** `tests/test_old_cleanup_a.py` – the 0.2.195 project opens with no failing load step, one check per lane.
- Old projects (before the baseline) open without an error; what they lose is in the CHANGELOG draft in plain words.
  No new load-time message was added (none is needed: nothing fails, they just look like a new project would).

**Tested and measured** (4-core web machine, bpy as a module):
- Locally 161 tests of the touched areas green (`test_old_cleanup_a`, `test_gcode`, `test_machining`,
  `test_toolchange`, `test_props_scale`, `test_waycover`, `test_looks_fixes`, `test_same_step_twice`); earlier the
  weather / workspace files (193 with the first batch); `test_compat_fields` + `test_functions` green; precheck OK.
- **Load time** (`_on_load` of every Fresing load handler, cProfile, best of 3, on `main` 0.2.304 with 0381a vs this
  branch): demo "Vessel in a wind park" 128 → 122 ms; stress model (11,542 objects, made by `pccheck/stress`'s scene)
  183 → 178 ms, `handlers._on_load` 139 → 136 ms. **Small – about 3–6 ms, near the run-to-run spread (122–149 ms);**
  most of the open time is `paths._on_load` on the demo and 0381a's `logic.sync_disabled` on the stress model.
  (Before 0381a's merge `handlers._on_load` on the stress model was 83 ms.)
- GitHub: **one `[full run]`, green** – run 46529657671 on `6f1181e` (full, 30 jobs incl. Windows A + B, the PC
  check and the tour; 80 min start to end while other tasks ran). No red runs, no re-push. No subagents ran (the change is removal of small, separate functions; no
  Windows code).

**Open points / follow-up tasks (rows for 0350b …):**
- Not in this task's scope, still in `_upgrade_steps` / load handlers: the Looks (`logic.upgrade_looks`, rule sets),
  Import (`build.ensure_bases`, `repair_uids`), Sea, Lifting and Flex rows of 0352's list (i).
- **New since the brief:** task 0433 added `gcode.upgrade_runup` ("spindle run-up", `fr_runup_v`) as a load-time step –
  a new upgrade before the baseline, against CLAUDE.md section 6; kept here (not this task's), for 0350b or the lead.
- `props_scale.VER_KEY` / `VERSION` (`fr_prop_ver`) are still written by `surroundings.py` and `person_rig.py` but no
  longer read at load – take them out with the Scene & Render lane's next task.
- `workspaces.app_made` stays (`take_in` uses it).
- The branch is `claude/amazing-cannon-9n70kp` (the session's), not `task/0350a-old-cleanup-a`.

**Merge:** the merge train (0464) did not take the branch; merged by hand on 1 Dec – main (0.2.309) merged, a second
`[full run]` (run 46611977005, green, 32 min; main had brought code), claim 0.2.310, version + CHANGELOG (docs run
46617387074, green), fast-forward, reuse run 46617993294: released **0.2.310**, offered to the apps; claim freed.
**Runs:** 2 full (one per merge of main), 1 docs, 1 reuse; none red.

**Owner's check:**
