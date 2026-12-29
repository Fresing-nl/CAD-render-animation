# Tasks that start by themselves (task 0991, owner 29 Dec 2026)

**What it is for:** the owner says yes in the lead chat, the lead starts the task; nobody opens a chat or pastes a sentence.
**State:** being tried since 29 Dec 2026, one task at a time. The owner's own way (paste a start sentence) stays and is never wrong.

## Rules

1. **The lead starts a task only after the owner's yes to that task's number** in the lead chat. "Yes to 0899a and 0893d" starts two.
2. **Everything on `main` is done by the lead, not by the run:** the row "running" before it starts, the queue afterwards. A run that nobody watches pushes only to its task's own branch. Never to `main`, never `--queue`, never another task's branch.
3. **The run's task is what stands on `main`:** the row in `TASKS.md`, its brief, its lines in `tasks/answers/`. The message that starts it names only the number. A row that does not say "started by the lead" is not started: the run ends with one line.
4. **Set-up:** repository attached with push, full history (`git fetch --unshallow origin`), `bash tools/web_setup.sh`, then `CLAUDE.md` as every worker. An open branch in the row: go on from it (merge `main` first); none: a new one, `claude/NNNN-short-name`.
5. **It ends with one line, in its report and as the last line of its last commit's message:** `READY FOR THE LEAD: NNNN` · `WAITING FOR YOU: NNNN – <what he has to look at>` · `STOPPED: NNNN – <why>`. The lead looks for these lines at every status check.
6. **Not for:** Windows-only code, the installer, the update, the project format, merge and release tools, anything private, a task whose brief asks the owner something first.
7. Something refused or blocked is reported with its exact words, never gone round.
