# 0717 – Render window small fixes: Esc stops, sizes below 540p, the true folder

**Who:** worker · **Status:** done – 0.2.563 · **Branch:** `task/0717-render-window-small`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/ops_main.py` (`RenderStill`), `blender/ops_render_view.py`, `blender/render.py`, `core/presets.py`
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F5 – rows 11, 14, 16

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Esc stops a render as the hint says; a size below 540p (or Blender's % kept); "Saved in …" names the folder really used.

## Done when

- each with a test
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0717.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done, release 0.2.563.**
- Row 16 (folder): Render this view's window named the Renders folder while a Final / Best picture went to the "for the customer" folder, and it used the project's quality, not the window's. Both now ask `render_view_settings.folder_of`; test in `tests/test_customer.py` (failed before).
- Row 14 (size): new Picture size "Tiny (270p)" (480 x 270; draft saves 240 x 135), added at the end of the enum, `fields.json` updated; test added. Main's 0698 "mail" size is video only, both kept. Blender's % is still set by the quality (Draft 50 %), unchanged.
- Row 11 (Esc): NOT reproduced. 0444's real-X-event test (`ui_test_render_stop.py`) shows Esc over the picture stops the render; Esc elsewhere cannot (Blender's render modal sits on the picture's window). Changed the status line to "Esc over the picture, or ✕, stops it" (tests updated). Please check on the owner's PC with the mouse over the picture.
- Runs: 3 full runs. Red pieces were not the change: `test_stamps_breaker` hard-coded 14 Dec and broke at midnight (fixed in the test, reads the land date), real-app `liftdrawing` (known flaky, re-run green), plus a conflict with 0698 in `presets.py` settled by hand (full run).
- Open: row 11 on the owner's PC; no guide text changed.
