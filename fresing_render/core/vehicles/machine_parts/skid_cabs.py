"""The driver's place of a skid steer loader (task 0891f): a pressed steel cage with a mesh in its sides, a seat between two sticks, a bar that comes down over
the lap. One climbs in from the front, over the bucket: open, or with a glass door and side panes; and the welded one of the nineties."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, few, math, pick, rounded, tube
from ..kit import SIDE, TOP, Door, Model, rbox
from ._kit import Mount, Place, plate
from .earth_cabs import seat


@dataclass(frozen=True)
class Look:
    frame: str = "blackpaint"
    roof: str = "blackpaint"
    glass: bool = False
    post: float = .092                                                # the front frame's width, seen from the side
    lean: tuple = (.172, .078)                                        # how far the front and the rear post lean in under the roof
    bend: float = .075                                                # the windows' corners
    crown: float = .050                                               # the roof's edge
    high: float = .062                                                # the roof's thickness
    grid: tuple = (.046, .052)                                        # the mesh: a hole's length and height
    modern: bool = True


OPEN, CLOSED = Look(), Look(glass=True)
OLD = Look(frame="body", roof="body", post=.060, lean=(.05, .0), bend=.012, crown=.008, high=.045, grid=(.066, .066), modern=False)


class Cage:
    """Its places on this machine."""
    def __init__(self, v, look):
        self.k = look
        self.x0, self.x1 = v.seat[0] - v.room[0] / 2, v.seat[0] + v.room[0] / 2
        self.w, self.z0, self.zf = v.room[1] / 2 - .003, v.deck, v.floor
        self.top = v.top
        self.zr = v.top - look.high                                   # under the roof
        a, b = look.lean
        zk = self.z0 + .62 * (self.zr - self.z0)                      # up to here the back stands upright
        self.rear = np.array([(self.x0, self.z0), (self.x0 + .016 * bool(b), zk), (self.x0 + b, self.zr)])
        self.side = [(self.x0, self.z0), (self.x1, self.z0), (self.x1 - a, self.zr), (self.x0 + b, self.zr), (self.x0 + .016 * bool(b), zk)]

    def front(self, z):
        return self.x1 - self.k.lean[0] * (z - self.z0) / (self.zr - self.z0)

    def back(self, z):
        return float(np.interp(z, self.rear[:, 1], self.rear[:, 0]))

    def window(self):
        """The opening in a side: its lower edge falls to the front, as the arm before it does."""
        p, m = self.k.post, self.k.modern
        za, zc, zb = self.z0 + (.300 if m else .16), self.z0 + (.205 if m else .16), self.zr - (.052 if m else .05)
        return [(self.back(za) + p * 1.15, za), (self.front(zc) - p, zc), (self.front(zb) - p, zb), (self.back(zb) + p * .85, zb), (self.back(zb - .22) + p * 1.05, zb - .22)]

    def pane(self, grow=0.0):
        n, b = pick(7, 3, 1), self.k.bend
        o = rounded(self.window(), [b, b, b * 1.2, b, b * 2], n)
        return K.grown(o, grow) if grow else o


def hoop(c) -> tuple:
    """The front frame's own plane: (frame, where it starts, how long it is)."""
    a, b = np.array([c.front(c.z0), 0, c.z0]), np.array([c.front(c.zr), 0, c.zr])
    u = (b - a) / np.linalg.norm(b - a)
    return np.stack([[0, 1.0, 0], u, np.cross([0, 1.0, 0], u)], 1), a, float(np.linalg.norm(b - a))


def frame(c) -> list:
    """Two pressed sides, the round frame one climbs in through, what holds them together behind."""
    L, out = c.k, []
    n = pick(8, 3, 1)
    o = rounded(c.side, [.012, .012, .05, .08, .25], n)
    for s in BOTH:
        out.append(X.slab("CAGE SIDE", L.frame, o, SIDE, *sorted((s * (c.w - .032), s * c.w)), pick(.009, 0, 0), seg=pick(3, 1, 1), holes=[c.pane()]))
        if X.near() and L.modern:                                     # a pressed field below the window
            z0, zw = c.z0 + .035, c.z0 + .300
            q = [(c.x0 + .06, z0), (c.front(z0) - .06, z0), (c.front(z0 + .1) - .07, z0 + .120), (c.x0 + .06, zw - .050)]
            out.append(X.pressed("CAGE PANEL", L.frame, q, [.03, .03, .04, .04], SIDE, *sorted((s * (c.w - .010), s * (c.w + .005))), .005, pick(6, 2, 1), pick(3, 1, 1)))
            out.append(X.slab("CAGE POST", L.frame, [(c.back(z0) + .004, z0), (c.back(z0) + .07, z0), (c.back(c.zr - .02) + .07, c.zr - .02), (c.back(c.zr - .02) + .004, c.zr - .02), (c.rear[1][0] + .004, c.rear[1][1])], SIDE, *sorted((s * (c.w - .062), s * (c.w - .030))), 0))
    R, at, long = hoop(c)
    w, r = c.w - .002, (.115 if L.modern else .02)
    f, b = (.062 if L.modern else .045), (.075 if L.modern else .05)
    outer = rounded([(-w, 0), (w, 0), (w, long), (-w, long)], [0, 0, r, r], pick(10, 4, 1))
    inner = rounded([(-w + f, -.05), (w - f, -.05), (w - f, long - b), (-w + f, long - b)], [0, 0, r * .72, r * .72], pick(9, 3, 1))
    ring = K.cross(outer) - K.cross(inner)
    out.append(K.sheet("CAGE FRONT", L.frame, ring, K.FLAT, -.050, .004, pick(.012, 0, 0), seg=pick(3, 1, 1)).moved(R, at))
    out.append(rbox("CAGE HEADER", L.frame, (.040, 2 * c.w - .06, .075), (c.back(c.zr - .04) + .022, 0, c.zr - .038), 0, 0))
    return out


def mesh(c) -> list:
    """The mesh in the sides: flat bars that end in the window's frame."""
    q = np.array(c.window())
    gx, gz = c.k.grid
    if not X.near():
        gx, gz = .40, .40
    elif not K.close():
        gx, gz = gx * 2.2, gz * 2.2
    win = K.cross(c.pane(.012))
    (xa, za), (xb, zb) = q.min(0), q.max(0)
    a, b = pick((.012, .011), (.020, .018), (.05, .05))
    m = -c.k.lean[0] / (c.zr - c.z0)                                  # the upright ones lean as the front post does
    out = []
    lines = [([(x - a / 2, za - .02), (x + a / 2, za - .02), (x + a / 2 + m * (zb - za + .04), zb + .02), (x - a / 2 + m * (zb - za + .04), zb + .02)], 0) for x in np.arange(xb, xa - .1, -gx)]
    lines += [([(xa - .05, z - b / 2), (xb + .05, z - b / 2), (xb + .05, z + b / 2), (xa - .05, z + b / 2)], 1) for z in np.arange(zb - gz * .6, za, -gz)]
    for o, k in lines:
        for p in (K.cross(o) ^ win).simplify(.004).to_polygons():
            if abs(K.cross(p).area()) < 2e-4:
                continue
            for s in BOTH:
                y = s * (c.w - .018 - .003 * k)
                out.append(plate("MESH", "blackpaint", p, SIDE, y - .0018, y + .0018, 0))
    return [X.whole(out)] if out else []


def roof(c) -> list:
    """A pressed roof: thin, round at its rim, its front edge a bow; two ribs, a window to look up at the tool, the visor over the door."""
    L = c.k
    a, b = c.back(c.zr) - .010, c.front(c.zr) + (.125 if L.modern else .03)
    w = c.w + (.004 if L.modern else .012)
    z0, z1 = c.zr - .014, c.top - (.008 if L.modern else .014)
    if L.modern:
        P, r = [(a, -w), (b - .070, -w), (b - .012, -w * .62), (b, 0), (b - .012, w * .62), (b - .070, w), (a, w)], [.07, .10, .35, 1.6, .35, .10, .07]
    else:
        P, r = [(a, -w), (b, -w), (b, w), (a, w)], .012
    e = L.crown
    out = [X.pressed("ROOF", L.roof, P, r, TOP, z0, z1, (.004, e), pick(10, 4, 1), pick(7, 3, 1))]
    if not X.near():
        return out
    if L.modern:
        for s in BOTH:                                                # ribs
            out.append(X.pressed("ROOF RIB", L.roof, [(a + .10, s * w * .74 - .022), (b - .30, s * w * .74 - .022), (b - .30, s * w * .74 + .022), (a + .10, s * w * .74 + .022)], .021, TOP, z1 - .012, c.top, (0, .007), pick(7, 3, 1), pick(3, 1, 1)))
        xa, xb, y = b - .60, b - .28, w * .56
        out.append(X.slab("ROOF WINDOW", "seal", rounded([(xa, -y), (xb, -y), (xb, y), (xa, y)], .05, pick(6, 2, 1)), TOP, z1 - .004, z1 + .004, pick(.003, 0, 0), seg=1))
        out.append(X.slab("ROOF WINDOW", "gloss", rounded([(xa + .014, -y + .014), (xb - .014, -y + .014), (xb - .014, y - .014), (xa + .014, y - .014)], .038, pick(6, 2, 1)), TOP, z1 + .003, z1 + .0055, 0))
        # the visor: under the roof's bow, slanted back to the door's frame
        zv, x = c.zr - (.080 if L.glass else .150), c.front(c.zr)          # the glass door needs the room below
        o = rounded([(c.front(zv) - .004, zv + .004), (c.front(zv) + .020, zv), (x + .085, zv + .070), (x + .112, c.zr + .004), (x - .02, c.zr + .004)], [0, .008, .03, .02, 0], pick(5, 2, 1))
        for s in BOTH:                                                # at both ends, a lamp in each; between them it is a narrow strip
            out.append(X.slab("VISOR", L.roof, o, SIDE, *sorted((s * (c.w - .012), s * (c.w - .185))), pick(.008, 0, 0), seg=pick(3, 1, 1)))
        o = rounded([(x - .02, c.zr - .040), (x + .050, c.zr - .040), (x + .110, c.zr + .004), (x - .02, c.zr + .004)], [0, .01, .02, 0], pick(4, 1, 1))
        out.append(X.slab("VISOR", L.roof, o, SIDE, -c.w + .18, c.w - .18, 0))
    else:
        out.append(X.pressed("ROOF FIELD", L.roof, [(a + .13, -w + .12), (b - .16, -w + .12), (b - .16, w - .12), (a + .13, w - .12)], .02, TOP, z1 - .010, c.top, (0, .012), pick(8, 3, 1), pick(4, 2, 1)))
    out.append(X.slab("HEADLINER", "headliner", [(a + .06, -c.w + .05), (c.front(c.zr) - .06, -c.w + .05), (c.front(c.zr) - .06, c.w - .05), (a + .06, c.w - .05)], TOP, z0 - .008, z0 - .001, 0))
    return out


def lamps(m, c):
    """Two lamps let into the visor, one each side behind under the roof."""
    L = c.k
    size = (.112, .062, .045) if L.modern else (.105, .105, .060)
    x = c.front(c.zr)
    for s in BOTH:
        d = "L" if s > 0 else "R"
        with X.level("light" if K.light() else "near" if not K.close() else "close"):
            if L.modern:
                K.work_lamp(m, f"work_front.{d}", (x + .100, s * (c.w - .098), c.zr - .040), (1, 0, -.42), size, bow=False)
                with X.level("close" if K.close() else "light"):
                    K.work_lamp(m, f"work_rear.{d}", (c.back(c.zr) - .052, s * (c.w - .115), c.zr - .052), (-1, 0, -.25), size, bow=False)
            else:
                K.work_lamp(m, f"work_front.{d}", (x + .070, s * (c.w - .085), c.zr - .062), (1, 0, -.16), size, bow=False)
                K.work_lamp(m, f"work_rear.{d}", (c.back(c.zr) - .066, s * (c.w - .085), c.zr - .062), (-1, 0, -.25), size, bow=False)
        if X.near():
            m.parts += [rbox("LAMP FOOT", "blackpaint", (.040, .040, .020), (c.back(c.zr) - .010, s * (c.w - .115), c.zr - .052), 0, 0), *([] if L.modern else [rbox("LAMP FOOT", "blackpaint", (.060, .040, .020), (x + .010, s * (c.w - .085), c.zr - .062), 0, 0)])]


def inside(m, c, v):
    """Seat, the two sticks on their consoles, the lap bar, pedals, the panels in the upper corners."""
    L, out = c.k, []
    xs, z = c.x0 + .47, c.zf + .43
    slim, chair = 1.0 if c.w > .44 else .9, Model([])
    seat(chair, xs, 0, z, slim)
    m.parts += [q for q in chair.parts if q.name != "SEAT BACK"]
    # its back is seen from all sides here: one even board, no bend in it
    o = [(xs + a, z + b) for a, b in ((-.182, .062), (-.302, .590), (-.350, .590), (-.284, .062))]
    m.parts.append(X.pressed("SEAT BACK", "vinyl", o, [.022, .026, .020, .022], SIDE, -.140 * slim, .140 * slim, .012, pick(7, 2, 1), pick(5, 1, 1)))
    out.append(X.slab("SEAT BOX", "blackpaint", [(c.x0 + .02, c.zf), (xs + .20, c.zf), (xs + .24, z - .20), (c.x0 + .02, z - .20)], SIDE, -c.w + .07, c.w - .07, 0))
    zc = max(z + .13, c.z0 + .09)
    for s in BOTH:                                                    # consoles beside the seat, each with its stick in front
        ya, yb = sorted((s * (c.w - .035), s * (c.w - .165)))
        out.append(X.pressed("CONSOLE", "plastic", [(xs - .30, z - .16), (xs + .30, z - .16), (xs + .40, zc - .07), (xs + .36, zc), (xs - .26, zc + .03)], [.02, .06, .05, .04, .05], SIDE, ya, yb, .016, pick(6, 2, 1), pick(4, 1, 1)))
        y = (ya + yb) / 2
        out.append(X.pressed("ARMREST", "vinyl", [(xs - .22, zc + .020), (xs + .16, zc + .004), (xs + .16, zc + .058), (xs - .22, zc + .075)], .022, SIDE, y - .045, y + .045, .018, pick(5, 1, 1), pick(3, 1, 1)))
        b = np.array([xs + .285, y, zc - .002])
        out += few(X.revolve("LEVER BOOT", "rubber", [(0, .062), (.014, .060), (.018, .050), (.028, .046), (.025, .036), (.037, .030), (.034, .020), (.047, .012), (.049, 0), (0, 0)], 16, "z", 50).moved(t=b))
        g = [(0, 0, .03, .010), (.004, 0, .085, .018), (.008, 0, .115, .022), (.010, 0, .150, .019), (.018, 0, .185, .025), (.030, 0, .205, .021), (.034, 0, .214, .012)]
        q = K.through([(*p[:3], p[3]) for p in g], pick(.010, .04, .15))
        out.append(tube("LEVER", "plastic", b + q[:, :3], q[:, 3], pick(14, 6, 4)))
        if X.near():                                                  # switches and a dial in the upper corner
            zp = c.zr - .17
            w = K.against((c.front(zp) - .075, s * (c.w - .115), zp), (-1, -s * .5, -.25))
            out += [K.laid(p, w) for p in (X.slab("PANEL", "plastic", rounded([(-.070, -.10), (.070, -.10), (.070, .10), (-.070, .10)], .018, pick(4, 1, 1)), K.FLAT, -.045, 0, pick(.008, 0, 0)), X.slab("SCREEN", "gloss", rounded([(-.055, .0), (.055, .0), (.055, .085), (-.055, .085)], .006, pick(2, 1, 1)), K.FLAT, 0, .0010, 0))]
            out += few([K.laid(rbox("SWITCH", "greypaint" if (i + j) % 2 else "ink", (.024, .018, .007), (-.036 + .036 * i, -.030 - .028 * j, .003), 0, 0), w) for i in range(3) for j in range(3)])
    if X.near():                                                      # the pedals: hung on the front, one each foot
        for s in BOTH:
            at = np.array([v.nose - .175, s * .17, c.zf + .055])
            R = np.stack([K.unit(.84, 0, .54), [0, 1.0, 0], K.unit(-.54, 0, .84)], 1)
            out.append(X.slab("PEDAL", "rubber", rounded([(-.11, -.050), (.11, -.050), (.11, .050), (-.11, .050)], .012, pick(4, 1, 1)), K.FLAT, 0, .012, 0).moved(R, at))
            out += few([rbox("PEDAL RIB", "rubber", (.007, .080, .005), (d, 0, .014), 0, 0).moved(R, at) for d in np.linspace(-.09, .09, 8)], rbox("PEDAL", "blackpaint", (.03, .03, .06), at + [0, 0, -.025], 0, 0))
        for s in BOTH if not L.glass else ():                         # the bows one pulls oneself in by, on the front frame
            za, zb = c.z0 + .42, min(c.z0 + .98, c.zr - .10)
            y = s * (c.w - .032)
            P = [(c.front(za) - .010, y, za), (c.front(za) + .058, y, za + .012), (c.front(za + .27) + .062, y, za + .27), (c.front(zb) + .060, y, zb), (c.front(zb) - .010, y, zb)]
            from ..machines import bent
            out.append(tube("GRAB RAIL", "blackpaint", bent(P, .03, pick(6, 4, 1)), .0115, pick(12, 6, 3)))
    # the bar over the lap: on two hinges beside the seat's back, it comes down with a pad in the middle
    p = (c.x0 + .30, z + .40)
    y = c.w - .085
    e = (xs + .27, z + .235)
    from ..machines import bent
    P = [(p[0], y, p[1]), (p[0] + .14, y, p[1] - .015), (e[0] - .16, y, e[1] + .02), (e[0], y - .05, e[1]), (e[0], -y + .05, e[1]), (e[0] - .16, -y, e[1] + .02), (p[0] + .14, -y, p[1] - .015), (p[0], -y, p[1])]
    lap = [tube("LAP BAR", "signal", bent(P, .055, pick(7, 6, 1)) if X.near() else P, .0145, pick(14, 7, 3))]
    if X.near():
        lap.append(tube("LAP BAR PAD", "vinyl", [(e[0], -.17, e[1]), (e[0], .17, e[1])], .030, pick(18, 8, 4)))
        out += [X.boss("LAP BAR HINGE", (p[0], s * (y + .012), p[1]), .022, .034, mat="blackpaint")[0] for s in BOTH]
    for q in lap:
        q.node = "door_lap"
    m.parts += X.flat(out) + lap
    m.doors["door_lap"] = Door((p[0], 0.0, p[1]), "y", 72.0)


def panes(m, c, v):
    """The closed one: a pane before the mesh on both sides, one behind, the glass door hung on the left post."""
    out = []
    n = pick(6, 3, 1)
    for s in BOTH:
        o, y = c.pane(-.003), s * (c.w - .030)
        w = (np.stack([[-s, 0, 0], [0, 0, 1.0], [0, s, 0]], 1).astype(float), np.array([0, y, 0]))
        if s > 0:                                                     # seen from the left: its own x runs back
            o = K._ccw(o * [-1, 1])
        out += X.pane("SIDE", o, w)
    m.parts += out
    # the door: a sheet bent to the opening's edge, glass over nearly all of it
    za, zb = v.floor + .095, c.zr - .088
    xa = lambda z: c.front(z) + .012 if z > c.z0 else c.x1 + .012 + (v.nose - .05 - c.x1) * (c.z0 - z) / (c.z0 - v.floor - .075)      # noqa: E731
    w = c.w - .010
    zk = c.z0 + .02
    d = np.array([c.front(zb) - c.front(zk), 0, zb - zk])
    long = np.linalg.norm(d)
    u = d / long
    R = np.stack([[0, 1.0, 0], u, np.cross([0, 1.0, 0], u)], 1)
    at = np.array([c.front(zk) + .016, 0, zk])
    f = rounded([(-w, 0), (w, 0), (w, long), (-w, long)], .045, n)
    g = rounded([(-w + .035, .035), (w - .035, .035), (w - .035, long - .035), (-w + .035, long - .035)], .040, n)
    door = [X.slab("CAB DOOR", c.k.frame, f, K.FLAT, -.010, .012, pick(.004, 0, 0), seg=1, holes=[g]).moved(R, at)]
    door += [p.moved(R, at + R[:, 2] * .012) for p in X.pane("DOOR", K.grown(g, .008), K.plane((0, 0, 0), (1, 0, 0), (0, 1, 0)))]
    # its lower part leans out to the sill
    e = np.array([xa(za), 0, za])
    lo = [(e[0], e[2]), (e[0] + .014, e[2]), (at[0] + .012, zk + .012), (at[0] - .006, zk + .004)]
    door.append(X.slab("CAB DOOR", c.k.frame, lo, SIDE, -w, w, 0))
    if X.near():
        h = at + R @ np.array([-w + .075, long * .28, .020])
        door += [X.slab("DOOR HANDLE", "blackpaint", rounded([(-.020, -.065), (.020, -.065), (.020, .065), (-.020, .065)], .018, pick(5, 1, 1)), K.FLAT, 0, .022, pick(.006, 0, 0), seg=1).moved(R, h)]
        for t in (.16, .84):
            a = at + R @ np.array([w + .004, long * t, .002])
            door.append(tube("HINGE", "blackpaint", [a - u * .045, a + u * .045], .011, pick(12, 6, 4)))
        # the wiper
        a = at + R @ np.array([0, long - .055, .022])
        b = at + R @ np.array([.22, long * .52, .028])
        door += few(tube("WIPER", "blackpaint", [a, b], .005, 6), tube("WIPER", "seal", [b + R @ np.array([.03, .20, -.004]), b + R @ np.array([-.02, -.17, -.004])], .006, 6), rbox("WIPER MOTOR", "plastic", (.03, .09, .05), a - R[:, 2] * .008, .006, 1))
    hinge = np.array((float(at[0]) + .11, w + .004, float(zk)))       # the foot of the door reaches forward: the hinge stands between, or it would swing into the arm
    t = math.radians(75.0 if v.doors == "open" else 0.0)
    Q = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1.0]])
    for p in X.flat(door):
        if t:
            p = p.moved(Q, hinge - Q @ hinge)
        p.node = "door_fl"
        m.parts.append(p)
    m.doors["door_fl"] = Door(tuple(hinge), "z", 75.0)


def rear_pane(c) -> list:
    """The pane behind the head, that one can kick out."""
    za, zb = c.z0 + .62 * (c.zr - c.z0), c.zr - .075
    w = c.w - .080
    d = np.array([c.back(zb) - c.back(za), 0, zb - za])
    long = np.linalg.norm(d)
    u = d / long
    R = np.stack([[0, -1.0, 0], u, np.cross([0, -1.0, 0], u)], 1)
    at = np.array([c.back(za) - .002, 0, za])
    out = [p.moved(R, at) for p in X.pane("REAR", rounded([(-w, 0), (w, 0), (w, long), (-w, long)], .04, pick(6, 3, 1)), K.plane((0, 0, 0), (1, 0, 0), (0, 1, 0)))]
    out.append(rbox("CAGE BACK", c.k.frame, (.014, 2 * c.w - .04, za + .012 - c.z0), (c.back((za + c.z0) / 2) + .010, 0, (za + .012 + c.z0) / 2), 0, 0))
    return out


def cage(look):
    @drawn
    def make(v):
        m, c = Model([]), Cage(v, look)
        m.parts += X.flat([frame(c), roof(c), rear_pane(c)])
        if not (look.glass and K.light()):
            m.parts += mesh(c)
        if look.glass:
            panes(m, c, v)
        inside(m, c, v)
        lamps(m, c)
        if X.near() and look.modern:                                  # rubber under its corners, where it tips up for the engine
            for s in BOTH:
                m.parts += [rbox("CAGE FOOT", "rubber", (.07, .06, .016), (x, s * (c.w - .05), c.z0 - .004), 0, 0) for x in (c.x0 + .06, c.x1 - .07)]
        s = c.side
        q = c.window()
        bars = [plate("CAGE SIDE", look.frame, o, SIDE, *sorted((e * (c.w - .05), e * c.w)), 0) for e in BOTH for o in ([s[0], s[1], (s[1][0], q[0][1]), (s[0][0], q[0][1])],)]
        m.far = [*bars, rbox("ROOF", look.roof, (s[2][0] - s[3][0] + .05, 2 * c.w, .08), ((s[2][0] + s[3][0]) / 2, 0, c.top - .05), 0, 0)]
        return m
    return make


def mounts(look):
    def at(v):
        c = Cage(v, look)
        a, b = c.back(c.zr), c.front(c.zr)
        return {"roof_front": Mount((b - .22, 0.0, v.top - .001), (0, 0, 1), c.w - .16), "roof_rear": Mount((a + .24, 0.0, v.top - .001), (0, 0, 1), c.w - .16), "post_l": Mount((c.front(v.deck + .75) - .029, c.w - .002, v.deck + .75), (0, 1, 0), .10)}
    return at


def place(i, label, look, weight, *gives):
    return Place(i, label, cage(look), weight=weight, asks=("floor", "top", "seat", "room", "deck", "nose", "doors"), mounts=mounts(look), gives=("roof", "door", *gives))


MODULES = (place("skid_cage", "Open cage, mesh at the sides", OPEN, 5), place("skid_cab", "Closed: glass door and side panes", CLOSED, 4, "door_front"), place("skid_cage_old", "Welded cage of the nineties", OLD, 1))

