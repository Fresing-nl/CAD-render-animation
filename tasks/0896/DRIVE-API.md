# Engines, gearboxes, electric drives (task 0896a) – for 0847, 0884j, 0886, 0896b – d

On branch `claude/clever-cerf-oazsuk` until 0896a is on `main`. Metres, tonnes; x forward, y left, z up. How a module is written: `tasks/0883/TRUCK-API.md`; this note says what is different here.

## Which one, and what it says

`V.design_of(sp).frame.layout(sp).drive` is a `truck_drive.Drive`: `.engine`, `.gearbox` (modules with `id`, `label`, `mass`), `.pump`, `.transfer` (True / False), `.pieces()`, `.flange()` = (x, z) where the shafts begin.

| Choice | Options |
| --- | --- |
| `engine` | `auto` · `four_5` `six_9` `six_11` `six_13` `six_16` `v8_16` `gas_13` `old_12` · `electric` `electric_axle` `fuel_cell` |
| `gearbox` | `auto` · `auto_12` `auto_12_retarder` `automatic` `manual` (electric: always its own) |
| `take_off` | `auto` (when a body `tips`, has the tag `pump`, or there is a crane) · `none` · `pump` |
| `engine_colour`, `engine_state` | grey, blue, green, bare · clean, used, oily |
| `engine_seen` | `outside` (only what shows from below, from the front and through the wheel arch) · `whole` |

**The usual one:** batteries → electric; hydrogen → fuel cell; gas bottles → gas; the cab's `usual={"motor": …}`; small tyres 5 l; two axles 9 l, three 11 l; tractor or four axles and more 13 l; wide loads the V8 where the cab has room.
28 t and more: gearbox with retarder. A chosen one that does not fit is refused in a sentence, never swapped in silence.

**A cab says how much room it has:** `Cab.engine_room` = metres above the frame's upper edge that are free under its floor (.61 when not said; town .46, bonnet .95). The engines need .37 (electric), .41 (5 l), .46 – .52, .49 (V8, stands higher). New cabs (0883c, d): measure it.

## Tilted cab (0886), workshop pictures

Under a closed cab an engine is a lean shape without its upper half: **set `engine_seen="whole"` before the cab tilts**, else one looks into an empty hole. It costs about 3,500 triangles more at Normal.

## What turns (0847's rig, 0884j)

A part that turns has a node and `kit.Door(pivot, "spin", (turns, ax, ay, az))` in its model's `doors`: it turns `turns` times for each turn of what drives it, about the axis through `pivot`; negative = the other way. `parts.opened(parts, doors, {node: turns})`
turns it; for a door the number is 0 … 1, for a spin the turns of the shaft that drives it, as many as you like. In Blender (`vehicles.add(…, parts=True)`) each is an object of its own, "… fan", with its origin on the axis. Nothing turns by itself.

| Node | Driven by | Where |
| --- | --- | --- |
| `crank` | engine | the damper with its belt pulley |
| `fan` | engine × 1.28; the electric cooler's fan has a motor of its own: × 1 | engine |
| `pulley_1` … `pulley_5` | engine; turns = the sizes of the pulleys, one or two the other way round (the belt's back runs on them) | alternator, compressor, water pump, tensioners |
| `flange` | gearbox' output = propeller shaft | gearbox, motor; `flange_front` on a transfer box |
| `shaft_1`, `shaft_2` … | propeller shaft | one node for each piece between two joints, from the gearbox to the last axle |
| `shaft_front`, `shaft_front_2` | transfer box | to the driven front axle nearest the box, then through to the other driven front |

**Belts are drawn still**: ribs too fine to see run. Under a closed cab at Normal a combustion engine has none of its nodes (they are not drawn): ask `doors`, do not assume one.
Engine turns from the wheels: wheel turns × axle ratio (about 2.6; site trucks 3.6 or more) × gear (12th = 1.0). Standing: 550 – 600 a minute.

## Shafts and axles (0896b)

- `drivelines/shafts.spans` takes the gearbox output, driven rear stations and driven front stations. The input faces are 315 mm from each axle centre, 15 mm up. Front faces look back and sit 200 mm to the right. A separate box behind a driven second front gets `shaft_feed` from the gearbox.
- A frame bearing ends one fixed span. The next span includes a sliding end named with `.end`. The two pivots ride on their own flanges. The rig reads the same route through `truck_rig.suspension`.
- On a truck, `engine=electric_axle` puts one pair on each driven rear beam. The separate `axle_motors` drawing is for a unit on display.
- Full draws the complete engine and cooling group even for `engine_seen=outside`. Returning to Automatic uses the saved choice.

## The exhaust's pipe

`drivelines/exhaust_run.py` runs from the engine's port to the upright pipe behind the cab (`behind=["stack"]`), else to the first exhaust box on the right (`right=["silencer"]`), else it ends beside the frame. `Drive.run()` works out the points (fact `run`):
a box that sits elsewhere, or another upright pipe, says so there. The usual set of a road truck should have an exhaust box.

## An engine by itself

Kind `driveline`: `V.new("driveline", shown="v8_16", with_it="all", support="hook")`. `shown` = any engine or gearbox, `treatment`, `motor`, `axle_motors`; `with_it` none, gearbox, coolers, all; `on_box` none, pump, transfer, both; `support` stand, pallet, hook, none.
It is placed, changed, saved like a vehicle (`blender/vehicles.py`). No button places it yet: 0883m's page and 0896d can.

## A new engine or gearbox

One in line: a `Kind` of numbers in `drivelines/inline.py` and a line in `engines.py`. Anything else: a function `make(v)` with `make.ports = {name: (x, y, z)}` (where its pipes, feet and eyes are: coolers, stand and hook ask them) and a module in `engines.py` or `boxes.py`.
x = 0 where engine and gearbox meet, z = 0 the crankshaft. Limits (Close-up, Normal, Traffic): engine 60,000 · 4,000 · 150, under a closed cab 520 at Normal; gearbox 18,000 · 540 · 40 (2,500 by itself); shafts 12,000 · 440 · 40; coolers 15,000 · 900 · 24. Far: nothing.
