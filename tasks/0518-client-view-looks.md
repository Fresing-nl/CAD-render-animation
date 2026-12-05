# 0518 – Client view: light looks change only the view

**Who:** worker · **Status:** open – can start (`lock.py` free; 0508 may add to `lock.ALLOWED` later – leave the list's shape as it is) · **Branch:** `task/0518-client-view-looks`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Sonnet · effort Medium
**Area:** `blender/lock.py` (`ALLOWED`), the light-look operator(s) (`fresing.light_look` – grep), `blender/handlers.py` only after **0488a** has merged if a save hook is needed (prefer a check inside the operator); tests.
**Not:** an unlock code (later – owner); the Client view's other rules (0497 merged).

## Owner's picks (4 Dec 2026 21:52)

S6 view-only ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Fresing > Unlock… is one click with a question, no code (owner's 0449 pick). Light looks are allowed in the Client view, and a customer changed the light, background and camera of a colleague's locked project – the saved project changed (B9 P1; `lock.ALLOWED` holds `fresing.light_look`).

## Do

1. In the Client view a light look (and background, camera turn) changes only what is shown: the project file is never written with it – a save in the Client view saves nothing of it, and closing says nothing about unsaved changes for looks alone. One line in the panel: "Looks you try here are not saved".
2. Leaving the Client view (Unlock…) restores the project's own look.
3. Tests: lock → light look → save → reopen → the look is the project's; unlock → the look is the project's.
4. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] a light look in the Client view never reaches the saved project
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

**Chat / date:** Claude Code on the web, Sonnet, 5 Dec 2026. Released as 0.2.372.

**What changed:** `blender/lock.py` remembers the project's own light look, background, floor and camera when the Client view goes on. At every save the own look is put in place and the look on screen is put back afterwards, so a look tried in the Client view never reaches the file. Unlock puts the own look back. The Light look section shows one grey line while locked: "Looks you try here are not saved". `lock.ALLOWED` is untouched and there is no unlock code. User guide bullet, function-list stamp (`looks.light_look` changed 0.2.372), a check inside the PC check's workspaces line (no new line), CHANGELOG.

**Tested and measured:** `tests/test_client_view_looks_0518.py` (2 tests, 35 s on the 4-core web machine): lock, pick another look, save, reopen gives the project's look; the view still shows the tried look after the save; unlock gives the own look. The related Client-view tests and `test_functions.py` pass (56). Runs: 1 full run + 1 catch-up. The full run needed 2 attempts of one job (a timing flake in test suite 8, unrelated). Tour stop: none added (the existing "looks" stop is unchanged).

**Open points / follow-up tasks:** Blender's "unsaved changes" mark cannot be cleared from Python, so closing after look-only changes still asks "Save changes?". Waiting for the claim took several hours (6 other merges ahead).

**Owner's check:** 1. Open a project, switch to the Client view. 2. In the Light look section click another look (the line "Looks you try here are not saved" is shown). 3. Press Ctrl+S, close and reopen the project. 4. Check that the look is the one the project had before. 5. In the Client view use Fresing > Unlock… and check the project's own look is back.
