# 0584b – The claim taken by itself: green tasks queue and merge when the door is free

**Who:** worker · **Status:** waits – after **0583d** (`tools/ci_status.py`) and **0584a** (`tools/merge_train.py`)
have merged · **Branch:** `task/0584b-claim-by-itself`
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
- [ ] CLAUDE.md section 2 rewritten for it; tests green; lane run, then `[full run]` green
- [ ] merged (tools only – no version); report with the wait mechanism found and the numbers to watch

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Open points / follow-up tasks:**
