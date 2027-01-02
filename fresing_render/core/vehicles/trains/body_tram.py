"""Bodies of trams (task 0905d2): low to the street, one dark band of glass from end to end, doors nearly all glass, covers over the wheels that come off, on the roof a trough between two
raised edges where the machines stand; and the old one-piece tram with small windows, steps at its doors and wheels in sight. Panes, doors and lining are ``body_car``'s, seats and posts
``_city``'s. Sizes and links: ``tasks/0905/REF-looks.md``.

x = 0 its middle, z from the rail. The plain one of ``trains_plain/cars.py`` gives the choices and the names; the heads (``cab_tram``) use the same ``shape``."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import numpy as np

from .. import words
from .. import machine_kit as M
from ..kit import cross, rbox, revolve, rounded, tube
from ..parts import lamp_box
from ..train_frame import Body, Field, Number, Option
from ..trains_plain.cars import TRAM, carriage
from . import body_car as C, side_city
from ._city import City, Say, screens, seating
from ._look import LIMITS, Look, drawn
from ._trim import TRIM, finish
from ._side import Section, Side, box, grown

DEEP = .40                                     # the trough in the roof
FOOT, FOOT_OLD = .20, .36                      # the lower edge
BOX = .345                                     # the boxes over the wheels: their lid over the floor, clear of the guards when the springs are down (task 0905h)
AISLE = .60                                     # half the low floor between the wheels


def old(floor):
    return floor > .60


@lru_cache(32)
def shape(wide, floor, high):
    """The section of a tram and of its heads."""
    if old(floor):
        return Section(wide, high, FOOT_OLD, floor, lean=.09, foot=.045, edge=.50, crown=.15, waist=1.35)
    return Section(wide, high, FOOT, floor, lean=.13, foot=.055, edge=.36, crown=.050, waist=floor + .62)


def places(v):
    """x of the doors: "at the ends" the first one stands right behind the driver, before the bogie."""
    n, a = int(v.doors), v.length / 2 - .10 - v.door_wide / 2
    if v.doors_at != "ends" or not n:
        return C.places(v)
    if n == 1:
        return (a,)
    return tuple(a - 2 * a * k / (n - 1) for k in range(n))


def doors(v):
    return tuple((x, v.door_wide, v.entry or v.floor) for x in places(v))


class Tram(City):
    way, shut = (.78, 2.12), False

    def __init__(self, v):
        self.v, self.L, self.two, self.old = v, v.length / 2, False, old(v.floor)
        self.style = "old" if self.old else "back"
        self.bed, self.entry, self.high = v.floor, min(v.entry or v.floor, v.floor), v.high
        self.lowdeck, self.mid = False, 0.0
        self.S = shape(v.wide, v.floor, v.high)
        self.foot = self.top_low = self.S.low
        self.a = self.L
        self.wheels = [x for x in {round(v.front_x, 3), round(v.rear_x, 3)} if abs(x) < self.L - .2 and v.gear_half < 3]
        self.trough = self.S.w - .33
        self.doors = [(x, v.door_wide / 2) for x in places(v)]
        self.door_z = (self.entry - .03, self.bed + (2.09 if not self.old else 1.88))
        self.glass = (.34, .12, .40, .41) if not self.old else (.52 + self.bed - self.entry, .14, .34, .36)
        self.proud = .013
        self.flap = (.13, .05, .40) if not self.old else (.13, .05, .80)           # under the band; at the old one under its lamp
        self.post = .12 if not self.old else .070
        self.seams = []                                                             # x where the skirt's sheets meet
        self.windows()

    sill = property(lambda self: .62 if not self.old else .76)
    head = property(lambda self: min(2.27, self.high - .74 - self.bed) if not self.old else 1.58)

    @property
    def ceiling(self):
        return min(self.high - DEEP - .06, self.bed + 2.30) if not self.old else self.high - .22

    def windows(self):
        """The band runs on to the ends: only the bellows stand between two bodies."""
        self.panes, self.groups, self.upper = [], [], 0
        e, d = (.10, .10) if not self.old else (.16, .15)
        ends = [-self.L + e, *sorted(q for x, h in self.doors for q in (x - h - d, x + h + d)), self.L - e]
        for a, b in zip(ends[::2], ends[1::2]):
            if b - a >= .40:
                self.row(a, b, self.bed, self.bed + self.sill, self.bed + self.head, 0)

    def leaf(self, x, h):
        """The old one's doors fold: four narrow leaves, in each an upper and a lower pane."""
        if not self.old or 2 * h < C.TWO_LEAVES:
            return super().leaf(x, h)
        s0, s1 = (self.S.at_z(z) for z in self.door_z)
        whole, leaves, panes, w = self.door(x, h), [], [], h / 2
        e = w / 2 - .042
        for k in range(4):
            p = x - h + k * w
            leaves.append(whole ^ box(p + .003 * (k > 0), s0 - 1, p + w - .003 * (k < 3), s1 + 1))
            c, m = p + w / 2, s0 + .47 * (s1 - s0)
            if self.v.close:
                panes.append(box(c - e, s0 + .22, c + e, m - .045, .05, 2) + box(c - e, m + .045, c + e, s1 - .12, .05, 2))
            else:
                panes.append(box(c - e, s0 + .22, c + e, s1 - .12))
        return leaves, panes

    def ceiling_lamps(self, strip, x0, x1, y, z):
        """The old one has round lamps in two rows, today's lines of light."""
        if not self.old or not self.v.near:
            return [strip]
        n, m = max(2, round((x1 - x0) / 1.15)), self.v.pick(24, 8, 6)
        out = [replace(revolve("CEILING LIGHT", "white_lamp", [(0, -.050), (.060, -.044), (.100, -.020), (.104, 0)] if self.v.close else [(0, -.045), (.104, 0)], m, "z").moved(t=(x, y, z)), lamp=strip.lamp) for x in x0 + (np.arange(n) + .5) * (x1 - x0) / n]
        return out if not self.v.close else out + [revolve("LAMP RIM", "zinc", [(.103, 0), (.103, -.016), (.124, -.010), (.128, 0)], m, "z").moved(t=(x, y, z)) for x in x0 + (np.arange(n) + .5) * (x1 - x0) / n]

    def housings(self):
        g = self.v.gear_half
        return [] if self.old else [(x - g, x + g, AISLE, self.bed + BOX) for x in sorted(self.wheels)]

    def base(self, x):
        return self.bed + (BOX if not self.old and any(abs(x - q) < self.v.gear_half for q in self.wheels) else 0)

    def slabs(self, x0, x1, half):
        """A low floor is narrow between the wheels: they stand beside it, under boxes."""
        if self.old:                                                            # the steps at its doors lie open (task 0905h)
            out, x = [], x0
            for d, h in sorted(self.doors) if self.bed - self.entry > .12 else ():
                a, b = max(x0, d - h), min(x1, d + h)
                out += [(x, a, half)] * (a - x > .02) + [(a, b, half - self.well)]
                x = b
            return out + [(x, x1, half)] * (x1 - x > .02)
        out, x = [], x0
        for q in sorted(self.wheels):
            a, b = max(x0, q - self.v.gear_half), min(x1, q + self.v.gear_half)
            out += [(x, a, half)] * (a - x > .02) + [(a, b, AISLE)]
            x = b
        return out + [(x, x1, half)] * (x1 - x > .02)

    def cuts(self):
        return sorted(q + k * (self.v.gear_half + .04) for q in self.wheels for k in (1, -1)) if not self.old else ()

    def arches(self, more=0.0):
        """The openings over the wheels when their covers are off: one long one over each bogie."""
        v = self.v
        if v.wheels != "open":
            return []
        r, top = v.gear_half + .02 + more, (.80 if self.old else .68) + more
        return [cross(rounded([(x - r, -1), (x + r, -1), (x + r, top), (x - r, top)], [0, 0, .16, .16], self.corner)) for x in self.wheels]

    def shell(self):
        L, S = self.L, self.S
        top = S.end if self.old else float(np.interp(-self.trough, -S.P[:, 0][len(S.P) // 4:], S.s[len(S.P) // 4:]))
        c = box(-L, S.at_z(self.foot), L, top)
        for a in self.arches():
            c = c - a
        return c

    def wall(self, c):
        return c if self.old else c - box(-self.trough, self.high - DEEP, self.trough, self.high + 1)


@drawn
def tram(v):
    w = Say(v, toilet="no", decks="one", panes="band" if v.panes == "band" else "single", skirt="full")
    s = Look(v, LIMITS["body"], 1, drop=("PERSON BOOK", "STRAP", "RAIL HANGER", "POST RING", "SEAT FOOT"))
    P = Tram(w)
    A = Side(P.S, v, s.put)
    A.many = len(P.panes) > 12
    L = P.L
    s.boxes.append(((2 * L, v.wide, v.high - .12 - P.foot), (0, 0, (v.high - .12 + P.foot) / 2)))
    C.outside(s, A, P, w)
    if v.panes == "band" and not P.old:
        band(A, P, w)
    C.ends(s, A, P, w)
    if v.near:
        C.inside(s, A, P, w, inside, screens)
    under(s, P, v)
    if P.old:
        if v.near:
            C.roof(s, A, P, w)
        stripes(s, A, P, v)
    else:
        trough(s, A, P, v)
        covers(s, A, P, v)
    turn_lamps(s, P, v)
    writing(s, A, P, v)
    side_city.tram(s, A, P, v)
    return finish(s.ready(), v.trim)


def inside(P, v, out):
    seating(P, v, out)
    if P.old:
        return
    wall = P.S.half(P.bed + .4) - C.WALL
    for x in P.wheels:                                                          # the boxes over the wheels, the seats stand on them
        h = min(P.v.gear_half, P.L - abs(x) - .02)
        a, b = max(-P.L + .1, x - P.v.gear_half), min(P.L - .1, x + P.v.gear_half)
        for sgn, m in ((1, 2), (-1, 1)):
            q = wall - m * .45 + .06
            y, z = min(q, AISLE), P.bed
            out += [rbox("WHEEL BOX", "rail_shell", size, at, .008, 1 if h else 0) for size, at in (                # hollow: the wheels are in it
                ((b - a, wall - y, .016), ((a + b) / 2, sgn * (wall + y) / 2, z + BOX - .008)), ((b - a, .02, BOX), ((a + b) / 2, sgn * (y + .01), z + BOX / 2)),
                ((.02, wall - y, BOX + .02), (a + .01, sgn * (wall + y) / 2, z + BOX / 2 - .01)), ((.02, wall - y, BOX + .02), (b - .01, sgn * (wall + y) / 2, z + BOX / 2 - .01)))]


def under(s, P, v):
    """The belly, dark, open where the bogie turns; at the old one the frame's bars and a few boxes too."""
    w, L, z = P.S.w, P.L, P.foot
    stops = [-L + .03, *sorted(q for x in P.wheels for q in (x - v.gear_half, x + v.gear_half)), L - .03]
    for a, b in zip(stops[::2], stops[1::2]):
        if b - a > .08:
            s.box("UNDER FLOOR", "dark", (a, b), (-w + .09, w - .09), (z + .02, z + .05), 0, 0)
    for x in P.wheels:                                                          # over the bogie: the room's walls and its ceiling
        a, b, top = max(-L + .03, x - v.gear_half), min(L - .03, x + v.gear_half), max(.74, v.floor - .06)
        if not P.old:                                                           # the boxes inside close it; here only what is under the floor
            for q in (a, b):
                if abs(q) < L - .05:
                    s.box("WHEEL ROOM", "dark", (q - .01, q + .01), (-w + .09, w - .09), (z + .03, v.floor - .04), 0, 0)
            continue
        s.box("WHEEL ROOM", "dark", (a, b), (-w + .11, w - .11), (top + .02, top + .04), 0, 0)
        for q in (a, b):
            if abs(q) < L - .05:
                s.box("WHEEL ROOM", "dark", (q - .01, q + .01), (-w + .09, w - .09), (z + .03, top + .03), 0, 0)
        for k in (1, -1):                                                       # the frame's long bars beside the turning bogie, the beam it carries
            s.box("SOLE BAR", "chassis", (a, b), (k * .86 - .045, k * .86 + .045), (.70, top + .02), 0, 0)
        s.box("BOLSTER", "chassis", (x - .24, x + .24), (-.90, .90), (.655, top + .02), .01, 0)
    if v.near and P.old:
        for a, b in zip(stops[::2], stops[1::2]):
            if b - a > 1.6:
                s.box("UNDERFLOOR BOX", "chassis", (a + .5, b - .5), (-w + .30, w - .30), (.24, z + .02), .02, 1)


def trough(s, A, P, v):
    """The roof between its raised edges: a flat floor with ribs, the inner sides, a duct for cables, a gutter's outlets."""
    L, t, z = P.L, P.trough, P.high - DEEP
    top = float(P.S.yz(P.shell().bounds()[3])[1])
    s.box("ROOF FLOOR", "roofgrey", (-L, L), (-t, t), (z - .02, z), 0, 0)
    for k in (1, -1):
        s.box("ROOF EDGE", "roofgrey", (-L, L), (k * t - .012, k * t + .012), (z - .02, top), 0, 0)
    for k in (1, -1):                                                              # at its ends a low board across, open for the cables
        s.box("ROOF END", "roofgrey", (k * L - .02 * (k > 0), k * L + .02 * (k < 0)), (-t, t), (z - .02, z + .10), 0, 0)
    if not v.near:
        return
    s.both(tube("ROOF EDGE TRIM", "zinc", [(-L, t, top), (L, t, top)], .012, v.pick(8, 5, 3)))
    for x in np.linspace(-L, L, max(2, round(2 * L / .8)) + 1)[1:-1]:
        s.box("ROOF RIB", "roofgrey", (x - .02, x + .02), (-t + .02, t - .02), (z, z + .012), 0, 0)
    s.box("ROOF DUCT", "zinc", (-L + .05, L - .05), (-t + .04, -t + .16), (z, z + .09), .008, 1)
    for k in (1, -1):                                                              # the bundles of cable that come over the bellows, into the duct and to the other side
        for j in range(v.pick(5, 3, 0)):
            y, r = .30 + .07 * j, .021 - .004 * (j % 2)
            s.put(M.hose([(k * (L - .10), y, z + .13), (k * (L - .28), y, z + .12 - .015 * j), (k * (L - .52), .18 + .10 * j, z + .055), (k * (L - .95), t - .10 - .045 * j, z + .030), (k * (L - 1.3), t - .08 - .045 * j, z + .028)], r))
        s.put(rbox("CABLE HOLDER", "zinc", (.05, .46, .035), (k * (L - .16), .44, z + .085), .006, 1))
        for y in (-.36, -.43):
            s.put(M.hose([(k * (L - .10), y, z + .13), (k * (L - .30), y, z + .11), (k * (L - .60), -t + .14, z + .06)], .016))
        s.put(rbox("DAMPER HOLDER", "chassis", (.16, .14, .16), (k * (L - .10), 0, z + .08), .012, 1))
    for x in (-L + .25, L - .25) if v.close else ():
        s.both(revolve("ROOF DRAIN", "dark", [(0, .004), (.035, .004), (.040, 0)], 16, "z").moved(t=(x, t - .10, z)))


def covers(s, A, P, v):
    """The skirt: a dark edge, joints between its sheets, on each a lock with a square hole; a line under the glass."""
    S, L = P.S, P.L
    lo = S.at_z(P.foot)
    edge = box(-L, lo, L, lo + .085)
    for a in P.arches(.004):
        edge = edge - a
    A.panel("BODY SOLE", "chassis", edge, d=.004, r=.003 if v.near else 0, deep=.006)
    if not v.near:
        return
    hi = S.at_z(P.bed + P.sill) - .10
    at = [q for x in P.wheels for q in (x - v.gear_half - .03, x + v.gear_half + .03) if abs(q) < L - .08]
    free = [-L, *sorted(q for x, h in P.doors for q in (x - h - .02, x + h + .02)), L]
    joints = box(-L, hi - .004, L, hi + .004)
    for x, h in P.doors:
        joints = joints - box(x - h - .03, lo, x + h + .03, hi + .1)
    for a, b in zip(free[::2], free[1::2]):
        n = max(1, round((b - a) / 1.7))
        inner = sorted({round(q, 3) for q in [*[a + (b - a) * k / n for k in range(1, n)], *at] if a + .15 < q < b - .15})
        inner = [q for k, q in enumerate(inner) if q in [round(z, 3) for z in at] or all(abs(q - z) > .45 for z in at)]
        P.seams += inner
        for q in inner:
            joints = joints + box(q - .004, lo + .086, q + .004, hi)
            for d in (-.09, .09) if v.close else ():
                y, z = S.yz(hi - .07)
                s.both(revolve("SKIRT LOCK", "zinc", [(0, .005), (.012, .004), (.015, 0)], 12, "y").moved(t=(q + d, float(y), float(z))))
    for a in P.arches(.003):
        joints = joints - a
    A.sheet("SKIRT JOINT", "dark", joints, d=.0009)
    for x in P.wheels if v.wheels != "open" and v.close else ():                  # a slot for the hand in the bogie's cover
        A.panel("SKIRT GRIP", "dark", box(x + .46, lo + .12, x + .64, lo + .16, .018), d=.001, r=0)


def band(A, P, v):
    """What makes one dark band of the panes: black between them and the doors, over the doors and out to the ends."""
    S = P.S
    c = box(-P.L, S.at_z(P.bed + P.sill), P.L, S.at_z(P.bed + P.head))
    for x, h in P.doors:
        c = c - P.door(x, h, .0065)
    for o, *_r in C.openings(P, v):
        c = c - o
    A.sheet("WINDOW BAND", "gloss", c, d=.0016)


def stripes(s, A, P, v):
    """The old one: a moulding under the windows, one along the lower edge, rims round the wheels' openings."""
    S, L = P.S, P.L
    if not v.near:
        return
    for z, h, m in ((P.bed + P.sill - .11, .022, "zinc"), (P.foot + .02, .03, "chassis")):
        c = box(-L, S.at_z(z) - h / 2, L, S.at_z(z) + h / 2)
        for x, q in P.doors:                                                     # nor the short bit between a door and the body's end
            c = c - box(x - q - .03 if x - q > -L + .4 else -L - 1, -1, x + q + .03 if x + q < L - .4 else L + 1, 9)
        for a in P.arches(.02):
            c = c - a
        A.panel("BODY MOULDING", m, c, d=.012, r=.006 if v.close else 0, deep=.014)
    for a in P.arches():
        A.panel("WHEEL RIM", "chassis", (grown(a, .022, 24) - a) ^ box(-L, S.at_z(P.foot), L, 3), d=.008, r=.003 if v.close else 0, deep=.012)
    for x, h in () if v.full else P.doors:                                        # the steps inside, seen through the lower panes
        n = max(1, round((P.bed - P.entry) / .22))
        for k in range(n):
            y = P.S.w - .10 - .26 * (k + .5)
            s.box("INNER STEP", "rail_floor", (x - h + .02, x + h - .02), (y - .13, y + .13), (P.entry + (P.bed - P.entry) * k / n - .02, P.entry + (P.bed - P.entry) * k / n + .012), 0, 0, both=True)


def turn_lamps(s, P, v):
    """Trams drive in the street: amber lamps that blink, on every body one on each side."""
    x = next((x for x in np.arange(P.L - .22, 0, -.05) if all(abs(x - q) >= h + .15 for q, h in P.doors)), None)
    if x is None:
        return
    z = P.bed + P.sill - (.24 if v.wheels != "open" or P.old else .11)
    y = float(P.S.yz(P.S.at_z(z))[0])
    for k, side in ((1, "left"), (-1, "right")):
        p, q = lamp_box("SIDE INDICATOR", f"turn_side.{side}", "indicator", (.12, .020, .045), (x, k * (y + .006), z), (0, k, 0), .008, "lens_amber", function=side)
        s.put(p)
        s.lamps.append(q)


def writing(s, A, P, v):
    """The number and the name over the windows, small print by the doors, the user's logo under the glass."""
    S, L = P.S, P.L
    spots = []
    for x, wide, z, tall in C.blank(P):
        if any(abs(x - q) < v.gear_half + .3 for q in P.wheels) and v.wheels == "open":              # over the wheels' opening
            lo, hi = (.80 if P.old else .68) + .05, P.bed + P.sill - .14
            z, tall = (lo + hi) / 2, .85 * (hi - lo)
        spots.append((x, wide, z, tall))
    spots = [q for q in spots if q[3] > .30] or [(0.0, 2 * L, (P.bed + P.head + S.gutter) / 2, .55 * (S.gutter - P.bed - P.head))]
    x, wide, z, tall = spots[0]
    s.logo += [(k, x, z, min(1.9, wide * .7), tall, None) for k in (1, -1)]
    if not v.near:
        return
    z = (P.bed + P.head + S.gutter) / 2 if not P.old else P.bed + P.head + .13
    y, _z = S.yz(S.at_z(z))
    _ny, nz = S.way(S.at_z(z))
    n = min(1.1, L * .8)
    at, other = L - .18 - n / 2, -L * .30
    if P.old and P.doors:                                                          # over the windows, clear of the doors that reach as high
        free = sorted(((b - a, (a + b) / 2) for a, b in side_city.bays(P, .10)), reverse=True)[:2]
        if free and free[0][0] > .7:
            n, at, other = min(n, free[0][0]), free[0][1], free[-1][1]
    for k in (1, -1):
        s.put(words.strip("number", .085 if not P.old else .07, n, (at if P.old else k * at, k * (float(y) + .001), z), (0, k, float(nz)), name="CAR NUMBER"))
        if L > 2.2 and at != other:
            s.put(words.strip("name", .12 if not P.old else .08, min(2.4, L), (other if P.old else k * other, k * (float(y) + .001), z), (0, k, float(nz)), name="CAR NAME"))
    if not v.close:
        return
    for x, h in P.doors:
        q, zs = x - h - .055, S.at_z(P.bed + P.sill) - .23
        if q > -L + .1:
            A.panel("DOOR FLAP", "tap_red", box(q - .035, zs - .055, q + .035, zs + .055, .008), d=.003, r=.002, deep=.003)


LOOK = (
    Field("panes", "Its windows", (Option("band", "One dark band of glass"), Option("single", "Separate windows"))),
    Number("pane_wide", "Windows' width", .55, 2.6, .05),
    Field("wheels", "Over the wheels", (Option("covered", "Covers"), Option("open", "Open: the wheels in sight"))),
    Field("inside", "Inside", (Option("across", "Seats in fours"), Option("mixed", "Benches and seats in fours"), Option("along", "Benches along the walls"), Option("rows", "Single seats one behind the other", 0), Option("empty", "Empty"))),
    Field("people", "People in it", (Option("few", "A few"), Option("many", "Many"), Option("none", "Nobody"))),
)


def made(own):
    return {**own, "asks": (*own["asks"], "gear_half"), "fields": (*own["fields"], *LOOK, TRIM), "doors": doors, "close": True, "full": True, "says": ("number", "name", "mark"), "version": 2,
            "stand": lambda v: v.top - (0 if old(v.bed) else DEEP)}


MODULE = Body("tram_car", "Tram body", tram, weight=5, mass=lambda v: .75 * v.length,
              **made(carriage(TRAM, length=(2.4, 20.0, .01, 7.0), over=2.2, ranges={"bed": (.28, 1.1), "top": (2.8, 4.0), "across": (1.9, 2.8)},
                              usual={"body_across": 2.4, "body_bed": .36, "body_top": 3.55, "body_pane_wide": 1.5, "gear": "tram", "head": "gangway", "tail": "gangway", "front": "rests", "rear": "rests"})))
