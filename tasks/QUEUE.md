# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0684 · claude/amazing-bohr-j3ll85 · queued 14 Dec 18:05 · seen 14 Dec 18:41
task 0671a · claude/gallant-feynman-cwtln9 · queued 14 Dec 18:12 · seen 14 Dec 18:48
task 0687 · claude/zen-pasteur-3xgwke · queued 14 Dec 18:15 · seen 14 Dec 18:39
task 0701 · task/0701-plan-terrain · queued 14 Dec 18:20 · seen 14 Dec 18:44
task 0712 · claude/cad-render-animation-0712-yq32c4 · queued 14 Dec 18:30 · seen 14 Dec 18:42
task 0707 · claude/cad-render-task-0707-wmubre · queued 14 Dec 18:30 · seen 14 Dec 18:42
task 0696 · claude/cad-render-animation-0696-rz4n9v · queued 14 Dec 18:34 · seen 14 Dec 18:46
task 0710 · claude/cad-render-animation-0710-6l6r0u · queued 14 Dec 18:37 · seen 14 Dec 18:37
task 0718 · claude/cad-render-animation-0718-y7qzvr · queued 14 Dec 18:39 · seen 14 Dec 18:39
task 0708 · claude/adoring-euler-3toz5o · queued 14 Dec 18:48 · seen 14 Dec 18:48

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
