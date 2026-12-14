# 0694 – Motion small: hand keys ride with their step, Sits on in one click, which way is +

**Who:** worker · **Status:** open – can start · **Branch:** `task/0694-motion-small-hand-keys`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `core/hand_keys.py` (`carry`), `blender/animation.py` (the hand-key part only – 0697 owns the `xview_step` counter), `blender/joints.py` (`rest_hints` only), `blender/ui_motion.py`, `blender/ops_motion.py`, `blender/ops_anim_presets.py` (the hold), `pccheck/lines/motion.py` + a tour stop for Sits on, `tests/test_lead_motions_composite.py`, `tests/test_hand_keys*.py`
**Not:** `steps/` kinds (only through their hooks)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row K – lead 6, 9, 10, 11; row M's anim 12 (the hold)
- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F3 – row 5
- `tasks/0664-ai-user-tests-b12-engineer-lifting.md` – rows 7, 15

## The owner's picks

- 0665 choice 4 ★: a key set by hand on an exploded-view piece moves with its step like a joint's key (the tooltip already promises it)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Hand keys on a piece (exploded-view pieces, `kept_edits` extra) carried like joints' hand keys (`core/hand_keys.carry`) – `carry` runs before the window it needs.
4. The rest hint's "Sits on" button works in one click on the real app (0664 row 7: it works called directly – find why the click does not reach it); "+ = up" beside a rotate joint's value (row 15).

## Done when

- a test per row; the real-app click on Sits on in a real-app test
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0694.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
