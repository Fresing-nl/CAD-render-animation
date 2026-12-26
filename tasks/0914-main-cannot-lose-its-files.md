# 0914 – `main` cannot lose its files by a task-list push

**Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** open – can start · **Branch:** the session's
**Area:** `tools/merge_train.py`, `tools/ci_status.py` (its `push_claim`), a new small command, their tests, `CLAUDE.md` section 2, `docs/dev/merge-train.md`. No app code, no version.

## What happened (26 Dec 2026, 06:19 Amsterdam)

A worker pushed its "built" row to `main` from a worktree that held only part of the files: commit `0df121c4` took out **10,368 files**. The same session put them back within a minute or so (`002b3481`; the lead compared the trees: nothing is missing). In between the merge train ran:
it compared six finished tasks with the empty `main` and sent all six back for "conflicts" in files they share with nobody (0858b, 0895c, 0851e, 0807e, 0904b, 0906a). Three of the six (0851e, 0904b, 0906a) merge with `main` without any conflict; they lost a morning.
No test run could catch it: a push of only the task list starts none, and this one carried `[skip ci]`.

## Goal

1. **The train looks at `main` before it judges anybody.** `main` against the last commit known to be whole (the last landed train, or `main`'s last green run): when commits since then took out files outside `tasks/` in a number no task does (start with 50; measure the largest real deletion in the history and say it in the report), the train starts nothing, sends **nobody** back, keeps the waiting list as it is and writes one line with the commit's name. `--queued` shows it first. It goes on by itself once the files are back. A real big clean-up that landed by the train or by the claim path is not stopped.
2. **The check is made on the same commit the merges use**, not on a `main` fetched a moment earlier.
3. **One command for a row in the task list:** it takes `main` as it is on GitHub, changes only the named files under `TASKS.md` / `tasks/` and pushes; it never looks at what else the worktree holds or lacks, tries again when `main` moved, and refuses any other path. `push_claim` in `ci_status.py` does most of this already: use it, do not write a second one. A row another chat changed meanwhile is not overwritten: merge row by row as the train does, or refuse and say which row.
4. `CLAUDE.md` section 2 names that command where it says "sets it to running and pushes" (one line; the file stays short), `docs/dev/merge-train.md` explains 1.

## Done when

- [ ] a test plays the morning of 26 Dec: a waiting list of three, a `main` without its files, a step of the train, the files back, another step: nobody sent back, all three ride
- [ ] a test for each: a real clean-up of 200 files goes through · a partial worktree cannot take a file out with the new command · two chats change two rows at the same moment, both stand
- [ ] an independent subagent that did not write it tries to get a task sent back wrongly, and to stop the train for good with a harmless commit
- [ ] one green `[full run]`, report, `--queue --no-version`

## Not in this task

Branch protection on GitHub (the train and every worker push task files straight to `main`). Putting the six tasks back in the queue: the lead and the owner do that now.

---

## Report (filled in by the chat that did the task)
