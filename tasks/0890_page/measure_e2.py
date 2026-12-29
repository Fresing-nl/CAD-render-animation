"""Task 0890e2: the hopper dredger at the length of two real ones, measured in her own parts beside their drawings (sources: tasks/0890/REF-ships.md), and the triangles; writes e2/measured.json, e2/numbers.json.

    ~/venv/bin/python tasks/0890_page/measure_e2.py [sizes|count]"""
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

E2 = os.path.join(HERE, "e2")


def _ship(n):
    L = F.FRAME.layout(B.new("offshore", design="hopper_dredger", length=n))
    P = {}
    for q in F.make(L.sp, "close").parts:
        P.setdefault(q.name, []).append(q.V)
    P = {k: np.concatenate(v) for k, v in P.items()}
    return L, P, min(float(V[:, 2].min()) for k, V in P.items() if k.startswith("HULL")), {p.module.id: p for p in L.puts}


def sizes():
    out = {}
    for n, key, real in ((201, "large", (201, 28, 15, 33.7, 45, 30.7, 105)), (92.1, "small", (92.1, 19, 7.25, None, None, None, 47))):
        L, P, keel, at = _ship(n)
        stern, h, s = L.form.stern, at["dredge_house"], at["sand_hopper"]
        ours = [("Length", L.length), ("Beam", L.beam), ("Depth to the deck", L.areas["main"].z - keel), ("Roof of the bridge, over the keel", h.at[2] + h.module.size(h.v)[2] - keel), ("Top of the mast, over the keel", at["radar_mast"].at[2] + at["radar_mast"].v.high - keel),
                ("Front of the house, from the stern", h.at[0] + h.v.long / 2 - stern), ("Hopper, length", s.v.long)]
        out[key] = [[a, r, round(float(o), 1)] for (a, o), r in zip(ours, real) if r is not None]
        out[key + "_draught"] = [round(float(q), 2) for q in (F.FRAME.layout(B.new("offshore", design="hopper_dredger", length=n, load="none")).draught, L.draught)]
        out[key + "_sand"] = round(float(at["sand"].module.mass(at["sand"].v)))
    json.dump(out, open(os.path.join(E2, "measured.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


def count():
    out = {}
    for name, kw in (("Hopper dredger 201 m, full", {"length": 201}), ("– empty, one pipe digging", {"length": 201, "load": "none", "stands": [["suction_pipe", {"side": "starboard", "state": "dig"}], ["suction_pipe", {"side": "port"}]]}), ("– 92 m", {"length": 92.1}), ("– 70 m", {"length": 70}), ("– 225 m", {"length": 225})):
        sp = B.new("offshore", design="hopper_dredger", **kw)
        M = {k: F.make(sp, k) for k in ("close", "near", "light", "far")}
        out[name] = [kit.triangles(m.parts) for m in M.values()] + [sum(len(q[2]) for q in M["close"].many or [])]
        print(name, out[name], flush=True)
    json.dump({"triangles": out}, open(os.path.join(E2, "numbers.json"), "w"), indent=1)


if __name__ == "__main__":
    os.makedirs(E2, exist_ok=True)
    {"sizes": sizes, "count": count}[sys.argv[1] if len(sys.argv) > 1 else "sizes"]()
