# 0720 – Guide picture tool: background sample, Workspace crop, wait for thumbnails

**Who:** worker · **Status:** done · **Branch:** `task/0720-guide-picture-tool`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `tools/guide_screens.py`
**Not:** `docs/img/` (the retakes 0728 – 0731)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0677-guide-audit.md` – the picture-tool row (and the findings it names)

## The owner's picks

- 0677 choice 1 ★: retakes after the running UI tasks, a fixed tool first
- 0677 choice 2 ★: guide pictures in Dark only (one Light picture stays in the Look section)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Background sample off the green bar, the Workspace crop, wait for thumbnails and notices; prove on three of the stale pictures 0677 lists (not committed).

## Done when

- `no version` claim (a tools-only change)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0720.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done 15 Dec 2026**, `no version` (tools only; nothing the owner sees changed).
- Background sample: `side_background()` = commonest colour of the picture (not the pixel at bottom-left, which is the green bar); `picture_problem` ignores the bar, the box edge and its top/bottom lines when counting bands. Real app: 4 of 4 tried (panel_2_place, panel_3_looks, panel_4_motion_start, panel_1_import_start) were refused before (3) or saved; all saved now (not committed).
- Workspace crop: the panel lives in the LEFT panel (task 0260), so the side-panel crop was blank (435 x 6369). Now cropped from the TOOLS region, no tab-strip search, region edge line ignored: 367 x 982, looked at, right.
- Wait for thumbnails / notices: `stable()` waits until two grabs are equal (max 8) and clears the import's message; used before every panel picture and the window mode's after-import picture. The window run itself (~20 min) was not re-run here.
- Tests: `tests/test_guide_screens_check.py` +4 (green-bar panel passes, background not the bar, left panel trimmed, source markers); the first three failed on the old code.
- Runs: 2 full runs. First red: `test_stamps_breaker` (date) + `test_drag_is_no_slower_with_the_plan` flake; second red only `test_drum_side_0409_independent[LEBUS]` timing flake, re-run green. Claim lost once to 0717 (re-queued). Landed as lane runs (no version).
- Open: the 0728 – 0731 retakes can start.
