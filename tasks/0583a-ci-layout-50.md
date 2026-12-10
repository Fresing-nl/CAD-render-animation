# 0583a – The new test layout on `main`: ~50 short jobs, pytest-xdist, every run at full width (~16 min)

**Who:** worker · **Status:** running (10 Dec) · **Branch:** `task/0583a-ci-layout`
**Started by:** lead, 10 Dec 2026 (owner's 0583 picks 10 Dec: all ★ – layout A now, then cut the long tests and go to
**at least ~125 jobs**; extra runner minutes yes; Windows prepares while the build runs; helper runs removed) ·
**Model:** Opus · effort High
**Area (Quality & delivery lane, CI):** `.github/workflows/tests.yml`, `tools/ci_precheck.py`, `tools/ci_groups.py`, new
`tools/ci_layout.py` + `tools/ci_layout_times.json` + `tools/ci_shard.py`, `tools/ci_status.py`, `tools/ci_real_app.py`,
`tools/ci_pccheck_lines.py`, `tools/ci_check_pccheck.py`, `tools/ci_windows_install.ps1`, `tools/ci_helper.py` (out),
`tools/ci_usage.py` (docstring), `tools/requirements-dev.txt` (`pytest-xdist`), `fresing_render/pccheck/tour.py`
(`FRESING_TOUR_SETS`, 3 lines), `tests/test_ci_tools.py`, CLAUDE.md sections 2 and 5.
**Not:** cutting the long single tests (0583c pytest, 0583d real app); the target of ~125 jobs (0583d); a new merge
process (study 0584 – not picked yet: keep the claim, catch-up, lane, docs, reuse and stale modes working as they do).
**Running beside it:** 0583b (a tour stop), 0583c (pytest test files) – no shared files; app tasks.

## Goal

A full run and a merge run take **~16 min instead of ~30**, at about the same runner minutes, from study 0583's layout
A (53 jobs measured in its trial 1, run 48462281670). The planner works by a target length per job, so 0583d only has
to lower the target once the long tests are cut.

## Start from the study

Read `tasks/0583-study-ci-500-jobs.md` sections 2–6 and its branch `task/0583-study-ci-500-jobs` (the prototype:
`tools/ci_layout.py`, `ci_shard.py`, `ci_layout_times.json`, `ci_real_app.py --pcc`, `pccheck/tour.py`'s
`FRESING_TOUR_SETS`, `ci_windows_install.ps1` parts u / i / p / b, `.github/workflows/trial-0583.yml`). Take what fits
into `tests.yml` itself; the trial workflow stays on the study branch. The prototype has no precheck modes, verdict,
release chain or helper – those are this task's work.

## Do

1. **The planner in the precheck:** `ci_precheck.py` plans the run with `ci_layout` (target 12 min to start; a
   constant `TARGET_MIN` with a comment that 0583d lowers it): pytest files packed into pieces, a file longer than the
   target cut by test (`ci_shard.py`), real-app tests packed into jobs, the PC check Full / Heavy and the test tour
   cut into pieces of lines (each piece builds only the tour sets its stops use), Windows parts u / i / p1…pN / b1….
   **Lane and catch-up plans** (`ci_groups.lane_plan` / `catchup_plan`) come out as pieces of the same planner (only
   their files / tests / lines). Docs / reuse / stale unchanged.
2. **pytest-xdist:** `-n 4 --dist loadfile` in the pytest pieces, after **one branch run of every piece with it**
   (the study tried 2 of 10 groups); a file that fails under xdist and not without stays plain, with a reason in a
   list next to the planner. Pack pieces by xdist minutes (the study: ~2.5× per job).
3. **Width:** `SLOTS = 500` (0583s), `MERGE_RESERVE` = one merge run of the layout + `main`'s chain of single jobs,
   `IDLE_RESERVE` 30; **a work-in-progress run gets all its jobs** when that many are free beyond the reserve, else
   what is free (at least 10) – `share()` counts busy slots (as the sweep does) instead of dividing by runs.
4. **Checks that every test still runs:** the precheck fails when the pieces together do not name every test file,
   every real-app test, **every PC-check Full and Heavy line** and every tour stop (this replaces the halves of
   `ci_pccheck_lines.py` and `MIN_LINES_FULL`'s role in the plan – keep `MIN_LINES_*` as the lower bound of lines
   that exist); each real-app piece's minimum checks = its own lines / tests.
5. **Windows:** prepares while the build runs (plan, checkout, Python, the Blender zip from the cache, then waits for
   the build job and fetches its artifacts) – every part tests **the one zip that is released**. Parts u / i / p / b
   from the prototype; the p pieces run every Full line not in `WINDOWS_SKIPS`. **Independent review** of the
   PowerShell before `main` (a subagent that did not write it; CLAUDE.md section 6).
6. **Helper runs out:** the twin step in every test job, the sweep in precheck and verdict, `tools/ci_helper.py`, their
   tests; keep a note in CLAUDE.md section 5 that they existed until 0583a.
7. **Set-up per job:** drop the real-app jobs' 473 MB pip cache (only `markdown` – install it plainly or keep it in the
   cached venv); timeouts 20 min (was 40; `TIMEOUT_MIN`).
8. **Times:** `ci_status.py --record` writes the per-file / per-test / per-line times the planner reads
   (`ci_layout_times.json`); the SLOW flag goes by the plan's minutes for that piece, not by a job name.
9. **The verdict** lists every piece; a re-run of one failed piece is enough (say how in CLAUDE.md section 5).
10. **Measure:** the branch's `[full run]` at full width with 500 slots: wall time, the five longest jobs, runner
    minutes, queue wait; and one catch-up. Then `gh api rate_limit` from one job (Enterprise: 15,000 an hour?).
11. **CLAUDE.md** sections 2 and 5: the new modes table / job table, run times, "Width", how to read a failed piece,
    how to re-run one, what replaced the halves and the helper runs. Keep it short.

## Done when

- [ ] full run on the branch ~16 min at full width (measured, run id in the report); catch-up and lane runs work; docs
      / reuse / stale unchanged; `main`'s first run after the fast-forward releases as before
- [ ] every test file, real-app test, Full / Heavy line and tour stop is in exactly one piece (the precheck says so)
- [ ] pytest-xdist on for every piece that passed with it; the list of files kept plain
- [ ] Windows prepares while the build runs and tests the released zip; PowerShell reviewed independently
- [ ] helper runs gone; timeouts 20 min; real-app pip cache gone
- [ ] `tests/test_ci_tools.py` covers the planner, the cover check, the width; CLAUDE.md updated
- [ ] report: numbers before / after, runs needed, subagents used; branch `task/0583-study-ci-500-jobs` named for the
      owner to delete

---

## Design

- `tools/ci_layout.py` = the planner (no GitHub, no Blender): `plan(target, times, lt, pick, …)` → matrices `pytest`,
  `demo`, `realapp`, `windows` + `jobs` (kind, name, minutes). Bins packed longest-first into the lightest, as few as
  keep each ≤ `TARGET_MIN`; `cover_problems(plan)` = every test file / real-app test / Full + Heavy line / tour stop in
  exactly one piece. Times: `tools/ci_times.json` (pytest files) + `tools/ci_layout_times.json` (real-app tests, PC-check
  lines Linux / Windows, single long pytest tests), both written by `ci_status.py --record`.
- `tools/ci_groups.py`: lane / catch-up decide *what* (files → tests) and call `ci_layout.plan(pick=…)` for the pieces.
- `tools/ci_precheck.py`: cover check, width (`SLOTS` 500, `busy_slots`, `share`), job list + `PLAN_MINUTES`.
- `tools/ci_real_app.py --only <tests> --pcc <JSON pieces>`; a PC-check / tour piece sets `FRESING_PCCHECK_ONLY` and
  `FRESING_TOUR_SETS` (`pccheck/tour.py` → `tour.build_all(only=)`).
- Windows: `ci_windows_install.ps1 -Part u|i|p|b -PcCheckOnly <ids>`; the job `needs: precheck`, prepares, then
  `tools/ci_wait_build.py` waits for the build job, then the artifacts.
- `tools/ci_shard.py` (pytest plugin, `FR_SHARDS`): one piece of a long file. pytest-xdist `-n 4 --dist loadfile`.
- Helper runs (`tools/ci_helper.py`, twin steps, sweeps) removed.
- Subagents: one independent reviewer of the PowerShell / Windows job (read-only).

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Open points / follow-up tasks:**
