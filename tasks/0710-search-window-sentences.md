# 0710 – Search: the window's fixes + the guide search understands sentences

**Who:** worker · **Status:** done (0.2.541) · **Branch:** `claude/cad-render-animation-0710-6l6r0u`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/search_window.py`, `blender/usage.py` (Go there of a menu function; Go there offers to switch the workspace), `core/guide_search.py`, `tools/guide_search.js`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 10 – BC 5–8, B 1
- `tasks/0677-guide-audit.md` – the guide-search row (STOP words, -ing / -ed stems, ~10 word lines, 20 new questions)
- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – the Search "Go there" part of "Sales first looks" (Screens in Sales' list)

## The owner's picks

- 0677 choice 3 ★: the search understands sentences – the same rules in the guide page and the app's search box

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Python and JS rules stay equal (the test that compares them).

## Done when

- the 30 questions of 0677 in the top 3
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0710.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done 14 Dec 2026** (branch `claude/cad-render-animation-0710-6l6r0u`, run with `--task 0710`).

Rows, each with a test that failed on `main` first:
- **0677 search (owner pick 3 ★)** – `core/guide_search.py` and `tools/guide_search.js` alike: 25 more filler words in
  `STOP` (put, our, we, make, get, did, go, want, should, there, this …); `-ing` / `-ed` come off (flying → fly, hitting →
  hit, moved → mov; ≥ 3 letters with a vowel left, not after `ee`, a doubled letter single except l / s / z) and a typed
  "move" also finds "mov" (`bare`); a word in more than 1/3 of the sections (machine, part, change) need not be found
  (`COMMON`); a whole own-words phrase of 2+ words typed puts its section first (`PHRASE` 100). 21 lines in
  `docs/SEARCH-WORDS.md` (fade, clash, rotate, camera fly, renders folder, new revision, white background, BOM, music,
  customer colour, logo, labels, render is black, person for size, …). **The 30 questions of 0677: 30 in the top 3, 30 top
  hit (was 19 / 16)**, all 32 new questions (30 + "vessel at work step", "kabel") in `tests/data/guide_questions.json`;
  MiniSearch beaten or equal on every question. Python = JS on every question + ~200 made-up + the new stems.
- **0668 BC 5** – Go there on a menu function ran its button (Save, F12, Update now, Save Copy). Now `usage.open_menu`
  opens the menu (or the top-bar box) in the main window and the window says the line ("It is in the File menu › Save",
  no alert); nothing runs. The favourites bar keeps running its menu functions (unchanged). Proof: `test_go_there_on_a_menu_row_runs_nothing`
  (6 rows, the saved file's time) + real app.
- **0668 BC 6** – a keystroke / ↑ ↓ redrew every area of every window: now only the search window's own areas
  (`redraw_window`); a button's answer still redraws all (once a click). Not measured on a graphics card.
- **0668 BC 7** – the index is made in `invoke` (the window opens) instead of at the first key.
- **0668 BC 8** – fewer than 2 letters → no rows (both languages, `MIN_LETTERS`), the window says "Type at least 2
  letters"; "kabel" and a few Dutch / German words in the list.
- **0668 B 1** – "Vessel at work step" now finds its section first: **351 of 351 function titles in the top 3** (was 347 / 348).
- **0663 Go there** – a function the workspace hides: Go there is no longer greyed (only in the Client view); it asks
  "Switch to the workspace “All functions”?" and then switches and goes (All functions, so nothing the user had
  disappears). "Screens in Sales' list" is task 0714's (its Area).

Tests: `tests/test_search_window_0710.py` (5, bpy module), `tests/test_guide_search.py` (+6), real app `ui_test_search.py`
23/23 locally (+3 checks: index at opening, no all-window redraw while typing, Go there on a menu row). Guide:
`010-layout.md` (the guide's box reads sentences), `020-start-here.md` (Go there on a menu, the workspace question);
`help.search` `changed="next"`; `changes/0710.md`. No PC-check line or tour stop (no new function).

Open: the first section of 6 Animation is still one 58,000-character entry that comes 1st–2nd for many long questions
(0677 pick 4 – a later split). The phrase rule only helps whole lines of the list; new everyday sentences need a line.

**Landed:** 0.2.541. GitHub runs: 1 `[full run]` (green) + 1 catch-up (ran full: `main` brought shared files; 2 known flaky pieces – liftdrawing, `test_drag_is_no_slower_with_the_plan` – red, green on "re-run failed jobs"). `main` contains 031ace7.
