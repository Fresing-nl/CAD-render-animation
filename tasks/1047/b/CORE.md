# Life · 1047b · contract for c and d

One module per kind in `fresing_render/core/life_<id>.py`, plain Python and NumPy. No list to edit. Export a single
`KIND = Kind(id, label, fits, paths, shape, radius, near)` from `.life`. Use a permanent lowercase id.
Helpers without KIND are ignored. The id selects a separate seeded random stream. The order of files cannot change the random numbers.

* `fits(world) -> bool` chooses a habitat. `paths(world, amount, rng)` yields candidate `Track(xyz, rot, pose, scale=1., support=None)` objects. Amount is 1–100, default 35. rng is a NumPy Generator. Coordinates in metres, +X forward, +Y left, +Z up. Arrays (frames,3) for origin and XYZ Euler radians, (frames,) for integer pose numbers. Support is the index of the surface box under a resting animal, used only for contact.
* `shape(pose, far)` returns vertices, faces, linear RGB per vertex. Only the poses used are built. Radius in metres encloses the whole animal about the origin. Near is the distance in metres at which the whole track gets the detailed mesh. No jumps from one level to the other.
* `World(frames, fps)` has seconds `t` from zero, horizontal wind towards (m/s), sea (bool), water height function `water(x,y,t)`, centre (3), extent (3, full dimensions), eye and target (frames,3 or None), boxes (list of Box with lo, hi each (3,) or (frames,3), and subject flag), perches and extra (dictionary). An optional same-name module in blender/ exports `prepare(scene, world)` to fill extra under your id e.g. ground, farm boundaries, bed. No bpy in core. Use the same box and camera checks for your candidates.
* `plan(world, amount, seed, omitted)` returns batches. Blender builds one Geometry Nodes instancer per kind and distance from the frame table, no handlers. Settings are opt-in. Save the choice and exceptions. No part or surroundings tags on instances. Client view hides them. The lifting plan must never use a still containing them. 3D export skips them.

The b branch owns discovery, the scene reader and checks, settings, Build and list. c and d add files only. See life_gull for an example. The clip reviewer owns no code.

## Details for the next kinds

The reader restores the current frame after visiting the film. Shape and path code must also work for one frame.
A perch is `(point, heading, room, support)` in world metres and radians. Room is the checked distance ahead for walking.
Support is the index of a box, or -1 for contact with a static background mesh. Use None for free flight or swimming.
A box can be a whole group of fixed parts. Do not treat it as a precise ground surface.

The reader sets `extra["outdoors"]` for sky, photo, sea, deck and quay, `extra["coast"]` for the quay,
and `extra["ship"]` for a vessel structure's translation relative to frame one. `extra["clearance"]` is reserved for
checks against merged geometry. Keep new data under your own key. The wave function accepts arrays and returns world Z.
The built-in minimum camera distance is 4 m for birds. For 1047c use the optional `camera_min=1.5` on Kind. Three body radii still apply.
