# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0655c · claude/epic-cray-icv9pw · queued 15 Dec 21:59 · seen 15 Dec 23:00
task 0625a · claude/elegant-knuth-s05e8z · queued 15 Dec 22:04 · seen 15 Dec 22:52
task 0624c · claude/vibrant-brown-f2mn6j · queued 15 Dec 22:12 · seen 15 Dec 23:00
task 0630a · claude/lucid-curie-1q78wk · queued 15 Dec 22:23 · seen 15 Dec 22:59
task 0729 · claude/confident-johnson-7v3uak · queued 15 Dec 23:04 · seen 15 Dec 23:04

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
