# 0583c – Cut the long single pytest tests to ≤ ~4 min each (for the ~125-job layout)

**Who:** worker · **Status:** open – can start (beside 0583a: test files only) · **Branch:** `task/0583c-long-pytests`
**Started by:** lead, 10 Dec 2026 (owner's 0583 picks 10 Dec: at least ~125 jobs) · **Model:** Opus · effort Medium
**Area:** the test files below and the test helpers they use (`tests/…`); app code only where a test needs a hook it
does not have (then a version and the usual stamps). **Never** `tools/ci_*`, `tests.yml`, `tests/test_ci_tools.py`
(0583a's).
**Not:** the real-app tests and PC-check lines (0583d); weakening a check, a skip, or a smaller check than today.

## Goal

No single pytest test (with its module / class set-up) takes more than **~4 min** on a GitHub runner, slowest of 3, so
0583d's planner can pack every piece into ~6 min. Every check that runs today still runs.

## The tests (study 0583 section 1, slowest of 3 runs in s)

| Test | s | |
| --- | --- | --- |
| `test_air.py` – the queued render | 631 / 337 / 362 | the app's work per frame dominates (CLAUDE.md 8: a smaller picture saves little) |
| `test_node_sockets.py` | 429 / 281 / 284 | |
| `test_site_projects.py[thor]` | 425 / 434 / 379 | |
| `test_tour.py` – the automatic run + its module build | 321 / 206 / 173 + 261 / 153 / 145 | |
| `test_video_labels.py` | 299 / 207 / 304 | runs in a fresh process (CLAUDE.md 8) |
| `test_idprops.py` | 263 / 145 / 145 | |

First check `tasks/0583/` and `tools/ci_layout_times.json` on the study branch `task/0583-study-ci-500-jobs` for any
other test ≥ 4 min; add it to this list.

## Do

For each: find where the time goes (a profile, written in the report), then the cheapest of:
- **split** one test that checks many things into several independent tests, each with its own (smaller) set-up, so
  a shard plugin can put them in different jobs – a module fixture then runs once per piece, so keep each piece's
  set-up small;
- **share** an expensive set-up the way `tests/demo_made.py` does (made once, handed over) only if 0583a's layout can
  carry it – ask yourself whether that ties the test to one job, and say so in the report;
- **make it faster** without changing what it checks (fewer frames of the same motion where the check reads only
  some, a lighter model the check does not depend on) – say why the check is the same.
Measure before / after on the web machine (4 cores) and on GitHub (the branch's run); both in the report.

Lane runs while building; one `[full run]`; claim (no version unless app code changed); merge (CLAUDE.md section 2).

## Done when

- [ ] every listed test ≤ ~4 min on GitHub (slowest of the branch's runs), the same checks (count of asserts / checks
      before and after in the report)
- [ ] no skip added, no tolerance loosened
- [ ] GitHub green, merged; report with the profile and before / after numbers per test

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Open points / follow-up tasks:**
