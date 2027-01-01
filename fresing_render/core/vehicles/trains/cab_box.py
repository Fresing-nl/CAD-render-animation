"""The cab of a modern electric or diesel goods locomotive (task 0905b): one steel body with a crease at the gutter, two panes in a black mask, a cowl one can stand on, a hatch with a
grille, lamps stacked upright round the corner, steel boxes for the buffers. Sizes: ``tasks/0905/REF-looks.md`` (from photographs and data sheets); the face is ours.

x = 0 where the machine room begins, forward; z from the rail. Drawn at 2.90 m wide, floor 1.30, roof 3.86; other sizes move with ``Cabin.z`` and ``Cabin.k``."""
from __future__ import annotations

import math
from dataclasses import replace
from functools import lru_cache

import numpy as np

from .. import machine_kit as M, words
from ..cab_kit import Body, Cab, side_line, sym
from ..parts import front_line as _front_line
from ..kit import FRONT, SIDE, TOP, both, cutter, part, plate, rbox, rect, revolve, rounded, tube
from ..parts import Lamp, bar, bowl, fr_badge, tagged
from ..modular import Values
from ..train_frame import SHELF, Field, Head, Option
from ._look import LIMITS, Look, detail, train_lamp
from .end_screw import pipe

LONG, NOSE, WIDE, FLOOR, HIGH = 2.92, 3.11, 2.90, 1.30, 3.86
LOW, CREASE, JOINT = 1.345, 3.285, 2.08                                                 # the skin's lower edge, the gutter, the upright joint behind the nose
SCREEN = [(0, 2.530), (1.205, 2.530), (1.060, 3.350), (0, 3.350)]                       # (y, z)
MASK = [(0, 2.455), (1.290, 2.455), (1.115, 3.430), (.62, 3.445), (.56, 3.700), (0, 3.700)]
COWL = [(0, 2.330), (1.200, 2.330), (1.235, 2.452), (0, 2.452)]
HATCH = [(0, 1.405), (.835, 1.405), (.900, 2.315), (0, 2.315)]
MOUTH = [(0, 1.475), (.770, 1.475), (.815, 2.010), (0, 2.010)]
LAMPS = [(.945, 1.405), (1.246, 1.465), (1.262, 2.105), (.998, 2.105)]
DOOR = (.435, 1.545, 1.105, 3.200)
GLASS = (.522, 2.447, 1.008, 3.073)


class Cabin:
    """The drawing's numbers at another size: a height between floor and roof moves by its share, what hangs below the floor goes with the floor."""
    def __init__(self, wide, floor, high):
        self.k, self.w, self.a, self.b = wide / WIDE, wide / 2, floor - FLOOR, high - HIGH

    def z(self, z):
        t = np.clip((np.asarray(z, float) - FLOOR) / (HIGH - FLOOR), 0, 1)
        q = np.asarray(z, float) + self.a * (1 - t) + self.b * t
        return q if np.ndim(q) else float(q)

    def yz(self, pts):
        return [(y * self.k, self.z(z)) for y, z in pts]

    def xz(self, pts):
        return [(x, self.z(z)) for x, z in pts]


def front_line(skin, yz):
    """Seen from farther ahead than a lorry's cab needs: a train's body is long."""
    return _front_line(skin, yz, 9.0)


def body(c: Cabin) -> Body:
    zv = lambda t: [(c.z(z), v) for z, v in t]                                                                        # noqa: E731
    return Body(front=zv([(1.0, 2.960), (1.2, 2.985), (1.45, 3.010), (1.80, 3.052), (2.15, 3.092), (2.33, 3.108), (2.40, 3.098), (2.47, 3.070), (2.95, 2.880), (3.35, 2.690), (3.60, 2.555), (3.80, 2.43), (3.95, 2.33)]),
                roof=[(x, c.z(z)) for x, z in [(-.2, 3.86), (1.5, 3.86), (1.9, 3.853), (2.15, 3.825), (2.35, 3.775), (2.55, 3.695), (2.75, 3.59), (3.1, 3.38)]],
                half=[(x, y * c.k) for x, y in [(-.2, 1.45), (1.9, 1.45), (2.10, 1.448), (2.35, 1.432), (2.65, 1.395), (2.9, 1.350), (3.15, 1.300)]],
                tuck=zv([(1.2, 1.0), (2.0, 1.0), (2.8, 1.0), (3.20, 1.0), (3.27, .999), (3.30, .985), (3.36, .944), (3.50, .848), (3.70, .710), (3.90, .575)]),
                bow=[(c.z(1.2), .030), (c.z(2.3), .040), (c.z(3.9), .050)], corner=zv([(1.2, .15), (2.3, .15), (2.6, .13), (3.3, .13), (3.9, .16)]),
                back=[(1.2, -.07), (3.9, -.07)], low=c.z(LOW) - .12, rt=.16, rb=.02, rl=.008, crown=.045, rows=tuple(c.z(z) for z in (2.29, 2.33, 2.37, 2.41, 2.46, 3.24, 3.27, 3.30, 3.34)), core=.40)


def _low(*a, **k):
    """A plate of the frame: its edges broken once, not rolled."""
    return M.slab(*(a if M.close() else [*a[:6], 0]), **{"seg": 1, **k})


@lru_cache(8)
def _made(wide, floor, high, lamps, level):
    """The shape once for both ends of a locomotive: which end it is only its lamps say."""
    m = SHELF.get("head", "loco_cab")
    v = Values(m, {"wide": wide, "floor": floor, "high": high, "end": "front", "lamps": lamps}, level)
    with detail(v):
        return _head(v)


def head(v):
    m = _made(v.wide, v.floor, v.high, v.lamps, v.level)
    other = {train_lamp("front", c): train_lamp(v.end, c) for c in ("white", "red")}
    return replace(m, parts=[replace(p) for p in m.parts], lamps=[replace(q, function=other[q.function]) for q in m.lamps], boxes=list(m.boxes))


def _head(v):
    s, c = Look(v, LIMITS["head"], 0, drop=("DESK", "SEAT", "COOLER TUBE")), Cabin(v.wide, v.floor, v.high)
    cab = Cab(v.level)
    B = body(c)
    q = cab.shell(B, keep=v.pick(.85, .55, .9))
    q.ahead = 9.0
    seam, frame_ = q.seam, q.frame                              # soft things in the joints: as many corners as one sees from there, none in traffic
    q.seam = lambda *a, n=110, **k: seam(*a, n=v.pick(int(n * .62), 24, 0), **k) if v.near else None
    q.frame = lambda *a, n=100, **k: frame_(*a, n=v.pick(int(n * .7), 28, 0), **k) if v.near else None
    # The shared truck cutter ends at 1.60 m. Both doors and their glass need to clear this cab's sides.
    def sides_cut(outline, side=0, inner=.55):
        outer = c.w + .15
        if side:
            return cutter(outline, SIDE, *((inner, outer) if side > 0 else (-outer, -inner)))
        return both(outline, SIDE, inner, outer)

    q.s2 = sides_cut
    s.skin = q.S
    z, w = c.z, c.w
    q.room("MACHINE ROOM", cutter(rect(-1.0, .5, 0, z(3.33), 0), SIDE, -2, 2))
    q.room("BELOW", cutter(rect(-1.0, .5, 4.0, z(LOW), 0), SIDE, -2, 2))
    # ---- the front
    near = v.pick(10, 5, 3)                                       # points round a corner
    screen = rounded(c.yz(SCREEN)[1:3] + [(.040, z(3.350)), (.040, z(2.530))], [.075, .085, .030, .030], near)
    q.pane("WINDSCREEN", screen, "pair", .040, lift=-.012, rubber=.010)
    top = rounded([(-.155, z(3.505)), (.155, z(3.505)), (.135, z(3.655)), (-.135, z(3.655))], .030, near)
    q.cut("TOP LAMP COVER", q.f(top), "clear", gap=.006, r=.003, depth=.020, lift=-.004)
    q.sunk("TOP LAMP", top, "front", .10, "bezel", "bezel", way=(-1, 0, -.30), shrink=.86, cut=False)
    q.panel("SCREEN MASK", sym(rounded(c.yz(MASK), [0, .10, .10, .06, .05, 0], near)), mat="gloss", gap=.007, r=.005, depth=.03, lift=.004)
    cowl = sym(rounded(c.yz(COWL), [0, .03, .03, 0], near))
    q.sunk("COWL", cowl, "front", .085, "black", "black", way=(-1, 0, .0), r=.006, gap=.002, hole=False)
    mouth = sym(rounded(c.yz(MOUTH), [0, .055, .055, 0], near))
    q.sunk("GRILLE", mouth, "front", .115, "black", "dark", r=.008, gap=.002)
    q.panel("HATCH", sym(rounded(c.yz(HATCH), [0, .05, .05, 0], near)), gap=.010, r=.006, depth=.030, lift=.010)
    lamp = rounded(c.yz(LAMPS), [.05, .07, .07, .05], near)
    q.cut("HEAD LAMP COVER", q.f2(lamp), "clear", gap=.008, r=.004, depth=.022, lift=-.003)
    q.sunk("HEAD LAMP", lamp, "pair", .125, "bezel", "bezel", way=(-1, -.22, 0), shrink=.90, cut=False)
    # ---- the sides
    x0, z0, x1, z1 = DOOR
    door = rounded(c.xz([(x0, z0), (x1, z0), (x1, z1), (x0, z1)]), .055, near)
    g = GLASS
    glass = rounded(c.xz([(g[0], g[1]), (g[2], g[1]), (g[2], g[3]), (g[0], g[3])]), .075, near)
    q.pane("DOOR GLASS", glass, "side", .028, lift=-.026, rubber=.012)
    q.frame("DOOR GLASS RUBBER FRAME", "rubber", glass, [(-.030, -.004), (-.006, -.006), (-.004, .012), (-.010, .040), (-.030, .044)], "side", n=230)
    q.sunk("DOOR HANDLE BOWL", rounded(c.xz([(.965, 1.80), (1.060, 1.80), (1.060, 1.99), (.965, 1.99)]), .030, near), "side", .030, "black", "black", gap=.002, r=.003, hole=False, lift=-.014)
    q.cut("CAB DOOR", q.s2(door), "body", gap=.012, r=.004, depth=.030, lift=-.014)
    q.seam("DOOR SEAL", door, "side", out=-.018, w=.010, deep=.036, n=90)
    q.cut("CAB SIDE", cutter(np.array(c.xz([(-.5, 1.0), (JOINT, 1.0), (JOINT, CREASE), (JOINT + .10, 5), (-.5, 5)])), SIDE, -2, 2), "body", gap=.006, r=.003, depth=.02)
    q.S.rest("CAB NOSE", "body", r=.003, depth=.02)
    if v.near:
        q.backing(.060, "dark")
    face(s, q, c, v, mouth)
    sides(s, q, c, v)
    inside(s, q, c, v)
    chin(s, c, v)
    s.out += cab.out + cab.fixed
    s.lamps += cab.lamps
    for a, b, z0, z1 in ((0, 2.45, 1.0, 3.45), (2.45, 3.05, 1.30, 2.60)):
        s.boxes.append(((b - a, v.wide * (1 if a == 0 else .93), z(z1) - z(z0)), ((a + b) / 2, 0, (z(z0) + z(z1)) / 2)))
    s.boxes.append(((2.3, v.wide * .74, z(3.84) - z(3.45)), (1.15, 0, (z(3.84) + z(3.45)) / 2)))
    return s.ready()


def lamp(s, q, v, name, colour, y, z, r, behind, lens=True, two=True):
    """One round lamp behind the cover: its bowl, the lens, a mask round it, and what of the train's lights it is."""
    P, _n = front_line(q.S, [(y, z)])
    at = P[0] - [behind, 0, 0]
    side = ".L" if two else ""
    kind = "front_position" if colour == "white" else "tail"
    out = bowl("HEAD LAMP", name + side, at, r, .8 * r, 1, lens)
    if colour == "red":
        for p in out:
            if p.mat in ("white_lamp", "lens_glass"):
                p.mat = "lens_red"
        out.append(tagged(revolve("HEAD LAMP GLASS", "lens_red", [(0, .012), (r * .7, .008), (r, -.002)], v.pick(32, 16, 8), "x").moved(t=at), name + side, "face"))
    if v.near:
        out.append(revolve("HEAD LAMP RING", "bezel", [(r + .002, -.05), (r + .002, .004), (r + .008, .012), (r + .020, .008), (r + .026, -.006), (r + .030, -.05)], v.pick(28, 14, 8), "x").moved(t=at))
    ls = [Lamp(name + side, kind, tuple(float(k) for k in at), (1.0, 0.0, 0.0), 2 * r, 2 * r, function=train_lamp(v.end, colour))]
    if two:
        from ..parts import both_sides
        out, ls = both_sides(out, ls)
    s.out += out
    s.lamps += ls


def face(s, q, c, v, mouth):
    z, k = c.z, c.k
    slim = v.lamps == "slim"
    if slim:
        slim_lamp(s, q, v, "head", "white", (1.200 * k, z(1.545)), (1.218 * k, z(2.045)))
        slim_lamp(s, q, v, "tail", "red", (1.085 * k, z(1.500)), (1.150 * k, z(1.500)))
    else:
        lamp(s, q, v, "head", "white", 1.128 * k, z(1.965), .080, .055)
        lamp(s, q, v, "tail", "red", 1.092 * k, z(1.565), .062, .050, lens=False)
    lamp(s, q, v, "top", "white", 0.0, z(3.578), .055, .045, two=False)
    if not v.near:
        return
    # the second, plain projector between the two, and the fins of the housing
    for zz, r in ((1.95, .058), (1.79, .058), (1.63, .045)) if slim else ((1.763, .080),):
        P, _n = front_line(q.S, [((1.085 if slim else 1.112) * k, z(zz))])
        for p in bowl("HEAD LAMP", "", P[0] - [.050, 0, 0], r, .8 * r, 1, True):
            p.lamp = ""
            s.both(p)
        s.both(revolve("HEAD LAMP RING", "bezel", [(r + .002, -.05), (r + .002, .004), (r + .008, .012), (r + .016, .008), (r + .020, -.006), (r + .022, -.05)], v.pick(28, 14, 8), "x").moved(t=P[0] - [.050, 0, 0]))
    # ---- the grille: blades one can look between, a post in the middle
    blade = [(-.060, .030), (-.048, .036), (-.004, .012), (.002, .002), (-.004, -.006), (-.052, .016)]
    zs = np.linspace(z(1.475), z(2.010), v.pick(9, 7, 3))[:-1] + (z(2.010) - z(1.475)) / (2 * (v.pick(9, 7, 3) - 1)) - .010
    q.across("GRILLE BLADE", "greypaint", mouth, zs, blade, .012, n=v.pick(21, 9, 5))
    q.frame("GRILLE FRAME", "black", mouth, [(-.030, -.004), (.012, -.006), (.018, .002), (.014, .016), (-.030, .020)], n=v.pick(140, 60, 20))
    P, N = front_line(q.S, [(0, z(2.165))])
    s.put(fr_badge(P[0], N[0], .175, v.close))
    skin = lambda P: front_line(q.S, [(y, h) for _x, y, h in P])                                                                       # noqa: E731
    span = min(.74, 1.04 * k - .300)                               # keep the badge clear, finish before the corner on narrow cabs
    s.put(words.strip("number", .088, span, (P[0][0], .300, z(2.169)), (1, 0, 0), left=True, name="FRONT NUMBER", lift=.0125, on=skin, bends=v.pick(10, 5, 1)))     # the locomotive's number beside the badge
    if v.close:                                                   # the sign that warns of the wire, on the roof's edge
        for x, h in ((.30, 3.40), (1.92, 3.40)):
            P, N = side_line(q.S, [(x, z(h))])
            s.both([M.laid(p, M.against(P[0] + N[0] * .001, N[0])) for p in M.sticker("warn", .125)])
    # the dome of the radio's aerial on the roof
    top = v.high + .012
    s.put(revolve("AERIAL", "blackpaint", [(0, .105), (.030, .100), (.058, .078), (.078, .040), (.088, .0), (.088, -.05), (0, -.05)], v.pick(28, 14, 8), "z").moved(t=(1.42, 0, top)))
    # ---- the cowl: three grips to hold on to, a grating to stand on, the wipers' feet
    for y in (-.86, 0, .86):
        P, _n = front_line(q.S, [((y + t) * k, z(2.392)) for t in (-.19, -.19, -.17, 0, .17, .19, .19)])
        P[:, 0] += [-.075, -.02, .006, .008, .006, -.02, -.075]
        s.put(tube("COWL GRIP", "blackpaint", P, .011, v.pick(8, 6, 5), spline=v.pick(3, 0, 0)))
    for sgn in (1, -1):
        wiper(s, q, c, v, sgn)
    # ---- grab bars up the corners
    if v.near:
        P, N = side_line(q.S, c.xz([(2.690, 1.46), (2.690, 1.46), (2.705, 1.56), (2.745, 1.85), (2.795, 2.18), (2.812, 2.28), (2.812, 2.28)]))
        off = np.array([-.02, .025, .052, .055, .052, .025, -.02])
        s.both(tube("CORNER RAIL", "blackpaint", P + N * off[:, None], .0125, v.pick(10, 6, 5), spline=v.pick(3, 0, 0)))
        for i in (0, -1):
            s.both(revolve("RAIL FOOT", "blackpaint", [(0, 0), (.024, 0), (.024, .006), (.014, .012), (0, .012)], v.pick(12, 8, 6), "z").moved(np.stack([np.cross([0, 0, 1.], N[i]), np.cross(N[i], np.cross([0, 0, 1.], N[i])), N[i]], 1), P[i]))


def slim_lamp(s, q, v, name, colour, a, b):
    """A bar of light between two points (y, z) of the front, in a dark carrier: the lamps of the newest ones."""
    from ..parts import both_sides
    t = np.linspace(0, 1, v.pick(6, 3, 2))
    P, _n = front_line(q.S, [(a[0] + (b[0] - a[0]) * i, a[1] + (b[1] - a[1]) * i) for i in t])
    P = P - [.035, 0, 0]
    r, long = .013, float(np.linalg.norm(P[-1] - P[0]))
    lens, mat = "lens_white" if colour == "white" else "lens_red", ""
    n = v.pick(12, 8, 4)
    out = [tagged(tube("HEAD LAMP GLASS", lens, P, r, n), name + ".L", "face")]
    if v.near:
        out.append(tube("HEAD LAMP CARRIER", "bezel", P - [.012, 0, 0], r + .008, n))
    up = abs(P[-1][2] - P[0][2]) > abs(P[-1][1] - P[0][1])
    ls = [Lamp(name + ".L", "front_position" if colour == "white" else "tail", tuple(float(c) for c in (P[0] + P[-1]) / 2), (1.0, 0.0, 0.0), 2 * r if up else long, long if up else 2 * r, round=False,
               function=train_lamp(v.end, colour))]
    out, ls = both_sides(out, ls)
    s.out += out
    s.lamps += ls


def wiper(s, q, c, v, sgn):
    """A wiper with two arms side by side: its foot in the cowl, the blade upright on the glass."""
    z, k = c.z, c.k
    foot, _ = front_line(q.S, [(sgn * .40 * k, z(2.395))])
    a, na = front_line(q.S, [(sgn * .40 * k, z(2.50)), (sgn * .335 * k, z(2.66)), (sgn * .235 * k, z(2.90))])
    b, nb = front_line(q.S, [((sgn * (.275 - .055 * t)) * k, z(2.60 + .62 * t)) for t in np.linspace(0, 1, 9)])
    F = foot[0] - [.045, 0, 0]
    s.put(revolve("WIPER BEARING", "blackpaint", [(0, .075), (.022, .072), (.026, .055), (.034, .048), (.036, 0), (0, 0)], v.pick(24, 14, 6), "x").moved(t=F))
    for d in (0, .030):
        A = np.array([F + [.052, d * sgn, 0], a[0] + na[0] * .052 + [0, d * sgn, 0], a[1] + na[1] * .050 + [0, d * sgn, 0], a[2] + na[2] * .036 + [0, d * .5 * sgn, 0]])
        s.put(tube("WIPER ARM", "blackpaint", A, .0065, v.pick(8, 5, 4), spline=v.pick(4, 2, 0)))
    s.put(bar("WIPER BLADE", "black", b + nb * .014, [(.016, -.006), (.016, .006), (.004, .010), (-.014, .002), (-.014, -.002), (.004, -.010)], nb))
    s.put(rbox("WIPER JOINT", "blackpaint", (.022, .050, .036), tuple(a[2] + na[2] * .032), .005, 1))


def sides(s, q, c, v):
    z, w = c.z, c.w
    n = v.pick(16, 8, 5)
    # ---- the two long rails beside the door, on feet
    for x in (.345, 1.195):
        a, b = 1.150 + c.a, z(2.820)
        y = w + .046
        s.both(tube("DOOR RAIL", "stainless", [(x, w - .02, a), (x, y - .012, a + .004), (x, y, a + .035), (x, y, (a + b) / 2), (x, y, b - .035), (x, y - .012, b - .004), (x, w - .02, b)], .0150, v.pick(12, 6, 4), spline=v.pick(3, 0, 0)))
        if v.near:
            for h in (a, b):
                s.both(revolve("RAIL FOOT", "stainless", [(0, .008), (.030, .008), (.034, .004), (.034, 0), (0, 0)], v.pick(14, 8, 6), "y").moved(t=(x, w - .002, h)))
            m = (a + b) / 2
            s.both(tube("RAIL STAY", "stainless", [(x, w - .01, m), (x, y, m)], .009, 8))
    if not v.near:
        return
    # ---- behind the door, below the crease: the name, the number, what it weighs and how fast it may go
    for sgn in (1, -1):
        for source, high, h in (("name", .078, 2.335), ("number", .150, 2.120)):
            P, N = side_line(q.S, [(1.655, z(h))])
            s.put(words.strip(source, high, .76, P[0] * [1, sgn, 1], N[0] * [1, sgn, 1], name="CAB " + source.upper(), lift=.002))
        if v.close:
            R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
            for i, line in enumerate(("84 T   140 KM/H", "BRAKE 240 KN")):
                s.put([replace(p, mat="marking").moved(R, (1.655 + sgn * .345, sgn * (w + .001), z(1.955) - .042 * i)) for p in M.letters(line, .024, "white", weight=.15)])
    if not v.close:
        return s.both(rbox("DOOR GRIP", "stainless", (.02, .02, .16), (1.012, w + .012, z(1.895)), 0, 0), revolve("SIDE CAMERA", "greypaint", [(0, .052), (.046, .038), (.064, 0), (0, 0)], 10, "y").moved(t=(.150, w, z(2.965))))
    # the grip on the door, its lock
    s.both(tube("DOOR GRIP", "stainless", [(1.012, w - .035, z(1.815)), (1.012, w + .012, z(1.825)), (1.012, w + .016, z(1.895)), (1.012, w + .012, z(1.965)), (1.012, w - .035, z(1.975))], .009, 10, spline=4))
    s.both(revolve("DOOR LOCK", "zinc", [(0, .012), (.012, .012), (.019, .008), (.020, 0), (0, 0)], 20, "y").moved(t=(1.012, w - .014, z(1.735))))
    # hinges, on the rear edge
    for h in (1.62, 2.30, 3.02):
        s.both(*[revolve("DOOR HINGE", "body", [(0, -.06), (.010, -.06), (.012, -.056), (.012, .056), (.010, .06), (0, .06)], 14, "z").moved(t=(DOOR[0] - .014, w + .002, z(h)))])
    # the rain strip over the door, the gutter along the crease
    s.both(M.slab("DOOR DRIP", "body", [(DOOR[0] - .05, z(3.232)), (DOOR[2] + .05, z(3.232)), (DOOR[2] + .05, z(3.246)), (DOOR[0] - .05, z(3.246))], SIDE, w - .004, w + .018, .003))
    # the camera that looks back along the train, in its round housing
    at = np.array([.150, w, z(2.965)])
    s.both(revolve("SIDE CAMERA", "greypaint", [(0, .052), (.030, .050), (.046, .038), (.052, .018), (.052, .008), (.064, .006), (.064, 0), (0, 0)], v.pick(32, 18, 8), "y").moved(t=at),
           revolve("SIDE CAMERA LENS", "gloss", [(0, .058), (.012, .057), (.017, .050)], 20, "y").moved(t=at),
           rbox("SIDE CAMERA PLATE", "greypaint", (.13, .010, .20), (at[0], w + .002, z(2.94)), .003, 1))


def inside(s, q, c, v):
    """What one sees through the panes: light walls and ceiling, pale blinds half down, the desk with its screens, two seats."""
    z, w = c.z, c.w
    if not v.near:
        return s.box("CAB ROOM", "interior", (.10, 2.40), (-w + .25, w - .25), (z(1.50), z(2.20)), 0, 0)
    s.box("CAB WALL", "headliner", (.06, .09), (-w + .10, w - .10), (z(1.43), z(3.30)), .0, 0)
    s.box("CAB CEILING", "headliner", (.06, 2.10), (-.95, .95), (z(3.40), z(3.43)), .0, 0)
    pane = rounded(c.xz([(GLASS[0] - .03, GLASS[1] - .03), (GLASS[2] + .03, GLASS[1] - .03), (GLASS[2] + .03, GLASS[3] + .03), (GLASS[0] - .03, GLASS[3] + .03)]), .08, 4)
    s.both(M.slab("CAB LINING", "headliner", c.xz([(.06, 1.43), (2.35, 1.43), (2.45, 2.40), (2.02, 3.24), (.06, 3.24)]), SIDE, w - .125, w - .105, 0, holes=[pane]))
    # the blinds: cloth a hand behind the glass, from its upper edge down, a bar in the hem
    for low, y0, y1 in ((2.93, .075, 1.07), (2.80, -1.07, -.075)):
        n, m = v.pick(9, 4, 2), v.pick(5, 3, 2)
        ys, zs = np.linspace(y0, y1, n), np.linspace(low, 3.36, m)
        P, _N = front_line(q.S, [(y * c.k, z(h)) for h in zs for y in ys])
        P = P - [.115, 0, 0]
        T = [t for i in range(m - 1) for j in range(n - 1) for t in ((i * n + j, i * n + j + 1, (i + 1) * n + j), (i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j))]
        s.put(part("BLIND", "headliner", P, np.array(T), 40), part("BLIND", "headliner", P - [.002, 0, 0], np.array(T)[:, ::-1], 40), tube("BLIND BAR", "alu", P[:n], .008, v.pick(8, 5, 4)))
    s.put(M.slab("DESK", "interior", [(2.05, z(1.45)), (2.68, z(1.45)), (2.80, z(2.30)), (2.72, z(2.43)), (2.45, z(2.40)), (2.12, z(2.20)), (2.05, z(2.12))], SIDE, -1.12 * c.k, 1.12 * c.k, .02))
    sg = v.pick(2, 0, 0)
    for y in (.62, -.62):
        s.put(rbox("SEAT", "seat", (.50, .50, .13), (1.42, y, z(1.98)), .05, sg), rbox("SEAT BACK", "seat", (.13, .48, .66), (1.17, y, z(2.36)), .05, sg), rbox("SEAT HEAD", "seat", (.10, .28, .18), (1.14, y, z(2.80)), .04, sg))
        s.close(revolve("SEAT POST", "black", [(0, 0), (.06, 0), (.05, .48), (0, .48)], 16, "z").moved(t=(1.42, y, z(1.43))))
    if not v.close:
        return
    s.box("CAB FLOOR", "interior", (0, 2.75), (-w + .09, w - .09), (z(1.40), z(1.43)), .0, 0)
    s.box("CAB WALL DOOR", "greypaint", (.085, .105), (-.36, .36), (z(1.43), z(3.22)), .02, 1)
    for y in (-.62, -.22, .22, .62):
        s.box("DESK SCREEN", "gloss", (2.40, 2.43), (y - .16, y + .16), (z(2.36), z(2.56)), .01, 1)


def chin(s, c, v):
    """Below the skin: the frame's side with the step pocket, the ladder, the steel box behind each buffer, the beam between them."""
    a, w = c.a, c.w - .014
    top = c.z(LOW) - .012
    out = [(0, .95 + a), (1.02, .95 + a), (1.58, .745 + a), (2.545, .745 + a), (2.545, top), (0, top)]
    step = [(.590, 1.045 + a), (.990, 1.045 + a), (.990, 1.262 + a), (.590, 1.262 + a)]
    holes = [rounded(step, .025, 4), M.arc(1.72, 1.145 + a, .058, 0, 360, 28)[:-1]] if v.near else []
    s.both(_low("FRAME SIDE", "chassis", rounded(out, [0, .12, .12, .02, .004, 0], 5), SIDE, w - .016, w, .004, holes=holes))
    s.box("FRAME FLOOR", "chassis", (0, 2.58), (-w + .02, w - .02), (top - .02, top - .004), .0, 0)
    if v.near:
        s.both(*pocket(step, w - .016, .17), _low("FRAME LIP", "chassis", rounded([(0, .95 + a), (1.02, .95 + a), (1.58, .745 + a), (2.545, .745 + a), (2.545, .757 + a), (1.585, .757 + a), (1.025, .962 + a), (0, .962 + a)], .0), SIDE, w - .10, w - .012, .002))
        for z in (1.050 + a,):
            s.both(_low("STEP PLATE", "galv", [(.600, w - .16), (.980, w - .16), (.980, w - .004), (.600, w - .004)], TOP, z, z + .012, 0,
                          holes=[M.arc(x, y, .012, 0, 360, 7)[:-1] for x in np.arange(.64, .96, .055) for y in (w - .115, w - .060)] if v.close else []))
        # the socket in its ring
        s.both(revolve("FRAME SOCKET", "greypaint", [(.0, .004), (.030, .004), (.034, .016), (.050, .016), (.066, .006), (.072, 0), (.072, -.02), (.052, -.05), (0, -.05)], v.pick(32, 18, 8), "y").moved(t=(1.72, w, 1.145 + a)),
               revolve("FRAME SOCKET CAP", "black", [(0, .030), (.018, .028), (.024, .016), (.024, 0)], 20, "y").moved(t=(1.72, w, 1.145 + a)))
    if v.close:                                                   # the tightest bend it goes round, in its box
        for sgn in (1, -1):
            R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
            n = [*M.letters("R 150 M", .050, "white", weight=.15), M.slab("SIGN", "white", rect(-.030, -.028, .275, .078, .010, 2), M.TOP, 0, .0010, 0, holes=[rect(-.023, -.021, .268, .071, .006, 2)])]
            s.put([p.moved(R, (2.19 + (0 if sgn > 0 else -.245), sgn * (w + .0005), .90 + a)) for p in n])
    ladder(s, a, w, v)
    box(s, a, c, v, top)
    # ---- before the first wheel: the sand box with its lid, the fat air duct that comes down behind the frame's side, the driver's steps' heater; it is dark and full there
    s.box("SAND BOX", "chassis", (1.55, 2.40), (.42, w - .10), (.52 + a, top - .02), .03, v.pick(2, 0, 0), both=True)
    s.box("SAND BOX", "dark", (1.20, 2.45), (-.44, .44), (.46 + a, top - .02), .02, 0)
    s.both(tube("AIR DUCT", "chassis", [(1.36, w - .20, 1.24 + a), (1.36, w - .20, .84 + a), (1.33, w - .21, .60 + a), (1.22, w - .24, .44 + a), (1.10, w - .27, .40 + a)], .092, v.pick(24, 9, 5), spline=v.pick(5, 2, 0)))
    for h in (.70, .98):
        s.close(tube("DUCT CLAMP", "zinc", [(1.36, w - .20, h + a + .17), (1.36, w - .20, h + a + .19)], .096, 24), both=True)


def pocket(outline, y, deep, mat="chassis"):
    """A box pressed inwards behind a hole in a side."""
    (x0, z0), _b, (x1, z1), _d = outline
    e = .002
    P = np.array([(x0 - e, y, z0 - e), (x1 + e, y, z0 - e), (x1 + e, y, z1 + e), (x0 - e, y, z1 + e), (x0 - e, y - deep, z0 - e), (x1 + e, y - deep, z0 - e), (x1 + e, y - deep, z1 + e), (x0 - e, y - deep, z1 + e)])
    F = [(4, 6, 5), (4, 7, 6), (0, 5, 1), (0, 4, 5), (1, 6, 2), (1, 5, 6), (2, 7, 3), (2, 6, 7), (3, 4, 0), (3, 7, 4)]
    T = np.array([(i, k, j) for i, j, k in F])
    c = P.mean(0)
    n = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])
    look = np.einsum("ij,ij->i", n, c - P[T].mean(1)) < 0
    T[look] = T[look][:, ::-1]
    return [part("POCKET", mat, P, T, 20)]


def ladder(s, a, w, v):
    """Two treads between cheeks that hang under the step pocket."""
    x0, x1, z0, z1 = .600, .980, .470 + a, .960 + a
    if not v.near:
        s.box("LADDER", "chassis", (x0, x1), (w - .10, w - .02), (z0, z1), 0, 0, both=True)
        return
    for x in (x0, x1):
        s.both(_low("LADDER CHEEK", "chassis", rounded([(w - .150, z0), (w - .030, z0), (w - .030, z1), (w - .110, z1), (w - .150, z1 - .20)], [.02, .02, 0, 0, .03], 3), FRONT, x - .005, x + .005, .001,
                      holes=[M.arc(w - .085, h, .022, 0, 360, 16)[:-1] for h in (z0 + .14, z0 + .34)] if v.close else []))
    for z in (z0 + .020, z0 + .255):
        teeth = [M.arc(x, w - y, .012, 0, 360, 7)[:-1] for x in np.arange(x0 + .035, x1 - .02, .052) for y in (.065, .115)] if v.close else []
        s.both(_low("LADDER TREAD", "galv", [(x0, w - .150), (x1, w - .150), (x1, w - .030), (x0, w - .030)], TOP, z, z + .005, 0, holes=teeth),
               _low("LADDER NOSE", "galv", [(x0, z - .028), (x1, z - .028), (x1, z + .005), (x0, z + .005)], SIDE, w - .034, w - .029, .001))
    for x in (x0 + .012, x1 - .012):
        for h in (z1 - .035, z1 - .095):
            s.close(M.bolt((x, w - .010, h), (0, 1, 0), .012), both=True)


def box(s, a, c, v, top):
    """The crumple box that carries a buffer: plates round an open inside, two windows in its side, a tread on top, and the beam across."""
    x0, x1, y0, y1, z0, z1 = 2.560, NOSE - .005, .500, c.w - .030, .490 + a, 1.290 + a
    if not v.near:
        s.box("BUFFER BOX", "chassis", (x0, x1), (y0, y1), (z0, z1), 0, 0, both=True)
        s.box("END BEAM", "chassis", (x0, LONG), (-y0, y0), (.80 + a, 1.25 + a), 0, 0)
        return
    low, xb = .800 + a, x1 - .075                                 # the closed box ends under the buffer; below it only the side goes on, set back
    side = rounded([(x0, z0 + .06), (x0 + .08, z0), (xb, z0), (xb, low - .14), (x1, low), (x1, z1), (x0, z1)], [.02, .02, .025, .04, .03, .01, .01] if v.close else 0, v.pick(4, 1, 1))
    inner = rounded([(x0, low), (x1, low), (x1, z1), (x0, z1)], .008, 2)
    win = [rounded(rect(x0 + .095, z0 + h, xb - .070, z0 + h + .215, 0), .030, v.pick(4, 1, 1)) for h in (.085, .500)]
    s.both(_low("BUFFER BOX SIDE", "chassis", side, SIDE, y1 - .014, y1, .004, holes=win), _low("BUFFER BOX SIDE", "chassis", inner, SIDE, y0, y0 + .014, .004))
    s.both(_low("BUFFER BOX FRONT", "chassis", rounded([(y0 - .010, low - .004), (y1 + .006, low - .004), (y1 + .006, z1 + .004), (y0 - .010, z1 + .004)], [.012, .075, .02, .012], 6), FRONT, x1 - .018, x1, .004))
    # the buffer's own flange, held by a bolt in each ear
    ears = rounded([(.875 - .235, 1.05 - .20), (.875 - .15, 1.05 - .20), (.875 - .11, 1.05 - .165), (.875 + .11, 1.05 - .165), (.875 + .15, 1.05 - .20), (.875 + .235, 1.05 - .20), (.875 + .235, 1.05 + .20), (.875 + .15, 1.05 + .20),
                    (.875 + .11, 1.05 + .165), (.875 - .11, 1.05 + .165), (.875 - .15, 1.05 + .20), (.875 - .235, 1.05 + .20)], [.03, .03, .03, .03, .03, .03, .03, .03, .03, .03, .03, .03], 2)
    s.both(_low("BUFFER FLANGE", "castiron", [(y, h + a) for y, h in ears], FRONT, x1, x1 + .028, .006))
    for y in (-.185, .185):
        for h in (-.155, .155):
            s.close(M.bolt((x1 + .028, .875 + y, 1.05 + a + h), (1, 0, 0), .024), both=True)
    s.both(_low("BUFFER BOX BACK", "chassis", rect(y0, z0 + .06, y1, z1, 0), FRONT, x0, x0 + .014, .002))
    s.both(_low("BUFFER BOX RIB", "chassis", rect(x0 + .01, y0 + .01, x1 - .01, y1 - .012, 0), TOP, low, low + .014, .001), _low("BUFFER BOX RIB", "chassis", rect(x0 + .01, y1 - .34, xb - .01, y1 - .012, 0), TOP, z0 + .035, z0 + .047, .001),
           _low("BUFFER BOX RIB", "chassis", rounded([(x0, z0 + .06), (x0 + .08, z0 + .02), (x0 + .20, z0 + .02), (x1 - .12, low), (x0, low)], .02, 3), SIDE, y0 + .10, y0 + .114, .003))
    s.both(_low("BUFFER BOX RIB", "dark", rect(x0 + .01, z0 + .05, x1 - .02, z1 - .02, 0), SIDE, y1 - .30, y1 - .288, .001))
    # the tread on top, with its folded edge
    pat = [M.arc(x, y, .016, 0, 360, 7)[:-1] for i, x in enumerate(np.arange(x0 + .23, x1 - .02, .068)) for y in np.arange(y0 + .05 + (i % 2) * .037, y1 - .04, .074)] if v.close else []
    s.both(_low("BUFFER STEP", "galv", rect(x0 + .185, y0 - .004, x1 + .012, y1 + .010, .012, 3), TOP, z1 + .006, z1 + .014, 0, holes=pat), _low("BUFFER STEP EDGE", "galv", rect(y0 - .004, z1 - .040, y1 + .010, z1 + .014, .006, 3), FRONT, x1 + .006, x1 + .012, .001))
    for z in np.linspace(z0 + .10, z1 - .05, 6):
        s.close(M.bolt((x0 + .035, y1, z), (0, 1, 0), .016), both=True)
    # the beam between them, set back, with the draw gear's plate
    s.put(_low("END BEAM", "chassis", rounded([(-y0, .74 + a), (y0, .74 + a), (y0, 1.262 + a), (-y0, 1.262 + a)], .0), FRONT, LONG - .035, LONG, .004),
          _low("DRAW PLATE", "castiron", rounded([(-.25, .87 + a), (.25, .87 + a), (.25, 1.23 + a), (-.25, 1.23 + a)], .035, 4), FRONT, LONG - .004, LONG + .022, .005))
    for y in (-.205, .205):
        for z in (.915, 1.185):
            b = M.bolt((LONG + .022, y, z + a), (1, 0, 0), .024)
            s.close(b)
    s.both(_low("LOW TAP PLATE", "chassis", rounded([(.575, .640 + a), (.900, .640 + a), (.900, low), (.575, low)], .012, 3), FRONT, x1 - .160, x1 - .150, .002))
    for k in (1, -1):                                             # the other pipe, that feeds the train's air: yellow taps beside the red ones; two sockets for the train's cables
        pipe(s, v, -k, k * .425, .905 + a, LONG, "tap_yellow")
        s.put(_low("CABLE SOCKET", "castiron", rounded([(k * .36 - .060, 1.075 + a), (k * .36 + .060, 1.075 + a), (k * .36 + .060, 1.235 + a), (k * .36 - .060, 1.235 + a)], .020, 4), FRONT, LONG, LONG + .070, .008),
              _low("CABLE SOCKET LID", "greypaint", rounded([(k * .36 - .068, 1.085 + a), (k * .36 + .068, 1.085 + a), (k * .36 + .068, 1.245 + a), (k * .36 - .068, 1.245 + a)], .026, 4), FRONT, LONG + .072, LONG + .086, .005),
              tube("CABLE SOCKET HINGE", "zinc", [(LONG + .072, k * .36 - .05, 1.248 + a), (LONG + .072, k * .36 + .05, 1.248 + a)], .008, v.pick(8, 5, 4)))
        for y, colour in ((k * .640, "tap_yellow"), (k * .760, "tap_red")) if v.close else ():          # low on the steel boxes: the hoses that hang there unused
            low_tap(s, v, y, .700 + a, x1 - .150, colour)
    s.box("END BEAM TOP", "chassis", (x0, LONG), (-y0, y0), (1.262 + a, 1.276 + a), .0, 0)
    s.box("CHIN", "dark", (x0 - .1, x0), (-1.25 * c.k, 1.25 * c.k), (.72 + a, 1.33 + a), 0, 0)


def low_tap(s, v, y, z, x, colour):
    """A tap that points down with its short hose, hung up on the plate behind it."""
    n = v.pick(10, 6, 4)
    s.put(tube("LOW TAP", "castiron", [(x - .01, y, z), (x + .045, y, z), (x + .062, y, z - .02), (x + .062, y, z - .055)], .017, n, spline=v.pick(3, 0, 0)), tube("LOW TAP HANDLE", colour, [(x + .062, y, z + .018), (x + .070, y + .05, z + .030), (x + .070, y + .095, z + .026)], .0085, n),
          tube("LOW HOSE", "hose", [(x + .062, y, z - .05), (x + .070, y + .004, z - .13), (x + .060, y + .035, z - .185), (x + .035, y + .070, z - .165), (x + .020, y + .080, z - .085)], .018, n, spline=v.pick(4, 2, 0)),
          tube("LOW HOSE END", colour, [(x + .020, y + .080, z - .10), (x + .018, y + .081, z - .045)], .024, n))


LAMP_SORTS = Field("lamps", "Lamps", (Option("round", "Round, one above the other"), Option("slim", "A slim bar of light")))
MODULES = (
    Head("loco_cab", "Cab, upright", head, version=4, says=("number", "name"), fields=(LAMP_SORTS,), weight=5, kinds=("rail_loco",), long=lambda v: LONG, mass=2.6, needs=(("box", "This cab needs a locomotive with one long box"),), asks=("wide", "floor", "high", "end")),
)
