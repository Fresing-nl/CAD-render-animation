# What reaches a web page or a game

**Meant to reach** — Know when the close-up will survive export.

**Reached** — The table covers all 44 finishes, including the 25 left alone. It estimates the best a picture can hold at each setting.

**Not part of it** — These are sampling limits. The export code and the truck controls are unchanged.

**Next** — When the parts take these choices, keep the cut of each board and the seat’s wear map with it. Check a baked part next to the render before relying on its close-up.

## How small a detail fits

A Cycles render evaluates the surface at the point it hits. There is no fixed picture under these finishes. For a repeating picture, divide the number of pixels across by the width it covers in millimetres. Two pixels per repeat is a bare minimum. Expect softer edges well before that at a slant or in a smaller copy of the picture.

| Web 3D square | Pixels per mm over 200 mm | One pixel | Two pixels |
|---|---:|---:|---:|
| 512 | 2.56 | 0.391 mm | 0.781 mm |
| 1024, standard | 5.12 | 0.195 mm | 0.391 mm |
| 2048 | 10.24 | 0.098 mm | 0.195 mm |

- [Web 3D sizes](../../../fresing_render/core/web3d.py) give the generic tile. The separate own-part path starts at 0.512, 1.024 or 2.048 pixels/mm before its area budget. [The exporter](../../../fresing_render/blender/web3d.py) selects that path for marine looks. It does not automatically give a seat a unique map.
- A shared tile repeats every 200 mm. The temporary baking plane has no individual seat’s rest coordinates, cut, contact or vehicle attributes. Simply attaching this detailed shader to the plane can give a flat result, even at 2048. It needs a valid cut during baking. The table below assumes that input is present. Colour, roughness and normal pictures alone cannot preserve the way nap turns in the light.
- A game loading the Web 3D GLB starts with those pictures. Mip level one halves the figures, level two quarters them. A new game atlas of 2048 over 500 mm gives 4.096 pixels/mm before padding. [File > Export mesh > glTF](../../../docs/guide/060-import.md#export-mesh) sends colours only. It has **no baked pixels per mm**. All 44 lose their shader detail on that route. Actual modelled seams and folds remain geometry.

Task 1017g builds on the [game export proposal](../../0911/GAME-EXPORT.md). It groups plain colours in one small picture and sets no density for textured trim. A plain colour cell cannot carry the local detail of any of the 44. There is no separate game preset to measure on this branch.

## Which ones suffer, even with a correct cut

| Finishes | Count | At standard size and when larger |
|---|---:|---|
| Oak, ash, walnut, maple, cherry, ebony, each matt and lacquered | 12 | The crowns fit. At 1024 every pore is less than two pixels across. At 2048 the large oak and ash openings start to resolve. Maple rays and the other four woods’ pores still soften. A repeating tile loses the single continuous figure. |
| Velour, plush, suede, microfibre, felt, cut pile | 6 | All six lose fibre ends even at 2048. Plush and clipped tufts and broad strokes survive. Microfibre groups are only 1.74 pixels at 1024. |
| Grip, ribbed rubber | 2 | The diamond spans about seven pixels at 1024. Individual bevels soften. The 5 mm ribs survive all three. |
| Smooth, grained, perforated and old leather, vinyl, embossed imitation | 6 | The 1.4 mm holes and broad grain survive. The finest relief on smooth leather, the lips of holes and thin cracks suffer first. |
| Plain, twill, herringbone, basket, check, pinstripe | 6 | The design survives. The 0.74 mm threads fall under two pixels at 512, and narrow stripes and thread highlights soften before the checks do. |
| Sprayed skin, fine, pebble, stipple, lined plastic | 5 | Fine plastic at 0.38 mm falls just below two pixels at 1024. The other four retain the larger marks, losing fine grain and bevels. |
| Loop carpet, carbon | 2 | Loops and the weave repeat survive. Individual threads soften at 512. |
| Brushed, polished and painted metal, piano lacquer, clear plastic | 5 | The 0.32 mm brush lines soften at 1024 and the 0.15 mm polish is finer than two pixels even at 2048. Paint grain is coarser. The last two mainly depend on reflections and transmission in the viewer. |
