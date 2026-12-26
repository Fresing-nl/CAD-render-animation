# 0728 – Guide pictures taken again: start, layout, Settings, first start

**Who:** worker · **Status:** done · **Branch:** `task/0728-guide-retakes` or the session's
**Started by:** lead, 15 Dec 2026 (0677 choices 1 and 2 ★, owner 14 Dec; the picture tool is fixed: 0720) · **Model:** Sonnet · effort Low
**Area (files you own):** `docs/img/` – only the files listed here; `docs/guide/010-layout.md`, `020-start-here.md`, `050-start.md` (captions and the sentence round a picture; **not** the Client view part of 010 – 0733); additive modes in `tools/guide_screens.py` and the named `tools/ui_test_*.py`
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

- **Layout (010):** app_after_import, help_menu, panel_top_make, panel_top_workspace, sidebar_sections (`guide_screens.py`) · left_panel,
  make_strip_narrow, make_strip_wide (`ui_test_left.py`) · render_view_window · setup_window · workspace_stars
- **Start here (020):** view_part_show_looks · quiet_header, quiet_menus, view_find_in · backups_window · first_setup_welcome, _pc, _company,
  _hub, _done (`ui_test_first_setup.py`) · form_workspace_save · search_window · use_new_looks · all 15 Settings pictures: settings_general,
  _panel, _colours, _part_show, _keys, _keys_changed, _lessons, _assets, _libraries, _locations, _exports, _updates, _backups, _about
  (`ui_test_settings.py`, `tasks/…/shots549.py`)
- **Updates (050):** panel_update, panel_update_done


## Do

1. Look at each old picture and today's app first. **Still right → leave it** and write "kept" in the report (a dialog without the side
   panel often is). Never retake a picture only to have a new file.
2. Take it again with the tool that made it: `tools/guide_screens.py` (its header lists the modes) or the named real-app test. A picture no
   tool makes: add a small mode to the tool or the test, so the next retake is one command. Only the generic test crane and the
   app's own test models; Dark look; sizes and crops as the old picture.
3. **Look at every new picture before you commit it** – cut-off text, an empty thumbnail, a notice standing in the way, the wrong panel. One
   contact sheet old / new per chapter in `tasks/0728/` for the report.
4. Read the text round each picture: a caption or a step that names something the new picture no longer shows gets corrected
   (words on the screen, in bold, exactly).
5. Settings' tab "Colours" is called **Look** since 0.2.513: the file name `settings_colours.png` stays, the words around it must say Look. The Workspace list gets one new row from 0733 – if 0733 is merged when you take it, good; if not, take it as it is and name it in the report.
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

**Done 15 Dec 2026 (web machine: 4 cores, Linux, xvfb, real Blender 5.2.3, app 0.2.568; app code unchanged → claim `--no-version`, no `changes/` file).**

Contact sheets old (left) / new (right): `tasks/0728/sheet_010.jpg`, `sheet_020.jpg`, `sheet_050.jpg` (made by `tasks/0728/sheet.py` / ImageMagick).

| picture(s) | result | tool |
| --- | --- | --- |
| app_after_import, help_menu, quiet_header, view_find_in | retaken | `guide_screens.py` window |
| panel_top_make, panel_top_workspace, sidebar_sections | retaken | `guide_screens.py` panels (`GUIDE_ONLY=`) |
| panel_update, panel_update_done | retaken – the old mode drew the update notice in the side panel, where it no longer is (it printed only the Import row); the notice sits in the left panel since 0260, so the mode now pictures `FRESING_PT_update` in the left panel (`LEFT_SHOTS`) | `guide_screens.py` update |
| quiet_menus, workspace_stars | retaken with a **new mode `menus`** (File / Render / Window / Help side by side; the Workspace list with Reviewer and Sales starred). The list now starts with "All functions · new projects" (the test start workspace), so the alt text says so | `guide_screens.py` menus |
| left_panel, make_strip_narrow, make_strip_wide | retaken | `ui_test_left.py` |
| render_view_window | retaken | `ui_test_render_view_window.py` |
| setup_window | retaken (Blender's own tabs are gone, Travel box added) | `ui_test_setup.py` (`setup_cnc_1.png`) |
| view_part_show_looks, backups_window, form_workspace_save, search_window, use_new_looks | retaken | their `ui_test_*.py` |
| first_setup_welcome / _pc / _company / _hub / _done | retaken (green buttons, Light/dark row). The company picture shows the test's scratch home path | `ui_test_first_setup.py` |
| settings_general, _panel, _colours (tab strip now **Look**), _part_show, _keys, _keys_changed, _lessons, _assets, _locations, _exports, _updates, _backups, _about | retaken (tabs Look, Materials, Units) | `ui_test_settings.py` |
| settings_libraries | **kept** – the box (Libraries by address) still reads right; a retake would show the test's localhost address and today's date |  |

Text: Colours → **Look** in 010 (line about the app colour) and 020 (table row, Lessons row, two alt texts, the Show-a-row's-parts alt); 010's Workspace-list alt text. The Workspace list has no 0733 row yet (not merged when taken).
`docs/img/` grew 10,374,918 → 10,421,817 bytes (+0.45 %). `build_guide.py` builds, `tests/test_user_guide.py` 22 passed. Real-app runs: each tool once (≈ 15 min in all). Open: the two new Settings tabs (Materials, Units) have pictures in the run but the guide has no section for them here (not this task).

