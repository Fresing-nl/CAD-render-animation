"""Task 0892c: the seven fast boats measured in the finished model against what was read off the makers' drawings -> c/measured_fast.json.

    ~/venv/bin/python tasks/0892_page/measure_fast.py

``real`` = metres from the transom (f), over the water (z) or over the deck beside the house (d); read by hand from the drawings linked on the page."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
import bpy  # noqa: E402,F401
import numpy as np  # noqa: E402

from fresing_render.core import boats as C  # noqa: E402
from fresing_render.core.boats import bake  # noqa: E402

REAL = {
    "pilot_boat": ("small", dict(length=19.4, beam=4.8), {"Deck aft, over the water": 1.18, "Deck at the bow, over the water": 2.03, "House, aft wall": 4.96, "House, front of the low part": 15.6, "Roof, foremost point": 11.75, "House, breadth": 2.5, "Glass from (over the deck)": 1.10, "Glass to": 2.10, "Roof, top": 2.40}),
    "ctv_wheelhouse_forward_2": ("ctv", dict(length=16.0, beam=4.8), {"Deck aft, over the water": 1.04, "House, aft wall": 4.54, "House, front of the low part": 11.17, "Roof, foremost point": 11.0, "House, breadth": 3.7, "Glass from (over the deck)": 1.25, "Glass to": 2.17, "Roof, top": 2.50}),
    "rescue_boat": ("small", dict(length=19.4, beam=5.7), {"Deck aft, over the water": 1.22, "House, aft wall": 5.30, "House, front of the low part": 13.3, "House, breadth": 3.4, "Glass from (over the deck)": 1.45, "Glass to": 2.25, "Roof, top": 2.70}),
    "patrol_boat": ("small", dict(length=22.4, beam=5.9), {"Deck aft, over the water": 1.50, "Deck at the bow, over the water": 2.45, "House, aft wall": 6.75, "House, front of the low part": 17.1, "Roof, foremost point": 14.1, "House, breadth": 3.8, "Glass from (over the deck)": 1.60, "Glass to": 2.62, "Roof, top": 2.95}),
    "patrol_vessel": ("small", dict(length=42.8, beam=7.1), {"Deck aft, over the water": 1.80, "Deck at the bow, over the water": 3.87, "House, aft wall": 10.4, "House, front of the low part": 31.5, "Low house, top over the water": 4.5, "Wheelhouse, aft wall": 14.6, "Roof, foremost point": 22.6}),
    "ctv_large_2": ("ctv", dict(length=34.2, beam=7.3), {"Deck aft, over the water": 1.77, "Fore part's deck, over the water": 4.2, "Fore part begins": 11.3, "House, aft wall": 14.9, "Roof, foremost point": 22.5}),
}


def ours(name, kind, own):
    sp = C.change(C.new(kind, design=name), **own)
    d = C.design(name)
    lay = d.frame.layout(sp)
    m = bake.model(sp, "close")
    b, put = lay.form, next(p for p in lay.puts if p.kind == "house")
    f = lambda x: x + own["length"] / 2                                                               # noqa: E731
    V = lambda *n: np.concatenate([p.V for p in m.parts if p.name in n])                               # noqa: E731
    house, glass, roof = V("HOUSE"), V("PANE"), V("ROOF EDGE", "ROOF")
    z0 = put.at[2]
    big = name in ("patrol_vessel", "ctv_large_2")
    low = house[house[:, 2] < z0 + (2.3 if name == "patrol_vessel" else .8)]
    out = {"Deck aft, over the water": b.deck(b.stern + .4), "Deck at the bow, over the water": float(b.at(b.bow)[1][1]), "House, aft wall": f(low[:, 0].min()), "House, front of the low part": f(low[:, 0].max()),
           "Roof, foremost point": f(roof[:, 0].max()), "House, breadth": np.ptp(low[:, 1]), "Glass from (over the deck)": np.sort(glass[glass[:, 2] > z0 + .95][:, 2])[0] - z0, "Glass to": glass[:, 2].max() - z0, "Roof, top": roof[:, 2].max() - z0}
    if big:
        top = V("WINDOW FRAME")
        top = top[top[:, 2] > z0 + (3.4 if name == "patrol_vessel" else 1.0)]
        out["Wheelhouse, aft wall"] = f(top[:, 0].min())
        out["Low house, top over the water"] = house[house[:, 0] > glass[glass[:, 2] > z0 + 3.4][:, 0].max() + 1.0][:, 2].max() if name == "patrol_vessel" else 0
        out["Fore part's deck, over the water"], out["Fore part begins"] = getattr(b, "top", 0), f(b.step[0]) if b.step else 0
        out["House, aft wall"] = f(low[:, 0].min()) if name == "patrol_vessel" else out["Wheelhouse, aft wall"]
    return {k: round(float(v), 3) for k, v in out.items()}


if __name__ == "__main__":
    got = {}
    for n, (kind, own, real) in REAL.items():
        o = ours(n, kind, own)
        got[n] = [(k, r, o[k]) for k, r in real.items()]
        for k, r, q in got[n]:
            print(f"{n:26s} {k:36s} {r:6.2f} {q:6.2f} {round((q - r) * 1000):+5d} mm")
    json.dump(got, open(os.path.join(HERE, "c", "measured_fast.json"), "w"), indent=1)
