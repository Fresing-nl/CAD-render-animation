# 0521 – Learning hub: one name, the tester's way in, stops that show what they say

**Who:** worker · **Status:** open – can start (0499 merged .361) · **Branch:** `task/0521-learning-hub-names-and-stops`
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

- [ ] a tour pass of the ~20 look stops on the web machine with Live preview by Go (pictures in the report); 114–116 make their files; find-by-number; one name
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
