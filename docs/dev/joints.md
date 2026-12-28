# Joints and motion

Read this for: joints, stacks, couplings, cylinders and rods, mechanisms, loops, way covers, Find joints…, limits. See also: `vehicles`, `cables`, `clash`; `blender` before writing drivers.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/waycover.py** (way-cover shares: moving sections k/N, or housing counted 0 … 1),
- **core/cylinders.py** (cylinder geometry: stroke <-> arm angle, travel read from the parts),
- **core/ball_ends.py** (task 0857a: ball ends of cylinders and rods – a ball fitted in round faces (``sure``
  from 18 % of its surface), the socket of the same middle and size, the words too long / too short),
- **core/linkages.py** (planar mechanisms: pins, tracks, sliders; exact steps + Newton, the
  assembly mode kept by walking; pins from shared round faces; scissor layout)
- **core/follow_curve.py** (task 0857b: what follows a joint – ``Fn`` = a curve through points without
  overshoot, once or round after round; ``Value`` = numbers x top joints + curves of such sums (two
  leaders, stops), ``channels`` = the one or two drivers it takes, ``TooMuch`` in words; ``shape`` = cam,
  Geneva step, valve, sine; hand-over note tasks/0857/FOLLOW-API.md)
- **core/loops.py** (task 0857d: parts that hold each other in a ring in 3D, any number of inputs – joints
  with given and worked-out values, ties (``Rod``, ``Ball``, ``OnLine``, ``OnPlane``), smallest groups by
  Newton, walked in steps so it never jumps to another assembly; ``Unreachable`` = which rod, how many mm;
  ``film(…).at(k)`` = the same whichever frame came first; hand-over note tasks/0857/LOOPS-API.md),
- **core/free_way.py + joint_ways.py** (task 0852j: how far a slide or a turn goes each way until something touches,
  from the shapes – corners on faces and edges on edges solved for the moment they meet, an end is where
  the clash check would call it a clash; ``joint_ways`` = the words, the limits, the end of the rail,
  a cutter through its workpiece, what gives way), loose_parts.py (task 0852j: the finder's parts that touch
  nothing go with the nearest part up to 5 cm off; a pair of sliding doors as a guess)
- **blender/joints.py states.py** – joints (drivers), stacks, couplings and motors; poses, visibility sets, saved scenes
- **blender/ops_follow.py ui_follow.py follow_example.py** – task 0857b: the rows of 4 Motion > Joints for how a joint follows (ratio or
  curve, Also follows, Stops at its limits) and their buttons; the work is ``joints.set_curve / set_second /
  set_hold``. **A follower may have two tops and a curve:** ask ``joints.tops``, ``value_of``, ``played``
  (its value per frame from the tops' keys), ``reach_of``, ``leader_words`` – never ``chain_affine`` or
  ``j.follows`` alone; follow_example = test_cams.step set up + ``test_errors`` (tour "cams", PC check)
- **blender/cylinders.py** – cylinders: barrel aims at the rod pin, rod eye on its pin (constraints), drive mode,
  telescopic stages; ops_cylinders.py; panel 4 Motion > Cylinders in ui_motion.py
  Task 0857a: ``FRCylinder.ends`` BALLS = two DAMPED_TRACK (the second takes the first one's rounding
  away; the shortest turn from the drawn line, no spin), ``one_part`` = a rod without a stroke;
  ``reach_problem`` / ``after_build`` = too long / short in words; blender/ball_pick.py = what a click
  on an end means (BALL / PIN / UNSURE = it asks), ``rod_ends`` = a rod's two sockets by themselves,
  the test model's set-up (test_ball_ends_a/_b.step from tools/make_test_ball_ends.py)
- **blender/linkages.py** – mechanisms (task 0014): a frame on the base, one empty per link it moves (keys when
  built, a depsgraph handler while posing), the input is a normal joint; ops_linkages.py;
  panel 4 Motion > Mechanisms in ui_motion.py
- **blender/own_chain.py** – task 0488a: `cad_pose(scene, objs)` = 0488's `joints.cad_pose(objs=)` for the callers outside joints.py
  (cylinders, mechanisms, Place, copy, the crane set-up) – `objs` names every object read (parts, not
  only the sub-assembly above them: `parts_below`); hidden parts on the chains are woken; `ensure_bases`
  once per project
- **blender/waycover.py** – way covers (task 0034): sections are slide joints that follow one axis joint with
  k/N of its travel (coupling ratios + limits); several covers per project in
  scene.fresing.waycovers (task 0035; the old single cover was dropped in task 0350a), the last section
  may be the carriage (no joint); ops_waycover.py, ui_waycover.py
  (4 Motion > Way covers); core/waycover.py has the shares
- **blender/auto_joints.py ops_auto_joints.py ui_auto_joints.py** – task 0754: **Find joints…** – ``core/find_joints.py`` = rows, ticks, alternatives, what is there
  already, arrow lines (no Blender); ``blender/auto_joints.py`` = the model read for the finder
  (``core/auto_joints.find``, in a thread with Stop; a built animation is never taken off by looking),
  arrows (draw handlers), ``make`` = joints / cylinders / mechanisms through their own create
  functions in one undo step + a review run "app:find joints"; nothing is saved for the proposals;
  task 0852j: ``way`` = how far each row goes (worked out in the same thread; Make sets it as limits),
  ``loose`` = the parts that touch nothing
- **blender/free_way.py ops_free_way.py** – task 0852j: **Find the limits** of a joint that exists: ``Reading`` (main thread: what rides on
  the joint by its real parents, what gives way left out) → ``work`` (thread, no bpy) → ``apply``

## Learned the hard way

- Joint values: always through `joints.set_value` (drivers need the update tag).
- A joint axis made from a point + direction leaves the arrow's turn about its own axis open
  (and unstable for a vertical axis). Joints riding on it (stacks, task 0011) depend on that
  turn: when rebuilding, pass the whole frame matrix (`joints.create(frame_world=...)`).
- Blender clamps keyed and driven values of a custom property to the property's min/max
  (`id_properties_ui`): a motor needs a wide range, a follower too (its limits only warn).
- Files must work with "Auto Run Python Scripts" off: drivers are AVERAGE or *simple expressions*
  (`driver.is_simple_expression`, e.g. `a * 0.0008 + 0.1`). Blender as a Python module runs every
  Python driver anyway, and real Blender with `-Y` still runs "safe-looking" Python (`len()`,
  `max()`): to prove scripts were off, a control driver needs an attribute lookup
  (`bpy.app.version`) – see `tools/coupling_check_noscripts.py`.
- Blender runs drivers on several threads and does not always finish a *driven* value before
  another driver reads it (a follower one frame behind, 1–3 % of updates on 2 cores). A driver
  reads only plain or keyed values: each follower reads the top joint of its chain directly. The
  copy a driver writes into a custom property can be stale too: compute it (`joints.get_value`).
- Transforms set in a `depsgraph_update_post` handler (mechanisms) are evaluated at the *next* update, and nothing
  asks for one: the view lagged a step behind until the mouse moved (found by `ui_test_linkage.py` on GitHub). The
  handler starts a one-shot timer that updates and redraws the 3D views. A script or test that reads `matrix_world`
  must update twice (`tests/test_linkages.py` `update()`), or call `linkages.refresh_all` first (poses do).
- Two-answer formulas (a circle meets a circle or a line) keep their branch by prediction from the last two
  steps: scale the prediction to the step size (a half step during a bisection otherwise jumped to the folded
  scissor), and with fewer than two steps of history keep the same side – near-flat scissor arms move further per
  step than the two answers lie apart.
- A line left after a `return` inside an `if` is never run: 0.2.25 lost two checks of `joints.check_members` that
  way (no test failed). New checks get their own test.
- Way covers (0034): a section's slide joint is created in a loop that grows `scene.fresing.joints`, which
  invalidates any `JointItem` held across it (`make` kept the axis item and lost its frame): keep the joint's
  name or the objects, look it up again. Ratio and limit comparisons use 1e-6: Blender stores them in float32,
  and a changed value calls `set_follows`, which takes a built animation off.
- Blender 5.2.3 writes 0 instead of a driver's result when that result is a small positive number (below about
  1e-4: a slide joint 0.05 mm from its CAD position sat exactly at it; found by task 0026). Joint motion drivers
  never give a small number: they work out value + `joints.BIAS` and a generator modifier takes it off again
  (`joints._add_driver`, `_write_one`; task 0350a took the load-time fix of older projects out). Any new driver
  whose result can be near 0 needs the same.
- `joints.create` and `joints.set_follows` each updated the whole scene once, even inside `joints._batch`: 0.1 s per
  call on the 1,250-part demo vessel, 67 s for its 415 joints. Since task 0093 a batch updates once on the way in
  and once on the way out (2 s); inside it, read places with `joints.world_of(scene, ob)`, never `matrix_world` of a
  joint empty made in the same batch (still the identity: a stacked joint landed metres off).
- A model's **root** is never a free move (task 0093): `joints.free_moves` / `apply_free_moves` skip it, so a model
  (or a second copy) moved or turned by its root keeps that place through Build, poses, saved scenes and updates.
- A part that rides on something travelling far (the D-quadrant onto its handler) must ride on the thing that will
  carry it later: the travel rides on the handler's tilt, so once on the handler it tilts with it (task 0091).
- A joint that moves nothing (`joints.create(..., allow_empty=True)`: a cable's speed, the demo's "Cable travel") was
  dropped at a model update ("its moving parts are no longer in the model") with every coupling to it:
  `joints.rebuild_from_specs` keeps a joint whose spec has no members and no riders (task 0078).
- Blender merges the keys of a **driver's** F-curve that lie closer than 0.01 too (not only animation keys): a drum's
  climb pieces 7.7 mm of payout apart lost 60 of 250 keys and the drum came out 2° off (task 0080). A table coupling reads
  its leader x 1000 when keys lie closer than 0.02 (``joints.table_keys``).
- Faces on one axis line share ONE axis with the line's largest radius (`fr_axes`, what joints / paths / tracks read);
  a face's OWN radius is `fr_axis_radii` (one per `fr_axis_faces` triple, `core/axis_radii.py`): read that for a size
  shown to the user (a padeye's Ø76 bore on its R120 end's line read "Ø240" before task 0608).
- When a value is set from Python and a follower's motion has two drivers (its value copy `["fr_value"]` and its turn),
  Blender 5.2.3 now and then leaves the driver-written **custom property** one step behind – in the evaluated copy and
  sometimes in the original – while the turn is right (task 0127: 11 of 40 runs of `test_table_moves_the_follower`'s
  loop; a bare case of two objects, the leader with a driver on itself, 17 of 3,000; keyed values played as frames: 0).
  Never test or read a follower's `motion["fr_value"]`: read `joints.get_value` or what moves the part. The panel still
  shows that copy for a follower (Motion lane open point).
- A joint edit needs only the CAD pose of the chains it touches (task 0488): `joints.cad_pose(scene, objs=…)` checks
  their parents and CAD parents (`chain_reason`: a joint not at 0 or following, a free move, a mechanism link, a
  cylinder, a constraint below a model's top, keys or a built animation send it the old whole-model way) and then
  changes and updates nothing – read places with `joints._place` (Blender's own evaluated place, `logic.world`) there,
  never `matrix_world` after a re-parent. Places multiplied up the chain by hand (`chain_world`) differ from Blender's by
  float32 noise (~1 µm at 75 mm: two tool-change tests failed); they only guard that the chain was evaluated
  (`_evaluated`, else the old way). A new empty answers `matrix_world` before any update when you set `ob.matrix_world = W` and then
  `ob.matrix_basis = B` again (`joints._settle`; the setter alone works the numbers out from a parent's stale place).
  The part tree needs nothing from a joint (it follows CAD parents), but `handlers.py` drops it at every transform
  update anyway (0.08 / 0.3 s at 25k / 100k for the next click).
- **A new object handed to `joints.create` inside a joint batch has no place in Blender yet** (task 0622a): the
  prototype's doors were made, parented and placed in Python, their joints made in one batch, and every moving leaf and
  bar landed at the world's origin – `_attach` read the member's `matrix_world` (still the identity) while the joint
  frames were right; the prototype's tests checked only the door empties. Tell the batch with `joints.batch_made(scene,
  objs)` – `create` then works a told member's place out from its parents (`world_of`) – and test the moving parts'
  world places, not only their parents'.
- **Measure where the parts are, not at the world's origin** (task 0835i): the gap between two faces a hair out of
  parallel, taken from their planes' distances to the origin, was wrong by that hair x the model's distance – at 5 m a
  2.0 mm gap read 1.89 and Find joints… gave other rows. A size drawn exactly at a limit is decided by the places' 32-bit
  rounding: give a limit a named slack, and work in the model's own coordinates (`auto_joints.Reading.local`: the file's
  places, 64 bits). A test of "the same everywhere" also turns the model: a turn finds what a move does not.
- **Blender's Cycles modifier with "Repeat with Offset" is now and then a whole round wrong exactly at its seam** (task 0857b,
  found by the independent tester: a Geneva wheel stood 90° off for one frame at 10, 26, 50 turns of a 60 rpm motor): draw a
  repeat that goes on as a curve that comes back ("Repeat") + an even slope somewhere else (a second channel). A generator
  after a Cycles modifier reads the wrapped place, not the real one. And an F-curve takes a place within 1e-4 of a key for the
  key: a driver that reads metres sticks to a key within 0.1 mm – read it x 1000 (``joints._part_driver``).
