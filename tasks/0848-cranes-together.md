# 0848 – The new cranes go in together: one Condition, small files

**Who:** worker · **Status:** done, 23 Dec 2026 (the owner's OK to the pictures of 0807b, c, d is there, 23 Dec) · **Branch:** the session's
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

- [x] one Condition, one writer, install size and times in a table
- [x] every test of the three branches is there, or the report names why one went
- [x] `changes/0848.md` tells it as one thing: "The cranes made again"; the three reports are in `tasks/0807-…`
- [x] one green `[full run]`, report, queued

**After it:** 0807e, 0833e, 0835f, 0847b.

---

## Report

**Chat / date:** Claude Code on the web, 23 Dec 2026, Opus · High (right for this: three branches into one, and what is saved in projects).

**What changed**
- **The three branches are in** (0807b, c, d), their reports in `tasks/0807-crane-models-upgrade.md`; `changes/0848.md` tells it as one thing.
- **One Condition:** `core/condition.py` (28 kinds of part and how much of each kind of wear they get) and `blender/condition.py`. b's way of
  storing it (six numbers on the part, no extra materials, any machine), c's and d's knowledge of where a part wears, one shared node group.
  c's and d's `crane_wear.py` are gone, with their tour stops and PC-check lines. One tour stop `condition`, one line `looks.condition`.
- **One STEP writer:** `lifting_model/step_small.py`. 9 decimals of a mm: with 7 some shapes of five cranes were faulty when read back.
- **Small files:** the 12 cranes are shipped as `<class>.step.gz` (`importer/packed.py`); all other code still says `<class>.step`.
- **The drum** is drawn at each crane's own size.
- **Two small overlaps gone:** the pin of the rope's fixed end touched the last head sheave (CC-100, and a made crawler with a short tail).
- **3D page:** a worn part gets one duller tone; its look is no longer baked again for each part.

**Measured** (4-core web machine, no graphics card)

| | 0807b, c, d together | now |
| --- | --- | --- |
| 12 crane files in the install | 65 MB | **13.5 MB** (target 20) |
| Web page of a worn / a new KB-20 | d: 47 / 6 s | 27 / 25 s (with another program running; the point is worn = new) |

Placing, first / again, s, the branch's own code and this one one after the other (the machine is about half as fast today as when the three
reports were written, so only the pairs count; one to three runs each, they swing by about 2 s):

| Crane | its branch | now |
| --- | --- | --- |
| KB-20 | 10.6 / 0.8 | 9.0 – 11.7 / 0.7 – 1.3 |
| KB-50 | 11.2 – 14.0 / 0.8 | 11.6 – 13.6 / 0.8 – 1.1 |
| AT-100 | 9.4 / 1.2 | 9.1 / 1.0 |
| CC-300 | 9.9 / 2.0 | 10.6 / 2.2 |
| CC-1600 | 15.0 – 19.0 / 5.2 – 5.5 | 15.4 – 18.3 / 4.5 – 5.7 |

The other seven, now only: AT-40 10.5 / 0.8, AT-250 9.8 / 1.7, AT-500 9.1 / 1.5, CC-100 12.5 / 2.9, CC-750 12.5 / 3.2, KB-100 13.1 / 0.9, KB-200 12.0 / 0.9.

A close shot, 640 px, 16 samples, Cycles on the processor, new → Worn out, s:

| Shot | b | c | d | one Condition |
| --- | --- | --- | --- | --- |
| KB-50 cab | 6.5 → 11.3 | 6.6 → 11.3 | 6.9 → 11.2 | 6.6 → 10.3 |
| KB-50 hook | 7.9 → 17.3 | 8.0 → 19.7 | 8.7 → 15.1 | 7.3 → 11.9 |
| AT-100 cab | 7.8 → 15.0 | 8.5 → 12.2 | 7.7 → 11.7 | 7.6 → 12.0 |
| AT-100 hook | 7.9 → 17.9 | 8.7 → 21.5 | 8.1 → 15.0 | 8.7 → 12.7 |
| CC-300 hook | 4.4 → 6.9 | 4.3 → 6.3 | 4.0 → 6.0 | 4.3 → 5.8 |

**Pictures:** `tasks/0807/condition_before_now.jpg` – the look the owner said OK to beside the one Condition. Nearly the same; on the AT-100 the glass
is cleaner than before, the yellow chest rustier, and the outrigger beams have slide marks as well as rust.

**Tested**
- All lifting tests (109 files), in two parts: the first was stopped by its time limit at 96 %, its last quarter was run again whole. Its four failures
  are put right: the pin above, a test that counted the old number of decimals, and two speed checks (one passes on a quiet machine, see below for the other).
- **The hooks of all 12 cranes** with 1 – 4 legs of chain, wire and round slings: nothing inside another (144 checks, `FRESING_ALL_HOOKS=1`).
- Web 3D, materials, finishes, import, remove, swing, set-up and undo-rule tests (1,921), the tour's lifting sets without a clash (37), seven PC-check lines.
- Open from 0807d: **clash time** – all own poses, web machine with four such checks side by side: KB-50 254 s, KB-100 315 s, KB-200 382 s, AT-100 194 s, CC-1600 200 s, a made KB crane up to 500 s; no clash; **made cranes of unusual sizes** – the independent tester made small and
  large ones of the three kinds, nothing missing; **Worn out on the stored gear** – looked at on KB-50 and CC-300: right.
- **Independent tester** (a subagent that did not write it, `tests/test_0848_independent.py`, 11 tests): old projects with old cranes look the same to the pixel;
  Condition holds through save, copy, undo, paint scheme, model update, 3D page, render in a background Blender. Four faults, all fixed: wear nodes stayed
  behind when a worn machine was removed; a knurled or faced steel rusted or not depending on what was clicked first; the 3D page repeated
  the shape of like parts at different heights; a damaged packed file gave Python's words.

**Tests of the branches that went:** b's `test_condition.py` and c's and d's `test_crane_wear.py` are one `test_condition.py`. Gone: c's and d's tests of their twin
materials (there are none any more) and d's "the page reads the wear group once per look" (now: the same tiles as new).

**The clash check looks at the parts' own boxes first** (`clash_pairs._box_gaps`, found by the red full run)
- What hangs on a slanting boom has boxes that meet in the world all the time, so thousands of pairs were worked out one by one. Now all pairs of a moment are asked
  at once whether their own boxes are apart. Tour film "Beam in tandem" (two cranes): 525,397 → 23,526 single tests, 290 → 128 s, both under the profiler.
- Same rows: a new test compares it with the thorough check on five random scenes of slanting bars, near misses included (`test_clash_faster.py`).
- The KB cranes' own poses did **not** get quicker (KB-50 251 s, KB-200 395 s, two checks side by side): there the time is real contact, boom sections sliding in each other.

**Changed limits, on purpose**
- `ci_layout.TARGET_MIN` 5 → 6.5: with this task and the newest `main` a full run had ~190 jobs, more than three runs at once can hold (178). Now 163. Times recorded
  from the first two full runs; `test_tour_clash.py` (measured on the web machine) and `test_tour.py` (estimated) were stopped there, so each is cut into 5 pieces instead of 2.
- `tourui` (the test tour in the real app) may take 14 min instead of 10, its job 17: it builds every tour project; 476 – 594 s before, stopped at 600 s now.
- `test_hanging_a_load_stays_quick`: 0.30 s (was 0.17). Measured 0.22 – 0.24 s: a placed crane has 370 objects instead of ~80 and Blender's rebuild takes ~35 ms;
  one of the five rebuilds was not needed and is gone.
- `test_drag_is_no_slower_with_the_plan`: the plan's work per mouse step may be 5 % of the step (was 4 %), and the test moves the crane as the app does. It is
  0.42 – 0.45 ms: a ray down from the load looks past 280 parts of the crane instead of 81.

- `test_check_finds_a_clash_and_its_step`: the planted boom goes to −25° instead of −60°, only that pose and that joint are checked: same red and amber rows,
  139 s instead of 731 s (GitHub) – a whole boom deep in a truck of 370 parts.

**Open points**
- **Check in the Set-up window (crane, clashes included) takes minutes on a crane this detailed**: KB-20, nothing wrong, 339 s on the web machine beside another
  test run; not measured with the old cranes, nor on the owner's PC. The check uses its helper programs only from 1,500 parts on (`clash.POOL_MIN`), a crane has ~370.
  For the clash lane: helpers by the work to do, not by the number of parts.
- **One worn machine makes other machines with the same looks slower to render** (a small picture 3.4 → 6.2 s of processor time, the picture itself unchanged),
  also when the worn one is hidden. All New again: gone. It is in the guide. The way out is a second set of materials, which this task took away.
- A part picked by itself out of a worn machine, and a rope drawn by an older version, do not follow the Condition until its button is pressed or the rope is reeved again. Text on parts never ages.
- Not looked at: snow on a worn machine; an install folder that cannot be written to; everything on a graphics card.
- For 0807e: the guide picture `condition.jpg` is still 0807b's.

**GitHub runs:** three full runs.
- 51341271617 red (18.5 min): a colour list row, the tour's check of packed models, the hang test's limit, two time-outs (`test_tour_clash.py`, `tourui`).
- 51368356898 red (17.9 min), after merging 0.2.655: `test_tour.py` stopped at 15 min (planned with old times); the guide's search put the new "Practice path"
  above "Lay vessel" for one question – "Lay vessel" now has search words of its own.
- 51383965369 **green** (14.0 min, 170 jobs).
- Not found before the first push: the time-outs only show on GitHub, but the two missed lists were in tests not run here (`test_colour_inventory.py`, `test_tour.py`).
