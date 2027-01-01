# 0914 – `main` cannot lose its files by a task-list push

**Who:** worker · **Model:** Opus · effort High (merge tooling) · **Status:** done · **Branch:** `claude/clever-gauss-jxqgzv`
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

- [x] a test plays the morning of 26 Dec: a waiting list of three, a `main` without its files, a step of the train, the files back, another step: nobody sent back, all three ride
- [x] a test for each: a real clean-up of 200 files goes through · a partial worktree cannot take a file out with the new command · two chats change two rows at the same moment, both stand
- [x] an independent subagent that did not write it tries to get a task sent back wrongly, and to stop the train for good with a harmless commit
- [x] one green `[full run]`, report, `--queue --no-version`

## Not in this task

Branch protection on GitHub (the train and every worker push task files straight to `main`). Putting the six tasks back in the queue: the lead and the owner do that now.

---

## Report (filled in by the chat that did the task)

**Result:** a `main` that lost its files stops the merge train, and nobody goes back for it; a row of the task list has its own
command that cannot take a file out. No app code, no version.

**What changed**
- **The train** (`tools/merge_train.py` `_main_now`, `lost_files`): every step compares `main` with the last commit known to be
  whole – the last landed train, and `main`'s last green run when code came since. 50 or more files outside `tasks/` gone and no
  green run made without them → no train, nobody back, the riding train waits, the waiting list stays. After 30 s
  (so it is not in the way of whoever puts the files back) it writes one line with the commit's name and looks again for
  5 minutes, then the next step does; `--queued` shows "NO TRAIN: main lost …" first. When the files are back its line wakes a new step.
- **The same commit:** a step's `main` comes from that one place only; the check, the merges, the search for a guilty task and the
  landing use it. The task list, claim and queue files are read as they last were when a push took them out.
- **`tools/push_tasks.py`** (on `ci_status.push_claim`): `python3 tools/push_tasks.py TASKS.md -m "…"`. Row by row; the same
  cell changed by somebody else is refused by name; other paths, folders and the train's own files are refused.
- `CLAUDE.md` section 2 names it; `docs/dev/merge-train.md` and `tasks/layout/0914.md` explain both. The train's workflow waits
  when `main` lacks the train's own code.

**Measured** (web machine, 4 cores)
- The real commit `0df121c4` replayed: found, right commit named, **3,844** files outside `tasks/` (10,368 with `tasks/`). By the
  commits' times `main` was without them for **19 seconds**. The commit before and the repair count as whole.
- Largest real deletion so far: **38 files** in one commit (0245 and 0437), 12 between two landings of the train. So 50 stays.
- Cost of the look: 0.05 s when `main` is whole, about 3.5 s when GitHub has to be asked.

**Tested:** the morning of 26 Dec with three waiting tasks (without the look all three go back, with it all three ride), and every
"Done when" case; `tests/test_main_whole_0914.py`, `tests/test_main_whole_breaker_0914.py`. The workflow's own wait was not run on
GitHub, only read and played in a test.

**Independent subagent** (one, did not write the code, two rounds): 12 faults, all mended before the full run. The worst: a harmless
move of 50 files into `tasks/` made the train write lines for ever; its own words made the train forget earlier red runs;
`push_tasks` could overwrite another chat's row when something fetched at that moment, and refused a chat's own second change.

**Also mended:** `test_merge_train.py::test_claude_md_says_the_merge_train_m3_m4` was red on `main` since `CLAUDE.md` changed on
26 Dec (a line broken elsewhere); it also turned train 0.2.685's first run red. The lead put the line right on `main` meanwhile
(ec010957); the test no longer minds where a line breaks.

**Left open**
- Fewer than 50 files lost, or many files set back to old contents, is not seen (as the brief says).
- A real clean-up of 50 or more files pushed straight to `main` with no test run stops the train until a run of `main` started by
  hand (Actions → Tests → Run workflow) is green.
- `--queue` and `ci_status --claim` still build on `origin/main` by name: a fetch by something else in the same clone in that
  moment could put an older list on top. `push_claim(base=…)` is there for it.

**Model:** Opus · High – right for this (the faults were in the corners).

**Runs:** two `[full run]`s. The first (51949043713 on f30915fd) was green on the second try. First try: 2 of 170 jobs did not pass, neither in anything
this task changes. Both were run again on the same code ("re-run failed jobs"):
- Windows b4, `heavy.web3d_turn`: Edge's debugging connection timed out.
- "Linux - test suite 23" stopped at its 15-minute limit inside `tests/test_parts_kinds.py`, no test failed; the re-run took 12.7 min
  (planned 7.3). The file's recorded time (44.5 s) was far too low; `main` has the real one (330 s) meanwhile.

The second (51972266432 on 29cf45ab) was green at once. It was needed because the train sent the task back on 26 Dec 15:06: 0895c had
mended the same line of `tests/test_merge_train.py` on `main`. Settled by keeping this task's form, which reads both sentences of the
start text without their line breaks (0895c's read one); `main` with 0.2.689 is merged in.
