# SEA-API – ships in the drive tool, in the app (0843b → 0843c)

Module `blender/drive_sea.py`; the ship herself: `VESSEL-API.md`; paths, takes and the step: `tasks/0846/APP-API.md`.

**What a ready manoeuvre has to make: a drive.** Pieces on an item of `scene.fresing.drives` (kind "vessel", preset = the kind's name)
and a Drive step for it. Way, propellers, streams, wake and everything on board follow; no keys of your own.

```python
item = drive.add(scene, model_root, [(x, y), …], kind="vessel", preset="Harbour tug")   # places in the world, m; makes her a vessel
item.speed = 4.0                          # m/s
drive.add_step(scene, item)               # one step on the time line
```

| Ask | For |
| --- | --- |
| `vessel_of(scene, ob)` / `ship_of(scene, item)` | the vessel of the list an object / a drive belongs to |
| `make(scene, ob, preset)` | a model becomes a vessel (True: it was none). `ValueError` in words |
| `model(item, drive)` | her `drive_vessel.Vessel` at her own length (through `drive.model_of(item)`) |
| `Water(scene)` | the sea as the drive core's surface: level, current, wind |
| `steps(scene, sh)`, `driven(sh)`, `trip(scene, sh)` | her Drive steps in the film; her whole way (`Way`: `parts`, `track`) |
| `carrier(scene)` | the vessel that has the one wake and the one set of streams |
| `commands(...)` | what her propellers do per frame, for `vessel_work` |
| `Afloat`, `start` | live: moves the empties of her rig, `home()` puts all back |

- **Place** = her pivot, 3/8 of her length from the bow; `vessel_sail.start_of(scene, sh)` is where it is now. A path that begins on her hull
  begins at that place.
- **Hooks in `blender/drive.py`:** `PROBLEMS`, `CARRIED` (kinds whose object is not keyed: something else carries it), `BEFORE` (called
  before a drive is made or taken: its own undo step), `SPEEDS` may be a function.
- **Several steps are one voyage** in the order of the film. Between two steps she lies at the end of the first.
- **Still open for 0843c:** holding against a quay or a turbine (the core knows no contact), a barge under tow (no engine: refused in
  words), two ships with a wake each.
- She must be at sea: `drive_sea.at_sea(scene)`; without it "Vessel" is not in the menu and `problem` says why.
