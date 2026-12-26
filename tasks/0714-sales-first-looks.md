# 0714 – Sales first looks: the logo in the solid view, the import window's width, plain words

**Who:** worker · **Status:** done (0.2.558) · **Branch:** `task/0714-sales-first-looks`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/decals.py` (the solid-view draw of a logo), `blender/import_settings.py` (the window's width only – 0686 owns `adjust`), the words of the row (Cycles, EEVEE, decal, "You do just pictures") in their own files, `core/functions/` (the screens entry's Sales list)
**Not:** `video.py` (0698: title card + logo default), `first_setup.py` (0713), search (0710)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "Sales first looks" row – the parts not moved to 0698 / 0710 / 0713

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Each with a test or a small screenshot.

## Done when

- tooltip check clean for the changed texts
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0714.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Done, 0.2.558. Rows fixed: logo drawn in its own average colour in the solid view (`decals.mean_ink` / `picture_tint`; tests
in `test_decals.py`); Import settings window never opens under 560 px (`form_window.window_size`, `min_width`; I could not
reproduce the narrow window itself without a screen – the cause I assumed is a narrow kept size, so this is a guard, untested in
the real app); the four Screens functions are in Sales' list (`test_functions_split.py`); words: quality tips say "real light"
instead of Cycles, logos list says "logos and text". Not done: "Texture size" (guide uses it in many places), "Fast preview
(EEVEE)", "Just pictures of my models" (first_setup.py, 0713's). Light question / top bar in Light: not mine (0713).
Runs: 1 full run (one lifting timing piece red, re-run green), 1 catch-up red because of main's own `fr_depth` / `fr_flow`
unmarked in compat fields (marked derived), then green; main moved twice (queue lines) before the fast-forward.
