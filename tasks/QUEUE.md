# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0613d · claude/busy-turing-yctvbz · queued 21 Dec 22:22 · seen 22 Dec 00:34
task 0778 · claude/determined-hopper-e15lso · queued 21 Dec 22:38 · seen 22 Dec 00:30
task 0777 · claude/gallant-dijkstra-bg5jz2 · queued 21 Dec 22:50 · seen 22 Dec 00:38
task 0631d · claude/happy-lamport-bh1jn7 · queued 21 Dec 22:52 · seen 22 Dec 00:28
task 0655e · claude/compassionate-maxwell-xuw94r · queued 21 Dec 23:17 · seen 22 Dec 00:29
task 0772 · claude/exciting-ride-oxesxn · queued 21 Dec 23:33 · seen 22 Dec 00:33
task 0623d · claude/lucid-cannon-0dttno · queued 22 Dec 00:21 · seen 22 Dec 00:33
task 0754 · claude/charming-planck-c9adcl · queued 22 Dec 00:34 · seen 22 Dec 00:34

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
