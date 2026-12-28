"""Task 0890e1: the three work ships at the length of a real one, measured in their own parts beside its numbers (sources: tasks/0890/REF-ships.md),
and the triangles of every size and load; writes e1/measured.json and e1/numbers.json.

    ~/venv/bin/python tasks/0890_page/measure_e1.py [sizes|count]"""
import json
import os
import sys

import bpy  # noqa: F401  (mathutils)
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..")]
from fresing_render.core import boats as B  # noqa: E402
from fresing_render.core.boats import ship_frame as F  # noqa: E402
from fresing_render.core.boats.ship_parts import work_cranes as WC, work_mast_crane as MC  # noqa: E402
from fresing_render.core.vehicles import kit  # noqa: E402


def _ship(design, n):
    L = F.FRAME.layout(B.new("offshore", design=design, length=n))
    m = F.make(L.sp, "close")
    V = np.concatenate([p.V for p in m.parts if p.name.startswith("HULL")])
    keel = float(V[:, 2].min())
    return L, m, V, keel, [("Length over all", float(np.ptp(V[:, 0]))), ("Beam", L.beam), ("Depth to the deck", L.areas["main"].z - keel)]


def sizes():
    out = {}
    piece = lambda L, i: next(p for p in L.puts if p.module.id == i)     # noqa: E731
    L, m, V, keel, rows = _ship("crane_ship", 216)
    c = piece(L, "great_crane")
    out["c"] = [(n, r, o) for (n, o), r in zip(rows, (216, 43, 13))] + [("Highest point of the crane, over the water", 85, c.at[2] + MC._plan(c.v)["H"])]
    L, m, V, keel, rows = _ship("wind_installer", 139)
    c, legs = piece(L, "leg_crane"), [p for p in L.puts if p.module.id == "work_legs"]
    stern = float(V[:, 0].min())
    xs, ys = sorted({round(p.at[0], 2) for p in legs}), [abs(p.at[1]) for p in legs]
    top = max(float(q.V[:, 2].max()) for q in m.parts if q.name.startswith("LEG LID"))
    out["w"] = [(n, r, o) for (n, o), r in zip(rows, (139.4, 44.5, 10.1))] + [("Aft legs, from the stern", 36, xs[0] - stern), ("Legs at the bow, from the stern", 105, xs[-1] - stern), ("Legs apart, across the ship", 29, 2 * ys[0]),
                                                                              ("Leg tops over the keel, legs up", 88, top - keel), ("Leg, across", 4.5, legs[0].v.across), ("Boom of the crane", 145, c.v.reach)]
    L, m, V, keel, rows = _ship("service_ship", 89)
    g = piece(L, "work_gangway")
    out["s"] = [(n, r, o) for (n, o), r in zip(rows, (89, 19.7, 8))] + [("Gangway, run out", 30, g.v.reach)]
    json.dump({k: [[n, r, round(float(o), 1)] for n, r, o in v] for k, v in out.items()}, open(os.path.join(HERE, "e1", "measured.json"), "w"), indent=1)
    for k, v in out.items():
        for r in v:
            print(k, *r)
    assert WC


def count():
    out = {}
    for name, d, kw in (("Construction ship 180 m", "crane_ship", {}), ("– with foundations", "crane_ship", {"load": "foundations"}), ("– 225 m", "crane_ship", {"length": 225}), ("Service ship 85 m", "service_ship", {}),
                        ("– 120 m, helicopter deck", "service_ship", {"length": 120, "house_heli": "yes"}), ("Ship on legs 140 m", "wind_installer", {}), ("– with turbines", "wind_installer", {"load": "turbines"}), ("– 172 m", "wind_installer", {"length": 172})):
        sp = B.new("offshore", **{"design": d, **kw})
        out[name] = [kit.triangles(F.make(sp, k).parts) for k in ("close", "near", "light", "far")] + [sum(len(q[2]) for q in F.make(sp, "close").many or [])]
        print(name, out[name], flush=True)
    json.dump({"triangles": out}, open(os.path.join(HERE, "e1", "numbers.json"), "w"), indent=1)


if __name__ == "__main__":
    {"sizes": sizes, "count": count}[sys.argv[1] if len(sys.argv) > 1 else "sizes"]()
