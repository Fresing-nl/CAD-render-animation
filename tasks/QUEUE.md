# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0707 · claude/cad-render-task-0707-wmubre · queued 14 Dec 18:30 · seen 14 Dec 20:42
task 0696 · claude/cad-render-animation-0696-rz4n9v · queued 14 Dec 18:34 · seen 14 Dec 20:37
task 0710 · claude/cad-render-animation-0710-6l6r0u · queued 14 Dec 18:37 · seen 14 Dec 20:38
task 0718 · claude/cad-render-animation-0718-y7qzvr · queued 14 Dec 18:39 · seen 14 Dec 20:39
task 0708 · claude/adoring-euler-3toz5o · queued 14 Dec 18:48 · seen 14 Dec 20:48
task 0694 · claude/vibrant-davinci-vbz6yk · queued 14 Dec 19:56 · seen 14 Dec 20:44
task 0695 · claude/vigilant-hypatia-jnd3hh · queued 14 Dec 19:58 · seen 14 Dec 20:46
task 0706 · claude/loving-feynman-r1i0vt · queued 14 Dec 20:00 · seen 14 Dec 20:36
task 0698 · claude/epic-sagan-6mnelv · queued 14 Dec 20:04 · seen 14 Dec 20:41
task 0703 · claude/loving-brahmagupta-60rqhg · queued 14 Dec 20:30 · seen 14 Dec 20:42
task 0691 · task/0691-lifting-sheet-words · queued 14 Dec 20:30 · seen 14 Dec 20:43
task 0692 · task/0692-still-crane-redraws · queued 14 Dec 20:34 · seen 14 Dec 20:46
task 0716 · claude/cad-render-animation-0716-gl8345 · queued 14 Dec 20:42 · seen 14 Dec 20:42
task 0702 · claude/modest-brown-m0gprq · queued 14 Dec 20:47 · seen 14 Dec 20:47

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
