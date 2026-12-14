# Proofs A (task 0666, workshop maker)

Run each from the repository root with the venv's Blender module: `~/venv/bin/python tasks/0666/proofs/A/<script>.py
[args]`. `_common.py` registers the add-on and gives an empty scene with the example workshop. Times are on the 4-core
web machine.

| Script | Finding | What it printed |
| --- | --- | --- |
| `user_edits_lost_on_change.py` | 7, 8, 9 | user's material on 27 → 0 faces after a corner move; hide kept; a hand-moved wall still 3.000 m off after Rebuild all; a Shift+D copy left at x 40.17 while the original went to 41.18, the same after Rebuild all |
| `client_view_page_fields.py` | 10 | lock on: eaves 9.0 → 12.0, corner A → (-5.0, 0.0), Detail SHELL (13 parts), text changed, plan opacity set; `ws_rebuild.poll()` False |
| `fuzz_rebuild_in_place.py [seed] [steps]` | fine | seeds 1–4, 150–200 steps: 0 refused, 0 not as fresh |
| `edge_inputs.py` | fine, 1 | 22 cases, none raised; plain problem sentences |
| `column_section_typed.py` | 1, 2 | HEB 300 / IPE 300 / hea 300 / HEA 1000 / HEA300 drawn as HEA 300 with no problem line (HEA300 lands on HEA 300 only because that is the size table's section at 9 m); light width field still 8.0 |
| `dxf_block_bomb.py` | 3 | 252 bytes → 44,100 segments in 0.1 s; 363 bytes → 39,690,000 in 25.4 s |
| `plan_snap_per_move.py [N]` | 4 | 100,000 lines: load 2.1 s; snap per move 73 ms; floor_lines 102–179 ms; Draw walls hover 4.8 ms |
| `plan_typed_place.py [N]` | 5, 6 | plan X +5: lines 5.00 m, corner 0.00 m; Turn: corner 0.00 m; 25k: Fade 142 ms, X 141 ms, eaves 219 ms |
| `measure_big_scene.py [N]` | 11, table | the 25k column of the Measurements table |
| `profile_make_remove.py [N]` | 11 | 25k: make 5.1 s (joints._update 1.4 s), remove 17.6 s (15.8 s in 10 joints._update); 0: 1.1 s / 0.17 s; one objects.remove 0.010 s, batch_remove of 30 0.074 s |
| `measure_door_remove.py [N]` | 11 | 0: 0.061 / 0.055 / 0.111 s; 25k: 2.899 / 5.941 / 9.862 s |
| `measure_slot_append.py [N]` | (ruled out) | 22 slot appends 0.000 s at 0 and 25k |
| `measure_write_mesh.py [N]` | fine | one wall rewritten 0.3 ms (0) / 0.4 ms (25k) |
