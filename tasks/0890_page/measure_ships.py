"""Task 0890b: measures the finished ships in their own triangles against the numbers of the real ones (sources: tasks/0890/REF-ships.md)
and counts the triangles of every length and load; writes b/measured.json, b/measured_car.json and b/numbers.json (0890c: c/…).

    ~/venv/bin/python tasks/0890_page/measure_ships.py [sizes|carrier|count|platforms]"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import bpy  # noqa: F401  (mathutils)
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..")]
from fresing_render.core import boats as B  # noqa: E402
from fresing_render.core.boats import ship_frame as F  # noqa: E402
from fresing_render.core.boats.ship_parts import car_hull  # noqa: E402
from fresing_render.core.vehicles import kit  # noqa: E402


CAR = {"design": "car_carrier"}


def sizes():
    sp = B.new("heavy", design="heavy_transport")
    L = F.FRAME.layout(sp)
    m = F.make(sp, "close")
    A = {a.id: a for a in L.areas.values()}
    deck, T = A["main"].z, L.size().deep

    def of(*names, near=None):
        V = np.concatenate([p.V for p in m.parts if p.name.startswith(names)])
        return V if near is None else V[near(V)]
    hull = of("HULL")
    t = of("FOOT", "TOWER TOP", "COAMING")
    t = t[(t[:, 0] < 0) & (t[:, 1] > 0)]
    house = next(p for p in L.pieces() if p.kind == "house")
    roof = of("BRIDGE ROOF")
    low = of("HULL", near=lambda V: V[:, 2] < deck + .05)
    span = lambda V, i: float(np.ptp(V[:, i]))                          # noqa: E731
    fore = A["fore"]
    rows = [("Length over all", 216.75, span(hull, 0)), ("Beam", 43.0, float(np.ptp(low[:, 1]))), ("Depth to the cargo deck", 13.0, deck - float(hull[:, 2].min())), ("Draught, usual", 9.7, T),
            ("Raised bow, length", 38.9, fore.x1 - fore.x0), ("Raised bow, over the cargo deck", 17.2, fore.z - deck), ("Bridge roof, over the cargo deck", 32.6, float(roof[:, 2].max()) - deck),
            ("House, length", 23.0, house.v.long), ("Tower, length", 9.6, span(t, 0)), ("Tower, breadth", 6.1, span(t, 1)), ("Tower, height", 17.9, float(t[:, 2].max()) - deck)]
    json.dump([[n, r, round(o, 2)] for n, r, o in rows], open(os.path.join(HERE, "b", "measured.json"), "w"), indent=1)
    for r in rows:
        print(*r)


def carrier():
    rows = []
    for length, beam, depth, draught in ((199.95, 37.0, 34.55, 8.35), (148.0, 25.0, 25.2, 7.9)):
        sp = B.new("carrier", design="car_carrier", length=length, hull_ramp="down", hull_side_ramp="down")
        L, m = F.FRAME.layout(sp), F.make(sp, "close")
        v = L.hull_put.v
        V = np.concatenate([p.V for p in m.parts if p.name.startswith("HULL")])
        up = V[V[:, 2] > L.areas["main"].z - 1.0]
        n = f"{length:.0f} m: "
        rows += [(n + "length over all", length, float(np.ptp(V[:, 0]))), (n + "beam", beam, float(np.ptp(up[:, 1]))), (n + "depth to the top deck", depth, L.areas["main"].z - float(V[:, 2].min())), (n + "draught", draught, L.size().deep)]
        if length > 180:
            C = car_hull.corner(v)
            P = np.concatenate([p.V for p in m.parts if p.node.startswith("ramp_")])
            d = (P - C.mid) @ C.out
            rows.append((n + "stern ramp, length (ours with its flaps)", 32.5, float(np.ptp(d))))
    json.dump([[n, r, round(o, 2)] for n, r, o in rows], open(os.path.join(HERE, "b", "measured_car.json"), "w"), indent=1)
    for r in rows:
        print(*r)


PLATFORMS = (("Crane vessel, 201.6 m", {"design": "crane_platform"}), ("Drilling platform, 112 m", {"design": "drill_platform"}), ("Living quarters, 106 m", {"design": "living_platform"}))
SAME = ("Living quarters, hull 93.5 m", {"design": "living_platform", "length": 93.5})     # as long as the real one's pontoons


def _triangles(q):
    sp = B.new("platform", **q[1])
    return q[0], [kit.triangles(F.make(sp, k).parts) for k in ("close", "near", "light", "far")] + [sum(len(u[2]) for u in F.make(sp, "close").many or [])]


def platforms():
    """Task 0890c -> c/measured.json, c/numbers.json: sizes against the real ones, figures at both draughts, triangles."""
    real = {"crane_platform": {"length": 201.6, "beam": 88.4, "depth": 49.5, "sails": 11.9, "deep": 31.6}, "drill_platform": {"length": 112.0, "beam": 78.0, "depth": 41.5, "top": 97.5, "works": 23.0},
            "living_platform": {"over": 106.0, "depth": 35.2, "pontoon": 93.5, "outer": 64.5, "gangway": 38.0}}
    said = {"over": "length with the helideck", "length": "length over all", "beam": "beam over all", "depth": "keel to main deck", "sails": "draught, travelling", "works": "draught, at work", "deep": "draught, at work (real: as deep as she can)", "top": "keel to top of the tower", "pontoon": "pontoon, length",
            "outer": "over the outer sides of the pontoons", "gangway": "gangway, reach"}
    rows, figures = [], []
    for name, kw in (*PLATFORMS, SAME):
        d = kw["design"]
        L, W = (F.FRAME.layout(B.new("platform", **kw, afloat=a)) for a in ("sails", "works"))
        m = F.make(B.new("platform", **kw), "close")
        V = np.concatenate([p.V for p in m.parts])
        H = np.concatenate([p.V for p in m.parts if p.name.startswith(("HULL", "PONTOON", "BOX", "COLUMN"))])
        low = H[H[:, 2] < H[:, 2].min() + 3.0]
        keel, deck = -L.draught, L.areas["main"].z
        gang = [p.v for p in W.puts if p.module.id == "platform_gangway"]
        got = {"over": float(np.ptp(V[:, 0])), "length": float(np.ptp(H[:, 0])), "beam": float(np.ptp(H[:, 1])), "depth": deck - keel, "sails": L.draught, "works": W.draught, "deep": W.draught, "top": float(V[:, 2].max()) - keel,
               "pontoon": float(np.ptp(low[:, 0])), "outer": float(np.ptp(low[:, 1])), "gangway": gang[0].reach if gang else 0.0}
        if (name, kw) != PLATFORMS[2]:
            rows += [[f"{name}: {said[k]}", r, round(got[k], 2)] for k, r in real[d].items()]
        for a, y in () if kw is SAME[1] else (("high", L), ("sunk to work", W)):
            q = y.figures()
            figures.append([f"{name}, {a}", round(y.draught, 1), round(q["weight"]), round(q["gm"], 1), round(q["air"], 1) if "air" in q else round(float(V[:, 2].max()) - keel - y.draught, 1)])
    c = os.path.join(HERE, "c")
    json.dump(rows, open(os.path.join(c, "measured.json"), "w"), indent=1)
    todo = (*PLATFORMS, ("Crane vessel, at work", {"design": "crane_platform", "afloat": "works"}), ("Drilling platform, at work", {"design": "drill_platform", "afloat": "works"}), ("Living quarters, at work", {"design": "living_platform", "afloat": "works"}),
            *((f"{n}, {q} m", {"design": d, "length": q}) for n, d, ls in (("Crane vessel", "crane_platform", (130, 225)), ("Drilling platform", "drill_platform", (92, 135)), ("Living quarters", "living_platform", (92, 125))) for q in ls))
    with ProcessPoolExecutor(3) as pool:
        tri = dict(pool.map(_triangles, todo))
    json.dump({"figures": figures, "triangles": tri}, open(os.path.join(c, "numbers.json"), "w"), indent=1)
    for r in (*rows, *figures):
        print(*r)


def count():
    out = {}
    for name, kw in (("217 m, empty", {}), ("217 m, with the jacket", {"load": "jacket"}), ("173 m", {"length": 173}), ("275 m, house at the side", {"design": "heavy_transport_open"}),
                     ("Car carrier 200 m, ramps up", CAR), ("Car carrier 200 m, ramps down, full of cars", {**CAR, "hull_ramp": "down", "hull_side_ramp": "down"}), ("Car carrier 148 m, ramps up", {**CAR, "length": 148})):
        kw = {"design": "heavy_transport", **kw}
        sp = B.new(B.design(kw["design"]).kind, **kw)
        out[name] = [kit.triangles(F.make(sp, k).parts) for k in ("close", "near", "light", "far")] + [sum(len(q[2]) for q in F.make(sp, "close").many or [])]
        print(name, out[name], flush=True)
    p = os.path.join(HERE, "b", "numbers.json")
    old = json.load(open(p)) if os.path.exists(p) else {}
    json.dump({**old, "triangles": out}, open(p, "w"), indent=1)


if __name__ == "__main__":
    {"sizes": sizes, "carrier": carrier, "count": count, "platforms": platforms}[sys.argv[1] if len(sys.argv) > 1 else "sizes"]()
