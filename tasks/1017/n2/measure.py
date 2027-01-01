"""1017n2. Repeat the ten cab combinations and the full mesh comparisons."""
import sys
from pathlib import Path
from collections import Counter

import bpy  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from fresing_render.core.vehicles import cab_room as room, kit, spec, truck_frame
from fresing_render.core import build_check

CASES = (
    ("long_square", "high", "left", "roof_felt locker_flap bed_fixed upper_fold table_slide cold_drawer"),
    ("long_square", "high", "right", "roof_tray locker_pair bed_waist upper_sling curtain_wings table_board"),
    ("long_square", "sleeper", "left", "roof_button bed_slide locker_drawer table_bridge"),
    ("long_square", "high", "left", "roof_roll bed_split locker_curve curtain_pair table_fold"),
    ("long_square", "high", "right", "roof_button bed_lift locker_shutter table_swing"),
    ("long_square", "sleeper", "right", "roof_audio bed_infill locker_open curtain_wings"),
    ("long_round", "extra_high", "left", "roof_felt upper_shelf curtain_band"),
    ("long_square", "high", "left", "roof_tray table_dinette locker_pair"),
    ("long_square", "high", "right", "roof_roll cold_twin curtain_wings locker_open"),
    ("long_round", "high", "left", "roof_button locker_wardrobe table_slide curtain_wings"),
)


def setup(case):
    kind, size, hand, ids = case
    choices = {room.SHELF.get("inner", k).slot: k for k in ids.split()}
    return room.room(kind, size, hand), choices


def sizes():
    """Sheet numbers available with the standard fittings left in place."""
    from fresing_render.core.vehicles import cab_kit
    from fresing_render.core.vehicles.cab_inside._furniture import Furniture
    groups = ("roof", "bed", "upper", "locker", "curtain", "table", "cold")
    modules = [m for m in room.SHELF.list("inner") if isinstance(m, Furniture)]
    for cab in cab_kit.cabs().values():
        for size in cab.sizes:
            rooms = [room.room(cab.id, size.id, hand) for hand in ("left", "right")]
            columns = []
            for group in groups:
                offered = []
                items = [m for m in modules if m.id.startswith(group+"_")]
                for index, m in enumerate(items, 1):
                    left, right = [not room.filled(r, {m.slot: m.id})[1] for r in rooms]
                    assert left == right
                    if left:
                        offered.append(str(index))
                columns.append("All" if len(offered) == len(items) else " ".join(offered) or "–")
            print("|", cab.id, size.id, "|", " | ".join(columns), "|", flush=True)


def limits():
    from fresing_render.core.vehicles import cab_kit
    from fresing_render.core.vehicles.cab_inside._furniture import Furniture
    totals = []
    counts = {}

    def add(st):
        m, p = st.part, st.place
        key = m.id, st.v.key()
        if key not in counts:
            counts[key] = kit.triangles(m.make(st.v.at("full", True)).parts)
        assert counts[key] <= 45000
        tag = p.slot, p.on
        peak[tag] = max(peak.get(tag, 0), counts[key]*(2 if p.pair else 1))

    for cab in cab_kit.cabs().values():
        for size in cab.sizes:
            for hand in ("left", "right"):
                r = room.room(cab.id, size.id, hand)
                peak = {}
                for style in room.STYLES:
                    for st in room.filled(r, style=style)[0]:
                        add(st)
                for m in room.SHELF.list("inner"):
                    if not isinstance(m, Furniture):
                        continue
                    stands, no = room.filled(r, {m.slot: m.id})
                    if not no:
                        for st in stands:
                            add(st)
                inside = sum(value for (slot, _), value in peak.items() if slot in room.INSIDE)
                behind = sum(peak.values())-inside
                print(cab.id, size.id, hand, inside, behind, flush=True)
                assert inside <= 350000 and behind <= 250000
                totals.append((inside, behind))
    print("Maximum", *map(max, zip(*totals)))


def pairs(kind, size):
    """Compare the surfaces of two selected parts in their shared places."""
    from itertools import combinations, product
    import numpy as np
    from mathutils.bvhtree import BVHTree
    from fresing_render.core.vehicles import parts
    from fresing_render.core.vehicles.cab_inside._furniture import Furniture

    cache = {}

    def views(st):
        key = st.part.id, st.v.key(), st.place.at
        if key not in cache:
            model = st.part.make(st.v.at("full", True))
            cache[key] = []
            for share in (0., .5, 1.) if model.doors else (0.,):
                ps = parts.opened(model.parts, model.doors, dict.fromkeys(model.doors, share))
                mesh = kit.join(ps)
                tree = BVHTree.FromPolygons(mesh.V+st.place.at, mesh.T, all_triangles=True)
                cache[key].append((tree, ps, np.cumsum([len(p.T) for p in ps])))
        return cache[key]

    r = room.room(kind, size)
    count = 0
    for a, b in combinations((m for m in room.SHELF.list("inner") if isinstance(m, Furniture)), 2):
        if a.slot == b.slot:
            continue
        sts, no = room.filled(r, {a.slot: a.id, b.slot: b.id})
        if no:
            continue
        count += 1
        left, right = (next(s for s in sts if s.part.id == m.id) for m in (a, b))
        for (u, ps, end), (v, qs, stop) in product(views(left), views(right)):
            for i, j in u.overlap(v):
                p = ps[np.searchsorted(end, i, side="right")]
                q = qs[np.searchsorted(stop, j, side="right")]
                # The deck rests directly on its bearer or plinth.
                assert p.name == "BED DECK" and q.name in ("BED PLINTH", "DRAWER CROSS BEARER"), (
                    a.id, b.id, p.name, q.name)
                assert p.V[:, 2].min()+left.place.at[2] >= q.V[:, 2].max()+right.place.at[2]-.0001
    print(kind, size, count, flush=True)


def check(index, reference):
    case = CASES[index]
    kind, size, hand, ids = case
    r, choices = setup(case)
    before = None
    for changes in ({}, choices):
        key = kind, size, hand
        if not changes and key in reference:
            before = reference[key]
            continue
        sp = spec.new("truck", design="truck_"+kind, cab=size, seed=3, quality="full",
                      drive="right" if hand == "right" else "standard", **changes)
        lay = truck_frame.FRAME.layout(sp)
        assert not lay.inner[1], lay.inner[1]
        assert lay.room.size == size and lay.room.hand == r.hand
        assert set(changes.values()) <= {s.part.id for s in lay.inner[0]}
        model = truck_frame.make(sp, "full")
        faults = Counter((q.kind, q.names) for q in build_check.check(model, "full"))
        print(index+1, ids if changes else "standard", kit.triangles(model.parts), sum(faults.values()),
              dict(faults-before) if changes else "", flush=True)
        if changes:
            assert not faults-before
        else:
            before = reference[key] = faults


if __name__ == "__main__":
    if "pairs" in sys.argv:
        for kind, size in (("long_square", "high"), ("long_square", "sleeper"),
                           ("long_round", "extra_high"), ("electric", "high")):
            pairs(kind, size)
        sys.exit()
    if "sizes" in sys.argv:
        sizes()
        sys.exit()
    if "limits" in sys.argv:
        limits()
        sys.exit()
    reference = {}
    for n in sys.argv[1:] or range(1, 11):
        check(int(n)-1, reference)
