# 0909 – The precheck is too slow: it reaches its 10 minutes and stops the merge train

**Found by:** lead, 25 Dec 2026, 23:30 Amsterdam · **Who:** worker · **Model:** Opus · effort High (merge and release tooling) · **Status:** open – can start, **before other tasks**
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
