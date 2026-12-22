# 0770 – GitHub cost against a test machine of our own

22 Dec 2026. GitHub's numbers: every run of 1 – 17 Dec. The machine's numbers: your main PC, all 131 pieces, 21 Dec.
The way of testing and the server come from study 0788, the prices from 0789. Euro without VAT.

## Short answer

- **Going private and testing as today on GitHub costs ~$34,000 a month.** With 0788's new way (only the tests that can
  have changed, everything in the train) still **at least ~$9,000** at 50 requests a day.
- **Your main PC needs 77 min for a full run** (measured, 6 pieces at a time). GitHub: 11 min on ~150 machines at once.
- **Recommended: 0789's list B, ~€5,600** (2 x 32 cores, 256 GB): a full run in ~26 min, 50 requests a day. It costs less than
  one month of GitHub at that pace. Rent such a machine for one day first (0788, ~€50): its speed is worked out, not measured.
- **The spare 11600K board cannot carry the day** (~3½ hours a full run). It is good for trying the set-up and for the night run.
- **A graphics card for the tests: still unknown.** Both of your runs used the RTX 3090 (section 2), so they cannot show what it saves.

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

## 2. What a full run needs on one machine (measured on your main PC)

Ryzen 9 9900X (12 cores / 24 threads), Ubuntu in WSL2 with 41 GB, 6 pieces at a time:

| | |
| --- | --- |
| Time | **77 min** for all 131 Linux pieces |
| Work | 22.3 processor-hours, the processor 77 % busy |
| Memory | 23 GB at most; the largest piece 7 GB |
| Disk | 10 GB in use at most, 140 GB written in all |
| Passed | 113 of 131; the other 18 did (nearly) all their work, so the time is good for sizing |

**Correction: this run was not "without the card".** The switch I had made only told the app not to *expect* a card; Cycles found the
RTX 3090 and rendered on it in both runs (it stands in 32 of the 131 logs). So:
- "30.8 → 30.5 min, the card saves no time" compared the card with itself. **What a card saves is not measured.**
- Without any card a full run is longer: 0788 found up to ~2.7 processor-hours of rendering in it. **Expected: ~85 min instead of 77.**
- 0788's numbers for the EPYC servers come from GitHub's machines, which have no card: they stay as they are. Its rows for
  desktop processors come from this run and are up to ~12 % too hopeful.

The tool now really hides the card and says so when a piece still used it. One more night would give the answer (`OWNER-STEPS.md`,
"One more run"); **the choice of machine does not wait for it.**

**Other sizes,** worked out from your run (`tools/local_sizing.py`), each core as fast as yours, renders on a card:

| Threads (cores) | 12 (6) | 16 (8) | 24 (12) | 48 (24) |
| --- | ---: | ---: | ---: | ---: |
| 32 GB | 152 min | 114 min | 75 min | 40 min (waits for memory) |
| 64 GB | 152 min | 114 min | 74 min | 33 min |

32 GB is enough up to 12 cores, 64 GB for 24. More than that is for renders and for test folders in memory (0788).

## 3. The machine

"New way" = only the tests that can have changed: on average 54 % of the work (0788).

| | Machine | Cost | Full run | New way, average | Carries |
| --- | --- | ---: | ---: | ---: | --- |
| | Spare 11600K board, 32 GB, with the 2070 Super | €0 | ~210 min | ~115 min | ~6 full runs a day |
| | Main PC at night (10 hours) | €0 | 77 min (measured) | ~40 min | ~7 full runs a night |
| Cheaper | 0789's list A: 24 cores, 128 GB | ~€3,460 | ~69 min | ~41 min | ~20 requests a day |
| **Recommended** | **0789's list B: 2 x 32 cores, 256 GB** | **~€5,620** | **~26 min** | **~19 min** | **~50 requests a day** |
| Faster | 2 x 64 cores | not priced | ~15 min | ~13 min | ~90 a day |

- Only the 77 min is measured. The board: your run x PassMark's speed per thread (~3,340 against 4,671; without a card ~235 min).
  The servers: 0788's simulation, ± 30 %.
- **Why B and not A:** 11 – 16 Dec had ~87 full runs a day. A cannot keep up with 50 requests, B does it in ~13 busy hours.
  A second processor later turns A into 48 cores (+ €1,275).
- **Order:** a rented day → buy → the spare board only as a place to try the set-up before the server is there.

**Against GitHub, private repository, per month** (4-core prices, section 1):

| | 20 requests a day | 50 requests a day |
| --- | ---: | ---: |
| Full run for every request | ~$5,900 | ~$14,700 |
| New way + everything in the train (~4 / ~9 trains a day) | at least ~$3,700 | at least ~$9,000 |
| Own server: only the Windows parts at GitHub, in the train | ~$240 | ~$550 |

Enterprise's included $300 a month is not taken off. Electricity for B: ~13 hours a day at ~0.6 kW (my estimate, not measured) is
~€70 a month at €0.28 per kWh.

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
- The machine: `tasks/0788-study-testing-on-own-server.md`, `tasks/0788/SERVER-TABLE.md`, `tasks/0789/HARDWARE.md`. Speed per thread:
  [PassMark i5-11600K](https://www.cpubenchmark.net/cpu.php?id=4236), [Ryzen 9 9900X](https://www.cpubenchmark.net/cpu.php?id=6171)
  (from search results, 22 Dec 2026).
