"""The spuds of a dredger with a cutter (task 0890e3): long steel posts she stands on while she swings. A small one has two behind her stern. A larger one works with one in a carriage that moves
in a slot, so she goes on without lifting it, and has a second one to stand on while the first is put forward. The pipe that carries off the sand goes over her stern here too."""
import math

import numpy as np

from .. import cutter_gear as G, dredge_gear as D, plain as PL, reeve as RV, ship_kit as K, steel_house as S
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from ..ship_pontoon import plan_of

E = np.array
GROUP = "Bow and stern"
C = D.C
RAMS = 4.55                                                             # how high her spuds' rams reach, by the size of her gear


def places(v) -> list:
    """[(id, name, x, y, how far its carriage has moved aft, is it down)]"""
    p = plan_of(v)
    (x0, y0), (x1, y1) = p.spuds
    back = min(v.moved, p.stroke) if p.stroke else 0.0
    return [("spud_work", "Spud she works with", x0 - back, y0, back, v.down in ("work", "both")), ("spud_step", "Spud she steps with", x1, y1, 0.0, v.down in ("step", "both"))]


def stands(p, ground) -> float:
    """The height over the deck of the point of a spud that stands in ground so deep below the water: a little into it."""
    return -(p.tall + min(ground, p.dig + 1.0) + .8 * p.k)


def foot(v, down) -> float:
    """The height of a spud's point over the deck."""
    p = plan_of(v)
    return stands(p, v.ground) if down else -(p.tall + v.draught) + .25


GRIP = 1.05                                                             # how high the grip that lifts a spud waits, by the size of her gear
PIN = .58                                                               # … and how high the pin goes through it that holds it on a voyage


def _guide(x, y, p, node, wall) -> list:
    """What holds and lifts a spud: two collars, one low and one high, that guide it; two tall slim rams that lean to it, a wheel in the fork of each, a wire from its foot over that wheel down to a
    grip round the spud, so a ram of one length lifts it twice as far; four slips on the upper collar that hold it while the grip goes down again. ``wall`` = x of the plate it hangs on (None: a
    carriage)."""
    r, k = p.spud, p.k
    q = r + .10 * k + .03
    base = 0.0 if wall is not None else .54 * k                         # (on a carriage the rams stand on its frame)
    out = []
    n = 12 if K.light() else 32
    z0, z1, zc = -.05 * k, .70 * k, GRIP * k
    out.append(F_ring(q, r + .032, z0, z1, x, y, node, n))
    top = RAMS * k
    w = .165 * k
    for s in (-1, 1):                                                  # the rams beside it
        a, b = E([x, y + s * (q + .52 * k), base + .10 * k]), E([x, y + s * (q + .22 * k), top - .30 * k])
        u = (b - a) / np.linalg.norm(b - a)
        m = a + u * .60 * np.linalg.norm(b - a)
        out += [D.cyl("SPUD RAM", C, a, m, .115 * k, 22, node), D.cyl("SPUD ROD", "chrome", m - u * .1 * k, b, .070 * k, 16, node)]
        if K.light():
            continue
        out += [D.cyl("SPUD RAM", C, m - u * .12 * k, m, .135 * k, 22, node), PL.slab("SPUD RAM FOOT", C, x - .20 * k, x + .20 * k, *sorted((a[1] - s * .16 * k, a[1] + s * .28 * k)), base, base + .08 * k, .01, node)]
        out += [PL.slab("SPUD RAM EAR", C, x + g * .15 * k - .012, x + g * .15 * k + .012, a[1] - .10 * k, a[1] + .10 * k, base + .06 * k, base + .22 * k, 0, node) for g in (-1, 1)] + [D.cyl("RAM PIN", "steel", (x - .19 * k, a[1], base + .15 * k), (x + .19 * k, a[1], base + .15 * k), .040 * k, 12, node)]
        h = b + [0, 0, .12 * k]                                          # the fork with its wheel, across the ship
        out += [PL.slab("RAM FORK", C, x + g * .085 * k - .012, x + g * .085 * k + .012, h[1] - .11 * k, h[1] + .11 * k, b[2] - .10 * k, h[2] + .08 * k, .005, node) for g in (-1, 1)] + [PL.slab("RAM FORK", C, x - .095 * k, x + .095 * k, h[1] - .11 * k, h[1] + .11 * k, b[2] - .10 * k, b[2] - .065 * k, 0, node)]
        out += RV.sheave(h, (1.0, 0, 0), w, SLING, .045 * k, node) + [D.cyl("FORK PIN", "steel", h - [.12 * k, 0, 0], h + [.12 * k, 0, 0], .040 * k, 12, node)]
        # the wire: from an ear on the ram's foot over the wheel to an ear on the grip
        e0, e1 = E([x, a[1] + s * .20 * k, base + .20 * k]), E([x, h[1] - s * w, zc + .13 * k])
        line = RV.plane(RV.path([(s * (e0[1] - y), e0[2], 0, 0, 0), (s * (h[1] - y), h[2], 0, w, 1), (s * (e1[1] - y), e1[2], 0, 0, 0)]), (x, y, 0), (0, float(s), 0), (1.0, 0, 0))
        out += RV.rope("SPUD SLING", line, SLING, node)
        for e, d, z_ in ((e0, line[1] - line[0], base + .06 * k), (e1, line[-2] - line[-1], zc - .02 * k)):
            out += RV.socket(e, d, SLING, node, (1.0, 0, 0), 3.4) + [PL.slab("SLING EAR", C, x + g * .050 - .008, x + g * .050 + .008, e[1] - .055 * k, e[1] + .055 * k, z_, e[2] + .055 * k, 0, node) for g in (-1, 1)]
        out += [] if PL.plain() else [D.tube("OIL HOSE", "rubber", [(x + .10 * k, a[1], base + .36 * k), (x + .32 * k, a[1], base + .38 * k), (x + .40 * k, a[1] - s * .1 * k, base + .02 if wall is not None else base - .02 * k)], .020, 5, node, spline=4)]
    if not K.light():
        g0, g1 = zc, zc + .14 * k                                        # the grip: a ring with ears for the wires, in it wedges that bite when it goes up
        out += [F_ring(r + .11 * k, r + .060, g0, g1, x, y, node, n, "SPUD GRIP")]
        out += [PL.slab("SPUD GRIP", C, x - .10 * k, x + .10 * k, *sorted((y + s * (r + .06 * k), y + s * (r + .155 * k + .03 + .06 * k))), g0, g0 + .055 * k, .005, node) for s in (-1, 1)]
        out += _wedges(x, y, r, g1 - .10 * k, g1 + .06 * k, 8, node, "SPUD WEDGE")
        # the slips on the collar: a wedge on a lever, a small ram that lets it go
        out += [F_ring(q + .05 * k, r + .078, z1 - .07 * k, z1, x, y, node, n)] + _wedges(x, y, r, z1 - .02 * k, z1 + .15 * k, 4, node, "SPUD SLIP", 45)
        for t in np.radians((45, 135, 225, 315)):
            e = E([math.cos(t), math.sin(t), 0])
            c = E([x, y, 0]) + e * (r + .13 * k)
            out += [D.beam("SLIP LEVER", C, c + [0, 0, z1 + .10 * k] - e * .06 * k, c + [0, 0, z1 + .10 * k] + e * .10 * k, .06 * k, .045 * k, (0, 0, 1.0), node), D.cyl("SLIP RAM", "steel", c + e * .04 * k + [0, 0, z1 - .22 * k], c + e * .04 * k + [0, 0, z1 + .10 * k], .030 * k, 10, node)] if not PL.plain() else []
        out += [PL.slab("SPUD COLLAR", C, x - q - .06 * k, x + q + .06 * k, y + s * (q + .02) - .05 * k, y + s * (q + .02) + .05 * k, z0, z1 - .1 * k, .02, node) for s in (-1, 1)]
        zp = PIN * k - .0                                                # bushes the pin goes through, ahead and aft
        out += [D.F.outward(D.F.revolve("PIN BUSH", C, [(PIN_R * k + .008, 0), (.115 * k, 0), (.115 * k, .09 * k + .03), (PIN_R * k + .008, .09 * k + .03)], D.few(18), "x", 30, closed=True)).moved(t=(x + (q - .03 if s > 0 else -q - .09 * k), y, zp), node=node) for s in (-1, 1)]
        zl = (-.62 if wall is None else -.72) * k                        # the lower collar, on plates that hang down from the upper
        out += [F_ring(r + .085 * k + .02, r + .032, zl - .16 * k, zl + .10 * k, x, y, node, n)] + [PL.slab("COLLAR PLATE", C, x + g * (r + .055 * k) - .018, x + g * (r + .055 * k) + .018, y - .16 * k, y + .16 * k, zl, z0 + .02, 0, node) for g in ((-1, 1) if wall is None else (-1,))]
    if wall is None:
        return out
    # hung on a stern: plates down the wall, beams over the deck that keep it upright
    w = q + .82 * k
    for s in (-1, 1):
        yy = y + s * (q + .10 * k)
        out.append(K.side("SPUD BRACKET", C, [(wall + 1.0 * k, .02), (wall + 1.0 * k, .16 * k), (wall + .1 * k, .55 * k), (x - .2 * k, .55 * k), (x - .2 * k, -.85 * k), (wall, -.95 * k), (wall, .02)], yy - .04, yy + .04, node))
        if not K.light():                                               # what ties the lower collar to those plates
            out.append(PL.slab("COLLAR PLATE", C, x - .10 * k, x + .10 * k, *sorted((y + s * (r + .06 * k), yy)), -.76 * k, -.70 * k, 0, node))
    out += [PL.slab("SPUD PLATE", C, wall - .06, wall, y - w, y + w, -min(1.0 * k, p.tall + .35), .02, .01, node), PL.slab("SPUD PLATE", C, wall - .05, wall + 1.05 * k, y - w, y + w, 0, .05, .01, node)]
    out += [PL.slab("SPUD SHELF", C, x - .30 * k, wall + .1, *sorted((y + s * (q + .08 * k), y + s * w)), -.06 * k, 0, .01, node) for s in (-1, 1)]
    return out


SLING = .016
PIN_R = .075


def _wedges(x, y, r, z0, z1, n, node, name, turn=0.0) -> list:
    """Hard steel wedges round a spud, thick above: what holds it by its own weight."""
    if PL.plain() and name == "SPUD WEDGE":
        return []
    out = []
    for t in np.radians(np.arange(n) * 360 / n + turn):
        e, s = E([math.cos(t), math.sin(t), 0]), E([-math.sin(t), math.cos(t), 0])
        out.append(D.beam(name, "steel", E([x, y, z0]) + e * (r + .024), E([x, y, z1]) + e * (r + .034), min(.9 * r, 2 * math.pi * r / n * .72), .028, s, node, None, .050))
    return out


def _voyage_pin(x, y, p, node, on, held) -> tuple:
    """The pin that goes through collar and spud while she is towed: in its place (``held``: a joint of its own draws it out), or in a holder on the collar."""
    k = p.k
    q = p.spud + .10 * k + .03
    long = 2 * q + .34 * k
    own = [D.cyl("SPUD PIN", "yellow", (-long / 2, 0, 0), (long / 2 + .05 * k, 0, 0), PIN_R * k, 6, node)] if K.light() else [D.cyl("SPUD PIN", "yellow", (-long / 2, 0, 0), (long / 2, 0, 0), PIN_R * k, 16, node), D.cyl("SPUD PIN", "yellow", (long / 2, 0, 0), (long / 2 + .05 * k, 0, 0), .115 * k, 16, node), D.tube("PIN HANDLE", "steel", [(long / 2 + .05 * k, -.07 * k, 0), (long / 2 + .14 * k, -.07 * k, 0), (long / 2 + .14 * k, .07 * k, 0), (long / 2 + .05 * k, .07 * k, 0)], .014, 6, node)]
    if held:
        return [m.moved(t=(x, y, PIN * k), node=node) for m in own], Move((x, y, PIN * k), (1.0, 0, 0), "slide", 0, long + .02, on=on, title="Pin that holds her spud")
    return [], None


def F_ring(outer, inner, z0, z1, x, y, node, n, name="SPUD COLLAR"):
    """An upright ring."""
    return D.F.outward(D.F.revolve(name, C, [(inner, z0), (outer, z0), (outer, z1), (inner, z1)], D.few(n), "z", 30, closed=True)).moved(t=(x, y, 0), node=node)


def _carriage(p, x, node) -> list:
    """The carriage: a frame on four wheels over the slot, its rails on the deck, rollers that keep it between them, the wires that haul it."""
    k, c = p.k, p.car
    a, b = p.carriage
    h, rw = .10 * k, .11 * k                                            # how high its rails are, its wheels' radius
    out = [PL.slab("CARRIAGE RAIL", "steel", a - .1, b + .1, s * (c + .13) - .05, s * (c + .13) + .05, 0, h, .005) for s in (-1, 1)]
    q = 1.0 * k
    zb = h + .08 * k
    out += [PL.slab("CARRIAGE", C, x - q, x + q, *sorted((s * (p.spud + .12 * k), s * (c + (.34 * k if K.light() else .055)))), zb + (0 if K.light() else .16 * k), .54 * k, .02, node) for s in (-1, 1)]
    out += [PL.slab("CARRIAGE", C, x + s * q - .15 * k, x + s * q + .15 * k, -c - .34 * k, c + .34 * k, zb, .45 * k, .03, node) for s in (-1, 1)]
    if K.light():
        return out
    out += [PL.slab("CARRIAGE", C, x - q, x + q, *sorted((s * (c + .20 + .02 * k), s * (c + .34 * k + .03))), zb, .54 * k, .01, node) for s in (-1, 1)] + [PL.slab("CARRIAGE", C, x - q, x + q, *sorted((s * (c + .05), s * (c + .22 + .02 * k))), h + 2 * rw + .02 * k, .54 * k, 0, node) for s in (-1, 1)]
    wheels = [(x + g * .62 * k, s) for g in (-1, 1) for s in (-1, 1)]
    out += [G.across("CARRIAGE WHEEL", "steel", u, *sorted((s * (c + .075), s * (c + .185))), h + rw, rw, node, 24) for u, s in wheels] + [G.across("WHEEL AXLE", "steel", u, *sorted((s * (c + .0), s * (c + .34 * k + .06))), h + rw, .042 * k, node, 12) for u, s in wheels]
    out += [G.across("CARRIAGE HUB", C, u, *sorted((s * (c + .34 * k + .02), s * (c + .34 * k + .05))), h + rw, .085 * k, node, 16) for u, s in wheels]
    out += [m for g in (-1, 1) for s in (-1, 1) for m in (D.cyl("SIDE ROLLER", "steel", (x + g * 1.0 * k, s * (c + .18 + .052 * k), .02), (x + g * 1.0 * k, s * (c + .18 + .052 * k), h * .92), .050 * k, 14, node), D.cyl("ROLLER PIN", "steel", (x + g * 1.0 * k, s * (c + .18 + .052 * k), h * .5), (x + g * 1.0 * k, s * (c + .18 + .052 * k), zb + .02), .020 * k, 8, node))]
    for s in (-1, 1):                                                  # an endless wire on each side, round a wheel at both ends of the slot; the carriage holds on to it
        y = s * (c + .56 * k)
        rs, zs = .14 * k, .28 * k
        ends = (a + .1, b - .1)
        loop = [(e + g * rs * math.sin(t), y, zs + rs * math.cos(t)) for e, g in ((ends[1], 1), (ends[0], -1)) for t in (np.linspace(0, math.pi, 8) if g > 0 else np.linspace(math.pi, 0, 8))]
        out.append(D.tube("CARRIAGE WIRE", "steel", loop, .012, 6, closed=True))
        out += [m for e in ends for m in RV.sheave((e, y, zs), (0, 1, 0), rs, .012, .040 * k)]
        out += [G.across("BLOCK PIN", "steel", e, y - .12 * k, y + .12 * k, zs, .035 * k, n=12) for e in ends]
        out += [PL.slab("WIRE BLOCK", C, e - .12 * k, e + .12 * k, y + g * .085 * k - .012, y + g * .085 * k + .012, 0, .38 * k, .01) for e in ends for g in (-1, 1)]
        out += [PL.slab("WIRE CLAMP", C, x - .25 * k, x + .25 * k, *sorted((s * (c + .34 * k), s * (c + .62 * k))), zs + rs - .035 * k, zs + rs + .035 * k, .005, node)]
        if s < 0:
            out += [D.cyl("CARRIAGE MOTOR", "gear", (b - .1, y - .10 * k, zs), (b - .1, y - .60 * k, zs), .17 * k, 18), PL.slab("MOTOR FOOT", C, b - .1 - .12 * k, b - .1 + .12 * k, y - .50 * k, y - .20 * k, 0, zs - .12 * k, .01)]
    lo, hi = b - 1.3 * k - p.stroke - 1.15 * k, b - 1.3 * k + 1.15 * k   # the end beam's faces at both ends of its way: there it meets the buffers and trips a switch
    for e, g in ((lo, -1), (hi, 1)):
        for s in (-1, 1):
            y = s * (c + .13)
            f = e + g * .004
            out += [PL.slab("CARRIAGE BUFFER", "rubber", *sorted((f, f + g * .09)), y - .07, y + .07, zb + .02, .40 * k, .01), PL.slab("BUFFER POST", C, *sorted((f + g * .09, f + g * (.09 + .05 * k))), y - .10, y + .10, 0, .44 * k, .005)]
        y = -(c + .30 * k)
        out += [] if PL.plain() else [PL.slab("LIMIT SWITCH", "yellow", *sorted((e + g * .05, e + g * .15)), y - .045, y + .045, 0, .30 * k, .01), D.cyl("SWITCH ROLLER", "steel", (e + g * .028, y - .02, .27 * k), (e + g * .028, y + .02, .27 * k), .022, 10), D.beam("SWITCH LEVER", "steel", (e + g * .10, y, .24 * k), (e + g * .028, y, .27 * k), .016, .012, (0, 1, 0))]
    return out


def _slot_rail(p) -> list:
    """Round the slot her spud moves in, outside the carriage's wires and wheels."""
    a, b = p.carriage
    y = p.car + .80 * p.k
    return G.rail([(b - .75 * p.k, -y, 0), (a - .35, -y, 0), (a - .35, y, 0), (b + .35 * p.k, y, 0), (b + .35 * p.k, -p.car, 0)])


def _pipe(v, p, r1) -> list:
    """The pipe over her deck on its stands, down over her stern in a wide bend, a joint that lets what floats behind her move."""
    y, z = p.pipe_at
    ox, _y, oz = p.outlet
    r, k = p.pipe, p.k
    q = -.35 * k - 1.25 * r
    line = D.bend([(r1, y, z), (q, y, z), (q, y, oz), (ox + .45 * k, y, oz)], 1.75 * r + .2 * k, 7)
    out = [D.tube("DISCHARGE PIPE", "funnel", line, r, 30)]
    if K.light():
        return out
    out += [D.ring("PIPE FLANGE", "funnel", x, y, z, r * 1.28, .05, "body", 28) for x in np.arange(r1 - .06, q + 3.2 * r + .4 * k, -(4.2 if not PL.plain() else 8.4))]
    # the ball joint at its end
    out += [D.ring("PIPE FLANGE", C, ox + .55 * k, y, oz, r * 1.35, .05, "body", 28), D.F.outward(D.F.revolve("PIPE JOINT", C, [(0, -.42 * k), (r * 1.12, -.40 * k), (r * 1.55, -.10 * k), (r * 1.55, .12 * k), (r * 1.15, .42 * k), (0, .42 * k)], D.few(30), "x", 40)).moved(t=(ox + .10 * k, y, oz))]
    e = ox + .55 * k
    for s in (-1, 1):                                                   # chains hold it: from an ear on its flange up to an eye on her deck
        y0, y1 = y + s * r * 1.30, y + s * (r + .5 * k)
        out += [PL.slab("PIPE EAR", C, e - .05, e + .05, *sorted((y + s * r * .9, y0 + s * .12)), oz - .06, oz + .12, .01), PL.slab("CHAIN EYE", C, .02, .20, y1 - .03, y1 + .03, 0, .16, .01)]
        out.append(D.tube("PIPE CHAIN", "steel", [(e, y0 + s * .07, oz + .08), (.55 * e, .5 * (y0 + y1) + s * .05, .45 * oz - .12 * k), (.08, y1, .10)], .022, 5, spline=6))
    xs = np.arange(min(r1 - .9, 2.8 * k + 6), .3 * k, -3.4 * k - .4) if y else np.arange(r1 - .5, .1, -9)
    return out + [m for x in xs for m in G.stand(x, y, z, r, k)]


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
            parts += _carriage(p, x, node) + _slot_rail(p)
            moves[node] = Move((x, 0, 0), (-1, 0, 0), "slide", -back, p.stroke - back, title="Spud carriage")
            wall = None
        else:
            wall = x + p.spud + .30 * p.k
        parts += _guide(x, y, p, node, wall)
        z = foot(v, down)
        parts += [m.moved(t=(x, y, z)) for m in G.spud(p.spud, long, i)]
        lo, hi = stands(p, p.dig + 1.0), foot(v, False)                  # the same two numbers the poses come from
        moves[i] = Move((x, y, 0), (0, 0, 1), "slide", lo - z, hi - z, on=node, title=name)
        if not K.light():                                               # the hole the pin goes through when the spud is up
            parts.append(D.cyl("SPUD HOLE", "dark", (x - p.spud - .004, y, z + PIN * p.k - foot(v, False)), (x + p.spud + .004, y, z + PIN * p.k - foot(v, False)), PIN_R * p.k + .012, 16, i))
        got, mv = _voyage_pin(x, y, p, i.replace("spud", "pin"), node, v.down == "none")
        parts += got
        if mv:
            moves[i.replace("spud", "pin")] = mv
    parts += _pipe(v, p, _front(v) + _gap(v))
    return PL.trimmed(Model(S._joined(parts), moves=moves))


def _distant(v) -> list:
    p = plan_of(v)
    out, a = [], 1.75 * p.spud
    for _i, _n, x, y, _b, down in places(v):
        z, h = foot(v, down), p.spud_long
        out += [D.beam("FAR", t, (x, y, z + a0 * h), (x, y, z + a1 * h), a, a) for t, a0, a1 in (("workpipe", 0, .94), ("white", .94, 1))] + [PL.slab("FAR", C, x - .3 * p.k, x + .3 * p.k, y - p.spud - .5 * p.k, y + p.spud + .5 * p.k, 0, RAMS * p.k * .9, 0)]
    y, z = p.pipe_at
    return out + [D.beam("FAR", "funnel", (_front(v), y, z), (-.7 * p.k, y, z), 1.8 * p.pipe, 1.8 * p.pipe, (0, 1, 0))]


def _rooms(v):
    p, k = plan_of(v), plan_of(v).k
    r, w = p.spud, p.spud + 1.0 * p.k
    out, top = [], (RAMS + .15) * k
    y, z = p.pipe_at
    for i, _n, x, yy, _b, down in places(v):
        z0 = foot(v, down)
        out.append((x - r - .06, x + r + .06, yy - r - .06, yy + r + .06, z0, z0 + p.spud_long + .05))
        if i == "spud_work" and p.stroke:
            a, b = p.carriage
            out += [(a - .45, b + .45 * k, -p.car - .88 * k, p.car + .88 * k, 0, 1.1), (b - .1 - .2 * k, b - .1 + .2 * k, -p.car - 1.16 * k, -p.car, 0, .5 * k), (x - 1.2 * k, x + 1.2 * k, -w - .1, w + .1, 0, top)]
        else:
            wall = x + r + .30 * k
            out.append((x - r - .3 * k, wall + 1.15 * k, yy - w - .15, yy + w + .15, -1.05 * k - .3, top))
    r1 = _front(v)
    q = p.pipe * 1.62 + .22
    out.append((p.outlet[0] - .30 * k, .1, y - q, y + q, p.outlet[2] - q, z + q))
    out.append((.1, r1, y - q, y + q, 0, z + q))
    out.append((0, r1 + _gap(v), y - q, y + q, max(2.21, z - p.pipe * 1.4), z + q))
    if p.step:                                                         # (what it does not reach to starboard stays free deck, too small for anything)
        out.append((p.step, r1, -p.beam / 2 + .8, -p.beam / 2 + .9, 0, .05))
    return tuple(tuple(float(c) for c in b) for b in out)


def _mass(v) -> float:
    p = plan_of(v)
    wall = .032 * 2 * p.spud * math.pi * 7.85
    return 2 * wall * p.spud_long * p.spud / .457 + 5.0 * p.k ** 3 * (1.7 if p.stroke else 1.0)


MODULE = Thing("spuds", "Two spuds", _make, limits=(30000, 9500, 1000), where="stern", ships=(14, 75), weight=0, needs=(("cuts", "These spuds need a pontoon made for them"),), asks=("length", "beam", "tall", "draught", "cuts"),
               size=lambda v: (2 * _front(v), plan_of(v).beam, plan_of(v).spud_long), rooms=_rooms, mass=_mass, high=lambda v: .30 * plan_of(v).spud_long, far="crane", distant=_distant, moving={"spud_carriage": "Spud carriage", "spud_work": "Spud she works with", "spud_step": "Spud she steps with", "pin_work": "Pin of the spud she works with", "pin_step": "Pin of the spud she steps with"},
               fields=(Field("down", "She stands on", (Option("none", "Neither: she is towed"), Option("work", "The one she works with"), Option("step", "The one she steps with"), Option("both", "Both")), True, GROUP),
                       Number("ground", "The ground lies below the water", 2, 32, .5, "m", True, GROUP), Number("moved", "Its carriage has moved aft", 0, 9, .1, "m", True, GROUP)),
               auto={"ground": lambda f: f["digs"] or round(2 * .8 * (f["cuts"][0] if f["cuts"] else 14)) / 2, "moved": lambda f: .35 * (f["cuts"][6] if f["cuts"] else 0)})
