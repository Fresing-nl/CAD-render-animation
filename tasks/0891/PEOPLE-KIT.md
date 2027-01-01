# Telehandlers and platforms that lift people: who draws what, and with what (task 0891d)

Read `MACHINE-WAY.md` (the way of working), `MACHINE-API.md` (the frame) and `docs`-like notes at the top of `_lift.py`, `_people.py`, `_tele.py` first.
**The owner's word on the sister task (27 Dec):** "I want all the different types, not happy with the looks/bodies yet. Look up the machine types from the internet and 2D drawings
and pictures." So every body is drawn from the maker's own side / front / top view **from the start**: measure the drawing (pixels to metres with its own dimension lines), list the numbers in
the REF file, then draw. Never a box with rounded edges where the real one has a hood, a counterweight, a shaped tank.

## Who draws what (one owner per file)

| Part | Kinds (id: sizes → starts) | Files |
| --- | --- | --- |
| **the session** | `telehandler` (site: 12 m, 14 m, 17 m; his approved look), `telehandler_turning` (16, 21, 25, 30 m) | `machine_kinds/telehandlers.py`, `machine_parts/telehandler_17.py`, `tele_turning.py`, `legs.py`; every shared file: `machine_frame.py`, `machine_space.py`, `machine_arm.py`, `machine_kit.py`, `_people.py`, `_tele.py`, `tools/`, `test_machine_frame.py` |
| **A** | `telehandler_compact` (1.8 t 4 m, 2.5 t 6 m, 3 t 7 m narrow) · `telehandler_farm` (3.1 t 7 m, 4.2 t 7 m, 3.8 t 9.5 m) + `telehandler_farm_old` · `telehandler_heavy` (12 t, 18 t, 23 t, 30 t) | `machine_parts/booms.py` (the arm "boom", used by all telehandlers), `tele_small.py`, `tele_farm.py`, `tele_farm_old.py`, `tele_heavy.py`, `machine_kinds/telehandlers_fixed.py`, `tests/test_machine_telehandlers.py`, `tasks/0891/REF-telehandlers.md` |
| **B** | `boom_lift_bent` (11 m electric narrow, 14 m, 18 m) · `boom_lift_straight` (14 m, 20 m, 26 m, 40 m) · `boom_lift_old` (12 m, straight or bent as they were about 1990) | `machine_parts/lift_turntable.py`, `lift_bent.py`, `lift_straight.py`, `lift_old.py`, `machine_kinds/boom_lifts.py`, `tests/test_machine_boom_lifts.py`, `tasks/0891/REF-boom-lifts.md` |
| **C** | `scissor` (electric: 5.6 m narrow, 7.9 m, 9.8 m, 12 m) · `scissor_old` (8 m) · `scissor_rough` (10, 13, 16 m) · `mast_lift` (4.5 m, 6 m) | `machine_parts/scissors.py`, `scissor_electric.py`, `scissor_old.py`, `scissor_rough.py`, `mast_lift.py`, `machine_kinds/scissors.py`, `tests/test_machine_scissors.py`, `tasks/0891/REF-scissors.md` |
| **D** (after one of them) | `spider` (17 m, 23 m, 30 m, on tracks) · `trailer_lift` (12 m, 15 m) | `machine_parts/spider.py`, `trailer_lift.py`, `machine_kinds/spiders.py`, `tests/test_machine_spiders.py`, `tasks/0891/REF-spiders.md` |

The entry `scissor` leaves `machine_kinds/others.py` in C's hands only (one entry and its helper functions: other tasks own the rest of that file). Too rare, left out and named: telehandlers
over 35 t, boom lifts over 45 m, tracked scissor lifts, wall-climbing and glass platforms, truck-mounted booms (they belong to the trucks, 0885).

**Ids.** Shapes, arms, runs carry the family's word in front (`scissor_deck`, `lift_basket`, `tele_…`) – two files never give the same id.
**Starts** (the ready ones, ids unique): `compact_4m`, `compact_6m` (exists: A moves it), `farm_7m`, `farm_9m`, `farm_old_6m`, `heavy_12t`, `heavy_23t`, `bent_11m`, `bent_14m`, `bent_18m`, `straight_20m`, `straight_40m`, `boom_old_12m`,
`scissor_6m` (exists), `scissor_10m`, `scissor_old_8m`, `scissor_rough_13m`, `scissor_rough_16m`, `mast_6m`, `spider_23m`, `spider_17m`, `trailer_15m`; the session: `site_17m` (exists), `site_14m`, `rotating_25m` (exists), `rotating_30m`.
`offered` stays False everywhere: nothing shows in the app before the owner's OK.

## The kit

`_lift.py` (0891c): `@drawn("body", limits=…)` = a module's `make` written as `fn(m, v)`; `m.add`, `m.two`, `m.box`; `shell`, `vents`, `cover`, `signs`, `badge`, `seat`, `wheel_column`, `tail`, `work` …
`truck_big_cab.py` (0891c): `Cab`, `shell(m, o, doors)`, `openings`, `mirrors`, `wiper`, `roof_bars`: a closed cab drawn as one skin. (Its own `seat` / `fit_out` need a file of 0891c that is not here: put seat and wheel in with `_lift.seat`, `_lift.wheel_column`.)
These files are **0891c's, byte for byte**: never change them; what is missing goes into your own files.

| In | |
| --- | --- |
| `_people.py` | `railing(m, pts, z0, posts, closed)`, `rail`, `toe`, `tread` (ribbed sheet), `grating`, `control_box(m, at, turn)`, `lower_controls(m, at, to)`, `eye`, `basket(m, W, D, gate="side"/"rear")` – 1.10 m rail, middle rail, 15 cm toe board |
| `_tele.py` | `shape(h, w, form)`, `section(m, name, mat, x0, x1, h, w, t, form)`, `collar(…, inner=(h, w))` with wear pads, `pipes`, `ears`; form "box", "eight", "u" |
| `machine_arm.py` | `Rig, Node, Put, Ram, Line, Move, hose, linked, over` – cylinders and hoses come from it, always as long as they are; a parallelogram = two `Node`s with opposite angles (the second bar is a shape on a `linked` node or on a node of its own) |

**New in the frame:**
- `Arm.poses(v, pose)` -> [(sentence, (choices, …)), …]: numbers that depend on each other ("The platform goes up only when its legs are down"). As `Legs.poses`.
- `Legs.raises(v)` -> (metres, share(pose) -> 0 … 1): legs that lift the machine off its wheels or tracks; everything but what of the legs stands on the ground rides on the node "raised".
  The legs' own rig is hung on "raised" too, so a leg's angle or slide must bring its foot to z = 0 with the machine raised.
- What an arm may not hit: `Rig.marks` = its lowest / outermost points (in the ground: refused with a sentence), `Rig.feels` = points of what comes near the machine; `Plan.solids` = the machine's
  own blocks. A platform's four lower corners belong into both.

## What each kind must do

- **Everything that really moves, moves**, with hinge, limits and a plain name: boom up, out, jib, basket turned, basket level by itself, upper part turned, wheels steered (all their ways), legs, slide-out
  deck, swing-out engine tray or hoods only where cheap. Cylinders, hoses, cable tracks follow. Both ends of every move are clean.
- **Real size steps**; every size of the class drawn without parts in each other; `width`, `top`, `wheelbase` within ±12 % still whole.
- **Two looks** where one sees both on sites (the table's `_old` kinds): square hoods, plain round or square tube, painted wheels, faded colours of the time, and no screens.
- Names on the machine: own badge and "FR 14" style names only. **No maker's name, badge, colours-with-pattern or picture anywhere** in the repository; links and numbers only.
- Tyres: rough-terrain and foam-filled ones with real lugs, scissor lifts on solid non-marking tyres (light grey) – a `Run(wheel="<your shape>")` with a shape of your own where the frame's plain wheel does not do.

## Triangles and the bar

Whole machine ≤ 200,000 close, 60,000 near, 6,000 light (aim at 60 % of each). A module's limits: `machine_frame.BUDGET`, or its own `budget=(close, near, light)`.

```bash
~/venv/bin/python tools/truck_sheet.py <start> --out <folder> --shots corner,rear,side --samples 10 --width 800          # and --set to_lift=3,size=…; --cam "x y z;dx dy dz;metres"; --grey
~/venv/bin/python tools/truck_check.py <start>[,<start>] --ends            # size, what does not fit, triangles, parts through each other, loose parts, at both ends of every move
~/venv/bin/python tools/smooth_check.py <start> --most 25                  # and --level near
~/venv/bin/python tools/part_sheet.py <package.module:function> <out.jpg> [close|near|light]      # one drawing function on its own
```

The bar: `truck_check --ends` says "good" everywhere; smooth check at Close-up **under 20 places and none over 10° on painted skin**; the picture beside the maker's picture at the same angle: the same
machine at a glance, in outline and in proportions. **One render at a time per person, never more than two processes at once** (4 cores for all).

## Tests of a family

A file of its own with: the sizes against the REF numbers (within 3 %), every start whole (triangles at three levels, nothing through anything, nothing loose, one size at every level), both ends of every
move, what hangs together (basket level at every pose, cylinders within their stroke, feet on the ground), the refusals as sentences, the smooth bar, 4 random poses per kind. Each test under ~20 s, by parameter.
