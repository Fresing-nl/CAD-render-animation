"""What stands beside the opening of a dredger with a cutter (task 0890e3): on a large one a boom at each corner of her bow that puts the side anchors out without another boat, a small crane on a
pillar for what is changed at the cutter and the pumps; behind her the pipe that floats and carries off the sand."""
import math

import manifold3d as m3
import numpy as np

from .. import cutter_gear as G, dredge_gear as D, fit as F, plain as PL, reeve as RV, ship_kit as K, steel_house as S
from ..cabin import ccw
from ..hull import arrays
from ..model import Model, Move
from ...vehicles.kit import part
from ..ship_frame import Field, Number, Option, Thing
from ..ship_pontoon import plan_of
from .cutter_ladder import anchor
from .deck_things import X

E = np.array
C = D.C


# ------------------------------------------------------------------------------------------------- the booms
ROPE = .014                                                             # the radius of the booms' and the crane's ropes


def boom(v) -> dict:
    p = plan_of(v)
    k = p.k
    turn = {"in": 0.0, "out": 100.0}[v.state]
    a, L, z0 = math.radians(24.0), min(p.slot - 1.6 * k, .37 * p.length), 1.2 * k
    R, r = .52 * k, .27 * k                                             # the mast's and the boom's radius
    foot, d = E([-R - .50 * k, 0, z0 + .22 * k]), E([-math.cos(a), 0, math.sin(a)])
    n = L - (R + .50 * k) / math.cos(a)                                 # the boom from its pin to its end
    tip = foot + d * n
    wheel = tip + d * .36 * k + E([math.sin(a), 0, math.cos(a)]) * .13 * k                               # the wheel its rope goes down from, beyond the end
    return {"p": p, "k": k, "long": L, "high": 11.2 * k, "pin": z0, "up": 24.0, "turn": turn, "R": R, "r": r, "foot": foot, "d": d, "n": n, "tip": tip, "wheel": wheel, "block": wheel + [-.07 * k, 0, -1.25 * k], "at": .52}


def _saddle(q) -> tuple:
    """(the bed a boom lies on, a flat place outside it) as a shape across the boom: y, and height square to it from its middle. Open to the side it goes out to."""
    k, r = q["k"], q["r"]
    b = .06 * k
    out = m3.CrossSection([ccw([(-r - .14 * k, -r - .30 * k), (r + .10 * k, -r - .30 * k), (r + .10 * k, -r - .02 * k), (0, -r - .02 * k), (0, .02 * k), (-r - .14 * k, .02 * k)])])
    bed = m3.CrossSection([ccw([(-r - b, -r - b), (r * .9, -r - b), (r * .9, -r - .004), (0, -r - .004), (0, .02 * k), (-r - b, .02 * k)])]) - m3.CrossSection.circle(r + .004, 16 if PL.plain() else 40)
    return out - m3.CrossSection.circle(r + b, 16 if PL.plain() else 40) - m3.CrossSection([ccw([(-.01, -r - b), (r + .2 * k, -r - b), (r + .2 * k, .1 * k), (-.01, .1 * k)])]), bed


def _boom(v):
    q = boom(v)
    k, H, z0, R, r, foot, d, tip, W, B = (q[i] for i in ("k", "high", "pin", "R", "r", "foot", "d", "tip", "wheel", "block"))
    n = "anchor_boom"
    parts = [D.cyl("BOOM MAST", C, (0, 0, 0), (0, 0, H), R, 34), D.cyl("MAST FOOT", C, (0, 0, 0), (0, 0, .09 * k), R * 1.38, 34), D.cyl("MAST RING", C, (0, 0, .62 * k), (0, 0, .70 * k), R * 1.16, 34)]
    if not K.light():
        parts += [K.side("MAST KNEE", C, [(R * .98, .08 * k), (R * 1.34, .08 * k), (R * 1.12, .64 * k), (R * .98, .64 * k)], -.02, .02).moved(D.about((0, 0, 1), t)) for t in np.arange(12) * 30]
    # everything that goes round, drawn lying aft
    got = [D.cyl("ANCHOR BOOM", C, foot, tip, r, 24, n), D.cyl("BOOM COLLAR", C, (0, 0, z0 - .30 * k), (0, 0, z0 + .34 * k), R + .07 * k, 34, n), D.cyl("BOOM COLLAR", C, (0, 0, H - .30 * k), (0, 0, H + .06 * k), R + .06 * k, 34, n)]
    top = E([-R - .34 * k, 0, H - .12 * k])
    low = tip - d * .35 * k + E([math.sin(math.radians(q["up"])), 0, math.cos(math.radians(q["up"]))]) * (r + .16 * k)
    u = (low - top) / np.linalg.norm(low - top)
    # its rope: off a drum on the boom's own heel, along its back, over the wheel at its end, round the block, up again to where it is made fast: so it goes round with the boom without twisting
    side = E([math.sin(math.radians(q["up"])), 0, math.cos(math.radians(q["up"]))])                   # square to the boom, up
    drum = foot + d * 1.15 * k + side * (r + .42 * k)
    rd, rb = .19 * k, .12 * k
    S_ = [(-drum[0], drum[2], .0, rd, -1), (-W[0], W[2], .0, .20 * k, -1), (-B[0], B[2], .0, rb, -1), (-B[0] - rb, W[2] - .42 * k, .0, 0, 0)]
    line = RV.plane(RV.path(S_), a=(-1.0, 0, 0))
    got += RV.rope("BOOM ROPE", line, ROPE, n) + RV.socket(line[-1], line[-2] - line[-1], ROPE, n)
    got += [D.tube("BOOM STAY", "steel", [top + [0, s * .13 * k, 0], low + [0, s * .13 * k, 0]], .020, 6, n) for s in (-1, 1)]
    hook, inside = RV.hook_block(B, rb, .045 * k, ROPE, .8 * k, n)
    got += hook
    if not K.light():
        got += [m for s in (-1, 1) for a_, b_ in ((top, u), (low, -u)) for m in RV.socket(a_ + [0, s * .13 * k, 0], b_, .020, n)]
        got += [G.across("STAY PIN", "steel", top[0], -.20 * k, .20 * k, top[2], .045 * k, n, 14), G.across("STAY PIN", "steel", low[0], -.20 * k, .20 * k, low[2], .045 * k, n, 14)]
        got += [K.side("MAST CHEEK", C, [(-R * .8, H - .42 * k), (top[0] - .10 * k, top[2] - .12 * k), (top[0] - .10 * k, top[2] + .10 * k), (-R * .8, H + .04 * k)], y - .016, y + .016, n) for y in (-.055 * k, .055 * k)]
        got += [K.side("BOOM EAR", C, [tuple((low + d * a_ + side * b_)[[0, 2]]) for a_, b_ in ((-.24 * k, -.20 * k), (.24 * k, -.20 * k), (.09 * k, .09 * k), (-.09 * k, .09 * k))], y - .016, y + .016, n) for y in (-.055 * k, .055 * k)]
        got += [K.side("BOOM FORK", C, [(-R - .78 * k, z0), (-R * .8, z0 - .26 * k), (-R * .8, z0 + .30 * k), (-R - .78 * k, z0 + .44 * k)], s * .31 * k - .035, s * .31 * k + .035, n) for s in (-1, 1)] + [G.across("BOOM PIN", "steel", -R - .50 * k, -.40 * k, .40 * k, z0 + .22 * k, .10 * k, n, 14)]
        # its end: two cheeks with the wheel between them, a pin where the rope ends
        ch = [(tip[0] + .25 * k, tip[2] - .33 * k), (tip[0] + .12 * k, tip[2] + .30 * k), (W[0], W[2] + .27 * k), (W[0] - .22 * k, W[2] + .10 * k), (W[0] - .20 * k, W[2] - .12 * k), (line[-1][0] - .07 * k, line[-1][2] - .07 * k), (line[-1][0] + .08 * k, line[-1][2] - .07 * k)]
        got += [K.side("BOOM CHEEK", C, ch, s * .10 * k - .014, s * .10 * k + .014, n) for s in (-1, 1)] + [G.across("BOOM WHEEL PIN", "steel", W[0], -.16 * k, .16 * k, W[2], .05 * k, n, 14), G.across("DEAD END PIN", "steel", line[-1][0], -.14 * k, .14 * k, line[-1][2], .026 * k, n, 10)]
        got += RV.sheave(W, (0, 1, 0), .20 * k, ROPE, .045 * k, n)
        # its drum: between two plates on the boom, an oil motor at one side, a hose along the boom to the mast
        got += [G.across("BOOM WINCH", "steel", drum[0], -.20 * k, .20 * k, drum[2], rd - ROPE, n, 24)] + [G.across("BOOM WINCH", C, drum[0], *sorted((s * .20 * k, s * .225 * k)), drum[2], rd * 1.42, n, 24) for s in (-1, 1)]
        got += [K.side("WINCH PLATE", C, [tuple((drum + d * a_ + side * b_)[[0, 2]]) for a_, b_ in ((-.34 * k, -.56 * k), (.34 * k, -.56 * k), (.12 * k, .12 * k), (-.12 * k, .12 * k))], s * .255 * k - .012, s * .255 * k + .012, n) for s in (-1, 1)]
        got += [G.across("BOOM MOTOR", "gear", drum[0], .265 * k, .56 * k, drum[2], .13 * k, n, 18), G.across("WINCH SHAFT", "steel", drum[0], -.29 * k, .27 * k, drum[2], .045 * k, n, 12)]
        got += [] if PL.plain() else [D.tube("WINCH ROPE", "rusty", [tuple(drum + E([math.cos(t) * (rd + .002), y * k, math.sin(t) * (rd + .002)])) for t in np.linspace(0, 2 * math.pi, 15)[:-1]], ROPE * 1.05, 5, n, closed=True) for y in np.arange(-.17, .171, .045)]
        got += [] if PL.plain() else [D.tube("OIL HOSE", "rubber", [tuple(drum + [0, .50 * k + g, -.10 * k]), tuple(foot + d * .35 * k + [0, .36 * k + g, .10 * k]), (-R * .55, R + .13 * k + g, z0 + .10 * k), (.02, R + .06 * k + g, z0 + .02)], .016, 5, n, spline=4) for g in (0, .05)]
        got += [D.cyl("BOOM RING", C, foot + (tip - foot) * (f - .006), foot + (tip - foot) * (f + .006), r * 1.22, 24, n) for f in (.36, .72)]
    if v.state == "out":                                                # an anchor hangs from the hook by its shackle, its flukes down
        s = .66 * k
        got += [m.moved(D.about((0, 1, 0), 90), (B[0], B[1], inside + .02 * k), node=n) for m in anchor(s)]
    parts += D.turned_about(got, (0, 0, 0), (0, 0, -1), q["turn"])
    moves = {n: Move((0, 0, 0), (0, 0, -1), "turn", -q["turn"], 115 - q["turn"], title="Anchor boom")}
    if not K.light():                                                   # what turns it: a toothed ring under its collar, a motor on the mast
        zr = z0 - .42 * k
        parts += [m for m in D.turned_about([F.outward(F.revolve("SLEW RING", "gear", [(R + .012, zr), (R + .16 * k, zr), (R + .16 * k, z0 - .29 * k), (R + .012, z0 - .29 * k)], D.few(48), "z", 30, closed=True)).moved(node=n)], (0, 0, 0), (0, 0, -1), q["turn"])]
        parts += [D.cyl("SLEW PINION", "steel", (R + .235 * k, 0, zr), (R + .235 * k, 0, z0 - .30 * k), .073 * k, 14), D.cyl("SLEW MOTOR", "gear", (R + .235 * k, 0, zr - .42 * k), (R + .235 * k, 0, zr - .02), .12 * k, 18), PL.slab("SLEW BRACKET", C, R * .9, R + .40 * k, -.15 * k, .15 * k, zr - .055 * k, zr - .015 * k, .005)]
    _rest(q, parts, moves, v.state == "out")
    if not K.light() and not PL.plain():
        parts += F.ladder((R + .20, 0, z0 + .55 * k), (R + .20, 0, H - .5), .34, "workgear")
    return PL.trimmed(Model(S._joined(parts), moves=moves))


def _rest(q, parts, moves, away):
    """The post it lies on when it is in: a bed as steep as the boom, a cheek on her side; on the side it goes out to a jaw that folds down first, so nothing stands in its way."""
    k, r, foot, d, tip = (q[i] for i in ("k", "r", "foot", "d", "tip"))
    c = foot + (tip - foot) * q["at"]
    a = math.radians(q["up"])
    up = E([math.sin(a), 0, math.cos(a)])
    base = c - up * (r + .30 * k)                                       # the middle of the bed's underside
    parts.append(D.cyl("BOOM REST", C, (base[0], 0, 0), (base[0], 0, base[2] + .04 * k), .20 * k, 24))
    parts += [] if K.light() else [D.cyl("BOOM REST", C, (base[0], 0, 0), (base[0], 0, .05), .36 * k, 24)]
    M = np.column_stack([-d, [0, 1.0, 0], up])                          # x down along the boom, y to port, z square to it
    for (cs, name, mat, h) in () if K.light() else zip(_saddle(q), ("REST BED", "REST PAD"), (C, "rubber"), (.18 * k, .16 * k)):
        V, T = arrays(cs.extrude(2 * h).transform(E([[0, 0, 1.0, -h], [1.0, 0, 0, 0], [0, 1.0, 0, 0]])))
        parts.append(part(name, mat, V, T, 30).moved(M, c))
    # the jaw: its hinge under the outer corner of the bed
    y, z = r + .16 * k, -r - .16 * k
    j = "boom_jaw"
    own = [D.beam("REST JAW", C, (0, 0, 0), (0, .02 * k, r + .30 * k), .30 * k, .07 * k, (1.0, 0, 0), j), PL.slab("REST JAW PAD", "rubber", -.13 * k, .13 * k, -.10 * k + .004, -.02 * k, .10 * k, r + .26 * k, .005, j), D.cyl("JAW PIN", "steel", (-.24 * k, 0, 0), (.24 * k, 0, 0), .035 * k, 12, j)]
    turn = 105.0 if away else 0.0
    own = D.turned_about(own, (0, 0, 0), (-1.0, 0, 0), turn)
    at = c + M @ E([0, y, z])
    if K.light():
        own = own[:1]
    parts += [m.moved(M, at, node=j) for m in own] + [D.cyl("JAW KNUCKLE", C, at + M @ E([s * .21 * k - .025 * k, 0, 0]), at + M @ E([s * .21 * k + .025 * k, 0, 0]), .065 * k, 14) for s in (-1, 1)] + [m.moved(M, c) for s in (-1, 1) for m in (PL.slab("JAW KNUCKLE", C, s * .21 * k - .025 * k, s * .21 * k + .025 * k, r - .10 * k, y, z - .06 * k, z + .05 * k, 0),)]
    moves[j] = Move(tuple(at), tuple(M @ E([-1.0, 0, 0])), "turn", -turn, 105.0 - turn, title="Jaw of the boom's rest")


def _boom_distant(v) -> list:
    q = boom(v)
    k, a, t = q["k"], math.radians(q["up"]), math.radians(q["turn"])
    L = q["long"]
    return [D.beam("FAR", C, (0, 0, 0), (0, 0, q["high"]), .95 * k, .95 * k), D.beam("FAR", C, (0, 0, q["pin"]), (-L * math.cos(a) * math.cos(t), L * math.cos(a) * math.sin(t), q["pin"] + L * math.sin(a)), .5 * k, .5 * k, (.1, 1, 0))]


def _boom_rooms(v):
    q = boom(v)
    k, L, H, z0 = q["k"], q["long"], q["high"], q["pin"]
    out = [(-.74 * k, .62 * k + .25, -.74 * k, .74 * k, 0, H + .3)]
    t, a = math.radians(q["turn"]), math.radians(q["up"])
    n = 8
    far = -q["wheel"][0] + .26 * k
    low = q["block"][2] - (2.6 if v.state == "out" else 1.0) * k        # under the hook, or under the anchor on it
    for i in range(n):
        s = E([i / n, (i + 1) / n]) * far
        x, y = -s * math.cos(t), s * math.sin(t)
        z = z0 + s * math.tan(a)
        g = .3 * k if i == n - 1 else 0.0
        top = H + .1 + (z0 + L * math.sin(a) + .4 * k - H) * s[0] / far
        out.append((x.min() - .5 * k - g, x.max() + .5 * k + g, y.min() - .75 * k - g, y.max() + .75 * k + g, low if i == n - 1 else z[0] - .55 * k, max(top, z[1] + .75 * k)))
    c = q["foot"] + (q["tip"] - q["foot"]) * q["at"]
    out.append((c[0] - .50 * k, c[0] + .55 * k, -.55 * k, 1.05 * k if v.state == "out" else .62 * k, 0, c[2] + .35 * k))
    return tuple(tuple(float(g) for g in b) for b in out)


def _corners(v, room):
    y = plan_of(v).beam / 2 - .74 * plan_of(v).k
    x = v.length / 2 - 3.1 * plan_of(v).k
    return ((x, y, (1, 1)), (x, -y, (1, -1)))


BOOMS = Thing("anchor_booms", "Pair of anchor booms", _boom, limits=(12000, 2880, 500), where="edge", ships=(42, 75), weight=0, over=True, spots=_corners, needs=(("cuts", "Anchor booms stand beside the opening for a cutter's ladder"),), asks=("length", "beam", "tall", "cuts"),
              size=lambda v: (2.0, 2.0, boom(v)["high"]), rooms=_boom_rooms, mass=lambda v: 5.5 * plan_of(v).k ** 3, high=lambda v: 3.2 * plan_of(v).k, far="crane", distant=_boom_distant, moving={"anchor_boom": "Anchor boom", "boom_jaw": "Jaw of the boom's rest"},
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
    W, B, rd, rb = tip + [.20 * k, 0, .08 * k], tip + [.24 * k, 0, -1.55 * k], .13 * k, .10 * k          # the wheel beyond its end, the block's wheel under it, the drum on its head
    drum = o + E([.10 * k, 0, .62 * k])
    line = RV.plane(RV.path([(drum[0], drum[2], 0, rd, -1), (W[0], W[2], 0, .15 * k, -1), (B[0], B[2], 0, rb, -1), (B[0] - rb, W[2] - .32 * k, 0, 0, 0)]))
    got += [D.cyl("JIB ROPE", "steel", tuple(W), tuple(B), .015, 4, q1), D.cyl("BLOCK CHEEK", C, tuple(B + [0, 0, rb]), tuple(B - [0, 0, .5 * k]), rb, 6, q1)] if K.light() else RV.rope("JIB ROPE", line, .010, q1) + RV.socket(line[-1], line[-2] - line[-1], .010, q1) + RV.hook_block(B, rb, .040 * k, .010, .70 * k, q1)[0]
    if not K.light():
        got += [D.cyl("JIB RAM", C, (.50 * k, 0, H + .30 * k), o + d * .30 * L - [0, 0, .46 * k], .09 * k, 18, q1), D.cyl("JIB ROD", "chrome", o + d * .27 * L - [0, 0, .48 * k], o + d * .40 * L - [0, 0, .32 * k], .055 * k, 14, q1)]
        got += [PL.rbox("JIB HOIST", "gear", (.80 * k, .40 * k, .42 * k), tuple(o - d * .80 * k + [0, 0, .12 * k]), .05, 2, q1), G.across("JIB HOIST", "steel", drum[0], -.20 * k, .20 * k, drum[2], rd - .010, q1, 20)]
        got += [K.side("HOIST PLATE", C, [(drum[0] - .22 * k, drum[2] - .30 * k), (drum[0] + .22 * k, drum[2] - .30 * k), (drum[0] + .07 * k, drum[2] + .08 * k), (drum[0] - .07 * k, drum[2] + .08 * k)], s * .22 * k - .012, s * .22 * k + .012, q1) for s in (-1, 1)] + [G.across("JIB MOTOR", "gear", drum[0], .23 * k, .46 * k, drum[2], .10 * k, q1, 16)]
        e = line[-1]
        ch = [(tip[0] - .22 * k, tip[2] - .15 * k), (tip[0] - .22 * k, tip[2] + .16 * k), (W[0], W[2] + .20 * k), (W[0] + .17 * k, W[2]), (W[0] + .10 * k, W[2] - .20 * k), (e[0] + .06 * k, e[2] - .06 * k), (e[0] - .06 * k, e[2] - .06 * k)]
        got += RV.sheave(W, (0, 1, 0), .15 * k, .010, .035 * k, q1) + [K.side("JIB CHEEK", C, ch, s * .085 * k - .012, s * .085 * k + .012, q1) for s in (-1, 1)]
        got += [G.across("JIB WHEEL PIN", "steel", W[0], -.13 * k, .13 * k, W[2], .035 * k, q1, 12), G.across("DEAD END PIN", "steel", e[0], -.12 * k, .12 * k, e[2], .020, q1, 10)]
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
            rooms=lambda v: ((-.55 * v.big - .85, .66 * v.big, -.66 * v.big, .66 * v.big, 0, v.high), (-1.35 * v.big, v.reach + .45 * v.big, -.5 * v.big, .5 * v.big, v.high - 1.9 * v.big + min(0, .14 * v.reach - .6), v.high + 1.5 * v.big + .15 * v.reach)),
            asks=("length",), fields=(_stand("port"), Number("high", "Height of its pillar", 2.5, 9, .1, "m", True, "Cranes"), Number("reach", "Reach", 3, 11, .1, "m", True, "Cranes"), Number("big", "Size", .6, 1.6, .02, "", True, "Cranes"), X),
            auto={"high": lambda f: float(np.clip(2.2 + .10 * f["length"], 4.4, 8.2)), "reach": lambda f: float(np.clip(.13 * f["length"], 4, 8)), "big": lambda f: float(np.clip(.62 + .009 * f["length"], .75, 1.2))})


# ------------------------------------------------------------------------------------------------- the pipe that floats
def _line(v, n=None):
    """Its middle on the water from where it leaves her, aft and a little to one side: points, outwards from (0, 0)."""
    n = n or max(6, int(v.far / 1.5))
    t = np.linspace(0, 1, n + 1)
    s = 1 if v.bends == "port" else -1
    return np.column_stack([-v.far * (t - .10 * t ** 3), s * v.far * (.30 * t ** 2 - .06 * np.sin(5 * t) * t), np.zeros(n + 1)])


def _float_line(v, n=None):
    """The middle of the floating pipe: level out of the ball joint, down to the water in a slack curve, there half under. Points from (0, 0), z from her deck."""
    p = plan_of(v)
    z = -(p.tall + .02)
    n = n or max(12, int(v.far / .75))
    P = _line(v, n)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.clip((s - .5 * p.k) / (4.4 * p.k), 0, 1)
    P[:, 2] = p.outlet[2] + (z - p.outlet[2]) * t * t * (3 - 2 * t)
    return P, s


def _float(v):
    p = plan_of(v)
    k, r = p.k, p.pipe
    P, s = _float_line(v)
    parts = [D.tube("FLOATING PIPE", "rubber", P, r, 22)]
    step = 5.6 * k + 1.0
    at = lambda q: E([np.interp(q, s, P[:, j]) for j in range(3)])      # noqa: E731

    def way(q):
        d = at(min(q + .3, s[-1])) - at(max(q - .3, 0))
        return d / np.linalg.norm(d)
    if not K.light():                                                   # its first flange, bolted to the ball joint behind her stern
        parts += [D.cyl("PIPE FLANGE", "casing", at(g), at(g + .05), r * 1.32, 26) for g in ((0, .07) if not PL.plain() else (0,))]
    for i, a in enumerate(np.arange(5.9 * k, s[-1] - 1.1 * k, step)):
        c, d = at(a), way(a)
        h, R = 1.05 * k, r + .36 * k
        mat = "orange" if i % 2 == 0 else "yellow"
        if K.light():
            parts.append(F.cyl("FLOAT", mat, c - d * h, c + d * h, R, 10, bevel=0))
            continue
        e = np.cross([0, 0, 1.0], d)
        e /= np.linalg.norm(e)
        u = np.cross(d, e)
        parts.append(F.cyl("FLOAT", mat, c - d * h, c + d * h, R, D.few(30), bevel=.10 * k))
        # two halves, bolted together along their sides: a dark joint, a lug above and one below it, bolts
        parts += [D.beam("FLOAT JOINT", "black", c - d * h * .90 + e * g * (R - .02), c + d * h * .90 + e * g * (R - .02), .05, .014, e) for g in (-1, 1)]
        if not PL.plain():
            parts += [D.beam("FLOAT LUG", mat, c + d * (f - .09 * k) + e * g * (R + .015) + u * w, c + d * (f + .09 * k) + e * g * (R + .015) + u * w, .08 * k + .02, .05, e) for g in (-1, 1) for f in (-.55 * k, .55 * k) for w in (-.033, .033)]
            parts += [D.cyl("FLOAT BOLT", "steel", c + d * f + e * g * (R + .03) - u * .085, c + d * f + e * g * (R + .03) + u * .085, .014, 6) for g in (-1, 1) for f in (-.55 * k, .55 * k)]
        parts += [D.cyl("FLOAT BAND", "black", c + d * (g * h * .30 - .03), c + d * (g * h * .30 + .03), R + .008, 30) for g in (-1, 1)]
        q = min(a + step / 2, s[-1] - .1)
        m, w = at(q), way(q)
        parts += [D.cyl("PIPE FLANGE", "casing", m - w * (g + .03), m - w * (g - .03), r * 1.30, 26) for g in ((-.05, .05) if not PL.plain() else (0,))]
        parts += [] if PL.plain() else [D.cyl("FLANGE BOLT", "steel", m - w * .11 + (e * math.cos(t) + u * math.sin(t)) * r * 1.18, m + w * .11 + (e * math.cos(t) + u * math.sin(t)) * r * 1.18, .018, 6) for t in np.arange(10) * math.pi / 5]
    return PL.trimmed(Model(S._joined(parts)))


def _float_rooms(v):
    p, (P, _s) = plan_of(v), _float_line(v, 8)
    w = p.pipe + .5 * p.k
    lo, hi = min(-p.tall - .02, p.outlet[2]) - w, max(-p.tall, p.outlet[2]) + w
    return tuple((float(b[0] - .25), float(a[0]), float(min(a[1], b[1]) - w), float(max(a[1], b[1]) + w), lo, hi) for a, b in zip(P, P[1:]))


FLOAT = Thing("floating_pipe", "Floating pipe behind her", _float, normal=1.5, where="edge", ships=(14, 75), weight=0, over=True, spots=lambda v, room: ((-v.length / 2 + plan_of(v).outlet[0] - .30 * plan_of(v).k, plan_of(v).outlet[1], (1, 1)),),
              needs=(("cuts", "The floating pipe goes on from the pipe of a dredger with a cutter"),), asks=("length", "beam", "tall", "cuts"), size=lambda v: (1.0, 1.0, 1.0), rooms=_float_rooms, mass=0, far="workpipe",
              fields=(Number("far", "How much of it is seen", 10, 120, 1, "m", True, "On deck"), Field("bends", "Bends to", (Option("starboard", "Starboard"), Option("port", "Port")), True, "On deck")), auto={"far": lambda f: float(np.clip(1.1 * f["length"], 18, 70))})
MODULES = (BOOMS, JIB, FLOAT)
