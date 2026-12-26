# 0730 – Guide pictures taken again: the rest: Learn, Import, Structure, Looks, Scene, hub cards

**Who:** worker · **Status:** done (15 Dec 2026) · **Branch:** `task/0730-guide-retakes` or the session's
**Started by:** lead, 15 Dec 2026 (0677 choices 1 and 2 ★, owner 14 Dec; the picture tool is fixed: 0720) · **Model:** Sonnet · effort Low
**Area (files you own):** `docs/img/` – only the files listed here; `docs/guide/030-learn.md`, `040-usage.md`, `060-import.md`, `070-structure.md`, `080-looks.md`, `140-tour.md` and, in `100-scene/`, only the files of the pictures below – **never `080-workshop-machine.md`, `070-workshop-doors.md`, `090-outdoor-terrain.md` or `210-web3d.md`'s text** (running tasks); additive modes in `tools/guide_screens.py` and the named `tools/ui_test_*.py`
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

- **Learn and usage (030, 040):** learn_window, left_hub · learn_question, learning_list, usage_bar, usage_window (`ui_test_usage.py`,
  `ui_test_left.py`)
- **Import, Structure, Looks (060 – 080):** window_import_options, window_import_settings (`ui_test_import_settings.py`) · panel_2_structure ·
  panel_3_schemes, material_picker
- **Scene & Render (100):** panel_5_scene, panel_5_surroundings, panel_5_weather, panel_5_web3d · web3d_motions
- **Hub cards (140):** hub_card_progress, hub_card_ready

- **Check, retake only when it differs:** pick_row, panel_3_welds, panel_3_welds_cad, panel_5_house, panel_5_vessel_work, panel_tour.
- **Not now – their panels change in 0705 (units):** panel_5_screens, panel_7_queue. They go with 0731.

## Do

1. Look at each old picture and today's app first. **Still right → leave it** and write "kept" in the report (a dialog without the side
   panel often is). Never retake a picture only to have a new file.
2. Take it again with the tool that made it: `tools/guide_screens.py` (its header lists the modes) or the named real-app test. A picture no
   tool makes: add a small mode to the tool or the test, so the next retake is one command. Only the generic test crane and the
   app's own test models; Dark look; sizes and crops as the old picture.
3. **Look at every new picture before you commit it** – cut-off text, an empty thumbnail, a notice standing in the way, the wrong panel. One
   contact sheet old / new per chapter in `tasks/0730/` for the report.
4. Read the text round each picture: a caption or a step that names something the new picture no longer shows gets corrected
   (words on the screen, in bold, exactly).
5. panel_5_scene and panel_5_surroundings: the **Quay** thumbnail came out empty in 0677; 0720 made the tool wait for it – look at it. 0677 named `brochure` and `light` as sections worth a picture: add one each when a mode makes it easily.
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

_Filled in 15 Dec 2026 (worker, Sonnet · Low). Measured on the 4-core web machine (Linux, xvfb, real Blender 5.2.3, app 0.2.568); nothing in the app changed._

| picture | result | why / how |
| --- | --- | --- |
| learn_window | **new** | real-app `ui_test_lesson.py` (its step 11 "Queue this" check fails there – the lesson test's own end, not the picture; not in this task's area) |
| left_hub | **new** | `ui_test_left.py`: the Lesson now sits above the hub; crop moved (`guide_crop(skip=)`) so it shows the hub switch |
| learn_question | **new** | the question card is in the left panel's Favourites now; `ui_test_usage.py` cuts it (`grab_left`, `LQ_TOP`) – the test had never made this picture |
| learning_list | **new** | the column is "Hub" now (was "Tour"); alt text corrected |
| usage_bar | **new** | crop made taller (460): the Favourites bar sits below the hub now |
| usage_window | **new** | tab strip now has Look / Units; real-app `ui_test_settings.py` |
| window_import_options, window_import_settings | **new** | `ui_test_import_settings.py`: green selection look, the full window |
| panel_2_structure | **new** | the "A click selects" toggle is gone (a hint line, the Pick row is in the 3D header) |
| panel_3_schemes | **new** | button "New scheme from RAL numbers…" |
| material_picker | **new** | tabs Materials / Environments / 360° photos / Props; "1–60 of 107 materials"; `ui_test_material_picker.py` |
| panel_5_scene | **new** | Brochure picture buttons added; the **Quay thumbnail is filled** (0720's wait works) |
| panel_5_surroundings | **new** | looked at: Quay and the other thumbnails filled |
| panel_5_weather | **new** | panels mode |
| panel_5_web3d | **new** | export now with light Live: the first retake showed a 6 min bake and the "no one to ask" script note (0742) – `guide_screens.py` passes `light="LIVE"` |
| web3d_motions | **new** | no tool made it: `tools/make_web3d_motions_picture.py` (crane, the three lead motions, page in headless Chromium, 1000×640 scaled to 800×512, 128 colours) |
| hub_card_progress, hub_card_ready | **new** | `ui_test_tour.py`: green button, new wording |
| panel_5_vessel_work (check) | **new** | the current line and More's hint changed |
| pick_row (check) | kept | `tools/pick_row_pictures.py` run: Pick: Part · Sub · 1 · 2 · 3 · Top and the breadcrumb are as the picture; only the left of the strip differs |
| panel_3_welds, panel_3_welds_cad (check) | kept | pixel-same but a hover icon on the picked row |
| panel_5_house (check) | kept | only the minutes / MB numbers differ |
| panel_tour (check) | kept | same layout; only stop numbers (77 stops) and the version differ; no text names them |
| panel_5_screens, panel_7_queue | not now | go with 0731 (0705) |

Added (5 · "brochure" and "light", 0677): `brochure_picture.png` and `light_panel.png`, cut from panel_5_scene by `DERIVED` in `guide_screens.py` (offsets are fixed: look at them after a layout change), used in `020-brochure.md` and `100-light.md`. Alt text of learning_list fixed ("Hub").

Contact sheets old / new: `tasks/0730/sheet-learn-usage.jpg`, `sheet-import-structure-looks.jpg`, `sheet-scene.jpg`.

- `docs/img/` 10,374,918 → 10,456,405 bytes (+0.8 %, limit 10 %).
- `tools/build_guide.py` builds; `tests/test_user_guide.py` + `test_guide_source.py` 30 passed; `ci_precheck.py` fine.
- Nothing in the app changed → `--no-version` claim, no `changes/` file.
- Runs: 1 full run (green, 49663917121; some pieces waited long for runners), one catch-up after the claim (green). No red run. Merged 16 Dec, no version.
- Open: `ui_test_lesson.py` step 11 ("Queue this" not found) fails on the web machine – for the lead; the Learn window picture is unaffected. The panels run took 8.7 min for six pictures.

