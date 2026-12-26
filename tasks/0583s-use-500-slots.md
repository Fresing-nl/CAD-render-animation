# 0583s – Use the 500 job slots now: SLOTS 60 → 500, every run at full width

**Who:** worker · **Status:** open – can start · **Branch:** `task/0583s-use-500-slots`
**Started by:** lead, 10 Dec 2026 (owner 10 Dec: "The GitHub organization is now upgraded to Enterprise, so 500 jobs and
all the other benefits"; study 0583's "Slot maths": with 500 slots they stop being the limit) · **Model:** Sonnet ·
effort Medium
**Area:** `tools/ci_precheck.py` (`SLOTS`, `WIP_MAX`, the reserves, the docstring at the top), `tools/ci_helper.py`
only if a number there assumes 60, `tests/test_ci_tools.py` (the width tests), `CLAUDE.md` (the lines that say 60 /
GitHub Team). No app code, no version.
**Not:** study 0583's new layout (that is 0583a, after the owner's picks – more jobs, xdist, removing the helper runs);
changing groups, `tests.yml`'s matrices or timeouts.
**Running beside it:** 0548, 0578, 0525 (app code) – no shared files.

## Goal

Until 0583a lands, every run already gets all the jobs it asks for at once: a branch's lane run or `[full run]` is no
longer held to a share of 60 while other tasks build. Nothing else changes.

## Do

1. `SLOTS = 500` (comment: GitHub Enterprise Cloud, organization `Fresing-nl`, 10 Dec 2026; Free 20, Pro 40, Team
   60, Enterprise 500). `WIP_MAX` so that a work-in-progress run is never held below its own job count (today a full
   run asks ~32 jobs; take e.g. 64 and say why). Keep `WIP_MIN` and the two reserves, or set them for 500 and say why
   in a comment. Check the "Width" line and the helper sweep's text read right with 500 (a sweep that finds nothing
   held back is quiet).
2. `tests/test_ci_tools.py`: `test_widths_with_the_organizations_60_slots` becomes the 500 table (1 / 3 / 6 / 10 / 20
   runs → jobs at once); the older tests that pin 40 keep their pin. A test that ten tasks building at once each get
   their full ~32 jobs.
3. `CLAUDE.md`: every place that says 60 jobs / GitHub Team for this organization (sections 2 and 5; search for "60"
   and "Team") says 500 / Enterprise since 10 Dec 2026. Keep the history short ("was Team 60 from 1 Dec").
4. Lane runs while building; one `[full run]`; then `python3 tools/ci_status.py --claim --no-version`, merge `main`
   once, a green catch-up, `--check`, fast-forward `main`, `--unclaim` (CLAUDE.md section 2). In the report: the
   first run's precheck "Width" line with 500.

## Done when

- [ ] `SLOTS` 500, widths and tests as above; `python3 tools/ci_precheck.py` clean on the branch
- [ ] CLAUDE.md says 500 / Enterprise everywhere it named 60 / Team for this organization
- [ ] the GitHub run green, merged to `main` (no version), unclaimed
- [ ] Report below filled in (the Width line seen, how many runs)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, Sonnet, 10 Dec 2026

**What changed:** `ci_precheck.SLOTS` 60 -> 500, `WIP_MAX` 24 -> 64 (twice a full run's ~32 jobs, so a building run is never held), `WIP_MIN` and the two reserves (16 / 6) kept. Width test is now the 500 table (1 / 3 / 6 / 10 / 20 runs -> 64 / 64 / 64 / 49-48 / 24 jobs) plus a test that 10 building tasks each get >= 32 jobs. CLAUDE.md: 60 / Team -> 500 / Enterprise (sections 2 and 5). No version, no app code.

**Tested and measured:** `tests/test_ci_tools.py` 129 passed locally. First lane run's precheck "Width" line: "work in progress: 64 jobs at once"; helper sweep line: "reserve 6 (no claim) -> 493 of 500 slots free" (quiet, reads right). Runs: 1 lane, 2 full (first red in real-app `lessons` Ctrl+Z test, unrelated - 38/38 locally, green on the second), 1 catch-up merge (docs only, no run of its own), main run green (docs mode, published). Full run took 33 min on 30 jobs.

**Open points / follow-up tasks:** the lessons undo test (`ui_test_lesson_independent.py`) failed once on GitHub, passed locally and on rerun - a flake to watch. Layout changes are 0583a-d.
