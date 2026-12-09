# 0520 – Update progress window and "Allow online access"

**Who:** worker · **Status:** done (0.2.446, 9 Dec) · **Branch:** `claude/epic-maxwell-74chqy`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium (Windows code)
**Area:** `fresing_render/update_helper.py`, `fresing_render/winexe.py` / `appicon.py` only if the window needs them, `blender/updates.py`, the Updates part in `blender/prefs.py`, `blender/ui_assets.py` (one button), `blender/assets_install.py` (the off line); tests (the window's text logic in pure Python).
**Not:** the update's download / install steps themselves (only their progress is shown).

## Owner's picks (4 Dec 2026 21:52)

P8 button ★ · P9 window ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Update now: the window freezes, is gone ~2 min, then the app starts again (B7 P9). Updates and Assets say "online access is off" and where to switch it on in words (since 0496) (B7 P8).

## Do

1. **Update window** (P9): the updater shows a small own window "Downloading… (34 MB of 120) / Installing… / Starting again" from the moment Update now is pressed until the new app is up; on failure it says what failed and that the old version still works. Windows first (the owner's PC); Linux the same if cheap.
2. **Allow online access** (P8): a button where Updates / Assets say it is off; it sets Blender's own setting, saves preferences, one plain line on what it means ("The app may check for updates and fetch libraries"); company rule (`.frsetup` `"online": false`) hides the button and says who decides.
3. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] Update now shows its window on the Windows CI install; the online button switches Blender's setting
- [ ] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [ ] TASKS.md: this row done; the Status lines of the tasks that waited for this one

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

**Chat / date:** Claude Code on the web, 9 Dec 2026 (branch `claude/epic-maxwell-74chqy`).

**What changed:**
- **Update window (P9).** New `fresing_render/update_window.py`: its own small program (Blender's Python, `-I`, a copy in
  the update folder) with a Win32 window (ctypes: title, two lines, a bar, Close) that follows `progress.json` in the
  update folder: the app writes `download` (… 34 of 120 MB), `saving`, `closing` (`blender/updates.py`:
  `start_window`, `window_stage`, `launch_window`); `update_helper.py` writes `waiting`, `others`, `installing`,
  `starting`, `failed` (`progress()`, plan key `progress_file`; a heartbeat every 15 s while it waits or installs); the
  app started again writes `up` (or `open_again` after a failure) in `read_status` – the window closes 3 s later. A
  failure stays on screen with what failed and "the old version still works" ("Nothing was changed" when it stopped
  before the install; "start it from the Desktop / Install.bat" when nothing could be put back). Linux: no tkinter in
  Blender's Python → the program logs "no window on this system" and ends. `FRESING_UPDATE_WINDOW=1` shows it for an
  app in the background (the Windows CI), `0` never.
- **Allow online access (P8).** `core/online.py` (texts, who decides), `blender/online.py` (`fresing.allow_online`:
  sets `preferences.system.use_online_access`, saves Blender's preferences, starts the update and pack checks). The row
  replaces the three "where the switch is" lines in Settings > Updates (`prefs.draw_updates`) and sits under the
  "offline" line of Settings > Assets > Libraries by address (`ui_assets`). Company set-up `"assets": {"online": false}`
  (0507's switch): no button, "your organisation's set-up (<name> [badge]) decides". `--offline-mode`: no button, says so.
  `updates.ONLINE_OFF`, the Check now tooltip and the pack's off line now point at the button.
- PC-check lines `updates.window` (a made-up update through the real window, `updates.example_window`) and
  `online.allow` (MIN_LINES_FULL +2, 244 after merging main); tour stop `update_window` in the crane set (Go shows the example window;
  MIN_LINES_TOUR / MIN_CHECKS tour +1, 180 after merging main); functions `help.update_window`, `help.allow_online`; guide sections
  `#update-window`, `#allow-online`; two guide-search questions. Windows CI (`ci_windows_install.ps1` U): the in-app
  update runs with the window and checks the log ("window: shown", "Installing", "closed (by itself)");
  `update_test_blender.py` after-phase checks the window was told "up".
- No saved project data, no new property (no compat line).

**Tested and measured** (4-core web machine, Linux):
- `tests/test_update_window.py` (new, 13: every stage's text, failures, stale texts, the file writers, the helper's
  stages in a real `update_helper.run` with the fake Blender, the program started as the app starts it; one Windows-only
  test runs the real window on GitHub's Windows), `tests/test_online_access.py` (new, 6), and the touched files
  (tour, functions, guide, settings, updates, assets install, libraries, words 0496): 389 passed.
- PC-check lines locally (bpy module): both OK (Linux: no window).
- Real Blender 5.2.3 with the app template, background: `use_online_access` saved with `save_userpref` is kept over a
  restart (off → read off, on → read on).
- Independent review (a helper agent that did not write it) of the Windows code: the ctypes types / struct / callback
  are sound; 8 points found and fixed – a stale-file check that would have told the user to start the app during a slow
  close (fixed by the helper's heartbeat), writes lost while Windows refuses a swap (longer retry + write in place), a
  refused read showing "Getting ready" (last state kept), `view()` errors never closing the window, a reused window's
  30-min limit, a lost window pid, "of 0 MB", "still works" after a lost install, text cut off (taller window).

**Version / release:** 0.2.446 – https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.446

**Runs:** 3 full runs + 2 single-job re-runs. Full 1 red (6 own faults, all fixed); full 2 (`[full run]`) green after
re-running the Linux PC check (a known intermittent segfault in `looks_plain_steel`, see 0537a's report); after the claim,
the merge of `main` ran full (a hand-settled conflict in `__init__.py`) – red because test suite 5 had 2 skips (0481a's
`test_side_look` preference test and the meshopt test, put together by the new group balance; no test failed):
`tools/ci_pytest_summary.py` now counts "no preferences in Blender as a module" as an expected skip; full 3 green after
re-running "real app ui", whose gear-canvas timing (0545/0546's `ui_test_gear_nodes.py`) read 152 ms against its 150 ms
limit on a slow runner – a limit for the lead to look at, nothing of this task.

**Owner's check** (on your PC, after the update that brings this):
1. Fresing > Help > Fresing Render PC check (Full): the line "Update window" shows the small window for ~10 s.
2. At the next real update: press Update now – the window "Fresing Render update" shows the download, then stays while
   the app is closed (Installing …) and closes once the app is open again.
3. Fresing > Show all of Blender > Edit > Preferences > System > Network: untick Allow Online Access; Back to the
   Fresing window.
4. Fresing > Settings… > Updates: "Online access is off" with the button Allow online access – click it: the line goes,
   the app checks for updates.
5. Close and start the app: online access is still on (Settings > Updates has no "off" line).

**Open points / follow-up tasks:**
- The window is not DPI-aware (Windows scales it: a little blurry at 125–150 %).
- Linux has no window (no tkinter in Blender's Python); the panel's bar and the message after the restart stay.
- Subagents: one independent reviewer (read-only), findings fixed by the worker.
