# 1006k · Fixed parts during a film

**No go for automatic grouping. Go for proof and measurement only.** The 0997e queue
trial replaced 25,000 placements with 250 objects before launch. A real job
must still load the full project, Build it and pay to make the blocks.
0997f also saw different RGB hashes. Either cost or a wrong picture can
rule this out.

## Findings, worst first

1. **A wrong pixel can pass a geometry test.** On live ground with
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

A second 25k shared-box control at 96 × 54, one sample, 25 mm lens,
eye (24, −67, 52) m, diffuse and sun also matched. It is a geometry
control, not a reconstruction of every 0997f surrounding.

## Owner decisions before a build

- Must every output channel match exactly, even in indirect light? Assume yes.
- May a later study try a separately labelled draft preview with an explicit tolerance? Assume no.
- What minimum time saving and maximum extra RAM or VRAM justify use on the RTX 3090?
- May the lead schedule a representative Windows CPU and RTX 3090 comparison before any release decision?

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
4. Keep frequent repeats shared. The experiment rejects a mesh with
   100 or more users. Also count copies with the same source identity
   and estimate extra bytes from duplicated triangles, corners and
   attributes. Cap both triangles and bytes, reject if uncertain.
   A hundred tiny boxes is a test batch size, not a memory budget.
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

## First checks on the alternatives

On the crane's lead motions at 2,000 added boxes, both alternatives
produced 2,000 evaluated instances. Same six decoded pictures in all
four cases. Seconds and peak resident MiB follow.

| Representation | Setup | Through first PNG incl. setup | Later PNG | Inside Cycles, later | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Separate | 0 | 2.48 | 0.306 | 0.021 | 992 |
| 20 disconnected blocks | 0.09 | 2.61 | 0.037 | 0.014 | 947 |
| One Geometry Nodes object, Instance on Points | 0.14 | 3.18 | 0.059 | 0.037 | 949 |
| One empty instancing the original collection | 0.28 | 2.91 | 0.490 | 0.056 | 992 |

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
  creation. It is not the Start button time reported in 0997e. **Later**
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

## Coverage beyond the twelve large projects

The large pairs exercise lead motions, product video, a cut, an
assembly sequence, a driving truck, sea and deck motion, digging,
weather, a clash, cables, CNC and a three-camera film. Their enabled
blocks contain only eight distinct kinds. A separate set of small
comparisons adds 100 boxes to each job and samples six frames from
start to end. `coverage_check.py` compares the union of enabled kinds
with `steps.ids()` and found all 23. This tests each kind in a film,
not every transition or every kind at 100k.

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
The replay runs serially. Raw per-frame measurements are in
`measurements.json` there. `report.py` reads the PNGs and timings.
`PYTHONPATH=. ~/venv/bin/python -m pytest -q tasks/1006/k/test_one_piece.py`
checks all ordered world face corners, the object count reduction,
protected inputs, the complete-collection rule and detection of a
one-unit change to one alpha value. Four tests passed.

**Session** Codex GPT-6. The assignment names GPT-6.3 Astra · High.
The exact picker variant and effort are unavailable here. High is
appropriate for a silent picture error. No private models, Windows
session, GPU result or change to the shipping app.
