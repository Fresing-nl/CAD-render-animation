# Prep 0553bd – measured (10 Dec 2026)

Web machine, 4 cores, no graphics card. Model: the stress topside (`tools/make_test_stress.py`, invented, 11,542
objects after a Draft import, chains up to 7 deep). Blender 5.2.3 as a Python module unless "real app". The 100k ship
was not rebuilt here; its numbers are 0553a's (0.2.423).

## Where a click on a big level goes (`measure_select.py` → `sel_stress.json`, median ms of 5 nodes per level)

| Level (objects) | `descendants` walk | kept member list | `select_set` loop | update after (app handlers on / off) | one object only, update |
| --- | ---: | ---: | ---: | ---: | ---: |
| top (11,540) | 6.1 | 0.01 | 28.2 | 119 / 103 | 99 / 111 |
| 1 (1,560; max 3,699) | 0.8 | 0.00 | 3.7 | 109 / 105 | 107 / 111 |
| 2 (1,209) | 0.6 | 0.00 | 3.0 | 113 / 110 | 113 / 112 |
| 3 (152) | 0.5 | 0.00 | 0.5 | 113 / 111 | 107 / 112 |

- Building every node's member list at once: 38 ms (55,327 entries); the prototype builds a node's list the first time
  it is asked (`Tree.members`), kept until the tree is dropped.
- Deselecting: the loop over `context.selected_objects` 0.7–18 ms; `bpy.ops.object.select_all(DESELECT)` ~100 ms (it
  runs the update itself).

## Blender's selection floor (`measure_floor.py`, median of 7)

| Change before the update | update ms |
| --- | ---: |
| one object's selection toggled | 94.5 |
| only the active object changed | 93.3 |
| `select_set` to the value it already has | 87.2 |
| nothing | 0.0 |
| half the parts hidden (disabled in viewports), one toggled | 54.9 |
| half hidden, only the active changed | 57.3 |

`select_all(SELECT)` + update: 101 + 0 ms; a plain `select_set` loop over all 11,540 + update: 14 + 92 ms.

## The click's undo step (`measure_undo.py`, real app under xvfb, factory settings)

`ed.undo_push` after one object toggled: **49.5 ms**; after 3,700 toggled: **57.7 ms** (11,542 objects).

## The prototype's click (`measure_click.py`, `pick.click` own work, median / max ms of 10 parts × 2 rounds)

| Level | first round | second round (lists kept) | objects selected (max) |
| --- | ---: | ---: | ---: |
| Part | 2.0 / 57.7* | 1.9 / 2.2 | 1 |
| 1 | 10.4 / 15.9 | 10.4 / 15.6 | 3,699 |
| Top | 37.5 / 43.5 | 38.1 / 44.1 | 11,540 |

\* the first click after the load builds the part tree (41 ms).

## 100k ship (0553a, 101,782 objects, for scale)

Ray 1.7 ms (first ray after a load 0.85 s: the box index); click part / level 1 / top 78 / 100 / 361 ms; Blender's
update ~960 ms; `descendants` of the top 270 ms; selecting all object by object 0.4 s.

## The header (`header_shot.py`, real app, prototype on `prep/0553bd-click-pick`)

`header_2560.png`, `header_1600.png`: the main 3D view's header with the row and the breadcrumb of the deepest part at
level 2 (see DESIGN.md §1.6). 2560 px: the row + all 7 crumbs fit. 1600 px: one crumb folded into "…", the last
crumb (the part) cut off at the right edge – the width guess is too small.
