"""The crew's cab of a track machine (task 0907b): a house of flat sheets with two panes in front, a side window, and behind it a place under the roof with a ladder on both sides
and the door. Two fronts: nearly upright with round lamps, or leaning back with bevelled corners and a dark mask. x = 0 where it meets the body, z from the rail."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ..kit import FRONT, SIDE, TOP, cross, prism, rbox, rect, rounded, solid, tube
from ..train_frame import Field, Head, Number, Option
from ._look import LIMITS, drawn
from ._works import RAIL_MAT, Works, turned_by

ROOFS = (("grey", "Dark grey"), ("white", "White"), ("body", "As the body"))
ROOF_MAT = {"grey": "roofgrey", "white": "plate_white", "body": "body"}
SKIRT = .24                                     # its sheets hang so far below the floor
LONG = 2.6                                      # its length when nobody says
BAY = .80                                       # the place behind the cab where one climbs up


def section(wide, floor, high, skirt=SKIRT, r=.045, n=4):
    """The outline of a track machine's house: upright sides, a roof that slopes twice."""
    w, b = wide / 2, floor - skirt
    return rounded([(-w, b), (w, b), (w, high - .40), (w - .30, high - .085), (0, high), (-(w - .30), high - .085), (-w, high - .40)], [0, 0, r, r, r, r, r], n)


def roof_sheet(s, wide, floor, high, x0, x1, mat, name="ROOF SHEET", out=.016):
    """The roof's own sheet over the house, a little proud of it, with a lip along both sides."""
    c = cross(section(wide, floor, high, n=s.v.pick(4, 2, 1)))
    band = (c.offset(out, M.m3.JoinType.Miter, 2.0) - c.offset(-.002)) ^ cross(rect(-wide, high - .47, wide, high + 1, 0))
    s.put(solid(name, mat, prism(band, FRONT, min(x0, x1), max(x0, x1)), 30))
    if s.v.near:
        for k in (1, -1):
            s.slab("ROOF GUTTER", mat, rect(k * (wide / 2 + .010), high - .485, k * (wide / 2 + .045), high - .468, 0) if k > 0 else rect(-(wide / 2 + .045), high - .485, -(wide / 2 + .010), high - .468, 0), FRONT, x0, x1, 0)


class Front:
    """The lines of one of the two fronts: ``side`` = the side view, ``plan`` = from above, ``at(z)`` = where the front's face is at a height."""
    def __init__(self, v):
        self.L, self.w, self.f, self.h, self.style = v.long or LONG, v.wide / 2, v.floor, v.high, v.front
        L, f, h = self.L, self.f, self.h
        b = f - SKIRT
        self.belt = f + .88
        if self.style == "raked":
            self.low, self.top, self.bevel = L - .16, L - .66, (.62, .40)
            self.line = [(L - .16, b), (L - .16, b + .30), (L, self.belt - .16), (L - .010, self.belt), (self.top, h)]
        else:
            self.low, self.top, self.bevel = L - .06, L - .17, (.30, .10)
            self.line = [(L - .06, b), (L - .06, b + .30), (L, self.belt - .10), (L, self.belt), (self.top, h)]
        self.side = [(0, b), *self.line, (0, h)]
        a, d = self.bevel
        self.plan = [(0, -self.w), (L - a, -self.w), (L, -(self.w - d)), (L, self.w - d), (L - a, self.w), (0, self.w)]

    def at(self, z):
        return float(np.interp(z, [q[1] for q in self.line], [q[0] for q in self.line]))

    def half(self, z):
        """Half the front face's width at a height."""
        a, d = self.bevel
        return self.w - d * np.clip((self.at(z) - (self.L - a)) / a, 0, 1)

    def pane(self):
        """The plane the two panes lie in: (frame, place)."""
        a, b = np.array([self.at(self.belt), 0, self.belt]), np.array([self.top, 0, self.h])
        return M.plane(a, (0, 1, 0), b - a)

    def lower(self):
        z0, z1 = self.f - SKIRT + .30, self.line[2][1]
        a, b = np.array([self.at(z0), 0, z0]), np.array([self.at(z1), 0, z1])
        return M.plane(a, (0, 1, 0), b - a)


def _solid(q: Front, inset=0.0, r=.045, n=4):
    o = lambda c: cross(c).offset(-inset, M.m3.JoinType.Miter, 2.0) if inset else cross(c)                         # noqa: E731
    side = rounded(q.side, [0, 0, 0, r, r * .8, r * 1.2, 0], n)
    a = prism(o(side), SIDE, -q.w - 1, q.w + 1)
    b = prism(o(section(2 * q.w, q.f, q.h, r=r, n=n)), FRONT, -1, q.L + 1)
    c = prism(o(rounded(q.plan, [0, r, r, r, r, 0], n)), TOP, 0, q.h + 1)
    return a ^ b ^ c


@drawn
def cab(v):
    s, q = Works(v, LIMITS["head"], 0), Front(v)
    L, w, f, h, belt = q.L, q.w, q.f, q.h, q.belt
    roof = ROOF_MAT[v.roof]
    s.boxes.append(((L * .96, 2 * w, h - f), (L * .48, 0, (h + f) / 2)))
    F, at = q.pane()
    # ---- the panes: two, their outer edges lean with the front
    e0, e1 = .075, float(np.hypot(q.top - q.at(belt), h - belt)) - (.40 if v.front == "raked" else .24)
    ys = lambda z, gap: q.half(z) - gap                                                                            # noqa: E731
    z0, z1 = belt + e0 * F[2, 1], belt + e1 * F[2, 1]
    out = .19 if v.front == "raked" else .15
    pane = rounded([(.050, e0), (ys(z0, out), e0), (ys(z1, out), e1), (.050, e1)], .055, v.pick(6, 3, 1))
    other = np.asarray(pane) * [-1, 1]
    holes = [prism(cross(o), F, -.4, .3).translate(at.tolist()) for o in (pane, other)]
    bay = v.entry == "bay" and L > 1.9
    x0 = BAY + .06 if bay else .10                                # where the cab's own room begins
    lo = belt + .02
    win = rounded([(x0 + .22, lo), (q.L - q.bevel[0] - .10, lo), (q.L - q.bevel[0] - .10 - (.24 if v.front == "raked" else 0), h - .53), (x0 + .22, h - .53)], .055, v.pick(6, 3, 1))
    door = rounded([(.10, f + .02), (BAY - .06, f + .02), (BAY - .06, h - .50), (.10, h - .50)], .05, v.pick(5, 2, 1))
    side_cut = prism(cross(win), SIDE, -w - 1, w + 1)
    door_cut = prism(cross(door), SIDE, -w - 1, w + 1)
    whole = _solid(q, n=v.pick(4, 2, 1))
    if not v.near:
        cut = whole - prism(cross(door), SIDE, w - .25, w + 1) - prism(cross(door), SIDE, -w - 1, -w + .25) if bay else whole
        s.put(solid("CAB SHELL", "body", cut, 30))
        for o in (pane, other):
            s.put(M.laid(M.slab("CAB GLASS", "gloss", o, M.FLAT, -.02, .004, 0), (F, at)))
        s.glass("CAB SIDE", win, w)
        roof_sheet(s, 2 * w, f, h, 0, q.top + .05, roof)
        s.box("HEAD BEAM", "chassis", (L - .30, L), (-w + .02, w - .02), (.80, f - .02), 0, 0)
        lamps(s, q, v)
        return s.ready()
    inner = _solid(q, .055, .02, 1)
    cuts = [*holes, side_cut] + ([door_cut] if bay else [])
    s.put(solid("CAB SHELL", "body", M.m3.Manifold.batch_boolean([whole, inner, *cuts, *_lines(q, v, bay)], M.m3.OpType.Subtract), 30))
    room = prism(cross(rect(x0, 0, L, h + 1, 0)), SIDE, -w - 1, w + 1)
    liner = (_solid(q, .054, .02, 1) - _solid(q, .062, .02, 1)) ^ room
    s.put(solid("CAB LINING", "panel_grey", M.m3.Manifold.batch_boolean([liner, *cuts], M.m3.OpType.Subtract), 30))
    if v.front == "raked":                                         # the dark mask round both panes
        m = [(ys(belt + .02, .06), .02), (ys(z1, .055), e1 + .085), (-ys(z1, .055), e1 + .085), (-ys(belt + .02, .06), .02)]
        s.put(M.laid(M.slab("FRONT MASK", "gloss", rounded(m, .03, 3), M.FLAT, .0005, .0035, 0, holes=[pane, other]), (F, at)))
    s.put(M.pane_in("CAB", pane, (F, at + F[:, 2] * .002), band=.028, rubber=.017), M.pane_in("CAB", other, (F, at + F[:, 2] * .002), band=.028, rubber=.017))
    s.glass("CAB SIDE", win, w, band=.024, rubber=.016)
    roof_sheet(s, 2 * w, f, h, 0, q.top + (.02 if v.front == "raked" else .10), roof)
    if v.close:                                                    # the side window's upper part slides
        s.bar("CAB SIDE BAR", "seal", [((win[:, 0].min() + win[:, 0].max()) / 2, w + .002, lo + .01), ((win[:, 0].min() + win[:, 0].max()) / 2, w + .002, h - .54)], .010, both=True)
    room_(s, q, v, x0, lo)
    if bay:
        climb(s, q, v)
    beam(s, q, v)
    lamps(s, q, v)
    outside(s, q, v, F, at, e1)
    return s.ready()


def _lines(q, v, bay):
    """Where its sheets meet: thin joints."""
    if not v.close:
        return []
    out = []
    xs = [q.L - q.bevel[0] - .015] + ([BAY + .02] if bay else [])
    for x in xs:
        for a, b in ((q.w - .004, q.w + 1), (-q.w - 1, -q.w + .004)):
            out.append(prism(cross(rect(x - .003, 0, x + .003, q.h - .42, 0)), SIDE, a, b))
    return out


def across(s, name, mat, q, x0, x1, inset=.03, holes=()):
    """A wall across the house, following its roof."""
    c = cross(section(2 * q.w, q.f, q.h, n=1)).offset(-inset, M.m3.JoinType.Miter, 2.0) ^ cross(rect(-9, q.f - .05, 9, 9, 0))
    s.put(solid(name, mat, prism(c, FRONT, x0, x1), 30))


def room_(s, q, v, x0, lo):
    """What one sees through the panes: floor, back wall with a door, the desk with its screens, two seats, blinds."""
    w, f, L, h = q.w - .06, q.f, q.L, q.h
    s.box("CAB FLOOR", "interior", (x0, L - .20), (-w, w), (f - .04, f), 0, 0)
    across(s, "CAB BACK", "panel_grey", q, x0, x0 + .03, .07)
    d = q.at(q.belt) - .08
    e = min(q.at(f), d) - .10                                      # (its foot stays behind the front, which leans in below)
    half = q.half(q.belt) - .08 if q.style == "raked" else w - .10
    s.put(M.slab("DESK", "interior", [(d - .62, f + .66), (d - .60, f + .74), (d - .30, f + .82), (d, f + .86), (d, f + .72), (e, f + .02), (e - .16, f + .02), (e - .18, f + .60)], SIDE, -half, half, v.pick(.012, 0, 0)))
    for y, seat in ((.50, True), (-.50, True)):
        if d - 1.10 > x0 + .1:
            s.seat(max(d - .95, x0 + .34), y, f)
        for k in (-.16, .20):
            if v.close or k < 0:
                s.put(rbox("DESK SCREEN", "gloss", (.025, .27, .19), (0, 0, 0), .006, 1).moved(turned_by("y", -18), (d - .16, y + k, f + .98)))
        if v.close:
            s.put(tube("DESK LEVER", "black", [(d - .46, y - .12, f + .77), (d - .48, y - .12, f + .90)], .010, 7), M.turned("DESK KNOB", "black", [(0, 0), (.018, .006), (.020, .02), (.010, .034), (0, .036)], 12).moved(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), (d - .48, y - .12, f + .885)))
    for y in (.62, -.62):                                          # blinds, rolled half down
        s.box("BLIND", "milk", (q.at(h - .40) - .085, q.at(h - .40) - .080), (y - .42, y + .42), (h - .56, h - .22), 0, 0)


def climb(s, q, v):
    """The place under the roof behind the cab: the floor of tread plate, the door to the cab, a ladder and two long grips on both sides."""
    w, f, h = q.w, q.f, q.h
    s.grating(.02, BAY + .04, -w + .02, w - .02, f)
    across(s, "BAY WALL", "body", q, BAY + .035, BAY + .06)
    across(s, "BAY WALL", "body", q, .004, .03)
    dw = rounded([(-.36, f + .06), (.36, f + .06), (.36, f + 1.98), (-.36, f + 1.98)], .05, 4)
    s.slab("BAY DOOR", "panel_grey", dw, FRONT, BAY + .015, BAY + .036, .006)
    if v.close:
        s.slab("BAY DOOR GLASS", "gloss", rounded([(-.22, f + 1.05), (.22, f + 1.05), (.22, f + 1.80), (-.22, f + 1.80)], .05, 4), FRONT, BAY + .011, BAY + .017, .002)
        s.bar("BAY DOOR HANDLE", "zinc", [(BAY + .012, .27, f + .90), (BAY - .03, .27, f + .90), (BAY - .03, .27, f + 1.02), (BAY + .012, .27, f + 1.02)], .008, spline=2)
    for k in (1, -1):
        s.ladder(.42, w - .02, .42, f - .02, k=k, wide=.50, step=.27)
        for u in (.075, BAY - .035):
            s.bar("GRAB RAIL", RAIL_MAT, [(u, k * (w - .02), f + .22), (u, k * (w + .058), f + .26), (u, k * (w + .058), f + 1.45), (u, k * (w - .02), f + 1.49)], .016, spline=2)
        s.bar("BAY CHAIN", "tap_red", [(.09, k * (w - .03), f + 1.0), (.42, k * (w - .03), f + .90), (BAY - .05, k * (w - .03), f + 1.0)], .007, spline=4)


def beam(s, q, v):
    """The end beam that the buffers sit on, with its ribs; hoses, the step of the man who couples; a small bar that clears the rails."""
    L, w, f = q.L, q.w, q.f
    s.slab("HEAD BEAM", "chassis", rounded([(-w + .03, .82), (w - .03, .82), (w - .03, f - .02), (-w + .03, f - .02)], .02, 2), FRONT, L - .018, L - .002, .004)
    s.box("HEAD BEAM", "chassis", (L - .30, L - .018), (-w + .06, w - .06), (.86, f - .04), .004, 1)
    s.both(M.slab("BUFFER PLATE", "chassis", rounded(rect(.66, .86, 1.09, 1.27, 0), .03, 3), FRONT, L - .003, L + .012, .003))
    s.bolts([(L + .012, y, z) for y in (.70, 1.05) for z in (.90, 1.23)], (1, 0, 0), .020, both=True)
    s.both(M.slab("RAIL GUARD", "chassis", [(L - .20, .82), (L - .06, .82), (L - .08, .16), (L - .15, .16)], SIDE, .72, .74, v.pick(.003, 0, 0)))
    s.both(M.slab("RAIL GUARD SHOE", "tap_red", [(-.72, .14), (-.86, .14), (-.86, .30), (-.72, .30)][::-1], FRONT, L - .13, L - .11, 0).mirrored())
    if v.close:
        s.put(tube("HOOK GRIP", RAIL_MAT, [(L + .002, .34, .90), (L + .06, .34, .90), (L + .06, .34, 1.20), (L + .002, .34, 1.20)], .012, 8, spline=2).mirrored(), tube("HOOK GRIP", RAIL_MAT, [(L + .002, .34, .90), (L + .06, .34, .90), (L + .06, .34, 1.20), (L + .002, .34, 1.20)], .012, 8, spline=2))
    for k in (1, -1):                                               # black and yellow on both corners
        o = rect(k * (w - .045) - .0, f - SKIRT + .01, k * (w - .20), f + .22, 0) if k > 0 else rect(-(w - .045), f - SKIRT + .01, -(w - .20), f + .22, 0)
        if v.front != "raked":
            s.striped(np.asarray(o), FRONT, q.at(f) + .010, .07)


def lamps(s, q, v):
    L, w, f = q.L, q.w, q.f
    N, at = q.lower()
    look = tuple(float(c) for c in N[:, 2])
    on = lambda y, h, out=.0: tuple(float(c) for c in at + N[:, 0] * y + N[:, 1] * h + N[:, 2] * out)               # noqa: E731
    if v.front == "raked":
        y = q.half(f + .6) - .27
        o = rounded([(y - .13, .14), (y + .10, .14), (y + .13, .60), (y - .06, .60)], .035, v.pick(4, 2, 1))
        p = M.laid(M.slab("LAMP PANEL", "gloss", o, M.FLAT, -.02, .006, v.pick(.004, 0, 0)), (N, at))
        s.both(p)
        s.round_lamp("head", "white", on(y + .035, .485, .008), .062, look, deep=.03)
        s.round_lamp("tail", "red", on(y + .00, .245, .008), .055, look, deep=.03)
    else:
        s.round_lamp("head", "white", on(w - .30, .36, .035), .088, (1, 0, 0), deep=.09, housing="body")
        s.round_lamp("tail", "red", on(w - .55, .36, .030), .078, (1, 0, 0), deep=.08, housing="body")
    x = q.top - .02
    s.box("TOP LAMP FOOT", "blackpaint", (x - .16, x + .03), (-.05, .05), (q.h - .03, q.h + .06), .01, 1)
    s.round_lamp("top", "white", (x + .02, 0, q.h + .13), .085, (1, 0, 0), deep=.10, both=False)


def outside(s, q, v, F, at, e1):
    """Wipers, mirrors, horns, the number, signs, grips."""
    L, w, f, h, belt = q.L, q.w, q.f, q.h, q.belt
    raked = v.front == "raked"
    P = lambda y, e, out=.02: at + F[:, 0] * y + F[:, 1] * e + F[:, 2] * out                                       # noqa: E731
    for k in (1, -1):                                               # each pane its wiper: from above when upright, from below when it leans
        a, b = (e1 + .05, .30) if not raked else (.045, .62)
        y = .52 * k
        s.put(tube("WIPER ARM", "blackpaint", [P(y, a, .035), P(y + .05 * k, (a + b) / 2, .055), P(y + .10 * k, b + (.14 if not raked else -.12), .030)], .0075, v.pick(8, 5, 4), spline=v.pick(3, 0, 0)),
              tube("WIPER BLADE", "black", [P(y + .06 * k, b - .02, .026), P(y + .14 * k, b + (.50 if not raked else -.44), .026)], .009, v.pick(6, 4, 3)),
              M.turned("WIPER BEARING", "blackpaint", [(0, 0), (.03, 0), (.028, .035), (.018, .05), (0, .052)], 14).moved(F @ np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float), P(y, a, .0)))
    s.put([p for k in (1, -1) for p in horn(s, q.top - .30, k * .34, h)])
    # the number under the panes, the mark on the side
    s.put(words.strip("number", .115, .90, (q.at(f + .62) + .012, 0, f + .62), (1, 0, 0), name="FRONT NUMBER", lift=.004))
    N, b = q.lower()
    if v.close:
        for kind, size, y, e in (("round", .13, 0, .20), ("warn", .11, .30, .20), ("warn", .11, -.30, .20)):
            s.put([M.laid(p, M.plane(b + N[:, 0] * y + N[:, 1] * e + N[:, 2] * .001, N[:, 0], N[:, 1])) for p in M.sticker(kind, size)])
    s.sign("warn", .11, q.L - q.bevel[0] - .20, f + .30, w)
    s.sign("arrow", .13, q.L - q.bevel[0] - .22, f - .02, w)
    y = q.half(belt - .2) - .10
    if raked:
        s.bar("FRONT GRIP", RAIL_MAT, [(q.at(f + .28) - .0, y - .33, f + .26), (q.at(f + .28) + .07, y - .33, f + .30), (q.at(belt - .20) + .06, y - .33, belt - .20), (q.at(belt - .20) - .01, y - .33, belt - .16)], .014, both=True, spline=2)
    else:
        s.bar("FRONT GRIP", RAIL_MAT, [(L - .02, .95, belt - .02), (L + .045, .92, belt - .02), (L + .045, .18, belt - .02), (L - .02, .15, belt - .02)], .013, both=True, spline=2)
    s.close(mirror(s, q, v), both=True)


def horn(s, x, y, z):
    v = s.v
    n = v.pick(18, 10, 5)
    return [M.turned("HORN", "zinc", [(.012, 0), (.014, .14), (.022, .20), (.045, .245), (.055, .25), (.040, .242), (.0, .20)][::-1], n).moved(np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float), (x, y, z + .045)), rbox("HORN FOOT", "blackpaint", (.05, .05, .06), (x + .05, y, z + .015), .005, 1)]


def mirror(s, q, v):
    """A mirror on a bow at the front corner."""
    x, w, z = q.L - q.bevel[0] - .04, q.w, q.belt + .38
    return [tube("MIRROR ARM", "blackpaint", [(x, w - .01, z + .30), (x + .06, w + .10, z + .30), (x + .06, w + .10, z - .16), (x, w - .01, z - .16)], .010, 8, spline=2),
            rbox("MIRROR", "blackpaint", (.045, .16, .34), (x + .06, w + .12, z + .08), .02, 2), rbox("MIRROR GLASS", "chrome", (.004, .14, .31), (x + .036, w + .12, z + .08), .001, 1)]


@drawn
def rail_end(v):
    """No house at this end: the end beam of the frame, a railing over it, lamps on two posts."""
    s = Works(v, LIMITS["head"], 0)
    w, f = v.wide / 2, v.floor
    s.box("HEAD BEAM", "chassis", (-.28, -.002), (-w + .03, w - .03), (.80, f - .01), .006, 1)
    s.slab("HEAD BEAM", "body", rounded([(-w + .02, .98 if v.near else .8), (w - .02, .98 if v.near else .8), (w - .02, f + .02), (-w + .02, f + .02)], .02, 2), FRONT, -.022, -.001, .004)
    s.both(M.slab("BUFFER PLATE", "chassis", rounded(rect(.66, .84, 1.09, 1.27, 0), .03, 3), FRONT, -.003, .012, v.pick(.003, 0, 0)))
    s.both(M.slab("RAIL GUARD", "chassis", [(-.20, .84), (-.06, .84), (-.08, .16), (-.15, .16)], SIDE, .72, .74, v.pick(.003, 0, 0)))
    if v.near and v.rails == "yes":
        for k in (1, -1):
            s.rails([(-.70, k * (w - .06), f), (-.05, k * (w - .06), f), (-.05, k * .42, f)], posts=.7)
    for k, side in ((1, ".L"), (-1, ".R")):
        s.box("LAMP POST", "body", (-.10, -.03), (k * (w - .36) - .16, k * (w - .36) + .16), (f + .02, f + .34), .01, 1)
    s.round_lamp("head", "white", (-.02, w - .28, f + .18), .070, deep=.06)
    s.round_lamp("tail", "red", (-.02, w - .45, f + .18), .062, deep=.06)
    if v.near and w > 1.2:
        s.striped(rect(-.62, f - .20, .62, f - .06, 0), FRONT, .0, .09)
    return s.ready()


OWN = (Number("long", "Cab length", 1.2, 4.0, .05, "m"), Field("front", "Its front", (Option("upright", "Nearly upright, round lamps", 5), Option("raked", "Leaning back, bevelled corners", 4)), True),
       Field("entry", "Way up", (Option("bay", "Ladder and a place under the roof", 5), Option("none", "Through the body", 2)), True), Field("roof", "Roof colour", tuple(Option(*q) for q in ROOFS), False))
MODULES = (
    Head("crew", "Crew cab of a track machine", cab, version=1, weight=5, kinds=("rail_work",), long=lambda v: v.long or LONG, says=("number",), mass=1.6, asks=("wide", "floor", "high", "end"), fields=OWN),
    Head("rail_end", "No cab: a beam with lamps", rail_end, version=1, weight=2, kinds=("rail_work",), mass=.4, asks=("wide", "floor", "end"),
         fields=(Field("rails", "Railing", (Option("yes", "With a railing"), Option("no", "Without")), True),)),
)
