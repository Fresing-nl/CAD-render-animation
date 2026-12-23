# 0848 – The new cranes go in together: one Condition, small files

**Who:** worker · **Status:** open – can start (the owner's OK to the pictures of 0807b, c, d is there, 23 Dec) · **Branch:** the session's
**Started by:** lead, 22 Dec 2026, on reading the three reports side by side · **Model:** Opus · effort High (three branches into one; saved projects)
**Area:** everything 0807b, c and d changed. It lands all three; their own sessions do not queue.
**Before the first merge:** `git fetch`, and look at `tasks/TRAIN.md`: if one of the three was queued or has landed after all, take it out of the queue with a word to the owner, or start from the `main` that has it.
**State, 23 Dec 00:2x (lead):** b OK (23 Dec, after new wire slings), c OK (22 Dec). d made a round 3, full run 51193106331 on it green (real chain, round and web slings on the bed): **its pictures are OK too (owner, 23 Dec)**; its clash time, made cranes of unusual sizes and "Worn out" on the new gear were not looked at and are yours. Since 0813 (0.2.650) slings hang in the hook's steel: check the hooks of all 12 new cranes with it. b's last full run (51191807739) is red only in `crashstart`, the restart test of 0832.
**Branches, each with a green full run:** 0807b `claude/funny-franklin-8vno1q` · 0807c `claude/laughing-maxwell-ugvhnv` · 0807d `claude/focused-fermi-5rn3oq`

## Why

The owner's wish (worn cranes, more on them) went to three chats at once. Each did it well and by itself, so there are now:

- **three Conditions:** b `core/condition.py` + `blender/condition.py` (any machine) · c and d each `core/crane_wear.py` + `blender/crane_wear.py`, different code under one name, one tour stop name, one PC-check name;
- **three ways to write smaller STEP files:** `step_compact.py`, `step_small.py`, `common.write_step`;
- **too many megabytes:** the three new sets are 21.9 + 23.7 + 19.8 = **65 MB** (the lead, from the branches). Each report counted its own four and the old eight and stayed near 40, the test's limit.

A trial merge of any two stops in 11 – 19 files.

## Goal

All 12 new cranes in the app with one setting **Condition: New · Slightly worn · Worn out**, looking as in the pictures he said OK to, and an app that did not grow by 40 MB.

## Do

1. **Merge the three branches** onto `main`. The shapes hardly touch each other (`mobile*`, `crawler` + `lattice`, `knuckle` + `truck`); the shared files are the work.
2. **One Condition.** Compare the three on the same close shots of AT-100, CC-300 and KB-50: look, render time, what they store, the 3D page, a changed colour, a model update. Lead's advice, to be checked: b's way of storing it (numbers on the part, no extra materials, works on the user's own machine too) with c's and d's better knowledge of **where** each part wears, and the quickest shader (d measured 1.5 – 2 x, c 1.3 – 2.3 x a clean close shot). One module, one set of names, one tour stop, one PC-check line; the other two are gone without a trace.
3. Each finding of the three keeps its test: rust travels with the hoist rope, chrome never rusts, New is exactly the look before, nothing else in the project ages along.
4. **One STEP writer:** the one that gives the smallest file with the same shapes; all 12 written with it.
5. **Small files:** the crane files packed (the CC-1600 goes from 7.2 to 1.6 MB with plain gzip, tried by the lead) and unpacked by the reader or into the cache at first use. **Target: the 12 cranes in the install under 20 MB.** Placing a crane the first time no slower than in the three reports by more than 10 %. If packing is no good: say so with numbers, do not just raise the limit.
6. **The drum:** c found that the crane file's drum size is never read; b lists the same for mobile cranes. One fix for all.
7. The three sets of accessories stay as they are.
8. A subagent that did not write it: old projects with old cranes open and look the same; Condition through save, copy, undo, paint scheme, model update, 3D page, render queue.
9. Pictures for the owner **only if** the one Condition looks different from what he saw: the same three shots, before beside after.

## Done when

- [ ] one Condition, one writer, install size and times in a table
- [ ] every test of the three branches is there, or the report names why one went
- [ ] `changes/0848.md` tells it as one thing: "The cranes made again"; the three reports are in `tasks/0807-…`
- [ ] one green `[full run]`, report, queued

**After it:** 0807e, 0833e, 0835f, 0847b.
