# Looks for buildings – what the drawing (1018c) and the styles (g1 – g5) need to know

Task 1018b. `core/building_looks.py` (which looks there are, no Blender) and `blender/building_looks.py` (their node trees).
Example of a mesh that carries everything: `tools/house_look_model.py`.

## The choice

A face has a **field** and a **choice**. Fields: `roof ridge wall beam frame sill shutter door glass gutter plinth`.
A choice is `"<look>"` or `"<look> <colour>"`; the colour is one of the look's own tones (`"brick yellow"`), a RAL code
(`"render_smooth RAL 9010"`) or `#rrggbb`. A style's palette is a list of such words with shares.

- `BL.LOOKS` / `BL.LOOK[id]`: words, tooltip, tones, sizes · `BL.choices(field)`: what may stand there, the standard first
- `BL.resolve(field, choice)`: never fails over a wrong word; `note` says in words what was used instead
- `BL.ridge_of(roof choice)`: the ridge, hips and verge that belong to a roof
- `L.material(field, choice, age)`: the Blender material, made once. Ages: `new lived old rundown`

## What a mesh must carry

UVs in **metres**; the attributes (all float vectors) through `L.put(mesh, house, drip, pane, window)`:

| Attribute | On | Holds | Needed by |
| --- | --- | --- | --- |
| UV, wall | corner | u along the wall, **going on round the corners**; v = height above the ground | all |
| UV, roof | corner | u along the eaves, v = up the slope **from the eaves** | roofs |
| UV, piece | corner | u along the piece, v round it (frames, beams, gutters, ridges) | pieces |
| `fr_house` | face | (the building's number 0 … 1, wall: height of its top in m · roof: length of its slope · piece: 99, the part's own number 0 … 1) | all |
| `fr_drip` | corner | (0 … 1 along the sill, metres below it, 1), 8 cm wider than the opening, 1.2 m down; 0 elsewhere | walls: runs under sills |
| `fr_pane` | corner | (metres from the left, metres above the foot, 0) of the window or the leaf | glass, doors, shutters |
| `fr_window` | face | (width, height, its number 0 … 1) of the window or the leaf | glass, doors, shutters |

- **All panes of one window share its size and number:** then one room stands behind them, whatever bars are in front.
- **Give a building's number, never a random per object:** houses may be joined into tiles in any way and keep their looks.
- Left out = 0: no crash, but every house then has the same dirt.
- A chimney's v is a height too: with v near 0 it gets a damp foot.
- North is +Y (the app's own): the south side bleaches, the north side greens.

## What stays real geometry (close by), what the look draws

- The look draws relief (joints, tiles, slats, panels) by shading only. **Seen from the side a tile roof's edge is a straight
  line**: at the full level the verge, the eaves course and the ridge want real tiles. Windows, reveals, sills: real depth.
- `half_timber` and `curtain` are whole walls on one face, for the levels light and block. Close by: real beams (`beam`).

## Lamps behind the windows

`L.set_hour(scene, hour)` writes the share of lit rooms (`fr_house_lit`: homes, offices, shops). Without it: from dusk as at
eight in the evening. Dusk, exposure and rain come from the app's weather channels. The same windows stay lit while the hour
goes on; more light up, some go out. The windows send no light into the street: a shop front that should light its
pavement needs a lamp.

## 1018n · Close surfaces

The caller selects the level once for the shot (0918). With 1018c present, call
`building_looks.add_close(b)` for that level. It draws 1018c's close house with joined pieces, so each
frame carries the actual house and place numbers. All other levels still call `buildings.add`.
The original three-argument material call and the ordinary shared library stay unchanged.

For an existing close copy use `building_looks.close_mesh(me, age)` after the drawing has written its
attributes. This replaces only the relevant material slots, including 1018c's cloth. It writes local
distances and section sizes from quadrilaterals. A face attribute based on its local position separates
slats that share identical UVs and a single shutter number. A cut end is inferred from at least two much longer
adjacent faces. On a non-rectangular profile this is approximate. Isolated faces cannot identify
end grain. Give the piece UVs along its length, in metres. A custom maker can call
`material(field, choice, age, close=True)` directly and supply the same attributes.
