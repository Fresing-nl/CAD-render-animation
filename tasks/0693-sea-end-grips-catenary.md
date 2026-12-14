# 0693 – Sea end with grips, the cable above the water, one meaning of Min. bend 0

**Who:** worker · **Status:** running (14 Dec) · **Branch:** `task/0693-sea-end-grips-catenary`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/grips.py`, `blender/paths_sea.py`, `core/catenary.py`, tests; the MBR "(default)" line where the cable's MBR is shown (`ui_paths.py` – that row only; 0715 owns the notice row)
**Not:** `paths.py` (0682 / 0687 / 0715 / 0350e)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row J – cable 0532c #1, catenary #2

## The owner's picks

- 0667 choice 2 ★: the cable between the chute and the water is weighed at its weight in air (top tension)
- 0667 choice 3 ★: "Min. bend 0" means 10 × Ø everywhere, shown with a quiet "(default)"

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A test with the report's numbers: top tension on a 3 m and an 8 m chute (5 % / ~1 kN today).
4. Min. bend 0: one meaning on deck and in the sea; an old project needs no step (before the baseline).

## Done when

- both choices in tests; the lay lesson's cable still passes (0716 checks its own MBR)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0693.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
