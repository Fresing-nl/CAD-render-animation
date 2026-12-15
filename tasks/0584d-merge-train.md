# 0584d – The merge train on GitHub: sessions queue and stop, one version per train run

**Who:** worker · **Status:** running (15 Dec) · **Branch:** `task/0584d-merge-train`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** new `.github/workflows/merge-train.yml` (from `tasks/0584/merge-train.yml.draft`), `tools/merge_train.py` (`--step`, a batch's catch-up plan over several green commits, `after_red`), `tools/ci_status.py` / `tools/stamps.py` (the train's calls only), new `tests/test_merge_train.py` (the 19 tests of the study branch `task/0584-study-merges-without-waiting` as the start), CLAUDE.md §2 ("One merge at a time") and §7 – rewritten at the switch-over
**Not:** app code
**Waits for:** nothing (0584a, 0584b, 0584c merged)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0584-study-merges-without-waiting.md` – §3 (b), §4, §5, §6 point 2, "Choices for the owner" + the owner's answer

## The owner's picks

- 0584 (10 Dec, all ★): our own train run by GitHub; a GitHub App "Fresing merge train" as its key; one version per train run
- Owner 14 Dec: he creates the App when this task asks

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Build the train (workflow + `merge_train.py --step`): takes `tasks/QUEUE.md`, merges up to K green branches onto `main` with the counts driver, `stamps.py --land`'s writing for the batch (version, CHANGELOG from every `changes/` fragment, `"next"` stamps), pushes `train/<version>`, on green fast-forwards `main`; on red `after_red` sends back the task whose files the failing tests name, else halves.
4. **WAITING FOR YOU (the key):** when the workflow needs its token, push the branch and stop with numbered click steps for the owner – create the GitHub App "Fresing merge train" on Fresing-nl (this repository only; Contents + Actions read and write; no webhook), install it, make a private key, and store what the workflow reads as the repository secret `TRAIN_TOKEN` (or the App id + key as two secrets – say which). Say what he should see when it worked.
5. **Dry run first:** a mode that builds and tests a batch on `train/dry-*` and never moves `main`; run it on 2–3 real queued branches (or test branches of your own), report the times.
6. **Switch-over only after the lead's OK** (lead review before merge): until then sessions keep the claim path (0584b); after it, CLAUDE.md §2 / §7 say: green `[full run]` → `changes/` + `"next"` → `merge_train.py --queue` → report push → end the turn. The claim path stays as the fallback (`--claim` still works).

## Done when

- the dry run green on a real batch with its times in the report
- the owner's App + secret in place (WAITING FOR YOU answered)
- lead review before the switch-over commit
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0584d.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**State (15 Dec, night):** the train is built and tested; the workflow is in place but **does nothing until the owner's
GitHub App exists** (the job is skipped while the variable `TRAIN_APP_ID` is empty). The switch-over waits for the
lead: draft in `tasks/0584d/SWITCH-OVER-DRAFT.md`. Sessions keep the claim path. Nothing the owner sees in the app
changed: merged with `--no-version`.

**What was made**
- `tools/merge_train.py` (0584a's merge driver kept): `--queue` (a session: one line in **`tasks/TRAIN.md`** on main,
  then end the turn), `--step` (one step of the train: start / wait / land / after red), `--step --dry` (builds a batch
  on `train/dry-<time>`, never main, no claim), `--queued` (what waits, rides, left). `build` merges up to K = 6 green
  branches onto main with the counts driver (the first task is the base, so a train of one has the shape of
  `stamps.py --land`: G, main merged in, the numbers = a catch-up run; a batch runs full), writes ONE version with
  `stamps.stamp` (version files, `"next"` stamps from the batch's oldest fork point, tour sets and record, one CHANGELOG
  section with every task's fragment), one commit. `after_red`: failed jobs re-run once (twice when only known flaky
  tests failed), then the tasks whose lane tests (`ci_groups.lane_plan`) or changed files the failing tests name go back;
  nobody / everybody named: a train of one goes back, a batch → the next train takes half.
- **Why a file of its own (`tasks/TRAIN.md`) and not `tasks/QUEUE.md`:** sessions of the claim path rewrite QUEUE.md
  whole (`ci_status.write_queue`) and would drop lines they do not know. The train holds the claim in
  `tasks/MERGING.md` like a session (`<version> · task <first> · train/<version> · …`) and waits while a claim is held
  or a session still waits in QUEUE.md – the two ways never run at once; a claim whose task merged long ago or expired
  is freed by the train as by `--claim`.
- `.github/workflows/merge-train.yml`: on a push to main that changes `tasks/TRAIN.md`, at the end of a Tests run of a
  `train/**` branch, every 15 min (safety net), by hand (dry by default). One at a time (concurrency, never cancelled).
- **Key: two settings instead of one `TRAIN_TOKEN`**: an App's installation token lives 1 hour, so a stored token would
  stop working; the workflow makes a fresh one each time from the App id (repository **variable** `TRAIN_APP_ID`) and
  its private key (repository **secret** `TRAIN_APP_KEY`) with `actions/create-github-app-token`. The App needs
  Contents, Actions and **Workflows** read and write (Workflows: a train that merges a task which changed
  `.github/workflows/` is refused without it). A push with the workflow's own `GITHUB_TOKEN` starts no Tests run –
  that is why the App is needed at all.

**The rows.** The study's §3(b), §4, §5, §6.2 are design rows (what the train must do), not bugs on today's main: none
"reproduces" on main, there is no train there. Each is built and has a test in `tests/test_merge_train.py` (19). Then
an **independent tester** (a subagent that did not write the train) tried to break it: `tests/test_merge_train_breaker.py`
(24 tests). **11 failed on the first train** – each now fixed, its test kept:
1. a red train wrote the waiting list it had read at the step's start: a task queued meanwhile was lost → every write
   reads main again and retries;
2. a train whose claim was taken over still landed (one version twice) → it checks the claim right before the
   fast-forward, else all wait again;
3. report push + red train: an innocent task was sent back ("not the run of its queued commit") → a rider keeps its
   green commit and run, the branch head is what is merged;
4. a `changes/` file the land step cannot read blocked the train for ever → refused at `--queue`, sent back by the
   train; a build error that names nobody makes the next train smaller;
5. `[skip ci]` on the train's own commits stopped its push trigger → removed (task-list commits start no Tests run
   anyway);
6. `--queue` while riding dropped a newer green commit → it waits for the next train;
7. a `--no-version` task with a changed tour set got a version without a CHANGELOG heading → refused at `--queue` (as
   `--land` refuses it), sent back by name in the train;
8. the first task's own TASKS.md row lost to main's edit of the same row → the task's words win;
9. a claim of the old path that merged and never unclaimed stopped the train for ever → freed as `--claim` frees it;
10. a guessed number below main's version was not moved to the new version → stamps from the batch's oldest fork point;
11. one GitHub API error sent a task back for good → an unreadable answer makes the step wait.
13 of the tester's cases held from the start (crash after the claim push / after the fast-forward, main moving
between read and fast-forward, a queue line during a build or a land, dry step leaves main alone, odd task numbers,
branch gone / pushed over, mixed no-version batch, flaky re-runs, conflicts, held versions, a red train of one).
Locally: 61 tests (train 20 + breaker 24 + merge driver 17) pass in 46 s.

**Dry run on real branches** (0691, 0692, 0693 – green and queued that evening): built locally in **14 s** (3 merges,
one version 0.2.545 beside 0695's held 0.2.544 claim, one CHANGELOG section with 3 parts, 5 stamps, tour set
"lifting" changed); the whole step (fetch, checks of 3 runs, build, push) **60 s**. Pushed `train/dry-15-Dec-0036`
(9703d24); its Tests run 49421062404 ran **full** (149 jobs). Red, but not by the batch: three tests main fixed or knew later – `test_stamps_breaker.py`'s typed "14 Dec 2026" (main: task 0695), `test_widths_with_the_organizations_500_slots` (main itself planned 146 jobs; task 0698 raised the bound) and the known flaky `test_lifting_path_app` timing.

**Dry run 2 on the main of 15 Dec 03:00** (0693, 0702, 0715 named with `--branches`): 0693 was **sent back** – a conflict with main in `tests/data/steps_0585g/dump.json.gz` (a binary file, rightly not settled) –, 0702 + 0715 built into **0.2.551** in **15 s**, the whole step **1 min 53 s**; pushed `train/dry-15-Dec-0301` (0055865); its Tests run 49443235491 ran **full** (157 jobs) and is **green** in 108 min (641 job-minutes; ~9 jobs at once). It found one flaw: 0702's branch `claude/modest-brown-m0gprq` has no task number in its name and the dry step used the name as the task – `task_for_branch` now reads it from QUEUE.md / TRAIN.md first (test `test_a_dry_branch_gets_its_task_number_from_the_queue`).

**Lesson:** GitHub skips a push whose head commit message holds the skip marker *anywhere*, also in its body: a commit body that quoted the marker started no run (a49caac); the train's own state commits carry none.

**Runs:** lane run 49421091678 (1f707a8, 14 jobs, 5.6 min, green); `[full run]` 49425147143 red only in `test_stamps_breaker.py`'s typed "14 Dec 2026" (main's task 0695 fixed it: main merged in); 49442743958 cancelled by the next push (the `task_for_branch` fix); **49443456544 green** (155 jobs, 103 min) after re-running only r21 – task 0660's crane-drag timing check on GitHub's software screen (10 passes, 4 allowed), nothing of this task. Landing: `--claim --when-free` waited ~9 h in a queue of 12 (claim 14:11); `--land` merged main (nothing to number, no version); its run 49548058535 was a **lane** run, not a catch-up – main had brought `props.py` and the package's `__init__.py` since 3a0d393, so a catch-up would have to run full, and the precheck then falls back to a lane run for a no-version branch (a lane run is no basis for a reuse). The same merge pushed again with `[full run]`: **49549993062 green in 12.2 min** (149 jobs – the runner cap was gone by then). Main moved by task-list commits only before the fast-forward: merged once more, fast-forwarded to f03480889. 7 runs in all (2 dry, 1 lane, 4 full, of which 1 cancelled).. GitHub ran only ~9 jobs at
once that night (100+ queued; see the runner cap after the enterprise move of 10 Dec) – every run took hours, not
11 min.

**Open points**
- The owner's App + key (WAITING FOR YOU in the chat); then a dispatch of the workflow (dry) on GitHub – the job and
  the App's token have never run.
- Lead review of `tasks/0584d/SWITCH-OVER-DRAFT.md`; the switch-over commit (CLAUDE.md §2/§7) after it.
- Leftover branches for the owner to delete: `train/dry-15-Dec-0036`, `train/dry-15-Dec-0301`.
- **Precheck gap (for the lead):** a no-version branch whose catch-up would have to be full (main brought a core shared file since its green run) gets a *lane* run after `--land`, which main cannot reuse; the worker has to re-push with `[full run]`. Fix: in `decide_plan`, a claim holder's branch whose catch-up says "full" should run full, not lane. (The train is not affected: a batch always runs full or as its own catch-up.)
- The train's minutes: every 15 min a short job (~30 s) once the App exists – public repository, free.
