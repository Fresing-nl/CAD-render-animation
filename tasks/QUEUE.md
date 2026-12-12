# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0536e · claude/modest-volta-3v29w1 · queued 12 Dec 19:23 · seen 12 Dec 20:47
task 0612 · claude/trusting-davinci-tc5zps · queued 12 Dec 20:17 · seen 12 Dec 20:41
task 0662 · task/0662-update-window · queued 12 Dec 20:38 · seen 12 Dec 20:50
task 0659c · task/0659c-stress-ship · queued 12 Dec 20:42 · seen 12 Dec 20:42
task 0536f · claude/amazing-meitner-ucoy5q · queued 12 Dec 20:42 · seen 12 Dec 20:42
task 0536c · claude/nifty-goodall-sznqny · queued 12 Dec 20:46 · seen 12 Dec 20:46
task 0661 · task/0661-import-freeze · queued 12 Dec 20:49 · seen 12 Dec 20:49
task 0660 · task/0660-crane-drag-lag · queued 12 Dec 20:50 · seen 12 Dec 20:50

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
