# 0671a – Baseline prep: the kept projects cover the hand work + the day's fixes

**Who:** worker · **Status:** done · **Branch:** `claude/gallant-feynman-cwtln9`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `tools/make_compat_project.py`, `blender/compat.py`, `core/compat_fields.py`, `tests/test_compat*.py`, `tests/test_from_project.py` (`found = core.FORMAT`, one line – 0708 also edits this file: merge main), `tests/data/compat/` (README, `fields.json` markers only)
**Not:** `core/compat.py`'s FORMAT / BASELINE_FORMAT (the day's)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0671-baseline-readiness-round-2.md` – row 0671a, "Choices for the owner" 2, and `tasks/0671/BASELINE-DAY.md`

## The owner's picks

- 0671 choice 2 ★: a project made before the baseline opens with one plain line ("made with a test version – re-import the model or Build again if something looks wrong")
- Owner 14 Dec: the baseline DAY itself waits ("later – ask me again"); this task only prepares

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A compat set (or additions to `crane` / `cables` / `maker` / `outdoor`) that stores painted faces, keys changed by hand (`fr_anim_edits`), a hose route (`fr_route`), a workshop crane (`fr_wcrane`), a terrain store, a pack look (`fr_asset`, `fr_look_src` with the test pack), a copy.
4. A test that every JSON choice of `RESULTS.md` 5 is non-empty in some kept project (a marker in `fields.json`).
5. The house set's packed textures shrunk or the README's "~1 MB" corrected; the light picture not packed in compat projects.

## Done when

- `tools/make_compat_project.py` runs; the dry-run of `BASELINE-DAY.md` still passes (say how long it took)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0671a.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 14 Dec 2026, branch `claude/gallant-feynman-cwtln9`. No version (nothing
the owner sees changes until the baseline day): claimed with `--no-version`.

**In short (for the owner):** the test projects that will be kept from the baseline on now also hold your hand work –
keys changed by hand, painted faces, a copy, a removed part, an overhead crane, an own workspace and material, an
assets-pack look, a weld, parts left out at import, a track. A later change that would break any of these in old
projects now fails a test. A project from before the baseline will open with one plain line ("Made with test version
0.2.X of Fresing Render: it opens, but re-import the model or Build again if something looks wrong.") – it stays
silent until the baseline day sets the number.

**What changed**
- `tools/make_compat_project.py`: `HAND_WORK` – the app's own calls added to a set's project before it is kept:
  crane (keys changed by hand `fr_anim_edits`, own workspace `ws_data`, own material `FRProjectMaterial.data`, a lead
  recording `lead_rec`, a weld PEDESTAL–BASE on its faces: `seam_data`, `faces_a/b`, `prints_a/b`); copies (painted
  faces on every copy / on one copy / sorted: `fr_face_sets`, `fr_face_copy`, `fr_face_groups`; Paste of a wheel
  `fr_copy_of`; Remove of a bolt `fr_removed`); maker (a small single-girder overhead crane `fr_wcrane`); cylinder
  ("Use the new Fresing looks" with the test pack made at the start: `fr_asset`, `fr_look_src`). Sets `leave_out`
  (`FRImportSettings.skip`) and `tracks` (`FRTrack.data`) added to `COMPAT_SETS`. The summary and picture are now
  taken from the file as saved (reopened) – the in-memory summary listed a material the save drops ("FR_env
  floor_worn" after the pack looks).
- `tests/data/compat/fields.json`: 27 choices stored as JSON text marked `"json": true` (16 settings, 11 keys);
  `core/compat_fields.py` keeps the mark on `--record` (`KEEP`), `json_marked`, `json_problems`.
- `blender/compat.py`: `filled()` (which marked choices are non-empty in the open file, also on property-group
  items); `old_note()` / `old()` – the pre-baseline line (0671 choice 2), shown in the message row and a small window
  (not in the background); a file with no stamp and no part says nothing.
- `tests/test_compat_projects.py`: every json choice in some kept project (`NOT_KEPT` = 6 named, each with its
  reason; a stale entry fails), the hand work in the summary, size limit maker 1.5 MB; `tests/test_compat_blender.py`
  (pre-baseline line: stamped 1, no stamp, saved again, before the baseline, a plain Blender file);
  `tests/test_compat_fields.py` (the mark); `tests/test_from_project.py` `found = core.FORMAT`; README sizes.

**Rows**
- Hand work in kept projects: done (above). Before: 26 of the 27 json choices + `fr_asset` / `fr_look_src` / copies
  were in no kept project (measured with `filled()` on main's maker); the new test fails there.
- **Not kept (`NOT_KEPT`):** `fr_roller_was`, `fr_swivel_was` (only while built), `fr_grips_was` (only during a model
  update), `fr_terrain_store` (written into the file at save – outdoor.blend has it – and dropped from memory at load:
  the open project shows `fr_terrain_meta` + the terrain), `fr_route` (the cables set's drum holds a spool the clicks
  cannot pass; the tour's `flex_drawn` set would add 1.4 MB), `FRMultiLift.poses` (a tandem lift needs two more
  cranes, ~1 MB). Lead: a small own set for a drawn route and a tandem lift if wanted.
- Pre-baseline line + test: done; its test fails on main (3 of 3).
- `test_from_project.py` `found = core.FORMAT`: done.
- House textures: **README corrected**, not shrunk (they are packed as the house import packs them).
- **Light picture: kept packed, on purpose** – the app packs it into every project (`world.look_image`, ~120 KB a
  compat project compressed, 33 MB in memory); a kept project must be what a user's file is, else its picture check
  follows the code of the day and flags a light change real old projects never see. Not packing it at all is an app
  change in `blender/world.py` (Looks lane) – lead's call.

**Tested and measured (4-core web machine, Blender 5.2.3 module)**
- `make_compat_project.py`: 12 projects in 62 s; **14 MB, 10.8 MB gzip** (was 11.7 / 8.9 MB): crane 536 KB, copies 573,
  mill 470, tools 429, cylinder 594, cables 793, house 3,091, lifting 1,160, outdoor 472, maker 1,244, leave_out 463,
  tracks 666.
- **Dry run of `BASELINE-DAY.md` (FORMAT = BASELINE = 2, reverted):** steps 3, 5, 6, 7 pass – `format_2/` made in
  65 s, the 9 test files of step 6: **156 passed** in 1 min 40 s (`-n 4`), precheck passes (mode full). Step 4's line
  is already in (this task); step 6's one-line fix too.
- Compat tests locally: 92 + 18 pass.

**Runs:** 3 – the `[full run]` 49317296846 (green on attempt 3: `test_drag_is_no_slower_with_the_plan`, a known flaky
timing test, red twice, 0.31 ms locally), the lane run of the land merge (green). No version (nothing visible yet).
Subagents: one read-only Explore agent mapped how each JSON choice is written (no code from it).

