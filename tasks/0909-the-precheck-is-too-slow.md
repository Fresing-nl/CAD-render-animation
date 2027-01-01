# 0909 – The precheck is too slow: it reaches its 10 minutes and stops the merge train

**Found by:** lead, 25 Dec 2026, 23:30 Amsterdam · **Who:** worker · **Model:** Opus · effort High (merge and release tooling) · **Status:** done
**Area:** `tools/ci_precheck.py`, `.github/workflows/tests.yml` (the precheck job only), their tests. **Beside it:** 0902 (queued; look at what it changes and stay out of `tools/merge_train.py`)
**No version** (`--no-version`)

## What was seen

- The run of train 0.2.678 (51854713616): the step "Precheck (tools/ci_precheck.py)" ran from 22:10:28 to 22:20:11 UTC and was cut off by `timeout-minutes: 10`, without having printed a line. Everything after it was skipped, the train started the run again; 17 tasks wait behind it.
- Same evening, a branch's precheck (21:58 UTC) was cut off at 615 s; those that passed took 199 – 578 s, most over 220.
- Eight each on 23 and 24 Dec: 84 – 218 s.
- That evening about 10 full runs of some 180 jobs were open at once.

**Likely, not proven:** `open_runs` reads the jobs of every open run one page of 50 at a time, one after the other (`run_jobs`), each page a new `gh` program, a page that fails asked twice more after 3 and 6 s; no call has a time limit. More open runs = slower, so it is worst when most is waiting.

## To do

1. **Measure first:** time per part of the precheck and per call, in the log of every run from now on (one short table), and the number of calls. Say what it really was.
2. **Counting the slots may never stop a run.** It is only used to choose the width: give it a time budget of its own (start: 45 s in all); not ready = go on with what is known, and one line that says so. Every `gh` call gets a time limit.
3. **Fewer and quicker calls:** side by side instead of one after the other; only what the count needs; nothing asked twice in one precheck (`find_proven_run`, `docs_basis`, the census share what they read).
4. **On the merge path** (a train's branch, `main`) nothing slows it that it does not need: these always take every job.
5. What decides pass or fail or the mode (full, catch-up, reuse) stays exactly as it is; proven with recorded answers of tonight's kind: 12 open runs of 180 jobs, slow pages, pages that fail.
6. Goal: under 2 minutes with 12 full runs open, and never over 5.

**Independent tester (yes, merge tooling):** GitHub slow, silent, answering errors, half a page; the mode must be the same as before in every case.
**Done when:** the tests, the numbers before and after, one green `[full run]`, queued. **If the train stands still because of this very fault: the claim path** (CLAUDE.md section 2), allowed for this task.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 25 – 26 Dec 2026, Opus · High (right: merge tooling).

**What it really was.** Mostly not the counting. The old precheck on train 0.2.678's own commit, counting left out, on the
4-core web machine: **460 s, of which 418 s "which tests name the 663 files `main` brought"** – a few regular expressions
per file over ~1,400 test texts. It grows with the files `main` brought and with the number of tests, so it is worst for a
train that waited long. The other checks took ~40 s, one after the other. Counting then costs about a minute (worked out from the answer times, not timed) when asked
one after the other: it came on top and had no limit.

**What changed** (`tools/ci_precheck.py`, `tools/ci_groups.py`; the workflow file did not need a change):
- A test text is searched only when it holds the file's name as a word: that step 393 s → 11 s, the same list.
- The checks that only read the checkout run side by side; a commit that cannot be a catch-up's basis is put aside sooner.
- Questions to GitHub: 12 at the same time, 45 s each at most, none twice; the mode has 150 s in all, the warnings 20 s.
- Counting the slots has 45 s; not ready = sized with what was read, and "Jobs at once" says so. `main`, the train and runs
  started by hand do not count: they take every job.
- The log gets a line per part as soon as it is done; the summary a line **Time** with the number of questions.

**Tested and measured:**

| Precheck step | Before | After |
| --- | --- | --- |
| GitHub, train 0.2.678 (full) | cut off at 583 s, then 541 s | – (the first train after this lands shows it) |
| GitHub, this branch, lane run | – | 41 s (35 questions) |
| GitHub, this branch, `[full run]`, 154 jobs of others running | – | **24 s** (38 questions, slowest 1.7 s) |
| Web machine, train 0.2.678's commit, live GitHub (502 jobs running or waiting) | 460 s + counting | **56 s**, counting 6 s of it |

- The same mode: 8 pushes of 25 Dec replayed against real GitHub: as then, all full. 7 pushes of 23 / 24 Dec, old code
  against new: same mode, run and test plan (5 lane, 1 docs, 1 full).
- 12 open runs of 180 jobs, silent GitHub, slow and failing pages: `tests/test_ci_precheck_0909.py`.
- **Independent tester** (subagent, `tests/test_ci_precheck_0909_breaker.py`, 99 tests): ~4,000 made-up pushes against the
  old code, faults of every kind: no other mode. It found five faults in the time limits and the processes, all mended (the
  worst: a slow answer about the pinned assets pack would have failed a run). One more found while mending: an answer from
  before the wait for a docs run could be taken for a new one.
- 699 tests of the CI tools and the merge train green on the web machine; `[full run]` 51865637565 green (second attempt, see Runs).

**Open points:**
- With GitHub slow **all the time**, the 150 s for the mode can end in "full" where the old code might have found docs or
  catch-up after minutes. That only tests more, never less.
- The wait for a docs run that is still going (up to 6 min) stays: it decides the mode and saves a full run. In that one
  case the precheck can take longer than 5 minutes.
- Runs: one lane run, one `[full run]` with one job run again: real app r56 hung in the checkout's `git fetch` until its
  15-minute limit, before any test began; run again, green.
- For the lead: that checkout hang is not this task's fault and is not mended here. On 25 Dec it also stopped pieces of
  0884b, 0903a and 0883b. A short time limit and a second try on the checkout step would save 15 minutes each time.
