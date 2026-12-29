# 0950b – Speed on a very large project (second AI, GPT-6, 29 Dec 2026)

**Verdict so far – follow-up needed.** Add joint checks every pair of selected parts even after the operator has removed nested selections. The 100,000-part comparison is running. The 25,000-part backup slowdown did not repeat.

## Faults

1. **Add joint slows down fourfold for twice the selection.** Select 400 or 800 sibling FRAME copies without their parent, then Add joint about Z. Profiling the operator on main counted 159,600 then 639,200 calls to `_is_cad_ancestor`. Repeating just the filter five times gave 502 then 2,060 ms. `blender/ops_motion.py:26–42,199–206` already walks up each parent chain. `blender/joints.py:2472,2574–80` repeats that walk against each other selection. Present since `1000c7fff`, including 0.2.650.
2. **Build measures the whole machine even for one rotating part.** Use the flat model below with no workshop or vessel. `animation.py:2687` calls `machine_floor.before_build` on every Build (`ea8d92ce3`). It checks constraints, then visits every part for the lowest point (`machine_floor.py:89–129,167–175`). At 25,000 parts five direct calls made five measurements, median 390 ms. This identifies added work, not the full change in Build time.
3. **Two actions on one part read its neighbours.** Click alternating siblings with a warm tree. `pick.py:194–196` → `logic.py:535,508–510` still checks all 24,998 children twice for their type. Just finding that chain took 32 ms on main. Add joint through Centre on one part creates a whole tree (106 ms) that only the assembly case uses (`ops_motion.py:151–159`). Both paths predate 0.2.650.

## Same-machine comparison

0.2.650 (`f2966217c`) → 0.2.708 (`4f787dd94`), Linux AMD EPYC 9V74, four CPU quota, 16 GiB limit, Blender 5.2.3 Python module. Import `tests/data/test_machine.step` at draft quality in 0.2.650. Keep its 11 parts and add linked FRAME copies with distinct IDs on a 2 m grid under the same root. Set both CAD and rest positions to the grid. This replaces the first pass, which treated copies as hand-moved. Open the same saved files in both versions.

Measure after one load, five goes per action with scene updates. Alternate downward rays on two copies and RAL 5010/3000 on the group (N − 10 parts). Add five separate rotations, move the first by its lead motion, Build one 2 s step at 25 fps, then advance frames 5–9. Check each undo restored the previous property. Average 20 calls per panel sample. Time one still through writing the queue file, stopping at `_spawn`.

| Middle of five, ms | 1,000 parts | 25,000 parts | 100,000 parts |
| --- | ---: | ---: | ---: |
| Reopen | 194 → 186 | 4,093 → 4,904 | 19,522 → pending |
| Save | 29.5 → 25.4 | 717 → 566 | 2,984 → pending |
| Undo a scene property edit | 130 → 112 | 3,258 → 3,600 | 17,541 → pending |
| Click a different part | 8.97 → 8.79 | 392 → 335 | 1,851 → pending |
| Lead motion slider | 2.32 → 2.16 | 97.3 → 109 | 389 → pending |
| Play one frame | 1.86 → 2.11 | 92.1 → 81.0 | 408 → pending |
| Build | 101 → 107 | 2,655 → 2,814 | 11,542 → pending |
| Add one Z joint to one part | 88.7 → 81.6 | 2,675 → 2,826 | 10,448 → pending |
| Change group colour | 18.4 → 14.8 | 497 → 469 | 2,466 → pending |
| Force backup | 27.7 → 29.4 | 620 → 763 (+23%) | 3,339 → pending |
| Start queue | 32.9 → 28.4 | 905 → 650 | 3,108 → pending |
| Structure and Looks | 0.61 → 0.56 | 1.32 → 1.19 | 2.60 → pending |

After the first open and ten more, resident memory went from 426 to 441 MiB on 0.2.650 and 493 to 510 MiB on main at 1,000 parts. At 25,000 parts it went from 1,247 to 1,538 and 1,333 to 1,572 MiB respectively. At 100,000 on 0.2.650, RSS rose from 3,927 to 4,650 on the first repeat and reached 4,855 MiB after ten. This alone does not establish a leak.

## What I could not check

Reversing the version order in a fresh five-backup check gave 587 → 533 ms at 25,000. The backup code is identical and the 23% difference has no confirmed cause. Windows, GPU, actual screen painting, mouse and playback latency were outside the run. The desktop 5.2.3 download returned HTTP 403. The panels used a stand-in layout.

## Fix rows

| Title | Files under fresing_render/blender | Size |
| --- | --- | --- |
| Check each selected part’s parents once when making a joint | joints.py, ops_motion.py | S |
| Reuse unchanged machine heights across Builds and preserve the pre-film height | animation.py, machine_floor.py | M |
| Stop at the first part when checking for wrapper assemblies | logic.py | S |
| Build the centre lookup tree only for assemblies | ops_motion.py | S |
