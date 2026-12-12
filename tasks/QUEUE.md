# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0622a · claude/cad-render-task-0622a-iv3an0 · queued 12 Dec 03:10 · seen 12 Dec 06:23
task 0572c · claude/charming-cannon-cr8gr5 · queued 12 Dec 03:14 · seen 12 Dec 06:27
task 0620e · claude/eloquent-galileo-xtazkq · queued 12 Dec 03:19 · seen 12 Dec 06:20
task 0403 · task/0403-sea-s3 · queued 12 Dec 04:16 · seen 12 Dec 06:28
task 0536b · claude/task-0536b-cad-render-pxx0du · queued 12 Dec 04:35 · seen 12 Dec 06:26
task 0579b0 · task/0579b0-screens-api · queued 12 Dec 04:48 · seen 12 Dec 06:25
task 0553b · claude/nice-meitner-8q36y8 · queued 12 Dec 04:49 · seen 12 Dec 06:27
task 0534 · claude/affectionate-cannon-x15oqq · queued 12 Dec 04:54 · seen 12 Dec 06:18
task 0553d · claude/friendly-wozniak-9ozmsr · queued 12 Dec 05:07 · seen 12 Dec 06:19
task 0658 · claude/cad-render-task-0658-0ul49k · queued 12 Dec 06:12 · seen 12 Dec 06:24

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
