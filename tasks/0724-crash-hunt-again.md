# 0724 – Crash hunt again: what stops the app since 14 Dec

**Who:** worker · **Model:** Opus · effort Medium (a study with a ready harness) · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (0670 choice 4 ★: again after the fixes, then about every two weeks)
**Area:** findings only: `tasks/0724-*.md`, `tasks/0724/`; harness changes in `tasks/0670/` on the branch. No app code on `main`.

Pushes to `main` touch only this task's files and its row, each `[skip ci]`.

## Goal

The owner starts real animation work with the app after New Year. Find what makes it stop or lose work before he does.

## Background

- 0670 hunted on 14 Dec (`tasks/0670/`: `hunt_driver.py`, `hunt_run.py`, `make_cases.py`, `op_inventory.py`, its repro files). Its crashes were fixed in 0681, 0682, 0683, 0685 and 0722 (0723 went into 0722); small faults in 0684.
- More than 80 versions came after it. New since then, among others: Find joints, the cable-lay additions (0532d, 0768), "Use this set-up on…" (0769, 0787), looks from words (0785), workshop presets and roofs, water, the lead windows (0786), own sling tables, the PIN.

## Do

1. **0670's cases again** on today's `main`: each one still fixed?
2. **New cases for everything new since 0.2.523** (CHANGELOG): Ctrl+Z and Ctrl+Shift+Z in the middle, save and open while a job runs, a window closed at a bad moment, a model update, the Client view switched on, two windows open.
3. **A working day in one run:** the public ship project and a big model, 200 mixed steps in a row, with a save every 20; five different seeds. Compare after each reopen: parts, joints, steps, looks.
4. **Every stop:** the shortest sequence, 3 of 3 times, the crash log's top lines, the file and function to blame, Blender's fault or ours.
5. **Lost work without a stop** counts as much as a crash.

## Done when

- [ ] table: case · times failed · shortest steps · cause · severity · proposed fix task (files, model, effort)
- [ ] fix rows grouped by files, so they can run side by side
- [ ] the five worst things to avoid until they are fixed, in plain words for the owner
- [ ] this row "done – findings", pushed to `main` `[skip ci]`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
