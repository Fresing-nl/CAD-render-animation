# 0480a – Small fixes: a 20 s product video, and the G-code step asks for a missing tool's part itself

**Who:** worker · **Status:** done 4 Dec (0.2.363) · **Branch:** `task/0480a-small-fixes-video-gcode`
**Started by:** lead, 4 Dec 2026 (study 0480 picked by the owner 20:35, pick H) · **Model:** Sonnet · effort Medium
**Area:** `blender/product_video.py` (`LENGTHS`), `blender/ops_product_video.py`, `blender/props.py` (`pv_seconds`:
one enum item **appended at the end**), `blender/ui_gcode.py` (`draw_step` ~674–712), `blender/ops_gcode.py` (a missing
tool's part); PC-check line, tour stop, guide, tooltips, function entries.
**Not:** `blender/ui_motion.py` and `blender/animation.py` (0480b – the "Start scene" label of 0480's pick H is
**0480b's**, it sits in `ui_motion.py`); `blender/lessons/` (0480b); `tour.py` until **0499** has merged.

## Owner's pick (4 Dec 2026 20:35 – study 0480's page, all ★)

`0480 pick: A H D B C+ X1 W1 K1 E1 R1 M1 O1 P1 P2 P3 S1 G I J` – this task is **H** (without the label, see Area).

## Why

Study 0480 re-ran 0305's three walks on today's app (`tasks/0480-study-exploded-views-window.md`, section 1).
- The product video has only 30 / 60 / 90 s (`product_video.LENGTHS`). Short social-media clips need **about 20 s**.
- The mill walk needs a trip to 4 Motion to say which part is T1. Since then the G-code step offers "Add Tn as…" for a
  tool the list lacks (`ui_gcode.py` ~698–705), but a tool **in the list without its part** still sends the user to 4
  Motion. With this task the mill walk goes from 3 section changes to 1.

## Read first

`tasks/0480-study-exploded-views-window.md` – "In short", section 1 (the tables) and section 4 row 2.
`tasks/0305-…` only if you need the old walk.

## Do

1. **20 s product video.** `LENGTHS` gets 20 (shown first: "About 20 s", then 30 / 60 / 90). The stored enum
   `pv_seconds` (`props.py` ~5260) has items without numbers today, so a saved project holds their **positions**: give
   every item an explicit number that keeps 30 = 0, 60 = 1, 90 = 2 and the new 20 = 3 – then 20 may be listed first
   (compat: `tests/data/compat/fields.json` – record with `tools/compat_fields.py --record`; a test opens a project
   saved with 90 and still reads 90). `plan()` must still fit the cards: check what it leaves out at 20 s on the
   test models (product set, crane, spindle). Its "left out" list should say why in plain words. Tooltip.
2. **The G-code step asks for a tool's part.** In `draw_step`, for every tool the program uses (`info["tools"]`) that
   **is in the list but has no part**, one line "T3 has no part in the model" + a button **"Which part is T3? Click
   it"**, using the same click-in-the-view pick that 4 Motion's tool row uses (`fresing.cnc_tool_part`,
   `ops_gcode.py` ~386, "Use as this tool"). Read how that operator finds the part (selection or a click) before you
   write anything new: reuse it, at most add a `number` argument; if it only takes the selected part, the step's button
   starts a click pick in the view (the same kind as `fresing.cnc_zero_click`, ~95) and then calls it. The missing-tool row ("Add Tn as…") stays. At most 3 lines, like the missing tools.
3. Tests: pure Python where possible (lengths, the plan at 20 s); a real-app test – the mill test model with a tool
   whose part is cleared, the step shows the line, the operator with a picked part sets it, the line goes. Write it
   so it fails on today's `main`.
4. PC-check: the product video line also makes a 20 s plan (no render); tour stop in the mill set "the step asks for
   the tool's part" – **after 0499 has merged** (it holds `tour.py`; build it last); guide: 6 Animation > Product
   video (20 s) and the G-code step; function entries `since=`.

## Done when

- [ ] Product video offers About 20 s; the plan at 20 s on the product set shown in the report (steps, what was left out)
- [ ] The G-code step asks for a missing part and sets it by a click; the mill walk counted again: section changes 3 → 1
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line (Make > Product video: About 20 s; the
      test mill's G-code step with a tool without a part: click "Which part is T…", click the spindle's tool)
- [ ] TASKS.md: this row done

**Running beside it now (lead 4 Dec 20:4x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.359): **0487** `__init__.py`, `blender/decals.py`, `tools/ci_times.json`,
  `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py`
- running: **0360** `blender/assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py`, `core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `tools/look_costs.py`
  · **0402** `blender/form_window.py`, `locations.py`, `ops_sea.py`, `props.py`, `sea_settings.py`, `surroundings.py`,
  `ui.py`, `ui_sea.py`, `ui_vessel_motion.py`, `core/functions.py`, `locations.py`, `sea.py`, `sea_types.py`,
  `pccheck/checks.py`, `tools/ci_check_pccheck.py`, `tools/ci_real_app.py` · **0501** `blender/props.py`, `spool.py`,
  `ui_spool.py`, `core/spool.py`
- green, claim queue: **0499** `blender/hub_progress.py`, `ops_toolbox.py`, `ops_tour.py`, `project_name.py`, `tour.py`
  · **0498** `blender/animation.py`, `fade.py`, `props.py`, `tree.py`, `pccheck/stress.py` · **0488a** `blender/copy.py`,
  `cylinders.py`, `handlers.py`, `joints.py`, `lifting_rig_out.py`, `linkages.py`, `logic.py`, `ops_cylinders.py`,
  `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py` · **0385**
  `.github/workflows/assets-release.yml`
- briefed, not started: **0477a** (colours; `prefs.py`, `ui_settings.py`, `joint_show.py`, new `tint_draw.py` …),
  **0480b** (`animation.py`, `ui_motion.py`, `lessons/crane.py`), **0480c** (new `xviews` files …)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `props.py` additions): add only; whoever merges second adds one more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, Sonnet · Medium, 4 Dec 2026.

**What changed:**
- **Product video: About 20 s** (listed first, then 30 / 60 / 90). `pv_seconds` items now carry explicit numbers: 30 = 0,
  60 = 1, 90 = 2 (unchanged, so saved projects read the same) and 20 = 3; `fields.json` re-recorded.
  The plan at 20 s on the sequence test model with one joint: 8 steps (orbit 3.1 s, joint 2.5 s, close-up camera 5.0 s,
  joint back 2.5 s, camera 0.9 s, take-apart 1.9 s + put-together 1.9 s, camera 1.4 s) = 14 s + 2 cards of 3 s; nothing
  left out. At 20 s the body is 14 s (the cards take 6 s); with the cards off it gets more.
- **G-code step asks for a tool's part**: for each program tool that is in the list but has no part and no STEP model,
  a line "T3 has no part in the model" and a button "Which part is T3? Click it" (up to 3). New operator
  `fresing.cnc_tool_part_click` (`number=`): a click pick in the view (as `cnc_zero_click`), then `tools.use_part` on
  that tool's row – `cnc_tool_part` took only the selected part, so a new operator was needed; "Add Tn as" stays.
  `ui_gcode.tools_without_part` is the check. The mill walk: 3 section changes → 1.
- Tests/docs: `tests/test_product_video.py` (numbers, 20 s plan), `tools/ui_test_gcode.py` +4 checks (MIN 29 → 33): the
  step lists T2, the click starts, the clicked carousel part becomes T2, the line goes; PC-check line product video
  also checks the 20 s plan; guide (Length, the G-code step).

**Tested and measured** (4-core web machine): `test_product_video.py`, `test_compat_fields.py`, `test_functions.py`,
`test_gcode.py` pass; real-app `gcode` 33/33; PC-check line `animation.product_video` OK. One `[full run]` (run
47412829315) green, 35.0 min; after the merge of `main` the precheck ran full again (run 47436757836, green, 35.0 min). Runs: 2 full, no real failure; 2 hours waiting for the version claim.

**Open points / follow-up tasks:** **tour stop** "the step asks for the tool's part" not done – 0499 had not merged and
holds `tour.py` (lead: one small follow-up, mill set). Function-list `changed=` stamps for `animation.product_video` /
`cnc.gcode` set at the claim.

**Owner's check:** Make > Product video: Length "About 20 s". The test mill's G-code step with a tool without a part:
click "Which part is T…? Click it", then click the spindle's tool (or the tool in the carousel).
