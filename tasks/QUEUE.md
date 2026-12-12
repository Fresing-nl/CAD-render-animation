# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0536f · claude/amazing-meitner-ucoy5q · queued 12 Dec 20:42 · seen 12 Dec 22:06
task 0536c · claude/nifty-goodall-sznqny · queued 12 Dec 20:46 · seen 12 Dec 22:10
task 0661 · task/0661-import-freeze · queued 12 Dec 20:49 · seen 12 Dec 22:13
task 0660 · task/0660-crane-drag-lag · queued 12 Dec 20:50 · seen 12 Dec 22:03
task 0536i · task/0536i-units-page-video · queued 12 Dec 20:55 · seen 12 Dec 22:09
task 0608 · task/0608-round-face-radius · queued 12 Dec 21:14 · seen 12 Dec 22:02
task 0536d · claude/wizardly-franklin-5bd9e9 · queued 12 Dec 21:16 · seen 12 Dec 22:04
task 0572d · claude/elegant-dijkstra-t16jos · queued 12 Dec 21:25 · seen 12 Dec 22:14
task 0549b · claude/amazing-galileo-l4o92k · queued 12 Dec 22:07 · seen 12 Dec 22:07
task 0621b · claude/task-0621b-workshop-looks-xicz5b · queued 12 Dec 22:13 · seen 12 Dec 22:13

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
