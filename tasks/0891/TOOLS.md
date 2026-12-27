# What machines carry in front, and their loads (task 0891h) – for 0891c – g, i, j

All in `core/vehicles/machine_tools/` (one file per family) and `core/vehicles/goods.py` (loads). Add a tool to a machine by naming it in its `has["tool"]`; whether it fits (size class, weight, height) is worked out.

| File | Tools |
|---|---|
| `forks.py` | `forks` (length .80 – 2.40, distance, guard, sleeves, load) · `forks_move` (`to_spread`) · `forks_turn` (`to_turn`) |
| `clamps.py` | `clamp_bale` (`to_open`, m) · `clamp_roll` (`to_turn`, `to_open`) · `clamp_drum` · `coil_ram` · `bale_spikes` · `pipe_grab` (`to_open`) |
| `jibs.py` | `hook` · `jib` (`to_out`) · `winch` (`to_down`) |
| `basket.py` | `basket` (`tool_turns` → `to_round`) |
| `buckets.py` | `bucket` (`tool_kind` earth / light / rock / open → `to_jaw`; teeth, wear, fill) · `digging` · `ditch` (`to_tilt_side`) · `sorting` |
| `digger_tools.py` | `hammer` · `auger`, `magnet` (`to_turn`) · `compactor` · `shears`, `grab_sort`, `grab_timber`, `grab_clam`, `grab_peel` (`to_turn`, `to_open`) |
| `containers.py` | `container_frame` (`to_long`: 20 – 45 ft) |
| `road.py` | `broom` · `plough` (`to_swing`, `to_float` = its frame slides down the last bit to the ground) |
| `couplers.py` | `quick` (carriage and boom) · `hitch` (digger) |

- **0891c, d, e:** side shift is 0891a's own move of the mast (`to_side`); the positioner is `forks_move`. A reach stacker can carry `container_frame` as it is.
- **A digger's tool needs:** the arm's nodes `stick` and its head `pins`; the oil hoses run from `stick` (`digger_tools.fed`).
- **How it is carried:** `Tool.carried` = `"level"` (forks, clamps, hooks, basket), `"ground"` (broom, plough), `""` = as the arm rests. On an arm that has `tip`; `"ground"` also lowers a mast. `machine_space.lifted` raises an arm whose tool would stand in the ground or in the machine, when the user set nothing himself.
- **A tool with several pieces:** `_kit.pieces(...)` + `_kit.put(...)`; every piece is drawn from its `sizes` only, so equal ones are one mesh on every machine.
- **Loads:** `goods.GOODS` (16 ordinary loads and 3 containers; size, mass, pockets, distance of the forks). `goods.make(id, v)` draws one at 0 = its lower rear edge – for truck beds too (0884k). A load is a picture: its mass only decides which size classes are offered.
- **The user's own part on the forks:** `blender/machine_loads.py` `put_on(scene, machine, thing)`, `again(scene, machine)` after a change of the machine, `take_off`. Sets the forks into the part's pockets (or half its width), the carriage against it, and it rides along – on a machine in parts with its forks. **No button yet:** 0891j's page gives it one (undo step, guide, PC-check line and tour stop with it).
- **Tests:** `tests/test_machine_tools.py` (every tool on every machine: overlaps, both ends, every option, triangles), `tests/test_machine_loads.py`. **Pictures:** `tools/tool_sheet.py`.
