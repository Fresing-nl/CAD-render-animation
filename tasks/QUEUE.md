# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0752 · claude/cad-render-task-0752-msf2pn · queued 16 Dec 01:42 · seen 16 Dec 02:18
task 0613a · claude/brave-hamilton-v3jx57 · queued 16 Dec 01:48 · seen 16 Dec 02:24
task 0721 · claude/laughing-hamilton-odvnbe · queued 16 Dec 01:57 · seen 16 Dec 02:21
task 0631c · claude/optimistic-brahmagupta-31t677 · queued 16 Dec 01:59 · seen 16 Dec 02:23
task 0625c · claude/blissful-feynman-vptc8s · queued 16 Dec 02:03 · seen 16 Dec 02:15
task 0746 · claude/charming-clarke-nmw4k1 · queued 16 Dec 02:17 · seen 16 Dec 02:17
task 0624b · claude/epic-lamport-ft6ar6 · queued 16 Dec 02:19 · seen 16 Dec 02:19

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
