# 0950b – Speed on a very large project (second AI, GPT-6, 29 Dec 2026)

**Verdict so far – follow-up needed.** Add joint checks every pair of selected parts even after the operator has removed nested selections. The larger comparisons are running.

## Faults

1. **Add joint slows down fourfold for twice the selection.** Select 400 or 800 sibling FRAME copies without their parent, then Add joint about Z. Profiling the operator on main counted 159,600 then 639,200 calls to `_is_cad_ancestor`. Repeating just the filter five times gave 502 then 2,060 ms. `blender/ops_motion.py:26–42,199–206` already walks up each parent chain. `blender/joints.py:2472,2574–80` repeats that walk against each other selection. Present since `1000c7fff`, including 0.2.650.

## Same-machine comparison

0.2.650 (`f2966217c`) → 0.2.708 (`4f787dd94`), Linux AMD EPYC 9V74, four CPU quota, 16 GiB limit, Blender 5.2.3 Python module. Import `tests/data/test_machine.step` at draft quality in 0.2.650. Keep its 11 parts and add linked FRAME copies with distinct IDs on a 2 m grid under the same root. Open the same saved files in both versions.

| Middle of five, ms | 1,000 parts |
| --- | ---: |
| Reopen | 184 → 176 |
| Save | 37 → 36 |
| Undo a scene property edit | 167 → 149 |
| Warm click, ray and selection | 8.40 → 7.02 |
| Lead motion slider | 3.83 → 3.06 |
| Play one frame | 3.73 → 1.97 |
| Build, one 2 s rotation at 25 fps | 99 → 107 |
| Add one Z joint to one part | 289 → 281 |
| Change group colour | 19.7 → 22.6 |
| Force backup | 54 → 38 |
| Start one still in the PC queue | 28 → 28 |
| Structure and Looks panel callbacks | 0.79 → 0.76 |

After the first open and ten more, resident memory was 429 → 450 MiB on 0.2.650 and 519 → 535 MiB on main. This alone does not establish a leak.

## What I could not check

Windows, GPU, actual screen painting, mouse and playback latency. The desktop 5.2.3 download returned HTTP 403. The panels used a stand-in layout. The queue wrote the project copy and job file and stopped before launching the renderer.

## Fix rows

| Title | Files under fresing_render/blender | Size |
| --- | --- | --- |
| Check each selected part’s parents once when making a joint | joints.py, ops_motion.py | S |
