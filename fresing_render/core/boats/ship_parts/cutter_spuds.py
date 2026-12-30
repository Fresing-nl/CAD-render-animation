"""The spuds of a dredger with a cutter (task 0890e3): long steel posts she stands on while she swings. A small one has two behind her stern. A larger one works with one in a carriage that moves
in a slot, so she goes on without lifting it, and has a second one to stand on while the first is put forward. The pipe that carries off the sand goes over her stern here too."""
import math

import numpy as np

from .. import cutter_gear as G, dredge_gear as D, plain as PL, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from ..ship_pontoon import plan_of

E = np.array
GROUP = "Bow and stern"
C = D.C


def places(v) -> list:
    """[(id, name, x, y, how far its carriage has moved aft, is it down)]"""
    p = plan_of(v)
    (x0, y0), (x1, y1) = p.spuds
    back = min(v.moved, p.stroke) if p.stroke else 0.0
    return [("spud_work", "Spud she works with", x0 - back, y0, back, v.down in ("work", "both")), ("spud_step", "Spud she steps with", x1, y1, 0.0, v.down in ("step", "both"))]


def foot(v, down) -> float:
    """The height of a spud's point over the deck."""
    p = plan_of(v)
    return -(p.tall + min(v.ground, p.dig + 1.0) + .8 * p.k) if down else -(p.tall + v.draught) + .25


def _guide(x, y, p, node, wall) -> list:
    """What holds a spud: a strong collar low, two rams that carry a second collar, which grips it and lifts it a stroke at a time. ``wall`` = x of the plate it hangs on (None: a carriage)."""
    r, k = p.spud, p.k
    q, h = r + .10 * k + .03, 2.35 * k
    base = 0.0 if wall is not None else .54 * k                         # (on a carriage the rams stand on its frame)
    out = []
    n = 12 if K.light() else 32
    for z, t in ((-.05 * k, .60 * k), (h, .46 * k)):                   # collars: a ring in a frame of plates
        ring = F_ring(q, r + .025, z, z + t, x, y, node, n)
        out.append(ring)
        if not K.light():
            out += [PL.slab("SPUD COLLAR", C, x - q - .08 * k, x + q + .08 * k, y + s * (q + .02) - .07 * k, y + s * (q + .02) + .07 * k, z, z + t, .02, node) for s in (-1, 1)]
            out += [PL.slab("SPUD PAD", "rubber", x + s * (r + .035) - .02, x + s * (r + .035) + .02, y - .12 * k, y + .12 * k, z + t, z + t + .05, 0, node) for s in (-1, 1)]
    for s in (-1, 1):                                                  # the rams beside it
        yy = y + s * (q + .34 * k)
        out += [D.cyl("SPUD RAM", C, (x, yy, base + .10 * k), (x, yy, 1.62 * k), .145 * k, 22, node), D.cyl("SPUD ROD", "chrome", (x, yy, 1.6 * k), (x, yy, h + .10 * k), .085 * k, 16, node)]
        if not K.light():
            out += [D.cyl("SPUD RAM", C, (x, yy, 1.52 * k), (x, yy, 1.66 * k), .175 * k, 22, node), PL.slab("SPUD ARM", C, x - .14 * k, x + .14 * k, *sorted((y + s * q, yy + s * .22 * k)), h + .06 * k, h + .32 * k, .02, node), D.cyl("SPUD PIN", "steel", (x - .20 * k, yy, h + .19 * k), (x + .20 * k, yy, h + .19 * k), .06 * k, 12, node)]
            out += [PL.slab("SPUD RAM FOOT", C, x - .22 * k, x + .22 * k, yy - .22 * k, yy + .22 * k, base, base + .16 * k, .02, node)]
            out += [] if PL.plain() else [D.tube("OIL HOSE", "rubber", [(x + .15 * k, yy, base + .30 * k), (x + .42 * k, yy, base + .34 * k), (x + .50 * k, yy - s * .1 * k, base + .06)], .022, 5, node, spline=4), D.tube("OIL PIPE", "steel", [(x + .15 * k, yy, base + .30 * k), (x + .19 * k, yy, base + .36 * k), (x + .19 * k, yy, 1.45 * k), (x + .13 * k, yy, 1.5 * k)], .018, 5, node)]
    if wall is None:
        return out
    # hung on a stern: plates down the wall, beams over the deck that keep it upright
    w = q + .55 * k
    for s in (-1, 1):
        yy = y + s * (q + .10 * k)
        out.append(K.side("SPUD BRACKET", C, [(wall + 1.0 * k, .02), (wall + 1.0 * k, .16 * k), (wall + .1 * k, .55 * k), (x - .2 * k, .55 * k), (x - .2 * k, -.30 * k), (wall, -min(.95 * k, p.tall + .3)), (wall, .02)], yy - .04, yy + .04, node))
    out += [PL.slab("SPUD PLATE", C, wall - .06, wall, y - w, y + w, -min(1.0 * k, p.tall + .35), .02, .01, node), PL.slab("SPUD PLATE", C, wall - .05, wall + 1.05 * k, y - w, y + w, 0, .05, .01, node)]
    out += [PL.slab("SPUD SHELF", C, x - .30 * k, wall + .1, *sorted((y + s * (q + .08 * k), y + s * w)), -.06 * k, 0, .01, node) for s in (-1, 1)]
    return out


def F_ring(outer, inner, z0, z1, x, y, node, n):
    """An upright ring."""
    return D.F.outward(D.F.revolve("SPUD COLLAR", C, [(inner, z0), (outer, z0), (outer, z1), (inner, z1)], D.few(n), "z", 30, closed=True)).moved(t=(x, y, 0), node=node)


def _carriage(p, x, node) -> list:
    """The carriage: a frame on eight wheels over the slot, its rails on the deck, the wires that haul it."""
    k, c = p.k, p.car
    a, b = p.carriage
    out = [PL.slab("CARRIAGE RAIL", "steel", a - .1, b + .1, s * (c + .13) - .05, s * (c + .13) + .05, 0, .10 * k, .005) for s in (-1, 1)]
    q = 1.0 * k
    out += [PL.slab("CARRIAGE", C, x - q, x + q, *sorted((s * (p.spud + .12 * k), s * (c + .34 * k))), .16 * k, .52 * k, .03, node) for s in (-1, 1)]
    out += [PL.slab("CARRIAGE", C, x + s * q - .15 * k, x + s * q + .15 * k, -c - .34 * k, c + .34 * k, .18 * k, .60 * k, .03, node) for s in (-1, 1)]
    if K.light():
        return out
    out += [G.across("CARRIAGE WHEEL", "steel", x + g * k, *sorted((s * (c + .06), s * (c + .20))), .19 * k, .11 * k, node, 18) for g in (-.78, .78) for s in (-1, 1)]
    out += [G.across("CARRIAGE GUARD", C, x + g * k, *sorted((s * (c + .34 * k), s * (c + .40 * k))), .30 * k, .16 * k, node, 18) for g in (-.78, .78) for s in (-1, 1)]
    for s in (-1, 1):                                                  # an endless wire on each side, round a wheel at both ends of the slot; the carriage holds on to it
        y = s * (c + .52 * k)
        out += [D.tube("CARRIAGE WIRE", "steel", [(a + .1, y, z), (b - .1, y, z)], .020, 5) for z in (.14 * k, .42 * k)]
        out += [m for e in (a + .1, b - .1) for m in D.wheel(e, y, .28 * k, .14 * k, .035 * k, along="y")]
        out += [PL.slab("WIRE BLOCK", C, e - .22 * k, e + .22 * k, y + g * .10 * k - .02, y + g * .10 * k + .02, 0, .46 * k, .01) for e in (a + .1, b - .1) for g in (-1, 1)]
        out += [PL.slab("WIRE CLAMP", C, x - .25 * k, x + .25 * k, *sorted((s * (c + .30 * k), s * (c + .57 * k))), .36 * k, .48 * k, .01, node)]
        if s < 0:
            out += [D.cyl("CARRIAGE MOTOR", "gear", (b - .1, y - .10 * k, .28 * k), (b - .1, y - .62 * k, .28 * k), .17 * k, 18)]
    out += [PL.slab("CARRIAGE BUFFER", "rubber", e - .07, e + .07, s * (c + .13) - .10, s * (c + .13) + .10, .10 * k, .34 * k, .02) for e in (a + .02, b - .02) for s in (-1, 1)]
    return out


def _pipe(v, p, r1) -> list:
    """The pipe over her deck on goal posts, down over her stern, a joint that lets what floats behind her move."""
    y, z = p.pipe_at
    ox, _y, oz = p.outlet
    r, k = p.pipe, p.k
    q = -.95 * k - 1.1 * r
    line = D.bend([(r1, y, z), (q + 1.5 * k, y, z), (q, y, z - 1.1 * k), (q, y, oz + .55 * k), (q - .25 * k, y, oz), (ox + .45 * k, y, oz)], .85 * k + r, 5)
    out = [D.tube("DISCHARGE PIPE", "funnel", line, r, 30)]
    if K.light():
        return out
    out += [D.ring("PIPE FLANGE", "funnel", x, y, z, r * 1.28, .05, "body", 28) for x in np.arange(r1 - .06, q + 1.6 * k, -(4.2 if not PL.plain() else 8.4))]
    # the ball joint at its end
    out += [D.ring("PIPE FLANGE", C, ox + .55 * k, y, oz, r * 1.35, .05, "body", 28), D.F.outward(D.F.revolve("PIPE JOINT", C, [(0, -.42 * k), (r * 1.12, -.40 * k), (r * 1.55, -.10 * k), (r * 1.55, .12 * k), (r * 1.15, .42 * k), (0, .42 * k)], D.few(30), "x", 40)).moved(t=(ox + .10 * k, y, oz))]
    out += [D.tube("PIPE CHAIN", "steel", [(q - .3 * k, y + s * r * 1.5, oz + .4 * k), (-.05, y + s * (r + .5 * k), .05)], .022, 5) for s in (-1, 1)]
    for x in np.arange(min(r1 - .9, 2.8 * k + 6), .3 * k, -3.4 * k - .4) if y else np.arange(r1 - .5, .1, -9):
        out += [D.tube("PIPE POST", C, [(x, y + s * (r + .10), 0), (x, y + s * (r + .10), z - .1)], .055 * k + .015, 12) for s in (-1, 1)] + [PL.slab("PIPE SADDLE", C, x - .07, x + .07, y - r - .20, y + r + .20, z - r - .14, z - r - .01, .01)]
        out += [PL.slab("PIPE POST FOOT", C, x - .16, x + .16, y + s * (r + .10) - .16, y + s * (r + .10) + .16, 0, .03, 0) for s in (-1, 1)]
    return out


def _front(v) -> float:
    """How far from her stern this takes her deck."""
    p = plan_of(v)
    if not p.stroke:
        return 1.15 * p.k
    return max(p.carriage[1] + .45 * p.k, p.step + 1.15 * p.k)


def _gap(v) -> float:
    return .08 if v.length < 40 else .3                                 # (``ship_space``'s between two things)


def _make(v):
    p = plan_of(v)
    parts, moves = [], {}
    long = p.spud_long
    for i, name, x, y, back, down in places(v):
        rides = i == "spud_work" and p.stroke > 0
        node = "spud_carriage" if rides else "body"
        if rides:
            parts += _carriage(p, x, node)
            moves[node] = Move((x, 0, 0), (-1, 0, 0), "slide", -back, p.stroke - back, title="Spud carriage")
            wall = None
        else:
            wall = x + p.spud + .30 * p.k
        parts += _guide(x, y, p, node, wall)
        z = foot(v, down)
        parts += [m.moved(t=(x, y, z)) for m in G.spud(p.spud, long, i)]
        lo, hi = -(p.tall + p.dig + 1.0 * p.k), -(p.tall + v.draught) + .25
        moves[i] = Move((x, y, 0), (0, 0, 1), "slide", lo - z, hi - z, on=node, title=name)
    parts += _pipe(v, p, _front(v) + _gap(v))
    return PL.trimmed(Model(S._joined(parts), moves=moves))


def _rooms(v):
    p, k = plan_of(v), plan_of(v).k
    r, w = p.spud, p.spud + .85 * p.k
    out, top = [], 2.95 * k
    y, z = p.pipe_at
    for i, _n, x, yy, _b, down in places(v):
        z0 = foot(v, down)
        out.append((x - r - .06, x + r + .06, yy - r - .06, yy + r + .06, z0, z0 + p.spud_long + .05))
        if i == "spud_work" and p.stroke:
            a, b = p.carriage
            out += [(a - .3, b + .45 * k, -p.car - .85 * k, p.car + .75 * k, 0, .8 * k), (b - .1 - .2 * k, b - .1 + .2 * k, -p.car - 1.16 * k, -p.car, 0, .5 * k), (x - 1.2 * k, x + 1.2 * k, -w - .1, w + .1, 0, top)]
        else:
            wall = x + r + .30 * k
            out.append((x - r - .3 * k, wall + 1.15 * k, yy - w - .1, yy + w + .1, -1.05 * k - .3, top))
    r1 = _front(v)
    q = p.pipe * 1.62 + .22
    out.append((p.outlet[0] - .34 * k, .1, y - q, y + q, p.outlet[2] - q, z + q))
    out.append((.1, r1, y - q, y + q, 0, z + q))
    out.append((0, r1 + _gap(v), y - q, y + q, max(2.21, z - p.pipe * 1.4), z + q))
    if p.step:                                                         # (what it does not reach to starboard stays free deck, too small for anything)
        out.append((p.step, r1, -p.beam / 2 + .8, -p.beam / 2 + .9, 0, .05))
    return tuple(tuple(float(c) for c in b) for b in out)


def _mass(v) -> float:
    p = plan_of(v)
    wall = .032 * 2 * p.spud * math.pi * 7.85
    return 2 * wall * p.spud_long * p.spud / .457 + 5.0 * p.k ** 3 * (1.7 if p.stroke else 1.0)


MODULE = Thing("spuds", "Two spuds", _make, normal=2.2, fine=1.6, where="stern", ships=(14, 75), weight=0, needs=(("cuts", "These spuds need a pontoon made for them"),), asks=("length", "beam", "tall", "draught", "cuts"),
               size=lambda v: (2 * _front(v), plan_of(v).beam, plan_of(v).spud_long), rooms=_rooms, mass=_mass, high=lambda v: .30 * plan_of(v).spud_long, far="crane", moving={"spud_carriage": "Spud carriage", "spud_work": "Spud she works with", "spud_step": "Spud she steps with"},
               fields=(Field("down", "She stands on", (Option("none", "Neither: she is towed"), Option("work", "The one she works with"), Option("step", "The one she steps with"), Option("both", "Both")), True, GROUP),
                       Number("ground", "The ground lies below the water", 2, 32, .5, "m", True, GROUP), Number("moved", "Its carriage has moved aft", 0, 9, .1, "m", True, GROUP)),
               auto={"ground": lambda f: round(2 * .8 * (f["cuts"][0] if f["cuts"] else 14)) / 2, "moved": lambda f: .35 * (f["cuts"][6] if f["cuts"] else 0)})
