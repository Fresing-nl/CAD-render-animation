# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0715 · claude/cad-render-task-0715-on7vj9 · queued 14 Dec 21:17 · seen 15 Dec 03:22
task 0579f · claude/task-0579f-cad-render-4at4xr · queued 14 Dec 21:55 · seen 15 Dec 03:28
task 0693 · task/0693-sea-end-grips-catenary · queued 14 Dec 22:18 · seen 15 Dec 03:24
task 0623c · task/0623c-runway-view · queued 14 Dec 22:59 · seen 15 Dec 03:28
task 0713 · task/0713-lessons-hub-setup · queued 14 Dec 23:11 · seen 15 Dec 03:25
task 0718 · claude/cad-render-animation-0718-y7qzvr · queued 14 Dec 23:44 · seen 15 Dec 03:24
task 0690 · claude/affectionate-euler-bcrnvt · queued 15 Dec 00:41 · seen 15 Dec 03:21
task 0623b · claude/sharp-lamport-tjx7ft · queued 15 Dec 00:42 · seen 15 Dec 03:32
task 0631a · claude/brave-planck-wm8hye · queued 15 Dec 00:52 · seen 15 Dec 03:32
task 0714 · claude/keen-thompson-drczqt · queued 15 Dec 01:11 · seen 15 Dec 03:29
task 0709 · claude/eager-fermat-gjsg2q · queued 15 Dec 01:18 · seen 15 Dec 03:30
task 0711 · claude/determined-goldberg-xhs5qg · queued 15 Dec 02:55 · seen 15 Dec 03:31
task 0655a · task/0655a-wrap-spreader-api · queued 15 Dec 03:06 · seen 15 Dec 03:31
task 0699 · claude/gracious-ptolemy-2bhu68 · queued 15 Dec 03:26 · seen 15 Dec 03:26
task 0704 · claude/ecstatic-rubin-v0e9k8 · queued 15 Dec 03:33 · seen 15 Dec 03:33

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
