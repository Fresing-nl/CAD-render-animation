# 0700 – The workshop page keeps your work and the Client view's lock; small maker fixes

**Who:** worker · **Status:** can start (lead, 15 Dec: what it waited for has merged; who runs beside you: TASKS.md, "Wave 15 Dec") · **Branch:** `task/0700-workshop-page-kept`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/maker_workshop.py` (incl. `doors_from_layer`), `blender/ops_maker_workshop.py`, `blender/ui_maker.py`, `blender/maker_window.py` (Close + Esc), `blender/maker_simple.py`, `blender/lock.py` (the maker's lines only), `blender/ops_setup.py` (the Set-up window's place after a reopen), `blender/props.py` (`_ws_*` setters only)
**Not:** `ui_maker_looks.py`, `maker_looks_walls.py` (0621f), the doors (0699), the plan / terrain (0701)
**Waits for:** 0623c merged (owner 14 Dec: the cranes first; 0623a – c change `maker_workshop.py` / `ops_maker_workshop.py` / `ui_maker_workshop.py` – merge main first)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0666-review-surroundings-390-523.md` – the "Workshop page keeps your work and the lock" row
- `tasks/0664-ai-user-tests-b12-engineer-lifting.md` – rows 11–14, 23
- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F6 – rows 12, 18

## The owner's picks

- 0666 choice 1 ★: the maker window closes when the Client view turns on, and its fields are locked
- 0666 choice 2 ★: a material put on a workshop wall by hand is kept through every later change

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Prove each in the real app first (the report says which were read only): the lock leak, a hand material lost, Rebuild all putting the transform back, a Shift+D copy, Esc after a drag.
4. 0664's maker rows: Depth shows what was made, a roller-door click on a wall, Place a part of the model, the Set-up window not over the workspace switcher after a reopen and the side panel's width beside it.
5. 0665's: the Surroundings maker gets Close + Esc; Doors from layer takes the picked Kind or says why not.

## Done when

- each row with a test (real app where the row is about a click)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0700.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Branch `claude/cad-render-task-0700-wsx9r9` (a web session's branch name; the tools ran with `--task 0700`).

**Every row, with the test that failed before** (`tests/test_maker_0700.py`: all 16 tests fail on `main` 5ed409f and
pass now; real app `tools/ui_test_maker_0700.py`, 14 checks, key `maker_0700`):

| Row | What was wrong | Fix | Test |
| --- | --- | --- | --- |
| 0666 A10 ★ | the page's fields changed the workshop under the Client view's lock | `maker_workshop.locked`: `set_picked`, `set_detail`, `_change` refuse; `lock.apply` → `maker_window.lock_on` closes the window from a timer | 2 pytest + real app (window closes, a field changes nothing) |
| 0666 A7 ★ | a material put on a wall by hand was gone at the next change | the faces' (surface, choice) key kept as a face attribute; a surface whose faces mostly carry a material that is not the workshop's keeps it (`hand_materials`, `fr_ws_hand` = a choice in fields.json) | 2 pytest + PC check `maker.kept` |
| 0666 A8 | Rebuild all left a part moved by hand where it was | `build` puts kept objects' transform and parent back | pytest |
| 0666 A9 | a Shift+D copy carried the part's tag: one of the two stopped following | the copy is untagged, gets its own mesh, moves to the scene collection; the part named for it follows | 2 pytest |
| 0666 A12 | Esc after a drag that made / removed objects left memory past the last undo step | `_Drag` pushes "Corner put back" when objects came or went | pytest + real app (drag 35 m, Esc, Ctrl+Z ×2, Ctrl+Shift+Z ×2) |
| 0664 13 | a roller-door click on a wall did nothing (3 of 3) | **reproduced**: the click was read on the floor plane – in a turned view a click on a wall's face lands metres behind the wall; and Make the workshop framed only the 2 m machine (the roof filled the view). Now the opening tool first rays the walls (only the walls' meshes, never the whole scene), and the maker frames the workshop | real app (failed before: 0 doors; now one on each of 3 walls) |
| 0664 14 | Depth 20 shown under "Made a workshop of 30 by 15" after a reopen | the form is refilled from the workshop that stands (`load_post`, undo, redo); the line shows only for the workshop it was said for | 3 pytest |
| 0664 23 | Place the machine moved the whole model | a selected part / sub-assembly is placed alone (top objects of the selection); the page says what it will place | pytest |
| 0664 11 | the maker came back over the switcher after a reopen | a maker window brought by a project closes after the load (as the function windows); the workspace stayed "All functions" here – "back on Essentials" not reproduced (no window manager: check on your PC) | real app |
| 0664 12 | side panel ~110 px beside the window | the main view's side panel width is put back while the window is open (0690's way) | real app (295 → 296 px) |
| 0665 F6 12 | no Close, no Esc | Close button on the page; Esc in "Frames" (page) and "3D View" (the view took Esc first – measured) | real app |
| 0665 F6 18 | Kind Sectional gave a roller door | Doors from layer uses the picked Kind where the width fits it, and says how many kept another kind | 2 pytest |

Also: guide (040, 050, 060, 070, 080 of `docs/guide/100-scene/`), `changes/0700.md`, function entries maker_rooms /
openings / machine `changed="next"`, PC-check line `maker.kept` (OK in the bpy module, 3.5 s), dumps rewritten
(`test_functions_split.py --write` – main's dump was stale on five version stamps –, `test_pccheck_split.py --write`).
Outside the listed area: `ops_maker_machine.py` and `ui_maker_workshop.py` (two lines each, for row 23).

**Open:** 0664 row 11's "workspace back on Essentials" not reproduced here. Plan opacity (`maker_plan`, 0701's area)
still changes under the lock – the window is closed there, so nothing reaches it. Under xvfb the first Esc into the
window after working in the main window sometimes only focused it (1 of 3 runs); the test sends a second.

**Runs:** two `[full run]`s and the catch-up (which ran full). Full run 1 (49629…): red on `maker_terrain` (15/16 –
**mine**: the maker opened right after a reopen was closed by the new "a project's window closes" timer; fixed, the
close is dropped once the user opens the maker) and the known `test_drag_is_no_slower_with_the_plan`. Full run 2
(49632319833): `welds` "Cancel stops the picker" and `quiet` "redo panel back" – one "re-run failed jobs" green. The
landing run (49640014273, 0.2.568): `quiet` + `welds` once, `test_lead_dropdown` draw time (5.6–6.0 ms vs 5.0 on
GitHub; 1.0–1.8 ms here on the branch and on `main` alike) three times – the 3rd "re-run failed jobs" green. `welds`
passes here alone and in its piece's order. Then `main` merged (task files only) and fast-forwarded to 0351c45.

