# 0788 – Study: a new way of testing on our own server

**Who:** worker · **Model:** Opus · effort High (test and release tooling) · **Status:** running (claude/keen-pascal-cnlr1p)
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

- [ ] idea 1 replayed on real runs, with every missed failure named
- [ ] prototype of the recommended way on the branch, timed on the web machine
- [ ] an independent subagent tried to make it skip a test that should have run
- [ ] server requirement as numbers: cores, memory, disk, cards
- [ ] report below, this row "done – findings", pushed to `main` `[skip ci]`

## Lead's addition (22 Dec) – not the smallest server, the best value

- **Owner, 22 Dec:** the machine "does not need to be as small as possible, it needs to be affordable, while giving good performance": €3,000 – 8,000 at the start, later more memory, graphics cards and a second processor. DDR4 generation (AMD EPYC 7002 / 7003).
- Replace "the smallest server that carries it" by: **what the tests gain** from 32, 64 and 2 × 64 cores, from fast cores against many cores, from 64 / 128 / 256 GB (and from 2, 4 or 8 filled memory places), and **the point where more money stops helping**.
- Before anything is bought: a plan for one day on a rented machine of the recommended kind with `tools/local_run.py` (price first; the owner decides).
- 0789 owns the shopping list; this task gives it the numbers.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
