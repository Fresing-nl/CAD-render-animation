"""The control cable of a scissor lift, from the chassis to the box on the end that slides out (task 0891d, round 2).

It is one way without a gap, whatever the number of crosses: clipped to one arm of every pair, a loop round every joint, into a box under the platform's fixed
floor, up through that floor and – in a loop that rolls between the two floors – to the end that slides out, there up to the driver's box.
The arms are pinned to the platform at the **front**, so the cable must come up at the front. With an even number of pairs it does by itself; with an odd one it
changes from the inner to the outer arms in the middle of the first pair: ``bar`` is the channel it runs in there, hung on the pins of the outer arm.

Heights and places here: 0 = the middle of the platform's front edge at its fixed floor. ``S`` = how far the end slides out, ``TAIL`` = what of it stays behind.
"""
from __future__ import annotations

import math

import numpy as np

from ._kit import Line, Shape
from ._lift import K, SIDE, TOP, bent, bolt, circle, drawn, few, rbox, rounded, slab, tube
from ._people import revolve

OIL = .007                                                             # the radius of the hose to the cylinders
OFF_OUT, OFF_IN, CLIP, END, MID = .006, .014, .10, .24, .055                      # off the outer / inner arms' faces; before a joint; before the pivot at the platform
TAIL, KEEP = .16, .25                                                  # metres of the sliding floor that stay over the fixed one; of its side sheets behind that
LEAD, BEND, ZC, XG = .0055, .055, .0125, -.140                         # the lead between the floors: radius, its bend, its height, where it comes up through the floor
XF, X0 = XG + .045, -.085                                              # where the loop begins on the fixed floor; the middle of its bend with the end pushed in
BOX = -.187                                                            # where the cable goes into the box under the floor


# --------------------------------------------------------------------------------------------- where it runs
def thick(t) -> float:
    """The cable's radius on an arm of ``t`` across."""
    return .011 if t > .07 else .0085


def under(h, t) -> float:
    """How far under the arm's middle it runs: just below the tubes between the arms."""
    return -round((.27 * h if h < .12 else .032) + thick(t) + .002, 4)


def lane(yo, t) -> float:
    """Its line outside the outer arms."""
    return round(yo + t / 2 + thick(t) + OFF_OUT, 4)


def inside(room, t) -> float:
    """Its line on the inner arms' inner faces."""
    return round(room - thick(t) - OFF_IN, 4)


def on_bar(room, t) -> float:
    """Its line in the channel of the first pair."""
    return round(room - OFF_IN - 3 * thick(t) - .0092, 4)


def way(n, L, stop=0.0) -> list:
    """[(pair, "a" inner / "b" outer / "bar", from, to), …] in metres from the front pins: which arms carry it.
    ``stop`` = it does not go to the platform: it ends on the inner arm of pair ``n``, so far from the front pin (the oil, at the foot of a cylinder)."""
    out, k = [], 1
    if (n % 2 == 1) != bool(stop):
        out, k = [(1, "a", CLIP, round(.5 * L - .13, 4)), (1, "bar", round(.5 * L - MID, 4), CLIP)], 2
    up = True                                                          # an inner arm rises to the rear, an outer one to the front
    for j in range(k, n + 1):
        out.append((j, "a", CLIP, round(stop if stop and j == n else L - CLIP, 4)) if up else (j, "b", round(L - CLIP, 4), END if j == n else CLIP))
        up = not up
    return out


def leaves(g) -> tuple:
    """x, z of the bracket at which both hoses leave the chassis: close to the lowest pivot, so that the arm hardly pulls at them when it rises."""
    return round(g.xf + .020, 4), round(g.z0 - .5 * g.deep - .030, 4)


def lanes(yb) -> tuple:
    """The three lines between the floors: the still leg, the leg that moves, the lead back to the front."""
    a = round(yb - .085, 4)
    return a, round(a - 2 * BEND, 4), round(a - 2 * BEND - .10, 4)


def rolling(yb, S, s, n=13) -> list:
    """The loop between the floors with the end ``s`` out: its bend goes half as far, so it is always as long."""
    a, b, _c = lanes(yb)
    x, end = X0 + s / 2, clamp(S) + s
    arc = [(x + BEND * math.sin(t), (a + b) / 2 + BEND * math.cos(t), ZC) for t in np.linspace(0, math.pi, n)]
    return [(XF, a, ZC), ((XF + x) / 2, a, ZC), *arc, ((x + end) / 2, b, ZC), (end, b, ZC)]


def clamp(S) -> float:
    return round(-(S + TAIL) + .078, 4)


def loop_line(x1, zf, yb, S, side=1) -> Line:
    """The loop as a line of the rig: ``x1``, ``zf`` = the platform's front edge and floor with all joints at zero; ``side`` -1 = on the right."""
    def path(at, p):
        s = float(at("deck_out", (0, 0, 0), "platform")[0])
        return [(x1 + x, side * y, zf + z) for x, y, z in rolling(yb, S, s)]
    return Line("cable_deck", "Cable to the end that slides out", "platform", path, "hose", {"r": LEAD})


# --------------------------------------------------------------------------------------------- what is drawn of it
def clips(m, xs, y, z, r, off, name="CABLE CLIP"):
    m.add(few(p for x in xs for p in (rbox(name, "plastic", (.020, 2 * r + 2 * off - .004, 2 * r + .009), (x, y, z), .003, 1),)))


@drawn("arm", limits=(1500, 420, 24))
def bar(m, v):
    """The channel on the first pair's outer arm, drawn as that arm: 0 = its front pins, its middle at -``long`` / 2. It hangs on the inner ends of both pins and
    so turns with the arm. ``wide`` = half the way free between the inner arms, ``thick`` = an arm's width, ``r`` = the pins' radius."""
    L, r, y = v.long / 2, OIL if v.part else thick(v.thick), on_bar(v.wide, v.thick)
    yp = y + thick(v.thick) + .0022                                                 # the plate's inner face
    h = min(.020, .22 * v.high)
    if m.light:
        m.add(tube("CABLE", "hose", [(-CLIP, y, 0), (-L + MID, y, 0)], r, 4))
        return
    eye = v.r + .011
    o = [*K.arc(0, 0, eye, -60, 60, 15 if m.close else 7), *[(-.05, h), (-L + .05, h)], *K.arc(-L, 0, eye, 120, 240, 15 if m.close else 7), *[(-L + .05, -h), (-.05, -h)]]
    m.add(slab("CABLE BAR", "galv", o, SIDE, yp, yp + .004, 0))
    m.add(slab("CABLE BAR", "galv", [(-.11, -h), (-.11, -h + .002), (-L + .11, -h + .002), (-L + .11, -h)][::-1], SIDE, y - r - .002, yp + .001, 0))
    for x in (0.0, -L):
        m.add(tube("LINK PIN", "zinc", [(x, yp - .006, 0), (x, v.wide - .010, 0)], v.r * .72, 14 if m.close else 8), few(slab("BAR NUT", "dark", circle(x, 0, v.r * .72 + .004, 18), SIDE, yp - .0016, yp + .0005, 0)))
    m.add(tube("CABLE", "hose", [(-CLIP, y, 0), (-L + MID, y, 0)], r, 10 if m.close else 6))
    m.add(few(rbox("CABLE CLIP", "plastic", (.020, yp + .001 - (y - r - .003), 2 * r + .009), (x, (yp + .001 + y - r - .003) / 2, 0), .003, 1) for x in (-CLIP - .012, -.33 * L, -.66 * L, -L + .12)))


def valve(m, at, d, r, y):
    """At a cylinder's lower eye, on the right: the valve that lets it down, bolted to the seat – ``at`` = over the eye's pin, at the seat's face –, a pipe from it to the
    ring round the pin, ``d`` under the arm, through which the oil goes in whatever way the cylinder stands."""
    if m.light:
        return
    x, y0, z = at
    b = (x + .045, y0 + .0225, z)
    m.add(rbox("LOWERING VALVE", "alu", (.085, .044, .045), b, .003, 2 if m.close else 1), revolve("VALVE COIL", "black", [(0, .034), (.013, .034), (.016, .030), (.016, .002), (0, .002)], 18 if m.close else 9, "z").moved(t=(b[0] + .016, b[1], b[2] + .0225)),
          few([rbox("COIL PLUG", "greypaint", (.020, .016, .014), (b[0] + .016, b[1] + .018, b[2] + .040), .002, 1), bolt((b[0] - .026, b[1], b[2] + .0225), (0, 0, 1), .008), revolve("VALVE KNOB", "gasred", [(0, .016), (.007, .016), (.009, .012), (.006, .004), (.006, 0), (0, 0)], 14, "z").moved([[1, 0, 0], [0, 0, 1], [0, -1, 0]], (b[0] - .028, b[1] + .022, b[2] + .008))]))
    m.add(tube("HOSE END", "zinc", [(b[0] + .042, y0 + .0145 + .008, z), (b[0] + .072, y0 + .0145 + .008, z)], OIL + .003, 10 if m.close else 6))
    m.add(tube("OIL PIPE", "zinc", bent([(b[0] - .010, b[1] + .020, z - .006), (b[0] - .010, -y, z - .006), (x + r + .012, -y, -d)], .018, 4), .005, 8 if m.close else 5),
          revolve("OIL RING", "zinc", [(r + .0005, -.009), (r + .013, -.009), (r + .013, .009), (r + .0005, .009)], 20 if m.close else 10, "z", closed=True).moved([[1, 0, 0], [0, 0, 1], [0, -1, 0]], (x, -y, -d)))


def box_under(m, yb, web, rc):
    """On the fixed floor: the box the thick cable ends in, bolted under the edge of the floor, and the elbow over it."""
    if m.light:
        return
    a, _b, _c = lanes(yb)
    y0, y1 = yb - rc - .003, min(yb + .034, web - .002)
    zb = -.012 - .043
    m.add(rbox("CABLE BOX", "plastic", (.060, y1 - y0, .043), (BOX + .042, (y0 + y1) / 2, zb / 2 - .006), .004, 2 if m.close else 1),
          tube("CABLE GLAND", "black", [(BOX + .030, yb, -.066), (BOX + .030, yb, zb + .002)], rc + .0045, 12 if m.close else 6), few(bolt((BOX + x, y1 - .008, zb), (0, 0, -1), .006, washer=False) for x in (.022, .062)))
    elbow(m, yb)


def elbow(m, yb):
    """On the fixed floor: where the lead comes up through it and lies down as the loop's still leg, held by an arm from outside."""
    if m.light:
        return
    a, _b, _c = lanes(yb)
    m.add(rbox("CABLE ELBOW", "plastic", (.036, .046, .0185), (XG, yb - .002, .0098), .004, 2 if m.close else 1), few(bolt((XG + q, yb + .013, .0188), (0, 0, 1), .005, washer=False) for q in (-.010, .010)))
    line = bent([(XG, yb - .020, ZC), (XG, a, ZC), (XF, a, ZC)], .0445, 6 if m.close else 3)
    m.add(tube("CABLE", "hose", line, LEAD, 8 if m.close else 5))
    m.add(rbox("CABLE ARM", "zinc", (.016, .070, .003), (XF - .010, a + .024, .0205), .001, 0), rbox("CABLE ARM", "zinc", (.016, .012, .0205), (XF - .010, a + .053, .0102), .001, 0))


def tray_under(m, yb, S, zf, sheet, to):
    """Under the floor that slides: the tray the loop rolls in, the clamp of its moving end, the lead from there to the front and up through the floor at ``to`` (x, y)."""
    if m.light:
        return
    a, b, c = lanes(yb)
    c = max(c, min(b - .10, to[1]))
    L, z1 = S + TAIL, zf - sheet
    y0, y1 = c - .022, a + .026
    m.add(rbox("CABLE TRAY", "galv", (L - .030, y1 - y0, .0015), (-L / 2 - .001, (y0 + y1) / 2, .0053), 0, 0), rbox("CABLE TRAY", "galv", (.0015, y1 - y0, z1 - .0046), (-.0165, (y0 + y1) / 2, (z1 + .0046) / 2), 0, 0),
          rbox("CABLE TRAY", "galv", (L - .030, .0015, z1 - .0046), (-L / 2 - .001, y0, (z1 + .0046) / 2), 0, 0), rbox("CABLE TRAY", "galv", (.0015, b + .02 - y0, z1 - .0046), (-L + .014, (y0 + b + .02) / 2, (z1 + .0046) / 2), 0, 0))
    x = clamp(S)
    line = bent([(x, b, ZC), (-L + .022, b, ZC), (-L + .022, c, ZC), (to[0] - .10, c, ZC), (to[0], to[1], ZC), (to[0], to[1], zf + .004)], .040, 6 if m.close else 3)
    m.add(tube("CABLE", "hose", line, LEAD, 8 if m.close else 5), rbox("CABLE CLAMP", "zinc", (.022, .034, .003), (x - .010, b, ZC + LEAD + .0014), .001, 0), rbox("CABLE CLAMP", "zinc", (.022, .006, z1 - .006), (x - .010, b - .013, (z1 + .006) / 2), .001, 0))
    clips(m, [x_ for x_ in np.linspace(-L + .20, to[0] - .16, 4)], c, ZC, LEAD, .003)
    gland(m, (to[0], to[1], zf))


def gland(m, at, r=.017):
    """Where a lead comes up through a floor: a rubber boot on a plate with two screws."""
    x, y, z = at
    m.add(slab("CABLE GLAND", "zinc", rounded([(x - .030, y - .020), (x + .030, y - .020), (x + .030, y + .020), (x - .030, y + .020)], .008, 3), TOP, z - .001, z + .003, .0008),
          revolve("CABLE GLAND", "rubber", [(0, .003), (r, .003), (r * .92, .010), (r * .55, .017), (r * .50, .030), (0, .030)], 18 if m.close else 9, "z").moved(t=(x, y, z)), few(bolt((x + s * .023, y, z + .003), (0, 0, 1), .005, washer=False) for s in (1, -1)))


def coil(m, a, b, r=.0042, R=.0145, turns=26, slack=.030):
    """The curled lead between a box and the floor: from ``a`` (under the box) down to ``b`` (up out of the floor), its curls hang from the box, a loose end below."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if m.light:
        return
    long = min(turns * r * 2.25, .72 * abs(a[2] - b[2]))
    turns = long / (r * 2.25)
    top, low = a - [0, 0, .045], a - [0, 0, .045 + long]
    tails = [[tuple(a), tuple(a - [0, 0, .02]), tuple(top + [R * .6, 0, .008]), tuple(top + [R, 0, 0])], bent([tuple(low + [R, 0, 0]), tuple(low + [R * .2, 0, -.05]), tuple(np.array([(low[0] + b[0]) / 2 + slack, (low[1] + b[1]) / 2, b[2] + .075])), tuple(b + [0, 0, .07]), tuple(b)], .035, 5)]
    m.add(*(tube("CABLE", "hose", q, r, 8 if m.close else 5) for q in tails))
    if not m.close:                                                    # near by: ribs on a round bar show the same
        k = int(turns / 2)
        prof = [(0, 0)] + [(R + (r if i % 2 else -r * .6), -long * i / (2 * k)) for i in range(2 * k + 1)] + [(0, -long)]
        m.add(revolve("CABLE COIL", "hose", prof[::-1], 7, "z").moved(t=tuple(top)))
        return
    per = 9
    t = np.linspace(0, 2 * math.pi * turns, int(per * turns) + 1)
    m.add(tube("CABLE COIL", "hose", np.stack([top[0] + R * np.cos(t), top[1] + R * np.sin(t), np.linspace(top[2], low[2], len(t))], 1), r, 6))


MODULES = (Shape("scissor_cable_bar", "Cable channel", bar, budget=(1500, 420, 24), asks=("long", "high", "thick", "wide", "r", "part")),)
