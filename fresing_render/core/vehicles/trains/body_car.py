"""Cars people sit in (task 0905d1): coach, intercity, regional, high speed, double deck, sleeper – one drawing, its choices make the kinds. A shell of one section with real openings;
panes one looks through at seats, tables and people; doors that fit their frames; skirts, boxes or a stepped lower edge under the floor. Sizes and links: ``tasks/0905/REF-looks.md``.

x = 0 its middle, z from the rail. The plain one of ``trains_plain/cars.py`` gives the choices and the names; ``cab_rail`` draws the heads on the same section."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, circle, cross, part, plate, prism, rbox, rect, revolve, rounded, solid, tube
from ..parts import lamp_box
from ..train_frame import Body, Field, Number, Option
from ..trains_plain.cars import COACH, IN, carriage, places as evenly
from . import _inside as I
from ._look import LIMITS, Look, drawn
from ._side import Section, Side, box, grown, union, sharp

TWO_LEAVES = 1.10                              # from this width on a door has two leaves
WALL = .085                                    # from the outer sheet to the lining


def places(v):
    """x of the doors on a side: where the plain car has them, but a low door always in the low part between the bogies – a skirt's step never runs through a door."""
    xs = evenly(v)
    a, m = v.low / 2 - .10 - .42 - v.door_wide / 2, (v.front_x + v.rear_x) / 2
    if (v.entry or v.floor) > v.floor - .12 or a < .3 or not xs:
        return xs
    if len(xs) > 1 and max(abs(x - m) for x in xs) > a:
        return tuple(m + a * (1 - 2 * k / (len(xs) - 1)) for k in range(len(xs)))
    return tuple(min(max(x, m - a), m + a) for x in xs)


def doors(v):
    return tuple((x, v.door_wide, v.entry or v.floor) for x in places(v))


@lru_cache(64)
def section(wide, floor, high, low, decks="one"):
    """The section of a car and of the head before it. A double-decker leans in from the upper windows' lower edge."""
    if high < 3.2:                                                              # a car for a small round tunnel (task 0905d2): nearly round over the waist
        S = Section(wide, high, low, floor, lean=.11, foot=.06, edge=.92, crown=.07, waist=floor + .50, drop=.26)
        S.gutter = high - .19                                                   # the roof's own sheet begins over the doors, which reach round the bend
        return S
    if decks == "two":
        return Section(wide, high, low, floor, lean=.15, foot=.05, edge=.55, crown=.10, waist=1.75)
    return Section(wide, high, low, floor, lean=.075, foot=.045, edge=.50 if high > 3.6 else .40, crown=.10)


class Plan:
    """Where everything of a car is: worked out once, drawn by the functions below. ``steps`` = a coach's own steps at a high floor, ``classes`` = first and second
    written beside the doors, ``proud`` = how far the doors stand out of their place, ``glass`` = a door's pane: over its foot, under its top, half its width by the leaf's
    (one leaf, two) – the city cars of task 0905d2 say it otherwise."""
    steps, classes, proud, glass = True, True, 0.0, (.78, .20, .30, .29)
    way, shut = (.50, 1.98), True                # the opening in the wall at each end: half its width, its height; a door in it

    def wall(self, c):
        """The wall across at an end, from the car's outline."""
        return c

    def slabs(self, x0, x1, half):
        """The floor's pieces: from where to where, half as wide as."""
        return [(x0, x1, half)]

    def arches(self, more=0.0):
        """Openings over the wheels, in the side."""
        return []

    @property
    def ceiling(self):
        return self.high - .30

    def __init__(self, v):
        self.v, self.L, self.two = v, v.length / 2, v.decks == "two"
        self.bed, self.entry, self.high = v.floor, min(v.entry or v.floor, v.floor), v.high
        self.lowdeck = self.bed - self.entry > .12
        self.mid = (v.front_x + v.rear_x) / 2
        self.a = max(0.0, v.low / 2 - .10)                       # half the low part between the bogies
        skirt = v.skirt
        self.top_low = self.bed - .16                            # the lower edge over the bogies
        self.foot = self.top_low if skirt == "open" and not self.lowdeck else max(.32, self.entry - .34) if self.lowdeck else .42
        if self.a < 1.0:
            self.foot = self.top_low
        self.S = section(v.wide, self.bed, v.high, self.foot, v.decks)
        self.doors = [(x, v.door_wide / 2) for x in places(v)]
        self.door_z = (self.entry - .035, self.entry + 1.98)
        self.windows()

    def floor_at(self, x):
        return self.entry if self.lowdeck and abs(x - self.mid) < self.a - .45 else self.bed

    def windows(self):
        """[(x0, x1, z0, z1, floor, deck, group)]: panes; ``group`` = the row between two doors it belongs to."""
        v, L = self.v, self.L
        ends = [-L + .42, *sorted(q for x, h in self.doors for q in (x - h - .20, x + h + .20)), L - .42]
        cuts = [self.mid - self.a + .45, self.mid + self.a - .45] if self.lowdeck else []
        self.panes, self.groups = [], []
        up = self.entry + 2.02 if self.two else 0                # the upper floor
        self.upper = up
        if v.panes == "grilles":
            return
        small = v.panes == "small"
        for a, b in zip(ends[::2], ends[1::2]):
            stops = [a, *[c for c in cuts if a + .5 < c < b - .5], b]
            whole = not self.two and v.panes != "band"
            for p, q in zip(stops[:-1], stops[1:]):
                if q - p < .62:
                    continue
                m = (p + q) / 2
                f = self.floor_at(m)
                if self.two and self.lowdeck and f == self.entry:
                    rows = [(f, f + .74, f + 1.50, 0)]
                elif self.two:
                    rows = [(f, f + .95, f + 1.82, 0)]
                else:
                    hi = self.entry + 1.93 if self.lowdeck else f + 1.72
                    rows = [(f, f + (.72 if whole or not self.lowdeck else .78) + .25 * small, hi, 0)]
                for row in rows:
                    self.row(p, q, *row)
        if self.two and self.lowdeck and self.a > 1.5:           # the upper windows run on over the doors
            self.row(self.mid - self.a + .30, self.mid + self.a - .30, up, up + .70, min(up + 1.38, self.S.gutter - .06), 1)

    @property
    def corner(self):
        """Lines round the corner of a pane: at Normal fewer when there are many of them."""
        return self.v.pick(6, 3 if len(self.panes) < 17 else 2, 1)

    def row(self, p, q, f, z0, z1, deck):
        n = max(1, round((q - p) / (self.v.pane_wide + .24)))
        w, g = (q - p) / n, len(self.groups)
        self.groups.append((p, q, z0, z1, f, deck))
        for k in range(n):
            self.panes.append((p + k * w, p + (k + 1) * w, z0, z1, f, deck, g))

    # ---- outlines
    def shell(self):
        """The whole side without its openings, from the lower edge to the middle of the roof."""
        L, S, e = self.L, self.S, .30
        lo, hi = S.at_z(self.foot), S.at_z(self.top_low)
        if hi - lo < .02:
            return box(-L, lo, L, S.end)
        a0, a1 = self.mid - self.a, self.mid + self.a
        P = [(a0 + e, lo), (a1 - e, lo), (a1, hi), (L, hi), (L, S.end), (-L, S.end), (-L, hi), (a0, hi)]
        r = [.10, .10, .12, 0, 0, 0, 0, .12]
        return cross(rounded(P, r, self.corner))

    def door(self, x, h, more=0.0):
        z0, z1 = self.door_z
        return box(x - h - more, self.S.at_z(z0) - more, x + h + more, self.S.at_z(z1) + more, .07 + more, self.corner)

    def leaf(self, x, h):
        """The leaves of a door and their panes."""
        z0, z1 = self.door_z
        s0, s1 = self.S.at_z(z0), self.S.at_z(z1)
        whole = self.door(x, h)
        cells = [(x - h, x), (x, x + h)] if 2 * h >= TWO_LEAVES else [(x - h, x + h)]
        leaves, panes = [], []
        for p, q in cells:
            gap = .004 if len(cells) > 1 else 0
            leaves.append(whole ^ box(p + gap * (p == x), s0 - 1, q - gap * (q == x), s1 + 1))
            c, w = (p + q) / 2, (q - p) * self.glass[3 if len(cells) > 1 else 2]
            panes.append(box(c - w, s0 + self.glass[0], c + w, s1 - self.glass[1], .075, self.corner))
        return leaves, panes


@drawn
def car(v):
    s = Look(v, LIMITS["body"], 1, drop=("PERSON BOOK", "SEAT ARM", "SEAT POST", "SEAT FOOT", "RACK BRACKET"))
    P = Plan(v)
    A = Side(P.S, v, s.put)
    A.many = len(P.panes) > 12
    L, w = P.L, P.S.w
    s.boxes.append(((2 * L, v.wide, v.high - .30 - P.top_low), (0, 0, (v.high - .30 + P.top_low) / 2)))
    s.boxes.append(((2 * L, v.wide - .70, .30), (0, 0, v.high - .15)))
    if P.top_low - P.foot > .05:
        s.boxes.append(((2 * P.a - .3, v.wide - .04, P.top_low - P.foot), (P.mid, 0, (P.top_low + P.foot) / 2)))
    outside(s, A, P, v)
    ends(s, A, P, v)
    if v.near:
        if v.panes != "grilles":
            inside(s, A, P, v)
        roof(s, A, P, v)
    under(s, A, P, v)
    writing(s, A, P, v)
    return s.ready()


# --------------------------------------------------------------------------------------------- the side
def outside(s, A, P, v):
    S, L = P.S, P.L
    whole = P.shell()
    end = lambda x, _s: np.abs(np.abs(x) - L) < 1e-4                                                              # noqa: E731
    gutter = S.at_z(S.gutter) + .16
    doors = [P.door(x, h) for x, h in P.doors]
    holes = openings(P, v)
    sole = S.at_z(P.foot) + (.12 if P.top_low - P.foot > .1 else .0)
    skin = whole ^ box(-L, sole, L, gutter)
    if v.near:
        skin = skin - union([grown(d, .007) for d in doors]) - union([o for o, *_ in holes])
    rolled = dict(r=.004, deep=.022, skip=end)
    # ---- the painted side; a car's sheets are never quite even
    A.panel("BODY SIDE", "body", skin, wave=.0035 if v.near else 0, zone=1, **rolled)
    if sole > S.at_z(P.foot):
        A.panel("BODY SOLE", "chassis", whole ^ box(-L, -5, L, sole - .004), d=-.004, **rolled)
    A.sheet("ROOF SKIN", "roofgrey", whole ^ box(-L, gutter + (.006 if v.near else 0), L, S.end), wave=.003 if v.near else 0)
    if v.near:
        A.sheet("ROOF JOINT", "dark", box(-L, gutter - .01, L, gutter + .016), d=-.006)
        A.sheet("BODY BACK", "dark", (whole ^ box(-L + .01, S.first + .004, L - .01, gutter)) - union([grown(d, -.03) for d in doors]) - union([grown(o, -.004) for o, *_ in holes]), d=-.020, back=False)
    # ---- a gutter over the doors, a line along the roof's edge
    if v.near:
        g = S.at_z(S.gutter) - .02
        A.panel("RAIN GUTTER", "body", box(-L + .02, g, L - .02, g + .018), d=.010, r=.004, deep=.012, zone=1)
    for (x, h), d in zip(P.doors, doors):
        door(s, A, P, v, x, h, d)
    for o, clear, kind, posts in holes:
        window(s, A, P, v, o, clear, kind, posts)


def openings(P, v):
    """[(the opening in the sheet, the clear parts of its panes, kind, joints)]."""
    S, out, n = P.S, [], P.corner
    if v.panes == "grilles":                                                    # in pairs over the machine room, clear of the doors
        z0, z1, k = P.high - 1.72, P.high - .98, max(2, round((2 * P.L - 2.4) / 3.1))
        for x in np.linspace(-P.L + 1.9, P.L - 1.9, k):
            for a, b in ((x - 1.12, x - .04), (x + .04, x + 1.12)):
                if all(b < q - h - .2 or a > q + h + .2 for q, h in P.doors):
                    o = box(a, S.at_z(z0), b, S.at_z(z1), .03, n)
                    out.append((o, [o], "grille", []))
        return out
    if v.panes == "band":
        for g, (p, q, z0, z1, _f, _d) in enumerate(P.groups):
            o = box(p, S.at_z(z0), q, S.at_z(z1), .10, n)
            ps = [w for w in P.panes if w[6] == g]
            clear = [box(a + (.055 if a > p + .01 else .07), S.at_z(z0) + .075, b - (.055 if b < q - .01 else .07), S.at_z(z1) - .075, .055, n) for a, b, *_ in ps]
            out.append((o, clear, "band", [w[0] for w in ps[1:]]))
        return out
    m = getattr(P, "post", .12) if v.panes == "single" else .16               # half of what stands between two panes
    for i, (a, b, z0, z1, _f, _d, _g) in enumerate(P.panes):
        o = box(a + m, S.at_z(z0), b - m, S.at_z(z1), .10, n)
        out.append((o, [grown(o, -.030, 24) if v.close else sharp(o, -.030)], "white" if v.toilet == "yes" and i == frosted(P) else "single", []))
    return out


def frosted(P):
    """Which pane is the toilet's: the last one before the first door from behind."""
    i = [k for k, w in enumerate(P.panes) if w[5] == 0]
    behind = [k for k in i if any(0 < P.panes[k][0] - (x + h) < .6 for x, h in P.doors)]
    return behind[0] if behind and len(i) > 4 else -1


def window(s, A, P, v, o, clear, kind, posts):
    """A pane in its rubber: the black print round its edge, the clear part, the reveal to the lining behind."""
    if kind == "grille":
        return grille(A, v, o)
    if not v.near:
        A.sheet("WINDOW GLASS", "gloss", o, d=.004)
        return
    b = o.bounds()
    cx, cs = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    cuts = [b[0], *posts, b[2]]

    def bend(x, z):                                                             # every pane a little domed: its mirror image is its own
        i = np.clip(np.searchsorted(cuts, x) - 1, 0, len(cuts) - 2)
        m = (np.asarray(cuts)[i] + np.asarray(cuts)[i + 1]) / 2
        return .011 * (x - m), .010 * (z - cs) + .0016 * np.sin(5 * m)
    c = union(clear)
    glass = grown(o, -.010, 24) if v.close else sharp(o, -.010)
    lines = union([box(x - .0035, b[1], x + .0035, b[3]) for x in posts])
    A.sheet("WINDOW GLASS", "rail_frost" if kind == "white" else "room_pane" if v.full else "glass", c, d=-.005, bend=bend)
    A.sheet("WINDOW PRINT", "frit", glass - c - lines, d=-.005, bend=bend)
    if posts:
        A.sheet("WINDOW JOINT", "rubber", lines, d=-.007)
    A.ring("WINDOW RUBBER", "rubber", grown(o, -.004, 24) if v.close else sharp(o, -.004), [(-.012, -.006), (-.010, .001), (.0, .0035), (.0045, .0005), (.0045, -.014)] if v.close else [(-.011, -.004), (.0045, .002)] if A.many else [(-.011, -.005), (-.002, .003), (.0045, -.010)])
    # ---- the reveal: from the pane back to the lining
    if not A.many and not v.full:
        A.ring("WINDOW REVEAL", "rail_wall", c, [(.004, -.010), (.020, -WALL)])
    if v.close and kind == "single" and b[3] - b[1] > .7 and v.panes == "single":              # the upper part opens inwards on some: a bar across
        z = b[3] - .27
        A.panel("WINDOW BAR", "black", box(b[0] + .03, z - .012, b[2] - .03, z + .012), d=-.012, r=.003, deep=.012)


def grille(A, v, o):
    """An air inlet: a frame, blades that lean out, a dark net behind them. It follows the side's bend."""
    if not v.near:
        A.sheet("SIDE GRILLE", "greypaint", o, d=.004)
        return
    b = o.bounds()
    A.sheet("SIDE GRILLE NET", "dark", o, d=-.045)
    A.ring("SIDE GRILLE FRAME", "zinc", o, [(-.030, -.040), (-.030, .006), (.012, .006), (.012, -.002)] if v.close else [(-.030, .005), (.012, .003)])
    n = v.pick(13, 8, 3)
    for z in np.linspace(b[1], b[3], n + 2)[1:-1]:
        q = box(b[0] + .028, z - .018, b[2] - .028, z + .018)
        A.sheet("SIDE GRILLE BLADE", "greypaint", q, d=lambda x, s, z=z: -.004 - .030 * (s - z + .018) / .036, bend=lambda x, s: (0 * x, .8 + 0 * s))
    x = (b[0] + b[2]) / 2
    A.panel("SIDE GRILLE POST", "greypaint", box(x - .012, b[1] + .02, x + .012, b[3] - .02), d=.002, r=.002 if v.close else 0, deep=.03)


def door(s, A, P, v, x, h, d):
    """A door of one or two leaves in its frame: rubber in the joint, tall panes, buttons, a step below, a lamp over it."""
    S, e = P.S, P.proud
    leaves, panes = P.leaf(x, h)
    if not v.near:
        A.sheet("CAR DOOR", "rail_door", d, d=.003)
        for p in panes:
            A.sheet("DOOR GLASS", "gloss", p, d=.006)
        return
    A.panel("DOOR SEAL", "rubber", grown(d, .008) - grown(d, -.014), d=-.012, r=0)
    for lf, p in zip(leaves, panes):
        A.panel("CAR DOOR", "rail_door", lf - p, d=e - .016, r=.006, deep=.030 + e)
        c = grown(p, -.024, 24)
        if v.full:                                                             # its inner side is ``saloon.doors``'s
            A.sheet("DOOR GLASS PRINT", "frit", grown(p, -.005) - c, d=e - .020)
            A.ring("DOOR GLASS RUBBER", "rubber", grown(p, -.002, 24), [(-.008, -.021), (-.004, -.012), (.004, -.018)], d=e)
            continue
        A.sheet("DOOR GLASS", "glass", c, d=e - .020, bend=lambda q, z, m=(p.bounds()[0] + p.bounds()[2]) / 2: (.02 * (q - m), .006 * (z - 2)))
        A.sheet("DOOR GLASS PRINT", "frit", grown(p, -.005) - c, d=e - .020)
        A.ring("DOOR GLASS RUBBER", "rubber", grown(p, -.002, 24), [(-.008, -.021), (-.004, -.012), (.004, -.018)], d=e)
        A.sheet("DOOR BACK", "rail_door", lf - p, d=-.055, back=True)
        A.ring("DOOR REVEAL", "rail_door", c, [(.004, -.022), (.010, -.055)])
    z0, z1 = P.door_z
    s0 = S.at_z(z0)
    if len(leaves) > 1:                                                        # the finger guard where the leaves meet
        A.panel("DOOR EDGE", "rubber", box(x - .010, s0 + .01, x + .010, S.at_z(z1) - .01), d=e - .014, r=.003 if v.close else 0, deep=.01)
    # ---- the button, at the height the rule wants it: a green ring with a dark middle
    bx = x + (.30 * h if len(leaves) > 1 else -h * .78)
    zb = z0 + 1.0
    if len(leaves) > 1:
        bx = x + .055
    y, _z = S.yz(S.at_z(zb))
    if v.close:
        s.both(revolve("DOOR BUTTON", "mark_green", [(.021, .010), (.030, .008), (.033, 0), (.033, -.014)], 24, "y").moved(t=(bx, float(y) - .002, zb)),
               revolve("DOOR BUTTON", "zinc", [(0, .013), (.018, .012), (.021, .008)], 20, "y").moved(t=(bx, float(y) - .002, zb)))
        if len(leaves) == 1:                                                   # a grab handle in a bowl on a single door
            A.panel("DOOR HANDLE BOWL", "black", box(x + h * .70, s0 + .92, x + h * .90, s0 + 1.12, .03), d=.0005, r=.002, deep=.003)
            q = float(S.yz(s0 + 1.02)[0])
            s.both(tube("DOOR HANDLE", "stainless", [(x + h * .80, q, s0 + .94), (x + h * .80, q + .018, s0 + .97), (x + h * .80, q + .018, s0 + 1.07), (x + h * .80, q, s0 + 1.10)], .009, 8, spline=3))
    # ---- the step under it: a plate with a yellow edge, its box
    zs = z0 - .02
    y = float(S.yz(S.at_z(zs))[0])
    s.box("DOOR STEP", "chassis", (x - h - .02, x + h + .02), (y - .12, y + .035), (zs - .045, zs - .005), .006, 1, both=True)
    s.box("DOOR STEP EDGE", "tap_yellow", (x - h, x + h), (y + .012, y + .0355), (zs - .010, zs - .003), .002, 0, both=True)
    if v.close:
        for k in range(int(2 * h / .10)):
            s.box("DOOR STEP RIB", "stainless", (x - h + .05 + .10 * k, x - h + .11 + .10 * k), (y - .03, y + .008), (zs - .006, zs - .002), 0, 0, both=True)
    if P.steps and P.entry > .95:                                                          # a coach's own steps down to a low platform
        for k, q in enumerate((.36, .72)):
            if zs - q > .45:
                s.box("COACH STEP", "stainless", (x - h + .03, x + h - .03), (y - .30 + .02 * k, y - .02), (zs - q - .02, zs - q), .005, 1, both=True)
                s.both(M.slab("COACH STEP SIDE", "chassis", [(y - .30, zs - q - .02), (y - .02, zs - q - .02), (y - .02, zs - q + .06), (y - .30, zs - .03)], FRONT, x - h + .01, x - h + .02, 0),
                       M.slab("COACH STEP SIDE", "chassis", [(y - .30, zs - q - .02), (y - .02, zs - q - .02), (y - .02, zs - q + .06), (y - .30, zs - .03)], FRONT, x + h - .02, x + h - .01, 0))
    # ---- the lamp that says it opens
    zl = S.at_z(z1) + .10
    if zl < S.at_z(S.gutter) - .05 and v.close:
        A.panel("DOOR SIGNAL", "lens_red", box(x - .055, zl - .016, x + .055, zl + .016, .012, 3), d=.012, r=.004, deep=.013)


# --------------------------------------------------------------------------------------------- the ends
def ends(s, A, P, v):
    """The wall across at each end, with the passage's opening; a dark frame round it."""
    S, L = P.S, P.L
    q = S.rows(v.pick(.002, .005, .02), v.pick(9, 15, 40))
    q = q[q >= S.at_z(P.top_low)] if P.top_low > P.foot else q
    y, z = S.yz(np.unique(np.r_[S.at_z(P.top_low), q]))
    ring = np.concatenate([np.stack([y, z], 1), np.stack([-y, z], 1)[::-1]])
    wall = cross(ring)
    zf = P.bed
    a, h = P.way
    way, wall = m3box(-a, zf - .02, a, zf + h, .10), P.wall(wall)
    if v.near:
        wall = grown(wall, -.004, 8) - way
    for k in (1, -1):
        x0, x1 = (L - .035, L) if k > 0 else (-L, -L + .035)
        s.put(solid("END WALL", "chassis" if v.near else "dark", prism(wall, FRONT, x0, x1), 30))
        if v.near and not v.full:                                              # the lining's own wall behind it, and a door with a pane
            s.put(solid("END LINING", "rail_wall", prism(grown(wall, -.06, 8) - m3box(-a + .08, zf, a - .08, zf + h - .03, .06), FRONT, k * L - k * .09 - .01, k * L - k * .09 + .01), 30))
            if not P.shut:
                continue
            pane = m3box(-.27, zf + .75, .27, zf + 1.75, .06)
            leaf = m3box(-.43, zf, .43, zf + 1.96, .05)
            s.put(solid("PASSAGE DOOR", "rail_shell", prism(leaf - pane, FRONT, k * L - k * .06 - .015, k * L - k * .06 + .015), 30), solid("PASSAGE GLASS", "glass", prism(pane, FRONT, k * L - k * .06 - .002, k * L - k * .06 + .002), 30))


def m3box(y0, z0, y1, z1, r):
    return box(y0, z0, y1, z1, r, 4)


# --------------------------------------------------------------------------------------------- inside
def inside(s, A, P, v, sit=None, screens=None):
    """``sit`` and ``screens`` = another car's own seats and what stands at its doors."""
    S, L, out = P.S, P.L, []
    put, close = out.append, v.close
    holes = openings(P, v)
    if v.full:                                                                 # a room one can stand in (task 0905h)
        from .saloon import fill
        return fill(s, A, P, v, holes)
    top = S.at_z(S.gutter)
    # ---- the lining with the same openings
    cz, s1 = P.ceiling, top + .10
    if not P.classes:                                                          # up to where it meets the ceiling: an old roof's edge is wide
        q = np.linspace(top - .3, S.end, 200)
        s1 = float(q[min(199, int(np.argmax(S.yz(q)[1] - WALL * S.way(q)[1] >= cz + .006)))])
    lining = box(-L + .09, S.at_z(P.entry if P.lowdeck else P.bed) - .02, L - .09, s1)
    if P.lowdeck:
        lining = lining - union([box(-L, 0, P.mid - P.a + .45, S.at_z(P.bed) - .02), box(P.mid + P.a - .45, 0, L, S.at_z(P.bed) - .02)])
    for a in P.arches():
        lining = lining - a
    lining = lining - union([grown(c, .018) for _o, cs, *_ in holes for c in cs]) - union([grown(P.door(x, h), -.02) for x, h in P.doors])
    A.sheet("INNER WALL", "rail_wall", lining, d=-WALL, back=True)
    y = S.half(cz) - .05 if P.classes else float(S.yz(s1)[0] - WALL * S.way(s1)[0]) + .006
    s.put(plate("CEILING", "rail_wall", [(-y, cz), (y, cz), (y, cz + .012), (-y, cz + .012)], FRONT, -L + .09, L - .09))
    # ---- floors
    inner = v.wide / 2 - WALL + .01
    a0, a1 = P.mid - P.a + .45, P.mid + P.a - .45
    slab = lambda x0, x1, z, half=inner: s.box("FLOOR", "rail_floor", (x0, x1), (-half, half), (z - .05, z), 0, 0)      # noqa: E731
    if P.lowdeck:
        slab(a0, a1, P.entry)
        for x0, x1, k in ((-L + .09, a0, 1), (a1, L - .09, -1)):
            if x1 - x0 > .1:
                slab(x0, x1, P.bed)
                x = x1 if k > 0 else x0
                s.box("FLOOR RISER", "rail_shell", (x - .01, x + .01), (-inner, inner), (P.entry - .02, P.bed), 0, 0)
                out.extend(I.steps(P.entry, P.bed, x, k, .32, v))
    else:
        for x0, x1, half in P.slabs(-L + .09, L - .09, inner):
            slab(x0, x1, P.bed, half)
    if P.two:
        lo, hi = (a0, a1) if P.lowdeck else (-L + .09, L - .09)
        s.box("UPPER FLOOR", "rail_floor", (lo, hi), (-S.half(P.upper) + WALL, S.half(P.upper) - WALL), (P.upper - .03, P.upper), 0, 0)
        s.box("LOWER CEILING", "rail_wall", (lo, hi), (-S.half(P.upper) + WALL, S.half(P.upper) - WALL), (P.upper - .10, P.upper - .03), 0, 0)
    # ---- lamps along the ceilings
    rows = [(cz, -L + .3, L - .3)] + ([(P.upper - .10, a0 + .1, a1 - .1)] if P.two and P.lowdeck else [])
    for i, (z, x0, x1) in enumerate(rows):
        for k, yy in enumerate((.62, -.62)):
            p, q = lamp_box("CEILING LIGHT", f"inside_{i}{k}", "inside", (x1 - x0, .13, .03), ((x0 + x1) / 2, yy, z - .012), (0, 0, -1), .004, "white_lamp")
            s.put(*(P.ceiling_lamps(p, x0, x1, yy, z) if hasattr(P, "ceiling_lamps") else [p]))
            s.lamps.append(q)
    (sit or seating)(P, v, out)
    (screens or partitions)(P, v, out)
    s.put(*[p for p in I.merged(out)])


def zones(P):
    """The rows people sit in: [(x0, x1, floor, deck)], free of the doors."""
    got = {}
    for a, b, _z0, _z1, f, deck, g in P.panes:
        r = got.setdefault((g, f, deck), [a, b])
        r[0], r[1] = min(r[0], a), max(r[1], b)
    return [(a, b, f, d) for (g, f, d), (a, b) in sorted(got.items())]


def seating(P, v, out):
    kind, close = v.inside, v.close
    if kind == "empty":
        return
    cloth = "rail_first" if kind == "first" else "rail_seat"
    wide = .56 if kind == "first" else .455
    wall = P.S.w - WALL - .02
    full = {"none": 0, "few": .22, "many": .62}[v.people]
    rng = np.random.default_rng(int(v.length * 100) + 7)
    seats, foots, folk, tables = [], [], [], []
    for x0, x1, f, deck in zones(P):
        if kind == "beds" and deck == 0:
            beds(P, v, out, x0, x1, f, full, rng)
            continue
        a, b = x0 + .10, x1 - .10
        half = wall if deck == 0 else min(wall, P.S.half(f + .9) - WALL - .02)
        left = [half - wide / 2, half - 1.5 * wide]
        right = [-half + wide / 2] if kind == "first" else [-half + wide / 2, -half + 1.5 * wide]
        bay = 2.0 if kind in ("first", "dining") else 1.72
        n = max(1, round((b - a) / bay)) if b - a > 1.5 else 0
        if not n:
            for y in (*left, *right):
                seats.append((a + .10, y, f, 1))
            continue
        w = (b - a) / n
        for k in range(n):
            p, q = a + k * w, a + (k + 1) * w
            for y in (*left, *right):
                seats += [(p + .115, y, f, 1), (q - .115, y, f, -1)]
            foots += [(p + .13, sgn * (half - wide), f, 1) for sgn in (1, -1)] + [(q - .13, sgn * (half - wide), f, -1) for sgn in (1, -1)]
            if kind in ("dining", "first") or k % 2 == 0:
                tables += [((p + q) / 2, half + .01, f, 1), ((p + q) / 2, -half - .01, f, -1)]
        if v.near and (deck or not P.two):
            z = f + 1.80 if deck == 0 else f + 1.45
            if z < P.high - .42 and not P.two:
                for sgn in (1, -1):
                    for r in I.rack(v, a, b, P.S.half(z) - WALL, z):
                        out.append(r if sgn > 0 else r.mirrored())
    out += I.many(I.seat(v, wide, cloth, soft=kind == "first"), seats, 22000 if v.close else 0) + I.many(I.foot(v), foots, 6000)
    out += I.many(I.table(v, .95 if kind in ("dining", "first") else .34), tables, 3500)
    if full:
        kinds = [[] for _ in range(v.pick(6, 3, 1))]
        for k, (x, y, z, way) in enumerate(seats):
            if rng.random() < full:
                kinds[int(rng.integers(len(kinds)))].append((x + .02 * way, y, z, way))
        for k, at in enumerate(kinds):
            out += I.many(I.person(k * 5 + 1, close), at)


def beds(P, v, out, x0, x1, f, full, rng):
    """Compartments on the right, a corridor on the left: walls across, bunks with linen, a ladder, curtains drawn aside."""
    wall = P.S.w - WALL - .02
    cells = [(max(a, x0), min(b, x1)) for a, b, *_r in P.panes if min(b, x1) - max(a, x0) > .9] or [(x0, x1)]          # one behind every window
    out.append(rbox("COMPARTMENT WALL", "rail_wood", (x1 - x0, .03, 2.1), ((x0 + x1) / 2, .52, f + 1.05), 0, 0))
    out.append(tube("CORRIDOR RAIL", "stainless", [(x0 + .1, wall - .03, f + .95), (x1 - .1, wall - .03, f + .95)], .014, v.pick(8, 4, 3)))
    for x in sorted({round(q, 3) for c in cells for q in c}):
        out.append(rbox("COMPARTMENT WALL", "rail_wood", (.03, wall + .52, 2.1), (x, (.52 - wall) / 2, f + 1.05), 0, 0))
    soft = (lambda *a: rbox(*a)) if v.close else lambda *a: rbox(*a[:4], 0, 0)                     # from further off the bunks are plain boxes
    for k, (a, b) in enumerate(cells):
        w, c = b - a, (a + b) / 2
        # ---- its door to the corridor: light, with a mirror strip, a pull and a small number plate
        out += [soft("COMPARTMENT DOOR", "rail_shell", (.70, .012, 1.98), (b - .50, .541, f + 1.0), .004, 0), soft("COMPARTMENT DOOR", "rail_wall", (.60, .012, 1.88), (b - .50, .546, f + 1.0), .004, 0),
                *([soft("COMPARTMENT PLATE", "black", (.10, .008, .10), (b - .97, .539, f + 1.55), .002, 0), soft("COMPARTMENT PULL", "stainless", (.03, .03, .28), (b - .78, .565, f + 1.02), .008, 1)] if v.close else [])]
        for z in (.45, 1.15, 1.80):
            out += [soft("BUNK", "rail_shell", (.72, 1.78, .05), (a + .39, -wall + .92, f + z), .01, 1), soft("BUNK LINEN", "rail_linen", (.68, 1.74, .10), (a + .39, -wall + .92, f + z + .07), .03, 1),
                    soft("BUNK PILLOW", "rail_linen", (.50, .32, .11), (a + .39, -wall + .22, f + z + .16), .04, 1), soft("BUNK COVER", "rail_seat", (.70, 1.05, .03), (a + .39, -wall + 1.24, f + z + .13), .01, 1)]
        out += [tube("BUNK LADDER", "stainless", [(a + .80, -wall + y, f), (a + .80, -wall + y, f + 1.85)], .012, v.pick(8, 4, 3)) for y in (1.45, 1.78)]
        for sgn, far in ((1, .20), (-1, .20)) if k % 4 != 2 else ((1, .20), (-1, .62)):                   # a curtain in folds at both sides; one here and there half drawn
            x = c + sgn * (w / 2 - .20)
            gap, r = (.065, .036) if v.close else (.10, .055)
            for i in range(max(2, round(far / gap))):
                out.append(tube("CURTAIN", "rail_seat", [(x - sgn * i * gap, -wall + .02 + r * .7, f + .72), (x - sgn * i * gap, -wall + .02 + r * .7, f + 2.0)], r, v.pick(8, 4, 3)))
        if full and rng.random() < .6:
            out += I.many(I.person(k * 5 + 2, v.close), [(c + .1, .80, f - .10, 1)])


def partitions(P, v, out):
    """At every door: a glass screen on a low wall at each side, a post to hold on to; bins."""
    wall = P.S.w - WALL - .02
    for x, h in P.doors:
        f = P.floor_at(x)
        for sgn in (1, -1):
            q = x + sgn * (h + .13)
            if abs(q) > P.L - .3:
                continue
            for side in (1, -1):
                out += [rbox("SCREEN WALL", "rail_wall", (.035, .86, .82), (q, side * (wall - .43), f + .41), .01, 1), rbox("SCREEN GLASS", "clear", (.008, .82, .85), (q, side * (wall - .43), f + 1.26), 0, 0),
                        tube("GRAB POST", "stainless", [(q, side * (wall - .88), f + .02), (q, side * (wall - .88), f + min(2.0, P.high - f - .35))], .017, 8)]


# --------------------------------------------------------------------------------------------- the roof, under the floor
def roof(s, A, P, v):
    """Weld seams across, flat ribs along the roof's edge, a cable duct."""
    S, L = P.S, P.L
    n = max(3, round(2 * L / 2.6))
    lo = S.at_z(S.gutter) + .20
    for x in np.linspace(-L, L, n + 1)[1:-1]:
        A.panel("ROOF SEAM", "roofgrey", box(x - .014, lo, x + .014, S.end), d=.006, r=.003 if v.close else 0, deep=.006)
    for y in (.95, .70):
        k = S.s[np.searchsorted(-S.P[:, 0][::1], -y)] if y < S.P[:, 0].max() else lo
        if k > lo:
            A.panel("ROOF RIB", "roofgrey", box(-L + .05, k - .010, L - .05, k + .010), d=.010, r=.003 if v.close else 0, deep=.010)
    if v.near and L > 4:                                                         # flat covers in the roof, screwed down
        for x in np.arange(-L + 2.2, L - 1.6, 4.4):
            up = .012 if P.classes else .026                                             # a city car's stand out: a dark joint round them, screws at the edge
            if not P.classes and v.close:
                A.panel("ROOF COVER GAP", "dark", box(x - .57, S.end - .64, x + .57, S.end - .08, .06), d=.004, r=0)
                A.panel("ROOF COVER LOCK", "zinc", union([box(x + a - .014, S.end - b - .014, x + a + .014, S.end - b + .014, .013) for a in (-.48, 0, .48) for b in (.17, .55)]), d=up + .004, r=0)
            A.panel("ROOF COVER", "roofgrey", box(x - .55, S.end - .62, x + .55, S.end - .10, .05), d=up, r=.004 if v.close else 0, deep=up)


def under(s, A, P, v):
    """What hangs below: behind a full skirt nothing is seen but its hatches; else the frame, boxes with doors and louvres, tanks, pipes."""
    S, L, w = P.S, P.L, P.S.w
    zb = P.top_low
    low = [(x - v.gear_half - .06, x + v.gear_half + .06) for x in sorted((v.front_x, v.rear_x))] if getattr(P, "housings", tuple)() else []
    q = [-L + .04, *(min(L - .04, max(-L + .04, e)) for r in low for e in r), L - .04]
    for a, b in zip(q[::2], q[1::2]):
        if b - a > .02:
            s.box("UNDER FLOOR", "dark", (a, b), (-w + .10, w - .10), (zb - .01, zb + .015), 0, 0)
    for r in low:                                                            # wheels and springs that reach higher than this floor's underside: over them it is thin, open under the boxes
        for a, b, half in P.slabs(max(-L + .04, r[0]), min(L - .04, r[1]), w - .10):
            s.box("UNDER FLOOR", "dark", (a, b), (-half + .012, half - .012), (P.bed - .046, P.bed - .034), 0, 0)
    a0, a1 = P.mid - P.a, P.mid + P.a
    if zb - P.foot > .05:                                                    # the low part's belly and its two ends
        s.box("LOW BELLY", "dark", (a0 + .32, a1 - .32), (-w + .07, w - .07), (P.foot + .004, P.foot + .03), 0, 0)
        for x, k in ((a0 + .16, 1), (a1 - .16, -1)):
            s.put(M.slab("LOW END", "chassis", [(x - k * .14, zb), (x + k * .16, P.foot + .01), (x + k * .19, P.foot + .01), (x - k * .11, zb)], SIDE, -w + .05, w - .05, 0))
        if not v.near:
            return
        for x0, x1 in ((-L + .03, a0 + .02), (a1 - .02, L - .03)):          # the frame over the bogies
            if x1 - x0 > .2:
                s.box("SOLE BAR", "chassis", (x0, x1), (w - .30, w - .09), (zb - .09, zb + .004), .008, 1, both=True)
        beside(s, v, P, zb)
        lo, hi = S.at_z(P.foot) + .15, S.at_z(P.entry if P.lowdeck else P.top_low) - .06
        if hi - lo > .16 and v.close:                                         # hatches in the skirt with their locks
            step = 1.32
            for x in np.arange(a0 + .75, a1 - 1.6, step):
                if any(abs(x + .55 - q) < h + .75 for q, h in P.doors):
                    continue
                A.panel("SKIRT HATCH GAP", "dark", box(x - .006, lo - .006, x + 1.106, hi + .006, .03), d=.0008, r=0)
                A.panel("SKIRT HATCH", "body", box(x, lo, x + 1.10, hi, .026), d=.002, r=.003, deep=.003, zone=1)
                for q in (x + .16, x + .94):
                    y = float(S.yz(hi - .05)[0])
                    s.both(revolve("SKIRT LOCK", "zinc", [(0, .005), (.012, .004), (.015, 0)], 12, "y").moved(t=(q, y, hi - .05)))
        return
    # ---- the frame's side bar
    s.box("SOLE BAR", "chassis", (-L + .03, L - .03), (w - .20, w - .055), (zb - .11, zb + .004), .008, 1, both=True)
    if v.near:
        for x in np.arange(-L + .6, L - .4, 1.5):
            s.box("SOLE RIB", "chassis", (x - .005, x + .005), (w - .19, w - .050), (zb - .10, zb), 0, 0, both=True)
    if P.a < 1.6:
        return
    kinds = ("battery", "louvre", "tank", "doors", "louvre", "battery")
    n = max(2, min(6, round((2 * P.a - .6) / 2.05)))
    pitch = (2 * P.a - .5) / n
    for k in range(n):
        x = a0 + .25 + (k + .5) * pitch
        if any(abs(x - q) < h + .1 for q, h in P.doors):
            continue
        locker(s, v, kinds[k % 6], x, pitch / 2 - .13, zb - .115, w, k)
    if v.near:
        for y, r, m in ((.50, .020, "galv"), (.42, .013, "copper"), (-.46, .020, "galv")):
            s.put(tube("PIPE", m, [(a0, y, zb), (a0, y, zb - .055), (a0 + .035, y, zb - .09), (a1 - .035, y, zb - .09), (a1, y, zb - .055), (a1, y, zb)], r, v.pick(8, 5, 3)))


def beside(s, v, P, zb):
    """Before and behind each bogie, where daylight showed: a wall of sheet across, a sand box with its hose on each side, an air tank, pipes and cables along the middle."""
    w, L = P.S.w, P.L
    for x, k in ((v.front_x, 1), (v.rear_x, -1)):
        far, reach = k * L - x, v.gear_half + .16                              # from the bogie's middle to the car's end; what the bogie needs
        for d in (1, -1):                                                      # towards the car's end, towards its middle
            room = far * k - reach if d > 0 else abs(x - (P.mid + k * P.a)) - reach
            if room < .34 or abs(x) > L - .3:
                continue
            q, half = x + k * d * (reach + min(room, .9) / 2), min(room, .9) / 2 - .06
            s.box("BOGIE WALL", "dark", (q + k * d * (half - .02), q + k * d * half), (-w + .16, w - .16), (max(.46, zb - .52), zb), 0, 0)
            if half > .13:
                s.box("SAND BOX", "chassis", (q - min(.17, half), q + min(.17, half)), (w - .52, w - .17), (zb - .40, zb - .02), .015, 1, both=True)
                if v.close:
                    s.box("SAND BOX LID", "greypaint", (q - .09, q + .09), (w - .175, w - .163), (zb - .20, zb - .06), .004, 0, both=True)
                    for y in (w - .35, -w + .35):
                        s.put(tube("SAND HOSE", "rubber", [(q, y, zb - .40), (q - k * d * .05, y, zb - .50), (q - k * d * .16, y * .93, zb - .58)], .018, 7, spline=3))
        for y, r, m in ((.40, .018, "galv"), (.33, .012, "copper"), (-.38, .024, "blackpaint")):
            s.put(tube("PIPE", m, [(max(-L + .1, x - 2.0), y, zb - .05), (min(L - .1, x + 2.0), y, zb - .05)], r, v.pick(7, 4, 3)))


def locker(s, v, kind, x, half, top, w, k):
    """One thing under the floor, between hangers: a box with doors, one with louvres, two air tanks."""
    low = min(1.0, max(.3, (top - .12) / .54))                                 # a car close over the rail has less room (task 0905d2)
    if kind == "tank" and v.near:
        for y in (w - .42, -w + .42):
            r = .19 * low
            s.put(revolve("AIR TANK", "blackpaint", [(0, -half), (r * .6, -half + .02), (r * .93, -half + .07), (r, -half + .13), (r, half - .13), (r * .93, half - .07), (r * .6, half - .02), (0, half)], v.pick(28, 14, 7), "x").moved(t=(x, y, top - .26 * low)))
            for q in (-half * .6, half * .6):
                s.put(tube("TANK STRAP", "galv", [(x + q, y + (r + .004) * math.cos(t), top - .26 * low + (r + .004) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, v.pick(20, 10, 5))[:-1]], .007, 5, closed=True),
                      rbox("TANK HANGER", "chassis", (.05, .05, .235), (x + q, y, top - .0125), 0, 0))
        return
    h = (.52, .46, .40)[k % 3] * low
    s.box("UNDERFLOOR BOX", "chassis", (x - half, x + half), (-w + .16, w - .16), (top - h, top), .02, 2)
    if not v.near:
        return
    y = w - .16
    for q in (-half * .8, half * .8):
        s.box("BOX HANGER", "chassis", (x + q - .025, x + q + .025), (y - .06, y + .012), (top - .10, top + .10), .003, 0, both=True)
    m = 2 if half > .6 else 1
    for i in range(m):
        c, e = x - half + (i + .5) * 2 * half / m, half / m - .03
        s.both(M.slab("BOX DOOR", "chassis", rect(c - e, top - h + .04, c + e, top - .04, .02, v.pick(3, 1, 0)), SIDE, y, y + .012, v.pick(.003, 0, 0), seg=1))
        if kind == "louvre":
            for z in np.linspace(top - h + .10 * low, top - .10 * low, max(2, round(v.pick(9, 5, 2) * low))):
                s.both(M.slab("BOX LOUVRE", "greypaint", [(y + .012, z + .012), (y + .024, z - .012), (y + .026, z - .009), (y + .014, z + .015)], FRONT, c - e + .05, c + e - .05, 0))
        elif v.close:
            for q in (c - e * .55, c + e * .55):
                s.both(rbox("BOX LATCH", "zinc", (.05, .014, .022), (q, y + .018, top - .09), .004, 1), rbox("BOX HINGE", "zinc", (.07, .012, .018), (q, y + .015, top - h + .05), .004, 0))
            s.both(M.slab("BOX SIGN", "tap_yellow", [(c - .035, top - h / 2 - .03), (c + .035, top - h / 2 - .03), (c, top - h / 2 + .032)], SIDE, y + .012, y + .0132, 0))


# --------------------------------------------------------------------------------------------- what is written on it
def writing(s, A, P, v):
    """The number and the name on the lower band; the class beside every door, small print low down; the user's own logo where the side is free."""
    S, L = P.S, P.L
    spots = blank(P)
    if spots:
        x, wide, z, tall = spots[0]
        s.logo += [(k, x, z, min(2.6, wide * .8), tall, None) for k in (1, -1)]                 # None = laid on the skin: this side is bent
    if not v.near:
        return
    zn = min(P.S.at_z(P.foot) + .06, 1.4) if P.top_low - P.foot > .1 else P.top_low + .09
    ink = "white" if P.top_low - P.foot > .1 else "auto"
    at, zn = getattr(P, "number", None) or (None, zn)
    for sgn in (1, -1):
        y = float(S.yz(S.at_z(zn))[0])
        s.put(words.strip("number", .075, 1.6 if at is None else .60, (sgn * -P.a * .62 + P.mid if at is None else at, sgn * (y - (.003 if ink == "white" else -.001)), zn), (0, sgn, 0), ink, name="CAR NUMBER"))
        if len(spots) > 1:
            x, wide, z, _t = spots[1]
            y = float(S.yz(S.at_z(z))[0])
            s.put(words.strip("name", .16, min(3.0, wide), (x, sgn * (y + .001), z), (0, sgn, 0), name="CAR NAME"))
    if not v.close:
        return
    cls = "1" if v.inside == "first" else "2"
    for x, h in P.doors if P.classes else ():
        z = P.door_z[1] - .22
        q = x + h + .13
        zs = S.at_z(z)
        A.panel("CLASS SIGN", "wear_blue", box(q - .085, zs - .03, q + .085, zs + .20, .02), d=.0012, r=.0008, deep=.001)          # a sign of its own: read on any paint
        y = float(max(S.yz(np.linspace(zs, zs + .17, 5))[0])) + .0015                                                            # (the wall bends: the letter stands clear of it from foot to top)
        for sgn in (1, -1):
            R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
            for p in M.letters(cls, .14, "rail_linen", weight=.15):
                b = p.V[:, 0].mean()
                s.put(p.moved(R, (q + sgn * b, sgn * y, z + .018)))
    for x, h in P.doors:
        # ---- beside the door: a flap over the emergency handle, a small notice under it
        off, e, up = getattr(P, "flap", (.13, .060, 1.42))                          # how far from the door, half its width, its height
        q = x - h - off
        zs = S.at_z(P.door_z[0]) + up
        if q > -P.L + .15:
            A.panel("DOOR FLAP GAP", "dark", box(q - e - .006, zs - .081, q + e + .006, zs + .081, .015), d=.0006, r=0)
            A.panel("DOOR FLAP", "tap_red", box(q - e, zs - .075, q + e, zs + .075, .012), d=.003, r=.002, deep=.003)
            A.panel("DOOR NOTICE", "tap_yellow", box(q - e * .75, zs - .185, q + e * .75, zs - .105, .006), d=.0012 if P.classes else .0030, r=.0006, deep=.001)


def blank(P):
    """Free places under the windows: [(x, width, z, height)], the widest first."""
    edges = [-P.L + .4, *sorted(q for x, h in P.doors for q in (x - h - .25, x + h + .25)), P.L - .4]
    out = []
    for a, b in zip(edges[::2], edges[1::2]):
        if P.lowdeck or P.top_low - P.foot > .1:
            a, b = max(a, P.mid - P.a + .4), min(b, P.mid + P.a - .4)
        tops = [z0 for p, q, z0, *_r in P.panes if q > a + .02 and p < b - .02] or [P.high - 1.72] * (P.v.panes == "grilles")
        if b - a < .9 or not tops:
            continue
        lo, hi = P.foot + .20, min(tops) - .07
        out.append(((a + b) / 2, b - a, (lo + hi) / 2, min(.62, .8 * (hi - lo))))
    return sorted(out, key=lambda q: (-round(q[1], 1), -q[0]))


LOOK = (
    Field("panes", "Its windows", (Option("single", "Separate windows"), Option("band", "One dark band of glass"), Option("small", "Small and high"), Option("grilles", "None: air grilles, a machine room"))),
    Number("pane_wide", "Windows' width", .55, 2.2, .05),
    Field("skirt", "Under the floor", (Option("open", "Open: boxes and tanks"), Option("full", "Smooth skirts"))),
    Field("inside", "Inside", (Option("second", "Seats two and two"), Option("first", "First class, two and one"), Option("dining", "Restaurant"), Option("beds", "Sleeping compartments"), Option("empty", "Empty"))),
    Field("people", "People in it", (Option("few", "A few"), Option("many", "Many"), Option("none", "Nobody"))),
    Field("toilet", "Toilet window", (Option("no", "None"), Option("yes", "A white pane"))),
)


def made(**own):
    d = carriage(COACH, **own)
    d["usual"] = {"body_pane_wide": 1.35, **d["usual"]}
    d["doors"] = doors
    return {**d, "asks": (*d["asks"], "gear_half"), "fields": (*d["fields"], *LOOK), "close": True, "says": ("number", "name", "mark"), "version": 2}


MODULES = (
    Body("car", "Passenger car", car, weight=6, mass=lambda v: 1.15 * v.length, **made(length=(6.0, 30.0, .01, 26.4), over=3.7, usual={"body_across": 2.83, "body_bed": 1.25, "body_top": 4.05, "gear": "coach", **IN})),
    Body("car_double", "Passenger car, two decks", car, weight=4, mass=lambda v: 1.4 * v.length,
         **made(length=(12.0, 30.0, .01, 26.8), over=3.9, usual={"body_across": 2.95, "body_bed": 1.15, "body_top": 4.65, "body_decks": "two", "body_entry": .6, "gear": "coach", **IN})),
)
