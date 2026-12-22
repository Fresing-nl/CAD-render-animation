# Lamps that work – how a model uses them (task 0836a)

For 0826, 0836b – f (vehicles), 0837 (ships), 0807 (crane trucks) and the workshop's machines.
**State 22 Dec 2026:** the code is on branch `claude/gifted-thompson-9ph15u` (`fresing_render/core/lamps.py`,
`fresing_render/blender/lamps.py`), not merged yet. Names, keys and calls below stay; brightness and beams are still tuned.

## In short

1. A model has a list of `core.lamps.Lamp`: name, kind, place, direction, size.
2. The faces that belong to a lamp get a text `"<lamp name>:<role>"`; `lamps.dress(mesh, lamps, keys)` does the rest.
3. `lamps.add(scene, root, "DRIVING")` once when the vehicle stands there; `lamps.set_state(root, "BRAKING")` later.

No handler, no Python per frame: a material works out from the vehicle's own properties, the sun and the frame whether
its lamp is on. Equal vehicles share one mesh and each still has its own state.

## A lamp

```python
from ..core.lamps import Lamp, mirrored, key
L = Lamp("dipped.L", "dipped", at=(0.0, 0.92, 0.75), aim=(1, 0, 0), w=0.17, h=0.17)   # round=False: a rectangle
R = mirrored(L)                       # y -> -y: "dipped.R"; left indicators become right, a red side light green
```

- **`at`** = the middle of its glass, **`aim`** = the way it shines, in the coordinates of the mesh it is part of: metres,
  z up. Which way the vehicle points does not matter; the lamp's own aim decides.
- **Side lights, masthead, stern light, beacon:** `aim` is level: the ship's forward direction (stern and towing light: aft).
- **An indicator says its side:** `function="left"` or `"right"` (hazard switches both on).
- Names are the model's own, once per mesh, without ":". At most 72 lamps in one mesh.
- A brake and tail lamp in one glass = two lamps on two groups of faces.

## Its faces

| Role | What it is | Level |
| --- | --- | --- |
| `housing` | the dark rim and box | near, light |
| `reflector` | the mirror bowl behind the glass | near |
| `source` | bulb, LED or light guide | near |
| `lens` | the glass in front | near |
| `face` | all of it on one face: glass and mirror are drawn by the material | light, far |

```python
keys = [""] * len(mesh.polygons)      # "" = no lamp; that face keeps its material
keys[17] = key("dipped.L", "lens")    # "dipped.L:lens"
lamps.dress(mesh, [L, R], keys)       # materials + three face attributes (fr_lamp_o, _d, _i); the lamps on the mesh
```

- **Draw your own** bowl, bulb and glass where the body needs it, or take a ready one: `core.lamps.shape(L, "near" |
  "light" | "far")` gives points, faces and keys (498 / 34 / 2 triangles; a beacon 254 / 76 / 36). It needs a hole behind
  the glass (`L.depth` deep); on a flat body without one: `on_surface(L)` first.
- `lamps.mesh_of(name, lamp_list, level)` = a mesh of nothing but ready lamps, to hang under the body.
- Dress a mesh **after** its shape is final (joining or cutting it afterwards loses the keys).
- Leave out what is not seen: `far` needs only headlamps, tails, stops, indicators and the beacon.

## Kinds

| Road | function | Work | function | Sea | function |
| --- | --- | --- | --- | --- | --- |
| `dipped` | low | `work` | work | `masthead` | mast |
| `main` | high | `beacon` | beacon | `side_red`, `side_green` | side |
| `front_fog` | fogf | `cab` | cab | `stern` | stern |
| `daytime` | drl | | | `towing` | tow |
| `front_position`, `tail`, `plate` | pos | | | `round_red`, `round_white`, `round_green` | ram, anchor, ram |
| `side_marker`, `outline_front`, `outline_rear` | pos | | | `deck_flood` | deck |
| `indicator` | left / right | | | `search` | search |
| `stop`, `rear_fog`, `reversing` | stop, fogr, reverse | | | `window` | window |
| `reflector_white / _amber / _red`, `tape_white / _yellow / _red` | none: they shine when a light hits them | | | | |

Another function than the kind's: `Lamp(..., function="ram")` (the white one between two red ones). Another colour:
`colour=(r, g, b)`.

## Switching

```python
lamps.add(scene, root, "AUTO", seed=0.37)     # root = the vehicle's top object; everything below it is found
lamps.set_state(root, "TURN_LEFT")            # core.STATES; a ship: lamps.set_state(root, "RESTRICTED", sea=True)
lamps.set_function(root, "high", 1.0)         # one function on top: 0 off, 1 on, core.DUSK, core.DAY
lamps.set_lamp(root, "dipped.L", False)       # one lamp by hand (a broken bulb); None = back to the state
lamps.key_state(root, "BRAKING", frame=50)    # the state from a frame on, as keys
```

- **Vehicles:** OFF, AUTO, PARKED, DRIVING, BRAKING, TURN_LEFT, TURN_RIGHT, HAZARD, WORKING, REVERSING.
  **Ships:** OFF, UNDER_WAY, TOWING, RESTRICTED, NOT_COMMAND, ANCHOR, QUAY.
- "From dusk" follows Weather & time; without it, and indoors, it is day.
- `seed` 0 … 1: when indicators and beacons flash. Give each vehicle its own, or a whole queue flashes together.
- **Many at once:** `add(..., lights=False)` for each, then **one** `lamps.refresh(scene)`.
- **Real light** only for lamps that matter, near the camera, by the scene's setting Few / Normal / All. After adding,
  removing or hiding vehicles, or a new camera object: `lamps.refresh(scene)`.
- **Instances** (hundreds on a road from one point cloud): the lamps read `fr_lamp_low` … and `fr_lamp_seed` from the
  instancer's attributes first, then from the object. An instance has the lamps' own glow, no halo and no real light.
- Deleting a vehicle: delete `root` with everything below it (halo and lights hang there).
