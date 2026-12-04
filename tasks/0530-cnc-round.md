# 0530 – CNC round: the program on the timeline, the file, travel limits, look at the tool, the lesson's numbers

**Who:** worker · **Status:** waits – after **0480a** has merged (`ops_gcode.py`, `ui_gcode.py`); after **0519** for the set-up window's travel fields (`ops_setup.py`) · **Branch:** `task/0530-cnc-round`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/gcode.py` + `core/gcode.py`, `blender/ops_gcode.py`, `blender/ui_gcode.py`, `blender/toolpath.py` / `ops_toolpath.py` (Show in folder / Save as…), `blender/ops_setup.py` (each axis's travel), the mill lesson (`blender/lessons/` – grep the mill), `props.py` additions; tests. **The Fresing 400 stays out: invented mills only.**
**Not:** the product video (0480a); the CNC set-up window's Done (0519).

## Owner's picks (4 Dec 2026 21:52)

C1 markers ★ · C2 both ★ · C3 warn ★ · C4 button ★ · C5 yes ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

No marks for tool changes; nothing says which program line is running (B5 P3). The made program is written next to the project (`<project> toolpath.ngc`) – nothing shows it (B5 P4). The mill's axes have Limits off; a program past them builds without a word (B5 P5). Black stock and the spindle head hide the tool – 15 shots to see one drill depth (B5 P6). The mill lesson shows no feed per tooth or depth per pass, and its numbers are not realistic (B6 P6 + row 7).

## Do

1. **Timeline** (C1): a marker at every M6 ("T2"); while playing the CNC step shows "line 29: T2 M6"; a "Next tool change" button; a G43 / M-code problem shown on its line.
2. **The file** (C2): "Show in folder" and "Save as…" beside Make toolpath.
3. **Travel** (C3): the set-up gives each axis its travel (from / to, mm); Build warns "X goes 40 mm past its travel at line 112" (first five, then "and 12 more").
4. **Look at the tool** (C4): a button in the CNC step – the view goes close to the tool at the playhead, the stock see-through (a view-only look), back with the same button.
5. **The lesson** (C5): feed per tooth and depth per pass shown; realistic numbers for the lesson's material and tools (cite the source in the report – a tool maker's public table or a handbook range).
6. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] on the lesson mill: M6 markers, the line shown, a travel warning, Look at the tool, Save as…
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
