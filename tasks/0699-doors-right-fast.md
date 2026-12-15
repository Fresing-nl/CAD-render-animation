# 0699 – Workshop doors right and fast

**Who:** worker · **Status:** done (0.2.561, 15 Dec) · **Branch:** `claude/gracious-ptolemy-2bhu68`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/maker_doors.py`, `blender/maker_doors_motion.py`, `core/workshop_doors.py`, `blender/joints.py` (the remove path only – one batch round door removal, no `refresh_couplings` per joint), `tests/test_maker_doors*.py`
**Not:** `ui_maker_looks.py` (0621f), `maker_workshop.py` (0700)
**Waits for:** 0623a merged (owner 14 Dec: the cranes first – keep the doors' hook first in `maker_workshop.AFTER`, the cranes' sync after it) (a full run: `joints.py`)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0666-review-surroundings-390-523.md` – the "Doors right and fast" row (findings in `tasks/0666/findings_A.md` – the doors' numbers)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. One joint batch round door removal; a door's joint name kept through a remake; a per-scene doors collection; a missing door made for a claimed opening; the gate room check; the swing cap.
4. A big-scene test: add / remove doors and remove the workshop at 25k parts – times before / after.

## Done when

- times at 25k in the report; 0622a's door tests green
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0699.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Every row of the brief reproduced on `main` (67ccbc5) and is fixed, each with a test that failed before**
(`tests/test_maker_doors_0699.py`, 19 tests; the only one green before is the follower guard – a joint that followed a
removed door stays where it stood, `joints.remove`'s promise kept by the new path).

| Row (review 0666) | Fix |
| --- | --- |
| A 11 – a door removed costs a whole-scene update per joint (+ a rewrite of every coupling) | `joints.remove_many` (the remove path): a joint whose parts all go with it is taken out without a CAD pose or an update; followers outside the door are freed in place; any other joint the old way with ONE coupling rewrite at the end. `maker_doors.remove` uses it and removes its objects + meshes in one `bpy.data.batch_remove` (one by one: ~25 ms an object at 25k). The curtain / panel drivers are now added inside the joint batch (after it they cost a second relations rebuild). Test: 0 `joints._update` and 0 whole `refresh_couplings` for removing o2 / o3 / o14, o15 → window, Remove the workshop (3 / 6 updates before) |
| B 0622c-1 – a Kind / gate / hinge change renames the door's joint | `maker_doors._again`: the door is made again with its joints' old names (``door_joints``: tags `fr_ws_door_joint` on the joints' motion empties); joints that followed it stay coupled (`remove_many(keep=)` + `refresh_couplings(names=)` in the batch). An animation step "Move joint", a coupling and "Open the doors" keep working (5 cases) |
| B 0622a-1 – a second scene got 0 of 7 doors | `collection(scene)`: the scene's own collection (tag `fr_ws_doors_col`), looked for among the scene's top collections |
| B 0622a-4 – an old workshop lost 5 of 7 doors at its first change | `finish` first makes the door of every opening that opens and has none (`_missing`) and takes out a door whose opening no longer opens; also brings back a door taken out by hand |
| B 0622a-2 – a sliding gate the check passes runs 0.30 m (rail 0.35 m) past the corner wall's face | `problems`: the need = the open gate's / rail's real reach (`slide_reach`, from the model) minus half the width, measured to the face of the thickest wall meeting that end |
| B 0622a-3 – a leaf at 180° goes into its wall | `max_swing`: the largest angle (0.5° steps) at which the leaf – checked along its faces and handles, not only its corners – stays out of the wall beside the opening; the joint's limit is capped there and the problems line says "opens to at most …". **Measured: about 127.5°** for every door of the example (the hinge sits in the opening, 27.5 mm inside the wall's face; from ~128° the leaf's face near the hinge crosses the wall's edge – the review's corner-only test saw 0 mm up to 170°) |

**Times at 25,000 objects** (web machine, 4 cores, bpy module; every door half open; `test_adding_and_removing_doors_on_a_big_scene`
and `tasks/0666/proofs/A/measure_door_remove.py`'s steps):

| One click | before (main 67ccbc5) | after |
| --- | --- | --- |
| Add a personnel door | 2.1–2.2 s | 2.0–2.1 s |
| Remove a personnel door | 6.4 s | 1.6–1.7 s |
| Double door → window | 6.6 s | 1.6–1.7 s |
| Roller → sectional (made again) | 5.6 s | 2.1 s |
| Remove the workshop | 13.3 s | 2.9–3.1 s |

A removal now costs one Blender update (the objects that went), like an add. Of Remove the workshop's 3 s, ~1 s is
`maker_workshop._drop` removing the workshop's own 39 objects one by one (0700's file – a `batch_remove` there would
save most of it; open point for 0700).

**Visible changes:** problem lines (swing cap, gate room), guide `docs/guide/100-scene/070-workshop-doors.md` (Opens to,
Gate, "keeps its name" now true), function `scene.maker_workshop_doors` `changed="next"`, `changes/0699.md`. No new
function: no PC-check line or tour stop added (the existing `maker.doors` / `maker_doors` cover the doors).
**Not done here (other tasks' files):** the **Opens to** tooltip still says "30° to 180°" and the Hinges tooltip is
0726's (`props.py`); Weather on the doors is 0725.

**Tests changed to the new rule:** `test_maker_doors.py`, `_motion.py`, `_page.py` and the real-app
`tools/ui_test_maker_doors.py` asserted the old renaming; they now assert the kept name (and that the remade
sectional's joint is a new one – it moves nothing, the roller's moved its bar). Local: the door files (49), the
couplings / joints callers / lead motions / functions / guide files (199), the real-app doors test 9/9.

**Runs:** 6 on GitHub (+ 4 single jobs re-run). `[full run]` 49402916380 red: the two new saved fields were not
marked in `tests/data/compat/fields.json`, `test_maker_workshop.py` looked the door's joint up by its old name, and the
known drum-side timing piece. Fixed → `[full run]` 49422074377 red: `test_stamps_breaker` had the landing day pinned
only on `main` (0695's fix) – merged `main` → `[full run]` 49430054453 green after re-running 2 outside pieces (a
Blender crash on Windows while the PC check imported the crane, `test_modes` past its time box). Claimed 0.2.561 after
place 9 of 16 in the queue; the land's run 49496878426 was **full** (main brought core files) and red: the new test
file counted as an unrecorded file and made a full run **149 jobs, one past 0698's 148** (`test_ci_tools`) – times
recorded from the green run (`tools/ci_times.json`, `ci_layout_times.json`: a full run is now **139 jobs**); also
`test_drag_is_no_slower_with_the_plan` (known flaky) and a `test_step_kinds_0585g` dump (passes locally). Run
49501137310 green after re-running `welds` ("Cancel stops the picker": failed once locally too, 23/23 on `main` and
on the branch's second try – flaky). Fast-forward of `main` to 8bb2ac0 (with the queue's last `tasks/` commit merged).

**Open points:** `maker_workshop._drop` one by one (~1 s of Remove the workshop at 25k) – 0700; the Opens to / Hinges
tooltips – 0726; `ui_test_welds.py` "Cancel stops the picker" flaky (1 of 3 runs here); the branch
`claude/gracious-ptolemy-2bhu68` can be deleted.

