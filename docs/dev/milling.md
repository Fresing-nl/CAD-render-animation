# Milling, CNC, coolant

Read this for: milling, tool marks, G-code, rotary axes, tool changes, the app's own toolpath, chips, air, coolant liquid.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/machining.py** (milling: bit shapes, straight segments, Manifold booleans, tiles),
- **core/chips.py** (chip presets per material x bit, chip shapes, height fields, chip flight),
- **core/air.py** (air blast, task 0039: the jet and the wall jet where it meets a surface; the chips
  in chips.py feel it, lying chips are picked up again as copies),
- **core/gcode.py** (G-code reader, LinuxCNC/RS274NGC: moves in machine coordinates, arcs,
  cycles, o-words, parameters, Fusion tool comments; rotary axes A/B/C in degrees with
  G93 and LinuxCNC's mixed feed rule, task 0066; Schedule = program time -> video),
- **core/toolmarks.py** (tool marks on cut faces, task 0061: the contract between the milled mesh and
  the cut-face material – four per-face attributes ``fr_mk_o/d/a/p``, six kinds of marks – and
  the formula in plain Python the tests compare a render with; strengths per material),
- **core/heightmap.py** (task 0146: long 3-axis programs as a height map - swept bit shapes, stamping
  with snapshots, a tile's nodes moved onto walls and rims (`_snap`), extra vertices where a node
  cannot stand (task 0167: a wall's foot over a rounded strip, a rib's second rim), the map lifted
  12.5 um over the finished part), heightmesh.py (task 0167: thinning one tile - right triangles,
  or long strips along x/y checked against the grid's own triangles; a node a neighbour keeps on
  the border is fanned in, so tiles meet vertex for vertex),
- **core/cut_normals.py** (the milled mesh's corner normals in NumPy: flat faces flat, round walls smooth,
  needle triangles take their neighbour's, a big flat face keeps its own next to small facets),
- **core/toolpath.py** (the app makes the toolpath, task 0029: drop-cutter for flat/ball/bull in NumPy,
  zigzag roughing by levels + a pass round the walls + ramps, raster finishing by scallop height,
  greedy thinning measured square to the move, the LinuxCNC program text; mm, program coordinates)
- **core/liquid.py** (task 0255: coolant liquid as a shallow-liquid height field (task 0346: ``wave_depth`` caps the
  faces' depth for the waves – fewer sub-steps; outflow over a step up limited by the head over
  the crest) – charts riding on their
  carriers, effective gravity per cell, open edges / walls / drains, drops between charts, pours,
  the spinning tool (thrown drops at ωR, a swirl), a push per cell (air later), velocities out
  (chips later); tiles: dry ones skipped exactly, still ones held; element-wise windows, so the
  result is the same bit for bit with any helper count), liquid_pool.py (its helper processes on
  shared memory, started as the STEP reader's), liquid_cache.py (the bake on disk: 8-bit steps of
  0.05 mm where wet, random access, a fingerprint)
- **blender/machining.py** – milling: set-up, bits' path read per frame, frame handler (workpiece shows its cut)
  Task 0061: every cutter solid has a Manifold id -> ``Timeline.moves`` (one row per straight
  move: start, axis, feed per tooth / per turn, step-down) -> per cut triangle the move that made
  it last -> the attributes of core/toolmarks.py written with the mesh; ``gcode.feeds`` (F and S
  per frame, stored at Build); quick normals while the frame changes, exact ones when it stands
  still and in renders (``refresh(quick=)``, ``make_fine``)
- **blender/toolmarks.py** – the node group "FR tool marks" (shader nodes only: reads the attributes, draws the marks as a
  lean of the normal + the anisotropic tangent; inputs Size, Strength, Pixel angle), wired into a
  material by ``materials.build_nodes`` when its spec has ``toolmarks``
- **blender/chips.py** – chips: inputs from the milling set-up, catch areas (rays down), bake, two point
  clouds + a Geometry Nodes instancer (4 Motion > Milling > Chips)
- **blender/air.py** – air blast (task 0039): the nozzle (through the spindle = the bit's path, or a part read
  per frame by machining.sample), the air frames each G-code step writes at Build
  (cnc["fr_air"]), "Show air" cone; settings in 4 Motion > CNC machine > Air blast
- **blender/ui_machining.py** – 4 Motion > Milling (ops_machining.py)
- **blender/gcode.py** – CNC machine (task 0026): X/Y/Z joints + spindle, tool, work zero (marker), bake of the
  Run G-code program step (keys on move ends + along arcs), tool copies at M6, the
  toolpath (Geometry Nodes tubes); ops_gcode.py; ui_gcode.py (4 Motion > CNC machine,
  the step's settings in 6 Animation)
- **blender/rotary.py** – rotary axes A/B/C (task 0066): which rotate joint is which axis, the turn back to A0 B0 C0
  when the machine is worked out, Plain (angles only) or TCP (X/Y/Z follow the turning part:
  centres K and directions u in machine mm), Check, the toolpath on the part; the two test
  models' programs and set-up (test_4axis.step / test_5axis.step from tools/make_test_4axis.py,
  make_test_5axis.py); panel 4 Motion > CNC machine > Rotary axes in ui_gcode.py
- **blender/toolchange.py** – tool changes (task 0041): manual (change position, pause, the app-made gloved hand) or ATC
  (pockets on parts, carousel joint turned the shortest way, stations worked out from the
  pockets); pocket copies, the hand's keys, captions; core/toolchange.py plans each change
  as timed phases (no Blender); panel 4 Motion > CNC machine > Tool changes
- **blender/doublearm.py** – double-arm tool changer (task 0064): the arm's two joints and the pots' tip joints made by
  the app (tagged ``fr_atc``, never an axis or the spindle), Check, the bake (a tool copy per
  holder: spindle, arm, pot; hand-overs worked out from the joints' frames with
  ``world_at``); random pockets and Tn pre-indexing are planned in core/toolchange.py +
  core/gcode.py Schedule; ops_doublearm.py; the shared set-up of the test model
  (``set_up_test_model``, test_atc.step from tools/make_test_atc.py)
- **blender/liquid.py ops_liquid.py** – coolant liquid on the machine (task 0346, solver core/liquid.py): two charts made by rays –
  "table" riding with the workpiece's mover (riding parts + the cut block, the block's top read
  again from the milling timeline where the tools went, ``_Cut``; changes kept in ``Beds``) and
  "tray" of the still parts (``COOLANT DRAIN``'s hole = orifice cells); pours at the tool while
  flood flows, the spinning tool; ``steps`` = the bake as a generator (modal job with Cancel in
  ops_liquid.py, ``bake_now`` in the background / queue via ``machining.prepare``); cache
  ``<project>_liquid/<scene>.frliquid`` + ``.beds.npz`` keyed by ``fingerprint`` (parts' places on
  their movers, never the frame's); drawing ``show`` (sheets + drops, own frame_change_pre
  handler), material with a Cycles and an EEVEE output (``liquid_eevee``); ``set_up_test_model``
  = tests, PC check, tour set "liquid". Task 0347: the charts come from the chain of movers
  (``machining.sample`` stores ``fr_chain`` / ``fr_chain_m``; ``_levels`` = the workpiece's mover up
  to the first that only slides): a top-down chart per level ("table", "carrier 1" …), and on a
  4th axis (the workpiece turning about a lying line, ``_bar_axis``) four charts round the bar
  ("bar 1" … "bar 4", ``_bar_charts``, rays in each chart's own frame, ``Plan.C``); every chart's
  sheet follows its object (``Beds.place`` / ``follow``); ``set_up_test_rotary`` = the 4th axis /
  trunnion test set-up (tour sets "liquid4", "liquid5", Heavy ``heavy.liquid4``).
  liquid_lab.py + core/liquid_lab.py (task 0347): 0251's six stand-alone checks as rigs with their
  own bakes and frame handler (tour set "liquid_lab"; ``tests/liquid_scenes.py`` uses them)
- **blender/toolpath.py** – the app makes the toolpath (task 0029): inputs from the milling set-up (block, finished part)
  and the CNC machine (work zero), the program next to the project, its "Run G-code program"
  step (tagged ``fr_toolpath``, replaced when made again), the result line, the test model's
  set-up (``set_up_test_model``, test_toolpath.step from tools/make_test_toolpath.py);
  ops_toolpath.py (Make toolpath: progress + Cancel); panel 4 Motion > Milling > Make a toolpath
  in ui_machining.py

## Learned the hard way

- manifold3d only accepts writable NumPy arrays: arrays read back from a Manifold (`to_mesh()`) are
  read-only, so copy them (`np.array(x)`) before building a new `Mesh`.
- Milling keeps everything it needs in the project, but writes the workpiece mesh on every frame
  change (frame handler): never hold a Python reference to that mesh across frames; look it up
  through `scene.fresing.milling` each time (undo replaces the datablocks).
- Geometry Nodes "Collection Info" with Separate Children orders the children by name: chips pick their
  shape by instance index, so the shape objects are named "FR chip 000", "FR chip 001" … in that order.
- G-code keys sit at fractional frames (every move's start and end): a step's last key can land inside the frame
  after its rounded end; `animation.bake` stretches `frame_end` to it.
- Chips are worked out from the bits' paths, never by stepping through frames: the bake must not call
  `frame_set` (it also runs inside the frame handler). The workpiece's place at every frame is read
  along with the paths (`machining.sample` stores it as `fr_wp_m`).
- In a background script nothing reads the milling path after Build (`machining.mark_stale` only schedules a
  re-read in the UI): call `machining.sample(scene)` yourself after building or changing the motion (0037).
- A tool's tip read from its mesh can lie a few hundredths of a mm beside the axis its spindle turns about (fluted
  points are not round; a joint is made on another face). Turning, it went round in a circle and left the program by
  up to twice that (0.065 mm in 0037/0048). `machining.on_turning_axis` puts the tip on the turning joint's axis
  (`gcode._rest_tip`, `detect`, `sample`); test with a spindle joint 0.06 mm off (task 0049).
- An object hidden in the viewport (``hide_viewport``, as tool copies are between their keys) is not evaluated:
  its ``matrix_world`` is stale. A test that compares a hidden copy with a visible one works its world matrix out
  from the parent's: ``parent.matrix_world @ matrix_parent_inverse @ matrix_basis`` (task 0064).
- Geometry Nodes objects that are only drawn (the toolpath tubes, chips, coolant) are worked out again at every
  `frame_set`: reading the milling path of a 7,000-move program took 67 s, 1.2 s with them hidden while it reads
  (`machining.sample` does that).
- Manifold gives a face that lies on two solids to either of them: a deeper pass along the same wall takes over the
  whole wall (no line where the depths meet – the marks draw it from ``Moves.step``), and a move straight back out
  shares its faces with the move before it (``Moves.owner``).
- Booleans leave needle triangles (three points on one line; 239 of 2,220 on the milled test block). Their own
  direction is rounding noise, and Blender's smooth-by-angle mixes it into the flat faces next to them: dark facets in
  reflections. The milled mesh gets its corner normals from ``core/cut_normals.py`` (a corner-domain ``custom_normal``
  attribute, written with ``foreach_set``).
- Two surfaces that lie within micrometres of each other, joined by a boolean, make a mass of slivers: the height map
  over "Finish at the CAD part" gave 34,000 extra triangles on the toolpath test model (task 0167). Keep one of them
  clearly on one side (the map is lifted 12.5 µm over the part where it came down onto it, `HeightMap._lift`); a face
  lying in the block's own top plane likewise got slivers of the top named after a move.
- A mesh can be closer to the exact surface and look worse: vertices put halfway along a rounded strip, at different
  distances from the wall on straight and diagonal edges, drew a saw-tooth in the shading, and a vertex put into a long
  strip triangle made a fan that leaned across it (task 0167). Look at a small render of a changed surface, not only at
  distances.
- A person at a machine (task 0249, `core/tc_person.py`) stands its `WORK_ROOM` (0.25 m) off the frontmost thing in
  front of it – a door handle – and reaches ~0.52 m (1.75 m tall) plus its lean: the spindle can be at most ~0.7 m
  from where it stands. A VMC's doors must clear its table at the front end of Y, so they stand 0.4–0.5 m in front of
  the spindle: the test mill's Y travel reaches 140 mm past the table's front edge, the lean goes to 65°, and the floor
  map keeps a door's closed place only for walking (it is open while the person leans in). A smaller `WORK_ROOM` let
  the belly touch the closed doors. Measure a new machine with the 1.65 m person too (it reaches 4 cm less).
- Chips (task 0249): a cross table's saddle is the chips' *carrier*; a chip off its footprint went over to world space
  only below the carrier's lowest top – a skirt lower than the fixed way covers beside it – so it came in *under* the
  covers and fell for ever. A chip now goes over as soon as the next space's surface is a step below it
  (`_Sim._lands_next`), and a chip under a surface stops on the floor.
- The coolant liquid's height field on a turning bar (task 0347): a flat chart turned on its side has no gravity
  pressing its liquid onto it – the critical-flow cap (by pressing gravity) let nothing run along it and the liquid
  stood in columns of 3–4 cm. The cap now takes the sliding gravity where that is larger, and the bar's charts drip
  off when steeper than 60° (`Chart.drip_below`). Cells whose middle lies on a part's end face read that face seen
  edge on (a 13 mm step): a chart over a part's length keeps only whole cells. Drops are 64 % of a bake on disk.
