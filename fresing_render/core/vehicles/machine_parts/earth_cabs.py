"""The driver's places of loaders and dumpers (task 0891f): one way to make a cab, a line of numbers per look.

A cab = a pressed frame with round edges cut open for real panes in rubber; the door is a piece of its own with a gap round it; the roof a cap that stands
over it; inside the seat, the wheel on its column, the console with its lever, the pedals, the screen. ``Look`` says it in shares of the cab's length (0 = its
front, 1 = its back) and height (0 = the floor, 1 = the roof's top). ``driver`` alone serves the machines without a cab.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Door, Model, cross, m3, prism, rbox, revolve, solid
from ._kit import Mount, Place

ROUND = m3.JoinType.Round


@dataclass(frozen=True)
class Look:
    front: tuple = ((.05, -.05), (.0, .16), (.0, .46), (.15, .93))    # its front edge from below, seen from the side
    back: tuple = ((.95, .93), (1.0, .50), (1.0, -.05))               # its rear edge from above
    round_: tuple = (.06, 1.6, .9, .10, .10, 1.6, .06)                  # the corners' radii, metres
    panes: tuple = ((1, 2), (2, 3))                                   # between which points of the front edge a pane stands
    left: tuple = (("door", .035, .62, .02), ("pane", .66, .955, .34))      # (what, from, to, its lower edge)
    right: tuple = (("pane", .035, .50, .10), ("pane", .54, .955, .34))
    rear: float = .34                                                 # the rear pane's lower edge
    posts: float = .062                                               # how wide the frame stands round the panes
    frame: str = "blackpaint"
    roof: str = "body"
    over: tuple = (.02, .03, .045)                                    # the roof stands over in front, behind, at the sides (metres)
    high: float = .105                                                # its cap's thickness
    pad: bool = True
    mirrors: float = .16                                              # how far out they stand; 0 = none
    lamps: int = 2                                                    # work lamps in front, to each side
    seat: float = .56
    lever: bool = True
    dome: bool = False                                                # the roof is a shell that bends down over both ends
    foot: float = .965                                                # its own floor ends here (share of the length): behind it the machine's housing comes up, the seat stands on that
    pan: float = .44                                                  # the seat over the floor (metres)
    body: tuple = ()                                                  # inside this outline (shares, as the edges) frame and door have the machine's colour: the panel under the slanting window, the post behind
    wheel: bool = True                                                # False = driven with levers: one on each side of the seat


LOADER = Look(front=((.035, -.06), (.0, .10), (.205, .925)), back=((.965, .925), (1.0, .40), (1.0, -.06)), round_=(.05, .16, .12, .12, 1.6, .05), panes=((1, 2),), left=(("door", .04, .60, .01), ("pane", .655, .94, .36)),
              right=(("pane", .05, .55, .03), ("pane", .60, .94, .36)), posts=.058, over=(.17, .05, .05), high=.125, mirrors=.24,
              body=((.905, 1.2), (.905, .345), (.60, .305), (.545, .27), (.36, -.012), (.36, -.3), (1.3, -.3), (1.3, 1.2)))
SMALL = Look(front=((.02, -.03), (.0, .20), (.165, .925)), back=((.968, .925), (1.0, .36), (1.0, -.03)), round_=(.05, .6, .26, .10, .8, .05), panes=((1, 2),), left=(("door", .035, .62, .01), ("pane", .66, .945, .35)),
             right=(("door", .035, .62, .01), ("pane", .66, .945, .35)), posts=.050, over=(.09, .04, .02), high=.080, mirrors=.10, lamps=1, seat=.52,
             body=((1.3, .335), (.655, .30), (.46, -.012), (.46, -.3), (1.3, -.3)))
OLD = Look(front=((.0, -.05), (.0, .04), (.0, .42), (.075, .93)), back=((.975, .93), (1.0, .42), (1.0, -.05)), round_=(.05, .3, .3, .05, .05, .3, .05), left=(("door", .035, .60, .02), ("pane", .665, .955, .40)),
           right=(("pane", .035, .50, .40), ("pane", .54, .955, .40)), posts=.082, frame="body", roof="body", over=(.10, .06, .07), high=.085, pad=False, lamps=1)
BACKHOE = Look(front=((.02, -.02), (.0, .12), (.112, .905)), back=((.875, .905), (1.0, .03), (1.0, -.02)), round_=(.06, 1.6, .10, .10, 1.6, .06), panes=((1, 2),), left=(("door", .02, .50, .01), ("pane", .575, .965, .13)), right=(("door", .02, .50, .01), ("pane", .575, .965, .13)),
               rear=.09, posts=.050, over=(.215, .12, .03), high=.180, mirrors=.20, seat=.47, dome=True)
DUMPER = Look(front=((.03, -.05), (.0, .18), (.0, .40), (.17, .93)), back=((.94, .93), (1.0, .55), (1.0, -.05)), left=(("door", .045, .60, .04), ("pane", .65, .955, .40)), right=(("pane", .045, .60, .40), ("pane", .65, .955, .40)),
              panes=((2, 3),), rear=.42, frame="blackpaint", over=(.10, .02, .04), mirrors=.34, lamps=1)
SITE = Look(front=((.03, -.03), (.0, .06), (.0, .44), (.12, .93)), back=((.95, .93), (1.0, .50), (1.0, -.03)), left=(("door", .05, .72, .03),), right=(("pane", .05, .94, .36),), rear=.40, posts=.055, over=(.03, .02, .02), high=.075, mirrors=.12, lamps=1)


class Cab:
    """Its places on this machine."""
    def __init__(self, v, look):
        self.k = look
        self.L, self.x1 = v.room[0], v.seat[0] + v.room[0] / 2
        self.c, self.w = v.seat[1], v.room[1] / 2
        self.z0, self.top = v.floor, v.top - look.high * .55
        self.h = v.top - v.floor

    def x(self, f):
        return self.x1 - f * self.L

    def z(self, h):
        return self.z0 + h * self.h

    def P(self, pts):
        return np.array([(self.x(a), self.z(b)) for a, b in pts])

    def side(self):
        return self.P([*self.k.front, *self.k.back])

    def front_at(self, z, back=False):
        P = self.P(self.k.back[::-1] if back else self.k.front)
        return float(np.interp(z, P[:, 1], P[:, 0]))


def opening(f, inner, a, b, low, r=.055, hi=1.2, free=False):
    """A window: the frame's inside between two shares of the length above a height, its corners round."""
    q = cross(inner) ^ m3.CrossSection([[(f.x(b), f.z(low)), (f.x(a), f.z(low)), (f.x(a), f.z(hi)), (f.x(b), f.z(hi))]])
    if f.k.body and free:
        q = q - cross(f.P(f.k.body)).offset(.030, m3.JoinType.Miter, 2.0, 8)
    return round_(q, r)


def round_(q, r):
    n = pick(40, 28, 4)
    P = q.offset(-r, ROUND, 2.0, n).offset(r, ROUND, 2.0, n).simplify(pick(.00005, .00005, .006)).to_polygons()
    return np.asarray(max(P, key=lambda p: abs(cross(p).area())))


def look_of(v, look):
    """A compact loader (under 8 t) has its own form of today's cab."""
    return SMALL if look is LOADER and v.lifts < 8 else look


def cab(look):
    @drawn
    def make(v):
        f = Cab(v, look_of(v, look))
        if not X.near():
            return far(v, f)
        return close_(v, f)
    return make


def close_(v, f):
    k, x, z, c, w = f.k, f.x, f.z, f.c, f.w
    out, door, r = [], [], .045
    n = pick(8, 5, 1)
    pts = f.side()
    skin = X.cushion(pts, k.round_, SIDE, c - w, c + w, r, n, pick(5, 5, 1))
    line = K._ccw(rounded(pts, k.round_, n))
    hollow = K._ccw(rounded(pts, [q if q > .08 else .0455 for q in k.round_], n))       # its corners below are sharp inside: a round of 15 mm shades badly
    shell = skin - X.cushion(K._ring(X.less(hollow), .045), 0, SIDE, c - w + .045, c + w - .045, 0)
    curve = X.Curve(pts, k.round_, SIDE, c - w, c + w, r)
    inner = K.grown(line, -k.posts)
    push = lambda q, a, b: prism(q if isinstance(q, m3.CrossSection) else cross(q), SIDE, a, b)       # noqa: E731
    frame, leaves = shell, []
    glass = []
    for s, sides in ((1, k.left), (-1, k.right)):
        yo = c + s * w
        a, b = sorted((yo - s * .075, yo + s * .1))
        where = K.plane((0, yo, 0), (-s, 0, 0), (0, 0, 1.0))
        for what, f0, f1, low in sides:
            if what == "pane":
                W = opening(f, inner, f0, f1, low, free=True)
                frame = frame - push(X.less(W, .0004), a, b)      # (the rubber lies over this edge)
                glass.append((out, "SIDE", W * [-s, 1], where))
                continue
            if v.full and v._module.id == "dozer_cab":
                low = max(low, .083)  # clear the non-slip walkway over both side lockers
            edge = opening(f, K.grown(line, -.020), f0 - .02, f1 + .015, low - .02, .06)
            gap = cross(edge)
            leaf = (shell ^ push(gap.offset(-.004, ROUND, 2.0, 48), *sorted((yo - s * .060, yo + s * .1)))) - push(X.less(W := opening(f, K.grown(edge, -k.posts * .82), f0, f1, low + .035, .06, free=True), .0004), a, b)
            frame = frame - push(gap.offset(.004, ROUND, 2.0, 48), a, b)
            leaves.append((leaf, edge, s, yo))
            glass.append((door, "DOOR", W * [-s, 1], where))
    wide = w - k.posts - .012
    F = f.P(k.front)
    fronts = []
    for i, j in k.panes:
        A, B = F[i], F[j]
        u = np.array([B[0] - A[0], 0, B[1] - A[1]])
        L = np.linalg.norm(u)
        where = K.plane((A[0], c, A[1]), (0, 1.0, 0), u / L)
        lo, hi = .040 if i else .07, L - (.040 if j < len(F) - 1 else k.posts + .03)
        o = rounded([(-wide, lo), (wide, lo), (wide, hi), (-wide, hi)], .055, pick(10, 9, 1))
        frame = frame - prism(cross(X.less(o, .0004)), where[0], -.10, .10).translate(tuple(where[1]))
        glass.append((out, "FRONT", o, where))
        fronts.append((where, L, lo, hi))
    if k.rear:
        A, B = f.P(k.back)[1], f.P(k.back)[0]
        u = np.array([B[0] - A[0], 0, B[1] - A[1]])
        L = np.linalg.norm(u)
        where = K.plane((A[0], c, A[1]), (0, -1.0, 0), u / L)
        o = rounded([(-wide, z(k.rear) - A[1]), (wide, z(k.rear) - A[1]), (wide, L - k.posts - .05), (-wide, L - k.posts - .05)], .06, pick(10, 9, 1))
        frame = frame - prism(cross(X.less(o, .0004)), where[0], -.12, .12).translate(tuple(where[1]))
        glass.append((out, "REAR", o, where))
    paint = prism(cross(f.P(k.body)), SIDE, -9, 9) if k.body else None
    if paint is not None:
        out.append(X.true(solid("CAB PANEL", "body", frame ^ paint, 32), curve))
        frame = frame - paint
    if not K.close():
        frame = frame.as_original().simplify(.0012)
    out.append(X.true(solid("CAB FRAME", k.frame, frame, 32), curve))
    for leaf, edge, s, yo in leaves:
        if not K.close():
            leaf = leaf.as_original().simplify(.002)
        if paint is not None:
            if not (leaf ^ paint).is_empty():
                door.append(X.true(solid("CAB DOOR", "body", leaf ^ paint, 32), curve))
            leaf = leaf - paint
        door.append(X.true(solid("CAB DOOR", k.frame, leaf, 32), curve))
        out += X.seal("DOOR SEAL", K.grown(edge, -.012) * [-s, 1], K.plane((0, yo - s * .055, 0), (-s, 0, 0), (0, 0, 1.0)), .012, .012)
    for to, name, o, where in glass:
        to += X.pane(name, o, where)
    out += roof(v, f)
    out += outside(f, fronts, leaves, door)
    m = Model(out)
    lamps(m, f, v.full)
    X.K.flats_keep()
    inside(m, f, v.full)
    hinges(m, f, leaves, door, v)
    m.boxes = [((f.L, 2 * w, v.top - v.floor), (x(.5), c, (v.top + v.floor) / 2))]
    return m


def hinges(m, f, leaves, door, v):
    from ._service import turn
    for _leaf, edge, s, yo in leaves:
        node = "door_fl" if s > 0 else "door_fr"
        x0, x1 = edge[:, 0].min(), edge[:, 0].max()
        at = (float(x0), yo + s * .001, f.z(.1))
        parts = [p for p in door if s * (p.V[:, 1].mean() - f.c) > 0]
        percent = 100 if v.doors == "open" and s > 0 else 0
        if v.full:
            from ._service import stay
            from ._kit import Bench
            opening = v.opening if s > 0 else v.escape
            if opening is not None:
                percent = opening
            x = min(x1 - .035, f.front_at(f.z(.36)) - .075)
            parts.append(rbox("INSIDE RELEASE", "blackpaint", (.063,.046,.118), (x,yo-s*.061,f.z(.36)),.011,3))
            parts.append(rbox("RELEASE LEVER", "zinc", (.024,.022,.077), (x,yo-s*.084,f.z(.36)),.007,2))
            m.parts.append(rbox("DOOR STRIKER", "steel", (.032,.031,.053), (x+.036,yo-s*.064,f.z(.36)),.004,2))
        angle = s * .88 * percent
        Q = turn("z", angle)
        t = np.array(at) - Q @ at
        if v.full:
            fixed = (x0-.14, yo-s*.082, f.z(.847))
            end = (x0+.294, yo-s*.059, f.z(.847))
            parts.append(rbox("STAY EAR","steel",(.028,.062,.032),end,.004,2))
            m.parts.append(rbox("STAY FOOT","steel",(.032,.094,.035),fixed,.005,2))
            bench = Bench(v)
            stay(bench, fixed, Q @ end + t, .30)
            m.parts.extend(bench.out)
        m.parts.extend(p.moved(Q, t, node=node) for p in parts)
        m.doors[node] = Door(at, "z", 88. * s - angle)


def far(v, f):
    """For traffic: posts, panes, the roof."""
    k, w, c = f.k, f.w, f.c
    side = f.side()
    out = [X.slab("CAB GLASS", "pane", side, SIDE, c - w + .02, c + w - .02, 0), X.slab("CAB SIDE", k.frame, [side[0], (f.front_at(f.z(.10)), f.z(.10)), (f.front_at(f.z(.10), True), f.z(.10)), side[-1]], SIDE, c - w, c + w, 0)]
    for a, b in ((f.P(k.front)[-2], f.P(k.front)[-1]), (f.P([(.64, .05)])[0], f.P([(.64, .93)])[0]), (f.P(k.back)[1], f.P(k.back)[0])):
        for s in BOTH:
            y = c + s * (w - .02)
            out.append(X.slab("CAB FRAME", k.frame, [(a[0] - .04, a[1]), (a[0] + .04, a[1]), (b[0] + .04, b[1]), (b[0] - .04, b[1])], SIDE, y - .022, y + .022, 0))
    (x0, x1), y = roof_line(f), w + k.over[2]
    out += [rbox("CAB ROOF", k.roof, (x1 - x0, 2 * y, k.high), ((x0 + x1) / 2, c, v.top - k.high / 2), 0, 0), rbox("SEAT", "vinyl", (.14, .50, .80), (f.x(k.seat) - .25, c, f.z(.36)), 0, 0)]
    for q in BOTH if k.mirrors else ():
        out.append(rbox("MIRROR", "plastic", (.05, .19, .33), (f.front_at(f.z(.86)) - .005, c + q * (w + k.mirrors + .03), f.z(.86) - .23), 0, 0))
    m = Model(out)
    m.boxes = [((f.L, 2 * w, v.top - v.floor), (f.x(.5), c, (v.top + v.floor) / 2))]
    return m


def roof_line(f):
    k = f.k
    return f.x(k.back[0][0]) - k.over[1] - .02, f.x(k.front[-1][0]) + k.over[0] + .04


def roof(v, f) -> list:
    k, c = f.k, f.c
    (x0, x1), y = roof_line(f), f.w + k.over[2]
    z1 = v.top
    pad = .022 if k.pad and K.close() else 0.0
    o = [(x0, c - y), (x1, c - y), (x1, c + y), (x0, c + y)]
    if k.dome:                                                        # drawn from a real one: highest a little behind the middle, both ends low
        h, L_ = k.high, x1 - x0
        P = [(x0, z1 - h), (x1, z1 - h), (x1 - .015, z1 - h * .72), (x1 - .15 * L_, z1 - h * .20), (x0 + .52 * L_, z1 + h * .05), (x0 + .15 * L_, z1 - h * .14), (x0 + .02, z1 - h * .70)]
        rr = [.012, .012, .05, .9, 2.0, .7, .05]
        M = X.cushion(P, rr, SIDE, c - y, c + y, .070, pick(7, 4, 1), pick(7, 3, 1)) - prism(cross(rounded([(x0 + .05, z1 - h - .1), (x1 - .06, z1 - h - .1), (x1 - .10, z1 - h * .62), (x0 + .09, z1 - h * .62)], .03, 3)), SIDE, c - y + .035, c + y - .035)
        out = [X.true(solid("CAB ROOF", k.roof, M, 32), X.Curve(P, rr, SIDE, c - y, c + y, .070))]
        out.append(X.slab("CAB ROOF", k.roof, [(x0 + .09, c - y + .04), (x1 - .10, c - y + .04), (x1 - .10, c + y - .04), (x0 + .09, c + y - .04)], TOP, z1 - h * .75, z1 - h * .60, 0))
        out.append(tube("AERIAL", "blackpaint", [(x0 + .30, c - y + .16, z1 - h * .3), (x0 + .30, c - y + .16, z1 + .02), (x0 + .22, c - y + .16, z1 + .20)], [.014, .008, .003], pick(8, 3, 3)))
        return out
    out = [X.pressed("CAB ROOF", k.roof, o, [.10, .12, .12, .10], TOP, z1 - k.high, z1 - pad, (.016, .046), pick(10, 5, 1), pick(6, 3, 1))]
    if pad:                                             # raised fields, as pressed roofs have
        i = [(x0 + .13, c - y + .15), (x1 - .16, c - y + .15), (x1 - .16, c + y - .15), (x0 + .13, c + y - .15)]
        out.append(X.pressed("CAB ROOF PAD", k.roof, i, .09, TOP, z1 - pad - .01, z1, (0, .016), pick(8, 4, 1), pick(4, 2, 1)))
    out.append(X.slab("ROOF GUTTER", "seal", rounded([(x0 + .02, c - y + .02), (x1 - .02, c - y + .02), (x1 - .02, c + y - .02), (x0 + .02, c + y - .02)], .09, pick(6, 3, 1)), TOP, z1 - k.high - .012, z1 - k.high + .004, 0))
    out.append(tube("AERIAL", "blackpaint", [(x0 + .09, c - y + .10, z1 - pad - .01), (x0 + .09, c - y + .10, z1 + .03), (x0 + .02, c - y + .10, z1 + .17)], [.014, .008, .003], pick(8, 3, 3)))
    return out


def outside(f, fronts, leaves, door) -> list:
    """The wiper, the rails to climb in by, the door's handle, its hinges, the mirrors."""
    k, c, w = f.k, f.c, f.w
    out = []
    where, L, lo, hi = fronts[-1]
    lay = lambda ps: [K.laid(p, where) for p in X.flat(ps)]           # noqa: E731
    if K.close():
        a, b = (0.0, hi - .02), (0.02, lo + .30)
        half = min(.30, (hi - lo) * .34)
        out += lay([rbox("WIPER MOTOR", "blackpaint", (.09, .06, .035), (0, hi + .008, .016), .008, 2), tube("WIPER", "blackpaint", [(a[0], a[1], .034), (a[0] + .01, (a[1] + b[1]) / 2, .040), (b[0], b[1], .026)], [.009, .008, .006], 8),
                    X.slab("WIPER BLADE", "rubber", [(b[0] - .005, b[1] - half), (b[0] + .005, b[1] - half), (b[0] + .005, b[1] + half), (b[0] - .005, b[1] + half)], K.FLAT, .006, .020, .001)])
    for _leaf, edge, s, yo in leaves:
        x0, x1 = edge[:, 0].min(), edge[:, 0].max()
        if K.close():
            for q in (.10, .45, .80):
                out += X.hinge((x0, yo + s * .001, f.z(q)), (0, 0, 1), (0, s, 0), .085, .010, .034)
        zh = f.z(.36)
        at = np.array([min(x1 - .035, f.front_at(zh) - .075), yo + s * .002, zh])
        w_ = K.against(at, (0, s, 0))
        o = rounded([(-.028, -.075), (.028, -.075), (.028, .075), (-.028, .075)], .012, pick(4, 2, 1))
        door += [K.laid(p, w_) for p in (X.slab("DOOR HANDLE", "plastic", o, K.FLAT, -.004, .010, .003), *few(X.slab("DOOR HANDLE", "plastic", rounded([(-.012, -.055), (.012, -.055), (.012, .060), (-.012, .060)], .008, 3), K.FLAT, .020, .034, .005),
                                         rbox("DOOR HANDLE", "plastic", (.02, .018, .024), (0, -.045, .014), 0, 0), X.turned("DOOR HANDLE", "zinc", [(0, 0), (.008, 0), (.008, .004), (0, .004)], 12).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (0, .066, .010))))]
        # the rail behind the door
        xr = x0 - .055
        rail = K.through([(xr, yo - s * .004, f.z(.10)), (xr, yo + s * .05, f.z(.13)), (xr, yo + s * .058, f.z(.30)), (xr, yo + s * .05, f.z(.50)), (xr, yo - s * .004, f.z(.53))], pick(.03, .04, .4))
        out.append(tube("CAB RAIL", "blackpaint", rail, .014, pick(12, 6, 3)))
    if k.mirrors:
        for s in BOTH:
            zt = f.z(.86)
            at = np.array([f.front_at(zt) - .05, c + s * w, zt])
            d = k.mirrors
            arm = K.through([at, at + [.05, s * d * .4, .02], at + [.09, s * d, .0], at + [.09, s * (d + .03), -.12], at + [.09, s * (d + .03), -.36]], pick(.02, .022, .3))
            out.append(tube("MIRROR ARM", "blackpaint", arm, .011, pick(10, 4, 3)))
            w_ = K.against(at + [.045, s * (d + .03), -.23], (-1.0, -.34 * s, 0))
            o = rounded([(-.095, -.165), (.095, -.165), (.095, .165), (-.095, .165)], .04, pick(7, 3, 1))
            out += [X.pressed("MIRROR", "plastic", [(-.095, -.165), (.095, -.165), (.095, .165), (-.095, .165)], .04, K.FLAT, -.060, 0, (.022, .004), pick(7, 3, 1), pick(4, 2, 1)).moved(*w_), X.slab("MIRROR GLASS", "chrome", K.grown(o, -.012), K.FLAT, -.002, .0008, 0).moved(*w_)]
    return out


def lamps(m, f, full=False):
    k, c = f.k, f.c
    (x0, x1), y = roof_line(f), f.w + k.over[2]
    z1 = f.top + f.k.high * .55 - f.k.high - .058                     # they hang under the roof's front edge
    spots = [(x1 - .045, s * (y - .09 - .17 * i), 1, f"cab_front_{'l' if s > 0 else 'r'}{i + 1}") for s in BOTH for i in range(k.lamps)]
    spots += [(x0 + .045, s * (y - .10), -1, f"cab_rear_{'l' if s > 0 else 'r'}") for s in BOTH]
    for xx, yy, way, name in spots:
        if full:
            for d in (-.072,.072):
                m.parts.extend(X.screw((xx-way*.014, c+yy+d, z1+.058), (0,0,1), .010))
                m.parts.append(tube("LAMP GUARD", "blackpaint",
                                    [(xx-way*.033, c+yy+d, z1+.065), (xx+way*.045, c+yy+d, z1+.065),
                                     (xx+way*.054, c+yy+d, z1-.046), (xx-way*.022, c+yy+d, z1-.046)], .006, 10))
        with X.level("close" if full else "near" if K.close() else "light"):
            K.work_lamp(m, name, (xx + way * .018, c + yy, z1 + (.002)), (way, 0, -.15), size=(.125, .085, .055), bow=False)
        m.parts += few(rbox("LAMP BRACKET", "blackpaint", (.035, .05, .028), (xx - way * .015, c + yy, z1 + .050), .003, 1))


# --------------------------------------------------------------------------------------------- inside
def seat(m, x, y, z, slim=1.0):
    """A driver's seat on its springs: ``x`` = the middle of the cushion, ``z`` = where the cushion lies."""
    f = lambda pts: [(x + a, z + b) for a, b in pts]                  # noqa: E731
    n, g = pick(7, 2, 1), pick(5, 1, 1)
    big = pick(1.2, .12, .12)
    P = lambda name, o, r, a, b, e: m.parts.append(X.pressed(name, "vinyl", f(o), r, SIDE, a, b, e, n, g))      # noqa: E731
    w = .24 * slim
    P("SEAT CUSHION", [(.245, -.02), (.255, .040), (.20, .078), (-.03, .062), (-.22, .070), (-.24, -.02)], [.02, .03, .05, .2, .03, .02], y - .150 * slim, y + .150 * slim, .012)
    P("SEAT BACK", [(-.175, .060), (-.212, .36), (-.300, .60), (-.345, .60), (-.330, .36), (-.275, .060)], [.03, big, .028, .028, big, .03], y - .140 * slim, y + .140 * slim, .012)
    for s in BOTH:                                                    # the bolsters beside, a little proud
        a, b = sorted((y + s * .152 * slim, y + s * w))
        P("SEAT BOLSTER", [(.255, -.03), (.265, .055), (.20, .100), (-.03, .084), (-.23, .092), (-.25, -.03)], [.03, .04, .06, .2, .04, .03], a, b, .026)
        a, b = sorted((y + s * .142 * slim, y + s * .228 * slim))
        P("SEAT BOLSTER", [(-.145, .080), (-.182, .36), (-.288, .585), (-.348, .585), (-.332, .36), (-.275, .080)], [.03, big, .03, .03, big, .03], a, b, .026)
    P("SEAT HEAD REST", [(-.292, .655), (-.300, .80), (-.340, .832), (-.385, .81), (-.378, .655)], .025, y - .125, y + .125, .026)
    m.parts += few(*[tube("SEAT HEAD REST", "blackpaint", [(x - .330, y + q * .06, z + .57), (x - .336, y + q * .06, z + .68)], .007, 6) for q in BOTH])
    m.parts.append(X.slab("SEAT PAN", "plastic", rounded([(x + .23, y - .22 * slim), (x - .27, y - .22 * slim), (x - .27, y + .22 * slim), (x + .23, y + .22 * slim)], .04, pick(4, 1, 1)), TOP, z - .055, z - .020, pick(.008, 0, 0)))
    for i in range(k := pick(7, 1, 1)):
        d, h = .012 if i % 2 else 0, .155 / k
        m.parts.append(X.slab("SEAT BELLOWS", "rubber", rounded([(x + .19 - d, y - .18 + d), (x - .23 + d, y - .18 + d), (x - .23 + d, y + .18 - d), (x + .19 - d, y + .18 - d)], .03, pick(3, 1, 1)), TOP, z - .21 + h * i, z - .21 + h * (i + 1) + .001, 0))
    m.parts += few(tube("SEAT BELT", "plastic", [(x - .26, y + .25 * slim, z - .02), (x - .22, y + .262 * slim, z + .09)], .014, 8), rbox("BELT BUCKLE", "plastic", (.028, .02, .09), (x - .16, y - .256 * slim, z + .05), .005, 1), rbox("BELT BUCKLE", "gasred", (.018, .014, .012), (x - .16, y - .256 * slim, z + .099), 0, 0))


def driver(m, x, y, z0, lever=True, console=-1, slim=1.0, wheel=True, pedals=True, high=.44, foot=1.0, near_=0.0, side=.345, full=False):
    """Where one sits and what the hands and feet have: ``z0`` = the floor, ``x`` = the seat's middle; ``console`` = the side it stands on (0 = none, 2 = both, each with its lever); ``side`` = how far from the seat's middle. ``foot`` = how far the column's foot and
    the pedals reach (1 = 0.80 m before the seat's middle, 0 = right under the wheel), ``near_`` = how much nearer the wheel stands: ``room_for`` says both."""
    z = z0 + high
    out = []
    X_ = lambda d: x - near_ + .455 + (d - .455) * foot               # noqa: E731 - a place before the seat, drawn in where the cab is short
    if full:
        from dataclasses import replace
        from ..cab_inside import seats
        from ..modular import Values
        work = next(module for module in seats.MODULES if module.id == "plain_seat_narrow")
        values = dict(hand=1, hip_high=.40, back=.45, low_back=.40, foot=.25, cover="usual",
                      web="web", armrest="no", wide=.66, deep=.68, high=1.5)
        model = work.make(Values(work, values, "full"))
        # A bolted riser puts the short-stroke suspension at the machine's hip height.
        rise = high + .13 - values["hip_high"]
        offset = np.array((x-.12, y, z0+rise))
        m.parts.append(rbox("SEAT RISER","chassis",(.50,.423,rise),(x+.005,y,z0+rise/2),.014,2))
        # The release pivots on the two projecting runner ends, ahead of the carriage.
        extension = np.array((.046,0,0))
        for side in BOTH:
            model.parts.append(rbox("RUNNER END","steel",(.035,.032,.024),(.324,side*.176,.03),.003,2,"runner"))
        # The blade already owns “tilt”. Keep all the seat switches under their own names.
        def seat_node(key):
            return "seat_" + key if key in model.doors else key

        for p in model.parts:
            t = offset + (extension if p.node == "release" else 0)
            m.parts.append(p.moved(t=t, node=seat_node(p.node)))
        for key, d in model.doors.items():
            pos = offset + d.pivot + (extension if key == "release" else 0)
            m.doors[seat_node(key)] = replace(d, pivot=tuple(pos), on=seat_node(d.on))
    else:
        seat(m, x, y, z, slim)
        out.append(rbox("SEAT PEDESTAL", "blackpaint", (.38, .36, max(high - .19, .03)), (x - .02, y, z0 + max(high - .19, .03) / 2), 0, 0))
    if wheel:
        c, t = np.array([x - near_ + .435, y, z + .315]), K.unit(-.52, 0, .854)
        R = np.stack([K.unit(*np.cross([0, 1.0, 0], t)), [0, 1.0, 0], t], 1)
        n = pick(36, 16, 7)
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        out += [tube("STEERING WHEEL", "rubber", np.stack([.185 * np.cos(a), .185 * np.sin(a), 0 * a], 1), .014, pick(9, 5, 3), closed=True).moved(R, c)]
        spoke = rounded([(-.180, -.036), (-.05, -.050), (.04, -.175), (.085, -.165), (.060, -.02), (.060, .02), (.085, .165), (.04, .175), (-.05, .050), (-.180, .036)], [.01, .04, .01, .01, .04, .04, .01, .01, .04, .01], pick(4, 1, 1))
        out.append(X.slab("STEERING WHEEL", "plastic", spoke, K.FLAT, -.018, .002, pick(.006, 0, 0)).moved(R, c))
        out += few(X.slab("STEERING WHEEL", "greypaint", K.circle(-.01, 0, .045, 24), K.FLAT, 0, .008, .003).moved(R, c), revolve("STEERING KNOB", "plastic", [(0, .062), (.014, .060), (.022, .050), (.022, .040), (.012, .022), (.012, 0), (0, 0)], 16, "z").moved(t=(.10, .150, .010)).moved(R, c))
        out.append(X.pressed("COLUMN", "plastic", [(X_(.80), z0 + .01), (X_(.77), z0 + .42), (X_(.63), z + .22), (X_(.49), z + .275), (X_(.455), z + .215), (X_(.80) - .17, z + .06), (X_(.80) - .12, z0 + .01)], [.02, .12, .10, .03, .03, .15, .02], SIDE, y - .075, y + .075, .020, pick(6, 3, 1), pick(4, 1, 1)))
        out.append(tube("COLUMN", "blackpaint", [c - t * .09, c - t * .012], .028, pick(14, 6, 4)))
        out += few(tube("COLUMN LEVER", "plastic", [c - t * .055 + [0, .02, 0], c - t * .055 + [.02, .13, .01], c - t * .050 + [.03, .20, .02]], [.006, .006, .009], 8))
    if pedals:
        for yy, wd in ((y - .17, .10), (y + .17, .09)):
            R2 = np.stack([K.unit(-.80, 0, -.60), [0, 1, 0], K.unit(-.60, 0, .80)], 1)
            at = (X_(.80) - .10, yy, z0 + .10)
            out.append(X.slab("PEDAL", "rubber", rounded([(-.10, -wd / 2), (.10, -wd / 2), (.10, wd / 2), (-.10, wd / 2)], .014, pick(3, 1, 1)), K.FLAT, 0, .014, 0).moved(R2, at))
            out += few([rbox("PEDAL RIB", "rubber", (.007, wd * .8, .005), (d, 0, .016), 0, 0).moved(R2, at) for d in np.linspace(-.08, .08, 7)], rbox("PEDAL", "blackpaint", (.04, .03, .10), (X_(.80) - .08, yy, z0 + .05), 0, 0))
    for e in {0: (), 2: (-1, 1)}.get(console, (console,)):
        yy = y + e * side
        out.append(X.pressed("CONSOLE", "plastic", [(x + .34, z + .17), (x + .33, z + .245), (x + .20, z + .285), (x - .20, z + .235), (x - .30, z + .20), (x - .28, z - .10), (x + .02, z - .10), (x + .16, z + .13)], [.03, .04, .06, .05, .04, .04, .08, .10], SIDE, yy - .085, yy + .085, .020, pick(7, 3, 1), pick(4, 1, 1)))
        out.append(X.slab("ARMREST", "vinyl", rounded([(x + .06, yy - .055), (x - .26, yy - .055), (x - .26, yy + .055), (x + .06, yy + .055)], .03, pick(5, 1, 1)), TOP, z + .245, z + .300, pick(.016, .010, 0), seg=pick(3, 1, 1)))
        if lever:
            b = np.array([x + .205, yy, z + .275])
            out += few(X.revolve("LEVER BOOT", "rubber", [(0, .062), (.014, .060), (.018, .050), (.028, .046), (.025, .036), (.037, .030), (.034, .020), (.047, .012), (.049, 0), (0, 0)], 16, "z", 50).moved(t=b))
            g = [(0, 0, .04, .009), (.004, 0, .085, .017), (.008, 0, .115, .021), (.010, 0, .150, .019), (.016, 0, .185, .024), (.026, 0, .205, .020), (.030, 0, .214, .012)]
            q = K.through([(*p[:3], p[3]) for p in g], pick(.008, .03, .1))
            out.append(tube("LEVER", "plastic", b + q[:, :3], q[:, 3], pick(14, 6, 4)))
        for i in range(6):
            out += few(rbox("SWITCH", "greypaint" if i % 2 else "ink", (.022, .024, .008), (x + .115 - .030 * (i // 2), yy + (.030 if i % 2 else -.030), z + .272 - .004 * (i // 2)), 0, 0))
    m.parts += out


def room_for(f) -> tuple:
    """(the seat's middle, ``foot``, ``near_``) so that everything stands inside the cab's front: first the column stands steeper, then the seat goes back, then the wheel comes nearer."""
    z0, x = f.z0 + .012, f.x(f.k.seat)
    P = [(.80, .01), (.77, .42), (.63, .66), (.49, .715)]
    wall = lambda h: f.front_at(z0 + h) - .085                        # noqa: E731
    over = lambda foot: max([x + .455 + (d - .455) * foot - wall(h) for d, h in P] + [x + .62 - wall(.86)])      # noqa: E731
    foot = next((q for q in np.linspace(1, .45, 12) if over(q) <= 0), .45)
    more = max(over(foot), 0.0)
    back = min(more, max(x - .40 - (f.x(1) + .07), 0.0))
    return x - back, float(foot), more - back


def screen(m, at, look_):
    w = K.against(at, look_)
    m.parts += [K.laid(p, w) for p in (X.slab("SCREEN HOUSING", "plastic", rounded([(-.125, -.085), (.125, -.085), (.125, .085), (-.125, .085)], .016, pick(4, 1, 1)), K.FLAT, -.036, 0, pick(.008, 0, 0)), X.slab("SCREEN", "gloss", rounded([(-.112, -.064), (.112, -.064), (.112, .072), (-.112, .072)], .006, 1), K.FLAT, 0, .0008, 0))]
    m.parts += few([K.laid(X.slab("SCREEN PICTURE", "seal", [(a, b), (a + e, b), (a + e, b + .012), (a, b + .012)], K.FLAT, .0008, .0012, 0), w) for a, b, e in ((-.095, .045, .065), (-.095, .02, .04), (.02, .045, .065), (.02, -.02, .075), (-.095, -.045, .055))])


def inside(m, f, full=False):
    k, x, z, c, w = f.k, f.x, f.z, f.c, f.w
    out = [X.slab("CAB FLOOR", "rubber", rounded([(x(.045), c - w + .05), (x(k.foot), c - w + .05), (x(k.foot), c + w - .05), (x(.045), c + w - .05)], .03, 2), TOP, f.z0 - .01, f.z0 + .012, 0)]
    xs, foot, near_ = room_for(f)
    driver(m, xs, c, f.z0 + .012, k.lever, 0 if w < .42 else -1 if k.wheel else 2, wheel=k.wheel, high=k.pan, foot=foot, near_=near_, side=min(.345, w - .13), full=full)
    zt = f.z(.52)
    xf = f.front_at(zt)
    screen(m, (xf - .20, c - w + .17, zt), (-1, .55, .08))
    out.append(tube("SCREEN ARM", "blackpaint", [(xf - .16, c - w + .13, zt), (xf - .07, c - w + .06, zt + .01)], .013, pick(8, 4, 3)))
    zl = f.top + k.high * .55 - k.high - .035
    for a, b in ((.24, .40), (.62, .92)):
        out.append(X.slab("ROOF LINING", "headliner", rounded([(x(a), c - w + .09), (x(b), c - w + .09), (x(b), c + w - .09), (x(a), c + w - .09)], .03, pick(3, 1, 1)), TOP, zl, zl + .02, pick(.006, 0, 0)))
    zb = f.z(min(k.rear or .34, .34))
    if xs - .39 > x(.86) and k.foot > .9:
        out.append(X.pressed("REAR SHELF", "plastic", [(x(.86), f.z0 + .02), (x(.87), zb - .02), (x(.965), zb - .02), (x(.965), f.z0 + .02)], [.02, .05, .02, .02], SIDE, c - w + .06, c + w - .06, .018, pick(6, 2, 1), pick(3, 1, 1)))
    m.parts += out


def mounts(look):
    def at(v):
        f = Cab(v, k := look_of(v, look))
        (x0, x1), w = roof_line(f), f.w
        pad = .022 if k.pad else .0
        if k.dome:
            L_ = x1 - x0
            return {"roof_front": Mount((x1 - .24 * L_, f.c, v.top - k.high * .19), (0, 0, 1), w - .26), "roof_rear": Mount((x0 + .27 * L_, f.c, v.top - k.high * .16), (0, 0, 1), w - .26), "post_l": Mount((f.x(.54), f.c + w - .002, f.z(.70)), (0, 1, 0), .10),
                    "post_rear": Mount((f.x(.93), f.c + w - .002, f.z(.24)), (0, 1, 0), .10)}
        return {"roof_front": Mount((x1 - .26, f.c, v.top - .001), (0, 0, 1), w - .26), "roof_rear": Mount((x0 + .22, f.c, v.top - .001), (0, 0, 1), w - .26), "post_l": Mount((f.x(.64), f.c + w - .002, f.z(.70)), (0, 1, 0), .10),
                "post_rear": Mount((f.x(.95), f.c + w - .002, f.z(.24)), (0, 1, 0), .10)}
    return at


def _place(i, label, look, weight=4):
    from ..spec import Number
    full = i in ("loader_cab", "dozer_cab")
    fields = (Number("opening", "Left door open (Full)", 0., 100., 1., "%"),
              Number("escape", "Right door open (Full)", 0., 100., 1., "%")) if full else ()
    if i == "loader_cab":
        fields = fields[:1]
    return Place(i, label, cab(look), weight=weight, full=full, fields=fields, asks=("floor", "top", "seat", "room", "doors", "lifts"), mounts=mounts(look), gives=("roof", "door"))


MODULES = (_place("loader_cab", "Cab, round it glass", LOADER, 6), _place("loader_cab_old", "Cab of the nineties", OLD, 1), _place("backhoe_cab", "Cab with two doors' width", BACKHOE), _place("dumper_cab", "Cab", DUMPER), _place("site_cab", "Small cab", SITE))
