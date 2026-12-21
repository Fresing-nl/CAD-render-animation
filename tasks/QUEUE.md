# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0584e · task/0584e-train-switch-over · queued 21 Dec 21:37 · seen 21 Dec 21:49
task 0613c · claude/brave-edison-mgl75a · queued 21 Dec 21:42 · seen 21 Dec 21:54
task 0625b · claude/relaxed-curie-cqkxzi · queued 21 Dec 21:52 · seen 21 Dec 21:52
task 0783 · claude/youthful-brahmagupta-8l1v8m · queued 21 Dec 21:54 · seen 21 Dec 21:54
task 0785 · task/0785-looks-from-words · queued 21 Dec 21:59 · seen 21 Dec 21:59

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
