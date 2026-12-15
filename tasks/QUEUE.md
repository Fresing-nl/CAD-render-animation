# Merge queue – green tasks waiting for the version claim

One line per task whose `[full run]` is green, oldest first (task 0584b; CLAUDE.md section 2, "One merge at a time").
`python3 tools/ci_status.py --claim --when-free` writes, refreshes and removes the lines – never edit them by hand.
The first task still waiting takes the claim when it is free; its line goes in the same commit as the claim line.
Format: `task NNNN · <branch> · queued <dd Mon HH:MM> · seen <dd Mon HH:MM>` (Amsterdam time). A `tasks/`-only push starts no test run.

task 0718 · claude/cad-render-animation-0718-y7qzvr · queued 14 Dec 23:44 · seen 15 Dec 05:14
task 0690 · claude/affectionate-euler-bcrnvt · queued 15 Dec 00:41 · seen 15 Dec 05:13
task 0623b · claude/sharp-lamport-tjx7ft · queued 15 Dec 00:42 · seen 15 Dec 05:21
task 0631a · claude/brave-planck-wm8hye · queued 15 Dec 00:52 · seen 15 Dec 05:13
task 0714 · claude/keen-thompson-drczqt · queued 15 Dec 01:11 · seen 15 Dec 05:20
task 0709 · claude/eager-fermat-gjsg2q · queued 15 Dec 01:18 · seen 15 Dec 05:12
task 0711 · claude/determined-goldberg-xhs5qg · queued 15 Dec 02:55 · seen 15 Dec 05:11
task 0655a · task/0655a-wrap-spreader-api · queued 15 Dec 03:06 · seen 15 Dec 05:20
task 0699 · claude/gracious-ptolemy-2bhu68 · queued 15 Dec 03:26 · seen 15 Dec 05:14
task 0704 · claude/ecstatic-rubin-v0e9k8 · queued 15 Dec 03:33 · seen 15 Dec 05:12
task 0624a · claude/funny-pascal-3faee4 · queued 15 Dec 04:10 · seen 15 Dec 05:10
task 0719 · task/0719-part-maps-once · queued 15 Dec 04:22 · seen 15 Dec 05:10
task 0720 · task/0720-guide-picture-tool · queued 15 Dec 04:31 · seen 15 Dec 05:19
task 0717 · task/0717-render-window-small · queued 15 Dec 04:33 · seen 15 Dec 05:21
task 0629a · claude/pensive-fermi-dohyg5 · queued 15 Dec 04:42 · seen 15 Dec 05:18
task 0584d · task/0584d-merge-train · queued 15 Dec 04:55 · seen 15 Dec 05:19
task 0628a · claude/great-keller-rne79z · queued 15 Dec 05:15 · seen 15 Dec 05:15

## Left the queue

- 12 Dec 05:40 task 0549a passed over: its session stopped waiting (last seen 12 Dec 05:03)
