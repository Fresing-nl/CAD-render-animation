# Version claim – one merge at a time

One line below = the task that is merging now (CLAUDE.md section 2, "One merge at a time"). Empty = free.
Format: `0.2.NN · task NNNN · <branch> · claimed <dd Mon HH:MM>` (Amsterdam time; `python3 tools/ci_status.py --claim` writes it). A `tasks/`-only push starts no test run.
Waiting for the claim: `--claim --when-free` queues the task in `tasks/QUEUE.md` and takes the claim in turn (task 0584b).
0.2.527 · task 0682 · claude/cad-render-task-0682-hv7429 · claimed 14 Dec 14:55
