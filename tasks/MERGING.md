# Version claim – one merge at a time

One line below = the task that is merging now (CLAUDE.md section 2, "One merge at a time"). Empty = free.
Format: `0.2.NN · task NNNN · <branch> · claimed <dd Mon HH:MM>` (Amsterdam time; `python3 tools/ci_status.py --claim` writes it). A `tasks/`-only push starts no test run.
Waiting for the claim: `--claim --when-free` queues the task in `tasks/QUEUE.md` and takes the claim in turn (task 0584b).
no version · task 1027 · claude/funny-clarke-tutz47 · claimed 30 Dec 23:33
took over from task 0941 (0.2.740, train/0.2.740): no push since 30 Dec 22:41, no run going
