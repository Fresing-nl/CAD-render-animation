"""Knuckle-boom (loader) crane on a truck, KB-20 … KB-200 (task 0191): the STEP assembly of a class.

Tree (sub-assembly names = what the rig's joints move; ``classes.knuckle_layout`` has every point)::

    KB-50
      TRUCK.ASM                 chassis, cab (towards -x), bed, wheels, stabiliser boxes, crane base
      STABILISER BEAM FL.ASM    stage 1 > STABILISER BEAM FL 2.ASM > STABILISER LEG FL.ASM   (… FR, RL, RR)
      COLUMN.ASM                (Slew) the column
        MAIN BOOM.ASM           (Main boom)
          OUTER BOOM.ASM        (Knuckle) > EXTENSION 1.ASM > … > EXTENSION N.ASM (tip with sheave)
                                  > HOOK SWING.ASM > HOOK SWING 2.ASM > rope + HOOK BLOCK.ASM
      MAIN CYLINDER BARREL/ROD, KNUCKLE CYLINDER BARREL/ROD   (top level: the app's cylinders move them)

Task 0807d: the truck is drawn in ``truck.py``; here the crane – base, stabilisers, column, the boom's folded-plate sections
with their linkage plates, the extension cylinders on top of the outer boom, pipes and hoses. Every number comes from the
class's own (or "Make a crane"'s) values; ``classes.knuckle_layout`` still says where every joint, pin and limit is.
"""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import classes as C
from . import common as K
from . import details as D
from . import equipment as E
from . import hooks as H
from . import truck as TR
from . import truck_gear as GEAR

Y = np.array([0.0, 1.0, 0.0])
HOSE_BLACK = D.HOSE


# ---------------------------------------------------------------------------------------------------------------------
# shapes

def _with(shape, *trim):
    """``shape`` with small trim fused on; a piece OpenCascade cannot join is left out (a crane of any numbers is made,
    now and then with a collar less)."""
    for t in trim:
        s = g.fuse(shape, t)
        if g.solids(s) == 1 and g.volume(s) >= 0.999 * g.volume(shape):
            shape = s
    return shape


def _plate(profile, origin, ex, ey, y0: float, y1: float):
    """A profile drawn in the plane of the boom (its x along ``ex``, its y along ``ey``, from ``origin``) made solid from
    y0 to y1 across the crane."""
    ex, ey = np.asarray(ex, float), np.asarray(ey, float)
    ez = np.cross(ex, ey)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2] = ex, ey, ez
    m[:3, 3] = np.asarray(origin, float) + np.array([0.0, y0 if ez[1] > 0 else y1, 0.0])
    return g.prism(profile, y1 - y0, m)


def _ear(r: float, left: float, right: float, dist: float) -> list:
    """An eye of radius r round (0, 0) widening to a foot from (-left, dist) to (right, dist)."""
    def touch(s):
        ln = math.hypot(s, dist)
        a = math.atan2(dist, s) - math.acos(min(1.0, r / ln))
        return r * math.cos(a), r * math.sin(a)
    (x1, y1), (x2, y2) = touch(right), touch(left)
    return [(right, dist), (-left, dist), (-x2, y2), ("arc", (0.0, -r), (x1, y1))]


def _ears(pin, toward, spread_dir, r: float, near: float, far: float, dist: float, gap: float, plate: float, bore: float,
          hole: tuple | None = None) -> list:
    """Two eye plates round a pin, ``gap`` apart, their feet ``dist`` away towards ``toward``: ``far`` wide on the side of
    ``spread_dir``, ``near`` on the other. ``hole`` = (radius, along toward, along spread): a round opening."""
    out = []
    for s in (-1, 1):
        y0 = gap / 2 if s > 0 else -gap / 2 - plate
        p = _plate(_ear(r, near, far, dist), pin, spread_dir, toward, y0, y0 + plate)
        p = g.cut(p, K.pin_across(pin, bore, gap / 2 + plate + 5.0))
        if hole:
            c = np.asarray(pin, float) + hole[1] * np.asarray(toward) + hole[2] * np.asarray(spread_dir)
            p = g.cut(p, K.pin_across(c, hole[0], gap / 2 + plate + 5.0))
        out.append(p)
    return out


class Section:
    """The boom's cross-section: a box folded from plate, its lower edges cut off at 45 degrees, its corners round. Every
    extension is the same section ``d`` smaller all round. Local x = up (n), local y = across, z = along the boom."""

    def __init__(self, w: float, h: float, light: bool = False):
        self.w, self.h, self.light = w, h, light
        self.c = min(0.22 * w, 0.35 * h)
        self.r = min(0.05 * w, 0.08 * h)

    def outline(self, d: float, r: float | None = None) -> list:
        y, x = self.w / 2 - d, self.h / 2 - d
        c = self.c - (2.0 - math.sqrt(2.0)) * d        # the cut-off shrinks faster than the box: a slim section has none
        if c > 2.0:
            pts = [(-x, -(y - c)), (-x + c, -y), (x, -y), (x, y), (-x + c, y), (-x, y - c)]
        else:
            pts = [(-x, -y), (x, -y), (x, y), (-x, y)]
        r = self.r if r is None else r
        if self.light or r <= 0.0:
            return pts
        if d <= 0.0:
            return D.rounded(pts, r)
        out = []                                       # an extension: one flat instead of each round corner – the clash
        for a, p, b in zip(pts[-1:] + pts[:-1], pts, pts[1:] + pts[:1]):   # check pays for every long face of every section
            for q in (a, b):
                v = np.subtract(q, p)
                ln = float(np.linalg.norm(v))
                out.append(tuple(np.add(p, min(0.6 * r, 0.3 * ln) * v / ln)))
        return out

    def solid(self, p0, u, n, a0: float, a1: float, d: float = 0.0, r: float | None = None):
        m = g.Frame(np.asarray(p0, float) + a0 * np.asarray(u), n, u)
        return g.prism(self.outline(d, r), a1 - a0, m)

    def tube(self, p0, u, n, a0: float, a1: float, d: float, wall: float, closed: bool = False):
        inner = self.solid(p0, u, n, a0 - 1.0, a1 - (wall if closed else -1.0), d + wall, 0.0)      # (sharp inside: never seen)
        return g.cut(self.solid(p0, u, n, a0, a1, d), inner)


def _convex(points) -> list:
    """The convex outline round 2D points, anticlockwise."""
    pts = sorted(set((round(float(x), 3), round(float(y), 3)) for x, y in points))
    def half(ps):
        out = []
        for q in ps:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (q[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (q[0] - out[-2][0]) <= 1e-6:
                out.pop()
            out.append(q)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def _line(points, bend: float):
    """A route of straights and round bends through ``points`` (what ``geom.route_solid`` takes)."""
    pts = [np.asarray(p, float) for p in points]
    segs, cur = [], pts[0]
    for a, p, b in zip(pts, pts[1:], pts[2:]):
        u, v = K.unit(p - a), K.unit(b - p)
        th = math.acos(max(-1.0, min(1.0, float(u @ v))))
        if th < 1e-3:
            continue
        t = min(bend * math.tan(th / 2), 0.46 * float(np.linalg.norm(p - a)), 0.46 * float(np.linalg.norm(b - p)))
        r = t / math.tan(th / 2)
        s, e = p - t * u, p + t * v
        c = p + K.unit(v - u) * r / math.cos(th / 2)
        segs += [K._Seg("line", cur, s), K._Seg("arc", s, e, c)]
        cur = e
    segs.append(K._Seg("line", cur, pts[-1]))
    return K._Route(segs)


def _pipe(points, d: float, bend: float, name: str = "HYDRAULIC PIPE", color=K.STEEL, ends: bool = False) -> Part:
    """A pipe or a hose of diameter d through the points; ``ends``: a crimped sleeve at both ends."""
    s = g.route_solid(_line(points, bend), d / 2)
    if ends:
        p, q = np.asarray(points[0], float), np.asarray(points[-1], float)
        u, v = K.unit(np.asarray(points[1], float) - p), K.unit(np.asarray(points[-2], float) - q)
        s = g.fuse(s, g.cyl(0.72 * d, 1.7 * d, p, u), g.cyl(0.72 * d, 1.7 * d, q, v))
    return Part(name, s, color)


# ---------------------------------------------------------------------------------------------------------------------
# stabilisers

def _stabilisers(root: Asm, c, p, light: bool) -> None:
    """Four two-stage beams with their jacks (names and strokes as ``classes`` writes the joints; the beams run in the
    channels of the chassis' boxes)."""
    W, bw, bh, bz = c.width, p["beam_w"], 1.3 * p["beam_w"], p["beam_z"]
    pad_in, z0, pr = p["pad_in"], p["pad_z0"], C.knuckle_pad_r(c)
    gap, wall = C.BOX_GAP, 0.08 * bw
    half = W / 2
    s1 = W - 160.0
    jr = min(0.45 * pr, pad_in - (half + 30.0) - 20.0)
    bottom = bz - bh / 2 - 150.0
    rod_r = jr * 0.82 - 4.0
    pad_t = 0.12 * pr
    rod_top = z0 + pad_t + bottom + 0.8 * bh
    top = max(bz + bh / 2 + 200.0, rod_top + 40.0)
    w2, h2 = bw - 2 * wall - 2 * gap, bh - 2 * wall - 2 * gap
    rr = (lambda w, h, r: D.round_rect(w, h, r)) if not light else (lambda w, h, r: [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)])
    # every leg has its own name, so its own shapes (one shape is one part with one name in a STEP file)
    rod = lambda: g.cyl(rod_r, rod_top - z0 - pad_t, (0, 0, z0 + pad_t), (0, 0, 1))                 # noqa: E731
    dish = [(0, 0), (0.94 * pr, 0), (pr, 0.25 * pad_t), (pr, 0.45 * pad_t), (0.55 * pr, 0.62 * pad_t), (0.45 * pr, pad_t), (0, pad_t)]
    pad = lambda: g.cyl(pr, pad_t, (0, 0, z0)) if light else g.revolve(dish, (0, 0, z0))             # noqa: E731
    sw, sh = 1.7 * jr, min(300.0, 0.55 * (top - bottom))
    stripes = {}
    if not light:                                      # one plate for each side of the truck, read from outside
        flat = D.stripe_box(sw, sh, 3.0, pitch=0.42 * sh)
        for sy in (1.0, -1.0):
            m = np.eye(4)
            m[:3, 0], m[:3, 1], m[:3, 2] = (-sy, 0, 0), (0, 0, 1), (0, sy, 0)
            stripes[sy] = Part("HAZARD STRIPES", g.xform(flat, m), D.BLACK)
    for fr, x_box in zip("FR", p["out_x"]):
        for side in "LR":
            sy = 1.0 if side == "L" else -1.0
            x = x_box + (0.5 if side == "L" else -0.5) * bw
            a1 = Asm(f"STABILISER BEAM {fr}{side}.ASM")
            K.put(root, a1)
            y_out1 = sy * (half + 30.0)
            y0, y1 = sorted((y_out1 - sy * s1, y_out1))
            at = (x, 0.0, bz)
            outer = D.across(rr(bw, bh, 0.09 * bw), y0, y1, at)
            if not light:                      # the collar at its open end
                ya, yb = sorted((sy * (half + 5.0), y_out1))
                outer = g.fuse(outer, D.across(rr(bw + 2 * gap - 6.0, bh + 2 * gap - 6.0, 0.10 * bw), ya, yb, at))
            beam = g.cut(outer, D.across(rr(bw - 2 * wall, bh - 2 * wall, 0.05 * bw), y0 - 10.0, y1 + 10.0, at))
            K.put(a1, Part(f"STABILISER BEAM {fr}{side}", beam, K.BOOM_YELLOW))
            a2 = Asm(f"STABILISER BEAM {fr}{side} 2.ASM")
            K.put(a1, a2)
            yj = sy * pad_in
            y0, y1 = sorted((y_out1 - sy * (s1 - 2 * wall - 60.0), yj))
            pieces = [D.across(rr(w2, h2, 0.04 * bw), y0, y1, at), g.cyl(jr, top - bottom, (x, yj, bottom))]
            if not light:
                # collars, a square cheek for the stripes and the lifting eye on the cap
                pieces += [g.cyl(1.0 * jr + 7.0, 26.0, (x, yj, bottom)), g.cyl(1.0 * jr + 7.0, 26.0, (x, yj, top - 26.0)),
                           g.box(x - sw / 2, min(yj, yj + sy * (jr + 5.0)), 0.5 * (top + bottom) - sh / 2, sw, jr + 5.0, sh),
                           g.box(x - 0.5 * jr, yj - 0.35 * jr, top - 1.0, jr, 0.7 * jr, 0.45 * jr)]
            s2 = g.cut(K.one(*pieces), g.cyl(0.82 * jr, top - 20.0 - bottom + 10.0, (x, yj, bottom - 10.0)))
            K.put(a2, Part(f"STABILISER BEAM {fr}{side} STAGE 2", s2, K.BOOM_YELLOW))
            if not light:
                if GEAR.level(c.moment):       # a flashing lamp on the cap (0807d)
                    q = 0.20 * jr
                    lamp = g.revolve([(0, 0), (q, 0), (q, 0.9 * q), ("arc", (0.7 * q, 1.6 * q), (0.12 * q, 1.9 * q)), (0, 1.9 * q)])   # (a flat crown: an arc
                    # that ends on the axis reads back from a STEP file as a faulty shape, 0848)
                    K.put(a2, Part("FLASH LAMP", lamp, D.AMBER), g.T(x, yj - sy * 0.68 * jr, top + 0.5))
                K.put(a2, stripes[sy], g.T(x + sy * sw / 2, yj + sy * (jr + 5.2), 0.5 * (top + bottom) - sh / 2))
            a3 = Asm(f"STABILISER LEG {fr}{side}.ASM")
            K.put(a2, a3)
            K.put(a3, Part(f"STABILISER LEG {fr}{side}", rod(), K.CHROME), g.T(x, yj, 0))
            K.put(a3, Part(f"STABILISER LEG PAD {fr}{side}", pad(), K.PAD_ORANGE), g.T(x, yj, 0))


# ---------------------------------------------------------------------------------------------------------------------
# base and column

def _base(tr: Asm, c, p, cr: float, light: bool) -> None:
    """The crane's base on the frame: the slewing housing, two racks across under covers, a bank of levers on each side."""
    W, zd = c.width, p["deck"]
    hx, hy, top = 0.275 * W, W / 2 - 60.0, zd + 299.0
    rh = min(cr + 130.0, 0.28 * W - 30.0)
    rk = min(92.0, 0.16 * hx)
    xk = min(cr + 40.0, hx - rk - 10.0)
    if light:
        base = g.fuse(g.box(-hx, -hy, zd, 2 * hx, 2 * hy, 60.0), g.cyl(rh, 299.0, (0, 0, zd)))
    else:
        # the housing is a block with cut corners: the racks run through flat faces
        k = 0.42 * rh
        block = [(-xk, -rh + k), (-xk + k, -rh), (xk - k, -rh), (xk, -rh + k), (xk, rh - k), (xk - k, rh), (-xk + k, rh), (-xk, rh - k)]
        pieces = [g.box(-hx, -hy, zd, 2 * hx, 2 * hy, 46.0), g.polygon_prism(block, 262.0, g.T(0, 0, zd)),
                  g.cyl(rh + 10.0, 38.0, (0, 0, zd + 261.0))]
        for sx in (-1, 1):
            pieces.append(g.cyl(rk, 2 * hy - 80.0, (sx * xk, -hy + 40.0, zd + 40.0 + rk), (0, 1, 0)))
            for y in (-hy + 25.0, hy - 65.0):
                pieces.append(g.cyl(rk + 12.0, 40.0, (sx * xk, y, zd + 40.0 + rk), (0, 1, 0)))
        base = K.one(*pieces)
    K.put(tr, Part("CRANE BASE", base, K.BOOM_YELLOW))
    # the lever banks low on the base's ends (they do not slew, and nothing that slews reaches so low)
    n = 6
    bx, by, z0 = min(620.0, 1.2 * hx), 150.0, zd + 46.0 + 2 * rk + 22.0
    y0 = hy - by - 15.0
    if light:
        stand = g.box(-bx / 2, y0, zd + 47.0, bx, by, z0 + 90.0 - zd - 47.0)
    else:
        sec = [g.box(-bx / 2 + k * bx / n + 4.0, y0 + 15.0, z0, bx / n - 8.0, by - 30.0, 80.0) for k in range(n)]
        legs = [g.box(s * (bx / 2 - 30.0) - 6.0, y0 + 40.0, zd + 46.5, 12.0, by - 80.0, z0 - zd - 46.0) for s in (-1, 0, 1)]
        legs = [x for x, s in zip(legs, (-1, 0, 1)) if abs(abs(s * (bx / 2 - 30.0)) - xk) > rk + 20.0 or s == 0]
        stand = K.one(g.box(-bx / 2, y0 + 10.0, z0 - 6.0, bx, by - 20.0, 14.0), *sec, *legs)
    st = Part("CONTROL STAND", stand, K.CARRIER_GREY)
    lever = None
    if not light:
        u = K.unit([0.0, 0.42, 1.0])
        lever = Part("CONTROL LEVER", g.fuse(g.cyl(7.0, 180.0, tuple(6.0 * u), u), g.cyl(15.0, 18.0, (0, 0, 0)), g.revolve([(0, 0), (11.0, 0), (19.0, 12.0), (19.0, 22.0), (12.0, 34.0), (0, 36.0)], tuple(172.0 * u), u)), D.BLACK)
    for turn in (0.0, 180.0):
        M = g.Rot((0, 0, 1), turn)
        K.put(tr, st, M)
        if lever:
            for k in range(n):
                K.put(tr, lever, M @ g.T(-bx / 2 + (k + 0.5) * bx / n, y0 + 0.5 * by, z0 + 80.5))


def _swivel(name: str, centre, side: int, y: float, r: float, w: float) -> Part:
    """A round hose swivel on a pin's axis, from |y| = y to y + w."""
    y0 = y if side > 0 else -y - w
    return Part(name, g.cyl(r, w, (centre[0], y0, centre[2]), (0, 1, 0)), K.STEEL)


def _cheek(c, p) -> float:
    """How far the column's cheeks reach down from the boom pin."""
    return min(0.62 * c.boom_h + 420.0, p["p1"][2] - p["deck"] - 600.0)


def _column(root: Asm, c, L, cyl: dict, cr: float, light: bool) -> Asm:
    p = L.pts
    zd, base_r = p["deck"], 0.28 * c.width
    z0 = zd + 300.0
    p1 = np.array(p["p1"])
    mc = cyl["Main boom cylinder"]
    fit = mc["fit"]
    b1, q1 = np.array(mc["barrel_pin"]["point"]), np.array(mc["rod_pin"]["point"])
    pin_r = 0.12 * c.boom_h
    lug_y = c.boom_w / 2 + 30.0
    head_z = p1[2] - 0.62 * c.boom_h                   # under the main boom foot's sweep
    col = Asm("COLUMN.ASM")
    K.put(root, col)
    rf = min(cr + 165.0, base_r)
    if light:
        post = g.fuse(g.cyl(cr, head_z - z0, (0, 0, z0)), g.cyl(rf, 45.0, (0, 0, z0)))
    else:
        # steps and gussets, no cones: the slot for the cylinder then cuts flat faces and round ones only
        post = g.fuse(g.cyl(rf, 42.0, (0, 0, z0)), g.cyl(cr + 26.0, 120.0, (0, 0, z0)), g.cyl(cr, head_z - z0, (0, 0, z0)))
        reach = min(rf - 0.17 * rf, cr + 110.0)
        for k in range(8):
            if reach > cr + 40.0 and k not in (2, 5):          # (the hoses come up there)
                web = D.across([(0.5 * cr, 30.0), (reach, 30.0), (reach, 60.0), (cr + 4.0, 230.0), (0.5 * cr, 230.0)], -9.0, 9.0, (0, 0, z0))
                post = g.fuse(post, g.xform(web, g.Rot((0, 0, 1), 45.0 * k + 22.5)))
        post = g.fuse(post, *[g.cyl(0.055 * rf, 34.0, ((rf - 0.075 * rf) * math.cos(a), (rf - 0.075 * rf) * math.sin(a), z0 + 40.0))
                              for a in (2 * math.pi * (k + 0.5) / 14 for k in range(14))])
    # the head: a cross block and a cheek each side of the boom's foot, widening down onto the post
    down = np.array([0.0, 0.0, -1.0])
    drop = _cheek(c, p)
    foot = min(0.80 * cr, 1.6 * pin_r + 0.33 * drop)
    pieces = [post, g.box(-0.80 * cr, -lug_y - 50.0, head_z - 180.0, 1.6 * cr, 2 * lug_y + 100.0, 181.0)]
    for s in (-1, 1):
        y0 = lug_y if s > 0 else -lug_y - 50.0
        pieces.append(_plate(_ear(1.6 * pin_r, foot, foot, drop), p1, (1.0, 0, 0), down, y0, y0 + 50.0))
        if not light:                          # the boss round the pin and a web under the cheek
            y0 = lug_y + 49.0 if s > 0 else -lug_y - 61.0
            pieces.append(g.cyl(1.35 * pin_r, 12.0, (p1[0], y0, p1[2]), (0, 1, 0)))
            yw = sorted((s * 0.5 * cr, s * (lug_y + 30.0)))
            pieces.append(g.box(-20.0, yw[0], p1[2] - drop, 40.0, yw[1] - yw[0], drop - (p1[2] - head_z) - 100.0))
    column = K.one(*pieces)
    # a notch where the main cylinder's barrel swings over the main boom's range (task 0214, 0209 row 17: the barrel
    # went 89-120 mm into the round column, deeper as the boom luffed)
    mj = next(j for j in L.joints if j["name"] == "Main boom")
    rr = fit["rod_r"]
    pts, half = [], fit["barrel_r"] + 27.0
    for t in np.linspace(mj["limits"][0], mj["limits"][1], 9):
        q = (C.about(mj["point"], mj["direction"], t) @ np.r_[q1, 1.0])[:3]
        d = K.unit(q - b1)
        n = half * np.cross(d, Y)
        pts += [b1 + 0.6 * rr * d + n, b1 + 0.6 * rr * d - n, b1 + (fit["barrel_len"] + 40.0) * d + n, b1 + (fit["barrel_len"] + 40.0) * d - n]
    e = 1.3 * rr + 25.0                                # and round the barrel's eye (the pin is at the column's skin)
    pts += [b1 + e * np.array([math.cos(a), 0.0, math.sin(a)]) / math.cos(math.pi / 8) for a in (math.pi * (k + 0.5) / 4 for k in range(8))]
    slot = g.polygon_prism(_convex([(q[0], q[2]) for q in pts]), 2 * half, np.array([[1.0, 0, 0, 0], [0, 0, -1.0, half], [0, 1.0, 0, 0], [0, 0, 0, 1.0]]))
    column = K.largest(g.cut(column, slot))
    gap = 2.0 * fit["barrel_r"] + 30.0
    column = g.fuse(column, *_ears(b1, (-1.0, 0, 0), (0, 0, -1.0), 1.3 * rr, 1.3 * rr, min(2.6 * rr, b1[2] - z0 - 5.0), b1[0] + 1.0, gap, 35.0, 0.45 * rr + 1.0))
    column = K.largest(g.cut(column, K.pin_across(p1, pin_r + 1.0, lug_y + 100.0), K.pin_across(b1, 0.45 * rr + 1.0, gap / 2 + 60.0)))
    K.put(col, Part("CRANE COLUMN", column, K.BOOM_YELLOW))
    K.put(col, Part("BOOM PIN", _pin(p1, pin_r, lug_y + 80.0, light), K.STEEL))
    K.put(col, Part("CYLINDER PIN", K.pin_across(b1, 0.45 * rr, gap / 2 + 35.5), K.STEEL))
    return col


def _pin(c, r: float, half: float, light: bool):
    """A pin with its ends turned off."""
    if light:
        return K.pin_across(c, r, half)
    k = 0.12 * r
    return g.revolve([(0, -half), (r - k, -half), (r, -half + k), (r, half - k), (r - k, half), (0, half)], c, (0, 1, 0))


# ---------------------------------------------------------------------------------------------------------------------
# cylinders

def _cylinder(barrel_name: str, rod_name: str, b, r, fit: dict, out, light: bool):
    """A hydraulic cylinder between its two pins, as ``common.cylinder_parts`` places it (same lengths): the barrel with
    its eye, a neck, rings and an oil pipe on the side ``out``; the rod with its eye."""
    b, r = np.asarray(b, float), np.asarray(r, float)
    d = K.unit(r - b)
    rb, rr = fit["barrel_r"], fit["rod_r"]
    ew = fit.get("eye_w", 1.6 * rr)
    pin = fit.get("pin_r", 0.45 * rr)
    # Match the cheek clearance on the large pins. A 0.5 mm gap closes
    # between facets of the KB-200 eye in the draft STEP import.
    pin_hole = pin + (1.0 if "pin_r" in fit else 0.5)
    s0 = 2.4 * rr if "bore_r" in fit else 1.45 * rr
    s1 = fit["barrel_len"]
    h0 = max(s0 + 0.25 * rb, fit["dmin"] - fit["rod_len"] - 2.0 * rr)
    bore = rr + 0.04 * rr + 2.0
    at = lambda s: b + s * d                                                                  # noqa: E731
    eye = g.cyl(1.3 * rr, ew, b - np.array([0, ew / 2, 0]), (0, 1, 0))
    neck = g.box(0.0, -ew / 2, -1.15 * rr, s0 + 0.12 * rb, ew, 2.3 * rr)
    neck = g.common(g.xform(neck, g.Frame(b, d, np.cross(d, Y))), g.cyl(rb, s0 + rb, at(0.0), d))
    if light:
        body = g.cyl(rb, s1 - s0, at(s0), d)
    else:
        q = 0.93 * rb
        gl = min(0.9 * rb, 0.12 * (s1 - s0))                      # the gland
        body = g.revolve([(0, s0), (rb, s0), (rb, s0 + 0.35 * rb), (q, s0 + 0.42 * rb), (q, s1 - gl), (rb, s1 - gl + 0.05 * rb), (rb, s1 - 0.42 * gl),
                          (0.95 * rb, s1 - 0.36 * gl), (0.95 * rb, s1 - 0.28 * gl), (rb, s1 - 0.22 * gl), (rb, s1), (0, s1)], b, d)
    barrel = K.one(eye, neck, body)
    if not light:                                                 # the pipe that feeds the rod's side
        o = np.asarray(out, float)
        o = K.unit(o - (o @ d) * d)
        rp = max(5.0, 0.085 * rb)
        a, z = s0 + 0.22 * rb, s1 - 0.7 * min(0.9 * rb, 0.12 * (s1 - s0))
        off = rb + rp + 4.0
        pipe = g.route_solid(_line([at(a) + 0.8 * rb * o, at(a) + off * o, at(z) + off * o, at(z) + 0.8 * rb * o], 2.2 * rp), rp)
        barrel = K.one(barrel, pipe)
    barrel = g.cut(barrel, g.cyl(bore, s1 + 10.0 - h0, at(h0), d), K.pin_across(b, pin_hole, ew))
    bar = g.cyl(rr, fit["rod_len"] - 0.9 * rr, r - fit["rod_len"] * d, d)
    if "bore_r" in fit:
        # Keep the smaller rod guide at the mouth. The piston has two
        # barrel radii left inside at full stroke, including that guide.
        barrel = g.cut(barrel, g.cyl(fit["bore_r"], s1 - 0.9 * rb - h0, at(h0), d))
        bar = K.one(bar, g.cyl(fit["bore_r"] - 2.0, 0.55 * rb, r - fit["rod_len"] * d, d))
    eye_r = g.cyl(1.25 * rr, ew, r - np.array([0, ew / 2, 0]), (0, 1, 0))
    rod = g.cut(K.one(eye_r, bar), K.pin_across(r, pin_hole, ew))
    return Part(barrel_name, barrel, K.BOOM_YELLOW), Part(rod_name, rod, K.CHROME)


# ---------------------------------------------------------------------------------------------------------------------
# booms

class Boom:
    """The numbers the booms share."""

    def __init__(self, c, L, cyl: dict, light: bool):
        p = L.pts
        self.c, self.p, self.light = c, p, light
        self.p1, self.p2, self.tip = (np.array(p[k]) for k in ("p1", "p2", "tip"))
        self.um, self.nm = np.array(C.boom_dir(c.main_cad)), np.array(C.boom_up(c.main_cad))
        self.uo, self.no = np.array(C.boom_dir(c.main_cad + c.knuckle_cad)), np.array(C.boom_up(c.main_cad + c.knuckle_cad))
        self.mc, self.kc = cyl["Main boom cylinder"], cyl["Knuckle cylinder"]
        fit = self.kc["fit"]
        self.eye_gap = fit.get("eye_w", 1.6 * fit["rod_r"]) + 10.0
        self.eye_pin = fit.get("pin_r", 0.45 * fit["rod_r"])
        self.base_plate = fit.get("plate", 30.0)
        self.tip_plate = fit.get("plate", 40.0)
        self.pin_r = 0.12 * c.boom_h
        self.lug_y = c.boom_w / 2 + 30.0
        self.fork_y = self.lug_y + 20.0
        self.sweep = 0.55 * c.boom_h                   # the outer boom's round foot turns within this of the pin
        self.sec = Section(c.boom_w, c.boom_h, light)
        self.o2 = self.p2 + 0.5 * c.boom_h * self.no   # the outer boom's box: its middle over the knuckle pin (task 0833e)
        self.hose = round(0.035 * c.boom_w + 9.0, 1)


def _main_boom(col: Asm, B: Boom) -> Asm:
    c, um, nm, p1, p2, pin_r = B.c, B.um, B.nm, B.p1, B.p2, B.pin_r
    h, w = c.boom_h, c.boom_w
    mb = Asm("MAIN BOOM.ASM")
    K.put(col, mb)
    end = c.main_len - B.sweep
    q1, b2 = np.array(B.mc["rod_pin"]["point"]), np.array(B.kc["barrel_pin"]["point"])
    r1, r2 = B.mc["fit"]["rod_r"], B.kc["fit"]["rod_r"]
    body = B.sec.tube(p1, um, nm, 2.0 * pin_r, end, 0.0, 0.05 * w, closed=True)
    # the foot: an eye round the pin that widens to the section
    foot = _plate(_ear(1.4 * pin_r, h / 2 - 1.0, h / 2 - 1.0, 2.6 * pin_r), p1, nm, um, -w / 2, w / 2)
    foot = g.common(foot, B.sec.solid(p1, um, nm, -1.6 * pin_r, 2.7 * pin_r))
    d1 = float((p1 - q1) @ nm) - h / 2 + 5.0 + 0.22 * w           # to the flat under side, and past its cut-off edges
    d2 = float((b2 - p1) @ nm) - h / 2 + 5.0
    pieces = [body, foot, *_ears(q1, nm, um, 1.3 * r1, 1.3 * r1, 1.3 * r1 + 0.55 * d1, d1, 1.6 * r1 + 10.0, 30.0, 0.45 * r1 + 1.0),
              *_ears(b2, -nm, -um, 1.3 * r2, 1.3 * r2, 1.3 * r2 + 0.75 * d2, d2, B.eye_gap, B.base_plate, B.eye_pin + 1.0)]
    # the fork: a bridge behind the outer boom's foot and a plate each side of it, out to the knuckle pin
    wb = 2 * (B.fork_y + 20.0)
    bridge = K.solid_box(p1, um, nm, end - 2.5 * pin_r, end, wb, h)
    if not B.light:
        bridge = g.common(bridge, Section(wb, h).solid(p1, um, nm, end - 3 * pin_r, end + 10.0))
        pieces.append(B.sec.solid(p1, um, nm, 2.7 * pin_r, 2.7 * pin_r + 60.0, -9.0))
        pieces.append(B.sec.solid(p1, um, nm, end - 2.5 * pin_r - 90.0, end - 2.5 * pin_r + 5.0, -11.0))
    pieces.append(bridge)
    reach = B.sweep + 1.2 * pin_r
    for s in (-1, 1):
        y = s * B.fork_y
        f = 0.42 * h
        pieces.append(_plate(_ear(1.6 * pin_r, f, f, reach), p2, nm, -um, y - 20.0, y + 20.0))
    shape = K.one(*pieces)
    shape = g.cut(shape, K.pin_across(p1, pin_r + 1.0, B.lug_y), K.pin_across(p2, pin_r + 1.0, B.lug_y + 100.0))
    K.put(mb, Part("MAIN BOOM", shape, K.BOOM_YELLOW))
    K.put(mb, Part("KNUCKLE PIN", _pin(p2, pin_r, B.lug_y + 60.0, B.light), K.STEEL))
    K.put(mb, Part("CYLINDER PIN", K.pin_across(q1, 0.45 * r1, 0.8 * r1 + 47.0), K.STEEL))
    K.put(mb, Part("CYLINDER PIN", K.pin_across(b2, B.eye_pin, B.eye_gap / 2 + B.base_plate + 12.0), K.STEEL))
    if not B.light:
        size = min(0.40 * h, 230.0)
        words = H.load_words(c.max_cap)
        plate = D.load_plate(words, min(2.6 * size, 0.2 * c.main_len), 0.8 * size, 2.0, name="LOAD")
        at = p1 + 0.60 * c.main_len * um + 0.17 * h * nm
        for s in (-1, 1):
            m = np.eye(4)
            m[:3, 0], m[:3, 1], m[:3, 2] = -s * um, nm, s * Y
            m[:3, 3] = at + s * (w / 2 + 0.2) * Y
            D.add(mb, plate, m)
    return mb


def _raised_lever(B: Boom, q, rod_r: float) -> list:
    """Two cheeks welded to the round foot and the roof. Leave the corner
    behind the foot open for the main boom's bridge when straight."""
    h = B.c.boom_h
    back = float((B.p2 - q) @ B.uo)
    high = float((q - B.p2) @ B.no)
    # From the eye towards the roof, with both tangents forward of the eye.
    profile = _ear(1.35 * rod_r, 0.55 * h - back, back + 0.70 * h, high - 0.98 * h)
    profile[1:2] = [(back + x * h, high - z * h) for x, z in
                    ((0.22, 0.98), (0.15, 0.28), (-0.16, 0.28), (-0.30, 0.70), (-0.55, 0.98))]
    half = B.eye_gap / 2
    cuts = [K.pin_across(q, B.eye_pin + 1.0, half + B.tip_plate + 1.0)]
    if not B.light:
        hole = q + h * (0.78 * B.uo - 0.20 * B.no)
        cuts.append(K.pin_across(hole, 0.12 * h, half + B.tip_plate + 1.0))
    return [g.cut(_plate(profile, q, B.uo, -B.no, y, y + B.tip_plate), *cuts)
            for y in (half, -half - B.tip_plate)]


def _outer_boom(mb: Asm, B: Boom) -> Asm:
    c, uo, no, p2, pin_r = B.c, B.uo, B.no, B.p2, B.pin_r
    h, w = c.boom_h, c.boom_w
    ob = Asm("OUTER BOOM.ASM")
    K.put(mb, ob)
    q2 = np.array(B.kc["rod_pin"]["point"])
    r2 = B.kc["fit"]["rod_r"]
    wall = 0.05 * w
    front = c.outer_len - B.p["ext_back"][0]
    o2 = B.o2
    tube = B.sec.tube(o2, uo, no, 0.0, front, 0.0, wall)
    # the round foot keeps the tube's inside free from just behind the retracted extensions (task 0214: extension 1
    # ran 17-54 mm into a solid foot)
    foot = g.cut(g.cyl(B.sweep - 20.0, w, p2 - np.array([0.0, w / 2, 0.0]), (0, 1, 0)),
                 K.solid_box(o2, uo, no, 2.2 * pin_r + 40.0, B.sweep + 10.0, w - 2 * wall, h - 2 * wall))
    if "bore_r" in B.kc["fit"]:
        lever = _raised_lever(B, q2, r2)
    else:
        # the lever the knuckle cylinder pushes: two plates from its pin down to the foot and forward along the top
        dist = float(np.linalg.norm(q2 - p2))
        down = K.unit(p2 - q2)
        r = 1.3 * r2
        fwd = min(0.95 * h, 0.40 * front)
        top = dist - h + 8.0                               # from the pin to just under the boom's top plate
        hole = None if B.light else (0.09 * h, 0.72 * top, 0.36 * fwd)
        lever = _ears(q2, down, uo, r, r, fwd, top, 1.6 * r2 + 10.0, 40.0, 0.45 * r2 + 1.0, hole)
        lever += K.lug_pair(q2, p2 - q2, 1.6 * r2 + 10.0, 40.0, r, dist, 0.45 * r2 + 1.0)
    pieces = [tube, foot]
    if not B.light:
        pieces.append(g.cut(B.sec.solid(o2, uo, no, front - 55.0, front, -10.0), B.sec.solid(o2, uo, no, front - 60.0, front + 5.0, wall, 0.0)))
    if not B.light:                                    # the lever's plates open out only over the boom's inside, never in it
        free = B.sec.solid(o2, uo, no, 2.2 * pin_r + 40.0, front, wall, 0.0)
        lever = [g.cut(x, free) for x in lever]
    else:
        lever = [g.cut(x, B.sec.solid(o2, uo, no, 2.2 * pin_r + 40.0, front, wall)) for x in lever]
    shape = g.cut(K.one(*pieces, *lever), K.pin_across(p2, pin_r + 1.0, B.lug_y))
    ext = Extensions(B, wall)
    shape = ext.dress(shape, 0)
    K.put(ob, Part("OUTER BOOM", shape, K.BOOM_YELLOW))
    K.put(ob, Part("CYLINDER PIN", K.pin_across(q2, B.eye_pin, B.eye_gap / 2 + B.tip_plate + 12.0), K.STEEL))
    ext.add(ob)
    _winch(ob, B, ext)
    return ob


def _winch(ob: Asm, B: Boom, ext) -> None:
    """The rope winch on the outer boom: two plates up beside the extension cylinders, the drum just inside the one the app
    draws, its motor."""
    c, uo, no = B.c, B.uo, B.no
    p = B.p
    wr, w = p["winch"][2], p["winch_w"]
    at = np.array([p["winch"][0], 0.0, p["winch"][1]])
    y = w / 2 + 62.0                                   # outside the drawn drum's flanges and their spokes
    t = max(10.0, 0.03 * c.boom_w)
    high = float((at - B.p2) @ no) - c.boom_h          # over the box's top
    a = float((at - B.p2) @ uo)
    foot = min(1.3 * wr, a - 40.0)
    prof = D.convex([(-6.0, a - foot), (-6.0, a + foot)] + [(high + u, a + v) for u, v in D.ring(0.62 * wr, n=16)])
    m = lambda y0: g.Frame(B.p2 + c.boom_h * no + np.array([0.0, y0, 0.0]), no, np.cross(no, uo))            # noqa: E731
    base = np.cross(no, uo)                            # (across: +y or -y)
    s = float(base[1])
    plates = [g.prism(prof, t, m(y0)) for y0 in ((y if s > 0 else y + t), (-y - t if s > 0 else -y))]
    tie = K.solid_box(B.p2, uo, no, a + 0.55 * foot, a + 0.55 * foot + 1.6 * t, 2 * (y + 0.5 * t), 1.6 * t, dn=c.boom_h + 0.86 * (high - p["winch_full"]))
    K.put(ob, Part("WINCH STAND", K.one(*plates, tie), K.BOOM_YELLOW))
    K.put(ob, Part("HOIST WINCH DRUM", g.cyl(wr - 2.0, 2 * y - 2.0, tuple(at - np.array([0.0, y - 1.0, 0.0])), (0, 1, 0)), K.STEEL))
    gr = 0.50 * wr
    motor = [(0, 0), (gr, 0), (gr, 0.5 * wr), (0.7 * gr, 0.55 * wr), (0.7 * gr, 0.95 * wr), (0, 0.95 * wr)]
    K.put(ob, Part("HOIST WINCH DRIVE", g.revolve(motor if not B.light else [(0, 0), (gr, 0), (gr, 0.9 * wr), (0, 0.9 * wr)],
                                                  tuple(at + np.array([0.0, y + t + 0.5, 0.0])), (0, 1, 0)), K.COUNTERWEIGHT))


class Extensions:
    """The extensions and the cylinders that push them: cylinder k lies on top of the boom, its barrel in the front
    bracket of section k - 1, its rod's end at section k's. Two side by side, the next pair above: a bracket is only as
    high as its own two cylinders, so the ones further out pass over it."""

    STEP = 30.0                    # a section's rear end, from one to the next
    BR = 18.0                      # a bracket's thickness

    def __init__(self, B: Boom, wall: float):
        self.B = B
        c, h = B.c, B.c.boom_h
        s = C.extension_sizes(c)
        self.ends = [c.outer_len - v for v in B.p["ext_back"]]      # every section's front end (extensions in)
        self.front = self.ends[0]
        self.ewall, self.gap = s["ewall"], s["gap"]
        self.d = s["d"]                                # how much smaller section k is, all round
        self.wall = wall
        self.rb = s["rb"]
        self.rr = 0.60 * self.rb
        self.len = c.ext_stroke + 5.0 * self.rb
        # room behind the front bracket: the lever's foot on top of the boom, then the barrels
        need = min(0.95 * h, 0.40 * self.front) + 60.0
        self.on = self.front - self.BR - self.len > need

    def at(self, k: int) -> tuple:
        """Cylinder k's place: (y, height over the boom's axis)."""
        row = (k - 1) // 2
        side = 1.0 if k % 2 else -1.0
        pitch = 2 * self.rb + 12.0
        return side * (self.rb + 6.0), self.B.c.boom_h / 2 + 14.0 + self.rb + row * pitch

    def dress(self, shape, k: int):
        """Section k with its front bracket (holding cylinder k's rod end and cylinder k + 1's barrel)."""
        B = self.B
        if not self.on:
            return shape
        a1 = self.ends[k]
        n = B.c.extensions
        add, holes = [], []
        for j in (k, k + 1):
            if not 1 <= j <= n:
                continue
            y, up = self.at(j)
            hi = up + self.rb + 4.0
            lo = B.c.boom_h / 2 - self.d[k] - 0.5 * (self.wall if k == 0 else self.ewall)
            add.append(K.solid_box(B.o2, B.uo, B.no, a1 - self.BR, a1, 2 * self.rb + 11.9, hi - lo, dn=0.5 * (hi + lo), dy=-y))
            if j == k + 1:
                c = B.o2 + (a1 - self.BR - 1.0) * B.uo + up * B.no + np.array([0.0, y, 0.0])
                holes.append(g.cyl(self.rr + 3.0, self.BR + 2.0, c, B.uo))
        s = K.one(shape, *add)
        if not holes:
            return s
        # the barrel is bolted to its bracket and one part with the section: loose, every barrel would be checked against
        # every section and rod in the clash check (7 extensions: 7 times as long)
        return K.one(g.cut(s, *holes), self._barrel(k + 1))

    def add(self, ob: Asm) -> None:
        B, c = self.B, self.B.c
        p2, uo, no, light = B.o2, B.uo, B.no, B.light
        h, w = c.boom_h, c.boom_w
        rs = B.p["head_sheave_r"]
        parent = ob
        for k in range(1, c.extensions + 1):
            d, wall = self.d[k], self.ewall
            a1 = self.ends[k]
            a0 = 2.2 * B.pin_r + 2 * k * self.STEP
            ext = Asm(f"EXTENSION {k}.ASM")
            K.put(parent, ext)
            last = k == c.extensions
            tube = B.sec.tube(p2, uo, no, a0, a1, d, wall, closed=last)
            if not light:                              # the collar with the wear pads at its front end
                ring = g.cut(B.sec.solid(p2, uo, no, a1 - self.BR, a1, self.d[k - 1] + 2.0), B.sec.solid(p2, uo, no, a1 - 30.0, a1 + 5.0, d + 0.5 * wall))
                tube = _with(tube, ring)
            tube = self.dress(tube, k)
            if last:
                tip_parts, tube = self._tip(tube, a1, w - 2 * d, h - 2 * d, rs)
            K.put(ext, Part(f"EXTENSION {k}", tube, K.BOOM_YELLOW))
            self._rod(ext, k)
            if last:
                for q in tip_parts:
                    K.put(ext, q)
                K.hook_tree(ext, B.tip, rs, B.p["d0"], c.block_h, max(5.0, 0.04 * rs), H.spec_of(c), swings=2, light=light, fixed_end=True)
            parent = ext

    def _barrel(self, k: int):
        """Cylinder k's barrel, its front end on the bracket's back."""
        B = self.B
        y, up = self.at(k)
        a = self.ends[k - 1] - self.BR
        p0 = B.o2 + (a - self.len) * B.uo + up * B.no + np.array([0.0, y, 0.0])
        L, rb, rr = self.len, self.rb, self.rr
        if B.light:
            s = g.cyl(rb, L, p0, B.uo)
        else:
            q = 0.90 * rb
            s = g.revolve([(0, 0), (q, 0), (q, L - 1.5 * rb), (rb, L - 1.5 * rb), (rb, L), (0, L)], p0, B.uo)
        return g.cut(s, g.cyl(rr + 3.0, L - 1.5 * rb + 5.0, p0 + 1.5 * rb * B.uo, B.uo))

    def _rod(self, asm: Asm, k: int) -> None:
        if not self.on:
            return
        B = self.B
        y, up = self.at(k)
        a1 = self.ends[k] - self.BR
        a0 = self.ends[k - 1] - self.BR - B.c.ext_stroke - 2.0 * self.rb
        c = B.o2 + a0 * B.uo + up * B.no + np.array([0.0, y, 0.0])
        K.put(asm, Part("EXTENSION ROD", g.cyl(self.rr, a1 - a0 - 0.2, c, B.uo), K.CHROME))

    def _tie(self, far: float, R: float, d: float) -> tuple:
        """Where the bar over the sheaves goes, (no, uo) from their axle: clear of the rope that comes down from the roller."""
        B, q = self.B, self.B.p["rollers"][0]
        v = np.array([q["at"][0], 0.0, q["at"][1]]) - B.tip
        cx, cz, rr = float(v @ B.uo), float(v @ B.no), q["r"]                         # the roller's middle, the rope's bend
        D = math.hypot(cx, cz)
        n = math.atan2(cz, cx) - math.acos(max(-1.0, min(1.0, (R - rr) / D)))            # the straight's normal, front side
        spots = [(far * math.sin(math.radians(a)), far * math.cos(math.radians(a))) for a in (70.0, 85.0, 100.0, 55.0, 115.0, 40.0)]
        gap = lambda z, x: abs(x * math.cos(n) + z * math.sin(n) - R) - 1.05 * d                             # noqa: E731
        return next((q_ for q_ in spots if gap(*q_) > 4.0), max(spots, key=lambda q_: gap(*q_)))

    def _tip(self, tube, a1: float, w: float, h: float, rs: float) -> tuple:
        """The head (task 0833e): a back plate on the last section, two cheeks outside the sheaves and the rope's fixed end
        down to their pin under the boom, a bar that keeps the rope on the sheaves, the rope's roller on top."""
        B = self.B
        c, o2, uo, no, tip = B.c, B.o2, B.uo, B.no, B.tip
        s = H.spec_of(c)
        d = s.rope_d
        gi, t, r_ax, ts = H.tip_sizes(c, s)
        low = self.d[c.extensions]                      # the last section's underside over the line to the sheaves
        plate = K.solid_box(o2, uo, no, a1, a1 + 16.0, 2 * (gi + t), h)
        back = c.outer_len - a1
        ro = max(0.62 * rs, 2.3 * r_ax)
        # in the plane (no, uo) from the sheaves' axle
        far = rs + 8.0 + 0.6 * d
        tie = self._tie(far, s.head_r, d)
        if len(B.p["rollers"]) == 2:
            # With a single sheave the dead end is outside the bar. On a
            # four-fall block a second fall rises inside it, so the guard
            # must sit above the incoming tangent even at full elevation.
            a = math.radians(105)
            tie = (far * math.sin(a), far * math.cos(a)) if s.heads > 1 else (0.35 * far, -0.94 * far)
        prof = D.convex([(low + 0.04 * h, -back + 15.0), (low + 0.80 * h, -back + 15.0)] + D.ring(ro, n=20) + D.ring(1.5 * d, tie, 10))
        across = np.cross(no, uo)
        side = float(across[1])
        cheeks = []
        for y0 in (gi, -gi - t):
            cheeks.append(g.prism(prof, t, g.Frame(tip + np.array([0.0, y0 if side > 0 else y0 + t, 0.0]), no, across)))
        # (over the sheaves, not where the rope's end hangs plumb beside them and swings past it)
        far_y = gi + 2.0 if s.kind == "ball" else (s.heads - 1) / 2 * s.head_pitch + s.dead - 2.1 * d
        bar = g.cyl(0.55 * d, gi + 2.0 + far_y, tip + tie[0] * no + tie[1] * uo - np.array([0.0, gi + 2.0, 0.0]), (0, 1, 0))
        shape = g.cut(K.one(plate, *cheeks, bar), K.pin_across(tip, r_ax + 0.5, 2 * gi + 4 * t))
        out = [Part("BOOM TIP", K.largest(shape), K.BOOM_YELLOW)]
        out.append(Part("TIP SHEAVE PIN", K.pin_across(tip, r_ax, gi + t + 2.0 + ts + 8.0), K.STEEL))   # its ends carry the fixed hook
        M = g.Frame(tip, (1, 0, 0), (0, 1, 0))
        for k in range(s.heads):
            y = (k - (s.heads - 1) / 2) * s.head_pitch
            sh = H.sheave_shape(s.head_r, d, 0.82 * s.head_pitch, r_ax + 0.4, 0, B.light, tip=s.head_r + 0.84 * d)
            out.append(Part("TIP SHEAVE", g.xform(sh, g.T(0, y, 0) @ M), K.STEEL))
        tmp = Asm("ROLLER")
        foot = [tuple((o2 + (a1 + u) * uo + v * no)[[0, 2]]) for u, v in ((4.0, 0.15 * h), (12.0, 0.15 * h), (4.0, 0.46 * h), (12.0, 0.46 * h))]
        K.guide_rollers(tmp, B.p, B.p["head_joint"], d, lambda _q: foot, 1, B.light)
        # Both rollers share the same pair of cheek plates.
        stands = []
        for part, _u, W, *_ in g.walk(tmp):
            if isinstance(part, Part):
                if part.name == "ROPE GUIDE STAND":
                    stands.append(g.xform(part.shape, W))
                else:
                    out.append(Part(part.name, g.xform(part.shape, W), part.color))
        if stands:
            out.append(Part("ROPE GUIDE STAND", K.one(*stands) if len(stands) > 1 else stands[0], K.BOOM_YELLOW))
        return out, tube


# ---------------------------------------------------------------------------------------------------------------------
# hoses and pipes: each stays on one body; from body to body they meet at a round swivel on the pin's axis

def _hoses(col: Asm, mb: Asm, ob: Asm, B: Boom, cr: float, drop: float) -> None:
    c, p1, p2, um, nm, uo, no = B.c, B.p1, B.p2, B.um, B.nm, B.uo, B.no
    d, w, h, pin_r = B.hose, c.boom_w, c.boom_h, B.pin_r
    zd = B.p["deck"]
    r = 0.80 * pin_r
    lane = 1.5 * d + 5.0
    kmin, kmax = c.knuckle_range
    end = c.main_len - B.sweep - 2.5 * pin_r - 90.0
    for s in (-1, 1):
        S = s * Y
        # up the column: two hoses from the slewing base to the boom pin's end
        y_pin = B.lug_y + 80.5
        wa = lane + 1.5 * d + 4.0
        K.put(col, _swivel("HOSE SWIVEL", p1, s, y_pin, r, wa))
        y_b = y_pin + wa + 1.0
        for k in range(2):
            y = y_pin + 2.0 + 0.75 * d + k * lane
            top = p1 - np.array([0.0, 0.0, r + 0.3]) + y * S
            low_z = zd + 300.0 + 55.0
            side = cr + 34.0 + 0.8 * d
            x0 = -0.35 * cr - k * lane * 1.3
            yf = math.sqrt(max(1.0, side ** 2 - x0 ** 2))
            foot = np.array([x0, 0, low_z - 10.0]) + yf * S
            pts = [foot, foot + np.array([0, 0, 140.0]), top + np.array([x0 * 0.4, 0, r - drop - 60.0]), top + np.array([0, 0, -80.0]), top]
            K.put(col, _pipe(pts, d, 3.2 * d, "HYDRAULIC HOSE", HOSE_BLACK, ends=True))
        # along the main boom: hose - pipe on the boom's side - hose to the knuckle pin's swivel
        K.put(mb, _swivel("HOSE SWIVEL", p1, s, y_b, r, wa))
        y_k = B.lug_y + 60.5
        K.put(mb, _swivel("HOSE SWIVEL", p2, s, y_k, r, wa))
        y_side = w / 2 + 16.0 + 0.72 * d
        a_in, a_out = 1.6 * pin_r + 160.0 + 3 * d, end - 4 * d
        for k in range(2):
            lev = -(0.10 + 0.0) * h - k * lane + 0.0
            f1 = p1 + (r + 0.3) * um + (y_b + 2.0 + 0.75 * d + k * lane) * S
            far = 1.3 * lane * k                       # (the outer hose turns in later: the two never cross)
            g1 = p1 + (a_in + far) * um + lev * nm + y_side * S
            h1 = [f1, f1 + (3.0 * d + far) * um, g1 - 3.4 * d * um, g1]
            K.put(mb, _pipe(h1, d, 2.6 * d, "HYDRAULIC HOSE", HOSE_BLACK, ends=True))
            g2 = p1 + (a_out - far) * um + lev * nm + y_side * S
            K.put(mb, _pipe([g1 + 0.2 * um, g2], 0.62 * d, d))
            f2 = p2 - (r + 0.3) * um + (y_k + 2.0 + 0.75 * d + k * lane) * S
            h2 = [g2 + 0.2 * um, g2 + 3.4 * d * um, g2 + 3.4 * d * um + (y_k + 2.0 + 0.75 * d + k * lane - y_side) * S + 2.0 * d * um, f2 - 3.0 * d * um, f2]
            K.put(mb, _pipe(h2, d, 2.6 * d, "HYDRAULIC HOSE", HOSE_BLACK, ends=True))
        cw = lane + d + 22.0
        n = max(2, int(round((a_out - a_in) / 900.0)))
        up = -0.10 * h - 0.5 * lane
        clamp = K.solid_box((0, 0, 0), um, nm, -16.0, 16.0, y_side - w / 2 - 0.3, cw, dn=up, dy=-s * 0.5 * (y_side + w / 2 + 0.3))
        clamp = g.cut(clamp, *[g.cyl(0.31 * d + 0.3, 40.0, -20.0 * um + (-0.10 * h - k * lane) * nm + y_side * S, um) for k in range(2)])
        clamp = Part("PIPE CLAMP", clamp, TR.DARK)
        for i in range(n):
            K.put(mb, clamp, g.T(*(p1 + (a_in + 120.0 + i * (a_out - a_in - 240.0) / (n - 1)) * um)))
        # on the outer boom: from the swivel's outer half to its side, and a pipe to the front bracket
        if kmin < -125.0 or kmax > 45.0:
            continue
        y_o = y_k + wa + 1.0
        K.put(ob, _swivel("HOSE SWIVEL", p2, s, y_o, r, wa))
        front = c.outer_len - B.p["ext_back"][0] - 80.0
        a_in2 = max(1.05 * h, 2.4 * pin_r + 7 * d)
        if front - a_in2 < 300.0:
            continue
        for k in range(2):
            lev = 0.44 * h - k * lane
            f1 = p2 + (r + 0.3) * uo + (y_o + 2.0 + 0.75 * d + k * lane) * S
            far = 1.3 * lane * k
            g1 = p2 + (a_in2 + far) * uo + lev * no + y_side * S
            K.put(ob, _pipe([f1, f1 + (2.6 * d + far) * uo, g1 - 3.0 * d * uo, g1], d, 2.4 * d, "HYDRAULIC HOSE", HOSE_BLACK, ends=True))
            g2 = p2 + (front - k * 60.0) * uo + lev * no + y_side * S
            K.put(ob, _pipe([g1 + 0.2 * uo, g2, g2 - (y_side - w / 2 - 0.4) * S], 0.62 * d, 0.9 * d))


# ---------------------------------------------------------------------------------------------------------------------

def _fixed_hook(tr: Asm, c: C.Knuckle, t, light: bool) -> None:
    """STOWED FIXED HOOK.ASM on its side on the bed: what is seen while the rope's hook is in use (the app shows this one or
    the one on the boom's end: ``blender/lifting_hook_choice``)."""
    s = H.spec_of(c)
    gi, tk, r_ax, ts = H.tip_sizes(c, s)
    half = gi + tk + 2.0 + ts + max(4.0, 0.5 * ts) * 1.8 + 1.0
    zf = t.deck + 104.0
    x, y = (t.free if t.free else (t.bed_x0 + 200.0, 0.0))
    x += 0.9 * H.fixed_hook_size(s)
    M = g.T(x, y, zf + half + 1.0) @ np.array([[0, 0, 1.0, 0], [-1.0, 0, 0, 0], [0, -1.0, 0, 0], [0, 0, 0, 1.0]])
    fx = Asm("STOWED FIXED HOOK.ASM")
    K.put(tr, fx, M)
    for p, m in H.fixed_hook(c, light, "STOWED HOOK"):
        K.put(fx, p, m)
    w = 1.6 * s.head_r                                  # on two timbers: under the bowl and under the straps
    a = H.fixed_hook_size(s)
    for at, up in ((-0.30 * a, half - 0.32 * a), (0.76 * s.height, half - gi - tk - 4.0 - ts)):      # (2 mm under the nameplate)
        K.put(tr, Part("HOOK TIMBER", g.box(0.0, 0.0, 0.0, 60.0, w, up), GEAR.WOOD), g.T(x + at - 30.0, y - w / 2, zf + 0.5))


def build(c: C.Knuckle, light: bool = False):
    """The crane's tree and its layout. ``light``: the same crane with few triangles."""
    L = C.layout(c)
    p = L.pts
    root = Asm(c.name)
    W = c.width
    bw = p["beam_w"]
    cyl = {cy["name"]: cy for cy in L.cylinders}
    base_r = 0.28 * W
    cr = 0.32 * c.boom_w + 60.0
    # ---- truck: the cab ends 20 mm before the crane base's round top, the bed starts behind it (tasks 0425, 0214)
    tr = Asm("TRUCK.ASM")
    K.put(root, tr)
    pad_r = C.knuckle_pad_r(c)
    t = TR.T(front=p["front"], cab_len=min(p["cab_len"], -base_r - 20.0 - p["front"]), deck=p["deck"], rear=p["rear"], width=W,
             wheel_r=c.wheel_r, axles=list(p["axles"]), steered=2 if c.axles == 4 else 1, boxes=(p["out_x"], bw, 1.3 * bw, p["beam_z"]),
             base_half=0.275 * W, bed_x0=max(p["out_x"][0] + 600.0, base_r + 60.0), pad_top=p["pad_z0"] + 0.12 * pad_r, pad_r=pad_r,
             light=light, moment=c.moment)
    TR.truck(tr, t)
    if len(E.hook_blocks(c)) > 1:                      # the hook without rope lies on the bed until it is hung on
        _fixed_hook(tr, c, t, light)
    _base(tr, c, p, cr, light)
    _stabilisers(root, c, p, light)
    col = _column(root, c, L, cyl, cr, light)
    B = Boom(c, L, cyl, light)
    mb = _main_boom(col, B)
    ob = _outer_boom(mb, B)
    if not light:
        _hoses(col, mb, ob, B, cr, _cheek(c, p))
    # ---- cylinders (top level: the app moves them) ----------------------------------------------------------------
    for cy, out in ((L.cylinders[0], (1.0, 0.0, -1.0)), (L.cylinders[1], B.nm)):
        bar, rod = _cylinder(cy["barrel"][0], cy["rod"][0], cy["barrel_pin"]["point"], cy["rod_pin"]["point"], cy["fit"], out, light)
        K.put(root, bar)
        K.put(root, rod)
    if len(E.hook_blocks(c)) > 1:                      # … and hung on the ends of the tip's axle, plumb beside the falls
        s = H.spec_of(c)
        swing = next(n for n, *_r in g.walk(root) if isinstance(n, Asm) and n.name == "HOOK SWING 2.ASM")
        fx = Asm("FIXED HOOK.ASM")
        K.put(swing, fx)
        for q, m in D.upright([(q, g.T(p["tip"][0], 0.0, p["tip"][2] - s.height) @ m) for q, m in H.fixed_hook(c, light)]):
            K.put(fx, q, m)
    K.seat(root)
    return root, L
