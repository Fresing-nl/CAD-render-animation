# Prep 0553c – measured numbers

Web machine, 4 cores, no graphics card; Blender 5.2.3 as a Python module (`measure_list.py`) and the real app under xvfb
(`ui_proto_list.py`); app `main` 0.2.470 + the prototype on `prep/0553c-pick-from-list`. Models: the test crane
(draft, 27 objects) and the stress topside (`tools/make_test_stress.py`, Normal, 11,542 objects) – both invented.
The 100k ship was not made in this prep (0465's generator on another branch, ~1 h): its numbers below are 0553a's or
scaled, marked so.

## Opening the list (24 openings on stress: 8 deep parts × rays from +x, +y, above, 3 m out)

| ms (median / max) | crane | stress, index kept (prototype) | stress, index dropped at every update (as `main`) |
| --- | ---: | ---: | ---: |
| every part on the ray, front to back (`along_ray`) | 0.2–0.5 | **0.70 / 3.8** | 53 / 57 (the index made again 23 times of 24) |
| rows (chain, owners of the parts behind) | 0.1–0.3 | 1.2 / 2.1 | 1.2 |
| Blender's update after the last pick (paid by the redraw in the app, not the list) | – | 82 / 100 | 97 / 111 |
| the study's "N below" counts per opening (not built) | – | 4.6 / 6.8 | (100k ship: 1,109 – study) |
| one count of every node per tree (not built) | – | 33 once | (~300 at 100k, scaled) |

Parts behind found: median 3, max 8 (the cap). Real app, crane: opening 0.2–0.5 ms ray + 0.15–0.23 ms rows.

## Hovering a row (0476a's `part_show.show`, look Tint + edges, first time per mesh)

| row | parts (median / max) | ms (median / max) |
| --- | ---: | ---: |
| top ("the whole model") | – | 0 (nothing shown) |
| level 1 | 1,002 / 3,604 | 80 / 478 |
| level 2 | 286 / 1,282 | 22 / 103 |
| level 3 | 111 / 1,166 | 10 / 57 |
| level 4–5 | 8–81 | 2–7 |
| the part | 1 | 2.3 / 2.8 |
| a part behind | 1 | 1.2 / 2.2 |

The same deck again (meshes cached): Mezzanine 3,604 parts 300 → 170 ms; Cellar 3,006 parts 460 → 220–240 ms. Tint only
(no edges): 147 / 240 ms first, 117 / 190 again – not much cheaper. The row's members from the cached tree: 1–3 ms (0553d's
kept member lists make it ~0). The whole model shown: 989 ms (the reason the top row shows nothing).

## Picking a row (`pick.select_level`, today's body – 0553d changes it)

| row | objects selected | ms (median / max) |
| --- | ---: | ---: |
| level 1 | 1,058 / 3,699 | 4.2 / 59 |
| a part behind | 1 | 3.0 / 6.3 |

## What a selection change tells the depsgraph handler (Blender 5.2.3, stress)

| change | OBJECT | SCENE | MESH | COLLECTION | updates listed (flags) |
| --- | --- | --- | --- | --- | --- |
| select one / many, active object | yes | **yes** | no | no | 1 (none) |
| move an object | yes | **no** | no | no | 1 (transform) |
| hide an object | yes | yes | yes | **yes** | 11,547 (shading) |
| custom property set | – | – | – | – | 0 (no update) |

So "SCENE updated, no MESH, no COLLECTION" + the app's own mark (`hover.expect_selection`) = only the selection changed.
The prototype reads no `depsgraph.updates` (task 0475's crash; `test_hover_boxes.py` guards it).

## Real app (crane, xvfb, simulated events) – `ui_proto_list.log`

16 / 16 checks, run twice: Alt+click opens the list (levels TEST.CRANE › BOOM.ASM › BOOM.LUFF.PIN; behind BOOM,
HYDRAULIC CYLINDER.ROD – the same order as the stepped ray); the selection unchanged on opening; resting on level 1
shows "BOOM.ASM · 3 parts", on a part behind "BOOM · 1 part", nothing selected; a click on the part behind selects it
alone (active); Esc and a click outside close it and change nothing; a click on level 1 selects BOOM.ASM's 4 objects with
the pin active; a plain click right after does not make the ray index again (1 build, 3 kept). One earlier run failed
"resting on a part behind" with a 0.5 s wait after the move (the dwell timer under xvfb) – 1 s waits since.

Existing tests with the prototype: `test_click_pick.py`, `test_hover.py`, `test_hover_boxes.py`,
`test_hover_ray_ties.py`, `test_pick_list.py` – 59 passed.
