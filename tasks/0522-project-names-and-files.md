# 0522 – Projects: names from the file, open read-only, newer projects, CSV for a Dutch Excel

**Who:** worker · **Status:** open – can start; the Structure tree's root name (`tree.py`) only after **0498** has merged · **Branch:** `task/0522-project-names-and-files`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** the import naming (`blender/ops_import.py`, `importer/` only where the root name is set, `blender/reimport.py` for the "updated" date), `blender/project_name.py` + `core/project_name.py`, the Imported models list (grep), `blender/project_lock.py` (Open read-only), `blender/compat.py` (newer project = B9 F3), every CSV writer (`blender/ops_welds.py`, `blender/weld_symbols.py`, `core/weld_symbols.py`, the lifting chart CSV only after **0533** – or leave it to 0533 with the helper), a new `core/csv_out.py` (Windows' list separator); tests.
**Not:** Copy / Paste and placing (0523); backups (0525).

## Owner's picks (4 Dec 2026 21:52)

F1 file ★ · F4 readonly ★ · F5 refuse ★ (= B9 F3) · F8 windows ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

The model and the project are named after the STEP's root, not the file ("TEST.CRANE" twice in the tree, TEST.CRANE.001 in Import); after an update nothing says "rev B" (B3 pick 4 + row 11). A project someone has open: the message says who and where; you can only cancel (B9 P4). A newer version's project opens look-only, but Save As makes a copy still marked newer that can be saved over (B9 P5). The weld list's CSV writes commas; a Dutch Excel expects semicolons (B3 pick 7).

## Do

1. **Names from the file** (F1): a new import's model and (new) project are named after the file stem (`crane_revB`), the STEP root stays in the part tree below; Imported models shows "from crane_revB.step · updated 4 Dec" (date of the last model update); a Rename… beside it. Old projects keep their names.
2. **Open read-only** (F4): a button in the "someone has it open" message; the project opens look-only (as a newer project does), the title says "read-only – open by Jan on PC-7".
3. **Newer project** (F5): Save As is refused too, with "Made by version 0.2.4xx – Update now" (the update button); the read-only state survives any copy.
4. **CSV** (F8): one helper that reads Windows' list separator (`GetLocaleInfoEx` LOCALE_SLIST; Linux ","), used by every CSV the app writes; decimal sign to match ("," with ";").
5. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] a new import named after the file with its revision line; read-only open of a locked project; Save As of a newer project refused; a weld CSV with ";" on a Dutch Windows (mocked locale test + the Windows CI job)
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
