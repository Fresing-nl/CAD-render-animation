"""Frames that carry the parts of a wind turbine (task 0884n): a flat one that pulls out four or five times, two dollies with nothing between them but the
blade, two ends with nothing between them but the tower. x = 0 the king pin, z = 0 the road. The clamps and saddles on them are bodies: ``trailer_bodies/wind_*.py``.

Sizes read at their source (tasks/0884/REF-trailers.md, "Pole, blade and tower"): 2.75 m wide, bed at 1.24 m, axles 1.81 m apart, stroke 0.60 m · a dolly of
four lines 1.80 / 2.10 / 1.40 m apart, of five 1.80 / 1.90 / 1.40 / 1.40 m, of three 1.31 / 1.41 m · modules 3.00 m wide, lines 1.50 m apart.
"""
from __future__ import annotations

import math

import numpy as np

from .. import wind_loads as W
from ..spec import Field, Number, Option
from ..trailer_frame import Chassis, Deck, Front, Lay
from ._kit import SIDE, Bench, bearers, plate, revolve
from .frames import _module

SEAT = W.REST                            # where the far end of a blade rests: a share of its length …
LEAST = .68                              # … and at least
STEPS = {3: (1.31, 1.41), 4: (1.80, 2.10, 1.40), 5: (1.80, 1.90, 1.40, 1.40)}         # metres between the lines of a dolly that steers itself
HEAVY = 1.175
STANDS = .78                             # where the front clamp stands on its small dolly: a share of the way from the king pin to its axles


def _hold(q) -> float:
    """Metres from the round end to where the far end rests."""
    what = W.made(q.held) if q.held else None
    return 40.0 if what is None else SEAT * what.long if what.kind == "blade" else what.long


def too_far(q, a, b) -> None:
    """A blade that hangs over too far, or whose tip does not reach its rest."""
    what = W.made(q.held) if q.held else None
    if what is None or what.kind != "blade" or not q.L.make:
        return
    if b - a < LEAST * what.long - .26:
        q.clash(f"A blade of {what.long:.1f} m hangs {what.long - b + a:.1f} m over its rest; it needs one {LEAST * what.long:.1f} m behind its root at least, here it is {b - a:.1f} m",
                "load", "load_length", "pull", "frame_tubes", "frame_reach", "length")
    elif b - a > .93 * what.long:
        q.clash(f"A blade of {what.long:.1f} m does not reach its rest {b - a:.1f} m behind its root", "load", "load_length", "pull", "frame_reach", "length")


# --------------------------------------------------------------------------------------------- the flat one that pulls out
FIXED = 10.6                             # of the bed behind the neck
REAR = .95                               # ahead of the first and behind the last axle


def _flat(q, pull):
    """(rear edge, axles, root, far rest)."""
    rear = q.whole - q.ahead + pull
    ax = tuple(round(rear - REAR - .15 - (q.n - 1 - k) * q.pitch, 4) for k in range(q.n))
    return rear, ax, round(q.neck + 1.25, 4), round((ax[0] + ax[-1]) / 2, 4)


def follow_flat(q) -> dict:
    q.whole = q.auto("length", q.F.numbers["length"][3])
    n = int(round(q.num("axles") or q.usual("axles", 4)))
    keep, q.n = getattr(q, "n", None), n
    _r, _a, a, b = _flat(q, 0.0)
    q.n = keep
    f = q.f.get("pull")
    most = f.hi if f is not None else 47.5
    want = max(0.0, _hold(q) - (b - a))
    return {"pull": min(most, math.ceil(want * 2 - 1e-6) / 2)} if q.L.make else {}


def lay_flat(q):
    rear, ax, a, b = _flat(q, q.pull)
    too_far(q, a, b)
    q.over_d = REAR + .15
    e = q.neck + FIXED
    return Lay((Deck(round(q.neck, 4), round(e, 4), q.floor, "front"), Deck(round(ax[0] - REAR, 4), rear, q.floor, "bogie")), rear, ax, (), split=(round(e, 4),), seat=(a, b))


def _spine(s, d0, d1, z1, w, h, name="SPINE"):
    """The box the tubes slide in: two webs and two flanges that stand out."""
    s.box(name, "body", (d0, d1), (-w + .02, w - .02), (z1 - h + .012, z1 - .012), .006)
    s.box(name + " FLANGE", "body", (d0, d1), (-w - .045, w + .045), (z1 - .020, z1), .004)
    s.box(name + " FLANGE", "body", (d0, d1), (-w - .045, w + .045), (z1 - h, z1 - h + .020), .004)
    for d in np.arange(d0 + .8, d1 - .3, 1.45) if s.near else ():
        s.box(name + " RIB", "body", (d - .007, d + .007), (w - .022, w + .040), (z1 - h + .020, z1 - .020), 0, 0, both=True)


def flat(v):
    """A low spine with a deck, four or five tubes that slide in one another, a bogie of steered lines with its own deck."""
    s = Bench(v, "body")
    n0, r, ax, z, w = v.neck, v.rear, v.axles, v.floor, v.wide / 2
    e, a0 = n0 + FIXED, ax[0] - REAR
    top, W0, H0 = z - .125, .47, .52                                  # the spine's top under the bearers, half its width, its height
    s.side_plate("SPINE NOSE", "body", [(n0 - .55, z + .02), (n0 + .02, z + .02), (n0 + .75, top), (n0 + .75, top - H0), (n0 - .10, top - H0), (n0 - .55, top - .12)], (-W0 - .02, W0 + .02), both=False, bevel=.010)
    _spine(s, n0 + .55, e, top, W0, H0)
    bearers(s, n0 + .45, e - .1, top + .070, v.wide - .16, .62, .085)
    for a, b in ((n0 + .02, e), (a0, r)):                              # the two decks: steel edges, plates, lashing slots
        s.box("DECK EDGE", "body", (a, b), (w - .075, w), (z - .165, z + .006), .010, both=True)
        s.box("DECK END", "body", (a, a + .06), (-w + .076, w - .076), (z - .150, z + .004), .008)
        s.box("DECK END", "body", (b - .06, b), (-w + .076, w - .076), (z - .150, z + .004), .008)
        k = max(1, round((b - a) / 2.4))
        for j in range(k if s.near else 1):
            p, q = (a + .065 + (b - a - .13) * j / k, a + .065 + (b - a - .13) * (j + 1) / k) if s.near else (a + .065, b - .065)
            s.box("DECK PLATE", "alu", (p + .004, q - .004), (-w + .080, w - .080), (z - .055, z - .002), .002, 0)
        for d in np.arange(a + .55, b - .2, 1.24) if s.near else ():
            s.box("LASHING RING", "galv", (d - .05, d + .05), (w - .001, w + .012), (z - .125, z - .035), .004, both=True)
            s.box("LASHING HOLE", "dark", (d - .026, d + .026), (w + .0105, w + .0125), (z - .10, z - .055), 0, 0, both=True)
    # the tubes
    n = int(v.tubes)
    share, tube_end = v.pull / n, a0 + .35
    for k in range(n if v.pull > .3 else 0):
        q, a, b = .040 * (k + 1), e + share * k, e + share * (k + 1)
        hw, t, h = W0 - q, top - q * .8, H0 - q * 1.6
        _spine(s, a - 1.2, (b if k < n - 1 else tube_end), t, hw, h, "TUBE")
        if k < n - 1:
            s.box("TUBE COLLAR", "body", (b - .22, b), (-hw - .075, hw + .075), (t - h - .030, t + .030), .010)
            s.box("TUBE LOCK", "steel", (b - .60, b - .46), (hw + .02, hw + .085), (t - h / 2 - .07, t - h / 2 + .07), .010, both=True)
            s.box("TUBE LOCK HOSE", "black", (b - .46, b - .20), (hw + .035, hw + .055), (t - h / 2 - .01, t - h / 2 + .01), .003, both=True)
        for d in np.arange(a + 1.0, b - .7, 2.0) if s.near else ():   # where the lock goes in, every two metres
            s.box("LOCK HOLE", "dark", (d - .06, d + .06), (hw - .021, hw - .0185), (t - h / 2 - .05, t - h / 2 + .05), 0, 0, both=True)
    s.box("SPINE COLLAR", "body", (e - .24, e), (-W0 - .085, W0 + .085), (top - H0 - .035, top + .006), .010)
    if s.near and v.pull > .3:                                        # hoses and cables on their drum, along one side
        s.add(revolve("HOSE REEL", "black", [(.10, -.09), (.36, -.09), (.36, -.075), (.13, -.075), (.13, .075), (.36, .075), (.36, .09), (.10, .09)], 32, closed=True).moved(t=(s.x(e - .75), W0 + .22, top - .32)))
        y = W0 - .04 * n - .02
        s.tube("HOSE", "black", [(e - .5, W0 + .22, top - .30), (e + .4, W0 + .10, top - .24), (e + 1.2, W0 + .03, top - .22), (tube_end - .5, y + .10, top - .26), (tube_end + .4, y + .06, top - .20)], .016, 6)
    # the bogie
    s.side_plate("BOGIE BEAM", "body", [(a0 + .02, top + .01), (r - .06, top + .01), (r - .06, top - .24), (r - .7, top - .40), (a0 + .5, top - .40), (a0 + .02, top - .20)], (-.36, .36), both=False, bevel=.010)
    for d in ax:
        s.box("AXLE BEAM", "body", (d - .16, d + .16), (-w + .20, w - .20), (z - .235, z - .060), .012)
    s.box("POWER PACK", "black", (r - .60, r - .10), (-w + .20, -w + .95), (z + .004, z + .56), .03, 2)
    s.box("POWER PACK GRILLE", "dark", (r - .52, r - .18), (-w + .192, -w + .201), (z + .12, z + .44), .004)
    s.box("BOGIE CONTROL", "yellow_hose", (r - .45, r - .18), (w - .34, w - .12), (z + .004, z + .24), .02, 2)        # the box to steer it by hand
    far = [plate("w", "body", [(-(n0 - .55), z), (-e, z), (-e, top - H0), (-(n0 - .1), top - H0)], SIDE, -W0, W0)]
    return s.ready([(n0, e, w, z - .16, z), (a0, r, w, z - .16, z)] + ([(e, a0, W0 - .1, top - H0 + .1, top - .06)] if v.pull > .3 else []), far)


def neck_low(v):
    """Two arms over the truck that come down to the bed, the rams that lift them, the power pack between."""
    s = Bench(v, "body")
    n, a, z, p = v.neck, v.ahead, v.floor, v.pin + .014
    hi = p + .46
    out = [(-a, p), (n - 1.45, p), (n - .95, z - .62), (n + .30, z - .62), (n + .30, z - .11), (n - .05, z - .02), (n - .42, hi - .06), (n - .75, hi), (-a + .35, hi), (-a, hi - .16)]
    for y in (.66, -.66):
        s.side_plate("NECK ARM", "body", out, (y - .13, y + .13), both=False, bevel=.012)
        s.box("NECK CAP", "body", (-a + .36, n - .77), (y - .17, y + .17), (hi - .012, hi + .008), .004)
    s.add(revolve("NECK HINGE", "steel", [(0, -.86), (.085, -.86), (.085, .86), (0, .86)], 24).moved(t=(s.x(n - .55), 0, z - .30)))
    for d, z0, z1 in ((-a + .40, p + .002, hi - .20), (.75, p + .10, hi - .06), (n - 1.05, p + .06, hi - .08)):
        s.box("NECK BEAM", "body", (d - .13, d + .13), (-.53, .53), (z0, z1), .014)
    for y in (.24, -.24):
        s.tube("NECK RAM", "black", [(.95, y, hi - .16), (1.75, y, hi - .24)], .095, 18)
        s.tube("NECK RAM", "chrome", [(1.75, y, hi - .24), (n - .75, y, z - .16)], .062, 16)
    s.box("POWER PACK", "black", (-.62, .55), (-.44, .44), (hi - .16, hi + .52), .04, 2)
    s.box("POWER PACK GRILLE", "dark", (-.48, .40), (.434, .446), (hi, hi + .38), .004, both=True)
    s.tube("POWER PACK PIPE", "castiron", [(.42, .24, hi + .50), (.42, .24, hi + .66)], .035, 12)
    if s.near:
        s.tube("HOSE", "black", [(.55, .12, hi + .05), (.80, .12, hi + .06), (1.0, .16, hi - .05)], .018, 8)
        s.tube("HOSE", "black", [(.55, -.12, hi + .05), (.80, -.12, hi + .06), (1.0, -.16, hi - .05)], .018, 8)
        for k in range(3):
            s.box("NECK STEP", "galv", (n - .20 + .02 * k, n + .06 + .02 * k), (.80, 1.12), (z + .02 - .30 * k - .30, z + .05 - .30 * k - .30), .004)
        s.box("NECK STEP RAIL", "galv", (n + .02, n + .05), (.80, .82), (z - .95, z - .05), .003)
    return s.ready([(-.62, .55, .44, hi, hi + .52)], [plate("w", "body", [(-d, h) for d, h in out], SIDE, -.79, .79)])


# --------------------------------------------------------------------------------------------- two ends, the load between
def _lines(q, start, n, own=True):
    """Lines of a dolly: its real steps when nobody chose the distance."""
    steps = STEPS.get(n) if own and q.num("spacing") is None else None
    at = [start]
    for k in range(n - 1):
        at.append(at[-1] + (steps[k] if steps else q.pitch))
    return tuple(round(a, 4) for a in at)


def _front_end(q):
    """(the lines of the small dolly under the front end, where that ends)."""
    if q.N.id == "wind_on_truck":
        if q.nf:
            q.clash("On the truck itself the front end has no axles of its own", "axles_front", "front")
        if q.floor < q.pin + .085:
            q.clash(f"On the truck itself the bed's height must be {q.pin + .09:.2f} m at least", "floor", "coupling_z", "front")
        return (), 1.10
    if not q.nf:
        q.clash("A dolly under the front end needs axles: one line at least", "axles_front", "front")
    ax = tuple(round(4.10 + k * 1.36, 4) for k in range(q.nf))
    return ax, round((ax[-1] if ax else 3.0) + .72, 4)


def follow_ends(q) -> dict:
    return {"axles_front": 0 if q.N.id == "wind_on_truck" else 2}


def _reach(q, usual, least, most):
    v = q.num("frame_reach") if q.num("frame_reach") is not None else round(round(min(most, max(least, usual)) * 10) / 10, 2)
    q.said["frame_reach"] = v
    return v


def lay_dollies(q):
    """The root over the small dolly (or on the truck), the far end on a dolly of its own: nothing between them but the blade."""
    front, _end = _front_end(q)
    a = .10 if q.N.id == "wind_on_truck" else 2.30
    b = a + _reach(q, _hold(q), 18.0, 90.0)
    too_far(q, a, b)
    ax = _lines(q, 0.0, q.n)
    d0 = b - (ax[0] + ax[-1]) / 2
    ax = tuple(round(x + d0, 4) for x in ax)
    rear = round(ax[-1] + 1.05, 4)
    decks = [Deck(round(ax[0] - .85, 4), rear, q.floor, "bogie")]
    if front:
        decks.insert(0, Deck(1.45, _end, q.floor, "front"))
    q.over_d = 1.05
    return Lay(tuple(decks), rear, (*front, *ax), (), seat=(round(a, 4), round(b, 4)))


def rest_dollies(q):
    a, b = q.at.seat
    return a, a, b, (1.6 + 1.6 * q.nf if q.nf else .5) + .45 * q.B.tonnes(q.body_rough())


def rest_ends(q):
    a, b = q.at.seat
    return a, STANDS * sum(q.at.axles[:q.nf]) / q.nf if q.nf else 0.0, b, (1.6 + 1.6 * q.nf if q.nf else .5) + .5 * q.B.tonnes(q.body_rough())


def _dolly(s, v, d0, d1, lines, w, z):
    """A self-steering dolly: a deep frame, a beam over every line, a deck, its engine and its driver's box."""
    s.side_plate("DOLLY BEAM", "body", [(d0 + .05, z - .05), (d1 - .05, z - .05), (d1 - .05, z - .30), (d1 - .55, z - .46), (d0 + .55, z - .46), (d0 + .05, z - .30)], (.24, .42), bevel=.010)
    s.box("DOLLY FLOOR", "body", (d0 + .4, d1 - .4), (-.25, .25), (z - .44, z - .40), .003)
    for d in lines:
        s.box("AXLE BEAM", "body", (d - .17, d + .17), (-w + .16, w - .16), (z - .240, z - .050), .012)
    s.box("DOLLY DECK", "alu", (d0 + .06, d1 - .06), (-w + .075, w - .075), (z - .030, z), .003)
    s.box("DECK EDGE", "body", (d0, d1), (w - .075, w), (z - .150, z + .008), .010, both=True)
    for d in (d0, d1 - .06):
        s.box("DECK END", "body", (d, d + .06), (-w + .076, w - .076), (z - .150, z + .006), .008)
    for d in np.arange(d0 + .5, d1 - .2, 1.0) if s.near else ():
        s.box("LASHING RING", "galv", (d - .05, d + .05), (w - .001, w + .012), (z - .115, z - .030), .004, both=True)


def dollies(v):
    s = Bench(v, "body")
    k, w, z, r = v.front_lines, v.wide / 2, v.floor, v.rear
    rear = v.axles[k:]
    d0 = rear[0] - .85
    _dolly(s, v, d0, r, rear, w, z)
    s.box("ENGINE BOX", "body", (r - .62, r - .08), (-w + .12, w - .75), (z + .002, z + .72), .035, 2)
    s.box("ENGINE GRILLE", "dark", (r - .54, r - .16), (-w + .112, -w + .122), (z + .16, z + .56), .004)
    s.box("ENGINE GRILLE", "dark", (r - .082, r - .074), (-w + .30, w - 1.0), (z + .22, z + .56), .004)
    s.tube("ENGINE PIPE", "castiron", [(r - .30, -w + .40, z + .70), (r - .30, -w + .40, z + .98), (r - .24, -w + .40, z + 1.03)], .035, 12)
    s.box("STEERING BOX", "yellow_hose", (r - .42, r - .12), (w - .60, w - .22), (z + .002, z + .30), .02, 2)          # who walks behind it steers from here
    if s.near:
        s.tube("DOLLY RAIL", "galv", [(r - .10, w - .16, z), (r - .10, w - .16, z + .95), (r - .10, w - .66, z + .95), (r - .10, w - .66, z)], .020, 8)
        s.tube("DOLLY RAIL", "galv", [(r - .10, w - .16, z + .50), (r - .10, w - .66, z + .50)], .016, 8)
    far = [plate("w", "body", [(-d0, z), (-r, z), (-r, z - .30), (-(r - .5), z - .46), (-(d0 + .5), z - .46), (-d0, z - .3)], SIDE, -w, w)]
    return s.ready([(r - .62, r - .08, w - .3, z, z + .72)], far)


def lay_ends(q):
    """The tower hangs between two clamps: the front one on the small dolly or the truck, the rear one on modules."""
    front, end = _front_end(q)
    a = round(end + 1.35, 4) if front else 2.55
    b = round(a + _hold(q), 4)
    d0 = b + 1.35
    r = sorted(W.made(q.held).ends) if q.held and W.made(q.held).kind == "tower" else (3.0, 3.0)
    if r[0] < 2.2 or r[1] > 5.8:
        q.clash("The clamps grip flanges from 2.20 to 5.80 m across", "load", "load_low", "load_high")
    ax = tuple(round(d0 + q.pitch / 2 + k * q.pitch, 4) for k in range(q.n))
    rear = round(ax[-1] + q.pitch / 2, 4)
    decks = [Deck(round(d0, 4), rear, q.floor, "bogie")]
    if front:
        decks.insert(0, Deck(1.45, end, q.floor, "front"))
    q.over_d = q.pitch / 2
    return Lay(tuple(decks), rear, (*front, *ax), (), seat=(a, b))


def ends(v):
    s = Bench(v, "body")
    ax, p, z = v.axles[v.front_lines:], v.pitch, v.floor
    k = -(-len(ax) // 5)
    at, n = 0, len(ax)
    for j in range(k):
        m = n // k + (j < n % k)
        _module(s, v, ax[at] - p / 2, ax[at + m - 1] + p / 2, ax[at:at + m], z, j < k - 1)
        at += m
    r, w = v.rear, v.wide / 2
    s.box("POWER PACK", "black", (r - 1.30, r - .15), (-w + .25, -w + 1.15), (z + .002, z + .75), .035, 2)
    s.box("POWER PACK GRILLE", "dark", (r - 1.15, r - .30), (-w + .242, -w + .252), (z + .16, z + .60), .004)
    s.box("STEERING BOX", "yellow_hose", (r - .45, r - .15), (w - .70, w - .30), (z + .002, z + .30), .02, 2)
    d0 = ax[0] - p / 2
    return s.ready([(d0, r, w, z - .19, z), (d0, r, .42, z - .555, z - .19), (r - 1.3, r - .15, .5, z, z + .75)])


def jeep(v):
    """A small dolly with a neck over the truck: it takes half of what the front end weighs."""
    s = Bench(v, "body")
    a, p, z, w = v.ahead, v.pin + .044, v.floor, v.wide / 2
    ax = v.axles[:v.front_lines] or (4.10,)
    e = ax[-1] + .72
    hi = p + .27
    out = [(-a, p), (1.70, p), (2.42, z - .46), (e - .45, z - .46), (e - .02, z - .28), (e - .02, z - .035), (2.40, z - .035), (2.10, hi), (-a + .25, hi), (-a, hi - .12)]
    for y in (.52, -.52):
        s.side_plate("NECK ARM", "body", out, (y - .11, y + .11), both=False, bevel=.012)
    for d, z0, z1 in ((-a + .18, p + .002, hi - .04), (.80, p + .02, hi - .03), (2.60, z - .42, z - .06)):
        s.box("NECK BEAM", "body", (d - .13, d + .13), (-.42, .42), (z0, z1), .014)
    for d in ax:
        s.box("AXLE BEAM", "body", (d - .17, d + .17), (-w + .16, w - .16), (z - .240, z - .040), .012)
    s.box("DOLLY DECK", "alu", (2.45, e - .05), (-w + .075, w - .075), (z - .030, z), .003)
    s.box("DECK EDGE", "body", (2.40, e), (w - .075, w), (z - .150, z + .008), .010, both=True)
    for d in (2.40, e - .06):
        s.box("DECK END", "body", (d, d + .06), (-w + .076, w - .076), (z - .150, z + .006), .008)
    s.box("HYDRAULIC BOX", "black", (-.35, .55), (-.34, .34), (hi - .05, hi + .30), .03, 2)
    if s.near:
        s.tube("HOSE", "black", [(.55, .1, hi + .10), (.95, .1, hi + .12), (2.0, .14, hi + .03), (2.45, .16, z + .02)], .018, 8)
    return s.ready([(2.40, e, w, z - .15, z)], [plate("w", "body", [(-d, h) for d, h in out], SIDE, -.63, .63)])


def on_truck(v):
    """A thick plate on the truck's fifth wheel with a turntable on it: the front end rests on the truck itself."""
    s = Bench(v, "body")
    p, z = v.pin + .014, v.floor
    s.box("SADDLE PLATE", "body", (-v.ahead + .02, 1.05), (-.66, .66), (p, z), .012)
    for y in (.72, -.72):                                             # stops beside the fifth wheel: it cannot turn with the turntable above
        s.box("SADDLE STOP", "body", (-.35, .35), (y - .05, y + .05), (p - .14, z), .010)
    return s.ready([(-v.ahead, 1.05, .62, p, z)])


# --------------------------------------------------------------------------------------------- the list
_SMALL = ("235/75R17.5x2", "215/75R17.5x2")
_PULLS = Field("tubes", "Pulls", (Option("5", "Pulls out five times", 2), Option("4", "Pulls out four times", 2), Option("3", "Pulls out three times", 1)))
_BETWEEN = Number("reach", "From the front end to the rear one", 18.0, 90.0, .1)
_LAMPS = lambda q: {"head_z": q.pin + .12, "lamp_z": q.pin + .12, "lamp_y": 1.13, "bar": True, "out": .04}                    # noqa: E731


def _marks_flat(q, d):
    if d < q.neck:
        return (q.pin + .12, .50)
    if q.deck_at(d):
        return (q.floor - .085, 0.0)
    return (q.floor - .38, .44)


def _marks_ends(q, d):
    if d < 1.6:
        return (q.pin + .12, .50) if q.nf else None
    return (q.floor - .075, 0.0) if q.deck_at(d) else None


_USUAL = {"permit": "yes", "guards": "none", "lamps": "small", "frame_paint": "body", "stand": "none"}
MODULES = (
    Front("wind_low", "A low neck that lifts, for a flat bed", neck_low, weight=.1, asks=("ahead", "neck", "floor", "pin", "paint"), length=(3.30, 4.20, .01, 3.45), clear=lambda q: q.neck - 1.0, stands=("prop", "none"), legs_to=.40,
          high=lambda q: q.pin + 1.15, gives=("goose",), close=False),
    Front("wind_jeep", "A small dolly behind the truck", jeep, weight=.1, asks=("ahead", "axles", "front_lines", "floor", "pin", "wide", "paint"), clear=lambda q: 2.25, stands=("none",), high=lambda q: q.pin + .62, gives=("goose",), close=False),
    Front("wind_on_truck", "On the truck itself, on a turntable", on_truck, weight=.1, asks=("ahead", "floor", "pin", "paint"), clear=lambda q: 2.4, stands=("none",), high=lambda q: q.floor, floor_over=.09, close=False),
    Chassis("wind_flat", "Flat bed that pulls out four or five times, for blades", flat, weight=.1, asks=("neck", "floor", "wide", "rear", "axles", "pull", "tyre_r"), fields=(_PULLS,), lay=lay_flat, follows=follow_flat,
            numbers={"length": (19.5, 24.0, .01, 22.6), "floor": (1.10, 1.45, .005, 1.24)}, fronts=("wind_low",), axle=("swing",), tyres=_SMALL, lines=(3, 5), over=.20, over_pin=-.40, pull=(9.5, 9.5, .5), top=lambda q: q.floor + .57, legs=lambda q: .72, girder=.55, under=lambda q: .5,
            out=.04, nose=_LAMPS, marks=_marks_flat, gives=("blade_bed", "boards", "pulls"), tare=lambda q, n: 17.5 + 2.1 * n,
            usual={**_USUAL, "body": "wind_cradles", "stand": "prop", "width": 2.75, "ahead": 1.05, "steering": "lines", "axles": 4, "spacing": 1.81}, close=False),
    Chassis("wind_dollies", "Two dollies, the blade between them", dollies, weight=.1, asks=("floor", "wide", "rear", "axles", "front_lines", "tyre_r"), fields=(_BETWEEN,), lay=lay_dollies, follows=follow_ends, numbers={"floor": (1.05, 1.45, .005, 1.24)},
            fronts=("wind_jeep", "wind_on_truck"), axle=("swing",), tyres=_SMALL, lines=(3, 6), front_lines=(0, 3), over=.20, over_pin=-.40, top=lambda q: q.floor + 1.08, legs=lambda q: .7, girder=.55, under=lambda q: .5, out=.04, nose=_LAMPS, marks=_marks_ends,
            gives=("blade_ends", "bogie", "boards"), supports=rest_dollies, tare=lambda q, n: 2.4 + 2.1 * n + (1.6 + 1.6 * q.nf if q.nf else .5),
            usual={**_USUAL, "body": "wind_root_tip", "width": 2.55, "ahead": 1.00, "steering": "bogie", "axles": 4, "spacing": 1.80}, close=False),
    Chassis("wind_ends", "Two ends, the tower between them", ends, weight=.1, asks=("floor", "wide", "rear", "axles", "front_lines", "pitch"), lay=lay_ends, follows=follow_ends, numbers={"floor": (1.0, 1.45, .005, HEAVY)},
            fronts=("wind_jeep", "wind_on_truck"), axle=("swing",), tyres=("215/75R17.5x2",), lines=(3, 14), front_lines=(0, 3), over=.20, over_pin=-.40, top=lambda q: q.floor + .76, legs=lambda q: .66, girder=.42, under=lambda q: q.floor - .555, out=.06, nose=_LAMPS, marks=_marks_ends,
            gives=("tower_ends", "boards"), supports=rest_ends, tare=lambda q, n: 3.6 * n + 3.0 + (1.6 + 1.6 * q.nf if q.nf else .5),
            usual={**_USUAL, "body": "wind_adapters", "width": 3.0, "ahead": 1.00, "steering": "lines", "axles": 7, "spacing": 1.50}, close=False),
)
