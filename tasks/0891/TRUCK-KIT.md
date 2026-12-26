# How a forklift or warehouse truck is drawn as modules (task 0891c)

For whoever draws the next one. Read `MACHINE-WAY.md` (the way of working) and `MACHINE-API.md` (the frame) first; this note only says what 0891c added.
The pattern to copy: **`machine_parts/reach.py`** (body, driver's place, wheels, mast) and **`machine_kinds/reach_truck.py`** (sizes and places).

## The three files

| File | What is in it |
| --- | --- |
| `machine_parts/_lift.py` | `@drawn("body")` = a module's `make` written as `fn(m, v)`: `m.add(pieces …)`, `m.two(pieces …)` = left and right, `m.box(…)` = the far shape, `m.close / m.near / m.light`; inside it all of `machine_kit` works at the right level. Then: `shell(…)` a painted cover out of its views, `vents`, `seam`, `cover`, `signs`, `badge`, `seat`, `wheel_column`, `armrest`, `pedals`, `screen`, `stick`, `mat_of`, `tiller_head`, `tail` (a tail lamp), `work`, `guard` (the roof on its posts), `grab`, `plate_`, `UP` |
| `machine_parts/lift_mast.py` | `stand(v, base, Way(…))` = a whole mast as a `Rig`: 1 – 3 sections, tilting or not, sliding out, one cylinder in the middle or two behind the rails, side shift, forks tilting on the carriage. Take its rig, add your own nodes, puts, rams, set `rig.moves` |
| `machine_parts/roll_wheels.py` | shape `poly_wheel` (hard wheels); a `Run` names it with `wheel="poly_wheel"`, `second=` for the one beside it, `beam=False` = no axle drawn (the wheels sit in legs or under a cover); a row with half track 0 = one wheel in the middle |

- `shell(name, mat, cut, r, holes=[…])`: `cut` = [(outline, frame, from, to), …] – the body is what lies in ALL its views (plan `TOP`, side `SIDE`, front `FRONT`), its edges round with `r`. Outlines with `soft(points, radii)`.
  A hole = the same four, then the fillet's radius (≥ .012 where one looks). `both_=True` = holes on the right too. Traffic gets a plain solid by itself.
- **Flat plates are `slab`, never `shell`**: exact, sharp, few triangles, no faults in the smooth check. `shell` is for what one sees as a skin.
- Things that turn, turned: `turned(name, mat, [(radius, y), …])` about y; `.moved(UP, at)` stands it upright.
- Mind the triangles: body 60,000 / 16,000 / 850 (Close-up / Normal / Traffic), cab 40,000 / 14,000 / 900, each arm shape 10,000 / 1,500 / 280; a whole machine 200,000 / 60,000 / 6,000.

## Look at it, check it

```bash
~/venv/bin/python tools/truck_sheet.py reach_1_6t --out <folder> --shots low:corner,low:rear --samples 12           # ~20 s a picture; views: corner corner_r rear rear_r side side_r front back top low high
~/venv/bin/python tools/truck_sheet.py reach_1_6t --out <folder> --cam "-1.4 0 1;-1 .8 .5;1.6" --set to_lift=3,to_reach=.5      # place; way; metres across · any choice or pose
~/venv/bin/python tools/smooth_check.py reach_1_6t --most 25            (and --level near)
~/venv/bin/python tools/truck_check.py reach_1_6t                       # size, what does not fit, triangles per level, parts through each other, loose parts
```

`reach_1_6t` = the id in the kind's `starts`. The bar: smooth check at Close-up **under 20 places and none over 10° on a painted skin** (the forklift the owner liked has 44), no hits, nothing loose, at both ends of
every move too.

## What makes it look real (what 0891c learned)

- Two tones: the frame and what is low in dark grey (`greypaint`), covers in the machine's colour, tops and what hands touch in `plastic`, bars and masts in `blackpaint`, seat in `vinyl`, what runs in `greased`.
- One big skin with a clear line, then few, true things on it: a vent, a handle's pocket, a seam, two signs, the name, the Fr badge.
- Names (`FR R16`) sit on a flat part of the side, never over a round corner.
- The mast's place and the wheels tell the kinds apart; spend the time there.
