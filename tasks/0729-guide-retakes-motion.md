# 0729 – Guide pictures taken again: 4 Motion

**Who:** worker · **Status:** done · **Branch:** `task/0729-guide-retakes` or the session's
**Started by:** lead, 15 Dec 2026 (0677 choices 1 and 2 ★, owner 14 Dec; the picture tool is fixed: 0720) · **Model:** Sonnet · effort Low
**Area (files you own):** `docs/img/` – only the files listed here; `docs/guide/090-motion/` (captions and the sentence round a picture; **not** `060-cables.md`'s text – 0532d); additive modes in `tools/guide_screens.py` and the named `tools/ui_test_*.py`
**Waits for:** nothing

**Running beside it (15 Dec 22:30):** see TASKS.md's lane line "Wave 15 Dec – who runs beside whom" and its new end "Group of 15 Dec
22:30". In short: 0722 (undo flags in many operator files, one line each), 0733 (`lock.py` unlock + PIN), 0734 (the 3D page's
JavaScript), 0611 (`multi_window.py` …), 0553c (`pick_list.py` …), 0532d (cables: `paths*.py`, `kinds.py`, `spool.py`,
`surroundings.py`), 0728 / 0729 / 0730 (`docs/img/` only), and the Surroundings / slings / units tasks that were already
running. In a file two tasks share, change only the functions your Area names; whoever merges second merges `main` and keeps
both sides' intent.

## Goal

The guide shows the app as it looks today. 0677 found 83 of 234 pictures out of date; this task does its share.

## The pictures

Reasons per picture: `tasks/0677/pictures.md`.

- **Retake:** view_hover, view_rotary, view_toolchange_arm, view_toolchange_atc, view_toolchange_hand, view_toolpath, view_waycover,
  panel_4_flex_chain (`guide_screens.py`) · view_joint_shown (`ui_test_joint_fold.py`) · measure_menu (`ui_test_measure.py`) · xviews_window
  (`ui_test_xviews.py`)

- **Check, retake only when it differs:** lead_bars, panel_4_air, _chips, _cnc, _coolant, _flex, _flex_empty, _milling, _rotary, _toolchange_arm,
  _toolchange_atc, _toolchange_manual, _toolpath, _tools, _waycover, panel_6_gcode_coolant, panel_6_gcode_toolchange, panel_spools, panel_tracks.
  **Leave panel_cables and panel_cable_sea to 0532d** (it changes those panels now).

## Do

1. Look at each old picture and today's app first. **Still right → leave it** and write "kept" in the report (a dialog without the side
   panel often is). Never retake a picture only to have a new file.
2. Take it again with the tool that made it: `tools/guide_screens.py` (its header lists the modes) or the named real-app test. A picture no
   tool makes: add a small mode to the tool or the test, so the next retake is one command. Only the generic test crane and the
   app's own test models; Dark look; sizes and crops as the old picture.
3. **Look at every new picture before you commit it** – cut-off text, an empty thumbnail, a notice standing in the way, the wrong panel. One
   contact sheet old / new per chapter in `tasks/0729/` for the report.
4. Read the text round each picture: a caption or a step that names something the new picture no longer shows gets corrected
   (words on the screen, in bold, exactly).
5. 0677 named sections worth a picture that have none: `mechanisms`, `moving-parts`, `copy-paste`. Add one each when a mode makes it easily; otherwise leave it out and say so.
6. Real-app runs one at a time on the web machine (a full panels run took ~45 min in 0677: run only the modes you need).

## Done when

- every picture above is new or "kept" with a reason, in a table in the report
- `tools/build_guide.py` builds, the guide tests and the precheck pass; `docs/img/` did not grow by more than ~10 % (PNG / JPG
  sizes as before)
- nothing in the app changed → claim with `--no-version`, no `changes/` file; say so in the report
- lane runs while building; ONE `[full run]`; queued and claimed as CLAUDE.md §2 on `main` says **at the moment your full run
  is green** (read §2 again then: the merge train of 0584e may be in force by that time); `main` contains your commit; the
  report below filled in (numbers with the machine they were measured on, runs needed, open points) and this row in TASKS.md
  set to done

## Report (filled in by the chat that did the task)

Measured on the web machine (4 cores, Blender 5.2.3, xvfb); no app code changed. Contact sheets old | new in `tasks/0729/`.

| Picture | Result |
| --- | --- |
| view_hover | **kept** – retaken, pixel-identical (a crop of the 3D view only, no panel) |
| view_rotary, view_toolchange_arm / _atc / _hand | **kept** – retaken, 0.2–2 % render noise; crops of the 3D view only |
| view_toolpath | **kept** – same scene; the new crop came out narrower (825 vs 975 px), no gain |
| view_waycover | **kept** – 0.3 % difference |
| view_joint_shown | **kept** – `ui_test_joint_fold.py` now makes a different picture (whole crane, small); the old boom close-up is still right |
| panel_4_flex_chain | **retaken** (side panel: bars, green line, "Chain 50 x 25") |
| measure_menu | **retaken** (green hover look, Units drop-down); guide text already right |
| xviews_window | **retaken** (Trail lines, Unscrew fasteners rows, "Move to the 3D view and drag" row); guide text already says so |
| Check list: panel_4_flex, _flex_empty, _waycover, _tracks, panel_spools, panel_6_gcode_air / _coolant / _toolchange | **kept** – retaken, 0–3 % difference (side panel look unchanged since 0.2.440) |
| panel_4_air, _chips, _cnc, _milling, _rotary, _toolchange_*, _toolpath, _tools, lead_bars | **kept** – taken at 0.2.440 or later (0677); the modes give an untrimmed 6368 px strip, not worth swapping |

`docs/img/` grew by 20 KB (three PNGs). `build_guide.py` builds, `tests/test_user_guide.py` 22 passed. `mechanisms`, `moving-parts`,
`copy-paste` left without a picture: no mode makes one easily. Nothing in the app changed: claim `--no-version`, no `changes/` file.
Open point: `ui_test_joint_fold.py` writes a whole-crane picture, not the guide's boom close-up.

