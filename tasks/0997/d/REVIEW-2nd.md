# 0997d – Import, update and looks · second AI · 29 Dec 2026

**Follow-up needed.** At 25,000 parts, making 7,500 boxes taller took
194.87 s. Moving the same boxes took 19.12 s. In the slow profile, Blender
spent three quarters of its time deleting objects and meshes.

Linux AMD EPYC 9V74, four CPU quota, 16 GiB, bpy 5.2.3 LTS, OCP 8.0.1.1,
b08287acd. Median wall seconds of five. Sizes shared the machine.
Generated with the XCAF pattern in `tools/make_test_step.py`. Repeat a tile
of 100 different boxes on a 100 mm pitch. Cycle FRAME, ISO 4017, DIN 912,
COVER and CABLE names. One Blender object per part, five groups.

| Action | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| Normal read and import | 1.732 | 6.449 | 16.629 | 121.587 |
| Import from cache | 1.187 | 4.684 | 15.817 | 100.430 |
| Move 1% | 2.208 | 12.153 | 18.500 | 77.620 |
| Move 30% | 2.090 | 12.786 | 19.118 | 74.008 |
| Resize 1% | 1.762 | 15.477 | 32.541 | — |
| Resize 30% | 2.117 | 40.532 | 194.874 | — |
| Apply default rules | 0.058 | 0.410 | 0.833 | 3.895 |
| Select one group | 0.162 | 1.076 | 2.874 | 11.210 |
| Change all five looks | 0.036 | 0.210 | 0.418 | 1.496 |

`read_step(workers=0)` and `ops_import.finish_import`, then just the latter
in an empty scene. `reimport.update_model` from filled caches. Move the first
1 or 30 per tile 10 mm in X or add 20 mm to height. Counts checked by UID
and position for moves, update report for shapes, no additions or losses.
`logic.apply_rules`, `bpy.ops.fresing.group_select` (one fifth of the model),
`logic.apply_scheme` with all saved colours set to 1940CC.

All actions exceeded 0.2 s at 25,000. From 2,000 to 25,000 (12.5×),
30% shape replacement grew 92× and 1% grew 18×. Selection grew 18×.
From 25k to 100k (4×), fresh import grew 7.3×, cached import 6.3×, rules 4.7×.
Process lifetime differs at 100k, so these ratios alone cannot establish complexity.

## Memory

Median resident MiB after the two imports, two shape updates, factory reset
and Python collection (zero objects) was 783 / 1,309 / 2,180 for 2k / 10k /
25k. Process high water by the end of those cycles was 977 / 1,413 / 2,368
MiB (median of cumulative readings). This includes OCP in the same process.
In a separate 2k cache import and 1% resize control, empty RSS after reset
was 523 MiB, 439 after Linux malloc_trim, with no objects, meshes or images
left. Some freed memory stays with the allocator. No proof of a growing leak.

At 100k fresh and cached imports ran in separate processes to fit the repeat
series. The 1% and 30% move runs peaked at 6,128 and 5,912 MiB. One reset after the latter
left 4,817 MiB with zero objects (single observation).

## Where the time goes

Isolated trials below are medians of five. cProfile is a separate diagnostic run,
so its call counts and shares explain the cost, and its times include profiling overhead.

- **Replacing shapes.** At 25k with 7,500 boxes made 20 mm taller,
  `reimport.py:1784,1787` spent 159.20 of 210.65 profiled seconds in two
  `batch_remove` calls (4.50 s with 250 changed). Swapping the 7,500
  changed mesh pointers and a view update took 3.30 s. This avoids deleting
  objects but omits matching, rollback and transfer of face data.
- **Matching.** At 10,000, 101 sets of 100 repeats made `reimport.py:125–133`
  rank 1,010,000 pairs. Using its existing eight-neighbour tree above 200
  candidate pairs instead of 40,000 cut `match` from 5.205 to 0.644 s.
  All 10,100 UID pairs agreed. Test ties and rotations before changing the cutoff.
- **Import and cache hit.** Of 19.61 s fresh and 17.85 s cached at 25k, 7.88 and 8.39 went to
  `build.make_objects`. Just creating the Blender objects at `build.py:431,436`
  in name order took 1.020 instead of 2.965 s. Original indices and all names
  matched. Keep parenting in tree order. On fresh reads `step_reader.py:1846`
  could also write the tree in larger chunks. Encoding to a buffer in one
  call took 0.068 instead of 0.402 s, identical text but a larger temporary buffer.
- **Empty mechanisms.** With no cylinders, mechanisms or joints, the three calls
  in `reimport.py:1270` still enter `joints.py:1889` three times.
  Teardown cost 6.96 s of 40.91 s profiled on a 1% resize.
  Returning the three empty lists directly saves 2.765 s at 25,000.
  Guard each empty list separately and preserve any index reset.
- **Looks.** At 25,000 `logic.py:368–370` flushes held looks via
  `props.py:143` and refreshes again. The scheme issued 50,000 assignments. Suppressing
  the first pass cut 0.429 to 0.307 s with matching group and material names.
  Keep the cut-face notification when combining the passes.
- **Select after rules.** Only 0.14 s of Python in `ops_main.py:328`
  (0.13 in `logic.py:339`). Repeating Select took 0.466 vs 2.801 s.
  With undo off and an explicit view update first, that update cost 2.294 s
  and Select 0.513 s. Shifting that wait saved nothing overall. Avoid unnecessary
  material edits while sorting. Caching facts alone did little (0.871 → 0.868 s).

## Limits

Only moves were repeated at both percentages at 100k. The extra shape
series stops at 25k. A single 100k 1% resize took 201 s and the next cache
import in that process took 334 s. Keep that separate from the fresh-process
medians. One instrumented 100k attempt segfaulted while a timed Python
traceback was printing. No out-of-memory event. Cause unproved, failed sample
excluded. These simple repeated parts do not measure complex tessellation,
Windows UI, file selection, launching a reader or undo history.

Codex (GPT-6). Brief requests GPT-6.3 Astra · High. Exact picker and effort
unavailable here. High is appropriate for the timing controls.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Keep safe object identities through a shape change, test rollback | blender/reimport.py, build.py | L |
| Skip empty joint and mechanism work on update | blender/joints.py, cylinders.py, linkages.py | S |
| Use the neighbour tree earlier on repeats | blender/reimport.py | S |
| Allocate objects in name order, write cache in chunks | blender/build.py, importer/step_reader.py | M |
| Apply a scheme once and avoid tagging unchanged parts | blender/logic.py, props.py, materials.py | M |
