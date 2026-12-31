---
name: finish-a-task
description: Use when the code of a Fresing Render task is done and the branch is to get its one [full run], its report and its place in the merge train. Finds and mends the lists, stored copies and guide questions that turn runs red, before the push.
---

# Finish a task

A full run takes 150 to 190 machines and often half an hour. Do these in order, on the task's branch.

1. **Newest `main` first.** `git fetch origin main`, then `git merge-tree --write-tree HEAD origin/main | grep CONFLICT`.
   A conflict outside `TASKS.md` / `tasks/`: merge `main` now (skill `settle-a-merge`), else the train sends you back.
   No conflict: do not merge.
2. **Run the lists check** in the background (3 to 5 minutes, 4 cores), read its last lines:
   `~/venv/bin/python <this skill's folder>/scripts/lists_check.py`
   Each red one names its cure. Do **all** cures, then only the red ones again with `--only a,b`.
   - Read `git diff --stat` after every `--write` / `--record`: only what your task added may change. A line of someone
     else's in it = your branch is older than `main`, or you changed more than you meant.
   - `test_client_view_frozen`: a new window or popup is added by hand to the list in the test. The `--write` commands do not.
   - Never change a test, a limit or a question to get green when your change is what broke it.
3. **The tests of the files you changed**, by name, and the real-app test of your panel: once, 10 minutes at most. Then push.
   **Do not go on testing here:** the full run does the rest on 170 machines. A chat that wants to be sure of "green at the
   first try" tests for an hour and finds nothing more (the two try-outs of 1033a did, 31 Dec 2026).
4. **One push.** Everything in it: code, tests, guide, pictures (`git status` shows none left out), `changes/<task>.md`, stamps
   `"next"`. The words `[full run]` stand in the message of the **last** commit; a merge commit on top loses them.
   Then `python3 tools/ci_status.py --wait` (exit 2 = call again).
5. **Red?** Read all failing pieces before you touch anything: `python3 tools/ci_status.py`. For each:
   - your change broke it: mend all of them, run those tests here, push once more with `[full run]`;
   - a lost machine, a checkout that hung, "the build job did not finish", a time limit: re-run only the failed jobs, no push;
   - red on `main` too (`git worktree add --detach <dir> origin/main`, the same test there): not yours. One line to the lead.
6. **Green:** the report, directly on the green commit, no merge of `main` in between, `tasks/` and `TASKS.md` only. Push.
   Then `python3 tools/merge_train.py --queue --task NNNN` (`--no-version` when nothing changes for the user), then stop.
