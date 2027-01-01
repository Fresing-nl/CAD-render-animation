# POINTS-API – turnouts, crossings and what moves on railway tracks (task 0904d)

For 0904c (drawing tracks in the app), 0905e (the train's animation) and 0904f (masts, signals, level crossings). The net: `RAIL-API.md`; how a
track looks: `LOOK-API.md`; a train's trip: `tasks/0905/DRIVE-API.md`.

## In one minute

Nothing extra to call: `rails.put(scene, net)` draws the turnouts of the net too. `blender/rail_points.py` (`RP`) moves them.

```python
rails.set_points(scene, "w1", drive="hand", lantern=True)      # what stands there; None = the usual again; rails.points(scene, "w1") reads it
RP.set_at(scene, "w1", 0, 1.0)                                 # over to the other side, now (nothing keyed)
RP.key(scene, "w1", 0, [(25, 0.0), (55, 1.0)])                 # on the time line: over between frames 25 and 55
RP.joint(scene, "w1")                                          # one of the app's own joints: 0 – 100 mm = 0 – 100 %
words = RP.ride_keys(scene, [(ride, frame_of), …])             # ALL trains of the film at once: every turnout and turntable of their trips by itself
RP.carry(scene, "d1", [loco])                                  # stands on a turntable or traverser and moves with it
```

## What there is

- `core/rail_kinds.py`: `KINDS` (16) – each with its plain `name`, one sentence `words` = what it is for, the `rows` of `rail_types.POINTS`
  (the first = the usual one) and what `moves`; the picture is `tasks/0904_page/d/img/<id>.jpg`. `THINGS`: the same for what stands there (machine,
  hand lever, lantern, heating, the six buffer stops). `kind_of(row)`. A crossover and a scissors crossover have no row: `rail_make.crossover` / `scissors`.
- `rail_inlay.Chosen`: `drive` "machine" / "hand" / "none", `lantern`, `heater`, `stop` "rails" / "timber" / "frame" / "block" / "sand" / "shoes",
  `side` 1 / -1 / 0 (0 = where there is room). `rail_inlay.usual(worked, id)` = what its kind and use give.
- **New in the net**: `Points(id, "gauntlet", a, m, other=b)` (two tracks drawn less than about 1 m apart; the place is found from where they run),
  `Points(id, "expansion", a, m)`, and moving frogs (rows "NL 1:34.7", "1:26.5": `row.nose`). Left in `rail_types.LATER`: only two gauges that part.

## What moves

- One object per drive in the tracks' collection: `RP.objects(scene)` = `{(turnout, drive): object}`. A three-way turnout has drives 0 and 1, a slip 0 and 1
  (its two ends), a crossover's and a scissors' turnouts are turnouts of their own (their machines go over together only if both are keyed).
- `RP.value` / `RP.stand` = how it stands at this frame: 0 … 1 for blades and derailers (0 = the way straight on; 1 = the branch; a derailer
  0 = on the rail), **radians** for a turntable and **metres** for a traverser, both from the bridge's first track; `RP.places(ob)` = the values at which
  it lies before each of its tracks.
- **No Python while a film plays or renders**: a driver hands the value to a node group (blades, rods, lever, lantern) or to the object's place (bridges).
- With a joint, the joint's value leads and `set_at` / `key` / `value` go to it by themselves. `RP.let_go(scene)` takes the joints away; `rails.take_out`
  calls it. A joint is a user's choice: do not make one for every turnout of a yard.
- **Trains (0905e2, 0905f): hand all trips of the film over in one call** (`ride_keys(scene, [(ride, second -> frame), …])`; the sum is `core/rail_meet.together`).
  Called once per train the second call would take the first one's keys away and move the blades under it (found by the second AI, 29 Dec). It returns words,
  e.g. two trains at the same place at the same time. Turnouts no train meets stay as they are.
- A turntable turns **with** the train: by the angle of `rail_drive.Move` (a train that leaves forwards turns the long way, up to 180°) and with its soft start and
  stop. So it may end with its other end before the track. `RP.stand(scene)` gives a bridge's track number, as `rail_drive` counts it; `RP.value` rad or m.
- `rails.update(new=False)` (a hook, undo, loading) never makes or removes an object.

## Numbers for others

- 0904f: the machine stands 1.8 m or more beside the middle of the track, on the free side; the heating's cabinet behind it; the lantern's post opposite the lever.
  `Inlay(worked, look_of).things` = `[(which, …, place, turn …)]`: keep masts 0.5 m clear of them.
- `rail_bed.tables(worked)`: a turntable's or traverser's outline (`out(x, y)` < 0 inside) with its pit; the ground round it is made level by the bed's stamp.
- Time (4 cores): a turnout 0.2 s, a scissors crossover 1 s, a slip 0.5 s; a net with 68 turnouts and crossings 11 s, once, after a change of the net or of what stands
  at a turnout. A frame with 60 of them going over costs what one moving part costs.

## Other parts of the world (0904h)

- `core/rail_regions.py`: one row per part of the world (`REGIONS`: NL DE FR GB SE US JP XD XH), `of(country)`, `says(country)` (whose turnouts a country takes when it has
  none of its own), `LIKE`. Each field has a mark: read, search or guess. **A new country = a row in `REGIONS` or a line in `LIKE`; a new word = a shape in
  `core/rail_region_shapes.py`** (`_MACHINES`, `_FEET`, `_hand`, `sign_shape`). Nothing about it is saved: it follows `Net.country`.
- 0904e: `Region.surface` says what a level crossing is usually paved with there ("rubber", "concrete", "timber", "asphalt"). Nothing draws it yet.
- A hand lever lies low on both sides and stays out of a train's way; the pin is `rail_points_shapes.LEVER_AT` = 2.20 m from the middle. A switch stand (US, XD, XH) turns
  upright and carries its own sign and lamp: no lantern beside it.

## Not there yet

Two gauges that part in a turnout · street turnouts have no lantern or signal · the cables from a machine to its cabinet · a hand lever for a
double slip's middle.
