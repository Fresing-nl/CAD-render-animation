"""The things in a workshop close up, second half (task 0860d): racking, steel rack, skip, welding screen, desk with its
chair, and the kinds the generator does not place yet. ``workshop_things_close.py`` says how it works."""

from __future__ import annotations

import math

import numpy as np

from . import surroundings as sur
from . import workshop_things as T
from .close_kit import along, back, circle, curve, front, move, noise1, oblong, right, turn
from .workshop_things_close import (IN, ITEMS, OUT, UP, _drawers, carton, draw, draws, plain, plank, shell, small_parts, tool_case)

_ = IN, carton, tool_case


# ------------------------------------------------------------------------------------------------------ shared pieces

def castor(f, x, y, r, top, a=0.0, mat="tread", brake=False, w=None):
    """A swivel castor with its plate at ``top``: fork from bent sheet, raceway, wheel with tyre and hub, axle."""
    w = w or r * 0.62
    with f.at(move(x, y, 0, a)):
        t = 0.0025
        f.box("zinc", 0, 0, top - 0.004, r * 1.7, r * 1.5, 0.004, 0.001, 1)
        for sx in (-1, 1):
            for sy in (-1, 1):
                f.bolt((sx * r * 0.66, sy * r * 0.56, top - 0.004), (0, 0, -1), max(0.005, r * 0.12))
        f.lathe("zinc", [(r * 0.50, 0), (r * 0.62, 0.002), (r * 0.62, 0.007), (r * 0.52, 0.010), (r * 0.42, 0.012)], 28, (0, 0, top - 0.016), (0, 0, 9))
        tx = r * 0.42
        for s in (-1, 1):
            o = [(tx - r * 0.24, r * 0.80), (tx + r * 0.24, r * 0.80), (tx + r * 0.30, r), (r * 0.50, top - 0.016), (-r * 0.50, top - 0.016), (-r * 0.34, top - 0.030)]
            with f.at(np.array(((1, 0, 0, 0), (0, 0, -1, s * (w / 2 + 0.004) + t / 2), (0, 1, 0, 0), (0, 0, 0, 1)), float)):
                f.plate("zinc", o, t, 0.0006)
            f.bolt((tx, s * (w / 2 + 0.004 + t / 2), r), (0, s, 0), max(0.006, r * 0.15), nut=s > 0)
        f.box("zinc", 0, 0, top - 0.0185, r * 0.98, w + 0.011, t, 0.001, 1)
        q = w / 2
        f.lathe(mat, [(r * 0.74, -q * 0.94), (r * 0.90, -q), (r * 0.975, -q * 0.82), (r, -q * 0.45), (r, q * 0.45), (r * 0.975, q * 0.82), (r * 0.90, q), (r * 0.74, q * 0.94)], 48, (tx, 0, r), (tx, 1, r), 50)
        f.lathe("plastic_grey", [(r * 0.10, -q * 1.02), (r * 0.26, -q * 1.02), (r * 0.30, -q * 0.6), (r * 0.62, -q * 0.6), (r * 0.66, -q * 0.93), (r * 0.745, -q * 0.94), (r * 0.745, q * 0.94),
                                 (r * 0.66, q * 0.93), (r * 0.62, q * 0.6), (r * 0.30, q * 0.6), (r * 0.26, q * 1.02), (r * 0.10, q * 1.02)], 40, (tx, 0, r), (tx, 1, r))
        if brake:
            f.box("steel_red", tx + r * 0.62, 0, r * 1.60, r * 0.62, w * 0.8, 0.004, 0.0015, 2)


def anchor(f, x, y, z, d=0.012):
    f.bolt((x, y, z), UP, d, nut=True, stub=0.018)


def section_i(b, h, tw, tf, r=0.008):
    """An I-beam's outline: ``b`` across x, ``h`` across y."""
    a, k = tw / 2, []
    for s in (0, 1, 2, 3):
        q = [(a + r * (1 - math.sin(t)), h / 2 - tf - r * (1 - math.cos(t))) for t in np.linspace(math.pi / 2, 0, 5)]     # the root radius
        pts = q + [(b / 2, h / 2 - tf), (b / 2, h / 2)]
        if s == 0:
            k += pts
        elif s == 1:
            k += [(-x, y) for x, y in pts[::-1]]
        elif s == 2:
            k += [(-x, -y) for x, y in pts]
        else:
            k += [(x, -y) for x, y in pts[::-1]]
    return k


def hollow(f, mat, p0, p1, a, b, t, r=None):
    """A rectangular tube from p0 to p1, open at its ends."""
    r = min(a, b) * 0.16 if r is None else r
    ln = math.dist(p0, p1)
    with f.at(along(p0, p1)):
        f.plate(mat, oblong(a, b, r, 4), ln, 0.0005, 0, 35, oblong(a - 2 * t, b - 2 * t, max(0.0008, r - t), 4))


# ----------------------------------------------------------------------------------------------------------- racking

@draws("thing_racking")
def _racking(f, d):
    """Punched uprights with the beams' hooks in their slots, safety pins, bolted struts, foot plates on anchors, load signs."""
    _look, L, D, _H, levels = d.args
    levels = levels or 1
    n, h, rng = T.bays(L), levels * T.LEVEL + 0.3, f.rng
    w, dd = L / n, D / 2 - 0.1
    pitch, pw, pd, t = 0.05, 0.09, 0.075, 0.0022
    slot = [(0.0065, 0.004), (0.0065, 0.010), (0.004, 0.0125), (-0.004, 0.0125), (-0.0065, 0.010), (-0.0065, 0.004), (-0.0038, -0.0115), (0.0038, -0.0115)]
    real = min(h, 3.3)
    for side in (-1, 1):
        yc = side * (D / 4 + 0.05)
        ys = (yc - dd / 2 + 0.05, yc + dd / 2 - 0.05)
        for i in range(n + 1):
            x = -L / 2 + 0.05 + (L - 0.1) * i / n
            for y, e in ((ys[0], -1), (ys[1], 1)):                       # e: the way its punched face looks
                rows = np.arange(0.06, real - 0.03, pitch)
                fy = y + e * pd / 2
                fr = front if e < 0 else back
                with f.at(fr(x, fy, real / 2)):
                    f.holed("rack_post", pw, real, [[-0.024, 0.024], rows - real / 2], slot, t)
                if h > real:                                             # out of reach: the slots as dark marks
                    f.box("rack_post", x, fy - e * t / 2, real, pw, t, h - real, 0.0005, 1)
                    V = [(sx + a, 0.0003, z + b) for z in np.arange(real + 0.03, h - 0.02, pitch) for sx in (-0.024, 0.024) for a, b in ((-0.006, -0.011), (0.006, -0.011), (0.006, 0.011), (-0.006, 0.011))]
                    with f.at(move(x, fy, 0, 0 if e < 0 else math.pi) @ np.diag((1.0, -1.0, 1.0, 1.0))):
                        f.mesh("dark", V, np.arange(len(V)).reshape(-1, 4)[:, ::-1])
                for s in (-1, 1):
                    f.box("rack_post", x + s * (pw / 2 - t / 2), y, 0.008, t, pd, h - 0.008, 0.0010, 1)
                    f.box("rack_post", x + s * (pw / 2 - 0.011), fy - e * (pd - t / 2), 0.008, 0.022, t, h - 0.008, 0.0008, 1)
                f.box("zinc", x, y, 0, 0.14, 0.12, 0.008, 0.001, 1)
                f.weld([(x - pw / 2, fy + e * 0.0005, 0.0085), (x + pw / 2, fy + e * 0.0005, 0.0085)], 0.003)
                anchor(f, x - 0.057, y + e * 0.040, 0.008)
                anchor(f, x + 0.057, y - e * 0.040, 0.008)
            for s in d.near:                                             # struts: channels bolted between the flanges
                if isinstance(s, sur.Beam) and abs(s.p0[0] - x) < 1e-6 and (s.p0[1] - yc) * 0 == 0 and abs(s.p0[1] - yc) < dd:
                    if (s.p0[1] - 0) * side < 0:
                        continue
                    o = [(-0.0135, -0.014), (0.0135, -0.014), (0.0135, 0.014), (0.0120, 0.014), (0.0120, -0.0125), (-0.0120, -0.0125), (-0.0120, 0.014), (-0.0135, 0.014)]
                    f.profile("rack_post", o, s.p0, s.p1, (1, 0, 0) if False else (0, 0, 1))
                    for p in (s.p0, s.p1):
                        for q in (-1, 1):
                            f.bolt((x + q * pw / 2, p[1], p[2]), (q, 0, 0), 0.010, nut=q > 0)
        for s in d.near:
            if not (isinstance(s, sur.Box) and s.mat == "rack_beam" and s.y * side > 0):
                continue
            e = -1 if s.y < yc else 1
            f.box("rack_beam", s.x, s.y, s.z, s.sx, s.sy, s.sz, 0.0045, 3, wear=0.012)
            f.box("rack_beam", s.x, s.y - e * 0.012, s.z + s.sz * 0.70, s.sx - 0.01, s.sy + 0.0005, 0.0016, 0.0005, 1)
            for q in (-1, 1):                                            # the end plate: an angle round the post, hooks in the slots
                px = s.x + q * s.sx / 2
                post = px + q * 0.05
                fy = s.y + e * (pd / 2 + 0.0022)
                z0, ph = s.z - 0.035, 0.20
                f.box("rack_beam", px - q * 0.0018, s.y, z0, 0.0036, pd - 0.002, ph, 0.001, 1)
                f.box("rack_beam", px + q * 0.0045, fy, z0, 0.014, 0.0036, ph, 0.0012, 1)
                f.weld([(px - q * 0.004, s.y + e * s.sy / 2, s.z), (px - q * 0.004, s.y + e * s.sy / 2, s.z + s.sz)], 0.0035)
                f.weld([(px - q * 0.004, s.y - s.sy / 2, s.z + s.sz), (px - q * 0.004, s.y + s.sy / 2, s.z + s.sz)], 0.0035)
                base = 0.06 + round((z0 + 0.03 - 0.06) / pitch) * pitch
                sx = post - q * 0.024
                for k in range(4):
                    zz = base + k * pitch
                    a = px + q * 0.0105
                    P = [(a, fy, zz), (sx - q * 0.0035, fy, zz), (sx + q * 0.0005, fy - e * 0.0012, zz), (sx + q * 0.0020, fy - e * 0.0060, zz - 0.001)]
                    f.sweep("rack_beam", P, np.array(((-0.0072, -0.0016), (0.0072, -0.0016), (0.0072, 0.0016), (-0.0072, 0.0016))), (0, e, 0), sharp=25)
                zz = base + 1.5 * pitch
                f.rod("chrome", (px + q * 0.004, fy + e * 0.0018, zz), (px + q * 0.004, fy + e * 0.0075, zz), 0.0045, 16)       # the safety pin
                f.wire("zinc", [(px + q * 0.004, fy + e * 0.006, zz), (px - q * 0.004, fy + e * 0.0075, zz + 0.012), (px - q * 0.006, fy + e * 0.003, zz + 0.026)], 0.0012, 6, 4)
            out = e * side > 0                                           # the aisle's side: signs and places
            if out:
                fr = front if e < 0 else back
                g = 1 if e < 0 else -1
                with f.at(fr(s.x, s.y + e * (s.sy / 2 + 0.0004), s.z + s.sz * 0.42)):
                    for k in range(3):
                        with f.at(move((k - 1) * s.sx * 0.31, 0, 0)):
                            f.label(0.13, 0.055, (f"{chr(65 + rng.randrange(8))}-{rng.randrange(10, 60)}-{int(round(s.z / T.LEVEL + 0.1))}{k + 1}",))
                    with f.at(move(g * 0 - s.sx * 0.455, 0, 0)):
                        f.plate("mark_yellow", oblong(0.10, 0.070, 0.006), 0.0008, 0.0002)
                        f.text("ink", "MAX", 0.012, 0, 0.018, 0.0008, most=0.08)
                        f.text("ink", "2400 KG", 0.016, 0, -0.006, 0.0008, most=0.086)
                        for a in (-1, 1):
                            f.rivet((a * 0.043, 0.028, 0.0008), (0, 0, 1), 0.005)
        for s in d.near:                                                 # guards: bent from plate, on their own anchors
            if isinstance(s, sur.Box) and s.mat == "guard" and s.y * side > 0:
                q = 1 if s.x > 0 else -1
                r = 0.030
                u = np.linspace(-math.pi / 2, math.pi / 2, 9)
                o = [(-0.030, -0.070)] + [(r * math.cos(a) - 0.0, -0.070 + r + r * math.sin(a)) for a in u[:5]] + [(r * math.cos(a), 0.070 - r + r * math.sin(a)) for a in u[4:]] + [(-0.030, 0.070)]
                i = [(-0.030, 0.064)] + [((r - 0.006) * math.cos(a), 0.070 - r + (r - 0.006) * math.sin(a)) for a in u[4:][::-1]] + \
                    [((r - 0.006) * math.cos(a), -0.070 + r + (r - 0.006) * math.sin(a)) for a in u[:5][::-1]] + [(-0.030, -0.064)]
                with f.at(move(s.x, s.y, 0.008, 0 if q > 0 else math.pi)):
                    f.plate("guard", o + i, s.sz - 0.008, 0.0012)
                    f.box("guard", -0.002, 0, -0.008, 0.064, 0.139, 0.008, 0.001, 1)
                    f.weld([(0.001, -0.070, 0.0005), (0.030, -0.041, 0.0005), (0.030, 0.041, 0.0005), (0.001, 0.070, 0.0005)], 0.004)
                    anchor(f, -0.012, 0.0, 0.0, 0.014)
                    for k in range(3):
                        zz = 0.09 + 0.11 * k
                        f.sheet("ink", [[(0.0304, -0.041, zz + 0.0), (0.0304, 0.041, zz + 0.05)], [(0.0304, -0.041, zz + 0.045), (0.0304, 0.041, zz + 0.095)]])


# -------------------------------------------------------------------------------------------------------- steel rack

@draws("thing_steel_rack")
def _steel_rack(f, d):
    _look, L, D, H, _lv = d.args
    near, rng, back_ = d.near, f.rng, D / 2 - 0.1
    ends = [s for s in near if isinstance(s, sur.Tube) and s.mat == "steel_black"]
    boxes = [s for s in near if isinstance(s, sur.Box) and s.mat == "steel_black"]
    for s in near:
        if isinstance(s, sur.Box) and s.mat == "rack_post":
            if s.sz > 1.0:                                               # a rolled post, bored for its arms
                with f.at(move(s.x, s.y, 0.132)):
                    f.plate("rack_post", section_i(0.12, 0.18, 0.008, 0.011), H - 0.132, 0.0012)
                for z in np.arange(0.30, H - 0.1, 0.1):
                    for e in (-1, 1):
                        f.lathe("dark", [(0.0085, 0), (0.0085, 0.0003), (0, 0.0003)], 14, (s.x + e * 0.036, s.y - 0.09, z), (s.x + e * 0.036, -9, z), edge=False)
                f.box("rack_post", s.x, s.y, H - 0.001, 0.118, 0.178, 0.003, 0.001, 1)
            else:                                                        # its foot: a beam on the floor, gussets, anchors
                y0, y1 = -(D - 0.02) / 2, (D - 0.02) / 2
                with f.at(along((s.x, y0, 0.065), (s.x, y1, 0.065))):
                    f.plate("rack_post", section_i(0.12, 0.13, 0.007, 0.010), y1 - y0, 0.0012)
                f.box("rack_post", s.x, y0 - 0.003, 0.002, 0.116, 0.006, 0.126, 0.001, 1)
                for e in (-1, 1):
                    f.weld([(s.x + e * 0.06, back_ - 0.09, 0.1315), (s.x + e * 0.06, back_ + 0.09, 0.1315)], 0.006)
                    for yy in (y0 + 0.10, 0.1, y1 - 0.03):
                        anchor(f, s.x + e * 0.042, yy, 0.010)
                f.weld([(s.x - 0.06, back_ - 0.0905, 0.1315), (s.x + 0.06, back_ - 0.0905, 0.1315)], 0.006)
                with f.at(np.array(((0, 0, 1, s.x - 0.004), (1, 0, 0, back_ - 0.09), (0, 1, 0, 0.13), (0, 0, 0, 1)), float)):
                    f.plate("rack_post", [(-0.16, 0.0), (0, 0), (0, 0.18), (-0.02, 0.18), (-0.16, 0.03)], 0.008, 0.001)
        elif isinstance(s, sur.Beam) and s.mat == "rack_beam":           # an arm: tapered, on a plate with four bolts
            x, y1 = s.p0[0], s.p0[1]
            y0, z = s.p1[1], s.p0[2]
            f.box("rack_beam", x, back_ - 0.09 - 0.005, z - 0.075, 0.115, 0.010, 0.15, 0.0015, 2)
            for a in (-1, 1):
                for b in (-1, 1):
                    f.bolt((x + a * 0.036, back_ - 0.10, z + b * 0.052), OUT, 0.014)
            ln = y1 - 0.02 - y0
            ang = math.atan2(s.p1[2] - z, ln)
            with f.at(move(x, back_ - 0.10, z) @ turn("x", -ang)):
                P = np.array([[(q, yy, zz) for q, zz in oblong(0.066, hh, 0.008, 4) + (0, 0.040 - hh / 2)] for yy, hh in ((-ln, 0.050), (0.0, 0.080))])
                f.sheet("rack_beam", P, 0, 35, True)
                f.box("rack_beam", 0, -ln, -0.0095, 0.064, 0.004, 0.049, 0.001, 1)
                f.weld([(-0.034, -0.001, -0.036), (-0.034, -0.001, 0.037), (0.034, -0.001, 0.037), (0.034, -0.001, -0.036)], 0.005)
        elif isinstance(s, sur.Box) and s.mat == "rack_beam":            # the stop at its end
            f.rod("rack_beam", (s.x, s.y, s.z - 0.01), (s.x, s.y, s.z + s.sz), 0.013, 24, 0.002)
        elif isinstance(s, sur.Beam) and s.mat == "rack_post":           # bracing: angles, bolted
            f.profile("rack_post", [(-0.02, 0), (0.02, 0), (0.02, 0.004), (-0.016, 0.004), (-0.016, 0.04), (-0.02, 0.04)], s.p0, s.p1, (0, 1, 0))
            v = np.asarray(s.p1, float) - np.asarray(s.p0, float)
            for k in (0.02, 0.98):
                p = np.asarray(s.p0, float) + v * k
                f.bolt((p[0], p[1], p[2]), (0, 1, 0), 0.012)
        elif isinstance(s, sur.Tube) and s.mat != "steel_black":
            tube = any(math.dist(e.p0, s.p0) < 0.012 or math.dist(e.p1, s.p0) < 0.012 for e in ends)
            paint = s.mat.startswith("mark_")
            f.rod(s.mat, s.p0, s.p1, s.r, 28, 0.0006, s.r * (0.86 if tube else 0.0), "mill_steel" if paint and tube else None)
        elif isinstance(s, sur.Box) and s.mat != "steel_black":
            sq = abs(s.sy - s.sz) < 0.004 and s.sy > 0.03 and any(abs(b.y - s.y) < 0.004 and abs(b.z - s.z) < 0.02 for b in boxes)
            if sq:
                a = s.sy - 0.0006
                hollow(f, s.mat, (s.x - s.sx / 2, s.y, s.z + s.sz / 2), (s.x + s.sx / 2, s.y, s.z + s.sz / 2), a, a, max(0.003, a * 0.06))
            else:
                f.box(s.mat, s.x, s.y, s.z, s.sx, s.sy, s.sz, min(0.0012, min(s.sy, s.sz) * 0.2), 2, s.rot, 0.004)
        elif not isinstance(s, (sur.Box, sur.Tube)):
            plain(f, s)
    tags = [s for s in near if isinstance(s, sur.Tube) and s.mat.startswith("mark_")]
    for s in tags[::3]:                                                  # a tag wired to a bundle's end
        x, y, z = s.p0
        with f.at(front(x - 0.004, y - 0.012, z - s.r - 0.045) @ turn("y", 0.9 + rng.uniform(-0.3, 0.3)) @ turn("z", rng.uniform(-0.2, 0.2))):
            f.plate("aluminium", oblong(0.075, 0.034, 0.005), 0.0008, 0.0002)
            f.text("ink", rng.choice(("S355 J2 6M", "S235 JR 6M", "HEAT 48213", "1.4301 6M")), 0.007, 0, 0.004, 0.0008, most=0.062)
        f.wire("zinc", [(x + 0.03, y, z - s.r - 0.002), (x + 0.005, y - 0.012, z - s.r - 0.014), (x - 0.004, y - 0.013, z - s.r - 0.030)], 0.0008, 5, 5)
    for x in (-L / 2 + 0.6, 0, L / 2 - 0.6):
        with f.at(front(x, back_ - 0.0905, H - 0.17)):
            f.plate("mark_yellow", oblong(0.10, 0.075, 0.006), 0.0008, 0.0002)
            f.text("ink", "ARM 600 KG", 0.012, 0, 0.012, 0.0008, most=0.085)
            f.text("ink", "MAX 9 T", 0.012, 0, -0.012, 0.0008, most=0.085)


# --------------------------------------------------------------------------------------------------------------- skip

def _finer(P, k):
    """A grid of points drawn finer, softly."""
    P = np.asarray(P, float)
    A = np.stack([curve(row, k) for row in P])
    return np.stack([curve(A[:, j], k) for j in range(A.shape[1])], 1)


def curls(f, x0, x1, y0, y1, height, n, mat="swarf"):
    """Swarf: ribbons wound to springs, whole ones and bits, blue where they ran hot."""
    rng = f.rng
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        r, w, turns = rng.uniform(0.004, 0.011), rng.uniform(0.0025, 0.006), rng.uniform(0.7, 5.0)
        m = max(6, int(turns * 9))
        a = np.linspace(0, turns * 2 * math.pi, m)
        pitch = w * rng.uniform(1.1, 1.9)
        bend = rng.uniform(-6, 6)
        z = a / (2 * math.pi) * pitch
        rr = r * (1 + 0.25 * np.sin(a * 0.31 + x * 90))
        P = np.stack([np.stack([rr * np.cos(a) + bend * (z + e) ** 2, rr * np.sin(a), z + e], 1) for e in (0.0, w)])
        with f.at(move(x, y, height(x, y) + rng.uniform(-0.004, 0.012), rng.uniform(0, 6.3)) @ turn("x", rng.uniform(0.5, 2.4))):
            f.sheet(mat if rng.random() < 0.85 else "scrap", P, 0, 80)


@draws("thing_bin")
def _bin(f, d):
    """A tipping skip: folded and welded sheet, a rolled rim, fork pockets with their chain, real castors, what is in it."""
    _look, L, D, H, _lv = d.args
    near, rng = d.near, f.rng
    m, z0, b, t = near[0].mat, 0.2, D - 0.04, 0.003
    prof = np.array(((-L / 2 + 0.02, H - 0.02), (-L / 2 + 0.34, z0), (L / 2 - 0.06, z0), (L / 2 - 0.02, H - 0.02)))
    c = prof.mean(0)
    inn = np.array([p + (c - p) / np.linalg.norm(c - p) * t * 1.5 for p in prof])
    soft = [np.array(curve_corner(q, 0.018)) for q in (prof, inn)]
    for q, side in ((soft[0], 1), (soft[1], -1)):                        # the trough: outside and inside
        P = np.array([[(x, y, z) for x, z in q] for y in (-b / 2 + 0.001, b / 2 - 0.001)])
        f.sheet(m, P[::-1] if side > 0 else P, 0, 35)
    for e in (-1, 1):                                                    # its two sides
        o = np.r_[prof[1:3], [prof[3]], [prof[0]]]
        with f.at(np.array(((1, 0, 0, 0), (0, 0, -1, e * b / 2 + t / 2), (0, 1, 0, 0), (0, 0, 0, 1)), float)):
            f.plate(m, o, t, 0.0006)
        for k in range(3):
            p, q = prof[k], prof[k + 1]
            f.weld([(p[0], e * (b / 2 - t / 2), p[1]), (q[0], e * (b / 2 - t / 2), q[1])], 0.0045)
        for x in (-0.12, 0.22):                                          # stiffeners: channels, welded on
            f.box(m, x, e * (b / 2 + 0.010), z0 + 0.02, 0.045, 0.018, H - z0 - 0.065, 0.004, 3)
            f.weld([(x - 0.0235, e * (b / 2 + 0.002), z0 + 0.03), (x - 0.0235, e * (b / 2 + 0.002), z0 + 0.14)], 0.003)
            f.weld([(x + 0.0235, e * (b / 2 + 0.002), H - 0.18), (x + 0.0235, e * (b / 2 + 0.002), H - 0.07)], 0.003)
        f.bar(m, (prof[0][0] - 0.018, e * b / 2, H - 0.02), (prof[3][0] + 0.018, e * b / 2, H - 0.02), 0.038, 0.038, 0.006, 3)
    for x in (prof[0][0], prof[3][0]):
        f.bar(m, (x, -b / 2, H - 0.02), (x, b / 2, H - 0.02), 0.037, 0.037, 0.006, 3)
    ln = L * 0.72
    for y in (-0.22, 0.22):                                              # the fork pockets
        hollow(f, m, (0.06 - ln / 2, y, 0.1425), (0.06 + ln / 2, y, 0.1425), 0.16, 0.085, 0.004, 0.008)
        for e in (-1, 1):
            f.weld([(0.06 - ln / 2 + 0.05, y + e * 0.080, 0.186), (0.06 + ln / 2 - 0.05, y + e * 0.080, 0.186)], 0.004)
    links = 11                                                           # the chain that holds it to the truck
    for k in range(links):
        with f.at(move(L / 2 - 0.10 + 0.002 * k, -0.10 + 0.02 * k, 0.196 - 0.050 * math.sin(math.pi * k / (links - 1)), 0) @ turn("z", math.pi / 2) @ turn("x", math.pi / 2 * (k % 2) + 0.3)):
            f.wire("zinc", np.c_[oblong(0.030, 0.017, 0.0084, 4), np.zeros(16)], 0.0022, 7, 2, True)
    for x in (-L * 0.24, L * 0.36):
        for y in (-b / 2 + 0.07, b / 2 - 0.07):
            f.box(m, x, y, 0.118, 0.10, 0.10, 0.085, 0.003, 2)
            castor(f, x, y, 0.050, 0.118, rng.uniform(-3, 3), brake=x > 0, w=0.036)
    f.rod("zinc", (L / 2 - 0.055, -b * 0.30, z0 + 0.09), (L / 2 + 0.012, -b * 0.30, z0 + 0.20), 0.007, 16)      # the lever that lets it tip
    f.ball("handle_red", (L / 2 + 0.013, -b * 0.30, z0 + 0.205), 0.016, 20)
    with f.at(front(L * 0.05, -b / 2 - 0.0018, H - 0.18)):
        f.label(0.16, 0.085, ({"swarf": "STEEL SWARF", "scrap": "SCRAP STEEL", "board": "CARDBOARD", "wood_old": "WOOD"}.get(_fill(near), "WASTE"), "EMPTY WHEN FULL"), False)
    with f.at(front(-L * 0.24, -b / 2 - 0.0018, H - 0.17)):
        f.plate("aluminium", oblong(0.075, 0.045, 0.003), 0.0008, 0.0002)
        f.text("ink", "300 L  500 KG", 0.007, 0, 0.006, 0.0008, most=0.065)
        f.text("ink", f"NO {rng.randrange(1000, 9999)}", 0.007, 0, -0.008, 0.0008, most=0.05)
    heap = [s for s in near if isinstance(s, sur.Loft)][-1]
    G = _finer(heap.rings, 4)
    G[..., 2] += np.array([[rng.uniform(-0.004, 0.004) for _ in range(G.shape[1])] for _ in range(G.shape[0])])
    kind = heap.mat
    f.sheet("board" if kind == "board" else "scrap" if kind != "wood_old" else "blocks", G, 0, 30)
    xs, ys = G[0, :, 0], G[:, 0, 1]

    def height(x, y):
        return G[int(np.argmin(np.abs(ys - y))), int(np.argmin(np.abs(xs - x))), 2]
    a, e, y0, y1 = xs.min() + 0.03, xs.max() - 0.03, ys.min() + 0.03, ys.max() - 0.03
    if kind == "swarf":
        curls(f, a, e, y0, y1, height, 800)
    elif kind == "scrap":
        curls(f, a, e, y0, y1, height, 260)
        for _ in range(70):                                              # offcuts: discs, strips, corners
            x, y = rng.uniform(a, e), rng.uniform(y0, y1)
            with f.at(move(x, y, height(x, y) + 0.004, rng.uniform(0, 6.3)) @ turn("x", rng.uniform(-0.5, 0.5))):
                k = rng.randrange(4)
                mat = rng.choice(("mill_steel", "bare_steel", "mill_steel"))
                if k == 0:
                    f.rod(mat, (0, 0, 0), (0, 0, rng.uniform(0.004, 0.02)), rng.uniform(0.01, 0.028), 24, 0.0006)
                elif k == 1:
                    f.box(mat, 0, 0, 0, rng.uniform(0.05, 0.16), rng.uniform(0.012, 0.03), 0.005, 0.0005, 1)
                elif k == 2:
                    f.plate(mat, [(0, 0), (rng.uniform(0.04, 0.09), 0), (0, rng.uniform(0.04, 0.08))], 0.005, 0.0004)
                else:
                    hollow(f, mat, (0, 0, 0.015), (rng.uniform(0.03, 0.10), 0, 0.015), 0.03, 0.03, 0.003)
    for s in near:
        if isinstance(s, sur.Beam) and s.mat in ("board", "board_white", "wood", "mill_steel") and s.h < 0.03:
            ln = math.dist(s.p0, s.p1)
            with f.at(along(s.p0, s.p1)):
                if s.mat == "wood":
                    with f.at(turn("y", math.pi / 2)):
                        plank(f, "wood" if rng.random() < 0.6 else "ply", -ln / 2, 0, -s.h / 2, ln, s.w, s.h, "x", 0.08 if rng.random() < 0.3 else 0.0, [(-ln * 0.42, 0.0)])
                elif s.mat == "mill_steel":
                    f.box("mill_steel", 0, 0, 0, s.w, s.h, ln, 0.0008, 1)
                else:                                                    # a flap of a torn box, creased, corrugated at its edge
                    n = 9
                    u, v = np.meshgrid(np.linspace(-s.w / 2, s.w / 2, n), np.linspace(0, ln, n))
                    q = 0.018 * np.maximum(0, np.abs(u) / (s.w / 2) - 0.45) * rng.choice((-1, 1)) + noise1(rng, n, 0.003, 3)[None]
                    f.sheet(s.mat, np.stack([u, q, v], 2), 0.0035, 60)
    if kind == "wood_old":                                               # broken boards and sticks over the heap
        for _ in range(34):
            x, y, ln = rng.uniform(a + 0.1, e - 0.1), rng.uniform(y0 + 0.08, y1 - 0.08), rng.uniform(0.12, 0.42)
            ln = min(ln, 2 * min(x - a, e - x, y - y0, y1 - y) + 0.14)
            with f.at(move(x, y, height(x, y) + rng.uniform(0.0, 0.03), rng.uniform(0, 6.3)) @ turn("y", rng.uniform(-0.3, 0.3))):
                plank(f, rng.choice(("wood", "wood_old", "wood_old", "ply")), 0, 0, 0, ln, rng.uniform(0.04, 0.10), rng.uniform(0.012, 0.024), "x", 0.07 if rng.random() < 0.3 else 0.0, [(ln * 0.38, 0.0)])
    if kind == "board":                                                  # flattened boxes and paper between them
        for _ in range(95):
            x, y = rng.uniform(a + 0.05, e - 0.05), rng.uniform(y0 + 0.05, y1 - 0.05)
            w, h, n = rng.uniform(0.10, 0.30), rng.uniform(0.09, 0.22), 7
            u, v = np.meshgrid(np.linspace(-w / 2, w / 2, n), np.linspace(-h / 2, h / 2, n))
            mat = rng.choice(("board", "board", "board_white", "paper"))
            q = (0.016 if mat == "paper" else 0.006) * np.sin(u * rng.uniform(10, 40) + v * rng.uniform(-30, 30) + rng.uniform(0, 6)) + 0.12 * np.maximum(0, u - w * 0.15) * rng.choice((0, 1, 2))
            with f.at(move(x, y, height(x, y) + rng.uniform(0.004, 0.035), rng.uniform(0, 6.3)) @ turn("x", rng.uniform(-0.5, 0.5))):
                f.sheet(mat, np.stack([u, v, q], 2), 0.0004 if mat == "paper" else 0.0035, 60)


def _fill(near) -> str:
    return [s for s in near if isinstance(s, sur.Loft)][-1].mat


def curve_corner(q, r):
    """A polyline with its inner corners rounded by ``r``."""
    q = np.asarray(q, float)
    out = [q[0]]
    for a, b, c in zip(q[:-2], q[1:-1], q[2:]):
        u, w = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        for s in np.linspace(0, 1, 7):
            out.append((1 - s) ** 2 * (b + u * r) + 2 * s * (1 - s) * b + s * s * (b + w * r))
    return out + [q[-1]]


# ------------------------------------------------------------------------------------------------------------- screen

@draws("thing_screen")
def _screen(f, d):
    """A welding screen: a curtain of PVC on rings through its eyelets, hemmed; a frame of tube with welded corners."""
    _look, L, D, H, _lv = d.args
    near, rng, r, x = d.near, f.rng, 0.017, L / 2 - 0.05
    m, cloth = near[0].mat, next(s for s in near if isinstance(s, sur.Loft))
    path = [(-x, 0, 0.10), (-x, 0, H - r - 0.05)] + [(-x + 0.05 * (1 - math.cos(a)), 0, H - r - 0.05 + 0.05 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)[1:]]
    path += [(-p[0], p[1], p[2]) for p in path[::-1]]
    f.sweep(m, path, circle(r, 24), (0, 1, 0), sharp=70)
    f.rod(m, (-x, 0, 0.2), (x, 0, 0.2), r * 0.8, 22)
    for s in (-1, 1):
        f.lathe("weld", [(r * 0.8, 0), (r * 1.05, 0.002), (r * 1.05, 0.004), (r * 0.8, 0.008)], 24, (s * (x - r * 0.95), 0, 0.2), (0, 0, 0.2))
        f.bar(m, (s * x, -D / 2 + 0.03, 0.1), (s * x, D / 2 - 0.03, 0.1), 0.040, 0.030, 0.004, 3)
        f.lathe("weld", [(r, 0), (r * 1.28, 0.001), (r * 1.18, 0.005), (r, 0.0075)], 24, (s * x, 0, 0.115), (s * x, 0, 9))
        for e in (-1, 1):
            f.box("plastic_black", s * x, e * (D / 2 - 0.030), 0.0855, 0.036, 0.004, 0.027, 0.001, 1)
            castor(f, s * x, e * (D / 2 - 0.05), 0.030, 0.085, rng.uniform(-3, 3), brake=e < 0, w=0.022)
    R = np.asarray(cloth.rings, float)[::-1]                             # from below up
    n, cols = 26, R.shape[1] * 3
    u = np.linspace(0, R.shape[1] - 1, cols)
    P = np.zeros((n, cols, 3))
    p = [rng.uniform(0, 6.3) for _ in range(4)]
    for i, v in enumerate(np.linspace(0, 2, n)):
        j = min(1, int(v))
        ring = R[j] * (1 - v + j) + R[j + 1] * (v - j)
        for c in range(3):
            P[i, :, c] = np.interp(u, np.arange(R.shape[1]), ring[:, c])
        P[i, :, 1] += 0.0035 * np.sin(u * 0.55 + p[0] + 1.7 * v) + 0.002 * np.sin(u * 1.3 + p[1] - 2.0 * v)
        P[i, :, 2] += 0.004 * np.sin(u * 0.2 + p[2]) * (1 - v / 2)
    f.sheet(cloth.mat, P, 0, 80)
    for i0, i1 in ((0, 1), (n - 2, n - 1)):                              # hems: the edge folded over and welded
        Q = np.stack([P[i0], P[i1]]) + (0, -0.0012, 0)
        f.sheet(cloth.mat, Q, 0, 80)
    top, z1 = P[-1], P[-1][0][2]
    for k in range(10):
        xx = -x + 0.03 + (2 * x - 0.06) * k / 9
        y = float(np.interp(xx, top[:, 0], top[:, 1]))
        with f.at(front(xx, y, z1 - 0.022)):
            for s in (-1, 1):
                f.lathe("brass", [(0.0062, 0), (0.0062, 0.0016), (0.0085, 0.0022), (0.0112, 0.0014), (0.0118, 0.0)], 26, (0, 0, 0), (0, 0, s))
            f.lathe("dark", [(0.0061, 0.0), (0, 0.0)], 20, (0, 0, 0.0013), (0, 0, 9), edge=False)
        zc = (H - r + z1 - 0.022) / 2
        q, h = circle(1.0, 20), (H - r) - (z1 - 0.022) + 0.040
        f.wire("chrome", [(xx + 0.004 * a, y * 0.5 + 0.021 * a, zc + h / 2 * b) for a, b in q], 0.0019, 8, 1, True)
    with f.at(front(-x * 0.55, -0.05, H * 0.66)):
        pass
    with f.at(front(x * 0.4, float(np.interp(x * 0.4, P[4][:, 0], P[4][:, 1])) - 0.004, 0.37)):
        f.text("print_white", "EN ISO 25980", 0.012, 0, 0, 0, most=0.12)


# --------------------------------------------------------------------------------------------------------------- desk

@draws("thing_desk")
def _desk(f, d):
    _look, L, D, H, _lv = d.args
    rng, near = f.rng, d.near
    for s in near:
        if isinstance(s, T.Detail):
            if s.name == "rbox":
                mat, x, y, z, sx, sy, sz = s.args[:7]
                if mat in ("desk_top", "desk_oak"):                      # the board, its glued-on edge, a cable outlet
                    f.box(mat, x, y, z, sx - 0.002, sy - 0.002, sz, 0.0006, 1)
                    for e in (-1, 1):
                        f.box(mat, 0, e * (sy / 2 - 0.0008), z + 0.0002, sx, 0.0018, sz - 0.0004, 0.0008, 2)
                        f.box(mat, e * (sx / 2 - 0.0008), 0, z + 0.0002, 0.0018, sy - 0.003, sz - 0.0004, 0.0008, 2)
                    f.lathe("plastic_grey", [(0.0, 0.0012), (0.028, 0.0012), (0.029, 0.002), (0.038, 0.002), (0.040, 0.0)], 40, (0.0, sy / 2 - 0.07, z + sz), (0, sy / 2 - 0.07, 9))
                    f.box("dark", 0, sy / 2 - 0.045, z + sz + 0.0011, 0.030, 0.014, 0.0003, 0.0001, 1)
                elif mat == "plastic_black" and sy < 0.05 and sz > 0.2:
                    with f.at(move(*s.at)):
                        _monitor(f, sx, sz, z)
                elif mat == "plastic_black" and sx > 0.3 and sz < 0.05:
                    _keyboard(f, x, y, z, sx, sy)
                elif mat == "plastic_black" and sx < 0.1:
                    _mouse(f, x, y, z, D)
                else:
                    draw(f, [s])
            else:
                draw(f, [s])
        elif isinstance(s, sur.Box):
            if s.mat in ("plastic_black", "monitor") and s.z < H + 0.2 and s.mat == "monitor" or s.mat == "plastic_grey":
                continue
            if s.sy == 0.28 and s.sz == 0.31:
                _binder(f, s)
            elif s.mat == "paper":
                _papers(f, s)
            elif s.mat == "plastic_black" and s.z >= H - 0.001:
                continue                                                 # (a monitor's foot: drawn with it)
            elif s.sx == 0.05 and s.sy == 0.07:                          # a leg: two tubes, one in the other, a foot rail
                f.box(s.mat, s.x, s.y, s.z, 0.050, 0.070, s.sz * 0.62, 0.006, 3)
                f.box(s.mat, s.x, s.y, s.z + s.sz * 0.6, 0.044, 0.064, s.sz * 0.4, 0.005, 3)
                f.box("plastic_black", s.x, s.y, s.z + s.sz * 0.618, 0.052, 0.072, 0.006, 0.002, 2)
                f.screw((s.x, s.y - 0.0352, s.z + s.sz * 0.55), OUT, 0.010)
            else:
                f.box(s.mat, s.x, s.y, s.z, s.sx, s.sy, s.sz, 0.004, 3, s.rot)
                if s.z < 0.01 and s.sy > 0.4:
                    for e in (-1, 1):
                        f.box("plastic_black", s.x, s.y + e * (s.sy / 2 - 0.004), s.z, s.sx + 0.004, 0.012, s.sz + 0.003, 0.004, 2)
        else:
            plain(f, s)
    f.wire("cable", [(0.0, D / 2 - 0.045, H), (0.02, D / 2 - 0.05, H - 0.06), (0.14, D / 2 - 0.06, H - 0.12), (0.3, D / 2 - 0.05, H - 0.10), (0.34, D / 2 - 0.03, H - 0.3), (0.33, D / 2 - 0.02, 0.05),
                     (0.38, D / 2 - 0.03, 0.006), (0.5, D / 2 - 0.02, 0.005)], 0.0040, 8, 8)


def _monitor(f, w, h, z):
    """Frame: x along, the screen to −y, its foot on the desk."""
    f.box("case_black", 0, 0.004, z, w, 0.022, h, 0.004, 3)
    shell(f, "case_black", [(w * 0.62, 0.030, 0.012, z + h * 0.18), (w * 0.62, 0.030, 0.012, z + h * 0.80)], 5, bend=lambda P: P + np.array((0, 0.022, 0)))
    f.box("dark", 0, -0.0072, z + 0.012, w - 0.012, 0.0008, h - 0.019, 0.0002, 1, wear=0)
    sw, sh = w - 0.018, h - 0.032
    with f.at(front(0, -0.0077, z + 0.018 + sh / 2)):                    # a drawing program with a part in it
        def pane(mat, x, y, a, b, lift=0.0):
            f.mesh(mat, [(x - a / 2, y - b / 2, lift), (x + a / 2, y - b / 2, lift), (x + a / 2, y + b / 2, lift), (x - a / 2, y + b / 2, lift)], np.array([[0, 1, 2, 3]]))
        pane("monitor", 0, 0, sw, sh)
        pane("line_light", 0, sh * 0.47, sw, sh * 0.06, 0.0002)
        pane("line_light", -sw * 0.43, -sh * 0.03, sw * 0.14, sh * 0.94, 0.0002)
        for k in range(11):
            pane("ink", -sw * 0.435, sh * 0.36 - k * sh * 0.055, sw * f.rng.uniform(0.05, 0.10), sh * 0.012, 0.0004)
        for k in range(9):
            pane("line_orange" if k == 3 else "blue_ink", -sw * 0.46 + k * sw * 0.045, sh * 0.47, sw * 0.020, sh * 0.034, 0.0004)
        for r, ri in ((0.105, 0.092), (0.060, 0.056), (0.030, 0.0)):
            f.plate("print_white" if r != 0.06 else "ink", circle(r, 48, 0, r * 0.62) + (sw * 0.09, -sh * 0.02), 0.0003, 0, 0.0002, 40, circle(ri, 48, 0, ri * 0.62) + (sw * 0.09, -sh * 0.02) if ri else None)
        for q in circle(0.077, 8, 0.3, 0.077 * 0.62):
            f.plate("ink", circle(0.008, 20, 0, 0.005) + q + (sw * 0.09, -sh * 0.02), 0.0003, 0, 0.0005)
    f.box("case_black", 0, 0.034, 0.008, 0.052, 0.016, z + h * 0.45, 0.004, 3)
    f.box("case_black", 0, 0.034, 0.0, 0.225, 0.165, 0.010, 0.0045, 3)
    f.box("line_light", w * 0.46, -0.0074, z + 0.006, 0.006, 0.001, 0.0015, 0.0002, 1)


def _keyboard(f, x, y, z, w, d):
    with f.at(move(x, y, z) @ turn("x", 0.05)):
        f.box("case_black", 0, 0, 0.001, w, d, 0.0145, 0.0045, 3)
        f.box("dark", -w * 0.0, 0, 0.0145, w - 0.016, d - 0.016, 0.0012, 0.0004, 1, wear=0)
        p = 0.0186
        rows = ((15, 0.5), (15, 0.0), (14, 0.25), (13, 0.5), (12, 0.8))
        for j, (n, off) in enumerate(rows):
            for i in range(n + 4):
                kx = -w / 2 + 0.018 + (off if i < n else 0.0) * p * 0.6 + (i if i < n else i + (15 - n) + 0.4) * p
                if kx > w / 2 - 0.013:
                    continue
                ky = d / 2 - 0.018 - j * 0.0190
                shell(f, "key", [(p - 0.0012, p - 0.0012, 0.0015, 0.0150), (p - 0.0050, p - 0.0050, 0.0020, 0.0228), (p - 0.0056, p - 0.0056, 0.0018, 0.0231)], 2, (False, True), 40,
                      lambda P, a=kx, b=ky: P + np.array((a, b, 0)))
                if f.rng.random() < 0.85:
                    f.text("print_white", f.rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"), 0.0036, kx - 0.0022, ky + 0.002, 0.0231, 0.0001)
        shell(f, "key", [(0.110, p - 0.001, 0.002, 0.0150), (0.106, p - 0.005, 0.002, 0.0230)], 2, (False, True), 40, lambda P: P + np.array((-0.03, d / 2 - 0.018 - 5 * 0.0190 + 0.0025, 0)))


def _mouse(f, x, y, z, D):
    with f.at(move(x, y, z, 0.15)):
        shell(f, "case_black", [(0.056, 0.104, 0.025, 0.0008), (0.062, 0.112, 0.028, 0.004), (0.060, 0.110, 0.028, 0.014), (0.054, 0.100, 0.026, 0.024), (0.042, 0.078, 0.020, 0.032), (0.024, 0.046, 0.011, 0.0355),
                                (0.006, 0.012, 0.0028, 0.0362)], 8, sharp=60, bend=lambda P: P + np.stack([0 * P[..., 0], -0.006 * np.clip(P[..., 2] / 0.03, 0, 1), 0 * P[..., 0]], -1))
        f.lathe("rubber", [(0.0, -0.004), (0.011, -0.004), (0.012, -0.003), (0.012, 0.003), (0.011, 0.004), (0, 0.004)], 26, (0, 0.030, 0.0215), (1, 0.030, 0.0215))
        f.box("dark", 0, 0.042, 0.022, 0.0010, 0.030, 0.0022, 0.0002, 1, wear=0)
        f.wire("cable", [(0, 0.052, 0.008), (0.005, 0.085, 0.003), (-0.03, 0.14, 0.0022), (-0.10, 0.20, 0.0022), (-0.14, min(0.30, D / 2 - y - 0.10), 0.0022)], 0.0018, 7, 8)


def _binder(f, s):
    f.box(s.mat, s.x, s.y, s.z, s.sx - 0.003, s.sy, s.sz, 0.0022, 2)
    f.box("paper", s.x, s.y + 0.006, s.z + 0.004, s.sx - 0.012, s.sy - 0.004, s.sz - 0.0025, 0.0004, 1)
    with f.at(front(s.x, s.y - s.sy / 2 - 0.0002, s.z + s.sz * 0.62)):
        f.box("paper", 0, 0, 0, s.sx * 0.74, s.sz * 0.52, 0.0005, 0.0001, 1)
        with f.at(turn("z", math.pi / 2)):
            f.text("ink", f.rng.choice(("ORDERS 2026", "MANUALS", "CERTIFICATES", "SERVICE", "DRAWINGS A3")), 0.013, 0, 0.006, 0.0005, most=0.13)
            f.text("ink", f"{f.rng.randrange(1, 12):02d}", 0.010, 0, -0.012, 0.0005)
    with f.at(front(s.x, s.y - s.sy / 2, s.z + 0.055)):
        f.lathe("chrome", [(0.0095, 0), (0.0125, 0.0006), (0.0125, 0.0012), (0.0095, 0.0014)], 30)
        f.lathe("dark", [(0.0096, 0.0002), (0, 0.0002)], 24, edge=False)


def _papers(f, s):
    """A pile that was put down by hand: every few sheets a little off, print on the top one."""
    rng, n = f.rng, max(1, min(9, int(s.sz / 0.0018)))
    with f.at(move(s.x, s.y, s.z, s.rot)):
        for k in range(n):
            q = 0 if k == n - 1 else 1
            f.box("paper", q * rng.uniform(-0.006, 0.006), q * rng.uniform(-0.006, 0.006), s.sz * k / n, s.sx, s.sy, s.sz / n, 0.0001, 1, q * rng.uniform(-0.03, 0.03))
        y = 0.115
        f.text("ink", rng.choice(("WORK ORDER 4711", "INSPECTION LIST", "PARTS LIST", "DELIVERY NOTE")), 0.007, -0.085, y, s.sz, left=True, most=0.14)
        while y > -0.12:
            y -= rng.choice((0.0065, 0.0065, 0.013))
            f.box("ink", -0.085 + 0.085 * 0.9, y, s.sz, 0.17 * rng.uniform(0.6, 0.95), 0.0016, 0.0001, 0, 1, wear=0)


@draws("chair")
def _chair(f, d):
    """An office chair: upholstery with its seams, a gas spring, a star foot on twin castors, levers, arm rests."""
    rng, m = f.rng, "case_black"
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        c, s = math.cos(a), math.sin(a)
        n = 7
        P = np.stack([np.linspace(0.02, 0.27, n) * c, np.linspace(0.02, 0.27, n) * s, np.linspace(0.103, 0.076, n)], 1)
        f.sweep(m, P, oblong(0.044, 0.034, 0.010, 4), scale=np.linspace(1.15, 0.68, n), sharp=60)
        with f.at(move(0.27 * c, 0.27 * s, 0, rng.uniform(0, 6.3))):
            f.rod("chrome", (0, 0, 0.050), (0, 0, 0.080), 0.0055, 14)
            for e in (-1, 1):
                f.lathe("rubber", [(0, -0.008), (0.024, -0.008), (0.0285, -0.005), (0.029, 0.0), (0.0285, 0.005), (0.024, 0.008), (0, 0.008)], 28, (0.012, e * 0.016, 0.029), (0.012, 9, 0.029), 50)
            a2 = np.linspace(-0.25, math.pi + 0.1, 14)
            f.sheet(m, np.array([[(0.012 + r * math.cos(t), y, 0.029 + r * math.sin(t)) for t in a2] for r, y in ((0.031, -0.0275), (0.0335, -0.024), (0.0335, 0.024), (0.031, 0.0275))]), 0, 50)
    f.lathe(m, [(0, 0.070), (0.036, 0.070), (0.040, 0.076), (0.038, 0.112), (0.031, 0.118), (0.030, 0.150), (0.027, 0.152), (0.027, 0.27)], 32)
    f.rod("chrome", (0, 0, 0.268), (0, 0, 0.42), 0.0145, 24)
    f.box(m, 0, 0, 0.395, 0.20, 0.24, 0.034, 0.012, 3)
    f.wire(m, [(0.09, 0.05, 0.412), (0.20, 0.06, 0.408), (0.262, 0.06, 0.404)], 0.005, 10, 4)
    f.box(m, 0.275, 0.06, 0.398, 0.05, 0.022, 0.010, 0.004, 3)

    def pad(x, y, z, w, h, t, m4):                                       # a cushion: full in the middle, piping round it
        with f.at(m4):
            k = 10
            rings = [(w * (1 - 0.10 * (1 - math.sin(a))), h * (1 - 0.10 * (1 - math.sin(a))), 0.075, t / 2 - t / 2 * math.cos(a)) for a in np.linspace(0.15, math.pi - 0.15, k)]
            shell(f, "chair", rings, 8, sharp=70)
            f.sweep("chair", np.c_[oblong(w * 0.994, h * 0.994, 0.075, 8), np.full(32, t / 2)], circle(0.0042, 8), closed=True, sharp=80)
            u, v = np.meshgrid(np.linspace(-1, 1, 12), np.linspace(-1, 1, 12))
            P = np.stack([u * w * 0.36, v * h * 0.36, t * 0.985 + 0.012 * (1 - u ** 2) * (1 - v ** 2) - 0.0015], 2)
            f.sheet("chair", P, 0, 80)
    pad(0, 0, 0, 0.48, 0.46, 0.075, move(0, 0, 0.428))
    pad(0, 0, 0, 0.44, 0.48, 0.060, np.array(((-1, 0, 0, 0), (0, 0, 1, -0.265), (0, 1, 0, 0.84), (0, 0, 0, 1)), float) @ turn("x", 0.05))
    shell(f, m, [(0.36, 0.030, 0.012, 0.66), (0.40, 0.034, 0.014, 0.70), (0.40, 0.034, 0.014, 0.98), (0.34, 0.028, 0.012, 1.03)], 5, bend=lambda P: P + np.array((0, -0.272, 0)))
    f.sweep(m, curve([(0, -0.10, 0.410), (0, -0.23, 0.425), (0, -0.292, 0.52), (0, -0.288, 0.74)], 6), oblong(0.070, 0.018, 0.006, 4), (0, 1, 0), sharp=60)
    for s in (-1, 1):
        f.sweep(m, curve([(s * 0.10, -0.02, 0.420), (s * 0.24, -0.02, 0.428), (s * 0.275, -0.02, 0.48), (s * 0.27, -0.02, 0.64)], 6), oblong(0.040, 0.016, 0.006, 4), (0, 1, 0), sharp=60)
        shell(f, "rubber", [(0.055, 0.24, 0.026, 0.640), (0.066, 0.25, 0.030, 0.646), (0.066, 0.25, 0.030, 0.660), (0.054, 0.236, 0.026, 0.668)], 7, sharp=60, bend=lambda P, s=s: P + np.array((s * 0.27, 0, 0)))


@draws("thing_drawers")
def _drawer_unit(f, d):
    for s in d.near:
        if isinstance(s, sur.Box) and s.mat == "rubber":                 # a ribbed mat on top, its edge raised
            f.box("rubber", s.x, s.y, s.z, s.sx, s.sy, s.sz - 0.004, 0.004, 3)
            n = 60
            for k in range(n):
                f.box("rubber", s.x - s.sx / 2 + 0.02 + (s.sx - 0.04) * k / (n - 1), s.y, s.z + s.sz - 0.005, 0.0045, s.sy - 0.03, 0.003, 0.0012, 1, wear=0)
        else:
            draw(f, [s])


# ----------------------------------------------------------------------------------- gas rack, trolley, tank (task 0155)

def bottle(f, x, y, shoulder, words):
    """A 50 l gas bottle: foot ring, soft shoulder, neck, its cap with openings, a test stamp, a label."""
    r, h, rng = 0.115, 1.45, f.rng
    s = np.linspace(0, math.pi / 2, 12)
    f.lathe("bottle_grey", [(0.085, 0.006), (0.100, 0.002), (r - 0.002, 0.0), (r, 0.004), (r, 0.30), (r, 0.70), (r, h - 0.25)], 56, (x, y, 0), (x, y, 1))
    f.lathe(shoulder, [(r + 0.0002, h - 0.252)] + [(0.034 + (r - 0.034) * math.cos(a) ** 0.75 if a < 1.57 else 0.034, h - 0.25 + 0.165 * math.sin(a)) for a in s] + [(0.032, h - 0.075)], 56, (x, y, 0), (x, y, 1), 60)
    f.lathe("bare_steel", [(0.034, h - 0.090), (0.040, h - 0.088), (0.040, h - 0.066), (0.032, h - 0.064)], 40, (x, y, 0), (x, y, 1))
    a = rng.uniform(0, 6)
    with f.at(move(x, y, 0, a)):                                         # the cap: a thick shell, two openings
        for k in range(2):
            f.lathe("galvanized", [(0.041, h - 0.064), (0.044, h - 0.064), (0.046, h - 0.055), (0.046, h + 0.030), (0.040, h + 0.050), (0.022, h + 0.060), (0.016, h + 0.060)], 14, a0=180 * k + 22, a1=180 * k + 158, sharp=50)
        f.lathe("galvanized", [(0.041, h - 0.064), (0.0455, h - 0.064), (0.0462, h - 0.055), (0.0462, h - 0.040), (0.043, h - 0.038)], 40)
        f.lathe("galvanized", [(0.0462, h + 0.020), (0.0462, h + 0.030), (0.040, h + 0.050), (0.022, h + 0.060), (0.016, h + 0.060), (0.015, h + 0.056)], 40, sharp=50)
        f.lathe("brass", [(0.013, h - 0.07), (0.013, h - 0.03), (0.017, h - 0.028), (0.017, h + 0.0), (0.010, h + 0.002), (0.010, h + 0.016)], 24)
        f.rod("brass", (0, 0, h - 0.014), (0.036, 0, h - 0.014), 0.0105, 20)
        f.lathe("plastic_black", [(0, 0), (0.020, 0), (0.022, 0.003), (0.022, 0.012), (0.018, 0.015), (0, 0.015)], 24, (0, 0, h + 0.016), (0, 0, 9), flute=lambda t, z: 1 - 0.06 * np.clip(np.cos(8 * t), 0, 1))
    t = np.linspace(-0.42, 0.42, 12)
    f.sheet("paper", np.array([[(x + (r + 0.0007) * math.sin(q), y - (r + 0.0007) * math.cos(q), z) for q in t] for z in (0.90, 0.94, 0.98, 1.02)]))
    for q, tx, z, k in ((0, words, 0.995, 0.013), (0, "200 BAR  50 L", 0.970, 0.007), (0, f"TEST 20{rng.randrange(27, 35)}", 0.955, 0.007)):
        with f.at(move(x, y, 0, q) @ front(0, -r - 0.0010, z)):
            f.text("ink", tx, k, 0, 0, 0, 0.0002, most=0.075)


@draws("thing_gas_rack")
def _gas_rack(f, d):
    """A galvanised rack of square tube, four bottles, a real chain with its snap hook."""
    w, dp, h, g, rng = 1.08, 0.36, 1.25, "galvanized", f.rng
    for x in (-w / 2, w / 2):
        f.box(g, x, 0, 0, 0.055, dp + 0.1, 0.008, 0.0015, 2)
        for y in (-dp / 2, dp / 2):
            f.box(g, x, y, 0.008, 0.04, 0.04, h - 0.008, 0.004, 3)
            f.box("plastic_black", x, y, h, 0.040, 0.040, 0.003, 0.0014, 2)
            f.weld([(x - 0.02, y - 0.0205, 0.0085), (x + 0.02, y - 0.0205, 0.0085)], 0.004)
        for y in (-dp / 2 - 0.035, dp / 2 + 0.035):
            anchor(f, x, y, 0.008, 0.010)
    for z in (0.02, 0.5, h - 0.04):
        f.bar(g, (-w / 2 + 0.02, dp / 2, z + 0.02), (w / 2 - 0.02, dp / 2, z + 0.02), 0.04, 0.04, 0.004, 3)
        for s in (-1, 1):
            f.bar(g, (s * w / 2, -dp / 2 + 0.02, z + 0.02), (s * w / 2, dp / 2 - 0.02, z + 0.02), 0.04, 0.04, 0.004, 3)
            f.weld([(s * (w / 2 - 0.0205), dp / 2 - 0.02, z), (s * (w / 2 - 0.0205), dp / 2 - 0.02, z + 0.04)], 0.004)
    f.box(g, 0, 0, 0.0, w - 0.04, dp - 0.04, 0.004, 0.001, 1)
    for i in range(int(w / 0.034)):                                      # a grating under them
        f.box(g, -w / 2 + 0.04 + 0.034 * i, 0, 0.004, 0.003, dp - 0.05, 0.016, 0.0006, 1, wear=0)
    with f.at(move(0, 0, 0.018)):
        for i, (sh, words) in enumerate((("shoulder_white", "OXYGEN"), ("shoulder_green", "ARGON 4.6"), ("shoulder_maroon", "ACETYLENE"), ("shoulder_black", "NITROGEN"))):
            bottle(f, -0.39 + i * 0.26, 0.0, sh, words)
    n = 47                                                               # the chain, link by link
    u = np.linspace(0, 1, n)
    P = np.stack([-w / 2 + w * u, -dp / 2 - 0.022 - 0.045 * np.sin(math.pi * u) ** 0.5, 1.0 - 0.060 * np.sin(math.pi * u)], 1)
    for k in range(n - 1):
        p, q = P[k], P[k + 1]
        with f.at(along((p + q) / 2, q) @ turn("z", (k % 2) * math.pi / 2 + rng.uniform(-0.15, 0.15)) @ turn("y", math.pi / 2)):
            f.wire(g, np.c_[oblong(0.0335, 0.0175, 0.0085, 4), np.zeros(16)], 0.0022, 7, 1, True)
    f.wire("chrome", [(w / 2, -dp / 2 - 0.020, 1.0), (w / 2 - 0.004, -dp / 2 - 0.034, 1.012), (w / 2 - 0.022, -dp / 2 - 0.036, 1.010), (w / 2 - 0.026, -dp / 2 - 0.026, 0.998), (w / 2 - 0.012, -dp / 2 - 0.022, 0.990)], 0.003, 10, 5, True)
    with f.at(front(0, dp / 2 - 0.0205, 0.72)):
        pass
    with f.at(back(0, dp / 2 + 0.021, 1.0)):
        f.plate("mark_yellow", oblong(0.2, 0.2, 0.012), 0.0015, 0.0004)
        f.text("ink", "GAS BOTTLES", 0.022, 0, 0.05, 0.0015, most=0.17)
        f.text("ink", "NO OPEN FLAME", 0.016, 0, 0.0, 0.0015, most=0.17)
        f.text("ink", "KEEP CHAINED", 0.016, 0, -0.05, 0.0015, most=0.17)


@draws("thing_trolley")
def _trolley(f, d):
    """The tool trolley of task 0155 close up: drawers with gaps and grips, ball bearing castors, a perforated side."""
    w, dp, h0, hc, rng = 0.68, 0.46, 0.13, 0.82, f.rng
    f.box("trolley_red", 0, 0.004, h0, w, dp - 0.008, hc, 0.010, 4, wear=0.012)
    f.box("dark", 0, -dp / 2 + 0.0002, h0 + 0.04, w - 0.05, 0.002, hc - 0.08, 0.0003, 1, wear=0)
    f.box("rubber", 0, 0, h0 + hc, w - 0.02, dp - 0.02, 0.012, 0.004, 3)
    for sx in (-1, 1):                                                   # corner bumpers
        for sy in (-1, 1):
            f.box("rubber", sx * (w / 2 - 0.004), sy * (dp / 2 - 0.006), h0 + 0.01, 0.022, 0.022, 0.07, 0.008, 3)
    z = h0 + hc - 0.04
    for i, dh in enumerate((0.075, 0.075, 0.1, 0.1, 0.15, 0.2)):
        z -= dh
        fw, fh = w - 0.056, dh - 0.005
        with f.at(front(0, -dp / 2 - 0.004, z + 0.0025)):
            f.box("trolley_grey", 0, fh / 2, 0.0, fw, fh, 0.014, 0.0022, 3, mid=True)
            from .workshop_things_close import WORDS, grip
            with f.at(move(0, fh - 0.0235, 0.007)):
                grip(f, fw - 0.03, words=rng.choice(WORDS))
    with f.at(front(0.0, -dp / 2 - 0.0002, h0 + hc - 0.021)):
        from .workshop_things_close import _lock
        _lock(f, 0.009)
    xs, zs = np.arange(-4, 5) * 0.038, np.arange(-6, 7) * 0.038
    a = 0.0048
    with f.at(np.array(((0, 0, -1, -w / 2 - 0.0012), (-1, 0, 0, 0), (0, 1, 0, h0 + hc * 0.55), (0, 0, 0, 1)), float)):
        f.holed("trolley_grey", 0.36, 0.52, [xs, zs], [(a, a), (-a, a), (-a, -a), (a, -a)], 0.0012)
        for sx in (-1, 1):
            for sz in (-1, 1):
                f.screw((sx * 0.170, sz * 0.250, 0), (0, 0, 1), 0.009)
    path = curve_corner([(w / 2 - 0.002, -0.15, h0 + hc - 0.1), (w / 2 + 0.08, -0.15, h0 + hc - 0.1), (w / 2 + 0.08, 0.15, h0 + hc - 0.1), (w / 2 - 0.002, 0.15, h0 + hc - 0.1)], 0.03)
    f.sweep("aluminium", path, circle(0.012, 20), sharp=70)
    for y in (-0.15, 0.15):
        f.lathe("trolley_grey", [(0.012, 0), (0.024, 0), (0.025, 0.002), (0.022, 0.009), (0.0125, 0.011)], 28, (w / 2, y, h0 + hc - 0.1), (9, y, h0 + hc - 0.1))
    f.lathe("rubber", [(0.0122, 0), (0.0152, 0.002), (0.0152, 0.158), (0.0122, 0.16)], 24, (w / 2 + 0.08, -0.08, h0 + hc - 0.1), (w / 2 + 0.08, 9, h0 + hc - 0.1))
    for x in (-w / 2 + 0.07, w / 2 - 0.07):
        for y in (-dp / 2 + 0.07, dp / 2 - 0.07):
            castor(f, x, y, 0.050, h0, rng.uniform(-3, 3) if x > 0 else 0.0, brake=x > 0, w=0.030)


@draws("thing_ibc")
def _ibc(f, d):
    """The 1,000 l tank of task 0155 close up: tank with its ribs, level marks, cage of welded tube, valve, cap, plate."""
    L, W, g, rng = 1.2, 1.0, "galvanized", f.rng
    for y in (-0.44, 0.0, 0.44):
        for x in (-0.52, 0.0, 0.52):
            f.box(g, x, y, 0.004, 0.14, 0.10, 0.106, 0.006, 3)
        f.box(g, 0, y, 0.0, L, 0.1, 0.005, 0.002, 1)
    f.box(g, 0, 0, 0.11, L, W, 0.012, 0.004, 2)
    for e in (-1, 1):
        f.box(g, 0, e * (W / 2 - 0.0015), 0.11, L, 0.003, 0.04, 0.0012, 1)
        f.box(g, e * (L / 2 - 0.0015), 0, 0.11, 0.003, W, 0.04, 0.0012, 1)
    n, ang = 34, oblong(1, 1, 0.1, 4)
    _ = ang
    rings = []
    for k in range(n):                                                   # the tank: ribs run round it
        u = k / (n - 1)
        z = 0.145 + 0.96 * u
        edge = min(1.0, min(u, 1 - u) / 0.07)
        q = 1 - 0.10 * (1 - math.sqrt(1 - (1 - edge) ** 2))
        rib = -0.007 * max(0.0, math.sin(u * math.pi * 9)) ** 2 * (1 if edge >= 1 else 0)
        rings.append((1.14 * q + rib, 0.95 * q + rib, 0.09, z))
    shell(f, "ibc_tank", rings, 9, sharp=60)
    f.lathe("ibc_tank", [(0.098, 1.095), (0.098, 1.108), (0.090, 1.110), (0.090, 1.120)], 48)
    f.lathe("ibc_cap", [(0.082, 1.110), (0.084, 1.112), (0.084, 1.138), (0.080, 1.1415), (0.058, 1.1415), (0.056, 1.137), (0, 1.137)], 72, flute=lambda t, z: 1 + (0.022 * (np.cos(36 * t) > 0) if z < 1.139 else 0) * 1.0)
    for a in range(3):
        f.box("ibc_cap", 0, 0, 1.137, 0.104, 0.010, 0.0075, 0.002, 2, a * math.pi / 3)
    f.lathe("ibc_cap", [(0.030, 1.10), (0.031, 1.102), (0.031, 1.124), (0.027, 1.127), (0, 1.127)], 40, (0.3, 0.2, 0), (0.3, 0.2, 1), flute=lambda t, z: 1 + 0.03 * (np.cos(20 * t) > 0))
    # the valve: flange with its clamp, butterfly body with a lever, cap on a strap
    v, y = "ibc_valve", -0.47
    f.box("ibc_tank", 0, y - 0.004, 0.150, 0.26, 0.05, 0.15, 0.02, 4)
    f.lathe(v, [(0.050, 0), (0.054, 0.003), (0.054, 0.014), (0.045, 0.018), (0.040, 0.022), (0.040, 0.060), (0.044, 0.062), (0.044, 0.078), (0.036, 0.080), (0.036, 0.105)], 40, (0, y - 0.024, 0.22), (0, -9, 0.22))
    f.lathe("handle_red", [(0.040, 0.0), (0.044, 0.002), (0.044, 0.022), (0.040, 0.025), (0, 0.025)], 48, (0, y - 0.108, 0.22), (0, -9, 0.22), flute=lambda t, z: 1 + 0.035 * (np.cos(16 * t) > 0))
    f.rod(v, (0, y - 0.064, 0.255), (0, y - 0.064, 0.285), 0.010, 18)
    f.box(v, 0.045, y - 0.064, 0.281, 0.145, 0.024, 0.010, 0.004, 3)
    f.sheet("bare_steel", np.array([[(0.0565 * math.cos(t), yy, 0.22 + 0.0565 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)] for yy in (y - 0.027, y - 0.039)]), 0.0008, 60)
    f.bolt((0.052, y - 0.033, 0.262), (0, 0, 1), 0.006, nut=True)
    for k in range(9):                                                   # moulded level marks
        z = 0.24 + 0.085 * k
        with f.at(front(0.47, -0.4735, z)):
            f.box("ink", 0, 0, 0, 0.05, 0.0022, 0.0008, 0.0001, 1)
            f.text("ink", str((k + 1) * 100), 0.013, -0.050, 0, 0, 0.0006, most=0.04)
    r, top = 0.009, 1.16
    seg = 14
    for sy in (1, -1):
        for k in range(7):
            f.rod(g, (-0.57 + k * 0.19, sy * 0.49, 0.14), (-0.57 + k * 0.19, sy * 0.49, top), r, seg)
    for sx in (1, -1):
        for k in range(6):
            f.rod(g, (sx * 0.59, -0.47 + k * 0.188, 0.14), (sx * 0.59, -0.47 + k * 0.188, top), r, seg)
    for k in range(5):
        z = 0.32 + k * 0.2
        f.sweep(g, np.c_[oblong(1.18 + 0.010, 0.98 + 0.010, 0.035, 5), np.full(20, z)], circle(r, 12), closed=True, sharp=70)
        for j in range(7):                                               # pressed flat and welded where the tubes cross
            for sy in (1, -1):
                f.ball("weld", (-0.57 + j * 0.19, sy * 0.4925, z), 0.0098, 8, 0.8)
    for x in (-0.38, 0.0, 0.38):
        f.rod(g, (x, -0.49, top + 0.004), (x, 0.49, top + 0.004), r * 1.3, 18)
    f.sweep(g, np.c_[oblong(1.18, 0.98, 0.04, 6), np.full(24, top)], circle(r * 1.4, 16), closed=True, sharp=70)
    with f.at(front(-0.285, -0.5005, 0.62)):
        f.plate("aluminium", oblong(0.34, 0.26, 0.004), 0.0012, 0.0004)
        with f.at(move(0, 0, 0.0008)):
            f.label(0.32, 0.24, (rng.choice(("COOLANT 5 PCT", "DEMI WATER", "CLEANER 20 L/M3")), "UN 31HA1/Y", f"FILLED {rng.randrange(1, 28):02d}.11.2026", "NET 1000 KG"))
        for a in (-1, 1):
            for b in (-1, 1):
                f.rivet((a * 0.163, b * 0.123, 0.0012), (0, 0, 1), 0.006)


# --------------------------------------------------------------------------------------- cover, welding table, trestles …

@draws("thing_covered")
def _covered(f, d):
    """A tarpaulin over a machine: creases, a hem with eyelets, a rope through them."""
    _look, L, D, H, _lv = d.args
    rng = f.rng
    lofts = [s for s in d.near if isinstance(s, sur.Loft) and len(s.rings) > 6 and len(s.rings[0]) > 40]
    for s in d.near:
        if isinstance(s, sur.Box):
            f.box(s.mat, s.x, s.y, s.z + 0.03, s.sx, s.sy, s.sz - 0.03, 0.004, 3)
            f.lathe("rubber", [(0, 0), (0.075, 0), (0.082, 0.004), (0.082, 0.014), (0.06, 0.022), (0, 0.022)], 32, (s.x, s.y, 0), (s.x, s.y, 1))
            f.rod("zinc", (s.x, s.y, 0.02), (s.x, s.y, 0.045), 0.012, 16)
    for i, s in enumerate(lofts[:2]):
        R = np.asarray(s.rings, float)
        body, cap = R[:13], R[12:]
        for part, k in ((body, 3), (cap, 5)):
            A = np.stack([curve(ring, 3, True) for ring in part])
            A = np.stack([curve(A[:, j], k) for j in range(A.shape[1])], 1)
            m, n = A.shape[:2]
            a, v = np.arange(n) * 2 * math.pi / n, np.linspace(0, 1, m)[:, None]
            c = A.mean(1, keepdims=True)
            out = A - c
            p = [rng.uniform(0, 6.3) for _ in range(6)]
            q = 0.0055 * np.sin(37 * a + p[0] + 5 * v) * (1 - 0.6 * v) + 0.004 * np.sin(61 * a - 9 * v + p[1]) + 0.005 * np.abs(np.sin(9 * a + 21 * v + p[2])) ** 6 * 1.6
            if part is body:
                A[..., :2] = c[..., :2] + out[..., :2] * (1 + q)[..., None]
                f.sheet(s.mat, A, 0, 85, True)
                keep = 1 + q[-1]
                last = A[-1].copy()
            else:                                                        # over the top: sagging, crossed by folds
                _ = keep
                sx, sy = np.ptp(R[12][:, 0]), np.ptp(R[12][:, 1])
                x, y = A[..., 0] / sx, A[..., 1] / sy
                A[..., 2] += (0.010 * np.sin(7 * x + 5 * y + p[3]) + 0.007 * np.abs(np.sin(5 * x - 8 * y + p[4])) ** 5 + 0.004 * np.sin(23 * x + 13 * y + p[5])) * np.minimum(1, v * 4)
                A[0] = last
                A[1:3, :, :2] += (last - A[0])[None, :, :2]
                f.sheet(s.mat, A, 0, 85, True)
        if i == 0:                                                       # the hem and its eyelets
            low = np.stack([curve(ring, 3, True) for ring in body[:2]])
            e = low[0].copy()
            hem = np.stack([e + (0, 0, 0.001), e * (1.0015, 1.0015, 1) + (0, 0, 0.001), e * (1.0015, 1.0015, 1) + (0, 0, 0.034)])
            f.sheet(s.mat, hem, 0, 60, True)
            n = len(e)
            for k in range(0, n, n // 22):
                q = e[k]
                w = np.array((q[0] / (L / 2) ** 2, q[1] / (D / 2) ** 2, 0))
                w = np.array((np.sign(q[0]), 0, 0)) if abs(q[0]) / (L / 2) > abs(q[1]) / (D / 2) else np.array((0, np.sign(q[1]), 0)) if np.linalg.norm(w) else w
                f.lathe("brass", [(0.0065, 0.0), (0.0065, 0.0022), (0.0095, 0.0030), (0.0125, 0.0016), (0.013, 0.0)], 22, q * (1.004, 1.004, 1) + (0, 0, 0.022), q * (1.004, 1.004, 1) + (0, 0, 0.022) + w)
    rope = d.near[-1]
    if isinstance(rope, sur.Loft):
        P = np.asarray(rope.rings, float).mean(1)
        P = curve(P[:-1], 6, True)
        P[:, :2] *= 1.012
        n = len(P)
        a = np.arange(n) * 0.9
        for k in range(3):                                               # laid from three strands
            q = a + k * 2 * math.pi / 3
            c = P.mean(0)
            o = (P - c) * (1, 1, 0)
            o /= np.linalg.norm(o, axis=1)[:, None]
            f.sweep("sew", P + o * (0.0042 * np.cos(q))[:, None] + np.c_[np.zeros((n, 2)), 0.0042 * np.sin(q)], circle(0.0046, 7), closed=True, sharp=80)


@draws("thing_weld_table")
def _weld_table(f, d):
    """A welding table: 28 mm bores with a countersink, ribs below, spatter, clamps with real threads, a frame tacked together."""
    _look, L, D, H, _lv = d.args
    rng = f.rng
    nx, ny = int(L / 0.1) - 1, int(D / 0.1) - 1
    xs, ys = -L / 2 + 0.1 * (np.arange(nx) + 1), -D / 2 + 0.1 * (np.arange(ny) + 1)
    with f.at(move(0, 0, H)):
        f.holed("mill_steel", L - 0.004, D - 0.004, [xs, ys], circle(0.014, 24, 0.0), 0.014)
    f.box("dark", 0, 0, H - 0.05, L - 0.05, D - 0.05, 0.003, 0, 1, wear=0)
    for s in (-1, 1):
        f.box("mill_steel", 0, s * (D / 2 - 0.007), H - 0.1, L, 0.014, 0.0995, 0.002, 2)
        f.box("mill_steel", s * (L / 2 - 0.007), 0, H - 0.1, 0.014, D - 0.028, 0.0995, 0.002, 2)
        for x in xs[::1]:
            f.lathe("dark", [(0.014, 0), (0.014, 0.0004), (0, 0.0004)], 20, (x, s * D / 2, H - 0.05), (x, s * 9, H - 0.05), edge=False)
    for _k in range(150):                                                # spatter, stuck
        f.ball("scrap", (rng.uniform(-L / 2, L / 2) * 0.98, rng.uniform(-D / 2, D / 2) * 0.98, H + 0.0006), rng.uniform(0.0008, 0.0022), 6, 0.6)
    beams = [s for s in d.near if isinstance(s, sur.Beam) and s.mat == "bare_steel"]
    for s in beams:
        hollow(f, "bare_steel", s.p0, s.p1, s.w, s.h, 0.004, 0.007)
    if len(beams) == 4:
        (x0, y0, zz), (x1, _, _) = beams[0].p0, beams[0].p1
        y1 = beams[1].p0[1]
        for x, e in ((beams[2].p0[0], 1), (beams[3].p0[0], -1)):
            for y, g in ((y0 + 0.03, 1), (y1 - 0.03, -1)):
                for q in (-0.03, 0.03):
                    f.weld([(x + q, y, zz - 0.026), (x + q, y, zz + 0.026)], 0.004)
                f.weld([(x - 0.028, y, zz + 0.030), (x + 0.028, y, zz + 0.030)], 0.004)
    for s in d.near:
        if isinstance(s, T.Detail) and s.name == "legs":
            draw(f, [s])
        elif isinstance(s, sur.Tube) and s.mat == "zinc":
            if s.r > 0.01:
                f.lathe("zinc", [(0, 0), (0.0138, 0), (0.0138, 0.014), (0.021, 0.015), (0.021, 0.022), (0.012, 0.023)], 32, (s.p0[0], s.p0[1], H - 0.013), (s.p0[0], s.p0[1], 9))
                f.rod("chrome", s.p0, s.p1, s.r, 28, 0.002)
            else:
                with f.at(move(s.p0[0], s.p0[1], 0)):
                    f.thread("zinc", 0.009, 0.004, s.p0[2] + 0.008, s.p1[2], 18, 0.45)
                    f.lathe("zinc", [(0, 0), (0.015, 0), (0.017, 0.002), (0.016, 0.007), (0.009, 0.012)], 28, (0, 0, s.p0[2] - 0.009), (0, 0, 9))
        elif isinstance(s, sur.Beam) and s.mat == "zinc":
            f.bar("zinc", s.p0, s.p1, 0.020, 0.032, 0.004, 3)
            for p in (s.p0, s.p1):
                f.box("zinc", p[0], p[1], p[2] - 0.020, 0.036, 0.036, 0.040, 0.008, 3)
        elif isinstance(s, sur.Tube) and s.mat == "handle_red":
            f.lathe("handle_red", [(0.006, 0), (0.0135, 0.002), (0.016, 0.012), (0.0165, 0.05), (0.0165, 0.082), (0.0135, 0.096), (0.004, 0.10), (0, 0.10)], 32, s.p0, s.p1, 50, lambda a, z: 1 - 0.09 * np.clip(np.cos(7 * a), 0, 1) ** 2 * (0.01 < z < 0.09))


@draws("thing_trestles")
def _trestles(f, d):
    _look, L, D, H, _lv = d.args
    for s in d.near:
        if isinstance(s, sur.Box) and s.mat == "guard":                  # the head: a channel with a timber in it
            f.box("guard", s.x, s.y, s.z + 0.004, s.sx, s.sy, 0.004, 0.0012, 1)
            for e in (-1, 1):
                f.box("guard", s.x + e * (s.sx / 2 - 0.002), s.y, s.z + 0.004, 0.004, s.sy, 0.070, 0.0014, 2)
                f.bolt((s.x + e * s.sx / 2, s.y + 0.3, s.z + 0.045), (e, 0, 0), 0.010, nut=e > 0)
                f.bolt((s.x + e * s.sx / 2, s.y - 0.3, s.z + 0.045), (e, 0, 0), 0.010, nut=e > 0)
            plank(f, "wood_old", s.x, s.y, s.z + 0.008, s.sy - 0.01, s.sx - 0.010, s.sz - 0.008, "y")
        elif isinstance(s, sur.Beam) and s.mat == "guard":
            hollow(f, "guard", s.p0, s.p1, s.w, s.h, 0.003, 0.006)
            if s.p0[2] < 0.01:
                x, y, _z = s.p0
                f.box("guard", x, y, 0, 0.09, 0.09, 0.006, 0.001, 1)
                q = s.p1
                f.weld([(q[0] - 0.026, q[1], q[2] - 0.002), (q[0] + 0.026, q[1], q[2] - 0.002)], 0.005)
        elif isinstance(s, sur.Tube):
            f.rod(s.mat, s.p0, s.p1, s.r, 44, 0.0008, s.r - 0.005, "mill_steel")
        elif isinstance(s, sur.Box):
            f.box(s.mat, s.x, s.y, s.z, s.sx, s.sy, s.sz, min(0.0014, s.sz * 0.2, s.sy * 0.2), 2, s.rot, 0.005)
        else:
            plain(f, s)
    plates = [s for s in d.near if isinstance(s, sur.Box) and s.mat == "mill_steel"]
    top = max(plates, key=lambda s: s.z + s.sz)
    with f.at(move(top.x - L * 0.36, top.y - top.sy * 0.18, top.z + top.sz, 0.06)):
        f.text("print_white", "S355  1/4", min(0.06, top.sy * 0.28), 0, 0, 0, 0.0002, 0.18)


@draws("thing_pallet_truck")
def _pallet_truck(f, d):
    """A hand pallet truck: forks pressed from plate, tandem rollers, pump with its rod, tyres on hubs, handle and lever."""
    _look, L, _D, H, _lv = d.args
    m, x = "guard", L / 2 - 0.36
    for s in (-1, 1):
        y, x0, x1 = s * 0.19, x - 0.62 - 0.575, x - 0.62 + 0.575
        o = [(x0, y - 0.045), (x0 + 0.05, y - 0.08), (x1, y - 0.08), (x1, y + 0.08), (x0 + 0.05, y + 0.08), (x0, y + 0.045)]
        f.plate(m, o, 0.006, 0.0018, 0.104)
        for e in (-1, 1):
            f.box(m, (x0 + x1) / 2 + 0.03, y + e * 0.077, 0.062, x1 - x0 - 0.06, 0.006, 0.045, 0.0018, 2)
        for k in range(2):
            xx = x - 1.08 + 0.095 * k - 0.045
            f.lathe("tread", [(0, -0.036), (0.036, -0.036), (0.040, -0.032), (0.040, 0.032), (0.036, 0.036), (0, 0.036)], 36, (xx, y, 0.0402), (xx, 9, 0.0402))
            f.bolt((xx, y - 0.037, 0.0402), OUT, 0.010)
        f.bar("bare_steel", (x - 1.10, y - 0.045, 0.052), (x - 0.98, y - 0.045, 0.052), 0.006, 0.026, 0.001)
        f.bar("bare_steel", (x - 0.98, y, 0.080), (x - 0.10, y, 0.085), 0.016, 0.016, 0.002)
        f.lathe("mark_yellow", [(0, 0), (0.0, 0.0)], 6) if False else None
    shell(f, m, [(0.150, 0.49, 0.03, 0.100), (0.160, 0.50, 0.035, 0.112), (0.160, 0.50, 0.035, 0.29), (0.130, 0.40, 0.045, 0.375), (0.100, 0.26, 0.045, 0.398)], 7, bend=lambda P: P + np.array((x, 0, 0)))
    with f.at(right(x + 0.0755, 0.15, 0.24)):
        f.plate("aluminium", oblong(0.10, 0.06, 0.004), 0.0012, 0.0003)
        f.text("ink", "2500 KG", 0.014, 0, 0.008, 0.0012, most=0.085)
        f.text("ink", "HAND PALLET TRUCK", 0.007, 0, -0.012, 0.0012, most=0.085)
    p = x + 0.12
    f.lathe("steel_black", [(0, 0.13), (0.048, 0.13), (0.052, 0.135), (0.052, 0.21), (0.045, 0.22), (0.040, 0.225), (0.040, 0.33), (0.036, 0.335)], 40, (p, 0, 0), (p, 0, 1))
    f.rod("chrome", (p, 0, 0.33), (p, 0, 0.45), 0.018, 28)
    f.lathe("rubber", [(0.018, 0.33), (0.026, 0.332), (0.026, 0.340), (0.018, 0.343)], 28, (p, 0, 0), (p, 0, 1))
    f.box(m, p + 0.002, 0, 0.385, 0.075, 0.085, 0.055, 0.010, 3)
    for y in (-0.055, 0.055):
        f.lathe("rubber", [(0.055, -0.034), (0.082, -0.034), (0.089, -0.028), (0.090, -0.015), (0.090, 0.015), (0.089, 0.028), (0.082, 0.034), (0.055, 0.034)], 56, (p, y, 0.09), (p, 9, 0.09), 50)
        f.lathe("aluminium", [(0.010, -0.030), (0.020, -0.030), (0.022, -0.018), (0.046, -0.018), (0.050, -0.033), (0.056, -0.033), (0.056, 0.033), (0.050, 0.033), (0.046, 0.018), (0.022, 0.018), (0.020, 0.030), (0.010, 0.030)], 44, (p, y, 0.09), (p, 9, 0.09))
    f.rod("bare_steel", (p, -0.098, 0.09), (p, 0.098, 0.09), 0.010, 20)
    for e in (-1, 1):
        f.bolt((p, e * 0.090, 0.09), (0, e, 0), 0.014)
    a, b = np.array((x + 0.13, 0, 0.42)), np.array((x + 0.24, 0, H - 0.17))
    f.rod(m, a, b, 0.018, 28)
    f.lathe("steel_black", [(0.0185, 0), (0.027, 0.002), (0.027, 0.05), (0.0185, 0.055)], 28, b - (b - a) / np.linalg.norm(b - a) * 0.05, b)
    ring = [(x + 0.24, 0, H - 0.17), (x + 0.243, -0.075, H - 0.145), (x + 0.250, -0.112, H - 0.085), (x + 0.255, -0.100, H - 0.030), (x + 0.256, -0.05, H - 0.016), (x + 0.256, 0.05, H - 0.016), (x + 0.255, 0.100, H - 0.030),
            (x + 0.250, 0.112, H - 0.085), (x + 0.243, 0.075, H - 0.145)]
    f.sweep("rubber", curve(ring, 7, True), circle(0.0135, 16, 0, 0.0155), closed=True, sharp=70)
    f.sweep("steel_black", curve([(x + 0.242, 0, H - 0.165), (x + 0.246, 0.012, H - 0.12), (x + 0.250, 0.040, H - 0.075), (x + 0.252, 0.062, H - 0.066)], 6), oblong(0.012, 0.007, 0.003, 3), sharp=60)
    f.box("handle_red", x + 0.252, 0.068, H - 0.072, 0.010, 0.030, 0.012, 0.004, 3)


@draws("thing_drums")
def _drums(f, d):
    _look, L, D, _H, _lv = d.args
    f.box("grating", 0, 0, 0.055, L - 0.006, D - 0.006, 0.004, 0.0015, 1)            # a welded tray on feet
    for s in (-1, 1):
        f.box("grating", 0, s * (D / 2 - 0.0015), 0.055, L, 0.003, 0.145, 0.0012, 2)
        f.box("grating", s * (L / 2 - 0.0015), 0, 0.055, 0.003, D, 0.145, 0.0012, 2)
        f.box("grating", 0, s * (D / 2 - 0.013), 0.1965, L, 0.026, 0.0035, 0.0015, 2)
        f.box("grating", s * (L / 2 - 0.013), 0, 0.1965, 0.026, D, 0.0035, 0.0015, 2)
        for e in (-1, 1):
            f.weld([(s * L / 2, e * D / 2, 0.06), (s * L / 2, e * D / 2, 0.195)], 0.004)
            f.box("grating", s * (L / 2 - 0.18), e * (D / 2 - 0.10), 0, 0.10, 0.12, 0.056, 0.006, 2)
    n = int((L - 0.07) / 0.0333)                                         # the grating: bearing bars and twisted rods
    for i in range(n + 1):
        f.box("galvanized", -L / 2 + 0.035 + (L - 0.07) * i / n, 0, 0.172, 0.003, D - 0.060, 0.027, 0.0007, 1, wear=0)
    k = int((D - 0.1) / 0.1)
    for j in range(k + 1):
        f.bar("galvanized", (-L / 2 + 0.034, -D / 2 + 0.05 + (D - 0.1) * j / k, 0.1955), (L / 2 - 0.034, -D / 2 + 0.05 + (D - 0.1) * j / k, 0.1955), 0.0055, 0.0055, 0.0006, 1, wear=0)
    with f.at(front(0, -D / 2 - 0.0002, 0.125)):
        f.plate("mark_yellow", oblong(0.22, 0.05, 0.005), 0.0008, 0.0002)
        f.text("ink", "SPILL TRAY 220 L", 0.016, 0, 0, 0.0008, most=0.19)
    draw(f, [s for s in d.near if isinstance(s, T.Detail)])
    _ = small_parts, ITEMS, _drawers
