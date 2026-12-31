# 1017m and 1017s – Cab accessories and windscreen plates

Read [the Full detail conventions](FULL-API.md) for cab coordinates and limits. Paths below start at `fresing_render/core/vehicles/`.

## Adding a thing

Add one module to `cab_things_list/`. Its filename is the permanent saved id. The catalogue imports files in name order and skips names starting with an underscore. Restart the app after adding a file. Here is a small example.

```python
from . import Thing


def draw(d):
    d.box("NOTEPAD", "paper", (82, 115, 10), (0, 0, 6), 2)
    d.box("BINDING", d.tint, (82, 12, 12), (0, 52, 7), 2)


THING = Thing("Small notepad", "centre dash console", (90, 125, 16), draw)
```

- The places are in order of preference. Only offer places that can support the item. The user can restrict the choice to any one of them.
- Use millimetres. Size is depth along X, width along Y and height along Z. Include the whole swing, knobs and cord in the space claimed. The grip or cleat connecting the item to the vehicle is added at placement.
- Draw around the centre of the base at Z zero. For hanging things the top of the space is at the fixing. X points towards the windscreen, Y towards the left side of the truck. A display normally faces minus X.
- `_draw.Drawing` provides boxes, pipes, turned profiles, ovals and panels. Use upper-case part names. Use `d.tint` for the accent and existing look keys for the rest. New looks go in `looks/cab_things.py`.
- With `powered=True`, the mount supplies a socket and lead. Call `d.lamp` on the actual faces and give the light a stable name and direction. The position lamps control the inside lights.
- For a pendant, set `swings=True`, draw the fixed parts, call `d.swing(height)` at the pin, then draw the moving parts. Each occurrence gets its own joint. The door pocket follows the passenger door, including its hinge in a split truck.

### Drawing small details

Use `_draw.print_on` for short fixed labels, `stitch` for a run of thread and `folded` for a sheet with two sides and a closed edge. Keep small parts light. In particular a 41 mm wallet can occur repeatedly across several supports. Test repeated objects as well as a single one.

For leather, cloth or wood use `finish("cab_twill", "cloth")` with the appropriate 1017l key and a fallback available on 1017m. Exposed surfaces such as the ring on the tray take more dirt than their sealed neighbours through the vehicle material. Keep wear out of the shape key so identical meshes can share geometry.

## Places and fit

`cab_things.places(room)` returns a mapping of ids to `Place`. Each has a centre, available depth, width and height in metres, fixing and parent. The values come from the cab's own room. The centre marks the bottom of a pad or the top of a hanging strip.

| Ids | Support and clearance |
| --- | --- |
| `left middle right` | Windscreen feet only. The middle holds two boards. The bonnet cab uses the cowl and a stepped clip. |
| `dash centre outer` | Non-slip pads on the passenger side, clear of the driver. Choosing a dashboard organiser reserves its area. |
| `visor header pillar` | Clips below the brow. The bottom of a swing stays above eye level. |
| `console floor` | Engine cover between seats, or mat grips in the passenger footwell. |
| `pocket` | Clip on the passenger door. |
| `wall bunk roof` | Cleat above the lower bed or behind the seats, shelf mat where there is a bed, roof screws. A rear bench takes the wall space. |

`fit(room, sp)` returns the fitted list and refusals as pairs of field id and sentence. It places plates and manual choices first. A run of items is centred again when it grows. Each neighbour gets a 6 mm gap. The other strips are checked before accepting the new positions. The preset then tries the remaining catalogue in the order given by `spec.draw`. A few adds up to three, Lived in up to eight, Full tries each available design once. An automatic tray yields to the fittings. An explicitly chosen tray stays.

`prepare` runs on a private layout copy. `pieces` uses the cab's actual placement, including the drop on its suspension. Only Full calls it. Each accessory gets a normal inside piece. The other detail levels retain their existing drawings.

## Project choices and privacy

These optional keys use the existing vehicle text in the project. Omitted choices leave an older truck alone. A switch to Automatic keeps manual choices for the return to Full.

| Key | Meaning |
| --- | --- |
| `cab_load` | `standard` (Nothing, omitted when written), `few`, `lived`, `full` |
| `cab_number` | Whole number 0–99999. The usual value is zero. |
| `cab_items` | A list of ids or `[id, {"place": "dash", "colour": "cab_claret"}]`. Both options default to automatic. Repeats are allowed. |
| `cab_plates` | Up to one each of `driver passenger second third`. An omitted list follows the preset. An empty list turns off the boards. Each entry can have `name form style size ink ground`. |

The text field accepts up to 48 characters from the sign alphabet and the accents listed in `_plates.py`. Unsupported writing returns a sentence without quoting the input. The saved styles `block heavy slanted narrow round dotted` now select number plate, serif, script, narrow, round sans and stencil outlines in that order. Fit is based on the actual ink bounds, including accents. Wood, metal and cloth use their own face materials.

Keep typed text out of item ids, part names, titles, reports, support output and examples. Only the project gets the name. The piece receives numeric positions in the alphabet. Keep the table in step with the alphabet by running `tools/make_cab_type.py` when changing the supported letters. The tool lists the source packages and the notices carry the licence. The vehicle shape key uses a digest for the list. `without_names` copies the entries before removing the text for saved vehicles and random choices. Blank names use the invented list by arrangement number. Pictures of a project can of course show the lettering.

## Checks

Run `python -m pytest -q tests/test_cab_things.py tests/test_cab_details.py` in the Blender test environment. Check the footprint, fastening and movement at both ends and halfway. Check the inside total with four plates and repeated items as well as a numbered Full cab. The limit is 350,000 triangles for the whole interior. See the [1017s picture page](../1017_page/s/README.md) for the windscreen views and close-ups.
