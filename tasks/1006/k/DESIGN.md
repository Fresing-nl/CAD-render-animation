# 1006k · Fixed parts during a film

**No go for automatic joining.** In 27 of 288 paired tour frames,
at least one point changed. The worst change was 250 out of 255.
Keep the ordinary path. For identical repeats, investigate Geometry
Nodes first. Both instance methods kept the pictures in two small
trials. Only Geometry Nodes made later frames appreciably quicker.

**The potential saving is real on this CPU.** The table shows medians
across twelve tour projects, separate objects → blocks. Times start
with the render copy ready. Each first picture includes the cost of
grouping. These are tiny stress renders with additional fixed boxes.
No claim about an overnight ship film follows from them.

| Added boxes | First PNG, s | Later PNG, s | Peak MiB | Jobs with changed pixels | Worst change |
|---:|---:|---:|---:|---:|---:|
| 2,000 | 1.93 → 2.22 | 0.418 → 0.066 | 995 → 953 | 1 of 12 | 15 |
| 10,000 | 4.12 → 4.55 | 2.473 → 0.112 | 1,389 → 1,178 | 0 of 12 | 0 |
| 25,000 | 6.20 → 3.06 | 7.520 → 0.261 | 2,122 → 1,600 | 2 of 12 | 250 |
| 100,000 | 18.45 → 12.76 | 27.186 → 1.035 | 5,997 → 3,738 | 3 of 12 | 176 |

At 100k the median time per later picture **outside Cycles** fell from
26.09 to 0.64 s. Inside Cycles it fell from 1.20 to 0.39 s. The first
saving is the strongest reason to investigate this on a GPU machine.
Blender and the app still have to process objects on the host. A GPU
changes the cost of tracing and can also change scene transfer costs.
The 0997e queue trial grouped before launch. Loading the original file
and Build still take their ordinary time in this proposal.

## Findings, worst first

1. **A wrong pixel can pass a geometry test.** Weather at 25k changed
   an almost white point to almost black. The 100k vessel also had a
   110-level error on one point. On live ground with
   2,000 added boxes, point (8, 21), zero-based from top left, went
   from RGB (183, 157, 127) to (175, 145, 112) on frames 16–19.
   Each arm repeated exactly. Making the shared box meshes single-user
   **without joining** produced the same change. Baking those vertices
   and then joining added no difference in this case. With no indirect
   bounces the difference vanished. Disabling the boxes' shadow rays
   alone did not remove it. This isolates an indirect-light sensitivity
   to mesh sharing. It does not identify a particular ray or Cycles
   instruction. Protect even modest sharing until it is proved safe.
2. **Effects can change over most of a surface.** Per-object random
   values and object-space textures fail even with unchanged geometry.
   A bevel shader can see a neighbouring part as the same object.
3. **Deleting the originals can consume the saving.** Profiled at
   10,000 boxes, a second grid in a process with the first still
   resident spent 10.15 s in Blender’s batch removal alone. A whole
   collection can instead be unlinked, retaining its data in memory.
   Do not assume a real imported collection is entirely eligible.
4. **Known fixed is a strong assumption.** The extra boxes have no
   app identities. No selection rate on a real ship follows from this.
   The 0997c cable Build speedup is outside this design.

## Why image checksums can change

The original 0997f report provides no paired images or differing point
coordinates. Its exact first differing ray cannot be recovered from
hashes. The following controlled comparisons reproduce failure modes.
Numbers are maximum absolute 8-bit channel change and number of changed
pixels. The small scene has 100 boxes, Cycles CPU, 320 × 180, four
samples, fixed seed, no denoising unless specified.

| Change or risk | Measured result | What to keep |
|---|---|---|
| Object order | Reverse creation 0 / 0. Reverse links on live ground also exact | Sort IDs and preserve face order. Refuse coincident surfaces, ties, index or ID reads. A new acceleration tree can still affect hits. |
| Sampling noise | Repeat 0 / 0. Seed 0 to 1 gave 124 / 28,531 | Keep frame, seed schedule, device, sampling, bounces and light settings. A fixed seed cannot make different light paths equal. |
| Round edges | Bevel node, 70 mm pitch, 108 / 1,156. Single baked boxes to blocks alone 108 / 1,154 | Preserve topology and loop normals. Reject bevel nodes, smoothing across parts and modifiers. Never weld. |
| Random colour | Object Info Random to emission 104 / 40,275. Separate baked boxes still matched | Keep separate. An explicit attribute would require a separately proved shader conversion. |
| Object coordinates | Texture Coordinate Object to emission 165 / 39,192, already present on baking | Reject local, generated, bounding-box and implicit texture coordinates. Only allow proved invariant inputs. |
| Shadows and indirect light | Flat emission, direct-only diffuse and ordinary diffuse each 0 / 0 here. Live ground failed as above | Keep shadow and ray flags, receivers and links. Reject unproved combinations. Turning off bounces is a diagnostic only. |
| Denoiser | Diffuse grouped versus separate with denoising 0 / 0 | Match device, method and guiding passes. Check before and after filtering. Denoising was off in the failing tour pair. |

A 25k shared-box control at 96 × 54, one sample, 25 mm lens,
eye (24, −67, 52) m, diffuse and sun also matched. This control isolates geometry.
The wide sky and sea comparisons below use the app’s actual surroundings.

## Owner decisions before a build

- Must every output channel match exactly, even in indirect light? Assume yes.
- May a later study try a separately labelled draft preview with an explicit tolerance? Assume no.
- What minimum time saving and maximum extra RAM or VRAM justify use on the RTX 3090?
- May the lead schedule a representative Windows CPU and RTX 3090 comparison before any release decision?

## Largest observed change

In the 25k weather job the same point (61, 33) changed on all six
frames. Frame 19 went from (251, 248, 244) to (1, 1, 1). Copying
each box mesh to its own data, leaving the objects separate, gave
(1, 1, 1) too. At zero bounces the two arms gave (239, 234, 229) and
(1, 1, 1). Disabling shadow rays on the boxes gave (251, 248, 244)
and (192, 184, 170). Marking the boxes with magenta emission also
gave different colours at that point. Sharing affects the result
even without indirect light here. Shadowing explains part of this
difference. These tests cannot distinguish a changed intersection
from every effect of the sampling order. They do rule out a remedy
that only keeps the seed or disables denoising.

## Boundary under test

Use only the background worker's disposable copy after
`blender/queue.py::_setup_animation` and before `_render_frame`.
Never write it back. Treat all existing tour objects as protected. For
the experiment inject a known fixed assembly after setup, in both arms.
Measure the cost of replacing these objects, including the first graph
update. This tests what is possible with a known safe list. It cannot
establish which parts of an arbitrary import are safe.

The experiment lives on `prep/1006k-one-piece`, based on 368b3aeb7.
No saved fields or changes to the project format.

## Which parts may go together

Start with nothing eligible. Require a positive proof for the **whole**
film, including subframes, all shots and every enabled render layer.
A still first and last frame, an empty animation slot or a name prefix
does not suffice. Reject the entire affected subtree or collection for
a group operation. An unreadable reference, a new step kind or a handler
with unknown scope vetoes the job.

1. Accept only local, single-owner imported mesh leaves in the same
   collection and layer state. No instances, parenting to bones, linked
   data, overrides or outside users. Follow parent, constraint and driver
   dependencies both ways, including their targets, custom properties,
   data, materials, node groups and collections. Reject keys, actions,
   NLA, drivers, transforms that can change, modifiers, shape keys,
   particles, physics, generated parts, subdivided or displaced surfaces.
2. Resolve names **and** UIDs, paths, groups, wildcards, child sets and
   look changes before making blocks. Protect participants and targets of
   all steps (including visibility, fades, CAD return, poses, sequences,
   exploded views and cross sections), joints, cables, cutters, decals,
   labels, trails, measurements, screen overlays, cameras, focus points,
   simulation, ground, water, collision and clash checks. Include implicit
   reads such as camera framing from bounds. Blender's user map cannot
   find strings in app settings or a Python handler. A provider must
   declare its complete read/write set or refuse.
3. Reject hidden parts, holdouts, shadow catchers, indirect-only layers,
   differing ray flags, light/shadow linking, masks, object/material
   indices, Cryptomatte, per-object AOVs, outlines and object-dependent
   compositing. Reject any shader whose invariance has no proof, even
   inside nested groups, on other surfaces sampling the changed parts
   or in the world. Start with no slots and flat shading. No UVs, custom
   normals or attributes to drop. No welding, remeshing or fresh bevels.
4. Keep **all shared meshes** separate in any build based on this evidence.
   The stress experiment rejected a mesh with 100 or more users. Also count copies with the same source identity
   and estimate extra bytes from duplicated triangles, corners and
   attributes. Cap both triangles and bytes, reject if uncertain.
   A hundred tiny boxes is a test batch size. Set a separate memory budget.
5. Partition only after these checks. Preserve each loop and face order.
   Initially require translation alone and exact representability of
   world vertices. Negative scale changes winding, nonuniform transforms
   affect normals and baking coordinates far from zero can lose detail.
   Even matching vertices do not prove equal ray intersections.

## Where a later build would fit

- Shared `fresing_render/queue_runner.py:194` reopens a file per job.
  It can fall back to the **original file**. Only this worker may create
  a single-use in-memory permit for a confirmed separate queue copy.
  Never infer permission from background mode. The server card and PC
  check also call `queue.run_job`. No save, undo, editing or reuse.
- Shared `blender/queue.py::_film` does setup, fingerprint, resume and
  broken-picture checks. Use the original scene through all of them.
  Only consider a local film with work left, before the first missing
  frame. Skip shares, mixed resumes, stills, estimates and single frames.
  No gain during Build. Check stop between batches. After partial failure,
  discard the process and start clean with the ordinary path. Never try
  to undo in place or publish a frame from partial geometry.
- Proposed new `blender/static_reads.py` returns the protected IDs and
  refusal reasons for the job. `core/static_plan.py` takes immutable
  facts, a memory ceiling in bytes and remaining frame count. Return
  stable batches of IDs, excluded counts by reason and estimated bytes.
  Empty plan on missing evidence. `blender/static_blocks.py` consumes
  the permit and validated plan once, returns counts and timings. No
  persistent cache, settings or `fields.json` entries of any kind.
- Keep shared `animation.py`, `steps/`, `film_stamp.py`, `handlers.py`,
  `props.py`, UI and saved files read-only. Adding provider hooks later
  needs separate ownership. Do not mix frames made with different
  rendering methods in one cache if exact parity ever fails.

## Keeping the instances

On the crane's lead motions at 2,000 added boxes, both alternatives
produced 2,000 evaluated instances. Same six decoded pictures in all
four cases. Seconds and peak resident MiB follow.

| Representation | Setup | Through first PNG incl. setup | Later PNG | Inside Cycles, later | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Separate | 0 | 2.48 | 0.306 | 0.021 | 992 |
| 20 disconnected blocks | 0.09 | 2.61 | 0.037 | 0.014 | 947 |
| One Geometry Nodes object, Instance on Points | 0.14 | 3.18 | 0.059 | 0.037 | 949 |
| One empty instancing the original collection | 0.28 | 2.91 | 0.490 | 0.056 | 992 |

The harder case is the **25,000-box weather job** with the 250-level
error. Both alternatives preserved all six pictures including that
point. Each produced 25,000 evaluated instances.

| Representation | Setup | Through first PNG incl. setup | Later PNG | Inside Cycles, later | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Separate | 0 | 4.46 | 1.290 | 0.686 | 1,816 |
| 250 disconnected blocks | 1.89 | 2.70 | 0.632 | 0.531 | 1,251 |
| One Geometry Nodes object | 32.91 | 33.54 | 0.543 | 0.490 | 1,230 |
| One collection instance | 44.03 | 52.88 | 1.290 | 0.913 | 1,797 |

Geometry Nodes needed about 39 later frames to recover its first-frame
penalty at those rates, or about 40 frames in all. Recheck the break-even point on each machine. Time the instance check separately in a build. It is
included here, so the setup column measures more than creation.

The collection still owns all the objects. Geometry Nodes replaces
placements by points but keeps a prototype mesh. It suits identical
copies. Neither trial proves what happens with unrelated meshes.
Instance setup includes checking the evaluated count. First picture
is one observation per process. Later time is the median of five.
Jobs overlapped on a four-CPU Linux machine. Small differences can be noise.

## How to read the measurements

On Linux AMD EPYC 9V74, four CPUs allowed, 16 GiB, Blender 5.2.3
as bpy with Fresing registered, Cycles CPU four threads. Concurrent
runs shared those CPUs. Treat small time differences and rankings
across projects with caution.

- Build real public tour files with `tour.build_all`. Reopen a file in
  a disposable process and run `queue._setup_animation` on its named
  animation. Add 2,000, 10,000, 25,000 or 100,000 boxes **in addition**
  to the native project. Use the 0997f 70 mm cube, 100 mm pitch,
  square grid and three heights around the origin. No assembly parents,
  a new mesh every 50 placements to stay below the test sharing veto.
  The grid can occlude tour geometry. This is a stress scene.
- Control leaves every placement. Trial concatenates 100 at a time
  without welding, with the same 12 triangles per box. At 2k and
  10k remove the old objects in one batch. At 25k and 100k swap out
  the dedicated collection, leaving the original IDs in memory.
  The first 100k ground process using removal was stopped at 600 s
  from process start without completing grouping. Its replacement
  finished the swap and graph update in 6.89 s. Do not compare setup
  scaling across the method change.
- **First** is elapsed seconds from the ready grid through the first
  verified and renamed PNG, including grouping and the view layer update.
  It excludes process startup, opening, Build, fingerprinting and grid
  creation. 0997e started timing at the Start button. **Later**
  is the median of the next five `queue._render_frame` calls, including
  frame change, handlers, picture checks and saving. **Peak** is Linux
  process high-water RSS through the pictures, MiB. First and peak are
  single observations per arm of the tour table. No MP4 or exit timing.
- Frames 14–19, Draft, 96 × 54, persistent data, one sample, seed zero,
  no animated seed or denoiser. Decode the finished PNGs to RGBA and
  subtract as signed integers. **Max** is the largest absolute channel
  change out of 255. **Changed** counts points across all six frames
  (31,104 positions). A point changing on six frames counts six times.
  A zero here cannot promise subpixel, linear, full-resolution or
  whole-film parity. The source file digest matched after every pair.
- **Cycles** is time inside `_cycles.render`, including engine work and
  CPU tracing. **Other** subtracts that call per frame before taking
  the median. It includes host-side scene evaluation, handlers, other
  render preparation and file work. Independent medians need not add.
  Fewer objects to evaluate should still help on an RTX 3090. The
  tracing time will change, as can upload, acceleration structures,
  VRAM and synchronisation. Neither column is a pure GPU prediction.

## Five fresh pairs per size

The 0997f wide sea camera with the trial grid, 50 users per mesh.
Alternate separate-first and grouped-first jobs in fresh processes.
Swap whole collections at all three sizes. Medians of five, including
the grouping cost in the first time. Frames 14 and 15 matched in
all 15 pairs. Each row in `sea.json` on the prep branch holds first,
gap, grouping and peak in that order. The `points` pairs give maximum
channel difference and changed point count.

| Boxes | Through first PNG, s | Gap, s | Peak MiB | Group, s |
|---:|---:|---:|---:|---:|
| 2,000 | 0.974 → 0.610 | 0.096 → 0.047 | 559 → 521 | 0.107 |
| 10,000 | 2.171 → 1.100 | 0.421 → 0.125 | 956 → 765 | 0.466 |
| 25,000 | 7.444 → 2.351 | 1.320 → 0.193 | 1,697 → 1,250 | 1.553 |

Also repeated the wide **SEA and SKY** setups with one mesh shared
25,000 ways, 250 parents of 100 parts, 25 mm lens, the coordinates
above and `world.apply`. Deliberately replace these with 250 blocks
for diagnosis. Six decoded pairs each, zero changes. The earlier
review's failure is scene-dependent or requires details missing from
its recipe. No original project files or hash inputs were available.

## Coverage beyond the twelve large projects

The large pairs exercise lead motions, product video, a cut, an
assembly sequence, a driving truck, sea and deck motion, digging,
weather, a clash, cables, CNC and a three-camera film. Their enabled
blocks contain only eight distinct kinds. A separate set of small
comparisons adds 100 boxes to each job and samples six frames from
start to end. `coverage_check.py` compares the union of enabled kinds
with `steps.ids()` and found all 23. These samples leave some transitions
untested. Only the twelve large jobs ran at every size.

| Extra tour stop | What it adds | Max | Changed |
|---|---|---:|---:|
| film_things | Hide, show, pose and CAD return | 0 | 0 |
| fade | Fade out and a return fade added for this test | 15 | 3 |
| camera_moves | Camera move | 0 | 0 |
| play_view | Exploded view | 0 | 0 |
| vessel_work | Vessel step | 0 | 0 |
| cylinder | Cylinder | 0 | 0 |
| mechanism | Mechanism | 0 | 0 |
| screen_step | Screen | 0 | 0 |
| ground_cut | Ground step | 1 | 2 |
| transporter_corner | Bed | 0 | 0 |
| cable_lift | Cable lift | 0 | 0 |

## Repeating the work

On [the prep branch](https://github.com/Fresing-nl/CAD-render-animation/tree/prep/1006k-one-piece/tasks/1006/k)
run `PYTHONPATH=. ~/venv/bin/python tasks/1006/k/repeat.py /path/to/new/output`
from the repository root with a fresh location outside the repository.
The replay runs serially. Add `--verify` to check an existing output
folder. Add `--verify --require-exact` to make any changed picture fail
the check. The recorded run passed the completeness check and failed
exactness with 45 changed points across 63 pairs of jobs. The 48 main
pairs account for 40, the 11 small step pairs for five and the four
instance pairs for zero. Raw per-frame measurements are in
`measurements.json` there. `report.py` reads the PNGs and timings.
`PYTHONPATH=. ~/venv/bin/python -m pytest -q tasks/1006/k/test_one_piece.py`
checks all ordered world face corners, the object count reduction,
protected inputs, the complete-collection rule and detection of a
one-unit change to one alpha value. Five tests passed on b6097598e.
The timings predate the final guard against stale lists and unsupported
transforms. Repeating the 2k ground and 25k weather blocks after that
guard matched all twelve earlier grouped images exactly.

**Session** 29–30 December 2026 · Codex GPT-6. The assignment names GPT-6.3 Astra · High.
The exact picker variant and effort are unavailable here. High is
appropriate for a silent picture error. No private models, Windows
session, GPU result or change to the shipping app.

## Tour measurements

48 of 48 pairs complete. 6 pairs changed at least one point. 27 of 288 frames differed, at 40 positions in total.

Seconds except for peak MiB and point counts. Each arrow runs from separate objects to blocks. The last column is already included in the first PNG.

### 2,000 added parts

| Stop | Parts | Max | Changed | First | Later | Peak | Cycles | Other | Group |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cables | 2000 | 0 | 0 | 5.47 → 5.05 | 0.166 → 0.059 | 1039 → 983 | 0.053 → 0.042 | 0.082 → 0.016 | 0.16 |
| clash | 2000 | 0 | 0 | 5.10 → 6.12 | 0.065 → 0.073 | 1000 → 960 | 0.027 → 0.058 | 0.037 → 0.008 | 0.15 |
| cutaway | 2000 | 0 | 0 | 1.56 → 2.82 | 0.545 → 0.026 | 995 → 949 | 0.043 → 0.014 | 0.508 → 0.013 | 0.09 |
| film | 2000 | 0 | 0 | 1.79 → 1.43 | 0.382 → 0.039 | 993 → 952 | 0.038 → 0.025 | 0.332 → 0.014 | 0.23 |
| gcode | 2000 | 0 | 0 | 1.33 → 1.06 | 0.408 → 0.033 | 1000 → 956 | 0.029 → 0.015 | 0.376 → 0.018 | 0.10 |
| lead_motions | 2000 | 0 | 0 | 2.48 → 2.61 | 0.306 → 0.037 | 992 → 947 | 0.021 → 0.014 | 0.286 → 0.022 | 0.09 |
| productvideo | 2000 | 0 | 0 | 1.76 → 2.60 | 0.501 → 0.048 | 989 → 951 | 0.045 → 0.030 | 0.454 → 0.017 | 0.15 |
| sequence | 2000 | 0 | 0 | 5.95 → 2.85 | 0.489 → 0.089 | 996 → 953 | 0.037 → 0.054 | 0.447 → 0.021 | 0.13 |
| soil | 2000 | 15 | 4 | 2.17 → 1.40 | 0.429 → 0.103 | 1145 → 1093 | 0.049 → 0.046 | 0.370 → 0.056 | 0.12 |
| vehicle_drive_truck | 2000 | 0 | 0 | 2.06 → 1.84 | 0.437 → 0.100 | 1022 → 973 | 0.038 → 0.049 | 0.406 → 0.041 | 0.19 |
| vessel | 2000 | 0 | 0 | 1.35 → 0.81 | 0.213 → 0.134 | 676 → 611 | 0.097 → 0.076 | 0.113 → 0.071 | 0.14 |
| weather_step | 2000 | 0 | 0 | 1.12 → 0.91 | 0.615 → 0.601 | 690 → 621 | 0.513 → 0.531 | 0.117 → 0.063 | 0.13 |

### 10,000 added parts

| Stop | Parts | Max | Changed | First | Later | Peak | Cycles | Other | Group |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cables | 10000 | 0 | 0 | 6.58 → 10.20 | 0.645 → 0.118 | 1420 → 1204 | 0.176 → 0.101 | 0.482 → 0.017 | 4.76 |
| clash | 10000 | 0 | 0 | 4.84 → 3.84 | 0.532 → 0.066 | 1387 → 1182 | 0.129 → 0.058 | 0.388 → 0.008 | 2.43 |
| cutaway | 10000 | 0 | 0 | 3.81 → 4.84 | 3.310 → 0.100 | 1390 → 1172 | 0.142 → 0.056 | 3.117 → 0.052 | 2.54 |
| film | 10000 | 0 | 0 | 2.46 → 3.80 | 2.169 → 0.048 | 1384 → 1174 | 0.121 → 0.028 | 2.047 → 0.020 | 2.87 |
| gcode | 10000 | 0 | 0 | 4.43 → 9.11 | 3.191 → 0.101 | 1386 → 1173 | 0.218 → 0.057 | 2.973 → 0.044 | 2.37 |
| lead_motions | 10000 | 0 | 0 | 2.57 → 5.25 | 2.201 → 0.113 | 1381 → 1177 | 0.118 → 0.055 | 2.084 → 0.057 | 2.11 |
| productvideo | 10000 | 0 | 0 | 4.76 → 6.24 | 2.745 → 0.130 | 1392 → 1179 | 0.248 → 0.105 | 2.536 → 0.026 | 3.68 |
| sequence | 10000 | 0 | 0 | 5.38 → 4.86 | 3.162 → 0.086 | 1394 → 1179 | 0.194 → 0.055 | 3.018 → 0.036 | 2.71 |
| soil | 10000 | 0 | 0 | 5.97 → 4.26 | 2.842 → 0.115 | 1543 → 1315 | 0.205 → 0.050 | 2.705 → 0.064 | 2.74 |
| vehicle_drive_truck | 10000 | 0 | 0 | 2.76 → 4.15 | 3.452 → 0.110 | 1415 → 1208 | 0.183 → 0.061 | 3.296 → 0.060 | 2.65 |
| vessel | 10000 | 0 | 0 | 1.34 → 2.86 | 0.340 → 0.152 | 1085 → 850 | 0.107 → 0.093 | 0.230 → 0.060 | 2.32 |
| weather_step | 10000 | 0 | 0 | 1.94 → 3.04 | 1.003 → 0.474 | 1084 → 841 | 0.659 → 0.414 | 0.333 → 0.054 | 2.36 |

### 25,000 added parts

| Stop | Parts | Max | Changed | First | Later | Peak | Cycles | Other | Group |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cables | 25000 | 0 | 0 | 7.65 → 4.07 | 2.004 → 0.201 | 2155 → 1576 | 0.386 → 0.106 | 1.524 → 0.089 | 1.25 |
| clash | 25000 | 0 | 0 | 11.53 → 5.46 | 1.220 → 0.183 | 2122 → 1573 | 0.246 → 0.100 | 0.974 → 0.061 | 1.30 |
| cutaway | 25000 | 0 | 0 | 7.19 → 2.96 | 8.569 → 0.256 | 2117 → 1616 | 0.301 → 0.088 | 8.229 → 0.168 | 1.20 |
| film | 25000 | 0 | 0 | 7.97 → 3.07 | 7.452 → 0.211 | 2118 → 1607 | 0.335 → 0.087 | 7.145 → 0.122 | 1.21 |
| gcode | 25000 | 0 | 0 | 5.16 → 2.98 | 7.720 → 0.300 | 2127 → 1607 | 0.311 → 0.094 | 7.422 → 0.206 | 1.20 |
| lead_motions | 25000 | 0 | 0 | 7.16 → 3.05 | 6.914 → 0.348 | 2125 → 1601 | 0.484 → 0.111 | 6.594 → 0.232 | 1.24 |
| productvideo | 25000 | 0 | 0 | 4.70 → 4.21 | 9.234 → 0.205 | 2122 → 1561 | 0.431 → 0.089 | 8.829 → 0.114 | 1.62 |
| sequence | 25000 | 0 | 0 | 15.05 → 3.99 | 9.050 → 0.267 | 2122 → 1599 | 0.320 → 0.081 | 8.731 → 0.183 | 1.09 |
| soil | 25000 | 15 | 4 | 5.25 → 2.84 | 7.588 → 0.278 | 2305 → 1730 | 0.307 → 0.093 | 7.292 → 0.194 | 0.93 |
| vehicle_drive_truck | 25000 | 0 | 0 | 4.86 → 6.51 | 7.707 → 0.272 | 2156 → 1606 | 0.397 → 0.087 | 7.309 → 0.172 | 2.36 |
| vessel | 25000 | 0 | 0 | 4.50 → 2.00 | 0.871 → 0.225 | 1827 → 1285 | 0.295 → 0.145 | 0.619 → 0.083 | 1.26 |
| weather_step | 25000 | 250 | 6 | 4.46 → 2.70 | 1.290 → 0.632 | 1816 → 1251 | 0.686 → 0.531 | 0.569 → 0.098 | 1.89 |

### 100,000 added parts

| Stop | Parts | Max | Changed | First | Later | Peak | Cycles | Other | Group |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| cables | 100000 | 0 | 0 | 18.60 → 15.77 | 4.763 → 0.985 | 5782 → 3800 | 0.994 → 0.680 | 3.576 → 0.307 | 9.65 |
| clash | 100000 | 0 | 0 | 18.30 → 14.46 | 3.736 → 0.919 | 5813 → 3741 | 0.931 → 0.599 | 2.840 → 0.319 | 9.41 |
| cutaway | 100000 | 0 | 0 | 20.07 → 12.83 | 39.536 → 1.262 | 6008 → 3725 | 1.097 → 0.369 | 38.439 → 0.803 | 10.00 |
| film | 100000 | 0 | 0 | 20.17 → 17.76 | 33.994 → 1.133 | 6046 → 3748 | 1.710 → 0.329 | 32.776 → 0.787 | 9.95 |
| gcode | 100000 | 0 | 0 | 20.14 → 10.53 | 51.038 → 0.913 | 6035 → 3721 | 1.480 → 0.280 | 49.937 → 0.657 | 8.10 |
| lead_motions | 100000 | 0 | 0 | 17.45 → 9.44 | 38.865 → 1.736 | 6061 → 3793 | 1.973 → 0.417 | 36.495 → 1.319 | 6.44 |
| productvideo | 100000 | 0 | 0 | 14.39 → 12.70 | 27.021 → 0.974 | 5986 → 3734 | 1.227 → 0.340 | 25.943 → 0.629 | 10.41 |
| sequence | 100000 | 0 | 0 | 26.29 → 14.76 | 25.828 → 0.951 | 5983 → 3708 | 1.108 → 0.304 | 24.720 → 0.629 | 9.40 |
| soil | 100000 | 15 | 18 | 32.93 → 12.40 | 33.872 → 1.084 | 6155 → 3852 | 1.632 → 0.454 | 32.239 → 0.655 | 6.89 |
| vehicle_drive_truck | 100000 | 0 | 0 | 15.74 → 9.15 | 27.351 → 1.015 | 6027 → 3767 | 1.166 → 0.302 | 26.239 → 0.713 | 6.63 |
| vessel | 100000 | 110 | 1 | 18.17 → 13.65 | 3.574 → 1.055 | 5554 → 3453 | 0.944 → 0.616 | 2.638 → 0.229 | 9.21 |
| weather_step | 100000 | 176 | 7 | 14.50 → 10.03 | 3.850 → 1.206 | 5556 → 3427 | 1.290 → 0.984 | 2.584 → 0.221 | 8.68 |
