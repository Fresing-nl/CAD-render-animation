# Sea, ships and water

Read this for: the sea and its types, shore waves, wake, vessel motion, vessels that sail, floating things, moving water. See also: `outdoors` for the ground beside it.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/ship_hull.py** (task 0638: ONE invented work vessel – ``Hull(length, beam, depth, freeboard, stern_x,
  y, z, bow)``: skin, decks, house, foredeck gear, ``outline`` = the waterline, ``half_beam``; the
  vessel deck, the vessel at the quay, later the drydock),
- **core/sea.py** (the sea, task 0109: waves, white caps, colours, under the water; task 0401: ``Spec``
  = the sea's one description – ``sines`` gives 64 rows that carry their own omega (depth,
  current, swells), the crest push (``chop_limit``), ``Drawn`` = height / slope / water speed
  at a world point as drawn, Beaufort ↔ WMO sea state ↔ Hs + Tp, ``measure``; Calm / Rough /
  From the wind stay the 28 rows of ``components``; the drawn sea: ``surroundings.spec_sea``),
- **core/sea_types.py** (task 0402: the 11 ocean types – North Sea … Severe North Sea storm – as
  values of the sea's controls, Simple 7 / More 18 (``CONTROLS``), ``spec_of`` = the Spec drawn,
  "(changed)", white caps calibrated on the Spec's own foam field, Sea presets ``.frsea``),
- **core/floaters.py** (task 0840a: things that float – ``Bodies(specs)`` boxes cut into cells, ``Sea`` =
  ``sea.Drawn`` + wind + floor, ``Sim`` → places per frame, all bodies at once; exact cut at the
  waterline, ``lying`` = how deep it lies, lines, hits; hand-over note tasks/0840/FLOAT-API.md),
- **core/vessel_motion.py** (task 0085: heave / pitch / roll from the sea's own waves + a long swell;
  hull averaging, a damped roll at its natural period, scaled so each sea state has its table),
- **core/drive_curve.py** (task 0839a: the C2 curve through a path's points by metres – place, direction, bend,
  ``locate``, ``too_tight``; for everything that drives, nothing about ships), vessel_track.py (task
  0839a: ``sail(points, ship, current)`` → ``Trip`` → ``track(times)``: her pivot on the line, never
  tighter than she can, stops, astern, steered into a current; ``notes`` in words),
- **core/wake.py** (task 0838a: the water behind a vessel – track, passage map, fields; hand-over note
  tasks/0838/WAKE-API.md),
- **core/vessel_motion.py ``ride`` / ``ride_trip``** (task 0839a: the same hull met by the waves along a track –
  still = today's sums, straight = the encounter frequency –, her way before the film worked out,
  far away only the waves drawn there; hand-over note tasks/0839/TRACK-API.md),
- **core/shore.py** (task 0842a: the sea's waves on the terrain's own coast, no Blender – ``make(t, level, spec)`` /
  ``steps`` (in pieces) → ``Maps``: per group of the sea's rows the phase and height (rays over the
  depth, round islands and breakwaters by Fresnel's knife edge), breaking, white water, run-up, the
  fade into the open sea; ``Maps.height`` = what the scene must draw, ``save`` / ``load`` = the cache
  file, ``key`` = its name; hand-over note tasks/0842/SHORE-API.md)
- **core/moving_water.py + moving_water_things.py** (task 0862a: water that moves round things in the app's rivers and
  ponds – ``lay`` = a ``Patch`` of shallow water whose border lies on the river's own mesh, asleep = the
  river; ``Thing`` = a mesh, how much of every cell it takes up; ``picture`` = height, foam, cloud, spray;
  ``Film`` = the same film from the same input, jumps, a memory limit; its twin on the graphics card
  blender/moving_water_gpu.py – change both; hand-over note tasks/0862/WATER-API.md)
- **core/float_body.py** (task 0840b: a part, sub-assembly or prop as a body for ``floaters`` – weight, buoyant
  volume, centre of gravity from its shapes and materials or the ``PROPS`` table; ``thin`` = the
  film's keys to 1 mm / 0.1°; how deep it lies, in words),
- **core/hull_read.py + vessel_kinds.py** (task 0839c: ``Hull(points, triangles)`` = a hull read by signed rays –
  solids that touch or overlap count once, a hollow hull is filled – → ``Water``: waterline, weight,
  the body's draught and what hangs ``below``, KB, BM, two hulls; ``KINDS`` = nine typical vessels
  whose weight is the water they push away, ``gm`` stored and the roll period worked out, ``ship`` →
  ``vessel_track.Ship``, ``from_model`` = the nearest kinds, own kinds ``.frvessel`` in Locations >
  Vessels; sources and hand-over note tasks/0839/KINDS-API.md),
- **blender/sea_settings.py ui_sea.py ops_sea.py** – task 0402: ``scene.fresing.sea`` (``props.FRSea``: ocean type + controls;
  Custom = the older ``sea_state``, drawn as before), a type switch rebuilds only the sea's own
  objects (``surroundings._sea_only`` / ``_rebuild_sea``); the rows in Background & surroundings,
  the fold More, Sea presets (Locations kind ``sea_presets``)
- **blender/wake.py** – task 0838b: ``core/wake.py`` in the water's material – ONE group node (``fr_wake_node``) that shows one of
  three small trees: none (still) / straight (one speed: live from the speed channel) / map (a film in
  which her speed changes: pictures in ``<cache_root>/wake`` + keys ``fr_wk_…`` made at Build, derived,
  made again at load when missing); Trail = ``fr_wk_less``, no Build; ``TRACKS`` = where a vessel that
  sails (0839) puts her track in; the nodes = the core's numbers (``tests/num_nodes.py``: change both)
- **blender/moving_water_gpu.py** – task 0862a: the graphics card's twin of core/moving_water.py – ``CardPatch`` (Blender's own compute
  shaders, no CUDA), ``patch_class()`` = the card's or the processor's; any fault on the card goes
  on with the processor from where the water stood (``trouble`` says why); not tried on a real card
- **blender/vessel_sail.py** – several vessels, each on its line (task 0839b; tasks/0839/SCENE-API.md): the list ``scene.fresing.vessel.ships``
  (empty = vessel_motion's one vessel, untouched), who goes along (``assign``: given, else what she
  carries), a rig per vessel – sines before Build, thinned keys after (``bake``, ``refine`` = far from the
  camera only the waves drawn there) –, ``problems`` = what cannot follow, said before Build; ask
  ``vessel_motion.rig_of(ob)`` which rig moves an object, never ``rig("pivot")`` alone
- **blender/vessel_motion.py** – vessel motion at sea (task 0085): a rig of empties ("FR Vessel", "FR Vessel pivot") whose
  channels are a driver giving the time in seconds + built-in sine modifiers (no Python, any
  fps); model roots, deck objects and props get a Child Of "FR vessel motion" (set_inverse_pending
  off!); "Still"/"Level" parts a Child Of on the inverse rig; ``at_rest`` mutes it all while the
  surroundings or a model update measure world places; ops_vessel_motion.py, ui_vessel_motion.py
  (5 Scene & Render > Vessel motion); the swell goes into the sea only while it is on
- **blender/floaters.py float_wet.py float_example.py** – things that float (task 0840b): ``scene.fresing.floating`` (``FRFloater``); per thing a rig – an empty at
  its centre of gravity (live: lying on the water; Build: ``core.floaters.Sim``, keyed thinned) and a
  constraint "FR float" on the thing, so its own place, joints and steps stay; let go = the constraint
  comes on; a live update writes places only (``sync`` makes and clears up, from a button or
  Build); float_wet.py = foam ring + wet band (looked through by hover / pattern rays, none above 20
  things); float_example.py = the set-up tour, PC check and tests share (test_float.step)

## Learned the hard way

- A Child Of constraint made with `constraints.new("CHILD_OF")` sets its inverse to the target's place at its first
  evaluation (`set_inverse_pending` is on): the model stayed where it was at that frame and moved only by the
  difference (task 0085). Switch `set_inverse_pending` off and keep `inverse_matrix` the identity.
- A ruled loft between hull stations meshes light (0.3 M triangles at Normal); a smooth loft of the same stations gave
  1.4 M, because Normal caps the facet gap at 0.5 mm on big parts (task 0074).
- A sum of sines is a spectrum of lines (task 0401): its Tp read from a periodogram's highest peak wanders ±10 % round
  a broad peak (gamma ~1), and a current's Doppler shifts each row by its own random direction (±8 % at 0.6 m/s). Read Tp
  from the periodogram smoothed over 6 % of the frequency, by buoys drifting with the current, against the typed
  spectrum read the same way (`core/sea.measure`, `expected_tp`); give each row its band's whole energy and put it in
  the band's middle – then 64 rows measure back within 3 %. Swells need their own narrow bands (0.7–2.5 x their peak).
- A crest push limit from samples is not a bound: 300,000 other points went 33 % past the largest of 20,000 (Lake),
  and the surface came within 0.04 of folding. `core/sea.chop_limit` takes the larger of the sample's largest and its
  mean + 6.5 standard deviations.
