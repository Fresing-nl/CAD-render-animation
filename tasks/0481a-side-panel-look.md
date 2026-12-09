# 0481a – The side-panel look, both panels: step bars, function rows, the green line, one function open at a time

**Who:** worker · **Status:** waits – after **0476a** has merged (the Colours chain 0477a → 0502 → 0476a: all change
`prefs.py` and `ui_settings.py`; 0477a makes `core/colours.py` and `blender/app_colour.py`, which this task needs), and
after **0499** (`tour.py`) and **0402** (`ui.py`, `core/functions.py`) – both should have merged long before; then can
start · **Branch:** `task/0481a-side-panel-look`
**Started by:** lead, 4 Dec 2026 19:2x (study 0481; the owner's picks 19:12 in the lead chat – all ★) · **Model:** Opus ·
effort High
**Area:** new `blender/side_look.py`, new `core/side_look.py` (no Blender), new `tests/test_side_look.py`, new
`tools/ui_test_side_look.py`; `blender/panels.py` (`draw_title`, `_make_draw`'s frame, `set_open`), `blender/ui.py`
(`fold` only), `blender/ui_left.py`, `blender/ui_top.py` (the own arrows of Make, Workspace, What's next),
`blender/highlight.py` (`_draw_side` shares its read; section look "4" moved), `blender/app_colour.py` (fill its
`EXTRA_FIELDS`), `blender/prefs.py` (additive), `blender/ui_settings.py` (`draw_side_panel` only),
`tests/test_highlight.py` (the fold test's two lines); the 18 real-app tests below (their click spots only); appends to
`pccheck/checks.py`, `blender/tour.py`, `core/functions.py`, `tools/ci_real_app.py`, `tools/ci_check_pccheck.py`,
`docs/USER-GUIDE.md` (words – the pictures are **0481b**), CLAUDE.md section 8 (two lines).
**Not:** the 91 guide pictures (0481b), the side windows (Set-up, output windows, Settings – `panels.side_window`: no
overlay there), the top of the side panel (Make row, section tabs: buttons, not rows – only Make's arrow turns green),
the app colour itself and its presets (0477a's), `part_show` (0476a's), the lists' zoom icon (0476c – it waits for this
task because both change `ui.py`), the Fresing 400 or a model of its size class, the owner's own files.

## Owner's picks (4 Dec 2026 19:12 – study 0481's page, all ★)

`0481 pick: one open at a time on+pref · green line with · left panel quiet · titles left · own arrows green`

1. **One function open at a time – on, with a setting to turn it off.** Opening a function folds the other functions
   of its step; Ctrl+click opens several as today. Settings > Side panel: **"One function open at a time"** (ticked).
2. **With the green line and the lighter / darker rows** (the overlay): step bars a little lighter with a green edge,
   closed function rows a little darker and indented ~10 px with a green ›, an open function in a grey frame with the
   green line down its left and a green ⌄, folds inside it with a green arrow and a dashed line.
3. **Left panel: A · quiet** – green arrows only, no bars, no boxes, **no overlay on the left panel at all**.
4. **Titles at the left**, after the arrow and the number (today they are centred, 0335) – **the whole row stays one
   button** (a filler after the title).
5. **Green arrows also on the panels that draw their own** (Make at the top, Workspace and What's next on the left).

Not picked here: the arrow / line colour – it is the app colour's `line` shade from 0477a (Fresing Green unless the user
picks another), so it follows the user's colour.

## Why

The owner (20 Nov): steps and functions look alike in the side panel – you cannot see where a step or a function starts
and ends. 0244's prototype answered it; 0481 ported it onto today's app (two panels, Make row, section tabs, lessons,
0477's colours) and measured it: 1.5–3 ms a redraw on a slow software-drawn machine, the same on the crane, Heavy and
Stress. This task builds it.

## Read first

`tasks/0481-study-side-panel-look-today.md` (report: "In short", "0244's answers", "0244's plan – row by row", "Right
panel", "Left panel", "Open points", "Build tasks"), the page `tasks/0481_page/index.html` (look at the ★ pictures: that
is the target), the prototype on branch **`claude/modest-babbage-hxncst`** `tasks/0481/look481.py` (marks ~50–59,
`arrow_icon` ~155, `EXTRA_FIELDS` ~188, `draw_title` ~236, `_function_draw` ~307, `_own_arrows_draw` ~351, `fold` ~368,
`set_open` ~426, `find_all` ~440, `_look` ~509, `_lesson` ~576, `_read` ~610, `_draw_region` ~630, `install` ~715 – ideas
and numbers, not code to copy as is; it patches at run time, the build changes the modules) and its tests
`tasks/0481/test_highlight_0481.py`, `marker_check.py`; `blender/panels.py` (whole: `OPEN`, `PARENT`, `side_window`,
`set_open`, `_Stand`, `_Toggling`, `draw_title`, `_make_draw`, `HOOKS`), `blender/ui.py` `fold` (54 calls in 18 files keep
their arguments), `blender/highlight.py` (`LOOKS`, `MARKS`, `fold_open`, `_draw_side`), `blender/app_colour.py` +
`core/colours.py` (0477a: the `line` shade, `safe()`, `EXTRA_FIELDS`), `tasks/0477a-…`, `tasks/0502-…`, `tasks/0476a-…`
(what changed just before you in `prefs.py` / `ui_settings.py`).

## Lead's addition (6 Dec 2026): a light mode comes later – no fixed dark greys

The owner wants a light mode, Follow Windows and his own modes (study **0549**, builds after this task). So that this
task need not be redone then: **take the panel's ground from the theme in use** (Blender's `user_interface` /
`properties` space colours, read once per redraw or at a theme change) and make the lighter step bars, the darker
function rows, the frame and the dashed line **amounts relative to that ground** in `core/side_look.py` (one function
`(ground, app shades) -> colours`), never `colours.PANEL` / `ROW_DARK` as fixed values. A pytest with Blender Light's
ground (and a mid grey) checks the rows still differ from the ground and the markers stay unique. **No light-mode
setting or picture in this task** – only the one-place colours. (If `core/colours.py`'s `PANEL` / `ROW_DARK` are
still needed, keep them as the dark defaults.)

## Do

1. **`core/side_look.py`** (no Blender, pytest): the marker table (step, fn, fnk = a function with sub-functions, fold,
   foldc = a closed fold – each a colour with one channel 0 and one 255; no grey, no app-colour preset shade and no
   lesson marker (`highlight.MARKS`) may match – a test checks all of 0477a's presets and `safe()`), the **one-pass
   marker search** over the strip (the prototype's `find_all`), the rows → rectangles plan (bar, darker row, frame, green
   line, dashed fold line), the lighter / darker amounts, `STRIP`.
2. **`blender/side_look.py`:** arrow icons **made in memory** (`bpy.utils.previews` + `icon_pixels_float`, colour
   premultiplied by alpha – from files they show Blender's spinner first; made again when the app colour changes); one
   `POST_PIXEL` handler on the side panel's UI region that does **one** read of the strip, then the look, then hands the
   same read to the lesson highlight (step 5). Not in side windows. **A safe way back:** any error in the overlay, or no
   marker found on two redraws running while rows are shown, switches it off for this session, draws the fallback (boxes,
   frame, green arrows) and writes **one** System Console line `Fresing Render: side panel look off: <why>`; plus a tick
   in Settings > Side panel **"Lines and shaded rows"** (on; off = the fallback) – for a slow PC or a broken driver.
3. **`panels.py`:** `draw_title` draws the step bar / function row with its marker icon and green arrow, **the title at
   the left** after the arrow and number, a filler so the whole row stays one button (0335's `_Toggling` / `_Stand` as
   they are; `HOOKS["header"]` kept); `_make_draw` frames an open function; a function with sub-functions (CNC machine,
   Milling) gets the `fnk` marker so its line runs on below them; in section-tab mode (one step shown, cannot fold) the
   title keeps its green edge, no arrow, and **its state text keeps the usual right margin**. **One open at a time** in
   `set_open` (the toggle and `open_to` both go through it), read from the setting; Ctrl+click as today. Step 5's title
   at the fallback: shorten or drop the state before the name is cut ("Scene & Rend…").
4. **`ui.fold`:** the app's own fold row (green arrow, body indented, dashed line), open state kept like `panels.OPEN`;
   **the dashed line ends where the fold ends** (the `foldc` / end marker – not beside buttons drawn after the fold); a
   fold opened by a lesson hands the lesson's stand-in layout to its body (prototyped); every `fold(...)` id keeps
   working; `highlight.fold_open` still answers.
5. **The lesson highlight shares the read:** `_draw_side` and the look use **one** pixel read per redraw (alone, a lesson
   pointing at a folded step finds no box and lights nothing – page picture `lesson_header_two_reads`). Pick which side
   owns the read and say why. **Section look "4"** (a bar on the header's left edge) now sits on the green edge: draw it
   on the title row's **right** edge and change its words in `LOOKS` ("A bar on the header's right edge"). The test
   `test_highlight.py`'s fold check: its two lines for the app's own fold row (study: 25 of 25 then pass).
6. **Left panel (pick A):** green arrows on its parts' title rows and on Workspace / What's next's own arrows; no
   overlay, no bars, no boxes added. **Make's arrow** green too (`ui_top.py`).
7. **The theme field** (`wcol_box.outline` #575757 – the open function's frame) through 0477a's `EXTRA_FIELDS`: set at
   every start, put back when the look is off; nothing in projects.
8. **Settings > Side panel** (`draw_side_panel`): "One function open at a time" (ticked) and "Lines and shaded rows"
   (ticked), each with a tooltip; stored per user (`prefs.py` additive), never in a project.
9. **Speed:** measure the overlay per redraw (tag the region before each `wm.redraw_timer` – the study found untagged
   redraws drew nothing) on the crane, Heavy and Stress at 1920 and 2560: one table in the report next to the study's.
   Aim: the study's 1.5–3 ms on the web machine; say if it is more.
10. **Tests:** pure Python (markers vs every preset and `safe()`, the one-pass search, the rows plan, one open at a
    time); real app `tools/ui_test_side_look.py` (+ its group in `tools/ci_real_app.py`): markers found and painted over
    – **no marker colour left anywhere in the panel**, at 2560 and 1920; one open at a time and its setting; Ctrl+click;
    the theme field set and put back; a fold's state kept; the dashed line stops at its fold's end; a lesson pointing at
    a folded step lights its row; 0476's clicked row next to the green line (neither overlay fooled); "Show all of
    Blender" (0367) – the look stays; the fallback after a forced error, its one console line; side windows untouched.
    **The 18 real-app tests that click fixed spots** (rows move ~2 px, functions ~10 px right) – re-measure each:
    `ui_test_app`, `_decals`, `_faces`, `_flex`, `_highlight`, `_joint_fold`, `_keys`, `_lead_motions`, `_left`,
    `_lesson`, `_measure`, `_paths`, `_quiet`, `_rule_sets`, `_setup`, `_spool`, `_usage`, `_welds` (find by text where
    you can).
11. **Pictures for the owner's OK before you claim** (2560 px wide + 100 % crops, one contact sheet in `tasks/0481a/`,
    named in the report; the test crane): the whole window with step 4 open and Cylinders open; steps 1–8 closed; CNC
    machine open; step 5 open; a section tab; the left panel; Blue as the app colour; the fallback; a lesson on a folded
    step; a clicked row (0476a) beside the green line. Look at every picture yourself first. Push them and say
    **"WAITING FOR YOU: pictures"**.
12. PC-check Full line **`panel.side_look`** (markers found and painted over on the crane, ms per redraw as a metric –
    the owner's RTX 3090 number); raise `MIN_LINES_FULL` (one more if another task raised it meanwhile); one tour stop in
    the crane set (the look + one open at a time) + `tour_versions.py --record` for the changed set; functions
    `panel.side_look` + the setting's entry (`since=`); every changed title button keeps its tooltip, the fold toggle's
    tooltip ("Opens or closes this part …"); guide: the side-panel chapter in words (pictures = 0481b); CLAUDE.md
    section 8: the two study findings (tag the region before `redraw_timer`; in-memory preview icons need premultiplied
    colour).

## Done when

- [ ] both panels in the owner's picked look on all 8 steps; one open at a time + its setting; the safe way back works
- [ ] the owner's OK on the pictures (his reply in the report)
- [ ] tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged;
      released (CLAUDE.md section 2); report with an **"Owner's check"** line: at 2560 × 1440, 100 %: sharp bars, green
      line and arrows, no coloured dot left on any row; UI scale 125 % and 150 % – the green line on the frame's edge;
      the window on the second monitor; Learn > Show me on the crane pointing into a folded step – the row lights up;
      Settings > Side panel: untick "One function open at a time", open two functions; the PC check's
      `panel.side_look` ms
- [ ] TASKS.md: this row done; 0481b's row "can start"; 0476c's row "after 0476b" only

**Running beside it:** the lead writes this block when the task can start (after 0476a).

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 6–7 Dec 2026.

**What changed:**
- `core/side_look.py` (new, no Blender): the marker colours, the one-pass search `find_all`, `plan` (bars, function rows,
  the open function's frame line, the fold's dashes), the shades as amounts on the theme's ground (`look`), `one_open`.
- `blender/side_look.py` (new): a POST_PIXEL overlay on the side panel. It reads the left strip once per draw, finds the
  markers that `panels.draw_title` / `ui.fold` put in the green arrows (in-memory icons, premultiplied) and draws the
  step bars, function rows with a green ›, the open function's green line and the app's own folds' dashes. The same read
  is handed to the lesson highlight (`highlight.draw_shared`). Any error, or two misses in a row, = `off()`: one console
  line, the old boxes come back.
- `panels.py`, `ui.py`, `ui_top.py`: markers in the title rows and folds; one function open at a time (Ctrl+click keeps
  others open); green arrows on Make, Workspace and What's next; the left panel quiet (arrows only). Section look "4"
  moved to the header's right edge.
- `app_colour.py`: the theme field `wcol_box.outline` (#575757, the open function's frame) through `EXTRA_FIELDS`; put
  back when the look is off.
- Settings > Side panel: "One function open at a time" and "Lines and shaded rows" (both ticked by default; stored per
  user, never in a project).
- Lead's addition (6 Dec): every shade is an amount relative to the theme's ground. Pytest checks it on Blender Dark,
  Blender Light (235) and mid grey, plus pure black and white.
- PC-check Full line `panel.side_look` (ms per redraw as a metric), `MIN_LINES_FULL` 225; tour stop `side_look` in the
  crane set (`MIN_LINES_TOUR` 165, tour `MIN_CHECKS` 165), `tour_versions.py --record`; functions `panel.side_look` and
  `settings.side_look`; guide chapter "How the side panel looks" in words (pictures = 0481b); CLAUDE.md section 3 and
  two section 8 lessons.

**Tested and measured** (web machine, 4 cores, software GL under xvfb – not a graphics card):
- `tests/test_side_look.py` (new) and the tests of the touched areas: test_highlight, test_panels,
  test_panel_title_rows, test_left_folds, test_functions, test_tour_versions, test_user_guide, test_pccheck,
  test_workspaces, test_essentials – all pass. Tooltip check: 0 missing.
- Real app `tools/ui_test_side_look.py` (new, 49 checks, group "motion"): no marker colour left in the panel at 2560
  and 1920; one open at a time + its setting; Ctrl+click; the theme field set and put back; a fold's state kept; the
  dashes stop at the fold's end; a lesson pointing into a folded step lights its row; a clicked joint row (0476a)
  beside the green line; Show all of Blender; the Settings window untouched; a forced error gives one console line
  and the fallback; lines off and on.
- **The 18 click-spot tests**, all pass with their spots unchanged: ui1 28, decals 13, faces 10, flex 31, highlight
  74 (its look-4 check moved to the header's right edge), jointfold 12, keys 32, leadmotions 28 (failed once under
  load, passed on its own), left 55, lesson 45, measure 17, paths 36, quiet 148, rulesets 19, setup 48, spool 43,
  usage 33, welds 23.
- **Speed** – the overlay's own time per side-panel redraw (region tagged before each redraw), next to Blender's
  whole redraw:

  | Model | 2560 px: overlay | 2560 px: whole redraw | 1920 px: overlay | 1920 px: whole redraw |
  |---|---|---|---|---|
  | Test crane | 2.4–2.6 ms | 65–84 ms | 2.0–2.1 ms | 43–62 ms |
  | Heavy (3,050 objects) | 2.3–2.5 ms | 74–108 ms | 2.4 ms | 59–89 ms |
  | Stress (11,542 objects) | 2.3–2.8 ms | 81–103 ms | 2.0–2.2 ms | 49–79 ms |

  Within the study's 1.5–3 ms. The fallback adds 0 ms (its redraws 46–101 ms, the same spread). The owner's RTX 3090
  number comes from the PC check's `panel.side_look` line.

**Pictures for the owner's OK** (`tasks/0481a/`, test crane, 2560 × 1440, side panel crops at 100 %):
`contact_sheet.jpg` (all of them on one sheet); `window_cyl.jpg` (whole window, step 4 + Cylinders open),
`window_closed.jpg`, `window_clicked_row.jpg`; `panel_closed.png` (steps 1–8 closed), `panel_step4.png`, `panel_cyl.png`,
`panel_cnc.png` (CNC machine open), `panel_three.png`, `panel_step3.png`, `panel_step5.png`, `panel_tab4.png` (section
tab 4), `panel_blue.png` (Blue as the app colour), `panel_fallback.png` + `panel_fallback_closed.png` (the safe way
back), `panel_lesson_header.png` + `panel_lesson_button.png` (a lesson on a folded step), `panel_clicked_row.png`
(0476a's clicked row beside the green line), `left_panel.png`. Made by `tools/side_look_shots.py`.

**Owner's reply on the pictures:** go-ahead to merge (8 Dec: "your run is green … merge after the green run").

**Subagents:** none.

**Runs:** `[full run]` 1 (47891409089) red: 7 pytest tests that draw a panel into a stand-in layout expected a closed
fold's contents (the app's own fold row no longer goes through `layout.panel`); they now open the folds
(`ui._OPEN_FOLDS`) or look for the fold's `fresing.fold_toggle`. Every real-app group, Windows and the PC check were
green. `[full run]` 2 (47934157504) green. Then the version claim: held by other tasks from 8 Dec 10:17 until
9 Dec 03:24 (tried every 10 min, as the owner asked; ~10 tasks went first); claimed 0.2.440. Merge of `main` (conflicts in
`__init__.py`, `tour.py`, the CI counts and CLAUDE.md settled by hand, both sides kept: Full 238, tour 173) → run 3
(full, 48221032963) red: two of main's new tests – `test_joint_arrows_blender` looked for Blender's `layout.panel` fold
(now the app's own fold row) and `test_workspaces_independent`'s Client-view limit (167 → 168 with `fold_toggle`); fixed in
the tests. Run 4 (full, 48225802026) green → fast-forward of `main` at 70c10415, claim given back. 4 full runs in all.

**Owner's check** (on your PC after the update): at 2560 × 1440, 100 %: sharp bars, green line and arrows, no coloured
dot left on any row; UI scale 125 % and 150 % – the green line on the frame's edge; the window on the second monitor;
Learn > Show me on the crane pointing into a folded step – the row lights up; Settings > Side panel: untick "One function
open at a time", open two functions; the PC check's `panel.side_look` ms.

**Open points:**
- A branch `task/0481a-side-panel-look` was pushed by mistake at the start (empty of work): please delete it on github.com
  (Code → branches → bin icon).
- The side windows (Set-up, output windows, Settings) keep the old look – as briefed (later task).
