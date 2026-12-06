# 0551f – Gear pictures: keep making them after File > Open (fixes from review 0551)

**Who:** worker · **Status:** open – can start (brief 7 Dec) · **Branch:** `task/0551f-gear-pictures-fixes`
**Started by:** lead, 7 Dec 2026 00:5x (review 0551, section "0544 gear pictures (0.2.387)") · **Model:** Sonnet · effort
Medium
**Area:** `fresing_render/blender/gear_pictures.py`, `fresing_render/core/lifting_pictures.py`, their tests
(`tests/test_gear_pictures*.py`, `tests/test_lifting_pictures*.py` – new ones as needed).
**Not:** the gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py` – 0545's, merging soon) and the
gear window (0546). **Keep the interface 0545 / 0546 call unchanged:** `texture`, `icon_id`, `ready`, `stand_in`,
`on_ready`, `folder`, `forget`, `make_now`.

## Why

Review 0551 found that the gear pictures stop for the whole session once a project is opened while pictures are still
queued – every node and the gear strip then show the grey stand-in until the app is restarted. 0545 (the gear canvas)
and 0546 (the gear window) show these pictures, so this should be fixed before 0546 merges.

## The findings (from `tasks/0551-review-378-389.md`, "#### 0544 gear pictures")

1. **W** `gear_pictures.py:356` `_start_timer`: `bpy.app.timers.register(_work)` without `persistent=True`, and
   `_S["timer"]` stays True. Blender drops non-persistent timers at File > Open (proven: `tasks/0551/proofs/` –
   registered True → False) and nothing resets the flag. **Fix:** `persistent=True`, **and** ask
   `bpy.app.timers.is_registered(_work)` instead of trusting the flag (0515's `_snapshot_tick` does it that way).
2. **K** `own_failed` is keyed by the model's path and never cleared (`forget()` leaves it): an own item whose model
   failed once keeps the kind's picture for the session even after the file is fixed. **Fix:** key it by path + the
   file's stamp (mtime + size, or the content hash 0544 already uses), and let `forget()` clear it.
3. **K** `core/lifting_pictures.py:196` spreader frame: `k = (n + 1) // 2` eyes a side – a 3- / 5-eye frame is drawn
   with 4 / 6 eyes while its key says 3 / 5. **Fix:** draw exactly n eyes (odd n: the extra eye on one side or in the
   middle – say which in the report); the picture key stays the same for even n so cached pictures stay valid.
4. **K** `gear_pictures.folder()` removes every other `v*` folder: two installs with another `SHAPES_VERSION` sharing
   the cache folder delete each other's pictures at each start. **Fix:** remove only older versions' folders that have
   not been used for 30 days (touch a marker file when a folder is used), never a newer version's.

## Do

1. A test per finding that fails before the fix (for 1: a real-app or bpy-module test that queues pictures, does
   File > Open of another project, and checks a new picture is made – not the stand-in).
2. The fixes above; one console line at most per failure, as today.
3. If finding 3 changes the picture of odd-eyed frames, bump nothing else; say in the report which keys changed.
4. Nothing visible changes for a user before 0546 (no PC-check line, no tour stop, no guide line) – say so in the report.

## Done when

- [ ] the four tests fail before / pass after
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (after 0546: open a project while the gear window makes pictures – the pictures still come)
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Owner's check:**

**Open points / follow-up tasks:**
