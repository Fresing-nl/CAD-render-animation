# Study 0911 – the prototype (never merged)

The findings are in `tasks/0911-study-assets-in-a-game.md` on `main`. Needs worktrees beside it: `~/w/fork` (origin/claude/magical-davinci-veqamn,
the forklifts of 0891c), `~/w/all` (origin/claude/blissful-sagan-1mh2iq, 0915: all finished vehicle tasks together) and `~/w/boats` (origin/claude/magical-babbage-lc2arj, 0892e).
Set `OPENBLAS_NUM_THREADS=1`. `make_truck.py` is round 1's (from 0884's branch); round 2 uses `make_vehicles.py`.

| Step | Command (`~/venv/bin/python`, `<A>` = the assets folder) |
| --- | --- |
| forklift + its machine file + the app's places | `make_forklift.py <A> light`, `make_forklift.py <A> near` |
| truck, trailer, traffic | `make_truck.py <A>` |
| trucks, trailers, van, bus: near, light, traffic levels, what opens | `make_vehicles.py <A> [names]` |
| boats with their cranes, hull numbers | `make_boats.py <A> [names]` |
| four seas of the app as rows of numbers | `make_sea.py <A>` |
| the configurator's parts and rules (~5 min, longer the first time; proves itself against the app) | `make_kit.py <A>` |
| lighter trees and bushes into a finished map | `lighter_trees.py <A>/village` |
| the hall, the crane film, the hoses (the app's own web export) | `make_blender.py hall <W>` · `crane` · `hoses`, then `unpack.py <W>/hall.glb <A>/hall.glb` |
| maps | `make_map.py village 700 <A>/village 86,-56,0` · `town 1000` · `country 2000` |
| ground pictures | copy `fresing_render/data/ground/{grass,gravel,sand,asphalt,concrete,rock,mud,snow}{,_relief}.webp` to `<A>/ground` |
| run (Godot 4.8) | `godot --path game -- --assets=<A> --map=village` + `--check` (joints against the app) · `--play --` with `--fixed-fps 60` (drives by itself) · `--shots=<folder>` · `--measure=4` |
| the Windows folder | `pack_windows.sh <A> <export templates .tpz> <godot> <out>` |

Round 2: `--map=sea` (sails; `--check` = water, cranes, rolling, a lift from quay to deck; `--measure`, `--shots`) · `--ride` = springs, king pin, what opens against the app · `--keys` =
presses the keys itself (both with `--fixed-fps 60`) · `--peek=<folder>` = one picture with the help on it. Scripts: `ride.gd` (springs, trailer, doors), `boat.gd` (hull, crane, load), `sea.gd` (water, quay).
**Guessed for the trial:** tonnes, height of the middle of weight and bounces a second of the road vehicles (`make_vehicles.py`): the app does not have them yet.

Round 3: wheels with their own weight that leave the road (`ride.gd`; `--ride [--only=truck,bus]`: humps and a crest at 20 / 50 / 80 km/h, falls at 9.81 m/s2), boats checked **as drawn** against the
water (`--map=sea --check`; `--marks --shots=<folder>` = balls where the program says the water is), traffic that brakes, turns off and gives way (`--traffic`), and the configurator: `make_kit.py`
asks the app for thousands of variants and keeps each part with the choices it depends on (`kit.json`, `kit.bin`), `kit.gd` puts them together, `garage.gd` is the panel (B, N, M). `--kit` = checks,
`--garage=<folder>` = pictures of nine random vehicles, `--inspect=<folder>` = every vehicle from close by. After a new `class_name`: `godot --headless --path game --import` once.
