# 0950b – Speed on a very large project (second AI, GPT-6, 29 Dec 2026)

## In short

**Verdict – faults, follow-up needed.** Add joint checks every pair of selected parts. Doubling a large selection quadrupled that work.
At 100,000 parts on main, reopening took 19.8 s, undo 13.7 s, Build 12.6 s and adding one joint 10.9 s.
The only confirmed slowdown above 20% was in Looks with no active part, up 3.5 ms.
Memory stayed higher after ten reopens, mostly from the first repeat. I could not establish a continuing leak.

## Faults and smaller points

Paths below are under `fresing_render/blender/`.

1. **Twice the selection costs four times as much in Add joint’s parent check.** In the 1,000-part scene select 400 or 800 sibling FRAME copies without their parent and add one Z rotation. Profiling the operator counted 159,600 then 639,200 calls to `_is_cad_ancestor`. Repeating just the filter five times gave medians of 502 and 2,060 ms. `ops_motion.py:26–42,199–206` already removes nested selections. `joints.py:2472,2574–80` compares each remaining part with every other part. Both versions have this loop (`1000c7fff`).
2. **Build measures the whole machine for one rotating part.** Use the flat model below with no workshop or vessel. `animation.py:2687` calls `machine_floor.before_build` each time (`ea8d92ce3`). It checks constraints and visits every part for the lowest point (`machine_floor.py:89–129,167–175`). Five calls made five measurements with nothing moved. Median cost was 390 ms at 25,000 and 1,623 ms at 100,000. I timed this check separately. Overall Build time rose 9% at 100,000.
3. **Two actions on one part read its neighbours.** Click alternating siblings with a warm tree. `pick.py:194–196` → `logic.py:535,508–510` checks all 99,998 root children twice for their type. Just finding the chain took 132 ms. For a single part, the Centre calculation in Add joint took 437 ms. It builds a tree used only for assemblies (`ops_motion.py:151–159`). Both paths predate 0.2.650.
4. **Looks counts objects with no active part (+273%).** At 100,000 parts, clear the active object and draw just 3 Looks five times in a 3D view UI region, 60 ms apart. Median 1.29 → 4.82 ms (with a part active, 1.35 → 1.25). Repeating on parent `9572b8f1c` and commit `24c3c0a9e` gave 1.12 → 4.70 ms. The new Condition row (`ui.py:865`, `ops_condition.py:13–22,40–42`) asks for the only model. Even with five cached answers, main counted objects five times (`panel_cache.py:51–66`). Another panel can share that count within 20 ms.

## Same-machine comparison

0.2.650 (`f2966217c`) → main 0.2.708 (`4f787dd94`). Linux AMD EPYC 9V74, quota of four CPUs, 16 GiB limit, Blender 5.2.3 Python module. Import `tests/data/test_machine.step` at draft quality on 0.2.650. Keep its 11 parts and add linked FRAME copies with distinct IDs on a 2 m grid under the same root. Set both CAD and rest positions to the grid. This replaces the first pass, which treated copies as hand-moved. Use the same files on both versions.

Measure after one load, five goes per action with scene updates. Alternate downward rays on two copies and RAL 5010/3000 on the group (N − 10 parts). Add five separate rotations, move the first by its lead motion, Build one 2 s step at 25 fps, then advance frames 5–9. Check each undo restored the previous property. Average 20 draws per panel sample with one active part. Time one still through writing the queue file, stopping at `_spawn`.

| Middle of five, ms | 1,000 parts | 25,000 parts | 100,000 parts |
| --- | ---: | ---: | ---: |
| Reopen | 194 → 186 | 4,093 → 4,904 | 19,522 → 19,780 |
| Save | 29.5 → 25.4 | 717 → 566 | 2,984 → 2,719 |
| Undo a scene property edit | 130 → 112 | 3,258 → 3,600 | 17,541 → 13,740 |
| Click a different part | 8.97 → 8.79 | 392 → 335 | 1,851 → 1,682 |
| Lead motion slider | 2.32 → 2.16 | 97.3 → 109 | 389 → 399 |
| Play one frame | 1.86 → 2.11 | 92.1 → 81.0 | 408 → 448 |
| Build | 101 → 107 | 2,655 → 2,814 | 11,542 → 12,555 |
| Add one Z joint to one part | 88.7 → 81.6 | 2,675 → 2,826 | 10,448 → 10,865 |
| Change group colour | 18.4 → 14.8 | 497 → 469 | 2,466 → 1,870 |
| Force backup | 27.7 → 29.4 | 620 → 763 (+23%) | 3,339 → 2,667 |
| Start queue | 32.9 → 28.4 | 905 → 650 | 3,108 → 2,055 |
| Structure and Looks | 0.61 → 0.56 | 1.32 → 1.19 | 2.60 → 4.82 (+85%) |

**Scaling on main.** From 25,000 to 100,000 parts (4×), a frame took 5.52× as long, a click 5.03×, Save 4.81× and Build 4.46×. Reopen and the panel were close to 4×. From 1,000 to 100,000 the slider took 185× as long. These are observed ratios. Only the pair count above proves quadratic growth.

**Memory.** Resident MiB after the first open → after ten reopens, with Python garbage collection. At 1,000 parts, 426 → 441 on 0.2.650 and 493 → 510 on main. At 25,000, 1,247 → 1,538 and 1,333 → 1,572. At 100,000, 3,927 → 4,855 and 4,031 → 4,810. Main ended 779 MiB above its own first open, 696 of it on the first repeat. Repeats 5–10 ranged from 4,785 to 4,843 MiB. No steady leak proved. In a separate 25,000-part test, ten edit/undo cycles then resetting to an empty scene left 1,457 MiB on 0.2.650 and 1,534 on main (initially 331 and 385). Main rose only 2 MiB from undo 5 to 10.

## What I could not prove

- The two increases marked in the table did not repeat in reverse version order. Fresh five-run medians gave 587 → 533 ms for backup and 3.64 → 3.66 ms for both panels. Neither can be tied to a commit. The 25,000-part reopen rose 19.8%.
- Windows, GPU, actual screen painting, mouse and playback latency, renderer startup and unique heavy meshes. The desktop 5.2.3 download returned HTTP 403. All panel timings used a stand-in layout. Structure had eight rows because identical parts share one row.

## Fix rows

| Title | Files under fresing_render/blender | Size |
| --- | --- | --- |
| Check each selected part’s parents once when making a joint | joints.py, ops_motion.py | S |
| Reuse unchanged machine heights across Builds and preserve the pre-film height | animation.py, machine_floor.py | M |
| Stop at the first part when checking for wrapper assemblies | logic.py | S |
| Build the centre lookup tree only for assemblies | ops_motion.py | S |
| Avoid recounting objects for Condition when no part is active | ops_condition.py, panel_cache.py | S |
