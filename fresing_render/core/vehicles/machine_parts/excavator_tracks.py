"""An excavator's tracks and what is between them (task 0908b): the chain of real links, one pitch long each, with its shoes of three low ribs, hung over the
carrier rollers; the frame with its sloping top, sprocket, idler, rollers, guards and steps; the welded body between with its four legs and the ring.

The chain is one piece (``Run``), all that stands still the other (``Shape`` "excavator_base"). Read off a maker's side and rear views of a 22 t.
"""
from __future__ import annotations

import math

import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import BOTH, drawn, few, pick, tube
from ..kit import FRONT, SIDE, TOP, Model, rbox, rounded, solid
from ._kit import Field, Option, Run, Shape

TIP, HALF = .090, .052                                               # from the pins out to the ribs' tips; half a link's height
CARRY = (.358, .642)                                                 # the two rollers that carry the chain, as a share of the way back


def way(L, r, k) -> np.ndarray:
    """The line through the chain's pins, closed, in x – z: along the ground, round the idler (x = 0), over the carrier rollers and round the sprocket (x = -``L``);
    it hangs a little between them."""
    R = r - TIP * k
    up = .80 * k + (r - .40 * k)                                      # over the carrier rollers
    a = np.radians(np.linspace(-90, 86.5, 40))
    front = np.stack([R * np.cos(a), r + R * np.sin(a)], 1)
    a = np.radians(np.linspace(93.5, 270, 40))
    back = np.stack([-L + R * np.cos(a), r + R * np.sin(a)], 1)
    stops, run = [front[-1], (-L * CARRY[0], up), (-L * CARRY[1], up), back[0]], []
    for (x0, z0), (x1, z1) in zip(stops, stops[1:]):
        t = np.linspace(0, 1, 24)[1:-1]
        run += [(x0 + (x1 - x0) * q, z0 + (z1 - z0) * q - .022 * k * 4 * q * (1 - q) * (abs(x1 - x0) / (1.3 * k)) ** 2) for q in t] + [(x1, z1)]
    low = np.stack([np.linspace(-L, 0, 40)[1:-1], np.full(38, r - R)], 1)
    return np.concatenate([front, run, back[1:], low])


def pins(L, r, k) -> tuple:
    """(the pins of one chain in x – z, one pitch apart, how long a pitch is): the nearest whole number of 0.19 m links."""
    P = way(L, r, k)
    P = np.vstack([P, P[:1]])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = int(round(d[-1] / (.190 * k)))
    q = (np.arange(n) + .5) * d[-1] / n
    out = np.stack([np.interp(q, d, P[:, 0]), np.interp(q, d, P[:, 1])], 1)
    return out, d[-1] / n


def size(v) -> tuple:
    """(length between the wheels, wheel radius outside, shoe, middle of a track, scale)"""
    return v.wheelbase, v.tyre_r, v.tyre_w, (v.width - v.tyre_w) / 2, v.tyre_r / .40


def shoe(p, w, k, rubber) -> list:
    """One shoe over the link from a pin at 0 to the next one at (``p``, 0), z outwards; ``w`` = its width."""
    b, g = (.046 * k, .010 * k), .026 * k                             # its plate stands on the links; the ribs
    z0, z1 = b[0], b[0] + b[1]
    if rubber:
        o = [(-.004, z0), (p - .008, z0), (p - .008, z1 + .010 * k), (p * .80, z1 + g), (p * .20, z1 + g), (-.004, z1 + .010 * k)]
        return [X.slab("TRACK SHOE", "solid_rubber", o, SIDE, -w / 2, w / 2, .006 * k if X.K.close() else 0, seg=1)]
    c = p / 2                                                         # the ribs: the first and the last bent over the neighbours' edge
    a, e = -.018 * k, p + .004 * k
    if X.K.close():
        rib = lambda x, h: [(x - .016 * k, z1), (x - .0085 * k, z1 + h), (x + .0085 * k, z1 + h), (x + .016 * k, z1)]    # noqa: E731
        o = [(a, z0 - .010 * k), (a + .020 * k, z0), (e - .004, z0), (e, z0 + .004 * k), (e, z1 + g), (e - .015 * k, z1 + g), (e - .024 * k, z1), *rib(c + .006 * k, g)[::-1], (a + .047 * k, z1), (a + .037 * k, z1 + g), (a + .020 * k, z1 + g), (a - .006 * k, z0 - .002 * k)]
    else:
        o = [(a, z0), (e, z0), (e, z1 + g), (e - .024 * k, z1), (c + .018 * k, z1), (c + .006 * k, z1 + g), (c - .008 * k, z1), (a + .040 * k, z1), (a + .012 * k, z1 + g)]
    out = [X.slab("TRACK SHOE", "castiron", o, SIDE, -w / 2, w / 2, 0)]
    for x in (c - .034 * k, c + .046 * k):
        for y in (-.085 * k, .085 * k):
            out += few(X.screw((x, y, z1), (0, 0, 1), .0185 * k, "worn", washer=False))
    if X.K.close():                                                   # two holes in its middle: the sprocket's teeth press the mud out through them
        q = lambda x0, x1, y0, y1: [(x0, y0, z1 + .0007), (x1, y0 + .006 * k * (1 if y0 < 0 else 1), z1 + .0007), (x1, y1 - .006 * k, z1 + .0007), (x0, y1, z1 + .0007)]      # noqa: E731
        V = np.array([p_ for y0 in (-.050 * k, .010 * k) for p_ in q(c - .026 * k, c - .010 * k, y0, y0 + .040 * k)])
        out.append(X.K.part("TRACK SHOE", "dark", V, np.array([(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7)]), 20))
    return out


def link(p, k) -> list:
    """The two forged side bars of one link and the bush at its first pin."""
    out = []
    h = HALF * k
    n = pick(3, 1, 1)
    for q in BOTH:
        a = X.arc(0, 0, .034 * k, 90, 270, n)
        o = np.concatenate([a, [(.03 * k, -h), (p - .035 * k, -h), (p - .012 * k, -h * .8)], X.arc(p, 0, .031 * k, -90, 90, n), [(p - .012 * k, h * .85), (p - .03 * k, h * .92), (.03 * k, h * .92)]]) if X.K.close() else [(-.03 * k, -.03 * k), (.03 * k, -h), (p - .03 * k, -h), (p + .03 * k, -.02 * k), (p, h * .9), (0, h * .9)]
        y0 = .070 * k
        out.append(X.slab("TRACK LINK", "chain", o, SIDE, *sorted((q * y0, q * (y0 + .036 * k))), 0))
        out += few(X.slab("TRACK PIN", "worn", X.circle(0, 0, .017 * k, 7), SIDE, *sorted((q * (y0 + .034 * k), q * (y0 + .0395 * k))), 0))      # (its end, pressed into the bar)
    if X.near():
        out.append(tube("TRACK BUSH", "worn", [(0, -.110 * k, 0), (0, .110 * k, 0)], .024 * k, pick(7, 4, 3)))
    return out


@drawn
def chain(v):
    L, r, w, y, k = size(v)
    if not X.near():
        P = way(L, r, k)
        o = np.concatenate([P[:40][::8], P[[63, 87]], P[-78:][::8]])
        c = np.array([-L / 2, .42 * k])
        d = np.array(o) - c
        n = np.linalg.norm(d, axis=1)[:, None]
        out = [X.slab("TRACK", "castiron", c + d * (1 + .085 * k / n), SIDE, y - w / 2, y + w / 2, 0, holes=[c + d * (1 - .03 * k / n)])]
        return Model(out + [p.mirrored() for p in out])
    P, p = pins(L, r, k)
    one = [*shoe(p, w, k, v.belt == "rubber"), *link(p, k)]
    out = []
    for a, b in zip(P, np.roll(P, -1, 0)):
        u = (b - a) / np.linalg.norm(b - a)
        # drawn with x along the chain and z outwards; the pins run the way round that has the outside on their right
        R = np.array([[u[0], 0, u[1]], [0, -1.0, 0], [u[1], 0, -u[0]]])
        out += [q.moved(R, (a[0], y, a[1])) for q in one]
    m = Model(out + [q.mirrored() for q in out])
    m.boxes = [((L + 1.6 * r, w, 1.9 * r), (-L / 2, s * y, r)) for s in BOTH]
    return m


def roller(name, x, y, z, r, half, k, flange=1.30, mat="chain") -> list:
    """A track roller: two treads, their flanges, the waist between."""
    if not X.near():
        return []
    f = r * flange
    if not X.K.close():
        q = [(0, -half), (f, -half), (f, -half + .026 * k), (r, -half + .03 * k), (r, half - .03 * k), (f, half - .026 * k), (f, half), (0, half)]
        return [X.turned(name, mat, q, 10).moved(t=(x, y, z))]
    prof = [(0, -half), (.40 * r, -half), (.55 * r, -half + .010 * k), (f, -half + .012 * k), (f, -half + .026 * k), (r, -half + .032 * k), (r, -half + .078 * k), (.70 * r, -half + .085 * k)]
    prof = prof + [(a, -b) for a, b in prof[::-1]]
    return [X.turned(name, mat, prof, 10 if X.near() else 5).moved(t=(x, y, z))]


@drawn
def base(v):
    """Everything under the ring that does not go round."""
    L, r, w, y, k = size(v)
    (cx, _cy, zr), out = v.ring, []
    f = lambda q: q / 3.66 * L                                        # noqa: E731    a place along the machine
    mat, dark = "undergrey", "castiron"
    # ---- a track's frame: a box whose top slopes off to both sides, so that mud slides down
    a, b = f(-3.25), f(-.36)
    half, lo, hi = .165 * k, .255 * k, .615 * k
    cut = [(-half, lo), (half, lo), (half, hi - .115 * k), (.045 * k, hi), (-.045 * k, hi), (-half, hi - .115 * k)]
    if not X.near():
        one = [X.slab("TRACK FRAME", mat, [(-3.9 / 3.66 * L, .25 * k), (.2, .25 * k), (.2, .6 * k), (-3.9 / 3.66 * L, .6 * k)], SIDE, y - half, y + half, 0)]
    else:
        one = [X.slab("TRACK FRAME", mat, rounded(np.array(cut), [.010 * k, .010 * k, .02 * k, .02 * k, .02 * k, .02 * k], pick(3, 1, 1)), FRONT, a, b, .004).moved(t=(0, y, 0))]
        # the idler in its yoke: the frame gets narrower, a guard plate on both sides
        ro = r - TIP * k - HALF * k
        hub = .115 * k
        prof = [(0, -.075 * k), (hub * .75, -.075 * k), (hub, -.066 * k), (hub * 1.06, -.040 * k), (ro - .050 * k, -.034 * k), (ro - .034 * k, -.070 * k), (ro - .004, -.074 * k), (ro, -.070 * k), (ro, -.047 * k), (ro + .020 * k, -.040 * k)]
        one.append(X.turned("IDLER", dark, prof + [(q, -d) for q, d in prof[::-1]], pick(24, 20, 8)).moved(t=(0, y, r)))
        for q in BOTH if X.K.close() else (1,):
            yo = y + q * .145 * k
            o = rounded([(f(-.37), lo), (f(-.30), .100 * k), (-.03 * k, .092 * k), (.115 * k, .24 * k), (.145 * k, .30 * k), (.145 * k, .575 * k), (.115 * k, .600 * k), (f(-.37), .600 * k)], [0, .03 * k, .06 * k, .04 * k, .03 * k, .03 * k, .03 * k, 0], pick(4, 2, 1))
            one.append(X.slab("IDLER GUARD", mat, o, SIDE, *sorted((yo, yo + q * .016 * k)), .003, seg=1))
            one += few(X.turned("IDLER HUB", mat, [(0, 0), (.072 * k, 0), (.072 * k, .014 * k), (.064 * k, .020 * k), (0, .020 * k)] if q > 0 else [(0, -.020 * k), (.064 * k, -.020 * k), (.072 * k, -.014 * k), (.072 * k, 0), (0, 0)], 20).moved(t=(0, yo + q * .016 * k, r)))
            for t in (30, 150, 270) if q > 0 else ():
                one += X.screw((.048 * k * math.cos(math.radians(t)), yo + q * .036 * k, r + .048 * k * math.sin(math.radians(t))), (0, q, 0), .014, "zinc", washer=False) if X.K.close() else []
        one.append(rbox("IDLER YOKE", mat, (f(.36) + .02, 2 * .140 * k, .13 * k), (f(-.30), y, r + .02 * k), .01, 1))
        # ---- the rollers it stands on, two of them with a guard that keeps the chain in
        zr0 = TIP * k + HALF * k + .073 * k
        for x in (-.50, -.78, -1.20, -1.62, -2.04, -2.46, -2.87, -3.17):
            one += roller("TRACK ROLLER", f(x), y, zr0, .073 * k, .125 * k, k, 1.25)
            for q in BOTH if X.K.close() else ():                     # the collar its shaft lies in, bolted up under the frame
                c = rounded([(f(x) - .062 * k, lo + .002), (f(x) - .062 * k, lo - .020 * k), (f(x) - .036 * k, zr0 - .030 * k), (f(x) + .036 * k, zr0 - .030 * k), (f(x) + .062 * k, lo - .020 * k), (f(x) + .062 * k, lo + .002)], [0, .008 * k, .028 * k, .028 * k, .008 * k, 0], 2)
                one.append(X.slab("ROLLER COLLAR", mat, c, SIDE, *sorted((y + q * .126 * k, y + q * .160 * k)), 0))
                one.append(X.slab("ROLLER SHAFT", dark, X.circle(f(x), zr0 + .004 * k, .020 * k, 8), SIDE, *sorted((y + q * .158 * k, y + q * .1635 * k)), 0))
        for x in (-1.20, -2.46):
            o = rounded([(f(x) - .215 * k, lo + .004), (f(x) - .195 * k, .115 * k), (f(x), .066 * k), (f(x) + .195 * k, .115 * k), (f(x) + .215 * k, lo + .004)], [0, .03 * k, .10 * k, .03 * k, 0], pick(4, 2, 1))
            for q in BOTH if X.K.close() else (1,):
                yo = y + q * .176 * k
                one.append(X.slab("CHAIN GUARD", mat, o, SIDE, *sorted((yo, yo + q * .018 * k)), .003, seg=1))
                for d in (-.17, -.06, .06, .17):
                    one += few(X.screw((f(x) + d * k, yo + q * .018 * k, lo - .030 * k), (0, q, 0), .018, "castiron", washer=False)) if q > 0 else []
                one.append(rbox("CHAIN GUARD", mat, (.40 * k, .05 * k, .035 * k), (f(x), y + q * .158 * k, lo - .012 * k), .003, pick(1, 0, 0)))
        # ---- the two rollers that carry it, on their brackets
        for x in CARRY:
            zc = .80 * k + (r - .40 * k) - HALF * k - .060 * k
            one += roller("CARRIER ROLLER", -L * x, y, zc, .060 * k, .125 * k, k, 1.34)
            one.append(X.slab("ROLLER BRACKET", mat, rounded([(-L * x - .12 * k, hi - .02), (-L * x - .05 * k, zc + .05 * k), (-L * x + .05 * k, zc + .05 * k), (-L * x + .12 * k, hi - .02)], .03 * k, 3), SIDE, y - .165 * k, y - .135 * k, .003, seg=1))
            one.append(tube("ROLLER SHAFT", dark, [(-L * x, y - .16 * k, zc), (-L * x, y + .02 * k, zc)], .028 * k, pick(10, 6, 4)))
        # ---- the sprocket: its teeth between the chain's bushes; the drum with the gears outside it, the motor inside
        P, p = pins(L, r, k)
        R = r - TIP * k
        on = [q for q in P if q[0] < -L - .02 * k]
        mid = min(on, key=lambda q: abs(q[1] - r)) if on else np.array([-L - R, r])
        turn, step = math.atan2(mid[1] - r, mid[0] + L), 2 * math.pi / 20
        o = []
        for i in range(20):
            for d, q in ((-.50, R - .026 * k), (-.30, R - .024 * k), (-.12, R + .030 * k), (0, R + .037 * k), (.12, R + .030 * k), (.30, R - .024 * k)) if X.K.close() else ((-.5, R - .026 * k), (0, R + .024 * k)):
                t = turn + (i + .5 + d) * step
                o.append((q * math.cos(t) - L, r + q * math.sin(t)))
        one.append(X.slab("SPROCKET", "chain", o, SIDE, y - .030 * k, y + .030 * k, 0))
        n = pick(36, 16, 6)
        out_ = [(0, .02 * k), (.235 * k, .02 * k), (.235 * k, .062 * k), (.200 * k, .068 * k), (.196 * k, .120 * k), (.186 * k, .134 * k), (.150 * k, .140 * k), (.146 * k, .176 * k), (.138 * k, .185 * k), (0, .185 * k)]
        one.append(X.turned("TRACK DRIVE", mat, out_, n).moved(t=(-L, y, r)))
        for i in range(12):
            t = i * math.pi / 6
            one += few(X.screw((-L + .218 * k * math.cos(t), y + .062 * k, r + .218 * k * math.sin(t)), (0, 1, 0), .016, "castiron", washer=False))
        for i in range(3):
            t = i * 2 * math.pi / 3 + .5
            one += few(X.slab("DRAIN PLUG", "castiron", X.circle(0, 0, .014 * k, 6), X.K.FLAT, 0, .010 * k, .001).moved(X.K._turn((0, 1, 0)), (-L + .095 * k * math.cos(t), y + .185 * k, r + .095 * k * math.sin(t))))
        one.append(X.turned("TRACK MOTOR", mat, [(0, -.26 * k), (.10 * k, -.26 * k), (.12 * k, -.24 * k), (.12 * k, -.16 * k), (.19 * k, -.15 * k), (.19 * k, -.034 * k), (0, -.034 * k)], pick(24, 10, 6)).moved(t=(-L, y, r)))
        # the plate that holds it, cut out round the drum
        t = np.radians(np.linspace(-62, 62, pick(18, 9, 4)))
        o = np.concatenate([[(a + .02, lo + .01)], [(-L + .245 * k * math.cos(q), r + .245 * k * math.sin(q)) for q in t], [(a + .02, hi - .02)]])
        for q in (-1,):
            one.append(X.slab("DRIVE PLATE", mat, o, SIDE, y - .150 * k, y - .110 * k, .004))
        one += [X.slab("TRACK FRAME", mat, [(a - .010, lo - .02 * k), (a + .012, lo - .02 * k), (a + .012, .69 * k), (a - .010, .69 * k)], SIDE, y - half - .012 * k, y + half + .012 * k, .003),
                X.slab("TRACK FRAME", mat, [(b - .012, lo - .11 * k), (b + .012, lo - .11 * k), (b + .012, .665 * k), (b - .012, .665 * k)], SIDE, y - half + .004, y + half - .004, .003)]
        # ---- steps on its outside, their edge cut like a saw; the cover of the chain's tensioner; the slots to lash it down
        for x0, x1 in ((-1.16, -.70), (-2.95, -2.49)):
            x0, x1 = f(x0), f(x1)
            if not X.K.close():
                one.append(rbox("STEP", mat, (x1 - x0, .102 * k, .012 * k), ((x0 + x1) / 2, y + half + .047 * k, .461 * k), 0, 0))
                continue
            m = pick(12, 0, 0)
            saw = [(x1 - .05 * k - (x1 - x0 - .10 * k) * (i + e) / max(m, 1), y + half + (.098 if e else .088) * k) for i in range(m) for e in (0, .5)]
            o = [(x0, y + half - .004), (x1, y + half - .004), (x1, y + half + .100 * k), (x1 - .05 * k, y + half + .100 * k), *saw, (x0 + .05 * k, y + half + .100 * k), (x0, y + half + .100 * k)]
            one.append(X.slab("STEP", mat, o, TOP, .455 * k, .467 * k, 0))
            one += [rbox("STEP", mat, (.012 * k, .098 * k, .050 * k), (x, y + half + .049 * k, .462 * k), .002, 1) for x in (x0 + .006 * k, x1 - .006 * k)]
        one += few(X.slab("TENSIONER COVER", mat, rounded([(f(-1.03), .335 * k), (f(-.91), .335 * k), (f(-.91), .425 * k), (f(-1.03), .425 * k)], .025 * k, 5), SIDE, y + half - .001, y + half + .006 * k, .002, seg=1),
                   *(X.screw((f(x), y + half + .006 * k, z * k), (0, 1, 0), .010, "zinc") for x, z in ((-1.012, .38), (-.928, .38))))
    if X.K.close():
        one += dressed(f, L, r, y, k, half, lo, hi, a, b, cx)
    out += one + [p.mirrored() for p in one]
    # ---- the body between: a drum under the ring, four legs to the frames
    z0, z1 = .485 * k, .775 * k
    yi = y - half + .012
    R = .555 * k
    if not X.near():
        out.append(X.slab("UNDERCARRIAGE", mat, [(cx - .9 * k, -yi), (cx - .5 * k, -.4 * k), (cx - .5 * k, .4 * k), (cx - .9 * k, yi), (cx + .9 * k, yi), (cx + .5 * k, .4 * k), (cx + .5 * k, -.4 * k), (cx + .9 * k, -yi)], TOP, z0, z1, 0))
        out.append(X.revolve("SLEW RING", "castiron", [(0, z1), (R, z1), (R, zr), (0, zr)], 10, "z").moved(t=(cx, 0, 0)))
    else:
        out += legs(cx, k, z0, z1, yi, R)
        n = pick(64, 24, 8)
        out.append(X.revolve("SLEW RING", mat, [(0, z1 - .03), (R + .030 * k, z1 - .03), (R - .012 * k, z1 + .035 * k), (R - .016 * k, .915 * k), (0, .915 * k)], n, "z", 28).moved(t=(cx, 0, 0)))
        zt = zr - .006
        out.append(X.revolve("SLEW RING", "castiron", [(0, .900 * k), (.610 * k, .900 * k), (.614 * k, .904 * k), (.614 * k, .944 * k), (.606 * k, .950 * k), (.606 * k, .956 * k), (.628 * k, .960 * k), (.628 * k, zt - .032 * k), (.665 * k, zt - .028 * k), (.665 * k, zt), (0, zt)], n, "z", 28).moved(t=(cx, 0, 0)))
        for i in range(36):
            t = i * math.pi / 18
            out += few(X.screw((cx + .588 * k * math.cos(t), .588 * k * math.sin(t), .900 * k), (0, 0, -1), .016, "castiron", washer=False))
        if X.K.close():
            out += middle(cx, L, r, y, k, z0, z1, yi, zt)
    m = Model(out)
    m.boxes = [((1.8 * k, 2 * yi, z1 - z0), (cx, 0, (z0 + z1) / 2))]
    return m


def dressed(f, L, r, y, k, half, lo, hi, a, b, cx) -> list:
    """What one sees of a left track's frame from close by: its welds, the bolts of the rollers, the grease valve of the tensioner, holes the mud falls out of,
    the motor's cover and hoses on the inside."""
    out, mat = [], "greyweld"
    # the end plates are welded round, the slopes along their lower edge
    for x, d in ((a + .012, 1), (b - .012, -1)):
        sec = np.array([(-half, lo), (-half, hi - .115 * k), (-.045 * k, hi), (.045 * k, hi), (half, hi - .115 * k), (half, lo)])
        n = np.array([(-1, 0), (-.8, .6), (-.4, .92), (.4, .92), (.8, .6), (1, 0)])
        out += X.fillet(np.stack([np.full(6, x), y + sec[:, 0], sec[:, 1]], 1), np.stack([0 * n[:, 0], n[:, 0], n[:, 1]], 1), (d, 0, 0), .010 * k, mat)
    yo = y + half
    # the guards under it: a weld along their upper edge; the rollers' collars, two bolts each
    for x in (-1.20, -2.46):
        out += X.fillet([(f(x) - .20 * k, yo + .001, lo + .006 * k), (f(x), yo + .001, lo + .006 * k), (f(x) + .20 * k, yo + .001, lo + .006 * k)], (0, 0, 1), (0, 1, 0), .012 * k, mat)
    for x in (-.50, -.78, -1.62, -2.04, -2.87, -3.17):
        for d in (-.046, .046):
            out += X.screw((f(x) + d * k, y + .160 * k, lo - .012 * k), (0, 1, 0), .013 * k, "castiron", washer=False)
    # holes in the frame's side that let the mud out, their rims a welded ring
    for x in (-1.70, -2.06, -2.30):
        o = rounded([(f(x) - .085 * k, .325 * k), (f(x) + .085 * k, .325 * k), (f(x) + .085 * k, .405 * k), (f(x) - .085 * k, .405 * k)], .0395 * k, 7)
        out += [X.slab("MUD HOLE", "dark", X.K.grown(o, -.008 * k), SIDE, yo - .001, yo + .0008, 0), X.slab("MUD HOLE", "undergrey", o, SIDE, yo - .001, yo + .007 * k, .002, seg=1, holes=[X.K.grown(o, -.010 * k)])]
        out += X.round_weld(o, yo, 1, .007 * k, mat)
    # the valve the chain is tightened with, in the round hole of its cover
    c = (f(-.97), yo + .006 * k, .38 * k)
    out += [X.turned("TENSIONER", "dark", [(0, 0), (.030 * k, 0), (.030 * k, .0012), (0, .0012)], 18).moved(t=c), X.turned("TENSIONER", "undergrey", [(.028 * k, 0), (.036 * k, 0), (.036 * k, .004 * k), (.028 * k, .004 * k)], 18).moved(t=c),
            X.slab("TENSIONER", "zinc", X.circle(c[0], c[2], .016 * k, 6), SIDE, c[1], c[1] + .010 * k, .001, seg=1), *X.nipple((c[0], c[1] + .009 * k, c[2]), (0, 1, 0), 1.4 * k)]
    # inside: a bolted cover over the motor's back, its hoses and the plate that guards them
    ym = y - .26 * k
    out.append(X.turned("TRACK MOTOR", "undergrey", [(0, -.030 * k), (.070 * k, -.030 * k), (.082 * k, -.018 * k), (.082 * k, 0), (0, 0)], 20).moved(t=(-L, ym, r)))
    for i in range(6):
        t = i * math.pi / 3 + .3
        out += X.screw((-L + .108 * k * math.cos(t), ym + .017 * k, r + .108 * k * math.sin(t)), (0, -1, 0), .013 * k, "zinc", washer=False)
    for i, (dx, dz) in enumerate(((.045, .040), (.045, -.035), (-.010, .060))):
        P = X.K.through(np.array([(-L + dx * k, ym - .030 * k, r + dz * k), (-L + dx * k + .04 * k, ym - .075 * k, r + dz * k), (-L + .30 * k, y - half - (.050 + .028 * i) * k, r + dz * k * .6), (-L + .62 * k, y - half - (.040 + .034 * i) * k, (.44 - .02 * i) * k),
                                  (cx - .66 * k, (.52 - .07 * i) * k, (.452 - .004 * i) * k), (cx - .34 * k, (.17 - .055 * i) * k, .445 * k), (cx - .16 * k, (.09 - .04 * i) * k, .455 * k)]), .05)
        q = (.015 if i < 2 else .010) * k
        out += [tube("TRAVEL HOSE", "hose", P, q, 8), tube("HOSE END", "zinc", [P[0] + [0, .006 * k, 0], P[0] - [0, .030 * k, 0]], q * 1.45, 6)] + (X.sleeve(P, q, .10, .42) if i < 2 else [])
    out += X.put(X.cover_plate(.30 * k, .24 * k, .010 * k, .03 * k, "undergrey", (2, 2), .018), (-L + .34 * k, y - half - .001, .50 * k), (0, -1, 0))
    # the welds of the legs on the frame's inner side
    for d in BOTH:
        x0, x1 = cx + d * .61 * k, cx + d * 1.11 * k
        o = np.array([(x0, .502 * k), (x1, .502 * k), (x1, .640 * k), (x0, .660 * k)])
        yy = y - half
        out += X.round_weld(rounded(o, .02 * k, 2), yy, -1, .016 * k, mat)
    # a lashing eye at its rear, a rib under each step
    out += [X.slab("LASHING EYE", "undergrey", rounded([(a + .02, lo + .02 * k), (a + .02, lo - .055 * k), (a + .15 * k, lo - .055 * k), (a + .20 * k, lo + .02 * k)], .02 * k, 3), SIDE, y + .09 * k, y + .112 * k, .003, seg=1, holes=[X.circle(a + .080 * k, lo - .018 * k, .019 * k, 12)])]
    return out


def middle(cx, L, r, y, k, z0, z1, yi, zt) -> list:
    """Between the tracks: the seal and the bolts of the ring, below the swivel in its opening, the covers bolted under it."""
    out = [X.revolve("RING SEAL", "rubber", [(.606 * k, .9465 * k), (.626 * k, .9440 * k), (.632 * k, .9500 * k), (.627 * k, .9590 * k), (.606 * k, .9590 * k)], 48, "z", 50).moved(t=(cx, 0, 0))]
    for i in range(28):                                               # up through the outer ring into the turning frame
        t = (i + .5) * 2 * math.pi / 28
        out += X.screw((cx + .649 * k * math.cos(t), .649 * k * math.sin(t), zt - .030 * k), (0, 0, -1), .016 * k, "castiron", washer=False)
    for t in (40, 140, 220, 320):
        c, e = math.cos(math.radians(t)), math.sin(math.radians(t))
        out += X.nipple((cx + .613 * k * c, .613 * k * e, .922 * k), (c, e, 0), 1.3 * k)
    n = 40                                                             # where the ring's foot stands on the body
    a = np.arange(n) * 2 * math.pi / n
    out += X.fillet(np.stack([cx + .585 * k * np.cos(a), .585 * k * np.sin(a), 0 * a + z1 - .001], 1), np.stack([np.cos(a), np.sin(a), 0 * a], 1), (0, 0, 1), .013 * k, "greyweld", True)
    # from below: the opening, the swivel with its ports, the plates
    down = lambda ps, x, y_: X.put(ps, (x, y_, z0 + .0005), (0, 0, -1), (1, 0, 0))      # noqa: E731
    out += down([X.slab("SWIVEL", "dark", X.circle(0, 0, .205 * k, 28), X.K.FLAT, 0, .0015, 0), X.slab("UNDERCARRIAGE", "undergrey", X.circle(0, 0, .225 * k, 28), X.K.FLAT, 0, .010 * k, .002, seg=1, holes=[X.circle(0, 0, .200 * k, 28)])], cx, 0)
    out.append(X.revolve("SWIVEL", "blackpaint", [(0, z0 - .052 * k), (.070 * k, z0 - .052 * k), (.082 * k, z0 - .042 * k), (.082 * k, z0 - .018 * k), (.125 * k, z0 - .014 * k), (.125 * k, z0 + .01), (0, z0 + .01)], 24, "z").moved(t=(cx, 0, 0)))
    for i in range(6):
        t = i * math.pi / 3 + .5
        out += X.screw((cx + .108 * k * math.cos(t), .108 * k * math.sin(t), z0 - .014 * k), (0, 0, -1), .013 * k, "zinc", washer=False)
    for d in BOTH:
        out += down(X.cover_plate(.30 * k, .34 * k, .008 * k, .03 * k, "undergrey", (3, 3), .016), cx + d * .40 * k, 0)
    del L, r, y, yi
    return out


def legs(cx, k, z0, z1, yi, R) -> list:
    """The four welded legs: from above a wide X whose crotches are round, their backs falling towards the frames."""
    n = pick(12, 6, 2)
    foot0, foot1 = .60 * k, 1.12 * k                                  # where a leg meets the frame, from the ring's middle
    q = [(foot1, yi), (foot0, yi), (.30 * k, .56 * k), (-.30 * k, .56 * k), (-foot0, yi), (-foot1, yi), (-.62 * k, .30 * k), (-.62 * k, -.30 * k), (-foot1, -yi), (-foot0, -yi), (-.30 * k, -.56 * k), (.30 * k, -.56 * k), (foot0, -yi), (foot1, -yi), (.62 * k, -.30 * k), (.62 * k, .30 * k)]
    rr = [0, 0, .28 * k, .28 * k, 0, 0, .34 * k, .34 * k, 0, 0, .28 * k, .28 * k, 0, 0, .34 * k, .34 * k]
    o = rounded(q, rr, n) + [cx, 0]
    # its section across: flat under the ring, down to the frames
    s = rounded([(-yi, .50 * k), (-.66 * k, z0), (.66 * k, z0), (yi, .50 * k), (yi, .672 * k), (.64 * k, z1), (-.64 * k, z1), (-yi, .672 * k)], [0, .15 * k, .15 * k, 0, 0, .16 * k, .16 * k, 0], n)
    M = X.prism(X.cross(o), TOP, 0, 2) ^ X.prism(X.cross(s), FRONT, cx - 3, cx + 3)
    out = [solid("UNDERCARRIAGE", "undergrey", M, 30)]
    if X.K.close():
        for sx in BOTH:                                               # an eye to lash it down at the front and the rear, the cover plate below
            out.append(X.slab("TOW EYE", "undergrey", rounded([(cx + sx * .50 * k, -.10 * k), (cx + sx * .76 * k, -.08 * k), (cx + sx * .76 * k, .08 * k), (cx + sx * .50 * k, .10 * k)], .05 * k, 6), TOP, z0 + .10 * k, z0 + .14 * k, .006, seg=1, holes=[X.circle(cx + sx * .69 * k, 0, .034 * k, 14)]))
    return out


MODULES = (
    Run("excavator_tracks", "Tracks", chain, weight=2, asks=("wheelbase", "width", "tyre_r", "tyre_w"), tracks=True, steers=("skid",), fields=(Field("belt", "Shoes", (Option("steel", "Steel", 4), Option("rubber", "Rubber", 1))),)),
    Shape("excavator_base", "Under the ring", base, asks=("wheelbase", "width", "tyre_r", "tyre_w", "ring")))
