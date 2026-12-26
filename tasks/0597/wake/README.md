# Study 0597, piece W – the wake round 2 (prototype)

Nothing here changes the app: the scripts patch the app's water material at run time. `<work>` is a scratch folder
(the projects, maps, lossless renders and clip frames are made there). Always the venv's Python
(`~/venv/bin/python`); while other work runs on the machine pin it (`taskset -c 2,3 …`; the finals ran on
`taskset -c 1-3` with 3 threads).

| Script | What it does |
| --- | --- |
| `wake2.py` | The reference in plain NumPy: tracks (`sail`), the passage map (`passage_map`, `exact` = brute force), every field as a function of (d, age, U, xs) – foam, bubbles, slick, arms, Kelvin / fast V, churn, trough and rooster tail – and all constants. |
| `shader2.py` | The same in shader nodes: the map as EXR, the map read, the fields, and `water_shader` = the app's water shader with round 2's hooks; `install(scene, cfg)` rebuilds the sea's material with it (`None` = as the app makes it). |
| `scene2.py` | Scenes: open a project, the app's sea / weather / Ahead as a user would set them, `Ship` = the model on one empty that follows a track, cameras, Cycles on the processor. |
| `scenarios.py` | The sails shown: straight, the turn with a stop (a longer lead for the finals), a circle that crosses itself. |
| `make_ship.py <work>/ship` | The public demo ship (her deck crane, no equipment) as a project: the app's own demo stages model, looks, marks, joints, surroundings (~1 min). |
| `make_boat.py <work>/boat rib\|crew` | Two invented fast boats (a 9 m RIB-like, a 24 m crew-boat-like) written as STEP and imported by the app (~5 s each). |
| `fast.py <work> rib\|crew today\|round2 [tag] [views]` | The fast boat's scene and trial renders: today and round 2 at 20 kn (the app's limit; `W_FAST_KNOTS=25` for round 2 at 25 kn): narrow V, trim, trough + rooster tail, also as real shape in the sea's own mesh – `trough_modifier`. |
| `trial.py <work> today\|today_moving\|round2 [tag] [views] [straight\|turn:<s>]` | Small trial renders of the ship (640 x 360, 12 samples, 2 threads) into `trials/`. |
| `render_final.py <work> [--scale …] [--only …] [--moire]` | Every final picture (today + round 2: JPEG + a 100 % crop PNG into `img/`) and the clip `img/turn.mp4` with its poster frame, from scratch; times, cameras, samples into `results/renders_final.json`. `--moire` = the one test of the fine lines near the camera. See its docstring for a small trial run. |
| `diagrams.py` | The three diagrams into `img/` (passage map, lifetimes, wake angle against Froude number). |
| `measure.py <work> [map] [frames] [mesh]` | The numbers: map time / size / precision (`results/map.json`), frame-change time and node counts today against round 2 (`results/frames.json`), the sea's mesh beside a boat (`results/fast_mesh.json`). |
| `test_wake2.py` | pytest (13 tests, ~10 s): the map against brute force (a turn, a bend, a stop, a crossing, the picture's edge), the fields' numbers, and Cycles renders that prove the nodes compute what `wake2.py` computes, point by point (ship and RIB) and read the map as `PassageMap.read` does. |

`NOTES.md`: the final pictures one by one, the constants and where each comes from, what did not work, what a build
task must decide, what the 3D web page needs. `img/`: the final pictures (`today_*` / `round2_*`, `crop_*`), the clip
and the diagrams. `trials/`: the small pictures looked at while developing. `results/`: the measured numbers
(`renders_final.json` = the finals and the clip; `moire.json` = the test of the fine lines; `renders_trial.json` =
phase 1's small runs).
