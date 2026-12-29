# Jib and gantry cranes – hand-over note (task 0626a, for 0626b)

Everything goes through the two modules of the overhead crane: `core/workshop_crane.py` (**C**, no Blender) and
`blender/workshop_crane.py` (**WC**). `Crane.kind` decides; `core/workshop_crane_kinds.py` (**K**) holds the shapes and
sizes of the four new kinds and is asked by C. Metres, tonnes, degrees in the choices, **radians in the joints**.
A picture and motion model with rules of thumb (sources in K's docstring) – never a statement that a crane is safe.

## The kinds

| `kind` | Origin (floor, z up) | First joint | Its own choices | Shared choices it uses |
| --- | --- | --- | --- | --- |
| `JIB_PILLAR` | the pillar's middle; parked arm along +x | slew, Rotate, rad | `reach` 2–10, `height` 2–12, `slew_from` −360…0, `slew_to` 0…360 (together ≥ 5°, ≤ 360°) | `capacity_t` 0.25–5, `hook_low`, `control`, `remote`, colours |
| `JIB_WALL` | the floor **at the wall's face** (x = 0), arm out of the wall along +x | slew, at most −90°…90° | the same, `bracket_on` "walls" / "columns" (plate width, bolts) | the same |
| `GANTRY` | start of the track, halfway between the rails, x along the travel | travel, Slide, m | `height` 2.5–20, `travel` "RAILS" / "TYRES", `cant_low` / `cant_high` (hook past the −y / +y legs, 0 = none) | `capacity_t` 1–50, `span` 4–35, `length`, `girders`, `walkway`, `pendant_at`, `keep_free`, `runway` (False = no floor rails) … |
| `SEMI_GANTRY` | the same; −y side on the floor, +y side on the hall's beam | travel | – | the same with `rail_z` = the hall's rail (not `height`), `supports`, `brackets`, `bracket_out` |

`height` = the underside of the arm / girder. `reach` = the hook's furthest place from the **slewing axis** (a wall jib's
axis stands 0.4–0.7 m off the wall: `C.sizes(c).axis`). `K.START[kind]`, `K.start(kind, **choices)` = a crane to begin
with, `K.NAMES[kind]` = what it is called.

## The calls (the same for every kind, "BRIDGE" too)

- `C.problems(c)` → plain sentences, `[]` = can be made. `C.fitted(c)` → the nearest crane that can be made (`fitted` of a
  fitted crane changes nothing).
- `C.sizes(c)` → every size; `.limits` = {"bridge", "trolley", "hoist"}: (lowest, highest).
- `C.rig(c)` → the three joints; the keys stay **"bridge", "trolley", "hoist"** ("bridge" = slew or travel).
- `C.hook_point(c, bridge, trolley, hoist)` → the hook's seat; `C.joint_values(c, point)` → the way back, inside the limits (else the
  nearest the arm or the trolley comes).
- `C.hook_clear(c)` → how high the hook's seat must be to pass **between the legs** of a gantry with a cantilever (over
  its sill); 0 for every other crane. `WC.lift_and_move` keeps to it by itself.
- `C.envelope(c)` → without making a shape: `below`, `above` (past the −y / +y rail; a jib: round its axis), `top` (above
  the hall's rail for BRIDGE and SEMI_GANTRY, **above the floor** for the others), and for the new kinds `z_top`,
  `z_under`, `x0`, `x1`, a jib's `radius`, `tail`, `axis`.
- `K.zones(c)` → what to test a room with: `Zone(name, outline, z0, z1, moving)`, the outline a polygon in the crane's
  frame. Every part is inside one of them at every joint value (tested on 200 random cranes a kind); "remote" is
  the stand of a gantry's radio remote. "hoist" goes down to
  `hook_low` – leave it out for "does the crane fit", use it for "what may the load reach".
- `C.group_names(c)` → names of the sub-assemblies (Pillar / Brackets / Track, Arm / Gantry, Trolley, Hook block).

In Blender: `WC.make(scene, c, at=…)`, `WC.remake(scene, root, c)` (also from one kind to another),
`WC.remove`, `WC.joint(scene, root, "bridge" | "slew" | "travel" | "trolley" | "hoist")`, `WC.hook_point`,
`WC.lift_and_move`, `WC.crane_of(root)`. `remake` keeps joints and values,
also for another kind or a wall jib whose axis moves: the joints' axes are moved, so what the user hung on them (a load on
the hook by a joint of their own, a follower, poses) stays. When a slew becomes a travel, or the other way round, that joint
starts at 0 and gets the new name. A **built animation is taken off** when an axis moves. `remove` leaves such a load where
it is and takes its joint off.

## For the Workshop tab (0626b)

- Pillar jib: put the origin on the floor, turn it so +x is the middle of the sector. Its foot is `sizes.base` (half the
  base plate). Wall jib: origin on the wall's inner face at floor level, x = the wall's inward normal; the two brackets are
  between `sizes.z_low` − 0.7 and `sizes.z_head` + 0.16 – both must be on the wall or the column.
- Semi-gantry: the +y side is the hall's; `maker_cranes` / `workshop_runway` can carry it as they carry an overhead
  crane's +y rail (`rail_z`, `supports`, `brackets`).
- A gantry's floor rails lie **on** the floor (rail foot at z = 0). `runway=False` leaves them out.
- What moves a gantry with a cantilever low between its legs would run into the sill: say it with `C.hook_clear`.
- The choices of another kind are put back to their start values by `fitted`; keep what the user typed on your side when
  the kind is switched back and forth.

## Not made

No outriggers or steering on tyres, no trolley cab, no second hoist, no articulated (knuckle) jib, no jib on the
overhead crane's bridge. On tyres a power pack stands in for the cable reel.
