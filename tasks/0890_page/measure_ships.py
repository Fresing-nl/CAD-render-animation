"""Task 0890b: measures the finished heavy transport ship in her own triangles against the numbers of the real one (sources: tasks/0890/REF-ships.md)
and counts the triangles of every length and load; writes b/measured.json and b/numbers.json.

    ~/venv/bin/python tasks/0890_page/measure_ships.py [sizes|count]"""
import json
import os
import sys

import bpy  # noqa: F401  (mathutils)
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "..")]
from fresing_render.core import boats as B  # noqa: E402
from fresing_render.core.boats import ship_frame as F  # noqa: E402
from fresing_render.core.vehicles import kit  # noqa: E402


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


def count():
    out = {}
    for name, kw in (("217 m, empty", {}), ("217 m, with the jacket", {"load": "jacket"}), ("173 m", {"length": 173}), ("275 m, house at the side", {"design": "heavy_transport_open"})):
        sp = B.new("heavy", **{"design": "heavy_transport", **kw})
        out[name] = [kit.triangles(F.make(sp, k).parts) for k in ("close", "near", "light", "far")] + [sum(len(q[2]) for q in F.make(sp, "close").many or [])]
        print(name, out[name], flush=True)
    p = os.path.join(HERE, "b", "numbers.json")
    old = json.load(open(p)) if os.path.exists(p) else {}
    json.dump({**old, "triangles": out}, open(p, "w"), indent=1)


if __name__ == "__main__":
    {"sizes": sizes, "count": count}[sys.argv[1] if len(sys.argv) > 1 else "sizes"]()
