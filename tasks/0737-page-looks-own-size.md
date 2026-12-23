# 0737 – 3D page: each look at its own size

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done – on the merge train · **Branch:** the session's
**Started by:** lead, 23 Dec 2026, from study 0678, proposal C (`tasks/0678-web-3d-page-round-2.md`, section 4)
**Area:** `blender/web3d.py` (`Baker.tiles`, the looks loop), `core/web3d.py` (`box_uv`), tests. **Not:** `web3d_env.py`, `ui_web3d.py`, `fr_page.js` (0407 works there)

## Goal

Wood, bricks, sheet metal, concrete and a user's own picture material look on the 3D page as they do in the app.

## Why

Every look is baked as one square of 20 × 20 cm and repeated. A 1 m chequer of 4 × 4 squares became a plain white tile. Since 0736 the workshop goes along too, with bricks and cladding that repeat over metres.

## Do

1. A look that repeats at a size of its own (a picture material's `size_m`, the workshop's looks) is baked over that size; the others stay at 20 cm, bit for bit.
2. A look with no repeat, or a very large one: a sensible largest size, said in the report; no visible seam or pattern every 20 cm.
3. Sharpness: pixels per metre never below what is needed at the page's usual distance; the texture size setting still decides.
4. Limits: page size and export time at most 1.3 x on the crane, the workshop with the mill, and the 25k ship. Give all three before and after.
5. Marine looks, decals and mesh models with pictures of their own have own UVs already: unchanged.
6. Look at the workshop, a chequer, wood and brick in a real browser beside the app's render; pictures in the report.

## Done when

- [x] the chequer comes out as a chequer (test) · unchanged looks byte for byte (test)
- [x] one green `[full run]`, `changes/0737.md`, report, queued

## Report

**Chat / date:** worker, 22–23 Dec 2026. Opus · Medium was right.

**What changed**
- Picture materials and the workshop's looks are baked at their own size; the size goes on the page as the picture's
  texture transform (glTF's own way), so the page's code is untouched. New: `core/web3d_size.py` (sizes, sharpness),
  `blender/web3d_size.py` (which looks, the bake, the UVs); `Baker.tiles` leaves those looks out.
- A picture material: whole pictures, at least 20 cm, turned on each side as Blender turns it.
- A workshop wall: one picture from foot to top, repeated along the wall after whole panels / sheets / bricks. A floor: one
  picture of the whole floor with its lanes and stains.
- PC-check line `web3d.look_size`, guide text, `changes/0737.md`. No tour stop (nothing new to click).

**No repeat, or a very large one (point 2):** a floor is drawn once up to about 25 x 25 m at Texture size 1024 (13 x 13 m
at 512, 51 x 51 m at 2048); a larger one repeats every 6 m (its joints) without the lanes of each spot. A wall
repeats along itself after 3–12 m. What does not meet itself is faded over at most 35 cm at the edge.

**Sharpness (point 3):** a workshop look has as many pixels as before (Texture size squared), in the shape it needs; at
1024 at least 96 px per metre on walls (128 on brick; at 512 panels with a 6 m step get 93) and 40 on a floor
drawn once. The usual distance (10 m from a wall) shows about 190. A picture larger than 10 m gets more pixels, 2,048 at most.

**Measured** (4-core web machine, Texture size 1024, live light; before → after)

| | Page | Export |
| --- | --- | --- |
| Crane | 1,620 → 1,620 KB, `.glb` the same byte for byte | 6.9 → 6.0 s |
| Workshop with the mill | 3,122 → 3,039 KB | 65.5 → 75.2 s (1.15 x) |
| 25k ship | 4,119 → 4,119 KB, `.glb` the same byte for byte | 37.5 → 36.3 s |

Boards with chequer, planks, brick, sheet: page 1,534 → 1,861 KB (1.21 x).

**Tested**
- Chequer at 0.13, 0.5 and 2 m on all six sides of a box: the page's colour at 400 spots a side against Blender's own.
- The mill's file byte for byte the same with and without the new code; beside a chequer only the chequer's picture changes.
- Hall: floor, panel wall, trapezoid ribs on two walls and brick at 1,200 spots each against Blender's bake.
- In a real browser beside the app's render (before / after / app): `0737/boards-before-after-app.jpg`,
  `0737/workshop-before-after-app.jpg`.
- No separate tester (not asked in the brief); the second AI reviews after the merge.

**Open points**
- The rust and dirt runs on a wall lie on other spots than in the app's render: each wall there has its own, the page has
  one picture per look. A wall longer than its picture shows them again after 6–12 m.
- At Texture size 512 the floor of a hall larger than about 13 x 13 m has no lanes.
- Looks of the assets pack stay 20 cm squares unless they are a picture material (the pack's looks are made for that size).
- Not looked into, seen while reading `fr_page.js` (0407 has that file): the milled block's mesh may be given its look at
  another scale than the rest of the page.
- GitHub: two full runs. The first was red on two things of this task (a test stand-in without the new argument, the colour list without the new file); the second, 51209560319, green.
