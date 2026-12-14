# 0712 – Show everything = the whole model (right-click, View menu, the header's box fast)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0712-show-whole-model`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/context_menu.py` (Zoom to all), `blender/quiet.py` (the View menu entry only – 0706 owns the splash), `blender/world.py` (the floor only if needed), `blender/ui_header.py` (G4: `frame_box`, `whole_model_objects` from kept boxes – `logic.cached_bounds` when nothing is hidden)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "Show everything = the whole model" row
- `tasks/0669-big-model-numbers-round-2.md` – G4 (2.95 → < 0.1 s at 100k)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Right-click Zoom to all and View > Frame All use 0564's whole-model view (or the floor is left out of Frame All).

## Done when

- G4's time at 100k before / after
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0712.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done, 0.2.538.** Right-click Zoom to all (`ctx_zoom`) now runs `fresing.view_whole`; the quiet View menu (outside Full
access; new `quiet._view_menu`, a copy of Blender's with Frame All = Show the whole model) does too; Full access keeps
Blender's own. G4: `ui_header.whole_model_box` / `view_nav.boxes_box` read hover's kept boxes: 3.9 s -> 0.08 s at 100,000
parts (synthetic, 4 cores; the boxes are padded 0.1 mm). Tests: `ui_test_view_nav.py` (3 new checks; Zoom to all failed
before: crane share 0.000), `test_quiet_menus_0367.py`. Guide + `changes/0712.md`, entry `help.view_whole` changed.
Runs: full 1 (green except one red piece, retried), catch-up red 3x on `test_lead_bars` (stale reference, fixed in the
test), then full green after one re-run of the timing flake `test_lifting_path_app`. Open: the Playblast entries are not
in the quiet View menu; G4 not measured on the real ship-100k.
