# 0904g – bridges, tunnels, walls … on tracks: the hand-over

**Saved** (in the net's text, `rail_net.Work`): `id, kind, on` (track), `a, b` (metres along it), `side, look, deck, span, name`. Nothing else. The tracks that run
beside it (≤ 6.5 m, ≤ 0.6 m higher or lower) are found again every time.

**Kinds** (`core/rail_work_kinds.KINDS`, one row each: name, sentence, group, looks, usual span, decks, least length): concrete, girder, truss · tunnel · wall, bank ·
pit, stands · craneway. A new kind = a row, a shape in one of the shape files, a picture (`tools/make_rail_work_pictures.py <kind> --out fresing_render/data/rail_works`).

**Where it lies** – `core/rail_works.py`: `sites(w, step)` one `Site` per work (`at(u)` middle, ahead, left; `lane_offsets`, `left`, `right`, `beam`, `under`, `crown`) ·
`gaps(w)` stretches where the track touches no ground · `bare(w)` stretches without sleepers · `extent(…)` the length a click gives · `clear(…)` refuses two in one
place · `supports(site, busy)` piers · `headroom(site, unders)` how much too low · `carry(old, net)` works keep their place in the world when tracks change.

**Drawing** – `core/rail_work_shapes.build(site, ground, unders) -> Mesh`; `Mesh.data()` = arrays (co, counts, loops, mat, at, low). `blender/rail_works.py` makes one
object per work, cuts pit holes into the floors, `mouth_faces` go to `maker_roads.holes`.

**Changing** – `blender/maker_rail_works.py`: `add(scene, kind, track, metre, stretch=None, lift=True, **choices)`, `change(scene, id, **settings)`,
`problems(scene, id)`, `doors(scene, track)`, `example(scene)`; remove with `maker_rails.remove(scene, id)`. A refusal is a `RailError` with a sentence.

**For later tasks:** a road over a track; a bridge that lifts or turns (a joint on the works' object); a crane on the craneway (its rails' middle is `Site.at`).

## Since 0904i

**Saved, new:** `mouth, mouth2` (how a tunnel begins and ends), `stuff` ("few" · "" · "many"), `care` ("" = as the track · fresh · used · old), `clean` (no paint by others).
All empty = as before. **Kinds:** a file each in `core/rail_bridge_kinds/` (17) and `core/rail_tunnel_kinds/` (8), found by themselves; a new one also needs its picture.
**`K.add(scene, "fits", track, metre)`** lets the app choose (`core/rail_work_fits.py`) and says why. **Refused:** `rail_works.cannot(site, busy, hard=True)` gives the sentence; `add` and `change`
raise it as a `RailError`. **Lift and swing bridge** are drawn closed and have no joint yet: a later task gives them one (one mesh per work today: the leaf, drawn by `_leaf` in `lift.py`, has to become an object of its own).
**Overhead line:** `rail_wire.Overhead(worked, wire, rests=…)`, `core/rail_wire_fixed.py`.
