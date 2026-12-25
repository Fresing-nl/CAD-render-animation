# Study 0911 – the prototype (never merged)

The findings are in `tasks/0911-study-assets-in-a-game.md` on `main`. Needs two worktrees beside it: `~/w/fork` (origin/claude/blissful-goodall-75q6rt, the diesel
forklift of 0891b) and `~/w/truck` (origin/claude/fervent-thompson-zylgo7, the trucks and trailers of 0884). Set `OPENBLAS_NUM_THREADS=1` (without it NumPy's threads fight: 8 min for 15 s).

| Step | Command (`~/venv/bin/python`, `<A>` = the assets folder) |
| --- | --- |
| forklift + its machine file + the app's places | `make_forklift.py <A> light`, `make_forklift.py <A> near` |
| truck, trailer, traffic | `make_truck.py <A>` |
| the hall, the crane film, the hoses (the app's own web export) | `make_blender.py hall <W>` · `crane` · `hoses`, then `unpack.py <W>/hall.glb <A>/hall.glb` |
| maps | `make_map.py village 700 <A>/village 86,-56,0` · `town 1000` · `country 2000` |
| ground pictures | copy `fresing_render/data/ground/{grass,gravel,sand,asphalt,concrete,rock,mud,snow}{,_relief}.webp` to `<A>/ground` |
| run (Godot 4.8) | `godot --path game -- --assets=<A> --map=village` + `--check` (joints against the app) · `--play --` with `--fixed-fps 60` (drives by itself) · `--shots=<folder>` · `--measure=4` |
| the Windows folder | `pack_windows.sh <A> <export templates .tpz> <godot> <out>` |
