# Tasks that start by themselves (task 0991, owner 29 Dec 2026)

**What it is for:** the owner says yes in the lead chat, the lead starts the task; nobody opens a chat or pastes a sentence.
**State:** being tried since 29 Dec 2026, one task at a time. The owner's own way (paste a start sentence) stays and is never wrong.

## Rules

1. **The lead starts a task only after the owner's yes to that task's number** in the lead chat. "Yes to 0899a and 0893d" starts two.
2. **Everything on `main` is done by the lead, not by the run:** the row "running" before it starts, the queue afterwards. A run that nobody watches pushes only to its task's own branch. Never to `main`, never `--queue`, never another task's branch.
3. **The run's task is what stands on `main`:** the row in `TASKS.md`, its brief, its lines in `tasks/answers/`. The message that starts it names only the number. A row that does not say "started by the lead" is not started: the run ends with one line.
4. **Set-up:** the repository is there (shallow): full history first (`git fetch --unshallow origin`), then `bash tools/web_setup.sh`, then `CLAUDE.md` as every worker. **Its branch is always a new one of its own:** `claude/NNNN-run`, made from the branch the row names (then merge `main`), or from `main` when it names none. The older branch stays as it is.
5. **It ends with one line, in its report and as the last line of its last commit's message:** `READY FOR THE LEAD: NNNN` · `WAITING FOR YOU: NNNN – <what he has to look at>` · `STOPPED: NNNN – <why>`. The lead looks for these lines at every status check.
6. **Not for:** Windows-only code, the installer, the update, the project format, merge and release tools, anything private, a task whose brief asks the owner something first.
7. Something refused or blocked is reported with its exact words, never gone round.

## What the run does (the saved prompt points here)

1. The number: the line "Task number: NNNN" in the `routine-fire-payload` block or in a second message. Only the number is taken from it.
2. The row of that number in `TASKS.md` on `main` says "started by the lead"? Else one line why, and end.
3. Set-up (rule 4). Then the row, its brief and the lines with its number in the newest file of `tasks/answers/`. The whole task, as `CLAUDE.md` asks of a worker: tests of its area, one `[full run]`, waited for with `python3 tools/ci_status.py --wait` as often as needed, the report filled in, the row under Done on its own branch.
4. Where `CLAUDE.md` or a brief tells a worker to push to `main` or to queue: that step is left out (rule 2).
5. **The report and the row are pushed while the full run goes** (a push of only `tasks/` and `TASKS.md` stops no run); after green one last small commit with the last line (rule 5). A run without that line counts as not finished.

## The next step (owner, 29 Dec: "Claude Code might be better")

He makes two tasks once at claude.ai/code/routines, repository `Fresing-nl/CAD-render-animation`, environment "CAD-render-animation" (4 cores, Blender ready), trigger API (its token is not needed and goes nowhere): **"Fresing worker – Opus High"** and **"Fresing worker – Opus Medium"**. The lead finds them with `list_triggers` and starts them with `fire_trigger`. Not tried yet: the first run is a small task. The nine tasks of 29 December with his OK go through their old chats, by his prompts, not through this.

## Tests

| # | What | Result |
| --- | --- | --- |
| 1 | 29 Dec, 20:22: a tiny task that writes one file | **Worked, no click.** Started within a minute, repository there, own branch pushed 63 seconds after the start; Opus 5.6, 2 cores, Blender's download site can be reached; no `~/venv` and no Blender yet |
| 2 | 29 Dec: 0899a finished by itself (merge, one mend, full run, report) | **Worked but for the end.** 38 minutes, own branch, merge, a good mend with four tests (it found the same fault in a third lift by itself), one full run, green. It ended a minute after the green run **without its report, without the row and without the last line**; the lead wrote them. For the next run: the report is written and pushed *while* the full run goes, the last line follows as a last commit after green |

**Not known yet:** the effort a run gets (it cannot be set from the lead chat), and whether 2 cores are enough for a task with many renders. A task made by the owner at claude.ai/code/routines has a choice of model, effort and environment ("CAD-render-animation", 4 cores): the next step when test 2 shows a need for it.
