# Cables, hoses, chains, drums, tracks and belts

Read this for: hoses, drag chains, cables over wheels, winches and drums, cables laid or lifted, tracks and belts, the re-bake. See also: `sea` for what rides on a ship.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/flex.py** (hoses and cables, task 0058: an inextensible elastic rod under its own weight, Newton
  on the segment directions coarse to fine, exact ends / end directions / length; batched over
  hoses and frames; ``solve_motion`` keeps one shape along an animation),
- **core/flex_chain.py** (drag chains: pins exactly one link length apart on fixed run – bend circle – run
  to the moving end, closed forms + a 1-D solve for the bend's place; ``fit_links`` reads pitch,
  radius, plane and each link's place on its pins from the CAD links),
- **core/flex_fit.py** (a tube mesh's centreline, radius, ends and end directions)
- **core/paths.py** (cable paths, task 0078: a cable's middle line is straight runs and round arcs; the
  tight-string solver over wheels – tangent points in closed form, alternated; `held` keeps each
  arc in its wheel's plane; a wheel the cable leaves is `lifted` –, the same over all frames at
  once (`solve_frames`, fixed point counts), reading a CAD cable (`centreline` for long tubes,
  `read_cable`: arcs → WRAP on a round part / BEND, rollers it rests on → TOUCH), the seat of a
  cable in a groove from the mesh, `is_round`, the ratio of a wheel turned by the cable)
- **core/spool.py** (drums and carousels, task 0080: the wound path from the anchor – drum layers as
  helices (spiral groove) or parallel runs with crossovers (Lebus), climbs at the flange;
  carousel layers as Archimedean spirals –, true length per piece, the polyline whose chords
  equal L, the spool's turn and the leave angle as tables of the payout, arm angle, fleet angles,
  the stack of full layers drawn as one solid)
- **core/tracks.py** (tracks and belts, task 0079: a closed chain of rigid links read from the links'
  hinge points – one cycle, one pitch –, the loop round the wheels from the pins (tangents with
  signed radii + arcs), the chain parameter c that counts p per tooth on a wheel, a link's
  second hinge one pitch ahead on the loop (chord), wheels one tooth per link)
- **core/land_lay.py** (task 0870a: cables on land – ``lay(poses, cables, guide, ground, depth)`` → ``Lay`` / ``Laid``: 1–8
  cables from the ground over a driving machine through one guide into its slot, still in the world
  (``at(f)``, ``mark(metres)``, ``turn``, ``drawn``, ``tightest``), ``stiff_line`` = a cable on a bottom with
  corners, ``lanes`` = the places in the guide; looks right, no forces; hand-over note
  tasks/0870/LAY-API.md)
- **core/cable_lift.py** (task 0870c: a thick cable lifted from a rack and laid over a quadrant – ``Film(line, radius,
  supports, lifts, over=path)`` → ``points(k)`` / ``work(k, budget)``: keeps its length, never faster than
  1.4 x the hook, ends exactly on ``paths.py``'s path; ``Support`` (box, ``Drum``, ``groove``, ``Rope`` =
  another cable, ``Ground``, a mesh), ``Lift``, ``way``; ``words()`` = what cannot be; hand-over note
  tasks/0870/LIFT-API.md)
- **blender/rebake.py** – the re-bake after a sea / vessel / water change after Build (task 0160): one long job
  (``fresing.rebake`` in ops_paths.py) for hoses and sea cables – the pass through the frames
  in steps (``flex.read_steps``), then the solves from what was read (``_motion_bake(kept=)``);
  progress + Cancel in 4 Motion > Cables and paths; Cancel takes the Build off. Background: at once
- **blender/flex.py** – hoses, cables and drag chains that follow the motion (task 0058): the hose part itself gets
  a Geometry Nodes modifier "FR flex" that draws a tube in its place, each CAD chain link one
  that moves its own geometry (so looks, visibility and selection stay the part's); all shapes
  live in one hidden mesh "FR flex shapes" (frames x points, world coordinates; the modifiers
  pick the frame's slice with Scene Time -> Sample Index). Live: a depsgraph handler solves when
  an end moved (one frame); Build animation reads the ends at every frame and solves them all at
  once (``bake``; nothing runs in Python while playing or rendering; the pass through the
  frames, ``read_places``, is shared with the cables and works out only what the places read
  depend on, task 0159). Ends sit on the parts
  they touch in the CAD pose; flex parts are left out of the clash check (clash.HOOKS);
  ``set_up_test_hoses`` / ``set_up_test_chains`` (test_flex_*.step from tools/make_test_flex.py);
  ops_flex.py, ui_flex.py (4 Motion > Hoses and drag chains)
- **blender/paths.py** – cables and paths (task 0078): a cable item = its CAD part + a slide joint whose value is the
  metres paid out ("Cable <name>", moves nothing) + the contacts in order (SHEAVE / ROLLER /
  CHUTE / BEND, each with a carrier whose coordinates hold its axis). The cable part gets a
  Geometry Nodes modifier "FR cable" that draws a tube through the points of its own hidden mesh
  "FR cable shapes <name>" (in the cable part's coordinates; a still tree without Scene Time, a
  moving one that picks the frame's slice); rollers and sheaves follow the cable joint (own
  joints kept, app-made ones tagged ``fr_cable``); live handler, ``bake`` at Build after
  ``flex.bake``; the look's group ("Power cables" / "Wire ropes"); ``set_up_test_model``
  (test_paths_a.step from tools/make_test_paths.py); ops_paths.py, ui_paths.py
  (4 Motion > Cables and paths)
- **blender/cable_looks.py** – the two cable looks (materials ``cable_power``, ``wire_rope``; hook in
  ``materials.build_nodes``): shader nodes that read the tube's point attribute ``fr_cable``
  = (cos φ, sin φ, length along the cable) and the object's ``fr_cable_pay`` (metres paid out
  + 2.0, a simple-expression driver on the cable joint) and ``fr_cable_look``; ``pattern`` =
  the same formula in plain Python for the tests
- **blender/winch.py ops_winch.py** – task 0845b: which parts turn with a drum – ``look`` = the round parts on the clicked part's axis
  that touch (sure / unsure with a guess / still, by shape, place and name), ``take`` = they go on ONE
  joint (the drum's own is kept, the cable's gives way), ``Undo``; the window "What turns with the
  drum?" (``fresing.drum_turns``, asked from a timer); ``say_old`` = an older Build's split winch said
  once; ``spool.add`` puts everything back when it fails (``spool._Before``); test_winch.step from
  tools/make_test_winch.py
- **blender/spool.py** – drums and carousels (task 0080): a cable of paths.py starts on a spool (``a_kind`` SPOOL); the
  spool's joint and its layer followers (level wind ACROSS, loading arm ARM, guide swivel ALONG)
  follow the cable joint "by table" (``joints.set_table``); the rope on it is an object of its
  own ("FR spool <name>", child of the clicked part) whose Geometry Nodes trim the wound path by
  driven lengths, the full layers below one solid scaled by a step table; ``starts`` gives
  paths.py the leave point per moment (live slots: the spool's motion empty, the cable joint's
  arrow and motion); the CAD coil hidden by an empty modifier; ``set_up_test_model``
  (test_spool.step from tools/make_test_spool.py); ops_spool.py, ui_spool.py (4 Motion > Drums
  and carousels)
- **blender/flex_avoid.py** – hoses that avoid other parts (task 0298): which parts (shown, near, not its fittings), their
  meshes as bodies for core/flex_avoid.py (BVH + clash.Mesh's inside test); flex_route.py = via
  points (clips with ``via`` on, carried between the two end parts by a share of the screw);
  ops_route.py = Shape the route (modal: drag dots, click the line, X); flex.clash_rows =
  clash.ROW_HOOKS ("Check hoses": every hose since task 0529 – the check's own motion picks
  the parts near it, its end parts left out, `flex.clash_skip`); core/flex_avoid.py = the field
  (boxes, balls, any body), core/flex.py ``avoid=`` = a contact penalty on the fine level
- **blender/tracks.py** – tracks and belts (task 0079): wheels clicked, one link (its copies by name), pads/plates
  riding on the nearest link; per track a hidden table "FR track loop <name>" (the loop every
  2 mm, carrier coordinates = the first wheel's joint arrow) and a run object "FR track run
  <name>" (one point per part: phase ``fr_c0``, local matrix ``fr_local``; its Geometry Nodes
  work out every part's world matrix ``fr_m`` at once from ONE simple-expression driver on the
  speed joint); each part a modifier "FR track" (10 nodes) that moves its own geometry to its
  ``fr_m``; wheels' joints coupled one tooth per link; default speed = the nearest cable;
  ``set_up_test_model`` (test_tracks.step from tools/make_test_tracks.py); ops_tracks.py
  (Add track: wheels, Enter, a link, pads, Enter), ui_tracks.py (4 Motion > Tracks and belts)

## Learned the hard way

- A tube through a hose's solved points needs the end direction built in: a 33-point polyline swept as it is shows
  kinks of ~11° and ends tilted ~1°; `flex.py` adds a point on the first and last piece and sweeps a spline (35 drawn
  points, `flex.DRAWN`).
- A slack hose between fittings that are not in one plane often has two shapes (wound left or right). A solver that
  only sees one frame picks the lower energy and so jumps once along a motion; Build solves the whole animation at
  once and keeps one shape (`core/flex.solve_motion`). Live posing still shows the one-frame answer.
- `flex_fit.tube_centreline` cuts a tube at most 1,024 times: on a 300 m cable its line was 0.46 m off. Long cables
  are read in overlapping pieces (`core/paths.centreline`); where two pieces meet, drop only the overlap – dropping
  every later point "behind" the seam lost the part of a rope that turns back over a sheave (found by the independent
  tester of task 0078, not by the author's tests).
- "Round all the way" judged from a mesh's corners fails on real parts: a plain cylinder has corners only at its ends,
  so a drum with one anchor hole had a slice with only that hole's rim and counted as "not round". Judge by the
  triangles' share of the turn (`core/paths.is_round`).
- A sprocket turns one tooth per link of chain, θt / p radians per metre (θt = 2·asin(p / 2R)), not 1 / R: 2.6 % apart
  on 8 teeth, so the teeth drift through the links (task 0079). With rigid links kept one pitch apart on the loop, the
  next link's pin lies a fraction of a mm off where a link straddles a run and a wheel (polygon effect; 0.4 mm on 10
  teeth of 100 mm). Joint values are 32-bit: ~1 mm at 10 km of cable, 2 mm at 28.8 km.
- A carousel's joint may turn about an axis that points down: "layers grow along +z" then needs the spool's frame turned
  over (``FRSpool.zsign``), else the coil is read upside down (683 m instead of 28.8 km on the demo's carousel).
- A pass through the frames that reads a few objects' places (`flex.read_places`: Build's pass for hoses and cables)
  paid for the whole scene: ~12 ms a frame on the demo, 54 s for its 3,806 frames. Blender works out a hidden object
  only when something shown depends on it, so the pass hides everything the read objects do not depend on
  (`flex.depends_on`: parents, constraint targets, the objects drivers read) – and mutes its visibility keys meanwhile:
  Build keys `hide_viewport` for Show / Hide / Fade, and a key showed a hidden object again at every frame (task 0159:
  31 s, the places bit for bit the same). What is left (~7 ms a frame even with every object hidden) is Blender's own
  update of the scene's ~400 datablocks.
- NumPy costs ~1–2 µs per call however small the array: a bisection of 64–128 rounds on arrays of ONE moment (posing a
  cable into the sea solves one moment, many times per step) took 2.8 ms a catenary, the same on plain floats 0.4 ms
  (`core/catenary.SMALL`, task 0159). Keep the array form for many moments (Build) and give one moment plain numbers.
- A carousel's layers alternate: layer 1 is wound from the core outwards, layer 2 from the rim inwards … The demo's route
  leaves the partly paid-out top layer at its innermost turn, so that layer must be an even one (an odd number of full
  layers): with 24 full layers the top layer ran the other way, paying out moved the cable towards the core and it left
  the arch's guide-cage rollers (found by the demo's joint-sheet check, task 0159).
- Everything a re-bake after Build reads must be read as Build reads it – from the animation's first frame (task 0160):
  the cables were (`flex.at_first_frame`), but the sea itself, made again when its state changed, measured the model at
  the frame shown (0.24 m lower waterline and other wave phases at the demo's last frame). `world.apply` makes a built
  animation's surroundings at its first frame. A solver warm-started from the LAST Build's numbers (`paths_sea._hang_of`
  `prev`) made two Builds differ: along an animation each moment starts from the moment before
  (`core/catenary.hang_off_steady`), never from an earlier Build.
- **A cable drawn in the app stands in the world; the wheels it runs over ride on the ship** (task 0845a). No joint lies
  between them, so `flex._movers` gave both the same empty answer and Build took them as one body: wheels were "touched" in
  60 – 67 % of the frames and turned that much too little. Whoever compares two places while a vessel moves asks
  `vessel_motion.ride(ob)` for both and compares in the ship's own frame. A machine that drives along a path carries its parts the
  same way, with no joint in between: `ride` names it too while an animation is built (task 0846c). A test at sea runs at least 10 s: in the first
  5 s the ship hardly moves and the old code passed. And a cable's reading may start at either end: the payout happens at
  its first point, so a wire drawn from a winch is read from the click (`read_cad(starts=)`).
