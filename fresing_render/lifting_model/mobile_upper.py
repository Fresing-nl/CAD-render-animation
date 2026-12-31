"""The mobile crane's upper works and boom in detail (task 0807b): turntable, frame, platform, crane cab, engine house,
tank, hoist winch, counterweight plates, luffing cylinder, the telescopic boom with its slide blocks and the boom head.

As ``mobile_carrier``: the model's coordinates (mm, CAD pose), every size from the crane's own numbers. The app draws the
reeved rope, the head sheaves' discs, the winch's drum and its rope itself (``blender/lifting_rope.py``): the shapes here
leave them their room, and the CAD's own sheaves and drum are a hair smaller, so the drawn ones cover them."""

from __future__ import annotations

import math

import numpy as np

from ..demo_model import geom as g
from ..demo_model.geom import Asm, Part
from . import common as K
from . import details as D
from . import hooks as H
from . import stowed as S
from .mobile_carrier import Look, _louvred, both_sides, outside, rbox, soft_box

LUG_T = 60.0
FOLDS = 4                                           # flats in each lower corner of the boom


def lug_y(c) -> float:
    return c.boom_w / 2 + 40.0


def frame_w(c) -> float:
    """Half the upper frame's width."""
    return lug_y(c) + 110.0


# ---------------------------------------------------------------------------------------------------------------------
# frame, lugs, cab, houses

def frame(sup: Asm, c, L, light: bool) -> dict:
    p = L.pts
    tt, deck, W, xp, zp = p["turn_top"], p["deck"], c.width, p["xp"], p["zp"]
    ring = 0.31 * W
    z0 = deck + 80.0
    prof = [(0, z0), (ring, z0), (ring, z0 + 46.0), (0.90 * ring, z0 + 46.0), (0.86 * ring, tt), (0, tt)]
    K.put(sup, Part("TURNTABLE", g.revolve(prof) if not light else g.cyl(ring, tt - z0, (0, 0, z0)), K.BOOM_YELLOW))
    cyl = L.cylinders[0]
    bpin = np.array(cyl["barrel_pin"]["point"])
    rb, rr = cyl["fit"]["barrel_r"], cyl["fit"]["rod_r"]
    ft = tt + 300.0
    ly, fw = lug_y(c), frame_w(c)
    pin_r = 0.09 * c.boom_h
    x0, x1 = -c.cw_x + 300.0, bpin[0] + 2.2 * rb
    foot = 1.4 * pin_r + 200.0                                    # half a pivot lug's foot
    wx, wz, wr = p["winch"]
    body = g.box(x0, -fw, tt, x1 - x0, 2 * fw, ft - tt)
    # a well for the hoist winch: the rope's upper layers reach under the frame's top
    ra = p["winch_full"] + 30.0
    a, b = max(x0 + 60.0, wx - ra), min(wx + ra, xp - foot - 15.0)
    tools = [g.box(a, -(ly + 25.0), tt + 40.0, b - a, 2 * (ly + 25.0), 400.0)] if b - a > 100.0 else []
    if not light:
        # light side plates: a recess with a rib, along each side; the nose sloping down
        d = 26.0
        xs = [(x0 + 60.0, xp - foot - 40.0), (xp - foot + 20.0, x1 - 140.0)]
        for y in (-fw - 1, fw - d):
            tools += [g.box(u, y, tt + 70.0, v - u, d + 1, 170.0) for u, v in xs if v - u > 150.0]
        tools.append(D.across([(x1 - 0.0, tt - 1), (x1 + 50, tt - 1), (x1 + 50, tt + 190.0), (x1, tt + 190.0), (x1 - 170.0, tt - 1)], -fw - 5, fw + 5))
    K.put(sup, Part("UPPER FRAME", K.largest(g.cut(body, *tools)), K.BOOM_YELLOW))
    # the boom's pivot lugs and their pin
    for sy in (-1, 1):
        y0 = ly if sy > 0 else -ly - LUG_T
        w = 2.12 * pin_r
        plate = D.across([(xp - foot, ft), (xp + foot, ft), (xp + w, zp), (xp - w, zp)], y0, y0 + LUG_T)
        lug = g.fuse(plate, g.cyl(2.2 * pin_r, LUG_T, (xp, y0, zp), (0, 1, 0)))
        if not light:                                              # a boss round the pin, a rib down the outer face
            yb = ly + LUG_T - 1 if sy > 0 else -ly - LUG_T - 15.0
            lug = g.fuse(lug, g.cyl(1.6 * pin_r, 16.0, (xp, yb, zp), (0, 1, 0)),
                         D.across([(xp - 25, ft), (xp + 25, ft), (xp + 25, zp - 1.5 * pin_r), (xp - 25, zp - 1.5 * pin_r)],
                                  yb if sy > 0 else -ly - LUG_T - 40.0, yb + 41.0 if sy > 0 else -ly - LUG_T + 1.0))
        K.put(sup, Part("BOOM PIVOT LUG", g.cut(lug, g.cyl(pin_r + 1.0, LUG_T + 100, (xp, y0 - 50, zp), (0, 1, 0))), K.BOOM_YELLOW))
    if light:
        K.put(sup, Part("LUFF PIN", K.pin_across((xp, 0, zp), pin_r, ly + LUG_T + 40.0), K.STEEL))
    else:
        h = ly + LUG_T + 15.0
        k = 0.12 * pin_r
        pin = g.revolve([(0, -h - 25), (pin_r - k, -h - 25), (pin_r, -h - 25 + k), (pin_r, h + 25 - k), (pin_r - k, h + 25), (0, h + 25)],
                        (xp, 0, zp), (0, 1, 0))
        keep = [g.box(xp - 1.3 * pin_r, y, zp + 0.55 * pin_r, 2.6 * pin_r, 14.0, 0.6 * pin_r) for y in (h + 10.0, -h - 24.0)]
        K.put(sup, Part("LUFF PIN", K.one(pin, *keep), K.STEEL))
    # the luffing cylinder's lugs on the frame
    e = eye(rr)
    for shp in K.lug_pair(bpin, (0, 0, -1), e["w"] + 10.0, 40.0, e["lug"], bpin[2] - ft, e["pin"] + 1.0):
        K.put(sup, Part("LUFF CYLINDER LUG", shp, K.BOOM_YELLOW))
    half = e["w"] / 2 + 5.0 + 40.0
    K.put(sup, Part("CYLINDER PIN", _pin(bpin, e["pin"], half + 14.0, light), K.STEEL))
    # where the winch stands: beside the drum's drawn flanges, on a small crane outside the boom's lugs
    side = ly + 28.0
    end = xp - foot - 5.0
    if wx + 0.45 * wr + 40.0 > end:
        side, end = ly + LUG_T + 45.0, None
    return {"ft": ft, "x0": x0, "x1": x1, "foot": foot, "pin_r": pin_r, "winch_y": side, "winch_end": end}


def _pin(at, r: float, half: float, light: bool):
    if light:
        return K.pin_across(at, r, half)
    k = 0.15 * r
    return g.revolve([(0, -half), (r - k, -half), (r, -half + k), (r, half - k), (r - k, half), (0, half)], tuple(at), (0, 1, 0))


def eye(rr: float) -> dict:
    """The luffing cylinder's eyes: pin radius, eye radius and width, the lugs' radius (``rr``: the rod's radius)."""
    return {"pin": 0.55 * rr, "ro": 1.10 * rr, "w": 1.6 * rr, "lug": 1.25 * rr}


def houses(sup: Asm, c, L, f: dict, lk: Look, light: bool) -> None:
    """The platform round the frame, the crane cab on the right (-y), engine house on the left, the tank."""
    p = L.pts
    W, tt, xp = c.width, p["turn_top"], p["xp"]
    fw = frame_w(c)
    cw_front = -c.cw_x + 0.5 * (0.45 * c.cw_x + 600.0)
    wx, _wz, wr = p["winch"]
    # the cab: 1.75 m long beside the boom's foot; wide booms push it out over the carrier's side
    cy1 = -(fw + 18.0)
    cw = min(max(W / 2 + cy1, 700.0), 950.0)
    cx0 = xp + 330.0
    clen, ch = (1750.0, 1800.0, 1850.0, 1900.0)[lk.size], 1850.0
    z_pl = tt + 30.0
    y_right = min(cy1 - cw, -W / 2 + 10.0) if cw > W / 2 + cy1 - 30.0 else -W / 2 + 10.0
    x_a, x_b = cw_front + 30.0, cx0 + clen + 130.0
    y_left = max(W / 2 - 10.0, fw + 420.0)
    # two halves: they lie on both sides of the frame
    for y0, y1 in ((y_right, -fw - 2.0), (fw + 2.0, y_left)):
        pl = g.box(x_a, y0, z_pl, x_b - x_a, y1 - y0, 45.0)
        if not light:
            pl = rbox(x_a, x_b, y0, y1, z_pl, z_pl + 45.0, 60.0)
            ribs = [g.box(x_a + 60 + k * (x_b - x_a - 180) / 4, y0 + 30, z_pl - 0.0, 60, y1 - y0 - 60, 10) for k in range(5)]
            pl = g.fuse(pl, *ribs)
        K.put(sup, Part("UPPER PLATFORM", pl, K.CARRIER_GREY))
    z = z_pl + 45.0
    parts = D.cab(clen, cw - 12.0, ch, door=-1.0, light=light)
    M = g.T(cx0, cy1 - cw / 2, z + 8.0)
    for q in parts:
        K.put(sup, q, M)
    feet = g.box(cx0 + 120, cy1 - cw + 60, z, clen - 480, cw - 120, 8.0)
    K.put(sup, Part("CAB MOUNT", feet, D.BLACK))
    if not light:
        lamp = D.work_lamp(120.0)
        for y in ((-0.30, 0.30) if lk.size < 2 else (-0.34, 0.34)):      # beside the roof window
            for q in lamp:
                K.put(sup, q, M @ g.T(0.78 * clen, y * cw, ch))
    # the tank behind the cab
    tz = z + (620.0, 760.0, 880.0, 900.0)[lk.size]
    tx0, tx1 = max(x_a + 40.0, wx + 0.2 * wr), cx0 - 60.0
    if tx1 - tx0 > 260.0:
        ty0, ty1 = max(y_right + 30.0, -fw - 850.0), -max(fw + 60.0, f["winch_y"] + 95.0)
        s = soft_box(tx0, tx1, ty0, ty1, z, tz, 45.0, light)
        s = g.cut(s, g.box(tx0 + 10, ty0 + 10, z - 1, tx1 - tx0 - 20, ty1 - ty0 - 20, tz - z - 30))
        if not light:
            s = g.fuse(s, g.cyl(55.0, 40.0, (tx0 + 110, 0.5 * (ty0 + ty1), tz - 1)), g.cyl(30.0, 90.0, (tx1 - 110, 0.5 * (ty0 + ty1), tz - 1)))
        K.put(sup, Part("HYDRAULIC TANK", s, K.CARRIER_GREY))
    # the engine house on the left, lower than the boom
    ex0, ex1 = max(tx0, wx + 0.5 * wr), min(xp + (1500.0, 1700.0, 2100.0, 2300.0)[lk.size], x_b - 60.0)
    ey0, ey1 = fw + 60.0, y_left - 20.0
    ez = min(z + (820.0, 950.0, 1100.0, 1150.0)[lk.size], p["zp"] - c.boom_h / 2 - 160.0)
    if ex1 - ex0 > 500.0 and ez - z > 300.0:
        s = soft_box(ex0, ex1, ey0, ey1, z, ez, 70.0, light)
        _louvred(sup, s, ex0, ex1, ey0, ey1, z, ez, light, sides=(1.0,), color=K.BOOM_YELLOW)
        if not light:
            xe, ye = ex0 + 170.0, 0.5 * (ey0 + ey1)
            pipe = g.fuse(g.cyl(70.0, 260.0, (xe, ye, ez + 0.5)), g.cyl(38.0, 380.0, (xe, ye, ez + 0.5)),
                          g.sphere(40.0, (xe, ye, ez + 380.5)), g.cyl(38.0, 110.0, (xe, ye, ez + 380.5), (-1, 0, 0)))
            K.put(sup, Part("EXHAUST PIPE", pipe, K.STEEL))
        if not light and x_b - ex1 > 300.0:                         # a fire extinguisher on the engine house's front
            for q, m in S.extinguisher():
                K.put(sup, Part(q.name, g.xform(q.shape, g.Rot((0, 0, 1), -90.0) @ m), q.color), g.T(ex1 + 0.4, ey0 + 0.35 * (ey1 - ey0), z + 90.0))
    if light:
        return
    # aerials at the cab's rear corner, on the side away from the boom
    for k, h in enumerate((640.0, 420.0)):
        S.put(sup, S.aerial(h), cx0 + 130.0 + 90.0 * k, cy1 - cw + 100.0, z + 8.0 + ch + 0.3)
    # a rail at the platform's front, where the driver steps up
    if lk.size > 0:
        for q in D.handrail([(ex1 + 90.0, ey1 - 10.0, z), (x_b - 40.0, ey1 - 10.0, z)], height=950.0) if x_b - ex1 > 420.0 else []:
            K.put(sup, q)


def winch(sup: Asm, c, L, f: dict, light: bool) -> None:
    """The hoist winch: stands outside the drawn drum's flanges, the drum just inside the drawn one, a motor."""
    p = L.pts
    wx, wz, wr = p["winch"]
    ft, ly = f["ft"], lug_y(c)
    d = H.spec_of(c).rope_d
    half = c.boom_w / 2 + 10.0
    drum = [g.cyl(wr - 3.0, 2 * ly - 4.0, (wx, -ly + 2.0, wz), (0, 1, 0))]
    drum += [g.cyl(wr + 0.8 * d, ly - 2.0 - half - 3.0, (wx, y, wz), (0, 1, 0)) for y in (half + 3.0, -ly + 2.0)]
    K.put(sup, Part("HOIST WINCH DRUM", g.fuse(*drum), K.STEEL))
    x0, x1 = max(wx - wr - 80.0, -c.cw_x + 0.5 * (0.45 * c.cw_x + 600.0) + 8.0), wx + wr + 80.0
    a = f["winch_y"]
    if f["winch_end"] is not None:
        x1 = min(x1, f["winch_end"])
    for sy in (-1, 1):
        y0, y1 = sorted((sy * a, sy * (a + 55.0)))
        zt = wz + 0.55 * wr
        if light:
            s = g.box(x0, y0, ft, x1 - x0, y1 - y0, zt - ft)
        else:
            u = 0.45 * wr
            q = [(x0, ft), (x1, ft), (x1, ft + 70.0), (min(wx + u, x1), zt), (max(wx - u, x0), zt), (x0, ft + 70.0)]
            s = g.fuse(D.across(D.rounded(q, [5, 5, 30, 60, 60, 30]), y0, y1), g.cyl(0.42 * wr, 80.0, (wx, y0 if sy > 0 else y1 - 80.0, wz), (0, 1, 0)))
        K.put(sup, Part("WINCH STAND", s, K.BOOM_YELLOW))
    if not light:
        y0 = a + 80.5
        n = min(0.7 * wr, 260.0)
        m = g.fuse(g.cyl(0.34 * wr, 0.45 * n, (wx, y0, wz), (0, 1, 0)), g.cyl(0.22 * wr, n, (wx, y0, wz), (0, 1, 0)),
                   g.box(wx - 0.2 * wr, y0 + 0.55 * n, wz, 0.4 * wr, 0.3 * n, 0.32 * wr),
                   *[g.xform(D.bolt_head(0.07 * wr, True), g.Rot((0, 1, 0), 45.0 * k, (wx, 0, wz)) @ g.Frame((wx, y0 + 0.45 * n - 1, wz + 0.28 * wr), (1, 0, 0), (0, 1, 0)))
                     for k in range(8)])
        K.put(sup, Part("HOIST WINCH DRIVE", m, K.COUNTERWEIGHT))


def counterweight(sup: Asm, c, L, f: dict, lk: Look, light: bool) -> None:
    """The counterweight as plates one on the other (big cranes: two stacks on the base plate); the block's outside
    sizes stay those of ``cw_box``."""
    p = L.pts
    cwa = Asm("COUNTERWEIGHT.ASM")
    K.put(sup, cwa)
    ln = 0.45 * c.cw_x + 600.0
    w = c.width - 300.0
    h = max(250.0, max(c.counterweights) / 7.85e-9 / (w * ln))
    x0, x1 = -c.cw_x - ln / 2, -c.cw_x + ln / 2
    p["cw_box"] = (x0, x1, h)
    n = max(1, min(lk.slabs, int(h // 105.0)))
    base = h / n if n < 3 else 1.25 * h / n
    hs = [base] + [(h - base) / (n - 1)] * (n - 1) if n > 1 else [h]
    z = f["ft"] + 1.0
    made = {}

    def slab(i, t, y0, y1):
        """One plate, its corners cut, standing on a pad a little smaller (the shadow line between the plates)."""
        k = 0.10 * (y1 - y0)
        r = 60.0
        if light:
            return g.box(x0, y0, 0, ln, y1 - y0, t)
        cut = [(x0 + k, y0), (x1, y0), (x1, y1), (x0 + k, y1), (x0, y1 - k), (x0, y0 + k)]
        lower = g.prism(D.rounded(D.inset(cut, 12.0), r), 9.0)
        s = g.fuse(lower, g.prism(D.rounded(cut, r), t - 8.0, g.T(0, 0, 8.0)))
        # pockets for the lifting eyes in its sides
        for sy, y in ((-1, y0), (1, y1)):
            if t > 130.0:
                a = y - 60.0 if sy > 0 else y - 1.0
                s = g.cut(s, *[g.box(x0 + u * ln - 70.0, a, 0.30 * t, 140.0, 61.0, 0.42 * t) for u in (0.32, 0.74)])
        return s
    for i, t in enumerate(hs):
        whole = i == 0 or not lk.split
        spans = [(-w / 2, w / 2)] if whole else [(-w / 2, -0.09 * w), (0.09 * w, w / 2)]
        inset = 0.0 if whole else 25.0
        for y0, y1 in spans:
            key = (round(t, 3), whole, y0 > 0)
            if key not in made:
                a, b = (y0 + inset, y1) if y0 < 0 and not whole else (y0, y1 - inset) if not whole else (y0, y1)
                made[key] = Part("COUNTERWEIGHT", slab(i, t, a, b), K.COUNTERWEIGHT)
            K.put(cwa, made[key], g.T(0, 0, z))
        z += t
    if light:
        return
    top = z
    # what holds the plates: two posts through the gap, or lifting eyes on the top plate
    if lk.split and n > 1:
        zb = f["ft"] + 1.0 + hs[0]
        for x in (-c.cw_x - 0.28 * ln, -c.cw_x + 0.28 * ln):
            post = g.fuse(g.cyl(0.045 * w, top - zb - 60.0, (x, 0, zb)), g.cyl(0.028 * w, top - zb + 40.0, (x, 0, zb)))
            K.put(cwa, Part("COUNTERWEIGHT CYLINDER", post, K.STEEL))
    else:
        ring = g.fuse(g.cut(D.across(D.hull((0, 55.0), 42.0, (0, 0), 55.0), -14.0, 14.0), g.cyl(24.0, 60.0, (0, -30.0, 55.0), (0, 1, 0)),
                            g.box(-200, -200, -200, 400, 400, 200.0)))
        eye_ = Part("LIFTING EYE", ring, K.STEEL)
        for sx in (-0.3, 0.3):
            for sy in (-0.36, 0.36):
                K.put(cwa, eye_, g.T(-c.cw_x + sx * ln, sy * w, top))
    # stripes across the lower plate's rear corners
    t = hs[0]
    ws, hh = 0.24 * w, min(t - 60.0, 260.0)
    if hh > 70.0:
        for sy in (-1, 1):
            m = g.Frame((x0, sy * 0.25 * w, f["ft"] + 1.0 + 8.0 + 0.5 * (t - 8.0 - hh)), (0, -1, 0), (-1, 0, 0)) @ g.T(-ws / 2, 0, 0)
            K.put(cwa, Part("COUNTERWEIGHT WARNING PLATE", g.xform(g.box(0, 0, 0, ws, hh, 3.0), m), D.YELLOW))
            K.put(cwa, Part("WARNING LABEL", g.xform(D.stripe_box(ws, hh, 2.0, 0.8 * hh, lean=sy), m @ g.T(0, 0, 3.0)), D.BLACK))


# ---------------------------------------------------------------------------------------------------------------------
# the luffing cylinder

def cylinder(root: Asm, L, light: bool) -> None:
    """Barrel and rod, each one solid with its eye; lengths from ``classes.fit_cylinder``."""
    cy = L.cylinders[0]
    fit = cy["fit"]
    b, r = (np.asarray(cy[k]["point"], float) for k in ("barrel_pin", "rod_pin"))
    d = K.unit(r - b)
    rb, rr = fit["barrel_r"], fit["rod_r"]
    e = eye(rr)
    ln = fit["barrel_len"]
    A = np.eye(4)                                                    # x along the cylinder, y across, z up
    A[:3, 0], A[:3, 1], A[:3, 2], A[:3, 3] = d, (0, 1, 0), np.cross(d, (0, 1, 0)), b
    neck = 1.55 * rr
    gl = min(0.8 * rb, 0.12 * ln)
    bore = rr + 0.04 * rr + 2.0
    h0 = max(neck + 0.15 * rb, fit["dmin"] - fit["rod_len"] - 2.0 * rr)
    ring = lambda ro: g.cyl(ro, e["w"], (0, -e["w"] / 2, 0), (0, 1, 0))           # noqa: E731
    if light:
        s = g.fuse(ring(e["ro"]), g.box(0, -e["w"] / 2, -0.9 * rr, neck + 5, e["w"], 1.8 * rr), g.cyl(rb, ln - neck, (neck, 0, 0), (1, 0, 0)))
    else:
        tube = g.revolve([(0, neck), (0.84 * rb, neck), (rb, neck + 0.16 * rb), (rb, ln - gl), (0, ln - gl)], (0, 0, 0), (1, 0, 0))
        pipe = [g.cyl(14.0, ln - gl - neck - 1.1 * rb, (neck + 0.55 * rb, y, 0.55 * rb + 0.62 * rb), (1, 0, 0)) for y in (-0.22 * rb,)]
        ports = [g.box(x, -0.42 * rb, 0.6 * rb, 0.42 * rb, 0.84 * rb, 0.75 * rb) for x in (neck + 0.30 * rb, ln - gl - 0.75 * rb)]
        s = K.one(ring(e["ro"]), g.box(0, -e["w"] / 2, -0.92 * rr, neck + 0.2 * rb, e["w"], 1.84 * rr), tube, *pipe, *ports,
                  g.xform(D.cylinder_gland(2 * rb, 2 * rr, gl), g.T(ln - gl, 0, 0)))
    s = g.cut(s, g.cyl(bore, ln - h0 + 10.0, (h0, 0, 0), (1, 0, 0)), g.cyl(e["pin"] + 0.5, 2 * e["w"], (0, -e["w"], 0), (0, 1, 0)))
    K.put(root, Part("LUFF CYLINDER BARREL", g.xform(s, A), K.BOOM_YELLOW))
    # the rod: its eye at the origin, the rod towards -x
    A2 = A.copy()
    A2[:3, 3] = r
    rl = fit["rod_len"]
    rod = g.fuse(ring(e["ro"]), g.cyl(rr, rl - 0.5 * rr, (-rl, 0, 0), (1, 0, 0)))
    rod = g.cut(rod, *[g.box(-1.15 * rr, y, -2 * rr, 3 * rr, 2 * rr, 4 * rr) for y in (e["w"] / 2, -e["w"] / 2 - 2 * rr)],
                g.cyl(e["pin"] + 0.5, 2 * e["w"], (0, -e["w"], 0), (0, 1, 0)))
    K.put(root, Part("LUFF CYLINDER ROD", g.xform(rod, A2), K.CHROME))


# ---------------------------------------------------------------------------------------------------------------------
# the boom

def section_profile(w: float, h: float, r: float, rt: float) -> list:
    """A boom section's outline (y, z) round its middle, folded from plate as real booms are: the lower corners (radius r)
    in ``FOLDS`` flats, the upper ones (rt) in one. Flats, not arcs: a round corner 10 m long is hundreds of slivers, and
    the clash check compares every section with every other one at every moment (4 x as long with arcs)."""
    out = []
    for sy, sz, q, n in ((-1, -1, r, FOLDS), (1, -1, r, FOLDS), (1, 1, rt, 1), (-1, 1, rt, 1)):
        cy, cz = sy * (w / 2 - q), sz * (h / 2 - q)
        turn = [90.0 * k / n for k in range(n + 1)]                 # 0: the side's wall, 90: the bottom or top
        if (sy < 0) == (sz > 0):
            turn.reverse()
        # upright side first or last, so that the outline runs one way round
        out += [(cy + sy * q * math.cos(math.radians(a)), cz + sz * q * math.sin(math.radians(a))) for a in turn]
    return out


class Boom:
    """The nested sections' sizes: outside w, h, lower radius; every section ``q`` = wall + gap smaller all round."""

    def __init__(self, c, L, lk: Look):
        self.c = c
        self.q = c.wall + c.gap
        n = c.sections
        secs = L.pts["sections"]
        shrink = (n - 1) * self.q
        lo = shrink + 12.0
        hi = min(0.6 * c.boom_h - 0.2 * shrink, 0.49 * c.boom_w)
        self.r1 = min(max(lk.round_boom * c.boom_w, lo), max(hi, lo))
        self.rt = min(0.05 * c.boom_w, 30.0)
        self.xp, self.zp = L.pts["xp"], L.pts["zb"]                # (the box's middle: its underside is on the pin's line)
        self.secs = [dict(s) for s in secs]                         # their mouths step back for the falls (``classes``)
        self.spec = H.spec_of(c)
        self.plate = 30.0                                           # the head's back plate, on the tip section

    def prism(self, k: int, a0: float, a1: float, out: float = 0.0):
        """Section k's outline (1 = base) as a solid from a0 to a1 along the boom, ``out`` mm bigger all round."""
        w, h, r = self.size(k)
        t = max(self.rt + min(out, 0.0), 1.0)
        prof = section_profile(w + 2 * out, h + 2 * out, max(r + out, 1.0), t)
        return g.prism(prof, a1 - a0, D._face((self.xp + a0, 0, self.zp)))

    def size(self, k: int):
        s = self.secs[k - 1]
        return s["w"], s["h"], max(self.r1 - (k - 1) * self.q, 6.0)


def boom(sup: Asm, c, L, f: dict, lk: Look, light: bool) -> Asm:
    """BOOM BASE.ASM … BOOM SECTION N.ASM, one in the other; gives the tip section's sub-assembly."""
    p = L.pts
    B = Boom(c, L, lk)
    xp, zp = p["xp"], p["zp"]
    ly = lug_y(c)
    n = c.sections
    e = eye(L.cylinders[0]["fit"]["rod_r"])
    rpin = np.array(L.cylinders[0]["rod_pin"]["point"])
    parent = sup
    a = None
    for s in B.secs:
        k = s["k"]
        a = Asm("BOOM BASE.ASM" if k == 1 else f"BOOM SECTION {k}.ASM")
        K.put(parent, a)
        parent = a
        last = k == n
        a0, a1 = s["a0"], s["a1"]
        outer = [B.prism(k, a0, a1)]
        if k == 1:
            outer += K.lug_pair(rpin, (0, 0, 1), e["w"] + 10.0, 40.0, e["lug"], zp - rpin[2] + B.r1 * 0.6, e["pin"] + 1.0)
            # the foot round the luff pin, under the box (``classes.foot_outline``)
            pr, h1 = f["pin_r"], c.boom_h
            outer.append(D.across(D.convex(D.ring(2.1 * pr, (xp, zp)) + [(xp - 0.20 * h1, zp + 0.02 * h1), (xp - 0.20 * h1, zp + 0.30 * h1),
                                                                               (xp + 0.75 * h1, zp + 0.30 * h1), (xp + 0.75 * h1, zp + 0.02 * h1)]),
                                  -c.boom_w / 2, c.boom_w / 2))
            if not light:
                outer += [B.prism(1, u, v, 22.0) for u, v in _rings(c, B, e)]
        elif not last and not light:                                # a collar before the next bigger section's mouth
            outer.append(B.prism(k, a1 - 38.0, a1, B.q))
        shape = g.fuse(*outer)
        hollow = a0 - 1.0 if k > 1 else B.secs[1]["a0"] - 25.0     # its foot is solid
        shape = g.cut(shape, B.prism(k, hollow, a1 + 1.0, -c.wall))
        if k == 1:
            h1 = c.boom_h                                           # its upper rear corner cut away
            shape = g.cut(shape, D.across([(xp - 0.20 * h1 - 5, zp + 0.35 * h1 - 8), (xp + 0.25 * h1 + 8, zp + h1 + 5), (xp - 0.20 * h1 - 5, zp + h1 + 5)],
                                          -c.boom_w, c.boom_w), K.pin_across((xp, 0, zp), f["pin_r"] + 2.0, ly))
        K.put(a, Part("BOOM BASE SECTION" if k == 1 else f"BOOM SECTION {k}", K.largest(shape), K.BOOM_YELLOW))
        if not last and not light:
            _slide_blocks(a, B, k, a1)
        if k == 1:
            _on_base(a, c, L, B, lk, e, rpin, light)
            top = zp + c.boom_h

            def seat(q):
                # Stop the feet on the fixed collar. Beyond its lip the next
                # section's collar slides past at the same height as the roof.
                x, r = q["at"][0], q["r"]
                rear = xp + 0.28 * c.boom_h
                return [(max(x - r, rear), top - 5.0),
                        (min(max(x, rear) + 1.5 * r, xp + a1 - 15.0), top - 5.0)]

            K.guide_rollers(a, p, "Luff", B.spec.rope_d, seat, B.spec.ropes, light)
    head(a, c, L, B, light)
    return a


def _rings(c, B: Boom, e: dict) -> list:
    """The stiffening rings round the base section (from, to along the boom): its mouth, one behind it, one each side of
    the luffing cylinder's lugs."""
    a1, at, lug = B.secs[0]["a1"], 0.40 * c.L0, 1.25 * e["lug"]
    return [(a1 - 190.0, a1), (a1 - 720.0, a1 - 680.0), (at - lug, at - lug + 50.0), (at + lug - 50.0, at + lug)]


def _between(x: float, half: float, rings: list) -> float:
    """The place nearest ``x`` where something 2 x ``half`` long lies between the rings."""
    tries = [x] + [v for u, w in rings for v in (u - half - 12.0, w + half + 12.0)]
    free = [t for t in tries if all(t + half + 5.0 < u or t - half - 5.0 > w for u, w in rings)]
    return min(free or [x], key=lambda t: abs(t - x))


def _slide_blocks(a: Asm, B: Boom, k: int, a1: float) -> None:
    """The slide block in a section's mouth that the next one runs on: a flat pad under it, 2 mm clear."""
    w, h, r = B.size(k + 1)
    flat = w - 2 * r - 10.0
    top = B.zp - h / 2 - 2.0
    z0 = B.zp - B.size(k)[1] / 2 + B.c.wall + 0.6
    if flat < 40.0 or top - z0 < 3.0:
        return
    K.put(a, Part("BOOM SLIDE BLOCK", g.box(B.xp + a1 - 130.0, -flat / 2, z0, 127.0, flat, top - z0), D.BLACK))


def _on_base(a: Asm, c, L, B: Boom, lk: Look, e: dict, rpin, light: bool) -> None:
    """What rides on the base section: the cylinder's rod pin, the load plates, the folding jib or the guy masts."""
    half = e["w"] / 2 + 45.0
    K.put(a, Part("CYLINDER PIN", _pin(rpin, e["pin"], half + 14.0, light), K.STEEL))
    xp, zp = B.xp, B.zp
    w, h = c.boom_w, c.boom_h
    # the rated load on both sides, where nothing hangs beside the boom
    ph = min(0.34 * h, 420.0)
    text = H.load_words(c.rated)
    pw = min(ph * (0.40 + 0.80 * D.text_width(text, 1.0)), 0.25 * c.L0)
    at = 0.62 * c.L0 if not lk.jib else min(0.86 * c.L0 - 750.0, B.secs[0]["a1"] - 750.0) - pw / 2
    zs = zp + 0.14 * h
    for q in D.load_plate(text, pw, ph, 2.0, light, "BOOM"):
        q = Part(q.name, g.xform(q.shape, outside(0.0, 0.0, 0.0, 1.0)), q.color)
        for sy in ((-1,) if lk.jib else (-1, 1)):
            both_sides(a, q, xp + at, sy, w / 2, zs)
    if not light:                                                  # the reel of the head's cable: past the cab's front when the boom luffs
        r = min(0.24 * h, 230.0)
        cab = math.hypot(330.0 + (1750.0, 1800.0, 1850.0, 1900.0)[lk.size] + 130.0, max(0.0, L.pts["turn_top"] + 75.0 + 1850.0 + 160.0 - L.pts["zp"]))
        x = _between(max(cab + r + 80.0, 0.27 * c.L0), r + 5.0, _rings(c, B, e))
        if x + r < B.secs[0]["a1"] - 200.0:
            for q, m in S.cable_reel(r):
                both_sides(a, q, xp + x, -1.0, w / 2 + 0.3, zp + 0.05 * h)
    if lk.jib:
        _jib(a, c, B, [] if light else _rings(c, B, e), light)
    if lk.guy:
        _guy(a, c, B, light)


def _jib(a: Asm, c, B: Boom, rings: list, light: bool) -> None:
    """The folding jib carried along the boom's left side: a slim lattice on two brackets."""
    s = min(0.36 * c.boom_h, 420.0)
    a0, a1 = 0.30 * c.L0, B.secs[0]["a1"] - 260.0
    y = c.boom_w / 2 + 70.0 + s / 2 + 25.0
    z = B.zp - 0.02 * c.boom_h
    kit = K.Kit()
    r = 0.055 * s
    if light:
        K.put(a, Part("FOLDING JIB", g.box(B.xp + a0, y - s / 2, z - s / 2, a1 - a0, s, s), K.BOOM_YELLOW))
        return
    sub = Asm("FOLDING JIB.ASM")
    K.put(a, sub)
    # frames across at both ends and in the middle, the brackets that hold them on the boom
    fr = []
    e = s / 2 + r
    ends = [a0 - 30.0, 0.5 * (a0 + a1) - 15.0, a1]
    for x in (ends[0], ends[2]):
        fr.append(g.cut(rbox(B.xp + x, B.xp + x + 30.0, y - e, y + e, z - e, z + e, 25.0, "x"),
                        rbox(B.xp + x - 5, B.xp + x + 35.0, y - e + 50, y + e - 50, z - e + 50, z + e - 50, 20.0, "x")))
    for q in fr:
        K.put(sub, Part("FOLDING JIB FRAME", q, K.BOOM_YELLOW))
    K.lattice(sub, kit, "FOLDING JIB", (B.xp, y, z), (1, 0, 0), (0, 0, 1), s, a0, a1, r, 0.6 * r)
    for x in (_between(a0 + u * (a1 - a0), 40.0, rings) for u in (0.12, 0.86)):
        q = [g.box(B.xp + x - 40, c.boom_w / 2, z - e - 60.0, 80.0, y + e - c.boom_w / 2, 59.0),
             g.box(B.xp + x - 40, c.boom_w / 2, z - e - 60.0, 80.0, 16.0, 2 * e + 60.0),
             g.box(B.xp + x - 40, y + e + 1.0, z - e - 60.0, 80.0, 16.0, 200.0)]
        q[0] = g.box(B.xp + x - 40, c.boom_w / 2, z - e - 60.0, 80.0, y + e + 10.0 - c.boom_w / 2, 59.0)
        K.put(sub, Part("FOLDING JIB BRACKET", K.one(*q), K.CARRIER_GREY))
    # the jib's own sheave at its small end
    # (in front of the end frame, on two cheeks)
    rs = 0.42 * s
    x = B.xp + a0 - 30.0 - rs - 30.0
    if rs > 60:
        cheeks = [g.fuse(D.across(D.hull((x, z), 0.45 * rs, (x + rs + 20.0, z), 0.8 * rs), yy, yy + 14.0),) for yy in (y - 40.0, y + 26.0)]
        cheeks = [g.common(q, g.box(x - 2 * rs, y - 200, z - 2 * rs, B.xp + a0 - 30.0 - x + 2 * rs, 400, 4 * rs)) for q in cheeks]
        pin = g.cyl(0.13 * rs, 80.0, (x, y - 40.0, z), (0, 1, 0))
        foot = g.box(B.xp + a0 - 44.0, y - 60.0, z - e + 4.0, 14.0, 120.0, 2 * e - 8.0)      # over the end frame's window
        K.put(sub, Part("FOLDING JIB HEAD", K.one(foot, cheeks[0], pin, cheeks[1]), K.BOOM_YELLOW))
        sh = H.sheave_shape(0.84 * rs, 0.10 * rs, 44.0, 0.13 * rs + 0.5, 0)
        K.put(sub, Part("HEAD SHEAVE", g.xform(sh, g.T(x, y, z) @ H.ABOUT_Y), K.STEEL))


def _guy(a: Asm, c, B: Boom, light: bool) -> None:
    """The two guy masts folded back along the boom's top, on their cross beam, a winch between their feet."""
    top = B.zp + c.boom_h / 2
    x1 = B.xp + 0.74 * c.L0
    x0 = B.xp + 0.27 * c.L0
    m, hh = 0.20 * c.boom_w, 0.24 * c.boom_w
    ym = c.boom_w / 2 - m / 2 - 20.0
    z0 = top + 95.0
    gap = 0.7
    # the cross beam with its four lugs
    beam = [g.box(x1 - 330.0, -c.boom_w / 2 + 40.0, top, 620.0, c.boom_w - 80.0, 80.0)]
    pz = z0 + hh / 2
    for sy in (-1, 1):
        for q in (-1, 1):
            y = sy * ym + q * (m / 2 + 4.0) + (0.0 if q > 0 else -24.0)
            beam.append(D.across([(x1 - 130, top + 70), (x1 + 130, top + 70), (x1 + 0.45 * hh, pz), (x1 - 0.45 * hh, pz)], y, y + 24.0))
            beam.append(g.cyl(0.45 * hh, 24.0, (x1, y, pz), (0, 1, 0)))
    pins = [g.cyl(0.16 * hh, m + 60.0, (x1, sy * ym - m / 2 - 30.0, pz), (0, 1, 0)) for sy in (-1, 1)]
    K.put(a, Part("BOOM GUY FRAME", K.one(*beam, *pins), K.BOOM_YELLOW))
    # a mast: a box beam that gets slimmer towards its sheaves
    for sy in (-1, 1):
        y = sy * ym
        prof = [(x1 + 0.45 * hh, pz - 0.35 * hh), (x1 + 0.45 * hh, pz + 0.35 * hh), (x1 - 0.8 * hh, z0 + hh), (x0 + 200, z0 + 0.80 * hh), (x0, z0 + 0.72 * hh),
                (x0, z0 + 0.1 * hh), (x1 - 0.8 * hh, z0)]
        s = D.across(prof if light else D.rounded(prof, 25.0), y - m / 2, y + m / 2)
        s = g.cut(s, g.cyl(0.16 * hh + gap, 2 * m, (x1, y - m, pz), (0, 1, 0)))
        r = 0.42 * hh
        xs = x0 + 0.35 * r
        t = max(6.0, 0.05 * m)                                       # a box beam: hollow, open where its sheave runs
        s = g.cut(s, g.box(x0 - 10, y - 0.28 * m, z0 - 20, 1.6 * r + 10, 0.56 * m, 2 * hh),
                  g.box(x0 + 1.6 * r - 20.0, y - m / 2 + t, z0 + 0.1 * hh + t, x1 - 0.9 * hh - x0 - 1.6 * r + 20.0, m - 2 * t, 0.66 * hh - 2 * t))
        if not light:
            s = g.fuse(s, g.cyl(0.10 * hh, 0.6 * m, (xs, y - 0.3 * m, z0 + 0.41 * hh), (0, 1, 0)))
            sh = H.sheave_shape(0.8 * r, 0.12 * r, 0.40 * m, 0.10 * hh + 0.5, 0)
            K.put(a, Part("GUY MAST SHEAVE", g.xform(sh, g.T(xs, y, z0 + 0.41 * hh) @ H.ABOUT_Y), K.STEEL))
        K.put(a, Part("BOOM GUY MAST", s, K.BOOM_YELLOW))
        # its rest on the boom
        K.put(a, Part("GUY MAST REST", g.box(x0 + 380.0, y - m / 2 - 15.0, top, 90.0, m + 30.0, 95.0 - 2.0), K.CARRIER_GREY))
    if not light:                                                  # the guy ropes' winch on the cross beam
        rw = 0.13 * c.boom_w
        lw = 2 * (ym - m / 2 - 70.0)
        zc = top + 80.0 + rw + 20.0
        x = x1 - 110.0
        drum = g.fuse(g.cyl(rw * 0.72, lw, (x, -lw / 2, zc), (0, 1, 0)), *[g.cyl(rw, 14.0, (x, y, zc), (0, 1, 0)) for y in (-lw / 2, -7.0, lw / 2 - 14.0)])
        K.put(a, Part("GUY WINCH DRUM", drum, K.STEEL))
        for y in (-lw / 2 - 26.0, lw / 2 + 2.0):
            K.put(a, Part("GUY WINCH STAND", D.across([(x - rw, top + 80), (x + rw, top + 80), (x + 0.4 * rw, zc + 0.4 * rw), (x - 0.4 * rw, zc + 0.4 * rw)], y, y + 24.0),
                          K.CARRIER_GREY))


def head(a: Asm, c, L, B: Boom, light: bool) -> None:
    """The boom head: a back plate on the tip section, two cheeks outside the sheaves and the rope's fixed ends down to
    the sheaves' pin, a guard bar over them, the lead's roller above, the hook with its rope. Task 0833e: the sheaves stand
    in front of and under the tip section, so that the falls hang free of it at every boom angle."""
    p = L.pts
    s = B.spec
    sh = np.array(p["sheave"])
    xs, zs = float(sh[0]), float(sh[2])
    rs = p["head_sheave_r"]
    w, h, _r = B.size(c.sections)
    d = s.rope_d
    end = (s.heads - 1) / 2 * s.head_pitch + s.dead + 3.0 * d + 8.0                     # the fixed end with its link
    tp = max(20.0, 0.055 * rs, 0.022 * c.boom_w)
    gi = max(end, w / 2 - tp)                                     # a slim stack: the cheeks go on along the tip's sides
    xb = B.xp + B.secs[-1]["a1"]
    half = gi + tp
    zu = B.zp - h / 2                                              # the tip's underside
    xe = xb + B.plate
    # the back plate, its outline the section's own when that is wide enough
    if half <= w / 2 + 0.5:
        back = B.prism(c.sections, B.secs[-1]["a1"], xe - B.xp)
    else:
        back = g.prism(section_profile(2 * half, h, min(0.28 * h, 0.6 * half), 25.0), B.plate, D._face((xb, 0, B.zp)))
    ro = max(0.62 * rs, 3.2 * 0.12 * rs, 0.10 * h)
    far = rs + 48.0
    # in front: the rope's fixed end hangs plumb, so on a steep boom it turns over the top of the sheaves (task 0833e)
    tie = (xs + far * math.cos(math.radians(30)), zs + far * math.sin(math.radians(30)))
    rt = max(12.0, 0.055 * rs)
    prof = D.convex([(xe - 1.0, zu + 0.06 * h), (xe - 1.0, zu + 0.62 * h)] + D.ring(ro, (xs, zs)) + D.ring(2.0 * rt, tie, 12))
    cheeks = [D.across(prof, y, y + tp) for y in (gi, -gi - tp)]
    pin_r = 0.12 * rs
    if not light:
        cheeks += [g.cyl(2.0 * pin_r, 14.0, (xs, y, zs), (0, 1, 0)) for y in (half - 1.0, -half - 13.0)]
    bars = [g.cyl(rt, 2 * half - 4.0, (tie[0], -half + 2.0, tie[1]), (0, 1, 0))]
    # nothing of the plates where the falls hang (the boom's angle turns them between the pin and the tip's underside)
    solid = g.cut(K.one(back, *cheeks, *bars), g.cyl(pin_r + 0.5, 2 * half + 100.0, (xs, -half - 50.0, zs), (0, 1, 0)))
    K.put(a, Part("BOOM HEAD", solid, K.BOOM_YELLOW))
    K.guide_rollers(a, p, p["head_joint"], d, lambda q: [(xe - 5.0, q["at"][1] - 0.30 * h), (xe - 5.0, min(q["at"][1], zu + h - 30.0))], s.ropes, light)
    zm = 0.30 * h                                                  # the wind meter and the red lamp, beside the head
    wide = [B.xp + q["a1"] + 172.0 for q in B.secs[:-1] if q["w"] / 2 + 25.0 > half]      # (its arm behind a wider mouth)
    for q, m in S.head_mast(0.70 * h + 360.0, light):
        both_sides(a, q, max([xe + 55.0] + [min(x, xe + 90.0) for x in wide if x < xe + 200.0]), -1.0, half + 0.3, zu + zm)
    e = half + (14.0 if not light else 0.0) + 16.0
    K.put(a, Part("HEAD SHEAVE PIN", _pin((xs, 0, zs), pin_r, e, light), K.STEEL))
    one = Part("HEAD SHEAVE", H.sheave_shape(s.head_r, d, 0.82 * s.head_pitch, pin_r + 0.5, 6, light, tip=s.head_r + 0.84 * d), K.STEEL)
    rows = [(one, g.T(xs, (k - (s.heads - 1) / 2) * s.head_pitch, zs) @ H.ABOUT_Y) for k in range(s.heads)]
    for q, m in D.upright(rows):
        K.put(a, q, m)


def build(root: Asm, c, L, lk: Look, light: bool = False) -> Asm:
    """SUPERSTRUCTURE.ASM with the boom, and the luffing cylinder at the top level; gives the tip section."""
    sup = Asm("SUPERSTRUCTURE.ASM")
    K.put(root, sup)
    f = frame(sup, c, L, light)
    houses(sup, c, L, f, lk, light)
    winch(sup, c, L, f, light)
    counterweight(sup, c, L, f, lk, light)
    return boom(sup, c, L, f, lk, light)
