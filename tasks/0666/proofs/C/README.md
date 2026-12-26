# Proofs C – how to run and what each printed (main 492a75f1c, 4-core web machine)

Run every script from the repository root.

- `c1_waterline_stale.py` – `~/venv/bin/python tasks/0666/proofs/C/c1_waterline_stale.py`
  - Printed: "case 1 part moved +40 m: … before 135.0, after Hs typed 135.0, after world.apply 135.0; … a fresh
    measure's x max 175.0"
  - Printed: "case 2 workboat hidden: outlines before 2, kept after Hs typed 2, a fresh measure 1"
- `c2_horizon_high_camera.py` – same way.
  - Printed for 60 / 120 m: band 0.000°.
  - Printed for 150 / 200 / 240 m: 0.014 / 0.158 / 0.272° ("GREY BAND").
- `c3_waves_flat_at_ship_far_camera.py` – same way.
  - Printed for camera 100 / 400 / 700 / 1500 m: wave height std 0.461 / 0.158 / 0.000 / 0.000 m.
- `c4_fine_sea_stuck_after_open.py` – real Blender:
  `xvfb-run -a ~/blender-5.2.3/blender-5.2.3-linux-x64/blender --factory-startup --python tasks/0666/proofs/C/c4_fine_sea_stuck_after_open.py`
  - Printed `running=True` after the open, 2 s later and after Cancel, and `Make can be pressed: False`.
- `c5_terrain_remove_keeps_floor_off.py` – bpy.
  - Printed: before `COLOR SHADOW` → with terrain `SKY NONE` → after Remove `SKY NONE`.
- `m1_hs_typing_25k.py [N]` – bpy, default N = 25000.
  - Printed: first build 18.48 s; Hs 2.28 s; Tp 2.50 s; Hs 2.09 s; type Baltic 22.19 s.
  - Every typed change was in place, with 0 waterline reads.
- `m2_type_change_profile.py [N] [type]` – a cProfile of one type change.
  - Main, N = 0: 9.42 s, nearly all in `_water_material`.
  - For an older version, unpack its files with
    `git archive vX fresing_render tests/test_sea_cutaway.py tests/conftest.py | tar -x -C <dir>` and set `FR_ROOT=<dir>`.
  - 0.2.412: 1.53 s · 0.2.434: 1.46 s · 0.2.462: 1.57 s · 0.2.479: 10.76 s.
- `s1_type_change_rebuilds_water.py` – bpy; `FR_ROOT` works as for m2.
  - Main printed: Baltic 7.10 s (replay refused: "node 886 is not a ShaderNodeMapRange"), Atlantic 1.49 s, North Sea
    11.09 s ("node 886 is not a ShaderNodeAttribute").
  - 0.2.462 printed: 1.33 / 1.36 / 1.13 s, no refusal.
