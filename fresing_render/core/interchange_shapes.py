"""The interchange's shapes (tasks 0629e, 0629f): each a function that plans its roads on an ``interchange_layout.Layout``. No
Blender.

``SHAPES`` = {id: name}, ``ABOUT`` = {id: when it is used}, ``SHAPE`` = {id: function}, ``SIDE_ROAD`` = the shapes whose second
road is an ordinary road, ``ALONE`` = those without one. In the driving frame (right-hand traffic) the ways are 0 east, 1 north,
2 west, 3 south; a shape says what happens on one or two of them and is turned round for the others.

Where the shapes come from: DMRB CD 122 appendix A (diamond, half cloverleaf, two-bridge roundabout, 4-level, 'cyclic' = the
turbine), the German names Kleeblatt, Windmühle, Trompete, Dreieck; real ones to look at: ``tasks/0629f_ok/README.md``."""

from __future__ import annotations

import math

import numpy as np

from . import interchange_layout as Y
from . import interchange_rules as Q
from . import road_course as K
from . import road_decks as D
from . import terrain as T

SHAPES = {"diamond": "Diamond", "trumpet": "Trumpet", "cloverleaf": "Cloverleaf", "half_across": "Half cloverleaf, across",
          "half_beside": "Half cloverleaf, beside", "flyovers": "Cloverleaf with two flyovers", "turbine": "Turbine",
          "stack": "Stack on four levels", "y": "Three-way with direct slip roads", "lights": "Diamond with traffic lights",
          "round": "Large roundabout with two bridges", "one_side": "Slip roads on one side", "service": "Service area"}
ABOUT = {"diamond": "an ordinary road over a motorway, with a roundabout on each side",
         "trumpet": "a road that ends on a motorway",
         "cloverleaf": "two motorways that cross",
         "half_across": "an ordinary road over a motorway, with loops in two opposite corners",
         "half_beside": "an ordinary road over a motorway, all slip roads on one side of it: beside a river or a railway",
         "flyovers": "two motorways that cross, with a bridge instead of a loop for the two busiest left turns",
         "turbine": "two motorways that cross, left turns round the middle on two levels",
         "stack": "two motorways that cross where there is little room: four levels, no loops",
         "y": "a motorway that ends on another one, every slip road direct",
         "lights": "an ordinary road over a motorway where there is little room: traffic lights instead of roundabouts",
         "round": "an ordinary road and a motorway, joined by one large roundabout over or under the motorway",
         "one_side": "an ordinary road over a motorway, slip roads for one direction only",
         "service": "a car park beside the motorway, with its own exit and entry"}
SIDE_ROAD = ("diamond", "half_across", "half_beside", "lights", "round", "one_side")
ALONE = ("service",)
THREE = ("trumpet", "y")                         # the second road ends there


# ---- an ordinary road over (or under) the motorway -------------------------------------------------------------------------

def _side_road(lay, v: float, rings) -> None:
    """The motorway and the side road, with its roundabouts or crossings ``v`` m from the motorway's middle."""
    far = v / lay.sin
    top = far + 50.0
    h1, f1 = lay.hill(1, top, 0.05)
    h0, f0 = lay.hill(0, 40.0 + SIDE / lay.sin)
    side = max(f1, top) + 10.0
    lay.through(h0, feet=(f0, 0.0))
    lay.main("Side road", -side, side, 1, h1, lay.iv.half2, "road")
    lay.port("south", *lay.frame(1, -side, 0.0)[:2], *(-Y.d(lay.H[1])), False)
    lay.port("north", *lay.frame(1, side, 0.0)[:2], *Y.d(lay.H[1]), False)
    for q in rings:
        lay.ring(*lay.frame(q, *_spot(lay, v))[:2], float(h1(np.array([far]))[0]))


SIDE = 5.0


def _spot(lay, v):
    """Where the side road is ``v`` m to the right of the motorway's middle, seen driving either way on the motorway."""
    return -v / math.tan(lay.angle), -v


def _side_inner(lay, rings) -> None:
    N = lay.N
    ends = [tuple(float(x) for x in N.xy[k]) for k in (0, -1)]
    mid = [lay.rings[i] for i in range(len(rings))]
    lay.road("Side road", None, [ends[0], *mid, ends[1]], 2 * lay.iv.half2, 2, (N.s / N.line.length, N.h))


def _slip_inner(lay, st, i, ring) -> None:
    pts = [tuple(float(x) for x in st.xy[0]), tuple(float(x) for x in st.xy[-1])]
    pts[i] = lay.rings[ring]
    lay.road(st.name, st.line, pts, 2 * D.SLIP, 1, (st.s / st.line.length, st.h))


def _ring(lay, c: float) -> float:
    """A roundabout's radius: larger where its arms come in at a slant."""
    return round(max(Y.RR, (c + 1.2 * (lay.iv.half2 - Y.SIDE_HALF)) / math.tan(0.5 * min(lay.angle, math.pi - lay.angle))), 1)


def _to_side(lay, q, v, R0, R1, last, i, keep) -> list:
    """The exit and the entry of the way ``q`` that meet the side road on a line beside the motorway, ``v`` m out."""
    te, la, lb, tb = lay.lengths
    for A in (0.30, 0.25, 0.20, 0.15, 0.10):
        try:
            got = K.connect([None, K.bend(-A, R0, 70.0), None, K.bend(A, R1, 60.0), K.straight(last)], (3000.0, -v + lay.aux[0]))
            break
        except ValueError:
            got = None
    if got is None:
        raise Y.NoRoom("it is too small for its slip roads")
    reach = 3000.0 - got[0][0]                               # from the bend's start to the side road's middle
    x, _y = _spot(lay, v)
    lay.span(q, x - reach - te - la, x + reach + lb + tb)
    return [Y.Way(f"Exit {i}", lay.frame(q, x - reach - te - la, -lay.aux[0]), K.straight(te + la) + got[1:],
                  dict(exit=0, keep1=keep)),
            Y.Way(f"Entry {i}", lay.frame(q, x, -v), K.back(got[1:]) + K.straight(lb + tb), dict(entry=0, keep0=keep))]


def _diamond(lay, rings=(0, 2), v=Y.YR, last=75.0, keep=62.0) -> None:
    v = v * lay.k + lay.aux[0] - Y.AUX
    lay.rr = _ring(lay, 13.0) if lay.kind == "roundabout" else Y.RR
    ways = [w for q in rings for w in _to_side(lay, q, v, 400.0 * lay.k, 300.0 * lay.k, last, 1 + q // 2, keep)]
    _side_road(lay, v, rings)
    for n, w in enumerate(ways):
        w.set.update(h1=lay.ring_h[n // 2], h0=lay.ring_h[n // 2])
        _slip_inner(lay, lay.slip(w), 1 - n % 2, n // 2)
    _side_inner(lay, rings)


def _lights(lay) -> None:
    lay.kind = "crossing"
    _diamond(lay, v=60.0, last=50.0, keep=42.0)


def _one_side(lay) -> None:
    _diamond(lay, rings=(0,))


def _half(lay, across: bool) -> None:
    """Half a cloverleaf: on two sides a loop, inside a direct slip road, both to one roundabout over a short road that carries
    both ways. ``across``: the quarters lie opposite each other, else on the same side of the side road."""
    te, la, lb, tb = lay.lengths
    loop = K.bend(-math.pi, Q.R_LOOP * lay.k, 45.0)
    _x, by, _h = K.place(loop)
    v = lay.aux[0] + abs(by) + D.SLIP                        # the side road's roundabout: a loop's width out
    x, _y = _spot(lay, v)
    lean = max(0.0, x if across else abs(x))
    lay.rr = _ring(lay, 14.8)
    go = 62.0 + lean                                         # from the roundabout to the loop: clear of the side road's bank
    out = go + max(-min(K.place(Y.cut(loop, 0.0, f * sum(p[0] for p in loop)))[0] for f in np.linspace(0, 1, 9)), 0.0) + Q.R_LOOP * lay.k + 34.0
    A = 0.6
    free = [K.bend(-A, 260.0 * lay.k, 70.0), None, K.bend(A, 200.0 * lay.k, 60.0), K.straight(out)]
    got = K.connect([None, *free], (3000.0, -v - D.SLIP + lay.aux[0]))
    reach = 3000.0 - got[0][0]
    ways = []
    for i, q in enumerate((0, 2)):
        if across or i == 0:                                 # the exit direct, the entry round the loop and under the bridge
            ex = Y.Way(f"Exit {i + 1}", lay.frame(q, x - reach - te - la, -lay.aux[0]), K.straight(te + la) + got[1:], dict(exit=0))
            # (from the roundabout back along the exit, then round)
            en = Y.Way(f"Entry {i + 1}", lay.frame(q, x, -v + D.SLIP, math.pi), K.straight(go) + loop + K.straight(lb + tb), dict(entry=0))
            x1 = x - go - K.place(loop)[0]
            lay.span(q, x - reach - te - la, x1 + lb + tb)
        else:                                                # the exit round the loop past the bridge, the entry direct
            x1 = x + go + K.place(loop)[0]
            ex = Y.Way(f"Exit {i + 1}", lay.frame(q, x1 - te - la, -lay.aux[0]), K.straight(te + la) + K.back(loop) + K.straight(go), dict(exit=0))
            en = Y.Way(f"Entry {i + 1}", lay.frame(q, x, -v - D.SLIP), K.back(got[1:]) + K.straight(lb + tb), dict(entry=0))
            lay.span(q, x1 - te - la, x + reach + lb + tb)
        ways += [ex, en]
    _side_road(lay, v, (0, 2))
    for n, w in enumerate(ways):
        i = n // 2
        w.set.update(h0=lay.ring_h[i], h1=lay.ring_h[i], keep0=go + 4.0, keep1=go + 4.0, pair=True)      # (level as far as the two lie side by side)
        st = lay.slip(w)
        st.marks["open_left"] = [(st.line.length - go - 4.0, st.line.length)] if n % 2 == 0 else [(0.0, go + 4.0)]
        if n % 2:
            ex, en = lay.slips[-2], st
            q = (0, 2)[i]
            a = lay.frame(q, *_spot(lay, v), math.pi if across or i == 0 else 0.0)
            ln = lay.course(K.straight(60.0), a)
            name = f"Slip roads {i + 1}"
            lay.road(name, ln, [lay.rings[i], tuple(float(z) for z in ln.xy[-1])], 4 * D.SLIP, 2, ([0.0, 1.0], [lay.ring_h[i]] * 2))
            lay.onto[name] = [(en, lambda s: s), (ex, lambda s, n=ex.line.length: n - s)]
    _side_inner(lay, (0, 2))


def _round(lay) -> None:
    """One large roundabout with the motorway through its middle, on two bridges."""
    te, la, lb, tb = lay.lengths
    W, r, tap = 4.3, 28.0, 18.0                              # half the ring, the bends of its mouths, their tapers
    A = 0.13
    for Rr in np.arange(72.0, 150.0, 4.0):                   # as small as its mouths fit between the bridges
        Ro = Rr * max(lay.k, 0.8) + W + D.SLIP               # (the middle of a slip road beside the ring)
        w = math.asin((r + D.SLIP) / (Ro + r))
        th = (lay.half[0] + 3.0 + 2.0 * (lay.up - lay.depth)) / (Ro - D.SLIP)
        t = tap / Ro
        lean = abs(0.5 * math.pi - lay.angle)
        if th < 0.9 and 0.5 * math.pi - lean - w - 2 * t - 0.06 > math.asin(th) + 0.02:
            break
    else:
        raise Y.NoRoom("the roads cross too much along each other")
    Rr = Ro - W - D.SLIP
    h0, f0 = lay.hill(0, Rr + 40.0)
    z = lay.level[1]
    split = Ro + r + 26.0                                    # here an arm's two ways come together
    ways = []
    for i, q in enumerate((0, 2)):
        s = lay.H[q] + (-math.pi + lay.angle)                # (the side road on the right of this way)
        a = (s - lay.H[q]) % (2 * math.pi) - 2 * math.pi     # its place on the ring seen from here, -180° … 0
        for name, away in (("Exit", -(w + 2 * t + 0.06)), ("Entry", w + 2 * t + 0.06)):
            f = a + away                                     # where the slip road touches the ring
            p = Ro * Y.d(f)
            hd = f + 0.5 * math.pi                           # the ring's own direction there
            ring = [(tap, 1.0 / Ro, 1.0 / Ro)]
            if name == "Exit":
                back = -((-hd) % (2 * math.pi))              # (turned right all the way: -A, then the rest)
                if back < -math.pi:
                    back += 2 * math.pi
                got = _mouth(lay, p, back, A, r)
                x0 = got[0]
                pieces = K.straight(te + la) + got[1] + ring
                ways.append(Y.Way(f"Exit {i + 1}", lay.frame(q, x0 - te - la, -lay.aux[0]), pieces,
                                  dict(exit=0, entry=None, to=f, tapers=(te, la, 0.0, tap))))
                lay.span(q, x0 - te - la)
            else:
                m = (-p[0], p[1])                            # the same mirrored, driven the other way
                got = _mouth(lay, np.array(m), -hd, A, r)
                x0 = -got[0]
                pieces = ring + K.back(got[1]) + K.straight(lb + tb)
                f0_ = f - t
                p0 = Ro * Y.d(f0_)
                ways.append(Y.Way(f"Entry {i + 1}", lay.frame(q, p0[0], p0[1], f0_ + 0.5 * math.pi), pieces,
                                  dict(exit=None, entry=0, to=f, tapers=(tap, 0.0, lb, tb))))
                lay.span(q, x0 + lb + tb)
    lay.through(h0, feet=(f0, 0.0))
    M = lay.mains[0]
    for i, a in enumerate((lay.H[3], lay.H[1])):             # the ring's halves meet where the side road comes in
        u, v = Rr * Y.d(a)
        ln = lay.course([(math.pi * Rr, 1.0 / Rr, 1.0 / Rr)], (u, v, a + 0.5 * math.pi))
        st = D.Strip(f"Ring {i + 1}", ln, z, W, W, "ring", lay.hand)
        st.depth, st.base = lay.depth, W
        lay.mains.append(st)
    lay.M = M
    for n, wy in enumerate(ways):                            # Exit 1 (right half's south … ) on the ring's half it touches
        half = "Ring 2" if n in (0, 3) else "Ring 1"
        wy.set["entry" if n % 2 == 0 else "exit"] = half
        lay.slip(wy)
    foot = 1.5 * abs(z) / 0.05
    for i, q in enumerate((3, 1)):                           # the side road's two arms
        a = lay.H[q]
        end = split + 40.0 + foot + 20.0
        half = lay.iv.half2
        ln = lay.course(K.straight(end - split), (*(split * Y.d(a)), a))
        x = ln.s
        st = D.Strip(("Side road south", "Side road north")[i], ln, z * Y._smooth(40.0 + foot, 40.0, x),
                     half + (2 * D.SLIP - half) * T.smoothstep(60.0, 0.0, x), half + (2 * D.SLIP - half) * T.smoothstep(60.0, 0.0, x),
                     "road", lay.hand, ends=(False, True))
        st.depth, st.base = lay.depth, half
        lay.mains.append(st)
        lay.port(("south", "north")[i], *(end * Y.d(a)), *Y.d(a), False)
        mouth = [(tap, 1.0 / Ro, 1.0 / Ro)] + K.bend(-(0.5 * math.pi - w), r, 0.0)
        f = a - w - t
        p = Ro * Y.d(f)
        x1 = float(np.array(K.place(mouth, p[0], p[1], f + 0.5 * math.pi)[:2]) @ Y.d(a))
        go = mouth + K.straight(split - x1)
        one, two = ("Ring 2", "Ring 1") if i == 0 else ("Ring 1", "Ring 2")
        out = Y.Way(f"Off the ring {i + 1}", (p[0], p[1], f + 0.5 * math.pi), go,
                    dict(exit=one, h1=z, keep1=20.0, tapers=(tap, 0.0, 0.0, 0.0), slim=True))
        f = a + w
        s0 = split * Y.d(a) - D.SLIP * Y.right(a)
        into = Y.Way(f"On to the ring {i + 1}", (s0[0], s0[1], a + math.pi), K.back(go),
                     dict(entry=two, h0=z, keep0=20.0, tapers=(0.0, 0.0, 0.0, tap), slim=True))
        for wy in (out, into):
            q_ = lay.slip(wy)
            q_.marks["open_left"] = [(q_.line.length - 12.0, q_.line.length)] if wy is out else [(0.0, 12.0)]
    lay.short = tuple(s.name for s in lay.slips)


def _mouth(lay, p, back, A, r) -> tuple:
    """From the lane beside the motorway to the point ``p`` in the direction ``back`` (< 0), right bends only:
    (where the first bend starts, the pieces)."""
    for a in (A, 0.10, 0.075, 0.05, 0.035):
        try:
            got = K.connect([None, K.bend(-a, 300.0, 40.0), None, K.bend(back + a, r, 0.0)],
                            (Y.FAR + float(p[0]), float(p[1]) + lay.aux[0]))
        except ValueError:
            continue
        return got[0][0] - Y.FAR, got[1:]
    raise Y.NoRoom("the roads cross too much along each other")


def _service(lay) -> None:
    """A car park beside the motorway: an exit, a wide place with bays, an entry."""
    te, la, lb, tb = lay.lengths
    off, long, half = 48.0, 150.0 * lay.k, 17.0              # m from the slip road's line beside the motorway; the car park
    A = 0.28
    try:
        got = K.connect([None, K.bend(-A, 300.0, 60.0), None, K.bend(A, 120.0, 50.0), K.straight(20.0)], (3000.0, -off))
    except ValueError:
        raise Y.NoRoom("it is too small for its slip roads") from None
    reach = 3000.0 - got[0][0]
    x = 0.5 * long
    lay.span(0, -x - reach - te - la, x + reach + lb + tb)
    lay.through(lambda s: np.zeros(np.shape(s)), feet=(0.0, 0.0))
    v = -lay.aux[0] - off
    lay.slip(Y.Way("Exit 1", lay.frame(0, -x - reach - te - la, -lay.aux[0]), K.straight(te + la) + got[1:], dict(exit=0)))
    ln = lay.course(K.straight(long), lay.frame(0, -x, v))
    s = ln.s
    wide = D.SLIP + (half - D.SLIP) * T.smoothstep(2.0, 26.0, np.minimum(s, long - s))
    st = D.Strip("Car park", ln, 0.0, wide, wide, "park", lay.hand)
    st.depth, st.base, st.on = lay.depth, half, (None, None)
    lay.slips.append(st)
    lay.slip(Y.Way("Entry 1", lay.frame(0, x, v), K.back(got[1:]) + K.straight(lb + tb), dict(entry=0)))
    lines = []
    for a in np.arange(30.0, long - 30.0 + 1e-6, 2.5):       # cars, square to the lane; lorries at a slant on the other side
        lines.append([(a, half - 5.6), (a + 0.12, half - 5.6), (a + 0.12, half - 0.6), (a, half - 0.6)])
    for a in np.arange(34.0, long - 44.0 + 1e-6, 5.0):
        lines.append([(a, -half + 0.6), (a + 0.18, -half + 0.6), (a + 12.18, -half + 12.6), (a + 12.0, -half + 12.6)])
    lay.paint.append((st, np.array(lines)))


# ---- a motorway that ends on another one ------------------------------------------------------------------------------------

def _narrow(lay, x, a, b, x0=70.0, x1=190.0):
    return a + (b - a) * T.smoothstep(x0, x1, x)


def _end(lay, top) -> None:
    """Where the motorway that ends goes on."""
    u, v, h = K.place([(1e-6, 0.0, 0.0), *lay.away()], *lay.frame(1, top, 0.0))
    lay.port("north", u, v, *Y.d(h))


def _trumpet(lay) -> None:
    te, la, lb, tb = lay.lengths
    side = Q.LANES[80]
    M, N = lay.aux
    x1 = 0.8 + D.SLIP
    dh = D.half_deck(M + lay.wr + D.VERGE, lay.sin, x1 + lay.wr, lay.up - lay.depth + D.DECK)
    B = K.bend(-(math.pi + lay.angle), Q.R_LOOP * lay.k, Y.EASE)
    go, end = lay.turn(3, 0, B, a0=x1)                       # the loop leaves the bridge and comes in beside the motorway
    if go < dh:
        dh = max(go - 1.0, dh * 0.8)
    if go < dh - 0.5:
        raise Y.NoRoom("the roads cross too much along each other")
    # round the loop, over the bridge
    A = 0.6
    last = K.straight(max(go - dh + 0.5 * Y.EASE - 25.0, 0.5))
    out = [K.bend(-A, 300.0, 70.0), None, K.bend(lay.angle + A, max(100.0 * lay.k, 100.0), 50.0), last]
    p = lay.frame(1, -dh, -x1)
    try:
        got = K.connect([None, *out], (Y.FAR + p[0], p[1] + M))
    except ValueError:
        raise Y.NoRoom("the roads cross too much along each other") from None
    r0 = got[0][0] - Y.FAR
    lay.span(0, r0 - te - la, end + lb + tb)
    t1 = lay.ramp("Right turn 1", 2, 1, K.bend(-(math.pi - lay.angle), 200.0 * lay.k, 60.0), (te, la, side[2], side[3]))
    t2 = lay.ramp("Right turn 2", 3, 2, K.bend(-lay.angle, 200.0 * lay.k, 60.0), (side[0], side[1], lb, tb))
    h1, f1 = lay.hill(1, Y.LEVEL)
    h0, f0 = lay.hill(0, 60.0 / lay.sin)
    top = max(max(lay.reach[1]) + Y.PAST, f1 + 10.0)
    lay.through(h0, feet=(f0, 0.0))
    x = np.arange(60.0, 205.0, 5.0)
    st = lay.main("Motorway that ends", -dh, top, 1, h1, lambda x: _narrow(lay, x, x1 + lay.wr, lay.half[1]), ends=(False, True),
                  reserve=(x + dh, _narrow(lay, x, 0.8, D.RES)), lanes=(x + dh, T.smoothstep(70.0, 190.0, x)), tail=lay.away())
    _end(lay, top)
    z = float(st.h[0])
    lay.slip(Y.Way("Loop", lay.frame(3, dh, -x1), K.straight(max(go - dh, 0.0) + 1e-6) + B + K.straight(lb + tb),
                   dict(entry=0, h0=z, keep0=95.0, shoulder=True)))         # (level while the two lie side by side)
    lay.slip(Y.Way("Round the loop", lay.frame(0, r0 - te - la, -M), K.straight(te + la) + got[1:], dict(exit=0, h1=z, keep1=95.0, shoulder=True)))
    lay.slip(t1)
    lay.slip(t2)


def _y(lay) -> None:
    """Every slip road direct: the two left turns cross each other and the motorway on three levels, then the motorway that
    ends splits into them."""
    R2 = _link(lay)
    te, la, lb, tb = lay.lengths
    M, N, x1 = lay.aux[0], lay.aux[1], 0.8 + D.SLIP
    lay.aux = (M, x1)
    lefts = []
    for i, q in enumerate((0, 3)):                           # their arcs meet on the line of the road that ends, south of it
        turn = lay.psi(q)
        head = lay.H[q] + 0.5 * turn
        c = np.array(lay.frame(1, -60.0 / lay.sin, 0.0)[:2]) - R2 * Y.right(head)
        first, a = Y.aside(float(-Y.right(lay.H[q]) @ c), lay.aux[q % 2], R2, math.pi - turn)
        last, b = Y.aside(float(-Y.right(lay.H[(q + 1) % 4]) @ c), lay.aux[(q + 1) % 2], R2, math.pi - turn)
        w = lay.ramp(f"Left turn {i + 1}", q, q + 1, first + K.bend(a + turn + b, R2, min(60.0, 0.3 * R2)) + last,
                     (0.0, 1.0, lb, tb) if i else (te, la, 1.0, 0.0))
        lefts.append(w)
        w.ends = sum(p[0] for p in first), sum(p[0] for p in last)
    split = max(lefts[0].nose[1], -lefts[1].nose[0]) + 1.0
    lay.reach[1].clear()
    a, b = lefts
    more = split - a.nose[1] - 1.0
    a.pieces = a.pieces + K.straight(more + 1e-6)
    a.fork = (0.0, a.length - more - 1.0 - a.ends[1])
    more = split + b.nose[0] - 1.0
    b.pieces = K.straight(more + 1e-6) + b.pieces
    b.start = lay.frame(3, -split, -x1)
    b.fork = (more + 1.0 + b.ends[0], 0.0)
    # (a slip road is as wide here as it will be on the motorway that ends)
    a.set.update(entry=None, tapers=(te, la, 0.0, 0.0), keep1=90.0, shoulder=True)
    b.set.update(exit=None, tapers=(0.0, 0.0, lb, tb), keep0=90.0, shoulder=True)
    rights = [lay.fork("Right turn 1", 2, a, R2), lay.fork("Right turn 2", b, 2, R2)]
    lay.aux = (M, N)
    order = {"Motorway": 0, "Left turn 2": 1, "Left turn 1": 2}
    lay.rel = lambda p, q, fa, fb: int(np.sign(order.get(p.name, 0) - order.get(q.name, 0)))
    h0, f0 = lay.hill(0, 80.0 / lay.sin)
    lay.through(h0, feet=(f0, 0.0))
    top = split + 230.0
    x = np.arange(0.0, 175.0, 5.0)
    st = lay.main("Motorway that ends", split, top, 1, lambda x: np.zeros(np.shape(x)),
                  lambda x: _narrow(lay, x - split, x1 + lay.wr, lay.half[1], 40.0, 160.0), ends=(False, True),
                  reserve=(x, _narrow(lay, x, 0.8, D.RES, 40.0, 160.0)), lanes=(x, T.smoothstep(40.0, 160.0, x)), tail=lay.away())
    lay.N = st
    _end(lay, top)
    for w in (b, a, *rights):
        lay.slip(w)


def _link(lay) -> float:
    """The radius of a road from motorway to motorway."""
    return Q.radius(Q.LINK[lay.iv.speed]) * lay.k


# ---- two motorways that cross ------------------------------------------------------------------------------------------------

def _cloverleaf(lay) -> None:
    te, la, lb, tb = lay.lengths
    B = {}
    for q in range(4):                                       # from the crossing round the loop to the crossing
        b = K.bend(-(2 * math.pi - lay.psi(q)), Q.R_LOOP * lay.k, Y.EASE)
        x0, y1 = lay.turn(q, q + 1, b)
        if min(x0, -y1) < 15.0:
            raise Y.NoRoom("the roads cross too much along each other for loops of this size")
        B[q] = K.straight(x0) + b + K.straight(-y1)
    ways = []
    for q in range(4):
        p = np.array([K.place(Y.cut(B[q], 0.0, f * sum(v[0] for v in B[q])), 0.0, -lay.aux[q % 2]) for f in np.linspace(0, 1, 60)])
        ways.append((q, float(np.hypot(p[:, 0], p[:, 1]).max())))
    rights = [_right(lay, q, ways[(q + 3) % 4][1] + lay.wl + lay.wr + 14.0) for q in range(4)]     # (outside the loop of that quarter)
    h0, f0 = lay.hill(0, Y.LEVEL / lay.sin)
    h1, f1 = lay.hill(1, Y.LEVEL / lay.sin)
    lay.through(h0, h1, feet=(f0, f1))
    for q in range(4):
        n = sum(p[0] for p in B[q])
        go = (B[q][0][0], B[q][-1][0])
        lay.slip(Y.Way(f"Loop {q + 1}", lay.frame(q, 0.0, -lay.aux[q % 2]), B[q],
                       dict(exit=q % 2, entry=(q + 1) % 2, weave=go, n=n)))
        lay.slip(rights[q])


def _right(lay, q: int, clear: float, R_: float = 200.0) -> Y.Way:
    """A right turn with its own lanes that passes ``clear`` m or more from the crossing."""
    turn = lay.psi(q + 3)
    R_ = R_ * lay.k

    def make(mid):
        return K.bend(-0.5 * turn, R_, 60.0) + K.straight(mid) + K.bend(-0.5 * turn, R_, 60.0)

    def off(mid):
        b = make(mid)
        x0, _y = lay.turn(q, q + 3, b)
        x, y, _h = K.place(Y.cut(b, 0.0, 0.5 * sum(p[0] for p in b)), x0, -lay.aux[q % 2])
        return math.hypot(x, y)
    a, b = off(100.0), off(200.0)
    mid = 100.0 + (clear - a) * 100.0 / (b - a)
    return lay.ramp(f"Right turn {q + 1}", q, q + 3, make(max(mid, 10.0)))


def _even(lay, q: int) -> bool:
    """Does the left turn ``q`` go from the lower motorway up to the upper one?"""
    return (q % 2 == 0) == (lay.iv.top == "second")


def _lefts(lay, ways, name, c) -> dict:
    """{way: a left turn that passes ``-c`` m inside the crossing}: each with the tightest arc its speed allows that comes
    round, times ``lay.k``."""
    out = {}
    for n, q in enumerate(ways):
        for R2 in _link(lay) / lay.k + np.arange(0.0, 600.0, 10.0):
            reach = [list(v) for v in lay.reach]
            try:
                lay.left(name, q, R2, c)
                lay.reach = tuple([list(v) for v in reach])
                out[q] = lay.left(f"{name} {1 + n}", q, R2 * lay.k, c)
                out[q].R = R2 * lay.k
                break
            except Y.NoRoom:
                lay.reach = tuple(reach)
        else:
            raise Y.NoRoom("the roads cross too much along each other")
    return out


def _stack(lay) -> None:
    lefts = [*_lefts(lay, range(4), "Left turn", -40.0).values()]
    rights = [lay.fork(f"Right turn {q + 1}", lefts[q], lefts[(q + 2) % 4], lefts[q].R) for q in range(4)]
    rank = {"Motorway": 0, "Second motorway": 1} if lay.iv.top == "second" else {"Motorway": 1, "Second motorway": 0}
    rank.update({w.name: 2 if _even(lay, q) else 3 for q, w in enumerate(lefts)})
    lay.rel = lambda a, b, fa, fb: int(np.sign(rank.get(a.name, 0) - rank.get(b.name, 0)))
    h0, f0 = lay.hill(0, Y.LEVEL / lay.sin)
    h1, f1 = lay.hill(1, Y.LEVEL / lay.sin)
    lay.through(h0, h1, feet=(f0, f1))
    for q in sorted(range(4), key=lambda q: rank[lefts[q].name]):
        lay.slip(lefts[q])
    for w in rights:
        lay.slip(w)


def _turbine(lay) -> None:
    R2 = max(_link(lay), 150.0 * lay.k)
    lay.more = 150.0
    gap = lay.wl + lay.wr + 2 * D.VERGE + 6.0                   # m between two left turns that run beside each other
    lefts = [lay.left(f"Left turn {q + 1}", q, R2, R2, gap) for q in range(4)]
    rights = [lay.fork(f"Right turn {q + 1}", lefts[q], lefts[(q + 2) % 4], 2.0 * R2, R2 + gap + 8.0) for q in range(4)]
    low = "Motorway" if lay.iv.top == "second" else "Second motorway"
    even = {w.name: _even(lay, q) for q, w in enumerate(lefts)}

    def rel(a, b, fa, fb):
        if b.name not in even:
            return 1 if b.name == low else -1 if b.kind == "dual" else 0
        if a.name not in even:
            return 0
        if even[a.name] != even[b.name]:
            return 1 if even[a.name] else -1
        return (1 if fa > fb else -1) * (1 if even[a.name] else -1)
    lay.rel = rel
    top = R2 / lay.sin + 40.0
    h0, f0 = lay.hill(0, top)
    h1, f1 = lay.hill(1, top)
    lay.through(h0, h1, feet=(f0, f1))
    for q in sorted(range(4), key=lambda q: not even[lefts[q].name]):
        lay.slip(lefts[q])
    for w in rights:
        lay.slip(w)


def _flyovers(lay) -> None:
    """The loops of two opposite corners give way to a bridge over both motorways, through the empty corners."""
    p = 0 if lay.angle > math.radians(75.0) else 1           # (the flyovers take the wide corners)
    fly = _lefts(lay, (p, p + 2), "Flyover", -78.0 - lay.half[1])
    loops = {q: lay.ramp(f"Loop {1 + n}", q, q + 1, K.bend(-(2 * math.pi - lay.psi(q)), Q.R_LOOP * lay.iv.size, Y.EASE))
             for n, q in enumerate(((p + 1) % 4, (p + 3) % 4))}
    far = {}
    for q, w in loops.items():
        at = np.array([w.state(f * w.length)[:2] for f in np.linspace(0.25, 0.75, 60)])
        far[q] = float(np.hypot(at[:, 0], at[:, 1]).max())
    ways = {q: lay.fork(f"Right turn {q + 1}", fly[q], fly[(q + 2) % 4], fly[q].R, far[(q + 3) % 4] + lay.wl + lay.wr + 14.0)
            for q in (p, p + 2)}
    ways.update({q: _right(lay, q, 78.0 + lay.half[1] + lay.wl + lay.wr + 30.0, fly[p].R) for q in loops})
    lay.rel = lambda a, b, fa, fb: 1 if a.name.startswith("Fly") else -1 if b.name.startswith("Fly") else 0
    h0, f0 = lay.hill(0, Y.LEVEL / lay.sin)
    h1, f1 = lay.hill(1, Y.LEVEL / lay.sin)
    lay.through(h0, h1, feet=(f0, f1))
    for w in loops.values():
        w.set["beside"] = True                               # (its bridge is a strip of the motorway's own)
    for w in (*fly.values(), *loops.values(), *ways.values()):
        lay.slip(w)


SHAPE = {"diamond": _diamond, "trumpet": _trumpet, "cloverleaf": _cloverleaf, "half_across": lambda lay: _half(lay, True),
         "half_beside": lambda lay: _half(lay, False), "flyovers": _flyovers, "turbine": _turbine, "stack": _stack, "y": _y,
         "lights": _lights, "round": _round, "one_side": _one_side, "service": _service}
