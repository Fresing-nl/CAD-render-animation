"""The four cranes on a pedestal (task 0858c): three with a box boom (``SC``) and the knuckle boom for work under water
(``SK``). Points and joints: ``ship_classes.pedestal``; shared pieces: ``ship_parts``.

    <class>
      PEDESTAL.ASM        the pedestal with its flange and bolts, door, platform, ladder, the boom rest
      COLUMN.ASM          (Slew) slewing ring, column with its forks, house, cab, landing
        MAIN BOOM.ASM     (Luff / Main boom) boom, winch, rollers, lamps; a box boom's head with the hook
          OUTER BOOM.ASM  (Knuckle) the jib with its head and the hook
      LUFFING CYLINDER BARREL / ROD L, R; KNUCKLE CYLINDER …      (top level: the app's cylinders move them)
"""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import classes as C
from . import common as K
from . import details as D
from . import extras as X
from . import hooks as H
from . import ship_parts as S

YELLOW, WHITE, GALV, DARK = K.BOOM_YELLOW, S.WHITE, S.GALV, K.CARRIER_GREY
RAIL = 1100.0


class Sizes:
    """What the pieces share (mm)."""

    def __init__(self, c, L):
        p = L.pts
        self.pin = np.array(p["pin"])
        self.k = c.ped_r / 1000.0                          # a scale for plates and bolts
        self.gap = 14.0 + 0.012 * c.boom_w                 # beside the boom's foot
        self.cheek = 0.045 * c.boom_w + 22.0
        self.foot_r = 0.30 * c.boom_h if c.kind == "SC" else min(0.24 * c.boom_h, p["top"] - 15.0)
        self.pin_r = 0.42 * self.foot_r
        self.col_r = p["col_front"]
        self.col_top = self.pin[2] + p["low"] - 90.0
        self.plat = p["zr"] - 1250.0                       # the platform round the pedestal
        self.plat_r = c.ped_r + 1000.0
        self.fork_y = c.boom_w / 2 + self.gap
        self.spec = H.spec_of(c)


def build(c):
    L = C.layout(c)
    z = Sizes(c, L)
    root = Asm(c.name)
    ped = Asm("PEDESTAL.ASM")
    K.put(root, ped)
    pedestal(ped, c, L, z)
    boom_rest(ped, c, L, z)
    col = Asm("COLUMN.ASM")
    K.put(root, col)
    column(col, c, L, z)
    boom = Asm("MAIN BOOM.ASM")
    K.put(col, boom)
    main_boom(boom, c, L, z)
    S.cylinders(root, L, "LUFFING")
    if c.kind == "SK":
        S.cylinders(root, L, "KNUCKLE")
    K.seat(root)
    return root, L


# ---------------------------------------------------------------------------------------------------------------------
# what stands still

def pedestal(a: Asm, c, L, z) -> None:
    R, H0, k = c.ped_r, L.pts["zr"], z.k
    tb, tt = 45.0 * k, 60.0 * k
    rb, rt = 1.30 * R, 1.10 * R
    low = [(R - 20.0, tb - 1.0), (rb - 0.05 * R, tb - 1.0), (rb - 0.05 * R, tb + 0.06 * R), (R + 0.05 * R, 0.55 * R), (R - 20.0, 0.55 * R)]
    high = [(R - 20.0, H0 - tt + 1.0), (rt - 0.02 * R, H0 - tt + 1.0), (R + 0.02 * R, H0 - tt - 0.30 * R), (R - 20.0, H0 - tt - 0.30 * R)]
    n = 16
    ladder, door = 180.0, 270.0
    ribs = [g.xform(g.polygon_prism(low, 22.0 * k), S.standing(360.0 / n * i) @ g.T(0, 0, -11.0 * k)) for i in range(n)
            if min(abs(360.0 / n * i - q) for q in (ladder, door)) > 30.0]
    ribs += [g.xform(g.polygon_prism(high, 18.0 * k), S.standing(360.0 / n * (i + 0.5)) @ g.T(0, 0, -9.0 * k)) for i in range(n)]
    frame = g.box(-430.0, -R - 70.0, tb + 60.0, 860.0, 0.55 * R + 70.0, 1720.0)          # the door's flat frame
    shell = K.one(g.cyl(R, H0), g.cyl(rb, tb), g.cyl(rt, tt, (0, 0, H0 - tt)), frame, *ribs)
    shell = g.cut(shell, g.cyl(R - 40.0 * k, H0 - 200.0, (0, 0, 100.0)))
    K.put(a, Part("CRANE PEDESTAL", shell, WHITE))
    bolt = Part("FLANGE BOLT", D.bolt_head(34.0 * k), K.STEEL)
    for i in range(48):                                    # two between every pair of ribs
        deg = 7.5 * i
        if i % 3 and abs(deg - ladder) > 15.0:
            K.put(a, bolt, S.about_z(deg) @ g.T(rb - 0.13 * R, 0, tb + 0.3))
    yd = -R - 70.0
    zc = tb + 60.0 + 860.0
    K.put(a, Part("PEDESTAL DOOR", K.one(D.across(D.round_rect(700.0, 1560.0, 90.0, (0.0, zc)), yd - 16.0, yd - 0.3),
                                         *[g.cyl(17.0, 160.0, (-350.0, yd - 17.5, zc + q)) for q in (-560.0, 400.0)]), YELLOW))
    K.put(a, Part("DOOR HANDLE", D._rod_chain([(270.0, yd - 16.5, zc - 60.0), (270.0, yd - 76.0, zc - 60.0), (270.0, yd - 76.0, zc + 100.0),
                                              (270.0, yd - 16.5, zc + 100.0)], 9.0), D.BLACK))
    # the platform, its hatch over the ladder
    zp, rp = z.plat, z.plat_r
    F = S.about_z(ladder)
    ring = g.tube(rp, R + 0.5, 30.0, (0, 0, zp - 30.0))
    under = [(R + 0.5, zp - 29.0), (rp - 60.0, zp - 29.0), (rp - 60.0, zp - 105.0), (R + 0.5, zp - 0.30 * (rp - R) - 105.0)]
    arms = [g.xform(g.polygon_prism(under, 16.0), S.standing(22.5 + 45.0 * i) @ g.T(0, 0, -8.0)) for i in range(8)]
    hatch = g.xform(g.box(R - 5.0, -390.0, zp - 300.0, 860.0, 780.0, 400.0), F)
    slots = [g.box(R + 120.0 + 105.0 * i, -170.0 - 30.0 * i, zp - 60.0, 60.0, 340.0 + 60.0 * i, 80.0) for i in range(int((rp - R - 220.0) // 105.0))]
    slots = [g.xform(q, S.about_z(45.0 * i)) for i in range(8) if i != 4 for q in slots]
    K.put(a, Part("CRANE PLATFORM", g.cut(g.fuse(ring, g.tube(rp, rp - 12.0, 105.0, (0, 0, zp - 105.0)), *arms), hatch, *slots), GALV))
    for q in D.ladder(zp + 900.0 - tb, 420.0, color=GALV):
        K.put(a, q, F @ g.T(R + 150.5, 0, tb + 1.0))
    K.put(a, Part("HANDRAIL", S.round_rail(rp - 40.0, zp + 0.3, 14), GALV))
    x1 = R + 800.0
    for q in D.handrail([(-R - 190.0, 440.0, zp + 0.3), (-x1 + 30.0, 440.0, zp + 0.3)], every=1300.0, color=GALV):
        K.put(a, q)
    for q in D.handrail([(-x1 + 30.0, -440.0, zp + 0.3), (-R - 190.0, -440.0, zp + 0.3)], every=1300.0, color=GALV):
        K.put(a, q)


def boom_rest(a: Asm, c, L, z) -> None:
    """The boom rest: two posts with a saddle under the boom, on feet bolted to the deck, braces between them."""
    x = z.pin[0] + c.rest_at * c.boom_len
    top = z.pin[2] + low_at(c, L, c.rest_at * c.boom_len) - 3.0
    w = 0.62 * c.boom_w
    q = 150.0 + 0.13 * c.boom_w                            # a post's square
    spread = max(w, 0.11 * top)                            # the feet stand wider than the saddle
    pad = 60.0
    zs = top - pad - 1.2 * q
    parts, bolts = [], []
    for sy in (-1.0, 1.0):
        parts.append(g.beam((x, sy * spread, 20.0), (x, sy * 0.62 * w, zs + 0.5 * q), q, q, up=(1, 0, 0)))
        parts.append(g.box(x - 1.3 * q, sy * spread - 1.2 * q, 0.0, 2.6 * q, 2.4 * q, 30.0))
        bolts += [(x + sx * q, sy * spread + t * 0.9 * q) for sx in (-1, 1) for t in (-1, 1)]
    at = lambda h: spread + (0.62 * w - spread) * h / zs                                          # noqa: E731
    n = max(2, int(round(zs / (2.6 * spread))))
    hs = [zs * (0.10 + 0.80 * i / n) for i in range(n + 1)]
    for h in hs:
        parts.append(g.beam((x, -at(h), h), (x, at(h), h), 0.55 * q, 0.55 * q, up=(1, 0, 0)))
    for i, (h0, h1) in enumerate(zip(hs, hs[1:])):
        s = 1.0 if i % 2 else -1.0
        parts.append(g.beam((x, s * at(h0), h0), (x, -s * at(h1), h1), 0.42 * q, 0.42 * q, up=(1, 0, 0)))
    parts.append(g.box(x - 0.6 * q, -0.55 * c.boom_w - 60.0, zs, 1.2 * q, 1.1 * c.boom_w + 120.0, 1.2 * q))
    K.put(a, Part("BOOM REST", K.one(*parts), YELLOW))
    slope = math.degrees(math.atan2(low_at(c, L, c.rest_at * c.boom_len + 100.0) - low_at(c, L, c.rest_at * c.boom_len), 100.0))
    cushion = g.common(g.box(x - 0.55 * q, -0.55 * c.boom_w, zs + 1.2 * q + 0.3, 1.1 * q, 1.1 * c.boom_w, 2 * pad),
                       g.xform(g.box(-2 * q, -c.boom_w, -3 * pad, 4 * q, 2 * c.boom_w, 3 * pad), g.T(x, 0, top) @ g.Rot(S.Y, -slope)))
    K.put(a, Part("BOOM REST RUBBER", cushion, K.RUBBER))
    b = Part("FLANGE BOLT", D.bolt_head(30.0), K.STEEL)
    for bx, by in bolts:
        K.put(a, b, g.T(bx, by, 30.3))


# ---------------------------------------------------------------------------------------------------------------------
# the column

def column(a: Asm, c, L, z) -> None:
    p, k, Rc, zr = L.pts, z.k, z.col_r, L.pts["zr"]
    px, pz = z.pin[0], z.pin[2]
    h = 130.0 * k
    ring = K.one(g.tube(1.06 * c.ped_r, 0.5 * Rc, h, (0, 0, zr + 0.5)), g.tube(1.0 * c.ped_r, 0.5 * Rc, h + 40.0 * k, (0, 0, zr + 0.5)))
    K.put(a, Part("SLEWING RING", ring, K.STEEL))
    bolt = Part("RING BOLT", D.bolt_head(26.0 * k), K.STEEL)
    for i in range(36):
        K.put(a, bolt, S.about_z(10.0 * i) @ g.T(1.032 * c.ped_r, 0, zr + h + 0.8))
    z0 = zr + h + 40.0 * k + 1.0
    zt = z.col_top
    b, fit = p["b"], L.cylinders[0]["fit"]
    e = S.eye(fit)
    # the machinery house behind, as wide as the column
    hx0, hx1, hw = -Rc - 0.95 * c.ped_r - 300.0, -0.35 * Rc, 0.80 * Rc
    hz0, hz1 = z0 + 0.10 * c.ped_r, zt - 0.05 * c.ped_r
    house = D.across(D.rounded([(hx0 + 0.12 * Rc, hz0), (hx1, hz0), (hx1, hz1), (hx0 + 0.25 * Rc, hz1), (hx0, hz1 - 0.25 * Rc), (hx0, hz0 + 0.12 * Rc)], 40.0),
                     -hw, hw)
    parts = [g.cyl(0.985 * c.ped_r, 40.0 * k, (0, 0, z0)), g.cyl(Rc, zt - z0, (0, 0, z0)), house]
    for y0 in (z.fork_y, -z.fork_y - z.cheek):             # the boom's fork
        prof = D.convex(D.ring(1.25 * z.foot_r, (px, pz)) + [(-0.80 * Rc, zt - 60.0), (0.72 * Rc, zt - 60.0)])
        parts.append(D.across(prof, y0, y0 + z.cheek))
        parts.append(g.cyl(0.85 * z.foot_r, z.cheek + 24.0, (px, y0 if y0 > 0 else y0 - 24.0, pz), S.Y))
    cuts = [S.bore((px, pz), z.pin_r + 0.5)]
    for sy in (-1.0, 1.0):                                 # the luffing cylinders' forks
        y = sy * p["cyl_y"]
        xr = 0.80 * Rc
        parts += S.fork((b[0], b[2]), [(xr, b[2] + 1.6 * e["r"]), (xr, max(b[2] - 1.9 * e["r"], z0 + 10.0))], y, e["gap"], e["t"], e["r"])
        cuts.append(S.bore((b[0], b[2]), e["pin"] / 2 + 0.5, e["w"], y))
    # hollows behind the louvres
    lw, lh = 0.36 * (hx1 - hx0), 0.42 * (hz1 - hz0)
    lx, lz = hx0 + 0.40 * (hx1 - hx0) - lw / 2, hz0 + 0.40 * (hz1 - hz0)
    cuts += [g.box(lx, hw - 70.0, lz, lw, 90.0, lh)]
    for x in (hx0 + 0.18 * (hx1 - hx0), hx0 + 0.62 * (hx1 - hx0)):                               # panel seams
        cuts += [g.box(x, y, hz0 + 60.0, 8.0, 20.0, hz1 - hz0 - 0.30 * Rc) for y in (hw - 6.0, -hw - 14.0)]
    zs = 0.5 * (hz0 + hz1)
    cuts += [g.box(hx0 - 14.0, y - 4.0, hz0 + 0.2 * Rc, 20.0, 8.0, hz1 - hz0 - 0.5 * Rc) for y in (-0.5 * hw, 0.5 * hw)]
    cuts += [g.box(hx0 - 14.0, -0.9 * hw, zs, 20.0, 1.8 * hw, 8.0)]
    K.put(a, Part("CRANE COLUMN", g.cut(K.one(*parts), *cuts), WHITE))
    frame = g.cut(g.box(lx + 1.0, hw - 69.0, lz + 1.0, lw - 2.0, 82.0, lh - 2.0), g.box(lx + 41.0, hw - 71.0, lz + 41.0, lw - 82.0, 100.0, lh - 82.0))
    ns = int((lh - 120.0) // 74.0)
    slats = [g.xform(g.box(lx + 40.5, -34.0, -4.0, lw - 81.0, 68.0, 8.0), g.T(0, hw - 28.0, lz + 78.0 + 74.0 * i) @ g.Rot((1, 0, 0), -38.0)) for i in range(ns)]
    K.put(a, Part("HOUSE LOUVRE", g.fuse(frame, *slats), GALV))
    # pins, with a hose each side that ends on the boom's axis
    K.put(a, D.pin(2 * z.pin_r, 2 * (z.fork_y + z.cheek + 24.0) + 1.1 * z.pin_r)[0], g.T(px, 0, pz))
    for sy in (-1.0, 1.0):
        S.eye_pin(a, (b[0], b[2]), sy * p["cyl_y"], fit)
    q = 14.0 + 8.0 * k
    ye = z.fork_y + z.cheek + 24.0 + 0.55 * z.pin_r + 5.0
    for i in range(2):
        x = -0.55 * Rc + 5.0 * q * i                       # (the hose behind goes to the upper connection)
        y0 = min(z.fork_y + z.cheek + 5.0 * q, math.sqrt((Rc - 3.0 * q) ** 2 - x * x))
        up = (0.5 - i) * 3.6 * q
        rise = pz + up - zt
        pts = [(x, y0, zt + 2.5), (x + 0.5 * q, y0 + 0.3 * q, zt + 7.0 * q), (x + 0.62 * (px - x), ye + (3.0 + i) * q, zt + 7.0 * q + 0.75 * (rise - 7.0 * q)),
               (px - 1.0 * q, ye + 5.5 * q, pz + up), (px, ye, pz + up)]
        for part in S.hose(pts, 1.5 * q):
            K.put(a, part)
    on_column(a, c, L, z, (hx0, hx1, hw, hz0, hz1), z0)


def on_column(a: Asm, c, L, z, house, z0: float) -> None:
    """The cab beside the column on its floor, the landing behind it with a rail, a ladder up to the column's top, the
    door and what stands on the house."""
    hx0, hx1, hw, hz0, hz1 = house
    Rc, zt, k = z.col_r, z.col_top, z.k
    cw, ch, cl = 1300.0, 2150.0, 1900.0
    floor = max(z0 + 50.0 * k + 155.0, zt - ch - 0.55 * c.ped_r)
    ins = max(Rc, hw) + 90.0                               # the cab's inner side
    yc = -(ins + cw / 2)
    cx = 0.10 * Rc
    # the floor: under the cab and back to the house's rear
    y1, y0 = -ins + 80.0, -(ins + cw + 60.0)
    xb = hx0 + 0.35 * (hx1 - hx0)
    t = 60.0
    parts = [g.box(xb, y0, floor - t, cx + cl + 80.0 - xb, y1 - y0, t)]
    for x in (xb + 150.0, -0.20 * Rc, 0.42 * Rc):
        inner = -hw + 40.0 if x < hx1 else -math.sqrt(max(Rc * Rc - x * x, 0.0)) + 60.0
        zl = max(floor - t - 0.22 * (y1 - y0) - 160.0, z0 + 50.0 * k)
        prof = [(inner, floor - t + 1.0), (y0 + 40.0, floor - t + 1.0), (y0 + 40.0, floor - t - 70.0), (inner, min(zl, floor - t - 80.0))]
        parts.append(g.polygon_prism(prof, 50.0, g.Frame((x - 25.0, 0, 0), (0, 1, 0), (1, 0, 0))))
    body = K.one(*parts)
    body = g.cut(body, g.cyl(Rc + 0.4, 4000.0, (0, 0, floor - 2000.0)), g.box(hx0 - 100.0, -hw - 0.4, hz0 - 500.0, hx1 - hx0 + 200.0, 2 * hw + 0.8, 9000.0))
    grid = [g.box(x, y0 + 90.0, floor - t - 5.0, 60.0, y1 - y0 - 330.0, t + 10.0) for x in np.arange(xb + 110.0, cx - 160.0, 105.0)
            if min(abs(x + 30.0 - q) for q in (xb + 150.0, -0.20 * Rc, 0.42 * Rc)) > 70.0]
    K.put(a, Part("CAB LANDING", K.largest(g.cut(body, *grid)), GALV))
    S.cab(a, cx, yc, floor + 0.3, -1.0)
    yr = y0 + 40.0
    for q in D.handrail([(cx - 60.0, yr, floor + 0.3), (xb + 40.0, yr, floor + 0.3), (xb + 40.0, y1 - 180.0, floor + 0.3)], every=1300.0, color=GALV):
        K.put(a, q)
    # the way up: a ladder on the house's side, its top over the house's roof
    lx = hx0 + 0.62 * (hx1 - hx0)
    if hz1 + 300.0 > floor + 1200.0:
        for q in D.ladder(hz1 - floor + 900.0, 420.0, color=GALV):
            K.put(a, q, g.T(lx, -hw - 151.0, floor + 0.5) @ S.about_z(-90.0))
    dw, dh = 700.0, min(1850.0, hz1 - 0.25 * Rc - floor - 60.0)
    dx = lx + 270.0 + dw / 2                               # a door beside it
    if dx + dw / 2 < -0.62 * Rc and dh > 1500.0 and floor > hz0 - 20.0:
        K.put(a, Part("HOUSE DOOR", K.one(D.across(D.round_rect(dw, dh, 80.0, (dx, floor + 30.0 + dh / 2)), -hw - 16.0, -hw - 0.3),
                                          *[g.cyl(17.0, 160.0, (dx - dw / 2, -hw - 17.5, floor + q * dh)) for q in (0.2, 0.75)]), YELLOW))
        zh = floor + 950.0
        K.put(a, Part("DOOR HANDLE", D._rod_chain([(dx + 270.0, -hw - 16.5, zh), (dx + 270.0, -hw - 76.0, zh), (dx + 270.0, -hw - 76.0, zh + 160.0), (dx + 270.0, -hw - 16.5, zh + 160.0)], 9.0), D.BLACK))
    # on the house: the oil cooler, a beacon, a hatch
    s = min(0.8 * hw, 1100.0)
    x_mid = hx0 + 0.25 * Rc + 140.0 + 0.5 * s
    for q in X.cooler(s):
        K.put(a, q, g.T(x_mid, 0.42 * hw, hz1 + 0.3))
    for q in D.beacon(170.0):
        K.put(a, q, g.T(hx0 + 0.25 * Rc + 160.0, -hw + 190.0, hz1 + 0.3))
    K.put(a, Part("HOUSE HATCH", K.one(D.across(D.rounded([(-0.30 * s, 0.0), (0.30 * s, 0.0), (0.27 * s, 80.0), (-0.27 * s, 80.0)], 18.0), -0.3 * s, 0.3 * s),
                                       D._rod_chain([(-90.0, 0, 75.0), (-90.0, 0, 140.0), (90.0, 0, 140.0), (90.0, 0, 75.0)], 12.0)), YELLOW),
          g.T(x_mid + 0.30 * s + 60.0, -0.38 * hw, hz1 + 0.3))
    # a rail along the house's roof edge at the back, low enough for the winch over it
    yk = hw - 50.0
    xr = hx0 + 0.25 * Rc + 60.0
    for q in D.handrail([(xr + 0.5 * Rc, yk, hz1 + 0.3), (xr, yk, hz1 + 0.3), (xr, -yk, hz1 + 0.3), (lx - 330.0, -yk, hz1 + 0.3)], height=1000.0, every=1300.0, color=GALV):
        K.put(a, q)


# ---------------------------------------------------------------------------------------------------------------------
# the boom

def box_line(c, L) -> tuple:
    """The main boom's side view: (top line, bottom line) as (along, over the pin line) points from the foot to its end."""
    p = L.pts
    top, low = p["top"], p["low"]
    full = 1.15 * c.boom_h
    if c.kind == "SC":
        end = p["box_end"] - p["pin"][0]
        e_low = p["e_low"]
        full_to = p["luff_s"] + 0.07 * c.boom_len
    else:
        end = c.boom_len - 1.18 * c.jib_h
        e_low = low
        full_to = end - 100.0
    return [(full, top), (end, top)], [(full, low), (full_to, low), (end, e_low)]


def low_at(c, L, s: float) -> float:
    b = box_line(c, L)[1]
    return float(np.interp(s, [q[0] for q in b], [q[1] for q in b]))


def box_boom(name, x0, z0, top, low, foot_r: float, w0: float, w1: float, s_taper: float, plate: float, ribs: list, extra=(), cuts=()):
    """A welded box: webs with flanges over them, stiffeners, a round foot at (x0, z0); ``w0`` wide to ``s_taper``, then tapering to
    ``w1`` at its end. ``extra`` pieces are welded on, ``cuts`` taken out. One solid."""
    end = top[-1][0]
    P = lambda q: (x0 + q[0], z0 + q[1])                                                           # noqa: E731
    ring = [q for q in D.ring(foot_r, (0.0, 0.0), 40)]
    outline = D.convex(ring + [top[0], low[0]])
    big = 4.0 * w0
    plan = lambda q: g.polygon_prism([(x0 - 2 * foot_r, -w0 / 2 + q), (x0 + s_taper, -w0 / 2 + q), (x0 + end, -w1 / 2 + q), (x0 + end, w1 / 2 - q),  # noqa: E731
                                      (x0 + s_taper, w0 / 2 - q), (x0 - 2 * foot_r, w0 / 2 - q)], 4 * big, g.T(0, 0, z0 - 2 * big))
    lip = 0.05 * w0
    foot = D.across([P(q) for q in outline], -w0 / 2, w0 / 2)
    span = [top[0], *top[1:], *reversed(low)]
    core = g.common(D.across([P(q) for q in span], -w0, w0), plan(lip))
    flanges = []
    for line, s in ((top, -1.0), (low, 1.0)):
        flanges.append(g.common(D.across([P(q) for q in line] + [P((q[0], q[1] + s * plate)) for q in reversed(line)], -w0, w0), plan(0.0)))
    st = []
    zt = lambda s: float(np.interp(s, [q[0] for q in top], [q[1] for q in top]))                   # noqa: E731
    zl = lambda s: float(np.interp(s, [q[0] for q in low], [q[1] for q in low]))                   # noqa: E731
    for s in ribs:
        st.append(g.common(g.box(x0 + s - 0.35 * plate, -w0, z0 + zl(s) + 0.5 * plate, 0.7 * plate, 2 * w0, zt(s) - zl(s) - plate), plan(0.25 * lip)))
    return g.cut(K.one(foot, core, *flanges, *st, *extra), *cuts)


def main_boom(a: Asm, c, L, z) -> None:
    p = L.pts
    x0, z0 = z.pin[0], z.pin[2]
    top, low = box_line(c, L)
    plate = 14.0 + 0.012 * c.boom_h
    end = top[-1][0]
    fit = L.cylinders[0]["fit"]
    e = S.eye(fit)
    q = p["q"]
    extra, cuts = [], [S.bore((x0, z0), z.pin_r + 0.5)]
    zlow = z0 + p["low"]
    pins = [((q[0], q[2]), p["cyl_y"], fit)]
    n = max(6, int(round(end / (1.6 * c.boom_h))))
    ribs = [top[0][0] + 100.0 + (end - top[0][0] - 200.0) * i / n for i in range(n + 1)]
    z.ribs = ribs
    w1 = c.boom_w
    if c.kind == "SC":
        gi, tp = S.head_half(z.spec)
        w1 = max(2 * (gi + tp), 0.52 * c.boom_w)
    else:
        kfit = L.cylinders[2]["fit"]
        pins.append(((p["kb"][0], p["kb"][2]), p["kn_y"], kfit))
    for (px, pz), y, f in pins:                            # the cylinders' forks under the boom
        ee = S.eye(f)
        left, right = (1.0, 1.6) if f is fit else (1.6, 0.9)      # slim on the side the cylinder comes from
        for sy in (-1.0, 1.0):
            extra += S.fork((px, pz), [(px - left * ee["r"], zlow + 0.5 * plate), (px + right * ee["r"], zlow + 0.5 * plate), (px - left * ee["r"], zlow - 25.0),
                                       (px + right * ee["r"], zlow - 25.0)], sy * y, ee["gap"], ee["t"], ee["r"])
            cuts.append(S.bore((px, pz), ee["pin"] / 2 + 0.5, ee["w"], sy * y))
    if c.kind == "SK":                                     # the fork the jib folds in
        kx, kz = p["knuckle"][0], p["knuckle"][2]
        rk = 0.27 * c.boom_h
        t = 0.05 * c.boom_w
        yk = c.boom_w / 2 - t
        xe = x0 + end
        for y0 in (yk, -c.boom_w / 2):
            prof = D.convex(D.ring(rk, (kx, kz)) + [(xe - 300.0, z0 + p["top"]), (xe - 300.0, zlow), (xe + 60.0, z0 + p["top"]), (xe + 60.0, zlow + 0.18 * c.boom_h)])
            extra.append(D.across(prof, y0, y0 + t))
            extra.append(g.cyl(0.75 * rk, t + 20.0, (kx, y0 if y0 > 0 else y0 - 20.0, kz), S.Y))
        z.kpin = 0.40 * rk
        cuts.append(S.bore((kx, kz), z.kpin + 0.5))
    body = box_boom("MAIN BOOM", x0, z0, top, low, z.foot_r, c.boom_w, w1, p["luff_s"] + 0.05 * c.boom_len, plate, ribs, extra, cuts)
    K.put(a, Part("CRANE BOOM", body, YELLOW))
    for (px, pz), y, f in pins:
        for sy in (-1.0, 1.0):
            S.eye_pin(a, (px, pz), sy * y, f)
    winch(a, c, L, z, plate)
    S.load_plate(a, f"SWL {c.rated:.0f} t", 1.05 * c.boom_h, 0.20 * c.boom_h, x0 + 0.5 * (ribs[2] + ribs[3]) if n > 3 else x0 + 0.5 * end,
                 z0 + p["top"] - 0.60 * c.boom_h, c.boom_w / 2 - 0.05 * c.boom_w + 0.3)
    sl = p["luff_s"] + 0.045 * c.boom_len if c.kind == "SC" else c.boom_len * 0.45
    for sy in (-1.0, 1.0):
        S.lamp(a, (x0 + sl, sy * 0.30 * c.boom_w, z0 + low_at(c, L, sl) - 0.3), tilt=50.0)
    if c.kind == "SC":
        head(a, c, L, z, x0, z0, end, w1)
        return
    kx, kz = p["knuckle"][0], p["knuckle"][2]
    pin = z.kpin
    K.put(a, D.pin(2 * pin, c.boom_w + 40.0 + 1.1 * pin)[0], g.T(kx, 0, kz))
    s = z.spec
    w = 0.82 * s.head_pitch
    K.put(a, Part("KNUCKLE SHEAVE", g.xform(H.sheave_shape(s.head_r, s.rope_d, w, pin + 0.5, 6, tip=s.head_r + 0.84 * s.rope_d), H.ABOUT_Y), K.STEEL),
          g.T(kx, 0, kz))
    jib = Asm("OUTER BOOM.ASM")
    K.put(a, jib)
    outer_boom(jib, c, L, z)


def winch(a: Asm, c, L, z, plate: float) -> None:
    """The hoist winch on its plate on the boom's foot, its drive's hoses to pipes along the boom."""
    from .ship_classes import WINCH_PLATE
    p, d = L.pts, z.spec.rope_d
    wx, wz, wr = p["winch"]
    layers = p["winch_layers"]
    rf = wr + (layers + 1.6) * d
    st = max(0.10 * rf, 12.0)
    half = p["winch_w"] / 2 + max(0.05 * rf, 0.8 * d) + 2.4 * st
    zt = z.pin[2] + p["top"]
    hb = max(half + 20.0, 0.40 * c.boom_w)
    base = [g.box(wx - 1.02 * rf, -hb, zt + 0.4, 2.04 * rf, 2 * hb, WINCH_PLATE - 0.8)]
    if hb > c.boom_w / 2:                                  # wider than the boom: brackets down its webs
        for sy in (-1.0, 1.0):
            yw = c.boom_w / 2 + 0.4
            prof = [(sy * yw, zt + 1.0), (sy * hb, zt + 1.0), (sy * hb, zt - 40.0), (sy * yw, zt - 0.8 * (hb - yw) - 60.0)]
            base += [g.polygon_prism(prof, 30.0, g.Frame((wx + q * rf - 15.0, 0, 0), (0, 1, 0), (1, 0, 0))) for q in (-0.8, 0.0, 0.8)]
    K.put(a, Part("WINCH BASE", K.one(*base), DARK))
    for q in D.winch(wr, p["winch_w"], d, layers, color=DARK):
        K.put(a, q, g.T(wx, 0, wz))
    # hoses from the motor to the pipes along the boom's web
    y1 = p["winch_w"] / 2 + max(0.05 * rf, 0.8 * d) + 0.25 * st + 1.5 * st
    gr = 0.62 * rf
    r = 12.0 + 0.004 * c.boom_h
    yb = c.boom_w / 2 + 2.4 * r
    for i, sx in enumerate((-1.0, 1.0)):
        s0 = np.array([wx + sx * 0.24 * gr, y1 + 1.05 * rf, wz + 0.46 * gr + 0.6])
        zp = zt - 0.16 * c.boom_h - i * 5.0 * r
        xe = wx + (1.30 + 0.12 * i) * rf
        lane = s0[1] + 0.16 * rf + (9.0 - 5.0 * i) * r         # past the motor's end, one hose outside the other
        up = s0[2] + (13.0 - 6.0 * i) * r
        s0[2] += 3.0
        pts = [s0, (s0[0], s0[1], up), (s0[0], lane, up), (s0[0], lane, zp), (xe - 12.0 * r, lane, zp), (xe - 12.0 * r, yb, zp), (xe, yb, zp)]
        for q in S.hose(pts, 2.0 * r):
            K.put(a, q)
        x1 = z.pin[0] + (p["luff_s"] if c.kind == "SC" else 0.40 * c.boom_len)
        K.put(a, Part("HYDRAULIC PIPE", g.rod((xe + 9.0, yb, zp), (x1, yb, zp), r), GALV))
    n = 4
    for i in range(n):
        x = wx + 1.75 * rf + (x1 - wx - 1.95 * rf) * i / (n - 1)
        x += next((sg * (45.0 + plate) for r0 in z.ribs for sg in (1.0,) if abs(z.pin[0] + r0 - x) < 40.0 + plate), 0.0)    # beside a stiffener
        block = g.cut(g.box(x - 30.0, c.boom_w / 2 - 0.05 * c.boom_w + 0.3, zt - 0.16 * c.boom_h - 8.0 * r, 60.0, 0.05 * c.boom_w + 4.4 * r, 11.0 * r),
                      *[g.cyl(r + 0.4, 100.0, (x - 50.0, yb, zt - 0.16 * c.boom_h - j * 5.0 * r), (1, 0, 0)) for j in range(2)])
        K.put(a, Part("PIPE BRACKET", block, GALV))


def outer_boom(a: Asm, c, L, z) -> None:
    p, s = L.pts, z.spec
    kx, kz = p["knuckle"][0], p["knuckle"][2]
    end = p["box_end"] - kx
    top = p["top"]
    low = top - c.jib_h
    fit = L.cylinders[2]["fit"]
    e = S.eye(fit)
    q = p["kq"]
    sq = q[0] - kx
    lines = ([(1.05 * c.jib_h, top), (end, top)], [(1.05 * c.jib_h, low), (sq + 2.4 * e["r"], low), (end, p["e_low"])])
    gi, tp = S.head_half(s)
    w1 = max(2 * (gi + tp), 0.6 * c.jib_w)
    plate = 14.0 + 0.012 * c.jib_h
    extra = []
    cuts = [S.bore((kx, kz), z.kpin + 0.5)]
    for sy in (-1.0, 1.0):
        extra += S.fork((q[0], q[2]), [(kx + sq - 1.0 * e["r"], kz + low + 0.5 * plate), (kx + sq + 2.0 * e["r"], kz + low + 0.5 * plate),
                                       (kx + sq - 1.0 * e["r"], kz + low - 20.0), (kx + sq + 2.0 * e["r"], kz + low - 20.0)], sy * p["kn_y"], e["gap"], e["t"], e["r"])
        cuts.append(S.bore((q[0], q[2]), e["pin"] / 2 + 0.5, e["w"], sy * p["kn_y"]))
    slot = 0.5 * s.head_pitch + 12.0
    r = s.head_r + 1.6 * s.rope_d
    cuts.append(g.fuse(g.cyl(r, 2 * slot, (kx, -slot, kz), S.Y), g.box(kx - 3 * r, -slot, kz - r, 3 * r, 2 * slot, 2 * r)))
    n = 7
    ribs = [lines[0][0][0] + 80.0 + (end - lines[0][0][0] - 200.0) * i / n for i in range(n + 1)]
    body = box_boom("OUTER BOOM", kx, kz, *lines, 0.24 * c.boom_h, c.jib_w, w1, sq + 3.0 * e["r"], plate, ribs, extra, cuts)
    K.put(a, Part("CRANE JIB", body, YELLOW))
    for sy in (-1.0, 1.0):
        S.eye_pin(a, (q[0], q[2]), sy * p["kn_y"], fit)
        S.lamp(a, (kx + 0.55 * end, sy * 0.20 * c.jib_w, kz + float(np.interp(0.55 * end, [v[0] for v in lines[1]], [v[1] for v in lines[1]])) - 24.0), tilt=50.0)
    head(a, c, L, z, kx, kz, end, w1)


def head(a: Asm, c, L, z, x0: float, z0: float, end: float, w: float) -> None:
    """The head: a plate on the box's end, two cheeks round the sheaves' pin, a guard bar, the lead's roller, lamps, the red lamp and the
    wind meter; the hook with its rope hangs in its own swing."""
    p, s = L.pts, z.spec
    d, R = s.rope_d, s.head_r
    xs, _y, zs = p["sheave"]
    rs = R + 0.84 * d
    gi, tp = S.head_half(s)
    gi = max(gi, w / 2 - tp)
    half = gi + tp
    xb, zt, zu = x0 + end, z0 + p["e_top"], z0 + p["e_low"]
    pl = p["plate"]
    h = zt - zu
    back = g.box(xb + 0.4, -half, zu, pl, 2 * half, h)
    pin_r = max(1.4 * d, 0.16 * R)                         # the rope's fixed end hangs on it (``hooks.fixed_point``)
    far = rs + 1.2 * d + 30.0
    tie = (xs + far * math.cos(math.radians(30)), zs + far * math.sin(math.radians(30)))
    rt = max(12.0, 0.06 * R)
    xe = xb + 0.4 + pl
    prof = D.convex([(xe - 1.0, zu + 0.02 * h), (xe - 1.0, zu + 0.80 * h)] + D.ring(0.62 * rs, (xs, zs)) + D.ring(2.0 * rt, tie, 12))
    cheeks = [D.across(prof, y, y + tp) for y in (gi, -gi - tp)]
    cheeks += [g.cyl(1.9 * pin_r, 16.0, (xs, y, zs), S.Y) for y in (half - 1.0, -half - 15.0)]
    bar = g.cyl(rt, 2 * half - 4.0, (tie[0], -half + 2.0, tie[1]), S.Y)
    K.put(a, Part("BOOM HEAD", g.cut(K.one(back, *cheeks, bar), S.bore((xs, zs), pin_r + 0.5)), YELLOW))
    K.guide_rollers(a, p, p["head_joint"], d, lambda q: [(xe - 0.6, q["at"][1] - 0.55 * h), (xe - 0.6, min(q["at"][1], zt - 20.0))], s.ropes)
    K.put(a, D.pin(2 * pin_r, 2 * half + 32.0 + 1.1 * pin_r)[0], g.T(xs, 0, zs))
    S.sheaves(a, s, (xs, 0.0, zs), pin_r)
    ym = min(half - 60.0, w / 2 - 60.0)
    for i, (parts, y) in enumerate(((X.wind_meter(), -ym), (D.beacon(140.0, (0.75, 0.05, 0.04)), ym))):
        for q in parts:
            K.put(a, q, g.T(xb - 420.0, y, zt + 0.3))
    for q in X.camera():
        K.put(a, q, g.T(xb - 260.0, 0.0, z0 + _low(c, L, end - 260.0) - 6.0) @ g.Rot((1, 0, 0), 180.0))
    for sy in (-1.0, 1.0):
        S.lamp(a, (xb - 700.0, sy * 0.3 * w, z0 + _low(c, L, end - 700.0) - (12.0 if c.kind == "SK" else 1.0)), tilt=70.0, size=min(200.0, 0.5 * w))
    K.hook_tree(a, p["sheave"], p["head_sheave_r"], p["d0"], c.block_h, d / 2, s, swings=2 if c.kind == "SK" else 1, fixed_end=True)


def _low(c, L, s: float) -> float:
    """The underside of the box that carries the head, ``s`` along it."""
    if c.kind == "SC":
        return low_at(c, L, s)
    p = L.pts
    low = p["top"] - c.jib_h
    s1 = p["kq"][0] - p["knuckle"][0] + 2.4 * S.eye(L.cylinders[2]["fit"])["r"]
    return float(np.interp(s, [s1, p["box_end"] - p["knuckle"][0]], [low, p["e_low"]]))
