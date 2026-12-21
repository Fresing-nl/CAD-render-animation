# 0770 – GitHub cost against a test box at home

**DRAFT (21 Dec 2026).** The GitHub numbers are final. The test-box numbers so far come from 7 test pieces measured on
the 4-core web machine; **they will be redone from your PCs' result files** (`OWNER-STEPS.md`).

## Short answer (draft)

- **Keeping today's tests on GitHub in a private repository costs about $1,100 a day** (11–16 Dec: ~$34,000 for 30
  such days). Almost all of it (98 %) is full runs: ~87 a day, ~$9.80 each.
  Enterprise's included $300 a month covers about one working day's runs.
- **One box at home cannot do today's 87 full runs a day.** A full run is ~19 processor-hours of work. GitHub does it
  in 11 min because it uses ~150 machines at once. On one 12-core / 24-thread machine it takes **~80 min** (worked
  out from the web machine's speed, not measured on your PCs yet). That is at most ~17 full runs a day.
- So going private means **fewer full runs**: lane runs while building (small), one full run at the merge. At 10 full
  runs a day, GitHub would cost ~$3,000 a month; a box (or two) at home costs electricity.

## 1. What the tests use on GitHub (measured: every run of 1–17 Dec)

`tasks/0770/minutes.py` (all 1,550 runs of `tests.yml` and their jobs, read from GitHub on 21 Dec). **Billed minutes**:
every job rounded up to a whole minute, re-runs included. Since 11 Dec (today's layout, ~150 jobs a full run):

| Run | Runs (11–17 Dec) | Linux min | Windows min | Jobs | At 4-core prices | At 2-core prices |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Full | 524 (485 on branches, 39 on `main`) | 650 | 92 | 146 | **$9.82** | $4.82 * |
| Catch-up | 19 | 172 | 5 | 39 | $2.17 | $1.08 * |
| Lane | 103 | 20 | 0 | 7 | $0.24 | $0.12 * |
| Docs | 154 | 6 | 7 | 7 | $0.23 | $0.11 * |
| Reuse (release) | 15 | 5 | 3 | 6 | $0.13 | $0.06 * |

(Median per run. * = the same minutes on GitHub's smaller 2-core runners. On those every job would take longer, so the
real cost there would be higher than shown.)

| Day | Runs | Linux min | Windows min | Cost at 4-core prices |
| --- | ---: | ---: | ---: | ---: |
| A quiet day, 9 Dec (older layout) | 48 | 12,511 | 1,069 | $174 |
| A normal day, median of 1–16 Dec (4 Dec) | 106 | 33,677 | 2,681 | $463 |
| A normal day since 11 Dec (12 Dec) | 188 | 97,403 | 14,339 | $1,484 |
| The busiest day, 15 Dec | 177 | 104,545 | 14,542 | $1,574 |
| **11–16 Dec, per day on average** | 136 | 75,625 | 10,656 | **$1,142** |

**Per month, private repository, GitHub's own runners** (30 days):

| Full runs a day | Today: ~87 | 20 | 10 | 5 |
| --- | ---: | ---: | ---: | ---: |
| On today's 4-core runners | ~$34,000 | ~$5,900 | ~$2,950 | ~$1,470 |
| Minus Enterprise's included $300 | ~$33,700 | ~$5,600 | ~$2,650 | ~$1,170 |

Plus **artifact storage**: a full run keeps ~0.6 GB of files for 14 days (run 49775651313: 153 files, 618 MB). At 87
runs a day that is ~750 GB stored. Above Enterprise's 50 GB this costs $0.25 per GB a month: **~$175 a month**. This is
an estimate from one run. Shorter keeping (e.g. 3 days) cuts it by ~4/5.

## 2. What a full run needs on one machine (draft: web machine, 7 of 132 pieces)

`tools/local_run.py --sample` on the web machine (Xeon 2.3 GHz, 4 cores, 16 GB), one piece at a time. Each piece took
3.1–7.2 min (GitHub's plan: 4.8–7.5), kept 1.1–3.2 cores busy, used 1.3–3.3 GB of memory and wrote 0.1–1.9 GB.
`tools/local_sizing.py` fills the other 125 pieces from these by kind. A full run's Linux part is then **~19
processor-hours** and writes ~120 GB in all (most of it deleted again as it goes).

| Threads (cores) | 6 (6) | 8 (4) | 12 (6) | 16 (8) | 24 (12) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full run, minutes (32 GB) | 230 | 321 | 183 | 128 | 89 (waits for memory) |
| Full run, minutes (64 GB) | 230 | 321 | 183 | 128 | 82 |

This assumes each thread is as fast as the web machine's. Your PCs are probably faster per thread; the result file
measures it. At 24 threads, up to 40 GB of memory and 17 GB of disk are in use at once.

**What a graphics card adds:** 19 places in the tests are skipped today because there is no graphics card. These are
2 EEVEE pictures, the graphics-card lines of the self-test and the PC check's graphics-card line. Your `--gpu` run
shows whether they pass and how much faster the render pieces get. *(Waiting for your run.)*

## 3. The box (to be finished with your numbers)

| Option | What | Full run (expected from the draft model) | Runs a day (24 h) |
| --- | --- | ---: | ---: |
| A: the spare board | 11600K, 6 cores / 12 threads, 32 GB, + the RTX 2070 Super | ~180 min × your speed per thread | ~8 |
| B: cheaper | your main PC overnight (12 / 24, 48 GB) – no new hardware | ~80 min × speed | (nights only) |
| C: faster | a new 16-core / 32-thread CPU, 64–96 GB | ~60 min × speed (to be worked out) | ~24 |

*The recommendation follows from your numbers:* the speed per thread, and whether 32 GB slows the spare board down.

## 4. One box as a self-hosted GitHub runner for the private repository

**Possible, and GitHub charges nothing for it**: self-hosted runners "are free to use with GitHub Actions, but you are
responsible for the cost of maintaining your runner machines". What
changes:
- In the workflow, `runs-on:` names the box (`[self-hosted, linux]`) instead of `ubuntu-latest`. That is a later task:
  this task changes no workflow.
- The box runs as many jobs at once as it has runner programs (e.g. 4–6). A full run's ~150 jobs then queue up, so a
  run takes about as long as `local_run.py` measures, not 11 min.
- Each job still does its own set-up. Blender and the Python packages should be installed on the box once, or every
  job downloads them again.

**Safety rules** (GitHub's own advice, plus the obvious ones):
1. **Private repository only.** GitHub: "We recommend that you only use self-hosted runners with private repositories"
   – on a public one, anybody's pull request could run code on your box.
2. Register it for this one repository, not for the whole organisation.
3. A user account of its own on the box, **without admin rights**. No personal files, keys or company shares on it.
4. On its own part of the network if possible (guest network / VLAN). It needs only outgoing HTTPS (port 443), no
   incoming port.
5. Clean up after every job: "ephemeral" runners take exactly one job each and are then wiped (GitHub recommends
   them). Keep the runner program up to date.

**Electricity:** watts under load × hours a day × your price per kWh. Example only: 200 W for 8 h a day is 1.6 kWh a
day. Measure the box with a plug meter during a run; the run's own minutes come from `local_run.py`.

## 5. The Windows parts

18 parts a full run (install, update, the PC check on Windows): **92 billed minutes, ~$2.00 a run** at GitHub's 4-core
Windows price. They change the user profile, Start menu and "Installed apps", so a home machine for them must be wiped
after every job (a Windows virtual machine reset to a checkpoint). Simplest: **keep them on GitHub's own Windows
runners and run them only on the merge path**. At 10 full runs a day that is ~$600 a month; once a day, ~$60 a month.

## Sources (read 21 Dec 2026, from GitHub's docs repository `github/docs`, branch `main`)

- `content/billing/reference/actions-runner-pricing.md` – per-minute prices: Linux 2-core $0.006, Windows 2-core
  $0.010; larger runners Linux 4-core $0.012, Windows 4-core $0.022; "rounds the minutes and partial minutes each job
  uses up to the nearest whole minute".
- `content/billing/concepts/product-billing/github-actions.md`, `data/reusables/billing/actions-included-quotas.md`,
  `compute-allowance-model.md` – included per month: Free $12, Pro / Team $18, Enterprise Cloud $300. Larger runners
  are billed even in public repositories; standard runners in public repositories are free. Self-hosted runners are
  free and do not use the included amount.
- `data/reusables/actions/supported-github-runners.md` – public repositories get 4 vCPU / 16 GB Linux and Windows.
- Storage: artifacts beyond the included amount (Enterprise 50 GB, Team 2 GB) at $0.25 per GB a month.
- `content/actions/concepts/runners/self-hosted-runners.md`, `content/actions/reference/runners/self-hosted-runners.md`,
  `data/reusables/actions/self-hosted-runner-security.md` – free to use, private repositories only, ephemeral runners,
  outbound 443.
