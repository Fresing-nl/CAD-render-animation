# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0710 · claude/cad-render-animation-0710-6l6r0u · queued 14 Dec 18:37 · seen 14 Dec 21:50
task 0718 · claude/cad-render-animation-0718-y7qzvr · queued 14 Dec 18:39 · seen 14 Dec 21:51
task 0708 · claude/adoring-euler-3toz5o · queued 14 Dec 18:48 · seen 14 Dec 22:00
task 0694 · claude/vibrant-davinci-vbz6yk · queued 14 Dec 19:56 · seen 14 Dec 21:58
task 0695 · claude/vigilant-hypatia-jnd3hh · queued 14 Dec 19:58 · seen 14 Dec 22:01
task 0706 · claude/loving-feynman-r1i0vt · queued 14 Dec 20:00 · seen 14 Dec 21:51
task 0698 · claude/epic-sagan-6mnelv · queued 14 Dec 20:04 · seen 14 Dec 21:55
task 0703 · claude/loving-brahmagupta-60rqhg · queued 14 Dec 20:30 · seen 14 Dec 21:57
task 0691 · task/0691-lifting-sheet-words · queued 14 Dec 20:30 · seen 14 Dec 21:57
task 0692 · task/0692-still-crane-redraws · queued 14 Dec 20:34 · seen 14 Dec 22:01
task 0716 · claude/cad-render-animation-0716-gl8345 · queued 14 Dec 20:42 · seen 14 Dec 21:54
task 0702 · claude/modest-brown-m0gprq · queued 14 Dec 20:47 · seen 14 Dec 21:59
task 0715 · claude/cad-render-task-0715-on7vj9 · queued 14 Dec 21:17 · seen 14 Dec 21:53
task 0579f · claude/task-0579f-cad-render-4at4xr · queued 14 Dec 21:55 · seen 14 Dec 21:55

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
