"""The deck of a drilling platform (task 0890c): in the middle the drill floor on its legs over an opening through the ship, on it the tower with everything that hangs in it; before and behind it the racks with pipes,
beside it the mud plant and the blow-out preventer on its trolley. And the arms at the corners that burn off oil and gas in a test.

``Bed(v)`` = every place it is drawn from; the rooms use the same. Along x, the deck at z = 0, the tower at (Bed.x, 0).
"""
import math
from types import SimpleNamespace

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ..model import Model
from ..ship_frame import Deck, Field, Number, Option, Thing
from . import drill_lines as L, offshore_crane as O, semi_dress as D

E = np.array
G = "Deck"


def on(choice, v) -> bool:
    """What is only there at work: chosen, or as she lies."""
    return choice == "yes" or choice == "auto" and v.afloat == "works"


def Bed(v):  # noqa: N802 - the bed's plan
    p = SimpleNamespace(b=v.bed, w=min(v.wide, 64.0), H=v.floor, D=v.derrick)
    p.f = 8.4 if v.bed > 58 else 7.4                                    # half the drill floor
    p.x = 0.0
    p.z = p.H
    p.pool = (p.x - 9.5, p.x + 9.5, -3.8, 3.8)
    p.legs = 6.0 if v.bed > 58 else 5.4
    p.run = on(v.down, v)                                              # she drills: the great pipe is down, the drill pipe in it
    p.fore = (p.x + p.f + 5.2, p.b / 2 - 1.2)                           # where the pipes lie, before and behind
    p.aft = (-p.b / 2 + 1.2, p.x - p.f - 5.2)
    p.rack = min(13.5, .24 * p.w)                                      # half the breadth of the racks
    return p


def _walk(P, z, mat="gear", rail=(1, 1, 1, 1)) -> tuple:
    """A platform with toe plates and rails on the sides asked for (y0, x1, y1, x0): (parts, units)."""
    x0, x1, y0, y1 = P
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    parts = S.deck_plate(c, z, .12, mat, "yellow", .03)
    many = []
    i_ = .08
    q = [(x0 + i_, y0 + i_, z), (x1 - i_, y0 + i_, z), (x1 - i_, y1 - i_, z), (x0 + i_, y1 - i_, z)]
    for i, on in enumerate(rail):
        if on:
            many += K.guard([q[i], q[(i + 1) % 4]])
    return parts, many


def _derrick(p, v, parts, lamps):
    """Four legs that lean together, cross braces on every side, an opening for the pipes in front, landings, the sheaves on top; the block, the drive and the pipes that stand in it."""
    z0, H = p.z, p.D
    a0, a1 = p.legs, 2.1
    half = lambda t: a0 + (a1 - a0) * min(1.0, t / .93)                                       # noqa: E731
    at = lambda t, i, j: E([p.x + i * half(t), j * half(t), z0 + t * H])                       # noqa: E731
    mat = "crane" if v.paint == "crane" else "upper"
    top = "red" if v.paint != "crane" else mat
    light = K.light()
    n = 5 if light else 9
    T = np.linspace(0, 1, n + 1) ** .93
    for i in (-1, 1):
        for j in (-1, 1):
            parts += [O._beam("DERRICK LEG", at(a, i, j), at(b, i, j), .42 - .16 * a, .42 - .16 * a, "body", top if a > .80 else mat) for a, b in zip(T, T[1:])]
    faces = (((1, -1), (1, 1)), ((-1, -1), (-1, 1)), ((-1, 1), (1, 1)), ((-1, -1), (1, -1)))
    for k, (a, b) in enumerate(zip(T, T[1:])):
        m = top if a > .80 else mat
        for f, (p0, p1) in enumerate(faces):
            if f == 0 and b < .34:                                     # the gate for the pipes
                continue
            parts.append(O._beam("DERRICK BEAM", at(b, *p0), at(b, *p1), .24, .24, "body", m, up=(0, 0, 1.0)))
            for c, d in ((p0, p1), (p1, p0)) if not light else ((p0, p1),):
                parts.append(PL.tube("DERRICK BRACE", m, [at(a, *c), at(b, *d)], .085, 5 if light else 7))
            if not light and not PL.plain():
                q = (a + b) / 2
                parts.append(PL.tube("DERRICK BRACE", m, [at(q, *p0), at(q, *p1)], .05, 6))
    # walls against the wind round its foot
    h = T[2] * H * .92
    for s in (-1, 1):
        parts.append(O._beam("DERRICK WALL", (p.x, s * (a0 + .20), z0 + .1), (p.x, s * (a0 - (a0 - a1) * h / H + .20), z0 + h), (2 * a0 + .2, 2 * (a0 - (a0 - a1) * h / H) + .2), .06, "body", mat, up=(1.0, 0, 0)))
        if not light:
            parts += [O._beam("DERRICK WALL RIB", (p.x + d, s * (a0 + .25), z0 + .1), (p.x + d * (1 - (a0 - a1) * h / H / a0), s * (a0 - (a0 - a1) * h / H + .25), z0 + h), .08, .12, "body", mat, up=(1.0, 0, 0)) for d in np.linspace(-a0 + .4, a0 - .4, 9)]
    if not light:                                                      # on the walls: a walk half way up with its rail and ladder, doors, intakes, lamps over the deck, a hose
        lean = lambda z: a0 - (a0 - a1) * z / H + .23                  # noqa: E731
        zw = .52 * h
        q = lean(zw)
        e = 1.0
        parts += [PL.slab("DERRICK WALK", "gear", p.x - q - e, p.x + q + .2, *sorted((s * (q - .05), s * (q + e))), z0 + zw - .1, z0 + zw, 0) for s in (-1, 1)] 
        yl = .55 * (a0 - (a0 - a1) * zw / H)                           # the ladder to the top passes it through a hatch
        hole = (p.x - q - e + .06, p.x - q - .02, yl - O.HATCH[0], yl + O.HATCH[0])
        parts += [PL.slab("DERRICK WALK", "gear", *c, z0 + zw - .1, z0 + zw, 0) for c in O.clear((p.x - q - e, p.x - q + .05, -q, q), () if PL.plain() else (hole,))]
        out = q + e - .06
        parts += O.rails([(p.x + q + .15, -q - .02, z0 + zw), (p.x + q + .15, -out, z0 + zw), (p.x - out, -out, z0 + zw), (p.x - out, out, z0 + zw), (p.x + q + .15, out, z0 + zw), (p.x + q + .15, q + .02, z0 + zw)], node="body")
        parts += [O._beam("DERRICK WALK STAY", (p.x + d, s * (q + e - .1), z0 + zw - .1), (p.x + d, s * lean(zw - 1.1), z0 + zw - 1.1), .08, .08, "body", mat, up=(1.0, 0, 0)) for s in (-1, 1) for d in np.linspace(-q + .3, q - .3, 4)]
        parts += [O._beam("DERRICK WALL RIB", (p.x - lean(2.4) - .03, d, z0 + 2.4), (p.x - lean(h) - .03, d * lean(h) / a0, z0 + h), .08, .12, "body", mat) for d in np.linspace(-a0 + .4, a0 - .4, 9)]
        for s in (-1, 1):
            y = s * lean(1.2)
            parts += [PL.slab("DOOR RIM", "yellow", p.x + 2.0, p.x + 3.3, *sorted((y - s * .1, y + s * .16)), z0 + .12, z0 + 2.45, 0), PL.slab("DERRICK DOOR", "gear", p.x + 2.1, p.x + 3.2, *sorted((y - s * .1, y + s * .20)), z0 + .2, z0 + 2.35, .02), PL.slab("DERRICK DOOR SIGN", "white", p.x + 2.4, p.x + 2.9, *sorted((y, y + s * .215)), z0 + 1.4, z0 + 1.75, 0)]
            parts += S.cabinet((p.x + 4.4, s * (lean(1.4) + .08), z0 + 1.0), (.7, .26, .9), 90 * s, "red") + F.lifebuoy((p.x + 1.1, s * (lean(1.5) + .12), z0 + 1.5), (0, s, 0))
            for d in (-.45, .0, .45):                                  # intakes high in the wall
                zz = z0 + .78 * h
                parts += [m.moved(t=(0, 0, 0)) for m in F.louvre((p.x + d * a0, s * (lean(.78 * h) + .02), zz), 1.7, 1.3, 90 * s, 7, "upper")]
            for d in (-.7, .7):
                lamps.append(F.flood(parts, f"derrick.wall.{s}.{d}", (p.x + d * lean(h), s * (lean(h) + .55), z0 + h - .3), (0, s * .55, -.83), .5, .35))
        parts += [PL.tube("DERRICK HOSE", "black", [(p.x - lean(2.4) - .25, y, z0 + 2.6), (p.x - lean(h) - .22, y * .9, z0 + h + .5), (p.x - half(T[2]) - .05, y * .9, z0 + T[2] * H + .22)], r, 9) for y, r in ((1.2, .12), (1.6, .08), (1.85, .08), (-2.2, .10))]
        parts += [PL.slab("HOSE JUNCTION", "gear", p.x - half(T[2]) - .22, p.x - half(T[2]) + .40, y0, y1, z0 + T[2] * H - .20, z0 + T[2] * H + .38, .02) for y0, y1 in ((.85, 1.85), (-2.2, -1.75))]
        parts += [PL.slab("HOSE COAMING", "yellow", p.x - q - .60, p.x - q - .02, y0, y1, z0 + zw - .02, z0 + zw + .14, 0) for y0, y1 in ((.95, 2.05), (-2.4, -1.95))]     # where they pass the walk: a coaming round them
    parts.append(O._beam("DERRICK WALL", (p.x - a0 - .20, 0, z0 + 2.4), (p.x - a0 + (a0 - a1) * h / H - .20, 0, z0 + h), (2 * a0 + .2, 2 * (a0 - (a0 - a1) * h / H) + .2), .06, "body", mat))
    # the head: a platform, sheaves, a beam to lift them, an aerial with lamps
    zt = z0 + H
    c = a1 + .9
    if light:
        parts.append(PL.slab("CROWN DECK", "gear", p.x - c, p.x + c, -c, c, zt, zt + .16, 0))
    else:
        L.crown(p, parts, top, zt, c)
    if not light:
        ring = [(p.x - c + .1, -c + .1, zt + .15), (p.x + c - .1, -c + .1, zt + .15), (p.x + c - .1, c - .1, zt + .15), (p.x - c + .1, c - .1, zt + .15)]
        parts += O.rails([*ring, ring[0]], node="body")
        parts += [O._beam("DERRICK GIN POLE", (p.x, s * 2.05, zt + .15), (p.x, s * .25, zt + 4.4), .20, .20, "body", top, up=(1.0, 0, 0)) for s in (-1, 1)] + [O._beam("DERRICK GIN POLE", (p.x - 1.9, 0, zt + 4.4), (p.x + 1.9, 0, zt + 4.4), .25, .30, "body", top)]
        parts.append(PL.tube("AERIAL", "white", [(p.x - c + .2, c - .2, zt + .15), (p.x - c + .2, c - .2, zt + 5.6)], .035, 6))
    lamps.append(F.nav(parts, "derrick.top", "round_red", (p.x, 0, zt + 4.75), d=.3, h=.4))
    if light:
        return
    for j in (-1, 1):
        lamps.append(F.nav(parts, f"derrick.{j}", "round_red", (*(at(.55, 1, j)[:2] + [.35, .35 * j]), z0 + .55 * H + .25), d=.22, h=.3))
    # landings: where the derrick man leans the pipes; one higher up; ladders between them
    fz = z0 + 27.0 if H > 44 else z0 + .55 * H
    tf = (fz - z0) / H
    r = half(tf)
    for tz, e in ((tf, 1.5), (min(.86, tf + .26), 1.1)):
        q, zz = half(tz) + .1, z0 + tz * H
        for s in (-1, 1):                                              # a walk outside it on two sides
            parts += [PL.slab("DERRICK WALK", "gear", p.x - q - e, p.x + q + e, *sorted((s * q, s * (q + e))), zz - .1, zz, 0)]
            parts += O.rails([(p.x - q - e, s * (q + e - .05), zz), (p.x + q + e, s * (q + e - .05), zz)], node="body")
        yl = .55 * half(tz) * (1 if tz == tf else -1)                   # the ladder comes up through an opening in it
        hole = (p.x - q - 1.0, p.x - q - .06, yl - O.HATCH[0], yl + O.HATCH[0])
        parts += [PL.slab("DERRICK WALK", "gear", *c, zz - .1, zz, 0) for c in O.clear((p.x - q - e, p.x - q, -q - e, q + e), () if PL.plain() else (hole,))]
        if not PL.plain():
            parts += [PL.slab("PLATFORM HATCH", "yellow", *c, zz - .12, zz + .08, 0) for c in O.clear((hole[0] - .05, hole[1] + .05, hole[2] - .05, hole[3] + .05), (hole,))]
        parts += O.rails([(p.x - q - e + .05, -q - e, zz), (p.x - q - e + .05, q + e, zz)], node="body")
    for a, b, y in ((0.0, tf, 1), (tf, min(.86, tf + .26), -1), (min(.86, tf + .26), 1.0, 1)):
        P0, P1 = at(a, -1, y * .55), at(b, -1, y * .55)
        parts += O._ladder(P0 - [.35, 0, 0], P1 + [-.35, 0, 1.0], "body", (-1, 0))
    # stands of pipe that lean in the racks at both sides of the well, as many as the choice says
    if v.pipes != "empty":
        rng = np.random.default_rng(3)
        for s in (-1, 1):
            for i in range(4 if PL.plain() else 9):
                for j in range(3 if PL.plain() else 7):
                    x, y = p.x - .55 * a0 + i * (1.0 if PL.plain() else .42), s * (1.7 + j * (.9 if PL.plain() else .36))
                    parts.append(PL.tube("PIPE STAND", "steel" if rng.random() < .8 else "rusty", [(x, y, z0 - .01), (x * 1.0 - (x - p.x) * .10, y * (.78 if abs(y) > r - .6 else .86), z0 + 28.2 if H > 44 else z0 + .58 * H)], .075, 5))
        parts += [PL.slab("FINGER BOARD", "yellow", p.x - .62 * a0 + i * .84, p.x - .62 * a0 + i * .84 + .12, *sorted((s * 1.30, s * (r + .16))), fz - .2, fz - .05, 0) for i in range(6) for s in (-1, 1)]
    # what hangs in it: the block on its lines, the drive on its rails, the pipe that goes down into the floor
    zb = z0 + (.62 if v.pipes != "empty" else .30) * H
    L.hoist(p, parts, zt, zb, p.run)
    parts += [PL.tube("MUD HOSE", "rubber", [(p.x - a0 * .7, -1.35, z0 + 14), (p.x - a0 * .7 + .5, -1.35, z0 + 14.4), (p.x - 2.6, -1.35, z0 + 8.5 if zb > z0 + 15 else z0 + 6), (p.x - .9, -1.25, zb - 5.5), (p.x - .4, -.95, zb - 1.3)], .11, 8, spline=6), PL.tube("STAND PIPE", "red", [(p.x - a0 * .7, -1.35, z0), (p.x - a0 * .7, -1.35, z0 + 14.1)], .11, 10)]
    if not PL.plain():                                                 # the drive's cables: a loop that hangs from a beam at the back and follows it up and down
        t = min(T[1:-1], key=lambda q: abs(q * H - 15.0))
        xs, zs, zd = p.x - half(t), z0 + t * H, zb - 1.1
        low = min(zs, zd) - 4.5
        parts += [PL.tube("DRIVE CABLES", "black", [(-.50, .90, zd), (-1.15, .90, zd + .12), (-1.95, .90, zd - .9), (-2.05, .90, low + 1.6), (.5 * (xs - 2.05), .90, low), (xs + .45, .90, low + 1.6), (xs + .28, .90, zs - .3)], .09, 9, spline=5), PL.slab("DRIVE CABLES CLAMP", "yellow", xs - .16, xs + .40, .78, 1.02, zs - .34, zs + .16, 0)]
    for i, (x, y) in enumerate(((1, -1), (1, 1), (-1, -1), (-1, 1))):
        lamps.append(F.flood(parts, f"flood.derrick.{i}", tuple(at(.30, x, y) * [1, 1, 1] + [x * .35, y * .35, 0]), (x * .7, y * .5, -.75), .55, .4))


def _floor(p, v, parts, many):
    """The drill floor on its legs, machines on it, the driller's cabin, stairs; under it the opening, the valves on their trolley, the pipe that goes down to the sea bed."""
    f, z, light = p.f, p.z, K.light()
    parts += [*[PL.slab("DRILL FLOOR", "laydeck", *q, z - .35, z, 0) for q in O.clear((p.x - f, p.x + f, -f, f), () if light else ((p.x - .52, p.x + .52, -.52, .52),))], *[PL.slab("DRILL FLOOR EDGE", "yellow", *q, z - .30, z - .05, 0) for q in O.clear((p.x - f - .05, p.x + f + .05, -f - .05, f + .05), ((p.x - f + .02, p.x + f - .02, -f + .02, f - .02),))]]
    for y in (-f + .8, -.33 * f, .33 * f, f - .8) if not light else (-f + .8, f - .8):
        parts.append(PL.slab("DRILL FLOOR BEAM", "upper", p.x - f + .1, p.x + f - .1, y - .25, y + .25, z - 1.7, z - .3, 0))
    for x in (-f + 1.0, f - 1.0):
        parts.append(PL.slab("DRILL FLOOR BEAM", "upper", p.x + x - .3, p.x + x + .3, -f + .1, f - .1, z - 1.9, z - .3, 0))
    X, Y = (-f + 1.0, 0.0, f - 1.0), f - .9
    for x in X:
        for s in (-1, 1):
            parts += [PL.slab("DRILL FLOOR LEG", "upper", p.x + x - .55, p.x + x + .55, s * Y - .55, s * Y + .55, 0, z - 1.6, .03), PL.slab("DRILL FLOOR FOOT", "upper", p.x + x - .95, p.x + x + .95, s * Y - .95, s * Y + .95, 0, .14, .01)]
    if light:
        return
    for s in (-1, 1):
        for a, b in zip(X, X[1:]):
            parts.append(PL.tube("DRILL FLOOR BRACE", "upper", [(p.x + a, s * Y, .6), (p.x + b, s * Y, z - 2.0)] if a < -1 else [(p.x + b, s * Y, .6), (p.x + a, s * Y, z - 2.0)], .22, 12))
    # rails round the opening in the deck, the frame in it, the great pipe and its wires
    x0, x1, y0, y1 = p.pool
    line = [(x0 - .3, y0 - .3, 0), (x1 + .3, y0 - .3, 0), (x1 + .3, y1 + .3, 0), (x0 - .3, y1 + .3, 0), (x0 - .3, y0 - .3, 0)]
    many += K.guard(line)
    parts += [PL.slab("OPENING EDGE", "yellow", *q, 0, .16, 0) for q in ((x0 - .16, x0, y0 - .16, y1 + .16), (x1, x1 + .16, y0 - .16, y1 + .16), (x0, x1, y0 - .16, y0), (x0, x1, y1, y1 + .16))]
    if p.run:
        L.riser(p, v, parts)
    # the blow-out preventer on its trolley beside the opening
    xb, yb = p.x - .5 * (p.f - 1.0), y1 + 2.2
    parts += [PL.slab("TROLLEY RAIL", "gear", xb + d - .1, xb + d + .1, y1 + .4, yb + 1.9, 0, .16, 0) for d in (-1.3, 1.3)]
    parts += [PL.slab("BOP TROLLEY", "yellow", xb - 1.7, xb + 1.7, yb - 1.6, yb + 1.6, .15, .75, .05)]
    for i, (h, r, mat) in enumerate(((.9, .75, "red"), (.5, 1.05, "gear"), (.9, .8, "yellow"), (.5, 1.05, "gear"), (.9, .8, "yellow"), (1.0, .95, "red"))):
        z0 = .75 + (0, .9, 1.4, 2.3, 2.8, 3.7)[i]
        parts.append(PL.cyl("BOP", mat, (xb, yb, z0), (xb, yb, z0 + h), r, 22))
        if i in (2, 4):
            parts.append(PL.rbox("BOP RAM", mat, (2.7, .9, .7), (xb, yb, z0 + .45), .06, 1))
    parts += [PL.tube("BOP FRAME", "white", [(xb + i * 1.45, yb + j * 1.4, .7), (xb + i * 1.45, yb + j * 1.4, 5.4)], .11, 8) for i in (-1, 1) for j in (-1, 1)] + [PL.tube("BOP FRAME", "white", [(xb + i * 1.45, yb + j * 1.4, q) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .09, 7, closed=True) for q in (2.6, 5.4)] + [PL.slab("BOP BOTTLE RACK", "white", xb - 1.45, xb + 1.45, yb - 1.45, yb - 1.22, q, q + .08, 0) for q in (1.12, 2.1)] + [PL.cyl("BOP BOTTLE", "steel", (xb + d, yb - 1.25, 1.1), (xb + d, yb - 1.25, 2.4), .15, 12) for d in np.arange(-1.05, 1.1, .42)]
    # on the floor: rails, the table, the iron man, the driller's cabin, the winch behind
    many += K.guard([(p.x + f - .1, -f + .1, z), (p.x - f + .1, -f + .1, z), (p.x - f + .1, f - .1, z), (p.x + f - .1, f - .1, z), (p.x + f - .1, 2.4, z)]) + K.guard([(p.x + f - .1, -2.4, z), (p.x + f - .1, -f + .1, z)])
    _iron_man(p, parts)
    if not PL.plain():                                                 # two low gates where the pipes come up the slide, open
        for s in (-1, 1):
            a, b = (p.x + f - .1, s * 2.38), (p.x + f - 1.15, s * 2.10)
            parts += [PL.tube("PIPE GATE", "yellow", [(*a, z + h), (*b, z + h)], .035, 7) for h in (.35, .70, 1.05)] + [PL.tube("PIPE GATE", "yellow", [(*q, z + .02), (*q, z + 1.08)], .045, 8) for q in (a, b)]
    _mud(p, v, parts, many)
    L.table(p, parts, p.run)
    c0, c1 = p.x + p.legs - 4.2, p.x + p.legs - .5
    parts += [PL.slab("DRILLER CABIN", "upper", c0, c1, -4.7, -2.2, z + .1, z + .95, .03), PL.slab("DRILLER CABIN", "upper", c0 - .1, c1 + .1, -4.8, -2.0, z + 2.7, z + 2.9, .03), PL.slab("DRILLER CABIN", "upper", c0, c1, -4.7, -4.6, z + .9, z + 2.7, 0), PL.slab("CABIN GLASS", "glass", c0 + .05, c1 - .05, -4.6, -2.25, z + .95, z + 2.7, 0)]
    many += [("worker", {"pose": "STANDING", "look": 0, "wears": "OFFSHORE"}, [(p.x + 1.5, -1.3, z, 2.4)]), ("worker", {"pose": "WALKING", "look": 1, "wears": "OFFSHORE"}, [(p.x + f - 1.4, 3.9, z, 1.0)])]
    many += [("worker", {"pose": q, "look": i % 4, "wears": "OFFSHORE" if i % 3 else "WORKSHOP"}, [(p.x + x, y, z, t)]) for i, (q, x, y, t) in enumerate((("POINTING", -1.6, 1.5, -.7), ("PANEL", .2, -1.75, 1.5), ("STANDING", -f + .8, -f + 1.6, 1.0), ("WALKING", f - 1.0, -5.6, 1.4)))]
    many += [("drums", {"tone": "red"}, [(p.x - f + 1.2, -f + 3.4, z, 0.0)]), ("hung_hose", {"tone": "red"}, [(p.x + f - .12, y, z + 1.02, math.pi) for y in (4.6, 5.4)]), ("bottle_rack", {}, [(p.x - f + 1.6, f - 1.0, z, 0.0)]), ("rope_coil", {"tone": "box"}, [(p.x + f - 2.4, f - 1.2, z, math.pi)])] if f > 7 else []
    many += [("deck_winch", {"tone": "yellow"}, [(p.x + e * (f - 1.7), -f + 1.7, z, 0.0 if e < 0 else math.pi) for e in ((1,) if f > 7 else ())])]
    # stairs down on both sides
    n = max(2, round(z / 3.2))
    h = z / n
    for s in (-1, 1):
        ys = s * (f + .75)
        for i in range(n):
            w = 1 if i % 2 else -1
            parts += K.stair((p.x - w * 2.1, ys + s * .0, i * h), (p.x + w * 2.1, ys + s * .0, (i + 1) * h), .9)
            a = p.x + w * 2.1
            P, g = _walk((*sorted((a, a + w * 1.2)), *sorted((s * f, s * (f + 1.4)))), (i + 1) * h, rail=(s < 0, w > 0, s > 0, w < 0))
            parts += P
            many += g
        parts += [PL.tube("STAIR POST", "upper", [(p.x + e * 3.2, s * (f + 1.3), 0), (p.x + e * 3.2, s * (f + 1.3), z if (e > 0) == (n % 2 == 0) else z - h)], .07, 8) for e in (-1, 1)]


def _iron_man(p, parts):
    """The machine that screws the pipes together, waiting beside the hole: a carriage on its two rails that point at the pipe, a post, an arm with two rams, and the jaws open towards the pipe."""
    y, a = "yellow", math.radians(38)
    own = [PL.slab("IRON MAN", y, 2.55, 3.55, -.50, .50, .10, .34, .02), PL.slab("IRON MAN", y, 2.85, 3.35, -.32, .32, .34, 2.25, .04), PL.slab("IRON MAN ARM", y, 1.80, 2.86, -.20, .20, 1.10, 1.50, .03)]
    own += [PL.slab("IRON MAN JAW", m, x0, x1, *sorted((s * y0, s * y1)), z0, z1, 0 if x0 < 1.5 else .02) for z0, z1, m in ((.88, 1.16, "gear"), (1.40, 1.72, "red")) for s in (-1, 1) for x0, x1, y0, y1 in ((1.52, 1.84, 0, .46), (1.10, 1.56, .27, .46))]
    if not PL.plain():
        own += [PL.slab("IRON MAN RAIL", "steel", 1.25, 3.75, *sorted((s * .36, s * .44)), 0, .10, 0) for s in (-1, 1)]
        own += [PL.slab("IRON MAN DIE", "steel", 1.20, 1.46, *sorted((s * .21, s * .275)), z0, z0 + .16, 0) for s in (-1, 1) for z0 in (.94, 1.48)]
        own += [PL.tube("IRON MAN RAM", m, [E((2.84, s * .27, .62)) * (1 - q) + E((1.98, s * .27, 1.16)) * q for q in g], r, 8) for s in (-1, 1) for m, g, r in ((y, (0, .58), .06), ("chrome", (.5, 1.0), .035))]
        own += [PL.tube("IRON MAN HOSE", "black", [(3.34, s, 2.0), (3.62, s, 1.9), (3.70, s, 1.0), (3.52, s, .40), (3.40, s, .30)], .03, 6, spline=3) for s in (-.18, -.06, .08)] + [PL.slab("IRON MAN VALVES", "gear", 2.95, 3.25, -.24, .24, 2.24, 2.44, .02)]
    c, s = math.cos(a), math.sin(a)
    parts += [q.moved(E([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), (p.x, 0, p.z)) for q in own]


def _mud(p, v, parts, many):
    """The way back of the mud while she drills: a pipe from the head of the great pipe that falls to two shaking screens over their tank."""
    if not p.run or p.z < 8.5:
        return
    f, z = p.f, p.z
    x0, x1, y0, y1, h = p.x - f + .2, p.x - 3.7, f + 1.9, f + 5.1, 2.6
    xm = (x0 + x1) / 2
    parts += [PL.slab("MUD TANK", "hull", x0, x1, y0, y1, .12, h, .03)] + [PL.slab("MUD TANK FOOT", "hull", x, x + .2, y0 + .05, y1 - .05, 0, .13, 0) for x in np.linspace(x0 + .3, x1 - .5, 4)]
    way = [E(q) for q in ((p.x - .75, 0, z - 2.12), (p.x - 2.35, 0, z - 2.2), (p.x - 2.35, f - 2.4, z - 2.6), (xm, f - 2.4, z - 2.9), (xm, y0 + .5, z - 3.3), (xm, y0 + .5, h + 1.62))]
    parts.append(PL.tube("FLOW LINE", "gear", F._soft(way, .55), .175, 7 if PL.plain() else 14))
    parts += [PL.slab("MUD BOX", "yellow", x0 + .3, x1 - .3, y0 + .1, y0 + .9, h, h + 1.65, .02)]
    for x in (xm - .32 * (x1 - x0), xm + .02 * (x1 - x0)):              # the screens lean, on springs, a motor across each
        w = .30 * (x1 - x0)
        parts += [O._beam("MUD SCREEN", (x + w / 2, y0 + .9, h + 1.12), (x + w / 2, y1 - .1, h + .78), .05, w, "body", "dark", (0, 0, 1.0))] + [O._beam("MUD SCREEN SIDE", (x + e * w, y0 + .85, h + 1.18), (x + e * w, y1 - .05, h + .84), .42, .05, "body", "orange", (0, 0, 1.0)) for e in (0, 1)]
        if not PL.plain():
            parts += [PL.cyl("MUD SCREEN MOTOR", "gear", (x + .12, y0 + 1.7, h + 1.42), (x + w - .12, y0 + 1.7, h + 1.42), .15, 14), PL.slab("MUD SCREEN MOTOR", "orange", x - .02, x + w + .02, y0 + 1.6, y0 + 1.8, h + 1.18, h + 1.30, 0)]
            parts += [PL.cyl("MUD SCREEN SPRING", "steel", (x + e * w, y, h), (x + e * w, y, h + d), .07, 8) for e in (0, 1) for y, d in ((y0 + 1.1, .98), (y1 - .4, .70))]
    if not PL.plain():
        parts += [PL.slab("FLOW LINE FLANGE", "gear", p.x - .95, p.x - .85, -.27, .27, z - 2.39, z - 1.85, .02)] + [PL.slab("FLOW LINE HANGER", "gear", x - .04, x + .04, y - .04, y + .04, zz, z - .34, 0) for x, y, zz in ((p.x - 2.35, 1.2, z - 2.35), (p.x - 2.35, f - 3.2, z - 2.5), (xm, f - 2.3, z - 2.8))]
        parts += O._ladder((x1 + .10, y0 + 1.5, 0), (x1 + .10, y0 + 1.5, h + 1.0), "body")
        many += K.guard([(x1 - .05, y1 - .05, h), (x0 + .05, y1 - .05, h), (x0 + .05, y0 + 1.0, h)])


def _racks(p, v, parts, many):
    """Pipes on their racks between posts: drill pipe and casing before the tower, the great pipe's joints with their floats behind it, the walk with the pipe slide in the middle."""
    r, light = p.rack, K.light()
    for k, (x0, x1) in enumerate((p.fore, p.aft)):
        if x1 - x0 < 8:
            continue
        l = min(x1 - x0, 27.0)
        xa = x0 if k == 0 else x1 - l
        cx = xa + l / 2
        for s in (-1, 1):
            ya, yb = 1.9, r
            beams = np.linspace(xa + 1.2, xa + l - 1.2, 2 if light else max(3, round(l / 4.5)))
            for x in beams:
                parts.append(PL.slab("PIPE RACK", "gear", x - .18, x + .18, *sorted((s * ya, s * yb)), 0, 1.0, .02))
                if not light:
                    parts += [PL.slab("PIPE RACK POST", "yellow", x - .12, x + .12, s * y - .10, s * y + .10, .9, 3.4, .02) for y in np.linspace(ya + .1, yb - .1, 4)]
            if v.pipes == "empty":
                continue
            Y = np.linspace(ya + .1, yb - .1, 4)
            for b, (y0, y1) in enumerate(zip(Y, Y[1:])):               # a bundle of its own size between each two posts
                if v.pipes == "half" and (b + k + (s > 0)) % 2:
                    continue
                big = k == 1 and v.riser == "yes"
                q = .60 if big else (.17, .25, .12)[(b + (s > 0)) % 3]
                q = q if not PL.plain() else max(q, .30)
                mat = ("orange", "white")[(b + (s > 0)) % 2] if big else ("steel", "rusty", "steel")[(b + k) % 3]
                room = y1 - y0 - .26
                m = max(1, int(room / (2 * q)))
                rows = 2 if big else max(1, int(1.7 / (1.75 * q)))
                ll = min(l - .6, 22.0 if big else 12.4 if q < .2 and l < 20 else l - 1.4)
                for j in range(rows):
                    for i in range(m - j % 2):
                        y = s * (y0 + .13 + (room - 2 * q * m) / 2 + q * (2 * i + 1 + j % 2))
                        z = 1.0 + q + 1.74 * q * j
                        if light and (i or j):
                            continue
                        d = .18 * ((i * 7 + j * 3) % 5) / 4
                        parts.append(PL.tube("PIPES", mat, [(cx - ll / 2 + d, y, z), (cx + ll / 2 - .2 + d, y, z)], q * .97, 5 if q < .15 else 6 if PL.plain() else 9 if q < .3 else 18))
                        if big and not light:
                            parts += [PL.cyl("RISER PIPE", "steel", (cx - ll / 2 + d - .7, y, z), (cx + ll / 2 - .2 + d + .7, y, z), .24, 12), *[PL.cyl("RISER FLANGE", "gear", (cx + e * (ll / 2 + .55) + d - .1, y, z), (cx + e * (ll / 2 + .55) + d, y, z), .46, 7 if PL.plain() else 14) for e in (-1, 1)]]
        # the walk in the middle: up the slide onto the drill floor
        s = 1 if k == 0 else -1
        xe = p.x + s * (p.f + .1)
        xs = xa if k == 0 else xa + l
        parts += [PL.slab("CATWALK", "gear", xa + .3, xa + l - .3, -1.4, 1.4, 0, 1.15, .03), PL.slab("CATWALK EDGE", "yellow", xa + .28, xa + l - .28, -1.43, 1.43, 1.0, 1.10, 0)]
        if k == 0:
            parts.append(O._beam("PIPE SLIDE", (xs + .6, 0, .9), (xe, 0, p.z + .05), 2.0, .35, "body", "yellow"))
            if not light:
                parts += [O._beam("PIPE SLIDE EDGE", (xs + .6, y, 1.2), (xe, y, p.z + .35), .14, .5, "body", "yellow") for y in (-.98, .98)] + [PL.tube("PIPES", "steel", [(xa + 1.5, .1, 1.29), (min(xa + 12.6, p.b / 2 - .1), .1, 1.29)], .14, 9)]
    if light:
        return
    many += [("worker", {"pose": "WALKING", "look": 2, "wears": "OFFSHORE"}, [(p.fore[0] + 6, -.7, 1.15, math.pi)])] if p.fore[1] - p.fore[0] > 10 else []


def _plant(p, v, parts, many):
    """Beside the racks: the mud plant to port, stores and winches to starboard, pipes from one to the other."""
    r0, r1, light = p.rack + 1.6, p.w / 2 - .4, K.light()
    if r1 - r0 < 4:
        return
    b0, b1 = -p.b / 2 + 1.0, p.b / 2 - 1.0
    spots = [q for q in ((b0, p.x - p.f - 4.6), (p.x - p.f - 3.0, p.x + p.f + 3.0), (p.x + p.f + 4.6, b1)) if q[1] - q[0] > 6]
    for s in (1, -1):
        for i, (x0, x1) in enumerate(spots):
            ya, yb = (max(r0, p.f + 6.2 + (3.0 if s > 0 else 0)) if i == 1 else r0), r1
            if yb - ya < 3.2:
                continue
            y0, y1 = sorted((s * ya, s * yb))
            kind = (i + (s < 0) * 2) % 4
            h = (2.9, 7.0, 4.4, 6.0)[kind]                              # (the deck cranes turn over all of it: 9.9 m free)
            if kind in (0, 1, 3):                                      # a module of plate with real windows, doors and louvres
                W = S.Walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0, h)
                if not light:
                    for e in range(4):
                        _o, _u, _n, L = W.edge(e)
                        W.door(e, L * .5, .04, .4)
                        for t in np.arange(1.9, L - 1.8, 3.4):
                            if abs(t - L * .5) > 1.9:
                                W.louvre(e, t, .8 if (e + kind) % 2 or h < 4 else h - 2.6, 1.7, 1.5)
                parts += W.parts()
                many += W.many
                if not light:                                          # what hangs on such walls: lamps, pipes, boxes, trays, a hose, a ring to throw
                    shut = [tuple((W.edge(e)[0] + W.edge(e)[1] * W.edge(e)[3] * .5)[:2]) for e in range(4)]
                    parts += S.dress(W, max(1, int(h / 2.9)), 2.9, 5 + i + 3 * (s > 0), shut)
                    for e in range(4):
                        o_, u_, n_, L = W.edge(e)
                        if L < 7:
                            continue
                        o_, u_, n_ = (E([*q[:2], 0.0]) for q in (o_, u_, n_))
                        turn = math.degrees(math.atan2(n_[1], n_[0]))
                        a = o_ + u_ * (L * .5 - 1.35)
                        parts += S.cabinet(tuple(a + [0, 0, 1.0]), (.7, .26, .9), turn, "red") + ([] if PL.plain() and e % 2 else F.lifebuoy(tuple(o_ + u_ * (L * .5 + 1.35) + n_ * .06 + [0, 0, 1.45]), tuple(n_)))
                        parts += S.pipes([o_ + u_ * .55 + n_ * .12, o_ + u_ * .55 + n_ * .12 + [0, 0, h - .2]], .06, 3, .17, "gear" if e % 2 else "upper", tuple(u_))
                        parts.append(O._beam("CABLE TRAY", o_ + u_ * .5 + n_ * .16 + [0, 0, h - .45], o_ + u_ * (L - .5) + n_ * .16 + [0, 0, h - .45], .30, .08, "body", "gear", tuple(n_)))
                parts += S.deck_plate(S.offset([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .22), h + .02, .22, "deck", "upper")
                xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
                D.roof(x0, x1, y0, y1, h + .02, many, 30 + i + 5 * (s > 0), ((x0, x1, yc - 1.9, yc + 1.9) if kind == 0 else (xc - 3.6, xc + 5.2, yc - 1.0, yc + 1.0),))
                if light:
                    continue
                many += K.guard([(*q, h + .02) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))])
                xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
                if kind == 0:                                          # tanks upright on the roof: cement and clay
                    n = max(1, int((x1 - x0 - 1.6) / 3.6))
                    for t in range(n):
                        x = xm + (t - (n - 1) / 2) * 3.6
                        parts += [PL.cyl("SILO", "white", (x, ym, h + 1.6), (x, ym, h + 5.4), 1.45, 12 if PL.plain() else 28), F.cone("SILO", "white", (x, ym, h + .7), (x, ym, h + 1.6), .4, 1.45, 12 if PL.plain() else 28) if hasattr(F, "cone") else PL.cyl("SILO", "white", (x, ym, h + .7), (x, ym, h + 1.6), .4, 12 if PL.plain() else 28, r2=1.45), PL.cyl("SILO", "white", (x, ym, h + 5.4), (x, ym, h + 5.9), 1.45, 12 if PL.plain() else 28, r2=.6)]
                        parts += [PL.tube("SILO LEG", "gear", [(x + 1.2 * math.cos(a), ym + 1.2 * math.sin(a), h), (x + 1.2 * math.cos(a), ym + 1.2 * math.sin(a), h + 2.0)], .09, 7) for a in (.8, 2.35, 3.95, 5.5)]
                    parts += [PL.tube("PLANT PIPE", "orange", [(xm - (n - 1) * 1.8, ym, h + 5.9), (xm - (n - 1) * 1.8, ym, h + 6.4), (xm + (n - 1) * 1.8, ym, h + 6.4), (xm + (n - 1) * 1.8, ym, h + 5.9)], .12, 10)] if n > 1 else []
                else:
                    many += [("fan", {"wide": 1.4, "high": 1.6}, [(xm + e * 2.6, ym, h + .02, 0.0) for e in (-1, 1)])]
                    parts += [PL.tube("PLANT PIPE", "steel", [(xm + 4.0, ym + e, h), (xm + 4.0, ym + e, h + 1.9), (xm + 4.5, ym + e, h + 2.4)], .24, 12) for e in (-.6, .3)] if x1 - x0 > 11 else []
                many.append(("hoop", {}, [(x0 - .06, (y0 + y1) / 2 + 1.7, z, math.pi) for z in np.arange(0, h - 1.5, 3.0)]))
                many.append(("ladder_cage", {}, [(x0 - .06, (y0 + y1) / 2 + 1.7, z, math.pi) for z in np.arange(3.0, h - 1.5, 3.0)]))
            else:                                                      # lying tanks, a winch, boxes on an open deck
                n = max(1, int((yb - ya) / 3.2))
                for t in range(n):
                    y = s * (ya + 1.6 + t * 3.2)
                    parts += [PL.cyl("PLANT TANK", "upper" if t % 2 else "white", (x0 + 1.4, y, 1.9), (x1 - 1.4, y, 1.9), 1.35, 12 if light or PL.plain() else 28)]
                    if not light:
                        parts += [PL.cyl("PLANT TANK", "upper" if t % 2 else "white", (x + e * .0, y, 1.9), (x + e * .45, y, 1.9), 1.35, 12 if PL.plain() else 28, r2=.75) for x, e in ((x0 + 1.4, -1), (x1 - 1.4, 1))] + [PL.slab("SADDLE", "gear", x - .2, x + .2, y - 1.2, y + 1.2, 0, 1.4, .02) for x in np.linspace(x0 + 2.6, x1 - 2.6, 3)]
                        parts += [PL.tube("PLANT PIPE", "red", [(x0 + 2.0, y, 3.2), (x0 + 2.0, y, 3.9), (x1 - 2.0, y, 3.9), (x1 - 2.0, y, 3.2)], .09, 8)]
        if not light:                                                  # pipes along the foot of it all
            for d, (mat, q) in enumerate((("orange", .14), ("red", .11), ("upper", .17), ("steel", .10))):
                y = s * (r0 - 1.35 + .30 * d)
                X = (b0 + .5, p.x - p.f - 4.0) if d % 2 else (p.x + p.f + 5.0, b1 - .5)
                parts.append(PL.tube("PLANT PIPE", mat, F._soft([E((x, y, z)) for x, z in ((X[0], 0), (X[0], .38), (X[1], .38), (X[1], 0))], .2), q, 9))


def _make(v):
    parts, many, lamps = [], [], []
    p = Bed(v)
    _floor(p, v, parts, many)
    _derrick(p, v, parts, lamps)
    _racks(p, v, parts, many)
    _plant(p, v, parts, many)
    return PL.trimmed(Model(S._joined(parts), lamps=lamps, many=K.gather([q for q in many if q[2]])))


def _rooms(v):
    p = Bed(v)
    c = p.legs + 1.9
    return ((-p.b / 2, p.b / 2, -p.w / 2, p.w / 2, 0, 9.8), (p.x - p.f - 1, p.x + p.f + 1, -p.f - 1.6, p.f + 1.6, 0, p.z + 1.3), (p.x - c, p.x + c, -c, c, p.z, p.z + p.D * .66), (p.x - 4.6, p.x + 4.6, -4.6, 4.6, p.z, p.z + p.D + 6.0),
            *(((p.x - .8, p.x + .8, -.8, .8, -v.tall - 14.2, 0),) if on(v.down, v) else ()))


def _holes(v):
    x0, x1, y0, y1 = Bed(v).pool
    return ((x0, x1, y0, y1, -14.0, .2),)


MODULE = Deck("drill", "Drill floor, tower and pipes", _make, asks=("bed", "wide", "tall", "afloat"), weight=0, least=40, centred=True, whole=True, ships=(80, 200), fine=4.0, normal=4.4, size=lambda v: (v.bed, min(v.wide, 64.0), v.floor + v.derrick + 6), rooms=_rooms, holes=_holes, floor=lambda v: None,
              mass=lambda v: 34.0 * v.derrick + .75 * v.bed * min(v.wide, 64.0) + 900, high=lambda v: 9.0,
              fields=(Number("floor", "Height of the drill floor", 6, 14, .5, "m", True, G), Number("derrick", "Height of the tower on it", 32, 70, 1, "m", True, G), Field("paint", "Colour of the tower", (Option("white", "White, red at the top"), Option("crane", "As the cranes")), True, G), Field("pipes", "Pipes on board", (Option("full", "Racks full"), Option("half", "Half of them"), Option("empty", "None")), True, G),
                      Field("riser", "Great pipes for the way to the sea bed behind the tower", (Option("yes", "Yes"), Option("no", "No, more casing")), True, G), Field("down", "Pipe down to the sea bed", (Option("auto", "When she is sunk to work"), Option("yes", "In place"), Option("no", "Not in place")), True, G)),
              auto={"floor": lambda f: 9.5 if f["bed"] > 58 else 8.0, "derrick": lambda f: float(np.clip(round(.62 * f["bed"]), 36, 48))})


# ------------------------------------------------------------------------------------------------- the arm that burns
def _burner(v):
    """A lattice arm at the deck's edge: swung out over the water or lying along the side; the burner heads with their water screens at its end. Drawn for the port side, +y outwards."""
    L, k = v.long, 1.0
    out = on(v.out, v)
    parts, light = [], K.light()
    s = 1 if v.side == "port" else -1
    hinge = E([0, .9, 1.6])
    d = E([0, 1.0, .06]) if out else E([1.0, 0, 0])
    d = d / np.linalg.norm(d)
    n = E([1.0, 0, 0]) if out else E([0, 1.0, 0])
    at = lambda u, i, h: hinge + d * u * L + n * i * (.95 - .25 * u) * k + E([0, 0, h])                           # noqa: E731
    top = lambda u: 1.7 - .5 * u                                         # noqa: E731
    parts += [PL.tube("BURNER ARM", "crane", [at(0, i, h * top(0)), at(1, i, h * top(1))], .09, 5 if light else 9) for i in (-1, 1) for h in (0, 1)]
    m = 5 if light else max(6, round(L / 2.1))
    U = np.linspace(0, 1, m + 1)
    for a, (u0, u1) in enumerate(zip(U, U[1:])):
        f = a % 2
        for i in (-1, 1):
            parts.append(PL.tube("BURNER BRACE", "crane", [at(u0, i, f * top(u0)), at(u1, i, (1 - f) * top(u1))], .045, 4 if light else 6))
            if not light:
                parts.append(PL.tube("BURNER BRACE", "crane", [at(u1, i, 0), at(u1, i, top(u1))], .04, 6))
        parts.append(PL.tube("BURNER BRACE", "crane", [at(u0, -1 if f else 1, 0), at(u1, 1 if f else -1, 0)], .045, 4 if light else 6))
    parts += [PL.slab("BURNER FOOT", "crane", -1.5, 1.5, -.6, .85, 0, 1.6, .04), PL.cyl("BURNER HINGE", "steel", (0, .9, 1.59), (0, .9, 4.0), .22, 14)] + [O._beam("BURNER POST", (i * 1.2, -.1, 1.5), (0, -.1, 8.0), .3, .3, "body", "crane", (1.0, 0, 0)) for i in (-1, 1)]
    parts += [PL.tube("BURNER STAY", "steel", [(0, -.1, 7.9), at(u, i, top(u))], .035, 5) for u in (.55, .96) for i in (-1, 1)]
    e = at(1, 0, .3)
    if not light:
        parts += [PL.tube("BURNER PIPE", mat, [at(-.018, .3 * i, .0), at(.002, i, .06), at(.012, i, .28), at(.97, i, .28), at(.978, i, .0)], r, 9) for i, r, mat in ((-.45, .11, "steel"), (-.1, .08, "orange"), (.2, .08, "red"), (.5, .06, "upper"))]
        q = [at(u, 0, .12) for u in U]
        parts += [O._beam("BURNER WALK", q[0], q[-1], .7, .05, "body", "gear", tuple(n))]
    for i in (-1, 0, 1):
        a = e + n * i * .85
        parts += [PL.cyl("BURNER HEAD", "steel", a, a + d * 1.1, .20, 8 if light else 16), PL.cyl("BURNER HEAD", "black", a + d * 1.1, a + d * 1.55, .20, 8 if light else 16, r2=.34)]
    parts += [PL.tube("BURNER HEAD", "steel", [e + n * 1.5 * math.cos(t) + E([0, 0, 1.2 * math.sin(t) + .65]) for t in np.linspace(0, 2 * math.pi, 9 if light else 21)[:-1]], .05, 6, closed=True)]
    if s < 0:
        parts = [q.moved(np.diag([1.0, -1.0, 1.0]), node=q.node) for q in parts]
        for q in parts:
            F.outward(q)
        parts = [q.moved(np.diag([1.0, -1.0, 1.0]), node=q.node) for q in parts]                                  # the frame mirrors what stands to starboard
    return PL.trimmed(Model(S._joined(parts)))


def _burner_rooms(v):
    arm = (-2.0, 2.0, .3, v.long + 3.0, 1.4, 6.0) if on(v.out, v) else (-1.6, v.long + 3.05, -.7, 2.5, 1.2, 3.9)          # (the deck's rail runs on underneath)
    return ((-1.6, 1.6, -.7, .95, 0, 8.2), arm)


BURNER = Thing("burner", "Arm that burns off oil and gas", _burner, where="edge", likes=.02, most=2, over=True, ships=(60, 260), weight=0, fine=1.0, normal=1.5, far="crane", size=lambda v: (3.4, 1.9, 8.2), rooms=_burner_rooms, mass=lambda v: 18.0, high=lambda v: 3.0,
               fields=(Field("side", "Side", (Option("port", "Port side"), Option("starboard", "Starboard side")), True, "On deck"), Number("x", "From the middle of the ship", -200, 200, .1, "m", True, "On deck"), Number("long", "Length of the arm", 14, 36, .5, "m", True, "On deck"), Field("out", "The arm", (Option("auto", "Out when she is sunk to work"), Option("yes", "Swung out over the water"), Option("no", "Lies along the side")), True, "On deck")),
               asks=("afloat",), auto={"long": lambda f: 26.0})
MODULES = (MODULE, BURNER)
