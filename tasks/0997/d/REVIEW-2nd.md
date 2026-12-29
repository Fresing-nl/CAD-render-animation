# 0997d – Import, update and looks · second AI · 29 Dec 2026

**Finding – updating a few shapes can cost more than importing the model.**
At 10,000 parts a fresh import took 6.45 s. Making just 100 boxes taller
took 15.48 s even with the new cache ready. Making 3,000 taller took 40.53 s.
Moving 3,000 took 12.79 s.

Linux AMD EPYC 9V74, four CPU quota, 16 GiB, bpy 5.2.3 LTS, OCP 8.0.1.1,
b08287acd. Median wall seconds of five. Sizes shared the machine.
Generated with the XCAF pattern in `tools/make_test_step.py`. Repeat a tile
of 100 different boxes on a 100 mm pitch. Cycle FRAME, ISO 4017, DIN 912,
COVER and CABLE names. One Blender object per part, five groups.

| Action | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| Normal read and import | 1.732 | 6.449 | 16.629 | pending |
| Import from cache | 1.187 | 4.684 | 15.817 | pending |
| Move 1% | 2.208 | 12.153 | 18.500 | pending |
| Move 30% | 2.090 | 12.786 | 19.118 | pending |
| Resize 1% | 1.762 | 15.477 | 32.541 | — |
| Resize 30% | 2.117 | 40.532 | 194.874 | — |
| Apply default rules | 0.058 | 0.410 | 0.833 | pending |
| Select one group | 0.162 | 1.076 | 2.874 | pending |
| Change all five looks | 0.036 | 0.210 | 0.418 | pending |

`read_step(workers=0)` and `ops_import.finish_import`, then just the latter
in an empty scene. `reimport.update_model` from filled caches. Move the first
1 or 30 per tile 10 mm in X or add 20 mm to height. Counts checked by UID
and position for moves, update report for shapes, no additions or losses.
`logic.apply_rules`, `bpy.ops.fresing.group_select` (one fifth of the model),
`logic.apply_scheme` with all saved colours set to 1940CC.

All actions exceeded 0.2 s at 25,000. From 2,000 to 25,000 (12.5×),
30% shape replacement grew 92× and 1% grew 18×. Selection grew 18×.
The tenfold difference between moving and resizing 7,500 matters on revisions.

## Memory

Median resident MiB after the two imports, two shape updates, factory reset
and Python collection (zero objects) was 783 / 1,309 / 2,180 for 2k / 10k /
25k. Process high water by the end of those cycles was 977 / 1,413 / 2,368
MiB (median of cumulative readings). This includes OCP in the same process.
In a separate 2k cache import and 1% resize control, empty RSS after reset
was 523 MiB, 439 after Linux malloc_trim, with no objects, meshes or images
left. Some freed memory stays with the allocator. No proof of a growing leak.

## Where the time goes

Isolated trials below are medians of five. cProfile is a separate diagnostic run,
so its call counts and shares explain the cost, and its times include profiling overhead.

- **Replacing shapes.** At 10,000 parts with 3,000 boxes made 20 mm taller,
  `reimport.py:1784,1787` spent 19.71 of 43.77 profiled seconds in two
  `batch_remove` calls. At 25,000 parts a separate swap of just the 7,500
  changed mesh pointers and a view update took 3.30 s. This avoids deleting
  objects but omits matching, rollback and transfer of face data.
- **Matching.** At 10,000, 101 sets of 100 repeats made `reimport.py:125–133`
  rank 1,010,000 pairs. Using its existing eight-neighbour tree above 200
  candidate pairs instead of 40,000 cut `match` from 5.205 to 0.644 s.
  All 10,100 UID pairs agreed. Test ties and rotations before changing the cutoff.
- **Import and cache hit.** Of 15.52 s profiled at 25,000, 4.65 went to
  `build.make_objects`. Just creating the Blender objects at `build.py:431,436`
  in name order took 1.020 instead of 2.965 s. Original indices and all names
  matched. Keep parenting in tree order. On fresh reads `step_reader.py:1846`
  could also write the tree in larger chunks. Encoding to a buffer in one
  call took 0.068 instead of 0.402 s, identical text but a larger temporary buffer.
- **Empty mechanisms.** With no cylinders, mechanisms or joints, the three calls
  in `reimport._take_apart` still enter `joints.py:1889` three times.
  Returning the three empty lists directly saves 2.765 s at 25,000.
  Guard each empty list separately and preserve any index reset.
- **Looks.** At 25,000 the scheme issued 50,000 assignments. Suppressing
  the first pass cut 0.429 to 0.307 s with matching group and material names.
  Keep the cut-face notification when combining the passes.
