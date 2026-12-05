# 0523 – Bring a model from another project, and copies land beside

**Who:** worker · **Status:** waits – after **0488a** has merged (`copy.py`, `place.py`) · **Branch:** `task/0523-add-model-from-project`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort High
**Area:** `blender/copy.py` (a shared core: bring a set of objects with its set-up from a project file), `blender/ops_copy.py`, a new `blender/ops_from_project.py` (the window), `blender/ops_import.py` / the 1 Import panel (one button "Add model from project…"), `blender/place.py` + `ops_place.py` ("Move by…"), `form_window.WINDOWS` (one entry, after 0480c if it is running); `props.py` additions; tests.
**Not:** Ctrl+C / Ctrl+V across projects (0524 – but build the core so it only needs a file path); the model update itself.

## Owner's picks (4 Dec 2026 21:52)

F2 add ★ (owner's note: also Ctrl+C / Ctrl+V across projects, same core, after the window → 0524) · F3 beside ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Copy / Paste (0293) works inside one project only: `ops_copy.clipboard()` keeps object names of the open scene, so another project finds nothing; Import again brings only the bare model – no joints, cables, drums or looks (B4 P6, B6 P3 (a): "pull my drum project into my vessel project"). A second import lands exactly on the first (B3 pick 1). **Why it matters:** a whole ship will be built from modules, one STEP per module, each with its own set-up (0465 point 7).

## Do

1. **The core** (`copy.py`): from a project `.blend` on disk, bring one model (or sub-assembly) with everything 0293's copy carries – joints (pose, limits, couplings inside), cylinders, mechanisms, way covers, hoses / drag chains, cables, drums / spools, labels, logos, groups, looks, paint schemes it uses – appended (not linked), names made unique (" (2)" as 0293), what reaches outside the model left out and said. Shapes shared where 0293 shares them. One undo step. Big models: only the brought objects are touched (owner's rule, 0468).
2. **The window** "Add model from project…" in 1 Import: pick a project file → its models listed with a small picture (the project's saved thumbnail) and part count → Add. Recent projects listed first.
3. **Where it lands** (decided by the lead with the owner's ship case): **at its own coordinates by default** – modules cut from one ship model share its origin and line up by themselves; a tick "Beside what is there" for the other case. Then Move / turn opens.
4. **Beside** (F3): a Copy / Paste and a second import of the same file land beside the first (clear of its bounding box, along X, 10 % gap); **"Move by…"** in Move / turn takes a distance + direction (X / Y / Z or a picked edge).
5. **The model update** of a brought model follows its own STEP (the source path comes along); say in the guide what happens when the other project changes later (nothing – it is a copy).
6. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] the drum project's drum + cable brought into the vessel project works (spool turns, cable pays out); two modules of 0465's ship generator brought from two projects line up at their own coordinates; a copy lands beside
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
