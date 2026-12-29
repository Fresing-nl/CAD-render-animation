# 0950b – Speed on a very large project (second AI, GPT-6, 29 Dec 2026)

**Verdict so far – follow-up needed.** Add joint checks every pair of selected parts even after the operator has removed nested selections. The 100,000-part comparison and a backup recheck are running.

## Faults

1. **Add joint slows down fourfold for twice the selection.** Select 400 or 800 sibling FRAME copies without their parent, then Add joint about Z. Profiling the operator on main counted 159,600 then 639,200 calls to `_is_cad_ancestor`. Repeating just the filter five times gave 502 then 2,060 ms. `blender/ops_motion.py:26–42,199–206` already walks up each parent chain. `blender/joints.py:2472,2574–80` repeats that walk against each other selection. Present since `1000c7fff`, including 0.2.650.

## Same-machine comparison

0.2.650 (`f2966217c`) → 0.2.708 (`4f787dd94`), Linux AMD EPYC 9V74, four CPU quota, 16 GiB limit, Blender 5.2.3 Python module. Import `tests/data/test_machine.step` at draft quality in 0.2.650. Keep its 11 parts and add linked FRAME copies with distinct IDs on a 2 m grid under the same root. Set both CAD and rest positions to the grid. This replaces the first pass, which treated copies as hand-moved. Open the same saved files in both versions.

Measure after one load, five goes per action with scene updates. Alternate downward rays on two copies and RAL 5010/3000 on the group (N − 10 parts). Add five separate rotations, move the first by its lead motion, Build one 2 s step at 25 fps, then advance frames 5–9. Check each undo restored the previous property. Average 20 calls per panel sample. Time one still through writing the queue file, stopping at `_spawn`.

| Middle of five, ms | 1,000 parts | 25,000 parts |
| --- | ---: | ---: |
| Reopen | 194 → 186 | 4,093 → 4,904 |
| Save | 29.5 → 25.4 | 717 → 566 |
| Undo a scene property edit | 130 → 112 | 3,258 → 3,600 |
| Click a different part | 8.97 → 8.79 | 392 → 335 |
| Lead motion slider | 2.32 → 2.16 | 97.3 → 109 |
| Play one frame | 1.86 → 2.11 | 92.1 → 81.0 |
| Build | 101 → 107 | 2,655 → 2,814 |
| Add one Z joint to one part | 88.7 → 81.6 | 2,675 → 2,826 |
| Change group colour | 18.4 → 14.8 | 497 → 469 |
| Force backup | 27.7 → 29.4 | 620 → 763 (+23%) |
| Start queue | 32.9 → 28.4 | 905 → 650 |
| Structure and Looks | 0.61 → 0.56 | 1.32 → 1.19 |

After the first open and ten more, resident memory went from 426 to 441 MiB on 0.2.650 and 493 to 510 MiB on main at 1,000 parts. At 25,000 parts it went from 1,247 to 1,538 and 1,333 to 1,572 MiB respectively. This alone does not establish a leak.

## What I could not check

The backup difference needs a repeat. The backup code is identical. Windows, GPU, actual screen painting, mouse and playback latency were outside the run. The desktop 5.2.3 download returned HTTP 403. The panels used a stand-in layout.

## Fix rows

| Title | Files under fresing_render/blender | Size |
| --- | --- | --- |
| Check each selected part’s parents once when making a joint | joints.py, ops_motion.py | S |
