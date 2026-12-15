# 0579f – Screens S6: one Play / Pause of all screens in the Client view + the screens' review fixes

**Who:** worker · **Status:** running (14 Dec) · **Branch:** `task/0579f-screens-client-pause`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/screens.py`, `blender/ops_screens.py` (new `fresing.screen_pause_all` with `fr_client_view = "…"`), `blender/ops_screen_video.py`, `blender/ops_screen_shape.py`, `tests/test_client_view_frozen.py` (its one line), tests
**Not:** `ui_screens.py`'s size row (0705), lead-motion pages per stop (0579 pick 10, later), the 3D page's video (0579g)
**Waits for:** nothing (0579d merged 0.2.526)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0579d_prep/DESIGN.md` – "What 0579f needs from 0579d" (the hold as a simple-expression driver, never saved)
- `tasks/0668-review-app-wide-390-523.md` – fix 4 – FG 2–6

## The owner's picks

- 0579 pick 13 (8 Dec): the screens play with the animation, and the Client view has one Play / Pause of all screens

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Pause screens = for every screen a simple-expression driver on `nodes["Video"].image_user.frame_offset`, removed to go on; never saved (removed in `save_pre`, put back in `save_post`, gone at `load_post`); Build or Stop while held removes them first.
4. The button in the Client view (where its lead-motion ▶ sits – read `ui_topbar` / `lead_motions` first, add, don't move).
5. FG 2–6 of 0668 each with a failing test first.
6. Tour stop + PC-check line + function entry + guide section (CLAUDE.md §6), `since="next"`.

## Done when

- a saved project with screens paused opens playing (test)
- the Client view's frozen list changed on purpose by one line
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0579f.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Branch `claude/task-0579f-cad-render-4at4xr` (the session's branch; claim with `--task 0579f`). Opus · Medium, no subagents.

**Pause / Play of all screens (pick 13).** `screens.pause_all(scene)` / `go_on_all()` / `paused()` / `held_frame(item)`:
for every screen a simple-expression driver `"<frame + offset> - frame"` on `nodes["Video"].image_user.frame_offset`
(the driver's default modifier taken off); the driver is the only record, so undo / redo take it along. Never saved:
`save_pre` takes the drivers away and `save_post` puts them back (also for copies – the queue's and backups' copies
play); `load_post` takes away any a file still holds (an autosave); Build (`steps/screen.bake_all`) and Stop
(`after_clear`) take them away first. Button `fresing.screen_pause_all` (UNDO, `fr_client_view`) toggles; its row
"Pause the screens ⏸ / Play the screens ▶" is drawn by `ops_screens.draw_pause` in the Lead motions drop-down
(`ui_lead_motions.draw_menu`, above Back to start, and in the no-lead-motions branch) – only when the file has screens.
`tests/test_client_view_frozen.py`: + `fresing.screen_pause_all` (122 allowed).

**0668 FG rows** (each test failed on main before the fix, `tests/test_screens_0579f.py`):
- FG 2 missing beside-video → pink: `screens.video_missing` / `check_videos()` at load (after `repoint`) and at
  `render_init`; `update_material` puts the standby picture on the Video node; the row says "missing – put it back
  beside the project". Test renders the screen after the folder is deleted: not pink.
- FG 3 two scenes / two frame rates: the keys' stamp now lives on the screen's material (`fr_screen_keys`, kind
  derived – already in fields.json); `_keep_up` rewrites when any screen material's stamp differs from the scene's;
  `on_render` keeps up for the scene rendered; `on_load` for the window's scene only. The 50 fps scene now plays
  [0, 25, 49] at film 1 / 51 / 99 (before: twice too fast, as 0668 measured). Two scenes shown in two windows at once still share one set of
  keys (the scene last updated or rendered wins) – inherent to keys on a shared material.
- FG 4 "Add screen…" saved on: `placing` cleared in `load_post`.
- FG 5 Shape's lookups: `screens.find_on(part_name, key)` (the part's own screens, no pass over the file) in the
  modal and the POST_PIXEL draw; 100 lookups with 3,000 extra objects < 2 ms each (the test); `find` was 22.7 ms at
  25,008 objects (0668). `bpy.data.objects.get` is still linear in Blender (~10 ms at 100k objects – 0579d's note).
- FG 6 Shape without `cancel()`: added; it ends the drawing. Proven by calling `cancel` (the bpy module runs no
  modal); a real-app repro of "another project opened while Shape runs" was not made.

**Visible:** function `scene.screens_pause` (Lead motions top bar), tour stop `screen_pause` (operator set, order
1051.2 – before `screen_step`, whose Build lets the screens play again), PC-check line `scene.screens_pause`
(order 2592: pause at 30, frame 60 reads the same frame back from a Cycles render, Play gives its own frame, a copy
saved paused opens playing – OK locally in 3.3 s), guide `screens-pause` + the missing-video sentence in
`docs/guide/100-scene/140-props.md`, `changes/0579f.md`. Also touched outside the Area: `steps/screen.py` (two lines),
`ui_lead_motions.py` (the row), `ui_screens.py` (`_video_text` only, not the size row).

**Tests:** `tests/test_screens_0579f.py` 10 tests; the existing screens / screen-step / shape / video / window /
models tests 123 passed; tour `-k screen` 5 passed.

Runs: 4 full runs + 1 landing run. Run 1 (`[full run]` a74b5eb): red – the Client-view allow-list cap in `test_workspaces_independent.py` (188 < 188, raised to 189) + the known drag-timing flake. Run 2 (4c0e265): red – the frozen dumps `functions_dump.json`, `tour_dump_0585d3.json`, `pccheck_dump_0585d1.json` needed the new entry (`--write`) + `test_lead_bars` (known flake). Run 3 (67df47d, 49364947703): drag timing, `lessoni`, `liftdrawing` (known flakes) – two "re-run failed jobs" green. Landing run 49452488298 (0.2.553, a full run because the merge with main conflicted in two dumps, rewritten from the merged code): `test_step_kinds_0585g` dump red once on GitHub, passed locally on the branch and on main – one re-run green. Released as 0.2.553.
