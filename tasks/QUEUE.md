# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0703 · claude/loving-brahmagupta-60rqhg · queued 14 Dec 20:30 · seen 15 Dec 01:24
task 0691 · task/0691-lifting-sheet-words · queued 14 Dec 20:30 · seen 15 Dec 01:26
task 0692 · task/0692-still-crane-redraws · queued 14 Dec 20:34 · seen 15 Dec 01:15
task 0716 · claude/cad-render-animation-0716-gl8345 · queued 14 Dec 20:42 · seen 15 Dec 01:23
task 0702 · claude/modest-brown-m0gprq · queued 14 Dec 20:47 · seen 15 Dec 01:16
task 0715 · claude/cad-render-task-0715-on7vj9 · queued 14 Dec 21:17 · seen 15 Dec 01:19
task 0579f · claude/task-0579f-cad-render-4at4xr · queued 14 Dec 21:55 · seen 15 Dec 01:25
task 0693 · task/0693-sea-end-grips-catenary · queued 14 Dec 22:18 · seen 15 Dec 01:22
task 0623c · task/0623c-runway-view · queued 14 Dec 22:59 · seen 15 Dec 01:27
task 0713 · task/0713-lessons-hub-setup · queued 14 Dec 23:11 · seen 15 Dec 01:23
task 0718 · claude/cad-render-animation-0718-y7qzvr · queued 14 Dec 23:44 · seen 15 Dec 01:23
task 0690 · claude/affectionate-euler-bcrnvt · queued 15 Dec 00:41 · seen 15 Dec 01:17
task 0623b · claude/sharp-lamport-tjx7ft · queued 15 Dec 00:42 · seen 15 Dec 01:19
task 0631a · claude/brave-planck-wm8hye · queued 15 Dec 00:52 · seen 15 Dec 01:17
task 0714 · claude/keen-thompson-drczqt · queued 15 Dec 01:11 · seen 15 Dec 01:23
task 0709 · claude/eager-fermat-gjsg2q · queued 15 Dec 01:18 · seen 15 Dec 01:18

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
