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
    roof: str = "body"
    glass: bool = False
    post: float = .058
    lean: tuple = (.115, .030)                                         # how far the front and the rear post lean in at the top
    bend: float = .060                                                # the windows' corners
    crown: float = .032                                               # the roof's edge
    grid: tuple = (.046, .060)                                        # the mesh: a hole's length and height
    modern: bool = True


OPEN, CLOSED = Look(), Look(glass=True)
OLD = Look(frame="body", roof="body", post=.050, lean=(.02, .0), bend=.012, crown=.008, grid=(.066, .066), modern=False)


class Cage:
    """Its places on this machine."""
    def __init__(self, v, look):
        self.k = look
        self.x0, self.x1 = v.seat[0] - v.room[0] / 2, v.seat[0] + v.room[0] / 2
        self.w, self.z0, self.zf = v.room[1] / 2, v.deck, v.floor
        self.top = v.top
        self.zr = v.top - .085                                        # under the roof
        a, b = look.lean
        self.side = [(self.x0, self.z0), (self.x1, self.z0), (self.x1 - a, self.zr), (self.x0 + b, self.zr)]

    def front(self, z):
        return self.x1 - self.k.lean[0] * (z - self.z0) / (self.zr - self.z0)

    def back(self, z):
        return self.x0 + self.k.lean[1] * (z - self.z0) / (self.zr - self.z0)

    def window(self):
        """The opening in a side."""
        p, za, zb = self.k.post, self.z0 + (.20 if self.k.modern else .10), self.zr - .055
        return [(self.back(za) + p, za), (self.front(za) - p * 1.05, za), (self.front(zb) - p * 1.05, zb), (self.back(zb) + p, zb)]


def frame(c) -> list:
    """Two pressed sides, the header over the door, what holds them together behind and above."""
    L, out = c.k, []
    n = pick(7, 3, 1)
    o = rounded(c.side, [.012, .03, .05, .05], n)
    win = rounded(c.window(), L.bend, n)
    for s in BOTH:
        out.append(X.slab("CAGE SIDE", L.frame, o, SIDE, *sorted((s * (c.w - .030), s * c.w)), pick(.006, 0, 0), seg=pick(2, 1, 1), holes=[win]))
        if X.near():                                                  # the front post is a closed box: its inner half
            za, zb = c.z0 + .01, c.zr - .01
            p = L.post
            out.append(X.slab("CAGE POST", L.frame, [(c.front(za) - p, za), (c.front(za) - .002, za), (c.front(zb) - .002, zb), (c.front(zb) - p, zb)], SIDE, *sorted((s * (c.w - .066), s * (c.w - .028))), pick(.006, 0, 0), seg=1))
            out.append(X.slab("CAGE POST", L.frame, [(c.back(za) + .002, za), (c.back(za) + p * .8, za), (c.back(zb) + p * .8, zb), (c.back(zb) + .002, zb)], SIDE, *sorted((s * (c.w - .060), s * (c.w - .028))), 0))
    xa = c.front(c.zr - .04)
    out.append(rbox("CAGE HEADER", L.frame, (.050, 2 * c.w - .06, .085), (xa - .028, 0, c.zr - .043), .006 if K.close() else 0, 1 if K.close() else 0))
    out.append(rbox("CAGE HEADER", L.frame, (.040, 2 * c.w - .06, .075), (c.back(c.zr - .04) + .022, 0, c.zr - .038), 0, 0))
    return out


def mesh(c) -> list:
    """The mesh in the sides: flat bars, their holes higher than long."""
    q = np.array(c.window())
    out, (gx, gz) = [], c.k.grid
    if not X.near():
        gx, gz = .30, .30
    elif not K.close():
        gx, gz = gx * 2, gz * 2
    za, zb = q[0][1], q[2][1]
    t = .004
    a, b = pick((.013, .011), (.022, .018), (.05, .05))
    x_of = lambda z: (c.back(z) + c.k.post - .012, c.front(z) - c.k.post * 1.05 + .012)      # noqa: E731
    lo, hi = x_of(za), x_of(zb)
    nx, nz = max(2, round((lo[1] - lo[0]) / gx)), max(2, round((zb - za) / gz))
    for s in BOTH:
        y = s * (c.w - .016)
        for i in range(1, nx):                                        # upright ones follow the posts
            f = i / nx
            x0, x1 = lo[0] + f * (lo[1] - lo[0]), hi[0] + f * (hi[1] - hi[0])
            out.append(plate("MESH", "blackpaint", [(x0 - a / 2, za - .012), (x0 + a / 2, za - .012), (x1 + a / 2, zb + .012), (x1 - a / 2, zb + .012)], SIDE, y - t / 2, y + t / 2, 0))
        for i in range(1, nz):
            z = za + (zb - za) * i / nz
            x0, x1 = x_of(z)
            out.append(rbox("MESH", "blackpaint", (x1 - x0, t * .8, b), ((x0 + x1) / 2, y, z), 0, 0))
    return [X.whole(out)] if out else []


def roof(c) -> list:
    """A pressed roof: round at its rim, a raised field in the middle, a lip over the door."""
    L = c.k
    a, b = c.back(c.zr) - .020, c.front(c.zr) + (.060 if L.modern else .015)
    w = c.w + (.012 if L.modern else .004)
    P = [(a, -w), (b, -w), (b, w), (a, w)]
    r = [.05, .09, .09, .05] if L.modern else .012
    e = L.crown
    z0, z1 = c.zr - .012, c.top - .014
    out = [X.pressed("ROOF", L.roof, P, r, TOP, z0, z1, (.006, e), pick(10, 4, 1), pick(7, 3, 1))]
    if X.near():
        q = [(a + .13, -w + .12), (b - .16, -w + .12), (b - .16, w - .12), (a + .13, w - .12)]
        out.append(X.pressed("ROOF FIELD", L.roof, q, .05 if L.modern else .02, TOP, z1 - .010, c.top, (0, .012), pick(8, 3, 1), pick(4, 2, 1)))
        out.append(X.slab("HEADLINER", "headliner", [(a + .06, -c.w + .05), (b - .10, -c.w + .05), (b - .10, c.w - .05), (a + .06, c.w - .05)], TOP, z0 - .008, z0 - .001, 0))
        for s in BOTH:                                                # the ears it is lifted by
            out += few(X.slab("LIFTING EYE", L.frame, rounded([(a + .055, c.zr - .03), (a + .135, c.zr - .03), (a + .135, c.top - .012), (a + .055, c.top - .012)], .02, 4), SIDE, *sorted((s * (w - .004), s * (w + .008))), .002, holes=[K.circle(a + .095, c.top - .046, .014, 14)]))
    return out


def lamps(m, c):
    """Two lamps under the roof's lip in front, one each side behind."""
    L = c.k
    size = (.115, .080, .050) if L.modern else (.105, .105, .060)
    for s in BOTH:
        d = "L" if s > 0 else "R"
        z = c.zr - .055
        with X.level("light" if K.light() else "near" if not K.close() else "close"):
            K.work_lamp(m, f"work_front.{d}", (c.front(z) + .070, s * (c.w - .085), z), (1, 0, -.16), size, bow=False)
            K.work_lamp(m, f"work_rear.{d}", (c.back(z) - .066, s * (c.w - .085), z), (-1, 0, -.25), size, bow=False)
        if X.near():
            m.parts += [rbox("LAMP FOOT", "blackpaint", (.060, .040, .020), (c.front(z) + .010, s * (c.w - .085), z), 0, 0), rbox("LAMP FOOT", "blackpaint", (.060, .040, .020), (c.back(z) - .010, s * (c.w - .085), z), 0, 0)]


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
        for s in BOTH:                                                # what one pulls oneself in by
            za, zb = c.z0 + .28, c.z0 + .60
            y = s * (c.w - .066)
            P = [(c.front(za) - .030, y, za), (c.front(za) - .030, y - s * .045, za + .02), (c.front(zb) - .030, y - s * .045, zb - .02), (c.front(zb) - .030, y, zb)]
            from ..machines import bent
            out.append(tube("GRAB RAIL", "blackpaint", bent(P, .02, pick(6, 4, 1)), .010, pick(10, 6, 3)))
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
    q = c.window()
    for s in BOTH:
        o, y = rounded(np.array([(p[0], p[1]) for p in q]), c.k.bend, n), s * (c.w + .003 * s)
        w = (np.stack([[-s, 0, 0], [0, 0, 1.0], [0, s, 0]], 1).astype(float), np.array([0, y, 0]))
        if s > 0:                                                     # seen from the left: its own x runs back
            o = K._ccw(o * [-1, 1])
        out += X.pane("SIDE", o, w)
    m.parts += out
    # the door: a sheet bent to the opening's edge, glass over nearly all of it
    za, zb = v.floor + .095, c.zr - .10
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
    za, zb = c.z0 + .42, c.zr - .10
    w = c.w - .075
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

