# 0702 – Sea: type change in place, fresh foam, far camera, a new project's sea type, the fine-sea job

**Who:** worker · **Status:** open – can start · **Branch:** `task/0702-sea-fixes`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/surroundings.py` (the sea and the hall floor's swap), `core/sea.py`, `core/surroundings.py`, `blender/vessel_work.py`, `blender/ops_sea.py`, `blender/sea_detail.py`, `blender/ui_sea.py`, `blender/sea_settings.py`
**Not:** `lessons/lay.py` (0716)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0666-review-surroundings-390-523.md` – "Sea: type change in place …" row and the fine-sea half of "Fine sea and terrain"
- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – the new-project sea type of "Lay vessel lesson ends clean"

## The owner's picks

- 0666 choice 3 ★: the waves are drawn round the vessel as well as round the camera (long-lens shots)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. The wake's drift nodes always built; the waterline key notices parts moved / hidden inside a model; the sea mesh reaching the horizon above 145 m; the hall's Floor Used / Clean swapped in place without `_model_box`; the sea type change as fast as before 0.2.479 (6–7× slower now – measure).
4. The fine-sea job reset on a project open (`cancel()` + `load_pre`), its folder per saved file.
5. A new project's sea is a type (e.g. North Sea), not "The sea of older projects" (`props.py`'s enum default only with a `fields.json` re-record – or the default set at creation in `sea_settings.py`).

## Done when

- type-change time before / after; a far-camera still (small) in the report
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0702.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
