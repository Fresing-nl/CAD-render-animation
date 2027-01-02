"""What a service ship has to bring people over (task 0890e1): a gangway on a tower with stairs and a lift, a landing for small boats at her side, a fast work boat in davits.

The gangway's tower stands at the deck's edge; at rest the gangway lies along the ship in a crutch. How far it is turned out, up and pushed out are choices, and all three move.
"""
import math

import numpy as np

from .. import fit as F, outfit as O, plain as PL, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from .deck_things import SIDE, X

E = np.array
UP = E([0, 0, 1.0])
G = "On deck"
HEAD = 1.55                                                             # from the tower's top to the gangway's floor
HINGE = 2.3                                                             # the hinge before the turning axis


def _dir(v) -> float:
    """The way it points, from ahead: at rest (0) aft, turned out (90) straight over the side."""
    return 180.0 - v.turn


def _spin(v, P):
    a = math.radians(_dir(v))
    c, s = math.cos(a), math.sin(a)
    return np.asarray(P, float) @ E([[c, s, 0], [-s, c, 0], [0, 0, 1.0]])


def _main(v) -> float:
    return .60 * v.reach                                                 # the fixed part; the other slides in it


def _out(v) -> float:
    return v.out / 100 * .40 * v.reach


# ------------------------------------------------------------------------------------------------- the tower
def _tower(v, parts, many, lamps):
    h, tone = v.high, {"white": "upper", "crane": "crane", "hull": "casing"}[v.tone]
    n = v.pick(36, 18, 8)
    if K.light():
        parts += [PL.cyl("GANGWAY TOWER", tone, (0, 0, 0), (0, 0, h), 1.35, n), PL.slab("GANGWAY LIFT", "upper", 1.2, 3.1, -1.0, 1.0, 0, h - 1.0, 0), PL.slab("GANGWAY STAIRS", "gear", -1.6, 1.6, -3.0, -1.4, 0, h, 0), PL.slab("GANGWAY PLATFORM", "gear", -2.6, 3.2, -3.0, 2.2, h - .12, h, 0)]
        return
    parts += [PL.cyl("GANGWAY FOOT", tone, (0, 0, 0), (0, 0, 1.5), 1.85, n, r2=1.36), PL.cyl("GANGWAY TOWER", tone, (0, 0, 1.4), (0, 0, h - .1), 1.35, n), PL.cyl("GANGWAY FLANGE", tone, (0, 0, 0), (0, 0, .10), 2.15, n)]
    parts += [PL.cyl("GANGWAY RING", tone, (0, 0, z - .06), (0, 0, z + .06), 1.42, n) for z in np.arange(4.2, h - 1, 3.2)]
    for a in range(12 if v.close else 0):
        t = math.tau * a / 12
        parts.append(PL.cyl("GANGWAY BOLT", "steel", (2.0 * math.cos(t), 2.0 * math.sin(t), .10), (2.0 * math.cos(t), 2.0 * math.sin(t), .20), .05, 6))
    # the lift's shaft with its doors: at the deck, half way, at the top
    top = h + .05
    parts += [PL.slab("GANGWAY LIFT", "upper", 1.25, 3.10, -1.0, 1.0, 0, h + 2.45, .04), PL.slab("GANGWAY LIFT CAP", tone, 1.15, 3.20, -1.10, 1.10, h + 2.45, h + 2.62, .02)]
    parts += [PL.slab("GANGWAY LIFT BAND", tone, 1.22, 3.13, -1.03, 1.03, z - .06, z + .06, 0) for z in np.arange(3.2, h, 3.2)]
    for z in (.05, .5 * h, top):
        parts += [PL.slab("GANGWAY LIFT DOOR", "gear", 1.62, 2.70, -1.05, -1.0, z, z + 2.1, .01), PL.slab("GANGWAY LIFT SEAM", "dark", 2.15, 2.18, -1.06, -1.04, z + .03, z + 2.07, 0), PL.slab("GANGWAY LIFT CALL", "yellow", 2.80, 2.92, -1.04, -1.0, z + 1.0, z + 1.25, 0)]
    # stairs: flights to and fro in a frame of posts, inboard of the tower
    m = max(2, round(h / 2.7))
    f = h / m
    y0, y1 = -3.05, -1.50
    parts += [PL.slab("STAIR POST", tone, x - .07, x + .07, y - .07, y + .07, 0, h, 0) for x in (-2.45, 1.0) for y in (y0, y1)]
    for i in range(m):
        z0, z1 = i * f, (i + 1) * f
        a, b = (-1.55, .15) if i % 2 == 0 else (.15, -1.55)
        y = (y0 + .40) if i % 2 == 0 else (y1 - .40)
        st = max(6, int(f / .22))
        parts += [PL.tube("LADDER CHEEK", tone, [(a, y + g, z0), (b, y + g, z1)], .05, 5) for g in (-.36, .36)] + [PL.tube("LADDER RAIL", "rail", [(a, y + g, z0), (a, y + g, z0 + 1), (b, y + g, z1 + 1), (b, y + g, z1)], .022, 4) for g in (-.36, .36)]
        parts += [PL.slab("LADDER STEP", "gear", a + (b - a) * (j + .5) / st - .12, a + (b - a) * (j + .5) / st + .12, y - .34, y + .34, z0 + f * (j + .5) / st, z0 + f * (j + .5) / st + .03, 0) for j in range(st)]
        x0, x1 = (.15, 1.0) if i % 2 == 0 else (-2.45, -1.55)
        parts += [PL.slab("GANGWAY LANDING", "gear", x0, x1, y0, y1, z1 - .07, z1, 0), PL.slab("LANDING EDGE", tone, x0, x1, y0 - .02, y0 + .04, z1 - .20, z1 - .07, 0), PL.slab("LANDING BRACKET", tone, x0 + .3, x0 + .42, y1, -.9, z1 - .28, z1 - .10, 0)]
        if i < m - 1:
            parts += O.railing([(x0, y0 + .03, z1), (x1, y0 + .03, z1), (x1, y1, z1)] if i % 2 == 0 else [(x1, y0 + .03, z1), (x0, y0 + .03, z1), (x0, y1, z1)], 1.1, 1.0)
    for i in range(0, m, 2):                                             # the frame's own bracing
        z0, z1 = i * f, min(h, (i + 2) * f)
        parts += [PL.tube("STAIR BRACE", tone, [(x, y0, z0), (x, y1, z1)], .045, 5) for x in (-2.45, 1.0)]
    if h > 9:                                                            # half way: a landing to the lift
        parts += [PL.slab("GANGWAY LANDING", "gear", 1.0, 3.2, y0, -1.02, .5 * h - .08, .5 * h, 0)] + O.railing([(1.0, y0 + .04, .5 * h), (3.15, y0 + .04, .5 * h), (3.15, -1.05, .5 * h)], 1.1, 1.1)
    # the platform round the head
    P = [(-2.55, y0), (3.25, y0), (3.25, 1.15), (1.6, 2.25), (-1.6, 2.25), (-2.55, 1.3)]
    parts += S.deck_plate(P, h, .16, "deck", tone)
    e = [(*q, h) for q in P]
    parts += O.railing([(1.0, y0 + .05, h), (3.2, y0 + .05, h), (3.2, 1.12, h), (1.58, 2.2, h), (-1.58, 2.2, h), (-2.5, 1.28, h), (-2.5, y0 + .05, h)], 1.1, 1.2)
    del e
    parts += [O.beam("GANGWAY KNEE", tone, (1.2 * math.cos(t), 1.2 * math.sin(t), h - 1.5), (2.2 * math.cos(t), 2.2 * math.sin(t), h - .16), .14, .22) for t in (.6, 1.5, 2.5)]
    parts += S.cabinet((-1.36, .0, .9), (.8, .3, 1.1), 180, "white")
    many += K.door((0.0, 1.38, .1), math.pi / 2)
    lamps += [F.flood(parts, "flood.tower.a", (-2.5, y0 + .1, h - .25), (-.6, -.5, -1), .45, .34), F.flood(parts, "flood.tower.b", (3.2, y0 + .1, h - .25), (.6, -.5, -1), .45, .34)]


# ------------------------------------------------------------------------------------------------- the gangway
def _head(v, lamps):
    """What turns: a ring, a frame with the hinge, the cab, the power pack."""
    n, h, m = "gangway_slew", v.high, v.pick(36, 16, 8)
    tone = "crane"
    o = [PL.cyl("GANGWAY RING", "steel", (0, 0, h), (0, 0, h + .22), 1.28, m), PL.cyl("GANGWAY RING", tone, (0, 0, h + .22), (0, 0, h + .55), 1.38, m)]
    if K.light():
        return o + [PL.slab("GANGWAY HEAD", tone, -1.2, 2.2, -1.0, 1.0, h + .55, h + HEAD, 0), PL.slab("GANGWAY CAB", "upper", -.8, .9, 1.0, 2.4, h + HEAD, h + HEAD + 2.1, 0)]
    z = h + HEAD
    o += [PL.slab("GANGWAY HEAD", tone, -1.35, 1.75, s * .78 - .10, s * .78 + .10, h + .55, z - .10, .02) for s in (-1, 1)]
    o += [K.side("GANGWAY LUG", tone, [(1.4, h + .55), (1.75, h + .55), (HINGE + .24, z - .32), (HINGE + .24, z + .06), (HINGE - .22, z + .06), (1.4, z - .1)], s * .78 - .09, s * .78 + .09) for s in (-1, 1)]
    o += [PL.slab("GANGWAY HEAD", tone, x - .08, x + .08, -.75, .75, h + .55, z - .12, .02) for x in (-1.25, .2, 1.6)] + [PL.cyl("GANGWAY PIN", "steel", (HINGE, -1.05, z - .16), (HINGE, 1.05, z - .16), .11, 14)]
    o += [PL.slab("GANGWAY WALK", "gear", -1.55, HINGE - .08, -.95, .95, z - .08, z, 0), PL.slab("GANGWAY SILL", "yellow", HINGE - .30, HINGE - .08, -.80, .80, z, z + .02, 0)]
    o += O.railing([(HINGE - .2, -.92, z), (-1.5, -.92, z), (-1.5, -.45, z)], 1.1, 1.0) + O.railing([(-1.5, .45, z), (-1.5, .92, z), (-.8, .92, z)], 1.1, 1.0)
    st = 6                                                               # steps from the platform up to the walk
    o += [PL.slab("LADDER STEP", "gear", -1.62 - .22 * j - .11, -1.62 - .22 * j + .11, -.42, .42, z - HEAD / st * (j + 1) - .03, z - HEAD / st * (j + 1), 0) for j in range(st - 1)] + [PL.tube("LADDER CHEEK", tone, [(-1.55, s * .44, z - .1), (-2.85, s * .44, h + .06)], .05, 5) for s in (-1, 1)]
    c = E([.35, 1.75, z])                                                # the cab beside the hinge: it looks along the gangway
    o += O.crane_cab(c, 0, "body", "upper") + [PL.slab("GANGWAY CAB BED", tone, c[0] - 1.35, c[0] + 1.0, .85, c[1] + 1.0, z - .24, z - .04, .02)]
    o += [PL.rbox("GANGWAY PUMPS", "upper", (1.5, .75, 1.0), (-.6, -1.40, z - .55), .04, 1), PL.slab("GANGWAY GRILLE", "dark", -1.15, -.05, -1.79, -1.77, z - .90, z - .25, 0), PL.slab("GANGWAY PUMP BED", tone, -1.35, .15, -1.75, -.85, z - 1.12, z - 1.05, 0)]
    o += [PL.tube("GANGWAY HOSE", "rubber", [(-.1, -1.2 - .08 * i, z - .8), (.7, -1.15 - .08 * i, z - 1.0), (1.35, -.98, z - .9)], .03, 5) for i in range(3)]
    lamps.append(F.flood(o, "flood.gangway", (1.0, 1.2, z + 2.35), (1, 0, -.35), .4, .3))
    del n
    return o


def _truss(name, mat, x0, x1, w, h, node, r, bays, walk="gear", low=0.0):
    """An open bridge: floor of grating, two side trusses, tubes across its underside."""
    o = []
    if K.light():
        return [PL.slab(name, mat, x0, x1, -w / 2, w / 2, low - .10, low + .06, 0), *[PL.slab(name, mat, x0, x1, s * w / 2 - .04, s * w / 2 + .04, low + h - .12, low + h, 0) for s in (-1, 1)]]
    e = 6 if PL.plain() else 8
    X_ = np.linspace(x0, x1, bays + 1)
    for s in (-1, 1):
        y = s * w / 2
        o += [PL.slab(name, mat, x0, x1, y - r, y + r, z - r, z + r, .01) for z in (low - .06, low + h)]
        for i in range(bays):
            a, b = X_[i], X_[i + 1]
            o.append(PL.tube(name, mat, [(a, y, low), (a, y, low + h)], .62 * r, e, node))
            q = ((a, y, low), (b, y, low + h)) if i % 2 == 0 else ((a, y, low + h), (b, y, low))
            o.append(PL.tube(name, mat, list(q), .55 * r, e, node))
        o.append(PL.tube(name, mat, [(x1, y, low), (x1, y, low + h)], .62 * r, e, node))
        o += [PL.tube("GANGWAY RAIL", "rail", [(x0, y - s * .09, low + z), (x1, y - s * .09, low + z)], .022, 5, node) for z in (.55, 1.05)]
    o += [PL.tube(name, mat, [(x, -w / 2, low - .08), (x, w / 2, low - .08)], .6 * r, e, node) for x in X_]
    o += [PL.tube(name, mat, [(X_[i], (-1) ** i * w / 2, low - .08), (X_[i + 1], -(-1) ** i * w / 2, low - .08)], .45 * r, 5, node) for i in range(bays)]
    o.append(PL.slab("GANGWAY WALK", walk, x0, x1, -w / 2 + .06, w / 2 - .06, low - .03, low, 0))
    o += [PL.slab("GANGWAY TREAD", "yellow", x - .05, x + .05, -w / 2 + .10, w / 2 - .10, low, low + .012, 0) for x in np.arange(x0 + 1, x1, 2.0)] if v_close() else []
    return o


def v_close() -> bool:
    return not PL.plain() and not K.light()


def _bridge(v, lamps):
    """The gangway from its hinge at the origin to +x: the fixed part and what slides in it. -> (fixed, sliding)"""
    L, R = _main(v), v.reach
    a = _truss("GANGWAY BRIDGE", "crane", .15, L, 1.62, 1.95, "gangway_rise", .075, max(5, round(L / 1.9)))
    x0 = _out(v)
    b = _truss("GANGWAY END", "upper", .5, L + 1.5, 1.18, 1.35, "gangway_out", .055, max(5, round(L / 1.6)), low=.10)
    tip = L + 1.5
    if not K.light():
        a += [PL.slab("GANGWAY PORTAL", "crane", x - .07, x + .07, -.90, .90, 1.95, 2.45, .02) for x in (.3, L - .1)] + [PL.slab("GANGWAY PORTAL", "crane", x - .07, x + .07, s * .84 - .06, s * .84 + .06, -.1, 2.45, .02) for x in (.3, L - .1) for s in (-1, 1)]
        a += [PL.slab("GANGWAY SIGN", "white", .20, .22, -.62, .62, 2.02, 2.38, 0), PL.cyl("GANGWAY WINCH", "winch", (L - .9, -.35, 2.32), (L - .9, .35, 2.32), .22, 18), PL.slab("GANGWAY WINCH BED", "crane", L - 1.2, L - .05, -.82, .82, 1.98, 2.08, .01)]
        a += [K.side("GANGWAY EYE", "crane", [(.38 * L - .45, -.10), (.38 * L + .45, -.10), (.38 * L, -.62)], s * .80 - .06, s * .80 + .06) for s in (-1, 1)]
        b += [PL.rbox("GANGWAY TIP", "yellow", (.50, 1.42, .55), (tip + .20, 0, -.10), .06, 2), PL.cyl("GANGWAY BUMPER", "rubber", (tip + .56, -.72, -.10), (tip + .56, .72, -.10), .19, 18, bevel=.05), K.side("GANGWAY FLAP", "gear", [(tip + .1, .16), (tip + 1.25, .02), (tip + 1.25, -.02), (tip + .1, .10)], -.55, .55)]
        b += [PL.slab("GANGWAY GATE", "red", tip + .02, tip + .06, -.52, .52, z, z + .05, 0) for z in (.65, 1.1)]
        lamps += [F.flood(b, "flood.tip", (tip, 0, 1.55), (1, 0, -.7), .32, .24)]
    for p in a:
        p.node = "gangway_rise"
    b = [p.moved(t=(x0, 0, 0), node="gangway_out") for p in b]
    if not K.light():
        lamps[-1] = _shift(lamps[-1], (x0, 0, 0))
    del R
    return a, b


def _shift(lamp, t):
    from dataclasses import replace
    return replace(lamp, at=tuple(E(lamp.at, float) + E(t, float)))


def _ram(name, a, b, r, out):
    """A cylinder from a to b: body, rod and eyes."""
    a, b = E(a, float), E(b, float)
    m = a + (b - a) * .56
    out += [PL.cyl(name, "gear", a, m, r, 16), PL.cyl(name + " ROD", "chrome", m, b, .55 * r, 14), PL.cyl(name + " GLAND", "gear", m - (b - a) * .02, m + (b - a) * .015, 1.2 * r, 16)]


def _make(v):
    parts, many, lamps, own = [], [], [], []
    _tower(v, parts, many, lamps)
    head = _head(v, own)
    n0 = len(own)
    fixed, slide = _bridge(v, own)
    a = math.radians(v.rise)
    R = E([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])
    hinge = E([HINGE, 0, v.high + HEAD])
    if not K.light():                                                    # its two rams, from the turning frame to the underside
        for s in (-1, 1):
            _ram("GANGWAY RAM", (1.25, s * 1.02, v.high + .55), hinge + R @ E([.38 * _main(v), s * .92, -.48]), .13, head)
            head.append(PL.cyl("GANGWAY PIN", "steel", (1.25, s * .85, v.high + .55), (1.25, s * 1.18, v.high + .55), .09, 12))
    for p in head:
        p.node = "gangway_slew"
    move = [*head, *[p.moved(R, hinge, node=p.node) for p in [*fixed, *slide]]]
    from dataclasses import replace
    own = own[:n0] + [replace(q, at=tuple(R @ E(q.at, float) + hinge), aim=tuple(R @ E(q.aim, float))) for q in own[n0:]]
    move = F.turned(move, z=_dir(v))
    lamps += [replace(q, at=tuple(_spin(v, q.at)), aim=tuple(_spin(v, q.aim))) for q in own]
    d = _spin(v, R @ E([1.0, 0, 0]))
    moves = {"gangway_slew": Move((0, 0, v.high), (0, 0, 1), "turn", -180, 180, title="Gangway: slew"), "gangway_rise": Move(tuple(_spin(v, hinge)), tuple(_spin(v, (0, -1.0, 0))), "turn", -20 - v.rise, 20 - v.rise, on="gangway_slew", title="Gangway: up"),
             "gangway_out": Move(tuple(_spin(v, hinge)), tuple(d), "slide", -_out(v), .40 * v.reach - _out(v), on="gangway_rise", title="Gangway: out")}
    if v.crutch == "yes" and not K.light():                               # where it lies at sea: on a post in the deck, under its outer half
        x, z = -(HINGE + .74 * _main(v)), v.high + HEAD - .30
        foot = 1.55
        at = lambda q: foot + (.62 - foot) * q / (z - .75)               # noqa: E731
        parts += [PL.tube("CRUTCH", "upper", [(x, s * foot, 0), (x, s * .62, z - .75)], .20, 14) for s in (-1, 1)] + [PL.slab("CRUTCH FOOT", "upper", x - .45, x + .45, s * foot - .45, s * foot + .45, 0, .08, .01) for s in (-1, 1)]
        parts += [K.side("CRUTCH KNEE", "upper", [(x + g * .16, .08), (x + g * .42, .08), (x + g * .16, .75)], s * foot - .03, s * foot + .03) for g in (-1, 1) for s in (-1, 1)]
        H = np.linspace(.12, .96, 4) * (z - .75)
        parts += [PL.tube("CRUTCH BRACE", "upper", [(x, -at(q), q), (x, at(q), q)], .08, 8) for q in H] + [PL.tube("CRUTCH BRACE", "upper", [(x, s * at(q), q), (x, -s * at(u), u)], .06, 8) for q, u, s in zip(H, H[1:], (1, -1, 1))]
        parts += [O.beam("CRUTCH ARM", "upper", (x, 0, z - .95), (x, s * .98, z - .12), .22, .24) for s in (-1, 1)] + [PL.slab("CRUTCH PAD", "rubber", x - .16, x + .16, *sorted((s * .62, s * 1.0)), z - .10, z + .06, .01) for s in (-1, 1)] + [PL.slab("CRUTCH PAD", "gear", x - .14, x + .14, *sorted((s * .98, s * 1.06)), z - .12, z + .55, .01) for s in (-1, 1)]
        parts += O.cage_ladder((x + .28, 0, .1), (x + .28, 0, z - 1.2), (1, 0, 0))
    return O.lean(Model(O.merged([*parts, *move]), lamps=lamps, moves=moves, many=K.gather(many)))


def _rooms(v):
    h, a = v.high, math.radians(v.rise)
    far = HINGE + (_main(v) + 2.9 + _out(v)) * math.cos(a)

    def box(x0, x1, y0, y1, z0, z1):
        Q = _spin(v, [(x, y, 0) for x in (x0, x1) for y in (y0, y1)])
        return (*(float(q) for q in (Q[:, 0].min(), Q[:, 0].max(), Q[:, 1].min(), Q[:, 1].max())), float(z0), float(z1))
    out = [(-2.6, 3.35, -3.2, 2.35, 0, h + 1.3), (-3.1, 3.3, -3.2, 3.0, h, h + HEAD + 3.8)]
    m = max(2, int((far - 1.0) / 6))
    for i in range(m):
        s0, s1 = 1.0 + (far - 1.0) * i / m, 1.0 + (far - 1.0) * (i + 1) / m
        z = [h + HEAD + (s - HINGE) * math.tan(a) for s in (s0, s1)]
        out.append(box(s0, s1, -1.2, 1.2, min(z) - 1.0, max(z) + 2.8))
    out.append(box(.9, HINGE + .45 * _main(v), -1.3, 1.3, h, h + HEAD + 1))
    if v.crutch == "yes":
        x = -(HINGE + .74 * _main(v))
        out.append((x - .7, x + 1.2, -2.05, 2.05, 0, h + HEAD + .4))
    return tuple(out)


def _high(f):
    return round(float(np.clip(.155 * f["length"], 7.5, 19)) * 2) / 2


def _reach(f):
    return round(float(np.clip(.33 * f["length"], 17, 36)))


TONES = (Option("white", "White"), Option("crane", "In the crane's colour", .6), Option("hull", "In the hull's colour", .5))
GANGWAY = Thing("work_gangway", "Gangway on a tower with a lift", _make, normal=4.2, fine=2.2, where="edge", most=1, likes=.72, over=True, ships=(55, 220), weight=0, size=lambda v: (6.8, 6.4, v.high + 4.6), rooms=_rooms, far="crane",
                mass=lambda v: 26 + 2.4 * v.high + 1.1 * v.reach, high=lambda v: .75 * v.high,
                fields=(SIDE, X, Number("high", "Height of the tower", 5, 26, .5, "m", True, G), Number("reach", "Gangway, all the way out", 14, 45, 1, "m", True, G), Number("turn", "Turned out (0 = at rest, along the ship)", -30, 180, 1, "°", True, G),
                        Number("rise", "Up (down: below 0)", -20, 20, 1, "°", True, G), Number("out", "Pushed out", 0, 100, 5, "%", True, G), Field("tone", "Tower", TONES, True, G),
                        Field("crutch", "Crutch to lie in", (Option("yes", "Yes"), Option("no", "No")), True, G)),
                auto={"high": _high, "reach": _reach, "turn": lambda f: 0, "rise": lambda f: 0, "out": lambda f: 0})


# ------------------------------------------------------------------------------------------------- boats come alongside
def _landing(v):
    """Two fender tubes down her side with a ladder between them, a gate in the rail, a small platform inside."""
    d = v.down + 1.2
    y = .62                                                              # the tubes stand off her side; the deck's edge is at y = 0
    tone = "yellow"
    o = [PL.tube("LANDING FENDER", tone, [(s * .95, -.1, -.35), (s * .95, y - .12, -.45), (s * .95, y, -.75), (s * .95, y, -d + .3), (s * .95, y - .15, -d), (s * .95, -.1, -d)], .16, 5 if K.light() else 14) for s in (-1, 1)]
    lamps, many = [], []
    if not K.light():
        o += [PL.tube("LANDING STAY", tone, [(s * .95, -.1, z), (s * .95, y, z)], .10, 10) for s in (-1, 1) for z in np.linspace(-1.5, -d + .9, max(2, round(d / 1.8)))]
        o += [PL.tube("LANDING LADDER", tone, [(s * .26, .30, 1.15), (s * .26, .30, -d + .2)], .035, 8) for s in (-1, 1)] + [PL.tube("LANDING RUNG", tone, [(-.26, .30, z), (.26, .30, z)], .018, 6) for z in np.arange(-d + .4, .1, .30)]
        o += [PL.tube("LANDING STAY", tone, [(s * .26, -.1, z), (s * .26, .30, z)], .03, 6) for s in (-1, 1) for z in np.linspace(-.6, -d + .8, 3)]
        o += [PL.slab("LANDING PLATFORM", "gear", -1.2, 1.2, -1.1, .05, 0, .10, 0), PL.slab("LANDING SILL", tone, -.6, .6, -.10, .05, .10, .13, 0)] + [PL.tube("LANDING RAIL", tone, [(s * .62, -.02, .1), (s * .62, -.02, 1.3), (s * .62, -.95, 1.3), (s * .62, -.95, .1)], .035, 8) for s in (-1, 1)]
        o += [PL.tube("LAMP POST", "upper", [(1.0, -.95, .1), (1.0, -.95, 3.2)], .055, 7), *F.lifebuoy((-1.05, -.95, 1.0), (0, -1, 0))]
        o.append(PL.tube("BUOY POST", "upper", [(-1.05, -.9, .1), (-1.05, -.9, 1.3)], .04, 6))
        lamps.append(F.flood(o, "flood.landing", (1.0, -.9, 3.2), (-.2, .6, -.8), .35, .26))
    return O.lean(Model(O.merged(o), lamps=lamps, many=many))


LANDING = Thing("boat_landing", "Landing for small boats", _landing, normal=1.4, where="edge", pair=True, most=1, likes=.12, over=True, ships=(40, 260), weight=0, asks=("tall",), size=lambda v: (2.5, .1, 3.4), rooms=lambda v: ((-1.3, 1.3, -1.25, .85, -v.down - 1.4, 3.6),), mass=lambda v: 2.0,
                fields=(X, Number("down", "Deck over the water", .8, 12, .1, "m", True, G)), auto={"down": lambda f: float(np.clip(f["tall"], .8, 12))})


# ------------------------------------------------------------------------------------------------- the work boat
def _boat(l, node="workboat"):
    """A fast boat for twelve people: aluminium hull with a fat fender round it, a cabin with panes all round, two jets. The gunwale's middle is the origin, bow to +x (as ``outfit.lifeboat``)."""
    n = 5 if K.light() else 9 if PL.plain() else 17
    b, d = .148 * l, .155 * l                                            # half its breadth, its depth under the gunwale
    X_ = np.linspace(-.5, .5, n)
    half = lambda t: b * min(1.0, max(.02, 1 - max(0.0, (t - .08) / .42) ** 2.6))               # noqa: E731
    keel = lambda t: -d * (1 - max(0.0, (t - .12) / .38) ** 2.4 * .92)                          # noqa: E731
    lift = lambda t: .10 * l * max(0.0, t) ** 1.8                                               # noqa: E731
    rings = []
    for t in X_:
        h, k, g = half(t), keel(t), lift(t)
        rings.append([(t * l, 0, k), (t * l, .80 * h, .52 * k), (t * l, h, g), (t * l, 0, g + .001), (t * l, -h, g), (t * l, -.80 * h, .52 * k)])
    o = [O.lofted("WORKBOAT HULL", "gear", rings, 22, node)]
    path = [(t * l, half(t) + .03, lift(t) - .10) for t in X_] + [(t * l, -half(t) - .03, lift(t) - .10) for t in X_[::-1]]
    o.append(PL.tube("WORKBOAT FENDER", "orange", path, .030 * l, 5 if K.light() else 10, node, closed=True))
    x0, x1, w, z = -.22 * l, .16 * l, .66 * b, .02
    h = 2.0
    cab = [(x0, z), (x1 + .7, z), (x1 + .62, z + .75), (x1 + .10, z + h), (x0 + .15, z + h)]
    o.append(K.side("WORKBOAT CABIN", "upper", cab, -w, w).moved(node=node))
    if K.light():
        return o
    o += [K.side("WORKBOAT ROOF", "orange", [(x0 - .05, z + h), (x1 + .22, z + h), (x1 + .12, z + h + .10), (x0 + .05, z + h + .10)], -w - .06, w + .06).moved(node=node)]
    for s in (-1, 1):                                                    # panes along its sides, a door aft of them
        a, e = x0 + 1.0, x1 + .05
        k = 3
        o += [PL.rbox("WORKBOAT PANE", "glass", ((e - a) / k - .14, .03, .72), (a + (e - a) * (i + .5) / k, s * (w + .012), z + 1.35), .06, 1, node) for i in range(k)]
        o += [PL.slab("WORKBOAT DOOR", "gear", x0 + .22, x0 + .86, *sorted((s * w, s * (w + .03))), z + .1, z + 1.85, .01, node)]
        o += [PL.tube("WORKBOAT RAIL", "rail", [(t * l, s * (half(t) - .10), lift(t) + q) for t in np.linspace(.12, .46, 7)], .022, 5, node) for q in (.45, .85)] + [PL.tube("WORKBOAT RAIL", "rail", [(t * l, s * (half(t) - .10), lift(t)), (t * l, s * (half(t) - .10), lift(t) + .85)], .02, 4, node) for t in np.linspace(.12, .46, 5)]
    c, q = math.cos(math.atan2(1.25, .52)), math.sin(math.atan2(1.25, .52))    # the front panes lie in the sloping front
    A = E([[q, 0, -c], [0, 1, 0], [c, 0, q]])
    o += [PL.rbox("WORKBOAT PANE", "glass", (.03, 2 * w / 3 - .10, .95), (0, 0, 0), .06, 1).moved(A, (x1 + .375, y, z + 1.38), node=node) for y in (-2 * w / 3, 0, 2 * w / 3)]
    zr = z + h + .10
    o += [PL.tube("WORKBOAT MAST", "upper", [(x0 + .5, s * .5, zr), (x0 + .8, s * .3, zr + 1.0), (x0 + .8, -s * .3, zr + 1.0)], .035, 6, node) for s in (-1, 1)] + [PL.slab("WORKBOAT RADAR", "white", x0 + .72, x0 + .88, -.55, .55, zr + 1.10, zr + 1.20, .02, node), PL.cyl("WORKBOAT RADAR", "white", (x0 + .8, 0, zr + 1.0), (x0 + .8, 0, zr + 1.12), .10, 10, node)]
    o += [PL.rbox("WORKBOAT RAFT", "white", (.9, .55, .45), (x1 - .7, 0, zr + .24), .10, 2, node), *[PL.rbox("WORKBOAT HATCH", "gear", (.7, .7, .06), (-.38 * l, y, .04), .02, 1, node) for y in (-.45 * b, .45 * b)], PL.cyl("WORKBOAT BOLLARD", "steel", (.38 * l, 0, lift(.38)), (.38 * l, 0, lift(.38) + .35), .07, 10, node)]
    o += [PL.cyl("WORKBOAT JET", "dark", (-.5 * l, y, -.55 * d), (-.5 * l - .28, y, -.55 * d), .17, 14, node) for y in (-.4 * b, .4 * b)]
    return o


def _workboat(v):
    l = v.long
    parts, moves = O.davits(l, "workboat", title="Work boat", tone="upper")
    names = {p.name for p in O.lifeboat(l, "workboat")}
    y, z = 2.35 + .02 * l, 2.75
    parts = [p for p in parts if p.name not in names] + F.turned(_boat(l), t=(0, y, z))
    if not K.light():                                                    # slings from the blocks to the eyes on her deck
        for x in (-.36 * l, .37 * l):
            up = z + .155 * l * .95 + .42
            parts += [PL.tube("WORKBOAT SLING", "steel", [(x * .985, y, up), (x + g, y + q, z + (.35 if x > 0 else .08))], .022, 5, "workboat") for g in (-.45, .45) for q in (-.45, .45)] + [PL.cyl("WORKBOAT EYE", "steel", (x + g, y + q, z - .05), (x + g, y + q, z + (.38 if x > 0 else .12)), .035, 8, "workboat") for g in (-.45, .45) for q in (-.45, .45)]
    many = [] if K.light() else K.guard([(-.5 * l, .05, 0), (.5 * l, .05, 0)])
    return O.lean(Model(O.merged([p.moved(t=(0, -.5 * O.davit_room(l)[1] - .05, 0), node=p.node) for p in parts]), moves={n: _to(m, -.5 * O.davit_room(l)[1] - .05) for n, m in moves.items()}, many=K.gather(K.moved_many(many, E([0, -.5 * O.davit_room(l)[1] - .05, 0])))))


def _to(m, y):
    from dataclasses import replace
    return replace(m, at=(m.at[0], m.at[1] + y, m.at[2]))


WORKBOAT = Thing("work_boat", "Fast work boat in davits", _workboat, normal=2.4, fine=1.4, where="edge", most=2, likes=.95, over=True, ships=(60, 260), weight=0, size=lambda v: (v.long + 1.4, O.davit_room(v.long)[1] + .2, O.davit_room(v.long)[2]), far="orange", mass=lambda v: .9 * v.long,
                 fields=(SIDE, X, Number("long", "Length", 7, 13, .5, "m", True, G)), auto={"long": lambda f: round(float(np.clip(.12 * f["length"], 8, 12)) * 2) / 2})
MODULES = (GANGWAY, LANDING, WORKBOAT)
