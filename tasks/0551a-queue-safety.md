# 0551a – Queue safety: the PC's night queue never loses jobs, never renders the wrong project

**Who:** worker · **Status:** running (7 Dec) · **Branch:** `claude/trusting-johnson-f2mnq8`
**Started by:** lead, 7 Dec 2026 (review 0551 "#### 0515 …" + "#### 0514 …" #4; 0552 F7) · **Model:** Opus · effort High
**Area:** `fresing_render/core/queue_store.py`, `blender/queue.py`, `blender/ops_queue_pc.py`, the queue lines of
`blender/lock.py` (0476a, 0508 and 0551e also change `lock.py` – your lines last; whoever merges second merges `main`
first), the queue's tests.
**Not:** `handlers.py` (0556's now – fix the undo case inside `queue.py`), `finish_view.py` / `ops_video.py` (0551e),
`render.py` / `queue_runner.py` beyond what a finding needs.

## Why

The owner's night renders live in one file for the whole PC (`queue.json`, 0515). Review 0551 **proved** that a busy or
broken file reads as "empty" and is written back empty – every project's waiting jobs gone – and that two unsaved
projects share one queue key, so a picture renders the **wrong model**. This is data loss: first in the wave.
0552 then measured that **Start now** saves a full copy with a thumbnail (22.8 s at 100k) and starts a renderer that
needs the project's memory a second time – the 16 GB test machine ran out and the app was killed.

## The findings (read `tasks/0551-review-378-389.md`, "#### 0515 one night queue …" #1–8, "#### 0514 …" #4, and
`tasks/0552-big-model-numbers.md` F7; the proofs are in `tasks/0551/proofs/` – `wipe.py`, `test_unsaved.py`,
`test_saveas.py`, `test_resurrect.py`, `drawcost.py`)

1. **#3 data loss** `core/queue_store.py:54–76, 126–135`: an unreadable (20 × 50 ms `OSError`) or broken file reads as
   an empty store and `edit` writes it back; `_write` has no fsync before `os.replace`; the bad read is cached.
   **Fix:** a read that fails is an error, never "empty": `edit` refuses to write over a file it could not read (retry
   with back-off, then one plain line "The render queue is busy – try again in a moment"); fsync the temp file and its
   folder before / after `os.replace`; keep the last good copy (`queue.json.bak`) and read it when the main file is
   broken (say so once); never cache a failed read.
2. **#1 wrong model** `queue.py:108` `project_ident` + `:379` `snapshot`: every unsaved project of a session is
   `<unsaved <session>>`. **Fix:** an unsaved project gets its own key (a uid stored in the scene at its first job), and
   its copy-on-add belongs to that key only.
3. **#4** `queue.py:1278` `project_saved`: jobs follow a project only on its first save. **Fix:** Save As moves this
   project's jobs to the new file (the old file keeps none of them unless it is still open).
4. **#5 race** two app windows: `_start_pc` (:1016–1055) checks `is_running`, copies and launches outside the lock; two
   later starts at the same clock can both start a renderer; `_run_of` caches pid 0. **Fix:** decide "who starts" inside
   the store's lock (a `starting` stamp with pid + time), launch after; never cache pid 0.
5. **#6 undo** `queue.py:252` `push` via `handlers._after_undo`: a job removed in window B comes back after Ctrl+Z in
   window A. **Fix (in `queue.py`):** the store is the truth – after an undo `push` never re-adds a job the store no
   longer has.
6. **#7 Client view** `lock.py:71`: `queue_remove`, `queue_move`, `queue_start`, `queue_stop` reach every project's
   jobs. **Fix:** in the Client view these act on the open project's own jobs only (the others are drawn but greyed,
   "another project"); a test.
7. **#2** `ops_queue_pc.py:62` `keep_and_quit` + `spawn_waiting`: with a renderer still running at Ctrl+Q, "Keep the start
   and quit" starts nothing and says nothing. **Fix:** the waiting jobs still get their later start (or one line says
   why not).
8. **#8 slow draw** `queue_store.read` deep-copies the whole store on a cache hit, up to twice per row, + O(N) `abspath`
   per row: 1.7 ms a row at 150 jobs. **Fix:** one read per redraw, no copy on a cache hit (hand out read-only
   tuples), paths normalised once.
9. **0514 #4** `queue.py` `encode_mp4`: `buffersize = 2 * kbps` = 7,000; Blender 5.2.3 clamps it to 2,000. **Fix:** 2,000 (or
   `min(2_000, …)`) with a comment.
10. **0552 F7 Start now:** (a) the queue's copy is saved **without a thumbnail** (2.1 s instead of 22.8 s at 100k; the copy
    is never shown in a file browser); (b) before a renderer starts, estimate the memory it needs (the project's own
    peak this session, or the .blend's size × the factor 0552 measured) against the PC's free memory and say in words
    when it will not fit ("This project needs about 7 GB more – close other programs or render tonight with the app
    closed"), with Start anyway / Later. Never start silently into an out-of-memory kill.

## Do

1. A failing test first for each of 1–7 and 10a (the proofs show how); keep the six-process lock stress test green.
2. The old store file format stays readable (a `queue.json` of 0.2.378–0.2.403 opens unchanged); add fields only.
3. Measure: a row's draw cost at 20 / 60 / 150 jobs before / after; Start now at 11k (and 25k if the machine allows) with
   and without the thumbnail.
4. Guide (7 Render queue): one line on what happens when the queue file is busy, and the memory line. PC-check
   `queue.one_queue`: add the busy-file case if it fits.

## Done when

- [x] the tests fail before / pass after; `wipe.py`'s case keeps all 3 jobs; the numbers in the report
- [x] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (two projects with night jobs, one unsaved: each renders its own model; Ctrl+S during a render; the Client view's
      queue buttons touch only the customer's project; Start now on a big model says the memory first)
- [x] TASKS.md: this row done

**Running beside it now (lead 7 Dec 15:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green, waiting for the claim: **0476a** show a row's parts (new `part_show` files; `joint_show.py`, `lock.py`,
  `prefs.py`, `ui_settings.py`, `pccheck/heavy.py`, `pccheck/stress.py`)
- running: **0508** asset picker – retaking its pictures (`libraries.py`, `core/libraries.py`, `material_picker.py`,
  `ops_material_picker.py`, `ui_material_picker.py`, new `asset_*` / `ops_asset_picker.py` / `ui_asset_picker.py`,
  `props_place.py`, `lock.py`, `ui.py`, `ui_settings.py`, `tour.py`, `lessons/mill.py`) · **0551e** camera-view labels +
  e-mail clip (`finish_view.py`, `callouts.py`, `email_clip.py`, `estimate.py`, `ops_video.py`, `video.py`, `lock.py`) ·
  **0546** the Lifting gear window (new `gear_window.py`, `ops_gear.py`, `ui_gear.py`)
- this wave (briefed 7 Dec 15:xx): **0551a** queue safety (`core/queue_store.py`, `queue.py`, `ops_queue_pc.py`, lines in
  `lock.py`) · **0551c** Add model from project + Place (`copy.py`, `ops_copy.py`, `ops_from_project.py`,
  `project_name.py`, `place.py`, `ops_place.py`, `ui_place.py`) · **0551d** Build record + hand keys + camera curve
  (`core/hand_keys.py`, `animation.py`, `camera_path.py`, `ops_camera_path.py`, `rebake.py`, `ops_scene.py`,
  `ops_motion.py` – the Build question only) · **0480g** exploded slider in the Client view + web page
  (`ui_lead_motions.py`, `web3d.py` – the motion clips, `fr_page.js`, `fr_player.js`, `xviews.py` `_mm_set` /
  `ui_xviews.py` / `props.py` `exploded_views_index` – the lock, a line in `lock.py`) · **0554** sea speed + Hs / Tp
  up front (`surroundings.py`, `sea_settings.py`, `ui_sea.py`, `core/sea_types.py`) · **0555** Build / Stop hooks
  (`people.py`, `vessel_work.py`, `tc_person.py`, `gcode.py` `prepare`, `air.py`, `coolant.py`) · **0556** part tree kept on
  a click (`handlers.py`, `logic.py`, `tree.py`) · **0557** text size kept (`view_start.py`, `first_setup.py`, one row in
  `ui_settings.py`) · **0558** animator round (`ops_motion.py` Show its keys, `joints.py`, `ui_motion.py`, `gcode.py`
  Build result line) · **0560** share + Structure words (`project_lock.py`, `ui_left.py` the read-only strip, `ui.py`
  the Structure row menu, `ops_main.py` the save question) · **0364** pack caps in the 3D page (`web3d_env.py`
  `sky_block`, `web3d.py` `Baker`, `ui_web3d.py`)
- briefed, waiting: **0551b** (after 0480g) → **0480e** → **0480h** → **0480j** (Exploded views lane, one after
  another) · **0405** (after 0554, Sea lane) · **0559** Video box (after 0551e)
- shared append files (`core/functions.py`, `core/places.py`, `pccheck/checks.py`, `pccheck/heavy.py`,
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL` / `MIN_LINES_HEAVY`, `tools/ci_real_app.py`, `__init__.py` module lines,
  `props.py` additions, `blender/tour.py` new stops, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`,
  `lock.ALLOWED`): add only; whoever merges second merges `main` and settles the counts by hand.

## Report

**What changed** (`core/queue_store.py`, `blender/queue.py`, `blender/ops_queue_pc.py`, `queue_runner.py`; small
edits in `ops_motion.py` – the queue buttons' operators –, `ui_motion.py` – the queue list's rows –, a line in
`lock.ALLOWED`; guide 7 Render queue; PC-check `queue.one_queue`):

1. **The queue file is never wiped.** A file another program holds is read again for up to 3 s, then the click says
   "The render queue is busy – try again in a moment" (`qs.Busy`) and nothing is written; an edit never writes without
   the lock (20 s, a lock older than 60 s is stale). Writes: temp file + `fsync` + `os.replace` (+ the folder's fsync
   on Linux), then the same into `queue.json.bak`. A cut-off or damaged file reads the `.bak`; with no good copy left
   it is kept aside as `queue.json.damaged` and one line says the queue starts empty. A failed read is never cached.
   `wipe.py`'s case (the file held while a job is added) now keeps all 3 jobs. Old files read unchanged (a test).
2. **Unsaved projects** get their own key (`<unsaved <uid>>`), made at their first job and kept for the app session.
   Deviation from the brief: the uid is kept in the app, not in the scene – stored in the scene, an undo of the first
   Add took it away and the next Add made a new key. A project re-opened from an unsaved state never existed on disk,
   so nothing is lost.
3. **Save As** moves the project's jobs to the new file (also after the first save), unless another app window still
   has the old file open (`project_lock`). The PC check's "Beta" is now a fresh project (it was a Save As of Alpha).
4. **Two windows:** who starts is decided inside the lock (a `starting` stamp: pid + time, 120 s); the store names a
   renderer only once it runs (one write after the spawn, retried, never an error); a pid 0 is never cached.
5. **Undo** re-adds only a job this app removed itself (`_REMOVED_HERE`); a job removed in another window stays gone.
6. **Client view:** Remove / ▲▼ / Start / Stop act on the open project's jobs; other projects' rows are grey,
   ▲▼ moves among its own; Stop now while a renderer holds other projects' jobs writes `stop_<job>` files: only this
   project's jobs stop, the others go on.
7. **Ctrl+Q with a render running:** "Keep the start and quit" now starts a renderer that waits for the running one
   (its pid + folder in its queue.json, `after`; it waits while that one's status names it, it is alive and wrote in
   the last 3 h); the question says "A render is still running: the jobs that wait start after it, at 22:00 at the
   earliest". Stop now in the app stops both.
8. **Draw cost:** rows read a frozen view (`qs.view` / `qs.lookup`, no copy; stat at most every 0.25 s),
   `project_key` cached. Measured (bpy module, 4 cores, the list's `draw_item` + box): per row 0.439 / 0.776 / 1.81 ms
   → 0.036 / 0.067 / 0.136 ms at 20 / 60 / 150 jobs; a whole list redraw 8.8 / 46.6 / 271.5 ms → 0.7 / 4.0 / 20.4 ms.
9. `encode_mp4` buffersize `min(2000, 2 × kbps)` (Blender's hard max; a test reads it from the RNA).
10. **Start now on a big model:** the queue's copy is saved without its thumbnail (preference set for the save only,
    put back with the dirty flag). Measured, windowed app under xvfb, the PC check's stress model (11,228 parts,
    163 MB file): **7.2 s → 0.45 s** (2 runs each); 0552's stress models in the bpy module 5.1 → 0.26 s (11k),
    22.8 → 2.06 s (100k). Before a renderer starts the app estimates its memory: 5 × the project's file + 400 MB
    (measured 4.7–4.8 × at 2,000 and 10,000 objects: 23 MB → +108 MB, 115 MB → +556 MB) against the free memory; short
    → "This project needs about N GB more memory than the PC has free – …" with **Start anyway** / **Later**.

**Tests:** `tests/test_queue_pc_safety.py` (new, 11) + `tests/test_queue_store.py` (rewritten, 16): every new test
failed on the old code and passes now. The queue tests (`test_queue_*`, 72) pass; client view / form window /
functions / lock tests (98) pass; PC check `import.crane` + `queue.one_queue` OK locally (4.5 s).

**Windows:** `queue_runner.py`, the lock / replace / fsync code and the memory reading (`GetProcessMemoryInfo`) run
on Windows. An independent reviewer (subagent, did not write the code) read them for Windows: 4 findings – a reused
process number killed by Stop now, the runner's wait that could hang on a reused number, the old "write without the
lock" fallback, a run written before its renderer existed – plus 3 smaller ones (clock steps, a full disk, a trimmed
working set). All fixed by the worker; the tests above ran again after the fixes.

**Subagents:** one (independent Windows review, above). No code written by subagents.

**Runs:** lane runs while building; `[full run]` 47843491539 green. Then three catch-ups: (1) b22ba90d green (as
0.2.410), but I gave the claim back before main held the commit (my fast-forward was refused because main had moved by
documents only, and the unclaim ran anyway) – 0554 took the number; (2) 5e0831b7 (0.2.412): red only on a drum timing
check (`test_drum_side_0409_independent.py` LEBUS, 1.56 s against a 1.5 s limit on a runner 1.7 × slower than usual;
passes locally, spool code untouched), failed jobs re-run → green, but the claim ran out during the re-run (a re-run of
failed jobs is not counted as "a run going" by the claim's expiry – a gap in `ci_status.py`) and 0554 took it; (3)
7551ace9 as **0.2.415** green (run 47978532989, full, 36.7 min); main had moved by its task list only, so one
merge of that (no run) and main fast-forwarded to 9440cc76. Four test runs after the `[full run]`, none for a fault of this task. `ops_motion.py` / `ui_motion.py` merged with 0551d / 0558 without a conflict.

**Open:** `place_of` is still one pass over the jobs per row (0.136 ms a row at 150 jobs – fine). `ops_motion.py` /
`ui_motion.py` are also in 0551d / 0558's files: my edits there are a few lines in the queue operators and the queue
list (whoever merges second settles them).

**Owner's check** (after the update): (1) open project A, add a picture, Start later 22:00; File > New, import another
model, **don't save**, add a picture; save a third project B and add a picture; quit with Keep the start – in the
morning each picture shows its own model. (2) Start queue on a video, press Ctrl+S while it renders – the queue goes on
and the list keeps all jobs. (3) In the Client view, with another project's job in the list: its row is grey, − / ▲▼
do nothing to it, Stop now stops only this project's job. (4) Start now on your biggest model with other programs
open: if memory is short it says how much first (Start anyway / Later); the start itself takes well under a second
for the copy.
