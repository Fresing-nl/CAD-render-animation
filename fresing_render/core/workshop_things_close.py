"""The things in a workshop close up (task 0860d; the rule: ``tasks/0918-close-up-for-what-stands-beside.md``): what a photo from
0.5 – 5 m shows. Pure Python and numpy; ``blender/maker_workshop_things.close_mesh`` makes the mesh.

``form(kind, look, …)`` and ``load_form(which)`` draw from the same choices as the near form (``workshop_things.close_shapes``
gives them as ``Detail``s), so nothing moves, grows or changes when the level does. ``@draws(name)`` = who draws a Detail.
This file: the small things and the kinds the generator places first; ``workshop_things_close_b.py``: the others.
Real sizes from makers' sheets and standards (named in the task's report), our own design, no maker's mark.
"""

from __future__ import annotations

import math

import numpy as np

from . import surroundings as sur
from . import workshop_things as T
from .close_draw import Form, along, arc, back, circle, front, move, noise1, oblong, right, turn

DOWN, UP, OUT, IN = (0, 0, -1), (0, 0, 1), (0, -1, 0), (0, 1, 0)
DRAW: dict = {}

# more materials than the near form has: (how, colour, roughness, wear), as ``workshop_things.MATS``
MATS = {
    "case_blue": ("plastic", (0.05, 0.16, 0.36), 0.5, 0.2), "case_black": ("plastic", (0.055, 0.055, 0.06), 0.5, 0.2),
    "board": ("card", (0.70, 0.565, 0.42), 0.85, 0.3), "ink": ("plain", (0.06, 0.06, 0.07), 0.6, 0.0), "stamp": ("plain", (0.16, 0.09, 0.06), 0.9, 0.0),
    "weld": ("weld", (0.5, 0.48, 0.46), 0.42, 0.0), "dark": ("plain", (0.03, 0.03, 0.035), 0.8, 0.0),
    "blocks": ("chipboard", (0.66, 0.50, 0.33), 0.9, 0.3), "nail": ("metal", (0.52, 0.52, 0.53), 0.4, 0.6),
    "ash": ("wood", (0.80, 0.63, 0.42), 0.42, 0.15), "coffee": ("plain", (0.10, 0.05, 0.025), 0.08, 0.0),
    "disc": ("rubber", (0.16, 0.13, 0.11), 0.9, 0.0), "cable": ("rubber", (0.07, 0.07, 0.075), 0.55, 0.0),
    "glass": ("bright", (0.6, 0.62, 0.65), 0.08, 0.0), "blue_ink": ("plain", (0.10, 0.16, 0.42), 0.6, 0.0),
    "red_ink": ("plain", (0.72, 0.10, 0.07), 0.6, 0.0), "foam": ("rubber", (0.09, 0.09, 0.10), 0.95, 0.0),
    "print_white": ("plain", (0.86, 0.86, 0.84), 0.6, 0.0), "line_light": ("glow", (0.75, 0.80, 0.84), 0.2, 0.0),
    "line_orange": ("glow", (0.92, 0.55, 0.18), 0.2, 0.0), "key": ("plastic", (0.075, 0.075, 0.08), 0.55, 0.1),
    "sew": ("cloth", (0.86, 0.84, 0.78), 0.9, 0.0), "tread": ("rubber", (0.30, 0.31, 0.33), 0.7, 0.0),
    "galvanized": ("zinc", (0.68, 0.70, 0.71), 0.42, 0.25), "aluminium": ("metal", (0.80, 0.81, 0.82), 0.32, 0.05),
    "trolley_red": ("paint", "RAL 3020", 0.30, 0.35), "trolley_grey": ("paint", "RAL 7016", 0.38, 0.35),
    "bottle_grey": ("paint", "RAL 7037", 0.42, 0.65), "shoulder_white": ("paint", "RAL 9010", 0.38, 0.45),
    "shoulder_green": ("paint", "RAL 6001", 0.38, 0.45), "shoulder_maroon": ("paint", "RAL 3009", 0.38, 0.45),
    "shoulder_black": ("paint", "RAL 9005", 0.38, 0.45), "ibc_tank": ("tank", (0.90, 0.91, 0.89), 0.38, 0.2),
    "ibc_cap": ("plastic", (0.08, 0.10, 0.45), 0.4, 0.2), "ibc_valve": ("plastic", (0.05, 0.05, 0.055), 0.45, 0.2),
}
# how the near form's materials look close by (the others keep their way)
HOW = {"plain": "plastic", "chips": "metal"}
SPECIAL = {"mill_steel": "mill", "zinc": "zinc", "chrome": "bright", "bench_top": "bench", "rubber": "rubber", "tape": "tape", "paper": "paper",
           "scrap": "mill", "brass": "bright", "copper": "metal", "ply": "wood"}


#: a library prop's Close-up form (task 0918: ``props_detail.CLOSE``) in the looks of this module, by its own names
PROP_LOOKS = {
    "red": ("paint", "RAL 3020", 0.27, 0.35), "grey": ("paint", "RAL 7016", 0.36, 0.35), "steel": ("metal", (0.80, 0.81, 0.82), 0.28, 0.1),
    "zinc": ("zinc", (0.68, 0.70, 0.71), 0.42, 0.25), "rubber": ("rubber", (0.045, 0.045, 0.045), 0.8, 0.0),
    "tyre": ("rubber", (0.20, 0.20, 0.21), 0.6, 0.0), "dark": ("plain", (0.03, 0.03, 0.035), 0.5, 0.0), "paper": ("paper", (0.92, 0.92, 0.90), 0.75, 0.0),
}


def spec(key: str) -> tuple | None:
    """(how, colour, roughness, wear) of a piece's material, close by."""
    if key in MATS:
        return MATS[key]
    if key not in T.MATS:
        return None
    how, colour, rough, wear = T.MATS[key]
    return SPECIAL.get(key, HOW.get(how, how)), colour, rough, wear


def draws(*names):
    def put(fn):
        for n in names:
            DRAW[n] = fn
        return fn
    return put


def form(kind: str, look: int = 0, length=None, depth=None, height=None, levels: int = 0) -> Form:
    """A thing close up, in its own frame (as ``workshop_things.shapes``)."""
    from . import workshop_things_close_b  # noqa: F401  (its drawings)
    f = Form(T._seed("close", kind, look))
    draw(f, [T.close_shapes(kind, look, length, depth, height, levels)])
    return f


def load_form(which: int) -> Form:
    f = Form(T._seed("close load", which))
    draw(f, [T.close_load_shapes(which)])
    return f


def draw(f: Form, shapes) -> None:
    for s in shapes:
        if isinstance(s, T.Detail):
            with f.at(move(*s.at)):
                fn = DRAW.get(s.name)
                fn(f, s) if fn else draw(f, s.near)
        else:
            plain(f, s)


def plain(f: Form, s) -> None:
    """A near shape that has no drawing of its own: the same body with a real edge."""
    if isinstance(s, sur.Box):
        thin = min(s.sx, s.sy, s.sz)
        f.box(s.mat, s.x, s.y, s.z, s.sx, s.sy, s.sz, min(0.002, thin * 0.3), 2 if thin > 0.008 else 1, s.rot, 0.006 if thin > 0.02 else 0.0)
    elif isinstance(s, sur.Beam):
        f.bar(s.mat, s.p0, s.p1, s.w, s.h, min(0.002, min(s.w, s.h) * 0.3))
    elif isinstance(s, sur.Tube):
        f.rod(s.mat, s.p0, s.p1, s.r, max(12, min(40, s.seg * 2)))
    elif isinstance(s, sur.Sphere):
        f.ball(s.mat, s.c, s.r, 18)
    elif isinstance(s, sur.Loft):
        P = np.asarray(s.rings, float)
        f.sheet(s.mat, P, 0.0, 60.0, s.closed)


def shell(f: Form, mat, rings, n=5, caps=(True, True), sharp=38.0, bend=None):
    """A body from rounded rectangles over each other: ``rings`` = [(length, depth, corner radius, z)], from outside below up
    and, for something open, down again inside."""
    P = np.array([np.c_[oblong(w, d, r, n), np.full(4 * max(2, n), z)] for w, d, r, z in rings])
    if bend is not None:
        P = bend(P)
    k, m = P.shape[1], len(P)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(k), indexing="ij")
    i, j = i.ravel(), j.ravel()
    F = [np.stack([i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j], 1)]
    if caps[0]:
        F.append(np.arange(k)[::-1].reshape(1, -1))
    if caps[1]:
        F.append((np.arange(k) + (m - 1) * k).reshape(1, -1))
    V = P.reshape(-1, 3)
    f.mesh(mat, V, F, sharp, None, V[:, [0, 2, 1]] if np.ptp(V[:, 2]) > np.ptp(V[:, 1]) else V)


# ------------------------------------------------------------------------------------------------------ general pieces

@draws("rbox")
def _rbox(f, d):
    mat, x, y, z, sx, sy, sz, r, n = d.args[:9]
    rot = d.args[9] if len(d.args) > 9 else 0.0
    f.box(mat, x, y, z, sx, sy, sz, r, max(2, n + 1), rot, 0.008)


@draws("legs")
def _legs(f, d):
    mat, L, D, h, w = d.args[:5]
    inset = d.args[5] if len(d.args) > 5 else 0.03
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (L / 2 - inset - w / 2), sy * (D / 2 - inset - w / 2)
            f.box(mat, x, y, 0.045, w, w, h - 0.045, 0.004, 3)                 # square tube, its plate above, its foot below
            f.box(mat, x, y, h - 0.005, w * 1.9, w * 1.5, 0.005, 0.001, 1)
            f.weld([(x - w / 2, y - w / 2, h - 0.005), (x + w / 2, y - w / 2, h - 0.005)], 0.003)
            f.weld([(x + sx * w / 2, y - w / 2, h - 0.005), (x + sx * w / 2, y + w / 2, h - 0.005)], 0.003)
            f.box("plastic_black", x, y, 0.041, w * 0.96, w * 0.96, 0.006, 0.0015, 1)
            with f.at(move(x, y, 0)):
                f.thread("zinc", 0.006, 0.00175, 0.012, 0.045, 14)
                f.hexagon("zinc", 0.019, 0.008, 0.030)
                f.lathe("rubber", [(0, 0), (w * 0.50, 0), (w * 0.56, 0.003), (w * 0.56, 0.007), (w * 0.4, 0.012), (0.008, 0.014)], 28)


def grip(f, w, mat="aluminium", tag=True, words=""):
    """A drawer's or bin's pull: a drawn aluminium section over its whole width, a label under its window. Frame: x along,
    y up, z out."""
    f.profile(mat, [(0, 0), (0.0045, 0), (0.0045, 0.010), (0.013, 0.0165), (0.0175, 0.0165), (0.0175, 0.0135), (0.0195, 0.0135), (0.0195, 0.0195),
                    (0.0115, 0.0195), (0.0025, 0.0125), (0.0025, 0.021), (0, 0.021)], (w / 2, 0, 0), (-w / 2, 0, 0), (0, 1, 0))
    for s in (-1, 1):
        f.box("plastic_grey", s * (w / 2 + 0.001), 0.0105, 0.009, 0.0022, 0.022, 0.0195, 0.0008, 1, mid=True)
    if tag:
        with f.at(move(-w * 0.5 + 0.05, 0.0055, 0.0047)):
            f.label(0.075, 0.0095, (), False)
            f.text("ink", words, 0.0052, 0, 0, 0.0005, most=0.066)


WORDS = ("SPANNERS 6-32", "DRILLS 1-13", "TAPS M3-M16", "FILES", "GAUGES", "CLAMPS", "HEX KEYS", "REAMERS", "PUNCHES", "INSERTS", "SAW BLADES", "O-RINGS",
         "BOLTS M8", "FITTINGS", "SPARES", "CUTTERS")


@draws("drawers")
def _drawers(f, d):
    mat, face, x, y, z, w, dp, h, rows = d.args[:9]
    fy, t, rng = y - dp / 2, 0.012, f.rng
    pulled = T.pulled_drawer(x, w, dp, h, rows)
    # the carcass: sheet sides, back, top and floor with folded front edges, dark inside
    for s in (-1, 1):
        f.box(mat, x + s * (w / 2 - t / 2), y, z, t, dp, h, 0.0022, 2)
    f.box(mat, x, y + dp / 2 - 0.003, z + 0.001, w - 2 * t, 0.004, h - 0.002, 0.0005, 1)
    f.box(mat, x, y, z + h - 0.016, w - 2 * t + 0.001, dp, 0.016, 0.002, 2)
    f.box(mat, x, y, z, w - 2 * t + 0.001, dp, 0.014, 0.002, 2)
    f.box("dark", x, y + 0.03, z + 0.014, w - 2 * t, dp - 0.08, h - 0.032, 0.001, 1, wear=0)
    total, at = sum(rows), z + h - 0.02
    for i, r in enumerate(rows):
        dh = (h - 0.04) * r / total
        at -= dh
        o = T.PULLED if i == pulled else 0.0
        fw, fh = w - 0.03, dh - 0.005
        with f.at(front(x, fy - o, at + 0.0025)):
            f.box(face, 0, fh / 2, 0.003, fw, fh, 0.0165, 0.0022, 3, mid=True)
            with f.at(move(0, fh - 0.0235, 0.0112)):
                grip(f, fw - 0.006, words=rng.choice(WORDS))
        if i == 0:                                                       # its lock
            with f.at(front(x + w / 2 - 0.035, fy - o - 0.0113, at + dh * 0.36)):
                _lock(f, 0.0095)
        if o:                                                            # left open: sides, floor, what is in it, its runners
            top = at + dh - 0.03
            for s in (-1, 1):
                sx = x + s * (w / 2 - 0.030)
                f.box("steel_light", sx, fy - o / 2 + 0.12, at + 0.012, 0.0018, o + 0.24, top - at - 0.012, 0.0006, 1)
                f.rod("steel_light", (sx, fy - o + 0.004, top), (sx, fy + 0.2, top), 0.0022, 10)
                zr = at + dh * 0.42
                with f.at(move(x + s * (w / 2 - 0.0215), 0, 0)):         # the runner: rail in rail, its balls in their cage
                    f.box("zinc", s * 0.0052, fy - o / 2 + 0.14, zr - 0.0225, 0.0016, o + 0.28, 0.045, 0.0004, 1)
                    f.box("zinc", -s * 0.0048, fy - o / 2 + 0.10, zr - 0.0165, 0.0014, o + 0.17, 0.033, 0.0004, 1)
                    for e in (-1, 1):
                        f.box("zinc", s * 0.001, fy - o / 2 + 0.14, zr + e * 0.0215 - 0.0008, 0.0085, o + 0.28, 0.0016, 0.0004, 1)
                        for k in range(6):
                            f.ball("chrome", (s * 0.001, fy - o * 0.75 + 0.014 * k, zr + e * 0.0182), 0.0024, 10)
                    f.screw((-s * 0.0056, fy - o + 0.05, zr), (-s, 0, 0), 0.007)
            f.box("steel_light", x, fy - o / 2 + 0.12, at + 0.010, w - 0.062, o + 0.24, 0.002, 0.0005, 1)
            f.box("foam", x, fy - o / 2 + 0.12, at + 0.012, w - 0.068, o + 0.23, 0.007, 0.002, 1)
            k, sx = 0, x - w / 2 + 0.07
            while sx < x + w / 2 - 0.06:                                 # tools lying side by side in it
                with f.at(move(sx, fy - o + 0.022, at + 0.020, math.pi / 2)):
                    (_spanner_at if k % 3 else _driver_at)(f, 0.13 + 0.01 * (k % 5))
                sx += 0.034 if k % 3 else 0.042
                k += 1


def _lock(f, r=0.009):
    """A cylinder lock, z out."""
    f.lathe("chrome", [(r * 1.25, 0), (r * 1.25, 0.002), (r * 1.1, 0.003), (r, 0.003), (r, 0.0022), (r * 0.85, 0.0022), (r * 0.8, 0.0034), (0, 0.0034)], 28)
    f.box("dark", 0, 0, 0.00335, r * 0.22, r * 0.95, 0.0002, 0.0, 1, 0.12)


# ------------------------------------------------------------------------------------------------------------ hand tools

def _spanner_at(f, ln, mat="chrome"):
    """A combination spanner lying along x from 0 (its open jaw) to ``ln`` (its ring), its flat side up."""
    af = ln * 0.085
    R, t = af * 1.12, max(0.0035, ln * 0.030)
    a = math.radians(15)                                                 # the jaw stands 15 degrees off
    with f.at(move(R * 0.9, 0, 0, a)):
        o = arc(0, 0, R, 41, 319, 26)
        q = af / 2
        o = o[:0] + arc(0, 0, R, 33, 327, 28) + [(R * 0.86, -q), (-af * 0.16, -q), (-af * 0.42, -q * 0.55), (-af * 0.42, q * 0.55), (-af * 0.16, q), (R * 0.86, q)]
        f.plate(mat, o, t, t * 0.16)
    x0, x1, w = R * 1.75, ln - af * 0.75, af * 0.52
    n = 15
    P = np.stack([np.linspace(x0 - R * 0.35, x1, n), np.zeros(n), np.linspace(t * 0.45, t * 0.62, n)], 1)
    sec = np.array([(-w, -0.30), (-w * 0.93, -0.42), (w * 0.93, -0.42), (w, -0.30), (w, 0.30), (w * 0.93, 0.42), (w * 0.62, 0.42), (w * 0.52, 0.26), (-w * 0.52, 0.26),
                    (-w * 0.62, 0.42), (-w * 0.93, 0.42), (-w, 0.30)]) * np.array((0.62, t))
    f.sweep(mat, P, sec, scale=np.linspace(1.12, 0.92, n), sharp=30)
    with f.at(move(ln, 0, 0)):
        k = 48
        g = np.arange(k) * 2 * math.pi / k
        hole = np.stack([np.cos(g), np.sin(g)], 1) * (af * 0.50 * (1 + 0.055 * np.abs(((g * 12 / (2 * math.pi)) % 1) - 0.5) * 2))[:, None]
        f.plate(mat, circle(af * 0.80, 40), t * 1.25, t * 0.2, 0.0, 40, hole)
    f.text("dark", str(max(6, int(ln * 85))), af * 0.42, (x0 + x1) / 2, 0, t * 0.80, 0.00005)


@draws("spanner")
def _spanner(f, d):
    x, y, z, ln = d.args[:4]
    if len(d.args) > 4 and not d.args[4]:
        with f.at(move(x - ln / 2, y, z)):
            _spanner_at(f, ln)
        return
    m = np.array(((0, 1, 0, x), (0, 0, -1, y + 0.004), (-1, 0, 0, z + 0.012), (0, 0, 0, 1)), float)     # hangs down, its jaw above
    with f.at(m):
        _spanner_at(f, ln)
    _hook(f, x, y + 0.014, z + 0.004)


def _hook(f, x, y, z, reach=0.022):
    """A wire hook in the perforated board."""
    f.wire("zinc", [(x, y + 0.010, z), (x, y, z), (x, y - reach * 0.6, z - 0.002), (x, y - reach, z + 0.004), (x, y - reach * 1.02, z + 0.012)], 0.0019, 8, 4)
    f.box("zinc", x, y + 0.0055, z - 0.012, 0.016, 0.0012, 0.022, 0.0004, 1)


def _driver_at(f, ln, mat=None):
    """A screwdriver lying along x, its tip at 0, on z = 0."""
    mat = mat or f.rng.choice(("handle_red", "handle_yellow", "box_blue", "plastic_black"))
    gl, r = ln * 0.42, 0.0135
    with f.at(move(0, 0, r)):
        _driver(f, ln - gl, gl, r, mat)


def _driver(f, shank, gl, r, mat):
    """Along x: the blade from 0, the handle at the end."""
    f.rod("chrome", (0.008, 0, 0), (shank + 0.01, 0, 0), 0.0030, 14)
    f.box("chrome", 0.006, 0, 0, 0.014, 0.0062, 0.0011, 0.0002, 1, mid=True)

    def flute(a, z):
        return 1 - 0.10 * np.clip(np.cos(a * 6), 0, 1) ** 2 * (1.0 if gl * 0.22 < z < gl * 0.86 else 0.0)
    f.lathe(mat, [(0.004, 0), (r * 0.62, 0.001), (r * 0.72, gl * 0.05), (r * 0.60, gl * 0.12), (r * 0.62, gl * 0.18), (r * 0.92, gl * 0.26), (r, gl * 0.4), (r, gl * 0.72),
                  (r * 0.94, gl * 0.86), (r * 0.8, gl * 0.95), (r * 0.45, gl), (0, gl)], 36, (shank, 0, 0), (shank + 1, 0, 0), 50, flute)
    f.lathe("plastic_black", [(r * 0.63, 0), (r * 0.70, 0.001), (r * 0.70, gl * 0.05), (r * 0.62, gl * 0.055)], 24, (shank + gl * 0.115, 0, 0), (shank + 1, 0, 0))


@draws("hammer")
def _hammer(f, d):
    x, y, z = d.args[:3]
    lying = len(d.args) > 3 and not d.args[3]
    if lying:
        m = move(x - 0.15, y, z + 0.0135)
    else:
        m = np.array(((0, 1, 0, x), (0, 0, -1, y), (1, 0, 0, z - 0.33), (0, 0, 0, 1)), float)             # hangs by its head
    with f.at(m):                                                        # along x: the end of the handle at 0, the head at 0.3
        n = 26
        s = np.linspace(0, 0.312, n)
        w = np.interp(s, [0, 0.006, 0.02, 0.09, 0.16, 0.25, 0.30, 0.312], [0.012, 0.0155, 0.0162, 0.0145, 0.0120, 0.0100, 0.0098, 0.0096])
        P = np.stack([s, np.zeros(n), np.zeros(n)], 1)
        f.sweep("ash", P, circle(1.0, 20, 0, 0.72), scale=w, sharp=60)
        with f.at(move(0.295, 0, 0)):
            f.box("mill_steel", 0, -0.012, 0, 0.027, 0.052, 0.026, 0.003, 3, mid=True)
            # its face to −y, the peen a wedge to +y
            f.lathe("bare_steel", [(0.0, 0.0), (0.0128, 0.0), (0.0146, 0.002), (0.0146, 0.016), (0.0128, 0.020)], 28, (0, -0.0555, 0), (0, 1, 0))
            q = [(0.0128, 0.013), (0.0125, 0.012 + 0.012), (0.0055, 0.050), (0.0022, 0.0545)]
            P = np.array([[(sx * 0.0135 * (1 - 0.1 * i / 3), yy, sz * zz) for sx, sz in ((1, -1), (1, 1), (-1, 1), (-1, -1))] for i, (zz, yy) in enumerate(q)])
            V = P.reshape(-1, 3)
            F = [np.array([(4 * i + j, 4 * i + (j + 1) % 4, 4 * i + 4 + (j + 1) % 4, 4 * i + 4 + j) for i in range(3) for j in range(4)])[:, ::-1], np.array([[12, 13, 14, 15]])[:, ::-1]]
            f.mesh("mill_steel", V, F, 20, np.r_[np.zeros(8), np.ones(8)])
            f.box("steel_black", 0.0172, 0, 0, 0.0012, 0.013, 0.0032, 0.0002, 1, mid=True)
    if not lying:
        _hook(f, x - 0.018, y + 0.014, z - 0.055)
        _hook(f, x + 0.018, y + 0.014, z - 0.055)


@draws("grinder")
def _grinder(f, d):
    x, y, z, rot = d.args
    with f.at(move(x, y, z, rot)):
        zc = 0.045
        body = [(0.0, 0), (0.021, 0), (0.0235, 0.002), (0.0245, 0.012), (0.0225, 0.03), (0.0225, 0.055), (0.0265, 0.066), (0.0305, 0.078), (0.0315, 0.09), (0.0315, 0.27),
                (0.029, 0.281), (0.026, 0.285)]
        f.lathe("case_blue", body[8:], 40, (-0.2, 0, zc), (1, 0, zc), 35)
        f.lathe("plastic_black", body[:9], 36, (-0.2, 0, zc), (1, 0, zc), 40)
        for k in range(12):                                              # vents round the back, ribs on the grip
            a = 2 * math.pi * k / 12
            c, s = math.cos(a), math.sin(a)
            f.bar("dark", (-0.108, 0.0312 * c, zc + 0.0312 * s), (-0.092, 0.0316 * c, zc + 0.0316 * s), 0.0036, 0.0011, 0.0004, 1, (0, c, s), 0)
        for k in range(7):
            f.lathe("plastic_black", [(0.0222, 0), (0.0238, 0.001), (0.0238, 0.0025), (0.0222, 0.0035)], 28, (-0.170 + 0.0052 * k, 0, zc), (1, 0, zc))
        f.box("plastic_black", -0.02, 0, zc + 0.030, 0.034, 0.015, 0.0055, 0.002, 2)                 # its switch
        f.box("plastic_grey", -0.026, 0, zc + 0.0345, 0.012, 0.010, 0.0028, 0.001, 1)
        with f.at(move(0.03, 0, 0)):
            with f.at(front(0, -0.0312, zc)):
                f.label(0.05, 0.026, ("AG 125", "850 W 11000/MIN"), False, "print_white", "ink")
        # the gear head: a casting with four screws, its spindle down, guard, disc and flange nut
        shell(f, "bare_steel", [(0.052, 0.050, 0.012, zc - 0.028), (0.064, 0.060, 0.016, zc - 0.022), (0.070, 0.062, 0.018, zc - 0.004), (0.068, 0.060, 0.018, zc + 0.012),
                                (0.054, 0.048, 0.018, zc + 0.026), (0.030, 0.026, 0.012, zc + 0.030)], 6, bend=lambda P: P + np.array((0.12, 0, 0)))
        for sy in (-1, 1):
            for sz in (-1, 1):
                f.screw((0.0865, sy * 0.024, zc + sz * 0.021), (-1, 0, 0.0), 0.007, "zinc")
        f.rod("plastic_black", (0.128, 0, zc + 0.029), (0.128, 0, zc + 0.0355), 0.008, 18)
        f.lathe("steel_grey", [(0.0, 0.0), (0.028, 0), (0.0295, 0.0015), (0.0295, 0.008), (0.0, 0.008)], 32, (0.12, 0, 0.0105), (0.12, 0, 1))
        a = np.radians(np.linspace(75, 285, 40))
        P = np.array([[(0.12 + r * math.cos(q), r * math.sin(q), zz) for q in a] for r, zz in ((0.024, 0.0185), (0.066, 0.0185), (0.0675, 0.017), (0.0675, 0.004), (0.0655, 0.002))])
        f.sheet("zinc", P[::-1], 0.0014, 40)
        f.lathe("disc", [(0, 0.0045), (0.012, 0.0045), (0.013, 0.0052), (0.060, 0.0052), (0.0625, 0.0060), (0.0625, 0.0110), (0, 0.0110)], 56, (0.12, 0, 0), (0.12, 0, 1))
        f.lathe("mill_steel", [(0, 0.0005), (0.013, 0.0005), (0.0145, 0.002), (0.0145, 0.0048), (0.012, 0.0055)], 28, (0.12, 0, 0), (0.12, 0, 1))
        # the side handle
        q = [(0.0085, 0), (0.0135, 0.002), (0.0135, 0.006), (0.0112, 0.011)]
        for k in range(6):
            q += [(0.0128, 0.017 + 0.010 * k), (0.0128, 0.020 + 0.010 * k), (0.0114, 0.0225 + 0.010 * k), (0.0114, 0.0245 + 0.010 * k)]
        f.lathe("plastic_black", q + [(0.0132, 0.080), (0.0142, 0.088), (0.0130, 0.0955), (0.006, 0.0985), (0, 0.099)], 28, (0.112, 0.031, zc + 0.004), (0.112, 1, zc + 0.004), 50)
        # A moulded two-pin plug lying on the bench at the loose end.
        f.box("plastic_black", -0.033, 0.066, 0, 0.054, 0.027, 0.019, 0.005, 3)
        for e in (-1, 1):
            f.rod("chrome", (-0.008, 0.066 + e * 0.0095, 0.009), (0.013, 0.066 + e * 0.0095, 0.009), 0.002, 12)
        # its cable, lying behind it in a loop
        f.lathe("plastic_black", [(0.0062, 0), (0.0082, 0.001), (0.0078, 0.012), (0.0055, 0.034), (0.0042, 0.035)], 18, (-0.199, 0, zc), (-2, 0, zc))
        f.wire("cable", [(-0.225, 0, zc - 0.001), (-0.262, 0.004, zc - 0.012), (-0.285, 0.022, 0.010), (-0.270, 0.052, 0.0045), (-0.215, 0.066, 0.0042), (-0.16, 0.060, 0.0042),
                         (-0.10, 0.071, 0.0042), (-0.055, 0.066, 0.0042)], 0.0040, 10, 8)


@draws("cup")
def _cup(f, d):
    x, y, z = d.args
    with f.at(move(x, y, z, f.rng.uniform(-1, 1))):
        f.lathe("mark_white", [(0, 0.003), (0.027, 0.003), (0.0285, 0), (0.031, 0), (0.0345, 0.004), (0.040, 0.012), (0.0402, 0.093), (0.0392, 0.095), (0.0372, 0.094),
                               (0.0366, 0.090), (0.0362, 0.040)], 40, sharp=50)
        f.lathe("coffee", [(0.0364, 0.058), (0.0355, 0.0572), (0, 0.0572)], 32)
        P = [(0.0385, 0, 0.078), (0.054, 0, 0.083), (0.068, 0, 0.070), (0.069, 0, 0.045), (0.056, 0, 0.026), (0.0375, 0, 0.024)]
        from .close_draw import curve
        f.sweep("mark_white", curve(P, 6), circle(0.0036, 14, 0, 0.0062), (0, 1, 0), sharp=70)
        with f.at(front(0, -0.0403, 0.05)):
            f.box("blue_ink", 0, 0, 0, 0.022, 0.022, 0.0003, 0.0001, 1, math.pi / 4)


@draws("vice")
def _vice(f, d):
    """A bench vice, its jaws 150 mm wide, to the front (−y): turning base, two guide bars with the spindle between them,
    knurled jaw plates, an anvil at the back."""
    x, y, z = d.args
    m = "steel_blue"
    with f.at(move(x, y, z)):
        f.lathe(m, [(0, 0), (0.083, 0), (0.085, 0.002), (0.085, 0.009), (0.080, 0.013), (0.066, 0.017), (0.064, 0.023), (0.066, 0.025), (0.066, 0.034), (0.063, 0.036), (0, 0.036)], 56)
        for k in range(3):                                               # lugs with their bolts, two clamping levers
            a = 2 * math.pi * k / 3 + 0.52
            c, s = math.cos(a), math.sin(a)
            f.lathe(m, [(0, 0), (0.0195, 0), (0.021, 0.0015), (0.021, 0.013), (0.018, 0.0155), (0, 0.0155)], 28, (0.079 * c, 0.079 * s, 0), (0.079 * c, 0.079 * s, 1))
            f.bolt((0.079 * c, 0.079 * s, 0.0155), UP, 0.010)
        for s in (-1, 1):
            f.rod("zinc", (s * 0.060, 0.012, 0.030), (s * 0.077, 0.012, 0.030), 0.0055, 16)
            f.rod("chrome", (s * 0.074, -0.022, 0.018), (s * 0.074, 0.052, 0.044), 0.0034, 12)
            f.ball("chrome", (s * 0.074, 0.052, 0.044), 0.0055, 14)
        # the body: a casting that grows from the base into the fixed jaw, the anvil behind it
        shell(f, m, [(0.092, 0.118, 0.034, 0.030), (0.084, 0.112, 0.030, 0.040), (0.080, 0.112, 0.024, 0.058), (0.086, 0.116, 0.018, 0.078), (0.092, 0.120, 0.012, 0.092),
                     (0.092, 0.120, 0.012, 0.106), (0.088, 0.116, 0.010, 0.110)], 7, bend=lambda P: P + np.array((0, 0.030, 0)))
        shell(f, "bare_steel", [(0.072, 0.060, 0.008, 0.108), (0.074, 0.062, 0.008, 0.111), (0.074, 0.062, 0.008, 0.120), (0.070, 0.058, 0.007, 0.123)], 4,
              bend=lambda P: P + np.array((0, 0.056, 0)))
        for jy, out in ((-0.020, -1), (-0.125, 1)):                      # the two jaws: each a casting with shoulders
            n = 21
            u = np.linspace(-0.075, 0.075, n)
            top = 0.160 - 0.016 * (np.abs(u) / 0.075) ** 6
            low = 0.050 + 0.040 * (np.abs(u) / 0.075) ** 1.5
            o = np.r_[np.c_[u, low], np.c_[u, top][::-1]]
            with f.at(front(0, jy + 0.025, 0)):
                f.plate(m, o, 0.050, 0.0045, 0.0, 30)
            face = jy + out * 0.025
            # the hardened plate: a field of small pyramids, two screws
            w, h, px = 0.140, 0.027, 0.0035
            nx, ny = int(w / px), int(h / px)
            gx, gy = np.meshgrid(np.linspace(-w / 2, w / 2, 2 * nx + 1), np.linspace(-h / 2, h / 2, 2 * ny + 1))
            hh = np.where((np.arange(2 * ny + 1)[:, None] % 2 == 1) & (np.arange(2 * nx + 1)[None] % 2 == 1), 0.0012, 0.0)
            fr = front(0, face, 0.1465) if out < 0 else back(0, face, 0.1465)
            with f.at(fr):
                f.box("bare_steel", 0, 0, 0, w, h + 0.001, 0.0065, 0.0008, 1)
                f.sheet("bare_steel", np.stack([gx, gy, 0.0066 + hh], 2), 0, 10)
                for s in (-1, 1):
                    f.lathe("dark", [(0.0052, 0.0), (0.0052, 0.0006), (0, 0.0006)], 18, (s * 0.045, 0, 0.0072), (s * 0.045, 0, 1))
        with f.at(front(0, -0.1505, 0.106)):
            f.text(m, "150", 0.018, 0, 0, 0.0, 0.0018, 0.2)
        # guide bars and the spindle, its thread to be seen between the jaws
        for s in (-1, 1):
            f.rod("bare_steel", (s * 0.030, -0.160, 0.084), (s * 0.030, 0.075, 0.084), 0.0085, 24)
        with f.at(along((0, -0.178, 0.078), (0, 1, 0.078))):
            f.thread("bare_steel", 0.0095, 0.004, 0.0, 0.17, 24, 0.5)
            f.lathe("chrome", [(0.0095, 0), (0.019, 0.001), (0.020, 0.003), (0.020, 0.013), (0.018, 0.015), (0.0095, 0.015)], 32, (0, 0, 0.012), (0, 0, 1))
        f.lathe("chrome", [(0, 0), (0.0125, 0), (0.0145, 0.002), (0.0145, 0.028), (0.0125, 0.031), (0.0105, 0.034), (0.0105, 0.058)], 32, (0, -0.236, 0.078), (0, 1, 0.078))
        a, b = np.array((-0.09, -0.221, 0.094)), np.array((0.09, -0.221, 0.062))
        f.rod("chrome", a, b, 0.0058, 18)
        for p, q in ((a, b), (b, a)):
            f.lathe("chrome", [(0, 0), (0.006, 0.0006), (0.0098, 0.004), (0.0108, 0.009), (0.0098, 0.0135), (0.0058, 0.0165)], 22, p, q, 60)


# ------------------------------------------------------------------------------------------- boxes, tins and what is in them

ITEMS = ("HEX BOLT M8X40", "HEX BOLT M12X60", "NUT M10 ZN", "WASHER 13 ZN", "PIN 8M6X30", "SEAL 40X52X7", "BEARING 20X47", "CLAMP 60-80", "ANCHOR M12", "ELBOW DN25", "VALVE 1/2", "SPRING 2X18",
         "FUSE 16A", "CABLE TIE 200", "CIRCLIP 35", "ROD END M10", "COUPLING 24", "GASKET DN50")


def carton(f, mat, x, y, z, sx, sy, sz, rot, tape=True, ajar=0.0, label=True, sign=False):
    """A folding box: its flaps meet in the middle with a gap, brown tape over it and down the ends, a label, print."""
    rng, t, k = f.rng, 0.0035, 0.0032
    with f.at(move(x, y, z, rot)):
        h = sz - t
        # four walls with soft corners, a hair hollow or full
        n, m = 6, 7
        bulge = rng.uniform(-0.0015, 0.0030)

        def bend(P):
            u = (P[..., 2] - P[0, 0, 2]) / max(1e-9, h)
            q = 1 + bulge * 4 * u * (1 - u) / 0.2
            return np.stack([P[..., 0] * q, P[..., 1] * q, P[..., 2]], 2)

        def out(u):                                                      # where its front face is, at that share of its height
            return sy / 2 * (1 + bulge * 20 * u * (1 - u)) + 0.0006
        shell(f, mat, [(sx, sy, k, 0.0005 + (h - 0.0005) * i / (m - 1)) for i in range(m)], 3, (True, False), 50, bend)
        f.box("dark", 0, 0, h - 0.012, sx - 0.012, sy - 0.012, 0.004, 0.0, 1, wear=0)
        _ = n
        gap = rng.uniform(0.0012, 0.0035)
        for s in (-1, 1):                                                # the long flaps, hinged at the long sides
            w = sy / 2 - gap / 2
            with f.at(move(0, s * sy / 2, h - 0.0002) @ turn("x", -s * (ajar * rng.uniform(0.6, 1.2) + rng.uniform(0, 0.006)))):
                f.box(mat, 0, -s * w / 2, 0, sx - 0.002, w, t, 0.0012, 2, 0, 0.004)
        if tape and not ajar:
            n, tw, down = 60, 0.025, min(0.055, sz * 0.4)
            u = np.r_[[-sx / 2 - 0.0008] * 4, np.linspace(-sx / 2 - 0.0006, sx / 2 + 0.0006, n), [sx / 2 + 0.0008] * 4]
            zz = np.r_[sz - down, sz - down * 0.6, sz - down * 0.25, sz - 0.002, np.full(n, sz + 0.0006), sz - 0.002, sz - down * 0.25, sz - down * 0.6, sz - down]
            zz[4:-4] += np.abs(noise1(rng, n, 0.0005, 9))
            cy = noise1(rng, n + 8, 0.002, 2) + rng.uniform(-0.004, 0.004)
            v = np.linspace(-tw, tw, 5)
            P = np.stack([np.repeat(u[:, None], 5, 1), cy[:, None] + v[None], np.repeat(zz[:, None], 5, 1)], 2)
            f.sheet("tape", P[:, ::-1], 0, 80)
        if label and sz > 0.09:
            lw = min(0.11, sx * 0.5)
            with f.at(front(sx * rng.uniform(0.12, 0.22), -out(0.5) - 0.0002, sz * rng.uniform(0.42, 0.55)) @ turn("z", rng.uniform(-0.03, 0.03))):
                f.label(lw, lw * 0.66, (rng.choice(ITEMS), f"QTY {rng.choice((10, 25, 50, 100, 200))}", f"LOT {rng.randrange(10000, 99999)}"))
        if sign:                                                         # printed: this way up
            for s in (-1, 1):
                with f.at(front(-sx * 0.30 + s * 0.022, -out(0.6), sz * 0.62)):
                    f.plate("ink", [(-0.0035, -0.024), (0.0035, -0.024), (0.0035, 0.004), (0.011, 0.004), (0, 0.022), (-0.011, 0.004), (-0.0035, 0.004)], 0.0003, 0.0001)
            with f.at(front(-sx * 0.30, -out(0.6), sz * 0.62 - 0.032)):
                f.box("ink", 0, 0, 0, 0.07, 0.0022, 0.0003, 0.0001, 1)


def small_parts(f, x, y, z, w, d):
    """Bolts, nuts or washers lying loose, larger ones in a larger bin."""
    size = max(0.85, min(2.1, math.sqrt(w * d / 0.011)))
    n = int(max(18, min(110, w * d / (0.00034 * size * size))))
    rng, what = f.rng, f.rng.choice(("bolt", "bolt", "nut", "washer", "pin"))
    mat, k = rng.choice(("zinc", "zinc", "bare_steel", "brass")), rng.uniform(0.85, 1.2) * size
    f.box("scrap", x, y, z - 0.004, w, d, 0.002, 0, 1, wear=0)
    half = (0.036 if what in ("bolt", "pin") else 0.009) * k             # (so nothing sticks through the wall)
    a, b = max(0.004, w / 2 - half), max(0.004, d / 2 - half)
    for _ in range(n):
        p = move(x + rng.uniform(-a, a), y + rng.uniform(-b, b), z + rng.uniform(0.0, 0.014) * size, rng.uniform(0, 6.3))
        with f.at(p @ turn("y", rng.uniform(1.0, 2.1)) @ turn("z", rng.uniform(0, 6))):
            if what == "bolt":
                f.lathe(mat, [(0, 0), (0.0068 * k, 0), (0.0074 * k, 0.0008), (0.0074 * k, 0.0052 * k), (0.004 * k, 0.0052 * k), (0.004 * k, 0.034 * k), (0, 0.035 * k)], 6)
            elif what == "pin":
                f.lathe(mat, [(0, 0), (0.0036 * k, 0.0005), (0.004 * k, 0.001), (0.004 * k, 0.030 * k), (0, 0.031 * k)], 10)
            else:
                r = 0.0078 * k
                t = 0.0065 * k if what == "nut" else 0.0016
                f.lathe(mat, [(r * 0.52, 0), (r, 0), (r, t), (r * 0.52, t), (r * 0.52, 0)], 6 if what == "nut" else 18)


def open_bin(f, mat, x, y, z, w, d, h, rot, sides=(-1,)):
    """An open-fronted plastic bin with its rim, ribs and label, something in it."""
    rng, t = f.rng, 0.0026
    with f.at(move(x, y, z, rot)):
        low = h * 0.55 if len(sides) == 1 else h                          # its front is cut down

        def cut(P):
            u = np.clip((P[..., 1] + d / 2) / (d * 0.32), 0, 1)
            lim = low + (h - low) * u * u * (3 - 2 * u)
            q = P.copy()
            q[..., 2] = np.minimum(P[..., 2], lim * P[..., 2] / h + (lim - lim * P[..., 2] / h) * (P[..., 2] > h * 0.8))
            return q
        r = 0.010
        shell(f, mat, [(w * 0.90, d * 0.93, r, 0), (w * 0.93, d * 0.95, r, 0.003), (w * 0.965, d * 0.975, r, h - 0.013), (w, d, r, h - 0.012), (w, d, r, h - 0.001), (w - 0.002, d - 0.002, r, h),
                       (w * 0.965 - 2 * t, d * 0.975 - 2 * t, r, h - 0.0005), (w * 0.93 - 2 * t, d * 0.95 - 2 * t, r, 0.006), (w * 0.90 - 2 * t, d * 0.92 - 2 * t, r * 0.8, t)], 5, (True, True), 38, cut)
        for s in (-1, 1):
            for k in range(3):
                f.box(mat, s * (w * 0.965 / 2 - 0.0005), d * (0.0 + 0.16 * k), 0.012, 0.003, 0.004, h * 0.72, 0.001, 1)
        for s in sides:
            fr = front(0, -d * 0.965 / 2 - 0.0012, low * 0.50) if s < 0 else back(0, d * 0.965 / 2 + 0.0012, low * 0.50)
            with f.at(fr):
                lw, lh = min(0.10, w * 0.62), min(0.030, low * 0.5)
                f.plate(mat, oblong(lw + 0.008, lh + 0.008, 0.003), 0.0028, 0.0005, -0.001, hole=oblong(lw - 0.002, lh - 0.002, 0.001))
                f.label(lw, lh, (rng.choice(ITEMS), f"{rng.randrange(100, 999)}-{rng.randrange(10, 99)}"), False)
        small_parts(f, 0, 0.0, (h if len(sides) == 1 else h * 1.6) * rng.uniform(0.30, 0.45), w * 0.86, d * 0.88)


def tin(f, mat, x, y, z, r, h):
    """A paint tin: rolled rims, its lid pressed in, a paper band, a drip."""
    f.lathe("zinc", [(0, 0.003), (r * 0.93, 0.003), (r * 0.95, 0), (r, 0.0005), (r, 0.005), (r * 0.975, 0.007), (r * 0.975, h - 0.006), (r, h - 0.004), (r, h - 0.0006), (r * 0.96, h),
                     (r * 0.93, h - 0.001), (r * 0.92, h - 0.005), (r * 0.84, h - 0.005), (r * 0.82, h - 0.001), (r * 0.78, h - 0.0006), (r * 0.76, h - 0.006), (0, h - 0.006)], 44, (x, y, z), (x, y, z + 1))
    f.lathe("paper" if f.rng.random() < 0.5 else mat, [(r * 0.977, h * 0.12), (r * 0.982, h * 0.121), (r * 0.982, h * 0.86), (r * 0.977, h * 0.861)], 44, (x, y, z), (x, y, z + 1))
    with f.at(move(x, y, z, f.rng.uniform(-0.5, 0.5)) @ front(0, -r * 0.985, h * 0.5)):
        lw = r * 0.8
        f.text(mat if mat != "zinc" else "ink", f.rng.choice(("PRIMER", "RAL 7016", "GREASE", "OIL 68", "THINNER", "LACQUER")), h * 0.10, 0, h * 0.12, 0.0006, most=lw)
        f.text("ink", f"{f.rng.choice((1, 2.5, 5))} L", h * 0.07, 0, -h * 0.08, 0.0006, most=lw)
    if h > 0.1:
        a = np.radians(np.linspace(8, 172, 16))
        f.wire("zinc", [(x - r * 1.01 * math.cos(q), y - r * 0.99 * math.sin(q) * 0.92, z + h * 0.80 - h * 0.10 * math.sin(q)) for q in a], 0.0013, 6, 2)


def tool_case(f, mat, x, y, z, w, d, h, rot):
    """A power tool's case: two ribbed halves, latches, a handle."""
    mat = "case_blue" if mat == "steel_blue" else "case_black"
    with f.at(move(x, y, z, rot)):
        for z0, z1 in ((0.0, h * 0.56 - 0.0012), (h * 0.56 + 0.0012, h)):
            f.box(mat, 0, 0, z0, w, d, z1 - z0, 0.011, 4)
        f.box("dark", 0, 0, h * 0.5, w - 0.008, d - 0.008, h * 0.12, 0.002, 1, wear=0)
        for k in range(5):
            f.box(mat, 0, -d * 0.32 + 0.16 * d * k, h - 0.0015, w * 0.8, d * 0.07, 0.004, 0.0015, 2)
        fy = -d / 2
        f.sweep("plastic_grey", [(-0.055, fy + 0.002, h * 0.52), (-0.055, fy - 0.016, h * 0.52), (-0.045, fy - 0.022, h * 0.52), (0.045, fy - 0.022, h * 0.52), (0.055, fy - 0.016, h * 0.52),
                                 (0.055, fy + 0.002, h * 0.52)], oblong(0.016, 0.011, 0.005, 4))
        for s in (-1, 1):
            if w > 0.2:
                f.box("plastic_grey", s * (w / 2 - 0.045), fy - 0.003, h * 0.42, 0.026, 0.008, h * 0.30, 0.0025, 2)
        with f.at(front(0, fy - 0.0004, h * 0.22)):
            f.text("print_white", f.rng.choice(("DRILL 18V", "SAW 165", "GRINDER 125", "CRIMP SET", "TAP SET")), min(0.014, h * 0.12), 0, 0, 0, 0.0002, most=w * 0.6)


@draws("small_boxes")
def _small_boxes(f, d):
    both = len(d.args) > 8 and d.args[8]
    for s in d.near:
        if isinstance(s, T.Detail):
            mat, x, y, z, sx, sy, sz, _r, _n, rot = s.args
            if mat.startswith("box_"):
                open_bin(f, mat, x, y, z, sx, sy, sz, rot, (-1, 1) if both else (-1,))
            elif mat.startswith("board"):
                open_ = f.rng.random() < 0.18
                carton(f, mat, x, y, z, sx, sy, sz - (0.004 if open_ else 0), rot, not open_, 0.10 if open_ else 0.0)
            else:
                tool_case(f, mat, x, y, z, sx, sy, sz, rot)
        elif isinstance(s, sur.Tube) and s.mat != "chrome":
            tin(f, s.mat, *s.p0, s.r, s.p1[2] - s.p0[2] + 0.004)


# -------------------------------------------------------------------------------------------------------------- pallets

def plank(f, mat, x, y, z, ln, w, t, way="x", split=0.0, nails=(), up=1.0):
    """A sawn board: its edges a little wavy, a corner gone, perhaps split from one end; nail heads where ``nails`` says
    (along it, across it), each in its dent."""
    rng, n = f.rng, 13
    u = np.linspace(-ln / 2, ln / 2, n)
    a, b = noise1(rng, n, 0.0011, 5), noise1(rng, n, 0.0011, 5)
    lower, upper = np.c_[u, -w / 2 + a], np.c_[u, w / 2 + b][::-1]
    if rng.random() < 0.45:                                              # a corner that was knocked off
        k = rng.uniform(0.006, 0.020)
        lower = np.r_[[(-ln / 2 + k * 0.15, -w / 2 + k * 1.1)], [(-ln / 2 + k * rng.uniform(0.7, 1.6), -w / 2 + 0.001)], lower[1:]]
    o = np.r_[lower, upper]
    if split > 0:                                                        # the crack: open at the end, a hair at its tip
        k = 9
        s, yc = np.linspace(0, split, k), rng.uniform(-0.2, 0.2) * w
        mid = yc + np.cumsum([rng.uniform(-0.0022, 0.0022) for _ in range(k)]) + s * rng.uniform(-0.04, 0.04)
        half = np.linspace(0.0030, 0.0002, k)
        c = np.r_[np.c_[ln / 2 - s, mid - half], np.c_[ln / 2 - s, mid + half][::-1]]
        e = len(lower)
        o = np.r_[o[:e], c, o[e:]]
    m = move(x, y, z, 0.0 if way == "x" else math.pi / 2) @ turn("y", rng.uniform(-0.0012, 0.0012))
    with f.at(m):
        f.plate(mat, o, t, 0.0011, 0.0, 28)
        for nx, ny in nails:
            p = (nx + rng.uniform(-0.006, 0.006), ny + rng.uniform(-0.006, 0.006), t if up > 0 else 0.0)
            f.lathe("dark", [(0.0066, 0.0), (0.0062, 0.0003), (0, 0.0003)], 12, p, (p[0], p[1], p[2] + up), edge=False)
            f.lathe("nail", [(0.0050, 0.0002), (0.0048, 0.0010), (0.0036, 0.0013), (0, 0.0012)], 12, p, (p[0] + rng.uniform(-0.05, 0.05), p[1], p[2] + up), 50)


@draws("pallet")
def _pallet(f, d):
    """1,200 x 800 x 144 mm: nine blocks, three runners, three cross boards, five deck boards, nailed. Our own stamps."""
    near, rng = d.near, f.rng
    decks = [s for s in near if s.sy > 0.5]
    m = near[0].mat
    crack = rng.randrange(-2, len(decks))
    for y in (-0.345, 0.0, 0.345):
        plank(f, m, 0, y, 0.0, 1.2, 0.1, 0.022, "x", 0.0, [(q, e) for q in (-0.5275, 0.0, 0.5275) for e in (-0.026, 0.026)], -1.0)
        plank(f, m, 0, y, 0.1, 1.2, 0.1, 0.022, "x")
        for x in (-0.5275, 0.0, 0.5275):
            f.box("blocks" if rng.random() < 0.35 else m, x, y, 0.022, 0.145, 0.1, 0.078, 0.0016, 2)
    for i, s in enumerate(decks):
        w = s.sx
        plank(f, s.mat, s.x, s.y, s.z, 0.79, w, 0.022, "y", rng.uniform(0.10, 0.24) if i == crack else 0.0,
              [(q, e * w * 0.28) for q in (-0.345, 0.0, 0.345) for e in ((-1, 1) if w < 0.12 else (-1, 0, 1))])
    stamps(f)


def stamps(f):
    """Burnt into the blocks, on all four sides: an invented house mark, heat treatment, week and year."""
    rng = f.rng
    week = f"{rng.randrange(1, 53):02d}-{rng.randrange(2, 7)}"
    for k in range(4):
        half = 0.395 if k % 2 == 0 else 0.6
        with f.at(move(0, 0, 0, k * math.pi / 2)):
            for x, what in ((-0.5275, 0), (0.0, 1), (0.5275, 2)) if k % 2 == 0 else ((-0.345, 0), (0.345, 2)):
                with f.at(front(x + rng.uniform(-0.006, 0.006), -half - 0.0001, 0.061 + rng.uniform(-0.003, 0.003)) @ turn("z", rng.uniform(-0.05, 0.05))):
                    big = what != 1
                    if big:
                        a = circle(0.034, 32, 0, 0.022)
                        f.plate("stamp", a, 0.0002, 0.0, 0.0, 40, a * 0.90)
                        f.text("stamp", "W800" if what else "1208", 0.016, 0, 0, 0.0, most=0.046)
                    else:
                        f.text("stamp", "HT-NL 04", 0.013, 0, 0.012, 0, most=0.10)
                        f.text("stamp", week, 0.013, 0, -0.010, 0, most=0.08)


# ---------------------------------------------------------------------------------------------------- goods on a pallet

@draws("goods")
def _goods(f, d):
    what = d.args[1]
    fn = {"boxes": _boxes, "wrap": _boxes, "crate": _crate, "bins": _crates, "sacks": None, "tubes": _tubes, "part": _part}.get(what)
    fn(f, d) if fn else draw(f, d.near)


def _boxes(f, d):
    rng, h = f.rng, d.args[2]
    rows = [s for s in d.near if isinstance(s, T.Detail)]
    top = max(s.args[3] for s in rows)
    for s in rows:
        mat, x, y, z, sx, sy, sz, _r, _n, rot = s.args
        last, wrap = abs(z - top) < 1e-6, d.args[1] == "wrap"
        ajar = 0.09 if last and not wrap and rng.random() < 0.3 else 0.0
        carton(f, mat, x, y, z, sx, sy, sz, rot, not ajar, ajar, y < 0 and not wrap or rng.random() < 0.3, y < 0 and rng.random() < 0.6)
    if d.args[1] == "wrap":                                              # the film: tight over the corners, wrinkled, a loose tail
        film = next(s for s in d.near if isinstance(s, sur.Loft))
        R = np.asarray(film.rings, float)
        n, m = 34, 120
        a = np.arange(m) * 2 * math.pi / m
        turns = np.linspace(0, 1, n)
        P = np.zeros((n, m, 3))
        p1, p2 = rng.uniform(0, 6), rng.uniform(0, 6)
        for i, u in enumerate(turns):
            k = u * (len(R) - 1)
            j = min(len(R) - 2, int(k))
            ring = R[j] * (1 - k + j) + R[j + 1] * (k - j)
            q = np.linspace(0, len(ring), m, endpoint=False)
            for c in range(3):
                P[i, :, c] = np.interp(q, np.arange(len(ring) + 1), np.r_[ring[:, c], ring[0, c]])
            w = 0.0016 * np.sin(9 * a + 70 * u + p1) + 0.0012 * np.sin(23 * a - 45 * u + p2) + 0.0018 * np.sin(3 * a + 14 * u)
            P[i, :, :2] *= (1 + w + 0.004 * (int(u * 6) % 2))[:, None]
        f.sheet("film", P, 0, 80, True)
        with f.at(move(0, 0, 0)):
            P = np.zeros((9, 28, 3))
            for i in range(9):
                r = 1 - i / 9
                P[i, :, 0], P[i, :, 1] = np.interp(np.arange(28) / 28, np.arange(m) / m, R[-1][:, 0][np.arange(m) * len(R[-1]) // m]) * r, 0
            _ = h


def _crate(f, d):
    """Plywood with battens: every batten its own board, nailed."""
    rng = f.rng
    for s in d.near:
        if s.mat == "wood":
            ln, up = max(s.sx, s.sy), s.sz > max(s.sx, s.sy) * 0.6 and s.sz > 0.1
            if up:                                                       # upright: along z, its broad side out
                side = s.sy < s.sx
                m = (front(s.x, s.y + s.sy / 2, s.z + s.sz / 2) if side else right(s.x - s.sx / 2, s.y, s.z + s.sz / 2)) @ turn("z", math.pi / 2)
                with f.at(m):
                    plank(f, "wood", 0, 0, 0, s.sz, s.sx if side else s.sy, s.sy if side else s.sx, "x", 0.0,
                          [(q * s.sz, e) for q in (-0.44, -0.15, 0.15, 0.44) for e in (-0.022, 0.022)], 1.0 if side and s.y < 0 or not side and s.x > 0 else -1.0)
            else:
                with f.at(front(s.x, s.y + s.sy / 2, s.z + s.sz / 2)):
                    plank(f, "wood", 0, 0, 0, ln, s.sz, s.sy, "x", 0.12 if rng.random() < 0.25 else 0.0, [(q * ln, e) for q in (-0.46, 0.0, 0.46) for e in (-0.02, 0.02)], 1.0 if s.y < 0 else -1.0)
        elif s.mat == "ply":
            f.box("ply", s.x, s.y, s.z, s.sx, s.sy, s.sz, 0.0015, 2)
            w, dd, h = s.sx, s.sy, s.sz
            for k in range(5):
                plank(f, "wood", 0, -dd / 2 + dd * (k + 0.5) / 5, h, w + 0.03, dd / 5 - 0.006, 0.016, "x", 0.15 if rng.random() < 0.2 else 0.0,
                      [(q * w, e) for q in (-0.47, 0, 0.47) for e in (-0.03, 0.03)])
            with f.at(front(w * 0.24, -dd / 2 - 0.0006, h * 0.50)):
                f.text("ink", f"CASE {rng.randrange(1, 9)}/{rng.randrange(9, 14)}", 0.045, 0, 0.05, 0, most=w * 0.34)
                f.text("ink", f"{rng.randrange(180, 640)} KG", 0.035, 0, -0.02, 0, most=w * 0.3)
        elif s.mat in ("mark_red", "plastic_black"):
            if s.mat == "mark_red":
                with f.at(front(s.x, -abs(next(q for q in d.near if q.mat == "ply").sy) / 2 - 0.0006, s.z + 0.06)):
                    f.plate("red_ink", [(-0.012, -0.06), (0.012, -0.06), (0.012, 0.02), (0.032, 0.02), (0, 0.065), (-0.032, 0.02), (-0.012, 0.02)], 0.0003, 0.0001)


def euro_crate(f, mat, x, y, z, w, d, h, full):
    """A stacking crate 600 x 400: a wide rim on ribs, hand holes, a card in its holder."""
    t = 0.003
    with f.at(move(x, y, z)):
        b, c, r = w - 0.045, d - 0.045, 0.012
        shell(f, mat, [(b - 0.02, c - 0.02, r, 0), (b - 0.016, c - 0.016, r, 0.008), (b, c, r, 0.010), (b, c, r, h - 0.045), (w, d, r + 0.004, h - 0.044), (w, d, r + 0.004, h - 0.001),
                       (w - 0.002, d - 0.002, r + 0.003, h), (b - 2 * t, c - 2 * t, r, h - 0.0005), (b - 2 * t, c - 2 * t, r, 0.012)], 5)
        for k in range(8):
            for s in (-1, 1):
                f.box(mat, -b / 2 + b * (k + 0.5) / 8, s * c / 2, 0.012, 0.0035, 0.032, h - 0.058, 0.001, 1)
        for k in range(5):
            for s in (-1, 1):
                f.box(mat, s * b / 2, -c / 2 + c * (k + 0.5) / 5, 0.012, 0.032, 0.0035, h - 0.058, 0.001, 1)
        for fr in (right(b / 2 + 0.0165, 0, h - 0.078), right(b / 2 + 0.0165, 0, h - 0.078)[[0, 1, 2, 3]] @ move()):
            with f.at(fr):
                f.plate(mat, oblong(0.115, 0.046, 0.012), 0.002, 0.0006, -0.0005, hole=oblong(0.096, 0.028, 0.012))
                f.box("dark", 0, 0, -0.006, 0.096, 0.028, 0.0055, 0.0, 1, wear=0)
        for s, fr in ((-1, front), (1, back)):
            with f.at(fr(0, s * (c / 2 + 0.0165), h * 0.42)):
                f.plate(mat, oblong(0.135, 0.075, 0.004), 0.002, 0.0006, -0.0005, hole=oblong(0.118, 0.058, 0.002))
                f.label(0.120, 0.060, (f.rng.choice(ITEMS), f"BIN {f.rng.randrange(100, 999)}"))
        if full:
            small_parts(f, 0, 0, h * 0.55, b * 0.95, c * 0.95)


def _crates(f, d):
    bodies = [s for s in d.near if isinstance(s, T.Detail)]
    top = {}
    for s in bodies:
        k = (round(s.args[1], 2), round(s.args[2], 2))
        top[k] = max(top.get(k, 0), s.args[3])
    for s in bodies:
        mat, x, y, z = s.args[:4]
        euro_crate(f, mat, x, y, z, 0.592, 0.392, 0.262, z >= top[(round(x, 2), round(y, 2))])


def _tubes(f, d):
    for s in d.near:
        if isinstance(s, sur.Tube):
            f.rod(s.mat, s.p0, s.p1, s.r, 24, 0.0008, s.r - max(0.0025, s.r * 0.09), "dark" if s.mat != "copper" else s.mat)
        else:
            f.box("wood", s.x, s.y, s.z, s.sx, s.sy, s.sz, 0.002, 2)
    ys = [abs(s.p0[1]) + s.r for s in d.near if isinstance(s, sur.Tube)]
    zs = [s.p0[2] + s.r for s in d.near if isinstance(s, sur.Tube)]
    r = next(s.r for s in d.near if isinstance(s, sur.Tube))
    n = max(1, round((max(zs) - 0.05 - 2 * r) / (1.74 * r)))
    for x in (-0.33, 0.30):                                              # steel band round the bundle, its seal
        w, t = max(ys) + 0.001, max(zs) + 0.001
        half = max(0.02, w - n * r)
        path = [(x, -w, 0.049), (x, -w, 0.05 + r * 1.3), (x, -half, t), (x, half, t), (x, w, 0.05 + r * 1.3), (x, w, 0.049)]
        f.sweep("bare_steel", path, np.array(((-0.0095, 0), (0.0095, 0), (0.0095, 0.0007), (-0.0095, 0.0007))), (0, -1, 0), closed=True, sharp=30)
        f.box("bare_steel", x, 0.0, t + 0.0003, 0.023, 0.032, 0.0018, 0.0005, 1)


def _part(f, d):
    """A machined casting: ribs, a turned flange with its bolts, a shaft with its key."""
    for s in d.near:
        if isinstance(s, T.Detail):
            mat, x, y, z, sx, sy, sz = s.args[:7]
            shell(f, mat, [(sx * 1.08, sy * 1.10, 0.02, z), (sx * 1.08, sy * 1.10, 0.02, z + 0.022), (sx * 0.98, sy * 0.96, 0.05, z + 0.026), (sx * 0.96, sy * 0.95, 0.06, z + sz * 0.5),
                           (sx, sy, 0.06, z + sz * 0.82), (sx * 0.94, sy * 0.92, 0.07, z + sz * 0.95), (sx * 0.8, sy * 0.76, 0.08, z + sz)], 9, sharp=42,
                  bend=lambda P, x=x, y=y: P + np.array((x, y, 0)))
            for u in (-0.3, 0.0, 0.3):
                for e in (-1, 1):
                    f.box(mat, x + u * sx, y + e * sy * 0.485, z + 0.02, 0.012, 0.03, sz * 0.7, 0.003, 2)
            for u in (-1, 1):
                for e in (-1, 1):
                    f.bolt((x + u * sx * 0.49, y + e * sy * 0.49, z + 0.022), UP, 0.012)
        elif isinstance(s, sur.Tube):
            if s.mat == "bare_steel":
                f.lathe(s.mat, [(0, 0), (s.r - 0.002, 0), (s.r, 0.002), (s.r, math.dist(s.p0, s.p1) - 0.002), (s.r - 0.002, math.dist(s.p0, s.p1)), (s.r * 0.6, math.dist(s.p0, s.p1)), (s.r * 0.58, math.dist(s.p0, s.p1) - 0.003), (0, math.dist(s.p0, s.p1) - 0.003)],
                        64, s.p0, s.p1)
            elif s.mat == "zinc":
                f.bolt((s.p0[0], s.p0[1], s.p0[2]), UP, 0.014)
            elif s.mat == "chrome":
                f.rod("bare_steel", s.p0, s.p1, s.r, 40, 0.002)
                f.box("dark", (s.p0[0] + s.p1[0]) / 2 + 0.01, 0, s.p0[2] + s.r - 0.003, 0.05, 0.010, 0.0036, 0.0005, 1)
            else:
                f.rod(s.mat, s.p0, s.p1, s.r, 56, 0.004)
        else:
            plain(f, s)


@draws("pillow")
def _pillow(f, d):
    """A filled paper or woven sack: creased, its ends sewn, printed."""
    mat, L, D, h = d.args[:4]
    P0, rng = np.asarray(d.near[0].rings, float), f.rng
    n, m = 13, 56
    p = [rng.uniform(0, 6.3) for _ in range(6)]
    P = np.zeros((n, m, 3))
    for i, u in enumerate(np.linspace(0, 1, n)):
        k = u * (len(P0) - 1)
        j = min(len(P0) - 2, int(k))
        ring = P0[j] * (1 - k + j) + P0[j + 1] * (k - j)
        q = np.arange(m) * len(ring) / m
        for c in range(3):
            P[i, :, c] = np.interp(q, np.arange(len(ring) + 1), np.r_[ring[:, c], ring[0, c]])
        a = np.arange(m) * 2 * math.pi / m
        w = 0.006 * np.sin(11 * a + p[0] + 3 * u) + 0.004 * np.sin(19 * a + p[1] - 5 * u) + 0.007 * np.sin(5 * a + p[2])
        P[i, :, :2] *= (1 + w * (0.4 + math.sin(math.pi * u)))[:, None]
        P[i, :, 2] += 0.0025 * np.sin(7 * a + p[3]) * math.sin(math.pi * u)
    f.sheet(mat, P, 0, 80, True)
    x, y = P[-1, :, 0], P[-1, :, 1]
    # A flat patch of paper under the lettering, at this sack's actual crown.
    ink = P[-1, :, 2].mean() + 0.006 + 0.0022 * math.sin(p[4]) + 0.002 * math.sin(p[5])
    top = []
    for k in np.linspace(1, 0, 9):
        z = P[-1, :, 2].mean() + 0.006 * (1 - k * k) + 0.0022 * np.sin(13 * x * k + p[4]) + 0.002 * np.sin(17 * y * k + p[5])
        if k <= 0.75:
            z = ink
        top.append(np.stack([x * k, y * k, np.where(k == 1, P[-1, :, 2], z)], 1))
    f.sheet(mat, np.array(top), 0, 80, True)
    for s in (-1, 1):                                                    # the sewn end: a flat strip with its thread
        u = np.linspace(-D * 0.42, D * 0.42, 24)
        wob = 0.004 * np.sin(u * 40 + p[0])
        G = np.stack([np.stack([np.full(24, s * (L * 0.475 + e)), u, h * 0.45 + wob * (1 + e * 30)], 1) for e in (0.0, 0.012, 0.026)])
        f.sheet(mat, G if s > 0 else G[::-1], 0.0012, 80)
        f.wire("sew", [(s * (L * 0.475 + 0.016), v, h * 0.45 + w * 1.45 + 0.0015) for v, w in zip(u, wob)], 0.0009, 5, 1)
    with f.at(move(0, 0, ink + 0.0001, math.pi / 2 if rng.random() < 0.5 else -math.pi / 2)):
        f.text("blue_ink", rng.choice(("ABSORBENT", "SALT", "SAND 0-2", "GRIT 0.5", "MORTAR")), 0.05, 0, 0.03, 0, 0.0002, most=D * 0.62)
        f.text("blue_ink", "25 KG", 0.035, 0, -0.045, 0, 0.0002, most=D * 0.4)


@draws("ring")
def _ring(f, d):
    mat, w, r, ri, z, _seg = d.args[:6]
    x = d.args[6] if len(d.args) > 6 else 0.0
    rng = f.rng
    if mat == "plastic_black":                                           # a band round the coil, its seal
        f.lathe("bare_steel", [(r - 0.002, 0), (r + 0.0006, 0.0003), (r + 0.0006, w - 0.0003), (r - 0.002, w)], 72, (x - w / 2, 0, z), (9, 0, z))
        a = rng.uniform(0.6, 2.4)
        with f.at(move(x, 0, z) @ turn("x", a)):
            f.box("bare_steel", 0, 0, r + 0.0006, w * 1.15, 0.036, 0.002, 0.0006, 1)
        return
    laps = 34                                                            # every lap of the strip stands a hair in or out
    lapt = (r - ri) / laps
    prof = [(ri, 0.0)]
    for k in range(laps):
        e = rng.uniform(0.0, 0.0024) + (0.004 if rng.random() < 0.08 else 0)
        prof += [(ri + k * lapt + 0.0002, e), (ri + (k + 1) * lapt - 0.0004, e)]
    prof.append((r, 0.002))
    prof.append((r, w - 0.002))
    for k in range(laps - 1, -1, -1):
        e = rng.uniform(0.0, 0.0024)
        prof += [(ri + (k + 1) * lapt - 0.0004, w - e), (ri + k * lapt + 0.0002, w - e)]
    prof.append((ri, 0.0))
    f.lathe(mat, prof, 80, (x - w / 2, 0, z), (9, 0, z), 20, edge=False)


@draws("drum")
def _drum(f, d):
    """A 200 l drum: rolled rims, two hoops, its two bungs, a hazard label, dents."""
    mat, h = d.args[:2]
    r, rng = 0.283, f.rng
    p = [(rng.uniform(0, 6.3), rng.uniform(0.2, 0.8) * h, rng.uniform(0.03, 0.07)) for _ in range(3)]

    def dents(a, z):
        q = np.ones_like(a)
        for aa, zz, s in p:
            u = np.abs((a - aa + math.pi) % (2 * math.pi) - math.pi) * r
            q -= 0.022 * np.exp(-(u ** 2 + (z - zz) ** 2) / s ** 2)
        return q
    prof = [(0, 0.014), (r - 0.012, 0.014), (r - 0.006, 0.001), (r + 0.004, 0), (r + 0.007, 0.003), (r + 0.007, 0.013), (r + 0.002, 0.017), (r, 0.021)]
    for c in (0.33, 0.66):
        prof += [(r, h * c - 0.10), (r, h * c - 0.05), (r, h * c - 0.022)]
        prof += [(r + 0.009 * math.sin(math.pi * k / 8), h * c - 0.022 + 0.0055 * k) for k in range(1, 9)]
        prof += [(r, h * c + 0.05), (r, h * c + 0.10)]
    prof += [(r, h - 0.021), (r + 0.002, h - 0.017), (r + 0.007, h - 0.013), (r + 0.007, h - 0.003), (r + 0.003, h), (r - 0.005, h - 0.001), (r - 0.008, h - 0.018), (r - 0.03, h - 0.020),
             (r - 0.034, h - 0.0175), (0, h - 0.0165)]
    f.lathe(mat, prof, 96, sharp=45, flute=dents)
    for x, y, q in ((0.19, 0.0, 0.035), (-0.20, 0.05, 0.018)):
        f.lathe("zinc", [(q * 1.2, 0), (q * 1.2, 0.004), (q * 1.05, 0.0065), (q, 0.0065), (q, 0.003), (q * 0.8, 0.003), (q * 0.78, 0.0075), (q * 0.45, 0.0075), (q * 0.42, 0.001), (0, 0.001)], 32,
                (x, y, h - 0.018), (x, y, 9))
        f.box("zinc", x, y, h - 0.017, q * 1.0, q * 0.14, 0.008, 0.001, 1, 0.4)
    n, m = 12, 14
    a = np.linspace(-0.36, 0.36, m)
    z = np.linspace(h * 0.42, h * 0.42 + 0.15, n)
    q = r + 0.0010
    f.sheet("paper", np.array([[(q * math.sin(t), -q * math.cos(t), v) for t in a] for v in z]))
    for t, words, zz, k in ((-0.12, rng.choice(("HYDRAULIC OIL 46", "COOLANT 5%", "GEAR OIL 220", "SOLVENT")), 0.125, 0.014), (-0.12, "200 L  NET 178 KG", 0.100, 0.009), (-0.12, f"BATCH {rng.randrange(1000, 9999)}", 0.082, 0.009)):
        with f.at(turn("z", t) @ front(0, -q - 0.0003, h * 0.42 + zz)):
            f.text("ink", words, k, 0, 0, 0, 0.0003, most=0.10)
    with f.at(turn("z", 0.24) @ front(0, -q - 0.0002, h * 0.42 + 0.075)):
        f.box("red_ink", 0, 0, 0, 0.044, 0.044, 0.0005, 0, 1, math.pi / 4)
        f.box("paper", 0, 0, 0, 0.036, 0.036, 0.0007, 0, 1, math.pi / 4)
        f.box("ink", 0, 0.002, 0.0006, 0.004, 0.016, 0.0003, 0, 1)
        f.box("ink", 0, -0.0115, 0.0006, 0.004, 0.004, 0.0003, 0, 1)


@draws("load", "thing_pallet")
def _load(f, d):
    draw(f, d.near)


# ----------------------------------------------------------------------------------------------------------- the bench

@draws("thing_workbench")
def _bench(f, d):
    look, L, D, H, _lv = d.args
    rng, top = f.rng, H - 0.045
    leg = next(s for s in d.near if isinstance(s, T.Detail) and s.name == "legs").args[0]
    n = max(6, int(round(D / 0.047)))                                    # glued up from staves, each its own piece of beech
    w = D / n
    for k in range(n):
        y = -D / 2 + w * (k + 0.5)
        u, x = rng.uniform(0.3, 0.9), -L / 2
        while x < L / 2 - 1e-6:
            e = L / 2 if L / 2 - x - u < 0.25 else x + u
            f.box("bench_top", (x + e) / 2, y, top, e - x, w, 0.045, 0.0035 if k in (0, n - 1) and False else 0.0006, 1)
            x, u = e, rng.uniform(0.5, 1.0)
    for y in (-D / 2, D / 2):                                            # the worn front and back edge
        f.box("bench_top", 0, y + (0.0016 if y < 0 else -0.0016), top + 0.0006, L + 0.0006, 0.0042, 0.0440, 0.002, 3, wear=0)
    skip_paper = False
    pegs = look >= T.BOARD
    yb, z0, z1 = D / 2 - 0.03, H + 0.10, H + 1.0
    drivers = []
    for s in d.near:
        if isinstance(s, T.Detail):
            if s.name == "rbox":
                mat, x, y, z, sx, sy, sz, r, nn = s.args[:9]
                rot = s.args[9] if len(s.args) > 9 else 0.0
                if mat == "bench_top":
                    continue
                if mat == "bare_steel":                                  # a milled part: pocket, bores, bolts beside it
                    _milled(f, x, y, z, sx, sy, sz, rot)
                elif mat.startswith("box_"):
                    open_bin(f, mat, x, y, z, sx, sy, sz, rot)
                else:
                    draw(f, [s])
            else:
                draw(f, [s])
        elif isinstance(s, sur.Beam):                                    # a folded channel, bolted to the legs
            y = s.p0[1]
            sg = 1 if y < 0 else -1
            o = [(0, -0.025), (0.030, -0.025), (0.030, -0.023), (0.002, -0.023), (0.002, 0.023), (0.030, 0.023), (0.030, 0.025), (0, 0.025)]
            a, b = (s.p0, s.p1) if sg < 0 else (s.p1, s.p0)
            f.profile(leg, o, (a[0], y - sg * 0.015, a[2]), (b[0], y - sg * 0.015, b[2]))
            for e in (-1, 1):
                for q in (-0.012, 0.012):
                    f.bolt((e * (L / 2 - 0.080), y - sg * 0.0155, s.p0[2] + q), (0, -sg, 0), 0.008)
        elif isinstance(s, sur.Box):
            if s.mat == "paper":
                _drawing(f, s)
            elif s.mat.startswith("box_"):
                open_bin(f, s.mat, s.x, s.y, s.z, s.sx, s.sy, s.sz, 0.0)
            elif pegs and s.mat == "steel_light" and s.sy < 0.01:
                xs = np.arange(-int((L - 0.12) / 2 / 0.038), int((L - 0.12) / 2 / 0.038) + 1) * 0.038
                zs = np.arange(int((z1 - z0 - 0.04) / 0.038)) * 0.038
                zs -= zs.mean()
                a = 0.0048
                with f.at(front(0, yb - 0.024, (z0 + z1) / 2)):
                    f.holed("steel_light", L - 0.06, z1 - z0, [xs, zs], [(a, a), (-a, a), (-a, -a), (a, -a)], 0.0013)
                for q, e in ((z0, 1), (z1, -1)):
                    f.box("steel_light", 0, yb - 0.016, q - (0.0 if e > 0 else 0.0016), L - 0.06, 0.016, 0.0016, 0.0005, 1)
                for e in (-1, 1):
                    f.box("steel_light", e * (L / 2 - 0.0308), yb - 0.016, z0, 0.0016, 0.016, z1 - z0, 0.0005, 1)
                    for q in (z0 + 0.05, z1 - 0.05):
                        f.screw((e * (L / 2 - 0.050), yb - 0.0242, q), OUT, 0.010)
            elif s.mat == "steel_black" and s.sy < 0.002:
                continue
            elif s.mat == "steel_light" and s.sz < 0.05 and s.z > H + 0.5:      # the lamp over it: housing, reflector, tube, switch
                ln = s.sx
                P = np.array([[(-ln / 2 + ln * i, s.y + a * 0.045, s.z + b) for i in (0, 1)] for a, b in ((-1.15, -0.004), (-0.95, 0.018), (-0.45, 0.034), (0.45, 0.034), (0.95, 0.018), (1.15, -0.004))])
                f.sheet("steel_light", P[::-1], 0.0012, 25)
                for e in (-1, 1):
                    f.box("plastic_grey", e * ln / 2, s.y, s.z - 0.003, 0.004, 0.10, 0.037, 0.0015, 2)
                f.rod("line_light", (-ln / 2 + 0.02, s.y, s.z + 0.008), (ln / 2 - 0.02, s.y, s.z + 0.008), 0.008, 18)
                f.box("plastic_black", ln / 2 - 0.05, yb + 0.01, H, 0.04, 0.032, 0.032, 0.003, 2)
                f.wire("cable", [(ln / 2 - 0.08, s.y + 0.02, s.z + 0.034), (ln / 2 - 0.05, s.y + 0.06, s.z + 0.05), (ln / 2 - 0.05, yb - 0.01, s.z), (ln / 2 - 0.05, yb + 0.006, H + 0.5), (ln / 2 - 0.05, yb + 0.01, H + 0.018)], 0.0036, 8, 6)
            else:
                plain(f, s)
        elif isinstance(s, sur.Tube):
            if pegs and s.p0[2] > H + 0.3:
                drivers.append(s)
            elif s.mat == "handle_yellow":                               # a pencil
                p0, p1 = np.array(s.p0), np.array(s.p1)
                way = (p1 - p0) / np.linalg.norm(p1 - p0)
                f.lathe("handle_yellow", [(0, 0), (0.0034, 0.0), (0.0037, 0.001), (0.0037, 0.128)], 6, p1 - way * 0.150 + (0, 0, -0.002), p1)
                f.lathe("ash", [(0.0036, 0), (0.0010, 0.014)], 14, p1 - way * 0.022 + (0, 0, -0.002), p1)
                f.lathe("ink", [(0.0010, 0), (0.0, 0.004)], 10, p1 - way * 0.008 + (0, 0, -0.002), p1)
            elif s.mat == "bare_steel" and s.r > 0.03:
                continue
            else:
                plain(f, s)
        else:
            plain(f, s)
    for a, b in zip(drivers[::2], drivers[1::2]):                        # screwdrivers through a rail with holes
        h = a if a.r > b.r else b
        x, y = h.p0[:2]
        with f.at(np.array(((0, 1, 0, x), (0, 0, -1, y), (1, 0, 0, z1 - 0.30), (0, 0, 0, 1)), float)):
            _driver(f, 0.14, 0.10, 0.0145, h.mat)
        with f.at(move(x, y, z1 - 0.1605)):
            f.plate("zinc", oblong(0.030, 0.034, 0.003), 0.0016, 0.0003, 0, hole=circle(0.0055, 20))
    _ = skip_paper


def _milled(f, x, y, z, sx, sy, sz, rot):
    with f.at(move(x, y, z, rot)):
        hole = oblong(sx * 0.62, sy * 0.52, 0.012, 7)
        f.box("bare_steel", 0, 0, 0, sx, sy, sz * 0.45, 0.0008, 1)
        f.plate("bare_steel", oblong(sx, sy, 0.004), sz * 0.55, 0.0008, sz * 0.45, 40, hole)
        for a in (-1, 1):
            for b in (-1, 1):
                f.lathe("dark", [(0.0048, 0), (0.0048, 0.0003), (0, 0.0003)], 18, (a * sx * 0.42, b * sy * 0.40, sz), (a * sx * 0.42, b * sy * 0.40, 9), edge=False)
        f.lathe("bare_steel", [(0.035, 0), (0.035, 0.034), (0.034, 0.035), (0.030, 0.035), (0.0285, 0.0335), (0.0285, 0.026), (0.021, 0.026), (0.021, 0.006)], 48, (0, 0, sz * 0.45 + 0.0), (0, 0, 9))
        f.lathe("bare_steel", [(0.035, 0), (0.035, sz * 0.55 + 0.005), (0.034, sz * 0.55 + 0.006)], 48, (0, 0, sz * 0.45), (0, 0, 9))


def _drawing(f, s):
    """A sheet with a drawing on it, one corner lifting."""
    with f.at(move(s.x, s.y, s.z, s.rot)):
        w, h = s.sx, s.sy
        X, Y = np.meshgrid(np.linspace(-w / 2, w / 2, 12), np.linspace(-h / 2, h / 2, 16))
        lift = 0.016 * np.clip((X / w + Y / h) - 0.55, 0, 1) ** 1.5 * 4 + 0.0006
        if s.sz > 0.003:
            f.box("paper", 0, 0, 0, w, h, s.sz, 0.0003, 1)
            lift = lift + s.sz
        f.sheet("paper", np.stack([X, Y, lift], 2))
        z = 0.0009 + (s.sz if s.sz > 0.003 else 0)

        def line(x0, y0, x1, y1, t=0.0005):
            f.bar("ink", (x0, y0, z), (x1, y1, z), t, 0.0002, 0.00005, 1, UP, 0)
        a, b = w / 2 - 0.008, h / 2 - 0.008
        for q in (((-a, -b), (a * 0.98, -b)), ((-a, -b), (-a, b * 0.98)), ((a * 0.98, -b), (a * 0.98, b * 0.6)), ((-a, b * 0.98), (a * 0.5, b * 0.98)), ((0.0, -b), (0.0, -b + 0.034)), ((0.0, -b + 0.034), (a, -b + 0.034)), ((0.0, -b + 0.017), (a, -b + 0.017))):
            line(*q[0], *q[1])
        for r in (0.036, 0.026, 0.011):
            f.plate("ink", circle(r, 40) + (-0.030, 0.045), 0.0002, 0, z, 40, circle(r - 0.0006, 40) + (-0.030, 0.045))
        for k in range(6):
            q = circle(0.031, 6)[k] + (-0.030, 0.045)
            f.plate("ink", circle(0.0030, 12) + q, 0.0002, 0, z, 40, circle(0.0025, 12) + q)
        for q in ((0.025, 0.009, 0.075, 0.009), (0.025, 0.081, 0.075, 0.081), (0.025, 0.009, 0.025, 0.081), (0.075, 0.009, 0.075, 0.081), (0.025, 0.034, 0.075, 0.034), (0.025, 0.056, 0.075, 0.056), (-0.07, -0.045, 0.07, -0.045),
                  (-0.07, -0.085, 0.07, -0.085), (-0.07, -0.045, -0.07, -0.085), (0.07, -0.045, 0.07, -0.085)):
            line(*q)
        for tx, x, y in (("FLANGE 72H7", 0.048, -b + 0.008), ("1:1", 0.03, -b + 0.0255), ("%%72".replace("%%", ""), 0.09, 0.045), ("140", 0.0, -0.095)):
            f.text("ink", tx, 0.0048, x, y, z, 0.0002, most=0.08)


# ------------------------------------------------------------------------------------------------------- cabinet, shelf

def _louvre(f, w, mat):
    """One pressed vent, z out, y up, its opening below."""
    n = 15
    x = np.linspace(-w / 2, w / 2, n)
    e = np.minimum(1.0, (1 - np.abs(x) / (w / 2)) * w / 2 / 0.006) ** 0.5
    P = np.array([np.stack([x, np.full(n, y), 0.0003 + d * e], 1) for y, d in ((-0.0055, 0.0040), (-0.0048, 0.0046), (-0.002, 0.0040), (0.002, 0.0022), (0.0055, 0.0))])
    f.sheet(mat, P, 0, 60)
    f.box("dark", 0, -0.0050, 0.0, w - 0.004, 0.0015, 0.0036, 0, 1, wear=0)


def _door(f, mat, w, h, s, handle, look):
    """A sheet-metal door, z out, its lower left corner at 0; hinged at the side ``s``."""
    f.box(mat, w / 2, h / 2, 0.0, w, h, 0.020, 0.0028, 3, mid=False) if False else f.box(mat, w / 2, h / 2, -0.010, w, h, 0.020, 0.0028, 3, wear=0.010)
    lw = w * 0.52
    for y in (0.12, 0.145, 0.17, h - 0.18, h - 0.155, h - 0.13):
        with f.at(move(w / 2, y + 0.003, 0.0100)):
            _louvre(f, lw, mat)
    hx = w - 0.004 if s > 0 else 0.004
    for y in (0.20, h * 0.5, h - 0.24):                                  # hinges: three knuckles on a pin
        for k in range(3):
            f.rod("zinc", (hx, y + 0.0215 * k, 0.0125), (hx, y + 0.0215 * k + 0.0205, 0.0125), 0.0050, 16)
        f.rod("chrome", (hx, y - 0.002, 0.0125), (hx, y + 0.0665, 0.0125), 0.0024, 10)
    if handle:
        x, y = (w - 0.050, h * 0.505)
        with f.at(move(x, y, 0.0099)):                                   # a swing handle in its shell, its lock below
            f.plate("steel_black", oblong(0.036, 0.158, 0.016, 7), 0.0065, 0.0022)
            f.box("dark", 0, 0.012, 0.0062, 0.021, 0.104, 0.0006, 0.0, 1, wear=0)
            P = [(0, -0.040, 0.0105), (0, -0.032, 0.0150), (0, 0.02, 0.0165), (0, 0.055, 0.0140), (0, 0.062, 0.0095)]
            from .close_draw import curve
            f.sweep("chrome", curve(P, 5), oblong(0.0165, 0.0065, 0.003, 4), (0, 0, 1), sharp=50)
            with f.at(move(0, -0.058, 0.0062)):
                _lock(f, 0.0082)


@draws("thing_cabinet")
def _cabinet(f, d):
    look, L, D, H, _lv = d.args
    body, door, ajar = T.CABINETS[look % len(T.CABINETS)]
    y0, t, rng = -D / 2 + 0.03, 0.0014, f.rng
    f.box("steel_black", 0, 0.01, 0, L - 0.04, D - 0.06, 0.071, 0.002, 2)
    dy, yc = D - 0.03, 0.012
    for s in (-1, 1):                                                    # sides with a folded front edge
        f.box(body, s * (L / 2 - 0.0013), yc, 0.07, 0.0026, dy, H - 0.07, 0.0011, 2)
        f.box(body, s * (L / 2 - 0.014), yc - dy / 2 + 0.010, 0.07, 0.028, 0.0022, H - 0.07, 0.0009, 1)
    f.box(body, 0, yc + dy / 2 - 0.0015, 0.071, L - 0.004, 0.0025, H - 0.072, 0.0008, 1)
    f.box(body, 0, yc, H - 0.0165, L, dy, 0.0165, 0.0026, 3)
    f.box(body, 0, yc, 0.07, L - 0.004, dy, 0.012, 0.002, 2)
    for e in (-1, 1):
        for z in (0.18, H - 0.20):
            f.box("zinc", e * (L / 2 - 0.011), y0 - 0.012, z, 0.018, 0.027, 0.072, 0.003, 2)
    dw, dh = L / 2 - 0.0085, H - 0.09
    fy = y0 - 0.012
    if not ajar:
        f.box("dark", 0, 0.03, 0.082, L - 0.02, dy - 0.07, H - 0.107, 0.0, 1, wear=0)
    for s in (-1, 1):
        if s > 0 and ajar:
            with f.at(move(L / 2 - 0.01, y0 - 0.01, 0.08, math.radians(88))):
                with f.at(front(-dw, 0, 0)):
                    _door(f, door, dw, dh, 1, False, look)
                for x in (-0.05, -dw + 0.05):                            # inside: stiffening channels, the lock's rods
                    f.box(door, x, 0.0165, 0.04, 0.05, 0.013, dh - 0.08, 0.003, 2)
                    for q in range(8):
                        f.box("dark", x, 0.0232, 0.10 + (dh - 0.25) * q / 7, 0.012, 0.0004, 0.03, 0, 1, wear=0)
                f.rod("zinc", (-dw + 0.018, 0.018, 0.03), (-dw + 0.018, 0.018, dh - 0.03), 0.004, 12)
                f.box("zinc", -dw + 0.022, 0.016, dh * 0.47, 0.030, 0.014, 0.09, 0.002, 1)
            continue
        with f.at(front(s * L / 4 - dw / 2 + (0.0012 if s > 0 else -0.0012) * 0, fy, 0.08)):
            _door(f, door, dw, dh, s, s < 0, look)
    # its sign: own design, a yellow triangle
    with f.at(front(-L / 4, fy - 0.0101, H * 0.74 + 0.04) @ turn("z", rng.uniform(-0.03, 0.03))):
        for mat, q, z in (("ink", 0.062, 0.0), ("mark_yellow", 0.050, 0.0004)):
            f.plate(mat, np.concatenate([arc(q * 0.86 * math.cos(math.radians(a)), q * 0.86 * math.sin(math.radians(a)), q * 0.14, a - 60, a + 60, 6) for a in (90, 210, 330)]), 0.0005, 0.0001, z)
        f.box("ink", 0, 0.006, 0.0009, 0.0075, 0.030, 0.0003, 0.0001, 1)
        f.lathe("ink", [(0.0042, 0), (0.0042, 0.0003), (0, 0.0003)], 18, (0, -0.018, 0.0009), (0, -0.018, 1))
    with f.at(front(-L / 4, fy - 0.0101, H * 0.74 - 0.055)):
        f.label(0.11, 0.032, (rng.choice(("CUTTING TOOLS", "MEASURING TOOLS", "SPARE PARTS", "SAFETY GEAR")), f"CABINET {look % 5 + 1}"), False)
    if ajar:
        for s in d.near:
            if isinstance(s, T.Detail) and s.name == "small_boxes":
                draw(f, [s])
            elif isinstance(s, sur.Box) and s.mat == "zinc":
                f.box("zinc", s.x, s.y, s.z + 0.0134, L - 0.005, s.sy, 0.0016, 0.0006, 1)
                f.box("zinc", s.x, s.y - s.sy / 2 + 0.001, s.z, s.sx, 0.0016, 0.0145, 0.0006, 1)
                for e in (-1, 1):
                    f.box("zinc", s.x + e * (s.sx / 2 - 0.004), s.y - s.sy / 2 + 0.04, s.z, 0.030, 0.018, 0.014, 0.001, 1)
    _ = t


@draws("thing_shelf")
def _shelf(f, d):
    look, L, D, H, _lv = d.args
    rng = f.rng
    m = next(s for s in d.near if isinstance(s, sur.Box)).mat
    zs = np.arange(0.04, H - 0.03, 0.05)
    hole = oblong(0.0085, 0.022, 0.004, 3)
    for sx in (-1, 1):
        for sy in (-1, 1):                                               # punched angle: two legs with their slots
            fr = front(sx * (L / 2 - 0.02), -D / 2, H / 2) if sy < 0 else back(sx * (L / 2 - 0.02), D / 2, H / 2)
            with f.at(fr):
                f.holed(m, 0.040, H, [[0.0], zs - H / 2], hole, 0.0018)
            fr = right(L / 2, sy * (D / 2 - 0.02), H / 2) if sx > 0 else move(0, 0, 0, math.pi) @ right(L / 2, -sy * (D / 2 - 0.02), H / 2)
            with f.at(fr):
                f.holed(m, 0.040, H, [[0.0], zs - H / 2], hole, 0.0018)
            f.box("plastic_black", sx * (L / 2 - 0.02), sy * (D / 2 - 0.02), 0, 0.046, 0.046, 0.018, 0.003, 2)
            f.box("plastic_black", sx * (L / 2 - 0.02), sy * (D / 2 - 0.02), H - 0.004, 0.044, 0.044, 0.006, 0.002, 2)
    for s in d.near:
        if isinstance(s, T.Detail):
            draw(f, [s])
        elif isinstance(s, sur.Box) and s.sz < 0.05:                      # a tray folded from sheet, bolted at its corners
            if s.mat == "ply":
                f.box("ply", 0, 0, s.z + 0.012, s.sx - 0.01, s.sy - 0.01, 0.016, 0.001, 1)
            else:
                f.box(s.mat, 0, 0, s.z + 0.0262, s.sx - 0.006, s.sy - 0.006, 0.0018, 0.0007, 1)
            for e in (-1, 1):
                f.box(s.mat, 0, e * (s.sy / 2 - 0.0040), s.z - 0.006, s.sx - 0.006, 0.0018, 0.0335, 0.0008, 1)
                f.box(s.mat, 0, e * (s.sy / 2 - 0.0105), s.z - 0.006, s.sx - 0.006, 0.013, 0.0016, 0.0007, 1)
                f.box(s.mat, e * (s.sx / 2 - 0.0040), 0, s.z - 0.006, 0.0018, s.sy - 0.006, 0.0335, 0.0008, 1)
                for q in (-1, 1):
                    f.box("zinc", q * (L / 2 - 0.02), e * (D / 2 - 0.006), s.z, 0.025, 0.012, 0.021, 0.001, 2)
                    f.bolt((q * (L / 2 - 0.02), e * D / 2, s.z + 0.010), (0, e, 0), 0.0068)
                    f.bolt((q * L / 2, e * (D / 2 - 0.02), s.z + 0.010), (q, 0, 0), 0.0068)
                x = -L / 2 + rng.uniform(0.12, 0.3)
                while x < L / 2 - 0.12:
                    with f.at((front if e < 0 else back)(x * (1 if e < 0 else -1) if e < 0 else x, e * (s.sy / 2 - 0.0028), s.z + 0.0105)):
                        f.label(0.060, 0.020, (rng.choice(ITEMS), f"{chr(65 + rng.randrange(6))}{rng.randrange(10, 99)}"), False)
                    x += rng.uniform(0.2, 0.55)
