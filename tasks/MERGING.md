# Version claim – one merge at a time

One line below = the task that is merging now (CLAUDE.md section 2, "One merge at a time"). Empty = free.
Format: `0.2.NN · task NNNN · <branch> · claimed <dd Mon HH:MM>` (Amsterdam time; `python3 tools/ci_status.py --claim` writes it). A `tasks/`-only push starts no test run.
Waiting for the claim: `--claim --when-free` queues the task in `tasks/QUEUE.md` and takes the claim in turn (task 0584b).
0.2.559 · task 0711 · claude/determined-goldberg-xhs5qg · claimed 15 Dec 08:12
took over from task 0709 (0.2.559, claude/eager-fermat-gjsg2q): no push since 15 Dec 07:21, no run going
