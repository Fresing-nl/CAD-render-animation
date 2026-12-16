# 0721 – Guide: 6 Animation in sections + the missing function anchors

**Who:** worker · **Status:** done (15–16 Dec 2026, no version) · **Branch:** `task/0721-animation-chapter-sections`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `docs/guide/110-animation.md` (split into one file per step kind, `docs/guide/README.md`'s numbering), `core/functions/*.py` (anchors only – not `scene.py`, 0621f's)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0677-guide-audit.md` – the "6 Animation in sections" row and its missing anchors

## The owner's picks

- 0677 choice 4 ★: one section per step kind (0585g has merged)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. `tools/guide_carry.py` is not needed (no old guide file); links and search keep working (the guide tests).

## Done when

- `tools/build_guide.py` builds; the precheck's anchor checks pass
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0721.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**What changed.** 6 Animation is now a folder `docs/guide/110-animation/` of 23 files (`000-animation.md` = the intro and the
step list, then one file per section, each named after its anchor, starting with a `###` heading). The old first block of
816 lines is gone: every bold-paragraph anchor became a heading (step kinds – Run a motor, Run a CNC program, Fade, Take a
subassembly apart, Back to CAD, Play an exploded view, Lead motion, Screen step, People, Clash check, Make the video …);
6 smaller ones are `####` inside their parent (program on the time line, look at the tool, edit path as curve, hoses / model
in the clash check, show in camera view, and from–to / quick look / e-mail clip / time first / your keys with I / steps on
the time line) so the contents still fits one screen (`test_the_box_and_the_contents_in_a_browser`: 29 sections gave
1138 px). `core/guide_source.py` `FOLDERS` now has `animation`; README note updated. Test:
`test_guide_source.py::test_6_animation_is_a_folder_of_sections`.
**Anchors:** every anchor in the chapter is named by a function already. The 12 anchors 0677 listed as unnamed are
declared "reading" on purpose (`functions/__init__.py`) and lie in other chapters – not touched. I tried pointing
`queue.time_test` at `queue-time-test`: the frozen list (`test_functions_split.py`) refuses, so it stays on `queue`
(open point for a task that re-records the frozen list; also `animation.joint_step` still points at the chapter).
**Tested:** guide, search, functions, split tests locally (79 passed); full runs: 2 (first red on the frozen list, second
green, 151 jobs, ~105 min – GitHub was short of runners). Claimed with `--no-version` (nothing the app shows changed).
Lane run after the land, fast-forward to main after queue-only moves; main's own full run follows.
**Not done:** no retakes of pictures (other tasks); search ranking not re-measured.
