# Straddling machines: how to use them (task 0889e)

For 0889b, c, f and 0900. Boat lift, straddle carrier for containers, straddle carrier for yards, gantry on tyres. Metres and tonnes; x forward, y left, z up. x = 0 the line
through the front wheels, y = 0 the middle, z = 0 the ground. Everything a machine is, is one short text of choices, as with a truck or a transporter (`SPMT-API.md`).

```python
from fresing_render.core import vehicles as V
sp = V.new("boat_lift", tonnes=100, load="sail", driver="cab")
lay = V.design_of(sp).frame.layout(sp)
assert not lay.clashes and len(lay.corners) == 4
tonnes, words = lay.per_wheel(80)                  # what stands on each wheel, and what that number is worth
```

| Kind | What the user chooses first | Load |
| --- | --- | --- |
| `boat_lift` | `tonnes` 25 – 1,000 · `width` `height` `wheelbase` · `slings` | `motor` `sail` `none`, or `hull` (below) |
| `straddle_container` | `over` one / two / three | `box40` `box20` `none` + `spreader` 20 / 30 / 40 |
| `straddle_industry` | `tonnes` 20 – 100 · `width` `height` `wheelbase` | `girder` `box20` `box40` `none` |
| `yard_gantry` | `use` boxes / hook · `rows` 5 – 10 · `stack` 3 – 6 · `tyres` | with a spreader the boxes, with a hook `girder` |

All: `lift` = the height under what hangs, `wheels` (+ `radius`, `crab`) = how the wheels stand. A size not chosen follows from the first ones. What does not go is refused
with a sentence, or something else gives way. The kinds are **not offered** in the app yet: random by use, page, tour, PC check and guide are 0889f's.

## Files

| In `core/vehicles/` | What |
| --- | --- |
| `heavy_kinds/<machine>.py` | one machine a file: its sizes (`Layout.work`), its shapes, its choices. **Found by name**: a file with a line `KINDS =` (and `DESIGNS =`, each on a line of its own); `_…` is not looked at. 0889b puts its carriers here too |
| `heavy_kinds/_straddle.py` | `Straddle` (`put`, `stand`, `moves`), `machine(…)` → kind, design, frame; `BUDGET` / `FAR` = triangles a shape may have |
| `heavy_kinds/_steel.py` | drawing kit: box girders with joints and ribs, gussets, railings, walkways, ladders, sheave blocks, winches, engine house, cab, lettering, badge |
| `heavy_kinds/_wheels.py` `_loads.py` | wheel set · ropes, blocks, slings, spreader, hook, boat, container, girder |
| `slings.py` | the tight line of a sling round any hull (no Blender) |

A shape is drawn from plain numbers only: `self.put("block", "block", (x, y, z), r=.17, n=3, …)`. Equal numbers share one mesh.

**Several shapes that move as one** (hoist: blocks, spreader, load): `self.moves("hoist", where it is now, "z", lowest, highest, on="trolley")`; `lay.nodes()`, `lay.ways()`.

## Moves

```python
from fresing_render.blender import straddle, straddle_moves as M, vehicles as B
root = B.add(scene, V.new("boat_lift", tonnes=35, load="motor"), parts=True)     # its wheels straight ahead
M.set_up(scene, root)                              # joints: Ahead, Sideways, Wheels turn, wheels roll, (Trolley), Hoist, (Spreader)
a = M.boat_out(scene, root, up=.35, ahead=20)      # lifted out of the water, driven off: ordinary joint steps
```

- `M.joints_of(root)` → {"drive", "across", "steer", "steer 2" …, "roll 1" …, "trolley", "hoist", "end_f", "end_r"}: the joints' names. `M.joint(scene, root, "hoist")`.
- Wheels roll with **Ahead** when straight and with **Sideways** when turned by 90°. Slanting or in a bend they roll a little wrong: 0889c steers and rolls them from the path.
- The ropes are one part scaled by a plain driver on the hoist; nothing runs in Python while playing.
- **Something it picks up is a thing of its own:** `load = M.loose(scene, [object], "Red container")`, then
  `M.stack(scene, root, load, middle of its top, ahead, height, across=…, over=…)`. `over` = how high its underside must come to pass what stands between.
  The load has joints ahead / sideways / up and gets the same steps while it is held.
- Own sequences: `m = M.Moves(scene, root, "name", pace=2)`, `m.go("hoist", 2.0)`, `m.hold(load)`, `m.let_go()`, `m.pause(1)`. `pace` 1 = as fast as such a machine is.

**Slings on the user's own boat:** put the boat lift over it, then `straddle.carry(scene, root, [boat])`. It reads the hull as it stands, puts the slings where the keel is
nearly level, evenly about the middle of the volume, and stores their lines in the choice `hull`. The boat itself stays the user's object: hold it with `loose` + `hold`.
Slings do not stretch or slide along the hull, and no forces are worked out. Refused with a sentence: too wide, not under it, too high.

## What it does not do

Load tables, wind, stability: every number of tonnes carries `spmt.SAID` ("An estimate that looks right; it is no transport plan"). Between the makers' sheets the sizes are worked out.
Under a sailing boat the slings go before and behind the keel fin. The container carrier's wheels turn 55°, the others' 135°.

Pictures: `tools/straddle_sheet.py` · page `tools/straddle_page.py` · clip `tools/straddle_clip.py`.
