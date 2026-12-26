# 0584e – The switch-over to the merge train (lead review of 0584d + the fixes it asks for)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0584e-train-switch-over`
**Started by:** lead, 15 Dec 2026 (the review of `tasks/0584d/SWITCH-OVER-DRAFT.md`) · **Model:** Opus · effort High ·
**Place:** Claude Code on the web, environment CAD-render-animation
**Area (files you own):** `tools/merge_train.py` (the train part, below "task 0584d: the train"),
`.github/workflows/merge-train.yml`, `tools/ci_precheck.py` (`decide_plan` only), `tests/test_merge_train.py`,
`tests/test_merge_train_breaker.py`, the precheck's own test of `decide_plan`, CLAUDE.md (§2 "One merge at a time" and
the places M3 names, §7), `tasks/0584d/SWITCH-OVER-DRAFT.md`
**Not:** app code; the timing tests (0745 – it also takes the steady ones out of `FLAKY`)
**Waits for:** nothing to build; the owner's GitHub App for steps 3 – 5 below

## Lead's review of 0584d (15 Dec 2026, 17:xx) – read from the code, nothing run

**Verdict: the train's design is OK; the switch-over draft is not yet.** The train's safety rules hold on reading: it
lands only with its own claim, writes from `main` as it is now, never sends a task back because GitHub did not answer,
and keeps the claim path as the fallback. The day is right: at 17:1x the queue was empty, the claim free and no task
branch open, so no session is caught between the two ways. Six points must be fixed before the switch.

| # | What | Why | Fix |
|---|---|---|---|
| **M1** | The draft's order is queue (step 2), then report push (step 3) | The queue line on `main` starts the train within seconds; `_ready` takes the branch's head **at that moment**. A report pushed after it stays on the branch: `main` never gets the report, nor the "Done" row | **Report push first, to the task's own branch, then `--queue`, then end the turn.** `green_commit` already walks back over task-list commits. `--queue`'s last line says it: "nothing pushed after this rides along". A test: report push → queue → the landed tree holds the report |
| **M2** | Nobody watches `main`'s own run after a landing | On the claim path the worker does (§7 step 4). 15 Dec: `main`'s run 49572291195 (0720's merge) went red at 16:22 on a timing check, after 0720's report – nobody saw it. With a version that blocks the release; with a real fault the next train goes red for it and sends innocent tasks back | In `step`, before a start: `main`'s newest Tests run red → re-run its failed jobs once; still red → **no new train**, one line in "Left the train" (once, not every 15 min), and `--queued` shows it. Going or no run (task-list commits): look back to the newest commit that has a run, as `_proven_sha` does. The claim path stays open for the fix |
| **M3** | The draft changes only §2's steps and §7 | CLAUDE.md names the claim path elsewhere too (the 0584c bullet, "No installer per task", §3's tools list, §5's command list, §6's tour-set line, "A worker never ends its turn …"), and **73 task files** tell the worker `--claim --when-free` + `--land` | Change those places; and one sentence at the top of "One merge at a time": **"A brief that still says `--claim --when-free` / `stamps.py --land` means the merge train."** No edits in the old briefs |
| **M4** | "A start sentence no longer needs the permission to push to `main`" | `--queue` itself pushes `tasks/TRAIN.md` to `main`, and so does the "running" line; a web session without the permission stops there unseen | The permission stays in every start sentence; §2's example sentence gets the new words (below) |
| **M5** | The workflow's 15-minute timer has never run | 15 Dec 19:38: 0 runs of "Merge train", 5 hours after it came to `main` (14:36) – not even skipped ones. It is the safety net for a missed event | Look again at your start. Still none: find out why (read GitHub's docs on `schedule`), and say in the report what makes it run. Do not switch before one timer run was seen |
| **M6** | The precheck gap from 0584d's report | A no-version claim whose catch-up must be full gets a **lane** run `main` cannot reuse (0584d and 0720 both paid for it: `main` then ran all 142 pieces again) | In `decide_plan`: a claim holder's branch whose catch-up says "full" runs full. A test that failed before |

**Also, small (same push):**
- **A conflict with a fellow passenger is not the task's fault yet.** `build` sends the second task back with "merge main
  into your branch", but the other task is not on `main` – merging helps nothing until it lands. Let it wait again at the
  front; on the next train it meets only `main`, and then it either merges or goes back with the right words. (It cannot
  loop: the first task of a train only meets `main`.)
- **For the lead, one line in §2:** while a train rides, push only `TASKS.md` / `tasks/` to `main`; anything else
  (CLAUDE.md too) makes the train merge and test again.
- **Accepted as they are:** K = 6; one CHANGELOG section per train; a task sent back waits until a person starts its
  session again (the lead's status check reads `--queued` first); the key as a variable + a secret.

## The text for CLAUDE.md §2 (replaces the draft's steps 1 – 5; your words may be better, the order may not change)

1. **Build** with lane runs; when the task is done, push once with **`[full run]`** (`"next"` stamps,
   `changes/<task>.md`, no version) and wait for green (`ci_status.py --wait`).
2. **Report push, to your own branch** (`tasks/` and `TASKS.md` only): the report filled in, the row under Done, its
   version column "train" (the CHANGELOG heading names the task). `main` shows it when the train lands it – so "Done" on
   `main` always means merged.
3. **Queue:** `python3 tools/merge_train.py --queue --task NNNN` (+ `--no-version`). Exit 1 = not queued, it says why.
4. **End the turn.** Nothing in the background, nothing pushed after the queue line.
5. What the train does, "Sent back" and "The claim path stays the fallback": as in the draft's points 4 – 5 and below.

**The start sentence (§2's example):** "Read CLAUDE.md and TASKS.md in github.com/Fresing-nl/CAD-render-animation and do
task NNNN. You have my permission to push to main: the task list and the merge train's queue, without asking me. When your
full run is green, push your report to your branch, queue for the merge train and end your turn."

§7 as in the draft; its step 4 adds: the train looks at `main`'s run (M2).

## Do

1. The six points and the small ones, each with a test that failed before (M3 / M4 are text, M5 is a look).
   **An independent tester** (a subagent that did not write the change) tries to break M1, M2 and the passenger rule.
2. One `[full run]`, green. CLAUDE.md's change is in the same branch: the switch is one commit range.
3. **The owner's App.** Start the workflow by hand (dry). A skipped run = the variable is still empty: stop with
   **"WAITING FOR YOU:"** and the click steps (App "Fresing merge train" on Fresing-nl, this repository only; Contents,
   Actions, Workflows read and write; no webhook; variable `TRAIN_APP_ID`, secret `TRAIN_APP_KEY`; the key never in a
   chat). Otherwise go on.
4. **Dry on GitHub:** the workflow with dry ticked and `branches` = your branch (+ another green task branch when there is
   one): it pushes `train/dry-…`, that run is green. This is the first time the job and the App's token run.
5. **The switch is your own ride:** report push, `--queue --task 0584e --no-version`. The train (the version on `main`)
   lands the branch that puts it in force. This once, stay and watch until `main` has your commit and its run is green.
   It does not land: nothing has switched; land by the claim path only a fix of the train, not the new CLAUDE.md text.
6. Delete nothing; name the leftover `train/dry-*` branches in the report for the owner.

## Done when

- [ ] M1 – M6 and the small points done, each with its test or its proof
- [ ] one timer run seen; the dry run on GitHub green (its times in the report)
- [ ] the branch landed **by the train**; `main`'s run green
- [ ] CLAUDE.md §2 / §7 say the train; the claim path named as the fallback
- [ ] the report below, and one paste line for sessions that were already open before the switch

## Report (filled in by the chat that did the task)

**Done 21 Dec 2026 – no version, landed by the claim path (main efb5b4e).** Branch `task/0584e-train-switch-over`.

**What changed**
- **M1 – report first, then queue.** CLAUDE.md §2 step 2 – 4: the report push to your own branch, then
  `merge_train.py --queue`, then end the turn. `--queue`'s last line now says "nothing pushed after this rides along";
  when the branch's head IS its green commit (no report push yet) it adds a note that the report push comes before
  `--queue`. Tests: report push → queue → the landed tree holds the report; the note.
- **M2 – the train watches `main`'s own run.** Before every new train `step` reads the Tests run of `main`'s newest
  commit that has one – walking back over task-list-only commits by git (up to 300) and asking GitHub once
  (`Env.run_among`). Red → its failed jobs re-run once; still red → no new train, ONE line under "Left the train" and a
  `main red: run … · since …` line in `tasks/TRAIN.md` (`--queued` says "NO NEW TRAIN … the fix goes in by the claim
  path"); the mark stays until `main` has a run again and it is green ("main green again"). A train already riding
  finishes. The workflow now also wakes at the end of `main`'s own run (21 Dec: of any branch's run).
  The claim path stays open for the fix (the train only reads `tasks/MERGING.md` / `QUEUE.md` as before).
- **M3 – the rest of CLAUDE.md** (one commit range with the code): the 0584c bullet, `[full run]` basis, "One merge at a
  time" (now "the merge train", steps 1 – 6, with the sentence "A brief that still says `--claim --when-free` /
  `stamps.py --land` means the merge train."), the lead's paragraph, the claim path as "the fallback" (old steps
  a – d, "On the claim path, a worker never ends its turn …"), "No installer per task", the saved-field line, the tour-set
  version line, §3's tools list (`changes/`, `merge_train.py`, `stamps.py`), §5's commands (the train first), §7
  ("Release procedure (the merge train; the worker chat queues)"). `tasks/TEMPLATE.md`'s report line says the train.
  `tasks/0584d/SWITCH-OVER-DRAFT.md` is marked superseded. Old briefs untouched.
- **M4 – the start sentence** in §2 is the brief's new sentence; the permission line stays in every sentence.
- **M6 – the claim holder's merge.** `ci_precheck.decide_plan`: when a push's catch-up must be full and the branch holds
  the version claim (a session's `task/…` or the train's `train/<version>`), the run is **full** (main can reuse it),
  never lane. Test failed before (3 cases red), passes now; a claim holder whose catch-up need not be full stays a
  catch-up, other branches stay lane.
- **Small points.** A task that conflicts only with a fellow passenger (`git merge-tree` of it and `main` is clean, or
  only documents) waits for the next train at the front – a line "task X waits for the next train: …"; one that
  conflicts with `main` goes back ("a conflict with main in …"). A modify/delete of a `TASKS.md` / `tasks/` file is
  settled for the task. §2: "While a train rides, push only `TASKS.md` / `tasks/` to `main`". A dry step with nothing
  given ends green ("the App's key and the checkout worked").

**Independent tester** (a subagent that did not write the change; M1, M2, the passenger rule): 21 tests in
`tests/test_merge_train_breaker_0584e.py`. It found **3 faults**, all fixed and now held by its tests: (1) / (2) `main`'s
red run under 6 or more task-list commits was not seen, and a missing run cleared the red mark (the walk was 5 deep) →
the 300-deep walk with one ask, the mark kept while `main` has no run; (3) a task-list file one side deleted was not
settled. One observation left as it is: when GitHub refuses the re-run, the next step asks again (harmless, one call).
Local: `test_merge_train*.py`, `test_ci_tools.py`, `test_claim_queue.py`, `test_stamps.py`, merge driver – 319 passed.

**Runs:** one `[full run]`, run 49644169948 on cdb914f (merge of `main`): **green first time**, 10.6 min, 151 jobs.

**The App** (owner's "Fresing merge train"): the first dispatch (run 49640223155) failed at the token – "Not Found":
the App was not installed on the repository; after the owner installed it, the token works (run 49640786999: only
"no task ready" with an empty list – now a green end, see above).
**Dry on GitHub:** dispatch run 49647050061 (`branches` = this branch): green in 47 s, pushed `train/dry-15-Dec-2205`
(main merged in, `[full run]`, no version) – its Tests run 49647203542 (full, the train's `[full run]`) **green: 12.2 min from start to end, 151 jobs, 697 job-minutes**. Its end woke the train once more by `workflow_run` (run 49649662172, green, nothing to do).
A dry with this branch + `claude/task-0628b-plants-rocks-setoof` (run 49646307649) crashed in the code on `main`
(0584d's): 0628b conflicts with `main` in `tour_sets/outdoor.py`, `pccheck/lines/scene.py` and two dump files, and
0584d's `_merge` tried to commit the half-merged tree. The branch's code builds the same pair locally right: 0584e on
the train, 0628b "a conflict with main in …" (sent back). It is in force once this branch lands.

**M5 – the 15-minute timer (corrected 21 Dec):** it runs, but rarely. From 16 Dec 09:28 UTC to 21 Dec 19:29 UTC
it ran **26 times, every one green, as the owner's account**, 2.5 – 10 h apart (run 50880970449 the newest seen by the
lead) – GitHub drops most slots of a busy repository. The workflow reached `main` on 14 Dec 23:36 UTC; the first run
came ~34 h later. On 15 Dec this session had seen none and blamed the account "claude" that the cron line's commit is
credited to – **that was wrong**: the owner did not have to change anything, and that text is gone from CLAUDE.md. What
makes the train come soon is now an event: the end of **any** branch's Tests run (see "Lead's addition – done").

**Leftover branches** (delete on github.com when you like): `train/dry-15-Dec-0036`, `train/dry-15-Dec-0301` (0584d),
`train/dry-15-Dec-2205` (this task). Not this task's: `train/0464-batch-1 … 6`, `train/0473-batch-1`.

**For sessions already open before the switch** (paste into such a session):
> The merge train is in force (task 0584e). When your `[full run]` is green: push your report to your own branch
> (`tasks/` and `TASKS.md` only), then run `python3 tools/merge_train.py --queue --task NNNN` (add `--no-version` if
> your task raises no version) and end your turn – no `--claim --when-free`, no `stamps.py --land`.

## Lead's addition (21 Dec 2026, 20:1x UTC): the timer runs – finish the switch-over

- **Seen (GitHub's API):** the workflow "Merge train" has had **26 runs by `schedule`** since 16 Dec 09:28 UTC, all green, as `smholte`; the newest 21 Dec 19:29 UTC (run
  50880970449). The cron line is unchanged, so **the owner does not have to edit it** and the brief's condition ("one timer run seen") is met.
- **But they come 2.5 – 10 hours apart, not every 15 minutes** (GitHub drops most slots). The timer is no 15-minute safety net. Correct the report, the workflow's comment and CLAUDE.md (§2 / §8:
  also the text that the timer never runs because of the account "claude"). Give the train one more wake-up that does come often – proposed: the end of **any** branch's
  Tests run, not only `train/**` and `main` (a step with nothing to do ends in ~30 s) – with a test, and say in §2 how the lead starts a step by hand.
- **The branch is 6 days behind `main`.** Lead's trial merge, file by file: only `CLAUDE.md` conflicts. Keep `main`'s text of "Saving usage" Round 2, the start-sentence rule and
  the width paragraphs of 0752; put your train text on top. `ci_precheck.py` and `test_ci_tools.py` changed on `main` too (they merge cleanly – re-run their tests).
- **Then:** one `[full run]`, land it. About 18 tasks run now and most have read the claim path: prove once more that both ways work side by side, and do not let the train wait for
  hours behind `tasks/QUEUE.md` without saying so in `--queued`. Land this branch by the claim path if the train would wait behind other tasks.
- **At the end** give the owner the line for sessions that were open before the switch, as in your report.

## Lead's addition – done (21 Dec 2026)

- **Main merged in** (6 days): only `CLAUDE.md` conflicted – one line of §8 (this branch's wrong "the timer runs as the
  account that last changed it" lesson against 0745b's speed-check text): `main`'s text kept, the wrong lesson dropped.
  `main`'s "Saving usage" Round 2, the start-sentence rule and 0752's width paragraphs are in as they are on `main`.
  `ci_precheck.py` / `test_ci_tools.py` merged cleanly; their tests and the train's re-run: 299 passed locally
  (`test_merge_train*.py`, `test_ci_tools.py`, `test_claim_queue.py`, `test_stamps.py`, `test_merge_driver.py`).
- **The wake-up that comes often:** `merge-train.yml` `workflow_run` has no `branches:` filter any more – the end of ANY
  branch's Tests run starts a step (a step with nothing to do reads `tasks/TRAIN.md` and ends; no GitHub ask). Measured 20 – 21 Dec
  21:00 UTC: 36 Tests runs ended in 24 h, half of them within 6.7 min of the one before, 90 % within 18 min (the
  longest gap 3.6 h, at night). The push trigger on `tasks/TRAIN.md` stays (a queue line wakes it at
  once; it has never fired yet only because nobody has queued – `tasks/TRAIN.md` was never written on `main`), the timer
  stays as a last net. Test `test_the_train_wakes_at_the_end_of_any_branchs_tests_run` (failed on `main`'s file).
- **The train never waits unsaid:** `--queued` reads `tasks/MERGING.md` and `tasks/QUEUE.md` too and, when tasks wait for
  the train but cannot go, says **"THE TRAIN WAITS: the version claim is held by task … (claimed …, N min ago)"** or
  **"… N task(s) of the claim path wait in tasks/QUEUE.md (task … first, queued …, h min ago)"** – no line once a queue
  line goes stale (30 min). Three tests. Both ways side by side were already held by the tests of 0584d / 0584e (the step
  waits for a held claim and for a live queue line; a start is refused when a session queues during the build; a queue
  line written during a landing is kept) – all green again after the merge.
- **CLAUDE.md:** §2 step 5 (when the train wakes, the timer's real rate), the lead's paragraph ("THE TRAIN WAITS", how
  to start a step by hand: Actions → Merge train → Run workflow → untick "Dry run"; or the `gh api` line), §8 a lesson
  "GitHub's `schedule` is no clock". Workflow comments corrected.
- **Runs (21 Dec):** `[full run]` 50890206799 on 7afc1df (merge of `main`): one red piece, the known flaky real-app
  `switch` ("the pill is drawn", 21/23); "re-run failed jobs" green (11.2 + 5.5 min, 161 jobs). **Landed by the claim
  path** (task 0787 and several others waited in `tasks/QUEUE.md`, so the train would have waited behind them): queued
  21:59, claimed 22:02 ("no version"), `stamps.py --land` → catch-up run on bbec083 green (12.3 min, 60 jobs); `main` had
  moved by queue lines and 0613b's report only – merged once more, `main` fast-forwarded to efb5b4e, the claim given back.
  Both ways side by side, seen live: the train's `--queued` said "Nothing waits for the train" the whole time.
- **Model · effort:** Opus · High (the brief's). Right for the train code and its review; the lead's addition alone
  (a workflow line, `--queued`, texts) would have done at Medium.
