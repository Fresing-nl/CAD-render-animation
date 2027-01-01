# MANOEUVRES-API – ready manoeuvres of a vessel (0843c)

Core `core/manoeuvres.py` (no Blender), scene `blender/manoeuvres.py`, tow `blender/vessel_tow.py`, buttons `blender/ops_manoeuvres.py`.

**A ready manoeuvre is ordinary pieces at the end of her drive**: path pieces, spins and waits. Nothing new is stored but two entries in
`extra`: a wait's `against` (`{"how": "side" | "bow", "at": [x, y], "heading", "out"}`: she lies against something there) and a drive's `tow`
(`{"uid": the towed vessel, "line": metres}`).

| Call (`blender/manoeuvres.py`) | Does |
| --- | --- |
| `alongside(scene, ob, p, normal, seconds)` | comes alongside the face at `p`; a click on a quay's top (`normal` up) means its side towards her |
| `push_on(scene, ob, p, normal, seconds)` | her bow against the face or pile at `p` |
| `turn(scene, ob, angle)`, `hold(scene, ob, seconds)` | on the spot (rad, + = to port); a hold after a berth makes that wait longer |
| `tow(scene, ob, other, line)` | takes a model in tow; `line` 0 = as far as it lies behind her |
| `in_the_way(scene, item)` | names of what her line runs through |
| `Reach(scene, ob).middle_off(p, out, heading, half)` | how far her middle is from a face when her skin touches it |

All return the row of `scene.fresing.drives`, or raise `ValueError` in words. `ob` is any part of her; a model becomes a vessel by itself.

| Core | For |
| --- | --- |
| `Berth(x, y, heading, out)` | her pivot's place against a face; `out` = the way the face looks |
| `away(drive, model, room)`, `go_on(drive, points, model)` | clear of what she lies against, before anything else |
| `lie_against`, `cut` | registered in `drive_plan.WAITS` / `CUTS`: the last metre to the face is a soft curve, not steered |
| `pushing(drive, track)`, `held_bow`, `bow_to_motion` | how much her bow is held (0 … 1), used by `vessel_sail._values` |
| `tow(hitch, fps, start, length, line, flow)` | the towed one's way from where the tug's stern goes |

- **Dots of pieces without a path:** `("turn", piece, 0)` at her bow, `("stand", piece, 0)` at her place (`drive.OWN_DOTS`, `drive_dots`).
- **Not in it:** two tugs on one barge, a tug alongside a barge, mooring lines, the barge's weight in the tug's engine, the tow line in the 3D
  web page.
