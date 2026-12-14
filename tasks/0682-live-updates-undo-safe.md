# 0682 – Live hose and cable updates are undo-safe (crash C3, C4's mesh swap)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0682-live-updates-undo-safe`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/flex.py` (`_write_shapes`, `_live`, `_follow`, `_on_depsgraph`), `blender/paths.py` (the same four functions only – 0687, 0715 and 0350e own other functions of `paths.py`), real-app tests from 0670's repros
**Not:** `ops_route.py` (0681), the crane set-up operators (0683)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0670-crash-hunt-undo.md` – C3, C4 (the `paths._write_shapes` part)

## The owner's picks

- 0670 choice 1 ★: every button that changes the project gets an undo step (the rule test is 0722)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. The live update never swaps a mesh without an undo step: resize / rewrite the shapes mesh in place (foreach_set on the same datablock), or push a step; skip the live update while an undo loads (`undo_pre` / `undo_post` flag).
4. "ID user decrement error" / "Mesh … is outside of main database" (C3's second run) gone: test it.
5. Real-app tests: `tasks/0670/repro/hose_route_undo.json` and the crane-save cases of `rotary_crane_setup_undo.json` (the cable half), 3 / 3 each without a crash.

## Done when

- C3's and C4's repros 3 / 3 without a crash; a hose and a cable still follow their ends live (existing tests green)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0682.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
