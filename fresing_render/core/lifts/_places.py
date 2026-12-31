"""A lift's places for the planner of 0895 (``tasks/0895/SLOTS-API.md``): the words of its ``Slot``, ``Lane``, ``Deck`` and ``Block`` as plain dicts, worked out
from ``Lift.takes()`` and from what stands on the floor. Metres, kilograms, radians; x = the way a vehicle drives in, the lift's middle at 0."""
from __future__ import annotations

import math

import numpy as np

from . import build


def _in_the_way(it, sp) -> list:
    """The outlines of what stands still and higher than a kerb, or hangs low enough to be driven into."""
    b, out = build(sp, "light"), []
    M = it.nodes(it.low)
    for p in b.parts:
        if p.node != "body" and not p.node.startswith("col_"):
            continue
        V = p.V if p.node == "body" else p.V @ M[p.node][:3, :3].T + M[p.node][:3, 3]
        lo, hi = V.min(0), V.max(0)
        if hi[2] > .12 and lo[2] < 4.5:
            out.append((*lo, *hi, p.name))
    keep = []
    for i, a in enumerate(out):                                               # what lies inside another one says nothing new
        if not any(j != i and all(c[k] <= a[k] + 1e-6 and c[k + 3] >= a[k + 3] - 1e-6 for k in range(3)) and (c[:6] != a[:6] or j < i) for j, c in enumerate(out)):
            keep.append(a)
    return [{"id": f"{a[6].lower()} {k + 1}", "outline": [(a[0], a[1]), (a[3], a[1]), (a[3], a[4]), (a[0], a[4])], "z0": a[2], "z1": a[5]} for k, a in enumerate(keep)]


def _tidy(v):
    if isinstance(v, dict):
        return {k: _tidy(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return tuple(_tidy(x) for x in v)
    return round(float(v), 4) if isinstance(v, (float, np.floating)) else v


def places(it, sp) -> dict:
    """``{"slots": […], "lanes": […], "decks": […], "blocks": […]}``; empty lists for a thing that takes no vehicle."""
    t = it.takes()
    if not t or t["how"] == "point":
        return {"slots": [], "lanes": [], "decks": [], "blocks": _in_the_way(it, sp)}
    way = t["way"]
    heavy = t["load"] > 9000
    size = {"length": t["length"] or (12.0 if heavy else 7.5 if t["load"] > 5000 else 5.5), "width": t["width"] or (2.75 if heavy else 2.3), "weight": t["load"], "height": t["height"]}
    enter = tuple(w.replace("ward", "wards") for w in way["enter"])
    decks = [{"id": "lift", "states": {"down": {"lift": 0.0}, "up": {"lift": t["high"] - t["low"]}}, "now": "down", "road": "down", "seconds": 45.0, "weight": t["load"]}]
    slots, lanes = [], []

    def lane(name, x0, x1, z, width, on="", needs=None):
        ramp = way.get("ramp") or 0.0
        pts = [(x0 - max(ramp, .01) if z > .02 else x0 - 1.0, 0.0, 0.0), (x0, 0.0, z), (x1, 0.0, z)]
        lanes.append({"id": name, "points": pts, "width": width, "on": on, "needs": needs or {}, "open": False})
    if t["how"] == "tracks":
        x0, x1 = t["tracks"][0]["x0"], t["tracks"][0]["x1"]
        w = max(abs(a["y"]) + a["width"] / 2 for a in t["tracks"]) * 2
        lane("tracks", x0, x1, t["low"], w, "lift", {"lift": "down"})
        slots.append({"id": "on the lift", "at": ((x0 + x1) / 2, 0.0, t["low"]), "lane": "tracks", "on": "lift", **size})
    elif t["how"] == "park":
        slots, decks = [], []
        for k, p in enumerate(t["places"]):
            x0, x1, name = p["x0"], p["x1"], p["on"]
            one = {**size, "width": p["width"], "stand": "front"}
            if name == "floor":
                slots.append({"id": "below", "at": ((x0 + x1) / 2, 0.0, 0.0), "lane": "", "needs": {"top": "up"}, "prefer": k, **one, "height": t["under"]})
                continue
            low = t["low"] if name == "top" else .12
            decks.append({"id": name, "states": {"down": {"lift": 0.0}, "up": {"lift": p["z"] - low}}, "now": "down", "road": "down", "seconds": 40.0, "weight": t["load"]})
            lane(name, x0, x1, low, p["width"], name, {name: "down"})
            slots.append({"id": name, "at": ((x0 + x1) / 2, 0.0, low), "lane": name, "on": name, "prefer": k, **one})
    elif t["how"] == "stand":
        x0, x1 = t["stand"][0]["x0"], t["stand"][0]["x1"]
        z = way.get("sill", 0.0)
        w = max(abs(a["y"]) + a["width"] / 2 for a in t["stand"]) * 2
        if z:
            lane("ramps", x0, x1, z, w)
        slots.append({"id": "over the pit" if not z else "on the ramps", "at": ((x0 + x1) / 2, 0.0, z), "lane": "ramps" if z else "", **size})
        decks = []
    else:                                                                       # pads, blocks, axles, wheels: it stands on the floor and is picked up
        slots.append({"id": "on the lift", "at": (0.0, 0.0, 0.0), "lane": "", "on": "lift", "needs": {"lift": "down"}, **size})
    for s in slots:
        s.update(heading=way.get("heading", 0.0), enter=enter)
    blocks = _in_the_way(it, sp)
    if t["how"] == "stand" and it.holes():                                     # the pit's edge: no wheel goes over it, the body may
        x0, y0, x1, y1, d = it.holes()[0]
        blocks.append({"id": "pit", "outline": [(x0, y0 - .055), (x1, y0 - .055), (x1, y1 + .055), (x0, y1 + .055)], "z0": -d, "z1": .062})
    assert all(math.isfinite(v) for s in slots for v in s["at"])
    return _tidy({"slots": slots, "lanes": lanes, "decks": decks, "blocks": blocks})
