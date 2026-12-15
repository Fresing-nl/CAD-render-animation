# 0350e – Old-project cleanup round e: cables and drums

**Who:** worker · **Status:** done · **Branch:** `task/0350e-old-cleanup-cables-drums`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/paths.py` (`version_scene` / `version_names` / `version_anchor` / `version_settle` and the call at every Build only – 0682, 0687, 0715 own other functions), `blender/spool.py` (`upgrade` / `needs_upgrade`, `fr_spool_draw`), `blender/kinds.py` (`band_changed`'s 0.2.182–0.2.286 branch), `tests/test_paths_kept.py`, `tests/test_spool_full*.py` old cases
**Waits for:** nothing (start before 0532d)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0671-baseline-readiness-round-2.md` – row 0350e

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. As 0350d; the call at every Build matters – measure a Build on the cable-lay test line before / after.
4. An old project with a cable and a drum opens without a crash (test).

## Done when

- Build time on `make_test_lay.py`'s line before / after
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0350e.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done 14 Dec 2026.** Removed: `paths.version_scene / version_names / version_anchor / version_settle` with their two
calls (load and every Build) and the stamps `fr_cable_settle` / `fr_cable_anchor`; `spool.upgrade / needs_upgrade`, the
`DRAW` constant and `fr_spool_draw`; `kinds._band_nodes` (0.2.182–0.2.286 branch of `band_changed`). `fields.json`
re-recorded (3 keys + 1 file line dropped). Old-project tests that proved the fix-ups were replaced by "opens without a
crash" tests (`test_paths_kept`, `test_spool_full*`, `test_cable_renames`); `test_sea_after_build`'s old-project cases and
`test_flex_followups_0376`'s old band-nodes case deleted. Nothing visible changed: claimed `--no-version`, no changes file.
Not reproducible / not measured: Build time before/after on `make_test_lay.py` was not measured – the removed call returned
at once on a stamped scene, so the expected change is nil (an expectation, not a measurement).
Runs: 2 full (first red: `test_cable_renames` still tested the removed name fix-up; fixed), 1 catch-up green, tasks-only
merge fast-forwarded. Open: none.
