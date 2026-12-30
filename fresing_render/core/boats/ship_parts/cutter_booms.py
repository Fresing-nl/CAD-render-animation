"""What stands beside the opening of a dredger with a cutter (task 0890e3): on a large one a boom at each corner of her bow that puts the side anchors out without another boat, a small crane on a
pillar for what is changed at the cutter and the pumps; behind her the pipe that floats and carries off the sand."""
import math

import numpy as np

from .. import cutter_gear as G, dredge_gear as D, fit as F, plain as PL, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from ..ship_pontoon import plan_of
from .cutter_ladder import anchor
from .deck_things import X

E = np.array
C = D.C


# ------------------------------------------------------------------------------------------------- the booms
def boom(v) -> dict:
    p = plan_of(v)
    k = p.k
    turn = {"in": 0.0, "out": 100.0}[v.state]
    return {"p": p, "k": k, "long": min(p.slot - 1.6 * k, .37 * p.length), "high": 11.2 * k, "pin": 1.2 * k, "up": 24.0, "turn": turn}


def _boom(v):
    q = boom(v)
    k, L, H, z0 = q["k"], q["long"], q["high"], q["pin"]
    a = math.radians(q["up"])
    n = "anchor_boom"
    r = .27 * k
    R = .52 * k                                                         # the mast's radius
    parts = [D.cyl("BOOM MAST", C, (0, 0, 0), (0, 0, H), R, 34), D.cyl("MAST FOOT", C, (0, 0, 0), (0, 0, .09 * k), R * 1.38, 34), D.cyl("MAST RING", C, (0, 0, .62 * k), (0, 0, .70 * k), R * 1.16, 34)]
    if not K.light():
        parts += [K.side("MAST KNEE", C, [(R * .98, .08 * k), (R * 1.34, .08 * k), (R * 1.12, .64 * k), (R * .98, .64 * k)], -.02, .02).moved(D.about((0, 0, 1), t)) for t in np.arange(12) * 30]
    # everything that goes round, drawn lying aft
    tip = E([-L * math.cos(a), 0, z0 + L * math.sin(a)])
    foot = E([-R - .50 * k, 0, z0 + .22 * k])
    got = [D.cyl("ANCHOR BOOM", C, foot, tip, r, 24, n), D.cyl("BOOM COLLAR", C, (0, 0, z0 - .30 * k), (0, 0, z0 + .34 * k), R + .07 * k, 34, n), D.cyl("BOOM COLLAR", C, (0, 0, H - .30 * k), (0, 0, H + .06 * k), R + .06 * k, 34, n)]
    top = E([-R - .30 * k, 0, H - .10 * k])
    got += [D.tube("BOOM ROPE", "steel", [top + [0, s * .10 * k, 0], c + [0, s * .14 * k, r]], .020, 5, n) for c in (tip,) for s in (-1, 1)]
    block = tip + [.12 * k, 0, -.55 * k]
    got += [D.tube("BOOM ROPE", "steel", [block + [0, s * .06, 0], tip + [.12 * k, s * .06, 0]], .018, 5, n) for s in (-1, 1)]
    if not K.light():
        got += [K.side("BOOM FORK", C, [(-R - .78 * k, z0), (-R * .8, z0 - .26 * k), (-R * .8, z0 + .30 * k), (-R - .78 * k, z0 + .44 * k)], s * .31 * k - .035, s * .31 * k + .035, n) for s in (-1, 1)] + [G.across("BOOM PIN", "steel", -R - .50 * k, -.40 * k, .40 * k, z0 + .22 * k, .10 * k, n, 14)]
        got += [m for m in D.wheel(tip[0] + .12 * k, 0, tip[2] - .12 * k, .20 * k, .05 * k, n, "y")] + [K.side("BOOM CHEEK", C, [(tip[0] - .12 * k, tip[2] - .28 * k), (tip[0] + .36 * k, tip[2] - .28 * k), (tip[0] + .40 * k, tip[2] + .10 * k), (tip[0] - .12 * k, tip[2] + .16 * k)], s * .12 * k - .02, s * .12 * k + .02, n) for s in (-1, 1)] + [K.side("MAST CHEEK", C, [(-R * .8, H - .40 * k), (top[0] - .16 * k, H - .24 * k), (top[0] - .16 * k, H + .04 * k), (-R * .8, H + .05 * k)], s * .12 * k - .025, s * .12 * k + .025, n) for s in (-1, 1)]
        got += [m for m in D.wheel(top[0], 0, top[2], .17 * k, .05 * k, n, "y")]
        got += [PL.rbox("ANCHOR BLOCK", "yellow", (.34 * k, .20 * k, .46 * k), tuple(block + [0, 0, -.1 * k]), .05 * k, 2, n)]
        t = (.20, .74, .93)
        got += [D.cyl("BOOM RING", C, foot + (tip - foot) * (f - .006), foot + (tip - foot) * (f + .006), r * 1.22, 24, n) for f in t]
        d = (tip - foot) / np.linalg.norm(tip - foot)
        got += [D.tube("BOOM ROPE", "steel", [foot + d * .8 * k + [0, 0, r + .07], tip - d * .1 * k + [0, 0, r + .05]], .018, 5, n)]
    if v.state == "out":                                                # an anchor hangs under the block, its flukes down
        got += [m.moved(D.about((0, 1, 0), 90), block + [0, 0, -.35 * k], node=n) for m in anchor(.66 * k)]
    else:                                                               # nothing on the hook: they lie on the ground, or in the row on her deck
        got.append(D.tube("BOOM HOOK", "steel", [tuple(block + [math.sin(t) * .13 * k, 0, -.48 * k - math.cos(t) * .13 * k]) for t in np.linspace(-2.6, 1.6, 8)], .035 * k, 8, n))
    parts += D.turned_about(got, (0, 0, 0), (0, 0, -1), q["turn"])
    rest = foot + (tip - foot) * .52                                    # the post it lies on when it is in
    parts += [D.cyl("BOOM REST", C, (rest[0], 0, 0), (rest[0], 0, rest[2] - r - .36 * k), .27 * k, 24)]
    if not K.light():
        parts += [PL.slab("BOOM REST", C, rest[0] - .24 * k, rest[0] + .24 * k, -.52 * k, .52 * k, rest[2] - r - .37 * k, rest[2] - r - .23 * k, .02), PL.slab("REST PAD", "rubber", rest[0] - .22 * k, rest[0] + .22 * k, -.3 * k, .3 * k, rest[2] - r - .24 * k, rest[2] - r - .16 * k, .01)]
        parts += [PL.slab("BOOM REST", C, rest[0] - .20 * k, rest[0] + .20 * k, s * .46 * k - .05 * k, s * .46 * k + .05 * k, rest[2] - r - .37 * k, rest[2] + .06 * k, .02) for s in (-1, 1)]
        parts += [D.cyl("BOOM REST", C, (rest[0], 0, 0), (rest[0], 0, .06), .42 * k, 24)]
        parts += [] if PL.plain() else F.ladder((R + .20, 0, .9 * k), (R + .20, 0, H - .5), .34, "workgear")
        parts += [m.moved(t=(1.75 * k, -.1 * k, 0)) for m in F.winch((0, 0, 0), 0, 1.05 * k, "workgear", "steel")]
    moves = {n: Move((0, 0, 0), (0, 0, -1), "turn", -q["turn"], 115 - q["turn"], title="Anchor boom")}
    return PL.trimmed(Model(S._joined(parts), moves=moves))


def _boom_distant(v) -> list:
    q = boom(v)
    k, a, t = q["k"], math.radians(q["up"]), math.radians(q["turn"])
    L = q["long"]
    return [D.beam("FAR", C, (0, 0, 0), (0, 0, q["high"]), .95 * k, .95 * k), D.beam("FAR", C, (0, 0, q["pin"]), (-L * math.cos(a) * math.cos(t), L * math.cos(a) * math.sin(t), q["pin"] + L * math.sin(a)), .5 * k, .5 * k, (.1, 1, 0))]


def _boom_rooms(v):
    q = boom(v)
    k, L, H, z0 = q["k"], q["long"], q["high"], q["pin"]
    out = [(-.74 * k, .62 * k + .25, -.74 * k, .74 * k, 0, H + .3), (1.3 * k, 2.2 * k, -.8 * k, .72 * k, 0, .75 * k)]
    t, a = math.radians(q["turn"]), math.radians(q["up"])
    n = 8
    for i in range(n):
        s = E([i / n, (i + 1) / n]) * L * math.cos(a)
        x, y = -s * math.cos(t), s * math.sin(t)
        z = z0 + s * math.tan(a)
        g = .2 * k if i == n - 1 else 0.0                               # (the anchor under its end)
        top = H + .1 + (z0 + L * math.sin(a) - H) * s[0] / (L * math.cos(a))
        out.append((x.min() - .5 * k - g, x.max() + .5 * k + g, y.min() - .75 * k - g, y.max() + .75 * k + g, z[0] - ((2.75 if v.state == "out" else 1.6) * k if i == n - 1 else .5 * k), max(top, z[1] + .4 * k)))
    c = -1.02 * k - (L * math.cos(a) - 1.02 * k) * .52
    out.append((c - .45 * k, c + .45 * k, -.55 * k, .55 * k, 0, z0 + .55 * L * math.sin(a) + .3 * k))
    return tuple(tuple(float(g) for g in b) for b in out)


def _corners(v, room):
    y = plan_of(v).beam / 2 - .74 * plan_of(v).k
    x = v.length / 2 - 3.1 * plan_of(v).k
    return ((x, y, (1, 1)), (x, -y, (1, -1)))


BOOMS = Thing("anchor_booms", "Pair of anchor booms", _boom, normal=1.6, where="edge", ships=(42, 75), weight=0, over=True, spots=_corners, needs=(("cuts", "Anchor booms stand beside the opening for a cutter's ladder"),), asks=("length", "beam", "tall", "cuts"),
              size=lambda v: (2.0, 2.0, boom(v)["high"]), rooms=_boom_rooms, mass=lambda v: 5.5 * plan_of(v).k ** 3, high=lambda v: 3.2 * plan_of(v).k, far="crane", distant=_boom_distant, moving={"anchor_boom": "Anchor boom"},
              fields=(Field("state", "Where they are", (Option("in", "Along her sides"), Option("out", "Out, over the anchors")), True, "On deck"),))


# ------------------------------------------------------------------------------------------------- the crane on a pillar
def _jib(v):
    k, H, L = v.big, v.high, v.reach
    q1 = "pillar_jib"
    a = math.radians(4)
    parts = [D.cyl("PILLAR", C, (0, 0, 0), (0, 0, H), .46 * k, 32), D.cyl("PILLAR FLANGE", C, (0, 0, 0), (0, 0, .08), .64 * k, 32), D.cyl("PILLAR RING", "gear", (0, 0, H), (0, 0, H + .14 * k), .52 * k, 32)]
    z = H + .80 * k
    d = E([math.cos(a), 0, math.sin(a)])
    o, tip = E([0, 0, z]), E([0, 0, z]) + d * L
    got = [D.cyl("JIB HEAD", C, (0, 0, H + .14 * k), (0, 0, z + .45 * k), .45 * k, 30, q1), D.beam("JIB", C, o - d * .3 * k, tip, .42 * k, .92 * k, (0, 1, 0), q1, .26 * k, .34 * k)]
    hook = tip + [-.18 * k, 0, 0]
    got += [D.tube("JIB ROPE", "steel", [hook + [0, s * .05, -.1], hook + [0, s * .05, -1.6 * k]], .012, 5, q1) for s in (-1, 1)]
    if not K.light():
        got += [D.cyl("JIB RAM", C, (.50 * k, 0, H + .30 * k), o + d * .30 * L - [0, 0, .46 * k], .09 * k, 18, q1), D.cyl("JIB ROD", "chrome", o + d * .27 * L - [0, 0, .48 * k], o + d * .40 * L - [0, 0, .32 * k], .055 * k, 14, q1)]
        got += [PL.rbox("JIB HOIST", "gear", (.80 * k, .40 * k, .42 * k), tuple(o - d * .80 * k + [0, 0, .12 * k]), .05, 2, q1), D.cyl("JIB HOIST", "steel", tuple(o + d * .1 * k + [0, -.18 * k, .56 * k]), tuple(o + d * .1 * k + [0, .18 * k, .56 * k]), .16 * k, 20, q1)]
        got += [D.tube("JIB ROPE", "steel", [o + d * .15 * k + [0, 0, .62 * k], tip + [-.12 * k, 0, .20 * k]], .012, 5, q1), *D.wheel(tip[0] - .12 * k, 0, tip[2] + .04 * k, .15 * k, .04 * k, q1, "y")]
        got += [PL.rbox("HOOK BLOCK", "yellow", (.24 * k, .16 * k, .34 * k), tuple(hook + [0, 0, -1.72 * k]), .04, 2, q1), D.tube("HOOK", "steel", [tuple(hook + [math.sin(t) * .10 * k, 0, -2.06 * k - math.cos(t) * .10 * k]) for t in np.linspace(-2.6, 1.6, 8)], .026 * k, 8, q1)]
        parts += [D.K.side("PILLAR KNEE", C, [(.45 * k, .08), (.62 * k, .08), (.45 * k, .55 * k)], -.02, .02).moved(D.about((0, 0, 1), t)) for t in np.arange(6) * 60]
        parts += F.ladder((-.46 * k - .20, 0, .2), (-.46 * k - .20, 0, H - .3), .36, "workgear")
        if not PL.plain():                                              # hoops round the ladder
            x = -.46 * k - .20
            parts += [D.tube("LADDER CAGE", C, [(x + .02, .18, h), (x - .22, .32, h), (x - .55, .22, h), (x - .62, 0, h), (x - .55, -.22, h), (x - .22, -.32, h), (x + .02, -.18, h)], .014, 5) for h in np.arange(2.2, H - .2, .75)]
            parts += [D.tube("LADDER CAGE", C, [(x + b, c, 2.2), (x + b, c, H - .35)], .012, 5) for b, c in ((-.62, 0), (-.40, .28), (-.40, -.28))]
            parts += [PL.slab("LADDER BRACKET", C, x, -.42 * k, s * .17 - .02, s * .17 + .02, h, h + .04, 0) for h in np.arange(.9, H - .3, 1.5) for s in (-1, 1)]
    return PL.trimmed(Model(S._joined(parts + got), moves={q1: Move((0, 0, H), (0, 0, 1), "turn", -95, 95, title="Pillar crane")}))


def _jib_distant(v) -> list:
    k, z = v.big, v.high + .8 * v.big
    return [D.beam("FAR", C, (0, 0, 0), (0, 0, z), .9 * k, .9 * k), D.beam("FAR", C, (-.4 * k, 0, z), (v.reach, 0, z + .07 * v.reach), .45 * k, .8 * k, (0, 1, 0))]


def _stand(first):
    return Field("stand", "Stands", (Option(first, first.capitalize()), Option("port" if first == "starboard" else "starboard", "Port" if first == "starboard" else "Starboard")), True, "Cranes")


JIB = Thing("pillar_jib", "Crane on a pillar", _jib, where="crane", most=4, ships=(24, 90), weight=0, size=lambda v: (1.5 * v.big, 1.34 * v.big, v.high + 2 * v.big), mass=lambda v: 3.4 * v.big ** 2, high=lambda v: .7 * v.high, far="crane", distant=_jib_distant, moving={"pillar_jib": "Pillar crane"},
            rooms=lambda v: ((-.55 * v.big - .85, .66 * v.big, -.66 * v.big, .66 * v.big, 0, v.high), (-1.35 * v.big, v.reach + .3 * v.big, -.45 * v.big, .45 * v.big, v.high - 1.9 * v.big + min(0, .14 * v.reach - .6), v.high + 1.5 * v.big + .15 * v.reach)),
            asks=("length",), fields=(_stand("port"), Number("high", "Height of its pillar", 2.5, 9, .1, "m", True, "Cranes"), Number("reach", "Reach", 3, 11, .1, "m", True, "Cranes"), Number("big", "Size", .6, 1.6, .02, "", True, "Cranes"), X),
            auto={"high": lambda f: float(np.clip(2.2 + .10 * f["length"], 4.4, 8.2)), "reach": lambda f: float(np.clip(.13 * f["length"], 4, 8)), "big": lambda f: float(np.clip(.62 + .009 * f["length"], .75, 1.2))})


# ------------------------------------------------------------------------------------------------- the pipe that floats
def _line(v, n=None):
    """Its middle on the water from where it leaves her, aft and a little to one side: points, outwards from (0, 0)."""
    n = n or max(6, int(v.far / 1.5))
    t = np.linspace(0, 1, n + 1)
    s = 1 if v.bends == "port" else -1
    return np.column_stack([-v.far * (t - .10 * t ** 3), s * v.far * (.30 * t ** 2 - .06 * np.sin(5 * t) * t), np.zeros(n + 1)])


def _float(v):
    p = plan_of(v)
    k, r, z = p.k, p.pipe, -(p.tall - .20 * p.k)
    P = _line(v) + [0, 0, z]
    P[0, 2] = p.outlet[2]
    parts = [D.tube("FLOATING PIPE", "rubber", P, r, 22)]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    step = 5.6 * k + 1.0
    for i, a in enumerate(np.arange(3.2 * k, s[-1] - .4, step)):
        at = lambda q: E([np.interp(q, s, P[:, j]) for j in range(3)])  # noqa: E731
        c, d = at(a), at(a + .1) - at(a - .1)
        d /= np.linalg.norm(d)
        h = 1.05 * k
        parts += [F.cyl("FLOAT", "orange" if i % 2 == 0 else "yellow", c - d * h + [0, 0, -.02], c + d * h, r + .36 * k, 10 if K.light() else D.few(30), bevel=0 if K.light() else .10 * k)]
        if not K.light():
            parts += [D.cyl("FLOAT BAND", "black", c + d * (g * h * .5 - .04), c + d * (g * h * .5 + .04), r + .37 * k, 30) for g in (-1, 1)]
            m = at(min(a + step / 2, s[-1]))
            parts += [D.cyl("PIPE FLANGE", "casing", m - d * g - d * .03, m - d * g + d * .03, r * 1.30, 26) for g in ((-.05, .05) if not PL.plain() else (0,))]
    return PL.trimmed(Model(S._joined(parts)))


def _float_rooms(v):
    p, P = plan_of(v), _line(v, 8)
    w = p.pipe + .5 * p.k
    z = -p.tall
    return tuple((float(b[0] - .25), float(a[0]), float(min(a[1], b[1]) - w), float(max(a[1], b[1]) + w), z - w - .2, z + w + .5 * p.k) for a, b in zip(P, P[1:]))


FLOAT = Thing("floating_pipe", "Floating pipe behind her", _float, normal=1.5, where="edge", ships=(14, 75), weight=0, over=True, spots=lambda v, room: ((-v.length / 2 + plan_of(v).outlet[0] - .36 * plan_of(v).k, plan_of(v).outlet[1], (1, 1)),),
              needs=(("cuts", "The floating pipe goes on from the pipe of a dredger with a cutter"),), asks=("length", "beam", "tall", "cuts"), size=lambda v: (1.0, 1.0, 1.0), rooms=_float_rooms, mass=0, far="workpipe",
              fields=(Number("far", "How much of it is seen", 10, 120, 1, "m", True, "On deck"), Field("bends", "Bends to", (Option("starboard", "Starboard"), Option("port", "Port")), True, "On deck")), auto={"far": lambda f: float(np.clip(1.1 * f["length"], 18, 70))})
MODULES = (BOOMS, JIB, FLOAT)
