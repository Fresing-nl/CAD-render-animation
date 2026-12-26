# 0770 – The tests on our own PC, and what test machine to build

**Who:** worker (+ the owner, who runs it on his PCs) · **Status:** done · **Branch:** `claude/ecstatic-turing-umwhx3` (continued from `claude/laughing-darwin-pji4cc`)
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

- [x] the minutes and the private-repository cost, with sources
- [x] `local_run.py` + `local_sizing.py` run on the web machine; their own small tests green (lane run)
- [x] the owner's results from at least the main PC read in; the page written with his numbers
- [x] merged after a green run; report below filled in (no version: tools and task files only)

---

## Report (filled in by the chat that did the task)

**Done, 22 Dec 2026** (worker, `claude/ecstatic-turing-umwhx3`) · Opus · High.

- **The page is finished:** `tasks/0770/SIZING.md`. Main PC, measured: a full run's 131 Linux pieces in 77 min, 22.3 processor-hours, 23 GB
  memory. Recommendation: 0789's list B (2 x 32 cores, 256 GB, ~€5,620) after a rented day; the spare board only for trying and the night run.
- **The run "without the card" used the card.** `FRESING_SELFTEST_NO_GPU` does not stop Cycles from using a card it finds: both runs rendered on the
  RTX 3090. So "the card saves no time" is withdrawn – not measured. Without a card ~85 min is expected (0788's share of rendering).
- **Repaired in `tools/local_run.py`:** without `--gpu` the card is hidden (and a piece that still used one is named at the end); with `--gpu` no piece
  sees the PC's own screen (the cause of the 52 stopped pieces); `--setup` installs and checks Node.js and xdotool; Ubuntu's certificates are given to
  the Python taken from Blender (piece 4 in the second run).
- **`ci_update_test.start_xvfb`** (r42): not a lack of numbers – in WSL2 the folder for screens' socket files is read-only. It now also reads the nameless
  socket and notices when another program took the number. `ui_test_crash_start.py` uses it too (its own way gives no screen at all there).
- **`tools/local_sizing.py`:** the card comparison counts only pieces that passed in both runs, and says so when the first run's card was not hidden; a
  failed piece that stopped early is no measure. **`tests/test_pccheck.py`** (47) holds on a PC with a card.
- **Tested:** `test_local_run.py` 16, `test_ci_tools.py` 173, precheck / waits / web set-up 16; real app crash start 16/16, in-app update 74/74 on the web
  machine; three screens started in a read-only folder in 0.3 s (every number failed before). **Not tested: hiding the card, and a
  `--gpu` run without the PC's screen – no machine here has a card.** The end-of-run note shows whether it worked.
- **Left open:** what a card saves (0788's T7; the owner's steps have the one line). `test_maker_doors::test_doors_on_a_big_scene`, `ui_test_anim_bars.py`
  (2 ms) and `ui_test_gear_nodes.py` (50 ms) miss their time limits with 6 pieces side by side: 0788's idea 7 (speed checks apart). EEVEE and
  the app's window stay on the processor also with `--gpu`.
- Runs: 2 full runs (51171067578 stopped by the second push, which added the certificates; 51171354243: 14.9 min, everything green but
  `crashstart` – the fixed 9 s of task 0832 on slow runners: red in four tries, green in the fifth; red in 4 of 10 other branches' and train runs that evening too; only that job run again) and 1 lane run on 21 Dec. Subagents: none. Model and effort were right for the first half; the second half would have done with Medium.

### State before (21 Dec)

**State 21 Dec 2026 (waiting for the owner's numbers).** Done so far, on the branch `claude/laughing-darwin-pji4cc`:

- **Minutes** (`tasks/0770/minutes.py`, every run of `tests.yml` 1–17 Dec and its jobs; billed = each job rounded up
  to a minute): since 11 Dec a full run is 650 Linux + 92 Windows billed min (146 jobs), $9.82 at GitHub's 4-core
  prices; lane 20 min $0.24, catch-up 172 + 5 min $2.17, docs 6 + 7 min $0.23. 11–16 Dec: 136 runs a day, ~87 of them
  full (485 on branches, 39 on `main` in 6 days), $1,142 a day; full runs are 98 % of the minutes. Prices and included
  amounts from GitHub's docs repository read 21 Dec 2026 (sources in `SIZING.md`).
- **`tools/local_run.py`** and **`tools/local_sizing.py`** + `tests/test_local_run.py` (13 tests, 4.6 s). `--setup`
  tried on a bare machine (only Python 3.12, empty home): Blender, a venv made from Blender's own Python 3.13 and the
  wheels, "ready" – it found and fixed a venv made through a link (no pip). `--sample` on the web machine: 7 pieces,
  31 min, each 3.1–7.2 min (GitHub plan 4.8–7.5), 1.1–3.2 cores, ≤ 3.3 GB; kept in `tasks/0770/results/`.
  Sizing on it: a full run's Linux part ≈ 19 processor-hours (web machine speed), ~82 min at 12 cores / 24 threads.
- **`tasks/0770/OWNER-STEPS.md`** (WSL2, one set-up command, one run command, result.json back into the lead chat) and
  a draft **`tasks/0770/SIZING.md`** with the GitHub side final and the box side from the web machine.
- `tools/ci_times.json`: one line added for the new test file (5.0 s). Without it the plan counted the new file as 30 s
  and made 150 jobs, above `test_ci_tools`'s ceiling of 149 – `main`'s plan sits exactly at that ceiling (lead: the
  next new test file of any task hits it).
- Runs so far: 1 (lane, green, 50786722437). Subagents: none.

**To continue (a new session: "… and continue task 0770 from its branch"):** read the owner's `result.json` files
into `tasks/0770/results/` (name them after the PC), run `~/venv/bin/python tools/local_sizing.py <files> --markdown`
(and `--gpu-run <the -gpu file>`), finish sections 2 and 3 of `SIZING.md` with his numbers and the recommendation,
then the merge path of CLAUDE.md section 2 with `--no-version` (no version: tools and task files only).
