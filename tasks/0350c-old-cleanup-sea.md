# 0350c – Old-project cleanup round c: Sea

**Who:** worker · **Status:** open – can start (brief 7 Dec; 0397 + 0401 merged, 0350b merged .345) · **Branch:**
`task/0350c-old-cleanup-sea`
**Started by:** lead, 7 Dec 2026 00:5x (0350's lane rounds, row "0350c" of `tasks/0416-baseline-readiness.md` (c))
· **Model:** Sonnet · effort Medium
**Area:** `fresing_render/blender/surroundings.py` – **only** `refresh_view_cuts` (line ~2778) and what only it uses;
`fresing_render/blender/handlers.py` – its call (lines ~204–210, "task 0202: 0.2.153's sea cut"); `sea_view_cut.py` –
`OLD_GROUP` and `old_cut_objects()` (line ~320) when nothing else uses them; `tests/test_sea_view_cut.py` – the old
case `test_a_0_2_153_project_gets_the_new_view_cut` (line ~288). Plus any other load-time upgrade of an **older
project's sea** you find by a grep (below) – remove it the same way, or list it with why it stays.
**Not:** the water, foam and wave code of `surroundings.py` (0404 works there now – different functions; whoever merges
second merges `main` first); `core/sea.py`, `sea_settings.py`, `ui_sea.py` (0404's); today's `sea_*` read as "Custom" by
0402 (that is not an upgrade – it stays); `handlers.py`'s other load steps.

## Why

The owner's rule (25 Nov, CLAUDE.md section 6 "Old projects – the baseline"): full backward compatibility only starts at
the assets-pack baseline; **before it an older project only has to open without a crash, or say "re-import"**. Each lane
removes its old upgrade code when it is free – Machining / Motion / Scene (0350a, .310) and Import / Looks (0350b, .345)
are done; the Sea lane is free now (0397, 0401, 0402 merged).

## Do

1. Remove `refresh_view_cuts`, its call in `handlers.py`, `old_cut_objects` / `OLD_GROUP` if nothing else reads them
   (`git grep`), and the old test. A 0.2.153 – 0.2.156 project then keeps its old face-deleting "FR view cut" on the sea
   (slower in the 3D view, renders the same): **it must open without a crash** – keep one test that opens a scene with
   the old group on the sea and checks the load runs through (no new upgrade code, only "no crash").
2. `git grep -n -i -E "old project|older project|0\.2\.1[0-9][0-9]|upgrade" -- fresing_render/blender/surroundings.py
   fresing_render/blender/sea_*.py fresing_render/blender/ops_sea.py fresing_render/blender/paths_sea.py
   fresing_render/core/sea*.py` – for each hit: a load-time upgrade of a pre-baseline sea → remove with its test (same
   rule); anything else → leave and list in the report. Do not touch the cable-on-the-sea upgrade code if it belongs to
   the Flex lane (0350e) – list it.
3. Count in the report: lines removed, tests removed / changed.
4. No CHANGELOG feature line beyond "Old projects: the sea's old 3D-view cut is no longer converted (0350c)"; no PC-check
   line, no tour stop, no guide change.

## Done when

- [ ] the code and its old tests gone; the "opens without a crash" test green
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (nothing to check – he has no project from 0.2.153)
- [ ] TASKS.md: this row done

**Running beside it now (lead 7 Dec 00:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging / green: **0526** (holds the claim: `material_picker.py`, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`,
  `ui.py`) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – retaking pictures with bigger node pictures, then the claim
- in their full runs: **0476a** (new `part_show` files; `joint_show.py`, `lock.py`, `prefs.py`, `ui_settings.py`) ·
  **0516** (`queue.py`, `core/queue_store.py`, `queue_runner.py`, `render.py`, `props.py`, `ops_web3d.py`, `web3d.py`,
  `web3d_env.py`, `ui_web3d.py`, `core/customer.py`) · **0524** (`copy.py`, `ops_copy.py`, `clip_file.py`) · **0512** (new
  `travel_check` files, `form_window.py`, `quiet.py`, one call in `ops_web3d.py`) · **0480f** (`animation.py`,
  `ops_motion.py`, `states.py`, `sequence.py`, `turntable.py`, `ui.py`, `ui_motion.py`, `xviews.py`, `props.py`) ·
  **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks / welds /
  import / house / clash / measure files, `ui_xviews.py`, `ops_place.py`, `ops_camera_path.py`)
- no code pushed yet: **0508** (`material_picker.py`, `core/libraries.py`, `blender/libraries.py`, `world.py`) ·
  **0532b** (`blender/paths.py`, `core/paths.py`, `tools/make_test_lay.py`) · **0480d** (new `anim_bars.py`; reads
  `animation.py`) · **0480i** (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py`, `props.py`) · studies
  **0550, 0552, 0553** (`tasks/` only)
- this wave (briefed 7 Dec 00:5x): **0551e** (`finish_view.py`, `ops_video.py`, `email_clip.py`, one line in `lock.py`)
  · **0551f** (`gear_pictures.py`, `core/lifting_pictures.py`) · **0404** (`core/sea.py`, new `core/sea_detail.py`,
  `surroundings.py` water / foam, `sea_settings.py`, `ui_sea.py`, `ops_sea.py`, `core/sea_types.py`) · **0350c**
  (`surroundings.py` `refresh_view_cuts` only, `handlers.py` its call, `sea_view_cut.py` the old-group finder,
  `tests/test_sea_view_cut.py`)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Sonnet), 7 Dec 2026

**What changed:** removed `surroundings.refresh_view_cuts`, its call in `handlers._on_load`, `sea_view_cut.OLD_GROUP` and
`old_cut_objects`, and the old test. Net 56 lines removed from the app (handlers 7, sea_view_cut 9, surroundings 27, plus
the test's body); one test replaced: `test_a_0_2_153_project_still_opens` (old "FR view cut" group on the sea, the load
handler runs through, the sea keeps its old group). Version 0.2.395. Grep of the sea files for other upgrades: nothing
else to remove – the `except` comments in `surroundings.py` (~1344, ~1393, ~2487) are safe reads of a missing sea group,
and line ~2725 (`sea_cut_ground`) is a settings key; `sea_settings.py` / `core/sea_types.py` "Custom" is 0402's
reading of today's `sea_*`, not an upgrade. No cable-on-the-sea upgrade code found in the files grepped (nothing for 0350e).
Also fixed a missing `|` in the 0536h row of TASKS.md that made the precheck fail on main.

**Tested and measured:** `tests/test_sea_view_cut.py` 12 passed (63 s, web machine). GitHub: one `[full run]` green (240 min
from start, most of it queued behind other tasks), then the merge + version run green (full, 35.6 min). Runs needed: 2.

**Owner's check:** nothing to check – no project from 0.2.153.

**Open points / follow-up tasks:** none.
