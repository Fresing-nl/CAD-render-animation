# 0526 – Sort parts keeps your own material

**Who:** worker · **Status:** done (0.2.390, 6 Dec) · **Branch:** `task/0526-sort-parts-keeps-own-material`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Sonnet · effort Medium
**Area:** `blender/logic.py` `apply_rules`, `blender/materials.py` `assign`, `blender/material_picker.py` `blender_materials`, the part box (grep where a part's material is shown), `tests/test_rules*.py`.
**Not:** the pack's looks (0360).

## Owner's picks (4 Dec 2026 21:52)

F7 keep ★ (= 0485 B9 F1). The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Sort parts replaces a material the user made himself in Blender – lost work – and nothing shows which parts have one (B9 P7, rows 1, 14, 24).

## Do

1. A part whose material is the user's own (not a Fresing / pack / picker material – define it in one function with tests) is left alone by Sort parts and by "Use the new Fresing looks"; the result line says "3 parts kept their own material".
2. The part box marks it: "Own material: Red_cast (made in Blender)" with a "Let Sort parts set it" button.
3. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] an own material survives Sort parts and the new looks; the part box shows it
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

**Chat / date:** Claude Code on the web (Sonnet), 5–7 Dec 2026, branch `claude/vigilant-cray-x9f7wc`. Released as 0.2.390.

**What changed:** A material the user made himself in Blender stays on its part. One definition: `materials.is_own_material` (no `fr_material`, no `fr_own_key`, name not "FR …"); `own_material_of(ob)` reads the part's first slot; `materials.assign(…, force=False)` leaves such a part alone, so Sort parts (`logic.apply_rules`, which counts `kept_own`), `refresh_group_materials`, a group's new look (`props._looks_to_parts`) and "Use the new Fresing looks" (works on the group materials only) never touch it. No new stored field: the material itself marks the part. Sort parts' line adds ", 3 parts kept their own material". The part box (`ui.py`) shows "Own material: <name> (made in Blender)" and the button **Let Sort parts set it** (`fresing.let_group_set`, `ops_main.py`). `material_picker.blender_materials` now uses the same definition. Function entry `looks.own_material` (guide anchor `own-material`), guide text, PC-check line `looks.own_material`, tour stop `own_material` (reads only; set `crane` changed 0.2.390), `tests/test_own_material.py` (4 tests).

**Tested and measured** (4-core web machine, bpy module, test machine STEP): new tests, test_rule_sets, test_blender, test_pccheck, test_panels, test_functions, test_tour (stop), tooltip check, precheck – green. GitHub full run 47712318903 (the merged commit, 0.2.390) green, 30 jobs, 38 min. Not tested: GPU, the click on the button in the real app on Windows (the PC-check line and tour stop call the operator).
Runs: 4 full runs – the first red (tour record for the changed set), the second red (a PC-check `since` newer than the app: stamps stay at the current version until the claim), the third green (`a6c8ed8`), then the merge + version push (full, because `tour.py` conflicted) green. The claim took ~4 h of waiting: every claim that expired was taken by another task first.

**Open points / follow-up tasks:** Own-material parts with painted faces (`faces.assign`) are also skipped. "Put selected in" keeps an own material too (use the button first). Tooltip check reports nothing for the new button.

**Owner's check:** 1) In Blender give one part a material you make yourself (Material tab > New, name it e.g. "Red_cast"). 2) Click **Sort parts into groups** in 3 Looks: the line under it says "…, 1 part kept their own material" and the part keeps its red. 3) Click that part: its box shows "Own material: Red_cast (made in Blender)". 4) Click **Let Sort parts set it**: the part takes its group's look.
