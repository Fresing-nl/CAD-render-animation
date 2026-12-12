# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0659a · task/0659a-built-in-only · queued 12 Dec 18:44 · seen 12 Dec 19:08
task 0579b1 · claude/task-0579b1-screens-s2-lv0vg7 · queued 12 Dec 19:06 · seen 12 Dec 19:06
task 0622d · claude/fervent-johnson-3axunv · queued 12 Dec 19:07 · seen 12 Dec 19:07

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
