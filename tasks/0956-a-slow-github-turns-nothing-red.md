# 0956 – A slow GitHub turns nothing red

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Started by:** lead, 29 Dec 2026
**Files:** `.github/workflows/tests.yml`, `tools/ci_wait_build.py`, `ci_layout.py`, `ci_status.py`, in `merge_train.py` only how a red run is read; their tests; `docs/dev/github-runs.md`. No version (`--no-version`).

**Tonight** (28 – 29 Dec, about 26 full runs at once) not one of these was a fault of a task, and each cost its run an hour or more:

| What happened | Seen |
| --- | --- |
| **The Windows pieces give up after 15 minutes of waiting for the installer, while the build job itself still waits for a Linux machine.** Then the next six start and wait in vain too | 0888b 52412494926 · 0870d 52416581449 · 0939 52415025290 · 0930a 52415030742 · 0946 52415037032 (six each at 02:03) · 0943 52417011396 · 0937 52416943792 · 0864a 52416492360 (16 each) |
| The checkout hangs (`git fetch`, "orphan process git-remote-https") until the piece's 15 minutes are over | train 0.2.709 r8 · 0907a suite 15 |
| The same in the precheck, 10 minutes: the whole run is over before it began | 0947 52413088960 · 0890c 52411383995 |
| A push that never got a run | 0883m `dbf2a72a`, 29 Dec 00:20:46 UTC |

1. **The wait for the installer counts from the moment the build job starts**, not from the piece's own start; a Windows machine does not stand idle for it when the build has no machine yet (the build first, or the pieces after it when the queue is long: measure what it costs a quiet run, today's gain of task 0583a stays there).
   A build that failed is still said at once.
2. **A checkout that hangs is stopped after about 2 minutes and tried again**, twice, in every job, the precheck first of all. What is lost: 2 minutes, not the run.
3. `ci_status.py --wait`: no run for this commit after 5 minutes → it says so and what to do (an empty commit, push), instead of showing the older run.
4. The train and `--red` name these four as "GitHub, not the task", and the train re-runs only those pieces.

**Done when** also: a try-out run in which the build job starts 20 minutes late ends green; one with a checkout that hangs once, too (a stand-in for `git` that sleeps); a quiet full run takes no longer than before (numbers of three runs before and after, `tools/ci_usage.py`).
**Independent check: yes** (a subagent that did not write it reads the workflow for a way in which a real fault could now look green).

---

## Report
