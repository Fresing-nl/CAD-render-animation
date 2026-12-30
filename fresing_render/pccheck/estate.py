"""A made-up estate of halls (task 0820c): what "many buildings on one site" is measured on – the PC check's Heavy line and
``tasks/0820c/measure.py``. No Blender here: an ordinary workshop dict, seven kinds of halls (one per set of looks of
``core/workshop_sets.py``), each with another Shuffle number, on a grid round the machine, its floor fitted to the ground.
"""

from __future__ import annotations

import math

from ..core import workshop as W
from ..core import workshop_sets as WS
from ..core import workshop_site as S

# each set on a hall it could be: length, width, room settings, the openings of the front (kind, at, width, height, sill)
HALLS = {
    "brickworks": (30.0, 20.0, dict(eaves=6.0, roof="pitched", pitch=32.0, steel="trusses", columns="walls"),
                   [("gate", 8.1, 3.2, 4.0, 0.0), ("door", 13.4, 1.0, 2.2, 0.0), ("window", 16.0, 2.4, 2.6, 1.4),
                    ("window", 20.8, 2.4, 2.6, 1.4), ("window", 26.8, 2.4, 2.6, 1.4)]),
    "concrete70": (36.0, 20.0, dict(eaves=7.5, roof="flat", steel="rafters", columns="walls"),
                   [("sectional", 9.0, 4.0, 4.5, 0.0), ("door", 14.0, 1.0, 2.2, 0.0), ("window", 20.9, 4.6, 1.4, 4.5),
                    ("window", 26.8, 4.6, 1.4, 4.5), ("window", 32.7, 4.6, 1.4, 4.5)]),
    "logistics": (48.0, 30.0, dict(eaves=11.0, roof="flat", steel="trusses", columns="walls"),
                  [("sectional", 3.0, 3.2, 3.6, 0.0), ("sectional", 9.0, 3.2, 3.6, 0.0), ("sectional", 15.0, 3.2, 3.6, 0.0),
                   ("sectional", 21.0, 3.2, 3.6, 0.0), ("door", 27.0, 1.0, 2.2, 0.0), ("window", 38.0, 12.0, 2.4, 5.5)]),
    "shipyard": (48.0, 24.0, dict(eaves=13.0, roof="pitched", pitch=8.0, steel="rafters", columns="walls", roof_lights=1),
                 [("gate", 20.05, 7.2, 8.5, 0.0), ("door", 10.2, 1.0, 2.2, 0.0), ("roller", 28.0, 4.5, 5.0, 0.0),
                  ("window", 36.0, 14.0, 1.8, 7.0)]),
    "farm": (24.0, 12.0, dict(eaves=4.2, roof="pitched", pitch=22.0, steel="rafters", columns="walls"),
             [("gate", 7.3, 3.6, 3.4, 0.0), ("gate", 16.7, 3.6, 3.4, 0.0), ("door", 10.9, 1.0, 2.1, 0.0),
              ("window", 21.4, 1.6, 1.0, 1.3)]),
    "assembly": (40.0, 24.0, dict(eaves=8.5, roof="flat", steel="trusses", columns="walls"),
                 [("sectional", 8.6, 4.5, 5.0, 0.0), ("door", 14.0, 1.0, 2.2, 0.0), ("window", 20.0, 4.6, 2.2, 1.0),
                  ("window", 25.6, 4.6, 2.2, 1.0), ("window", 31.2, 4.6, 2.2, 1.0)]),
    "timber": (30.0, 18.0, dict(eaves=6.5, roof="pitched", pitch=18.0, steel="rafters", columns="walls"),
               [("gate", 8.1, 3.2, 4.2, 0.0), ("door", 13.5, 1.0, 2.2, 0.0), ("window", 15.9, 3.0, 2.4, 1.0),
                ("window", 20.8, 3.0, 2.4, 1.0), ("window", 26.8, 3.0, 2.4, 1.0)]),
}
GRID = 66.0                 # m from hall to hall (the longest is 57 m across its corners)
FREE = 50.0                 # m round the machine without a hall
TURNS = (0.0, 90.0, 180.0, 12.0, 270.0, 90.0, 0.0, 205.0)


def hall(set_id: str, number: int = 0) -> W.Workshop:
    """One hall of the kind, its middle at (0, 0), dressed in its set."""
    L, B, room, ops = HALLS[set_id]
    ws = W.rectangle(L, B, doors=False, eaves=room["eaves"], roof=room["roof"])
    r = ws.rooms[0]
    for k, v in room.items():
        setattr(r, k, v)
    for kind, at, w, h, sill in ops:
        ws.add_opening("wAB", at, kind, width=w, height=h, sill=sill)
    n = int(B // 6)
    for i in range(1, n):
        ws.add_opening("wDA", B - i * B / n, "window", width=min(2.4, B / 8), height=min(1.8, room["eaves"] / 4),
                       sill=room["eaves"] * 0.45)
    WS.apply(ws, set_id, number)
    for k, (x, y) in ws.nodes.items():
        ws.nodes[k] = (x - L / 2, y - B / 2)
    return ws


def places(n: int, free: float = FREE) -> list:
    """The middles of ``n`` halls, the nearest to the machine first."""
    k = int(math.ceil(math.sqrt(n))) + 4
    pts = [(i * GRID, j * GRID) for i in range(-k, k + 1) for j in range(-k, k + 1)]
    return sorted((p for p in pts if math.hypot(*p) >= free), key=lambda p: (round(math.hypot(*p), 3), p))[:n]


def workshop(n: int, centre=(0.0, 0.0), terrain=None, free: float = FREE) -> W.Workshop:
    """``n`` halls round ``centre`` in one workshop; ``terrain``: each floor fitted to its ground."""
    out = {"nodes": {}, "walls": [], "rooms": [], "openings": []}
    top = None
    sets = list(HALLS)
    for i, (px, py) in enumerate(places(n, free)):
        ws = hall(sets[i % len(sets)], i // len(sets))
        t = math.radians(TURNS[i % len(TURNS)])
        c, s = math.cos(t), math.sin(t)
        for k, (x, y) in ws.nodes.items():
            ws.nodes[k] = (centre[0] + px + c * x - s * y, centre[1] + py + s * x + c * y)
        for r in ws.rooms:
            r.name = f"Hall {i + 1}"
            r.more["looks"]["age"] = ws.weather
            if terrain is not None:
                r.level = S.fit_level(terrain, S.buildings(ws)[0]).level
        d = W.to_data(ws)
        top = top or {k: v for k, v in d.items() if k not in out}
        p = f"b{i + 1}"
        out["nodes"].update({p + k: v for k, v in d["nodes"].items()})
        for w in d["walls"]:
            out["walls"].append(dict(w, id=p + w["id"], a=p + w["a"], b=p + w["b"]))
        for r in d["rooms"]:
            out["rooms"].append(dict(r, id=p + r["id"], nodes=[p + k for k in r["nodes"]]))
        for o in d["openings"]:
            out["openings"].append(dict(o, id=p + o["id"], wall=p + o["wall"]))
    top["weather"] = "used"
    return W.from_data({**top, **out})
