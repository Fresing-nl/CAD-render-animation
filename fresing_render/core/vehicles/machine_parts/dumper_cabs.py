"""The dumpers' cabs (task 0891f, round 2): glass in black between posts, below it the machine's own colour, a roof of its own shape over it, mirrors on wide
bows. One way to make them, a line of numbers per look, in shares of the cab's length (0 = its front, 1 = its back) and height (0 = the floor, 1 = the roof).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import FRONT, SIDE, TOP, Door, Model, cross, m3, prism, rbox
from . import dumper_forms as D
from ._kit import Mount, Place
from .earth_cabs import driver, screen

ROUND = m3.JoinType.Round


@dataclass(frozen=True)
class Look:
    front: tuple = ((.0, -.02), (.008, .42), (.088, .92))               # its front edge from below, seen from the side
    back: tuple = ((.985, .92), (1.0, .50), (1.0, -.02))              # its rear edge from above
    round_: tuple = (.05, .5, .08, .08, .9, .05)                      # the corners' radii, metres
    panes: tuple = ((1, 2),)                                          # between which points of the front edge a pane stands
    left: tuple = (("pane", .05, .60, .43), ("door", .69, .975, .02, .50))       # (what, from, to, its lower edge, a door's window's lower edge)
    right: tuple = (("pane", .05, .60, .43), ("door", .69, .975, .02, .50))
    rear: float = .52                                                 # the rear pane's lower edge; 0 = none
    mesh: bool = False                                                # a guard of bars before the rear pane
    posts: float = .055
    belt: float = .40                                                 # below this it is painted as the machine
    pillar: tuple = (.625, .695)                                      # and between these two from bottom to top; () = none
    over: tuple = (.09, .08, .07)                                     # the roof stands over in front, behind, at the sides (metres)
    roof: tuple = ((0, -.075), (.25, -.035), (.62, 0), (1, -.004))      # its top's line: share of its length from the front, metres above the highest
    high: float = .13
    chamfer: tuple = (.22, .28)                                       # the roof's front corners cut: along, across
    lamps: int = 2
    bows: tuple = (.62, .80, .03)                                     # the mirrors' bows: how far out, how high, how far in front; () = none
    rails: str = "orange_plate"                                       # the bar round the roof's edge; "" = none
    seat: float = .50
    lever: bool = True
    face: tuple = ()                                                  # a dark field with slats on the front under the pane: from, to


HAUL = Look()
OLD = Look(front=((.0, -.02), (.0, .42), (.035, .92)), round_=(.03, .03, .05, .05, .05, .03), roof=((0, 0), (1, 0)), high=.09, chamfer=(.05, .05), rails="", lamps=1, pillar=(.62, .70), belt=.42)
ROCK = Look(front=((.03, -.02), (.0, .30), (.0, .40), (.17, .92)), back=((.83, .92), (.985, .50), (1.0, -.02)), round_=(.05, .2, .2, .06, .06, .3, .05), panes=((2, 3),), left=(("door", .20, .68, .02, .40), ("pane", .73, .96, .40)), right=(("pane", .06, .52, .40), ("pane", .57, .96, .40)),
            rear=.42, belt=.36, pillar=(), over=(.08, .02, .03), roof=((0, -.03), (.3, 0), (1, 0)), high=.12, chamfer=(.05, .05), bows=(), rails="", lamps=0)
TRACK = Look(front=((.012, -.02), (.0, .10), (.012, .40), (.090, .92)), back=((.985, .92), (1.0, .50), (1.0, -.02)), round_=(.08, .4, .5, .10, .10, .5, .06), panes=((2, 3),), left=(("door", .17, .695, .02, .40), ("pane", .745, .945, .48)), right=(("pane", .05, .95, .42),),
             rear=.42, belt=.36, pillar=(.655, 1.0), over=(.045, .085, .03), roof=((0, -.036), (.10, -.02), (.4, 0), (1, -.006)), high=.095, chamfer=(.07, .10), bows=(.30, .62, .10), rails="", lamps=2, face=(.185, .360))
SITE = Look(front=((.02, -.02), (.0, .10), (.0, .44), (.10, .92)), back=((.96, .92), (1.0, .50), (1.0, -.02)), round_=(.05, .4, .8, .07, .07, .8, .05), panes=((1, 2), (2, 3)), left=(("door", .05, .62, .02, .07), ("pane", .67, .955, .40)), right=(("pane", .05, .60, .07), ("pane", .67, .955, .40)), posts=.045, rear=.36, belt=.0, pillar=(),
            over=(.05, .03, .02), roof=((0, -.02), (.3, 0), (1, 0)), high=.085, chamfer=(.05, .06), bows=(.22, .52, .06), rails="", lamps=1)


class Cab:
    """Its places on this machine."""
    def __init__(self, v, look):
        self.k = look
        self.L, self.x1 = v.room[0], v.seat[0] + v.room[0] / 2
        self.c, self.w = v.seat[1], v.room[1] / 2
        self.z0, self.top, self.h = v.floor, v.top, v.top - v.floor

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


def opening(f, inner, a, b, low, r=.05, hi=1.2):
    q = cross(inner) ^ m3.CrossSection([[(f.x(b), f.z(low)), (f.x(a), f.z(low)), (f.x(a), f.z(hi)), (f.x(b), f.z(hi))]])
    n = pick(40, 28, 4)
    P = q.offset(-r, ROUND, 2.0, n).offset(r, ROUND, 2.0, n).simplify(pick(.00005, .00005, .006)).to_polygons()
    return np.asarray(max(P, key=lambda p: abs(cross(p).area())))


def cab(look):
    @drawn
    def make(v):
        f = Cab(v, look)
        return close_(v, f) if X.near() else far(v, f)
    return make


def close_(v, f):
    k, x, z, c, w = f.k, f.x, f.z, f.c, f.w
    out, doors, r, t = [], [], .040, .045
    n, pts = pick(5, 4, 1), f.side()
    line = K._ccw(rounded(pts, k.round_, n))
    shell = D.curved(pts, k.round_, SIDE, c - w, c + w, r) - X.cushion(K._ring(X.less(K._ccw(rounded(pts, [max(q, .046) for q in k.round_], n))), t), 0, SIDE, c - w + t, c + w - t, 0)
    inner = K.grown(line, -k.posts)
    push = lambda q, a, b: prism(q if isinstance(q, m3.CrossSection) else cross(q), SIDE, a, b)       # noqa: E731
    frame, leaves, glass = shell, [], []
    for s, sides in ((1, k.left), (-1, k.right)):
        yo = c + s * w
        a, b = sorted((yo - s * .075, yo + s * .1))
        where = K.plane((0, yo, 0), (-s, 0, 0), (0, 0, 1.0))
        for what, f0, f1, low, *more in sides:
            if what == "pane":
                W = opening(f, inner, f0, f1, low)
                frame = frame - push(X.less(W, .0004), a, b)          # (the rubber lies over this edge)
                glass.append((out, "SIDE", W * [-s, 1], where))
                continue
            edge = opening(f, K.grown(line, -.020), f0 - .02, f1 + .015, low, .05)
            gap = cross(edge)
            W = opening(f, K.grown(edge, -k.posts * .82), f0, f1, more[0], .05)
            leaf = (shell ^ push(gap.offset(-.004, ROUND, 2.0, 48), *sorted((yo - s * .060, yo + s * .1)))) - push(X.less(W, .0004), a, b)
            frame = frame - push(gap.offset(.004, ROUND, 2.0, 48), a, b)
            node = "door_fl" if s > 0 else "door_fr"
            leaves.append((leaf, edge, s, yo, node))
            doors.append([])
            glass.append((doors[-1], "DOOR", W * [-s, 1], where))
    wide, F, fronts = w - k.posts - .012, f.P(k.front), []
    for i, j in k.panes:
        A, B = F[i], F[j]
        u = np.array([B[0] - A[0], 0, B[1] - A[1]])
        L = np.linalg.norm(u)
        where = K.plane((A[0], c, A[1]), (0, 1.0, 0), u / L)
        lo, hi = .035, L - (.035 if j < len(F) - 1 else k.posts + .02)
        o = rounded([(-wide, lo), (wide, lo), (wide, hi), (-wide, hi)], .055, pick(6, 6, 1))
        frame = frame - prism(cross(X.less(o, .0004)), where[0], -.10, .10).translate(tuple(where[1]))
        glass.append((out, "FRONT", o, where))
        fronts.append((where, L, lo, hi))
    if k.rear:
        A, B = f.P(k.back)[1], f.P(k.back)[0]
        u = np.array([B[0] - A[0], 0, B[1] - A[1]])
        L = np.linalg.norm(u)
        where = K.plane((A[0], c, A[1]), (0, -1.0, 0), u / L)
        o = rounded([(-wide, z(k.rear) - A[1]), (wide, z(k.rear) - A[1]), (wide, L - k.posts - .05), (-wide, L - k.posts - .05)], .06, pick(6, 6, 1))
        frame = frame - prism(cross(X.less(o, .0004)), where[0], -.12, .12).translate(tuple(where[1]))
        glass.append((out, "REAR", o, where))
    # ---- what is painted as the machine: below the windows, and one post
    zone = prism(cross([(x(1) - 1, z(-1)), (x(0) + 1, z(-1)), (x(0) + 1, z(k.belt)), (x(1) - 1, z(k.belt))]), SIDE, c - w - 1, c + w + 1) if k.belt > 0 else None
    if k.pillar:
        a, b = k.pillar
        q = prism(cross([(x(b), z(-1)), (x(a), z(-1)), (x(a), z(2)), (x(b), z(2))]), SIDE, c - w - 1, c + w + 1) - m3.Manifold.cube((9, 2 * w - .10, 9), True).translate((x(.5), c, z(.5)))
        zone = q if zone is None else zone + q
    if zone is not None:
        out.append(D.piece("CAB PANEL", "body", frame ^ zone))
        frame = frame - zone
    out.append(D.piece("CAB FRAME", "blackpaint", frame))
    for (leaf, edge, s, yo, node), door in zip(leaves, doors):
        door.append(D.piece("CAB DOOR", "blackpaint", leaf))
        out += X.seal("DOOR SEAL", K.grown(edge, -.012) * [-s, 1], K.plane((0, yo - s * .055, 0), (-s, 0, 0), (0, 0, 1.0)), .012, .012)
    for to, name, o, where in glass:
        to += X.pane(name, o, where)
    m = Model(out)
    roof(m, f)
    out += outside(f, fronts, leaves, doors)
    lamps(m, f)
    inside(m, f)
    hinges(m, f, leaves, doors, v)
    m.boxes = [((f.L, 2 * w, v.top - v.floor), (x(.5), c, (v.top + v.floor) / 2))]
    return m


def hinges(m, f, leaves, doors, v):
    for (_leaf, edge, s, yo, node), door in zip(leaves, doors):
        if s < 0:                                                     # one door opens in the app: the driver's
            m.parts += door
            continue
        at = (float(edge[:, 0].min()), yo - s * .012, f.z(.1))
        for p in door:
            p.node = node
        if v.doors == "open":
            t = math.radians(-115.0 * s)
            Q = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.0]])
            door = [p.moved(Q, np.array(at) - Q @ np.array(at)) for p in door]
        m.parts += door
        m.doors[node] = Door(at, "z", 115.0 * s)


def far(v, f):
    """For traffic: posts, panes, the roof."""
    k, w, c = f.k, f.w, f.c
    side = f.side()
    zb = f.z(max(k.belt, .10))
    out = [X.slab("CAB GLASS", "pane", side, SIDE, c - w + .02, c + w - .02, 0), X.slab("CAB SIDE", "body" if k.belt > 0 else "blackpaint", [side[0], (f.front_at(zb), zb), (f.front_at(zb, True), zb), side[-1]], SIDE, c - w, c + w, 0)]
    a_, b_ = k.pillar or (.62, .66)
    for a, b, mat in ((f.P(k.front)[-2], f.P(k.front)[-1], "blackpaint"), (f.P([((a_ + b_) / 2, .05)])[0], f.P([((a_ + b_) / 2, .93)])[0], "body" if k.pillar else "blackpaint"), (f.P(k.back)[1], f.P(k.back)[0], "blackpaint")):
        for s in BOTH:
            y = c + s * (w - .02)
            out.append(X.slab("CAB FRAME", mat, [(a[0] - .04, a[1]), (a[0] + .04, a[1]), (b[0] + .04, b[1]), (b[0] - .04, b[1])], SIDE, y - .022, y + .022, 0))
    x0, x1, y = roof_line(f)
    out += [X.slab("CAB ROOF", "body", roof_side(f), SIDE, c - y, c + y, 0), rbox("SEAT", "vinyl", (.14, .50, .80), (f.x(k.seat) - .25, c, f.z(.36)), 0, 0)]
    for s in BOTH if k.bows else ():
        d, h, e = k.bows
        zt = f.top - k.high - .03
        out.append(rbox("MIRROR", "plastic", (.05, .23, .46 * h), (f.front_at(zt) - .06 + e, c + s * (w - .19 + d), zt - .10 - .23 * h), 0, 0))
    m = Model(out)
    m.boxes = [((f.L, 2 * w, v.top - v.floor), (f.x(.5), c, (v.top + v.floor) / 2))]
    return m


def roof_line(f) -> tuple:
    """From x to x, and half its width."""
    k = f.k
    return f.x(k.back[0][0]) - k.over[1], f.x(k.front[-1][0]) + k.over[0], f.w + k.over[2]


def roof_side(f):
    x0, x1, _y = roof_line(f)
    top = [(x1 - a * (x1 - x0), f.top + b) for a, b in f.k.roof]
    return [(x0, f.top - f.k.high), (x1, f.top - f.k.high), *top]


def roof(m, f):
    k, c = f.k, f.c
    x0, x1, y = roof_line(f)
    z0 = f.top - k.high
    line = D.rows([(x1 - a * (x1 - x0), f.top + b) for a, b in k.roof])
    a, b = k.chamfer
    half = [(x0, y, .10), (x1 - a, y, .12), (x1, y - b, .12)] if a > .06 else [(x0, y, .10), (x1, y, .10)]

    def to(V):
        q = np.clip((V[:, 2] - z0) / k.high, 0, 1)
        return np.stack([V[:, 0], V[:, 1] + c, V[:, 2] + q * (line(V[:, 0]) - f.top - .012 * (V[:, 1] / y) ** 2)], 1)
    M = D.blown(half, min(.045, k.high * .6), z0, f.top, to, foot=.010)
    if K.close():                                                     # the hatch, a field pressed in
        xm, h = x0 + .33 * (x1 - x0), .26
        g = cross(rounded([(xm - h, c - h), (xm + h, c - h), (xm + h, c + h), (xm - h, c + h)], .09, 8))
        M = M - prism(g - g.offset(-.008, ROUND, 2.0, 32), TOP, f.top - .040, f.top + .1)
    m.parts.append(D.piece("CAB ROOF", "body", M))
    m.parts.append(X.slab("ROOF GUTTER", "seal", rounded([(x0 + .03, c - y + .03), (x1 - max(a, .03), c - y + .03), (x1 - .03, c - y + max(b, .03)), (x1 - .03, c + y - max(b, .03)), (x1 - max(a, .03), c + y - .03), (x0 + .03, c + y - .03)], .05, pick(4, 2, 1)), TOP, z0 - .014, z0 + .004, 0))
    if k.rails:
        q = y + .030
        for s in BOTH:                                                # along the sides, and round the front's corners
            P = [(x0 + .22, c + s * (y - .02), z0 + .035), (x0 + .22, c + s * q, z0 + .035), (x1 - a - .02, c + s * q, z0 + .035), (x1 + .045, c + s * (y - b), z0 + .035)]
            m.parts += X.pipe([*P, (x1 + .045, c + s * .02, z0 + .035)], .013, .05, k.rails, "ROOF RAIL", False)
    m.parts.append(tube("AERIAL", "blackpaint", [(x0 + .12, c - y + .12, float(line(x0 + .12)) - .02), (x0 + .12, c - y + .12, float(line(x0 + .12)) + .03), (x0 + .06, c - y + .12, f.top + .16)], [.014, .008, .003], pick(8, 3, 3)))


def outside(f, fronts, leaves, doors) -> list:
    """The wiper, the door's handle, its hinges, the bars before the rear pane, the mirrors on their bows."""
    k, c, w = f.k, f.c, f.w
    out = []
    where, L, lo, hi = fronts[-1]
    lay = lambda ps: [K.laid(p, where) for p in X.flat(ps)]           # noqa: E731
    if K.close():
        a, b, half = (.10, lo + .02), (.02, lo + (hi - lo) * .52), min(.34, (hi - lo) * .36)
        out += lay([tube("WIPER", "blackpaint", [(a[0], a[1], .030), (a[0] - .02, (a[1] + b[1]) / 2, .040), (b[0], b[1], .026)], [.010, .008, .006], 8), tube("WIPER", "blackpaint", [(a[0] - .06, a[1], .030), (a[0] - .07, (a[1] + b[1]) / 2, .036), (b[0] - .02, b[1] - .05, .026)], .005, 6),
                    X.turned("WIPER", "blackpaint", [(0, -.01), (.030, -.01), (.030, .02), (.02, .035), (0, .035)], 16).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (a[0] - .02, a[1] - .005, .004)),
                    X.slab("WIPER BLADE", "rubber", [(b[0] - .005, b[1] - half), (b[0] + .005, b[1] - half), (b[0] + .005, b[1] + half), (b[0] - .005, b[1] + half)], K.FLAT, .006, .020, .001)])
    for (_leaf, edge, s, yo, node), door in zip(leaves, doors):
        x0, x1 = edge[:, 0].min(), edge[:, 0].max()
        if K.close():
            for q in (.10, .45, .80):
                out += X.hinge((x0, yo + s * .001, f.z(q)), (0, 0, 1), (0, s, 0), .085, .010, .034)
        w_ = K.against(np.array([x1 - .060, yo + s * .002, f.z(.30)]), (0, s, 0))
        o = rounded([(-.032, -.060), (.032, -.060), (.032, .060), (-.032, .060)], .012, pick(4, 2, 1))
        door += [K.laid(p, w_) for p in (X.slab("DOOR HANDLE", "plastic", o, K.FLAT, -.004, .008, .003), *few(X.slab("DOOR HANDLE", "plastic", rounded([(-.075, -.014), (.020, -.014), (.020, .014), (-.075, .014)], .010, 3), K.FLAT, .020, .034, .005), rbox("DOOR HANDLE", "plastic", (.018, .02, .024), (.006, 0, .014), 0, 0)))]
    if k.rear and k.mesh:
        x = f.x(1) - .035
        out += [tube("CAB GUARD", "blackpaint", [(x, y, f.z(k.rear)), (x, y, f.z(.90))], .007, pick(6, 4, 3)) for y in np.linspace(c - w + .12, c + w - .12, pick(9, 6, 2))]
    if k.face:
        za, zb = f.z(k.face[0]), f.z(k.face[1])
        wide, xa = w - .12, max(f.front_at(za), f.front_at(zb))
        o = rounded([(c - wide, za), (c + wide, za), (c + wide, zb), (c - wide, zb)], .05, pick(6, 3, 1))
        out.append(X.slab("CAB FACE", "blackpaint", o, FRONT, xa - .04, xa + .006, pick(.004, 0, 0), seg=1))
        out += few(*(rbox("CAB FACE", "greypaint", (.012, 2 * wide - .06, .014), (xa + .008, c, za + (zb - za) * (i + .5) / 6), .003, 1) for i in range(6)))
    for s in BOTH if k.bows else ():
        out += mirror(k, f, s)
    return out


def mirror(k, f, s) -> list:
    """A bow from under the roof out to the side and back to the bonnet, two mirrors on it."""
    d, h, e = k.bows
    zt = f.top - k.high - .03
    a = np.array([f.front_at(zt) - .03, f.c + s * (f.w - .02), zt])
    x, y, z1 = a[0] + e, a[1] + s * d, zt - h
    low = np.array([f.front_at(z1) - .02, f.c + s * (f.w - .02), z1])
    n = pick(9, 6, 3)
    out = X.pipe([a, (x, y, zt), (x, y, z1), low], .016, .09, name="MIRROR ARM", nuts=False)
    out.append(tube("MIRROR ARM", "blackpaint", [(x + (a[0] - x) * .82, y + (a[1] - y) * .82, zt), (x + (low[0] - x) * .30, y + (low[1] - y) * .30, z1)], .011, n)) if d > .4 else None
    for z0, zq, half in ((zt - .10 - .46 * h, zt - .10, .115), (z1 + .06, z1 + .06 + .24 * h, .125)):
        yy, m_ = y - s * .17, (z0 + zq) / 2
        w_ = K.against((x - .035, yy, m_), (-1.0, -.24 * s, 0))
        hh = (zq - z0) / 2
        o = [(-half, -hh), (half, -hh), (half, hh), (-half, hh)]
        out += [X.pressed("MIRROR", "plastic", o, .045, K.FLAT, -.065, 0, (.026, .004), pick(5, 3, 1), pick(3, 1, 1)).moved(*w_), X.slab("MIRROR GLASS", "chrome", K.grown(rounded(o, .045, pick(7, 3, 1)), -.012), K.FLAT, -.002, .0008, 0).moved(*w_)]
    yy = y - s * .17
    out.append(tube("MIRROR ARM", "blackpaint", [(x - .015, yy, zt), (x - .015, yy, z1)], .011, n))
    return out


def lamps(m, f):
    k, c = f.k, f.c
    x0, x1, y = roof_line(f)
    z1 = f.top - k.high - .050                                        # they hang under the roof's front edge
    spots = [(x1 - k.chamfer[0] - .02, s * (y - .10 - .16 * i) - (0 if i == 0 else 0), 1, f"cab_front_{'l' if s > 0 else 'r'}{i + 1}") for s in BOTH for i in range(k.lamps)]
    spots += [(x0 + .05, s * (y - .16), -1, f"cab_rear_{'l' if s > 0 else 'r'}") for s in BOTH]
    for xx, yy, way, name in spots:
        xx = max(xx, f.front_at(z1) + .055) if way > 0 else min(xx, f.front_at(z1, True) - .055)
        with X.level("near" if K.close() else "light"):
            K.work_lamp(m, name, (xx + way * .018, c + yy, z1), (way, 0, -.15), size=(.125, .080, .055), bow=False)
        m.parts += few(rbox("LAMP BRACKET", "blackpaint", (.035, .05, .030), (xx - way * .015, c + yy, z1 + .046), .003, 1))


def room_for(f) -> tuple:
    """(the seat's middle, ``foot``, ``near_`` of ``earth_cabs.driver``) so that everything stands inside the cab's front."""
    z0, x = f.z0 + .012, f.x(f.k.seat)
    P = [(.80, .01), (.77, .42), (.63, .66), (.49, .715)]
    wall = lambda h: f.front_at(z0 + h) - .085                        # noqa: E731
    over = lambda foot: max([x + .455 + (d - .455) * foot - wall(h) for d, h in P] + [x + .62 - wall(.86)])      # noqa: E731
    foot = next((q for q in np.linspace(1, .45, 12) if over(q) <= 0), .45)
    more = max(over(foot), 0.0)
    back = min(more, max(x - .40 - (f.x(1) + .07), 0.0))
    return x - back, float(foot), more - back


def inside(m, f):
    k, x, z, c, w = f.k, f.x, f.z, f.c, f.w
    out = [X.slab("CAB FLOOR", "rubber", rounded([(x(1) + .05, c - w + .05), (x(0) - .05, c - w + .05), (x(0) - .05, c + w - .05), (x(1) + .05, c + w - .05)], .03, 2), TOP, f.z0 - .01, f.z0 + .012, 0)]
    xs, foot, near_ = room_for(f)
    if k.lever is not None:
        driver(m, xs, c, f.z0 + .012, k.lever, foot=foot, near_=near_)
        zt = f.z(.50)
        xf = f.front_at(zt)
        if xf - xs > .85:                                             # a dashboard across under the front pane
            zd = f.z(max(k.front[-2][1], .30))
            out.append(X.pressed("DASHBOARD", "plastic", [(xf - .06, zd - .26), (xf - .06, zd + .03), (xf - .20, zd + .05), (xf - .36, zd - .02), (xf - .30, zd - .26)], [.03, .06, .10, .06, .06], SIDE, c - w + .06, c + w - .06, .02, pick(6, 3, 1), pick(4, 1, 1)))
        screen(m, (xf - .28, c - w + .22, f.z(.50)), (-1, .55, .08))
        out.append(tube("SCREEN ARM", "blackpaint", [(xf - .24, c - w + .17, f.z(.50)), (xf - .16, c - w + .11, f.z(.42))], .013, pick(8, 4, 3)))
    zl = f.top - k.high - .006
    out.append(X.slab("ROOF LINING", "headliner", rounded([(x(.90), c - w + .09), (x(.22), c - w + .09), (x(.22), c + w - .09), (x(.90), c + w - .09)], .04, pick(3, 1, 1)), TOP, zl, zl + .02, pick(.006, 0, 0)))
    zb = f.z(min(k.rear or .34, .36))
    if xs - .39 > x(.88):
        out.append(X.pressed("REAR SHELF", "plastic", [(x(.89), f.z0 + .02), (x(.90), zb - .02), (x(1) + .06, zb - .02), (x(1) + .06, f.z0 + .02)], [.02, .04, .02, .02], SIDE, c - w + .06, c + w - .06, .018, pick(6, 2, 1), pick(3, 1, 1)))
    m.parts += out


def mounts(look):
    def at(v):
        f = Cab(v, look)
        x0, x1, w = roof_line(f)
        line = D.rows([(x1 - a * (x1 - x0), f.top + b) for a, b in look.roof])
        return {"roof_front": Mount((x1 - .36, f.c, float(line(x1 - .36)) - .004), (0, 0, 1), w - .30), "roof_rear": Mount((x0 + .20, f.c, float(line(x0 + .20)) - .004), (0, 0, 1), w - .24), "post_l": Mount((f.x(sum(look.pillar or (.64, .64)) / 2), f.c + f.w - .002, f.z(.70)), (0, 1, 0), .10),
                "post_rear": Mount((f.x(.97), f.c + f.w - .002, f.z(.24)), (0, 1, 0), .10)}
    return at


def place(i, label, look, weight=4):
    return Place(i, label, cab(look), weight=weight, asks=("floor", "top", "seat", "room", "doors"), mounts=mounts(look) if look is not ROCK else (lambda v: {i: m for i, m in mounts(look)(v).items() if i[:4] != "roof"}), gives=("roof", "door"))


MODULES = (place("haul_cab", "Cab", HAUL), place("haul_cab_old", "Cab of the nineties", OLD, 1), place("rock_cab", "Cab beside a deck", ROCK), place("track_cab", "Cab", TRACK), place("round_cab", "Cab, round it glass", SITE))
