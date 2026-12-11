# 0584b – The claim taken by itself: green tasks queue and merge when the door is free

**Who:** worker · **Status:** done (11 Dec 2026, no version) · **Branch:** `task/0584b-claim-by-itself`
**Started by:** lead, 10 Dec 2026 (owner's 0584 picks, all ★) · **Model:** Opus · effort Medium
**Area (Quality & delivery lane, CI tools – no app code):** `tools/ci_status.py` (`--claim --when-free`),
`tools/merge_train.py` (queue functions added), new `tasks/QUEUE.md`, `tasks/MERGING.md` (its header text),
`tests/test_ci_tools.py` / `tests/test_merge_train.py`, CLAUDE.md section 2 ("One merge at a time").
**Not:** the train, versions at merge time (0584c / d); `ci_precheck.py`; any app file.
**Running beside it (10 Dec 18:4x):** **0583d** (`claude/tender-newton-i1m65m` – `tests.yml`, `tools/ci_status.py`,
`ci_real_app.py`, `ci_check_pccheck.py`, `ci_layout*`, `ci_pccheck_lines.py`, `pccheck/checks.py`, `core/functions.py`,
some `tools/ui_test_*.py`) · **0548** (gear files, `core/functions.py`, `pccheck/checks.py`, `ci_check_pccheck.py`,
`ci_real_app.py`, `ui_test_gear_nodes.py` – waits for the owner's OK on pictures) · **0578** (`surroundings.py`,
`fields.json` – waits for the owner's OK on pictures) · **0525** (Settings: `prefs.py`, `ui_settings.py`) · studies 0592 /
0594 and the prep branches (`tasks/` only on `main`). Whoever merges second merges `main` first.

## Goal

Study 0584: the claim was free 31.5 of 111 h, and **17.2 h of it a green task was waiting** because its session had
ended its turn and nobody told it; a green task waited a median 148 min. With the claim taken in queue order by the
session itself, green → on `main` goes from ~189 to ~74 min (simulated on the real times) – with no setting changed.

## Do

1. From the prototype (branch `task/0584-study-merges-without-waiting`, `claim_when_free`, `enqueue` / `dequeue`,
   `--queue`, `--queued`): `python3 tools/ci_status.py --claim --when-free` – enqueue in `tasks/QUEUE.md`, wait,
   take the claim when it is free **and** no older queued task is still waiting (an older one that gave up or went red
   leaves the queue), then go on with today's merge steps. **Poll at most every 10 minutes** (lesson 0574: polling
   every few seconds ran the session's GitHub API limit out).
2. **Find out first, in a real web session, what keeps the wait alive:** does a background command survive the end of
   the session's turn? If not, the session waits in the foreground (calls of ≤ 10 min, repeated) and the report says
   so plainly. CLAUDE.md section 2 then says exactly one way: "once green: `--claim --when-free`; never end the turn
   while queued".
3. A session that loses the claim (45-min take-over) or goes red after claiming leaves the queue and says so in
   `tasks/MERGING.md`'s log line; a task already queued that gets a new red run is dequeued.
4. Tests (queue order, give-up, older task first, red → out, two sessions racing for the claim in a temp repo).
5. The study's table: after a week the lead compares green → main times; record in the report what to measure.

## Done when

- [ ] a green session queues, waits without the owner, claims in order and merges; tested with two real sessions
- [x] CLAUDE.md section 2 rewritten for it; tests green; lane run, then `[full run]` green
- [x] merged (tools only – no version); report with the wait mechanism found and the numbers to watch

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 11 Dec 2026 (branch `claude/affectionate-hamilton-qlnffd`, `--task 0584b`).

**The wait mechanism found (Do 2):** a background command **does** outlive the end of the session's turn and wakes the
session when it exits. Measured here: a background job started 16:24:17 UTC, I ended the turn, it woke at 16:28:17
after 240 s, waited for the lane run and its exit re-invoked the session with its output. A background command may run
at most 2 hours (`timeout` 7200000). So CLAUDE.md section 2 step 2 now says exactly one way: once the `[full run]` is
green, `--claim --when-free --wait-min 110 …` as a background command, end the turn; exit 0 = claimed (go on at once),
2 = start it again, 1 = out of the queue. Not measured: a background wait of more than a few minutes – whether a container
idle for hours is reclaimed while the command runs. The queue covers that case: a session whose line is not renewed
for 30 min is passed over, and nobody waits behind it.

**What changed:**
- `tools/ci_status.py`: the merge queue `tasks/QUEUE.md` (lines `task NNNN · <branch> · queued … · seen …`, a log
  "Left the queue" of the newest 20 reasons); `--claim --when-free` (`claim_when_free`): queues only with a green newest
  run, renews its line every ~12 min, takes the claim when it is free and every older queued task has stopped waiting
  (red, merged, or not renewed for 30 min – passed over, the reason in the log), the queue line leaves **in the same
  commit** as the claim line; reads `main` by git every 60 s and GitHub's API at most every 10 min (~1 API round per
  9-minute call; lesson 0574); own branch red while queued → out, logged, exit 1. A plain `--claim` now refuses while a
  queued task is still waiting ahead. `--claimed` shows the queue; `--unclaim --why "…"` logs a claim given back unmerged
  (a claim lost by take-over keeps its "took over from …" line in `tasks/MERGING.md`). `push_claim` writes several files
  in one commit.
- The queue code lives in `ci_status.py` beside the claim, not in `merge_train.py` as the brief listed: the claim code
  is there, and the merge driver stays free of the GitHub code. 0584d can import it.
- `CLAUDE.md` section 2 ("One merge at a time" steps 2–3, the turn rule, the expiry text) and the command list;
  `tasks/MERGING.md` header; `tasks/QUEUE.md` is written by the tool on its first use.

**Tested and measured:** `tests/test_claim_queue.py` (10 tests: the file, order, renewal keeps the place, stale / red /
merged passed over with log lines, red → out, only green queues, a plain `--claim` waits, two sessions with their own
clones queueing at the same moment both get a line in push order, the API asked ≤ 4 times in a 9-minute call). Two
older claim tests got the new `push_claim` argument. Locally `test_ci_tools.py` + `test_claim_queue.py` +
`test_merge_driver.py`: 170 passed. GitHub: lane run red once (the CLAUDE.md test before its text was written), then
`[full run]` (run 48825974131): green after re-running its one red piece (real app r14, welds "Cancel stops the
picker" – not touched here; 131 jobs, 19.1 min). Then the merge of `main` (lane run 48865217773, green) and the
fast-forward to `main` (94ad91d4). **4 runs in all.** "Two real sessions": tested with two separate clones against a local origin, and with
this real session through the real queue on `main` for its own merge; no second real web session was started (it would
have cost a whole session for a fake task).

**Numbers to watch (the study's table, after a week – the lead):** per task, green `[full run]` → its commit on `main`
(median; study: 148 min waited, ~189 → ~74 min simulated); hours the claim stood free while the queue was not empty
(study: 17.2 h of 111); queue lines passed over per reason (the log in `tasks/QUEUE.md`: stopped waiting / red / merged);
claims taken by plain `--claim` while the queue held lines (should be 0); `--when-free` sessions that hit the API limit
(should be 0). `git log origin/main -- tasks/QUEUE.md tasks/MERGING.md` holds every event with its time.

**Open points / follow-up tasks:**
- **Measured in this task's own merge:** queued 11 Dec ~19:00 (Amsterdam), first in the queue; the first background
  `--when-free` (110 min) ran its whole time and ended with exit 2, and the session woke up as promised; the second one
  took the claim at 21:03 – **a background wait of ~2 h survived**. Meanwhile 0603, 0617 and 0610 took the claim with
  the old `--claim` (main did not have the queue gate yet): from now on that is refused while a queued task waits.
- A background wait longer than 2 h (several restarts) is not measured; the first real queued waits will show it (a line "passed over:
  its session stopped waiting" while its session was still meant to wait = the container was reclaimed).
- If a session's claim line is taken back (task 0654: two lines at once), its queue line already left: it queues again
  at the back. Rare; 0584d's train replaces this path.
