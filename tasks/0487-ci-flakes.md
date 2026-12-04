# 0487 – CI flakes: the weldment / decals fast update, the render-stop timing, the material picker's "Mine" picture

**Who:** worker · **Status:** done (4 Dec 2026, 0.2.359)
`task/0487-ci-flakes`
**Started by:** lead, 3 Dec 2026 23:4x (owner 23:4x: "the CI flakes task now"; three flakes seen in a dozen tasks' runs) · **Model:** Opus · effort Medium
**Area:** `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py` (after 0467
has merged); app code only if a flake is a real fault: `blender/decals.py` / `reimport.py` (after 0345),
`blender/ui_material_picker.py` / `material_pictures.py` (only after 0287 **and** 0360 have merged – else report it).
Point 5 (added by the lead 4 Dec 00:0x): `tools/ci_times.json`, `PYTEST_GROUPS` in `tools/ci_groups.py`, the CI
lines of CLAUDE.md section 5 (additively).
**Not:** any other `tools/ci_*.py` change beyond the one timing value in point 2's control and point 5 (if 12
groups need `ci_precheck.py`'s share changed: report it, don't change it here); any other test.

## Why

Every flake costs a re-run of failed jobs and, on the merge path, holds the version claim while other tasks wait. Three
keep coming back:
1. `test_update_reuse.py::test_fast_update_is_the_full_update[weldment]` – decal count / polygons **4 vs 2**, passes
   alone locally (0451 run 47149234902; also 0295, 0357, 0371, 0413, 0425, 0426, 0432, 0445, 0464's trains, 0470).
   Its twin `[decals]` once (0367).
2. The real-app control `renderstop` (task 0444): Blender's own render must stop within 3 s of a real Esc – **3.31 s,
   3.86 s, 0.3–0.5 s over** on busy runners (0401, 0409, 0447, 0461, 0464).
3. `ui_test_material_picker.py` "it is listed under Mine with its picture" – picture empty right after the background
   render (0451 run 46901635384).
4. **(lead 4 Dec 00:0x, owner: "some tests take double the time of the rest?")** Job times of the three full runs
   of 3 Dec evening – 0475 run 47205398503, 0467 run 47211979051, 0479 run 47216254896: most jobs 18–24 min, but
   each run lasted as long as its slowest job: **33, 31, 33 min**, and the slowest was a different job each time
   (suite 7 · suite 3 · pccheck). The same job swings 10–15 min between runs (suite 7: 33 / 22 / 20; pccheck: 19 /
   25 / 33); quickest real-app jobs (tour, ui) 13–14 min. On paper the 10 pytest groups are even (25.7 min each).
   Likely cause: slow runners – in `tools/ci_times.json`'s history one recorded run has nearly every big file 1.5–2 x
   slower at once (`test_tour_clash.py` 539 → 829 s, `test_render_kit.py` 227 → 439 s). The times were last recorded
   29 Nov (run 46216801134); **61 of 485 test files have no recorded time** (counted as `NEW_FILE_SECS` = 30 s).

## Do

1. **Flake 1 – find the cause, don't loosen the test.** Run the case many times (`pytest -x --count` or a loop, with
   and without the other tests of its group, in GitHub's group order – `tools/ci_times.json`). 4 vs 2 is likely an
   order or a leftover (a decal object or mesh from an earlier test, a name `.001`, an unordered set). Fix the cause in
   the test's set-up, or – if the fast update really keeps two extra decals – in the app (after 0345), with a test that
   fails on the old code.
2. **Flake 2:** measure what the 3 s holds on a busy runner (the time from the X event to the stop, split into the
   event's arrival and Blender's own render stop). If the app is fine and only the runner is slow, measure against the
   runner (e.g. a calibration step's time) or move the bound to what a user feels (owner: "a picture can be stopped"),
   with the reason in the test. Never a bare bigger number.
3. **Flake 3:** wait for the picture by the picker's own "ready" signal (or a bounded poll), not a fixed sleep; if the
   picker shows an empty picture to a user too, that is an app fault – report it (0287 / 0360 own that file now).
4. Prove it: each fixed case passes **50 times in a row** locally and in one GitHub `[full run]` (name the run).
5. **Job times (Why 4) – after the flakes are fixed:**
   a. Record the test times from three green full runs of today's `main` (`python3 tools/ci_status.py --run <id>
      --record`, one run at a time; the pytest split takes the slowest of each file's last 3) – no file left on the
      30 s guess.
   b. Name the cause of the swings: per job, the slowest files in the slow run vs the quick run (`ci_status.py --run
      <id> --log …`), and whether the runner was slower across the board (the same files all slower) or one file
      varied (a queued render, a wait). A file that varies by itself goes in the report with numbers – fixing it
      belongs to its owner's lane.
   c. Try `PYTEST_GROUPS = 12` in one `[full run]` against 10 (same commit otherwise): keep 12 only if the run's
      slowest job drops by ≥ 4 min **and** two full runs still fit the 60 slots with the claim's reserve (count the
      jobs; `ci_precheck.share`'s widths). The real-app groups (`GROUPS` in `tools/ci_real_app.py`) stay as they are
      unless one is slowest in all three runs – then say which test to move, don't move it here.
   d. Aim: a full run usually ≤ 25 min (today ~31–33). Update CLAUDE.md section 5's test-suite line and "about 12
      minutes" sentence with the measured numbers and the run ids.

## Done when

- [x] Each flake: cause named; fixed in the test or the app, or reported with numbers if the fix belongs to a busy file
- [x] 50 × green locally per case; **one `[full run]`** green; version claim (`--no-version` if only tests and tools
      changed); merged (CLAUDE.md section 2); report with the runs
- [x] Point 5: times recorded from 3 green full runs (run ids); the swings' cause named; 10 vs 12 pytest groups measured
      and the choice written with the numbers; CLAUDE.md section 5's CI lines match
- [x] TASKS.md: this row done; the "moving the user-test driver to `tools/`" task named as next in the lane

**Running beside it now (lead 3 Dec 23:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.340): **0467** `blender/ops_render_view.py`, `render_view_settings.py`, `form_window.py`,
  `ops_main.py`, `tour.py`, `core/view_render.py`, `tools/ci_real_app.py`, `ui_test_render_stop.py`,
  `ui_test_render_view_window.py`
- green, claims next: **0345** `blender/build.py`, `reimport.py`, `decals.py`, `lifting.py`, `lifting_rig.py`,
  `place.py`, `weld_cad.py`, `tools/update_timing.py` · then **0385** `.github/workflows/assets-release.yml`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py`, `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py` (the sea rows),
  `ui_vessel_motion.py`, `blender/locations.py`, `tools/sea_types_pictures.py`, `ui_test_sea.py`
- running: **0479** new `core/lifting_gear.py`, `lifting_hang.py`, `lifting_hoist.py`, `lifting_library.py`,
  `lifting_set.py`, `lifting_shapes.py`, `lifting_snap.py` · studies **0480**, **0481** (findings only, no shared file)
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave: **0350b** `blender/build.py` (after 0345), `logic.py`, `materials.py` (the LOOK_VERSION < 4 branch only),
  `rule_sets.py`, `handlers.py` (`_upgrade_steps`), `gcode.py` (`upgrade_runup`) · **0482** `blender/ui.py` (the 1 Import
  and 2 Structure headers only), `ui_motion.py` (the "Explodes:" line only), `ui_top.py`, `workspaces.py`,
  `house_import.py`, new `blender/panel_cache.py` · **0362** `blender/props_scale.py`, `people.py`, `person_rig.py`,
  `surroundings.py` (after 0402 has merged; its props / materials parts only) · **0304** `blender/lessons/`,
  `lesson.py`, `ui_tour.py`, `hub_progress.py`, `tour.py` (after 0467 has merged; additively) · **0487** (after 0385)
  `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py` (after 0467) ·
  **0483–0486** findings only, no shared file
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 4 Dec 2026 (branch `task/0487-ci-flakes`).

**What changed:**
- **Flake 1 (`test_update_reuse[weldment]` / `[decals]`, "4 vs 2") – an app fault, fixed in `blender/decals.py`.** In the
  GitHub logs it is always the decal object's triangle count, either way round (weldment full 4 / fast 2; decals full
  2 / fast 4). `decals._mesh_arrays` kept a part's triangles 5 s, keyed by the mesh's **memory address** + counts. Both
  models have several boxes with the same counts (24 points, 12 triangles: FIN, GUSSET, EXTENSION PLATE; PANEL, BOX),
  and BOX changes size in revision B: a model update frees the old mesh, the new one often lands at the same address,
  and within 5 s the decal was cut to the old box. A user can hit it too (a decal on a changed part after an update).
  Now keyed by `session_uid` and checked against the points and corners as they are; `_WRAPS` by `session_uid` (it was
  keyed by the mesh's name). New `tests/test_decals_cache_0487.py`: 2 of its 3 tests fail on the old code.
- **Flake 2 (`renderstop` control, 3.3–3.9 s) – the runner, not the app.** Timed the render stats in the child: at Final
  on a CPU runner ONE Cycles sample takes ~3 s (2.6–3.4 s measured, here and on GitHub), and Blender stops at the end
  of the sample in progress: the Esc arrives at once, the sample ends 0.3–1.8 s later, the job ends 0.13–0.4 s after
  that. The check now passes when the stop is within 3 s **or** no new sample began after the event and Blender ended
  the job within 1 s of the sample in progress (`stop_split`); every line names the runner's sample time, the sample's
  end and Blender's own stop. An event that comes late (a second sample after it) still fails. The failing logs were
  always the first case (the control's Esc) – the longest sample of the session.
- **Flake 3 (picker "Mine" picture empty) – an app race, reported (not my file).** `material_picker._watch_jobs` puts
  the picture on the entries in `_S["own"]` when the job ends; a folder read started in a helper thread *before*
  `picture.png` existed is taken afterwards (`_take_own`) and replaces the entry without its picture. A user sees a plain
  swatch until the picker reads the folders again (`OWN_TTL` 30 s). 0451's failure: entry ('Mine', '') 6.4 s after
  Save. The test now waits for the picker's own entry as the window's draw asks it (`own_entries` + `find`), at most
  OWN_TTL + 15 s. Fix for the picker's lane (0287 / 0360): in `_take_own`, keep a picture a finished job set (or set
  `e.picture` when `picture.png` is there) for entries whose read found none.
- **Point 5:** `tools/ci_times.json` recorded from 3 green full runs of 4 Dec (47334448838, 47338739326, 47349269623):
  81 test files had no time, now 1 (this task's new test). `PYTEST_GROUPS` stays 10. CLAUDE.md section 5's run-time
  lines rewritten with the numbers below.

**Tested and measured** (4-core web machine, Blender 5.2.3 / bpy; the test models of `tests/data/`):
- 50 x in a row, all green: the two update cases (`-k "weldment or decals"`), `ui_test_render_stop.py` (13 of 250 stops
  took 3.0–4.3 s with two loops on the machine – each the sample in progress, failed before), `ui_test_material_picker.py`
  (29/29 each, picture listed 7.6–15.8 s after Save). `test_decals.py`, `test_decals_core.py`, `test_ci_tools.py` green.
- **Why the runs swing (5b):** queue waits ~0 in all 6 runs looked at (3 Dec 47205398503 / 47211979051 / 47216254896,
  4 Dec 47334448838 / 47338739326 / 47349269623); the job's own time swings. In suite 7, 36.5 vs 22.9 min, every big
  file was slower at once (median 1.84 x: `test_video_labels.py` 424 vs 220 s, `test_idprops.py` 294 vs 157 s). The PC
  check names its processor: over 18 green full runs of 3–4 Dec, `pccheck` took 23.0–24.4 min on Intel Xeon 6975P (13
  runs) and 32.9–33.3 on AMD EPYC 7763 (3); `pccheck-b` 15.4–16.2 on the Xeon, 21.5–21.9 on the EPYC 7763, 17.9–21.5 on
  EPYC 9V74, 14.8 on 9V45. Each kind of machine is steady to ±0.5 min: **the swings are which runner GitHub gives a
  job**; no single file varies by itself.
- **10 vs 12 groups (5c):** 10 = run 47361630445 (green, 33.6 min, pytest jobs 16.4–32.7, median 21.3; 399 job-min);
  12 = run 47368326927 (pytest jobs 15.9–27.9, median 19.5; 433 job-min; its 22-jobs-at-once check red as expected). The
  pytest max fell 4.8 min, but the run's slowest job did not (PC check 33.1 min on an EPYC 7763 vs 32.7), every run
  pays +34 job-minutes, and as a work-in-progress run it waited up to 38 min for runners (61 min end to end). Two full
  runs would fit: 22 + 22 + the claim's reserve 16 = 60 (no `ci_precheck.share` change needed). **Kept 10.** No
  real-app group was slowest in all three of the brief's runs (suite 7 / suite 3 / pccheck): nothing to move.
- **Aim ≤ 25 min:** reached only when no long job draws an EPYC 7763 (47334448838: 25.3 min). The floor is the PC check
  (23.5 min on the Xeon) – shortening it is its lane's work.

**Runs:** `[full run]` 47361630445 green (33.6 min, first try); trial 47368326927 (commit 944b461e, 12 groups, timing only) – red on purpose: its only failing test was `test_ci_tools.py`'s `test_matrices_start_with_the_slowest_and_one_full_run_takes_at_most_20_jobs_at_once` (22 jobs at once > 20 with 12 groups); no flake, gone with the return to 10 groups in 798bedf5; a second `[full run]` on the final code (10 groups) after it, at the owner's request; merge: claim 0.2.359 at 19:49 (the claim came free from 0497 before 0385 claimed; the owner's later message said to claim once free), main merged once – it brought core shared files, so run 47401933677 ran full: green, 33.5 min, 412 job-minutes on 30 jobs; main fast-forwarded to 52e49739, claim given back. 0493's drum test did not fail in any of these runs. Runs in all: 5 (full, the 12-group trial, docs, the merge's full run, plus the lane runs while building).

**Subagents:** none (the work was mostly measuring).

**Open points / follow-up tasks:**
- Picker lane (0287 / 0360): the `_take_own` race above (a plain swatch up to 30 s after Save as my material…).
- The PC check (`pccheck` group) sets a full run's floor at ~23.5 min and is the slowest job whenever it draws an EPYC
  7763: splitting it a third way would bring a full run nearer 25 min.
- `tests/test_ci_tools.py`'s "a full run starts at most 20 jobs at once" still holds the 40-slot rule; with 60 slots the
  room is (60 − 16) / 2 = 22 – say so if a task ever wants 12 groups.
- 0493's drum test (`test_drum_side_0409_independent`) did not fail in my runs.

**Owner's check:** nothing to do on the PC – these are test-machine fixes (a decal on a part whose shape changed in a
model update is now cut to the new shape).
