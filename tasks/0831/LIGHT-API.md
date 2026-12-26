# Small workshop cranes – hand-over note (task 0831a, for 0831b)

The same two modules as every crane: `core/workshop_crane.py` (**C**, no Blender) and `blender/workshop_crane.py` (**WC**).
`Crane.kind` decides; `core/workshop_crane_light.py` (**L**) holds the three new kinds and the chain hoist and is asked by C.
What is not said here is as in `tasks/0626/KINDS-API.md`. Metres and tonnes. Rules of thumb for pictures and motion (their
sources: L's docstring) – never a statement that a crane is safe or that a ceiling can carry it.

## The kinds

| `kind` | Origin (floor, z up) | Joints, bottom to top | Its own choices |
| --- | --- | --- | --- |
| `LIGHT` | start of the tracks, halfway between them; tracks along +x | bridge (x) – trolley (y) – hoist | `capacity_t` 0.08–3.2, `span` 1.2–10, `length` ≤ 30, `height` 1.75–8, `girders` 1 / 2, `supports`, `bay`, `hang` |
| `MONORAIL` | start of the track, on its line; the track along +x | trolley (**x**) – hoist; **no "bridge" joint** | the same without `span` and `girders` |
| `GANTRY_CASTORS` | the floor where it stands parked, halfway between its legs; rolls along +x | **side** (y) – bridge (x) – trolley (y) – hoist | `capacity_t` 0.25–2, `span` 2–8 (middle to middle of the masts), `height` 1.75–5, `length` (how far it may roll), `aside` (to either side) |

- `height` = the underside of the track or beam the trolley runs on. **For a room use `L.height_under(c, ceiling)`**: the
  `height` that puts the crane's top (its rods' plates, its frame) right under a ceiling; outside the range = does not fit.
- `supports` "HALL" = hung from the ceiling on rods `hang` long (0.05–2 m; 5 cm = close under it), "COLUMNS" = on its own frame:
  4 posts up to about 6 m, then a pair every `bay` (light); a row of posts on the −y side with arms (single track).
- `hoist`: "CHAIN" (electric, a pendant, a trailing cable) or "HAND" (hand chain; no electrics, no cable). These kinds have no "ROPE".
  A **jib** may have all three: chain hoists up to 1 t (`L.JIB_CHAIN`), the rope hoist from 0.25 t. `K.start("JIB_…")` now begins
  with "CHAIN"; a stored jib without the field stays what it was: "ROPE". A new jib from the window: take `K.start`.
- `L.START[kind]`, `L.start(kind, **choices)`, `L.NAMES[kind]`, `L.RANGES[kind]`. All kinds: `C.KINDS`.

## The calls (as for every kind)

`C.problems` · `C.fitted` · `C.sizes` · `C.envelope` · `C.zones` (**new door in C**: for the overhead crane `[]`) · `C.rig` ·
`C.parts` · `C.group_names`. With `side` as a new last argument, 0 when left out: `C.hook_point(c, bridge, trolley, hoist, side)`,
`C.joint_values(c, point, side)` → (bridge, trolley, hoist); a single track's bridge is always 0.

- **Room test:** `C.zones(c)`; still: "tracks", "posts −y", "posts +y"; moving: "girders" (castors: "frame −y", "frame +y",
  "beam"), "trolley", "hoist". Every part is inside one of them at every joint value (tested, 200 random cranes a kind).
  A gantry on castors: its zones hold its whole rolling field (`length`, `aside`).
- `C.sizes(c)`: `.z_top` the highest point, `.hook_high` the hook at its highest, `.limits`, `.stands` (x of the rods or posts),
  `.y_post`, `.foot` (half a base plate), `.min_length` (shorter does not leave the bridge a way), `.hoist` (the chain hoist's sizes).

In Blender: `WC.make / remake / remove / joint / hook_point / lift_and_move / crane_of` as before; `WC.joint(…, "side")` is new,
`WC.joint(…, "bridge")` of a single track is `None`. `remake` goes from any kind to any other: joints both kinds have stay, with
what the user hung on them; the others go or come. `lift_and_move` of a single track has three rows, not four.

## The chain and the cable (`blender/crane_chain.py`)

- The load chain is the rope's part (`WC.ROPE`), called "Load chain": thin tubes on the hoist joint by task 0803c's Hook modifier, so a
  load swings with it. A nodes modifier draws **real links while the camera is nearer than a third of the scene's "Light
  beyond"** (10 m to begin with; the setting Detail: always / never). No camera: as if near.
- The trailing cable (`feed`) and its carriers (`carry`) follow the trolley's or the bridge's joint by a Hook modifier; nodes draw the loops.
- All of these are left out of the clash check. No driver, no Python: they work with scripts off.
- `WC.hang_rope(scene, root)` hangs all of it again. On the 3D page the chain is a tube, the cable goes along (`core/web3d_doors.py` "feed").

## Limits

- Castors do not swivel when the gantry rolls across. No bends, switches, or bridges that extend.
- The links come on top of the 40,000 triangles (40 per link: a 2 m lift about 5,000), only near the camera.
