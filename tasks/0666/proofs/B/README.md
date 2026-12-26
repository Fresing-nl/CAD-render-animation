# Proofs B – how to run, what printed

All are run from the repository root with `~/venv/bin/python <script>` (bpy module unless "plain Python"). Outputs are
in `<name>_out.txt`.

- `p1_door_geometry.py` (plain Python) – (a) the leaf at its swing limit vs the wall's solid: 0 mm up to 170°, 90 mm
  deep / 844 mm long at 180°; (b) a sliding gate that the check passes: gate +0.299 m, rail +0.349 m past the corner
  wall.
- `p2_render_cost.py --sets hall --cams out,corner,in --res 480 --samples 32 --n 3` – looks vs plain, CPU s;
  `p2_out.txt` (loaded: 1.28 / 1.32 / 1.29), `p2_out_hall_corner_idle.txt` 1.23, `p2_out_hall_in_idle.txt` 1.20,
  `p2_out_metal.txt` 1.23.
- `p3_doors_bpy.py` – A weather: doors stay 'used'; B joint values kept; C limits follow; D Hinges Left + Other side →
  hinge on the right from inside.
- `p4_big_scene.py [25000]` – the actions at 0 / 25k extra objects (table in `p4_out.txt`).
- `p5_profile_swing.py swing|look|weather` – cProfile at 25k (Python side ≤ 0.04 s for swing; weather 0.88 s making
  materials).
- `p6_hall_floor_big.py` – Floor Used↔Clean: 0.13 s vs 3.3–3.7 s at 25k. `p7_profile_floor.py` – 1.95 s in
  `_model_box`.
- `p8_wear_under_machine.py` (plain Python) – wear-map traffic at room_middle: 0.66, 100 % on a truck lane.
- `p9_joint_name_on_kind_change.py` – Kind change renames the joint; an animation step loses it.
- `p10_two_scenes.py` – scene 2 gets 0 of 7 doors.
- `p11_old_project_doors.py` – old workshop: 5 doors lost after one change.
- `p12_curved_wall.py` – curved wall: told in the problems line; door stays where the wall was (not a finding).

Note: CPU-time ratios measured while other sessions load the machine came out ~0.05–0.1 higher than on an idle machine
(hall corner 1.32 under load, 1.23 idle).
