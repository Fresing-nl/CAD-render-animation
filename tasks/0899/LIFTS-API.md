# Vehicle lifts and garage things: how to use them (task 0899a)

For 0899b (in the app), 0860 (garages), 0895b (driving onto them). Code: `fresing_render/core/lifts/`, on branch `claude/vibrant-hypatia-fxhkdy` until 0899a is on
`main`: **start from it**. Metres, kilograms, radians; x = the way a vehicle drives in, y left, z up; the lift's middle at 0, the floor at z = 0. No Blender inside
(`core/vehicles/kit.py` needs `mathutils`). The examples here are run by `tests/test_lifts.py`.

## In one minute

```python
from fresing_render.core import lifts as L

sp = L.new("two_post", size="5", link="floor")          # a small text of choices: L.write(sp) / L.read(text)
it = L.lift(sp)                                         # all that is known about it, no shapes yet
h = 1.2                                                 # THE number: the height of what carries the vehicle, it.low … it.high
places = it.nodes(h)                                    # {part that moves: 4x4 place}
hoses = it.lines(h)                                     # ropes, chains, hoses: points; as many at every height, never longer or shorter
b = L.build(sp, "near")                                 # shapes: "close" ≤ 40,000 triangles, "near" ≤ 8,000, "light" ≤ 800
assert {p.node for p in b.parts} <= {"body", *places}   # each part (V, T, N, mat, node) is in the coordinates of its node
assert L.fits(sp, length=5.9, width=2.05, height=2.5, weight=3500) == ""       # "" or the sentence why not
```

| Call | What |
| --- | --- |
| `L.kinds("lift")`, `L.kinds("beside")` | the kinds: `id`, `title`, `sizes` {id: {`label`, `load` …}}, `choices`, `numbers`, `lists`, `colour` |
| `L.new(kind, **choices)` · `L.change(sp, …)` · `L.problems(sp)` · `L.title(sp)` | what does not go together is a `ValueError` with a sentence, also a wrong number of `axles` or `points`: **another size = `L.change(sp, size=…, axles=None)`**, its own places again. Every lift has `size`, `colour` (RAL), `wear` (new / used / worn) |
| `it.low`, `it.high`, `it.load`, `it.clamp(h)` | axle stands `clamp` to the next tooth |
| `it.nodes(h)`, `it.lines(h)` | see above. `Line`: `name`, `look` (hose, rope, chain, spiral), `r`, `P`, `length`; `winds` = it rolls up (only the exhaust hose's balancer rope) |
| `b.posed(h)` | every part where it stands, lines drawn: for a picture. In the app: one mesh per node, moved; the lines rewritten in place (`_kit.draw(line, level)` gives the same triangles at every height) |
| `it.takes()` | where it may take a vehicle, below |
| `it.holes()` | openings it needs in the floor: `(x0, y0, x1, y1, depth)`; its own frames and walls are drawn |
| `L.places(sp)` | the same as places, lanes, decks and blocks **in the words of 0895's planner** (`tasks/0895/SLOTS-API.md`): `P.Slot(**slot)` |
| `L.fits(sp, length, width, height, weight, points, wheels)` · `L.highest(sp, height)` | "" or why not · how far up a tall van may go under the bar |

## Where it takes a vehicle: `it.takes()`

Always `how`, `load`, `low`, `high`, `width` / `length` / `height` (None = no limit from the lift) and `way`: `heading`, `enter`, `width`, `sill` (what must be
driven over), `ramp`, `slope` in degrees.

| `how` | Kinds | Also |
| --- | --- | --- |
| `pads` | two posts | `pads`: per arm `pivot`, `reach` (from, to), `swing` in degrees. **Four lifting points under its arms: `L.change(sp, points=[(x, y) × 4])`** (the vehicle's middle at 0); `it.aim(points)` is None when one cannot be reached |
| `tracks` | four posts, scissor with tracks, rams with tracks, platform, motorcycle | `tracks`: `y`, `width`, `x0`, `x1` |
| `blocks` | scissor, rams for cars | `blocks` (x, y, height of the rubber); `between` = the wheels stand outside this width |
| `axles` | rams for trucks | per ram `x`, `from`, `to` (the lift's middle at 0). `L.change(sp, axles=[…])` moves the rams along their slots: metres **from the first ram, which stands still**, one number for each of the others (`truck2` 1, `truck3` 2) |
| `wheels` | mobile columns | `wheels`: middles on the floor; `L.new("columns", size="6x7.5", axles=[…], outside=2.5)` puts a pair at each axle: as many axles as pairs (4 columns 2, 6 columns 3, 8 columns 4). The tyre rises `h − it.low` |
| `stand` | pit, ramps | `stand` = where the wheels stand; a pit's `jack`: `x`, `from`, `to` |
| `park` | parking lift, car lift between floors | `places`: `on`, `z` when up, `x0`, `x1`, `width`; `under` = room below |
| `point` | trolley jack, bottle jack, stands, gearbox jack, engine hoist and stand | `at` (x, y) of the saddle or hook; `hang` for the hoist |

`{}`: tyre changer, balancer, brake tester, aligner, oil drain, exhaust hose. **The wheels hang down** on `pads`, `blocks`, `axles` and stay loaded on `tracks`,
`wheels`: that is 0899b's (a van's wheel hangs some 0.10 m lower).

## The kinds

| Kind | Sizes | Choices · numbers |
| --- | --- | --- |
| `two_post` | 2.5 · 3.5 · 5 · 6.5 · 8 t | `link` above / floor / none (two motors, screws; up to 5 t) · `pads` · lists `points`, `arms` {"lf": (degrees, 0 – 1)} |
| `four_post` | 3.5 · 5 · 7 · 12 · 17.5 · 25 t | `between` jack / none · `lamps` · `length`, `jack_x`, `jack` (the small lift's own height) |
| `scissor` | `low3` 1.0 m · `mid3` 1.25 m · `full3.5`, `full5` 2.0 m · `track4`, `track5` | `mount` on / in |
| `in_ground` | `car1`, `car2`, `van2`, `truck2` 32 t, `truck3` 45 t | `carrier` blocks / tracks · list `axles` |
| `columns` | `4x5.5` `4x7.5` `6x7.5` `6x8.5` `8x7.5` | `power` cable / battery · `outside` · list `axles` |
| `platform` | `20` `25` `35` `35short` (8 – 14.5 m) | `mount`, `lamps` · `length` |
| `pit` | `car` 6 m · `truck` 12 m · `long` 20 m | `jack`, `cover` roll / plates / none · `length`, `jack_x`, `covered` 0 – 1. Its `h` is the jack's |
| `moto` | `moto` 450 kg · `wide` 600 · `quad` 680 | `drive` foot / motor |
| `parking` | `2x2.0` `2x2.6` `3x2.0` `3x2.6` | the middle platform of three goes half as high |
| `car_elevator` | `3` · `4` t | `rise` 2.4 – 6 m |
| beside | `trolley_jack` `bottle_jack` `jack_stand` `gearbox_jack` `engine_crane` `engine_stand` `tyre_changer` `balancer` `brake_tester` `aligner` `ramps` `oil_drain` `exhaust_rail` | see `L.get(id)`; the engine stand's `engine` none / block, `turned`. The tool trolley and the workbench are 0860d's |

More than four mobile columns are more machines: their set may have the limits × columns / 4 (`it.share`).

## Looks

`looks.py`: `PLAIN` = colour, roughness, metal, coat, how dirt sticks; `LIT` = what shines; `"paint"` = the lift's own colour. `tools/lift_sheet.py` `material()` is the
recipe that made the pictures (dirt in corners and low down, bare edges, by `wear`): 0899b takes it over. Loads are painted on it; no make's name.

## A new kind

A file in `core/lifts/` with `KIND = Kind(id, title, group, sizes, Lift class, …)` – found by itself, no list to edit. The class: `setup`, `shapes(b)`, `nodes(h)`,
`lines(h)`, `takes()`, `holes()`. Draw on the `_kit.Bench` `b`: `b.on("node")`, `b.box / rod / turn / plate / tube / bolts / words / stripes / tread / thread / cylinder /
scissor / castor`; `b.close`, `b.near` = is a small thing worth it. `_kit.between`, `scissor`, `loop`, `sag` are the sums of what moves. `tests/test_lifts.py` tries every
kind, size and choice by itself.
