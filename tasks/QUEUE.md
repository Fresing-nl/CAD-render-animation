# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0579b0 · task/0579b0-screens-api · queued 12 Dec 00:25 · seen 12 Dec 03:25
task 0637 · claude/loving-franklin-2lzll5 · queued 12 Dec 00:34 · seen 12 Dec 03:23
task 0534 · claude/affectionate-cannon-x15oqq · queued 12 Dec 00:46 · seen 12 Dec 03:24
task 0553d · claude/friendly-wozniak-9ozmsr · queued 12 Dec 01:58 · seen 12 Dec 03:22
task 0549a · claude/quirky-johnson-bh4h99 · queued 12 Dec 02:03 · seen 12 Dec 03:27
task 0532c · claude/dazzling-cerf-f7al3i · queued 12 Dec 02:12 · seen 12 Dec 03:24
task 0622a · claude/cad-render-task-0622a-iv3an0 · queued 12 Dec 03:10 · seen 12 Dec 03:22
task 0572c · claude/charming-cannon-cr8gr5 · queued 12 Dec 03:14 · seen 12 Dec 03:26
task 0620e · claude/eloquent-galileo-xtazkq · queued 12 Dec 03:19 · seen 12 Dec 03:19
