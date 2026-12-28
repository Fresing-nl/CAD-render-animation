"""The big cranes of work ships (task 0890e1): one that turns on a tub – by itself or round a leg of the ship –, with its machine deck, the frame that holds the boom's ropes, a lattice
boom, two hooks, ropes over their sheaves. It is drawn as it stands: how far the boom is up and where it points are choices, so ropes and hooks hang as they would.
"""
import math

import manifold3d as m3
import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K, steel_house as S
from ..cabin import ccw
from ...vehicles.kit import join, part
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from .cranes import X, _stand

G = "Cranes"
E = np.array
UP = E([0, 0, 1.0])


def _k(v) -> float:
    return float(np.clip((v.lift / 1600) ** .36, .52, 1.75))


def _ring(v) -> float:
    """The radius of the ring it turns on."""
    return max(5.8 * _k(v), v.leg + 2.8)


def _plan(v) -> dict:
    """Its main places, the boom lying to +x before it is turned."""
    k, R = _k(v), _ring(v)
    z1 = v.high + 1.7 * k                                                # the machine deck
    hinge = E([1.10 * R, 0, z1 + .9 * k])
    a = math.radians(v.rise)
    d, q = E([math.cos(a), 0, math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])
    H = z1 + max(.27 * v.reach, 3.4 * k + 6)
    return dict(k=k, R=R, z1=z1, hinge=hinge, d=d, q=q, H=H, top=E([-max(.62 * R, v.leg + 2.9 * k), 0, H]), yt=max(.42 * R, v.leg + .35 + 1.1 * k if v.leg else 0), wide=.62 * R, deep=2.5 * k + .012 * v.reach)


def _foot(v, D) -> float:
    """The tub's radius where it stands: inside the rail of the house under it."""
    return min(v.seat - .62, D["R"]) if v.leg else D["R"] * 1.01


def _spin(v, P):
    t = math.radians(v.turn)
    c, s = math.cos(t), math.sin(t)
    P = E(P, float)
    return np.stack([P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c, P[..., 2]], -1)


# ------------------------------------------------------------------------------------------------- the tub
def _tub(v, D, parts, lamps):
    k, R, h = D["k"], D["R"], v.high
    n = v.pick(56, 24, 12)
    tone = "upper" if v.tub == "white" else "crane" if v.tub == "crane" else "casing"
    r0 = _foot(v, D)
    zc = max(.45 * h, h - 2.6 * k)                                        # up to here it is straight, over it it widens to the ring
    prof = [(0, 0), (r0, 0), (r0, zc), (R * 1.03, h - .35 * k), (R * 1.03, h), (0, h)]
    parts.append(F.outward(F.revolve("CRANE TUB", tone, prof, n, "z", 24)))
    parts += [PL.cyl("CRANE RING", "gear", (0, 0, h), (0, 0, h + .42 * k), R * .99, n), PL.cyl("CRANE RING", "steel", (0, 0, h + .42 * k), (0, 0, h + .62 * k), R * 1.05, n)]
    if K.light():
        return
    a = np.linspace(0, 2 * math.pi, 24 if v.close else 12, endpoint=False)
    for t in a:                                                          # knees under the ring, a flange with its bolts
        u = E([math.cos(t), math.sin(t), 0])
        P = [(r0 - .05, zc - .5 * k), (R * 1.03 + .30 * k, h - .30 * k), (R * 1.03 + .30 * k, h - .02), (R * .9, h - .02)]
        V, T = K.arrays(m3.CrossSection([ccw(P)]).extrude(.07 * k + .02))
        A = np.stack([u, UP, np.cross(u, UP)], 1)
        parts.append(F.outward(part("CRANE KNEE", tone, V @ A.T, T, 20)))
    parts.append(F.outward(F.revolve("CRANE FLANGE", tone, [(R * .8, h - .04), (R * 1.03 + .34 * k, h - .04), (R * 1.03 + .34 * k, h + .10 * k), (R * .8, h + .10 * k)], n, "z", 24, closed=True)))
    if v.close:
        m = 48
        parts += [join([PL.cyl("CRANE BOLT", "steel", (R * 1.09 * math.cos(t), R * 1.09 * math.sin(t), h + .10 * k), (R * 1.09 * math.cos(t), R * 1.09 * math.sin(t), h + .20 * k), .075 * k + .02, 6) for t in np.arange(m) * 2 * math.pi / m])]
    # a walk round it half way up, a door, the way up to it
    zw = zc - .6 * k
    w = 1.05
    if zw > (4.4 if v.leg else 2.6):
        ring = [((r0 + w) * math.cos(t), (r0 + w) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 25)]
        c = m3.CrossSection([ccw(ring[:-1])]) - m3.CrossSection.circle(r0 - .05, 32)
        V, T = K.arrays(c.extrude(.10).translate([0, 0, zw - .10]))
        parts.append(part("CRANE WALK", "gear", V, T, 30))
        parts += O.railing([(.99 * x, .99 * y, zw) for x, y in ring], 1.1, 1.7)
        parts += O.cage_ladder((-r0 - .12, 0, .1), (-r0 - .12, 0, zw + 1.0), (-1, 0, 0))
        parts += O.cage_ladder((0, r0 + .12, zw), (0, R * 1.03 + .5 * k, h + .4), (0, 1, 0))
    if h > 3:
        for t in (.9, 3.6):
            u = E([math.cos(t), math.sin(t), 0])
            p = u * (r0 + .01)
            parts += [q.moved(np.stack([u, np.cross(UP, u), UP], 1), p + E([0, 0, .1])) for q in (PL.slab("CRANE DOOR", "gear", -.12, .05, -.42, .42, .1, 2.0, .03), PL.slab("CRANE DOOR FRAME", tone, -.12, .02, -.52, .52, .0, 2.1, .02))]
    lamps += [F.flood(parts, f"flood.tub.{i}", (1.09 * R * math.cos(t), 1.09 * R * math.sin(t), h - .5 * k), (math.cos(t), math.sin(t), -1.2), .5, .4) for i, t in enumerate((.6, -.6, 2.6))]


# ------------------------------------------------------------------------------------------------- the machine deck
def _deck_outline(D):
    R = D["R"]
    return [(-1.85 * R, -.95 * R), (-1.45 * R, -1.32 * R), (.70 * R, -1.32 * R), (1.18 * R, -1.02 * R), (1.18 * R, 1.02 * R), (.70 * R, 1.32 * R), (-1.45 * R, 1.32 * R), (-1.85 * R, .95 * R)]


def _drum(at, r, L, node, n):
    """A big rope drum on its bed, the rope in turns, flanges with ribs, a motor at each end."""
    x, y, z = at
    out = []
    turns = 12
    if PL.plain() or K.light():
        prof = [(0, -L / 2), (r, -L / 2), (r, L / 2), (0, L / 2)]
    else:
        prof = [(0, -L / 2), *[(r * (1 + (.045 if i % 2 else 0)), -L / 2 + L * i / (2 * turns)) for i in range(2 * turns + 1)], (0, L / 2)]
    p = F.outward(F.revolve("CRANE ROPE DRUM", "winch", prof, n, "y", 50, node))
    p.V = p.V + E(at)
    out.append(p)
    for s in (-1, 1):
        out += [PL.cyl("CRANE DRUM FLANGE", "crane", (x, y + s * L / 2, z), (x, y + s * (L / 2 + .12 * r), z), 1.45 * r, n, node), PL.cyl("CRANE MOTOR", "gear", (x, y + s * (L / 2 + .12 * r), z), (x, y + s * (L / 2 + 1.1 * r), z), .55 * r, 14, node)]
        out.append(PL.slab("CRANE DRUM STAND", "crane", x - 1.0 * r, x + 1.0 * r, *sorted((y + s * (L / 2 + .16 * r), y + s * (L / 2 + .40 * r))), z - 1.75 * r, z + .3 * r, .02, node))
        if v_close():
            out += [K.tube("CRANE DRUM RIB", "crane", [(x + .3 * r * math.cos(t), y + s * (L / 2 + .15 * r), z + .3 * r * math.sin(t)), (x + 1.38 * r * math.cos(t), y + s * (L / 2 + .15 * r), z + 1.38 * r * math.sin(t))], .07 * r, 4, node) for t in np.arange(8) * math.pi / 4]
    return out


def v_close() -> bool:
    return F.LEVEL[0] == "close"


def _machine(v, D, up, lamps):
    k, R, z1 = D["k"], D["R"], D["z1"]
    n = "crane_slew"
    n0 = v.pick(48, 20, 10)
    P = _deck_outline(D)
    hole = m3.CrossSection.circle(v.leg + .35, 32) if v.leg else None
    c = m3.CrossSection([ccw(P)])
    c = c - hole if hole else c
    V, T = K.arrays(c.extrude(1.0 * k).translate([0, 0, z1 - 1.0 * k]))
    up += [part("CRANE BED", "crane", V, T, 30, n), F.outward(F.revolve("CRANE SKIRT", "crane", [(R * .62, z1 - 1.6 * k), (R * 1.0, v.high + .64 * k), (R * 1.22, z1 - .98 * k), (R * .62, z1 - .98 * k)], n0, "z", 24, n, closed=True))]
    if not K.light():
        V, T = K.arrays((c.offset(-.12, m3.JoinType.Miter)).extrude(.03).translate([0, 0, z1]))
        up.append(part("CRANE DECK", "deck", V, T, 30, n))
    # the machine rooms on both sides, white, with louvres, doors and what stands on their roofs
    h = 3.1 * min(k, 1.25)
    y0, y1 = max(.60 * R, v.leg + .8), 1.26 * R
    x0, x1 = -1.40 * R, -.10 * R
    tone = "upper"
    for s in (-1, 1):
        a, b = sorted((s * y0, s * y1))
        up.append(PL.slab("CRANE HOUSE", tone, x0, x1, a, b, z1, z1 + h, .08, n))
        if K.light():
            continue
        ys = s * (y1 + .015)
        m = max(2, int((x1 - x0) / 2.0))
        for i in range(m):
            x = x0 + (i + .5) / m * (x1 - x0)
            if i % 3 == 1:
                up += [PL.slab("CRANE DOOR", "gear", x - .43, x + .43, *sorted((ys, ys + s * .04)), z1 + .15, z1 + 2.05, .01, n), PL.slab("CRANE DOOR LAMP", "white", x - .15, x + .15, *sorted((ys, ys + s * .15)), z1 + 2.2, z1 + 2.3, 0, n)]
            else:
                up += [PL.slab("CRANE GRILLE", "dark", x - .72, x + .72, *sorted((ys - s * .02, ys + s * .01)), z1 + .7, z1 + h - .5, 0, n)] + [PL.slab("CRANE GRILLE", tone, x - .74, x + .74, *sorted((ys, ys + s * .10)), z, z + .05, 0, n) for z in np.arange(z1 + .7, z1 + h - .45, .19 if v_close() else .5)]
        up += O.railing([(x0 + .1, a + .1, z1 + h), (x1 - .1, a + .1, z1 + h), (x1 - .1, b - .1, z1 + h), (x0 + .1, b - .1, z1 + h), (x0 + .1, a + .1, z1 + h)], 1.05, 1.7, n)
        for i in range(2):
            x = x0 + (.28 + .42 * i) * (x1 - x0)
            up += [PL.rbox("CRANE COOLER", "white", (1.7, 1.5, .9), (x, (a + b) / 2, z1 + h + .45), .05, 1, n), PL.cyl("CRANE FAN", "dark", (x, (a + b) / 2, z1 + h + .9), (x, (a + b) / 2, z1 + h + .93), .55, 16, n)]
        up += [K.tube("CRANE EXHAUST", "steel", [(x0 + .6, (a + b) / 2, z1 + h), (x0 + .6, (a + b) / 2, z1 + h + 1.5), (x0 + .1, (a + b) / 2, z1 + h + 1.9)], .16, 7, n)] if s > 0 else [PL.cyl("CRANE TANK", "yellow", (x0 + .3, (a + b) / 2, z1 + h + .45), (x0 + 2.0, (a + b) / 2, z1 + h + .45), .42, 14, n)]
    # three drums behind the leg: boom, main hook, small hook
    if not K.light():
        L = 2 * y0 - 1.9 * k
        for i, (x, r) in enumerate(((-1.55 * R, .80 * k), (-1.12 * R, .74 * k), (-.72 * R, .60 * k))):
            if x + 1.5 * r > -v.leg - .4 and v.leg:
                continue
            up += _drum((x, 0, z1 + 1.75 * r), r, L * .86, n, v.pick(26, 12, 6))
    # the weight at the back
    up.append(PL.slab("CRANE WEIGHT", "gear", -2.02 * R, -1.80 * R, -.92 * R, .92 * R, z1 - 1.5 * k, z1 + 1.1 * k, .06, n))
    if not K.light():
        up += O.railing([(x * .985, y * .985, z1 + .03) for x, y in P[3:] + P[:4]][:0] + [(x * .985, y * .985, z1 + .03) for x, y in (P[4], P[5], P[6], P[7])], 1.1, 1.6, n) + O.railing([(x * .985, y * .985, z1 + .03) for x, y in (P[3], P[2], P[1], P[0])], 1.1, 1.6, n)
        up += [PL.slab("CRANE RIB", "crane", x - .06, x + .06, *sorted((s * 1.18 * R, s * 1.325 * R)), z1 - .95 * k, z1 - .02, .01, n) for x in np.linspace(-1.35 * R, .62 * R, 9) for s in (-1, 1)]
        up += [PL.slab("CRANE HAZARD", "yellow" if i % 2 else "black", *sorted((-2.03 * R, -2.01 * R)), y - .23 * R / 2, y + .23 * R / 2, z1 + .55 * k, z1 + 1.0 * k, 0, n) for i, y in enumerate(np.linspace(-.80 * R, .80 * R, 8))]
    # the driver's cab in front, to starboard, on a bracket, its way there
    s = -1
    c = E([.80 * R, s * (1.32 * R + 1.15), z1 - .6])
    up += O.crane_cab(c, 0, n, "upper") + [PL.slab("CRANE CAB BED", "crane", c[0] - 1.35, c[0] + 1.0, c[1] - 1.05, c[1] + 1.6, c[2] - .26, c[2] - .04, .02, n)]
    if not K.light():
        up += [O.beam("CRANE CAB ARM", "crane", (c[0] - .8, s * 1.25 * R, z1 - .9 * k), (c[0] - .8, c[1] - .4, c[2] - .2), .22, .5, .22, .25, n), O.beam("CRANE CAB ARM", "crane", (c[0] + .5, s * 1.05 * R, z1 - .9 * k), (c[0] + .5, c[1] - .4, c[2] - .2), .22, .5, .22, .25, n)]
    lamps += [F.flood(up, f"flood.machine.{i}", (.95 * R, y, z1 - .2 * k), (1, 0, -.9), .55, .42) for i, y in enumerate((-.6 * R, .6 * R))]


# ------------------------------------------------------------------------------------------------- the frame over it
def _frame(v, D, up, lamps):
    k, R, z1, H = D["k"], D["R"], D["z1"], D["H"]
    n, tone = "crane_slew", "crane"
    top = D["top"]
    w = 1.5 * k
    yt = D["yt"]
    for s in (-1, 1):
        a, t = E([.86 * R, s * .92 * R, z1 - .1]), top + E([0, s * yt, 0])
        b = E([-1.52 * R, s * .92 * R, z1 - .1])
        up += [O.beam("CRANE FRAME", tone, a, t, w, 1.35 * w, .72 * w, 1.0 * w, n), O.beam("CRANE FRAME", tone, b, t, .72 * w, .9 * w, .6 * w, .75 * w, n)]
        if K.light():
            continue
        up += [PL.rbox("CRANE FRAME FOOT", tone, (1.9 * w, 1.35 * w, .7 * w), a + E([0, 0, .3 * w]), .05, 1, n), PL.rbox("CRANE FRAME FOOT", tone, (1.5 * w, 1.1 * w, .6 * w), b + E([0, 0, .25 * w]), .05, 1, n)]
        up += [PL.cyl("CRANE PIN", "steel", p - E([0, .8 * w, -.35 * w]), p + E([0, .8 * w, .35 * w]), .22 * w, 14, n) for p in (a, b)]
        for q in (.36, .68):                                            # plates where the cross beams meet it
            p = a + (t - a) * q
            g = (t - a) / np.linalg.norm(t - a)
            c = np.cross([0, 1.0, 0], g)
            c /= np.linalg.norm(c)
            up.append(PL.rbox("CRANE GUSSET", tone, (1.5 * w, .92 * w, 1.6 * w), (0, 0, 0), .02, 1).moved(np.stack([c, np.cross(g, c), g], 1), p, n))
    cross = lambda q, back=False: [((E([-1.52 * R if back else .86 * R, s * .92 * R, z1]) * (1 - q) + (top + E([0, s * yt, 0])) * q)) for s in (-1, 1)]           # noqa: E731
    lo = .74 if v.leg else .40                                           # (the leg stands between the front legs up to where they are behind it)
    q0 = (.86 * R + v.leg + .8 + .4 * k) / (.86 * R - top[0]) if v.leg else .4
    up += [O.beam("CRANE FRAME", tone, *cross(min(.9, max(lo, q0))), .55 * w, .8 * w, node=n), O.beam("CRANE FRAME", tone, *cross(.45, True), .45 * w, .6 * w, node=n), O.beam("CRANE FRAME", tone, *cross(1.0), .9 * w, 1.2 * w, node=n)]
    if not K.light():
        a, b = cross(.47, True), cross(.95, True)
        up += [K.tube("CRANE BRACE", tone, [a[i], b[1 - i]], .16 * k, 8, n) for i in (0, 1)]
        g = cross(1.0)                                                  # its head: sheaves for the boom's ropes, a platform, a ladder up the back leg
        m = 4
        up += [O.sheave("CRANE SHEAVE", top + E([.75 * w, y, .35 * w]), (0, 1, 0), .62 * k, .16 * k, n) for y in ([s * (v.leg + .35 + .25 * k + j * .42 * k) for s in (-1, 1) for j in (0, 1)] if v.leg else [(i - (m - 1) / 2) * .19 * R for i in range(m)])] + [PL.cyl("CRANE PIN", "steel", top + E([.75 * w, -yt, .35 * w]), top + E([.75 * w, yt, .35 * w]), .12 * k, 12, n)]
        p = top + E([-1.25 * w, 0, -.75 * w])
        up += [PL.slab("CRANE PLATFORM", "gear", p[0] - .7, p[0] + .7, -yt - .4, yt + .4, p[2] - .08, p[2], 0, n)] + O.railing([(p[0] + .65, -yt - .35, p[2]), (p[0] - .65, -yt - .35, p[2]), (p[0] - .65, yt + .35, p[2]), (p[0] + .65, yt + .35, p[2])], 1.1, 1.5, n)
        f0, f1 = E([-1.52 * R, .92 * R, z1 + .6 * w]), g[1]
        d = (f1 - f0) / np.linalg.norm(f1 - f0)
        o = np.cross(d, [0, 1.0, 0])
        o = o if o[0] < 0 else -o
        up += O.cage_ladder(f0 + o * .62 * w + d * 1.0, f1 + o * .62 * w - d * 1.2 * w, o, n)
        del p
    up += [PL.tube("CRANE POLE", tone, [top + E([0, 0, .6 * w]), top + E([0, 0, .6 * w + 2.6])], .06, 6, n)]
    lamps.append(F.nav(up, "crane.top", "round_red", tuple(top + E([0, 0, .6 * w + 2.8])), d=.28, h=.34))
    up[-1].node = up[-2].node = n


# ------------------------------------------------------------------------------------------------- the boom
def _boom(v, D, lamps):
    k, R, d, q, hinge = D["k"], D["R"], D["d"], D["q"], D["hinge"]
    L, w, h = v.reach, D["wide"], D["deep"]
    n = "crane_boom"
    out = []
    P = lambda s, z=0.0, y=0.0: hinge + d * s + q * z + E([0, y, 0])      # noqa: E731
    tone = ("red", "white") if v.boom == "red_white" else "crane"
    head = "red" if v.boom == "red_white" else "crane"
    s1, s2, s3 = .13 * L, .72 * L, .94 * L
    r = .185 * k + .02
    bays = lambda a, b: max(3, round((b - a) / (1.12 * h)))              # noqa: E731
    # two legs from the pins, lattice each, that meet in the boom
    for s in (-1, 1):
        a, b = P(0, 0, s * .80 * R), P(s1, .0, s * (w / 2 - .22 * w))
        if K.light():
            out.append(O.beam("CRANE BOOM", "red" if v.boom == "red_white" else "crane", a, b, .5 * k, .8 * k, .44 * w, h, n))
        else:
            out += O.lattice("CRANE BOOM", "red" if v.boom == "red_white" else "crane", a + d * .8 * k, b, (.5 * k, .7 * k), (.44 * w, h), 4, r * .85, n, q)
        out += [PL.rbox("CRANE BOOM FOOT", head, (1.5 * k, .5 * k, .8 * k), (0, 0, 0), .05, 1).moved(np.stack([d, [0, 1.0, 0], q], 1), a + d * .55 * k), PL.cyl("CRANE PIN", "steel", a - E([0, .7 * k, 0]), a + E([0, .7 * k, 0]), .24 * k, 16)]
        if not K.light():
            out += [PL.slab("CRANE BOOM LUG", "crane", a[0] - .55 * k, a[0] + .45 * k, a[1] + g - .08, a[1] + g + .08, D["z1"] - .1, a[2] + .45 * k, .03, "crane_slew") for g in (-.42 * k, .42 * k)]
    out += O.lattice("CRANE BOOM", tone, P(s1), P(s2), (w, h), (w * .88, h * .96), bays(s1, s2), r, n, q)
    out += O.lattice("CRANE BOOM", head if v.boom == "red_white" else "crane", P(s2), P(s3), (w * .88, h * .96), (w * .55, h * .62), bays(s2, s3), r * .9, n, q)
    # its head: two plates with the main hook's sheaves between them; before it a short nose for the small hook
    hh = h * .62
    plate = [(s3 - .2, -.5 * hh), (s3 - .2, .5 * hh), (.985 * L, .62 * hh), (L, .1 * hh), (L, -.75 * hh), (s3 + .3 * (L - s3), -.95 * hh)]
    for y in (-.28 * w, .28 * w):
        V, T = K.arrays(m3.CrossSection([ccw(plate)]).extrude(.16 * k))
        A = np.stack([d, q, np.cross(d, q)], 1)
        out.append(F.outward(part("CRANE BOOM HEAD", head, V @ A.T + hinge + E([0, y + .08 * k, 0]), T, 25)))
    out.append(PL.rbox("CRANE BOOM HEAD", "upper" if v.boom == "red_white" else "crane", (.62 * (L - s3), .52 * w, .5 * hh), (0, 0, 0), .05, 1).moved(np.stack([d, [0, 1.0, 0], q], 1), P(s3 + .35 * (L - s3), .12 * hh)))
    m0 = P(L - .55 * k, -.55 * hh)                                       # the main sheaves
    fly = .055 * L
    tip = P(L + fly, .30 * hh)
    out += [O.beam("CRANE NOSE", head, P(L - .1, .35 * hh, y), tip + E([0, y * .5, 0]), .22 * k, .5 * k, .18 * k, .35 * k, n) for y in (-.2 * w, .2 * w)]
    if not K.light():
        out += [K.tube("CRANE NOSE", head, [P(L - .1, -.6 * hh, y), tip + E([0, y * .5, 0])], .10 * k, 8, n) for y in (-.2 * w, .2 * w)]
        out += [O.sheave("CRANE SHEAVE", m0 + E([0, (i - 1.5) * .12 * w, 0]), (0, 1, 0), .78 * k, .22 * k, n) for i in range(4)] + [PL.cyl("CRANE PIN", "steel", m0 - E([0, .33 * w, 0]), m0 + E([0, .33 * w, 0]), .17 * k, 14, n)]
        out += [O.sheave("CRANE SHEAVE", tip, (0, 1, 0), .55 * k, .20 * k, n), O.sheave("CRANE SHEAVE", P(L - .3 * k, .72 * hh), (0, 1, 0), .5 * k, .2 * k, n)]
        # people walk out to the head: a grating between two rails inside the boom
        a, b = s1 + .02 * L, s3 - .01 * L
        z = -.5 * h + .10
        A = np.stack([d, [0, 1.0, 0], q], 1)
        out.append(PL.rbox("CRANE BOOM WALK", "gear", (b - a, .72, .05), (0, 0, 0), 0, 0).moved(A, P((a + b) / 2, z)))
        out += [K.tube("CRANE BOOM RAIL", "rail", [P(a, z + 1.0, y), P(b, z + min(1.0, .5 * hh), y)], .022, 4, n) for y in (-.40, .40)]
        out += [K.tube("CRANE BOOM RAIL", "rail", [P(t, z, y), P(t, z + 1.0, y)], .02, 3, n, caps=False) for t in np.arange(a, b, 4.0 if PL.plain() else 2.0) for y in (-.40, .40)]
        lamps += [_on(F.flood(out, f"flood.boom.{i}", tuple(P(t, -.62 * h)), (.1, 0, -1), .6, .45), out, n) for i, t in enumerate((.35 * L, .66 * L))]
    return out, P, m0, tip, hh


def _on(lamp, parts, node):
    """The lamp just drawn sits on what moves."""
    for p in parts[-3:]:
        if p.name.startswith("LAMP") or p.lamp:
            p.node = node
    return lamp


def _hooks(v, D, P, m0, tip, hh, out, lamps):
    """Ropes: from the drums over the frame's head to the boom and along it, down to both blocks; what hangs on the hook."""
    k, R, L, q = D["k"], D["R"], v.reach, D["q"]
    n = "crane_boom"
    f = D["top"] + E([.75 * 1.5 * k, 0, .35 * 1.5 * k])
    far = P(.88 * L, .5 * D["deep"] * .8 + .55 * k)                       # where the boom hangs in its ropes
    d = far - f
    l = float(np.linalg.norm(d))
    u = d / l
    mid = f + u * .40 * l                                                # two blocks with ropes between them, from there bars to the boom
    r = .030 * k + .014
    ys = [y * .19 * R for y in (-1.5, -.5, .5, 1.5)]
    aft, eyes = [y * .55 for y in ys], [y * .55 for y in ys]
    if v.leg:                                                          # the leg stands up through the frame: the ropes pass it at both sides and come together only ahead of it
        ys = aft = [s * (v.leg + .35 + .25 * k + j * .42 * k) for s, j in ((-1, 1), (-1, 0), (1, 0), (1, 1))]
    sag = 0.0 if v.rise > 55 else .006 * l
    if K.light():
        out += [K.tube("CRANE STAY", "steel", [f + E([0, y, 0]), mid + E([0, m, 0]), far + E([0, e, 0])], .12 * k, 3, n) for y, m, e in ((ys[0], aft[0], eyes[0]), (ys[-1], aft[-1], eyes[-1]))]
    else:
        for y, m, e in zip(ys, aft, eyes):
            out += [O.rope("CRANE BOOM ROPE", f + E([0, y + g * k, .3 * k]), mid + E([0, m + g * .7 * k, 0]), r, sag * .3, n, "steel", 6) for g in (-.16, .16)]
            out.append(O.rope("CRANE STAY", mid + E([0, m, 0]), far + E([0, e, 0]), .050 * k + .02, sag, n, "steel", 8))
            out.append(PL.rbox("CRANE STAY EYE", "crane", (.7 * k, .16 * k, .34 * k), far + E([0, e, -.1 * k]), .02, 1, n))
        out += [PL.rbox("CRANE STAY BLOCK", "crane", (1.2 * k, 2 * aft[-1] + .5 * k, .34 * k), (0, 0, 0), .04, 1, n).moved(np.stack([u, [0, 1.0, 0], np.cross(u, [0, 1.0, 0])], 1), mid)]
        out += [O.beam("CRANE STAY POST", "crane", P(.88 * L, .30 * D["deep"], y), P(.88 * L, .5 * D["deep"] * .8 + .45 * k, y * .9), .25 * k, .35 * k, node=n) for y in (-.16 * D["wide"], .16 * D["wide"])]
        for i, (y, to) in enumerate(((.26 * R, P(L - .3 * k, .72 * hh + .5 * k)), (-.26 * R, tip + q * .55 * k))):      # hoist ropes from the frame's foot along the boom's back
            a = E([-.9 * R, y, D["z1"] + 2.6 * k]) if not v.leg else E([-.2 * R, max(1.06 * v.leg + .9, .34 * R) * (1 if y > 0 else -1), D["z1"] + 3.6 * k])
            b = P(.16 * L, .5 * D["deep"] + .5 * k, y * .8)
            out += [O.rope("HOIST ROPE", a, b, r, .2, n, "steel", 5), O.rope("HOIST ROPE", b, to, r, 0, n, "steel"), PL.cyl("CRANE ROLLER", "gear", b - E([0, .5 * k, .16 * k]), b + E([0, .5 * k, -.16 * k]), .15 * k, 10, n)]
            out += [PL.cyl("CRANE ROLLER", "gear", P(t * L, .5 * D["deep"] + .1 * k, y * .8 * (1 - t) - .35 * k), P(t * L, .5 * D["deep"] + .1 * k, y * .8 * (1 - t) + .35 * k), .11 * k, 8, n) for t in (.34, .52, .70)]
    drop = (3.0 + .4 * k) if v.hook == "none" else max(3.0, _hang(v, D)[0])
    b0, b1 = m0 - E([0, 0, .8 * k + drop]), tip + E([.0, 0, -(2.6 + 1.2 * k)])
    out += O.falls(m0 + E([0, 0, 0]), b0, 8 if not PL.plain() else 4, .48 * D["wide"], r, n) + O.hook_block(b0, 1.25 * k, 6 if v_close() else 4, n, "box" if v.boom == "red_white" else "yellow")
    out += O.falls(tip, b1, 2, .8 * k, r, n) + O.hook_block(b1, .62 * k, 2, n, "yellow")
    if v.hook != "none":
        _hung(v, D, b0 - E([0, 0, 1.25 * k * 2.5]), out, n)
    out.append(PL.tube("LAMP POLE", "white", [tip, tip + E([0, 0, 2.2])], .05, 5, n))
    lamps.append(F.nav(out, "crane.tip", "round_red", tuple(tip + E([0, 0, 2.4])), d=.28, h=.34))
    out[-1].node = out[-2].node = n


def _hang(v, D) -> tuple:
    """(how far the main block hangs under its sheaves, the length of what it holds, its radius)"""
    z = float((D["hinge"] + D["d"] * v.reach)[2]) + v.tall
    if v.hook == "tower":
        L, r = float(np.clip(.42 * v.reach, 14, 42)), float(np.clip(.022 * v.reach, 1.6, 3.6))
    elif v.hook == "piece":
        L, r = float(np.clip(.22 * v.reach, 12, 26)), float(np.clip(.036 * v.reach, 2.4, 4.4))
    else:
        L, r = 9.5 * min(1.3, .7 + .3 * D["k"]), 2.6
    return max(3.0, min(.40 * z, z - 25 - L)) if z > 40 else 3.0, L, r


def _hung(v, D, at, out, n):
    """What hangs on the hook: a tower standing upright in its lifting ring, or a nacelle in its slings."""
    _drop, L, r = _hang(v, D)
    m = v.pick(48, 20, 8)
    if v.hook == "tower":
        top = at - E([0, 0, 2.2 * r])
        out += [PL.cyl("HUNG TOWER", "white", top - E([0, 0, L]), top, r, m, n, r2=.82 * r), PL.cyl("HUNG RING", "yellow", top, top + E([0, 0, .5]), .88 * r, m, n)]
        if not K.light():
            out += [PL.cyl("HUNG FLANGE", "steel", top - E([0, 0, L * t + .06]), top - E([0, 0, L * t - .06]), r * (.82 + .18 * t) + .06, m, n) for t in (.33, .66, 1.0)]
        eyes = [top + E([.85 * r * math.cos(t), .85 * r * math.sin(t), .5]) for t in (.785, 2.356, 3.927, 5.498)]
    elif v.hook == "piece":
        from .work_loads import transition
        c = at - E([0, 0, 2.2 * r + L + 1])
        out += [p.moved(t=c, node=n) for p in transition((0, 0, 0), r, L) if p.name not in ("TRANSITION STAND", "TRANSITION COVER")]
        eyes = [c + E([.9 * r * math.cos(t), .9 * r * math.sin(t), L]) for t in (.785, 2.356, 3.927, 5.498)]
    else:
        from .work_loads import nacelle
        c = at - E([0, 0, 2.1 * r + 4])
        out += [p.moved(t=c, node=n) for p in nacelle(L)]
        eyes = [c + E([x * L, y * r, .52 * .42 * L]) for x in (-.33, .30) for y in (-.5, .5)]
    out += [PL.tube("SLING", "steel", [at, p], .05, 6, n) for p in eyes]


# ------------------------------------------------------------------------------------------------- the whole
def _rest_plan(v, D):
    """The frame its boom lies in at sea, close behind the house: where, how it is turned, how high; None = nothing lies ahead."""
    if getattr(v, "rest", "no") != "yes" or v.ahead <= 5:
        return None
    t = math.radians(_turn(dict(ahead=v.ahead, inboard=v.inboard, side=1 if v.stand == "port" else -1, length=v.length)))
    k, half = D["k"], .5 * D["wide"] + .9 * D["k"]
    x = (v.ahead - 1.6 * k - 5.6 - (1.12 * half + .85 * k) * abs(math.sin(t))) / math.cos(t)
    a = math.radians(3.0)
    s = (x - D["hinge"][0]) / math.cos(a)
    if not .30 * v.reach < s < .90 * v.reach:
        return None
    foot = -(v.tall - (v.depth - v.draught))                             # it stands on her deck, the crane on a jacking house
    return dict(t=t, x=x, half=half, z0=foot, z=float(D["hinge"][2] + s * math.sin(a) - .5 * D["deep"] - .55 * k))


def _rest(v, D, parts, lamps):
    T = _rest_plan(v, D)
    if not T:
        return
    k, y, z0, z = D["k"], T["half"], T["z0"], T["z"]
    out, n, r = [], v.pick(14, 8, 5), .26 * k + .06
    at = lambda q: y * (1.12 - .12 * q)                                  # noqa: E731
    lift = lambda q: z0 + (z - z0) * q                                   # noqa: E731
    for s in (-1, 1):
        for g in (-1, 1):
            out.append(PL.tube("BOOM REST", "upper", [(g * .85 * k, s * at(0), z0), (g * .60 * k, s * at(1), z)], r, n))
        if K.light():
            continue
        out.append(PL.slab("BOOM REST PLATE", "upper", -1.5 * k, 1.5 * k, s * at(0) - .8 * k, s * at(0) + .8 * k, z0, z0 + .08, .01))
        Q = np.linspace(.06, .97, 6)
        for i, (a, b) in enumerate(zip(Q, Q[1:])):
            u = lambda q: (.85 - .25 * q) * k                            # noqa: E731
            out += [PL.tube("BOOM REST BRACE", "upper", [(-u(a), s * at(a), lift(a)), (u(a), s * at(a), lift(a))], .10 * k, 8), PL.tube("BOOM REST BRACE", "upper", [((-1) ** i * u(a), s * at(a), lift(a)), (-(-1) ** i * u(b), s * at(b), lift(b))], .08 * k, 8)]
    if not K.light():
        for g in (-1, 1):                                                # crosses between its two sides
            for a, b in ((.10, .52), (.52, .94)):
                w = lambda q: g * (.85 - .25 * q) * k                    # noqa: E731
                out += [PL.tube("BOOM REST BRACE", "upper", [(w(a), s * at(a), lift(a)), (w(b), -s * at(b), lift(b))], .11 * k, 8) for s in (-1, 1)] + [PL.tube("BOOM REST BRACE", "upper", [(w(b), -at(b), lift(b)), (w(b), at(b), lift(b))], .12 * k, 8)]
        out += O.cage_ladder((-.95 * k - .1, at(0), z0 + .1), (-.72 * k - .1, at(1), z - .2), (-1, 0, .05))
        out += [PL.slab("BOOM REST WALK", "gear", *sorted((g * .7 * k, g * (.7 * k + .9))), -y, y, z - .30 * k - .08, z - .30 * k, 0) for g in (-1, 1)]
        for g in (-1, 1):
            out += O.railing([(g * (.7 * k + .85), -y + .05, z - .30 * k), (g * (.7 * k + .85), y - .05, z - .30 * k)], 1.05, 1.5)
        out += [K.side("BOOM REST HORN", "crane", [(-.45 * k, z), (.45 * k, z), (.2 * k, z + 1.5 * k), (-.2 * k, z + 1.5 * k)], s * y - .14 * k, s * y + .14 * k) for s in (-1, 1)]
    out += [PL.slab("BOOM REST BEAM", "crane", -.62 * k, .62 * k, -y - .3 * k, y + .3 * k, z - .30 * k, z + .30 * k, .02), PL.slab("BOOM REST PAD", "timber", -.5 * k, .5 * k, -.5 * D["wide"] - .2 * k, .5 * D["wide"] + .2 * k, z + .30 * k, z + .50 * k, .02)]
    c, s = math.cos(T["t"]), math.sin(T["t"])
    R = E([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    parts += [q.moved(R, (T["x"] * c, T["x"] * s, 0)) for q in out]


def _crane(v):
    D = _plan(v)
    parts, up, lamps, low = [], [], [], []
    _tub(v, D, parts, low)
    _rest(v, D, parts, low)
    _machine(v, D, up, lamps)
    _frame(v, D, up, lamps)
    boom, P, m0, tip, hh = _boom(v, D, lamps)
    boom = [p if p.node != "body" else p.moved(node="crane_boom") for p in boom]
    _hooks(v, D, P, m0, tip, hh, boom, lamps)
    for p in up:
        p.node = "crane_slew"
    from dataclasses import replace
    move = F.turned([*up, *boom], z=v.turn)
    lamps = low + [replace(q, at=tuple(_spin(v, q.at)), aim=tuple(_spin(v, q.aim))) for q in lamps]
    h = tuple(_spin(v, D["hinge"]))
    ax = tuple(_spin(v, (0, -1.0, 0)))
    moves = {"crane_slew": Move((0, 0, D["z1"]), (0, 0, 1), "turn", -180, 180, title="Crane: slew"), "crane_boom": Move(h, ax, "turn", -v.rise, 82 - v.rise, on="crane_slew", title="Crane: boom")}
    return O.lean(Model(O.merged([*parts, *move]), lamps=lamps, moves=moves, logo=[(tuple(_spin(v, (-.75 * D["R"], s * (1.26 * D["R"] + .12), D["z1"] + 1.6 * D["k"]))), tuple(_spin(v, (0, s, 0))), .9 * D["R"], 1.6 * D["k"]) for s in (1, -1)]))


def _around(v, x0, x1, y0, y1, z0, z1, e) -> list:
    """A room turned with the crane (its box after turning), open round the leg."""
    Q = _spin(v, [(x, y, 0) for x in (x0, x1) for y in (y0, y1)])
    a0, b0 = Q[:, :2].min(0)
    a1, b1 = Q[:, :2].max(0)
    if not v.leg or not e or a0 > e or a1 < -e or b0 > e or b1 < -e:
        return [(a0, a1, b0, b1, z0, z1)]
    m0, m1 = max(a0, -e), min(a1, e)
    out = [(a0, -e, b0, b1, z0, z1), (e, a1, b0, b1, z0, z1), (m0, m1, b0, -e, z0, z1), (m0, m1, e, b1, z0, z1)]
    return [q for q in out if q[1] - q[0] > .01 and q[3] - q[2] > .01]


def _rooms(v):
    D = _plan(v)
    k, R, z1, L = D["k"], D["R"], D["z1"], v.reach
    e = v.leg + .02
    a, b = _foot(v, D) + .1, _foot(v, D) + 1.9
    out = _around(v, -a, a, -a, a, 0, min(4.0, .9 * v.high), e) + (_around(v, -b, b, -b, b, 4.0, v.high * .9, e) if v.high > 4.5 else []) + _around(v, -1.38 * R - .2, 1.38 * R + .2, -1.38 * R - .2, 1.38 * R + .2, v.high * .4, v.high + .7 * k, e)
    out += _around(v, -2.05 * R, 1.35 * R, -1.34 * R - 2.35, 1.40 * R, v.high - .2 * k, z1 + 3.1 * min(k, 1.25) + 2.1, e)
    n = 5
    for i in range(n):                                                  # the frame, narrower towards its head
        q = i / n
        f0, f1 = .98 * R * (1 - q) + (D["top"][0] + 1.7 * k) * q + 1.0 * k, -1.62 * R * (1 - q) + (D["top"][0] - 2.6 * k) * q - .8 * k
        y = .92 * R * (1 - q) + D["yt"] * q + 1.2 * k
        out += _around(v, f1, f0, -y, y, z1 + (D["H"] - z1) * q, z1 + (D["H"] - z1) * (q + 1 / n) + (4.6 * k if i == n - 1 else 0), e)
    m = max(8, int(L / 9))
    h = D["deep"]
    for i in range(m):                                                  # the boom in steps, with its ropes just over it
        s0, s1 = L * i / m - (.6 * k if i == 0 else 0), L * (i + 1) / m
        w = (.85 * R + .7 * k) if i == 0 and s0 < .10 * L else .5 * D["wide"] + .5 * k if s0 > .13 * L else .80 * R
        C = [D["hinge"] + D["d"] * s + D["q"] * z for s in (s0, s1) for z in (-.62 * h - .5 * k, .5 * h + 1.1 * k)]
        x, z = [c[0] for c in C], [c[2] for c in C]
        out += _around(v, min(x), max(x), -w, w, min(z), max(z), e)
    end = D["hinge"] + D["d"] * L
    fly = D["d"] * (.055 * L) + D["q"] * (.3 * .62 * h)
    low = 3.4 + 1.6 * k + 4.6 * k if v.hook == "none" else _hang(v, D)[0] + 5 * k + _hang(v, D)[1] + 2.4 * _hang(v, D)[2] + 6
    rr = .30 * D["wide"] + .5 * k if v.hook == "none" else max(_hang(v, D)[2] * (1.0 if v.hook == "tower" else 2.2), .30 * D["wide"] + .5 * k)
    out += _around(v, end[0] - 1.6 * k - (0 if v.hook == "none" else rr), end[0] + .6 * k + (0 if v.hook == "none" else rr), -rr, rr, end[2] - low - .6 * h, end[2] + .7 * h, 0)
    tip = end + fly
    out += _around(v, end[0] - .6 * k, tip[0] + 1.0 * k, -.6 * k - .1, .6 * k + .1, tip[2] - 2.6 - 4.2 * k, tip[2] + 2.8, 0)
    T = _rest_plan(v, D)
    if T:
        c, s, y = math.cos(T["t"]), math.sin(T["t"]), 1.12 * T["half"] + .85 * k
        Q = [(x * c - g * s, x * s + g * c) for x in (T["x"] - 1.6 * k - .3, T["x"] + 1.6 * k) for g in (-y, y)]
        out.append((min(q[0] for q in Q), max(q[0] for q in Q), min(q[1] for q in Q), max(q[1] for q in Q), T["z0"] + .12, T["z"] + 1.6 * k))
    return tuple(out)


# ------------------------------------------------------------------------------------------------- how it lies at sea
def _rise(f):
    """Level enough to lie over the house."""
    return 3.0 if f["ahead"] > 5 else 6.0


def _high(f):
    """The tub so high that the boom passes over the bridge with some air."""
    k = float(np.clip((_lift(f) / 1600) ** .36, .52, 1.75))
    if f["ahead"] <= 5 or f["up"] <= 0:
        return float(np.clip(.16 * f["beam"], 4, 12))
    need = f["up"] + 2.6 + .62 * (2.5 * k + .012 * _reach(f)) + .5 * k - 2.6 * k - math.tan(math.radians(3.0)) * f["ahead"]
    return float(np.clip(need, 3.2, 26))


def _lift(f):
    return round(float(np.clip((f["beam"] / 44) ** 2.6 * 1600, 250, 5000)) / 50) * 50


def _reach(f):
    return round(float(np.clip(.97 * f["length"], 45, 165)))


def _turn(f):
    """Its boom lies past the mast, not over it, and between the foremost legs."""
    if f["ahead"] <= 5 or not f["inboard"]:
        return 0.0
    a = math.degrees(math.atan2(f["inboard"] + 6.5 + max(0.0, .05 * (92 - f["length"])), f["ahead"] + .06 * f["length"]))
    return round(-f["side"] * min(a, 40.0), 1)


def _mass(v):
    return .62 * v.lift ** .93 + 2.6 * v.reach * _k(v) ** 1.4 + 9 * v.high * _k(v)


OWN = (Number("lift", "Lifts", 200, 6000, 50, "t", True, G), Number("reach", "Boom", 30, 180, 1, "m", True, G), Number("high", "Height of the tub", 2, 30, .5, "m", True, G), Number("rise", "Boom up", 0, 80, 1, "°", True, G),
       Number("turn", "Boom to port (to starboard: below 0)", -180, 180, 1, "°", True, G), Field("boom", "Boom", (Option("red_white", "Red and white"), Option("one", "In the crane's colour", .6)), True, G),
       Field("tub", "Tub", (Option("white", "White"), Option("crane", "In the crane's colour", .5), Option("hull", "In her side's colour", .4)), True, G),
       Field("hook", "On the hook", (Option("none", "Nothing"), Option("tower", "Turbine tower", 0), Option("nacelle", "Turbine head", 0), Option("piece", "Yellow foundation piece", 0)), True, G))
AUTO = {"lift": _lift, "reach": _reach, "high": _high, "rise": _rise, "turn": _turn}
SIDES = Field("stand", "Stands", (Option("starboard", "Starboard side"), Option("port", "Port side")), True, G)
LEG_CRANE = Thing("leg_crane", "Big crane round a leg", _crane, normal=2.6, close=1.6, where="crane", most=1, rides=True, ships=(70, 190), over=True, weight=0, asks=("leg", "seat", "tall", "ahead", "inboard", "length", "depth", "draught"), size=lambda v: (2 * _ring(v), 2 * _ring(v), _plan(v)["H"] + 4), rooms=_rooms, far="crane",
                  needs=(("leg", "Big crane round a leg: she has no legs"),), mass=_mass, high=lambda v: v.high + 6 * _k(v), fields=(SIDES, Field("end", "Which leg", (Option("aft", "The hindmost"), Option("fore", "The foremost", 0)), True, G), Field("rest", "Frame its boom rests in", (Option("yes", "Yes"), Option("no", "No", .2)), True, G), *OWN), auto=AUTO)
TUB_CRANE = Thing("tub_crane", "Big crane on its tub", _crane, normal=2.6, close=1.5, where="crane", onward=True, likes=.2, most=2, ships=(70, 260), over=True, weight=0, asks=("leg", "seat", "tall"), size=lambda v: (2.3 * _ring(v), 2.3 * _ring(v), _plan(v)["H"] + 4), rooms=_rooms, far="crane",
                  mass=_mass, high=lambda v: v.high + 6 * _k(v), fields=(_stand("starboard"), X, *OWN), auto=AUTO)
MODULES = (LEG_CRANE, TUB_CRANE)
