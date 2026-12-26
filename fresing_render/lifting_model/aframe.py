"""The A-frame for a ship's stern (task 0858c, ``AF-25``). Points and joints: ``ship_classes.aframe``; shared pieces: ``ship_parts``.

    AF-25
      BASE.ASM            the hinges' and the cylinders' foundations, the winch on its skid with its power unit and stand
      FRAME.ASM           (Tilt) legs and top beam, sheave, ladders, lamps; the hook in its swing
      TILT HYDRAULIC CYLINDER BARREL / ROD L, R      (top level: the app's cylinders move them)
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
from .ship_classes import SKID, leg_y

YELLOW, WHITE, GALV, DARK = K.BOOM_YELLOW, S.WHITE, S.GALV, K.CARRIER_GREY
HINGE_R = 230.0               # a leg's eye round its hinge pin
HINGE_PIN = 95.0


def build(c):
    L = C.layout(c)
    root = Asm(c.name)
    base = Asm("BASE.ASM")
    K.put(root, base)
    foundations(base, c, L)
    winch(base, c, L)
    frame = Asm("FRAME.ASM")
    K.put(root, frame)
    legs(frame, c, L)
    S.cylinders(root, L, "TILT HYDRAULIC")
    return root, L


def bolted_plate(a: Asm, x0: float, x1: float, y: float, w: float, extra: list, cuts: list, name: str, color=DARK) -> None:
    """A foundation: a plate on deck with what stands on it, bolts along its edges."""
    plate = g.box(x0, y - w / 2, 0.0, x1 - x0, w, 40.0)
    K.put(a, Part(name, g.cut(K.one(plate, *extra), *cuts), color))
    b = Part("FLANGE BOLT", D.bolt_head(34.0), K.STEEL)
    n = max(2, int((x1 - x0) // 260.0))
    for i in range(n + 1):
        for sy in (-1.0, 1.0):
            K.put(a, b, g.T(x0 + 60.0 + (x1 - x0 - 120.0) * i / n, y + sy * (w / 2 - 55.0), 40.3))


def foundations(a: Asm, c, L) -> None:
    p = L.pts
    hx, _y, hz = p["hinge"]
    fit = L.cylinders[0]["fit"]
    e = S.eye(fit)
    gap, t = c.leg_h + 24.0, 60.0
    for sy in (-1.0, 1.0):
        y = sy * c.half
        plates = [D.across(D.convex(D.ring(1.15 * HINGE_R, (hx, hz)) + [(hx - 520.0, 39.0), (hx + 520.0, 39.0), (hx - 520.0, 130.0), (hx + 520.0, 130.0)]), y0, y0 + t)
                  for y0 in (y - gap / 2 - t, y + gap / 2)]
        ribs = [g.polygon_prism([(q * (gap / 2 + t - 1.0), 39.0), (q * (gap / 2 + t + 170.0), 39.0), (q * (gap / 2 + t - 1.0), 560.0)], 30.0,
                                g.Frame((hx + dx - 15.0, y, 0), (0, 1, 0), (1, 0, 0))) for q in (-1.0, 1.0) for dx in (-260.0, 0.0, 260.0)]
        ribs.append(g.box(hx - 520.0, y - gap / 2 - 1.0, 39.0, 40.0, gap + 2.0, 200.0))
        bolted_plate(a, hx - 640.0, hx + 640.0, y, gap + 2 * t + 640.0, plates + ribs, [S.bore((hx, hz), HINGE_PIN + 0.5, gap, y)], "HINGE FOUNDATION")
        K.put(a, D.pin(2 * HINGE_PIN, gap + 2 * t + 110.0)[0], g.T(hx, y, hz))
        yc = sy * leg_y(c, c.lug[1])
        bx, bz = p["b"][0], p["b"][2]
        fk = S.fork((bx, bz), [(bx - 420.0, 39.0), (bx + 420.0, 39.0), (bx - 420.0, 120.0), (bx + 420.0, 120.0)], yc, e["gap"], 1.6 * e["t"], 1.1 * e["r"])
        fk += [g.box(bx - 420.0, yc - e["gap"] / 2 - 1.0, 39.0, 40.0, e["gap"] + 2.0, 180.0)]
        fk += [g.polygon_prism([(q * (e["gap"] / 2 + 1.6 * e["t"] - 1.0), 39.0), (q * (e["gap"] / 2 + 150.0), 39.0), (q * (e["gap"] / 2 + 1.6 * e["t"] - 1.0), 380.0)], 24.0,
                               g.Frame((bx + dx - 12.0, yc, 0), (0, 1, 0), (1, 0, 0))) for q in (-1.0, 1.0) for dx in (-210.0, 210.0)]
        bolted_plate(a, bx - 540.0, bx + 540.0, yc, e["gap"] + 560.0, fk, [S.bore((bx, bz), e["pin"] / 2 + 0.5, e["w"] * 2, yc)], "CYLINDER FOUNDATION")
        K.put(a, D.pin(e["pin"], e["gap"] + 3.2 * e["t"] + 0.5 * e["pin"])[0], g.T(bx, yc, bz))


def winch(a: Asm, c, L) -> None:
    """The winch on its skid, the power unit beside it, the winch man's stand with its rail."""
    p = L.pts
    d = p["rope_d"]
    wx, wz, wr = p["winch"]
    layers = p["winch_layers"]
    rf = wr + (layers + 1.6) * d
    half = p["winch_w"] / 2
    y0, y1 = -half - 420.0, half + 1.6 * rf + 330.0
    x0, x1 = wx - 1.25 * rf, wx + 1.25 * rf
    q = 180.0
    beams = [g.box(x, y0, 0.0, q, y1 - y0, SKID - 20.0) for x in (x0, x1 - q)]
    beams += [g.box(x0 + 1.0, y, 0.0, x1 - x0 - 2.0, q, SKID - 20.0) for y in (y0, -half - 160.0, half - 20.0, y1 - q)]
    beams += [g.box(x0, y0, SKID - 21.0, x1 - x0, y1 - y0, 20.6)]
    beams += [g.box(x + (-120.0 if x < wx else 0.0), y - 90.0, 0.0, 120.0 + 1.0, 180.0, 30.0) for x in (x0, x1 - 1.0) for y in (y0 + 200.0, 0.0, y1 - 200.0)]
    K.put(a, Part("WINCH BASE", K.one(*beams), DARK))
    b = Part("FLANGE BOLT", D.bolt_head(30.0), K.STEEL)
    for x in (x0 - 65.0, x1 + 65.0):
        for y in (y0 + 200.0, 0.0, y1 - 200.0):
            for dy in (-50.0, 50.0):
                K.put(a, b, g.T(x, y + dy, 30.3))
    for part in D.winch(wr, p["winch_w"], d, layers, color=YELLOW):
        K.put(a, part, g.T(wx, 0, wz))
    # the hydraulic power unit inboard of it, its hoses to the winch's motor
    s = 1500.0
    ux, uy = x0 - 1250.0, y1 - 700.0
    unit = X.locker(s, 900.0, 1350.0, doors=2, color=WHITE, name="HYDRAULIC UNIT HOUSING")
    for part in unit:
        K.put(a, part, g.T(ux, uy, 0.3) @ S.about_z(180.0) @ g.T(0, -450.0, 0))
    for part in X.cooler(800.0):
        K.put(a, part, g.T(ux, uy, 1364.0))
    st = max(0.10 * rf, 12.0)
    ym = half + max(0.05 * rf, 0.8 * d) + 0.25 * st + 1.5 * st + 1.05 * rf
    gr = 0.62 * rf
    for i, sx in enumerate((-1.0, 1.0)):
        s0 = (wx + sx * 0.24 * gr, ym, wz + 0.46 * gr + 0.6)
        end = (ux + s / 2 + 0.5, uy - 150.0 + 300.0 * i, 420.0 + 130.0 * i)
        up = s0[2] + 170.0 + 160.0 * i
        xm = x0 - 130.0 - 90.0 * i
        pts = [(s0[0], s0[1], s0[2] + 3.0), (s0[0], s0[1], up), (xm, s0[1], up), (xm, s0[1], end[2]), (xm, end[1], end[2]), (end[0] + 3.0, end[1], end[2])]
        for part in S.hose(pts, 38.0):
            K.put(a, part)
    # the winch man's stand: a grating, a rail round three sides, the control stand
    px, py, z1 = x0 - 900.0, y0 + 500.0, 160.0
    w, l = 1300.0, 1500.0
    gr0 = g.cut(g.box(px - w / 2, py - l / 2, z1 - 40.0, w, l, 40.0), *[g.box(px - w / 2 + 110.0, py - l / 2 + 100.0 + 105.0 * k, z1 - 60.0, w - 220.0, 60.0, 80.0) for k in range(12)])
    legs4 = [g.box(px + sx * (w / 2 - 50.0) - 40.0, py + sy * (l / 2 - 50.0) - 40.0, 0.0, 80.0, 80.0, z1 - 39.0) for sx in (-1, 1) for sy in (-1, 1)]
    K.put(a, Part("CRANE PLATFORM", K.one(gr0, *legs4), GALV))
    for part in D.handrail([(px - w / 2 + 40.0, py + l / 2 - 40.0, z1 + 0.3), (px + w / 2 - 40.0, py + l / 2 - 40.0, z1 + 0.3), (px + w / 2 - 40.0, py - l / 2 + 40.0, z1 + 0.3),
                            (px - w / 2 + 40.0, py - l / 2 + 40.0, z1 + 0.3)], every=1100.0, color=YELLOW):
        K.put(a, part)
    cx = px + w / 2 - 260.0
    desk = D.across(D.rounded([(cx - 60.0, z1 + 0.3), (cx + 90.0, z1 + 0.3), (cx + 90.0, z1 + 1010.0), (cx - 230.0, z1 + 860.0), (cx - 230.0, z1 + 760.0), (cx - 60.0, z1 + 700.0)], 25.0),
                    py - 330.0, py + 330.0)
    K.put(a, Part("CONTROL STAND", desk, DARK))
    sl = math.degrees(math.atan2(150.0, 320.0))
    M = g.T(cx - 70.0, py, z1 + 935.6) @ g.Rot(S.Y, -sl)
    for y in (-190.0, 190.0):
        lever = K.one(g.cyl(38.0, 20.0, (0, 0, 0)), g.cyl(9.0, 130.0, (0, 0, 10.0)), g.sphere(26.0, (0, 0, 150.0)))
        K.put(a, Part("CONTROL LEVER", lever, D.BLACK), M @ g.T(0, y, 0.5))
    K.put(a, Part("CONTROL PANEL", g.prism(D.round_rect(180.0, 220.0, 20.0), 14.0), WHITE), M @ g.T(0, 0, 0.3))


def legs(a: Asm, c, L) -> None:
    p = L.pts
    s = H.spec_of(c)
    d, R = s.rope_d, s.head_r
    hx, _y, hz = p["hinge"]
    xs, _y, zs = p["sheave"]
    fit = L.cylinders[0]["fit"]
    e = S.eye(fit)
    w, h = c.leg_w, c.leg_h                                # a leg: along x, across
    bend = c.lug[1] + 700.0
    zb, hb = p["beam_low"], 760.0                          # the top beam's underside and height
    qx, qz = p["q"][0], p["q"][2]
    parts, cuts = [], []
    up_top = zb + 0.55 * hb - hz
    yt = leg_y(c, up_top)
    slope = math.atan2(c.half - yt, up_top - bend)
    lean = 0.10 * w                                        # the legs stand a little outboard at the top, over the sheave
    xt = hx + 0.30 * c.leg_w
    for sy in (-1.0, 1.0):
        # outline square to y at the hinge, then the box; the upper half leans in to the beam
        eyeprof = D.convex(D.ring(HINGE_R, (hx, hz)) + [(hx - w / 2, hz + 900.0), (hx + w / 2, hz + 900.0)])
        parts.append(D.across(eyeprof, sy * c.half - h / 2, sy * c.half + h / 2))
        low = [(hx, hz + 899.0), (hx, hz + bend)]
        parts.append(g.box(hx - w / 2, sy * c.half - h / 2, low[0][1], w, h, bend - 899.0 + 0.5 * h * math.tan(slope)))
        # the leaning half: a loft between two rectangles square to z
        def rect(x, y, z):
            return [(x - w / 2, y - h / 2 / math.cos(slope), z), (x + w / 2, y - h / 2 / math.cos(slope), z), (x + w / 2, y + h / 2 / math.cos(slope), z),
                    (x - w / 2, y + h / 2 / math.cos(slope), z)]
        parts.append(g.loft([rect(hx, sy * c.half, hz + bend), rect(xt, sy * yt, hz + up_top)]))
        # flanges: bands round the leg every now and then, a doubler at the bend
        for u in (1500.0, 2700.0):
            parts.append(g.box(hx - w / 2 - 12.0, sy * c.half - h / 2 - 12.0, hz + u, w + 24.0, h + 24.0, 40.0))
        parts.append(g.box(hx - w / 2 - 16.0, sy * c.half - h / 2 - 16.0, hz + bend - 60.0, w + 32.0, h + 32.0, 80.0))
        y = sy * leg_y(c, c.lug[1])
        root = hx - w / 2 + 5.0
        parts += S.fork((qx, qz), [(root, qz - 2.0 * e["r"]), (root, qz + 1.7 * e["r"])], y, e["gap"], 1.4 * e["t"], e["r"])
        cuts.append(S.bore((qx, qz), e["pin"] / 2 + 0.5, 2 * e["w"], y))
        cuts.append(S.bore((hx, hz), HINGE_PIN + 0.5, h, sy * c.half))
        parts.append(g.cyl(1.7 * HINGE_PIN, h + 16.0, (hx, sy * c.half - h / 2 - 8.0, hz), S.Y))
    yb = yt + 0.75 * h
    bw = 1.12 * w
    parts.append(g.box(xt - bw / 2, -yb, zb, bw, 2 * yb, hb))
    for y in np.linspace(-yb + 30.0, yb - 30.0, 9):
        parts.append(g.box(xt - bw / 2 - 14.0, y - 12.0, zb - 14.0, bw + 28.0, 24.0, hb + 28.0))
    # knees between the legs and the beam
    for sy in (-1.0, 1.0):
        yk = sy * (yt - 0.5 * h)
        parts.append(g.polygon_prism([(yk + sy * 60.0, zb + 5.0), (yk - sy * 520.0, zb + 5.0), (yk + sy * (60.0 + 0.15 * 700.0), zb - 700.0)], 60.0,
                                     g.Frame((xt - 30.0, 0, 0), (0, 1, 0), (1, 0, 0))))
    # the sheave's cheeks hang from the beam's middle
    gi, tp = S.head_half(s)
    tp = 32.0
    pin_r = max(1.4 * d, 0.16 * R)
    for y0 in (gi, -gi - tp):
        prof = D.convex(D.ring(0.62 * (R + d), (xs, zs)) + [(xs - 330.0, zb + 5.0), (xs + 330.0, zb + 5.0)])
        parts.append(D.across(prof, y0, y0 + tp))
        parts.append(g.cyl(1.9 * pin_r, tp + 16.0, (xs, y0 if y0 > 0 else y0 - 16.0, zs), S.Y))
    cuts.append(S.bore((xs, zs), pin_r + 0.5, 1000.0))
    K.put(a, Part("A-FRAME", g.cut(K.one(*parts), *cuts), YELLOW))
    K.put(a, D.pin(2 * pin_r, 2 * (gi + tp + 16.0) + 1.1 * pin_r)[0], g.T(xs, 0, zs))
    S.sheaves(a, s, (xs, 0.0, zs), pin_r)
    for sy in (-1.0, 1.0):
        K.put(a, D.pin(e["pin"], e["gap"] + 2.8 * e["t"] + 0.5 * e["pin"])[0], g.T(qx, sy * leg_y(c, c.lug[1]), qz))
    # ladders up the outboard side of both legs, then along the leaning half
    x = hx + w / 2 + 150.5 + 16.0
    for sy in (-1.0, 1.0):
        for part in D.ladder(bend - 1150.0, 380.0, color=GALV):
            K.put(a, part, g.T(x, sy * c.half, hz + 1000.0))
        a0, b0 = np.array([hx, sy * c.half, hz + bend]), np.array([xt, sy * yt, hz + up_top])
        u = K.unit(b0 - a0)
        n = K.unit(np.array([1.0, 0.0, 0.0]) - u[0] * u)
        M = np.eye(4)
        M[:3, 0], M[:3, 1], M[:3, 2] = n, np.cross(u, n), u
        M[:3, 3] = a0 + 260.0 * u + (w / 2 * n[0] + 151.0 + 16.0) * n
        for part in D.ladder(float((zb - 60.0 - (hz + bend)) / u[2]) - 260.0, 380.0, color=GALV):
            K.put(a, part, M)
    # on the beam: a rail, lamps both ways, the red lamp, a camera, the rated load
    ztop = zb + hb + 14.3
    for sx in (-1.0, 1.0):
        for part in D.handrail([(xt + sx * (bw / 2 - 45.0), -yb + 90.0, ztop), (xt + sx * (bw / 2 - 45.0), yb - 90.0, ztop)], every=1300.0, color=GALV):
            K.put(a, part)
    for y, parts2 in ((-300.0, D.beacon(150.0, (0.75, 0.05, 0.04))), (300.0, X.wind_meter())):
        for part in parts2:
            K.put(a, part, g.T(xt, y, ztop))
    for sy in (-1.0, 1.0):
        S.lamp(a, (xt - bw / 2 + 105.0, sy * 0.40 * yb, zb - 15.0), tilt=50.0, turn=180.0, size=220.0)
        S.lamp(a, (xt + bw / 2 - 105.0, sy * 0.40 * yb, zb - 15.0), tilt=50.0, size=220.0)
    for part in X.camera():
        K.put(a, part, g.T(xt - 120.0, 0.62 * yb, zb - 15.0) @ g.Rot((1, 0, 0), 180.0) @ S.about_z(180.0))
    ys = np.linspace(-yb + 30.0, yb - 30.0, 9)
    pw = 0.86 * (ys[1] - ys[0])
    for sx in (-1.0, 1.0):
        F = g.Frame((xt + sx * (bw / 2 + 0.3), 0.5 * (ys[4] + ys[5]) * sx, zb + 0.5 * hb), (0, sx, 0), (sx, 0, 0))
        for part in D.load_plate(f"SWL {c.rated:.0f} t", pw, 0.42 * pw, 6.0, name="CRANE LOAD"):
            K.put(a, part, F)
    K.hook_tree(a, p["sheave"], p["head_sheave_r"], p["d0"], c.block_h, d / 2, s, fixed_end=True)
