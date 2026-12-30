"""Task 0890e3: the cutter dredger at the length of real ones, measured in her own parts beside their makers' sheets, and the triangles; writes e3/measured.json, e3/numbers.json.

    ~/venv/bin/python tasks/0890_page/measure_e3.py [sizes|count]"""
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

E3 = os.path.join(HERE, "e3")
# hull length -> what the maker's sheet says: over all with the ladder up, beam, depth, dredging depth, cutter, spud, pipe, tonnes
SHEETS = {"large": (58.8, (70.0, 10.5, 2.8, 25, 2.10, .914, .65, 645)), "small": (25.5, (38.5, 7.95, 2.0, 14, 1.625, .61, .50, 140)), "smallest": (16.5, (26.0, 6.0, 1.5, 9, 1.15, .406, .35, 55))}


def _parts(L, level="close"):
    P = {}
    for q in F.make(L.sp, level).parts:
        P.setdefault(q.name, []).append(q.V)
    return {k: np.concatenate(v) for k, v in P.items()}


def sizes():
    out = {}
    for key, (n, real) in SHEETS.items():
        L = F.FRAME.layout(B.new("offshore", design="cutter_dredger", length=n))
        P, p = _parts(L), L.form.plan
        dig = _parts(F.FRAME.layout(B.new("offshore", design="cutter_dredger", length=n, ends=[["cutter_ladder", {"state": "dig", "depth": real[3], **({"pump": "yes"} if n > 54 else {})}], ["spuds", {}]])))
        low = min(float(V[:, 2].min()) for k, V in dig.items() if k.startswith(("CUTTER", "PICK")))
        ends = [(float(V[:, 0].min()), float(V[:, 0].max())) for V in P.values()]
        hull = np.concatenate([V[:, 2] for k, V in P.items() if k.startswith("HULL") and "DECK" not in k])
        one = P["SPUD"][np.abs(P["SPUD"][:, 1] - P["SPUD"][:, 1].min()) < 1.2 * real[5], 1]
        ours = (max(b for _a, b in ends) - min(a for a, _b in ends), L.beam, float(np.ptp(hull)), -low, float(np.ptp(P["CUTTER RING"][:, 1])), float(np.ptp(one)), 2 * p.pipe - .05, L.light)
        names = ("Over all, ladder up", "Beam", "Depth of the hull", "Deepest digging", "Cutter, across", "Spud, across", "Pipe, across", "Weight")
        out[key] = [[a, r, round(float(o), 2)] for a, r, o in zip(names, real, ours)]
    json.dump(out, open(os.path.join(E3, "measured.json"), "w"), indent=1)
    print(json.dumps(out))


def count():
    out = {}
    for name, kw in (("Cutter dredger 58.8 m", {"length": 58.8}), ("– digging", {"length": 58.8, "ends": [["cutter_ladder", {"state": "dig", "pump": "yes"}], ["spuds", {"down": "work"}]]}), ("– 38 m", {"length": 38}), ("– 25.5 m", {"length": 25.5}), ("– 16.5 m", {"length": 16.5}), ("– 62 m", {"length": 62})):
        sp = B.new("offshore", design="cutter_dredger", **kw)
        out[name] = [kit.triangles(F.make(sp, k).parts) for k in ("close", "near", "light", "far")]
        print(name, out[name], flush=True)
    json.dump({"triangles": out}, open(os.path.join(E3, "numbers.json"), "w"), indent=1)


if __name__ == "__main__":
    os.makedirs(E3, exist_ok=True)
    {"sizes": sizes, "count": count}[sys.argv[1]]() if len(sys.argv) > 1 else (sizes(), count())
