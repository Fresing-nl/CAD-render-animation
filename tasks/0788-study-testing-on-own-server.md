# 0788 – Study: a new way of testing on our own server

**Who:** worker · **Model:** Opus · effort High (test and release tooling) · **Status:** done – findings (22 Dec; prototype on claude/keen-pascal-cnlr1p, never merged)
**Area:** findings only: `tasks/0788-*.md`, `tasks/0788/`; prototype on its own branch only. No app code on `main`, no workflow changed, nothing bought.
Reads 0770's branch `claude/laughing-darwin-pji4cc` (`SIZING.md`, `tools/local_run.py`) and 0659.

**This repository is public:** nothing in it about the owner's home, network or customers. Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

Every task can get a full answer ("does anything break?") as often as it wants, on one server of our own, without waiting an hour. No loss of what the tests catch today.

## Background (measured)

- A full run is ~19 processor-hours for its Linux part (0770, web machine). GitHub spreads it over ~150 machines in ~11 min. **Measured 21 Dec on the owner's PC (Ryzen 9 9900X, 12 cores, WSL2, without the graphics card): 131 pieces in 77.1 min, 22.3 processor-hours, 23 GB memory at most, 6 pieces at once, processor 77 % busy.** Five of the 18 pieces that did not pass failed only on fixed speed limits, because other pieces ran beside them.
- 11–16 Dec: ~87 full runs a day, 81 of them on branches.
- Two green full runs of 21 Dec (50892276344, 50891327799): 734 and 717 job-minutes, of which ~19 % is not the job's main step (set-up, downloads, waiting). The same set-up is repeated ~150 times.
- Pieces use 1.1–3.2 cores: the tests are limited by the processor. Only 19 places are skipped today for lack of a graphics card.
- "The full run only in the merge train" (way A) was judged too limiting by the owner (21 Dec).

## Do – measure each idea, alone and together

1. **Skip what cannot have changed.** Record per test which source files, data files and versions it really uses; a test whose inputs are unchanged since its last green result keeps that result. Replay the full runs of 11–21 Dec: how many processor-hours remain per run, and which real failures would have been missed? Blender, data files, Python packages and test order count as inputs. A nightly full run without skipping as the safety net.
2. **Set up once.** Blender, packages, the test models and the demo ready on the server; what is left of the ~19 %?
3. **Many tests in one Blender** where they do not disturb each other; which do?
4. **Most likely to fail first,** and stop early on a clear fault.
5. **Graphics cards:** which pieces render on the processor today, what they take on a card (0770's `--gpu` result, when it is there – expected 22 Dec; do not wait for it), and whether pictures stay comparable. Say plainly how much of the 19 hours a card can take over.
6. **What runs when:** compare A (full only in the train), B (one per task + train) and the new way at 20, 50 and 90 requests a day on 16, 32 and 48 cores: minutes of waiting, hours busy, faults found late.
7. **Speed checks** (time limits in ms or s) apart from the rest, on a quiet machine: which tests are they, and when do they run?
8. **Windows parts:** stay at GitHub (92 billed minutes a full run), or a Windows virtual machine reset after each job.

## Report

In short · a table per idea (hours saved, risk, work) · the recommended way · the smallest server that carries it · proposed build tasks · at most 5 choices for the owner.

## Done when

- [x] idea 1 replayed on real runs, with every missed failure named
- [x] prototype of the recommended way on the branch, timed on the web machine
- [x] an independent subagent tried to make it skip a test that should have run
- [x] server requirement as numbers: cores, memory, disk, cards
- [x] report below, this row "done – findings", pushed to `main` `[skip ci]`

## Lead's addition (22 Dec) – not the smallest server, the best value

- **Owner, 22 Dec:** the machine "does not need to be as small as possible, it needs to be affordable, while giving good performance": €3,000 – 8,000 at the start, later more memory, graphics cards and a second processor. DDR4 generation (AMD EPYC 7002 / 7003).
- Replace "the smallest server that carries it" by: **what the tests gain** from 32, 64 and 2 × 64 cores, from fast cores against many cores, from 64 / 128 / 256 GB (and from 2, 4 or 8 filled memory places), and **the point where more money stops helping**.
- Before anything is bought: a plan for one day on a rented machine of the recommended kind with `tools/local_run.py` (price first; the owner decides).
- 0789 owns the shopping list; this task gives it the numbers.

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker (claude/keen-pascal-cnlr1p), 22 Dec 2026 · Opus · High.

### In short

- **A test only has to run again when something it uses has changed.** Played again on the 605 full runs of 11 – 21 Dec, that takes a full
  run from 19.6 to **10.5 processor-hours on average** (half of the runs: 8.5 or less).
- **What it would have missed: 3 of 333 real red results**, all named below. One was a fault in the test itself, two were "a list or
  a lesson got a new entry and another test counts it". The full run in the train finds those before `main` does.
- It also would not have run 122 red results that were no fault: tests that measure time, or fail by chance, or on a date.
- **A red answer comes first:** with the likely tests in front, half of the real faults show after **1 – 2 minutes**, not at the end.
- **The machine: 64 cores of the EPYC 7003 kind (two processors of 32) with 256 GB.** At 50 requests a day: half answered within
  ~48 min, the train in ~30 min. 32 cores choke at 50 a day (5 h); 128 cores are needed only from about 90 a day. Simulated, ± 30 %.
- **A graphics card could take over up to ~6 of the 20 hours** – more than expected: half of the work of the real-app tests is drawing the
  window without a card. Measured is the share, not yet a card doing it: first a trial on the owner's PC, no card bought for tests now.
- **Not to be switched on blind.** An independent helper made the first version keep a test that should have run in 20 of 34 tries, and the
  repaired one again with 7 ordinary one-line mistakes. Those are closed too (that cost 8 of the 54 % saved), but a third round would
  probably find more. So: first two weeks where it only *says* what it would skip and everything still runs.

### What each idea brings

A full run today = 20.3 processor-hours of tests on GitHub's machines (17.8 – 23 h depending on the processor) + ~2.2 machine-hours of
set-up and waiting.

| Idea | Saves per request | Risk | Work |
| --- | --- | --- | --- |
| **1 Skip what cannot have changed** | **9.1 h of 19.6 (46 %)** on average; 11 h or more in half of the runs | 3 of 333 real reds seen only in the train or at night; new holes possible → trial weeks, nightly full run | large |
| **2 Set up once** | ~2.2 h of the ~2.3 h that is not testing (checkout, packages, Blender, waiting for the build) | small: each test keeps its own empty folders | medium |
| 3 Many tests in one Blender | at most ~5 % (a Blender start + switching the app on = 2.7 s) | tests disturb each other | **not worth it** |
| **4 Likely red first** | no hours; a red answer after 0.1 processor-hour instead of 6.5 (half of the red runs) | none | small |
| 4b Stop at the first red | ~11 h, but only in the 27 % that is red | the task sees one fault instead of all → rather let the rest wait behind other tasks | small |
| 5 Graphics card | up to ~6 h of 20.3 moved to the card (expected, not tried) | pictures differ in noise; one card shared by many tests | medium |
| **7 Speed checks apart** | no hours; 130 false reds in the 11 days gone | none when run alone at night | small |
| **1 + 2 + 4 + 7 together** | **~22 h → ~10.7 h, a red answer in minutes** | | |

**1 – how it works.** While a test runs, a recorder writes down every function that ran, every file it opened, looked for or listed, every
program it started (no measurable delay). The result is kept as long as all of that is the same – with the Blender version,
the Python packages, the test's own files and pytest's settings always counted. Test order no longer counts: every test file gets
its own process, home and temp folder (all 871 files ran that way, 870 green; the red one is under "Open points"). Three
things always run: a check that the whole app loads, switches on and has the same list of things Blender calls (30 s), 146 short tests that read the app's lists (0.88 h), and
anything without a record. Careful "same files" skipping alone saves only a quarter – nearly every test starts the whole app –; the gain
comes from counting the app's start-up code only where a test really leads to it. That is also where the risk sits.

A stricter setting (every start-up and load function counts for every test) leaves 12.4 h instead of 10.5 and misses 2 instead of 3.

**The prototype on the web machine** (4 cores): 9 test files the first time 158 s; again with nothing changed: decided in 1.3 s, all 9 kept, 31 s
with the load check. A change in the colour formula ran 7 of the 9; a dropped line in one tour stop only its own test.

**The 3 real faults it would have kept as green** (all others, 122, by name in `tasks/0788/REPLAY.md`):

| Test | When | What was wrong |
| --- | --- | --- |
| `test_workspaces_small_points` | 21 Dec 20:43 | a new function was missing in the animator's list |
| real app `anim_bars` | 21 Dec 20:46 | the crane lesson got steps; this test counts them |
| real app `owngear` | 21 Dec 22:01 | a fault in the test: it read another file than its Save wrote |

**3 – which tests disturb each other:** none needs another before it (all files ran alone). Sharing one Blender was not tried test by
test: the most it could win is ~5 %.

**5 – graphics cards.** Where the processor does a card's work (this web machine, samples; the hours are scaled up to a whole run):

| Part of a full run | Hours | A card's work in it | Sample |
| --- | ---: | --- | --- |
| Real-app tests: drawing the window | 6.4 | **53 % = ~3.4 h** | 7 of 146 tests |
| Test tour: rendered pictures | 1.6 | 87 % = up to ~1.4 h | 19 stops, picture-heavy ones: the real share is lower |
| PC check: rendered pictures | 1.9 | 38 % = ~0.7 h | 34 of 302 lines |
| Test suite: rendered pictures | 9.9 | 6 % = ~0.6 h | 42 of the 168 files that can render |
| PC check Heavy | 0.4 | not measured | |
| **Together** | **20.3** | **up to ~6 h (30 %)** | |

What nobody has tried: whether the virtual screen can use a card, and whether 100 small pictures at once are quicker on one card. Pictures: a card
and a processor give the same picture with other noise, so tests that compare numbers need a wider limit or their own numbers; the nightly run stays
on the processor as the reference. 0770's result with the card was not there yet on 22 Dec. **Safe to say: at least 14 of the 20 hours stay processor work.**

**6 – what runs when.** Half of the requests answered within … (simulated, ± 30 %; all numbers and 16 – 128 cores in
`tasks/0788/SERVER-TABLE.md`):

| Requests a day | Way | 16 cores | 32 cores | 48 cores | **64 cores (2 x 32)** | 128 cores |
| ---: | --- | --- | --- | --- | --- | --- |
| 20 | A: only the train | 105 min | 53 min | 37 min | 26 min | 15 min |
| 20 | B: one a task | 5 h | 61 min | 37 min | 26 min | 15 min |
| 20 | **new: every request** | 4 h | 52 min | 35 min | **23 min** | 14 min |
| 50 | A | 4 h | 58 min | 37 min | 26 min | 15 min |
| 50 | B | cannot | cannot | 3 h | 94 min | 29 min |
| 50 | **new** | cannot | cannot (26 h a day) | 101 min | **48 min** | 18 min |
| 90 | A | cannot | 5 h | 90 min | 38 min | 15 min |
| 90 | B | cannot | cannot | cannot | cannot | 48 min |
| 90 | **new** | cannot | cannot | cannot | cannot (29 h a day) | 57 min |

The new way is not much quicker per answer than B on a quiet day; the difference is that B answers one run a task and the new way **every** push, and
that a real fault shows first: half of them within 1 – 2 minutes with 64 cores (B: 18 min at 20 a day, 2 h at 50).

A = the train's own time (tasks hear nothing before it). Faults found late: **A** all of them (27 % of the runs were really red: with three tasks on a
train most trains would go red first); **B** those of a task's later pushes; **new** 3 of 333, in the train or at night. In the simulation nothing is
cancelled; today's rule "a newer push stops the older run" makes 90 a day lighter than shown (not measured).

**7 – speed checks.** 114 checks in 85 test files compare a time with a limit (`tasks/0788/SPEED-CHECKS.md`); 4 of them made nearly all the
trouble: `test_drag_is_no_slower_with_the_plan`, `test_wind_speed_ten_layers_twenty_turns`, `test_the_menu_draws_fast_…`, `test_the_share_bars`.
On the server they run apart: at night, one after another, with nothing beside them, plus once in a train that touches their code. By
day a speed check never makes a task red.

**8 – Windows stays at GitHub.** 89 machine-minutes over 18 jobs (92 billed). In 576 full runs not one was red in a Windows part alone.
So: only when Windows code changed, and in every train – at 50 requests a day about 9 trains, ~850 billed minutes instead of ~4,600. (Public
repository: GitHub charges nothing today.) A Windows machine of our own, wiped after every job, costs cores, a licence and upkeep for a part that finds
almost nothing alone.

### The recommended way

1. A task pushes → the server answers: load check, guard tests, likely red ones, then everything that can have changed.
2. The merge train always runs **everything**, and goes before all else. `main` never rests on a kept result.
3. Every night: everything once more, then the speed checks alone. It renews all records and finds dates and other surprises.
4. First red → the task hears it at once; its remaining tests go behind those of other tasks.
5. Windows parts at GitHub, in the train and for Windows code. GitHub stays as the spare when the server is off.
6. Tests run in a virtual machine beside the owner's renders (0789's rule): they run whatever a branch holds.

### The machine: what more money buys (lead's addition)

| | 16 | 24 (list A of 0789) | 32 | 48 | **2 x 32 (list B)** | 64 in one | 2 x 64 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Full run on an idle machine | 105 min | ~70 min | 53 | 37 | **26** | 29 | 15 |
| 20 requests a day, half within | 4 h | 87 min | 52 | 35 | **23** | 25 | 14 |
| 50 a day, half within | cannot | cannot | cannot | 101 min | **48** | 56 | 18 |
| Busy at 50 a day | – | 34 h | 26 h | 18 h | **13 h** | 14 h | 7 h |

- **Where more stops helping: 64 cores.** From 32 to 64: at 50 a day "cannot keep up" becomes 48 min. From 64 to 128: 9 minutes less at 20 a day, 30 at 50. Only at
  ~90 a day are 64 too few. Below ~10 – 15 minutes nothing helps: the longest single tests decide.
- **Fast or many cores:** a fast desktop with 16 cores (Ryzen 9950X) does what 32 EPYC cores do (51 against 53 min). It cannot grow and
  has no room for many cards or 256 GB of cheap memory. The older 7002 kind is ~20 % slower a core.
- **Memory: ~1 GB per busy thread** (measured on the owner's PC: 23 GB at 24 threads). 64 GB carries 24 cores, 128 GB 48 cores (or 64 just), **256 GB carries
  64 cores + ~20 GB of test folders in memory + ~100 GB for renders.**
- **Fill all eight memory places per processor:** with two, a processor has a quarter of its memory speed
  ([Lenovo](https://lenovopress.lenovo.com/lp1268.pdf)). Slower memory (2666 instead of 3200, 0789's question) will cost a few per cent at most, I expect: two tests beside three programs that copy memory flat out
  took only 2 – 4 % more processor time than beside three that merely compute (web machine).
- **Disk:** a full run writes ~120 GB (0770); 50 requests a day ~4 TB. Put the test folders in memory, keep 1 TB of disk for Blender, the
  records and the results. A home SSD wears out in about a year otherwise (estimate).
- **Cards for the tests: none now.** 0789 plans one cheap card for the test machine anyway; idea 5's trial says whether it earns its place.
- For 0789: this fits its **list B** (2 x 7513, 256 GB, ~€5,600). Starting with one 7513 and 128 GB works for ~20 requests a day, and the
  second one doubles it.

### Before anything is bought: one day on a rented machine

**Machine:** Amazon `c6a.metal`, Frankfurt: two EPYC processors of the same generation, 96 cores, 384 GB, nobody else on it. **~€7.20 an hour**
($8.38 – [Spare Cores](https://sparecores.com/server/aws/c6a.metal), read 22 Dec, look again on the day): **6 hours + disk ≈ €45 – 50** without
VAT. It holds only this public repository. An Amazon account needs its limit raised for 192 threads first (ask a day or two before).

| Hour | What (`tools/local_run.py`, 0770's branch) | Answers |
| --- | --- | --- |
| 0 – 0.7 | `--setup`; `--sample` | does everything run? |
| 0.7 – 1.5 | full run, 32 cores of one processor | 53 min expected |
| 1.5 – 2 | full run, 64 cores (32 + 32) | **26 expected; above 40 → the table is too hopeful, look again before buying** |
| 2 – 2.4 | full run, all 96 | where the longest tests stop it |
| 2.4 – 3 | the same 64 cores, test folders in memory | what the disk costs |
| 3 – 5 | the prototype: 20 real changes one after another, then 10 at once | the "new" column |
| 5 – 6 | the speed checks alone and beside a full run; the memory peak | idea 7, memory |

Then switch it off and delete it – it costs money until deleted. A worker prepares the commands; the owner starts the machine, or lends a key made for that day.

### Proposed build tasks

| | Task | Model · effort | Waits for |
| --- | --- | --- | --- |
| T1 | The tests that fail by chance, by clock or by date (list in REPLAY.md), and `Reach.state`'s race. **Helps today, without a server** | Sonnet · Medium | – |
| T2 | Cut the 5 longest test files (31, 17, 10, 7 and 6 min) into pieces of ≤ 5 min | Sonnet · Medium | – |
| T3 | The skipping in **trial at GitHub**: every full run records, says what it would have kept, runs everything; a weekly list of what it would have missed | Opus · High | T1 |
| T4 | The rented day | Opus · Medium | choice 3 |
| T5 | The server: test machine, one clean process per test file, prepared folders, queue (train, then first answers, then the rest), answer on the commit, night run | Opus · High | T4, the machine, 0789 R5 |
| T6 | Switch the skipping on for branches after 2 weeks with no unexplained miss | Opus · High | T3, T5 |
| T7 | One trial on the owner's PC: real-app tests with the window on the RTX 3090, small renders on the card | Opus · Medium | 0770 |

### Choices for the owner

**Picked 23 Dec 2026: 1 – 3 all ★** (machine: must be able to grow to 128 cores and more cards → 0876a). 4: the trial goes ahead as 0876b → 0877b, everything still runs. 5: ★ until he says otherwise. Build: 0876, 0877.

1. **Way:** the new way ★ · B (one full run a task) · A.
2. **Machine for the tests:** 2 x 32 cores, 256 GB ★ · 32 cores + 128 GB now, the second later · 2 x 64 cores.
3. **Rent a machine for a day first (~€50):** yes ★ · no.
4. **Start the trial at GitHub now (T1 – T3), before there is a server:** yes ★ · wait.
5. **Windows parts:** at GitHub, only in the train and for Windows code ★ · as today · a Windows machine of our own.

### Tested and measured

- **Runs:** 914 runs of 11 – 21 Dec read (jobs, logs); 576 full runs, 158 of them red with a real fault, 162 green only after a re-run.
- **GitHub, my branch: 2 full runs** – the first showed what the recorder missed, the second is the record the replay uses; in both every test file ran alone. No workflow changed.
- **Web machine, 4 cores:** replay, simulation, the prototype, 42 render files, 7 real-app tests, 34 PC-check lines, 19 tour stops.
- **Not measured:** any EPYC server as a whole, a graphics card, memory speed on a real server, the skipping on whole runs in daily use.
- **Subagent: one**, which did not write the code, told to break the skipping. Round 1: 34 changes, 20 kept wrongly. Round 2 on the repaired
  version: 19 of those 20 closed; of 18 new changes 7 one-line mistakes were still kept (for example a wrong conversion factor for cm).
  All repaired; I tried those again: each one now makes its test run. The 20th (only the version number changed) is checked by the precheck
  already. It did not reach: default values of settings, timers, order-only changes.
- **Model and effort:** Opus · High was right: the first three ways to compare looked fine and saved little or let faults through.

**What changed:** nothing in the app, no workflow. On `main`: this file, `tasks/0788/` (REPLAY, SERVER-TABLE, SPEED-CHECKS). On the branch
`claude/keen-pascal-cnlr1p` only (never to be merged): the prototype `tools/testsel/` and the scripts behind the numbers, `tasks/0788/scripts/`.

**Open points / follow-up tasks:**

- `core/locations.py`, `Reach.state`: `test_an_unreachable_folder_is_never_waited_for` was red in both of my runs, never on 11 – 21 Dec. Probably a real tiny
  race: the answer is there a moment before it is written down. Harmless so far; into T1.
- PC-check line `assets.picker` was red in both of my runs ("360° photo of your own is not in its tab"): cause not found, perhaps the recorder.
- `test_toolbox` and `test_toolbox_independent` hold fixed dates and turned every branch red on the morning of 21 Dec. Only a nightly run finds that kind.
- Prices of the rented machine come from listing sites, not from Amazon's own page.
