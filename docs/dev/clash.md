# Clash check

Read this for: the clash check, its pair tests and helper programs.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/clash.py** (clash check, task 0065: rigid bodies from the motion, boxes, screw motion between
  frames, tool zones, rows and texts; task 0110: a turning part's surface where another part
  can come – `footprint`, `local_points` –, `repeats` turned, `symmetry_order`; task 0474:
  `Motion` = every part's place at every moment, a part that never moves kept once),
- **core/clash_pairs.py** (task 0474: the pair tests – `Mesh`, `narrow`, `separation` on Blender's BVH
  trees – and the loop over the moments, `Pairs`; `blender/clash.Check` is one, a helper builds
  one from plain arrays: `from_plan`, `run_job`), clash_pool.py (its helper programs: Blender
  started empty in the background – `--factory-startup`, no project –, or this Python with
  `bpy`; FRESING_CLASH_HELPERS=<n>; jobs one at a time, ticks, Stop kills),
- **blender/clash.py** – clash check (task 0065): reads every part's place per frame (and G-code corners), groups
  rigid bodies, checks pairs that move against each other (boxes, then BVH: depth = deepest
  surface point inside the other, long faces split), between frames where a pair moves fast;
  rows + markers + fingerprint of the built keys in scene.fresing.clash; red overlay (gpu draw
  handler); HOOKS for later tasks (hoses); ops_clash.py, ui_clash.py (6 Animation > Clash
  check). Task 0092: parts that turn in place and are round (rollers, sheaves, drums, a coil)
  are held still on their carrier (`_hold_still`); a turning part that is not round (a spoked
  sheave) and a part resting on it outside the room its features sweep are checked once per
  turn (`_still_pairs`); big parts first look for a gap (box trees, `separation`). Task 0110: every
  pair looks for a gap first (`_gap_worth`; small parts a few mm apart are tested instead), a
  pair whose part turns against the other and is round where the other comes is left for the
  rest of the turn (`_maybe_window`, `_pair_spins`, `_near_points`), one that repeats after a
  step of angle (a rim fence's posts) once that step was checked with no clash (`_period_done`);
  a hit closes such a window (`_hit`)

## Learned the hard way

- Blender's `BVHTree.find_nearest` / `find_nearest_range` are millimetres off on long thin triangles (draft meshes have
  faces 1 m long and 2.5 mm wide; a point lying on one was reported 0.7 mm away, and the range search skipped the face
  at 2 mm). Cut long faces into short ones before a nearest-point tree (`core/clash.split_long`), and build the tree
  round the mesh's own centre (32-bit numbers; parts drawn metres from their origin lost the micrometres a ray needs).
- The app-made tool copies (task 0040) are meshes of several pieces with faces turned both ways: an inside/outside
  test that trusts the face normals goes wrong on them (`clash.Mesh._orient` turns them right).
- An inside test that trusts the nearest face's normal fails beside a sharp outer edge: the face whose edge is nearest
  can point away from the point (the cut end of a U-shaped claw), so a point 15 mm *outside* read 15–60 mm inside
  (task 0067: 18 of the double arm's 27 rows). `clash.Mesh._inside` decides by the normal only when the point lies
  straight below the face (`FACING` 0.999), else by rays (`tests/test_clash.py`, a knife-edge wedge).
- The clash check found that the test tour's "Boom up" turned the boom down through the base (the joint axis from
  `axis_from_hit` pointed along +Y): fixed in 0065. Run it on a new tour set's animations.
- `clash.split_long` cut every face longer than 25 mm by halving it at its longest edge: a sliver 60 m long became
  3^10 pieces, a vessel's deck and hull billions, and the clash check ran out of memory. Since task 0077 a long thin
  face is cut into a strip (about 2 x length / 25 mm pieces), a wide face stays whole, and a mesh past
  `MESH_BUDGET` is cut coarser.
- The clash check's step between two frames (`core/clash.screw_between`) reads the turn of a body from float32
  matrices with `acos`: when a body turns very slowly while it moves a lot (a slide on a vessel whose sway is at a
  turning point, a cylinder whose angle stands still) that turn is off by ~1e-4 rad and the in-between place by up to
  centimetres: false rows of 1–2 mm (task 0091). The demo's test checks with the sea at rest (`vessel_motion.at_rest`),
  and a cylinder's base pin nearer its hinge than its rod pin keeps its angle moving (clash lane open point).
- With vessel motion on, everything moves: a roller turns in place against the *deck*, not the world. The clash check
  looks for a turning part's carrier among the biggest bodies its box meets too; sorted smallest first, the deck's
  body was cut off and no roller was held (task 0092).
- A box tree built from a Z-order (Morton) sort has nodes that jump across the model (a block of the sorted list can
  straddle a big boundary: a node as long as the whole rope). Halving at the median of each node's longest side, all
  nodes of a level at once (one sort per block), gives compact nodes and is just as fast (task 0092).
- A part turned by a small angle lands near itself whatever its shape: a roller with a flat or a wheel 2 mm off its
  centre, turned by 1/720 turn, landed within 0.25 mm and was taken for a part that repeats – their clashes were
  missed (found by `tests/test_clash_turning.py`, task 0110). A turned point must land within a share (2 %) of how far
  the turn moved it (`core/clash.repeats(rel=)`), and the symmetry is read from the sharp corners only
  (`symmetry_order`): round faces fit any small turn.
- Looking for a gap (`separation`) costs 5–25 ms; testing two small parts point by point 0.2–2 ms. A search for every
  pair made the PC check's Heavy machine (3,000 tiny parts) 7 x slower, and the demo's drop cradles (frames a few mm
  apart) slower too. Small parts look for a gap only once their tests have cost `SEP_AFTER` faces since the last
  search (counted in faces, not seconds: the same scene must give the same rows), task 0110.
- A grid seen along an axis (`unround_band`, 64 cells, points 1/60 of the part's size apart) is far too coarse for a
  part 24 m across: every drive part beside the demo's rim fence looked close to its posts. Look only at the part's
  surface where the other part can come, a few mm apart (`local_points`, task 0110).
- Blender's matrices are float32: 136 m up (a wind turbine's rotor, task 0116) two parts of one rigid body differed by
  3e-5 m, more than the clash check's 2e-5 m rigid tolerance, and the shaft and generator of one body were checked
  against each other (1.5 mm "clashes" where their faceted round faces touch). `core/clash.rigid_groups(reach=)` allows
  4 float32 steps of the parts' distance from the origin.
- A behaviour added by code that registers itself (a clash-check hook in `clash.HOOKS`) works only while that code is
  loaded: a demo kit's stages are loaded only while the kit is built, so its ROV was checked again in the reopened
  project (task 0228's open point). What a project must keep doing is stored in the project – a custom property on the
  object (`clash.NO_CLASH` on a model root, task 0247), which a save, a reopen and a model update keep.
- The clash check's memory on a big model went into things made for every part "just in case" (task 0327, stress
  model 11,228 parts): a float64 ``Mesh`` with its orientation – which builds a BVH tree – for every unique mesh at the
  set-up (2.3 GB, 12 s), and the whole motion (P, T, 4, 4) worked out and copied several times to find the rigid bodies
  (1.5 GB). Only a few hundred parts ever reach a test: meshes wait as Blender's float32 / int32 numbers
  (``clash._Meshes``) and the motion is grouped a chunk of parts at a time (``core.rigid_groups_of``): 3.8 → 1.0 GB
  extra, same rows. Make per-part work lazy when most parts are standing.
