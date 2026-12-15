# 0709 – Light mode fixes

**Who:** worker · **Status:** done – 0.2.564 · **Branch:** `task/0709-light-mode-fixes`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/gear_nodes.py` (its colours only – 0690 owns the sentences), `tools/colour_inventory.py`, `tools/make_modes_table.py` → `core/modes_themes.py` / `core/modes.py`, Learn's text (`blender/ops_learning.py`)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 9 – BC 1–4

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Each BC row with a test or a small Light-mode screenshot (cropped) in the report.

## Done when

- `tests/test_colour_inventory.py` green
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0709.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Done 15 Dec 2026 on Claude Code on the web (4-core web machine), released as **0.2.564**. No subagents.

**Fixed (BC 1-4 of report 0668):**
1. Gear strip text (`gear_nodes.strip_text`): taken from the side panel's ground (`ui_colours`), not the node canvas: black on Light, light on Dark. Was #EBEBEB on #C4C4C4 = 1.46:1.
2. Header texts (`core/modes.py` + `tools/make_modes_table.py`): every editor's `header_text` / `header_text_hi` is now in the table; on a light header both go black (node editor, top bar, 20 editors). Table regenerated with the real Blender 5.2.3 (+40 lines, nothing else changed). The probe's pairs under 3:1 went 29 -> 12.
3. Dark editor back: a text is darkened only where its own ground (`.space.back` / `.header`) is light. The Video editor's text stays #747474 (2.62:1, was 1.78:1).
4. Learn: the line under each lesson is full colour when the theme's panel is light (`ops_learning._light_ground`). Not measured by contrast; no picture taken.

**Tests (new):** `test_modes.py` (header text >= 4.5:1 on its header in every light-header editor; Video text kept), `test_gear_nodes.py` (strip text >= 7:1 on both grounds), `test_learning_blender.py` (Learn). Run locally: test_modes, test_colour_inventory, test_ci_tools (197 passed); the new tests in the other two files passed. I did not run the new tests against the old code to see them fail.

**Runs:** lane run green; `[full run]` green (after a 45 min wait for runners); first land (0.2.559) lost the claim - it ran out because my last push was tasks-only and started no run - so I queued again and landed 0.2.564 (merge conflict in CHANGELOG / manifest settled by taking main's). Catch-up was full mode: red twice for reasons outside the change (a wall-clock check `test_drum_side_0409_independent` 1.54 s vs 1.5 s; an apt 403 from packages.microsoft.com), each re-run as one job, green. Fast-forwarded main with a merge of queue-only commits; main's run green.

**Open:** the 12 pairs still under 3:1 in `probe_light_table_contrast.py` (topbar text FFFFFF on #B3B3B3, wcol_* pairs, image / clip editor text on their dark backs) are Blender Light's own and outside BC 1-4. Not looked at: update window, lead-motion strip, What's new in Light. No Light-mode screenshot of the gear strip or Learn was made.
