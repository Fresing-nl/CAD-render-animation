# 0530 – CNC round: the program on the timeline, the file, travel limits, look at the tool, the lesson's numbers

**Who:** worker · **Status:** done (0.2.376, 5 Dec) · **Branch:** `claude/gracious-thompson-0zls9k`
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

- [x] on the lesson mill: M6 markers, the line shown, a travel warning, Look at the tool, Save as…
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

**Chat / date:** Claude Code on the web (worker), 5 Dec 2026. Released as 0.2.376 (https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.376).

**What changed:**
- **C1 – the program on the time line** (`core/cnc_run.py` new, `blender/gcode.py`): Build puts a mark "T2 (M6)" on the
  time line at every tool change (the app's own marks only; the user's marks are left alone, Clear takes the app's
  away). The Run G-code step (6 Animation) shows the line that runs at the playhead ("line 29: T2 M6"), updated while
  playing (a frame handler that only redraws when the line changes); a problem of that line (G43 length, an M-code the
  app does not do, G41 …) shows on the row under it – a problem on a line without a move goes to the next moving line.
  **Next tool change (n)** jumps to the next mark (round to the first after the last).
- **C2 – the file:** **Show in folder** and **Save as…** right under Make toolpath (4 Motion > Milling > Make a toolpath);
  Save as writes a copy (.ngc added when no ending is given).
- **C3 – travel:** each axis X / Y / Z gets a tick + From / To (mm, machine coordinates) – in the Set-up window's axes
  step and in 4 Motion > CNC machine > Machine; Read from LinuxCNC INI fills them from MIN_LIMIT / MAX_LIMIT. Build warns
  "X goes 40 mm past its travel at line 112", the first five, then "and 12 more" (end points and arcs, one row per axis
  and line, the furthest point). Nine new saved choices (compat fields marked choice), three derived build keys.
- **C4 – Look at the tool:** a button in the Run G-code step: the view goes close to the tool at the playhead (from
  above at 72°, 8 × the tool's diameter, 5–60 cm), X-ray on at 0.3 – the view only, nothing in the project changes;
  pressed again (Back from the tool) the view, shading and X-ray are exactly as before.
- **C5 – the lesson:** the mill lesson's slot now says "0.05 mm per tooth, 5 mm depth per pass", and its More text
  gives Ø10 4-flute end mill in steel, 120 m/min → 3,820 rpm, 760 mm/min, 5 passes of 5 mm, about 37 s (worked out by
  `cnc_run.lesson_cut`, the animation still plays 15 × faster and says so). Sources: cutting speed 120 m/min for steel
  = the app's own `core/toolpath.MATERIALS` and below Tungaloy's 150–220 m/min for carbide in steel (tungaloy.com
  cutting conditions); 0.05 mm per tooth = GARANT / Hoffmann Group's table for a Ø10 end mill in slot milling of steel
  under 900 N/mm² (0.05–0.065 mm, hoffmann-group.com 205548-10); 5 mm per pass = 0.5 × D, the usual full-slot depth.
- Guide: anchors cnc-travel, toolpath-file, program-on-timeline, look-at-the-tool; lesson paragraph with the numbers.
  Function entries cnc.program_timeline, cnc.look_tool, cnc.travel, milling.toolpath_file; PC-check line `gcode.round`
  (Full, test mill); tour stop `cnc_round` in set "tools"; real-app steps in `ui_test_gcode.py` (+3 checks).
- The brief named "the travel fields in ops_setup.py": there were none on main – the Set-up window's CNC axes step is
  drawn by `ui_setup._cnc_axes`, so the travel rows went there (through `ui_gcode.draw_travel_fields`, shared with the
  side panel). Nothing in `lessons/crane.py`; invented mills only (test_mill.step).

**Tested and measured** (4-core web machine, test mill / the lesson's set):
- New: `tests/test_cnc_run.py` (8, pure Python), `tests/test_cnc_round.py` (5, bpy) – marks, running line, problem rows,
  Next tool change, travel warnings and their count, Look at the tool and back, Save as.
- Local: test_gcode + test_toolpath + test_setup_window 55 passed; test_functions, test_compat_fields, test_places,
  test_lessons, test_lessons_check, test_tour_versions passed; tour stop's Go + check passed; PC check line
  `gcode.round` OK; real app `--only gcode` 36/36 in 0.7 min (the mark on the time line, Next tool change shows
  "T2 M6", Look at the tool and back in the real window).
- GitHub: 3 full runs. 1st (47544234536) red on two of my faults only: the new stamps said 0.2.375 while the branch was
  still 0.2.374 (`test_pccheck` "since a later version"), and the new function titles were too long for a favourite
  button (`test_usage_blender`, ≤ 18 characters – they got `short=` names). 2nd `[full run]` (47555248530) green. After
  the claim and the merge of main the catch-up ran full (main brought 0480b's `animation.py` / `props.py`), green
  (47563759650); main's reuse run 47567408852 published 0.2.376 and the Windows update check passed. Merging second
  after 0480b: `MIN_LINES_FULL` 204, `MIN_LINES_TOUR` / `MIN_CHECKS["tour"]` 147.
- No subagents; no independent review (no Windows code, no shared core file edited – props.py only added to).

**Owner's check** (on your PC, after Update now):
1. Help > Make test tour project…, open the set "Three tools and the hand", go to stop "Program on the time line".
2. Look at the time line: marks T1 (M6), T2 (M6), T3 (M6). Press **Next tool change** in 6 Animation > Run G-code
   program: the playhead jumps to the next mark and the row says "line …: T2 M6".
3. Press play: the "line …" row changes while it plays. Press **Look at the tool**: the view goes close to the end mill,
   everything see-through; press again: the view is back where it was.
4. In 4 Motion > CNC machine > Machine tick **Z** travel, set From and To both to 0 mm, then Build: five lines
   "Z goes … mm past its travel at line …", then "and … more". Untick Z again.
5. 4 Motion > Milling > Make a toolpath > Make, then **Save as…**: a copy of the program where you saved it.

**Open points / follow-up tasks:**
- Look at the tool looks from above-front at a fixed 72°; a part between the eye and the tool is see-through but still
  drawn. A per-machine angle could come later if the owner asks.
- Travel is checked on X / Y / Z only (rotary axes A/B/C not).
