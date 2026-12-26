# 0666 – the worker's own proofs (W)

Blender 5.2.3 as a Python module (`~/venv/bin/python`), the 4-core web machine, 13 Dec 2026 – while the three reviewer
agents also ran (so every time here is on the high side; 0620a measured its corner move at 0.21–0.22 s / 25k alone).

| Script | What | Printed |
| --- | --- | --- |
| `big_scene_workshop.py 25000` | each Workshop-page change + one view-layer update, 25,000 other objects | below |
| `big_scene_workshop.py 100000` | the same with 100,000 | below |
| `big_scene_profile.py 100000` | Blender's floors at 100k, cProfile of corner move / add door / remove door | below |

Seconds per click (3 tries each), example workshop of `core/workshop.example` (2 rooms, 15 openings, 7 doors):

| Change | 25k objects | 100k objects |
| --- | --- | --- |
| Make (new_from) with the 7 doors | 6.3 | 19.2 |
| Move a corner | 0.40–0.43 | 1.57–1.73 |
| Room eaves typed on the page | 0.40–0.43 | 1.43–1.57 |
| Move a corner of a wall that has a door | 0.41–0.49 | 1.65–1.74 |
| Add a column (first / later) | 1.6 / 0.22 | 7.4 / 1.1–1.3 |
| **Add a door** (a new door + joint) | 1.9–2.0 | 7.8–8.2 |
| **Remove a door** | **3.1–3.3** | **12.7–13.0** (14.7 under cProfile) |
| "Open the doors" lead motion refreshed | 0.19 | 0.83 |
| Lead slider step, doors moving | 0.07–0.10 | 0.31–0.36 |
| Detail Shell ↔ Full | 2.2–2.4 | 8.5–9.8 |

Blender's floors at 100k on the same run: an update after one mesh edit 0.96 s; after one object linked or removed
(relations change) 6.6–6.7 s; a scene custom property 0.0 s.

Reading: a corner move or a page field is the mesh-edit floor plus ~0.1 s of the app's work (cProfile: `move_corner`
0.10 s) – fine. Adding a door is one relations change (`joints._batch`'s update, 7.0 s) – the floor. **Removing a door
is two**: `maker_doors.remove` (`blender/maker_doors.py:524`) calls `joints.remove` per joint, whose last line
`refresh_couplings(scene)` (`blender/joints.py:1778` → `:850` `_update`) rewrites every joint's driver in the project and
updates the whole scene (6.9 s), then the change's own update comes on top (another ~7 s). A double door has two joints:
three relations updates (reading).
