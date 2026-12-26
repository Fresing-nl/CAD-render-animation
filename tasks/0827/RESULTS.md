# 0827 – what was measured

Test machine: Claude Code on the web, 4 cores, no graphics card. "Module" = Blender as a Python module; "app" = real Blender 5.2.3
with the app installed, simulated mouse and keys, 1600 x 900. The big model: study 0465's invented ship, 23,840 placed parts,
24,908 objects. Prototype: `tasks/0827/proto/` on the branch `claude/fervent-heisenberg-h5by4r`, never merged.

## Time per change

| | wheel 400 x 100 | truck wheel 315/80 R22.5 | pipe DN 200 | handrail 5.2 m | gears m4 24:48 |
| --- | --- | --- | --- | --- | --- |
| triangles | 9,428 | 45,984 | 25,248 | 10,284 | 6,448 |
| make, module (ms) | 52 | 153 | 98 | 63 | 227 |
| change, module (ms) | 20 | 101 | 62 | 41 | 174 |

In the app (ms; median, in brackets the worst; four runs side by side on the machine, so these are on the high side):

| | wheel | pipe | handrail | gears m5 20:50 |
| --- | --- | --- | --- | --- |
| mouse move with the part on the mouse | 0.9 (5.7) | 1.0 (4.3) | 29 (63) – the rail is made again at each move | 1.0 (145 at a size change) |
| put down | 58 | 40 | 96 | 100 |
| one step of pulling a handle | 16 (41) | 40 (72) | 52 (57) | 139 (184), 91 (102) in a quieter run |
| typed size | 17 | 32 | 28 | 83 |

In the 24,908-object ship (run alone):

| ms | wheel | pipe | gears |
| --- | --- | --- | --- |
| mouse move | 2.2 (3.3) | 5.7 (42) | 8.1 (99) |
| put down | 540 | 510 | 405 |
| one step of pulling a handle | 21 (26) | 42 (44) | 115 (128) |
| the next picture after a change | 425 | 387 | 406 |
| Make it turn | 72 | – | 1,254 (two joints, each made outside a joint batch) |

What the "next picture" is made of (same ship, a run of its own): nothing changed 209 · a lone empty moved 276 · the wheel
resized 400. The scene update alone: 64 after the empty, 188 after the wheel. So about 120 ms come on top of the floor when a
mesh changes; its cause was not looked for (frame task).

**Gears are slow** because each of their 458 faces is made by its own NumPy calls: make one tooth and copy it.

## Is it a real part?

| Question | Answer |
| --- | --- |
| On the boom of the test crane, boom raised 30° | rides along, 0.0005 mm off |
| Its joint turned 90° while it rides | 90°, 0.0005 mm off |
| A click in its own hole | "round face Ø40.0 mm": joints can be made on it as on a STEP part |
| Resized | the same objects, the joint keeps its value (90°) |
| Crane updated from revision A to B | both joints kept, the wheel still holds on to the boom and rides. (The boom's object was kept. An update that replaces the object needs a hook: `reimport` does not re-point such a hold today) |
| Copied and pasted | 2 parts, 2 joints; each copy can be resized alone (first and copy measure 400 and 300 mm) |
| Clash check, gears turning 45° in a built animation | no rows for m4 24:48 and m10 12:35 (the check counts from 0.5 mm) |
| Second gear follows | 36° gives −18° / −10.2° / −12.343°: the tooth ratio exactly |

Gear teeth compared as outlines at 40 steps over one tooth: m4 24:48 no overlap, smallest gap 0.038 mm · m2 17:60 no overlap,
0.006 mm · **m10 12:35 overlaps 0.114 mm**: under 17 teeth the tooth form has to be shifted. Not done in the prototype.

## Saving, STEP, 3D page

| | wheel | truck wheel | pipe | handrail | gears |
| --- | --- | --- | --- | --- | --- |
| the kind and its numbers (bytes) | 117 | 128 | 75 | 114 | 105 |
| the project grows by (kB, compressed) | 184 | 955 | 512 | 72 | 194 |
| STEP out (s · kB · solids) | 1.2 · 96 · 2 | 11.2 · 15,280 · 49 | 1.6 · 1,290 · 73 | 0.7 · 806 · 37 | 1.2 · 2,077 · 2 |
| read back: biggest difference in size (mm) | 0.32 | 0.22 | 0.25 | 0.03 | 0.02 |

All five on the 3D page: 3.4 s, 2,072 kB. The project opened in a Blender without the app: all 12 meshes there, with their shape.

## Not tried

Windows and a graphics card · undo step by step in the real app · handrail on a slope or round a bend · a bolt in many holes at
once · hide, looks and paint on a library part by hand · an update that replaces the part it stands on.
