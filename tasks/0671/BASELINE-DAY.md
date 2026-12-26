# The baseline day – step list for one worker session (draft – lead review)

Tried on 14 Dec 2026 (task 0671, dry run on `claude/cad-render-task-0671-7uc12z`, `main` 0.2.523): steps 3, 5 and 7 as
written here work; step 6 found one test to change. Times measured on the 4-core web machine.

**Model · effort:** Opus · Medium. **Owns:** `core/compat.py`, `blender/compat.py`, `tests/data/compat/`,
`tests/test_compat*.py`, `tests/test_from_project.py`, `CLAUDE.md` section 6, `CHANGELOG.md`, the version files.
Runs alone in its lane; no other task may raise `FORMAT` or touch `fields.json`'s kinds that day.

## Before the day (the lead)

1. Merged: **0350d**, **0350e** (the last old-project load code, `RESULTS.md` section 6) and **0671a** (the kept
   projects cover the hand work; the day's small fixes below). Brief them from `REPORT` "For the lead".
2. The lead writes the baseline version into the brief (the next free number at the claim – never fixed in advance).
3. No running task holds an edit of a stored setting that is not merged yet (check `git diff origin/main --
   tests/data/compat/fields.json` on each running branch): those merge first, or after the day with a chain step.

## On the day (the worker)

1. `git pull`; `python3 tools/ci_status.py --branch main` green; `python3 tools/ci_status.py --claimed` free.
2. `~/venv/bin/python tools/compat_fields.py` → `OK` (else the list is not current: stop and tell the lead).
3. `fresing_render/core/compat.py`: `FORMAT = 2`, `BASELINE_FORMAT = 2` (2, not 1: every project saved since 0.2.264
   says 1, also those from before 0340 / 0345 / 0350 – 0416 open point 2). `STEPS` stays empty.
4. `fresing_render/blender/compat.py`: a project below the baseline or without a stamp gets one plain line when it
   opens: "Made with a test version of Fresing Render before 0.2.X: it opens, but re-import the model or Build again if
   something looks wrong." + its test (open a file stamped 1 and one with no stamp, read the line). The first save
   stamps it 2 (measured) – the line is the only sign, so word it well. (0671a may already bring this.)
5. `~/venv/bin/python tools/make_compat_project.py tests/data/compat` (~1 min) → `tests/data/compat/format_2/`. Check the
   printed sizes (dry run: 11.7 MB, house 3.1 MB) and open `crane.png`, `maker.png` (no pink, no black).
6. Tests locally: `~/venv/bin/python -m pytest -q -n 4 tests/test_compat.py tests/test_compat_fields.py
   tests/test_compat_projects.py tests/test_compat_review.py tests/test_compat_blender.py tests/test_from_project.py
   tests/test_paths_kept.py tests/test_project_files.py tests/test_library_keep.py` (~2 min). Dry run: only
   `test_an_older_project_runs_through_the_format_chain` failed (fix: `found = core.FORMAT`) – 0671a fixes it first.
7. `python3 tools/ci_precheck.py` → passes with the folder (dry run: yes).
8. `CLAUDE.md` section 6: write "**The baseline is 0.2.X (format 2), released <date>**" where it says "The lead writes
   that version number here"; drop the "Until then …" bullets and "Before the baseline (owner 25 Nov 22:5x) …";
   keep / add: enums only at the end or with a fixed number; a changed default, a removed or renamed choice = a chain
   step; "a step only fills what is still missing" (0352 point 1); "no load-time upgrade outside the chain"; at most one
   raise of `FORMAT` per week (each adds ~9 MB to the repository – lead's decision, `REPORT` choice 4).
   `tests/data/compat/README.md`: the version that made `format_2`, ~9 MB per format number.
9. `CHANGELOG.md` heading for the version: "From this version on, every project you save keeps opening and looking the
   same in later versions. Projects from earlier test versions open, but may need a re-import or a new Build."
10. Push with `[full run]`, green → claim (`--claim --when-free`) → merge `main` once + version → catch-up green →
    `--check` → fast-forward → `--unclaim` (CLAUDE.md section 2).
11. Report: the version, the folder's size, the runs.

## After the day (the lead)

12. TASKS.md: Compatibility lane "baseline 0.2.X, format 2"; the progress note; 0351 (the owner's two projects remade)
    and 0673 (first test users) can start.
13. From now on every brief that adds or changes a stored setting says which (`fields.json` kind) and, for a change,
    its chain step.
