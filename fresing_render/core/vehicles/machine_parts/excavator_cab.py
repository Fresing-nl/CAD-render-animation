"""An excavator's cab (task 0908b): a pressed frame with round edges that holds real panes in rubber, a door that is a piece of its own with a gap round it, the roof
with its hatch and lamps; inside the seat between its two consoles, the travel levers with their pedals, the screen.

Places read off a maker's side and rear view of a 22 t; the cab stands between ``Place``'s ``seat`` and ``room``.
"""
from __future__ import annotations

import math

import numpy as np

from .. import excavator_kit as X
from ..excavator_kit import BOTH, drawn, few, pick, tube
from ..kit import FRONT, SIDE, TOP, Door, Model, rbox, rounded
from ._kit import Mount, Place

K = X.K
UP = 1.700                                                           # where the front window's two panes meet
FRONT_ = [(-.452, 1.262), (-.452, UP), (-.662, 2.800)]               # the front edge, seen from the side


class Cab:
    """Its places in this size class: ``x(q)``, ``z(q)`` as in the drawing; ``yi`` / ``yo`` = its flank to the boom and to the outside."""
    def __init__(self, v):
        self.k = dict(v.n).get("boom", 5.7) / 5.7
        self.x1 = v.seat[0] + v.room[0] / 2
        self.yo, self.yi = v.seat[1] + v.room[1] / 2, v.seat[1] - v.room[1] / 2
        self.c = v.seat[1]
        self.zf, self.top = v.floor, v.top
        self.zk = (v.top - v.floor) / 1.705                          # a small machine's cab is as high as a man needs

    def x(self, q):
        return self.x1 + (q + .440) * self.k

    def z(self, q):
        return self.zf + (q - 1.250) * self.zk

    def P(self, pts):
        return [(self.x(a), self.z(b)) for a, b in pts]


def front_at(z, pts) -> float:
    return float(np.interp(z, [p[1] for p in pts], [p[0] for p in pts]))


@drawn
def cab(v):
    f = Cab(v)
    x, z, yi, yo = f.x, f.z, f.yi, f.yo
    fr = f.P(FRONT_)
    if not X.near():
        return far(v, f, fr)
    out, door, r = [], [], .055
    pts, rr = [*fr, (x(-2.100), z(2.800)), (x(-2.215), z(2.05)), (x(-2.222), z(1.262))], [.057, 1.2, .10, .10, 1.6, .057]
    n = pick(10, 5, 1)
    skin = X.cushion(pts, rr, SIDE, yi, yo, r, n, pick(6, 3, 1))
    shell = skin - X.cushion(K._ring(K._ccw(rounded(pts, rr, n)), .048), 0, SIDE, yi + .048, yo - .048, 0)
    curve = X.Curve(pts, rr, SIDE, yi, yo, r)                         # where its shine comes from
    # ---- the windows, drawn on the sides
    low = lambda pts, rr: rounded(f.P(pts), rr, pick(8, 3, 1))        # noqa: E731
    W1 = low([(-.565, 1.475), (-.566, UP), (-.752, 2.700), (-1.455, 2.700), (-1.455, 1.845), (-1.270, 1.845), (-.950, 1.475)], [.05, .5, .07, .07, .05, .12, .12])
    W2 = low([(-1.665, 1.845), (-1.665, 2.700), (-2.030, 2.700), (-2.110, 1.845)], [.06, .07, .07, .06])
    W3 = low([(-.565, 1.475), (-.566, UP), (-.752, 2.700), (-2.030, 2.700), (-2.110, 1.845), (-1.270, 1.845), (-.950, 1.475)], [.05, .5, .07, .07, .06, .12, .12])
    edge = low([(-.508, 1.318), (-.508, UP + .01), (-.703, 2.752), (-1.560, 2.752), (-1.560, 1.318)], [.05, .5, .09, .08, .06])      # the door's
    wide = (yo - yi) / 2 - .070                                       # the front panes' half width
    u = np.array([fr[2][0] - fr[1][0], 0, fr[2][1] - fr[1][1]])
    L = np.linalg.norm(u)
    u /= L
    top_ = K.plane((fr[1][0], f.c, fr[1][1]), (0, 1.0, 0), u)         # looks forward: right of who stands before it = +y
    low_ = K.plane((fr[0][0], f.c, fr[0][1]), (0, 1.0, 0), (0, 0, 1.0))
    F1 = rounded([(-wide, .020), (wide, .020), (wide - .005, L - .105), (-wide + .005, L - .105)], [.03, .03, .08, .08], pick(8, 4, 1))
    F0 = rounded([(-wide, z(1.375) - fr[0][1]), (wide, z(1.375) - fr[0][1]), (wide, fr[1][1] - fr[0][1] - .014), (-wide, fr[1][1] - fr[0][1] - .014)], [.09, .09, .03, .03], pick(8, 4, 1))
    B1 = rounded([(-wide + .03, z(2.245)), (wide - .03, z(2.245)), (wide - .03, z(2.690)), (-wide + .03, z(2.690))], .06, pick(8, 4, 1))
    through = lambda o, where: X.prism(X.cross(o), where[0], -.12, .12).translate(tuple(where[1]))      # noqa: E731
    side = lambda o, a, b: X.prism(X.cross(o) if isinstance(o, np.ndarray) else o, SIDE, a, b)          # noqa: E731
    frame = shell - side(W3, yi - .1, yi + .1) - through(F1, top_) - through(F0, low_) - X.prism(X.cross(B1 + [f.c, 0]), FRONT, x(-2.35), x(-1.98))
    gap = X.cross(edge)
    wall = frame - side(gap.offset(.004, X.m3.JoinType.Round, 2.0, 32), yo - .075, yo + .1) - side(W2, yo - .1, yo + .1)
    leaf = (shell ^ side(gap.offset(-.004, X.m3.JoinType.Round, 2.0, 32), yo - .060, yo + .1)) - side(W1, yo - .1, yo + .1)
    # the lower part is painted, what holds the glass is black: the border runs under the windows
    line = f.P([(-.30, 1.425), (-.972, 1.425), (-1.292, 1.795), (-2.40, 1.795)])
    under = side(np.array([*line, (x(-2.40), z(1.0)), (x(-.30), z(1.0))]), yi - .2, yo + .2)
    for name, M, to in (("CAB FRAME", wall - under, out), ("CAB SIDE", wall ^ under, out), ("CAB DOOR", leaf - under, door), ("CAB DOOR", leaf ^ under, door)):
        to.append(X.true(X.solid(name, "body" if to is out and name == "CAB SIDE" or to is door and len(door) else "blackpaint", M, 32), curve))
    out += X.seal("DOOR SEAL", K.grown(rounded(np.array(f.P([(-.508, 1.318), (-.508, UP + .01), (-.703, 2.752), (-1.560, 2.752), (-1.560, 1.318)])), .07, pick(12, 3, 1)), -.010) * [-1, 1], K.plane((0, yo - .052, 0), (-1.0, 0, 0), (0, 0, 1.0)), .012, .012)
    # ---- the panes
    L_ = K.plane((0, yo, 0), (-1.0, 0, 0), (0, 0, 1.0))
    R_ = K.plane((0, yi, 0), (1.0, 0, 0), (0, 0, 1.0))
    B_ = K.plane((x(-2.215) - (x(-2.100) - x(-2.215)) / (z(2.8) - z(2.05)) * z(2.05), f.c, 0), (0, -1.0, 0), ((x(-2.100) - x(-2.215)) / (z(2.8) - z(2.05)), 0, 1.0))
    door += K.pane_in("DOOR", W1 * [-1, 1], L_)
    out += K.pane_in("SIDE", W2 * [-1, 1], L_) + K.pane_in("SIDE", W3, R_) + K.pane_in("REAR", B1, B_)
    bow = lambda a, b: .012 * (a / wide) ** 2                         # noqa: E731    the front pane is bent a little
    out += K.pane_in("FRONT", F1, top_, curve=None) + K.pane_in("LOWER FRONT", F0, low_)
    del bow
    out += roof(v, f)
    out += outside(v, f, fr, u, top_, L, wide, door)
    m = Model(out)
    if X.near():
        interior(m, v, f)
        lamps(m, f)
    hinge = (x(-1.560), yo - .012, z(1.4))
    turn = math.radians(-105.0 if v.doors == "open" else 0.0)
    for p in door:
        p.node = "door_fl"
    if turn:
        c, s = math.cos(turn), math.sin(turn)
        Q = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
        door = [p.moved(Q, np.array(hinge) - Q @ np.array(hinge)) for p in door]
    m.parts += door
    m.doors["door_fl"] = Door(hinge, "z", 105.0)
    m.boxes = [((x(-.46) - x(-2.22), yo - yi, z(2.9) - z(1.25)), ((x(-.46) + x(-2.22)) / 2, f.c, (z(2.9) + z(1.25)) / 2))]
    return m


def far(v, f, fr):
    """For traffic: posts, panes and the roof."""
    x, z, yi, yo = f.x, f.z, f.yi, f.yo
    side = [*fr, (x(-2.2), z(2.8)), (x(-2.222), z(1.262))]
    belt = f.P([(-.452, 1.42), (-.95, 1.42), (-1.28, 1.80), (-2.22, 1.80)])
    out = [X.slab("CAB SIDE", "body", [fr[0], *belt, (x(-2.222), z(1.262))], SIDE, yi, yo, 0), X.slab("CAB GLASS", "pane", side, SIDE, yi + .02, yo - .02, 0)]
    for a, b, w in ((fr[1], fr[2], .07), ((x(-1.56), z(1.8)), (x(-1.56), z(2.8)), .10), ((x(-2.15), z(1.8)), (x(-2.15), z(2.8)), .09)):
        for q in BOTH:
            y = yo - .02 if q > 0 else yi + .02
            out.append(X.slab("CAB FRAME", "blackpaint", [(a[0] - w, a[1]), (a[0], a[1]), (b[0], b[1]), (b[0] - w, b[1])], SIDE, y - .022, y + .022, 0))
    out.append(X.slab("CAB ROOF", "body", f.P([(-.60, 2.80), (-2.23, 2.80), (-2.2, 2.92), (-.75, 2.92)]), SIDE, yi, yo, 0))
    m = Model(out)
    m.parts += [rbox("SEAT", "vinyl", (.14, .50, .85), (x(-1.72), f.c, z(1.95)), 0, 0)]
    m.boxes = [((x(-.46) - x(-2.22), yo - yi, z(2.9) - z(1.25)), ((x(-.46) + x(-2.22)) / 2, f.c, (z(2.9) + z(1.25)) / 2))]
    return m


def crown(f, p) -> np.ndarray:
    """How high the roof is over a place: round along and more so across."""
    return f.z(2.938) - (p[:, 0] - f.x(-1.45)) ** 2 / 14.0 - (p[:, 1] - f.c) ** 2 / 6.4


def roof(v, f) -> list:
    """The roof's cap in one skin from under its edge over the round rim to the hatch, a brow over the front window; the hatch, a pane in a black frame."""
    x, z, yi, yo = f.x, f.z, f.yi, f.yo
    n, m = pick(12, 6, 2), pick(8, 4, 2)
    box_ = [(x(-2.128), yi - .006), (x(-.632), yi - .006), (x(-.632), yo + .006), (x(-2.128), yo + .006)]
    o = K._ccw(rounded(box_, [.12, .13, .13, .12], n))
    o = np.concatenate([np.linspace(a, b, max(1, int(np.linalg.norm(b - a) / pick(.16, .4, 9)) + 1), endpoint=False) for a, b in zip(o, np.roll(o, -1, 0))])
    H = rounded([(x(-.93), f.c - .30), (x(-1.52), f.c - .30), (x(-1.52), f.c + .30), (x(-.93), f.c + .30)], .06, pick(8, 4, 1))
    c = np.array([x(-1.225), f.c])
    r = .088
    rows = [np.concatenate([K._ring(o, .10), np.full((len(o), 1), z(2.757))], 1), np.concatenate([K._ring(o, .008), np.full((len(o), 1), z(2.757))], 1)]
    edge = []
    for t in np.linspace(0, math.pi / 2, m + 1):
        q = K._ring(o, r * (1 - math.cos(t)) + 1e-6)
        edge.append(np.concatenate([q, (crown(f, q) - r * (1 - math.sin(t)))[:, None]], 1))
    low = np.concatenate([o, np.full((len(o), 1), z(2.761))], 1)
    q = edge[-1][:, :2]
    d = q - c                                                         # each point's own place on the hatch's edge
    e, g = K._ccw(H), np.roll(K._ccw(H), -1, 0)
    k, cr = [], lambda p, q_: p[..., 0] * q_[..., 1] - p[..., 1] * q_[..., 0]
    for w in d:                                                       # (a ray from the middle to the edge)
        den = cr(w, g - e)
        den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        A, s_ = cr(e - c, g - e) / den, cr(e - c, w) / den
        k.append(A[(A > 0) & (s_ >= -1e-6) & (s_ <= 1 + 1e-6)].min())
    inner = c + d * np.array(k)[:, None]
    flat = []
    for t in np.linspace(0, 1, pick(7, 4, 2))[1:]:
        p = q + (inner - q) * t
        flat.append(np.concatenate([p, crown(f, p)[:, None]], 1))
    top = np.array([low, *edge, *flat])
    outer = X.skin("CAB ROOF", "body", top, ends=(None, None))
    # its shine from the true curve: out along the edge, up over the crown, a quarter round between
    n2 = K._ring(o, -.01) - o
    n2 = np.concatenate([n2 / np.linalg.norm(n2, axis=1)[:, None], np.zeros((len(o), 1))], 1)
    up = np.stack([(top[:, :, 0] - x(-1.45)) / 7.0, (top[:, :, 1] - f.c) / 3.2, np.ones(top.shape[:2])], 2)
    up /= np.linalg.norm(up, axis=2)[:, :, None]
    t = np.array([0, *np.linspace(0, math.pi / 2, m + 1), *[math.pi / 2] * len(flat)])[:, None, None]
    N = n2[None] * np.cos(t) + up * np.sin(t)
    outer.N = (N / np.linalg.norm(N, axis=2)[:, :, None]).reshape(-1, 3)
    down = flat[-1] - [0, 0, .11]
    under = []
    for a_, b_ in ((flat[-1], down), (down, rows[0]), (rows[0], rows[1]), (rows[1], low)):
        q_ = X.skin("CAB ROOF", "body", np.array([a_, b_]), ends=(None, None))
        under.append(K.part("CAB ROOF", "body", q_.V, q_.T, 40))
    out = [X.whole([outer, *under])]
    # the hatch: a tinted pane in a black frame that stands on the roof, its handle inside
    zt = z(2.955)
    out.append(X.slab("ROOF HATCH", "blackpaint", K.grown(H, .024), TOP, zt - .040, zt - .006, .008, seg=pick(2, 1, 1), holes=[K.grown(H, -.022)]))
    out.append(X.slab("ROOF HATCH GLASS", "pane", K.grown(H, -.004), TOP, zt - .0062, zt, .002))
    out += few(*[X.hinge((x(-1.545), f.c + q_ * .19, zt - .020), (0, 1, 0), (0, 0, 1), .06) for q_ in BOTH])
    out.append(tube("ROOF HATCH", "plastic", [(x(-1.0), f.c - .09, zt - .012), (x(-1.0), f.c - .09, zt - .05), (x(-1.0), f.c + .09, zt - .05), (x(-1.0), f.c + .09, zt - .012)], .009, pick(8, 5, 3)))
    if X.K.close():                                                   # its two gas struts and the rubber it lies on
        for q_ in BOTH:
            p0, p1 = np.array([x(-1.44), f.c + q_ * .272, zt - .052]), np.array([x(-1.06), f.c + q_ * .272, zt - .034])
            out += [tube("HATCH STRUT", "blackpaint", [p0, p0 + (p1 - p0) * .6], .0075, 8), tube("HATCH STRUT", "chrome", [p0 + (p1 - p0) * .6, p1], .0038, 6)]
        out.append(X.slab("HATCH SEAL", "rubber", K.grown(H, .030), TOP, zt - .046, zt - .036, 0, holes=[K.grown(H, .004)]))
    del v
    for q_ in BOTH:                                                   # what holds it, along both edges
        for a_ in (-.86, -1.22, -1.58, -1.94):
            y_ = (yo if q_ > 0 else yi) - q_ * .012
            n_ = np.array([0, q_ * .62, .78])
            p_ = np.array([x(a_), y_, crown(f, np.array([[x(a_), y_]]))[0] - .030])
            out += few(X.screw(p_, n_, .016, "blackpaint", washer=False))
    return out


def outside(v, f, fr, u, plane_, L, wide, door) -> list:
    x, z, yi, yo = f.x, f.z, f.yi, f.yo
    out = []
    # the wiper: its arm hung low right, parked upright along the post
    lay = lambda ps: [K.laid(p, plane_) for p in X.flat(ps)]          # noqa: E731
    a, b = np.array([-wide + .13, .10]), np.array([-wide + .11, .60])
    if X.K.close():
        out += lay([X.turned("WIPER", "blackpaint", [(0, 0), (.030, 0), (.027, .030), (0, .034)], 20).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (a[0], a[1], .004)), tube("WIPER", "blackpaint", [(a[0], a[1], .030), (a[0] + .004, a[1] + .16, .040), (b[0], b[1], .026)], [.010, .008, .006], 8),
                    tube("WIPER", "blackpaint", [(b[0], b[1] - .33, .020), (b[0], b[1], .026), (b[0], b[1] + .33, .020)], .0055, 6), X.slab("WIPER BLADE", "rubber", [(b[0] - .005, b[1] - .36), (b[0] + .005, b[1] - .36), (b[0] + .005, b[1] + .36), (b[0] - .005, b[1] + .36)], K.FLAT, .006, .018, .001)])
    if X.K.close():                                                   # its motor behind the glass, the washer's hose along the arm; the clips the upper pane is held by
        out += lay([X.slab("WIPER MOTOR", "plastic", rounded([(a[0] - .075, a[1] - .035), (a[0] + .045, a[1] - .035), (a[0] + .045, a[1] + .035), (a[0] - .075, a[1] + .035)], .012, 4), K.FLAT, -.085, -.020, .008, seg=2),
                    tube("WIPER MOTOR", "zinc", [(a[0] - .070, a[1], -.052), (a[0] - .150, a[1], -.052)], .026, 14), tube("WIPER", "rubber", K.through(np.array([(a[0] + .012, a[1] - .01, .010), (a[0] + .012, a[1] + .16, .036), (b[0] + .008, b[1] - .05, .028)]), .06), .0028, 5),
                    rbox("WIPER", "blackpaint", (.022, .036, .012), (b[0], b[1], .024), .003, 1)])
        for q in BOTH:
            out += lay([X.slab("WINDOW CLIP", "plastic", rounded([(q * (wide - .06) - .022, .035), (q * (wide - .06) + .022, .035), (q * (wide - .06) + .022, .085), (q * (wide - .06) - .022, .085)], .008, 3), K.FLAT, -.040, -.012, .005, seg=1)])
    # the cross bar between the panes with the two clips the upper one is pulled up by
    out.append(X.slab("CAB FRAME", "blackpaint", rounded([(f.c - wide, fr[1][1] - .012), (f.c + wide, fr[1][1] - .012), (f.c + wide, fr[1][1] + .018), (f.c - wide, fr[1][1] + .018)], .006, 2), FRONT, fr[1][0] - .030, fr[1][0] - .008, .004))
    # a rail to climb in by, on the front post; the door's handle and lock; the hinges behind
    y = yo + .055
    P = K.through([(x(-.520), yo - .004, z(1.44)), (x(-.505), y - .012, z(1.47)), (x(-.510), y, z(1.56)), (x(-.530), y, z(1.75)), (x(-.640), y, z(2.30)), (x(-.655), y - .012, z(2.37)), (x(-.675), yo - .004, z(2.40))], pick(.03, .08, .3))
    out.append(tube("CAB RAIL", "blackpaint", P, .013, pick(10, 5, 3)))
    if X.K.close():
        w = K.against((x(-.640), yo, z(1.385)), (0, 1, 0))
        o = rounded([(-.075, -.042), (.075, -.042), (.075, .042), (-.075, .042)], .018, 5)
        door += [p.moved(*w) for p in (X.slab("DOOR HANDLE", "plastic", o, K.FLAT, -.004, .006, .003), X.slab("DOOR HANDLE", "dark", K.grown(o, -.012), K.FLAT, .004, .0068, 0), X.slab("DOOR HANDLE", "plastic", rounded([(-.066, .002), (.050, .002), (.050, .030), (-.066, .030)], .010, 4), K.FLAT, .010, .022, .005),
                                        X.turned("DOOR HANDLE", "zinc", [(0, 0), (.009, 0), (.009, .004), (0, .004)], 16).moved(np.array([[1.0, 0, 0], [0, 0, -1], [0, 1, 0]]), (.055, -.016, .006)))]
        for q in (1.50, 2.10, 2.62):
            out += X.hinge((x(-1.560), yo + .001, z(q)), (0, 0, 1), (0, 1, 0), .085, .010, .034)
        out += [p.moved(*K.against((x(-1.72), yo, z(1.50)), (0, 1, 0))) for p in (X.slab("DOOR CATCH", "plastic", rounded([(-.02, -.03), (.02, -.03), (.02, .03), (-.02, .03)], .008, 3), K.FLAT, 0, .030, .005),)]
        # its number under the side window
        w = K.against((x(-1.90), yo, z(1.675)), (0, 1, 0))
        let = X.bold("FR", .115)
        out += [p.moved(t=(-X.bold_wide("FR", .115) / 2, -.0575, .0005)).moved(*w) for p in let]
    # the mirror on the front post, left
    at = np.array([x(-.690), yo, z(2.565)])
    arm = K.through([at, at + [.05, .05, .015], at + [.10, .13, .02], at + [.10, .13, -.08]], pick(.02, .06, .2))
    out.append(tube("MIRROR ARM", "blackpaint", arm, .010, pick(10, 6, 3)))
    w = K.against(at + [.075, .135, -.12], (-1.0, -.42, 0))
    o = rounded([(-.090, -.150), (.090, -.150), (.090, .150), (-.090, .150)], .045, pick(8, 4, 1))
    out += [X.slab("MIRROR", "plastic", o, K.FLAT, -.050, 0, .020).moved(*w), X.slab("MIRROR GLASS", "chrome", K.grown(o, -.012), K.FLAT, -.002, .0008, 0).moved(*w)]
    del L, u, v, yi
    return out


def lamps(m, f):
    """Two work lamps under the roof's brow and a beacon's foot behind."""
    x, z, yi, yo = f.x, f.z, f.yi, f.yo
    for n, y in (("cab_left", yo - .13), ("cab_right", yi + .13)):
        with X.level("close" if K.close() else "light"):              # (its cups are for close by)
            K.work_lamp(m, n, (x(-.622), y, z(2.835)), (1, 0, -.12), size=(.125, .070, .055), bow=False)
        m.parts += few(rbox("LAMP BRACKET", "blackpaint", (.05, .05, .012), (x(-.645), y, z(2.876)), .003, 1))
    m.parts += few(tube("AERIAL", "blackpaint", [(x(-2.05), yi + .10, z(2.88)), (x(-2.05), yi + .10, z(2.945))], [.016, .010], 12))


def interior(m, v, f):
    x, z, yi, yo, c = f.x, f.z, f.yi, f.yo, f.c
    out = []
    out.append(X.slab("CAB FLOOR", "rubber", rounded([(x(-.505), yi + .04), (x(-2.17), yi + .04), (x(-2.17), yo - .04), (x(-.505), yo - .04)], .03, 3), TOP, z(1.255), z(1.312), .005))
    # the seat: the forklift's pattern, wider, with a head rest, between two consoles
    s = Model([])
    seat(s, x(-1.44), c, z(1.62))
    out += s.parts
    for q in BOTH:
        y = c + q * .335
        o = f.P([(-1.00, 1.86), (-1.00, 1.935), (-1.12, 1.975), (-1.52, 1.955), (-1.58, 1.90), (-1.50, 1.62), (-1.22, 1.62), (-1.15, 1.84)])
        out.append(X.pressed("CONSOLE", "interior", o, [.03, .04, .06, .05, .05, .06, .06, .08], SIDE, y - .085, y + .085, .020, pick(7, 3, 1), pick(4, 1, 1)))
        out.append(X.slab("ARMREST", "vinyl", rounded([(x(-1.30), y - .05), (x(-1.62), y - .05), (x(-1.62), y + .05), (x(-1.30), y + .05)], .03, pick(5, 2, 1)), TOP, z(1.985), z(2.040), pick(.016, .010, 0), seg=pick(2, 1, 1)))
        out.append(rbox("ARMREST", "plastic", (.05, .05, .07), (x(-1.50), y, z(1.965)), pick(.006, 0, 0), pick(1, 0, 0)))
        b = np.array([x(-1.115), y, z(1.968)])                        # the joystick in its gaiter
        out += [*few(X.revolve("LEVER BOOT", "rubber", [(0, .062), (.014, .060), (.018, .050), (.028, .046), (.025, .036), (.037, .030), (.034, .020), (.047, .012), (.049, 0), (0, 0)], pick(16, 7, 5), "z", 50).moved(t=b)), tube("LEVER", "blackpaint", [b + [0, 0, .05], b + [.006, 0, .10]], .009, 8)]
        g = [(.004, 0, .085, .017), (.008, 0, .115, .021), (.010, 0, .150, .019), (.016, 0, .185, .024), (.026, 0, .210, .023), (.034, 0, .222, .012)]
        out.append(tube("LEVER", "plastic", [b + p[:3] for p in g], [p[3] for p in g], pick(12, 5, 4)))
        for i in range(8):
            out += few(rbox("SWITCH", "greypaint" if i % 2 else "ink", (.022, .020, .010), (x(-1.19) - .028 * (i // 2), y + (.026 if i % 2 else -.026), z(1.975)), .002, 1), rbox("SWITCH", ("lit_green", "lit_amber", "lit_white")[i % 3], (.004, .009, .002), (x(-1.186) - .028 * (i // 2), y + (.026 if i % 2 else -.026), z(1.981)), 0, 0))
        top = b + np.array([.035, 0, .224])                           # the buttons in its head, the roller for the thumb, the trigger in front
        for i, (dy, dz, mat_) in enumerate(((-.010, .004, "lens_red"), (.010, .004, "greypaint"), (0, -.014, "signal"))):
            out += few(X.revolve("LEVER BUTTON", mat_, [(0, 0), (.0062, 0), (.0062, .004), (.005, .0055), (0, .006)], 10, "z", 40).moved(X.laying((-.62, 0, .78)), top + [-.020 + .004 * i, dy, dz - .010]))
        out += few(tube("LEVER BUTTON", "rubber", [top + [-.030, -.006, -.034], top + [-.030, .006, -.034]], .007, 10), X.slab("LEVER BUTTON", "ink", rounded([(top[0] - .002, top[2] - .052), (top[0] + .014, top[2] - .046), (top[0] + .012, top[2] - .024), (top[0] - .002, top[2] - .022)], .004, 3), SIDE, y - .006, y + .006, .002, seg=1))
    if X.K.close():
        out += fitted(f)
    # travel levers and their pedals
    for q in BOTH:
        y = c + q * .085
        P = K.through([(x(-.86), y, z(1.33)), (x(-.86), y, z(1.52)), (x(-.90), y + q * .03, z(1.80)), (x(-.93), y + q * .045, z(2.00))], pick(.04, .1, .3))
        out += [tube("TRAVEL LEVER", "blackpaint", P, .010, pick(10, 6, 3)), tube("TRAVEL LEVER", "plastic", [P[-1] - [-.006, 0, .02], P[-1] + [-.018, 0, .09]], .016, pick(12, 6, 3)), *few(X.revolve("LEVER BOOT", "rubber", [(0, .07), (.013, .07), (.030, .045), (.026, .035), (.042, .02), (.045, 0), (0, 0)], pick(14, 6, 5), "z", 50).moved(t=(x(-.86), y, z(1.312))))]
        R = np.array([[.80, 0, -.60], [0, 1.0, 0], [.60, 0, .80]])
        y = c + q * .115
        out += few(X.slab("PEDAL", "rubber", rounded([(-.14, -.05), (.12, -.05), (.12, .05), (-.14, .05)], .015, pick(3, 1, 1)), K.FLAT, 0, .014, 0).moved(R, (x(-.72), y, z(1.42))))
        out += few([rbox("PEDAL RIB", "rubber", (.007, .085, .005), (d, 0, .016), 0, 0).moved(R, (x(-.72), y, z(1.42))) for d in np.linspace(-.12, .10, 8)])
        out += few(rbox("PEDAL", "blackpaint", (.05, .03, .12), (x(-.74), y, z(1.36)), .004, 1))
    # the screen on the right front post
    w = K.against((x(-.80), yi + .115, z(1.99)), (-1, .50, .10))
    out += [K.laid(p, w) for p in (X.slab("SCREEN HOUSING", "plastic", rounded([(-.135, -.090), (.135, -.090), (.135, .090), (-.135, .090)], .018, 4), K.FLAT, -.040, 0, .009), X.slab("SCREEN", "lit_blue", rounded([(-.120, -.066), (.120, -.066), (.120, .076), (-.120, .076)], .006, 2), K.FLAT, 0, .0008, 0))]
    if X.K.close():                                                   # what it shows: speed, fuel and warmth as bars, the picture of the rear camera, a row of keys below
        bar_ = lambda a, b, e, h_, mat_: X.slab("SCREEN PICTURE", mat_, [(a, b), (a + e, b), (a + e, b + h_), (a, b + h_)], K.FLAT, .0008, .0012, 0)      # noqa: E731
        ps = [bar_(-.110, .062, .220, .008, "lit_white"), bar_(.012, -.052, .098, .100, "greypaint"), bar_(.012, -.052, .098, .030, "castiron"), bar_(.040, -.045, .004, .040, "lit_amber"), bar_(.080, -.045, .004, .040, "lit_amber")]
        for i, (n_, mat_) in enumerate(((7, "lit_green"), (4, "lit_amber"))):
            ps += [bar_(-.108 + .0125 * j, -.018 - .030 * i, .009, .016, mat_ if j < n_ else "greypaint") for j in range(9)]
        ps += [p.moved(t=(-.108, .014, .0008)) for p in K.letters("1800", .034, "lit_white", out=.0005)]
        ps += [X.slab("SCREEN KEY", "ink", rounded([(-.112 + .046 * j, -.086), (-.074 + .046 * j, -.086), (-.074 + .046 * j, -.072), (-.112 + .046 * j, -.072)], .003, 2), K.FLAT, 0, .003, .001, seg=1) for j in range(5)]
        out += [K.laid(p, w) for p in ps]
    out.append(tube("SCREEN ARM", "blackpaint", [(x(-.74), yi + .085, z(1.97)), (x(-.66), yi + .05, z(1.95))], .014, pick(10, 5, 3)))
    # behind the seat: the shelf with the air vents; the lining under the roof
    out.append(X.pressed("REAR SHELF", "interior", f.P([(-1.80, 1.32), (-1.84, 1.98), (-1.94, 2.10), (-2.165, 2.10), (-2.165, 1.32)]), [.03, .08, .06, .03, .03], SIDE, yi + .055, yo - .055, .022, pick(9, 2, 1), pick(4, 1, 1)))
    out.append(X.slab("ROOF LINING", "headliner", rounded([(x(-.80), yi + .07), (x(-.90), yi + .07), (x(-.90), yo - .07), (x(-.80), yo - .07)], .01, 2), TOP, z(2.775), z(2.790), .004))
    out.append(X.slab("ROOF LINING", "headliner", rounded([(x(-1.56), yi + .07), (x(-2.10), yi + .07), (x(-2.10), yo - .07), (x(-1.56), yo - .07)], .03, 3), TOP, z(2.770), z(2.790), .006))
    # the floor's seal under the frame, seen from outside
    out.append(X.slab("CAB BASE", "blackpaint", rounded([(x(-.475), yi + .02), (x(-2.19), yi + .02), (x(-2.19), yo - .02), (x(-.475), yo - .02)], .05, 4), TOP, z(1.236), z(1.258), .003))
    m.parts += out
    del v


def fitted(f) -> list:
    """What a driver uses: the belt, the mat, foot rests, heater vents, the blind under the hatch, a visor in front, the lamp and the radio in the lining, a hammer to break the glass."""
    x, z, yi, yo, c = f.x, f.z, f.yi, f.yo, f.c
    out, s = [], (x(-1.44), z(1.62))
    # the belt: from its reel on the left across the cushion to the lock on the right
    P = np.array([(s[0] - .20, c + .262, s[1] - .02), (s[0] - .185, c + .262, s[1] + .085), (s[0] - .150, c + .235, s[1] + .125), (s[0] - .125, c + .16, s[1] + .112), (s[0] - .110, c + .05, s[1] + .092), (s[0] - .110, c - .06, s[1] + .092), (s[0] - .125, c - .17, s[1] + .114), (s[0] - .150, c - .235, s[1] + .120)])
    P = K.through(P, .025)
    up = np.array([(0, 1.0, .1) if q[1] > c + .24 else (.10, .25 * (q[1] - c) / .25, 1.0) for q in P])
    out.append(X.bar("SEAT BELT", "cloth_red", P, [(0, -.024), (.0022, -.024), (.0022, .024), (0, .024)], up, angle=40))
    out += [rbox("SEAT BELT", "zinc", (.036, .040, .004), P[-1] + [0, -.004, .004], .001, 1), rbox("BELT LOCK", "plastic", (.044, .060, .026), P[-1] + [-.004, -.036, -.006], .006, 2), rbox("BELT LOCK", "lens_red", (.026, .014, .004), P[-1] + [-.004, -.030, .0085], .001, 1),
            tube("BELT LOCK", "blackpaint", [P[-1] + [-.006, -.060, -.012], (s[0] - .19, c - .262, s[1] - .02)], .010, 7), rbox("BELT REEL", "plastic", (.070, .030, .075), (s[0] - .20, c + .268, s[1] - .04), .008, 2)]
    # the mat: ribs, a raised rim; foot rests on both sides of the pedals
    x0, x1, y0, y1 = x(-1.06), x(-.56), yi + .075, yo - .075
    o = rounded([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .03, 4)
    out.append(X.slab("FLOOR MAT", "solid_rubber", o, TOP, z(1.310), z(1.310) + .012, .003, seg=1, holes=[K.grown(o, -.014)]))
    out += [rbox("FLOOR MAT", "solid_rubber", (x1 - x0 - .05, .007, .006), ((x0 + x1) / 2, y_, z(1.312) + .003), 0, 0) for y_ in np.arange(y0 + .03, y1 - .02, .030)]
    R = np.array([[.80, 0, -.60], [0, 1.0, 0], [.60, 0, .80]])
    for q in BOTH:
        y_ = c + q * .300
        at = np.array([x(-.660), y_, z(1.385)])
        ps = [X.slab("FOOT REST", "blackpaint", rounded([(-.105, -.050), (.095, -.050), (.095, .050), (-.105, .050)], .012, 3), K.FLAT, 0, .005, .001, seg=1), *(rbox("FOOT REST", "rubber", (.010, .084, .005), (d, 0, .0075), .001, 1) for d in np.linspace(-.085, .075, 7))]
        out += [p.moved(R, at) for p in ps] + [rbox("FOOT REST", "blackpaint", (.010, .070, .085), at + [.030, 0, -.022], 0, 0)]
    # the heater's round vents: two in the consoles' fronts, two in the shelf behind, two at the front posts' foot
    for at, to in [((x(-1.002), c + q * .335, z(1.885)), (1, 0, .10)) for q in BOTH] + [((x(-1.868), c + q * .29, z(2.035)), (.80, 0, .60)) for q in BOTH] + [((x(-.560), (yi + .10) if q < 0 else (yo - .10), z(1.355)), (-.35, -q * .30, 1.0)) for q in BOTH]:
        w = K.against(at, to, (0, 0, 1) if abs(to[2]) < .9 else (1, 0, 0))
        ring = X.circle(0, 0, .036, 20)
        out += [p.moved(*w) for p in (X.slab("AIR VENT", "plastic", ring, K.FLAT, -.004, .008, .003, seg=1, holes=[X.circle(0, 0, .029, 20)]), X.slab("AIR VENT", "dark", X.circle(0, 0, .0295, 16), K.FLAT, -.002, .0005, 0), *(rbox("AIR VENT", "plastic", (2 * math.sqrt(.029 ** 2 - v ** 2), .0025, .008), (0, v, .003), 0, 0) for v in (-.018, -.006, .006, .018)))]
    # the blind under the hatch, half drawn out of its case; the visor at the front
    zb = z(2.762)
    out += [tube("BLIND", "plastic", [(x(-1.575), c - .31, zb), (x(-1.575), c + .31, zb)], .022, 14), X.slab("BLIND", "headliner", [(x(-1.575), c - .285), (x(-1.27), c - .285), (x(-1.27), c + .285), (x(-1.575), c + .285)], TOP, zb + .017, zb + .0185, 0), rbox("BLIND", "plastic", (.018, .59, .014), (x(-1.27), c, zb + .017), .003, 1), rbox("BLIND", "plastic", (.012, .060, .020), (x(-1.27), c, zb + .004), .003, 1)]
    out += [tube("BLIND RAIL", "alu", [(x(-.90), c + q * .305, zb + .018), (x(-1.56), c + q * .305, zb + .018)], .005, 6) for q in BOTH]
    a, d = np.array([x(-.735), 0, z(2.715)]), np.array([.12, 0, -1.0])
    a[0] -= .035
    out += [tube("SUN VISOR", "plastic", [a + [0, yi + .10, 0], a + [0, yo - .10, 0]], .016, 12), X.bar("SUN VISOR", "dark", [a + [.012, yi + .12, -.004], a + [.012, yo - .12, -.004]], [(0, -.004), (.0015, -.004), (.0015, .110), (0, .110)], (1.0, 0, .12)), tube("SUN VISOR", "plastic", [a + d * .108 + [.012, yi + .12, 0], a + d * .108 + [.012, yo - .12, 0]], .005, 8)]
    # radio and lamp in the lining, right behind; the hammer for the glass on the rear post
    out += [rbox("RADIO", "plastic", (.050, .190, .062), (x(-1.66), yi + .22, z(2.742)), .008, 2), rbox("RADIO", "lit_blue", (.002, .080, .022), (x(-1.66) + .0258, yi + .23, z(2.744)), 0, 0), rbox("CAB LAMP", "headliner", (.075, .11, .016), (x(-1.80), c + .10, z(2.762)), .004, 1), rbox("CAB LAMP", "lens_white", (.055, .085, .006), (x(-1.80), c + .10, z(2.752)), .002, 1)]
    out += [X.turned("RADIO", "zinc", [(0, 0), (.010, 0), (.010, .012), (0, .012)], 12).moved(K._turn((1, 0, 0)) @ np.array([[1, 0, 0], [0, 0, 1.0], [0, -1.0, 0]]), (x(-1.66) + .025, yi + .22 + q * .075, z(2.742))) for q in BOTH]
    h = np.array([x(-2.02), yi + .060, z(2.02)])
    out += [tube("GLASS HAMMER", "lens_red", [h, h + [0, 0, .13]], .009, 8), tube("GLASS HAMMER", "zinc", [h + [-.030, 0, .135], h + [-.026, 0, .135], h + [.026, 0, .135], h + [.030, 0, .135]], [.003, .010, .010, .003], 8)]
    # a cup in its holder on the left console, papers behind the seat
    u = np.array([x(-1.48), c + .335, z(1.955)])
    del u
    return out


def seat(m, x, y, z):
    """A driver's seat with its spring under it: ``x`` = the cushion's middle, ``z`` = where its cushion lies."""
    Sd = K.Sd
    f = lambda pts: [(x + a, z + b) for a, b in pts]                  # noqa: E731
    h = pick(.012, .020, .05)
    if not K.close():                                                 # from further off: the same outlines, pressed flat
        for name, o, r, w, e in (("SEAT CUSHION", [(.255, -.03), (.265, .055), (.20, .100), (-.03, .080), (-.23, .090), (-.25, -.03)], [.035, .04, .06, .2, .04, .035], .255, .034),
                                 ("SEAT BACK", [(-.170, .065), (-.190, .24), (-.250, .52), (-.300, .64), (-.350, .63), (-.355, .50), (-.300, .21), (-.275, .065)], [.035, .3, .20, .036, .036, .2, .3, .035], .235, .034),
                                 ("SEAT HEAD REST", [(-.295, .69), (-.300, .84), (-.345, .875), (-.395, .85), (-.385, .69)], .032, .135, .030)):
            m.parts.append(X.pressed(name, "vinyl", f(o), r, SIDE, y - w, y + w, e, pick(8, 3, 1), pick(6, 2, 1)))
    cu = K.ext(rounded(f([(.255, -.03), (.265, .055), (.20, .100), (-.03, .080), (-.23, .090), (-.25, -.03)]), [.02, .04, .06, .2, .04, .02], pick(8, 4, 1)), SIDE, y - .255, y + .255, .035)
    step = lambda q: np.clip(q, 0, 1) ** 2 * (3 - 2 * np.clip(q, 0, 1))      # noqa: E731
    dish = lambda P: .024 * step((np.abs(P[:, 1] - y) - .115) / .07) - .014   # noqa: E731
    if K.close():
        m.parts.append(K.cast("SEAT CUSHION", "vinyl", Sd(lambda P: cu.f(P - np.stack([0 * P[:, 0], 0 * P[:, 0], dish(P)], 1)), cu.lo - .02, cu.hi + .02), h, tol=4.0, even=1.5))
    bk = K.ext(rounded(f([(-.170, .065), (-.190, .24), (-.250, .52), (-.300, .64), (-.350, .63), (-.355, .50), (-.300, .21), (-.275, .065)]), [.03, .3, .20, .035, .035, .2, .3, .03], pick(8, 4, 1)), SIDE, y - .245, y + .245, .035)
    wide = K.ext(rounded([(y - .245, z + .06), (y + .245, z + .06), (y + .235, z + .46), (y + .160, z + .645), (y - .160, z + .645), (y - .235, z + .46)], [.03, .03, .2, .07, .07, .2], pick(8, 4, 1)), FRONT, -20, 20, 0)
    b = K.meet(bk, wide, .035)
    b = Sd(b.f, bk.lo, bk.hi)
    if K.close():
        m.parts.append(K.cast("SEAT BACK", "vinyl", Sd(lambda P: b.f(P - np.stack([.028 * step((np.abs(P[:, 1] - y) - .11) / .08) - .012, 0 * P[:, 0], 0 * P[:, 0]], 1)), bk.lo - .03, bk.hi + .03), h, tol=4.0, even=1.5))
    hd = K.ext(rounded(f([(-.295, .69), (-.300, .84), (-.345, .875), (-.395, .85), (-.385, .69)]), .03, pick(6, 3, 1)), SIDE, y - .135, y + .135, .04)
    if K.close():
        m.parts.append(K.cast("SEAT HEAD REST", "vinyl", hd, h, tol=4.0, even=1.5))
    m.parts += [tube("SEAT HEAD REST", "blackpaint", [(x - .33, y + q * .06, z + .60), (x - .342, y + q * .06, z + .72)], .007, 6) for q in BOTH]
    m.parts.append(X.slab("SEAT PAN", "plastic", rounded([(x + .23, y - .24), (x - .28, y - .24), (x - .28, y + .24), (x + .23, y + .24)], .04, 4), TOP, z - .060, z - .028, .01))
    n = pick(8, 3, 1)
    for i in range(n):
        d = .012 if i % 2 else 0
        a = (.235 - .06) / n
        m.parts.append(X.slab("SEAT BELLOWS", "rubber", rounded([(x + .19 - d, y - .19 + d), (x - .23 + d, y - .19 + d), (x - .23 + d, y + .19 - d), (x + .19 - d, y + .19 - d)], .03, pick(3, 1, 1)), TOP, z - .235 + a * i, z - .235 + a * (i + 1) + .001, 0))
    m.parts.append(rbox("SEAT PEDESTAL", "blackpaint", (.40, .36, .08), (x - .02, y, z - .27), .01, 1))


def mounts(v) -> dict:
    f = Cab(v)
    w = (f.yo - f.yi) / 2
    return {"roof_front": Mount((f.x(-.72), f.c, f.z(2.90)), (0, 0, 1), w - .10), "roof_rear": Mount((f.x(-2.00), f.c, f.z(2.895)), (0, 0, 1), w - .12),
            "post_l": Mount((f.x(-.62), f.yo - .002, f.z(2.45)), (0, 1, 0), .10), "post_rear": Mount((f.x(-2.10), f.yo - .002, f.z(1.95)), (0, 1, 0), .10)}


MODULES = (Place("excavator_cab", "Cab of a real one", cab, weight=6, asks=("rear", "width", "floor", "top", "seat", "room", "deck", "arm", "n", "doors"), mounts=mounts, gives=("roof", "door")),)
