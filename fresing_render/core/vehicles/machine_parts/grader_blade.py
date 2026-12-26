"""The grader's blade (task 0891g): the drawbar on a ball behind the front axle, the toothed ring that turns under it, the long blade that tips and slides in its guides."""
from __future__ import annotations

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Model, m3, rbox
from ._kit import Arm, Move, Node, Put, Ram, Rig, Shape, hose
from .grader_parts import ASKS, far, places
from .roller_parts import aim


def lay(v) -> dict:
    p = places(v)
    s = p["s"]
    xe, h = p["edge"], p["high"]
    p.update(ball=v.arm[0], zb=v.arm[2], zr=h + .20 * s, xh=xe - .315 * s, zh=.19 * s, xt=xe - .50 * s, zt_=.25 * s, yl=.62 * s, xy=p["yoke"], ya=.52 * s, gap=.11 * s, zs=.90 * h, xs=xe - .215 * s, bow=.26 * h)
    return p


def face(p, n=12, fwd=0.0):
    """The blade's face from the edge up: an arc, hollow in front, its edge at (``edge``, 0)."""
    h, b = p["high"], p["bow"]
    u = np.linspace(0, 1, n)
    x = p["edge"] - b * 4 * u * (1 - u) * .82 - .055 * p["s"] * u + fwd
    return np.stack([x, h * u], 1)


# --------------------------------------------------------------------------------------------- the pieces
@drawn
def drawbar(v):
    """Two beams from the ball to the ring, plates over it, the turning motor, ears for the cylinders."""
    p = lay(v)
    s, x0, z0, cx, r, zr = p["s"], p["ball"], p["zb"], p["circle"], p["ring"], p["zr"]
    zt = zr + .115 * s                                                # over the ring, on its slides
    near, w = X.near(), .055 * s
    xf = cx + .30 * r
    out = []
    ye = .60 * r
    o = [(x0 - .22 * s, .050 * s), (x0 - .30 * s, .085 * s), (xf, ye + w), (cx - .62 * r, ye + w), (cx - .62 * r, ye - w), (xf - .02, ye - w), (x0 - .46 * s, 0.0)]
    poly = X.cross(rounded([*o[:-1], (x0 - .46 * s, .0), *[(x, -y) for x, y in o[:-1][::-1]]], [.03 * s, .10 * s, .30 * s, .04 * s, .04 * s, .20 * s, .04 * s, .20 * s, .04 * s, .04 * s, .30 * s, .10 * s, .03 * s], pick(6, 1, 1)))
    out.append(X.solid("DRAWBAR", "body", X.prism(poly, TOP, zt - .005, zt + .115 * s), 34))
    o = rounded([(x0 + .03 * s, z0 - .055 * s), (x0 + .03 * s, z0 + .055 * s), (x0 - .26 * s, zt + .112 * s), (x0 - .46 * s, zt + .112 * s), (x0 - .46 * s, zt - .002), (x0 - .16 * s, z0 - .055 * s)], [.03 * s, .03 * s, .06 * s, .01, .01, .08 * s], pick(5, 1, 1))
    out.append(X.slab("DRAWBAR", "body", K._ccw(np.array(o)), SIDE, -.052 * s, .052 * s, pick(.004, 0, 0), seg=1))      # its front end comes down to the ball
    out.append(rbox("DRAWBAR", "body", (.16 * s, 2 * ye, .10 * s), (cx - .05 * s, 0, zt + .05 * s), 0, 0))
    out.append(X.turned("DRAWBAR PIN", "worn", [(.082 * s * math.sin(a), -.082 * s * math.cos(a)) for a in np.linspace(0, math.pi, pick(13, 7, 4))], pick(24, 10, 6)).moved(t=(x0, 0, z0)))
    for e in BOTH:                                                    # slides the ring lies on, ears for the lifting cylinders
        for x in (cx + .42 * r, cx - .48 * r):
            yy = math.sqrt(max((.90 * r) ** 2 - (x - cx) ** 2, .01))
            out.append(rbox("RING SLIDE", "castiron", (.14 * s, .15 * s, .18 * s), (x, e * (yy + .035 * s), zr + .02 * s), 0, 0) if False else rbox("RING SLIDE", "castiron", (.13 * s, .18 * s, .060 * s), (x, e * (yy - .02 * s), zr + .080 * s), 0, 0))
        yl, xy = p["yl"], p["xy"]
        out.append(rbox("CYLINDER ARM", "body", (.13 * s, .14 * s, .11 * s), (xy, e * (yl - .17 * s), zt + .055 * s), 0, 0))
        for x in (xy - .075 * s, xy + .075 * s):
            out.append(X.slab("CYLINDER EAR", "body", rounded([(e * (yl - .20 * s), zt + .11 * s), (e * (yl - .20 * s), zt - .005), (e * (yl + .055 * s), zt - .02 * s), (e * (yl + .055 * s), zt + .11 * s)], [.02 * s, .02 * s, .05 * s, .05 * s], pick(5, 1, 1)), FRONT, x - .014 * s, x + .014 * s, 0))
        out.append(tube("CYLINDER PIN", "castiron", [(xy - .105 * s, e * yl, zt + .045 * s), (xy + .105 * s, e * yl, zt + .045 * s)], .026 * s, pick(14, 6, 4)))
    xs = p["xy"] - .255 * s                                           # the sideways cylinder's ear
    for x in (xs - .052 * s, xs + .052 * s):
        out.append(X.slab("CYLINDER EAR", "body", rounded([(.30 * s, zt + .08 * s), (.50 * s, zt + .08 * s), (.46 * s, zt + .18 * s), (.36 * s, zt + .18 * s)], .035 * s, pick(4, 1, 1)), FRONT, x - .010 * s, x + .010 * s, 0))
    out.append(rbox("DRAWBAR", "body", (.13 * s, .30 * s, .09 * s), (xs, ye - .10 * s, zt + .05 * s), 0, 0))
    out.append(tube("CYLINDER PIN", "castiron", [(xs - .07 * s, .41 * s, zt + .135 * s), (xs + .07 * s, .41 * s, zt + .135 * s)], .022 * s, pick(12, 6, 4)))
    # the motor that turns the ring: a worm's case on the drawbar's front
    xm = cx + .70 * r
    out.append(X.slab("RING DRIVE", "castiron", rounded([(xm - .12 * s, -.12 * s), (xm + .12 * s, -.12 * s), (xm + .12 * s, .12 * s), (xm - .12 * s, .12 * s)], .05 * s, pick(6, 1, 1)), TOP, zt - .02 * s, zt + .14 * s, pick(.012, 0, 0), seg=1))
    out.append(rbox("DRAWBAR", "body", (.13 * s, 2 * ye * (x0 - .30 * s - xm) / (x0 - .30 * s - xf), .07 * s), (xm, 0, zt + .035 * s), 0, 0))
    out.append(tube("RING PINION", "steel", [(xm, 0, zr - .03 * s), (xm, 0, zt)], .056 * r, pick(20, 9, 5)))
    if near:
        out += [tube("RING MOTOR", "blackpaint", [(xm, .10 * s, zt + .07 * s), (xm, .30 * s, zt + .07 * s)], .055 * s, pick(20, 9, 5)), *few([X.screw((xm + a * .09 * s, c * .09 * s, zt + .14 * s), (0, 0, 1), .016 * s) for a in BOTH for c in BOTH])]
    m = Model(far(out, "EAR", "PIN", "SLIDE", "DRIVE", "PINION"))
    m.boxes = [((x0 - cx, .3 * s, .1 * s), ((x0 + cx) / 2, 0, zt + .05 * s)), ((1.1 * r, 2 * ye, .1 * s), (cx, 0, zt + .05 * s))]
    return m


@drawn
def ring(v):
    """The toothed ring and the two arms it holds the blade with."""
    p = lay(v)
    s, cx, r, zr, ya = p["s"], p["circle"], p["ring"], p["zr"], p["ya"]
    n = pick(120, 40, 14)
    c = X.cross(K.circle(cx, 0, r, n))
    hole = X.cross(K.circle(cx, 0, .80 * r, n))
    if K.close():                                                     # its teeth look inwards
        k = 64
        a = np.linspace(0, 2 * math.pi, 4 * k, endpoint=False)
        q = np.where(np.arange(4 * k) % 4 < 2, .80 * r, .755 * r)
        hole = X.cross(np.stack([cx + q * np.cos(a), q * np.sin(a)], 1))
    out = [X.solid("RING", "castiron", X.prism(c - hole, TOP, zr - .045 * s, zr + .050 * s), 30)]
    xh, zh = p["xh"], p["zh"]
    xt = cx - math.sqrt((.90 * r) ** 2 - ya ** 2)
    for e in BOTH:
        o = rounded([(xt + .24 * s, zr - .02 * s), (xt - .10 * s, zr - .02 * s), (xh - .15 * s, zr - .16 * s), (xh - .13 * s, zh - .02 * s), (xh - .055 * s, zh - .060 * s), (xh + .050 * s, zh - .050 * s), (xh + .045 * s, zh + .050 * s), (xh - .052 * s, zh + .12 * s), (xh - .052 * s, zr - .24 * s), (xt + .24 * s, zr - .095 * s)], [.02 * s, .06 * s, .12 * s, .07 * s, .05 * s, .048 * s, .048 * s, .05 * s, .10 * s, .03 * s], pick(6, 1, 1))
        for d in (.0, p["gap"]) if X.near() else (.5 * p["gap"],):
            out.append(X.slab("BLADE ARM", "body", K._ccw(np.array(o)), SIDE, *sorted((e * (ya + d - .012 * s), e * (ya + d + .012 * s))), 0))
        if X.near():
            out.append(rbox("BLADE ARM", "body", (.020 * s, p["gap"], .26 * s), (xh - .10 * s, e * (ya + .5 * p["gap"]), zr - .30 * s), 0, 0))
        out.append(tube("BLADE PIN", "castiron", [(xh, e * (ya - .045 * s), zh), (xh, e * (ya + p["gap"] + .045 * s), zh)], .032 * s, pick(16, 7, 4)))
    # across behind: a beam, ears for the cylinder that tips
    xb = xh - .10 * s
    out.append(rbox("BLADE ARM", "body", (.07 * s, 2 * ya, .10 * s), (xb, 0, zr - .11 * s), 0, 0))
    for y in (.045 * s, -.045 * s):
        out.append(X.slab("CYLINDER EAR", "body", rounded([(xb + .01 * s, zr - .15 * s), (xb + .01 * s, zr - .06 * s), (p["xt"] - .045 * s, zr - .045 * s), (p["xt"] - .045 * s, zr - .15 * s)], .035 * s, pick(4, 1, 1)), SIDE, y - .010 * s, y + .010 * s, 0))
    out.append(tube("CYLINDER PIN", "castiron", [(p["xt"], -.07 * s, zr - .10 * s), (p["xt"], .07 * s, zr - .10 * s)], .022 * s, pick(12, 6, 4)))
    m = Model(far(out, "EAR", "PIN"))
    m.boxes = [((2 * r, 2 * r, .09 * s), (cx, 0, zr)), ((.10 * s, 2 * ya, .5 * s), (xh, 0, zr - .3 * s))]
    return m


@drawn
def guides(v):
    """What tips: two brackets with shoes, the blade's rails slide in them; the ear the tipping cylinder pushes."""
    p = lay(v)
    s, xh, zh, ya, h = p["s"], p["xh"], p["zh"], p["ya"], p["high"]
    out = []
    for e in BOTH:
        y = e * (ya + .5 * p["gap"])
        o = rounded([(xh - .055 * s, zh - .055 * s), (xh + .06 * s, zh - .10 * s), (xh + .075 * s, zh - .02 * s), (xh + .060 * s, .80 * h), (xh - .005 * s, .80 * h), (xh - .055 * s, zh + .07 * s)], [.05 * s, .03 * s, .02 * s, .03 * s, .03 * s, .06 * s], pick(5, 1, 1))
        out.append(X.slab("BLADE BRACKET", "castiron", K._ccw(np.array(o)), SIDE, y - .028 * s, y + .028 * s, pick(.004, 0, 0), seg=1))
        for z in (.18 * h, .68 * h):
            out.append(rbox("RAIL SHOE", "castiron", (.045 * s, .082 * s, .085 * s), (xh + .055 * s, y, z), 0, 0))
    xt, zt = p["xt"], p["zt_"]
    out.append(tube("GUIDE TUBE", "body", [(xh, -ya + .045 * s, zh), (xh, ya - .045 * s, zh)], .042 * s, pick(20, 9, 5)))
    for y in (.045 * s, -.045 * s):
        out.append(X.slab("CYLINDER EAR", "body", rounded([(xh + .045 * s, zh - .045 * s), (xh + .045 * s, zh + .05 * s), (xt - .03 * s, zt + .045 * s), (xt - .045 * s, zt - .035 * s)], .035 * s, pick(4, 1, 1)), SIDE, y - .010 * s, y + .010 * s, 0))
    out.append(tube("CYLINDER PIN", "castiron", [(xt, -.07 * s, zt), (xt, .07 * s, zt)], .022 * s, pick(12, 6, 4)))
    # the foot of the cylinder that slides the blade
    y = -.95 * s
    if X.near():
        ye, z = ya + .5 * p["gap"], p["zs"] - .078 * s
        out.append(rbox("SLIDE ARM", "castiron", (.055 * s, 1.0 * s - ye, .045 * s), (xh + .035 * s, -(1.0 * s + ye) / 2, z), 0, 0))
        out.append(tube("CYLINDER PIN", "castiron", [(p["xs"], y, z), (p["xs"], y, p["zs"] + .045 * s)], .020 * s, pick(12, 6, 4)))
    return Model(out)


@drawn
def blade(v):
    """The blade: a hollow plate, its bolted edge and end bits, two rails behind it, the ear of the sliding cylinder."""
    p = lay(v)
    s, h, H, xh = p["s"], p["high"], p["blade"] / 2, p["xh"]
    n = pick(20, 9, 4)
    F = face(p, n)
    t = .024 * s
    B = X.shifted(F, t)
    if B[n // 2, 0] > F[n // 2, 0]:
        B = X.shifted(F, -t)
    out = [X.slab("BLADE", "body", K._ccw(np.concatenate([F, B[::-1]])), SIDE, -H, H, 0)]
    e = .20 * h
    k = int(np.searchsorted(F[:, 1], e))
    E = np.vstack([F[:k], [[np.interp(e, F[:, 1], F[:, 0]), e]]])
    way = -1 if B[n // 2, 0] < F[n // 2, 0] and X.shifted(F, t)[n // 2, 0] < F[n // 2, 0] else 1
    Eo = X.shifted(E, way * .019 * s)
    if X.near():
        m = max(2, round(2 * H / 1.1))
        ys = np.linspace(-H + .17 * s, H - .17 * s, m + 1)
        for a, b in zip(ys, ys[1:]):
            out.append(X.slab("CUTTING EDGE", "worn", K._ccw(np.concatenate([Eo + [0, -.012], E[::-1] + [0, -.012]])), SIDE, a + .002, b - .002, 0))
            for y in np.linspace(a + .08, b - .08, max(2, round((b - a) / .17))) if K.close() else ():
                x = float(np.interp(.70 * e, Eo[:, 1], Eo[:, 0]))
                d = float(np.interp(.80 * e, Eo[:, 1], Eo[:, 0])) - x
                out += X.screw((x - .002, y, .70 * e - .012), (.1 * e, 0, -d), .017 * s, "castiron", washer=False)
        for q in BOTH:
            out.append(X.slab("END BIT", "worn", K._ccw(np.concatenate([Eo + [0, -.018], E[::-1] + [0, -.018]])), SIDE, *sorted((q * (H - .17 * s), q * (H + .010 * s))), 0))
    xb = lambda z: float(np.interp(z, B[:, 1], B[:, 0]))              # noqa: E731
    for z in (.18 * h, .68 * h):                                      # the rails
        x = xh + .095 * s
        for y in np.linspace(-H + .30 * s, H - .30 * s, max(4, round(2 * H / .75))) if X.near() else ():
            out.append(rbox("RAIL FOOT", "body", (xb(z) - x + .02 * s, .07 * s, .055 * s), ((xb(z) + x) / 2, y, z), 0, 0))
        out.append(rbox("BLADE RAIL", "steel", (.034 * s, 2 * H - .36 * s, .055 * s), (x, 0, z), 0, 0) if X.near() else rbox("BLADE RAIL", "steel", (xb(z) - x + .03 * s, 2 * H - .36 * s, .055 * s), ((x + xb(z)) / 2, 0, z), 0, 0))
    y = 1.20 * s                                                      # the sliding cylinder's ear
    x, zs = p["xs"], p["zs"]
    if X.near():
        for z in (zs - .050 * s, zs + .050 * s):
            out.append(X.slab("CYLINDER EAR", "body", rounded([(xb(zs) + .004, y - .10 * s), (xb(zs) + .004, y + .10 * s), (x - .045 * s, y + .045 * s), (x - .045 * s, y - .045 * s)], [.0, .0, .04 * s, .04 * s], pick(4, 1, 1)), TOP, z - .010 * s, z + .010 * s, 0))
        out.append(tube("CYLINDER PIN", "castiron", [(x, y, zs - .066 * s), (x, y, zs + .066 * s)], .020 * s, pick(12, 6, 4)))
        out.append(X.slab("BLADE TOP", "body", K._ccw(np.array(rounded([(F[-1][0] + .008 * s, h - .03 * s), (F[-1][0] + .008 * s, h + .004), (B[-1][0] - .028 * s, h + .004), (B[-1][0] - .028 * s, h - .03 * s)], .008 * s, 3))), SIDE, -H + .002, H - .002, 0))
    m = Model(out)
    m.boxes = [((.09 * s, 2 * H, h), (float(F[:, 0].mean()), 0, h / 2))]
    return m


# --------------------------------------------------------------------------------------------- how it moves
def limits(v) -> dict:
    """How far it goes on this machine. The blade turns until it comes too near the front wheels as they steer."""
    p = lay(v)
    s = p["s"]
    y = v.width / 2 + .08 * s
    free = -p["edge"] - (math.hypot(v.tyre_r, v.tyre_w / 2) + .10 * s)
    return {"raise": (round(-.35 * s, 2), round(.43 * s - .32 * max(0.0, p["d"] - .25 * s), 2)), "turn": min(48.0, float(math.floor(math.degrees(math.atan2(free, y))))), "side": round(.45 * s, 2)}


def rig(v, base) -> Rig:
    p, g, f = lay(v), limits(v), {i: getattr(v, i) for i in ASKS}
    s, x0, z0, cx, zr, xe, h = p["s"], p["ball"], p["zb"], p["circle"], p["zr"], p["edge"], p["high"]
    R, a0 = math.hypot(xe - x0, z0), math.atan2(-z0, xe - x0) % (2 * math.pi)
    up = lambda q: math.degrees(math.pi - math.asin(max(-1, min(1, (q["raise"] - z0) / R))) - a0)       # noqa: E731
    N = lambda i, name, on, at, how, val, way=(0.0, 0.0, 0.0): Node(i, name, on, tuple(round(c, 4) for c in at), how, val, way)     # noqa: E731
    nodes = [N("drawbar_lift", "Drawbar lifted", base, (x0, 0, z0), "y", lambda q, at: up(q)), N("drawbar", "Drawbar", "drawbar_lift", (x0, 0, z0), "x", lambda q, at: q["tilt"]), N("ring", "Ring", "drawbar", (cx, 0, zr), "z", lambda q, at: q["turn"]),
             N("guides", "Blade's guides", "ring", (p["xh"], 0, p["zh"]), "y", lambda q, at: -q["tip"]), N("blade", "Blade", "guides", (xe, 0, 0), "slide", lambda q, at: q["side"], (0.0, 1.0, 0.0))]
    puts = [Put("grader_drawbar", f, "drawbar", kind="arm"), Put("grader_ring", f, "ring", kind="arm"), Put("blade_guides", f, "guides", kind="arm"), Put("grader_blade", f, "blade", kind="tool")]
    zt = zr + .115 * s
    zh = p["zt"] + .54 * s
    rams = [Ram(f"lift_{t}", f"Lifting cylinder, {t}", (base, (p["xy"], e * .60 * s, zh)), ("drawbar", (p["xy"], e * p["yl"], zt + .045 * s)), .046 * s, (1, 0, 0)) for e, t in ((1, "left"), (-1, "right"))]
    xs = p["xy"] - .255 * s
    rams.append(Ram("sway", "Cylinder that holds the drawbar sideways", (base, (xs, -.385 * s, p["zt"] - .36 * s)), ("drawbar", (xs, .41 * s, zt + .135 * s)), .034 * s, (1, 0, 0)))
    rams.append(Ram("tip", "Tipping cylinder", ("ring", (p["xt"], 0, zr - .10 * s)), ("guides", (p["xt"], 0, p["zt_"])), .032 * s))
    rams.append(Ram("side", "Sliding cylinder", ("guides", (p["xs"], -.95 * s, p["zs"])), ("blade", (p["xs"], 1.20 * s, p["zs"])), .028 * s, (0, 0, 1)))
    lines = [hose(f"blade_hose_{k + 1}", "Hose to the blade", base, (base, (cx + p["ring"] - .06 * s, (.06 + .05 * k) * s, z_under(v, p, cx + p["ring"] - .06 * s))), (0, 0, -1), ("drawbar", (cx + .56 * p["ring"], (.18 + .05 * k) * s, zt + .19 * s)), (.3, 0, 1), .012 * s, 1.10) for k in range(2)]
    t = g["turn"]
    moves = [Move("raise", MOVES[0].label, *g["raise"], "m", .01, round(.24 * s, 2)), Move("tilt", MOVES[1].label, -8.0, 8.0, "°", .5), Move("turn", MOVES[2].label, -t, t, "°", 1, min(36.0, t)), Move("tip", MOVES[3].label, -4.0, 30.0, "°", .5), Move("side", MOVES[4].label, -g["side"], g["side"], "m", .01)]
    H = p["blade"] / 2
    return Rig(moves, nodes, puts, rams, lines, ("blade", (xe, 0, .02)), [("blade", (xe - .05, e * H, z)) for e in BOTH for z in (0.0, h)])


def z_under(v, p, x) -> float:
    from .grader_parts import neck
    from .site_shell import z_at
    return round(z_at([(a, b) for a, b in neck(v, p)[1]], x) + .005, 4)


MOVES = (Move("raise", "Blade's edge at", -.42, .55, "m", .01, .24), Move("tilt", "Blade, one side higher", -8.0, 8.0, "°", .5), Move("turn", "Blade turned", -48.0, 48.0, "°", 1, 36), Move("tip", "Blade tipped forward", -4.0, 30.0, "°", .5), Move("side", "Blade slid sideways", -.55, .55, "m", .01))
STANDS = {"half": {"raise": .5}, "up": {"raise": 1.0, "rip": 1.0}, "out": {"raise": (0.0,), "turn": (30.0,), "tilt": (3.0,), "rip": (-.2,)}}
MODULES = (
    Arm("grader_blade", "Blade under the neck", None, weight=1, asks=ASKS, rig=rig, moves=MOVES, head="blade", stands=STANDS, digs=True),
    Shape("grader_drawbar", "Drawbar", drawbar, asks=ASKS), Shape("grader_ring", "Toothed ring", ring, asks=ASKS), Shape("blade_guides", "Blade's guides", guides, asks=ASKS), Shape("grader_blade", "Blade", blade, asks=ASKS))
del m3
