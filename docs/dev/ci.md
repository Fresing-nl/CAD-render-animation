# GitHub runs, merge train, tools

Read this for: the tools behind the runs and the merges. See also: `github-runs.md` = how a run works, job by job; `merge-train.md` = the train and the claim path.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **changes/** – task 0584c: the What's new text of tasks not yet landed, one `<task>.md` each (`# <title>`, then the
  lines; README.md = the form); the merge train (`stamps.stamp`) turns it into the CHANGELOG section
- **tools/** – shared_lists.py (task 0792: the ONE list of the files every task writes again – ``LISTS``: written
  again by a command, or merged row by row – and "nothing lost": ``expected_records`` / ``compare``,
  ``Expected`` = one merge or a train's; used by merge_train.py, stamps.py --land, ci_precheck.py),
- **tests/** – pytest suite (pure Python + Blender as a Python module)
- **.github/workflows/tests.yml** – automatic tests on GitHub (section 5)
- **tools/lead_status.py** – `python3 tools/lead_status.py --since 2027-01-02T16:05Z` shows branches, reports, proof and the train (commit time when push time is unknown). Add `--repo <folder>` for branches and runs only. Use `--clock <stage>` at each change and `--clock end` for minutes.
- **tools/task_list.py** (task 0853: `TASKS.md` read as tables of rows – ``merge``, ``lost``, ``landed`` = a
  landed task's one row under Done with its version),
- **tools/merge_train.py** (task 0584a: the counts merge driver; task 0584d: the merge train – `--queue`,
  `--step` run by .github/workflows/merge-train.yml with the GitHub App "Fresing merge train",
  waiting list tasks/TRAIN.md; the way every task merges since task 0584e: `--queue`
  after the report push, `--queued` for the lead; it watches main's own run (M2); task 0835j:
  lost races tried again, stopped pieces, ``judge`` = the tasks' fault or main's),
- **tools/stamps.py** (task 0584c: `stamp` = what the train writes; `--land` = the same after a claim
  (the claim path, the fallback) – merge main, write every version number,
  `"next"` stamps, tour sets' `changed=`, changes/ → CHANGELOG, one commit + push; `--check`,
  `--to-next`), build_release.py, release_tools.py (release job), release_folder.py (task 0790: one release's files into a folder for `-UpdateUrl`), test-model makers (task 0122: details from
  model_details.py – chamfers, outlines, ISO bolts/screws/nuts – and machine_parts.py – rails,
  guide blocks, servo motors, clamps; task 0249: rails/blocks in any direction, way-cover
  sections, sliding doors, a BT40 holder – each part one solid; the test mill is a VMC since
  task 0249: make_test_mill.py (+ _cabinet = in its enclosure, + toolpath), its Y way covers set
  up by blender/waycover.set_up_test_mill), real-app tests,
  screenshot tool, ci_*.py / ci_windows_install.ps1 (automatic tests; ci_precheck.py first
  job, ci_groups.py + ci_times.json parallel groups),
  ci_update_test.py + update_test_blender.py (in-app update), requirements-dev.txt;

## Learned the hard way

- GitHub caches made on a branch are only seen by that branch; caches made on `main` are seen
  by all branches. The first run of a new branch may download Blender again (about 1 minute).
- GitHub Actions skips a job when any job further up its `needs` chain was skipped, even if its own `needs` are
  green, unless its `if:` uses `!cancelled()` (or `always()`) and names the results it wants. The release check
  was skipped after a docs-mode run that way (task 0036). A job behind the verdict needs
  `!cancelled() && needs.<job>.result == 'success'`.
- `actions/download-artifact` with `run-id` + `github-token` (and `actions: read`) takes another run's files: a
  reuse release ships exactly the installer that was tested. Job-level `permissions` replace the workflow's.
- A push to `main` that changes only `TASKS.md` / `tasks/` starts no run, and a run started by hand (workflow_dispatch)
  tests but never publishes a release (task 0173: the fast-forward's run failed on a TASKS.md table row, the fix was a
  task-list-only push, so no release followed). Check `python3 tools/ci_precheck.py` before pushing to `main`; to get a
  release after such a fix, push a documents change on top of the green commit (a docs run, then the release jobs).
- `ci_status.py --wait` judges a commit by its OWN change: for a commit that changes only `TASKS.md` / `tasks/` (a
  report, or a merge of the lead's task files) it prints "No test run for this commit" – even when GitHub DID start a
  run for the push because the push brought code (task 0289: the fast-forward of report + merge to `main` ran in docs
  mode and published the release while `ci_status.py` said no run). Check the push's runs on GitHub
  (`gh api "repos/Fresing-nl/CAD-render-animation/actions/runs?branch=main&per_page=5"`) before pushing anything to
  "start" one.
- **Git merges two equal raises of a count silently into one** (task 0584a, found by study 0584): two tasks that both
  raise `MIN_LINES_FULL` 240 → 241 merge with no conflict to 241 – the floor stays one too low. The counts merge driver
  (`tools/merge_train.py`, `.gitattributes` `merge=frcounts` on `ci_check_pccheck.py`, `ci_real_app.py`, the package's
  `__init__.py`, `tour.py`, `pccheck/checks.py`, `core/functions.py`; installed in `.git/config` by `--install-driver`)
  adds them (242) in the two count files; `--recount` does the same after a merge made without the driver. Two
  insertions at one place keep both, version lines take the higher, anything else stays a real conflict. A clone
  without the driver merges as git always did.
- **A task number with more than one letter or digit after its four digits broke the version claim** (11 Dec 2026, task
  0654): the claim line read task numbers as `\d{4}[a-z]?`, so "0585d3"'s claim read as free and task 0600 claimed the
  same version under it. Every tool now reads task numbers with ONE pattern (`ci_status.TASK_NO`); a line that only looks
  like a claim counts as held; `--claim` reads `main` again after its push and takes its line back out when another
  stands beside it. Any new kind of task number must pass the claim tests in `tests/test_ci_tools.py` first.
- Never write `[skip ci]` in a commit you fast-forward `main` to: GitHub then starts no run for that push, so no
  release follows (task 0403's merge of a queue-only `main`). Recover as for a task-list-only push: a documents change
  on top (a docs run, then the release jobs).
- **GitHub lists a matrix job held back by its run's `max-parallel` as `queued`** (task 0752): created when the matrix
  opens, `started_at` = `created_at`, no runner – indistinguishable in the API from a job waiting for a runner. The
  width rule took those as "GitHub makes jobs wait" and as busy slots, so each narrow run made the next one narrow
  (15 Dec 2026 evening: branch runs 75 – 110 min while `main`'s 145 jobs started within seconds). Judge GitHub's limit
  only by jobs nothing of ours holds back (`ci_precheck.never_held`, single jobs). Jobs waiting on `needs` are not
  listed at all until their needs are done.
- **GitHub's `schedule` is no clock** (task 0584e): the merge train's `cron: "4,19,34,49 * * * *"` (every 15 min) ran 26
  times from 16 to 21 Dec 2026, 2.5 – 10 h apart, every one green – and none in its first ~34 h on `main`, which a
  session took for "the timer never runs" (wrong). Anything that must happen soon after an event is woken by events
  (`push`, `workflow_run`); a timer is only a last net.
- **GitHub's list of a run's jobs has only the last attempt** (task 0835j; `filter=latest` is its default): what an
  earlier attempt did is under `runs/<id>/attempts/<n>/jobs`. And a job stopped at its time limit is "cancelled", not
  "failure" – its log holds the threads' places of `tools/ci_shard.py`, which look like tracebacks and blame nobody.
- **A file a brief calls "new" may exist already** (task 0863a: the brief named `core/place.py`, which is 2 Structure > Place;
  writing the new module there replaced it, seen only in `git diff --stat` before the commit): `git ls-files` first.
- **Never merge in a clone without its file contents** (`git clone --filter=blob:none`; task 0792): git fetches the
  missing files in the middle of the merge, in one request with files that exist only in the train's own merges; GitHub
  refuses the whole request ("upload-pack: not our ref"), the merge never starts and no file is in conflict. On 22 Dec
  2026 merge train steps died so for hours, at the third or the sixth task. Fetching
  the rest afterwards is no cure: `git fetch --refetch` takes only the branches that moved since the clone, when any did
  (the second train died of that). The train's checkout has no filter (~15 s more), and a merge git gives up on sends
  nobody back.
