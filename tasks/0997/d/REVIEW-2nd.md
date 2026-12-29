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
