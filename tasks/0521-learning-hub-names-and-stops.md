# 0521 – Learning hub: one name, the tester's way in, stops that show what they say

**Who:** worker · **Status:** running (worker, 4 Dec) · **Branch:** `task/0521-learning-hub-names-and-stops`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/tour.py` (stops: `show_in_ui`, sets, Go), `blender/ops_tour.py` (Go, Copy words, the tester's entry), `blender/ui_tour.py`, `blender/hub_progress.py`, `blender/learning.py` / `ops_learning.py` (Education keeps its workspace), `blender/ui_topbar.py` (the Help entry's name), What's new's words (grep "Make the tour"), `tools/tour_versions.py` record; tests.
**Not:** the lifting marks in the camera view (T3 → 0533); new lessons (0535).

## Owner's picks (4 Dec 2026 21:52)

P5 keep ★ · P6 hub ★ · P7 help ★ · T1 auto ★ · T2 make ★ · T4 yes ★ + the B8 F1 rows. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Every learning set and lesson opens in All functions, so Education changes nothing a teacher sees. What's new says "Make the tour" / "0 new test models"; the result is called Learning hub; Help has no "test tour". The hub's tester face (OK / Problem / Note… / Copy results) is only reached from Help > Open the Learning hub (0499's stop-gap). Go leaves the view solid, so ~20 stops (weather, sea, growth, stickers, finishes, marker bands, wear, wake) show their look only after Live preview; stops 114–116 say "this stop saves / exports" but Go makes nothing; finding a stop means scrolling, OK / Problem / Next move with the list (B6 P1; B7 P7; B8 P1–P5).

## Do

1. **One name** (P6): "Learning hub" everywhere (What's new: "Update the Learning hub – 1 lesson model changed"); grep every "tour" the user can read.
2. **The tester's way in** (P7): Help's entry "Test the app – OK / Problem…" opens the tester's face; learners never see OK / Problem. Replace 0499's stop-gap, keep its test.
3. **Education** (P5): learning sets keep the user's workspace when it is Education.
4. **Go shows the look** (T1): Go turns Live preview on for the stops whose look needs it (a flag per stop; list them in the report); back to solid at the next stop that does not.
5. **Go makes the file** (T2) at stops 114–116 (5–40 s; the stop says where it went).
6. **An easier list** (T4 = B8 row 12): "Find a stop by number"; OK / Problem / Next always in one place beside the list.
7. **B8 F1's rows** (0484 report: rows 3–8, 10, 11, 13–17 – read its F1 line): each stop shows what its card says.
8. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [x] a tour pass of the ~20 look stops on the web machine with Live preview by Go (pictures in the report); 114–116 make their files; find-by-number; one name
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

**Chat / date:** worker (Claude Code on the web), 4 Dec 2026. Version: see TASKS.md / CHANGELOG (claimed at merge).

**What changed:**
- **One name (P6):** "Learning hub" everywhere the user reads it – the folder `Documents\Fresing Render\Learning hub`,
  the files ("Learning hub <v>.blend", "… files", "… results"), the sticker of the decals stop and the watermark
  text, Help / Fresing / Learn entries, the cards and messages, My learning list's button **Hub** (was "Tour"). What's
  new: "Learning hub: 1 new lesson model, 2 lesson models changed" and the button **Update the Learning hub – N lesson
  models changed** (never "0 new"). Internal names (camera "Tour view", shot names, code ids) stay.
- **The tester's way in (P7):** Help > **Test the app – OK / Problem…** (`fresing.tour_test`) opens a made hub with the
  tester's face, else makes it with `test=True`; the make carries `test` as its own setting through Open it now and Try
  again – 0499's `HELP["at"]` clock is gone (its test kept and widened). A learner never sees OK / Problem.
- **Education (P5):** a hub project or a lesson's project opens in **Education & training** when that is the user's
  workspace (never for the tester, never for the lessons of the Workspaces chapter) – `learning.keep_education`.
- **Go shows the look (T1):** `Stop.live` on 21 stops – materials, decals, cut_look, marine, finishes, served, vessel,
  weather, weather_step, start_scene, night, wx_thunder, wx_sunrise, wx_sunset, wx_mist, wx_hail, wx_heat, props,
  sea_cable, vessel_work, mesh_import. Go turns Live preview on there and back to solid at the next stop without it –
  only when Go turned it on; a Live preview the user chose (the button's remembered choice) is never turned off. The
  stop's box says "Go turns Live preview on".
- **Go makes the file (T2):** stops 116–118 (web3d, web3d_env, web3d_light) save their file at Go; the bottom line says
  "Saved Crane web 3D.glb in the Learning hub's folder".
- **An easier list (T4):** Go and Next (OK / Problem / Note… for a tester) in one box above the list, numbers only
  ("Go: 33", "Next: 34") so Next never leaves a narrow panel; **Find stop no.** under them (typing a number picks the
  stop; it shows the picked stop when a hub opens); the stop's text in the box under the list.
- **B8 F1 rows:** 4 (start_here / house texts), 5 (house_toolbox), 6 (weather_step and wx_thunder no longer play by
  themselves – "press Play"), 7 (close cameras for the drawn hose, chain, cable, kinds and chain types), 8 (each weld
  stop shows only its own weldment and its own symbols), 10 (workspace: Fresing > Unlock… brings Full access), 11 (the
  backups stop asks nothing at Go), 13 (still: no logo; finishing: no watermark), 14 (settings names all 12 tabs –
  the scroll belongs to F3 / `ui_settings.py`), 15 (material picker's count; **props**: the warehouse racks and the
  container hid five props – now the clean factory hall with the container at the far end; **import again**: the second
  copy took another stored read of the same file – 18 parts instead of 20 – and stood 5 m aside overlapping the first;
  now the crane's own stored import, 10 m aside), 16 (crane_setup text), 17 (Copy results: "paste them into an e-mail or
  your report"). Row 3 → task 0533.
- PC-check line **tour.go_shows** (Full; MIN_LINES_FULL 193), function **help.tour_test** + guide anchor `tour-test`,
  guide chapters (Fresing menu, What's new, Learning hub) and the picture `panel_tour.png` made again (it was from
  0.2.150; the guide mode now crops the left panel itself – `trim_sidebar` took a list column for the tab strip).
- Real-app test harness: the first-start set-up test gets a home folder and settings files of its own. Found by this
  task's lane run, which put "start" and "firstsetup" in one job: "start" makes this version's whole hub in the shared
  Documents, and the set-up then found it made (also on `main`'s code, measured – full runs keep them in different jobs).

**Tested and measured** (4-core web machine, test models only):
- **Tour pass of the Live-preview stops** (`tasks/img/0521_go_live_stops.jpg`): Go's set-up of all 21 + import_again and
  web3d in the bpy module, then a 480 × 270 Cycles render (16 samples, CPU) through each stop's camera – what Live
  preview shows. Every check passed after the two fixes above; 2.0–5.7 s per stop.
- Stop 116's Go saved "Crane web 3D.glb" (0.2 MB, 7,046 triangles) in 5.8 s; 117–118 make theirs through the
  same check Go runs (`test_go_sets_the_stop_up_and_its_check_passes`); Go itself is tested on 116
  (`test_go_makes_the_web_3d_model`: the .glb and the page in the hub's files folder).
- `tests/test_tour.py` 175 passed (the whole hub built, ~10 min); new tests: live_now, makes flags, one name, find by
  number, buttons in one place, welds' own weldment, drawn close cameras, Go makes the web 3D files, Education kept,
  the backup stop asks nothing, every prop seen by the camera (rays), the import copies apart; test_start, test_keys_0497,
  test_lessons, test_functions, test_user_guide, test_tour_versions, test_pccheck green.
- Real app (locally, xvfb): **tourui 36/36** (new: Find stop no., the Help entry, Go on stop 1 turns Live preview on,
  the next stop goes back to solid); start, quiet, lesson, left, firstsetup in one job 77/148/45/55/46 all passed.
- GitHub runs: 4 – lane run 1 red (the start/firstsetup interaction above, fixed in `ci_real_app.py`); the `[full run]`
  47442582575 green (112 min, many tasks queued); after the claim (0.2.370, waited ~2.5 h behind 0501, 0488a, 0477a)
  the merge of `main` ran full, not catch-up – `tools/ci_real_app.py` / `ci_check_pccheck.py` had conflicts (both
  sides raised counts) settled by hand: 47472606028 green (34.5 min); then a docs run for main's report-only commits.
- Released: https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.370

**Owner's check** (on your PC, after the update):
1. Help > **Test the app – OK / Problem…**: the Learning hub opens (or is made first) with OK, Problem and Note…
2. Type **1** in **Find stop no.**, press **Go**: the crane's materials show rendered (Live preview on).
3. Press **Next** until stop 28 (no Live preview): the view goes back to solid.
4. Find **116**, press Go: after 5–40 s the bottom line says "Saved Crane web 3D.glb in the Learning hub's folder".
5. Find **27**: all props show (three people, pallet, barrier, IBC, gas rack, trolley, the container at the end).

**Open points / follow-up tasks:**
- Row 3 (lifting marks in the camera view) → task 0533. Row 14's scroll → F3 (`ui_settings.py`, 0477a's file).
- Row 15: stop 10 (measure labels' ghost copy) and stop 38 (cylinder list "Luff 2 mm") need your PC (GPU drawing);
  "a click on a person shows no pose / clothes" (stop 27) was not reproduced here – please say if it still happens.
- The camera and shot names in the hub's projects stay "Tour view" / "Tour: …" (internal sample names, not texts).
- Live preview on a slow PC: the 21 stops render while you look; the user's own Live preview choice still decides
  when a hub project opens.
