# 1010 – A scale model that moves: it goes together, it holds, it prints

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** the session's
**Started by:** lead, 30 Dec 2026, 02:1x, from `tasks/1007/b/REVIEW-2nd.md` · **Area:** `core/print_*.py`, `blender/print_model.py`, `ops_print_model.py`, `chain_make.py` (only what tells a made loop); guide `060-import.md`; tests. 1000j (second AI) waits for this task: same files.
**Starts from:** `main` + 0990a's green branch `claude/nice-ritchie-6jqam1` + 1006d's `task/1006d-print-no-flat-triangles` (both wait for the train; only the task list clashes). Queue when both are on `main`.

## Goal

The owner chooses his machine, a scale and his printer, and gets files whose joints go together by hand, move, and do not fall apart when somebody handles the model fifty times. What cannot be made so is said **before** he prints, with what to buy instead. **Needed by 4 January.**

## Background

The second AI went the whole way by the guide alone and played every joint on the printed shapes. Its ten findings, the way to repeat each, the measures and its table of ten fixes are the source; read that file whole, it is not copied here. The numbers below are its findings' numbers. Checked by the lead: 1 (the lost spacing) is mended in 1006d.

## What to do, in this order, a push after each

1. **2 – printed in place stays in one piece.** The two halves of a captive joint are one thing from the joint to the bed, the check and the sheet. The sheet never says "glue" about faces that turn.
2. **3 – screws and nuts have a body.** Head, nut and the way in for the screwdriver are tested against **all** finished parts, through the whole travel. No room: another length, the head sunk on the fixed side, or "buy an axle Ø… with clips", never a joint that is called free and is not.
3. **4, 5 – the slide goes in and stays in.** The way in is cut for the body **with** its rib; entry tested from both ends. The head's hold on the lips is a number with a least value (say which and why), over the gap ± 0.15 mm; under it the lips grow or a washer is on the shopping list. The sheet names the slot itself (3.4 mm), not the block around it (6.8).
4. **7 – a scale that is recommended has been tried.** "Goes free at 1 : 75" only after the same test as for the real one. An unlimited turn about a lying axle stays a full turn, never ± 45°, or the window says so before Make.
5. **6 – a made loop over wheels that move apart** is named in the preview with the joint it would cost, and "leave the loop out" is one click.
6. **9, 10 – the check looks at the file.** The clearance on the sheet is the one of the triangles as written, at the gap and 0.15 mm tighter; a joint that touches when 0.15 mm is lost is amber. A hanging part: table and thread count.
7. **8 – the test strip tries what is used:** the real screw hole and slide lip in the direction they are printed, beside the discs; the guide says what to open and what never to file.
8. **Beds** (its fixes 1, 9, 10): room at the edge and between pieces for skirt and brim (a number the user can change, sensible as it comes); a first layer under a least area is turned or named; long bridges and support inside a joint are named on the sheet; with **two colours at a time** the parts go onto two colours by a choice per colour, solid pieces (arms, eyes) on beds of their own, each bed's name says its settings.

What does not fit into this task goes last and into the report, worst first: a joint that does not move is worse than a bed that is not pretty.

## Done when

- [ ] Each finding repeated first with the review's own example, a test that failed before; one that does not happen: in the report with what you saw
- [ ] The review's four examples (upper, tilts, slide, wheels) at 1 : 60, 75 and 90: every joint the sheet calls free goes together along a straight way and runs through its travel on the written triangles, also 0.15 mm tighter; every other one is named before Make with what to do
- [ ] The 24 exports of the review sliced again (its settings, PrusaSlicer without a window, when it can be fetched): no path conflict, nothing outside the bed
- [ ] **An independent tester who did not write it** (a subagent) plays 200 random joints: assembly, travel, pulling out in six directions
- [ ] A 25-second preview stays a preview: times before and after for the four examples; no Make over 3 minutes where it was under
- [ ] Guide: buy list, order of the week, what to test first; What's new in `changes/1010.md`
- [ ] One `[full run]`, report below, queued

## Not in this task

Two projects with one name (1000j) · a printable running chain · other printers than the ones in the list.
**No example that looks like a machine of the owner's work** (`CLAUDE.md` 6, `tasks/0949-…`): the review's plain ones.

## Report
