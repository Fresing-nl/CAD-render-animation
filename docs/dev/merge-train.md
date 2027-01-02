# The merge train and the claim path

CLAUDE.md section 2 has the order every task follows (build, report push, `--queue`, end the turn). This file has the rest:
what the train does, what the lead does, the claim path (the fallback), catch-up and reuse runs. The runs themselves:
`github-runs.md`. "Section N" here = `CLAUDE.md`'s.

## The order

**One merge at a time – the merge train (task 0584e, 15 Dec 2026; 0584d built it).** **A brief that still says
`--claim --when-free` / `stamps.py --land` means the merge train.** One merge at a time is still the version claim –
one line in `tasks/MERGING.md` on `main` (`0.2.NN · task NNNN · <branch> · claimed <dd Mon HH:MM>`, Amsterdam time like
every time here; never edit it by hand) – but a session no longer takes it: the **merge train** does
(`tools/merge_train.py`, the workflow "Merge train" `.github/workflows/merge-train.yml`, run with the owner's GitHub
App "Fresing merge train"). A session queues and ends its turn. The order:
1. **Build** with lane runs; when the task is done, push once with **`[full run]`** (`"next"` stamps,
   `changes/<task>.md`, no version). Wait for green (`ci_status.py --wait`) or queue during the run as described below.
2. **Report push, to your own branch** (`tasks/` and `TASKS.md` only): the report filled in, the row under Done, its
   version column "train" (the train puts the number there when it lands). `main` shows it when the train lands it – so "Done"
   on `main` always means merged.
3. **Queue:** `python3 tools/merge_train.py --queue --task NNNN` (a task that raises no version adds `--no-version`;
   it is refused with a `"next"`, a `changes/` file or a changed tour set). It needs the green run of the branch's
   green commit (the report push after it is fine) and a `changes/<task>.md` the land step can read, and writes one
   line in **`tasks/TRAIN.md`** on `main`: exit 0 = queued, 1 = not (it says why).
   **A branch that holds other finished tasks too** (task 0915): `--also NNNN,NNNN`. They land with it: their `changes/` files
   ride along, a task without one is named in brackets in the title of the queuing task's own `changes/` file ("… (with 0887a,
   0891a)") – that heading is where the train finds its version. Each has one row under Done, version "train", and none left in
   the open lists; `--queue` checks all of it, and names a `changes/` file that rides along for a task nobody named.
4. **End the turn.** Nothing in the background, nothing pushed after the queue line: the train takes the branch as
   it is when it starts. A later push can send the task back.

### Queue while the branch runs (1051a)

Push the report first. Once GitHub lists the branch’s `[full run]`, use
`python3 tools/merge_train.py --queue --when-green --task NNNN`. The usual checks on What’s new,
`--also`, lost lines and `--no-version` run immediately. Plain `--queue` still needs green.

**Use an updated copy of the tool for every queue write.** A checkout from before 1051a drops the new lines
when it rewrites the list. The updated tool reads both formats.

- `--queued` shows “waits for its run, 12 of 168 jobs open” or says the count is unknown. That task holds its
  place while ready tasks behind it ride. The end of a Tests run wakes the train.
- The line records the tested commit, the run and the branch head including the report. Any further push,
  a deleted branch, a cancelled run or a missing run sends the task back. A green run still has to prove
  the tested commit with the usual build and verdict checks. A lane run cannot ride.
- On red, look under “Left the train” for the failing tests. Only if every failure was a timeout or GitHub’s
  own trouble does the train request one retry of the failed jobs. If GitHub still shows the first failed
  attempt after 20 minutes, the task goes back.
- A temporary error asking GitHub keeps the line. If the run still hasn’t finished or cannot be checked
  after a day, the next check sends it back. Check the branch and queue again when it is ready.

## What the train does, and a task it sent back

5. **The train** (a step at a queue line and at the end of ANY branch's Tests run – a step with nothing to do ends in
   ~30 s; GitHub's 15-minute timer came only 26 times in 16 – 21 Dec, 2.5 – 10 h apart: a last net) takes up to 6
   waiting tasks, merges them onto `main` with the counts driver, writes ONE version for all of them (`stamps.stamp`:
   version files, `"next"` stamps, tour sets, ONE CHANGELOG section from every `changes/` file), holds the claim as
   `train/<version>`, pushes `train/<version>` and fast-forwards `main` when its run is green (a train of one is a
   catch-up run; a batch runs full); `main`'s reuse run then publishes the release. Red: the failed jobs are re-run
   once (twice when only known flaky tests failed); then the tasks whose lane tests are the failing ones go back, or –
   no single task named – the next train takes half. A task that conflicts only with a fellow passenger (not with
   `main`) waits for the next train at the front; one that conflicts with `main` goes back ("merge main into your
   branch"). **First of all it looks whether `main` has all its files (task 0914):** `main` against the last commit known to be whole
   (the last landed train, and `main`'s last green run when code came since). 50 or more files outside `tasks/` gone, and no green run that was
   made without them (a moved file is not gone) → no train starts, **nobody goes back**, a riding train waits, the waiting
   list stays; the step looks again for 5 minutes and names the commit in one line, `--queued` shows "NO TRAIN: main lost …"
   first. Put the files back (a commit forward, no force, no `[skip ci]`: its run wakes the train) and it goes on by itself. A clean-up that landed by the train or
   the claim path was tested without the files and stops nothing (largest so far: 38 files in one commit); one pushed straight
   to `main` on purpose: Actions → Tests → Run workflow on `main`, green = the train goes on. The check, the merges and the
   landing use the same commit.
   **Before every new train it looks at `main`'s own run** (the newest commit of `main` that has one): red →
   its failed jobs are re-run once; still red → **no new train** (one line under "Left the train", `--queued` says "NO
   NEW TRAIN") until `main`'s run is green – the fix goes in by the claim path below.
   **It tries again by itself (task 0835j):** `main` moved while it took the claim or landed → once more in the same
   step; a step that still got nowhere (GitHub not reached, an error) starts the next one itself, at most 5 in a row.
   **A piece that ran out of time** (GitHub's limit, or `OUT OF TIME` in a rest piece – task 1022, `github-runs.md`) is named
   and run again, twice; still stopped, **nobody is sent away and the train is not halved**: the tasks wait again in front.
   Three trains in a row stopped so: always in the same test with the same task on board → that task is looked at; else
   "NO NEW TRAIN" until a person looks at GitHub's machines. A real red beside it is judged as always. **The same test failed on
   trains with no task in common** → the log says **"looks like main or the test, not the tasks"** and the tasks wait
   again in front; failed with them again: trains with no task in common failed on it since the last landing =
   **"NO NEW TRAIN"** until `main` has new code (the fix by the claim path) or a step by hand (below); else they are
   judged as always. GitHub refused a train's branch three times in a row → the next try is an hour later, or by hand.
   **The lists every task writes again settle themselves (task 0792):** one list, `tools/shared_lists.py` `LISTS`, says
   which and how – the dumps of the tour, the PC check and the function list are **written again** from the merged
   code (their own `--write` commands, side by side), and since task 0853 the step dump
   `tests/data/steps_0585g/dump.json.gz` too (~1 min): what neither side changed must come out as before, else the train
   stops and names set, step and field; guide questions, `docs/SEARCH-WORDS.md`, `fields.json`,
   the recorded times (`ci_times.json`, `ci_layout_times.json`, `tests/data/tour_set_seconds.json`) are merged **row by
   row**, both sides' rows kept. Before the push every stop, line, function, question and row either side brought must
   be there: a lost one stops the train and names its task. `stamps.py --land` does the same.
   **`TASKS.md` is merged row by row (task 0853, `tools/task_list.py`):** a row = its number in its table; what one side
   changed counts cell by cell, both the same cell → the riding task's words; a row goes only when one side took it out.
   A landed task has ONE row, under Done, and the train writes its version there in place of "train" ("no
   version" when the train has none) – never fill or move it by hand. **What a worker still
   settles by hand:** code, guide text, one question or one row that both sides changed differently (not `TASKS.md`'s),
   and the name lists of `tests/test_client_view_frozen.py`. A change to a step kind's box, label or keys still writes the
   dump on its own branch: `~/venv/bin/python tools/steps_dump_0585g.py --write` (~40 s). In a merge of your own that git stopped: settle those first, `git add` them, then
   **`python3 tools/merge_train.py --settle`** does the lists; then commit. (No Blender module on the machine: the
   tour's and PC check's dumps stay as git left them, and it says so.) `--settle`, `--land` and `--queue` also compare
   every merge of `main` on the branch: a row of either side that is gone stops them; **taken out on purpose** (two
   wordings of one question) → run the same command with `--as-merged` and say why in the report. A new list of this kind = a line in `LISTS`
   (+ `.gitattributes` for a row-by-row one), never a hand edit at every merge.
   **Too many jobs (task 1004):** before it starts a run the train asks its merged tree how many jobs a full run has
   (`tools/ci_layout.py --fits`); too many = it builds itself again with half the tasks, the others wait in front (a line "3 of 6
   tasks taken" in the log). One task alone always rides; the way out then is `tools/ci_layout.py`.
   **No limit to raise any more:** the number of jobs is judged by a rule (`ci_precheck.layout_too_big`: three full runs
   beside a claim must still fit GitHub's slots with one extra round, 178 jobs today; ~155 planned – every branch's precheck
   says how many are left), guide questions by
   a share of the guide's sections, a tour set's build by its own recorded seconds – a **new tour set adds its line to
   `tests/data/tour_set_seconds.json`**.
6. **Sent back** (a line under "Left the train"; `python3 tools/merge_train.py --queued` shows it): the owner or the
   lead starts the task's session again ("… and continue task NNNN from its branch"); it fixes, pushes `[full run]`
   once more, its report push, and queues again (at the back).


## A push of the task list

**`python3 tools/push_tasks.py TASKS.md tasks/NNNN-x.md -m "…" [--trailer "…"]` (task 0914).** Edit the files in your
checkout, do not commit them, run it: it takes `main` as it is on GitHub, puts in what you changed since your last commit
(`--base <commit>`: since that one) and pushes only the named files. `TASKS.md` goes row by row; a row, cell or line somebody
changed on `main` meanwhile is refused by name, never overwritten; a second change of your own row ("running", later "built")
goes; `main` moved while it pushed → once more. Only `TASKS.md`
and `tasks/`, never `TRAIN.md`, `MERGING.md`, `QUEUE.md`; it takes no file out. Your checkout keeps the edit: drop it (`git
checkout -- <file>`) or commit it on your branch.

## For the lead

**The lead:** its status check reads `python3 tools/merge_train.py --queued` first (on the train, waiting, left the
train, main red; **"THE TRAIN WAITS"** = a version claim is held or tasks of the claim path wait in `tasks/QUEUE.md`,
with since when – they go first). **While a train rides, push only `TASKS.md` / `tasks/` to `main`**; anything else
(`CLAUDE.md` too) makes the train merge `main` again and wait for a new run. A start sentence still carries the
permission to push to `main` (the "running" line and `--queue` push `tasks/` files there). **A step by hand** (tasks
wait, nothing woke the train): github.com → the repository → Actions → "Merge train" → Run workflow → untick "Dry
run" → Run workflow; or `gh api -X POST repos/Fresing-nl/CAD-render-animation/actions/workflows/merge-train.yml/dispatches
-f ref=main -F 'inputs[dry]=false'`. A step that has nothing to do changes nothing; one by hand also takes off a
"NO NEW TRAIN" set by a test that failed whatever tasks rode.

## The claim path

**The claim path stays the fallback** – for the lead, for the fix of a red `main` while the train waits, and for a
brief that says "claim path" in so many words. The train waits while a claim is held or a session waits in
`tasks/QUEUE.md`, so both ways never merge at once; a claim whose task merged long ago or expired is freed by the
train as by `--claim`. `tools/ci_status.py` writes the claim (task 0383) and pushes only that file to `main` from a
worktree of `origin/main` (a `tasks/`-only push starts no run). Its steps, after step 1 above:
a. **Queue and claim (task 0584b):** once the `[full run]` is green, run
   `python3 tools/ci_status.py --claim --when-free --wait-min 110 --task NNNN --trailer "<attribution line>" …` (a task
   that raises no version adds `--no-version`) **as a background command with a 2-hour timeout** (Bash
   `run_in_background`, `timeout` 7200000), then end the turn with one line "QUEUED for the version claim". It adds the
   task to **`tasks/QUEUE.md`** on `main` (only with a green newest run), renews its line every ~12 min, and takes the
   claim – the next number after `main` and every release – when the claim is free and every older queued task has
   stopped waiting (its branch red or merged, or its line not renewed for 30 min); the queue line leaves in the same
   commit as the claim line. It reads `main` by git every minute and asks GitHub's API at most every 10 minutes.
   The session is woken when it ends: **exit 0** = claimed, go on at step b at once; **2** = still waiting, start it
   again the same way; **1** = out of the queue (the branch went red, or no green run yet) – fix, wait for green, then
   queue again (at the back). Measured in task 0584b: a background command outlives the end of the turn and wakes the
   session when it exits. A plain `--claim` refuses while a queued task is still waiting ahead (`--claimed` shows the
   claim and the queue); never edit `tasks/QUEUE.md` by hand.
b. **Land: `python3 tools/stamps.py --land --trailer "<attribution line>" …`** (task 0584c; on a branch not named
   `task/NNNN-…` add `--task NNNN`): it reads your claim from `tasks/MERGING.md`, merges `origin/main` once (the counts
   driver of task 0584a installed, the counts summed again after a merge git calls clean), writes the claimed number
   into both version files, every `"next"` and every number the branch guessed, the changed tour sets' `changed=` /
   `added=` and the tour record, `changes/<task>.md` → the CHANGELOG section; one commit, **one push** (`--no-push`:
   not) – a **catch-up** run. It writes nothing when it refuses (exit 2: a version claim without a `changes/` file, a
   `no version` claim with a `"next"`, a fragment or a changed tour set), exit 3 = no claim, exit 4 = a merge
   conflict: settle it, commit the merge, `--land` again (it goes on at the numbers) – **a branch that edited the old
   `docs/USER-GUIDE.md` runs `python3 tools/guide_carry.py` there** (task 0537b split it into `docs/guide/`: the merge
   stops on the removed file and the tool carries your edits into their files); exit 5 = the push failed. A claim
   lost and taken again with a new number: `--land` again moves your numbers and heading to it. **Wait for this run:** `ci_status.py --wait`. Red: read the failing step,
   run the failing groups locally (fix, push once – a catch-up again if only the
   merge changed, else full). Red a second time: `--unclaim --why "<what went red>"` (you give up your place; the reason goes in the
   queue's log) and queue again (step a) when fixed.
c. **Green:** `python3 tools/ci_status.py --check` right before the fast-forward (exit 3 = you lost the claim, or
   your line is not the only claim line – task 0654: do not fast-forward), then fast-forward `main` (`git push origin HEAD:main`; a reuse run
   publishes the release).
d. **Unclaim:** `python3 tools/ci_status.py --unclaim` right after the fast-forward, then the report push.

**On the claim path, a worker never ends its turn while it holds the version claim**, nor while queued without its background
`--claim --when-free` running (task 0400; owner 29 Nov: 0389 sat 63 min after its
green run, 0386 15 h, 0377 hours – every other task waited behind them) – unless its last line starts **"WAITING FOR
YOU:"** and says what it needs. Wait with `python3 tools/ci_status.py --wait`: one call waits at most 9 minutes (a
tool call ends at 10) and exits 0 = green, 1 = red, 2 = still running → **call it again**, in the foreground, until
it is 0 or 1; never move the wait to the background and stop. Every run's precheck warns on GitHub when the claim is
held more than 20 minutes after its branch's run went green and `main` does not have it (`--claimed` shows it too).

**A claim runs out by itself (task 0438):** older than 45 min, no push on its branch for 45 min, no run of its branch
queued or going, and `main` without its branch's head – the next `--claim` takes it over (the next free number; a
line "took over from task NNNN …" under the claim). A claim whose task merged but never unclaimed (0382, 30 Nov) is
freed by the next `--claim`. The old holder's `--wait` and `--check` then say "You lost the version claim …" and exit
3: do not fast-forward; queue again (step a) once your branch is green (a new number). `--unclaim --force` is for the lead
only. A lead sentence for a new task never fixes a version number in advance.

## Version numbers: who writes them

- **A branch never writes a version number (task 0584c).** New entries say `since="next"` (a PC-check line's third
  argument `"next"`, a new tour set `added="next"`, a function made better `changed="next"`); the What's new text goes
  into **`changes/<task>.md`** (`# <title>`, then the lines – `changes/README.md`) at any time while building; never
  raise the version, write a CHANGELOG heading or a tour set's `changed=`, never run `tour_versions.py --record`. The
  **merge train** merges `main` and writes every number when it takes the task
  (`stamps.stamp`, the same writing as **`python3 tools/stamps.py --land`** on the claim path): a train of one is a short
  **catch-up** run (task 0383). The precheck refuses a `"next"` or a
  `changes/` file on `main` and on a push that raised the version (also a `"next"` outside the calls the land step
  knows); on a branch it is a note. A branch from before 0584c with numbers or a heading of its own: `--land` moves them
  to the claimed number (`python3 tools/stamps.py --to-next` turns them into `"next"` now).

## Reuse and catch-up runs

- **Merge the way that lets GitHub reuse the run.** Merge `main` into your branch, wait for green on *that*
  commit, then fast-forward `main` to exactly that commit (`git push origin HEAD:main`) – no new merge commit,
  no changes after the green run. GitHub then sees that this git tree already ran green (mode **reuse**), runs
  no tests again, and publishes the release with that run's installer in a few minutes. A green **catch-up** run
  counts like a full one here. If `main` moved meanwhile, the fast-forward is refused: merge once more (a catch-up
  again; only documents: a docs run, ~3 min, task 0170).
- **Catch-up runs (task 0383).** After a green `[full run]` at commit G, a push whose tree is the merge of G and
  `main` plus only the version lines, version stamps set to the new version (`"next"` or a number → the version, one
  `changed=` the land step inserted on a tour set), the CHANGELOG section, `changes/`, `tests/data/tour_versions.json` and
  documents – exactly what `tools/stamps.py --land` writes on top of its merge (task 0584c) – runs mode
  **catchup**: the tests that name a file `main` brought since it parted from G, every test file / real-app test the
  branch itself changed, the build and the documentation checks, and always the PC check and the test tour (task
  0386: 4 real-app jobs) – typically 8–18 jobs, ~20 min. Files every task
  appends to (the function list, the test tour, the PC check, the CI files) get their own checks; a **core** shared
  file from `main` (`props.py`, `ui.py`, `reimport.py`, `animation.py`, `handlers.py`, `build.py`, the package's
  `__init__.py` beyond its version line, `importer/`, `installer/`, packaging), any other code change after the merge, a conflict outside documents and
  the lists of `tools/shared_lists.py` that you settled by hand (a list that lost a row too), or `[full run]` in the message → full. **Wait until G's run is green before you push the merge**: a newer push
  cancels G's run, and a G without a finished green run gives no catch-up.
