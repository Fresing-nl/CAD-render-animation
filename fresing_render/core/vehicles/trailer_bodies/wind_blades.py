"""What holds a rotor blade on its carrier (task 0884n): root ring and saddle on the flat bed · the same on two turntables, each on a column that lifts · the lifter,
that raises the blade by its root and turns it. x = 0 the front edge of the bed, z = 0 the bed's top.

A lifter's sizes, read at the source (tasks/0884/REF-trailers.md): root ring up to 3.7 m, 60 degrees, turns about its own axis without end, 19.6 – 25.3 t and 18 t of ballast,
its foot about 7.2 x 3.0 m, on modules, nothing under the tip.
"""
from __future__ import annotations

import math

import numpy as np

from .. import wind_loads as W
from ..kit import circle, cross, rounded
from ..spec import Number
from ..trailer_chassis._kit import SIDE, Bench, Door, plate
from ..trailer_frame import Body, shares
from . import _wind as K

STOCK = ("blade", 62.0, 2.55, 3.65, 1.6)                              # what it is set for when it is empty


def _r(q) -> float:
    return W.made(q.held or STOCK).ends[0] / 2


def _low(q) -> float:
    """How far the blade hangs below its axis, resting where the frame lets it."""
    return W.below(W.made(q.held or STOCK), round(q.at.seat[1] - q.at.seat[0], 4) if len(q.at.seat) > 1 else W.REST * (q.held or STOCK)[1])


def _held(v):
    return W.made(v.held or STOCK)


# --------------------------------------------------------------------------------------------- on the flat bed
def _root_frame(s, v, what, d, z, base, node="body", deep=1.05, half=.95):
    """The ring stands in a frame that takes the blade's weight and keeps its root from tipping: two feet along the bed, braces up to the ring."""
    r = what.ends[0] / 2
    K.ring(s, v, what, d, z, node)
    f = min(half, r * .92)
    for y in (f, -f):
        s.box("ROOT FOOT", "body", (d - deep, d + .22), (y - .09, y + .09), (base, base + .16), .010, node=node)
        up = z - math.sqrt(max(0.0, (r + .06) ** 2 - f * f))          # to the ring, straight above the foot
        s.box("ROOT POST", "body", (d - .15, d - .058), (y - .08, y + .08), (base + .15, min(z, up + .55)), .008, node=node)
        side = math.sqrt(max(0.0, (r + .04) ** 2 - (f + .02) ** 2)) * .75
        for h in (z + side, z - .10):
            s.tube("ROOT BRACE", "body", [(d - deep + .10, y, base + .15), (d - .08, y * 1.01, h)], .055, v.pick(20, 14, 5), node=node)
    s.box("ROOT BEAM", "body", (d - deep, d - deep + .16), (-f + .09, f - .09), (base + .005, base + .15), .008, node=node)
    s.box("ROOT BEAM", "body", (d - .16, d - .03), (-f + .09, f - .09), (base + .005, base + .20), .008, node=node)


def cradles(v):
    s, what = Bench(v, "body"), _held(v)
    a, b = v.seat[0] + v.ahead, v.seat[1] + v.ahead
    _root_frame(s, v, what, a, v.axis, 0.0)
    hold = v.seat[1] - v.seat[0]
    w, _top = K.saddle(s, v, what, hold, b, v.axis, .16, "tip_saddle")
    s.box("SADDLE SLIDE", "body", (b - .75, b + .75), (.50, .66), (0, .12), .008, both=True)          # it slides along the bed to where the blade wants it
    s.box("SADDLE FOOT", "body", (b - .42, b + .42), (-max(w, .72), max(w, .72)), (.12, .165), .008, node="tip_saddle")
    s.m.doors["tip_saddle"] = Door((s.x(b), 0.0, .12), "slide", (1.5, 0.0, 0.0))
    return s.ready([(a - .3, a, what.ends[0] / 2, .15, v.axis + what.ends[0] / 2)])


def _high(v) -> float:
    """The ring's top or the saddle's, above the bed."""
    what = _held(v)
    return v.axis + max(what.ends[0] / 2 + K.RIM, K.saddle_top(what, v.seat[1] - v.seat[0]))


def hold_flat(q):
    r = _r(q)
    return (q.at.seat[0] if q.at.seat else 0.0), round(max(r + K.RIM + .16, _low(q) + .10), 4)


# --------------------------------------------------------------------------------------------- on two dollies
def root_tip(v):
    """The front one takes the root, the rear one the blade three quarters along: each on a turntable, each on columns that lift."""
    s, what = Bench(v, "body"), _held(v)
    a, b = v.seat[0] + v.ahead, v.seat[1] + v.ahead
    r, z = what.ends[0] / 2, v.axis
    # the root
    t = a - .02
    K.turntable(s, v, t, .58, 0.0, "root_turn")
    s.box("ROOT TABLE", "body", (t - .75, t + .50), (-1.0, 1.0), (.10, .26), .014, 1, node="root_turn")
    base = .30
    f = min(.80, r * .72)
    for y in (f, -f):
        K.column(s, "ROOT COLUMN", a - .33, y, .25, z - math.sqrt(max(0.0, (r + .05) ** 2 - f * f)) * .30, (.13, .13), "root_up", "root_turn")
        s.box("ROOT CARRIAGE", "body", (a - .52, a - .058), (y - .19, y + .19), (z - r * .62, z - r * .62 + .30), .012, node="root_up")
        s.tube("ROOT BRACE", "body", [(a - .46, y, z - r * .62 + .15), (a - .07, y * 1.1, z + r * .55)], .055, v.pick(20, 14, 5), node="root_up")
        s.tube("COLUMN BRACE", "body", [(t - .70, y, .24), (a - .44, y, base + (z - base) * .38)], .050, v.pick(20, 12, 5), node="root_turn")
    K.ring(s, v, what, a, z, "root_up")
    s.box("ROOT BEAM", "body", (a - .50, a - .20), (-f + .19, f - .19), (z - r * .62 + .05, z - r * .62 + .25), .010, node="root_up")
    for y in (.30, -.30):                                             # the rams that lift it
        K.ram(s, (a - .33, y, .26), (a - .33, y, z - r * .62 + .06), .085, node="root_turn", rod_node="root_up")
    # the far end
    K.turntable(s, v, b, .58, 0.0, "tip_turn")
    s.box("TIP TABLE", "body", (b - .62, b + .62), (-.95, .95), (.10, .24), .014, 1, node="tip_turn")
    hold = v.seat[1] - v.seat[0]
    low = float(K.section(what, hold, 24)[:, 1].min())
    top = max(.46, z + low - .30)
    _w, _t = K.saddle(s, v, what, hold, b, z, top, "tip_up")
    for y in (.42, -.42):
        K.column(s, "TIP COLUMN", b, y, .23, top + .03, (.15, .13), "tip_up", "tip_turn")
        for q in (.55, -.55):
            s.tube("COLUMN BRACE", "body", [(b + q, y, .23), (b + q * .30, y, .23 + (top - .23) * .55)], .042, v.pick(18, 12, 5), node="tip_turn")
    s.box("SADDLE FOOT", "body", (b - .42, b + .42), (-.62, .62), (top - .06, top + .012), .008, node="tip_up")
    s.box("WARNING BOX", "black", (b + .64, b + .80), (-.95, -.60), (.02, .40), .02, 1, node="tip_turn")
    up = (0.0, 0.0, 1.6)
    s.m.doors.update({"root_turn": Door((s.x(t), 0.0, 0.0), "z", 100.0), "root_up": Door((s.x(a), 0.0, z), "slide", up, "root_turn"),
                      "tip_turn": Door((s.x(b), 0.0, 0.0), "z", 100.0), "tip_up": Door((s.x(b), 0.0, z), "slide", up, "tip_turn")})
    return s.ready([(a - .3, a, r, .1, z + r), (b - .3, b + .3, .6, .1, z)], (), shares(MODULES[1], v))


def hold_ends(q):
    return (q.at.seat[0] if q.at.seat else 0.0), round(max(_r(q) + K.RIM + .33, _low(q) + .10), 4)


# --------------------------------------------------------------------------------------------- the lifter
ROOT_D, PIVOT = 4.35, .32                # the root ring's face behind the bed's front edge; the hinge behind that face
BESIDE = .24                             # metres from the root to the inside of the towers
DEEP = .62                               # the slewing ring and its housing ahead of the face


def _pivot(r) -> float:
    """The hinge (and the blade's axis) above the bed: at 60 degrees the ring's lower edge still clears the foot."""
    return round(max(math.hypot(DEEP + PIVOT, r + K.RIM) + .30, 1.45), 3)


def _room(what) -> float:
    """Half of what the blade needs between the arms, however it is turned."""
    return max(what.ends[0] / 2, W.girth(what, PIVOT + 2.40))


def hold_lift(q):
    d = (q.at.decks[0].d0 if q.at.decks else 0.0) + ROOT_D
    return round(d, 4), _pivot(_r(q))


def moved_lift(q, own):
    z = _pivot(_r(q))
    got = [("x", (0.0, 0.0, 0.0), own.get("turn") or 0.0), ("y", (-PIVOT, 0.0, 0.0), own.get("raise") or 0.0), ("x", (0.0, 0.0, -z + .30), own.get("lean") or 0.0)]
    return [(h, p, round(f, 3)) for h, p, f in got if f]


def _rams(r):
    """(foot, eye on the arm) of the lifting ram, from the hinge: (d, z)."""
    return (-.72, -(_pivot(r) - .74)), (2.05, -min(.62, r * .46))


def _ram_at(r, deg):
    (fd, fz), (ed, ez) = _rams(r)
    a = math.radians(deg)
    e = (ed * math.cos(a) - ez * math.sin(a), ed * math.sin(a) + ez * math.cos(a))
    return math.atan2(e[1] - fz, e[0] - fd), math.hypot(e[0] - fd, e[1] - fz)


def follow_lift(v) -> dict:
    """The two halves of the ram for this angle: the barrel leans, the rod comes out."""
    r = _held(v).ends[0] / 2
    (a0, l0), (a1, l1), (a, n) = _ram_at(r, 0), _ram_at(r, 60), _ram_at(r, getattr(v, "raise") or 0.0)
    return {"lift_barrel": round((a - a0) / (a1 - a0), 5), "lift_rod": round((n - l0) / (l1 - l0), 5)}


def lifter(v):
    """A foot with ballast; a table on it that leans to the side; two arms on hinges, raised by two rams; a slewing ring between them that the root is bolted to."""
    s, what = Bench(v, "body"), _held(v)
    r, z, D = what.ends[0] / 2, _pivot(what.ends[0] / 2), ROOT_D
    h = D + PIVOT                                                     # the hinge
    w = v.wide / 2
    n = v.pick(96, 56, 16)
    # the foot: two long beams, beams across, lashed to the bed
    for y in (.95, -.95):
        s.box("LIFTER FOOT", "body", (.30, 7.50), (y - .15, y + .15), (.004, .20), .012)
    for d in (.45, 1.75, 2.75, h - .9, h + .9, 7.35) if v.level != "light" else ():
        s.box("LIFTER BEAM", "body", (d - .11, d + .11), (-w + .10, w - .10), (.006, .19), .010)
    if s.near:
        for d in (1.1, 3.4, h + .25, 6.6):
            s.tube("LASHING CHAIN", "galv", [(d, 1.02, .19), (d + .28, w - .02, .01)], .016, 6, both=True)
    # ballast ahead: slabs with lifting eyes, and the power pack on them
    for k in range(4):
        q = .22 + .172 * k
        s.box("BALLAST", "grey", (.36, 2.45), (-w + .16, w - .16), (q, q + .165), .014)
    for y in (.9, -.9) if s.near else ():
        for d in (.75, 2.05):
            s.box("BALLAST EYE", "galv", (d - .07, d + .07), (y - .012, y + .012), (.90, 1.02), .006)
    s.box("POWER PACK", "black", (.55, 2.25), (-.62, .62), (.93, 1.66), .045 if v.level != "light" else 0)
    s.box("POWER PACK GRILLE", "dark", (.75, 1.95), (.612, .626), (1.06, 1.50), .004, both=True)
    s.tube("POWER PACK PIPE", "castiron", [(.80, .35, 1.64), (.80, .35, 1.86)], .04, 12)
    # the table that leans
    if v.level != "light":
        s.tube("LEAN SHAFT", "steel", [(h - 1.55, 0, .30), (h + 1.30, 0, .30)], .07, 20)
    for d in (h - 1.35, h + 1.10) if v.level != "light" else ():
        s.box("LEAN BEARING", "body", (d - .10, d + .10), (-.19, .19), (.18, .40), .02)
    ra = _room(what)
    yb = ra + BESIDE                                                  # the inside of the bearing towers; arms and rams run between them and the blade
    s.box("LEAN TABLE", "body", (h - 1.20, h + .95), (-min(yb + .20, max(w, yb + .16)), min(yb + .20, max(w, yb + .16))), (.40, .56), .014, 1, node="lean")
    for y in (.70, -.70):
        K.ram(s, (h - .10, y * 1.42, .20), (h - .10, y * 1.42, .42), .075, share=.6)
    for sign in (1, -1):
        ya, yo = sign * (yb + .02), sign * (yb + .16)
        lo, hi = min(ya, yo), max(ya, yo)
        o = [(h - 1.05, .56), (h + .85, .56), (h + .80, .72), (h + .24, z + .06), (h + .15, z + .22), (h - .15, z + .22), (h - .24, z + .06), (h - 1.0, .72)]
        hole = [(h - .52, .80), (h + .46, .80), (h + .10, z - .42), (h - .12, z - .42)] if z > 1.55 else None
        i0, i1 = (lo - .10, hi + .042) if sign > 0 else (lo - .042, hi + .10)
        for q0, q1 in ((lo, lo + .035), (hi - .035, hi)):             # a tower = two cheeks with ribs between
            s.side_plate("BEARING TOWER", "body", o, (q0, q1), both=False, bevel=.005, node="lean", holes=[hole] if hole else [])
        if v.level != "light":
            s.side_plate("BEARING TOWER EDGE", "body", [(h - 1.05, .56), (h - 1.0, .72), (h - .24, z + .06), (h - .21, z + .03), (h - .96, .70), (h - 1.01, .56)], (lo + .035, hi - .035), both=False, node="lean")
            s.side_plate("BEARING TOWER EDGE", "body", [(h + .85, .56), (h + .80, .72), (h + .24, z + .06), (h + .21, z + .03), (h + .76, .70), (h + .81, .56)], (lo + .035, hi - .035), both=False, node="lean")
            s.add(K.revolve("HINGE SHAFT", "steel", [(0, i0), (.125, i0), (.125, i1), (0, i1)], 32, node="lift").moved(t=(s.x(h), 0, z)))
            s.add(K.revolve("HINGE CAP", "body", [(0, hi if sign > 0 else lo - .03), (.19, hi if sign > 0 else lo - .03), (.19, hi + .03 if sign > 0 else lo), (0, hi + .03 if sign > 0 else lo)], 32, node="lean").moved(t=(s.x(h), 0, z)))
        # the arm: beside the root, from the housing back to a cross beam under it
        y0, y1 = sorted((sign * (ra + .05), sign * yb))
        e = _rams(r)[1]
        arm = [(D - DEEP, z - .42), (D - .06, z - .42), (h + .30, z - .36), (h + e[0] - .20, z + e[1] + .16), (h + e[0] + .20, z + e[1] + .16), (h + e[0] + .20, z + e[1] + .42), (h + .55, z + .30), (D - DEEP, z + .42)]
        s.side_plate("LIFT ARM", "body", arm, (y0, y1), both=False, bevel=.010, node="lift")
        # the ram under the arm, beside the blade; its eye hangs in a lug
        yr = sign * (ra + .145)
        A, B = (h + _rams(r)[0][0], yr, z + _rams(r)[0][1]), (h + e[0], yr, z + e[1])
        K.ram(s, A, B, .088, node="lift_barrel", rod_node="lift_rod", share=.72)
        for q in (-.075, .075) if v.level != "light" else ():
            s.side_plate("RAM LUG", "body", [(A[0] - .16, .555), (A[0] + .16, .555), (A[0] + .07, A[2] + .08), (A[0] - .07, A[2] + .08)], (yr + q - .012, yr + q + .012), both=False, node="lean")
            s.side_plate("RAM LUG", "body", [(B[0] - .07, B[2] - .08), (B[0] + .07, B[2] - .08), (B[0] + .14, B[2] + .18), (B[0] - .14, B[2] + .18)], (yr + q - .012, yr + q + .012), both=False, node="lift")
    # the slewing ring in its housing, the ring that turns
    out = K.cs_of(rounded([(-r - .10, z - r * .78), (-r * .62, z - r - .10), (r * .62, z - r - .10), (r + .10, z - r * .78), (r + .10, z + r * .78), (r * .62, z + r + .10), (-r * .62, z + r + .10), (-r - .10, z + r * .78)], .10, 4))
    ho = K.cs_of(K.disc(0, z, r - .34, n))
    if v.level != "light":
        K.across(s, "SLEW HOUSING", "body", out - ho, D - DEEP, D - DEEP + .055, "lift", .006)
    if v.level == "light":
        K.across(s, "SLEW HOUSING", "body", out - ho, D - DEEP, D - .245, "lift")
    else:
        K.across(s, "SLEW HOUSING", "body", out - ho, D - .30, D - .245, "lift")
        K.across(s, "SLEW HOUSING RIM", "body", (out - out.offset(-.035)), D - DEEP + .055, D - .30, "lift")
        K.across(s, "SLEW HOUSING RIM", "body", K.cs_of(K.disc(0, z, r - .30, n)) - ho, D - DEEP + .055, D - .30, "lift")
    K.across(s, "SLEW RING", "steel", K.cs_of(K.disc(0, z, r + .02, n)) - ho, D - .240, D - .055, "turn", .008)
    K.ring(s, v, what, D, z, "turn")
    for q in (30, 150, 270) if s.near else ():                        # the motors that turn it
        y, zz = (r - .17) * math.cos(math.radians(q)), z + (r - .17) * math.sin(math.radians(q))
        s.add(K.revolve("SLEW MOTOR", "black", [(0, 0), (.13, 0), (.13, .20), (.09, .22), (.09, .46), (0, .46)], 24, "x", node="lift").moved(t=(s.x(D - DEEP + .01), y, zz)))
    # what one needs to work there
    if s.near:
        s.tube("LIFTER RAIL", "galv", [(2.62, w - .06, .19), (2.62, w - .06, 1.25), (2.62, -w + .06, 1.25), (2.62, -w + .06, .19)], .021, 8)
        s.tube("LIFTER RAIL", "galv", [(2.62, w - .06, .72), (2.62, -w + .06, .72)], .016, 8)
    s.box("LIFTER BOX", "body", (6.35, 7.30), (-.55, .55), (.19, .62), .03)
    s.box("LIFTER BOX LID", "body", (6.38, 7.27), (-.52, .52), (.62, .64), .008)
    (a0, _l0), (a1, _l1) = _ram_at(r, 0), _ram_at(r, 60)
    A, long = _rams(r)[0], _ram_at(r, 60)[1] - _ram_at(r, 0)[1]
    s.m.doors.update({"lean": Door((s.x(h), 0.0, .30), "x", 10.0), "lift": Door((s.x(h), 0.0, z), "y", -60.0, "lean"), "turn": Door((s.x(D), 0.0, z), "x", 360.0, "lift"),
                      "lift_barrel": Door((s.x(h + A[0]), 0.0, z + A[1]), "y", -math.degrees(a1 - a0), "lean"),
                      "lift_rod": Door((s.x(h + A[0]), 0.0, z + A[1]), "slide", (-long * math.cos(a0), 0.0, long * math.sin(a0)), "lift_barrel")})
    far = [plate("w", "body", [(-(h - 1.05), .2), (-(h + .85), .2), (-(h + .2), z + .2), (-(h - .2), z + .2)], SIDE, -yb - .2, yb + .2)]
    return s.ready([(.36, 2.45, w - .16, .2, .92), (D - DEEP, D, r, z - r, z + r)], far, shares(MODULES[2], v))


def _lift_over(v) -> float:
    """How wide it is over all: leaning, its high parts stand out."""
    r, half = _held(v).ends[0] / 2, _room(_held(v)) + BESIDE
    z, a, b = _pivot(r) - .30, math.radians(getattr(v, "raise") or 0.0), math.radians(abs(v.lean or 0.0))
    ed, ez = _rams(r)[1]
    top = max((ed + .2) * math.sin(a) + (ez + .42) * math.cos(a), .30)
    return 2 * max((half + .19) * math.cos(b) + (z + .22) * math.sin(b), (half + .01) * math.cos(b) + (z + top) * math.sin(b), half + .19)


def _lift_high(v):
    r = _held(v).ends[0] / 2
    a = math.radians(getattr(v, "raise") or 0.0)
    z = _pivot(r)
    tops = [z + (PIVOT + DEEP) * -math.sin(a) * -1 * 0 + (r + K.RIM) * math.cos(a), z + _rams(r)[1][0] * math.sin(a) + .3, 1.90, z + r + K.RIM if not a else 0.0]
    return max(tops) + .02


# --------------------------------------------------------------------------------------------- the list
_ASKS = ("held", "axis", "seat", "ahead", "laden")
_COMMON = {"closed": False, "stock": STOCK, "dense": .4, "gives": ("root",), "close": False}
MODULES = (
    Body("wind_cradles", "Root ring and saddle for a blade", cradles, weight=.1, asks=_ASKS, needs=(("blade_bed", "Root ring and saddle stand on the flat bed that pulls out"),), hold=hold_flat, over=lambda v: _held(v).ends[0] + 2 * K.RIM,
         high=lambda v: _high(v), mass=2.6, moving={"tip_saddle": "The saddle at the blade's far end"}, **_COMMON),
    Body("wind_root_tip", "Root and far end on turntables, for a blade", root_tip, weight=.1, asks=_ASKS, needs=(("blade_ends", "They stand on two dollies with nothing between them"),), hold=hold_ends, over=lambda v: _held(v).ends[0] + 2 * K.RIM,
         fields=(Number("up", "Lifted, both ends", 0.0, 1.6, .05),), angles={"root_up": ("up", 1.6), "tip_up": ("up", 1.6)}, takes_along="root_up", moved=lambda q, own: [("slide", (0, 0, 0), (0.0, 0.0, own["up"]))] if own.get("up") else [],
         high=lambda v: _high(v) + (v.up or 0.0), mass=5.5,
         moving={"root_turn": "The turntable under the root", "root_up": "The root, lifted", "tip_turn": "The turntable under the far end", "tip_up": "The far end, lifted"}, **_COMMON),
    Body("wind_lifter", "Blade lifter: raises the blade by its root and turns it", lifter, weight=.1, asks=("held", "axis", "wide", "laden"), needs=(("floor", "A blade lifter stands on a level deck"), ("wide", "A blade lifter stands on heavy modules, 3 m wide"), ("-bed", "A blade lifter needs one level deck")),
         fields=(Number("raise", "Blade raised", 0.0, 60.0, 1.0, "°"), Number("turn", "Blade turned about its own axis", -180.0, 180.0, 1.0, "°"), Number("lean", "Leaning to the side", -10.0, 10.0, .5, "°")),
         angles={"lift": ("raise", 60.0), "turn": ("turn", 360.0), "lean": ("lean", 10.0)}, follow=follow_lift, takes_along="turn", hold=hold_lift, least=7.6, moved=moved_lift, steady=lambda q: (40.0, (q.at.decks[0].d0 if q.at.decks else 0.0) + 3.1, 60.0),
         special=lambda v: bool(getattr(v, "raise")), high=_lift_high, over=_lift_over, mass=40.0, moving={"lift": "The blade, raised", "turn": "The blade, turned about its own axis", "lean": "The whole blade, leaning to the side", "lift_barrel": "The rams that raise it", "lift_rod": "The rods of the rams that raise it"}, **_COMMON),
)
