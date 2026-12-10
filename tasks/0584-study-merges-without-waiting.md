# 0584 – Study: merges without waiting – the claim taken by itself, merges in batches, the version set at merge time (findings + prototype)

**Who:** worker · **Status:** done – findings · **Branch:** `task/0584-study-merges-without-waiting`
**Started by:** lead, 10 Dec 2026 03:3x (owner: GitHub Team → Enterprise Cloud on 10 Dec, 500 jobs at once; research
overnight, the lead compares 0583 / 0584 / 0585 in the morning) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0584-study-merges-without-waiting.md`, `tasks/0584/` and
this task's TASKS.md row, each `[skip ci]`. Prototype scripts on the branch only. No version, no claim, no merge, **no
repository setting changed** (rulesets / merge queue are the owner's – propose them).
**Not:** the test-job layout (that is 0583); the app's code.
**Running beside it:** 0583 (CI for 500 jobs) and 0585 (many small tasks at once) – findings only, no shared files.

## The owner's words (10 Dec 03:0x – 03:22)

> "Spread each task much wider and do many small jobs." · "Split the jobs, start jobs quickly. And use the 500 jobs as
> quickly as possible."

More, smaller tasks only pay off if a merge stops being the narrow door. Today every task merges alone.

## Facts the lead found (10 Dec 03:1x)

- **The claim, 5 → 9 Dec (git log of `tasks/MERGING.md` on `main`):** 72 merges in 111 h; the claim held a median
  **41 min** (p25 38, p75 52); **free for 31.6 h** of the 111, mostly in long gaps (71, 164, 303, 511, 679 min – nights
  and mornings: green sessions waited for the owner to paste a claim line). Ceiling at 41 min ≈ 33 merges a day; done ≈
  15 a day.
- The flow (CLAUDE.md section 2: "ONE `[full run]` per task", "Catch-up runs", "One merge at a time"; section 7): build
  with lane runs → one `[full run]` green at G → `ci_status.py --claim` → merge `main`, raise the version (`__init__.py`
  + manifest), CHANGELOG heading, function-list `changed=` / PC-check versions, `MIN_LINES_FULL` → catch-up run → push
  to `main` → release jobs → `--unclaim`. A take-over after 45 min of a quiet claim. Merge trains (0464, 0473 lesson:
  they only help when the waiting sessions are told not to claim).
- **GitHub's merge queue** is available for **public repositories owned by an organization** (so already on Team);
  it needs pull requests and required checks, and groups several PRs into one test run.
- After the upgrade (500 jobs) and 0583's split, the merge run may drop from ~28–34 min to ~12–15 min (0583 measures it).

## Do

1. **Where a merge's 41 min go:** from 15–20 recent merges (git log times of claim → merge push → release → free, and
   their runs): waiting for the catch-up's slots, the catch-up itself, the release jobs, the report push, the human /
   session gaps. Which parts shrink with 500 jobs, which with 0583's split, which with neither.
2. **The idle hours:** why green tasks sat unclaimed (read the TASKS.md rows / reports of the merges after the five
   long gaps). Design **a claim taken by itself**: e.g. the session, once its `[full run]` is green, polls and claims
   when free (what keeps it alive – a web session stops when idle?), or a workflow on `main` that hands the claim to the
   next green branch in a queue file. What can a web session really do unattended? Say what you tested.
3. **Batches:** (a) GitHub's merge queue with PRs (what our version / CHANGELOG / function-list / `MIN_LINES_FULL`
   edits do to a group – they conflict today; how to make them merge-free: version and CHANGELOG written by a job on
   `main` after the merge, CHANGELOG fragments per task, …); (b) our own train (0464) made automatic. For each: the
   merges per day at a 30 min and a 15 min merge run, what a red batch costs (bisect / drop one), what changes for
   workers and for CLAUDE.md, risks to "`main` is always tested".
4. **The catch-up's scope:** can a task whose `[full run]` is green and whose merge with `main` has no conflicts merge
   on a smaller run (only the jobs the other merged tasks' files touch)? What would it miss? Numbers from the last 72
   merges: how often did a catch-up go red when the `[full run]` was green?
5. **Prototype** on your branch: the pieces the best route needs (a queue file + `ci_status.py --queue`, a fragment
   CHANGELOG + the release script reading it, or a merge-queue workflow), with pytest tests, run locally.
6. A recommended route in steps (what can start right after the upgrade, what after 0583), proposed build tasks (file
   sets, model · effort, order) and **"Choices for the owner"** (≤ 4 questions, a ★ recommendation each) – including
   the repository settings he would have to switch on.

## Done when

- [x] the report: In short (numbers first), where a merge's time goes, the idle-hours cause, the routes compared
      (merges / day at 30 and 15 min runs, risks), the catch-up scope numbers, the prototype, proposed build tasks,
      Choices for the owner, "For the lead"; scripts + results in `tasks/0584/`
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`); the branch keeps the prototype

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker), 10 Dec 2026, 03:4x–04:4x Amsterdam. No subagents (one web reader:
docs.github.com is not reachable from a web session, so the GitHub merge-queue facts below are **from knowledge, not
checked at the source** – marked "(not checked)"). Findings only: no claim, no version, no merge, no setting changed.

### In short

- **72 merges in 111 h = 15.6 a day.** I analysed the 70 with a full record (5 Dec 00:02 → 9 Dec 17:32): the claim is
  held a median **40.5 min** (p25 38, p75 48). Of that, **87 % is the merge run itself** (median 35.5 min); merging
  main + version edits + push 1.6 min, green → fast-forward 0.8 min. The release jobs (6 min) run *after* the unclaim.
- **The merge run is a full run, not a catch-up – in 68 of 70 merges** (and it would be even without conflicts:
  section 4). Why (80 merge runs): **a conflict settled by
  hand 40** (the files: `ci_check_pccheck.py` 25, `ci_real_app.py` 22, `__init__.py` 12, `tour.py` 11, manifest 6,
  `lock.py` 4 …), main brought a core shared file 16 (`__init__.py` beyond its version line 13, `handlers.py` 9,
  `props.py` 7, `animation.py` 7), code changed beyond the merge 12, `[full run]` in the message 3, no run on G 3; a real
  catch-up 2. So the "catch-up" of CLAUDE.md section 2 almost never happens.
- **No job waited for a runner** in any merge run (median 0.0 min, max 0.1): the merge path already ran every job at
  once with 60 slots. **500 jobs do not shorten a merge; 0583's split does** (the run = its slowest job: PC check 26,
  pytest 1 25, machines 25, Windows A 24 min median). Even a true catch-up runs the PC check and the tour (both halves,
  task 0386), so it cannot be shorter than the PC check job (~26 min today).
- **The idle hours:** the claim was free 31.5 h of the 111. **17.2 h of it a task with a green `[full run]` was
  waiting** – its session had ended its turn and nobody told it the door was free; 14.4 h no task was green. Another
  **14.7 h the claim was held by 14 sessions that then lost it** (45-min take-over: a red merge run, a re-run, a verdict
  gap). A green task waited a median **148 min** (p90 635) from green to claim – 346 task-hours in all; up to 10 tasks
  green at once.
- **Red merge runs: 8 of 70 (11 %)** after a green `[full run]`: 4 real meetings with main's code (0481a, 0563, 0523,
  0480d), 1 count settled wrongly by hand (0506), 3 runner faults / limits (0513, 0480e, 0520).
- **A merge driver settles the counts:** on the real merges, git left 96 conflicts in the six "everybody appends" files;
  the prototype driver gives the sessions' own result in **94** (19 of them with the two sides in the other order),
  in 1 it keeps the proven number where the session typed a wrong one by hand (0506 – that red run would not have
  happened), in 1 the session had also moved a test to another group by hand. It left no conflict.
- **Recommended route** (details below): **now** – counts merged by the driver + the claim taken by itself (no
  setting, no PR); **after 0583** – **our own merge train run by GitHub** (the version, CHANGELOG and stamps written at
  merge time by the train; sessions queue and stop). Simulated on the 69 real green times: green → on `main` median
  **189 min today → 74 min** (claimed by itself, today's 36-min run) **→ 38 min** (train of up to 6, 30-min run)
  **→ 19 min** (15-min run). Merges a day with a full queue: 32 → 141 → 254.

### 1. Where a merge's 41 min go (70 merges, 5–9 Dec; `analysis/seg.py`, `analysis/jobs.py`, `data/segments.json`)

| Piece | Median | p75 | Share of the hold | Shrinks with 500 jobs | with 0583's split | with neither |
| --- | --- | --- | --- | --- | --- | --- |
| claim → push of the merge (merge `main`, settle conflicts, version, CHANGELOG, stamps, counts) | 1.6 min | 2.3 | 4 % | – | – | the train does it (0 for the session) |
| the merge run (first push → last green; 61 green first time: 35.9) | 36.5 min | 38.1 | 87 % | **no** (job wait already 0.0) | **yes** – it is its slowest job (34.8 median) | a smaller run: rarely possible (section 4) |
| … of it: waiting for runners | 0.0 | 0.1 | 0 % | – | – | – |
| … of it: a red merge run and its fix (8 merges: hold 77 min median vs 39) | | | ~9 % of all hold time | no | shorter | the driver (1 of 8), fewer hand edits |
| green → fast-forward | 0.8 min | 2.1 | 9 % (long tails: sessions away) | – | – | the train (0) |
| release jobs (after the unclaim, not in the hold) | 6.0 min (release published 3.2 min after the push) | 6.7 | – | – | – | – |

Not in the 70: 14 claims taken over (14.7 h held, no merge), merges whose "free" line was written by the next claim
and 2 "no version" claims (~12 h). **Ceiling** at 41 min: 35 merges a day; done 15.6.

### 2. The idle hours (`analysis/idle.py`, `data/green_wait.json`)

| | hours of 111 |
| --- | --- |
| claim held, by the 70 merges analysed | 52.4 |
| claim held by a session that lost it later (14 take-overs) | 14.7 |
| claim held, other (merges freed by the next claim, no-version claims) | 12.4 |
| **claim free while ≥ 1 task had a green `[full run]`** | **17.2** |
| claim free, no task green | 14.4 |

The long gaps (UTC): 5 Dec 07:34–16:05 (511 min, nobody green), 6 Dec 11:27–22:46 (679 min – **0526 green since
01:03**), 9 Dec 04:40–09:43 (302 min – **0575 green since 8 Dec 13:38, 0563 since 8 Dec 00:18**). The reports say the
same: "waited ~35 h for the version claim" (0563), "tried every 10 min, as the owner asked" (0481a), "~4–7 h behind
other tasks" (six reports). **Cause:** CLAUDE.md lets a session end its turn while the claim is held ("try again
about every 15 min") – but a web session does nothing between turns, so "every 15 min" means the owner pasting a line.
When the claim frees at night, nobody is there; in the day the first session the owner nudges wins, not the oldest.

**What a web session can do unattended** (what I tested in this session):
- A **background command** (Bash `run_in_background`, at most 2 h) **wakes the session when it ends** – seen here four
  times (the replay and the driver check were moved to the background and the session was told when they ended). So
  `merge_train.py --claim-when-free --minutes 110` as a background command claims the moment the door is free and
  wakes the session to merge. Not tested: whether the container stays up 2 h with no turn running (the environment
  reclaims idle containers – how long it waits is not documented to the session).
- `send_later` (the session schedules a message to itself, "survives container restarts") is the sturdier wake-up:
  every 15 min "try the claim". **Not tested** (a test needs the turn to end); it also puts a one-time scheduled task in
  the owner's list each time.
- Neither keeps a session awake for days, and every wake costs usage. **Only a job on GitHub works while every session
  sleeps** – route B.

### 3. Routes compared (`simulate.py` on the 69 real green times; red rates measured: 5/70 real, 3/70 runner faults)

| Route | Run L | Merges a day (queue never empty) | 5–9 Dec: green → `main`, median / p90 | twice the tasks | 4× the tasks |
| --- | --- | --- | --- | --- | --- |
| today (measured) | 36 | (35 ceiling) | 189 min (148 wait + 41 hold) / ~680 | – | – |
| A single, claimed by itself | 36 | 32 | 74 / 159 | 212 / 477 | 544 / 1256 |
| A single, claimed by itself | 30 | 38 | 56 / 117 | 144 / 274 | 347 / 851 |
| A single, claimed by itself | 15 | 68 | 19 / 49 | 33 / 69 | 94 / 197 |
| B/C batches of up to 3 | 30 | 91 | 38 / 82 | 54 / 111 | 70 / 188 |
| B/C batches of up to 6 | 30 | 141 | 38 / 84 | 54 / 121 | 64 / 164 |
| B/C batches of up to 6 | 15 | 254 | 19 / 38 | 24 / 48 | 32 / 60 |

(Simulated: a red task goes back for 90 min; a red batch – the failing test's files name the culprit 4 times in 5,
else the batch is split in halves; a runner fault costs one re-run of the job. "Twice the tasks" = the same green times
squeezed into half the time.) **Single merges are enough for today's 15/day once nobody waits awake; the owner's "many
small tasks" (2–4×) need batches.**

**(a) GitHub's merge queue** (not checked): needs pull requests, a ruleset "Require merge queue" on `main` with a
required check, and `tests.yml` on the `merge_group` event; it tests main + the PRs ahead, merges what it tested, and on a
red group drops the failing PR and re-tests the rest. What it means here:
- **Every PR conflicts today**: each raises the version, writes a CHANGELOG heading and raises `MIN_LINES_FULL` /
  `MIN_CHECKS` (40 of 70 merges had such a conflict). GitHub runs no custom merge driver, so the queue would refuse
  most PRs. Prerequisite: versions out of the branches (below) **and** counts that are worked out, not typed.
- **It cannot write the version**: the tested group has no version of its own → the version must be stamped after the
  merge (a bot commit on `main` – a tree nobody tested, and our reuse release needs the tested tree) or at build time
  from the tag (the precheck, the tour / function `since=` checks and the update listing all read it from the files
  today).
- **A ruleset blocks direct pushes to `main`**: the claim file, report pushes, the lead's `[skip ci]` edits. A bypass
  for the owner's role is a bypass for every session (they push as him). Lane / docs / reuse logic would have to learn
  `merge_group` refs (`gh-readonly-queue/main/…`).
- Plus: GitHub's own UI and bisect; no secret to keep.

**(b) Our own train, run by GitHub (recommended):** a workflow (`tasks/0584/merge-train.yml.draft`) takes the queue
(`tasks/QUEUE.md`), merges up to K green branches onto `main` with the counts driver, **writes the version, the
CHANGELOG from fragments and the `since="next"` stamps into the batch commit**, pushes `train/<version>`, and on green
fast-forwards `main` (a reuse run publishes as today). So `main` stays exactly the tested tree, and our reuse / catch-up
/ docs modes keep working. Needs a token that can start runs (a push with the workflow's own `GITHUB_TOKEN` starts no
other workflow – not checked, from knowledge): a GitHub App or a fine-grained token as a secret. On red:
`after_red` sends back the task whose files the failing tests name, else halves. 0464 did this by hand (6 batches,
~3 h each – mostly waiting for other tasks' claims); 0473 showed it fails while sessions still claim alone – here the
sessions never claim.

**Risks to "`main` is always tested":** B – none new (main only moves to a commit with a green run; the version is in
the tested tree). C – the version / CHANGELOG commit after the merge is untested unless built in at release. A
(claim by itself) – none.

**What changes for workers:** A – after the green `[full run]`: `merge_train.py --claim-when-free` (background), then
merge as today. B – after the green `[full run]`: write `changes/NNNN.md` and `since="next"`, `merge_train.py --queue`,
report push, **end the turn**; no claim, no version, no catch-up, no "WAITING FOR YOU" for a merge. A task that comes
back (conflict / red) gets a line in the queue's notes and is restarted by the lead's status check. CLAUDE.md section 2
("One merge at a time", "Take the version number last", the claim's rules) and section 7 shrink to a few lines.

### 4. The catch-up's scope

- Today a merge runs full 68 times in 70; the 2 real catch-ups took 33–35 min (the PC check and the tour always run).
- **Even without any conflict it would have been full.** Replay (`analysis/replay.py`: today's catch-up planner on
  each real merge's green commit G and the `main` it merged; `data/replay.json`): of 68 merges, **65 would have run full even if the merge had needed no hand edit** (65 of them because `main` brought a core shared file), 3 would have been a catch-up (0480b 7 jobs, 0514 18 jobs, 0560 6 jobs). Between a task's green
  `[full run]` and its merge, `main` had moved by a median **9 merges / 172 files** – the hours of waiting – and
  among them nearly always a core shared file (`animation.py`, `props.py`, `__init__.py`, `handlers.py`).
- **Per task** (all 68): **37 edit a core shared file for real**, 22 only add to `__init__.py` / `props.py` / `ui.py`,
  9 touch none. So a batch of 3–6 tasks contains a real core edit almost always (1 − 0.45^k: 91 % at 3, 99 % at 6):
  **a batch's merge run is a full run**, and a single merge's would be too unless it follows `main` within minutes.
- **Red merge runs vs. scope:** the 4 real meetings with `main` were in a test of the branch's own file meeting main's
  new test (0481a: `test_joint_arrows_blender.py`, `test_workspaces_independent.py`), a limit both sides filled (0563:
  the Client view's allow-list; 0523: the tour's 150-stop cap, `test_tour.py`) and two tasks' tests landing in one
  pytest process (0480d: `test_video.py` + `test_email_clip.py`). A full run catches all four; a lane-style scope would
  have caught the first three (they name the conflicting files) but not the fourth (it depends on the grouping).
- **Answer:** do not build a smaller merge run. With 500 jobs a full run costs only its length, and 0583's split brings
  that length down for every merge alike. Worth keeping from the catch-up: nothing extra to build; the `catchup` mode
  can stay for the rare quick merge. What makes merges cheap is (1) no hand edits at merge time (the driver, the
  version written by the train), (2) several tasks per full run.

### 5. Prototype (branch `task/0584-study-merges-without-waiting`)

- `tools/merge_train.py` – the queue (`tasks/QUEUE.md`: `--queue`, `--queued`, `enqueue` / `dequeue`); the counts merge
  driver (`--merge-driver %O %A %B`, `merge_files` / `merge_lines` / `merge_text`: two raises of one count add up, two
  insertions at one place both kept, version lines → the higher; `recount` fixes git's silent "240 → 241 on both sides
  = 241"); `set_version`, `stamp_next` (`since="next"`), `changelog_section` / `add_changelog` from `changes/<task>.md`;
  `build` (a batch on a local git: merges in order, hands back conflicts, writes version / stamps / CHANGELOG);
  `after_red`; `claim_when_free` (today's claim, taken in queue order, `--claim-when-free`).
- `tests/test_merge_train.py` – 19 tests, run locally (1.3 s): queue, driver cases (counts, dict entries, version lines,
  real conflicts stay), a 4-branch batch in a temp repo (counts 240 → 242, version, stamps, CHANGELOG, a conflicting
  task handed back), red batch, claim-when-free (waits, gives up, lets the older queued task go first).
- `tasks/0584/driver_check.py` + `driver_check.txt` – the driver on the 68 real merges (numbers above).
- `tasks/0584/simulate.py` – the route table; `tasks/0584/merge-train.yml.draft` – the train workflow (not active).
- Found on the way: **git merges two equal raises silently** – two tasks that both raise `MIN_LINES_FULL` 240 → 241
  merge to 241 with no conflict (today too: the floor quietly stays one too low). The driver's `recount` adds them.

### 6. Recommended route and build tasks

1. **Right after the upgrade (no setting, no PR):**
   - **0584a – counts settle themselves** (Quality lane; the driver from `tools/merge_train.py`,
     `tools/web_setup.sh` / `ci_status.py --claim` install it in the session's `.git/config` + `.git/info/attributes`;
     tests). **Sonnet · Medium.** Effect: no hand edits of the count files at merge (40 of 70 merges had them, 1 red run
     in 70 came from one); the merge run stays full (section 4) – the gain is fewer mistakes and minutes, and the
     train needs it.
   - **0584b – the claim taken by itself** (`ci_status.py --claim --when-free` = `claim_when_free`, `tasks/QUEUE.md`
     for the order; CLAUDE.md section 2: once green, queue and keep the claim loop as a background command, never end
     the turn without it). **Opus · Medium.** Effect (simulated): green → main 189 → 74 min.
2. **With / after 0583:**
   - **0584c – the version at merge time** (`since="next"` / `changed="next"` allowed on branches; `changes/NNNN.md`
     fragments; the precheck's version / CHANGELOG / tour-version / function-list checks taught "next"; `release_tools`
     unchanged – it reads the CHANGELOG the merge wrote). **Opus · High.** Needs nothing from the owner.
   - **0584d – the merge train on GitHub** (`.github/workflows/merge-train.yml`, `merge_train.py --step`, a batch's
     catch-up plan over several G's, `after_red`, the token; CLAUDE.md sections 2 and 7 rewritten). **Opus · High.**
     After 0584a + c and 0583. Needs choices 1 + 2.
   - Later, optional: **0584e – counts worked out, not typed** (`MIN_LINES_FULL` = the `@line`s counted, each real-app
     test's minimum in its own script) – removes the driver's job. Sonnet · Medium.
3. Lanes: all in the Quality & delivery lane (CI tools), one after another; 0584a and b can run side by side
   (different files) only if b leaves `ci_precheck.py` alone.

### Choices for the owner

1. **How green tasks reach `main`:** ★ **our own train run by GitHub** (sessions queue and stop; versions per batch) ·
   GitHub's merge queue with pull requests (needs a ruleset on `main`, pull requests, versions out of the branches) ·
   sessions keep merging one by one, but claim by themselves (enough for ~15–30 a day, not for "many small tasks").
2. **The train's key** (only for the train): ★ **a GitHub App "Fresing merge train"** on the organization, this
   repository only, contents + actions write (no expiry, not tied to your login) · a fine-grained personal token
   (expires within a year, acts as you).
3. **Versions:** ★ **one version per train run** (several tasks share it; What's new lists each task's lines) · one
   version per task even in a batch (more versions, same runs).
4. **Start now:** ★ **yes – 0584a + 0584b this week** (no setting changes; they help today's one-at-a-time merges at
   once) · no – wait for the train.

**Owner's answer (10 Dec, in the chat of this task):** "That sounds good" to all four ★ – our own train run by
GitHub, a GitHub App as its key, one version per train run, 0584a + 0584b this week. The lead writes the briefs.

Settings he would switch on: for the train – create the GitHub App (or token) and store it as secret `TRAIN_TOKEN`;
nothing else. For GitHub's merge queue instead – a ruleset on `main` "Require merge queue" + "Require status checks"
(the verdict), allow merge commits, and a bypass for direct pushes.

### For the lead

- The biggest single fact: **"catch-up" merges are full runs 97 % of the time**, and would be even with no conflicts
  (`main` moved ~9 merges meanwhile; 37 of 68 tasks edit a core file). **0583 should plan the merge run as a full run**
  and make that one short; a batch's run is full too.
- 14 take-overs held the door 14.7 h with no merge – a red merge run keeps the claim while its session fixes it. In the
  train a red task simply leaves the batch.
- 0583's numbers for the merge run's length go straight into the table above (the 15-min rows).
- No GitHub run was started by this task except one lane run of the branch (the prototype and its tests).
