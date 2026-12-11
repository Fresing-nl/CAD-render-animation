# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0607 · claude/beautiful-meitner-ipqw4z · queued 11 Dec 22:47 · seen 11 Dec 23:47
task 0647 · claude/focused-tesla-alrx9z · queued 11 Dec 23:36 · seen 11 Dec 23:48
task 0621a · claude/relaxed-carson-mzgzgs · queued 11 Dec 23:49 · seen 11 Dec 23:49
task 0627b · claude/zen-pasteur-312gn0 · queued 11 Dec 23:57 · seen 11 Dec 23:57
