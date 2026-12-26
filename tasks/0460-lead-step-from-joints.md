# 0460 – A lead-motion step starts where the joints are

**Who:** worker · **Status:** done (0.2.328, 2 Dec) · **Branch:** `claude/busy-turing-ie4ora` (the web session's branch)
**Started by:** lead, 30 Nov 2026 (AI user tests wave 2: B4 rows 3, 24) · **Model:** Opus · effort Medium
**Area:** `blender/lead_motions.py` (~505–535, `took_off`), `blender/ui_motion.py` (the step row of a lead-motion step, the editor's Test line), their tests.
**Not:** `props.py` beyond one additive field; `animation.py` / `ops_motion.py` (0422 – the build's message there is 0422's point 6).

## Why

A lead-motion step "Boom up and out" with **From where it is** snapped the boom from 38° to 0 in one frame and
wiped the Trolley step before it; the warning only flashed in the status bar during a later time test (`tasks/0455-ai-user-tests-b4.md` row 3).
`lead_use_from` takes the **slider's** place, not the joints' places at the step's start.

## Do

Rows: `tasks/0455-ai-user-tests-b4.md` rows 3 and 24.

1. **Row 3:** "From where it is" = from the joints' places at the step's start (work the slider % out from them); when
   that is not possible, a warning **on the step's own row** (a row that is always there) before Build, naming the
   earlier step it overrides. An earlier step is never wiped silently.
2. **Row 24:** the lead-motions editor's Test says first that it takes the built animation off (a line before Test, or
   it puts it back after); a step's To beyond the joint's limits is noted on the step row (or clamped, with the note).
3. Test: the row's crane case (Boom 0–3 s, Trolley 2–4 s, lead step 4–8 s From where it is) – no jump at 4 s, the
   Trolley keys stay.

## Done when

- [ ] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)

**Running beside it (30 Nov 13:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has
merged frees its files):** **0419** holds the claim for 0.2.299 (`project_name.py`, `project_lock.py`) · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting*.py`,
`welds.py`, `weld_cad.py`, `decals.py`, `pccheck/stress.py`) · **0350a** old-project cleanup (`gcode.py`,
`toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`, `props.py`) ·
**0358** assets P4 (`core/locations.py`, `about.py`, `assets_install.py`, `ui_assets.py`, `ui_settings.py`, installer,
`tools/ci_*.py`, `tools/build_release.py`) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0399** (`ops_motion.py`, `setup_crane.py`, test-mill
STEPs) · **0408** (`paths_sea.py`, `core/catenary.py`, `core/paths.py`) · **0410** (`ui_material_picker.py`,
`core/material_labels.py`) · **0412** (`lifting_plan.py`, `ops_lifting*.py`, `ui_lifting.py`, `core/places.py`,
`core/dxf.py`, `core/pdf.py`, `core/lifting_*.py`) · **0413** (`core/house_*.py`, the example house) · **0420** (`learning.py`, `ops_learning.py`, `core/assets_small.py`) · **0421**
(`lock.py`, `context_menu.py`, `keys.py`, `measure.py`, `ops_measure.py`) · **0423** (`ui_left.py`, `ui_top.py`,
`lead_motions.py`, `house_import.py`, `lock.py`) · **0425** (`clash.py`, `ui_clash.py`, `core/clash.py`, `data/lifting/`)
· **0426** (`ops_demo.py`, `ops_export_mesh.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`, `welcome.py`) · **0427**
(`liquid.py`, `ops_liquid.py`, `longjob.py`) · **0429** (`quiet.py`, `ops_workspace.py`) · **0430** (`web3d.py`,
`lightbake.py`, `ui_locations.py`, `web/fr_page.js`) · **0431** (`animation.py`, `coolant.py`, `doublearm.py`,
`fade.py`, `house_bake.py`, `joint_show.py`, `linkages.py`, `remove.py`, `section.py`, `sequence.py`, `tree_maps.py`) ·
**0432** (`finishes.py`, `core/finishes.py`) · **0433** (`gcode.py`, `ui_gcode.py`, `core/gcode.py`, `liquid.py`) ·
**0437** (`toolbox_inbox.py`, `ui_house.py`, `core/tbf/`, `core/toolbox.py`, installer) · **0438** (`tools/ci_status.py`)
· **0442** (`materials.py`, `marine_looks.py`, `toolmarks.py`, `weather_look.py`) · **0340** from today (`importer/`,
`build.py`, `core/part_types.py`, `core/cad_materials.py`, `ops_import.py`, `reimport.py`, new import-settings files).
Waiting, briefed: 0422 (`animation.py`, `ui_motion.py`, `ops_motion.py`), 0424, 0434 (`tour.py` sets), 0435.
**This wave (0444–0454) – one owner per file:** 0444 render (`ops_main.py`, `ops_render_view.py`, `render.py`,
`files.py`, `ops_make.py`, `ops_decals.py`) · 0445 queue (`queue.py`, `ops_queue_schemes.py`; the queue rows of `ui.py`
after 0359) · 0446 lessons (`lesson.py`, `highlight.py`, `lessons/`) · 0447 Learning hub (`learning.py`,
`ops_learning.py`, `ui_tour.py`, `ops_tour.py`) · 0448 start and set-up (`first_setup.py`, `locations.py`,
`core/locations.py` after 0358, `ui_setup.py`, `ops_setup.py`, `panels.py`, `backups.py`) · 0449 Client view 4
(`lock.py`, `ui_left.py`, `quiet.py`, `ops_workspace.py`) · 0450 crane learning set (`tour.py` crane set) · 0451 product
video (`product_video.py`, `ops_product_video.py`, `props.py` index names) · 0452 Scene & Render (`cameras.py`,
`states.py`, `weather.py`) · 0453 engineer small points (`ops_tracks.py`, `tracks.py`, `weld_symbols.py`,
`core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py` after 0350a) · 0454 sales small points (`ui_web3d.py`,
`web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`)
**Wave 2 fix tasks (0459–0463, from B4–B6):** 0459 house looks (`logic.py` after 0381a, `ui_top.py` after 0423) · 0460 lead-motion step (`lead_motions.py` after 0423, `ui_motion.py` after 0422) · 0461 G43 (`gcode.py`, `core/gcode.py`, `core/toolchange.py` after 0433 + 0350a) · 0462 CNC Check + words (`ops_doublearm.py`, `rotary.py`, `ui_gcode.py` after 0433, `ui_machining.py`, `ops_toolpath.py`) · 0463 Save as (`project_name.py` after 0419). The wave-2 rows of 0422, 0445–0448, 0450, 0452–0454 stay in those tasks' files.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **0416a has merged:** a new saved field needs its line in `tests/data/compat/fields.json`
(`python3 tools/compat_fields.py --record`, then mark it) – before your claim.
**When 0438 has merged:** a claim with no push for 45 min and no run going is taken over by the next `--claim` – keep
pushing while you hold it.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 2 Dec 2026 (branch `claude/busy-turing-ie4ora`).

**What changed:**
- **Row 3: fixed.** A Lead motion step **From where it is** now starts from the joints' places, not from the slider:
  `core/lead_motions.start_from` finds the slider % those places fit best (distance counted in each joint's own travel,
  of equal fits the one nearest where the slider was); a joint still off the lead motion there gets an offset that
  eases away over the step (`step_values_from`) – no frame jumps, and the step's first key equals the earlier step's
  last key, so the Trolley step is no longer wiped (the cause: the lead step's first key replaced the Trolley's last
  key on the same frame with the slider's 0). The step's box has a line that is always there and works before Build
  (`lead_motions.start_note` / `places_before`, from the Move joint / Run motor / Pose / Lead motion steps before it):
  "Starts at 50 % – where the joints are", or in red "'Boom' stands at 37° after 'Boom → 37°', off 'Boom up and out':
  the step starts near 60 % and eases it on". With **From** typed in, a joint still jumps (asked for), and the line
  and Build's warning name the earlier step.
- **Row 24: fixed.** The editor's Test reads **Test (takes the Build off)** while a Build stands (its own row, tooltip
  too). A Move joint step's **Limits** line (always there) says in red "To 400° is beyond them: it stops at 38°" (also
  From, when typed). Build already clamps.
- Tooltip of From where it is, guide (Lead motion step, Test, Move joint), PC-check line `motion.lead_motion` checks the
  crane case (no jump, the line names the earlier step). No tour stop: the tour's lead step starts from 0 % with the
  joints there (no change to show).

**Tested and measured** (4-core web machine, test crane): new tests in `tests/test_lead_motions.py`:
`test_a_lead_step_from_where_it_is_starts_where_the_joints_are` (row 3; on `main` the boom reads 0 at 4 s instead of
37°), `test_a_lead_step_note_when_the_joints_fit_and_when_from_jumps`, `test_the_core_start_fit`,
`test_a_joint_step_beyond_the_limits_is_said_and_test_says_it_takes_the_build_off` (row 24; the functions are new on
`main`). `test_lead_motions.py` + `_core.py` 44 passed; PC check `motion.lead_motion` OK (2.2 s). The step line costs
~3.5 ms per redraw (the fit, 3 rows, measured in plain Python).

**Runs:** 4 lane runs while building; ONE `[full run]` (46904958766): suite 2 hit the 40-min job limit with every test passed (slow runner) and suite 4 failed once on `test_lifting_drawing_independent` (zlib error, passes locally, unrelated) – both re-run, green. Claim 0.2.328 taken over after ~4 h of other tasks' claims; the merge of `main` ran full (main brought shared core files), green (46981517654); fast-forwarded to `main`.

**Owner's check:** Crane: steps Boom 0–3 s to 37°, Trolley 2–4 s to 500 mm, Lead motion "Boom up and out" 4–8 s From
where it is → the step's box shows a red line naming 'Boom'; Build & play, scrub over 4 s: the boom does not snap to 0
and the trolley runs out 2–4 s. Edit lead motions… after a Build: the button reads "Test (takes the Build off)". A Move
joint step To 400° on a joint with limits: the Limits line turns red.

**Open points:** the line before Build does not follow CAD / Assembly sequence / G-code steps (it treats them as not
moving the joints; Build itself uses the real places). A lead step that overlaps an earlier step still takes over from
the earlier step's end value (the box already says so in red: "moves the same joints at the same time").
