# The solver for loops – hand-over note (task 0857d)

`fresing_render/core/loops.py`: parts that hold each other in a ring, in 3D, with any number of inputs. Plain Python + NumPy, no
Blender. For **0857f** (loops in the app) and **0857g** (swashplate). Flat mechanisms with one input stay in `core/linkages.py`.
Models and exact formulas to copy from: `tests/loops_models.py` (swashplate, platform on six cylinders both ways, delta robot,
four-bar, slider-crank).

## The idea

The machine stays a tree of the app's **ordinary joints** (all 0 in the CAD pose). What the tree does not know is a **tie**. Joints
are **given** (the user's: sliders, poses, steps, motors) or `free` = **worked out**. Metres, radians, points as drawn (world
coordinates of the CAD pose; far from the origin loses nothing).

| Call | What it says |
| --- | --- |
| `Joint(name, kind, on, o, d, free=False, lo, hi)` | `kind` "turn" / "slide"; `on` = the joint it rides on, "" = the base (any order in the list); `lo` / `hi` only for a worked-out one |
| `Rod(name, a, pa, b, pb, length=None, reach="fixed", lo, hi)` | two points a length apart. `a`, `b` = joint names, "" = the base. `reach="given"`: a cylinder that **drives** (its value = metres longer than `length`); `"free"`: its stroke is **worked out**, `lo` / `hi` = the stroke it has |
| `Ball(name, a, pa, b, pb=None)` | one shared point; holds 3 ways |
| `OnLine(name, a, pa, b, d, pb=None)` | the point stays on a line of `b`; holds 2 ways. **The pin of a flat ring is this**, `d` = along the pin |
| `OnPlane(name, a, pa, b, normal, pb=None)` | the point stays in a plane of `b` (a pin in a slot); holds 1 way |

The count must fit: ways held = values worked out. `Loops(joints, ties)` checks it and raises `SetupError` (`.why`, `.names`, a
sentence for the user): `"loose"` nothing says where X must be · `"too much"` · `"dead"` drawn at a dead point · `"open"` the drawing
does not close · `"names"` a wrong name, a part tied to itself, no direction, a value that is no number · `"far"` (from `solve` and
`film`) more than 5000 steps in one go: 139 turns.

`pb` given apart from `pa`, or a `length` other than drawn: the drawing is **closed at the start** (values a little off 0);
`open_as_drawn` = {tie: metres} says by how much. Leave them out and the CAD pose is exactly 0. For ball centres read from two
parts' faces (hundredths of a mm apart) leave `pb` out: nothing then moves at rest.

## Moving it

| Call | What it does |
| --- | --- |
| `lp.given`, `lp.free` | the names, a cylinder's stroke under the rod's name |
| `lp.solve({name: value})` → all values | from where it stands **straight** to the values asked for; names left out stay. `Unreachable`: it stands at the last good place on the way (`.values`), as a slider should |
| `lp.values()`, `lp.places()` | the values; `{joint: (R, t)}`, a point drawn at x is now at `R x + t` |
| `lp.errors()`, `lp.margin()` | metres each tie is open; 1 = holds square on … 0.02–0.05 = stops here (an amber "nearly at a dead point" could start at 0.1) |
| `lp.reset()`, `lp.put(values)` | the CAD pose; a saved set of values (project opened, undo). `put` raises `Unreachable` when the machine changed and names the tie that is off; values rounded to 32 bits (as Blender stores them) are fine |
| `lp.film({name: values per frame, or one number})` | an animation, frames from 0. Apart from the sliders: it starts from the drawing |
| `film.at(k)` | frame k, **the same bit for bit whichever frame was asked first**; walks what is missing (~0.3 ms a frame, so it can be done in portions with a Cancel) |
| `film.jump(k)` | without the frames between, when only one line is moved along (one motor; several in step); else `MustWalk` (`.frames` = how many) |
| `film.stops` | `[Stop(frame, error)]`: frames out of reach; they have the last good place and the film goes on from there |

`Unreachable`: `.why`, `.name`, `.missing` (metres; radians for a turn's limit), `.share`, `.values` and the sentence:

- `short` / `long` – "'Pitch link 1' is 50.0 mm too long to get there: it stops at 76 % of the way"
- `open` – "'Scissor ball' stays 3.2 mm open: …" (a ball, a pin, a slot)
- `limit` – "'Cylinder 4' would have to be 157.7 mm longer than it can: …", "'Rocker' would have to turn 12.0° past its limit: …"
- `dead` – "'Pin' comes to a dead point, where 'Rocker' could go either way: …" (it may close beyond, but not for certain)

- `dead` with `missing` 0 – "'Cylinder 1' would have no length left: …" (a cylinder pulled to nothing)

It speaks of the way the machine is assembled now: put together the other way it might get there.

In a group of several rods (a platform driven by its cylinders) `missing` is the rod most off when all are as close as they come.

## What to know when using it

- **It stops 1.1° before a dead point** (`DEAD`). A crank driven by its piston does not go round. Drive it from the crank.
- **A platform's place is three slides + three turns.** With the middle turn at 90° the other two turn about one line: the solver
  calls that a dead point though the machine has none. Put the turn that goes far first (`tests/loops_models.SIX`).
- **Build:** values per frame from the given joints' curves → `film.at` → keys. Between two frames the keys are straight lines (the
  study measured 0.16 mm at 7.7° a frame).
- **A joint that spins with a worked-out one** keeps counting past a full turn (Ring turn follows Rotor to 67 rad): keys go on evenly.
- **A joint that carries the whole loop** (the ship under a crane) changes no tie: it costs nothing, however far it goes.
- Two loops that share nothing can be one `Loops` or two; one refusal stops the whole `Loops`, so make two.
- Not here: which parts are tied (balls from round faces: 0857a), what a project stores, two leaders and curves (0857b).
