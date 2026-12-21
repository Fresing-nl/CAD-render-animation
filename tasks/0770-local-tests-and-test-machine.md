# 0770 – The tests on our own PC, and what test machine to build

**Who:** worker (+ the owner, who runs it on his PCs) · **Status:** running · **Branch:** `claude/laughing-darwin-pji4cc` (the web session's branch)
**Started by:** lead, 21 Dec 2026 (owner 21 Dec 10:22: move away from a public repository; test locally; size the test
machine) · **Model:** Opus · effort High
**Area:** new files only: `tools/local_run.py`, `tools/local_sizing.py`, `tasks/0770/` (the sizing page and the
owner's steps); reads `tools/ci_layout.py`, `ci_precheck.py`, `ci_times.json`, `ci_layout_times.json`, `ci_usage.py`,
`.github/workflows/tests.yml` – **does not change them** (0584e owns the train and the precheck's plan).
**Not:** switching the repository to private, changing the workflows, buying anything. **Waits for:** nothing.

## Goal

The owner knows, with measured numbers, what a test machine needs (cores, memory, disk, graphics card) to run the full
test set at home in about the time GitHub takes today – and what keeping the tests on GitHub would cost once the
repository is private. He gets one page with a recommendation and two or three options.

## Background

- A full run on GitHub today is ~150–160 jobs ("pieces") on 4-core Linux runners without a graphics card, all at once,
  ~10–11 min wall time; the planner packs pieces from `ci_times.json`. Real-app pieces run Blender under xvfb. The
  Windows parts need Windows.
- Public repositories get these minutes free. **Private ones do not**: every job-minute counts against the plan's
  included minutes. The owner's PCs (owner's notes): main PC – 12 cores / 24 threads (AMD), 48 GB, RTX 3090; laptop – 6-core
  i5, RTX 3050 (the "modest PC" baseline); a spare 6-core 11600K board with 32 GB, no graphics card (the planned test
  box); a spare RTX 2070 Super may move into it.
- The PCs run Windows. The test set is Linux-first.

## Do

1. **Minutes:** from `ci_usage.py` (or the runs' own job times) the slot-minutes of one full run, of a lane / catch-up
   / docs run, and of a normal day and a busy day in December. With today's GitHub prices and the included minutes of
   the plans the organisation could be on (look them up, give the page and its date), what a private repository would
   cost per month. Numbers only, no guess without its source.
2. **`tools/local_run.py`:** runs the pieces of a full run (the same plan as `ci_layout.py`) on one Linux machine, N at
   a time, and writes per piece: wall time, CPU time, peak memory, disk written, and the run's total. A `--only` /
   `--max-parallel` option, a resume after a stop. Plain Ubuntu 24.04 – also inside **WSL2** on Windows, so the owner
   can measure on his main PC and laptop without reinstalling anything. A `--gpu` option that runs the real-app and
   render pieces with the graphics card (Cycles on CUDA / OptiX, EEVEE) where today they run without one – and says
   which tests could check more with a card.
3. **The owner's steps** (`tasks/0770/OWNER-STEPS.md`, short, click by click): install WSL2 + Ubuntu, one command to set
   up, one to run, where the result file is, how to send it back (paste the file into the lead chat or push it to the
   branch). Then stop with **"WAITING FOR YOU:"** and push the branch first.
4. **`tools/local_sizing.py`** reads the result files and works out: the time of a full run at 6, 8, 12, 16, 24
   threads and 32 / 64 / 96 GB; where memory or disk stops it; what a card adds. Try it on the web machine's own run
   first (4 cores) so it works before the owner's numbers come.
5. **The page** (`tasks/0770/SIZING.md`, one page): GitHub cost vs a test box; the recommended box (built from the
   spare 11600K board, or a new CPU if the numbers say so) and two cheaper / faster options; whether one box can be a
   **self-hosted GitHub Actions runner** for the private repository, so the workflows stay as they are (what changes,
   what it costs in electricity, the safety rules for a self-hosted runner); what the Windows parts need.

## Done when

- [ ] the minutes and the private-repository cost, with sources
- [ ] `local_run.py` + `local_sizing.py` run on the web machine; their own small tests green (lane run)
- [ ] the owner's results from at least the main PC read in; the page written with his numbers
- [ ] merged after a green run; report below filled in (no version: tools and task files only)

---

## Report (filled in by the chat that did the task)
