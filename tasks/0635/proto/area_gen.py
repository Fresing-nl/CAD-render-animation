"""Study 0635 prototype: outdoor areas from a seed – an industrial yard, a quay, a field with a road.

A generated area is NOT a new kind of thing: it is the Outdoor tab's own description, written by rules instead of by
the mouse – an ordered list of strokes (hills, dabs, paint, a filled outline, a pad, a road, water, plants), the
buildings standing in it (each a workshop's settings + where it stands) and a few placed things (fence, lamp masts,
containers, a quay edge). Replaying the list on the terrain (0311 / 0571's ``terrain.py``, unchanged) gives the area;
the user then goes on with the same brushes.

Kind + size + seed (+ what the user fixed) -> the same description every time (own PRNG, a stream per rule group).

Three things the terrain prototype did not have and generated areas need (also study 0636's real places – see the
report): a filled outline ("yard": a surface inside a rectangle / polygon), a pad at any height for every building
(the prototype has ONE pad, at height 0), and a quay edge (a vertical wall between ground and water).
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "0571", "proto"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "0571", "outdoor_proto"))

import terrain as TR  # noqa: E402
from workshop import Part, box, cylinder  # noqa: E402

import build as B  # noqa: E402
import checks as C  # noqa: E402
import workshop_gen as G  # noqa: E402
from rng import Rng  # noqa: E402

RULES = 1
KINDS = {"yard": "Industrial yard", "quay": "Quay", "field": "Field with a road"}
HALF = {"S": 100.0, "M": 130.0, "L": 160.0}
CONTAINER = (6.06, 2.44, 2.59)
CONTAINER_LOOKS = ("metal_blue", "metal_red", "metal_green", "metal_grey", "metal_orange", "metal_white")


# ----------------------------------------------------------------------------------------------------------------------
# a building in the area: where its own (0, 0) stands and how it is turned (quarter turns in the prototype)
# ----------------------------------------------------------------------------------------------------------------------

def _rot(turn: float):
    a = math.radians(turn)
    return math.cos(a), math.sin(a)


def to_world(b: dict, lx: float, ly: float):
    c, s = _rot(b["turn"])
    return b["at"][0] + lx * c - ly * s, b["at"][1] + lx * s + ly * c


def local_box(w: dict):
    xs = [n[0] for n in w["nodes"].values()]
    ys = [n[1] for n in w["nodes"].values()]
    return min(xs), max(xs), min(ys), max(ys)


def world_box(b: dict):
    x0, x1, y0, y1 = local_box(b["workshop"])
    pts = [to_world(b, x, y) for x in (x0, x1) for y in (y0, y1)]
    return (min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts))


def facing(w: dict, toward) -> float:
    """The turn (degrees) that makes the wall with the main doors look ``toward`` (a unit vector)."""
    front = (-1.0, 0.0) if w.get("front", "gable") == "gable" else (0.0, -1.0)
    t = math.degrees(math.atan2(toward[1], toward[0]) - math.atan2(front[1], front[0]))
    return float(round(t / 90.0) * 90 % 360)


def put(w: dict, turn: float, x0: float, y0: float, name: str | None = None) -> dict:
    """A building entry whose footprint's lowest corner (after turning) lies at (x0, y0)."""
    b = {"name": name or w["name"], "at": [0.0, 0.0], "turn": turn, "workshop": w}
    bx0, _bx1, by0, _by1 = world_box(b)
    b["at"] = [G.r3(x0 - bx0), G.r3(y0 - by0)]
    return b


def main_door(w: dict):
    for o in w["openings"]:
        if o["kind"] not in ("window", "door"):
            return o
    return next((o for o in w["openings"] if o["kind"] != "window"), None)


def door_point(b: dict, out: float = 3.0):
    """World (x, y) ``out`` metres in front of the building's main door."""
    w = b["workshop"]
    o = main_door(w)
    if o is None:
        x0, x1, y0, y1 = local_box(w)
        return to_world(b, x0 - out, (y0 + y1) / 2)
    c, _u, n, tt, _sh = B._inside_dir(w, G.derive(w), o)
    q = c - n * (tt / 2 + out)
    return to_world(b, float(q[0]), float(q[1]))


# ----------------------------------------------------------------------------------------------------------------------
# the generator
# ----------------------------------------------------------------------------------------------------------------------

def generate(kind: str, size: str = "M", seed: int = 1, fixed: dict | None = None) -> dict:
    fixed = dict(fixed or {})
    half = HALF[size]
    a = {"format": 1, "what": "area", "name": f"{KINDS[kind]} {size} · {seed}",
         "generated": {"rules": RULES, "kind": kind, "size": size, "seed": seed, "fixed": fixed},
         "ground": {"half": half, "step": 1.0}, "strokes": [], "buildings": [], "props": [], "edge": None}
    {"yard": _yard, "quay": _quay, "field": _field}[kind](a, size, seed, fixed)
    # an optional thing the checks refuse is left out (always the same way, so the seed still gives the same area):
    # here the pond, when its water would reach the building
    if any(s["op"] == "water" for s in a["strokes"]) and any("in the water" in p for p in problems(a)):
        a["strokes"] = [s for s in a["strokes"] if not s.get("pond")]
        a["generated"]["left_out"] = ["pond"]
    return _tidy(a)


def _tidy(x):
    """Every number to the millimetre, so the description reads well and compares exactly."""
    if isinstance(x, float):
        return G.r3(x)
    if isinstance(x, dict):
        return {k: _tidy(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_tidy(v) for v in x]
    return x


def _yard(a, size, seed, fixed):
    r = Rng(seed, "yard")
    half = a["ground"]["half"]
    bk = fixed.get("building") or r.pick(("fabrication", "machine", "assembly", "machine"))
    w = G.generate(bk, "M" if size == "L" else "S", seed)
    turn = facing(w, (-1.0, 0.0))
    probe = put(w, turn, 0.0, 0.0)
    bx0, bx1, by0, by1 = world_box(probe)
    bx, by = bx1 - bx0, by1 - by0
    front, side, back = r.stepped(26, 38, 2), r.stepped(10, 18, 2), r.stepped(6, 10, 2)
    extra = 16.0                                                    # room for the second building on the south side
    x0, x1 = -(front + bx + back) / 2, (front + bx + back) / 2
    y0, y1 = -(by + 2 * side + extra) / 2, (by + 2 * side + extra) / 2
    main = put(w, turn, x0 + front, y0 + side + extra, "Main hall")
    w2 = G.generate(r.pick(("small", "shed", "small")), "M", seed + 101)
    b2 = put(w2, facing(w2, (0.0, 1.0)), x0 + r.stepped(8, 14, 2), y0 + 4.0, "Store")
    gy = G.r3(door_point(main)[1])
    gy = min(max(gy, y0 + 8.0), y1 - 8.0)
    a["buildings"] = [main, b2]
    s = a["strokes"]
    s.append({"op": "hills", "amp": G.r3(r.between(1.0, 2.5)), "scale": 80.0, "seed": seed,
              "flat_inside": G.r3(max(x1, y1) * 0.9)})
    s.append({"op": "pad", "rect": [x0 - 2, x1 + 2, y0 - 2, y1 + 2], "z": None, "margin": 8.0, "layer": "concrete",
              "name": "yard"})
    ry = G.r3(gy + r.between(-35, 35))
    s.append({"op": "road", "points": [[-half, ry], [-half * 0.62, G.r3((ry + gy) / 2 + r.between(-8, 8))],
                                       [x0 - 22, gy], [x0 + 1.0, gy]], "width": 7.0, "shoulder": 4.0})
    s.append({"op": "outline", "layer": "gravel", "rect": [x0 - 26, x0 - 4, gy + 7, gy + 27], "edge": 1.5,
              "name": "parking"})
    north = [[x0 - 10, y1 + 16], [0.0, y1 + 20], [x1 + 14, y1 + 14]]
    east = [[x1 + 16, y1], [x1 + 20, 0.0], [x1 + 15, y0 - 8]]
    s.append({"op": "plants", "kind": "tree", "path": north, "r": 13.0, "density": 1.0, "spacing": 6.0})
    s.append({"op": "plants", "kind": "tree", "path": east, "r": 11.0, "density": 0.8, "spacing": 6.0})
    s.append({"op": "plants", "kind": "bush", "path": [[-half * 0.8, ry + 9], [x0 - 30, gy + 34]], "r": 6.0,
              "density": 1.0, "spacing": 4.0})
    s.append({"op": "grass"})
    p = a["props"]
    p.append({"kind": "fence", "rect": [x0, x1, y0, y1], "height": 2.0, "gate": {"side": "x0", "at": gy, "width": 9.0}})
    for mx, my in ((x0 + 3, y0 + 3), (x0 + 3, y1 - 3), (x1 - 3, y0 + 3), (x1 - 3, y1 - 3), (x0 + front * 0.6, y1 - 3)):
        p.append({"kind": "mast", "at": [G.r3(mx), G.r3(my)], "height": 12.0})
    rc = Rng(seed, "props")
    n = rc.pick((2, 3, 4, 5))
    for k in range(n):
        cx = x1 - 5.0 - k * (CONTAINER[0] + 0.4)
        if cx - CONTAINER[0] / 2 < x0 + front * 0.5:
            break
        p.append({"kind": "container", "at": [G.r3(cx), G.r3(y1 - 2.6)], "turn": 0, "level": 0,
                  "look": rc.pick(CONTAINER_LOOKS)})
        if k and rc.chance(0.35):
            p.append({"kind": "container", "at": [G.r3(cx), G.r3(y1 - 2.6)], "turn": 0, "level": 1,
                      "look": rc.pick(CONTAINER_LOOKS)})


def _quay(a, size, seed, fixed):
    r = Rng(seed, "quay")
    half = a["ground"]["half"]
    yq = -r.stepped(30, 45, 5)
    top = r.pick((1.2, 1.5, 2.0))
    apron = r.stepped(28, 40, 4)
    a["edge"] = {"kind": "quay", "y": yq, "top": top, "depth": 8.0, "bollards": r.pick((15.0, 20.0, 25.0)),
                 "fenders": True}
    bk = fixed.get("building") or r.pick(("warehouse", "shipyard", "fabrication"))
    w = G.generate(bk, "S", seed)
    turn = facing(w, (0.0, -1.0))
    probe = put(w, turn, 0.0, 0.0)
    bx0, bx1, by0, by1 = world_box(probe)
    bx = bx1 - bx0
    shift = G.r3(r.between(-0.25, 0.05) * half)
    b = put(w, turn, shift - bx / 2, yq + apron + 2.0, "Quay hall")
    a["buildings"] = [b]
    wx0, wx1, wy0, wy1 = world_box(b)
    s = a["strokes"]
    s.append({"op": "hills", "amp": G.r3(r.between(1.5, 3.0)), "scale": 85.0, "seed": seed,
              "flat_inside": G.r3(max(abs(yq) + 10, wy1 + 10, 60.0))})
    s.append({"op": "sea", "y": yq, "top": top, "depth": 8.0})
    s.append({"op": "pad", "rect": [-half, half, yq, wy1 + 8.0], "z": 0.0, "margin": 10.0, "layer": "concrete",
              "name": "apron"})
    rx = G.r3(wx1 + r.between(14, 30))
    s.append({"op": "road", "points": [[G.r3(r.between(-0.2, 0.7) * half), half], [rx + r.between(-15, 15), half * 0.5],
                                       [rx, wy1 + 16.0], [rx, yq + apron - 4.0]], "width": 7.0, "shoulder": 4.0})
    s.append({"op": "plants", "kind": "tree", "path": [[-half * 0.9, half * 0.75], [-half * 0.3, half * 0.85],
                                                       [half * 0.2, half * 0.8]], "r": 15.0, "density": 1.0,
              "spacing": 6.0})
    s.append({"op": "plants", "kind": "bush", "path": [[wx0 - 16, wy1 + 14], [wx0 + 8, wy1 + 18]], "r": 6.0,
              "density": 0.9, "spacing": 4.0})
    s.append({"op": "grass"})
    p = a["props"]
    for k in range(int(2 * half / 35.0)):
        p.append({"kind": "mast", "at": [G.r3(-half + 18 + k * 35.0), G.r3(yq + apron - 1.5)], "height": 16.0})
    rc = Rng(seed, "props")
    if fixed.get("crane", rc.chance(0.75)):
        p.append({"kind": "portal_crane", "x": G.r3(shift + rc.between(-25, 25)), "gauge": rc.pick((8.0, 10.0)),
                  "capacity_t": float(rc.pick((25, 40))), "slew": G.r3(rc.between(-40, 40)),
                  "luff": G.r3(rc.between(40, 60)), "jib": G.r3(rc.between(26, 34)),
                  "portal": G.r3(rc.stepped(7, 10, 0.5)), "run": [-half + 10, half - 10]})
    cx0 = wx1 + 6.0
    rows = rc.pick((1, 2, 2))
    for row in range(rows):
        for k in range(rc.pick((2, 3, 4))):
            x = cx0 + k * (CONTAINER[0] + 0.5) + 3.0
            y = yq + 16.0 + row * (CONTAINER[1] + 0.6)
            if x > rx - 9.0:
                break
            look = rc.pick(CONTAINER_LOOKS)
            p.append({"kind": "container", "at": [G.r3(x), G.r3(y)], "turn": 0, "level": 0, "look": look})
            if rc.chance(0.45):
                p.append({"kind": "container", "at": [G.r3(x), G.r3(y)], "turn": 0, "level": 1,
                          "look": rc.pick(CONTAINER_LOOKS)})


def _field(a, size, seed, fixed):
    r = Rng(seed, "field")
    half = a["ground"]["half"]
    s = a["strokes"]
    s.append({"op": "hills", "amp": G.r3(r.between(4.0, 7.5)), "scale": G.r3(r.between(60, 95)), "seed": seed,
              "flat_inside": 1.0})
    ys = [G.r3(r.between(-0.35, 0.05) * half) for _ in range(4)]
    road = [[-half, ys[0]], [-half * 0.4, ys[1]], [half * 0.3, ys[2]], [half, ys[3]]]
    bk = fixed.get("building") or r.pick(("shed", "small", "shed", "small"))
    w = G.generate(bk, r.pick(("M", "L")) if bk == "shed" else "S", seed)
    turn = facing(w, (0.0, -1.0))
    probe = put(w, turn, 0.0, 0.0)
    bx0, bx1, by0, by1 = world_box(probe)
    cx = G.r3(r.between(-0.25, 0.15) * half)
    t = (cx + half * 0.4) / (half * 0.7)
    ry = ys[1] + (ys[2] - ys[1]) * min(1.0, max(0.0, t))
    b = put(w, turn, cx - (bx1 - bx0) / 2, ry + r.stepped(16, 26, 2), "Shed" if bk == "shed" else "Workshop")
    a["buildings"] = [b]
    wx0, wx1, wy0, wy1 = world_box(b)
    s.append({"op": "pad", "rect": [wx0 - 3, wx1 + 3, wy0 - 5, wy1 + 3], "z": None, "margin": 3.0, "layer": "gravel",
              "name": "pad"})
    s.append({"op": "road", "points": road, "width": 6.0, "shoulder": 4.0})
    dx, dy = door_point(b, 2.0)
    s.append({"op": "track", "path": [[G.r3(dx), G.r3(dy)], [G.r3(dx), G.r3(ry + 3.0)]], "width": 3.5})
    if fixed.get("pond", r.chance(0.6)):
        px = G.r3(cx + r.pick((-1, 1)) * r.between(45, 70))
        py = G.r3(ry + r.between(35, 60))
        px, py = max(-half + 30, min(half - 30, px)), min(half - 30, py)
        s.append({"op": "dabs", "kind": "lower", "path": [[px - 8, py], [px + 8, py + 4]], "r": G.r3(r.between(15, 20)),
                  "strength": 0.5, "spacing": 4.0, "pond": True})
        s.append({"op": "water", "fill": G.r3(r.between(1.4, 2.0)), "seed": [px, py], "pond": True})
    for k in range(r.pick((3, 4, 5))):
        tx, ty = r.between(-0.85, 0.85) * half, r.between(0.1, 0.9) * half
        if abs(tx - cx) < 30 and ty < wy1 + 25:
            ty = wy1 + 40
        s.append({"op": "plants", "kind": "tree", "path": [[G.r3(tx), G.r3(ty)], [G.r3(tx + r.between(-25, 25)),
                                                                                 G.r3(ty + r.between(-12, 12))]],
                  "r": G.r3(r.between(10, 16)), "density": 1.0, "spacing": 5.0})
    s.append({"op": "plants", "kind": "tree", "path": [[-half * 0.9, -half * 0.75], [0.0, -half * 0.85],
                                                       [half * 0.9, -half * 0.7]], "r": 14.0, "density": 0.7,
              "spacing": 6.0})
    s.append({"op": "plants", "kind": "bush", "path": [[wx1 + 8, wy1 + 6], [wx1 + 16, wy0]], "r": 5.0, "density": 1.0,
              "spacing": 3.0})
    s.append({"op": "plants", "kind": "rock", "path": [[G.r3(r.between(-0.6, 0.6) * half), G.r3(r.between(0.3, 0.7) * half)]],
              "r": 8.0, "density": 0.8, "spacing": 3.0})
    s.append({"op": "grass"})


# ----------------------------------------------------------------------------------------------------------------------
# replay: the description -> the terrain (heights, ground layers, what grows where)
# ----------------------------------------------------------------------------------------------------------------------

def _rect_dist(T, rect):
    x0, x1, y0, y1 = rect
    dx = np.maximum(np.maximum(x0 - T.X, T.X - x1), 0)
    dy = np.maximum(np.maximum(y0 - T.Y, T.Y - y1), 0)
    return np.hypot(dx, dy)


def _clear_scatter(T, k):
    for arr in T.scatter.values():
        arr *= 1.0 - k


def replay(a: dict):
    g = a["ground"]
    T = TR.Terrain(half=g["half"], step=g["step"])
    info = {"roads": [], "pads": [], "tracks": []}
    cell = g["step"] ** 2
    for s in a["strokes"]:
        op = s["op"]
        if op == "hills":
            T.hills(amp=s["amp"], scale=s["scale"], seed=s["seed"], flat_inside=s["flat_inside"])
        elif op == "sea":
            # the ground falls to the seabed behind the quay line (the quay wall, a shape, stands on the line)
            k = TR.smoothstep(s["y"] + 1.0, s["y"], T.Y)
            T.h = T.h * (1 - k) - (s["top"] + s["depth"]) * k
            T.water_level = -s["top"]
            T.set_weight("mud", k)
            _clear_scatter(T, k)
        elif op == "dabs":
            path = s["path"] if len(s["path"]) > 1 else s["path"] * 2
            T.stroke(lambda x, y: T.dab(s["kind"], x, y, s["r"], s.get("strength", 1.0), s.get("target", 0.0)), path,
                     s.get("spacing", 4.0))
        elif op == "paint":
            path = s["path"] if len(s["path"]) > 1 else s["path"] * 2
            T.stroke(lambda x, y: T.paint(s["layer"], x, y, s["r"], 1.0, s.get("edge_noise", 0.35), s.get("seed", 5)),
                     path, s.get("spacing", 3.0))
        elif op == "outline":
            d = _rect_dist(T, s["rect"])
            k = TR.smoothstep(s.get("edge", 1.0), 0.0, d)
            T.set_weight(s["layer"], k)
            _clear_scatter(T, k)
        elif op == "pad":
            d = _rect_dist(T, s["rect"])
            inside = d <= 0
            if a.get("edge") and a["edge"]["kind"] == "quay":
                inside &= T.Y > a["edge"]["y"] + 1.0
            z = s["z"] if s["z"] is not None else float(np.mean(T.h[inside]))
            k = TR.smoothstep(s["margin"] + 6.0, 0.0, d)
            if a.get("edge") and a["edge"]["kind"] == "quay":
                k = k * (1.0 - TR.smoothstep(a["edge"]["y"] + 1.0, a["edge"]["y"], T.Y))
            before = T.h.copy()
            T.h = T.h * (1 - k) + z * k
            dz = T.h - before
            info["pads"].append({"name": s.get("name", "pad"), "rect": s["rect"], "z": round(z, 3),
                                 "cut_m3": round(float(-dz[dz < 0].sum() * cell), 1),
                                 "fill_m3": round(float(dz[dz > 0].sum() * cell), 1),
                                 "deepest_cut": round(float(-dz.min()), 2), "highest_fill": round(float(dz.max()), 2)})
            kk = TR.smoothstep(1.0, 0.0, d) * (inside | (d > 0))
            if a.get("edge") and a["edge"]["kind"] == "quay":
                kk = kk * (T.Y > a["edge"]["y"] + 0.5)
            T.set_weight(s.get("layer", "concrete"), kk)
            _clear_scatter(T, TR.smoothstep(2.0, 0.0, d))
        elif op == "road":
            line = T.road(s["points"], s["width"], shoulder=s.get("shoulder", 3.0))
            info["roads"].append({"line": line, "width": s["width"]})
        elif op == "track":
            T.stroke(lambda x, y: T.dab("smooth", x, y, s["width"] * 1.2, 1.0), s["path"], 1.5)
            T.stroke(lambda x, y: T.paint("gravel", x, y, s["width"] / 2 + 0.6, 1.0, 0.25, 7), s["path"], 1.0)
            info["tracks"].append(s["path"])
        elif op == "water":
            x, y = s["seed"]
            T.water_level = float(np.min(T.h[T.window(x, y, 12.0)])) + s["fill"]
            T.water_seed = (x, y)
            dep = T.depth()
            near = TR.grow(dep > 0, 6)
            T.set_weight("sand", TR.smoothstep(-0.9, -0.2, dep) * near)
            T.set_weight("mud", TR.smoothstep(-0.15, 0.3, dep))
        elif op == "plants":
            path = s["path"] if len(s["path"]) > 1 else s["path"] * 2
            T.stroke(lambda x, y: T.paint_scatter(s["kind"], x, y, s["r"], s.get("density", 1.0)), path,
                     s.get("spacing", 5.0))
        elif op == "grass":
            T.scatter["grass"][:] = 1.0
        else:
            raise KeyError(op)
    # nothing grows where a building, a pad or a filled outline is (plants are painted after them in the list)
    for s in a["strokes"]:
        if s["op"] in ("pad", "outline"):
            _clear_scatter(T, TR.smoothstep(2.0, 0.0, _rect_dist(T, s["rect"])))
    info["buildings"] = []
    for b in a["buildings"]:
        x0, x1, y0, y1 = world_box(b)
        info["buildings"].append({"name": b["name"], "z": round(float(T.sample((x0 + x1) / 2, (y0 + y1) / 2)), 3),
                                  "box": (x0, x1, y0, y1)})
    return T, info


def problems(a: dict, T=None, info=None) -> list[str]:
    out = []
    half = a["ground"]["half"]
    if T is None:
        T, info = replay(a)
    boxes = []
    for b, bi in zip(a["buildings"], info["buildings"]):
        x0, x1, y0, y1 = bi["box"]
        if min(x0, y0) < -half + 5 or max(x1, y1) > half - 5:
            out.append(f"\"{b['name']}\" stands outside the area ({2 * half:g} m square).")
        for other, ob in boxes:
            if x0 < ob[1] and ob[0] < x1 and y0 < ob[3] and ob[2] < y1:
                out.append(f"\"{b['name']}\" stands in \"{other}\".")
        boxes.append((b["name"], bi["box"]))
        win = (slice(*np.searchsorted(T.xs, (y0, y1))), slice(*np.searchsorted(T.xs, (x0, x1))))
        hh = T.h[win]
        if hh.size and float(hh.max() - hh.min()) > 0.25:
            out.append(f"The ground under \"{b['name']}\" is not flat ({hh.max() - hh.min():.2f} m): it needs a pad.")
        dep = T.depth()
        if dep is not None and hh.size and float(dep[win].max()) > -0.3:
            out.append(f"\"{b['name']}\" stands in the water.")
        for p in C.problems(b["workshop"]):
            out.append(f"\"{b['name']}\": {p}")
    for pd in info["pads"]:
        if max(pd["deepest_cut"], pd["highest_fill"]) > 6.0:
            out.append(f"The pad \"{pd['name']}\" cuts {pd['deepest_cut']:g} m / fills {pd['highest_fill']:g} m: "
                       f"more than 6 m needs a retaining wall or another spot.")
    for s in a["strokes"]:
        if s["op"] == "road":
            for x, y in s["points"]:
                if abs(x) > half + 1e-6 or abs(y) > half + 1e-6:
                    out.append("A road leaves the area.")
                    break
    return out


# ----------------------------------------------------------------------------------------------------------------------
# the placed things as shapes (world coordinates, on the replayed terrain)
# ----------------------------------------------------------------------------------------------------------------------

def props_part(a: dict, T, detail: str = "full") -> dict:
    out = {}
    p = Part("props")
    for q in a["props"]:
        if q["kind"] == "fence":
            x0, x1, y0, y1 = q["rect"]
            g = q.get("gate")
            runs = []
            for (ax, ay), (bx, by), side in (((x0, y0), (x1, y0), "y0"), ((x1, y0), (x1, y1), "x1"),
                                             ((x1, y1), (x0, y1), "y1"), ((x0, y1), (x0, y0), "x0")):
                if g and g["side"] == side:
                    lo, hi = g["at"] - g["width"] / 2, g["at"] + g["width"] / 2
                    if side in ("x0", "x1"):
                        runs += [((ax, max(ay, by)), (ax, hi)), ((ax, lo), (ax, min(ay, by)))]
                    else:
                        runs += [((min(ax, bx), ay), (lo, ay)), ((hi, ay), (max(ax, bx), ay))]
                else:
                    runs.append(((ax, ay), (bx, by)))
            h = q["height"]
            for (ax, ay), (bx, by) in runs:
                ln = math.hypot(bx - ax, by - ay)
                if ln < 0.5:
                    continue
                n = max(1, int(round(ln / 2.5)))
                for k in range(n + 1):
                    x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
                    z = float(T.sample(x, y))
                    box(p, (x, y, z + h / 2), (0.06, 0.06, h), "galv")
                if detail == "full":
                    zm = float(T.sample((ax + bx) / 2, (ay + by) / 2))
                    sx, sy = (abs(bx - ax) + 0.04, 0.04) if abs(bx - ax) > abs(by - ay) else (0.04, abs(by - ay) + 0.04)
                    for zz in (0.25, h * 0.55, h - 0.1):
                        box(p, ((ax + bx) / 2, (ay + by) / 2, zm + zz), (sx, sy, 0.04), "galv")
                    box(p, ((ax + bx) / 2, (ay + by) / 2, zm + h / 2), (max(sx - 0.03, 0.01), max(sy - 0.03, 0.01), h - 0.3),
                        "fence_mesh")
        elif q["kind"] == "mast":
            x, y = q["at"]
            z = float(T.sample(x, y))
            cylinder(p, (x, y, z), (x, y, z + q["height"]), 0.11, "galv", n=8)
            if detail == "full":
                box(p, (x, y, z + q["height"] + 0.1), (1.6, 0.5, 0.15), "lamp_body")
                box(p, (x, y, z + q["height"] + 0.01), (1.4, 0.4, 0.04), "lamp_glow")
        elif q["kind"] == "container":
            x, y = q["at"]
            z = float(T.sample(x, y)) + q.get("level", 0) * CONTAINER[2]
            l, w = (CONTAINER[0], CONTAINER[1]) if q.get("turn", 0) in (0, 180) else (CONTAINER[1], CONTAINER[0])
            box(p, (x, y, z + CONTAINER[2] / 2), (l, w, CONTAINER[2]), "wall:" + q["look"])
    out["props"] = p
    e = a.get("edge")
    if e and e["kind"] == "quay":
        qp = Part("quay")
        far = 3000.0
        y = e["y"]
        # the wall's face to the water, the coping on top, a rubbing strip
        qp.face([(-far, y, -e["top"] - e["depth"]), (far, y, -e["top"] - e["depth"]), (far, y, 0.0), (-far, y, 0.0)],
                "dock_wet")
        qp.face([(-far, y, 0.02), (far, y, 0.02), (far, y + 1.6, 0.02), (-far, y + 1.6, 0.02)], "dock_concrete")
        box(qp, (0.0, y - 0.06, -0.25), (2 * far, 0.12, 0.3), "steel_dark")
        half = a["ground"]["half"]
        if detail == "full":
            x = -half + 6.0
            while x < half:
                cylinder(qp, (x, y + 0.8, 0.02), (x, y + 0.8, 0.5), 0.22, "steel_dark", n=10)
                cylinder(qp, (x, y + 0.8, 0.5), (x, y + 0.8, 0.66), 0.32, "steel_dark", n=10)
                if e.get("fenders"):
                    box(qp, (x + e["bollards"] / 2, y - 0.2, -e["top"] / 2 - 0.3), (0.5, 0.4, e["top"] + 1.4), "rubber")
                x += e["bollards"]
        out["quay"] = qp
        for q in a["props"]:
            if q["kind"] == "portal_crane":
                import dock as K
                run = q["run"]
                fake = {"basin": {"length": run[1] - run[0], "width": 0.0, "depth": e["top"] + 2.0}}
                c = {"name": "Quay crane", "side": "y1", "gauge": q["gauge"], "at": (q["x"] - run[0] - 8.0) / (run[1] - run[0] - 16.0),
                     "slew": q["slew"], "luff": q["luff"], "jib": q["jib"], "portal": q["portal"]}
                cp = K.crane_part(fake, c, detail)
                rp = Part("rails")
                for ry in K.rails(fake, c):
                    box(rp, ((run[1] - run[0]) / 2, ry, 0.04), (run[1] - run[0], 0.09, 0.08), "rail")
                for part in (cp, rp):
                    part.V[:] = [(v[0] + run[0], v[1] + y, v[2]) for v in part.V]
                out["quay crane"] = cp
                out["quay rails"] = rp
    return out


def triangles(parts: dict) -> int:
    return sum(p.tris() for p in parts.values())
