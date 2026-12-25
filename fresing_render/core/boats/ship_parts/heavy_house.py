"""The house on the high bow of a heavy transport ship (task 0890b): upright, broad, its bridge set back behind a walk, open wings on stays to the full beam;
round its foot the boat decks with lifeboats, a folding crane, the funnel at the back. Drawn for 43 m of beam; floors, windows and doors keep their size.
"""
import math
from dataclasses import replace

import manifold3d as m3
import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import Part, part, revolve
from ..cabin import Cabin, Ring, ccw
from ..model import Model, Move
from ..ship_frame import House, Number
from .deck_things import _boat

E = np.array
G = "House"
FLOOR, BRIDGE = 2.9, 3.0
BOAT = 8.2


def top(v) -> float:
    """The deck the bridge stands on."""
    return (int(v.floors) - 1) * FLOOR


def total(v) -> float:
    return top(v) + BRIDGE + .75


def main(v) -> tuple:
    """Half the breadth of the block behind and in front, where it steps out, half the wings' reach."""
    w = v.wide / 2
    return w - 1.8, w, v.long / 2 - .40 * v.long, max(v.beam / 2 - .15, w)


def _pipe(v) -> float:
    """The funnel's length."""
    return min(6.0, .24 * v.long)


def bridge(v) -> tuple:
    """The bridge: back, front, half its breadth, half the breadth of its flat front."""
    l, w = v.long / 2, v.wide / 2
    return max(-l + _pipe(v) + 1.6, l - 10.5), l - 1.7, w - 2.2, .56 * w


def _windows(W, v, k0):
    n = len(W.P)
    b, w, _step, _r = main(v)
    l = v.long / 2
    hung = [(l, -.30 * w), (l, .66 * w), (l, -.62 * w), *((x, s * y) for s in (-1, 1) for x, y in ((-l + 4.4, b), (-l + 6.6, b), (-l + 7.9, b), (l - 3.2, w)))]
    for i in range(n):
        o, u, nn, L = W.edge(i)
        aft = nn[0] < -.9
        for q in range(int(v.floors) - 1):
            z = q * FLOOR + S.SILL + S.HIGH / 2
            if aft and q == 0:
                W.door(i, L * .36, .04)
                continue
            shut = list(hung if q == 0 else ())
            if abs(nn[1]) > .9 and L > 3 and _galleries(v):
                shut.append((_step - 1.4, math.copysign(b, nn[1])))     # the pipes
            at = L * (.5 if not aft else .36)
            if nn[0] < .5 and L > 3 and (q < 3 or not aft):
                shut.append(tuple((o + u * at)[:2]))
                W.door(i, at, q * FLOOR + .04)
            W.row(i, z, k0 + 31 * i + 7 * q, shut, step=3.1 if not aft else 3.8)


def _block(v, parts, many):
    b, w, step, _r = main(v)
    l, t = v.long / 2, top(v)
    P = [(-l, -b), (step, -b), (step, -w), (l, -w), (l, w), (step, w), (step, b), (-l, b)]
    W = S.Walls(P, 0, t - .02)
    _windows(W, v, 3)
    aft = next(i for i in range(8) if W.edge(i)[2][0] < -.9 and W.edge(i)[3] > 5)
    for s, z in ((.16, 1.0), (.84, 1.0), (.62, FLOOR + .7), (.74, 2 * FLOOR + .7)):
        W.louvre(aft, s * 2 * b, z, 2.2, 1.7)
    parts += W.parts()
    many += W.many
    if not K.light():                                                   # what hangs on the walls: pipes, trunks, boxes, a ladder, lamps
        for s in (-1, 1):
            parts += S.pipes([(step - 1.1, s * (b + .10), .1), (step - 1.1, s * (b + .10), t - .5)], .07, 3, .22, "upper", (-1, 0, 0))
            parts += [PL.slab("PIPE CLAMP", "upper", step - 1.75, step - .95, s * (b + .05) - .05, s * (b + .05) + .05, z, z + .06, 0) for z in np.arange(1.5, t - 1, 2.4)]
            parts += S.cabinet((-l + 6.6, s * b, .9), (.8, .25, .9), 90 * s) + S.cabinet((-l + 7.9, s * b, .8), (.7, .3, 1.3), 90 * s, "white") + S.cabinet((l - 3.2, s * w, .9), (.8, .25, .9), 90 * s)
            many += [("hoop", {}, [(l - 6.2, s * w, FLOOR * .0 + 3 * i + .2, s * math.pi / 2) for i in range(int(t / 3))])]
            parts += F.lifebuoy((-l + 4.4, s * b, 1.45), (0, s, 0))
        parts += S.pipes([(l + .08, .42 * w, .1), (l + .08, .42 * w, t - .8)], .05, 2, .2, "upper") + S.cabinet((l, -.30 * w, .9), (.8, .25, .9), 0) + S.cabinet((l, .66 * w, .9), (.7, .25, 1.1), 0, "white")
        parts += F.lifebuoy((l, -.62 * w, 1.45), (1, 0, 0))
        parts.append(PL.slab("WALL FOOT", "upper", l - .02, l + .05, -w, w, 0, .22, .01))
    return W


def _boat_decks(v, parts, many, moves, lamps):
    """Beside the block, a floor up: a deck on pillars with its rail, rafts and boxes under it, stairs; outside it the boats."""
    b, w, step, r = main(v)
    l, z = v.long / 2, FLOOR
    out = min(b + 4.4, r - 4.2)
    x1 = step - .8
    if out < b + 1.4:
        return
    for s in (-1, 1):
        parts += S.deck_plate([(-l + .1, s * b), (x1, s * b), (x1, s * out), (-l + .1, s * out)], z)
        many += K.guard([(-l + .2, s * (b + .1), z), (-l + .2, s * (out - .1), z), (x1 - 1.4, s * (out - .1), z)])
        xs = np.linspace(-l + .5, x1 - .4, 4)
        parts += [PL.tube("PILLAR", "upper", [(x, s * (out - .3), 0), (x, s * (out - .3), z - .1)], .09, 6 if K.light() else 14) for x in xs]
        if K.light():
            continue
        parts += [PL.slab("PILLAR FOOT", "upper", x - .2, x + .2, s * (out - .3) - .2, s * (out - .3) + .2, 0, .03, 0) for x in xs] + [PL.slab("DECK BEAM", "upper", x - .06, x + .06, *sorted((s * b, s * (out - .1))), z - .42, z - .12, .01) for x in xs]
        parts += S.stairs(x1 + 1.2, s * (out - .65), 0, z, -1)
        for i in range(3):                                             # rafts, lockers, bottles, a fan
            parts += F.raft((-l + 7.0 + 1.6 * i, s * (out - 1.0), .05), 90, 1.35, .36)
        parts += [PL.slab("LOCKER", "upper", -l + 1.0, -l + 3.4, *sorted((s * (b + .05), s * (b + .95))), 0, 1.7, .03), PL.slab("LOCKER LID", "upper", -l + .95, -l + 3.45, *sorted((s * (b + .02), s * (b + 1.0))), 1.7, 1.76, .01)]
        parts += [PL.cyl("BOTTLE", "red" if i % 2 else "green_bottle" if False else "white", (-l + 4.2 + .33 * i, s * (b + .25), .05), (-l + 4.2 + .33 * i, s * (b + .25), 1.45), .13, 12, bevel=.05) for i in range(4)]
        parts += [PL.rbox("BOX", "casing", (1.5, .9, 1.0), (x1 - 1.4, s * (b + .7), z + .5), .04, 1), PL.slab("FAN BOX", "upper", -l + 2.4, -l + 4.0, *sorted((s * (b + .8), s * (b + 2.4))), z, z + 1.5, .04), PL.cyl("FAN", "dark", (-l + 3.2, s * (b + 1.6), z + 1.5), (-l + 3.2, s * (b + 1.6), z + 1.52), .55, 20),
                  PL.cyl("FAN RING", "upper", (-l + 3.2, s * (b + 1.6), z + 1.49), (-l + 3.2, s * (b + 1.6), z + 1.60), .62, 24)]
        parts += F.vent((-l + 5.4, s * (out - .6), z), .7, .12, 90 * s) + F.vent((-l + 6.1, s * (out - .6), z), .7, .12, 90 * s)
        many += [("hoop", {}, [])]
    for s in (-1, 1):
        lamps += [F.flood(parts, f"flood.boat.{s}", (x1 + .1, s * (out - .3), z - .25), (.5, s * .5, -.8), .35, .25)]
    y = out + .35 + .5 * .34 * BOAT
    if y + .20 * BOAT < r + .8:
        for s in (-1, 1):
            _lifeboat(v, s, (min(-l + (12.6 if s > 0 else 6.4), step + 1.7 - .5 * BOAT), s * y, 0), parts, moves, many)


def _galleries(v) -> list:
    """The floors with an open gallery along the block's side."""
    b, _w, step, r = main(v)
    return [q for q in range(2, int(v.floors) - 1)] if r - b > 3 and step + v.long / 2 > 7 else []


def _side_work(v, parts, many):
    """Galleries up the side with their stairs, brackets, pipes, trunks and lamps: behind a wing no wall is bare."""
    b, _w, step, _r = main(v)
    l, d = v.long / 2, 1.45
    x0, x1 = -l + 3.4, step - 2.2
    for s in (-1, 1):
        for q in _galleries(v):
            z = q * FLOOR
            parts += S.deck_plate([(x0, s * b), (x1, s * b), (x1, s * (b + d)), (x0, s * (b + d))], z, .10)
            many += K.guard([(x0 + .05, s * (b + .1), z), (x0 + .05, s * (b + d - .06), z), (x1 - .05, s * (b + d - .06), z), (x1 - .05, s * (b + .1), z)])
            if K.light():
                continue
            for x in np.linspace(x0 + .3, x1 - .3, 5):
                V, T = K.arrays(m3.CrossSection([ccw([(s * b, z - .10), (s * (b + d - .1), z - .10), (s * (b + d - .1), z - .22), (s * b, z - .95)])]).extrude(.05).rotate([90, 0, 90]).translate([x - .025, 0, 0]))
                parts.append(part("GALLERY BRACKET", "upper", V, T, 20))
            parts += [PL.cyl("GALLERY LAMP", "white", (x, s * (b + .02), z + 2.25), (x, s * (b + .16), z + 2.25), .11, 12) for x in (x0 + 1.2, x1 - 1.2)]
            parts += S.cabinet((x0 + 2.0 + 2.2 * (q % 2), s * b, z + .9), (.55, .22, .75), 90 * s, "red" if q % 2 else "white")
        if K.light():
            continue
        for q in _galleries(v):                                        # a steep ladder up from the floor below
            z = q * FLOOR
            xa, xb = x0 - 1.5, x0 + .1
            parts += [PL.tube("LADDER CHEEK", "upper", [(xa, s * (b + .55 + g), z - FLOOR + .05), (xb, s * (b + .55 + g), z)], .05, 5) for g in (0, .7)] + [PL.slab("LADDER STEP", "gear", xa + (xb - xa) * t - .11, xa + (xb - xa) * t + .11, *sorted((s * (b + .56), s * (b + 1.24))), z - FLOOR + .05 + (FLOOR - .05) * t - .015, z - FLOOR + .05 + (FLOOR - .05) * t + .015, 0) for t in np.arange(1, 12) / 12]
            parts += [PL.tube("LADDER RAIL", "rail", [(xa, s * (b + .55 + g), z - FLOOR + .9), (xb, s * (b + .55 + g), z + .9)], .022, 5) for g in (0, .7)]
        t = top(v)
        parts += [PL.slab("TRUNK", "upper", step - 1.95, step - 1.35 - .4, *sorted((s * (b - .02), s * (b + .42))), 4.0 + .0, t - .4, .03)] + S.pipes([(-l + 1.1, s * (b + .10), .1), (-l + 1.1, s * (b + .10), t - .4)], .055, 4, .17, "upper", (-1, 0, 0))
        parts += [PL.slab("CABLE TRAY", "gear", x0 + .2, x1, *sorted((s * (b + .02), s * (b + .30))), 2.42, 2.50, 0), PL.tube("CABLE", "black", [(x0 + .2, s * (b + .14), 2.53), (x1, s * (b + .14), 2.53)], .05, 5), PL.tube("FIRE MAIN", "red", [(x0 + .2, s * (b + .12), 2.20), (x1, s * (b + .12), 2.20)], .06, 8)]


def _lifeboat(v, s, at, parts, moves, many):
    """A closed lifeboat on its davits, high enough that people walk under it."""
    n = "lifeboat_p" if s > 0 else "lifeboat_s"
    x, y, z = at
    zb = 3.4
    parts += F.turned(_boat(BOAT, node=n), t=(x, y, zb + .5))
    if K.light():
        parts += [PL.tube("DAVIT", "crane", [(x + a, y - s * 1.7, 0), (x + a, y - s * 1.7, 5.2), (x + a, y, 5.6)], .16, 4) for a in (-2.6, 2.6)]
    else:
        for a in (-2.7, 2.7):
            arm = [(-1.95, .1), (-1.35, .1), (-1.10, 3.6), (-.55, 5.0), (.35, 5.45), (.35, 5.8), (-.85, 5.45), (-1.60, 3.8)]
            V, T = K.arrays(m3.CrossSection([ccw([(s * p, q) for p, q in arm])]).extrude(.34).rotate([90, 0, 90]).translate([x + a - .17, y, 0]))
            parts.append(part("DAVIT", "crane", V, T, 30))
            parts += [PL.slab("DAVIT FOOT", "crane", x + a - .45, x + a + .45, *sorted((y - s * 2.15, y - s * 1.1)), 0, .12, .01), PL.tube("DAVIT LEG", "crane", [(x + a, y - s * .95, .05), (x + a, y - s * 1.15, 2.9)], .10, 10),
                      PL.cyl("DAVIT RAM", "gear", (x + a + .28, y - s * 1.6, .6), (x + a + .28, y - s * 1.35, 2.1), .11, 12), PL.cyl("DAVIT ROD", "chrome", (x + a + .28, y - s * 1.35, 2.1), (x + a + .28, y - s * 1.12, 3.5), .06, 10),
                      PL.cyl("DAVIT SHEAVE", "gear", (x + a - .12, y + s * .15, 5.55), (x + a + .12, y + s * .15, 5.55), .24, 18), PL.slab("BOAT CRADLE", "crane", x + a - .12, x + a + .12, *sorted((y - s * 1.2, y + s * .2)), 1.75, 1.95, .02)]
            parts += [PL.tube("DAVIT WIRE", "steel", [(x + a, y + q, 5.5), (x + a * .96, y + q, zb + 1.35)], .022, 5) for q in (-.12, .12)]
        parts += [PL.tube("BOAT STAGE", "crane", [(x - 2.7, y - s * 1.75, 2.55), (x + 2.7, y - s * 1.75, 2.55)], .07, 8), PL.rbox("DAVIT WINCH", "gear", (1.3, .8, .8), (x, y - s * 1.8, .45), .05, 1), PL.cyl("DAVIT DRUM", "steel", (x - .45, y - s * 1.8, .95), (x + .45, y - s * 1.8, .95), .28, 18)]
        parts += _boat_more(BOAT, (x, y, zb + .5), n, s)
    moves[n] = Move((x, y, zb + .5), (0, 0, -1), "slide", 0, 34, title="Lifeboat to port" if s > 0 else "Lifeboat to starboard")


def _boat_more(l, at, node, s):
    """What a closed boat has on it: a keel, a rail to hold on to, hatches, hooks, its number, a propeller."""
    w, h = .32 * l, .36 * l
    out = [PL.slab("LIFEBOAT KEEL", "orange", -.40 * l, .36 * l, -.06, .06, -h * .60, -h * .40, .02), PL.tube("LIFEBOAT LINE", "white", [(x * l, q * .505 * w * (1 - (abs(x) * 2) ** 3.4), -.12 * h - .10 * (k % 2)) for q in (1,) for k, x in enumerate(np.linspace(-.40, .40, 17))], .022, 5)]
    out += [PL.tube("LIFEBOAT LINE", "white", [(x * l, -.505 * w * (1 - (abs(x) * 2) ** 3.4), -.12 * h - .10 * (k % 2)) for k, x in enumerate(np.linspace(-.40, .40, 17))], .022, 5)]
    out += [PL.slab("LIFEBOAT HATCH", "orange", (x - .055) * l, (x + .055) * l, *sorted((q * .34 * w, q * .43 * w)), .20 * h, .44 * h, .05) for x in (-.06, .20) for q in (-1, 1)]
    out += [PL.slab("LIFEBOAT HOOK", "steel", x * l - .08, x * l + .08, -.05, .05, .34 * h, .62 * h, .01) for x in (-.33, .33)] + [PL.slab("LIFEBOAT PATCH", "reflex_w" if False else "white", (x - .03) * l, (x + .03) * l, *sorted((q * .455 * w, q * .47 * w)), .02 * h, .07 * h, 0) for x in (-.2, .1, .3) for q in (-1, 1)]
    del s
    return [p.moved(t=at, node=node) for p in out]


def _wings(v, parts, many, lamps):
    """The deck of the bridge, a walk round it, and the wings to the full beam on their stays."""
    b, w, step, r = main(v)
    l, t = v.long / 2, top(v)
    x0, x1 = max(step - 1.0, l - 9.0), l - .9                           # the wings' depth
    back = [(-l, -b), (step, -b), (step, -w), (x0, -w), (x0, -r), (x1, -r), (x1, -w - .0), (l + 1.15, -w * .80), (l + 1.15, w * .80), (x1, w), (x1, r), (x0, r), (x0, w), (step, w), (step, b), (-l, b)]
    parts += S.deck_plate(back, t + .06, .34)
    for s in (-1, 1):
        parts += S.parapet([(x0 + .05, s * (w + .1)), (x0 + .05, s * (r - .05)), (x1 - .05, s * (r - .05)), (x1 - .05, s * (w + .05))], t + .06)
        # the plate under the wing that carries it: deep at the house, shallow outside
        g = [(w - .05, t - .28), (r - .1, t - .28), (r - .1, t - .62), *[(w - .05 + .62 * (r - w) * (1 - math.sin(q)), t - .70 - 2.3 * (1 - math.cos(q))) for q in np.linspace(0, math.pi / 2, 9)]]
        for x in (x0 + .12, x1 - .12) if r - w > 1.5 else ():
            V, T = K.arrays(m3.CrossSection([ccw([(s * p, q) for p, q in g])]).extrude(.10).rotate([90, 0, 90]).translate([x - .05, 0, 0]))
            parts.append(part("WING GIRDER", "upper", V, T, 30))
        if r - w > 3:
            parts += [PL.tube("WING STAY", "upper", [(x, s * (w - .05), t - 1.35 - .52 * (r - w)), (x, s * (r - 1.6), t - .50)], .17, 6 if K.light() else 16) for x in (x0 + .12, x1 - .12)]
            parts.append(PL.tube("WING STAY", "upper", [(x0 + .12, s * (r - 1.6), t - .58), (x1 - .12, s * (r - 1.6), t - .58)], .11, 5 if K.light() else 12))
        parts += S.awning(x0 + 1.2, x1 - .8, *sorted((s * (r - 4.2), s * (r - .5))), t + .06, 2.35)
        if not K.light():
            parts += [PL.slab("WING BEAM", "upper", x0 + .2, x1 - .2, s * y - .05, s * y + .05, t - .62, t - .28, .01) for y in np.arange(w + 1.2, r - .4, 1.5)]
            parts += [PL.rbox("WING DESK", "upper", (.55, .8, 1.0), (x1 - 1.4, s * (r - 1.1), t + .56), .05, 1), PL.slab("WING DESK TOP", "black", x1 - 1.72, x1 - 1.10, s * (r - 1.1) - .42, s * (r - 1.1) + .42, t + 1.06, t + 1.12, .02)]
            parts += [PL.cyl("COMPASS", "white", (x1 - 2.6, s * (r - 1.0), t), (x1 - 2.6, s * (r - 1.0), t + 1.2), .10, 12), PL.cyl("COMPASS", "white", (x1 - 2.6, s * (r - 1.0), t + 1.2), (x1 - 2.6, s * (r - 1.0), t + 1.35), .16, 14)]
            lamps.append(F.flood(parts, f"flood.wing.{s}", (x1 + .12, s * (r - .7), t + .9), (.6, s * .3, -.7), .45, .35))
        many += K.guard([(-l + .1, s * (b - .1), t + .06), (step - .1, s * (b - .1), t + .06)]) + K.guard([(step + .1, s * (w - .1), t + .06), (x0 - .1, s * (w - .1), t + .06)])
        at = (x1 - .25, s * (r + .02), t + .66)
        lamps.append(F.nav(parts, "side.L" if s > 0 else "side.R", "side_red" if s > 0 else "side_green", (at[0], s * (r + .28), at[2]), d=.24, h=.30, board=True))
        parts.append(PL.slab("LAMP ARM", "upper", at[0] - .3, at[0] + .3, *sorted((s * (r - .05), s * (r + .45))), at[2] - .22, at[2] - .16, 0))
    many += K.guard([(-l + .1, -b + .1, t + .06), (-l + .1, b - .1, t + .06)]) + K.guard([(x1 + .2, -w + .3, t + .06), (l + 1.05, -w * .80, t + .06), (l + 1.05, w * .80, t + .06), (x1 + .2, w - .3, t + .06)])


def _bridge(v, parts, many, lamps, moves):
    """The bridge itself: tall panes that lean out, a broad eyebrow over them, a chart room behind; things inside to see through the glass."""
    x0, x1, hb, hf = bridge(v)
    t = top(v) + .06
    z1, lean = t + BRIDGE, .62
    cut = hb - hf
    P = [(x0, -hb), (x1 - .85 * cut, -hb), (x1, -hf), (x1, hf), (x1 - .85 * cut, hb), (x0, hb)]
    sill, head = .92, BRIDGE - .35

    def ring(z, d):
        c = E([(x0 + 3, 0.0)])
        Q = E(P)
        o = np.zeros_like(Q)
        for i, (dx, dy) in enumerate(((0, -.35), (.45, -.8), (1, -.38), (1, .38), (.45, .8), (0, .35))):
            o[i] = (dx * d, dy * d)
        del c
        return Ring(z, tuple(map(tuple, Q + o)), .06)
    C = Cabin([ring(t, 0), ring(t + sill, 0), ring(t + head, lean), ring(z1, lean)], .06, mat="upper", roof="upper", open_to=t + .8)
    for i, L in ((1, math.hypot(.85 * cut, cut)), (2, 2 * hf), (3, math.hypot(.85 * cut, cut))):
        n = max(2, round(L / 1.75))
        C.row(1, i, n if not K.light() else min(n, 4), .03, .97, .10 / L, .13 / L, r=.05, frit=.015)
    for i in (0, 4):
        L = x1 - .85 * cut - x0
        n = max(1, int((L - 2.2) / 1.6))
        s0 = 0.0 if i == 0 else 2.0 / L
        for q in range(n if not K.light() else min(n, 2)):
            a, w = s0 + (.35 + q * (L - 2.35) / n) / L, ((L - 2.35) / n - .28) / L
            C.window(1, i, a, .06, a + w, .94, r=.08, frit=.02)
        C.door(0, i, 1 - 1.0 / L if i == 0 else 1.0 / L, .85, 1.95, .05, node=f"door_{'s' if i == 0 else 'p'}", title="Bridge door")
    parts += C.parts()
    moves.update(C.moves)
    # the eyebrow: a band of colour that hangs over the panes
    R = E(ring(z1, lean).outline)
    a, b = S.offset(R, .55), S.offset(R, 1.25)
    a, b = (np.roll(q, -int(np.argmin(np.hypot(*(q - R[0]).T))), 0) for q in (a, b))
    n = len(a)
    c = S.offset(b, -.10)
    c = np.roll(c, -int(np.argmin(np.hypot(*(c - b[0]).T))), 0)
    V = np.concatenate([np.column_stack([a, np.full(n, z1 - .16)]), np.column_stack([b, np.full(n, z1 + .50)]), np.column_stack([c, np.full(n, z1 + .58)])])
    i = np.arange(n)
    j = (i + 1) % n
    T = np.concatenate([np.stack([q * n + i, q * n + j, (q + 1) * n + j], 1) for q in (0, 1)] + [np.stack([q * n + i, (q + 1) * n + j, (q + 1) * n + i], 1) for q in (0, 1)])
    parts.append(part("EYEBROW", "funnel", V, T, 25))
    parts += [S.extruded("EYEBROW UNDER", "upper", a, z1 - .17, z1 - .12), S.extruded("BRIDGE ROOF", "deck", S.offset(b, -.10), z1 + .42, z1 + .52)]
    many += K.guard([(*q, z1 + .52) for q in (*S.offset(b, -.35), S.offset(b, -.35)[0])])
    # what one sees through the panes
    if not K.light():
        zf = t + .10
        parts += [PL.slab("BRIDGE FLOOR", "interior", x0 + .3, x1 - .3, -hf, hf, t - .02, zf, 0), PL.slab("BRIDGE WALL", "cabin", x0 + 3.2, x0 + 3.3, -hb + .4, hb - .4, zf, z1 - .4, 0), PL.slab("BRIDGE CEILING", "interior", x0 + .3, x1 + .2, -hf, hf, z1 - .42, z1 - .38, 0)]
        parts += [PL.slab("BRIDGE DESK", "dark", x1 - 2.0, x1 - 1.2, y0, y1, zf, zf + .95, .05) for y0, y1 in ((-4.2, -.9), (.9, 4.2))] + [PL.slab("SCREEN", "screen", x1 - 1.72, x1 - 1.66, y - .30, y + .30, zf + 1.0, zf + 1.42, .01) for y in (-3.6, -2.8, -2.0, -1.2, 1.2, 2.0, 2.8, 3.6)]
        for y in (-1.6, 1.6):
            parts += [PL.rbox("CHAIR", "seat", (.55, .55, .14), (x1 - 2.8, y, zf + .72), .05, 2), PL.rbox("CHAIR BACK", "seat", (.14, .55, .80), (x1 - 3.1, y, zf + 1.12), .05, 2), PL.cyl("CHAIR FOOT", "steel", (x1 - 2.8, y, zf), (x1 - 2.8, y, zf + .66), .06, 10)]
        parts += [PL.tube("WIPER", "black", [(x1 + .30 * lean + .06, y, t + sill + .35), (x1 + .72 * lean + .07, y + .45, t + sill + 1.3)], .015, 4) for y in np.linspace(-hf * .8, hf * .8, max(2, round(hf / .9)))]
    zr = z1 + .52
    lp, mv = F.search(parts, "search.p", (x1 - 1.0, .55 * hb, zr), .20, "search_p")
    lamps.append(lp)
    moves.update(mv)
    lp, mv = F.search(parts, "search.s", (x1 - 1.0, -.55 * hb, zr), .20, "search_s")
    lamps.append(lp)
    moves.update(mv)
    if not K.light():
        parts += F.horn((x1 - 1.3, .8, zr + .5)) + F.horn((x1 - 1.3, 1.1, zr + .5)) + [PL.cyl("HORN POST", "upper", (x1 - 1.4, .95, zr), (x1 - 1.4, .95, zr + .5), .05, 8)]
        for y, h in ((-.80 * hb, 1.5), (-.68 * hb, .9), (.72 * hb, 1.2), (.84 * hb, .8), (-.3 * hb, .7)):
            parts += [PL.tube("SENSOR POST", "white", [(x1 - .7, y, zr), (x1 - .7, y, zr + h)], .03, 6), PL.cyl("SENSOR", "white", (x1 - .7, y, zr + h), (x1 - .7, y, zr + h + .16), .10, 12, bevel=.04)]
    for s in (-1, 1):
        lamps.append(F.flood(parts, f"flood.aft.{s}", (x0 - .1, s * .7 * hb, z1 - .1), (-1, 0, -.8), .5, .4))


def _funnel(v, parts, many):
    """A casing at the back, to starboard, black round its top, its pipes bent aft."""
    b, _w, step, _r = main(v)
    l, t = v.long / 2, top(v) + .06
    x0, x1, y0, y1, h = -l + .6, -l + .6 + _pipe(v), -b + .5, -b + 5.0, BRIDGE + 4.6
    side = [(x0, t), (x1, t), (x1, t + .52 * h), (x1 - .9, t + h), (x0, t + h)]
    V, T = K.arrays(m3.CrossSection([ccw(side)]).extrude(y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0]))
    P = part("FUNNEL", "casing", V, T, 30)
    P.mat = "funnel"
    parts.append(P)
    parts.append(PL.slab("FUNNEL TOP", "black", x0 - .06, x1 - .75, y0 - .06, y1 + .06, t + h - 1.0, t + h + .04, .02))
    parts.append(PL.slab("FUNNEL BAND", "band", x0 - .03, x1 - .62, y0 - .03, y1 + .03, t + h - 1.9, t + h - 1.25, .01))
    for k, (x, y, r) in enumerate(((x0 + 1.1, y0 + 1.1, .36), (x0 + 1.1, y0 + 2.4, .36), (x0 + 2.7, y0 + 1.1, .36), (x0 + 2.7, y0 + 2.5, .28), (x0 + 1.4, y0 + 3.7, .18))):
        z = t + h
        a = np.linspace(0, 1.05, 3 if K.light() else 8)
        path = [(x, y, z - .3), (x, y, z + .7), *[(x - 1.0 * (1 - math.cos(q)), y, z + .7 + 1.0 * math.sin(q)) for q in a[1:]]]
        parts.append(PL.tube("EXHAUST", "steel" if k != 4 else "black", path, r, 7 if K.light() else 22, caps=False))
        parts.append(PL.tube("EXHAUST INSIDE", "dark", [E(path[-1]) + (E(path[-2]) - E(path[-1])) * .5, E(path[-1])], r * .93, 7 if K.light() else 18))
        if not K.light():
            parts.append(PL.tube("EXHAUST RIM", "steel", [E(path[-1]) + (E(path[-2]) - E(path[-1])) * .25, E(path[-1])], r * 1.06, 22, caps=False))
    if K.light():
        return
    many += K.guard([(x0 + .1, y0 + .1, t + h + .04), (x0 + .1, y1 - .1, t + h + .04)]) + [("hoop", {}, [(x0 + 1.2, y1 + .02, t + 3 * i, math.pi / 2) for i in range(int(h / 3))])]
    for q in range(3):
        parts += F.louvre((x0 - .02, y0 + 1.2 + 1.2 * q, t + 1.2), 1.0, 1.6, 180, 8, "funnel")
    for q in range(2):
        parts += F.louvre((x0 + 2.0 + 1.6 * q, y0 - .02, t + 1.0), 1.3, 1.6, -90, 8, "funnel")
    # the smaller stack beside it, tanks and boxes on the deck behind the bridge
    parts += [PL.rbox("DECK BOX", "upper", (2.2, 1.6, 1.3), (x0 + 1.4, y1 + 2.4, t + .65), .05, 1), PL.rbox("DECK BOX", "upper", (1.2, 2.2, 1.8), (x0 + 4.0, y1 + 3.6, t + .9), .05, 1), PL.cyl("TANK", "upper", (x0 + .8, y1 + 5.2, t + .7), (x0 + 3.6, y1 + 5.2, t + .7), .55, 24, bevel=.1)]
    for x, y in ((x0 + 5.4, y1 + 1.2), (x0 + 5.4, y1 + 2.0), (x0 + 3.4, y1 + 6.4)):
        parts += F.vent((x, y, t), .8, .14, 180)
    many += [("fan", {"wide": 1.1, "high": 1.5}, [(x0 + 1.4, y1 + 8.0, t, 0.0), (x0 + 3.4, y1 + 8.6, t, 0.0)])]


def _crane(v, parts, moves):
    """A folding crane to port on its pedestal, laid down forward along the house."""
    b, w, step, r = main(v)
    l = v.long / 2
    at = E([-l + 1.9, min(b + 3.0, r - 5.4), 0.0])
    n, h = 8 if K.light() else 26, FLOOR + 3.4
    c = "crane"
    parts += [PL.cyl("CRANE PEDESTAL", "upper", at, at + [0, 0, h], .85, n), PL.cyl("CRANE RING", "gear", at + [0, 0, h], at + [0, 0, h + .22], 1.05, n)]
    if not K.light():
        parts += [PL.cyl("CRANE FLANGE", "upper", at + [0, 0, h - .10], at + [0, 0, h], 1.12, n)] + [PL.cyl("CRANE BOLT", "steel", at + [.98 * math.cos(a), .98 * math.sin(a), h - .16], at + [.98 * math.cos(a), .98 * math.sin(a), h + .02], .05, 6) for a in np.arange(16) * math.pi / 8]
    slew, boom, jib = [], [], []
    z0 = h + .22
    pin, L1, L2 = E([.15, 0, 3.3]), .62 * v.long + 1.0, 2.6
    slew += [F._box_beam("CRANE COLUMN", c, (0, 0, .0), (0, 0, 3.4), 1.25, 1.5, .95, 1.15), PL.slab("CRANE CAB", c, -.45, .75, .60, 1.62, .20, .95, .06), PL.slab("CRANE CAB GLASS", "glass", -.42, .72, .63, 1.59, .93, 1.92, .03), PL.slab("CRANE CAB ROOF", c, -.50, .86, .56, 1.66, 1.90, 2.04, .05), *[PL.slab("CRANE CAB POST", c, x - .04, x + .04, y - .04, y + .04, .9, 1.95, .01) for x in (-.42, .72) for y in (.64, 1.58)], PL.slab("CRANE CAB ARM", c, -.4, .4, .4, .7, .3, .7, .02), PL.slab("CRANE POWER PACK", c, -2.1, -.75, -1.0, 1.0, .3, 1.7, .08)]
    d1 = E([math.cos(.02), 0, math.sin(.02)])
    tip = pin + d1 * L1
    boom += [F._box_beam("CRANE BOOM", c, pin - d1 * .8, tip, .75, 1.15, .52, .62), PL.cyl("CRANE PIN", "steel", pin + [0, -.75, 0], pin + [0, .75, 0], .16, 14)]
    d2 = E([math.sin(.22), 0, -math.cos(.22)])
    jib += [F._box_beam("CRANE JIB", c, tip - d2 * .3, tip + d2 * L2, .46, .55, .36, .40), PL.cyl("CRANE PIN", "steel", tip + [0, -.42, 0], tip + [0, .42, 0], .12, 12), PL.cyl("CRANE SHEAVE", "gear", tip + d2 * L2 + [0, -.1, 0], tip + d2 * L2 + [0, .1, 0], .30, n)]
    hang = tip + d2 * L2 + [.3, 0, 0]
    jib += [PL.tube("CRANE ROPE", "steel", [hang + [0, q, 0], hang + [0, q, -1.3]], .02, 5) for q in (-.07, .07)] + [PL.rbox("CRANE BLOCK", "yellow", (.42, .26, .62), hang - [0, 0, 1.6], .06, 2)]
    if not K.light():
        jib += [PL.tube("CRANE HOOK", "gear", [hang + E([.16 * math.cos(q), 0, -2.14 + .16 * math.sin(q)]) for q in np.linspace(math.pi / 2, -math.pi, 9)], .05, 8)]
        f0, f1 = E([.75, 0, .9]), pin + d1 * .36 * L1 - [0, 0, .42]
        for y in (-.34, .34):
            o = E([0, y, 0])
            slew += [PL.cyl("CRANE RAM", c, f0 + o, f0 + o + (f1 - f0) * .56, .17, 16), PL.cyl("CRANE ROD", "chrome", f0 + o + (f1 - f0) * .54, f1 + o, .10, 14)]
        g0, g1 = pin + d1 * .66 * L1 + [0, 0, .40], tip + d2 * 1.0 + [.25, 0, .1]
        boom += [PL.cyl("CRANE RAM", c, g0, g0 + (g1 - g0) * .6, .13, 14), PL.cyl("CRANE ROD", "chrome", g0 + (g1 - g0) * .58, g1, .075, 12)]
        boom += [PL.tube("CRANE HOSE", "rubber", [pin + d1 * L1 * q + [0, y, -.45 + .18 * abs(2 * q - 1)] for q in (.04, .3, .6, .92)], .03, 6) for y in (.42, .48, .54)]
        slew += [PL.slab("CRANE STEP", "crane", -.7, .9, -1.9, -.7, .1, .16, 0), PL.tube("CRANE RAIL", "crane", [(-.7, -1.85, .1), (-.7, -1.85, 1.2), (.9, -1.85, 1.2), (.9, -1.85, .1)], .03, 6), PL.cyl("CRANE WINCH", "gear", pin + [-.9, -.35, .95], pin + [-.9, .35, .95], .42, 22), PL.cyl("CRANE LINE", "rope", pin + [-.9, -.28, .95], pin + [-.9, .28, .95], .34, 22)]
        boom += [PL.tube("CRANE LINE", "steel", [pin + [-.8, 0, 1.28], pin + d1 * .5 * L1 + [0, 0, .72], tip + [0, 0, .55]], .02, 5)]
        boom += [PL.cyl("CRANE ROLLER", "gear", tip + [-.1, -.2, .5], tip + [-.1, .2, .5], .2, 16)]
    base = at + [0, 0, z0]
    q1, q2, q3 = "crane_slew", "crane_boom", "crane_jib"
    parts += [p.moved(t=base, node=nn) for ps, nn in ((slew, q1), (boom, q2), (jib, q3)) for p in ps]
    moves[q1] = Move(tuple(base), (0, 0, 1), "turn", -90, 180, title="Crane: slew")
    moves[q2] = Move(tuple(base + pin), (0, -1, 0), "turn", 0, 70, on=q1, title="Crane: boom")
    moves[q3] = Move(tuple(base + tip), (0, -1, 0), "turn", 0, 85, on=q2, title="Crane: jib")


def _make(v):
    parts, many, moves, lamps = [], [], {}, []
    lamps.append(S.rooms_lit(parts, (0, 0, 4)))
    _block(v, parts, many)
    _boat_decks(v, parts, many, moves, lamps)
    if _galleries(v):
        _side_work(v, parts, many)
    _wings(v, parts, many, lamps)
    _bridge(v, parts, many, lamps, moves)
    _funnel(v, parts, many)
    if main(v)[3] - main(v)[0] > 6:
        _crane(v, parts, moves)
    _b, w, _s, _r = main(v)
    return PL.trimmed(Model(S._joined(parts), (), lamps, moves, [((v.long / 2 + .06, 0, .60 * top(v)), (1, 0, 0), .9 * w, .36 * top(v))], (), K.gather([q for q in many if q[2]])))


def _rooms(v):
    b, w, step, r = main(v)
    l, t = v.long / 2, top(v)
    x0, x1, hb, _hf = bridge(v)
    wide = r - b > 3
    low = [(-l, l + .55, -w - .4, w + .4, 0, t)] if not wide else [(-l, l + .55, -w - .4, w + .4, 0, t), (-l, step + 2.0, -r + 1.3, r - 1.3, 0, 1.1), (-l, step + 2.0, -r - .45, r + .45, 1.05, FLOOR + 3.6), (-l - .5, l + .2, b, r + .3, FLOOR, FLOOR + 9.0)]
    return (*low, (-l - .05, l + 1.6, -r - .7, r + .7, t - 1.6 - .56 * (r - w), t + 2.6), (min(x0 - .8, -l - .8), x1 + 2.2, -hb - 1.9, hb + 1.9, t, total(v) - .18), (x1 - 2.2, x1 + 2.2, -hb - 1.9, hb + 1.9, t, total(v) + 1.9), (x0 - .8, x0 + .2, -hb - 1.9, hb + 1.9, t, total(v) + 1.4), *((x0 - .8, x1 + 2.2, *sorted((s * (hb + 1.9), s * (hb - .3))), t, total(v) + 1.4) for s in (-1, 1)), (-l - .9, -l + 7.2, -b - .1, -b + 6, t, t + BRIDGE + 6.8))


# ------------------------------------------------------------------------------------------------- at the side
class _Like:
    """The numbers of a house of the same kind, for the pieces above."""

    def __init__(self, **k):
        self.__dict__.update(k)


FOOT = 3.4                                                              # how high its lowest floor hangs over the deck


def _high(v):
    """(the block's own numbers, how far its middle lies outboard of its foot's)"""
    wide = v.foot + v.over
    return _Like(long=v.long, wide=wide, beam=wide + 7.0, floors=v.floors), -v.over / 2


def _side(v):
    """A tall narrow house on a narrow foot at the edge of the deck, built out over the water on brackets: cargo as long as the ship passes it."""
    q, off = _high(v)
    l, w, foot = v.long / 2, v.foot / 2, v.foot
    parts, many, moves, lamps = [], [], {}, []
    lamps.append(S.rooms_lit(parts, (0, 0, 4)))
    _block(q, parts, many)
    _wings(q, parts, many, lamps)
    _bridge(q, parts, many, lamps, moves)
    _funnel(q, parts, many)
    # a platform aft for the boat, and stairs down
    n = len(parts)
    x0, y = -l - BOAT - 2.4, -q.wide / 2 + 2.9
    parts += S.deck_plate([(x0, y - 2.4), (-l, y - 2.4), (-l, y + 2.6), (x0, y + 2.6)], FLOOR)
    many += K.guard([(-l - .1, y - 2.3, FLOOR), (x0 + .1, y - 2.3, FLOOR), (x0 + .1, y + 2.5, FLOOR), (-l - .1, y + 2.5, FLOOR)])
    parts += [PL.tube("PLATFORM STAY", "upper", [(-l, y + s, -.6), (x0 + 1.4, y + s, FLOOR - .2)], .15, 5 if K.light() else 14) for s in (-2.0, 2.2)]
    b0 = len(parts)
    _lifeboat(q, -1, (-l - .5 * BOAT - 1.2, y - .4, 0), parts, moves, many)
    for p in parts[b0:]:
        p.V = p.V + E([0, 0, FLOOR])
    k = next(iter(m for m in moves if m.startswith("lifeboat")))
    at = moves[k].at
    moves[k] = Move((at[0], at[1], at[2] + FLOOR), (0, 0, -1), "slide", 0, 34, title="Lifeboat")
    del n
    d = E([0, off, FOOT])
    parts = [p.moved(t=d, node=p.node) for p in parts]
    moves = {n: Move(tuple(E(m.at) + d), m.axis, m.how, m.lo, m.hi, m.on, m.free, m.title) for n, m in moves.items()}
    lamps = [replace(m, at=tuple(E(m.at) + d)) for m in lamps]
    many = [(i, c, [(x, yy + off, z + FOOT, t) for x, yy, z, t in P]) for i, c, P in many]
    # the foot, and what carries the part that hangs over the water
    W = S.Walls([(-l, -w), (l, -w), (l, w), (-l, w)], 0, FOOT)
    if not K.light():
        for x in (-.5 * l, .55 * l):
            W.door(2, l - x, .04, .5)
        W.door(1, foot * .5, .04, .5)
        W.louvre(3, foot * .5, 1.0, 1.8, 1.4)
        for x in (-.1, .25):
            W.louvre(2, l * (1 - x), 1.2, 1.4, 1.2)
    parts += W.parts()
    many += W.many
    many += [("hoop", {}, [(-l - .02, .6 * w, .2, math.pi)])]
    ye = -w - v.over
    for x in np.linspace(-l + .12, l - .12, 4 if K.light() else max(4, round(v.long / 2.6))):
        g = [(-w, FOOT), (ye + .05, FOOT), (ye + .05, FOOT - .45), (-w, 1.05)]
        V, T = K.arrays(m3.CrossSection([ccw(g)]).extrude(.10).rotate([90, 0, 90]).translate([x - .05, 0, 0]))
        parts.append(part("HOUSE BRACKET", "upper", V, T, 30))
    parts.append(PL.slab("HOUSE UNDERSIDE", "upper", -l, l, ye, -w, FOOT - .05, FOOT + .02, 0))
    x1 = l + .1
    if not K.light():
        parts += S.stairs(-l - 4.2, w - .7, 0, FOOT + FLOOR, 1) + S.cabinet((.1 * l, w, .8), (.8, .25, .9), 90)
        parts += [PL.slab("DOOR LAMP", "white", x, x + .4, w, w + .15, 2.5, 2.62, 0) for x in (-.5 * l, .55 * l)]
    del x1
    return PL.trimmed(Model(S._joined(parts), (), lamps, moves, [((l + .06, off, FOOT + .55 * top(q)), (1, 0, 0), .8 * q.wide, .3 * top(q))], (), K.gather([q_ for q_ in many if q_[2]])))


def _side_rooms(v):
    q, off = _high(v)
    l, w, t = v.long / 2, q.wide / 2, FOOT + top(q)
    x0, x1, hb, _hf = bridge(q)
    H = FOOT + total(q)
    r = q.beam / 2
    return ((-l - .2, l + .02, -v.foot / 2 - .05, v.foot / 2 + .3, 0, FOOT), (-l - 4.6, -l, v.foot / 2 - 1.3, v.foot / 2 + .2, 0, FOOT + FLOOR + 1.3), (-l, l + .6, off - w - .3, off + w + .4, 1.04, t), (-l - BOAT - 3.0, -l, off - w - 1.7, off - w + 6.0, FOOT - .7, FOOT + FLOOR + 7),
            (-l - .1, l + 1.6, off - r - .7, off + r + .7, t - 4.6, t + 2.6), (min(x0 - .8, -l - .8), x1 + 2.2, off - hb - 1.9, off + hb + 1.9, t, H - .18), (x1 - 2.2, x1 + 2.2, off - hb - 1.9, off + hb + 1.9, t, H + 1.9),
            (x0 - .8, x0 + .2, off - hb - 1.9, off + hb + 1.9, t, H + 1.4), *((x0 - .8, x1 + 2.2, *sorted((off + s * (hb + 1.9), off + s * (hb - .3))), t, H + 1.4) for s in (-1, 1)), (-l - .9, -l + 7.2, off - w + 1.7, off - w + 7.9, t, t + BRIDGE + 6.8))


SIDE_HOUSE = House("side_house", "Tall house on the edge of the deck", _side, normal=1.25, places=("side",), ships=(170, 300), weight=0, rooms=_side_rooms, size=lambda v: (v.long, v.foot, FOOT + total(_high(v)[0])), share=0,
                   roof=lambda v: (bridge(_high(v)[0])[0] + .3, bridge(_high(v)[0])[1] - 2.4, bridge(_high(v)[0])[2] - .3 + _high(v)[1], FOOT + total(_high(v)[0]) - .17), eye=lambda v: (bridge(_high(v)[0])[1], FOOT + top(_high(v)[0]) + 1.8), high=lambda v: .5 * (FOOT + total(_high(v)[0])),
                   mass=lambda v: .10 * v.long * (v.foot + v.over) * total(_high(v)[0]) + 40,
                   fields=(Number("floors", "Floors with the bridge", 4, 10, 1, "", True, G), Number("foot", "Breadth of its foot", 6, 14, .1, "m", True, G), Number("over", "Out over the water", 2, 10, .1, "m", True, G), Number("long", "Length", 14, 30, .1, "m", True, G)),
                   auto={"floors": lambda f: 8, "foot": lambda f: 10.5, "over": lambda f: 6.0, "long": lambda f: 20.0})
BOW_HOUSE = House("bow_house", "House with open wings, boats and a crane", _make, normal=1.6, places=("fore",), ships=(130, 300), share=.62, weight=0, asks=("beam",), rooms=_rooms, size=lambda v: (v.long, v.wide, total(v)),
               roof=lambda v: (bridge(v)[0] + .3, bridge(v)[1] - 2.4, bridge(v)[2] - .4, total(v) - .17), eye=lambda v: (bridge(v)[1], top(v) + 1.8), high=lambda v: .45 * total(v), mass=lambda v: .10 * v.long * v.wide * total(v) + 60,
               fields=(Number("floors", "Floors with the bridge", 3, 8, 1, "", True, G), Number("wide", "Breadth", 14, 50, .1, "m", True, G), Number("long", "Length", 14, 34, .1, "m", True, G)),
               auto={"floors": lambda f: 5, "wide": lambda f: min(f["wide"], .70 * f["beam"]), "long": lambda f: float(np.clip(f["bed"] - 2.2, 16, .55 * f["beam"]))})
MODULES = (BOW_HOUSE, SIDE_HOUSE)
