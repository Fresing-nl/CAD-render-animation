# 0679 – format notes (early, for study 0680) – 14 Dec 2026

**Draft – the owner has not picked yet.** What 0679 leans to, so 0680 can build on it. The full study is in
`tasks/0679-study-simulator-export.md` once done.

## The lean

- **The model: glTF 2.0 (`.glb`)** – geometry, PBR looks, the node tree, part ids in `extras`. Every engine we look at
  reads it (Godot natively). Blender 5.2.3's own exporter writes it in ~0.1 s for the gantry. Ratified extensions we may
  use: `EXT_mesh_gpu_instancing` (Blender already writes it for repeated bolts), `KHR_node_visibility`,
  `KHR_animation_pointer`. Physics in glTF (`KHR_physics_rigid_bodies`, `OMI_physics_*`) is still a draft: not relied on.
- **Second output for Omniverse / Isaac Sim: OpenUSD (`.usdc`)** with UsdPhysics joints added by Fresing (revolute /
  prismatic, limits, drives). Blender's USD exporter writes no joints and renames every prim (`Joint X (motion)` →
  `Joint_X__motion_`).
- **Beside it: "the machine file"** (`machine.json`, draft 0.1, `tasks/0679/machine.schema.json`; gantry sample
  `tasks/0679/results/gantry/machine.json`). It holds what no standard covers: functions (lead motions), joints in
  Fresing's terms, the PLC tag map (0589), units, frames, part ids, its own version.

## How a joint is written

The app already builds every joint as two nodes, and both exporters keep them:

```
<carrier> ── "Joint X" (frame node: its origin is the axis point, its local +Z the axis, in Fresing's frame)
               └── "Joint X (motion)" (motion node: identity at home)
                      └── the parts the joint moves (X.ASM …)
```

machine.json → `joints[]`: `id`, `kind` (`slide` / `turn`), `frame_node`, `motion_node`, `axis_local` ([0,0,1] in
Fresing's frame), `limits` [min, max] (m / rad), `rides_on`, `moves` (part ids), `follows` (coupling), `home`, and the
world `origin` / `axis` at home as a check. A player sets **only the motion node's local transform**: slide = move `v`
along the axis, turn = turn `v` rad about it (right hand). Proven: a plain-Python reader of the `.glb` rebuilt the
gantry's 4 joints and matched Blender's part positions within 0.001 mm at 12 function positions.

**Speeds and accelerations are not in the app today** (a lead motion only has its play-through seconds). The machine
file has an optional `max_speed` / `max_accel` per joint for a simulator to fill in. That question belongs to 0680.

## How a function is written

`functions[]` = the app's lead motions as `core/lead_motions.to_data` writes them: `id`, `seconds`, `description`,
`rows` – `{joint, v0, v1, start %, end %, easing, stage}`, or a composite `{kind: "LEAD", child, from %, to %, start %,
end %, easing}` – plus `stops` and `events` when present. Easing: SMOOTH = 0.5 − 0.5 cos(πp), LINEAR = p, EASE_IN =
1 − cos(pπ/2), EASE_OUT = sin(pπ/2). A function is a **position 0 … 100 %**, so an operator control (lever, button held)
or a PLC value can drive it.

## The PLC map

`signals.source` = `{kind: "opcua", endpoint, namespace, access: "read"}`; `signals.map[]` = `{tag, type, unit,
joint, scale, offset, sign}` (0589's MAPPING); joint value = (tag − offset) · scale · sign. Read-only here – 0589
pick 5: Fresing Render never writes to a PLC. Writing (operator panel → simulated PLC) is 0680's to add, as new
entries with `access: "write"` – only additions, so a 0.1 reader still works.

## The coordinate frame

- machine.json: **Fresing's frame = Blender's: right-handed, Z up, metres, radians, seconds.**
- Each `model[]` entry carries `from_fresing` (3×3). glTF = Y up: `[[1,0,0],[0,0,1],[0,-1,0]]`, i.e. glTF (x, y, z) =
  Fresing (x, z, −y), so a frame node's local +Z becomes the glTF node's local +Y. USD from Blender: Z up,
  metersPerUnit 1, the identity.
- Engines: Godot is Y up and right-handed, so it is the same as glTF. Unity is Y up and left-handed, Unreal Z up,
  left-handed and in cm: their glTF importers convert the nodes, and the rule "move the motion node in its frame
  node's local axis" holds as long as the player takes the axis from the imported node.

## Part ids

Each part's node carries the app's stable id `fr_uid` ("TEST.GANTRY#1/Y.ASM#1/BEAM#1") as glTF `extras.fr_uid` /
USD `userProperties:fr_uid`. glTF names are not unique ids (the spec says so), so a reader finds a node by `fr_uid`
first, then by name.
