# 0515 – One night queue for the PC

**Who:** worker · **Status:** done (0.2.378, 6 Dec) · **Branch:** `task/0515-one-night-queue`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/queue.py`, `fresing_render/queue_runner.py`, `blender/ops_queue_schemes.py` (only if its jobs need the new project field), the queue's part of `blender/ui_motion.py` (render queue box, after 0480b), a new `core/queue_store.py` (no Blender) for the PC-wide list; tests.
**Not:** the weather panel's "each weather" button (0517); output folders (0516).

## Owner's picks (4 Dec 2026 21:52)

V9 one-queue ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

The queue and its 22:00 start belong to one project; opening another project cancels the start ("The delayed start was cancelled: the project was closed" – `queue.py`). The queue already renders in a separate background Blender from saved files (B4 P1).

## Do

1. One queue per PC (a file in the app's config folder, not in a project): each job carries its project's path and a copy-on-add of what it renders (as today's background copy); the list shows the project's name per job; jobs of another project are shown and can be removed or moved, never edited from here.
2. Opening, closing or switching projects keeps the 22:00 start; the start waits for no window. Quitting the app: one question "3 jobs wait for 22:00 – keep the start?" (the background renderer keeps going only if it already does so today – say in the report what happens).
3. A project moved or deleted before its job runs: the job fails with one plain line, the rest go on.
4. Old projects' own queues move into the PC queue once, at open (say so in one line); the project keeps nothing new.
5. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [x] two projects' jobs in one queue; switching projects keeps 22:00; a missing project fails alone
- [x] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [x] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5 Dec 2026 – branch `task/0515-one-night-queue`. No subagents and no
independent tester (no Windows-only code; the new real-app test and GitHub's real-app groups found the faults below).

**What changed:**
- **One queue for the PC:** a file `<config>/fresing_queue/queue.json` (new `core/queue_store.py`, no Blender: a lock
  file + atomic replace, so two apps and the renderer never lose a write). Every job names its project and keeps a
  **copy** of the project made right after Add (`<Renders>/_queue/copies/…`, removed once no job needs it). 7 Render
  queue's list is a view of that file: every project's jobs, in one order; new ▲ / ▼ (`fresing.queue_move`) and Remove
  work on any job; other projects' jobs are never changed from here. Each row names its project when the list holds
  several; the selected job's box has a "Project:" line.
- **The later start belongs to the PC:** New / Open / another project keep it. **Ctrl+Q / File > Quit** asks
  "3 jobs wait for 22:00 – keep the start?": *Keep the start and quit* starts the background renderer now, and it
  **waits for the time by itself** (the app may close; the PC must stay on) – before, the start was dropped when the
  app closed. *Cancel the start and quit* drops it. The window's × cannot ask: then the start is kept the same way.
- **Start queue** renders every project's waiting jobs from the top (one renderer for the PC). The open project's jobs
  render a fresh copy (as before), other projects' jobs their copy from Add (or the saved file). A project moved or
  deleted before its turn: that job fails with "The project <name> was moved or deleted before its turn …", the rest
  go on.
- **Older projects:** their own queue moves into the PC queue once when opened ("N render jobs of this project moved
  into the PC's render queue …"). A project stores nothing new but a job's project name (`FRQueueJob.project`, derived,
  in `tests/data/compat/fields.json`).
- PC-check line `queue.one_queue`, tour stops "queue" / "startlater" (texts), function entry `queue.one_queue` + guide
  anchor `queue-pc`, the user guide's Render queue section and its picture, tooltips (Start later, Start queue, Move).
- Background Blender (tests, PC check, self-test) keeps the per-project queue unless a test turns the PC queue on
  (`queue.use_store`), so nothing changed there.
- Grep of the brief's names: all there; the old "delayed start was cancelled: the project was closed" path in
  `queue.py` is gone (`delay_lost` kept as a no-op for its callers).

**Tested and measured** (4-core web machine, test crane): `test_queue_store.py` (9), `test_queue_pc.py` (6: two
projects in one queue, the start kept through Open, a deleted project fails alone and the other renders, an older
queue moves in once, move / remove other projects' jobs, undo of Add, the first save, the renderer that waits after
the app closes, an edit of a waiting job), `test_queue_delayed.py` (8), the other queue tests, `test_tour.py` (181) –
all pass. New real-app test `ui_test_queue_pc.py` (21 checks, 32 s; group motion). The copy at Add: 0.015 s and 35 MB
for the test crane. `ui_test_app.py`, `ui_test_layout.py`, `ui_test_surroundings.py`, `ui_test_rule_sets.py` pass
locally after the fix below.

**GitHub runs: 4 full runs** (handlers / `__init__` changes make every push full).
1. Red: the tour's version record, Move not allowed in the Client view, a `since=` ahead of `main`, and
   `ui_test_app.py` / `ui_test_surroundings.py` hung – their scripts set a job's quality after Add, the PC queue kept
   Final, the render passed 15 min and the left-over renderer slowed the next tests (layout, rule sets). Fixed: edits
   of the open project's waiting jobs reach the PC queue.
2. Red: the Client view's list check refused the name "queue_move" (an allowed operator with "_move"). Then 0480b
   merged; main merged in and the queue box added.
3. Red: the same check – my fix was lost in that merge (a dropped stash).
4. `[full run]` green (run 47566667354); claim 0.2.378 (taken over from 0502, idle 45 min); merge of main + version
   pushed as `[full run]` (owner's wish) – green (run 47581346499); main fast-forwarded after two task-list-only merges.

**Owner's check** (on your PC, after the update):
1. Open a project; in 7 Render queue add a picture and set Start later to 10 minutes from now.
2. File > Open another project: the first project's job is in its list, named after it; the start still waits.
3. Add a picture here too and press ▲ on it: it moves to the top.
4. Press Ctrl+Q: it asks "2 jobs wait for HH:MM – keep the start?" – click Keep the start and quit.
5. After the time: both pictures are in their Renders folders.

**Open points / follow-up tasks:**
- The window's × cannot ask: it keeps the start (the renderer waits). Only Ctrl+Q / File > Quit ask.
- A copy is made at every Add (35 MB for the test crane; a big model's copy is not measured).
- The queue's total time counts other projects' pictures but not their videos (their length is not known in the open
  project).
- The guide picture tool and `ui_screens.py` set job states by hand: with the PC queue on they must write them to the
  queue too (`guide_screens.py` does; `ui_screens.py` was not changed).
