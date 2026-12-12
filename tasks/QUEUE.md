# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0549a · claude/quirky-johnson-bh4h99 · queued 12 Dec 02:03 · seen 12 Dec 05:03
task 0532c · claude/dazzling-cerf-f7al3i · queued 12 Dec 02:12 · seen 12 Dec 05:24
task 0622a · claude/cad-render-task-0622a-iv3an0 · queued 12 Dec 03:10 · seen 12 Dec 05:23
task 0572c · claude/charming-cannon-cr8gr5 · queued 12 Dec 03:14 · seen 12 Dec 05:14
task 0620e · claude/eloquent-galileo-xtazkq · queued 12 Dec 03:19 · seen 12 Dec 05:20
task 0403 · task/0403-sea-s3 · queued 12 Dec 04:16 · seen 12 Dec 05:16
task 0536b · claude/task-0536b-cad-render-pxx0du · queued 12 Dec 04:35 · seen 12 Dec 05:24
task 0579b0 · task/0579b0-screens-api · queued 12 Dec 04:48 · seen 12 Dec 05:25
task 0553b · claude/nice-meitner-8q36y8 · queued 12 Dec 04:49 · seen 12 Dec 05:25
task 0534 · claude/affectionate-cannon-x15oqq · queued 12 Dec 04:54 · seen 12 Dec 05:18
task 0553d · claude/friendly-wozniak-9ozmsr · queued 12 Dec 05:07 · seen 12 Dec 05:19
