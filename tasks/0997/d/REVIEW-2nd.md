# 0997d – Import, update and looks · second AI · 29 Dec 2026

**First measurements** on b08287acd, Linux AMD EPYC 9V74, four CPU quota, 16 GiB,
bpy 5.2.3 LTS, OCP 8.0.1.1. Five runs, median wall seconds. Generated STEP
grid of 20 tiles, each with the same 100 distinct boxes, five groups.

- Even changing 20 boxes out of 2,000 took 1.762 s in `reimport.update_model`
  from a ready cache. Changing 600 took 2.117 s. Both counts checked, none new
  or missing. A fresh Normal read plus `finish_import` took 1.732 s, a cache hit
  in an empty scene 1.187 s.
- Set all five saved scheme colours to 1940CC and apply. cProfile counted 4,000
  calls of `materials.assign` for 2,000 objects. `logic.py:369–371` lets
  `held_looks` flush through `props.py:143` and then refreshes all parts again.
  The scheme took 0.036 s, default rules 0.058 s, selecting 400 parts 0.162 s.

Larger sizes, memory and isolated timing trials still running.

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
