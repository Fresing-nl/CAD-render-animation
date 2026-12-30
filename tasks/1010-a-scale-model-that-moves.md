# 1010 – A scale model that moves: it goes together, it holds, it prints

**Who:** worker · **Model:** Opus · effort High · **Status:** done 30 Dec 2026 · **Branch:** the session's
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

- [x] Each finding repeated first with the review's own example, a test that failed before; one that does not happen: in the report with what you saw
- [x] The review's four examples (upper, tilts, slide, wheels) at 1 : 60, 75 and 90: every joint the sheet calls free goes together along a straight way and runs through its travel on the written triangles, also 0.15 mm tighter; every other one is named before Make with what to do
- [x] The 24 exports of the review sliced again (its settings, PrusaSlicer without a window, when it can be fetched): no path conflict, nothing outside the bed
- [x] **An independent tester who did not write it** (a subagent) plays 200 random joints: assembly, travel, pulling out in six directions (214; its program played again after the mends by the worker)
- [x] A 25-second preview stays a preview: times before and after for the four examples; no Make over 3 minutes where it was under
- [x] Guide: buy list, order of the week, what to test first; What's new in `changes/1010.md`
- [x] One `[full run]`, report below, queued

## Not in this task

Two projects with one name (1000j) · a printable running chain · other printers than the ones in the list.
**No example that looks like a machine of the owner's work** (`CLAUDE.md` 6, `tasks/0949-…`): the review's plain ones.

## Report

**Built 30 Dec 2026** (worker, Opus · effort High – right: ten findings in one chain of geometry, and the tester found nine more). All
numbers from the 4-core web machine; **nothing here has been printed**, the real test is the gap test on the owner's H2S.

**The ten findings**, each repeated first on the code before (`tests/test_print_moves.py`, red then, green now):

| Finding | Before | Now |
| --- | --- | --- |
| 1 lost spacing · 9 less room in the files than on the sheet | not seen any more with 1006d (at most 0.006 mm) | the sheet's number is measured on the triangles as written |
| 2 printed in place | two halves, "glue" | one thing from the joint to the bed, the check and the sheet |
| 3 screws and nuts | no body | head, nut, a screw's end and the screwdriver are tried against every finished part over the whole way; else another length, sunk, turned round, a pin, or refused with what to buy |
| 4 slide goes in | shut to its rib | open for body and rib, tried from both ends, room said |
| 5 slide holds | the head on 0.4 mm² at places | at least **1.5 mm²** at the gap ± 0.15 mm (20 N – a firm tug – on PLA at a quarter of what it bears), else a washer on the list |
| 6 made loop | silent | named before Make with the joint it holds; **Leave these chains out** |
| 7 scale recommended | a guess | tried, with every other joint there too when there is time ("tried on its own" when not); a wheel without limits stays a full turn |
| 8 test strip | a 6 mm peg | the model's own screw or pin holes and a short slide |
| 10 hanging parts | left out | table and thread count |
| beds | 3 mm between pieces | 13 mm room (a number), least first layer turned or named, bridges and hidden supports named, two colours by a choice per colour, solid pieces on beds of their own, bed names |

**The four examples** (upper, tilts, slide, wheels) at 1 : 60, 75, 90: every joint called free goes together along a straight way and
runs its travel on the written triangles, 0.15 mm tighter too. One is refused and named before Make: the wheels' idler at 1 : 90
(5.8 mm across, needs 6.0; at 1 : 80 it moves, tried – or buy an axle).

**24 exports sliced** (PrusaSlicer 2.7.2, 62 beds, one and two colours): no path conflict, nothing outside the bed. With 8 mm between
pieces three beds of four still had conflicts, hence 13.

**The independent tester** (a subagent that did not write the code) played 122 random machines, 214 joints, on the written files with
checks of its own. It found nine faults that all my tests had passed, now mended: a block on a long rail refused for nothing; a slide's
screw longer than its hole (9 of 12 with a washer); a tapped screw coming out below; one union that ran for ever; what a joint carries
not tried against what it stands on; an arm with its tongue thrown away as a crumb; a false reason at a gap of 0.1; missing stops and a
single limit unsaid; open edges in two files. Its machines are a test now (`tests/test_print_random.py`, 23 tests) and a tool
(`tasks/1010/random_joints.py`). After the mends its program was played again by me, not by the tester: 263 fresh and old machines while mending, then 48 on the
last code (87 joints, 47 made): one collision of 0.23 mm³ was not named, mended after it; nothing else, no machine over 126 s.

**Times** (work of the preview or Make before the files are written, one at a time on the idle 4-core machine; writing 1–5 s more):

| | 1 : 60 before → now | 1 : 75 | 1 : 90 |
| --- | --- | --- | --- |
| slide | 0.7 → 0.8 s | 0.6 → 0.7 | 0.4 → 0.5 |
| wheels | 0.5 → 1.7 | 0.5 → 1.8 | 0.3 → 3.5 (tries a scale for the idler) |
| tilts | 15.1 → 18.2 | 12.2 → 16.5 | 20.2 → 18.9 |
| upper | 16.9 → 13.3 | 15.8 → 13.6 | 12.1 → 13.8 |

**Also changed:** the 0.2 mm nozzle starts at a gap of 0.2 instead of 0.15 (at 0.15 every joint was amber); the bore round a bought pin
is at least 0.17 mm wide each side, so it does not bind when 0.15 is lost.

**Open, worst first**

1. Nothing is printed yet: strength of eyes and cheeks after fifty handlings, and the 0.15 mm a printer takes, are numbers, not trials.
   First print the gap test, then one joint.
2. Of the random joints about four in ten stay stiff (each with a reason and what to buy): mostly a gap of 0.1, no room for a tongue and
   two cheeks, or parts too small. When a turntable and the next joint want the same place, the turntable is refused, not the other.
3. A stop can still be missing at one end where the way in takes it: said on the sheet, not mended.
4. Joints are moved one at a time, the others as shown; two at once are not tried. Whether glued pieces go on in the sheet's order is
   tried only where the text says "put it together first".
5. A stubborn small machine (three joints on each other that hardly fit) takes one to two minutes instead of ten seconds: every way to
   fasten it is tried, then other scales for at most about 45 s.
6. Not tried: powder printers beyond one joint, the picture sheet's PDF text by the tester.

**Runs on GitHub:** a lane run (mode full, the branch holds 0990a and 1006d) with two reds of mine, mended; one `[full run]`,
52681216211: green after one job was run again for `test_local_run.py::test_the_sampler_counts_the_whole_process_tree` (it counts disk
writes, the same as in 0882, nothing of this task). **Real app:** 24 of 24 here.

**Subagents:** one, the independent tester (about 53 minutes); it wrote `tests/test_print_random.py` and `tasks/1010/random_joints.py`, I
changed three of its checks so that what is said in a note counts as said.
