# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0350e · claude/gifted-noether-wfr17c · queued 14 Dec 15:41 · seen 14 Dec 15:53
task 0350d · claude/nice-mccarthy-ml8puy · queued 14 Dec 15:43 · seen 14 Dec 15:55
task 0689 · claude/intelligent-planck-f0nhce · queued 14 Dec 15:59 · seen 14 Dec 15:59

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
