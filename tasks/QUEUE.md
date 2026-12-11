# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0585d2 · task/0585d2-functions-files · queued 11 Dec 22:04 · seen 11 Dec 22:52
task 0604a · task/0604a-wrap-api · queued 11 Dec 22:30 · seen 11 Dec 22:54
task 0607 · claude/beautiful-meitner-ipqw4z · queued 11 Dec 22:47 · seen 11 Dec 22:47
