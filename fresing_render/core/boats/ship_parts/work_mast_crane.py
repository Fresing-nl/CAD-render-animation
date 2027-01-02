"""The one large crane of a construction ship (task 0890e1): a foot that grows out of the deck and narrows to a ring, a tall mast on it that stands still, round it a machine deck that turns
with the boom – two plate girders joined by tubes –, held by a fan of ropes from the mast's head. Drawn as it stands, like the other big cranes: how far the boom is up is a choice.
"""
import math
from dataclasses import replace

import manifold3d as m3
import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K
from ..cabin import ccw
from ...vehicles.kit import part
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from .cranes import X, _stand
from .work_cranes import G, UP, _drum, _hang, _hung, _k, _on, _spin, v_close

E = np.array
FLAT = E([0, 1.0, 0])
REST = 4.0                                                              # degrees the boom is up when it lies in its rest


def _plan(v) -> dict:
    """Its main places, the boom lying to +x before it is turned."""
    k = _k(v)
    R = 4.1 * k                                                          # the ring's radius (3,000 t: 5.1 m; foot 14.6 m square, mast 7.2 m thick at its foot – measured on an owner's drawing)
    z1 = v.high + 2.2 * k                                                # the machine deck
    hinge = E([1.62 * R, 0, z1 + .55 * k])
    a = math.radians(v.rise)
    d, q = E([math.cos(a), 0, math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])
    H = v.high + v.mast
    return dict(k=k, R=R, z1=z1, hinge=hinge, d=d, q=q, H=H, B=1.42 * R, r0=.70 * R, r1=.53 * R, wide=.95 * R, deep=2.1 * k + .014 * v.reach)


def _tone(v):
    return {"white": "upper", "crane": "crane", "hull": "casing"}[v.foot]


# ------------------------------------------------------------------------------------------------- the foot and the mast
def _ring_of(D, z, h):
    """The foot's outline at a height: a square with round corners at the deck, a circle at the ring."""
    q = min(1.0, max(0.0, (z / h - .52) / .44))
    b = D["B"] * (1 - q) + 1.03 * D["R"] * q
    p = 9.0 * (1 - q) ** 2 + 2.0 * (1 - (1 - q) ** 2)                                        # (a power curve: 2 = a circle, 7 = nearly a square)
    a = np.linspace(0, 2 * math.pi, 16 if K.light() else 32 if PL.plain() else 64, endpoint=False) + math.pi / 64
    c, s = np.cos(a), np.sin(a)
    r = b / (np.abs(c) ** p + np.abs(s) ** p) ** (1 / p)
    return np.stack([r * c, r * s, np.full(len(a), z)], 1)


def _foot(v, D, parts, many, lamps):
    k, R, h, B = D["k"], D["R"], v.high, D["B"]
    tone = _tone(v)
    zs = np.linspace(0, h, 4 if K.light() else 8 if PL.plain() else 14)
    parts.append(O.lofted("CRANE FOOT", tone, [_ring_of(D, z, h) for z in zs], 28))
    n = v.pick(56, 24, 12)
    parts += [PL.cyl("CRANE RING", tone, (0, 0, h - .1), (0, 0, h + .5 * k), 1.10 * R, n), PL.cyl("CRANE RING", "steel", (0, 0, h + .5 * k), (0, 0, h + .9 * k), 1.02 * R, n)]
    if K.light():
        return
    parts += [PL.slab("CRANE FOOT PLATE", tone, -B - .45, B + .45, -B - .45, B + .45, 0, .10, .02)]
    for z in (.30 * h, .62 * h):                                         # girders round it, seen as lines in the plates
        P = _ring_of(D, z, h)
        c = m3.CrossSection([ccw([tuple(q[:2] * 1.012) for q in P])]) - m3.CrossSection([ccw([tuple(q[:2] * .97) for q in P])])
        V, T = K.arrays(c.extrude(.12).translate([0, 0, z]))
        parts.append(part("CRANE FOOT BAND", tone, V, T, 30))
    for s in (-1, 1):                                                    # knees at the deck, doors, louvres
        parts += [K.side("CRANE KNEE", tone, [(s * (B - .05), .1), (s * (B + 1.1), .1), (s * (B - .05), 1.9)], y - .03, y + .03) for y in np.linspace(-.7 * B, .7 * B, 5)]
    many += K.door((-B - .01, -.45 * B, .1), math.pi) + K.door((.35 * B, B + .01, .1), math.pi / 2) + K.door((-.2 * B, -B - .01, .1), -math.pi / 2)
    for x in (-.45 * B, .60 * B):
        for s in (-1, 1):
            parts += F.louvre((x, s * B, 1.2), 1.5, 1.7, 90 * s, 9, tone)
    # the way up: flights along the back wall with landings, then a ladder on
    wall = lambda z: float(-_ring_of(D, z, h)[:, 0].min())              # noqa: E731
    m = max(1, int(.80 * h / 2.9))
    for i in range(m):
        z0, z = .1 + 2.9 * i, 2.9 * (i + 1)
        x, w = -wall(z0) - .02, .56 * B - .035 * B * i
        a, e = (-w, w) if i % 2 else (w, -w)
        s = 1 if e > a else -1
        g0 = .15 + .9 * (i % 2)                        # one flight beside the next, so that nobody walks into the one above
        parts.append(PL.slab("CRANE LANDING", "gear", x - 2.05, -wall(z) + .1, *sorted((e - s * .5, e + s * 1.1)), z - .08, z, 0))
        parts += [PL.slab("LANDING BRACKET", tone, x - 1.0, -wall(z - .3) + .1, e + s * g - .04, e + s * g + .04, z - .55, z - .08, 0) for g in (-.3, .9)]
        many += K.guard([(x - .05, e + s * 1.05, z), (x - 2.0, e + s * 1.05, z), (x - 2.0, e - s * .45, z)])
        st = max(6, int((z - z0) / .24))
        parts += [PL.tube("LADDER CHEEK", tone, [(x - g0 - g, a, z0), (x - g0 - g, e - s * .5, z)], .055, 5) for g in (0, .8)] + [PL.tube("LADDER RAIL", "rail", [(x - g0 - g, a, z0), (x - g0 - g, a, z0 + 1), (x - g0 - g, e - s * .5, z + 1), (x - g0 - g, e - s * .5, z)], .022, 4) for g in (0, .8)]
        parts += [PL.slab("LADDER STEP", "gear", x - g0 - .8, x - g0, a + (e - s * .5 - a) * (j + .5) / st - .12, a + (e - s * .5 - a) * (j + .5) / st + .12, z0 + (z - z0) * (j + .5) / st, z0 + (z - z0) * (j + .5) / st + .03, 0) for j in range(st)]
    z, y0 = 2.9 * m, e + s * 1.1 - s * 3.6                              # the last landing leads to a porch in the wall: from there one climbs inside
    x = -wall(z) - .25
    parts += [PL.slab("CRANE LANDING", "gear", x - 1.1, -wall(z) + .1, *sorted((e - s * .5, y0)), z - .08, z, 0), PL.slab("CRANE PORCH", tone, x, -wall(z) + 1.2, y0 + s * 1.0 - .8, y0 + s * 1.0 + .8, z, z + 2.35, .03)]
    many += K.guard([(x - 1.05, y0 + s * .05, z), (x - .05, y0 + s * .05, z)]) + K.door((x - .01, y0 + s * 1.0, z), math.pi)
    lamps += [F.flood(parts, f"flood.foot.{i}", (1.12 * R * math.cos(t), 1.12 * R * math.sin(t), h - .3), (math.cos(t), math.sin(t), -1.3), .55, .42) for i, t in enumerate((.7, -.7, 2.45, -2.45))]


def _mast(v, D, parts, lamps):
    k, R, h, H, r0, r1 = D["k"], D["R"], v.high, D["H"], D["r0"], D["r1"]
    n = v.pick(48, 20, 10)
    tone = "upper" if v.tall_mast == "white" else "crane"
    parts.append(PL.cyl("CRANE MAST", tone, (0, 0, h + .5 * k), (0, 0, H), r0, n, r2=r1))
    if K.light():
        return
    at = lambda z: r0 + (r1 - r0) * (z - h) / (H - h)                    # noqa: E731
    for q in (.16, .34, .52, .70, .86):                                  # rings where its lengths meet
        z = h + q * (H - h)
        parts.append(PL.cyl("CRANE MAST RING", tone, (0, 0, z - .09), (0, 0, z + .09), at(z) + .07, n))
    z = D["z1"] + 3.4 * k
    step = max(8.0, .24 * (H - h))
    t, i = math.radians(128), 0
    u = E([math.cos(t), math.sin(t), 0])
    while z < H - 4.5 * k:                                               # a ladder in stretches, a platform between
        e = min(z + step, H - 3.2 * k)
        parts += O.cage_ladder(tuple(u * (at(z) + .16) + UP * z), tuple(u * (at(e) + .16) + UP * e), tuple(u))
        a = np.linspace(t - .75, t + .75, 7)
        c = m3.CrossSection([ccw([(1.0 * (at(e) + 1.5) * math.cos(b), (at(e) + 1.5) * math.sin(b)) for b in a] + [(.9 * at(e) * math.cos(b), .9 * at(e) * math.sin(b)) for b in a[::-1]])])
        V, T = K.arrays(c.extrude(.08).translate([0, 0, e - .10]))
        parts.append(part("CRANE PLATFORM", "gear", V, T, 30))
        parts += O.railing([((at(e) + 1.42) * math.cos(b), (at(e) + 1.42) * math.sin(b), e) for b in a], 1.1, 1.4)
        z, i = e, i + 1
    lamps += [F.flood(parts, f"flood.mast.{i}", (at(q) * math.cos(b), at(q) * math.sin(b), q), (math.cos(b), math.sin(b), -1.0), .6, .45) for i, (b, q) in enumerate(((.5, h + .45 * (H - h)), (-.5, h + .45 * (H - h)), (2.8, h + .62 * (H - h))))]


def _rest_plan(v, D) -> dict:
    """The towers the boom lies on at sea: near its head, on the way it points then – over the middle of the deck."""
    a = math.radians(REST)
    side = 1 if v.stand == "port" else -1 if v.stand == "starboard" else 0
    t = -side * math.atan2(v.inboard, 1.1 * v.reach)
    s = .90 * v.reach
    k, h = D["k"], .72 * D["deep"]
    return dict(t=t, x=D["hinge"][0] + s * math.cos(a), z=float(D["hinge"][2] + s * math.sin(a) - .5 * h - .55 * k), y=.30 * D["R"] + 1.9 * k)


def _rest(v, D, parts, lamps):
    k, T = D["k"], _rest_plan(v, D)
    out, z, y = [], T["z"], T["y"]
    tone = "casing"
    for s in (-1, 1):
        def ring(q, a, b):
            return [(x, s * y * (1 + .10 * (1 - q)) + g, q * z) for x, g in ((-a, -b), (a, -b), (a, b), (-a, b))]
        out += [O.lofted("BOOM REST", tone, [ring(0, 1.7 * k, .72 * k), ring(.55, 1.45 * k, .62 * k), ring(1.0, .85 * k, .50 * k)], 25), O.lofted("BOOM REST", "crane", [ring(1.0, .85 * k, .50 * k), ring(1 + 1.7 * k / z, .55 * k, .34 * k)], 25)]
        if K.light():
            continue
        out += [K.side("BOOM REST KNEE", tone, [(g * 1.60 * k, 0), (g * 2.6 * k, 0), (g * 1.55 * k, 1.8 * k)], s * 1.1 * y - .05, s * 1.1 * y + .05) for g in (-1, 1)] + [PL.slab("BOOM REST PLATE", tone, -2.8 * k, 2.8 * k, s * 1.1 * y - 1.1 * k, s * 1.1 * y + 1.1 * k, 0, .08, .01)]
        for q in np.arange(.14, .97, .14):                               # ribs across its faces
            a = float(np.interp(q, (0, .55, 1), (1.7, 1.45, .85))) * k
            b = float(np.interp(q, (0, .55, 1), (.72, .62, .50))) * k
            out.append(PL.slab("BOOM REST RIB", tone, -a - .04, a + .04, s * y * (1 + .10 * (1 - q)) - b - .04, s * y * (1 + .10 * (1 - q)) + b + .04, q * z - .05, q * z + .05, 0))
        out += O.cage_ladder((-1.78 * k, s * 1.1 * y, .1), (-1.0 * k, s * y, z - .1), (-1, 0, .05)) if s > 0 else []
    out += [O.beam("BOOM REST", "crane", (0, -y, z - .45 * k), (0, y, z - .45 * k), 1.3 * k, .9 * k), PL.slab("BOOM REST PAD", "timber", -.7 * k, .7 * k, -.30 * D["R"] - .5 * k, .30 * D["R"] + .5 * k, z, z + .45 * k, .03)]
    if not K.light():
        out += [O.beam("BOOM REST", tone, (0, -1.04 * y, .50 * z), (0, 1.04 * y, .50 * z), .8 * k, .7 * k), PL.tube("BOOM REST", tone, [(0, -1.03 * y, .52 * z), (0, 0, z - .8 * k)], .22 * k, 10), PL.tube("BOOM REST", tone, [(0, 1.03 * y, .52 * z), (0, 0, z - .8 * k)], .22 * k, 10)]
        for g in (-1, 1):
            out += [PL.slab("CRANE PLATFORM", "gear", *sorted((g * .7 * k, g * (.7 * k + 1.1))), -y, y, z - .5 * k, z - .5 * k + .08, 0)] + O.railing([(g * (.7 * k + 1.05), -y + .1, z - .5 * k + .08), (g * (.7 * k + 1.05), y - .1, z - .5 * k + .08)], 1.1, 1.5)
        lamps.append(F.flood(out, "flood.rest", (-.8 * k - 1.0, 0, z - .6 * k), (-1, 0, -1.1), .6, .45))
    c, s = math.cos(T["t"]), math.sin(T["t"])
    R = E([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    parts += [p.moved(R, (T["x"] * c, T["x"] * s, 0)) for p in out]
    if not K.light():
        q = lamps[-1]
        lamps[-1] = replace(q, at=tuple(R @ q.at + E([T["x"] * c, T["x"] * s, 0])), aim=tuple(R @ q.aim))


# ------------------------------------------------------------------------------------------------- what turns
def _turns(v, D, up, lamps):
    """The machine deck round the mast's foot: a ring beam with a skirt, houses, drums, the driver's cab; the lugs that hold the boom."""
    k, R, z1 = D["k"], D["R"], D["z1"]
    n, m = "crane_slew", v.pick(48, 24, 12)
    r = D["r0"] + .30
    P = [(-1.95 * R, -.85 * R), (-1.45 * R, -1.42 * R), (.55 * R, -1.42 * R), (1.66 * R, -1.22 * R), (1.66 * R, 1.22 * R), (.55 * R, 1.42 * R), (-1.45 * R, 1.42 * R), (-1.95 * R, .85 * R)]
    c = m3.CrossSection([ccw(P)]) - m3.CrossSection.circle(r, m)
    V, T = K.arrays(c.extrude(.9 * k).translate([0, 0, z1 - .9 * k]))
    up += [part("CRANE BED", "crane", V, T, 30, n), F.outward(F.revolve("CRANE SKIRT", "crane", [(r, v.high + .92 * k), (1.06 * R, v.high + .92 * k), (1.40 * R, z1 - .88 * k), (r, z1 - .88 * k)], m, "z", 24, n, closed=True))]
    if K.light():
        up += [PL.slab("CRANE HOUSE", "upper", -1.8 * R, -.2 * R, *sorted((s * .98 * R, s * 1.36 * R)), z1, z1 + 3.0, 0, n) for s in (-1, 1)]
        return
    V, T = K.arrays(c.offset(-.12, m3.JoinType.Miter).extrude(.03).translate([0, 0, z1]))
    up.append(part("CRANE DECK", "deck", V, T, 30, n))
    # a band round the mast that takes the boom's thrust
    up.append(F.outward(F.revolve("CRANE COLLAR", "crane", [(r - .12, z1), (r + .75 * k, z1), (r + .35 * k, z1 + 1.5 * k), (r - .12, z1 + 1.5 * k)], m, "z", 24, n, closed=True)))
    h = 3.0 * min(k, 1.25)
    for s in (-1, 1):                                                    # winch houses at both sides
        a, b = sorted((s * .92 * R, s * 1.36 * R))
        x0, x1 = -1.40 * R, .10 * R
        up.append(PL.slab("CRANE HOUSE", "upper", x0, x1, a, b, z1, z1 + h, .08, n))
        ys = s * (1.36 * R + .015)
        for i in range(max(2, int((x1 - x0) / 2.1))):
            x = x0 + 1.05 + 2.1 * i
            if x > x1 - .8:
                break
            if i % 3 == 1:
                up += [PL.slab("CRANE DOOR", "gear", x - .43, x + .43, *sorted((ys, ys + s * .04)), z1 + .15, z1 + 2.05, .01, n)]
            else:
                up += [PL.slab("CRANE GRILLE", "dark", x - .72, x + .72, *sorted((ys - s * .02, ys + s * .01)), z1 + .7, z1 + h - .5, 0, n)] + [PL.slab("CRANE GRILLE", "upper", x - .74, x + .74, *sorted((ys, ys + s * .10)), z, z + .05, 0, n) for z in np.arange(z1 + .7, z1 + h - .45, .19 if v_close() else .5)]
        up += O.railing([(x0 + .1, a + .1, z1 + h), (x1 - .1, a + .1, z1 + h), (x1 - .1, b - .1, z1 + h), (x0 + .1, b - .1, z1 + h), (x0 + .1, a + .1, z1 + h)], 1.05, 1.7, n)
        up += [PL.rbox("CRANE COOLER", "white", (1.7, 1.3, .9), (x0 + q * (x1 - x0), (a + b) / 2, z1 + h + .45), .05, 1, n) for q in (.25, .7)]
        up += [PL.slab("CRANE RIB", "crane", x - .06, x + .06, *sorted((s * 1.36 * R, s * 1.425 * R)), z1 - .85 * k, z1 - .02, .01, n) for x in np.linspace(-1.35 * R, .5 * R, 8)]
        for g in (.60, 1.06):                                            # the lugs of the boom's feet
            up.append(K.side("CRANE LUG", "crane", [(1.05 * R, z1 - .1), (1.66 * R + .25 * k, z1 - .1), (1.66 * R + .25 * k, z1 + .9 * k), (1.62 * R, z1 + 1.25 * k), (1.40 * R, z1 + .9 * k)], s * g * R - .10 * k, s * g * R + .10 * k).moved(node=n))
    up += _drum((-1.36 * R, 0, z1 + 1.35 * k), .78 * k, 1.05 * R, n, v.pick(26, 12, 6))
    if D["r0"] + 1.2 * k < 1.05 * R:
        up += _drum((-1.04 * R, 0, z1 + 1.35 * k), .55 * k, .8 * R, n, v.pick(24, 12, 6))
    up += [PL.slab("CRANE WEIGHT", "gear", -2.12 * R, -1.90 * R, -.82 * R, .82 * R, z1 - 1.3 * k, z1 + 1.0 * k, .06, n)]
    up += [PL.slab("CRANE HAZARD", "yellow" if i % 2 else "black", -2.13 * R, -2.11 * R, y - .1 * R, y + .1 * R, z1 + .45 * k, z1 + .9 * k, 0, n) for i, y in enumerate(np.linspace(-.70 * R, .70 * R, 8))]
    for s in (-1, 1):
        up += O.railing([(-1.92 * R, s * .82 * R, z1 + .03), (-1.44 * R, s * 1.39 * R, z1 + .03)], 1.1, 1.6, n) + O.railing([(.12 * R, s * 1.39 * R, z1 + .03), (.55 * R, s * 1.39 * R, z1 + .03), (1.62 * R, s * 1.19 * R, z1 + .03)], 1.1, 1.6, n)
    c = E([1.18 * R, -(1.34 * R + 1.3), z1 + .4])                          # the driver's cab, ahead and to starboard
    up += O.crane_cab(c, 0, n, "upper") + [PL.slab("CRANE CAB BED", "crane", c[0] - 1.35, c[0] + 1.0, c[1] - 1.05, c[1] + 1.4, c[2] - .26, c[2] - .04, .02, n)]
    up += [O.beam("CRANE CAB ARM", "crane", (c[0] + g, -1.0 * R, z1 - .5 * k), (c[0] + g, c[1] - .4, c[2] - .2), .22, .5, .22, .25, n) for g in (-.8, .5)]
    lamps += [F.flood(up, f"flood.machine.{i}", (1.60 * R, y, z1 - .2 * k), (1, 0, -.9), .55, .42) for i, y in enumerate((-.5 * R, .5 * R))]


def _head(v, D, up, lamps):
    """The mast's head: a cap that turns, sheaves ahead of it in a row, a platform with its rail, lamps."""
    k, r1, H = D["k"], D["r1"], D["H"]
    n, m = "crane_slew", v.pick(40, 18, 8)
    up += [PL.cyl("CRANE CAP", "crane", (0, 0, H - 2.6 * k), (0, 0, H + .9 * k), r1 + .32 * k, m, n), PL.cyl("CRANE CAP", "crane", (0, 0, H + .9 * k), (0, 0, H + 1.7 * k), r1 + .1 * k, m, n, r2=.6 * r1)]
    f = E([r1 + 1.35 * k, 0, H - .5 * k])                                # where the ropes leave
    w = .92 * r1
    if K.light():
        return f, w
    up += [K.side("CRANE CHEEK", "crane", [(0, H - 2.5 * k), (r1 + 1.0 * k, H - 1.9 * k), (r1 + 2.0 * k, H - .9 * k), (r1 + 2.0 * k, H - .1 * k), (r1 + .8 * k, H + .8 * k), (0, H + .8 * k)], s * g * w - .07 * k, s * g * w + .07 * k).moved(node=n) for s in (-1, 1) for g in (.36, 1.12)]
    up += [O.sheave("CRANE SHEAVE", f + E([0, y, 0]), (0, 1, 0), .72 * k, .16 * k, n) for y in np.linspace(-w, w, 8)] + [PL.cyl("CRANE PIN", "steel", f - E([0, 1.2 * w, 0]), f + E([0, 1.2 * w, 0]), .15 * k, 12, n)]
    a = np.linspace(math.radians(50), math.radians(310), 11)
    c = m3.CrossSection([ccw([((r1 + 1.9) * math.cos(b), (r1 + 1.9) * math.sin(b)) for b in a] + [(r1 * math.cos(b), r1 * math.sin(b)) for b in a[::-1]])])
    V, T = K.arrays(c.extrude(.10).translate([0, 0, H - 2.7 * k]))
    up.append(part("CRANE PLATFORM", "gear", V, T, 30, n))
    up += O.railing([((r1 + 1.8) * math.cos(b), (r1 + 1.8) * math.sin(b), H - 2.6 * k) for b in a], 1.1, 1.5, n)
    up += [O.beam("CRANE CAP ARM", "crane", ((r1 + .2) * math.cos(b), (r1 + .2) * math.sin(b), H - 3.6 * k), ((r1 + 1.6) * math.cos(b), (r1 + 1.6) * math.sin(b), H - 2.75 * k), .14, .2, node=n) for b in a[1::3]]
    up += [PL.tube("CRANE POLE", "crane", [(0, 0, H + 1.7 * k), (0, 0, H + 1.7 * k + 2.4)], .06, 6, n)]
    lamps.append(F.nav(up, "crane.top", "round_red", (0, 0, H + 1.7 * k + 2.6), d=.28, h=.34))
    up[-1].node = up[-2].node = n
    return f, w


# ------------------------------------------------------------------------------------------------- the boom
def _boom(v, D, lamps):
    """Two plate girders from the feet, close together at the head, tubes between them; walks on top, a lattice nose for the small hook."""
    k, R, d, q, L, h = D["k"], D["R"], D["d"], D["q"], v.reach, D["deep"]
    n, hinge = "crane_boom", D["hinge"]
    out = []
    P = lambda s, z=0.0, y=0.0: hinge + d * s + q * z + FLAT * y          # noqa: E731
    A = np.stack([d, FLAT, q], 1)
    side = lambda s: np.interp(s / L, (0, .62, 1), (.83 * R, .34 * R, .26 * R))                # noqa: E731  (its girders' middles, from the middle line)
    deep = lambda s: np.interp(s / L, (0, .05, .28, .62, .92, 1), (.95 * k, 1.35 * k, h, h, .70 * h, .62 * h))      # noqa: E731
    thick = lambda s: np.interp(s / L, (0, .28, 1), (.62 * k, .95 * k, .70 * k))               # noqa: E731
    S = np.unique(np.r_[0, .05, np.linspace(.12, 1, 5 if K.light() else 8 if PL.plain() else 14)]) * L
    for s in (-1, 1):
        rings = []
        for t in S:
            w, g, y = thick(t) / 2, deep(t) / 2, s * side(t)
            rings.append([P(t, z, y + b) for b, z in ((-w, -g), (w, -g), (w, g), (-w, g))])
        out.append(O.lofted("CRANE GIRDER", "crane", rings, 24, n))
        if K.light():
            continue
        out.append(PL.cyl("CRANE PIN", "steel", P(0, 0, s * side(0) - 1.0 * k), P(0, 0, s * side(0) + 1.0 * k), .26 * k, 16, n))
        out.append(PL.cyl("CRANE BOOM FOOT", "crane", P(0, 0, s * side(0) - .36 * k), P(0, 0, s * side(0) + .36 * k), .66 * k, 20, n))
        fl = [(t, e) for t in np.arange(.08, .97, .055 if PL.plain() else .0275) for e in (-1, 1)]
        for t, e in fl:                                                  # ribs on the girders' sides
            t *= L
            y = s * side(t) + e * (thick(t) / 2 + .04 * k)
            out.append(PL.rbox("CRANE GIRDER RIB", "crane", (.05 * k, .10 * k, .96 * deep(t)), (0, 0, 0), 0, 0).moved(A, P(t, 0, y), node=n))
        for e in (-1, 1):                                                # flanges, a hand broader than the plates
            rings = []
            for t in S[1:]:
                w, y, g = thick(t) / 2 + .16 * k, s * side(t), e * deep(t) / 2
                rings.append([P(t, g + z, y + b) for b, z in ((-w, -.04 * k), (w, -.04 * k), (w, .04 * k), (-w, .04 * k))])
            out.append(O.lofted("CRANE FLANGE", "crane", rings, 24, n))
        a, b = .10 * L, .93 * L
        T_ = np.linspace(a, b, max(3, int((b - a) / (6 if PL.plain() else 3))))
        for e in (-1, 1):                                                # a walk on each girder between two wires
            out += [K.tube("CRANE BOOM RAIL", "rail", [P(t, deep(t) / 2 + z, s * side(t) + e * (thick(t) / 2 + .06 * k)) for t in T_], .02, 4, n) for z in (.55, 1.05)] + [K.tube("CRANE BOOM RAIL", "rail", [P(t, deep(t) / 2, s * side(t) + e * (thick(t) / 2 + .06 * k)), P(t, deep(t) / 2 + 1.05, s * side(t) + e * (thick(t) / 2 + .06 * k))], .02, 3, n, caps=False) for t in T_]
    for i, t in enumerate((.10, .25, .40, .55, .70, .83)):                # tubes across, crossed between the first
        t *= L
        r = .34 * k * (1.25 if i == 0 else 1)
        out.append(PL.cyl("CRANE CROSS TUBE", "crane", P(t, 0, -side(t)), P(t, 0, side(t)), r, v.pick(20, 10, 6), n))
        if not K.light() and i < 3:
            u = t + .15 * L
            out += [PL.cyl("CRANE CROSS TUBE", "crane", P(t, 0, s * side(t)), P(u, 0, -s * side(u)), .20 * k, v.pick(14, 8, 5), n) for s in (-1, 1)]
    # its head
    hh = .62 * h
    if not K.light():
        out.append(PL.rbox("CRANE BOOM HEAD", "crane", (.055 * L, 2 * side(L), .30 * hh), (0, 0, 0), .05, 1).moved(A, P(.955 * L, .40 * hh), node=n))
    m0 = P(L - 1.1 * k, -.30 * hh)
    fly = .13 * L
    tip = P(L + fly, .10 * hh)
    tone = ("red", "white") if v.nose == "red_white" else "crane"
    out += O.lattice("CRANE NOSE", tone, P(L - .6 * k, .05 * hh), P(L + .92 * fly, .10 * hh), (1.7 * side(L), .95 * hh), (.8 * k, .9 * k), 5, .085 * k + .02, n, q) if not K.light() else [O.beam("CRANE NOSE", "red" if v.nose == "red_white" else "crane", P(L, 0), tip, 1.4 * side(L), .8 * hh, .7 * k, .7 * k, n)]
    if not K.light():
        m = 5
        out += [O.sheave("CRANE SHEAVE", m0 + FLAT * ((i - (m - 1) / 2) * .26 * side(L)), (0, 1, 0), .85 * k, .20 * k, n) for i in range(m)] + [PL.cyl("CRANE PIN", "steel", m0 - FLAT * side(L), m0 + FLAT * side(L), .20 * k, 14, n)]
        out += [O.sheave("CRANE SHEAVE", tip, (0, 1, 0), .55 * k, .20 * k, n)] + [K.side("CRANE NOSE PLATE", "red" if v.nose == "red_white" else "crane", [(-.9 * k, -.4 * k), (.25 * k, -.25 * k), (.25 * k, .25 * k), (-.9 * k, .4 * k)], y - .05, y + .05).moved(np.stack([d, FLAT, q], 1), tip, node=n) for y in (-.3 * k, .3 * k)]
        lamps += [_on(F.flood(out, f"flood.boom.{i}", tuple(P(t * L, -.5 * deep(t * L) - .1, side(t * L))), (.1, 0, -1), .6, .45), out, n) for i, t in enumerate((.3, .6, .9))]
    return out, P, m0, tip, side, deep


def _ropes(v, D, P, f, w, m0, tip, side, deep, out, lamps):
    """The fan from the mast's head to the boom, the hoist ropes along it, both blocks and what hangs on the large one."""
    k, L, q = D["k"], v.reach, D["q"]
    n = "crane_boom"
    t0 = .90 * L
    far = P(t0, .5 * deep(t0) + .75 * k)
    r = .030 * k + .014
    l = float(np.linalg.norm(far - f))
    sag = 0.0 if v.rise > 55 else .008 * l
    if K.light():
        out += [K.tube("CRANE STAY", "steel", [f + FLAT * y, far + FLAT * y * .9], .11 * k, 3, n) for y in (-w, w)]
    else:
        for i, y in enumerate(np.linspace(-w, w, 4 if PL.plain() else 8)):
            out += [O.rope("CRANE BOOM ROPE", f + E([.1 * k, y, .70 * k]) if g > 0 else f + E([.2 * k, y, -.70 * k]), far + FLAT * (y * .95) + q * g * .42 * k, r * 1.15, sag * (1 + .15 * (i % 3)), n, "steel", 6) for g in (-1, 1)]
        out += [O.sheave("CRANE SHEAVE", far + FLAT * y * .95, (0, 1, 0), .45 * k, .15 * k, n) for y in np.linspace(-w, w, 8)] + [PL.cyl("CRANE PIN", "steel", far - FLAT * 1.1 * w, far + FLAT * 1.1 * w, .11 * k, 10, n)]
        A = np.stack([D["d"], FLAT, q], 1)
        for s in (-1, 1):
            for g in (.70, 1.0) if w > 1.6 else (1.0,):
                V = [(-.8 * k, -.75 * k), (.8 * k, -.75 * k), (.32 * k, .32 * k), (-.32 * k, .32 * k)]
                out.append(K.side("CRANE STAY LUG", "crane", V, -.07 * k, .07 * k).moved(A, far + FLAT * s * g * max(side(t0), 1.03 * w), node=n))
        for i, (y, to) in enumerate(((.5, m0 + q * .85 * k), (-.5, tip + q * .55 * k))):
            a = E([-1.0 * D["R"], y * D["r0"] * 2 + math.copysign(.5 * k, y), D["z1"] + 3.0 * k])
            b = P(.12 * L, .5 * h_(deep, .12 * L) + .7 * k, y * side(.12 * L) * .9)
            c = P(.95 * L, .5 * deep(.95 * L) + .5 * k, y * side(L) * .8)
            out += [O.rope("HOIST ROPE", a, b, r, .3, n, "steel", 5), O.rope("HOIST ROPE", b, c, r, .02 * k, n, "steel"), O.rope("HOIST ROPE", c, to, r, 0, n, "steel")]
            for t in (.12, .30, .48, .66, .84, .95):
                z = .5 * deep(t * L) + .30 * k
                y_ = y * np.interp(t, (.12, .95), (side(.12 * L) * .9, side(L) * .8))
                out += [PL.cyl("CRANE ROLLER", "gear", P(t * L, z, y_ - .45 * k), P(t * L, z, y_ + .45 * k), .14 * k, 10, n), PL.cyl("CRANE CROSS TUBE", "crane", P(t * L, z - .22 * k, -side(t * L)), P(t * L, z - .22 * k, side(t * L)), .09 * k, 8, n)]
    drop = (3.4 + .5 * k) if v.hook == "none" else max(3.4, _hang(v, D)[0])
    b0, b1 = m0 - UP * (.8 * k + drop), tip - UP * (2.8 + 1.4 * k)
    out += O.falls(m0, b0, 8 if not PL.plain() else 4, 1.1 * side(L), r, n) + O.hook_block(b0, 1.45 * k, 6 if v_close() else 4, n, "yellow")
    out += O.falls(tip, b1, 2, .8 * k, r, n) + O.hook_block(b1, .62 * k, 2, n, "yellow")
    if v.hook != "none":
        _hung(v, D, b0 - UP * 1.45 * k * 2.5, out, n)
    out.append(PL.tube("LAMP POLE", "white", [tip, tip + UP * 2.2], .05, 5, n))
    lamps.append(F.nav(out, "crane.tip", "round_red", tuple(tip + UP * 2.4), d=.28, h=.34))
    out[-1].node = out[-2].node = n


def h_(deep, s):
    return float(deep(s))


# ------------------------------------------------------------------------------------------------- the whole
def _crane(v):
    D = _plan(v)
    parts, many, low, up, lamps = [], [], [], [], []
    _foot(v, D, parts, many, low)
    _mast(v, D, parts, low)
    if v.rest == "yes":
        _rest(v, D, parts, low)
    _turns(v, D, up, lamps)
    f, w = _head(v, D, up, lamps)
    boom, P, m0, tip, side, deep = _boom(v, D, lamps)
    _ropes(v, D, P, f, w, m0, tip, side, deep, boom, lamps)
    for p in up:
        p.node = "crane_slew"
    for p in boom:
        p.node = "crane_boom"
    move = F.turned([*up, *boom], z=v.turn)
    lamps = low + [replace(q, at=tuple(_spin(v, q.at)), aim=tuple(_spin(v, q.aim))) for q in lamps]
    moves = {"crane_slew": Move((0, 0, D["z1"]), (0, 0, 1), "turn", -180, 180, title="Crane: slew"), "crane_boom": Move(tuple(_spin(v, D["hinge"])), tuple(_spin(v, (0, -1.0, 0))), "turn", -v.rise, 82 - v.rise, on="crane_slew", title="Crane: boom")}
    z = .17 * v.high
    return O.lean(Model(O.merged([*parts, *move]), lamps=lamps, moves=moves, many=K.gather(many), logo=[((0, s * (D["B"] + .06), z + 3.4), (0, s, 0), 1.3 * D["B"], 2.6) for s in (1, -1)]))


def _rooms(v):
    D = _plan(v)
    k, R, z1, L, H, B = D["k"], D["R"], D["z1"], v.reach, D["H"], D["B"]

    def box(x0, x1, y0, y1, z0, z1):
        Q = _spin(v, [(x, y, 0) for x in (x0, x1) for y in (y0, y1)])
        return (*(float(q) for q in (Q[:, 0].min(), Q[:, 0].max(), Q[:, 1].min(), Q[:, 1].max())), float(z0), float(z1))
    out = [(-B - 2.15, B + 1.2, -B - .5, B + .5, 0, .5 * v.high), (-B - 2.15, B, -B, B, .5 * v.high, v.high), (-1.55 * R - .4, 1.55 * R + .4, -1.55 * R - .4, 1.55 * R + .4, v.high - .9, z1 - .8 * k)]
    out += [box(-2.14 * R, 1.72 * R + .3 * k, -1.40 * R - 3.0, 1.46 * R, z1 - 1.4 * k, z1 + 3.0 * min(k, 1.25) + 1.8)]
    out += [(-D["r0"] - 1.8, D["r0"] + 1.8, -D["r0"] - 1.8, D["r0"] + 1.8, z1, H - 3.7 * k), box(-D["r1"] - 2.1, D["r1"] + 2.4 * k, -D["r1"] - 2.1, D["r1"] + 2.1, H - 3.8 * k, H + 1.7 * k + 3.2)]
    if v.rest == "yes":
        T = _rest_plan(v, D)
        c, s = math.cos(T["t"]), math.sin(T["t"])
        for g in (-1, 1):
            Q = E([(T["x"] + a, g * 1.05 * T["y"] + b) for a in (-2.8 * k - .3, 2.8 * k) for b in (-1.25 * k, 1.25 * k)]) @ E([[c, s], [-s, c]])
            out.append((float(Q[:, 0].min()), float(Q[:, 0].max()), float(Q[:, 1].min()), float(Q[:, 1].max()), 0.0, T["z"] + 1.75 * k))
        Q = E([(T["x"] + a, b) for a in (-1.0 * k - 1.3, 1.0 * k + 1.2) for b in (-T["y"], T["y"])]) @ E([[c, s], [-s, c]])
        out.append((float(Q[:, 0].min()), float(Q[:, 0].max()), float(Q[:, 1].min()), float(Q[:, 1].max()), .46 * T["z"], T["z"] + .8))
    m = max(8, int(L / 9))
    h = D["deep"]
    for i in range(m):
        s0, s1 = L * i / m - (.8 * k if i == 0 else 0), L * (i + 1) / m
        w = np.interp(max(s0, 0) / L, (0, .62, 1), (.83 * R, .34 * R, .30 * R)) + 1.0 * k
        C = [D["hinge"] + D["d"] * s + D["q"] * z for s in (s0, s1) for z in (-.56 * h - .5 * k, .56 * h + 1.5 * k)]
        x, z = [c[0] for c in C], [c[2] for c in C]
        out.append(box(min(x), max(x), -w, w, min(z), max(z)))
    end = D["hinge"] + D["d"] * L
    tip = end + D["d"] * .13 * L
    if v.hook == "none":
        low, rr = 3.9 + 1.9 * k + 5.4 * k, .34 * R + .5 * k
    else:
        g = _hang(v, D)
        low, rr = g[0] + 6 * k + g[1] + 2.4 * g[2] + 6, max(g[2] * (1.0 if v.hook == "tower" else 2.2), .34 * R + .5 * k)
    out.append(box(end[0] - 2.4 * k - (0 if v.hook == "none" else rr), end[0] + (1.0 * k if v.hook == "none" else rr), -rr, rr, end[2] - low - .6 * h, end[2] + .7 * h))
    out.append(box(end[0] - .8 * k, tip[0] + 1.0 * k, -.34 * R, .34 * R, min(end[2], tip[2]) - .4 * h, max(end[2], tip[2]) + 2.9))
    out.append(box(tip[0] - 1.0 * k, tip[0] + 1.0 * k, -.8 * k - .1, .8 * k + .1, tip[2] - 2.9 - 4.6 * k, tip[2] + 2.9))
    return tuple(out)


# ------------------------------------------------------------------------------------------------- how it lies at sea
def _lift(f):
    return round(float(np.clip((f["beam"] / 46) ** 2.4 * 3000, 300, 6000)) / 100) * 100


def _reach(f):
    return round(float(np.clip(.45 * f["length"], 34, 125)))


def _over(f) -> bool:
    """Does the boom reach the house?"""
    k = float(np.clip((_lift(f) / 1600) ** .36, .52, 1.75))
    return 5 < f["ahead"] < 1.13 * _reach(f) + 9 * k and f["up"] > 0


def _rise(f):
    return REST


def _high(f):
    """The foot so high that the boom at rest passes over the house's roof with some air – or, ahead of a house further away than it reaches, as low as such feet are."""
    k = float(np.clip((_lift(f) / 1600) ** .36, .52, 1.75))
    if _over(f):
        L = _reach(f)
        need = f["up"] + 2.4 + .56 * (2.1 * k + .014 * L) + .5 * k - 2.75 * k - math.tan(math.radians(REST)) * max(0.0, f["ahead"] - 7.9 * k)
        return round(float(np.clip(need, 9 * k, 32)), 1)
    return round(float(np.clip(.58 * f["beam"], 8, 30)), 1)


def _turn(f):
    """At rest its boom lies past the mast and the exhausts, not over them."""
    if f["ahead"] <= 5 or not f["inboard"]:
        return 0.0
    if not _over(f):
        return round(-f["side"] * math.degrees(math.atan2(f["inboard"], 1.1 * _reach(f))), 1)       # its head over the middle of the deck
    a = math.degrees(math.atan2(f["inboard"] + 6.5, f["ahead"] + .10 * f["length"]))
    return round(-f["side"] * min(a, 40.0), 1)


def _mass(v):
    return .80 * v.lift ** .93 + 3.2 * v.reach * _k(v) ** 1.4 + 26 * (v.high + .5 * v.mast) * _k(v) ** 1.3


MODULE = Thing("great_crane", "Great mast crane", _crane, normal=3.2, fine=1.75, where="crane", onward=True, likes=.12, most=1, ships=(70, 260), over=True, weight=0, asks=("tall", "inboard"), size=lambda v: (2 * _plan(v)["B"] + 1.2, 2 * _plan(v)["B"] + 1.2, _plan(v)["H"] + 6), rooms=_rooms, far="crane",
               mass=_mass, high=lambda v: v.high + 8 * _k(v),
               fields=(_stand("starboard"), X, Number("lift", "Lifts", 200, 6000, 50, "t", True, G), Number("reach", "Boom", 30, 150, 1, "m", True, G), Number("high", "Height of the foot", 5, 36, .5, "m", True, G), Number("mast", "Mast over the foot", 20, 110, 1, "m", True, G),
                       Number("rise", "Boom up", 0, 80, 1, "°", True, G), Number("turn", "Boom to port (to starboard: below 0)", -180, 180, 1, "°", True, G),
                       Field("foot", "Foot", (Option("white", "White"), Option("crane", "In the crane's colour", .7), Option("hull", "In her side's colour", .5)), True, G), Field("tall_mast", "Mast", (Option("white", "White"), Option("crane", "In the crane's colour", .5)), True, G),
                       Field("rest", "Rest for the boom on the deck", (Option("yes", "Yes"), Option("no", "No")), True, G),
                       Field("nose", "Nose of the boom", (Option("red_white", "Red and white"), Option("one", "In the crane's colour", .6)), True, G),
                       Field("hook", "On the hook", (Option("none", "Nothing"), Option("tower", "Turbine tower", 0), Option("nacelle", "Turbine head", 0), Option("piece", "Yellow foundation piece", 0)), True, G)),
               auto={"lift": _lift, "reach": _reach, "high": _high, "mast": lambda f: round(.56 * _reach(f)), "rise": _rise, "turn": _turn, "rest": lambda f: "no" if _over(f) else "yes"})
