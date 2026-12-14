# 0686 – Big models G2: scoped CAD pose, rules, bounds and wake for new objects

**Who:** worker · **Status:** running · **Branch:** `claude/vigilant-mayer-esi9bn` (the session's branch; tools get `--task 0686`)
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/joints.py` (`cad_pose` / `_whole_cad_pose` for joints made in one batch, `free_moves` / `_same`, `refresh_couplings` on the create path – 0699 owns the remove path, 0694 `rest_hints`), `blender/logic.py` (`apply_rules(objs=)`, `sort_plan`, `awake(objs=)`, bounds of one root), `blender/states.py` (`capture_pose` of one model), `blender/import_settings.py` (`adjust` of one model – 0714 owns the window's width), tests
**Not:** `lifting.py`, `sheet.py`, `paths.py`, `lifting_multi*.py` (0687 / 0688)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0669-big-model-numbers-round-2.md` – G2 (and the profiles of G1, "Where the time goes")

## The owner's picks

- 0669 choice 1 ★: G1 + G2 first (two library cranes on a big ship take 6 minutes)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. **First, within your first hour: write `## Interfaces` in this task file and push it to `main` (`[skip ci]`)** – the scoped forms 0687 will call (names, arguments, what each returns, what it promises not to touch). 0687 starts from that section.
4. Then build them: joints made in one batch get the scoped `cad_pose` (today they send the whole-model way), `apply_rules(objs=)`, `awake(objs=)`, one root's bounds, `capture_pose` / `adjust` of one model.
5. Measure on the 100k ship (`stress_ship.py`, `FRESING_PCCHECK_STRESS_MODEL=ship-100k`): the ~6 whole-model passes of a crane place (50 + 34 + 20 + 12 + 10 + 7 s) → each call's own time before / after.

## Done when

- the interface section on `main` before the first code push
- before / after table at 25k and 100k in the report
- every existing joint / logic test green; a test per scoped form that it touches only its objects (count the objects read)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0686.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
