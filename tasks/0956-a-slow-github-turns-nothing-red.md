# 0956 – A slow GitHub turns nothing red

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Started by:** lead, 29 Dec 2026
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

**Built** (branch `claude/awesome-galileo-fha246`; no version)
1. **Installer:** a Windows piece waits up to 60 min for the build to get a machine, then up to 26 min from its start; a failed
   build is said at once. When GitHub is short of machines (the precheck itself waited over a minute, or our jobs fill the
   places) the Windows pieces are only asked for after the build (`windows-late`), so none stands idle.
2. **Checkout:** stopped after 2 min, tried again twice, in every job that tests, the precheck first. The verdict has one try.
3. **`ci_status.py --wait`** says "NO RUN" after 5 min (exit 1) and gives the command that starts a full run by hand.
   **Not the brief's empty commit:** tried (`d5116d2e0`), GitHub starts no run for it – the workflow skips a push that changes no
   file (0745's report saw the same). The start by hand was tried too: the run came within 12 s.
4. **Train and `--red`:** the four causes are named "GitHub, not the task"; only those pieces run again.

**Try-outs** (a few pieces each, taken out again)

| Run | What | Result |
| --- | --- | --- |
| 52477554273 | `git` asleep once in the precheck, a Linux suite and every Windows piece; Windows after the build | green; each hung checkout stopped at 2:00, second try fine |
| 52481626139 | the same, and the build 20 min late (GitHub busy: Windows after the build) | **red**, only by two tests of this task that read the workflow file and met the try-out's own steps; all other pieces green |
| 52491298031 | the same, Windows machines made to wait while the build is late | green; they waited 19.5 min for the build – past the old limit of 15 |

**Independent check** (a subagent that did not write it): 9,450 combinations of the verdict, none green with a real fault. It found, all
mended and tested: the train could have started again without end in a long GitHub outage (now it stops after 3 trains); a
checkout that failed within seconds was called "hung"; "no machine" was said without knowing it; some Windows steps had no limit.

**Does a quiet run take longer? Not shown – the three quiet runs after are missing.** Before: 52449196026 16.2 min,
52444540006 16.1, 52435532682 23.6 (half busy). After, one full run: 52499319181, green at the first try, 171 jobs, 45.1 min – but
GitHub had up to 787 of our jobs at once (`ci_usage.py`) and a job waited 13.9 min for its machine in the middle (0.0 – 1.4
before), so its length says nothing. What can be compared is each job's own time (medians, minutes; before = those three):

| Job | Before | After |
| --- | --- | --- |
| Precheck | 1.4 / 1.4 / 1.9 | 1.5 |
| Build | 1.6 / 1.6 / 1.7 | 1.6 |
| Linux suite | 8.0 / 7.5 / 7.7 | 8.2 (other tests than before) |
| Linux real app | 8.3 / 8.1 / 8.4 | 8.7 (the same) |
| Windows piece | 8.7 / 8.5 / 8.4 | 6.4 (they started after the build, no waiting) |
| Checked out after (without the precheck) | 17 – 31 s | 20 – 26 s |

No job got visibly slower. In a quiet run the Windows pieces start as before, beside the build. **For the lead:** three
quiet full runs after the merge, `python3 tools/ci_usage.py --since <time>`; about 16 min is what it was.

**GitHub runs:** three try-outs, one lane run (stopped by the next push), one started by hand (stopped too), one `[full run]`.
**Tests:** `tests/test_slow_github_0956.py` (40) and the tests of the CI tools and the train, green here and in the full run.

**Open**
- The merge train's own workflow, the site's and the assets' still have the plain checkout.
- A lane run of only Windows pieces in the busy way may be taken for a docs run by the wait (up to 6 min longer; never green wrongly).

**Model:** Opus · Medium was right.
