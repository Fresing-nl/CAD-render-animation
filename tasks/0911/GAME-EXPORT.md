# "For a game engine" at the 3D export – what the file would hold (study 0911, round 2; a proposal, nothing built)

Tried in Godot 4.8 with the prototype's files. One folder per machine: `<name>.glb` + `<name>.machine.json`.

**The .glb – different from today's 3D page file**
- Ordinary points (32-bit numbers), not packed: Godot refuses `KHR_mesh_quantization`. A third to a half larger.
- One node per piece that moves, its zero in its hinge. **Unique names**, letters, digits, `_` and `-` only (Godot changes `. : / @ %` by itself, and then nothing finds the piece).
- All plain looks in ONE small picture, so a machine has about 10 surfaces instead of about 60. The colour of the body on a cell of its own, so every copy can have its own.
- Pictures as PNG (every engine reads it; Unity's reader does not list WebP).
- Levels as separate meshes: near, light, outline, block (task A).
- Clips as today, if ticked.

**The machine file (adds to `tasks/0679/FORMAT-NOTES.md`)**

| Row | Holds | Who has the numbers |
| --- | --- | --- |
| `moves` | piece, turn or slide, axis, how far, its name in words, what it rides on | the app |
| `aims`, `links` | a cylinder's barrel looks at an eye; a chain or rope lies between two points | the app |
| `axles` | place, wheel size, steered, driven | the app |
| `couplings`, `hitch` | fifth wheel, king pin | the app |
| `size`, `levels` | outer sizes; the levels in the file | the app |
| `weight`, `high`, `spring` | tonnes, height of the middle of weight, spring numbers | boats: the app · road vehicles: **missing** |
| `hull` | water line, rolling, speed, turning circle | the app (boats) |
| `crane` | links, limits, the hook's place | the app |

**Check to build in:** the export opens every `moves` row once and writes a few points where they end up. A reader in any engine can compare itself with the app (the trial: within 0.03 mm).

**Settings for the owner:** one choice, **"For: 3D page / game engine"**. Everything else follows from it.
