# 1017l · Materials and sewing for 1017n and 1017r

[Samples and photo links](../1017_page/l/README.md) · [Running example](../1017_page/l/render.py) · [Cab slots and limits](FULL-API.md)

## A piece declares its choices

```python
from fresing_render.core.vehicles.looks import cab_materials as cab

seat = cab.Piece(("leather", "imitation", "cloth", "suede"), "cab_twill")
wheel_trim = cab.Piece(("wood", "carbon", "metal", "lacquer"), "cab_brushed")
options = seat.options()
choice = cab.Choice("cab_grained", "diamonds", ("#85472E", "#48251F", "#EFC493"), 6)
saved = seat.write(choice)
choice, warning = seat.read(saved)
```

Use the **keys** in `BOOK` and `FAMILIES` for selections. Keep their meaning and the standard stable. For example, oak is `cab_oak` or `cab_oak_lacquered`. The cloth key chooses the weave. The separate pattern is `plain` (no sewing) or one of `SEWN` for a family in `SOFT`. Only offer stitch pitch on seam, double, diamonds and pipes. The piece decides which options make sense. The sheet deliberately puts every sample, even clear plastic, on the same pair of shapes for comparison.

The standard takes `{}`. A customised piece takes only the stable material id `m`, sewing `p`, up to three sRGB hex colours `c` and stitch pitch `s` in mm (2–12, default 5). Plain, empty colours and default pitch are omitted. Colours in order are ground, second dye or binding, then thread. Missing colours come from the finish. `choice.palette()` returns all three in linear RGB. For example, the code above saves

```json
{"m":"cab_grained","p":"diamonds","c":["#85472E","#48251F","#EFC493"],"s":6}
```

A bad value or a future key gives the standard and a warning. Show that warning and keep the original saved value until the user chooses a replacement. A bad new choice raises `ValueError` on write. This is a value codec. The parts, their controls and the project field belong to n/r. Follow the project format rules there. Keep paint numbers, node graphs, touch weights and geometry out of the stored choices.

## A padded cut

```python
import numpy as np
from fresing_render.core.vehicles import kit, modular
from fresing_render.core.vehicles.cab_inside import _sewn

def face(u, v):
    return np.stack((.012 * np.sin(v * 12), u - .149, v), -1)

parts = _sewn.panel("BACK INLAY", choice, (.298, .520), face,
                    node="back", depth=.028, repeat=(.100, .130),
                    remaining=modular.FULL_MOST["inside"] - 21004)
```

Only at Full. Give the insert's clear width and length in metres. The function maps two equally shaped arrays of metres from the lower left into points on the **unquilted front**. Across × along must face out. Use an unmoving local frame. The insert keeps its moving node. Leave room for the closed return behind it and up to 17 mm of quilting in front. Keep the return shallower than the bend radius. Recheck the finished piece through its travel.

- `seam` follows the centre. `double` puts a row 3 mm to either side. `piping` traps a 5 mm welt there. To put the seam elsewhere, cut a strip about the intended line.
- `diamonds` and `buttons` round the requested repeat to whole half diamonds. Buttons sit at alternate crossings. `pipes` gives two raised channels per repeat. Stitch length is measured on the bent row. Thread ends sink into the cut. For a strongly varying shape, give enough room around the ends and check the creases.
- Pass the remaining triangle allowance for the slot. Compute it from `kit.triangles` for the actual other parts. An oversized cut raises `ValueError`. Offer a smaller cut, wider repeat or longer stitch. A 298 × 520 mm diamond insert with 100 × 130 mm repeat and 6 mm stitches brings the example seat to 33,404 triangles. A 2 mm stitch on dense quilting can exceed 45,000 including the seat. The whole inside must still fit 350,000.
- The result is a list of ordinary closed vehicle parts. Keep the upper-case names distinct and preserve the role before joining batches. `_sewn.role(part)` returns 0 for the cover, 1 for buttons and welts, 2 for thread. The helper adds the suffixes ` BUTTON n`, ` WELT` and ` THREAD`. Reserve these for the helper.

## Drawing the finish

The standard vehicle shelf discovers the base colour, gloss, grain and glass entries automatically. For the full pattern and chosen colours, group by choice and role. Build the material with the same small node builder as the vehicle shaders. Reuse it for identical choices and roles. Changing the grain, palette, pattern or role must not change another piece sharing a base key.

```python
from fresing_render.core.vehicles.looks import cab_surface
from fresing_render.blender.lamps import _N

# In the Blender adapter, for an empty material node tree and one chosen part
b = _N(tree)
coords = b.attr("GEOMETRY", "cab_cut", "Vector")
surface = cab_surface.shader(b, choice, role=_sewn.role(part), coords=coords)
b.put(b.new("ShaderNodeOutputMaterial").inputs[0], surface)
```

- Set `cab_cut` as a corner vector from `cab_surface.cuts(part)` before placing or mirroring it. The default puts Y and Z across a back, X into depth. Use `(1, 0, 2)` for a cushion. Or pass your own unrolled coordinates in metres for a rim. Without `coords` the shader reads the first two axes of `rest`. Keep the vehicle's normal rest positions intact. The standalone sample rig dedicates its own rest layer to the cuts.
- Set `cab_touch` as a point float from 0 to 1, or pass a scalar socket as `contact`. For example, `cab_surface.touch(part.V, ((.13, 0, 0), (.17, .23, np.inf)))` gives a hip patch that falls off along X and Y. Further (centre, radii) pairs add other patches by maximum. Sample densely enough to catch the grip, entry bolster, handle or footwell. An absent attribute leaves the piece untouched.
- The shader takes the vehicle's own `fr_v_r`, `fr_v_e1`, `fr_v_e2` attributes. Dirt collects in recesses, less on a grip. Age flattens relief and nap, changes roughness towards each finish's rubbed value and scuffs lacquer. No steel rust on cloth. An independent preview passes the three matching vectors from `paint.numbers` as `sliders`. For small previews supply `footprint` in mm per pixel to average unresolved repeats. The sheet uses camera distance times the angular size of one pixel.
- `Finish.grain` and `depth` are design estimates in mm. Grain is the characteristic scale or pattern pitch. Holes, grain, nap and scratches use shading. Sewing uses mesh. All 44 graphs together add zero image datablocks. Picture memory stays at the existing cab's level. Mesh and shader memory still depend on the parts used.

Run the two focused pytest files `tests/test_cab_materials.py` and `tests/test_cab_sewn.py`. With the project's bpy Python, run `tasks/1017_page/l/render.py` for the swatches, then with `--pairs` and `--wear` for the sets and contact views. The JPEG sheets are review material only.
