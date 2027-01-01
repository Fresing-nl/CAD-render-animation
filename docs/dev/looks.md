# Looks and materials

Read this for: materials, finishes, words to looks, wear, decals, lamps, welds, marine looks. See also: `milling` for tool marks, `outdoors` for grounds.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/decal_geometry.py** (where a decal lies: flat or wrapped round a cylinder),
- **core/decal_art.py** (text, CE mark, warning signs, arrows, type plate drawn as masks),
- **core/weld_pool.py** (task 0368: helper processes for the welds – the finder's contacts / measures
  and the beads + heat zones as jobs, the master works jobs too, a failing or hanging helper
  hands its jobs back; started as liquid_pool's; FRESING_WELD_HELPERS=<n>),
- **core/look_words.py** (task 0785: the words table – RAL codes, colour, material and part words EN / NL /
  DE -> which parts, which look; what is not certain is reported)
- **core/lamps.py** (task 0836a: lamps that work – ``KINDS`` = colour, arc, beam, function and the rule
  each follows (UN R48, R65, COLREG, read at the source), ``STATES`` / ``SEA_STATES`` = a level
  per function, flashing as a formula of the time, ``real_lights`` = which lamps light the
  ground, ``places`` = where R48 does not allow one, ``shape``; note tasks/0836/LAMPS-API.md)
- **core/finishes.py** (task 0274: the 23 finishes of study 0270 – knurls, spun / faced ends, honed
  bores, cross-hatch, fabric, grille, tread / perforated / expanded plate, scraped ways, blasted,
  hammertone, wrinkle, anti-skid, VDI, leather, spangle, as-cast: settings, metal bases, kinds,
  ``key`` = a group's settings as text, ``face_frames`` = the face data, ``shown`` = the far fade,
  ``far`` = the web model's numbers),
- **core/condition.py** (tasks 0848, 0921a: ``READY`` = the ready ones, ``SLIDERS``, ``Choice``; ``tasks/0921/WEAR-API.md`` – ``role_of(name, look)`` → ``ROLES`` = how much of each kind of
  wear a part gets, the names of the numbers a part carries (``PROPS``), an even tone for the 3D page)
- **blender/condition.py ops_condition.py** – task 0848: **Condition** – the numbers of ``core/condition.py`` on each part (``set_machine`` / ``follow``;
  ``fr_condition`` on the machine's top), ONE shared node group "FR condition" behind the look of the
  materials worn parts use (``wire``, from ``materials.build_nodes``; a part without the numbers looks as before),
  places as the machine was drawn (nothing runs per frame), the drawn hoist rope by its metres; raise ``VERSION`` when
  the nodes change; ``web3d.py`` bakes the look under it (``before``) and tones each part (``web_tone``)
- **blender/ops_looks_words.py** – task 0785: "Describe the looks" in 3 Looks and in the import settings window (preview, Apply,
  the last words in <config>/fresing_look_words.json)
- **blender/finishes.py** – task 0274: the finishes' shader nodes (``apply`` from ``materials.build_nodes`` for a library
  material with ``finish``); face data ``fr_fx_o/d/r/k`` (FACE attributes, written by
  ``materials.assign`` when the mesh's ``signature`` changed); the far fade reads the scene's
  ``fr_pixel_angle`` (Attribute node, View Layer) kept up by ``cameras.update_pixel_angle``
  (render_init / depsgraph / load handlers); a group's settings ``fin_size/angle/amount/base/kind``
- **blender/lamps.py lamps_bench.py** – task 0836a: a lamp's state = the object property ``fr_lamp_<function>`` (read by the
  materials, also from an instance), real lights + beams in mist by simple-expression drivers,
  the distance from the empty "FR lamp eye"; ``after_weather`` keeps the beams in front of the
  fog (pass ``fr_lamp_air``); lamps_bench.py = truck, trailer, van, ship of plain boxes
  (``set_up_test`` = tour stop, PC check)
- **blender/decals.py** – logos, text and stickers on parts (task 0024): settings on the part's mesh (every copy)
  or object (one copy), a decal object per copy (child of the part, hidden with it by
  MAX drivers), packed pictures, model update + templates; ops_decals.py, ui_decals.py
- **blender/marine_looks.py** – the marine looks (task 0116): ``paint_marine_growth`` (growth below the waterline, splash zone
  with rust streaks above it) and ``paint_marine_streaks``; the waterline is the scene property
  ``fr_waterline_z`` (world z, m; ``sync`` copies the surroundings' sea into it; none = 0), read
  by an Attribute node: no driver; ``growth``/``splash`` = the band in plain Python for the tests

## Learned the hard way

- Part-library keywords are whole words in English, Dutch and German at once: "LINKS" is "left"
  in German and Dutch ("Abdeckung links"), "PALLET" in an automation line is a workpiece carrier,
  not wood. Check a new keyword against all three languages and the example lists in
  `tests/test_part_types.py`; measure on the EGR model which parts change group.
- The Principled BSDF stretches the highlight **along** its Tangent (measured in 5.2.3: 16 px along, 6 px across at
  Anisotropic 0.8). A milled or brushed face stretches it *across* its grooves: feed the direction across them
  (task 0061; 0046's brushed and ground looks feed the brushing direction – the wrong way round, still open).
- A per-face attribute (FACE domain, FLOAT_VECTOR) is read in a material with an Attribute node of type GEOMETRY, in
  Cycles and EEVEE: no image, no driver. ``Mesh.clear_geometry()`` takes the attributes with it.
