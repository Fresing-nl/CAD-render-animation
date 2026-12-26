# 0584d – the switch-over to the merge train: draft for lead review

**Reviewed by the lead 15 Dec: not as written – six fixes, see `tasks/0584e-merge-train-switch-over.md` (its text wins over this one).** **Superseded:** task 0584e wrote the switch-over into CLAUDE.md §2 ("One merge at a time – the merge train") and §7 – read those, not this draft. Until the lead says OK (and the owner's App is in place, report of
0584d), sessions keep the claim path of CLAUDE.md §2 ("One merge at a time", 0584b + 0584c). The commit that makes the
switch replaces the texts below in CLAUDE.md; the claim path stays as the fallback.

## Before the switch (the lead checks)

1. The App works: Actions → **Merge train** → Run workflow (dry ticked, branches = two green task branches) ends green
   and pushes `train/dry-…`; that branch's Tests run is green.
2. One real train of one task, landed by the workflow, with its release (a session queues with `--queue` and ends the
   turn; the lead watches `python3 tools/merge_train.py --queued`).
3. `tasks/QUEUE.md` is empty (the train waits while a session of the claim path still waits there – both ways never
   work at once).

## CLAUDE.md §2 – the steps in "One merge at a time" become

1. **Build** with lane runs; when the task is done, push once with **`[full run]`** (version not raised: `"next"`
   stamps, `changes/<task>.md`) and wait for green (`ci_status.py --wait`).
2. **Queue:** `python3 tools/merge_train.py --queue --task NNNN` (a task that raises no version adds `--no-version`; it
   is refused when the commit has a `"next"`, a `changes/` file or a changed tour set). It needs the green run of the
   branch's head (a later push of only `TASKS.md` / `tasks/` is fine), and a `changes/<task>.md` that the land step can
   read. It writes one line in **`tasks/TRAIN.md`** on `main` and ends: exit 0 = queued, 1 = not (it says why).
3. **Report push** (`tasks/` and `TASKS.md` only, task "Done") – then **end the turn**. No background command, no
   waiting: the train merges the task or sends it back.
4. **The train** (`.github/workflows/merge-train.yml`, the GitHub App "Fresing merge train"): at a queue line, at the
   end of a train's run and every 15 minutes it takes up to 6 waiting tasks, merges them onto `main` with the counts
   driver, writes ONE version for all of them (`stamps.stamp`: version files, `"next"` stamps, tour sets, the CHANGELOG
   section from every `changes/` file), holds the claim in `tasks/MERGING.md` as `train/<version>`, pushes
   `train/<version>` and fast-forwards `main` when its run is green (a train of one is a catch-up run; a batch runs
   full). Red: the failed jobs are re-run once (twice when only known flaky tests failed); then the tasks whose lane
   tests are the failing ones go back with a line, or – when no single task is named – the next train takes half.
5. **Sent back** (a line under "Left the train" in `tasks/TRAIN.md`, `python3 tools/merge_train.py --queued` shows it):
   the owner or the lead starts the task's session again ("… and continue task NNNN from its branch"); it fixes, pushes
   `[full run]` once more and queues again (at the back).

**The claim path stays the fallback:** `ci_status.py --claim --when-free` + `stamps.py --land` work as before (the lead
or a task whose brief says so). The train waits while a claim is held or a session waits in `tasks/QUEUE.md`; a claim
whose task merged long ago or expired is freed by the train as by `--claim`.

The rules "a worker never ends its turn while it holds the version claim / while queued without its background
`--claim`" stay, for the claim path only.

## CLAUDE.md §7 – step 1–4 become

1. The version is the train's: never typed by hand, never claimed by a session (the claim path: §2's fallback).
2. What's new: `changes/<task>.md` while building; the train turns all fragments of a train into one CHANGELOG section
   `## <version> – <date> – <title> (NNNN) · <title> (NNNN)`.
3. GitHub must be green on the branch's `[full run]`; queue (§2).
4. The train fast-forwards `main`; GitHub tests `main`, publishes the release, checks the update on Windows and offers
   it. A session does not wait for this.

## TASKS.md and the lead

- A task is "done" at its report push; the lead's status check reads `merge_train.py --queued` for "on the train",
  "waiting" and "left the train".
- A start sentence no longer needs to give permission to push to `main` for the merge (the train pushes), only for the
  first "running" line.
