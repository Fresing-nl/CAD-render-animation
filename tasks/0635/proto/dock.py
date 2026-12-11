"""Study 0635 prototype: a graving dock (dry dock) as its own kind – settings from a seed, checks, shapes.

A dock is NOT a workshop: it is a basin below the ground with a gate to the water, not walls with a roof. It gets its
own small description (this file's dict) and its own shapes; what it shares with the workshop is the way it is made
(kind + size + seed -> settings by rules -> checks -> shapes at two levels), the small generated building beside it
(the pump house IS a generated workshop) and the cranes' family (a portal jib crane on rails, 0626).

Coordinates: x along the dock from its head (x = 0) to the gate (x = length), y across (0 = the middle line),
z = 0 at the cope (the top edge, the quay level); the floor lies at -depth. Metres.

The vessel is an INVENTED hull (a loft through made-up sections: a small coaster / supply-ship shape), standing in for
the user's own model – never a real ship.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "0571", "proto"))

from workshop import Part, box, cylinder  # noqa: E402

import workshop_gen as G  # noqa: E402
from rng import Rng  # noqa: E402

RULES = 1
SIZES = {   # size: (length, width at the cope, depth) ranges – from the dated list in SOURCES.md
    "S": ((90, 130), (18, 23), (6.0, 7.5)),
    "M": ((170, 230), (27, 35), (8.0, 10.0)),
    "L": ((300, 380), (46, 58), (11.0, 13.0)),
}
ENTRANCE = 7.0      # the gate's sill and piers, metres beyond the basin's end


def generate(size: str = "M", seed: int = 1, fixed: dict | None = None) -> dict:
    fixed = dict(fixed or {})
    (l0, l1), (w0, w1), (d0, d1) = SIZES[size]
    rb = Rng(seed, "basin")
    length = fixed.get("length") or rb.stepped(l0, l1, 5.0)
    width = fixed.get("width") or rb.stepped(w0, w1, 0.5)
    depth = fixed.get("depth") or rb.stepped(d0, d1, 0.25)
    walls = fixed.get("walls") or rb.weighted([("stepped", 0.55), ("straight", 0.45)])
    steps = rb.pick((2, 3, 3, 4)) if walls == "stepped" else 0
    step_w = rb.pick((0.75, 0.9, 1.0))
    floor_w = width - 2 * steps * step_w
    rg = Rng(seed, "gate")
    gate = fixed.get("gate") or rg.weighted([("caisson", 0.6), ("flap", 0.4)])
    entrance = G.r3(floor_w - rg.pick((1.0, 1.5, 2.0)))
    rv = Rng(seed, "vessel")
    v_len = G.r3(rv.stepped(0.62, 0.84, 0.01) * (length - steps * step_w - 8.0))
    beam = G.r3(min(entrance - 1.5, floor_w - 5.0, v_len / rv.between(5.2, 6.6)))
    v_depth = G.r3(beam * rv.between(0.50, 0.62))
    keel_h = rv.pick((1.2, 1.4, 1.5, 1.6, 1.8))
    rc = Rng(seed, "cranes")
    n_cranes = fixed.get("cranes", {"S": rc.pick((1, 1, 2)), "M": rc.pick((1, 2, 2)), "L": rc.pick((2, 2, 3))}[size])
    cranes = []
    sides = ["y0", "y1", "y0"]
    for k in range(n_cranes):
        gauge = rc.pick((6.0, 8.0, 10.0)) if size != "L" else rc.pick((10.0, 12.0, 15.0))
        cap = {"S": rc.pick((10, 15, 25)), "M": rc.pick((25, 40, 50)), "L": rc.pick((50, 80, 120))}[size]
        cranes.append({"kind": "portal_jib", "side": sides[k], "gauge": gauge, "capacity_t": float(cap),
                       "at": G.r3(rc.between(0.2, 0.8) if k < 2 else 0.85), "slew": G.r3(rc.between(-50, 50)),
                       "luff": G.r3(rc.between(38, 62)),
                       "jib": G.r3(max(18.0, width * rc.between(0.85, 1.15) + gauge)),
                       "portal": G.r3(rc.stepped(7.0, 11.0, 0.5) + (4.0 if size == "L" else 0.0)),
                       "name": f"Dock crane {k + 1}"})
    rp = Rng(seed, "pump")
    pump_side = "y1" if cranes and cranes[0]["side"] == "y0" and n_cranes == 1 else rp.pick(("y0", "y1"))
    pump = G.generate("small", "S", seed, fixed={"walls": rp.pick(("brick_red", "brick_yellow")), "roof": None,
                                                 "crane": False})
    pump["name"] = "Pump house"
    d = {
        "format": 1, "what": "dock", "name": f"Graving dock {size} · {seed}",
        "generated": {"rules": RULES, "kind": "dock", "size": size, "seed": seed, "fixed": fixed},
        "basin": {"length": G.r3(length), "width": G.r3(width), "depth": G.r3(depth), "walls": walls, "steps": steps,
                  "step_width": step_w},
        "gate": {"kind": gate, "entrance": entrance, "thick": 4.0 if gate == "caisson" else 1.2, "open": False},
        "apron": {"width": G.r3(rb.stepped(16.0, 26.0, 2.0) + (8.0 if size == "L" else 0.0)), "surface": "concrete"},
        "blocks": {"keel_height": keel_h, "keel_spacing": 1.8, "bilge_rows": 2 if beam > 9 else 0,
                   "bilge_spacing": 3.6},
        "cranes": cranes,
        "pump_house": {"side": pump_side, "at": 0.93, "workshop": pump},
        "bollards": {"spacing": 15.0}, "rail": True,
        "water": {"outside": G.r3(-rb.between(1.5, 3.0)), "inside": "dry"},
        "vessel": {"kind": "invented", "length": v_len, "beam": beam, "depth": v_depth, "seed": seed,
                   "bow": "head", "stern_gap": G.r3(rv.between(4.0, 9.0))},
    }
    return d


def floor_width(d: dict) -> float:
    b = d["basin"]
    return b["width"] - 2 * b["steps"] * b["step_width"]


def rails(d: dict, c: dict):
    """(y of the rail nearest the dock, y of the far rail) for a crane – 2.5 m back from the cope."""
    s = -1.0 if c["side"] == "y0" else 1.0
    y = s * (d["basin"]["width"] / 2 + 2.5)
    return y, y + s * c["gauge"]


def problems(d: dict) -> list[str]:
    out = []
    b, v, g = d["basin"], d["vessel"], d["gate"]
    fw = floor_width(d)
    if not 20 <= b["length"] <= 700:
        out.append(f"The dock is {b['length']:g} m long: between 20 and 700 m works.")
    if not 3 <= b["depth"] <= 20:
        out.append(f"The dock is {b['depth']:g} m deep: between 3 and 20 m works.")
    if fw < 6:
        out.append(f"The steps leave a floor only {fw:.1f} m wide: fewer or narrower steps, or a wider dock.")
    if g["entrance"] > fw + 1e-6:
        out.append(f"The entrance ({g['entrance']:g} m) is wider than the dock's floor ({fw:g} m).")
    if v:
        room = b["length"] - b["steps"] * b["step_width"] - v["stern_gap"] - 2.0
        if v["length"] > room:
            out.append(f"The vessel ({v['length']:g} m) is longer than the room in the dock ({room:.1f} m).")
        if v["beam"] > g["entrance"] - 1.0:
            out.append(f"The vessel ({v['beam']:g} m wide) does not pass the entrance ({g['entrance']:g} m).")
        if v["depth"] + d["blocks"]["keel_height"] < 1.0:
            out.append("The vessel is flatter than its blocks.")
    if not 0.9 <= d["blocks"]["keel_height"] <= 2.0:
        out.append(f"Keel blocks {d['blocks']['keel_height']:g} m high: between 0.9 and 2.0 m works.")
    for c in d["cranes"]:
        if not 5 <= c["gauge"] <= 18:
            out.append(f"\"{c['name']}\" has rails {c['gauge']:g} m apart: between 5 and 18 m works.")
        if abs(rails(d, c)[1]) > b["width"] / 2 + d["apron"]["width"] + 1e-6:
            out.append(f"\"{c['name']}\" does not fit on the apron ({d['apron']['width']:g} m wide).")
    ph = d.get("pump_house")
    if ph:
        w = ph["workshop"]
        wy = max(n[1] for n in w["nodes"].values())
        near = b["width"] / 2 + 2.5
        for c in d["cranes"]:
            if c["side"] == ph["side"]:
                near = max(near, abs(rails(d, c)[1]) + 2.0)
        if near + wy > b["width"] / 2 + d["apron"]["width"] + 12.0:
            out.append("The pump house does not fit beside the dock.")
    return out


# ----------------------------------------------------------------------------------------------------------------------
# shapes
# ----------------------------------------------------------------------------------------------------------------------

def _rect(p, x0, x1, y0, y1, z, key, up=True):
    if x1 - x0 < 1e-6 or y1 - y0 < 1e-6:
        return
    q = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    p.face(q if up else q[::-1], key)


def _ring(p, outer, inner, z, key):
    ox0, ox1, oy0, oy1 = outer
    ix0, ix1, iy0, iy1 = inner
    _rect(p, ox0, ix0, oy0, oy1, z, key)
    _rect(p, ix1, ox1, oy0, oy1, z, key)
    _rect(p, ix0, ix1, oy0, iy0, z, key)
    _rect(p, ix0, ix1, iy1, oy1, z, key)


def _vwall(p, a, b, z0, z1, key):
    """A vertical face from a to b (x, y), seen from the left of a -> b."""
    p.face([(a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1)], key)


def basin_part(d: dict) -> Part:
    p = Part("basin")
    b, g = d["basin"], d["gate"]
    L, W, D, n, sw = b["length"], b["width"], b["depth"], b["steps"], b["step_width"]
    A = d["apron"]["width"]
    e = g["entrance"]
    xe = L + ENTRANCE
    big = 320.0
    # the quay top: the apron (concrete) and the ground beyond it
    Y = W / 2 + A
    _ring(p, (-A, xe, -Y, Y), (0.0, L, -W / 2, W / 2), 0.0, "dock_concrete")
    _rect(p, L, xe, -W / 2, -e / 2, 0.0, "dock_concrete")
    _rect(p, L, xe, e / 2, W / 2, 0.0, "dock_concrete")
    _ring(p, (-big, xe, -big, big), (-A, xe, -Y, Y), 0.0, "asphalt")
    # risers and treads (the "altars"), head and both sides
    zs = [-D * j / (n + 1) for j in range(n + 2)]
    for j in range(n + 1):
        s, w = j * sw, W / 2 - j * sw
        key = "dock_wet" if j == n else "dock_concrete"
        _vwall(p, (s, w), (s, -w), zs[j + 1], zs[j], key)              # head
        _vwall(p, (L, w), (s, w), zs[j + 1], zs[j], key)               # side +y
        _vwall(p, (s, -w), (L, -w), zs[j + 1], zs[j], key)             # side -y
        _vwall(p, (L, -w), (L, -e / 2), zs[j + 1], zs[j], key)         # the end wall beside the entrance
        _vwall(p, (L, e / 2), (L, w), zs[j + 1], zs[j], key)
        if j < n:
            _rect(p, s, s + sw, -w, w, zs[j + 1], "dock_concrete")
            _rect(p, s + sw, L, w - sw, w, zs[j + 1], "dock_concrete")
            _rect(p, s + sw, L, -w, -w + sw, zs[j + 1], "dock_concrete")
    s, w = n * sw, W / 2 - n * sw
    _rect(p, s, L, -w, w, -D, "dock_floor")
    for side in (-1, 1):                                               # drain channels along the floor
        _rect(p, s + 1, L - 1, side * (w - 0.9) - 0.25, side * (w - 0.9) + 0.25, -D + 0.01, "dock_wet")
    # the entrance: sill, piers, the quay face to the water
    _rect(p, L, xe, -e / 2, e / 2, -D, "dock_floor")
    _vwall(p, (L, -e / 2), (xe, -e / 2), -D, 0.0, "dock_wet")
    _vwall(p, (xe, e / 2), (L, e / 2), -D, 0.0, "dock_wet")
    _vwall(p, (xe, -big), (xe, -e / 2), -D - 3, 0.0, "dock_wet")
    _vwall(p, (xe, e / 2), (xe, big), -D - 3, 0.0, "dock_wet")
    return p


def water_part(d: dict) -> Part:
    p = Part("water")
    L, e = d["basin"]["length"], d["gate"]["entrance"]
    z = d["water"]["outside"]
    xg = L + 1.0 + d["gate"]["thick"]
    _rect(p, xg - 0.2, L + ENTRANCE, -e / 2, e / 2, z, "water")
    _rect(p, L + ENTRANCE, L + 900.0, -500.0, 500.0, z, "water")
    return p


def gate_part(d: dict, detail="full") -> Part:
    p = Part("gate")
    b, g = d["basin"], d["gate"]
    L, D, e, t = b["length"], b["depth"], g["entrance"], g["thick"]
    x0 = L + 1.0
    if g["kind"] == "caisson":
        # a floating caisson: a steel box a little wider below than above, a deck with rails on top
        top, bot = t * 0.55, t
        xc = x0 + t / 2
        sec = [(xc - bot / 2, -D), (xc + bot / 2, -D), (xc + top / 2, 0.5), (xc - top / 2, 0.5)]
        y0, y1 = -e / 2 - 0.5, e / 2 + 0.5
        lo = [(x, y0, z) for x, z in sec]
        hi = [(x, y1, z) for x, z in sec]
        p.face(lo, "gate_steel")
        p.face(hi[::-1], "gate_steel")
        for i in range(4):
            j = (i + 1) % 4
            p.face([lo[j], lo[i], hi[i], hi[j]], "gate_steel" if i != 2 else "deck_green")
        if detail == "full":
            for y in np.arange(y0 + 0.5, y1, 3.0):
                for sx in (-1, 1):
                    box(p, (xc + sx * (top / 2 - 0.08), y, 1.05), (0.05, 0.05, 1.1), "galv")
            for sx in (-1, 1):
                for z in (1.05, 1.6):
                    box(p, (xc + sx * (top / 2 - 0.08), 0.0, z), (0.05, y1 - y0 - 1.0, 0.05), "galv")
            for y in (y0 + 1.5, y1 - 1.5):
                cylinder(p, (xc, y, 0.5), (xc, y, 1.0), 0.22, "steel_dark", n=10)
            for k in range(1, 6):                                       # stiffener bands on the water side
                z = -D + (D + 0.5) * k / 6
                xs = xc + (bot / 2) + (top / 2 - bot / 2) * (z + D) / (D + 0.5)
                box(p, (xs + 0.06, 0.0, z), (0.12, y1 - y0 - 0.4, 0.25), "gate_steel")
    else:
        # a flap gate: one stiff plate hinged at the sill, drawn closed (it lies down on the bottom outside to open)
        xc = x0 + t / 2
        box(p, (xc, 0.0, (-D + 0.3) / 2), (t * 0.35, e + 0.8, D + 0.3), "gate_steel")
        if detail == "full":
            for k in range(7):
                z = -D + 0.6 + (D - 0.6) * k / 6
                box(p, (xc + t * 0.4, 0.0, z), (t * 0.45, e + 0.4, 0.35), "gate_steel")
            for y in np.arange(-e / 2 + 1.5, e / 2, 4.0):
                box(p, (xc + t * 0.4, y, -D / 2 + 0.15), (t * 0.4, 0.3, D), "gate_steel")
            for side in (-1, 1):                                        # the winch houses on the piers
                box(p, (xc, side * (e / 2 + 2.2), 1.1), (2.4, 2.4, 2.2), "cabinet")
    return p


def hull_points(v: dict, ns=44, nt=13):
    """The invented hull as a grid of points [station, around] for the starboard half (y >= 0), keel at z = 0.

    Sections are super-ellipses: boxy amidships, finer towards the bow; the stern is cut up (the keel line rises) to a
    transom; the stem leans forward. All numbers are made up."""
    L, B, D = v["length"], v["beam"], v["depth"]
    r = Rng(v.get("seed", 1), "hull")
    mid0, mid1 = r.between(0.22, 0.30), r.between(0.62, 0.72)
    sheer = r.between(0.04, 0.10)
    rake = r.between(0.035, 0.06)
    transom = r.between(0.62, 0.8)
    P = np.zeros((ns, nt, 3))
    for i in range(ns):
        s = i / (ns - 1)
        if s < mid0:
            u = 1 - s / mid0
            hb = B / 2 * (1 - (1 - transom) * u ** 2)
            ex = 6.0 - 3.2 * u
            zk = D * 0.42 * u ** 1.6
        elif s <= mid1:
            hb, ex, zk = B / 2, 6.0, 0.0
        else:
            u = (s - mid1) / (1 - mid1)
            hb = B / 2 * max(0.012, (1 - u ** 2.2) ** 0.75)
            ex = 6.0 - 4.2 * u
            zk = D * 0.05 * u ** 3
        top = D * (1 + sheer * (2 * s - 1) ** 2 + (0.12 * max(0.0, s - 0.8) / 0.2))
        # the points of a section lie on fixed heights, one of them the waterline: the paint line runs straight
        wl = max(0.50 * D, zk + 0.05)
        low = [zk + (wl - zk) * (j / 6) ** 2 for j in range(7)]
        zs = low + [wl + (top - wl) * j / (nt - 7) for j in range(1, nt - 6)]
        for k, z in enumerate(zs):
            f = min(1.0, max(0.0, (z - zk) / (top - zk)))
            ct = (1.0 - f) ** (ex / 2)                                   # cos(theta) of the super-ellipse
            y = hb * (1.0 - ct * ct) ** (1 / ex)
            fwd = rake * L * (z / D) * max(0.0, (s - 0.86) / 0.14) ** 1.5
            P[i, k] = (s * L + fwd, y, z)
    return P


def vessel_part(v: dict, detail="full") -> Part:
    """Stern at x = 0, bow at +x, keel on z = 0, centred on y = 0."""
    p = Part("vessel")
    P = hull_points(v)
    ns, nt, _ = P.shape
    D, L, B = v["depth"], v["length"], v["beam"]
    wl = 0.50 * D
    for side in (1, -1):
        Q = P.copy()
        Q[:, :, 1] *= side
        for i in range(ns - 1):
            for k in range(nt - 1):
                q = [tuple(Q[i, k]), tuple(Q[i + 1, k]), tuple(Q[i + 1, k + 1]), tuple(Q[i, k + 1])]
                p.face(q[::-1] if side == 1 else q, "hull_red" if k < 6 else "hull_blue")
    for i in range(ns - 1):                                             # the deck
        a, b2 = P[i, -1], P[i + 1, -1]
        p.face([(a[0], -a[1], a[2]), (b2[0], -b2[1], b2[2]), (b2[0], b2[1], b2[2]), (a[0], a[1], a[2])], "deck_green")
    tr = [tuple(P[0, k]) for k in range(nt)] + [(P[0, k, 0], -P[0, k, 1], P[0, k, 2]) for k in range(nt - 2, 0, -1)]
    p.face(tr[::-1], "hull_blue")                                       # the transom
    r = Rng(v.get("seed", 1), "house")
    deck = D * 1.06
    aft = r.chance(0.65)
    hl = max(8.0, L * r.between(0.14, 0.2))
    hx = L * 0.06 + hl / 2 if aft else L * 0.80 - hl / 2
    hw = B * (0.86 if aft else 0.7)
    levels = r.pick((3, 4, 4, 5))
    for k in range(levels):
        ln = hl * (1 - 0.1 * k)
        wd = hw * (1 - 0.06 * k) if k < levels - 1 else hw * 1.04
        box(p, (hx + (hl - ln) / 2 * (1 if aft else -1), 0.0, deck + 2.7 * k + 1.35), (ln, wd, 2.7), "hull_white")
        if detail == "full" and k > 0:
            for sy in (-1, 1):
                box(p, (hx + (hl - ln) / 2 * (1 if aft else -1), sy * (wd / 2 + 0.01), deck + 2.7 * k + 1.6),
                    (ln * 0.86, 0.02, 0.7), "glass")
    top = deck + 2.7 * levels
    box(p, (hx - hl * 0.25, 0.0, top + 2.0), (hl * 0.22, B * 0.22, 4.0), "hull_blue")           # funnel
    cylinder(p, (hx + hl * 0.2, 0.0, top), (hx + hl * 0.2, 0.0, top + 5.0), 0.18, "hull_white", n=8)
    if detail == "full":
        box(p, (hx + hl * 0.2, 0.0, top + 3.6), (0.2, B * 0.5, 0.2), "hull_white")
        x0, x1 = (hx + hl / 2 + 3.0, L * 0.86) if aft else (L * 0.1, hx - hl / 2 - 3.0)
        n = max(1, int((x1 - x0) / 14.0))
        for k in range(n):                                              # hatch covers / deck boxes
            cx = x0 + (x1 - x0) * (k + 0.5) / n
            box(p, (cx, 0.0, deck + 0.6), ((x1 - x0) / n - 1.5, B * 0.62, 1.2), "hull_white" if k % 2 else "galv")
        # rudder and propeller under the cut-up stern
        box(p, (L * 0.035, 0.0, D * 0.2), (L * 0.022, 0.25, D * 0.34), "hull_red")
        cylinder(p, (L * 0.055, 0.0, D * 0.16), (L * 0.062, 0.0, D * 0.16), min(D * 0.14, 2.6), "galv", n=20)
        cylinder(p, (L * 0.062, 0.0, D * 0.16), (L * 0.12, 0.0, D * 0.2), 0.25, "hull_red", n=8)
        for sy in (-1, 1):                                              # bulwark rail along the deck edge
            for i in range(0, ns - 3, 1):
                a, b2 = P[i, -1], P[i + 1, -1]
                p.face([(a[0], sy * a[1], a[2]), (b2[0], sy * b2[1], b2[2]), (b2[0], sy * b2[1], b2[2] + 1.0),
                        (a[0], sy * a[1], a[2] + 1.0)][::sy], "hull_blue")
                p.face([(a[0], sy * a[1], a[2]), (b2[0], sy * b2[1], b2[2]), (b2[0], sy * b2[1], b2[2] + 1.0),
                        (a[0], sy * a[1], a[2] + 1.0)][::-sy], "hull_white")
    return p


def vessel_place(d: dict):
    """(x of the stern, z of the keel) of the vessel in the dock, bow towards the head."""
    b, v = d["basin"], d["vessel"]
    return b["length"] - v["stern_gap"], -b["depth"] + d["blocks"]["keel_height"]


def _hull_bottom(P, x_frac: float, y: float) -> float:
    """Height of the hull's bottom above the keel line at a station and half-breadth (for the bilge blocks)."""
    ns = P.shape[0]
    i = min(ns - 1, max(0, int(round(x_frac * (ns - 1)))))
    ys, zs = P[i, :, 1], P[i, :, 2]
    if y >= ys[-1]:
        return float("nan")
    return float(np.interp(y, ys, zs))


def blocks_part(d: dict, detail="full") -> Part:
    p = Part("blocks")
    b, v, bl = d["basin"], d["vessel"], d["blocks"]
    if not v:
        return p
    xs, zk = vessel_place(d)
    P = hull_points(v)
    floor = -b["depth"]
    h = bl["keel_height"]
    n = int(v["length"] * 0.86 / bl["keel_spacing"])
    for k in range(n):
        f = 0.10 + 0.86 * (k + 0.5) / n
        x = xs - f * v["length"]
        rise = _hull_bottom(P, f, 0.0)
        top = h + (rise if rise == rise else 0.0)
        if top > h + 0.6:
            continue                                                   # the keel has risen: no block there
        box(p, (x, 0.0, floor + (top - 0.3) / 2), (1.1, 0.9, top - 0.3), "dock_concrete")
        box(p, (x, 0.0, floor + top - 0.15), (1.2, 0.6, 0.3), "keel_wood")
    if bl["bilge_rows"]:
        y = v["beam"] * 0.33
        m = int(v["length"] * 0.5 / bl["bilge_spacing"])
        for k in range(m):
            f = 0.25 + 0.5 * (k + 0.5) / m
            x = xs - f * v["length"]
            rise = _hull_bottom(P, f, y)
            if rise != rise or rise > 1.2:
                continue
            top = h + rise
            for sy in (-1, 1):
                box(p, (x, sy * y, floor + (top - 0.35) / 2), (1.0, 1.0, top - 0.35), "dock_concrete")
                box(p, (x, sy * y, floor + top - 0.175), (0.6, 1.1, 0.35), "keel_wood")
    return p


def crane_part(d: dict, c: dict, detail="full") -> Part:
    """A level-luffing portal jib crane on rails (all made up): portal on four bogies, a slewing house on a ring,
    an A-frame, the jib, rope and hook."""
    p = Part(c["name"])
    b = d["basin"]
    y_near, y_far = rails(d, c)
    s = 1.0 if y_far > y_near else -1.0
    g = c["gauge"]
    x = 8.0 + (b["length"] - 16.0) * c["at"]
    base = g * 0.9
    ph = c["portal"]
    yc = (y_near + y_far) / 2
    col = "crane_green"
    for sx in (-1, 1):
        for y in (y_near, y_far):
            box(p, (x + sx * base / 2, y, 0.45), (2.2, 0.7, 0.9), "steel_dark")                     # bogie
            box(p, (x + sx * base / 2, y, 0.9 + (ph - 0.9) / 2), (0.9, 0.9, ph - 0.9), col)         # leg
        box(p, (x + sx * base / 2, yc, ph - 0.6), (0.9, g, 1.2), col)
    for y in (y_near, y_far):
        box(p, (x, y, ph - 0.6), (base, 0.9, 1.2), col)
    box(p, (x, yc, ph + 0.15), (base * 0.8, g * 0.8, 0.3), col)
    cylinder(p, (x, yc, ph + 0.3), (x, yc, ph + 1.5), min(base, g) * 0.3, "steel_dark", n=20)       # slew ring
    a = math.radians(c["slew"])
    out = np.array([math.sin(a) * 0.0 - 0.0, 0.0, 0.0])
    # the jib points towards the dock (−s·y) turned by the slew angle
    dirv = np.array([math.sin(a), -s * math.cos(a), 0.0])
    side = np.array([dirv[1], -dirv[0], 0.0])
    del out
    hz = ph + 1.5

    def local(u, w, z):
        q = np.array([x, yc, hz]) + dirv * u + side * w
        return (q[0], q[1], q[2] + z)

    def lbox(u0, u1, w, z0, z1, key):
        vs = [local(u, ww, z) for z in (z0, z1) for u, ww in ((u0, -w), (u1, -w), (u1, w), (u0, w))]
        i0 = len(p.V)
        p.V.extend(vs)
        for f in ((3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            p.F.append(tuple(i0 + i for i in f))
            p.M.append(key)

    hl = max(6.0, g * 0.85)
    lbox(-hl * 0.62, hl * 0.38, hl * 0.3, 0.0, 3.4, "crane_white")                                 # machine house
    lbox(-hl * 0.62, -hl * 0.3, hl * 0.32, 0.0, 2.2, "steel_dark")                                 # counterweight
    lbox(hl * 0.38, hl * 0.38 + 2.0, 1.1, 1.2, 3.6, "glass" if detail == "full" else "crane_white")  # cab
    jl = c["jib"]
    lu = math.radians(c["luff"])
    foot = local(hl * 0.3, 0.0, 3.4)
    tip = (foot[0] + dirv[0] * jl * math.cos(lu), foot[1] + dirv[1] * jl * math.cos(lu), foot[2] + jl * math.sin(lu))
    top = local(-hl * 0.25, 0.0, 3.4 + jl * 0.42)
    if detail == "full":
        for w in (-1.0, 1.0):                                                                       # jib chords
            f = (foot[0] + side[0] * w * 1.1, foot[1] + side[1] * w * 1.1, foot[2])
            cylinder(p, f, (tip[0] + side[0] * w * 0.3, tip[1] + side[1] * w * 0.3, tip[2]), 0.22, col, n=6)
            cylinder(p, f, (tip[0] + side[0] * w * 0.3, tip[1] + side[1] * w * 0.3, tip[2] + 0.0), 0.0, col, n=3)
            cylinder(p, local(-hl * 0.25, w * 1.2, 3.4), top, 0.2, col, n=6)                         # A-frame
            cylinder(p, local(hl * 0.2, w * 1.2, 3.4), top, 0.2, col, n=6)
        m = int(jl / 3.0)
        for k in range(1, m):                                                                       # lacing
            t = k / m
            wv = 1.1 - 0.8 * t
            q = np.array(foot) + (np.array(tip) - np.array(foot)) * t
            cylinder(p, tuple(q + side * wv), tuple(q - side * wv), 0.09, col, n=4)
        cylinder(p, top, tip, 0.05, "rope", n=4)
    else:
        cylinder(p, foot, tip, 0.5, col, n=6)
        cylinder(p, local(0.0, 0.0, 3.4), top, 0.3, col, n=6)
    hook_z = max(-b["depth"] + 6.0, 3.0) if abs(tip[1]) < b["width"] / 2 else 4.0
    cylinder(p, tip, (tip[0], tip[1], hook_z + 1.2), 0.04, "rope", n=4)
    box(p, (tip[0], tip[1], hook_z + 0.6), (0.7, 0.5, 1.2), "yellow")
    return p


def furniture_part(d: dict, detail="full") -> Part:
    """Rails, bollards, guard rails along the cope, the dock's number plates – what makes a dock side read as one."""
    p = Part("dockside")
    b = d["basin"]
    L, W = b["length"], b["width"]
    for c in d["cranes"]:
        for y in rails(d, c):
            box(p, (L / 2, y, 0.04), (L - 6.0, 0.09, 0.08), "rail")
            for xe in (3.0, L - 3.0):
                box(p, (xe, y, 0.4), (0.5, 0.5, 0.8), "yellow")                                     # buffers
    if detail != "full":
        return p
    sp = d["bollards"]["spacing"]
    n = max(2, int(L / sp))
    for k in range(n + 1):
        x = 2.0 + (L - 4.0) * k / n
        for sy in (-1, 1):
            cylinder(p, (x, sy * (W / 2 + 1.0), 0.0), (x, sy * (W / 2 + 1.0), 0.45), 0.2, "steel_dark", n=10)
            cylinder(p, (x, sy * (W / 2 + 1.0), 0.45), (x, sy * (W / 2 + 1.0), 0.6), 0.3, "steel_dark", n=10)
    if d.get("rail"):
        for sy in (-1, 1):                                                                         # guard rail
            y = sy * (W / 2 + 0.25)
            for z in (0.55, 1.1):
                box(p, (L / 2, y, z), (L, 0.05, 0.05), "yellow")
            for x in np.arange(0.0, L + 0.01, 2.5):
                box(p, (x, y, 0.55), (0.06, 0.06, 1.1), "yellow")
        for z in (0.55, 1.1):
            box(p, (-0.25, 0.0, z), (0.05, W + 0.5, 0.05), "yellow")
        for y in np.arange(-W / 2, W / 2 + 0.01, 2.5):
            box(p, (-0.25, y, 0.55), (0.06, 0.06, 1.1), "yellow")
    # depth marks on the head wall (white boards)
    for k in range(1, int(b["depth"] / 2) + 1):
        box(p, (b["steps"] * b["step_width"] + 0.03, 0.0, -b["depth"] + 2.0 * k), (0.04, 1.2, 0.25), "sign")
    return p


def pump_place(d: dict):
    """(x, y, turn) of the pump house's own origin on the apron."""
    ph = d["pump_house"]
    w = ph["workshop"]
    lx = max(n[0] for n in w["nodes"].values())
    ly = max(n[1] for n in w["nodes"].values())
    b = d["basin"]
    near = b["width"] / 2 + 3.0
    for c in d["cranes"]:
        if c["side"] == ph["side"]:
            near = max(near, abs(rails(d, c)[1]) + 2.5)
    x = b["length"] * ph["at"] - lx / 2
    return (x, near, 0.0) if ph["side"] == "y1" else (x, -near - ly, 0.0)


def parts(d: dict, detail: str = "full") -> dict:
    out = {"basin": basin_part(d), "water": water_part(d), "gate": gate_part(d, detail),
           "blocks": blocks_part(d, detail), "dockside": furniture_part(d, detail)}
    for k, c in enumerate(d["cranes"]):
        out[f"crane {k}"] = crane_part(d, c, detail)
    return out


def triangles(ps: dict) -> int:
    return sum(p.tris() for p in ps.values())
