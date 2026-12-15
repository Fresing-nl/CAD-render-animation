# Version claim – one merge at a time

One line below = the task that is merging now (CLAUDE.md section 2, "One merge at a time"). Empty = free.
Format: `0.2.NN · task NNNN · <branch> · claimed <dd Mon HH:MM>` (Amsterdam time; `python3 tools/ci_status.py --claim` writes it). A `tasks/`-only push starts no test run.
Waiting for the claim: `--claim --when-free` queues the task in `tasks/QUEUE.md` and takes the claim in turn (task 0584b).
0.2.563 · task 0717 · task/0717-render-window-small · claimed 15 Dec 13:11
took over from task 0720 (no version, task/0720-guide-picture-tool): no push since 15 Dec 12:25, no run going
