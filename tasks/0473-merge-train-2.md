# 0473 – Merge train 2: the green wave tasks merge in batches

**Who:** worker · **Status:** done – nothing to merge: batch 1's tasks merged through their own sessions (2 Dec, see the report) · **Branch:** one
integration branch per batch, `train/0473-batch-1`, `-2` …
**Started by:** lead, 2 Dec 2026 morning (status check: ~9 tasks of the 1 Dec wave green or nearly, each waiting for
the one-at-a-time claim; owner picked a train after 0470) · **Model:** Opus · effort High
**Area, Not, Do, Done when:** **exactly as `tasks/0464-merge-train.md`** (read its "Area", "Not", "Do" points 3–6 and
"Done when"; its report has the timings and what went wrong). Only the differences are below.

## Differences from 0464

1. **Order.** 0459 holds the claim now (0.2.318). **0470 (CI: 60 job slots, no version) merges next on its own** –
   its session claims again. Check with `git merge-base --is-ancestor origin/task/0470-ci-team-60-slots origin/main`.
   Until both have merged: build batch 1 locally, push nothing to `main`, take no claim. Merge `origin/main` into your
   batch after they merged.
2. **Who is in** (2 Dec 08:xx; a task joins only when its newest `[full run]` is green on its branch's newest code
   commit **and** its report says it is finished – always take the branch's newest head):
   - green + report: **0449** `task/0449-client-view-4` (46790200169) · **0409** `claude/affectionate-turing-nnsn4y`
     (46816798610) · **0448** `task/0448-start-setup-still` (46780306364) · **0435** `claude/relaxed-bell-43d4pz`
     (46775394570) · **0424** `claude/gracious-faraday-i2ghtu` (46769420736)
   - run still going: **0445** `claude/eloquent-johnson-gkfmfw` (46808817139)
   - green, report missing: **0469** `claude/intelligent-allen-dbezjd` (46778073359)
   - not ready (their sessions were nudged): **0463** `claude/modest-galileo-scf3mk` (lane runs only, no report) ·
     **0447** `claude/wizardly-clarke-x8hfag` (red 46776155107, work in progress)
   Tasks of the wave that finish later join a later batch the same way.
3. **Lead's grouping (real merges decide):** file overlaps among them (without `tasks/`, `docs/`, TASKS.md, CHANGELOG):
   **0449 ↔ 0445** `tools/ci_check_pccheck.py` – both raise `MIN_LINES_FULL` 179 → 180: in one batch set it to **181**
   (the only edited-line exception: a count both raise by one is summed) + `pccheck/checks.py` / `core/functions.py`
   (additive); **0449 ↔ 0463** `blender/project_name.py` (different functions – git settles it, or 0463 goes later);
   **0449 ↔ 0459** `ui_top.py` (0459 merges first – merge `main` into 0449's line only if git settles it; else 0449
   leaves the batch with a paste line); **0449 ↔ 0447** `ui_topbar.py` (additive).
   - **Batch 1:** 0449, 0409, 0448, 0435, 0424 (+ 0445 if green by then)
   - **Batch 2:** 0445 (if not in 1), 0469, 0463, 0447 – whichever are ready; others in batch 3.
   ≤ 8 tasks a batch.
4. **Width:** after 0470 a run gets more of the organization's 60 job slots – note each batch's run minutes in the report.
5. **Done tasks:** row → Done table with "merged in 0.2.NN (train 0473, batch N)"; a line `**Merged by 0473 in 0.2.NN
   (batch N).**` at the top of each task's report. Tasks with a "point after the merge" (0470-style width lines, owner's
   checks) keep them – name them in your report.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 2 Dec 2026 09:55–13:30 Amsterdam. No subagents.

**State: nothing merged by the train yet – every task of batch 1 merged (or is merging) through its own session.**

| Task | How it reached / reaches `main` |
| --- | --- |
| 0448, 0435 | own sessions, before I started (0.2.319, 0.2.320) |
| 0409 | own session (held the claim at my start), 0.2.321 |
| 0424 | own session claimed 10:36 (0.2.322), lost it at 11:41 (taken over by 0471, no version); will claim again |
| 0445 | own session, 12:10–13:23, 0.2.322 |
| 0449 | own session claimed 0.2.323 at 13:24 |
| 0470 | **not merged** – its session has not pushed since 03:53 (green run 46802984465 on 6b2f4351; head e6c18878 = a merge of `main` with no run); it never claimed |

**Batch 1 as built** (`train/0473-batch-1`, 2ff035b3 = main f8c5f3f3 + 0449 eb848827 + 0424 efe9a866 + 0445 f83a13b7):
the only conflict was `MIN_LINES_FULL` (main 181, each task +1 → 183). Local: precheck OK, 177 tests passed
(client view 4, queue words, lifting zones app, functions, compat fields, PC check, workspaces, project name, tour
versions). **Full run 46846465955 green: 33.3 min start to end, 30 jobs, 405 job-minutes** (all jobs at once – the
60-slot account had room). I did not claim: the brief puts 0470 first, and while I waited for it 0424, 0445 and 0449
claimed on their own. The branch is not needed any more (it can be deleted).

**Batch 2 – not ready (sessions idle since the night, 13:30):**
- 0469 `claude/intelligent-allen-dbezjd`: green 46778073359, **report empty**.
- 0463 `claude/modest-galileo-scf3mk`: lane runs only (46775099126), **no `[full run]`, report empty**.
- 0447 `claude/wizardly-clarke-x8hfag`: red 46776155107, work in progress.

**Learned:** the train only helps when the waiting sessions are told not to claim (0464's "Running beside it"); this
time the nudged sessions claimed one by one as soon as the claim was free, so the batch was never needed. A train
waiting behind another task (here 0470) loses its batch to them.

