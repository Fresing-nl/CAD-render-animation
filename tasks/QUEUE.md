# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0746 · claude/charming-clarke-nmw4k1 · queued 16 Dec 02:17 · seen 16 Dec 03:41
task 0624b · claude/epic-lamport-ft6ar6 · queued 16 Dec 02:19 · seen 16 Dec 03:44
task 0747 · claude/admiring-euler-czatek · queued 16 Dec 02:30 · seen 16 Dec 03:42
task 0725 · claude/happy-gates-shq7tv · queued 16 Dec 02:44 · seen 16 Dec 03:44
task 0553c · claude/serene-wright-47pnyf · queued 16 Dec 02:48 · seen 16 Dec 03:36
task 0705 · task/0705-units-round-2 · queued 16 Dec 03:00 · seen 16 Dec 03:36
task 0726 · claude/cad-render-task-0726-gjsok1 · queued 16 Dec 03:05 · seen 16 Dec 03:42
task 0734 · claude/jolly-dijkstra-tru3tf · queued 16 Dec 03:10 · seen 16 Dec 03:34
task 0733 · task/0733-client-view-pin · queued 16 Dec 03:13 · seen 16 Dec 03:37
task 0657b · claude/task-0657b-cad-render-kc281y · queued 16 Dec 03:26 · seen 16 Dec 03:38
task 0727 · claude/cad-render-task-0727-5by6kn · queued 16 Dec 03:33 · seen 16 Dec 03:45
task 0532d · claude/sweet-cannon-nicsh0 · queued 16 Dec 03:37 · seen 16 Dec 03:37
task 0657c · claude/task-0657c-cad-render-p0z4sc · queued 16 Dec 03:43 · seen 16 Dec 03:43
task 0751 · claude/cad-render-task-0751-1hrjoz · queued 16 Dec 03:45 · seen 16 Dec 03:45
task 0655d · claude/stoic-shannon-2kgxgu · queued 16 Dec 03:45 · seen 16 Dec 03:45

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
