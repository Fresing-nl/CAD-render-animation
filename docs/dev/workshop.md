# Workshops and halls

Read this for: the Workshop tab: walls, rooms, roofs, doors, steel, sets of looks, the hall as a background. See also: `outdoors` for buildings on the terrain.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/workshop.py** (task 0618: the workshop maker's geometry – a workshop is ONE settings dict
  (corners, walls, rooms' settings, openings, columns; ``to_data`` / ``from_data``, ``FORMAT``);
  rooms = the closed faces of the wall graph (``sync_rooms``), mitred corners, walls cut round
  openings, a shared wall as high as the higher room, gables, flat / pitched / mono roofs with
  roof lights, floors, columns, lamps, still door leaves; ``parts(ws, detail="simple" | "full",
  only=)`` → ``Part`` (per face: points, UVs in metres, a surface kind ``KINDS``, a material
  choice; ``arrays()`` for foreach_set), ``changes`` = the parts a change touches, ``check`` =
  problems in plain words; hand-over note tasks/0618/WORKSHOP-API.md)
- **core/workshop_trace.py** (task 0618: plan lines ``(layer, x0, y0, x1, y1)`` → walls: pairs of parallel
  lines 0.08–0.6 m apart, gaps = openings, T-joints no opening, ends into corners;
  ``Snapper`` = where a click lands (corner, end, crossing, middle, right angle, on a wall /
  line); ``centre_points`` = the clicked line is the wall's inside / centre / outside)
- **core/workshop_draw.py** (task 0620a: the Workshop tab's rules without Blender – ``Chain`` = Draw
  walls' clicks → walls (snaps, close, T-joints, side), ``pick`` = what a click picks,
  ``doors_from_layer`` = door lines along / across a wall on a door layer → openings)
- **core/bg_workshop.py** (task 0639a: the background "Workshop with overhead crane" worked out round a
  machine – ``plan(lo, hi, choices)`` → an ordinary workshop dict with a runway crane, ``RULES`` =
  one rule set per ``size``; ``contents`` / ``yard`` = what only the background adds, for any room;
  the record ``ws.more["background"]`` holds the settings as made: ``touched`` = the user changed it)
- **core/workshop_gen.py + workshop_kinds.py** (task 0860a: a kind, a size and a number → an ordinary workshop –
  ``make``, ``again`` (everything / looks / things), ``changed`` = what was changed by hand, ``WISHES`` = what the
  user can fix; **the rules of a version are frozen once on ``main``**: a better rule is a new version
  beside the old one; the record in ``ws.more["generated"]``, loose things in ``ws.more["things"]``;
  hand-over note tasks/0860/GEN-API.md)
- **core/workshop_doors.py** (task 0622a: doors that open without Blender – ``door_of`` = an opening's
  choices in its ``more`` (hand, style, swing, hood), ``frame`` = the door's frame in its wall,
  ``model`` → empties, pieces (``workshop.Part``s), ONE user joint each (a pair's leaf 2 follows);
  the roller's roll (``coil``, ``curtain_point``: the curtain winds onto it), the sectional's track
  (``track``, ``panel_place``) – the same curves 0618's still frame draws; ``problems``)
- **core/workshop_steel.py / workshop_mezz.py / workshop_marks.py** (task 0624a: ``workshop.ADDONS`` –
  each gives ``plan`` / ``changes`` / ``check`` for parts of its own: a room's roof steel
  (rafters, trusses, purlins; ``ceiling`` / ``lowest`` = the lowest thing over a place or band –
  0623's runway and the lamps read it; ``default_steel`` for a new room), mezzanines with straight
  stairs (EN ISO 14122-2/-3 numbers, the source in the docstring; ``along_wall`` = one put down;
  ids "m1" …), floor markings (line / walkway / zone / hatch, ids "mk1" …; a walkway is a people
  lane in ``floor_wear``); the saw-tooth roof itself is ``workshop.py``'s ``ROOFS`` "sawtooth")
- **core/workshop_sets.py / workshop_fittings.py** (task 0820b: seven sets of looks that belong together –
  ``apply(ws, set, number, rooms)`` writes the ordinary choices; what has no choice of its own (steel,
  frame, lamp colour, ceiling, one building's age) goes into ``Room.more["looks"]``; ``number`` =
  Shuffle, pinned: never change a table or ``_step`` without a new way to read old numbers; fittings =
  the parts "rails <wall>" and "solar <room>" two looks bring; in Blender ``maker_looks.put_set`` /
  ``shuffle_set``, the recipes in ``maker_looks_more_walls / _roofs / _floors``)
- **blender/maker_workshop.py** – task 0620a: the workshop in the scene – its settings ONE JSON text (`maker.workshop`, 0618's
  dict) + `maker.detail`; one object per part in the collection "FR workshop" (tag `fr_ws_part`),
  rebuilt in place (`changes`), slots for every surface kind from the start (a slot rewrite costs
  ~1.5 s at 25k objects), the lamps one point cloud instancing a light; the change calls
  (`move_corner`, `set_room` …, `apply_chain`, `from_layer`, `doors_from_layer`, `place_machine`),
  `problems` in words; hooks `LOOKS` / `LOOK_CHOICES` (0621), `LEAF_HOOKS` (0622), `AFTER` (0623),
  `PROBLEMS` (0622a); the picked item's page fields are get / set on `FRMaker` (never `update=`); task 0624a: `add_/set_/remove_mezzanine`, `_stair`, `_marking` (no button
  yet; a walkway change remakes the floor's wear map, `maker_looks_floors.walkways`)
- **blender/bg_workshop.py** – task 0639a: that background in the scene – ONE hall, the maker's own; the background's root
  carries the hall's id (``fr_bg_hall``): ``leave`` takes an unchanged hall away with its crane, doors
  and Lift and move, a changed or used one stays; ``after`` (the maker changed something: contents
  follow in place), ``dressed`` = the camera's side cut away: the group "FR hall cut-away" at the
  end of each look, on only for objects with ``fr_hall_c`` / ``fr_hall_r``
- **blender/maker_doors.py** – task 0622a: the doors that open – the leaf hook: one model root "Workshop doors" (tag
  `fr_ws_doors`, out of the clash check, Place the machine and the sorting), a sub-assembly per
  door, its joint(s) made for every door of one change in ONE batch (`finish`, first in `AFTER`;
  `joints.batch_made`); a change of the workshop moves / resizes a door in place (joints, names,
  values kept, limits follow), a new shape (kind, gate style, hand) makes it again; roller curtain
  and sectional panels move by Geometry Nodes ("FR door roll" / "FR door panels") from ONE
  simple-expression driver on the joint; `set_choices` = the page's hand / style / swing / hood
