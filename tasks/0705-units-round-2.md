# 0705 – Units round 2: every output in the user's units

**Who:** worker · **Status:** done (0.2.582, 16 Dec) · **Branch:** `task/0705-units-round-2`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `core/units.py`, `core/units_text.py`, `blender/measure.py`, `blender/ui_lifting_make.py`, `lifting_model/params.py`, `blender/lifting_plan.py`, the hint texts with `ut.old`, `blender/units_choice.py` (after 0350d), `blender/queue.py` (the job-env lines: the job carries the units – `FRESING_UNITS_FILE` or the project's Units for outputs), `blender/ui_screens.py` (the screen size row), the page's Measure script (`web/fr_measure.js`), the twin tooltips in `props.py` (those properties only)
**Not:** the queue's other code (0703)
**Waits for:** 0350d merged (`units_choice.py`); start the rest before it if you like

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 5 – A 1–14
- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "Units in every output" row

## The owner's picks

- 0663 choice 4 ★: Imperial shows 5' 3 5/16" for distances and a plain "in" joins the list

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A queued / background render takes the user's units; measurement labels in films follow; the screen size in the chosen units; the 3D page's unit buttons named ft / ft+in / m.

## Done when

- each A row with a test; a queued still with a measurement label in ft+in (small) in the report
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0705.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**What changed** (all rows of review 0668 area A + 0663's "Units in every output"; every fix has a test that failed on
`main` – `tests/test_units_0705.py` 16 tests, `tests/test_units_0705_app.py` 5 tests, all 21 fail without the change):

| Row | Fix | Test |
| --- | --- | --- |
| 0663 S-b 1 (queued render) | `queue.save_copy` stamps the units on the screen on the copy (`fr_units_job`, taken off the project again); the background Blender reads them (`units_choice.job_choice`) | `test_a_queued_render_takes_the_users_units` – without the stamp the child printed **"Distance 1.61 m"**, with it "Distance 5′ 3 3/8″" |
| owner pick 4 ★ | Imperial distances in feet + inches (5′ 3 3/8″), plain **in** in the Distances list, old ft kept as a choice; a saved "Imperial" file moves to ft + in | `test_imperial_distances_are_feet_and_inches…`, `test_a_units_file_with_the_old_imperial…` |
| A 1 | a bare "ton" / "tons" / "tn" refused with a line asking for t or sh tn | `test_a_bare_ton_is_refused` |
| A 2 | `show` always checks the stored unit's dimension | `test_a_value_of_another_kind_raises_in_every_choice` |
| A 3, A 10 | small mass / force / speed / volume … keep 2 significant digits ("0.012 kN", "0.037 mph") | `test_small_values_are_never_written_as_zero` |
| A 4, A 5 | the crane dialog's lists: no trailing word for ft + in; unchanged pieces / values read back exactly | `test_the_crane_dialogs_lists_read_back_exactly` |
| A 6, A 8 | tonnes-force via the force kind ("tf"); retext reads a row's title: a pull / reaction / outrigger is a force | `test_an_outriggers_load_is_a_force`, `test_retext_tells_a_tonne_force_from_a_tonne` |
| A 7 | retext converts every number of "(x, y) m" and "a × b m" | `test_retext_converts_every_number_of_a_size_and_a_point` |
| A 11 | cut-face areas in in² / ft² (`ut.area`) | `test_areas_follow_the_sizes_unit` |
| A 12 | Layback and Water clarity tooltips name feet beside metres | `test_the_twin_tooltips_name_both_units` |
| A 13 | "Units for outputs" pushes an undo step | `test_units_for_outputs_pushes_an_undo_step` |
| A 14 | `help.units_org` names the PC-check line `app.units` | `test_company_units_name_their_pc_check_line` |
| 0663 S-b 11 | a screen's size in the user's units ("11.9 × 6.7 in") | `test_the_screen_size_row_follows_the_units` |
| page | 3D page unit buttons m / ft / ft+in (node test of `fr_tools.js`) | `test_the_pages_unit_buttons_are_m_ft_and_ft_in` |
| found on the way | the plan sheet (PDF) and DXF printed ′ ″ − as "?": mapped to ' " - | `test_pdf_and_dxf_keep_feet_and_inches_marks` |

**Not done:** A 9 (old results without units) – before the baseline an old project only has to open (CLAUDE.md §6). The
Eaves tooltip (A 12) lives in `maker_simple.py`, owned by 0700: left for the workshop lane.

**Queued still** (480 × 270, 8 samples, the test crane, copy opened by a background Blender with no units file):
`tasks/0705/queued_label_ft_in.png` – "Distance 5′ 3 3/8″".

**Visible:** guide (Start here > Units; 3D page's unit buttons), `help.units` `changed="next"`, PC-check line `app.units`
checks 1.61 m → 5′ 3 3/8″ and the job's units (dump written again), `changes/0705.md`. No tour stop: no new function.
Existing tests that expected Imperial in decimal feet now use `tests/units_feet.py` (the old Imperial as a choice).

**Tests locally:** 80 files of the area, 1,299 passed (2 frozen dumps rewritten on purpose).

**Runs:** 3 full runs: the first cancelled in its precheck by my own push (a test added), the second red (the PC-check line `web3d.units` still wanted decimal feet – fixed – and `test_tour`'s build-time box on a slow runner: passed locally), the third green; landed as 0.2.582 (catch-up ran full: `main` had brought shared files; green, 149 jobs). GitHub was short of runners: each full run took ~1.5 h.
