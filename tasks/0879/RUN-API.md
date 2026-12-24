# A cable run along one line – hand-over note (task 0879a → 0879b)

`fresing_render/core/cable_run.py`: one machine, steered by its track speeds, digs a slot and lays cables along one drawn line. Which bends
fit, where the slot and the cables really come to lie, what the machine swings over, and how to mend a line. No Blender; metres,
radians, seconds, NumPy – **only the track speeds come out in m/min**. **It looks at shapes. It is no calculation of forces, grip or strength**
(`NOTE`, also `run.notes[0]`): say so where it is shown.

Pictures of the numbers: `sheet.png` (`make_sheet.py`). Tests: `tests/test_cable_run.py`, `tests/test_cable_run_break.py`.

## In

```python
from fresing_render.core import cable_run as C

tool = C.Tool([C.Blade("chain", outline_xz, thickness=0.7, cuts=1.0),      # cuts = the width of the slot it digs
               C.Blade("cable guide", outline_xz, thickness=0.7)],         # digs nothing: follows in the slot
              mouth=(x, y, z),                                             # where the cables come out
              pin=(x, z))                                                  # it turns about a pin; None = it goes straight down
m = C.Machine(tracked,                                                     # a drive_car.Tracked or its TrackedSpec
              tool, cables=[C.Cable(bend=3.0, name="cable 1", thickness=0.1, side=0.1)],
              outlines=[C.Outline("machine", C.box(front, back, half)), C.Outline("crane", C.reach(x, y, radius, a, b), under=4.0)])
route = C.Route(points, [C.Section(0, "In the water", depth=2.0, speed=0.05), C.Section(140, "Beach", 4.0), …],
                marks=(3,),                                                # point 3: tool up, turn on the spot, tool down
                backwards=False)
things = [C.Thing("fence", points, height=1.2), C.Thing("older cable", points, width=0.1, buried=1.5), C.Thing("dune", points, closed=True)]
run = C.work_out(route, m, things)
```

- **Machine coordinates:** x ahead, y left, z up; 0 = the ground under the tracks; the origin = the point the machine turns about = what the
  Drive leads along the path (the same as `track_ride`'s). That point follows the line.
- **`blade_from(points, name, cuts=…)`** makes a `Blade` from a part's own points (its hull seen from the side). The shapes are given as
  they stand in the model, at any depth; the tool is moved until its deepest point is at the section's depth. A tool whose chain and guide
  move on joints of their own: a class with `at(depth)` → (blades, (x, y) of the mouth).
- The chain must have a blade with `cuts`. `edge="back"` or `"both"` for a tool that digs driving backwards.
- **Sections** start at metres along the line; they lie one after the other. `KINDS` = the four names with their soil. Depth 0 = the tool is up.
  From one depth to another it goes 10 cm per metre (`SLOPE`); in and out of the ground it stands still. `gives` = metres each wall
  lets itself be pushed aside: 0 by itself. **It matters much:** 15 cm of room and 5 cm more turns 150 m into 110 m.
- **Points** are joined by `drive.Curve`, so the line is what a Drive piece with the same points drives. Keep their distances even: beside a
  span much shorter than itself that curve draws a long span straight.

What cannot be raises `RunError`; its text is a sentence for the user.

## Out

| Wanted | Ask |
| --- | --- |
| the smallest bend at a depth | `C.smallest_turn(m, depth, gives)` → `.radius` (`.left`, `.right`), `.part`, `.words`, `.each` part's own; depth 0 = tool up (0 = on the spot) |
| … while the depth changes in the bend | `C.smallest_turn(m, 5.0, to=3.0)`: can be more than at any one depth between them |
| what is wrong with the tool on any line | `C.problems(m, depth, backwards)` → sentences (also: drawn too short for this depth, a cable that does not fit in the slot) |
| the driven line | `run.s`, `run.xy`, `run.heading`, `run.bend`, `run.depth`, `run.section`; `run.place(metres)`; `run.point_s` = metres at every point |
| everything that is wrong or worth knowing | `run.findings` (`run.faults` = only what is wrong): `kind`, `name`, `s0`–`s1`, `s`, `at` (x, y), `radius`, `needs`, `by`, `words` |
| red in the view | `f.tight` → from `f.s0` to `f.s1`; the others at `f.at` |
| where the slot and the cables lie | `run.spans`: per stretch in the ground `s`, `slot` (bottom), `slot_top`, `walls`, `cables` (n, 2), `slot_beside`, `cables_beside` (m to the left of the driven line), `pit` |
| what is missing where the tool was up | `run.gaps`: `slot`, `cable` (m), `turn`, `words` |
| the track speeds | `v = run.speeds()`: `v.t`, `v.s`, `v.left`, `v.right` (m/min), `v.doing`; `v.at(seconds)` for a label |
| the film | `run.drive(kind, preset)` → a `drive.Drive`: a piece per stretch with its speed keys, turns on the spot, waits while the tool moves. Where the tool goes in or out between two points the piece has points of its own, so the film drives the line that was checked (within 1 cm) |

`kind`: **tool** (a part would stand in the slot's wall), **cable** (tighter than it takes: before the machine or in the slot), **machine** (tighter than
the machine turns), **over** (its outline swings over a thing), **digs** (the tool goes through a thing), **crosses** (through its own cables;
`by` = the metre they were laid at), **undug** (a part deeper than the slot was dug).

## Mend

```python
done = C.mend(route, m, things, how="round", keep_points=False, at=None)    # or how="lift"
done.route, done.run, done.done, done.left
```

- **round:** the bend becomes as wide as the tool, the cables and the machine need there. New points are added (`route.own` False = not the
  user's; a point every few metres in the bend). `keep_points=True`: the line still goes through every point of the user, so it swings
  out first. More than `beside` (25 m) away from the old line is refused. The bend comes out 4 – 25 % wider than the least that fits:
  the curve through points bends a little tighter where an arc begins. **It takes time:** about 0.2 – 0.5 s a bend (4-core web machine; 17 bends
  on 1.7 km 4 s) – run it in steps or in a thread, not under the mouse.
- **lift:** a mark at the corner. A bend that was drawn round becomes one corner (with `keep_points` a mark at the user's own points).
- `at` = metres: only the place that was clicked. Sections stay at the same **places**.
- `done.left` = what could not be mended, each a sentence with the way out. The old bend is left there as it was. A place that became too
  tight by the mending is said there too ("… is too tight now, and was not before").
- **lift** draws the legs beside the mark again through their own points: with few points a leg can lie some metres off the old line.
- What it swings over is not mended, and a new line can swing over something else: show `done.run.findings`.

## How it behaves

- **The tightest bend at one depth is a rule that always holds there** (bends in any order, S-bends too). **While the depth changes in a bend it is
  another rule** (`to=`): the tool then stands otherwise than when it dug the slot behind it. `work_out` is the real check: it drives the
  tool along the line and compares it with the walls cut before. A bend tighter than the rule but shorter than the tool can fit, and is
  then no fault. For a red / green hint while a point is dragged the rule is enough; `f.needs` in a finding is already the right one.
- **The tool cuts with its first edge; what comes after it must fit.** So the two that decide are the room beside the guide and how far the
  guide's end lies behind the edge that digs.
- **In a bend the slot lies outside the driven line**, the cables further out: a point b metres behind lies √(R² + b²) − R out.
- **Going down while it drives**, whatever is far behind the digging edge stands deeper than was dug there. That is said, not a fault: a real guide
  gives way upwards. With `pin` a shallow tool swings up and reaches further back, so shallow is not always easier.
- **A mark** takes the metres between the digging edge and the turning point out of the slot; the cable's open length is the shortest way that
  bends no tighter than it may, so "at least". A mark with a small turn puts the tool down on the cables just laid; that is found ("crosses"). Dug above its own cables (their thickness and
  10 cm clear) is said, not a fault.
- **Speeds:** the section's speed, slower in a bend so that the outer track stays under its top speed; it speeds up and brakes with the tracks'
  `acc`. The Drive's planner eases a little at the ends: up to 2 % other times.

- **Close to the limit:** a tool that stands on both sides of the turning point is found up to 7 mm too little in the wall where a bend begins. A
  cable in the slot is judged a little too strictly (up to ~15 %): it could lie straighter than the guide leads it.
- **Time** (4-core web machine): 2 km with 4 cables, nothing on the map 0.3 s; with a fence of 300 points 10 m beside it 1.4 s; every thing by itself
  costs ~7 ms: give a row of posts as one thing where you can. `work_out` after a change, not while the mouse moves.

## Not in it

- Slopes: metres and depth count as on flat ground.
- What the soil does (it falls, it pushes): `core/soil.py`. How the cables bend over the machine: `core/land_lay.py`; its guide is this one's mouth.
- The tracks over its own shut slot; another machine.
