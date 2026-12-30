"""What holds a scissor lift's moving things in their places (task 0891d, round 2): what the end that slides out rides on, the lock that holds it, the stops of the
rollers, what lowers it by hand. Metres; a floor's own zero: x = 0 the platform's front edge, z = 0 the fixed floor's top."""
from __future__ import annotations

import numpy as np

from ._lift import FRONT, K, SIDE, TOP, bolt, circle, few, rbox, rounded, slab, tube
from ._people import revolve
from .scissor_cable import KEEP, TAIL

UPRIGHT = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]


def ways_fixed(m, y, top, zb, x_pad=-.265, mat="body"):
    """On the fixed floor, for an end whose side sheet stands at ``y`` (its outer face) with its upper edge at ``top`` and whose floor's underside is ``zb`` high: a roller a side at
    the front edge that carries it, a shoe over the sheet further back that holds it down – so far apart that they take what someone out on the end weighs."""
    if m.light:
        return
    r = (zb - .0012) / 2
    yr = y - .030
    m.two(revolve("SLIDE ROLLER", "poly_black", [(0, .011), (r * .9, .011), (r, .008), (r, -.008), (r * .9, -.011), (0, -.011)], 18 if m.close else 9, "z").moved(UPRIGHT, (-.026, yr, r + .0006)), tube("SLIDE PIN", "zinc", [(-.026, yr - .018, r + .0006), (-.026, yr + .018, r + .0006)], .004, 8 if m.close else 5),
          *(rbox("SLIDE CHEEK", "zinc", (.030, .003, zb - .004), (-.026, yr + q * .0155, (zb - .004) / 2), .001, 0) for q in (1, -1)))
    h = top + .0145
    m.two(rbox("SLIDE SHOE", "white", (.080, .013, .010), (x_pad, y + .0025, top + .0056), .002, 1), rbox("SHOE BRACKET", mat, (.090, .004, h), (x_pad, y + .0095, h / 2), .001, 0), rbox("SHOE BRACKET", mat, (.090, .0155, .004), (x_pad, y + .00375, top + .0126), .001, 0),
          rbox("SHOE BRACKET", mat, (.090, .022, .004), (x_pad, y + .0205, .002), .001, 0), few([bolt((x_pad + q, y + .0025, top + .0146), (0, 0, 1), .005) for q in (-.026, .026)]), few([bolt((x_pad + q, y + .022, .004), (0, 0, 1), .006, washer=False) for q in (-.034, .034)]))


def sheets(m, y, S, z0, top, t=.003, keep=KEEP, mat="body"):
    """The two side sheets of a sliding end, ``y`` = their outer face: they go on behind its floor, so that they still stand under their shoes when it is out; pads that slide."""
    m.two(slab("DECK SLIDE", mat, [(y, z0), (y, top), (y - t, top), (y - t, z0)], FRONT, -(S + TAIL + keep), 0.0, .0008 if m.close else 0))
    if m.near:
        x = -(S + TAIL + keep) + .050
        m.two(rbox("SLIDE PAD", "white", (.065, .0045, .030), (a, y + .0020, (z0 + top) / 2 - .015), .0015, 1) for a in (x, x + .30))
        m.two(few([bolt((a + q, y + .0043, (z0 + top) / 2 - .015), (0, 1, 0), .004, washer=False) for a in (x, x + .30) for q in (-.022, .022)]))


def stops(S) -> tuple:
    """How far out the end can be locked: in, half way, all the way."""
    return 0.0, S / 2, S


def lock_x(S) -> float:
    return -(S + TAIL) + .075


def lock_strip(m, S, y, end=0.0):
    """On the fixed floor: the strip with a hole for every place the end can be locked at, its edges buffed by the dog; ``end`` = the platform's rear edge: that one's lock."""
    if m.light:
        return
    n0, xs = len(m.parts), [lock_x(S) + s for s in stops(S)]
    m.add(rbox("LOCK STRIP", "galv", (S + .090, .036, .0025), (lock_x(S) + S / 2, y, .0014), 0, 0))
    m.add(few([slab("LOCK HOLE", "worn", circle(x, y, .0125, 18), TOP, .0024, .0030, 0) for x in xs]), *(slab("LOCK HOLE", "dark", circle(x, y, .0085, 16 if m.close else 8), TOP, .0024, .0034, 0) for x in xs))
    if end:
        m.parts[n0:] = [p.moved(np.diag([-1.0, -1.0, 1.0]), (end, 0, 0)) for p in m.parts[n0:]]


def lock(m, S, y, zf, mat="body"):
    """On the end that slides: a yellow pedal over a sprung dog that drops into the strip's holes."""
    if m.light:
        return
    x, n = lock_x(S), 16 if m.close else 8
    m.add(rbox("LOCK GUIDE", mat, (.060, .044, .005), (x, y, zf + .0025), .001, 1), tube("LOCK GUIDE", mat, [(x, y, zf), (x, y, zf + .030)], .0125, n), tube("LOCK DOG", "worn", [(x, y, .004), (x, y, zf + .062)], .007, n),
          rbox("LOCK PEDAL", "signal", (.066, .052, .005), (x + .012, y, zf + .064), .0015, 1).moved(), rbox("LOCK PEDAL", "signal", (.005, .052, .020), (x + .045, y, zf + .055), .0015, 1))
    turns = np.linspace(0, 2 * np.pi * 4, 4 * 9 + 1)
    m.add(few([tube("LOCK SPRING", "zinc", np.stack([x + .0105 * np.cos(turns), y + .0105 * np.sin(turns), np.linspace(zf + .031, zf + .060, len(turns))], 1), .0013, 5), *(bolt((x + a, y + b, zf + .005), (0, 0, 1), .005, washer=False) for a in (-.024, .024) for b in (-.015, .015)),
               *(rbox("PEDAL RIB", "signal", (.004, .046, .0018), (x - .012 + .014 * k, y, zf + .0673), 0, 0) for k in range(4))]))


def buffer(m, at, way, wide=.034):
    """The bracket at the end of a roller's way with its rubber: ``at`` = the middle of its foot on the rail, ``way`` = where the roller comes from (1 = the front, -1 = the rear)."""
    if m.light:
        return
    x, y, z = at
    m.two(rbox("ROLLER STOP", "zinc", (.080, wide, .005), (x - way * .040, y, z + .0025), .001, 1), rbox("ROLLER STOP", "zinc", (.006, wide, .040), (x, y, z + .020), .001, 1), rbox("ROLLER STOP", "zinc", (.040, .004, .030), (x - way * .022, y, z + .018), .001, 0),
          rbox("STOP RUBBER", "rubber", (.012, wide * .8, .026), (x + way * .009, y, z + .024), .003, 2 if m.close else 1), few([bolt((x - way * .062, y + e, z + .005), (0, 0, 1), .007, washer=False) for e in (-.009, .009)]))


def lower_pull(m, at, to, node="body"):
    """The red T in the end face that lets the platform down by hand, in its sunk cup, a sheathed cable behind it."""
    if m.light:
        return
    F = K.against(at, to)
    n = 24 if m.close else 12
    ps = [revolve("PULL CUP", "dark", [(0, .0012), (.034, .0012), (.034, -.002), (0, -.002)], n, "z"), revolve("PULL CUP", "zinc", [(.032, 0), (.040, 0), (.040, .003), (.034, .004), (.032, .003)], n, "z", closed=True),
          tube("LOWERING PULL", "zinc", [(0, 0, 0), (0, 0, .020)], .005, 8), tube("LOWERING PULL", "gasred", [(-.035, 0, .024), (.035, 0, .024)], .0075, 12 if m.close else 7), *few(revolve("LOWERING PULL", "gasred", [(0, .032), (.011, .032), (.012, .024), (.010, .014), (0, .014)], 14, "z"))]
    m.add(*(K.laid(p, F) for p in ps))


__all__ = ["ways_fixed", "sheets", "lock_strip", "lock", "stops", "lock_x", "buffer", "lower_pull", "rounded", "SIDE"]
