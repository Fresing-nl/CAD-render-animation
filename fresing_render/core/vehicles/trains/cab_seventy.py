"""The cab of a heavy electric locomotive of the 1970s (task 0905c1): a round-shouldered steel front with two separate panes, the lamps in pairs in one raised plate, the side sheet drawn down
over the frame with steps cut into it, the buffers on an open beam. Sizes: ``tasks/0905/REF-looks.md`` (from photographs); the face, its badge and its lettering are ours.

x = 0 where the machine room begins, forward; z from the rail. Drawn 3.11 m wide with a roof at 3.93; other widths and heights move it."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import numpy as np

from .. import machine_kit as M, words
from ..cab_kit import Body, Cab, side_line, slope
from ..kit import FRONT, SIDE, TOP, cutter, rbox, rect, revolve, rounded, tube
from ..modular import Values
from ..parts import Lamp, bar, both_sides, bowl, fr_badge, tagged
from ..train_frame import SHELF, Head
from ._look import LIMITS, Look, detail, train_lamp
from .cab_box import front_line

LONG, WIDE, FLOOR, HIGH = 2.505, 3.11, 1.30, 3.93
LOW, FOLD, BELT, CHIN = .850, .990, 1.810, 1.310           # the skin's lower edge, where it turns in, the line round the locomotive, the front's lower edge
SCREEN = [(.150, 2.875), (1.110, 2.875), (1.085, 3.545), (.150, 3.545)]
DOOR = (.530, 1.835, 1.400, 3.480)
GLASS = (.700, 2.760, 1.240, 3.420)
STEPS = ((.420, 1.480, .860, 1.700), (.420, 1.030, .860, 1.250))


class Size:
    """The drawing's numbers at another width, floor and roof."""
    def __init__(self, wide, floor, high):
        self.k, self.w, self.a, self.b = wide / WIDE, wide / 2, floor - FLOOR, high - HIGH

    def z(self, z):
        q = min(max((z - 1.31) / (3.50 - 1.31), 0), 1)
        return z + self.a * (1 - q) + self.b * q

    def yz(self, pts):
        return [(y * self.k, self.z(z)) for y, z in pts]

    def xz(self, pts):
        return [(x, self.z(z)) for x, z in pts]


def body(c: Size) -> Body:
    zv = lambda t: [(c.z(z), v) for z, v in t]                                                                        # noqa: E731
    return Body(front=zv([(.85, 2.270), (1.31, 2.282), (1.81, 2.296), (2.30, 2.282), (2.88, 2.196), (3.20, 2.118), (3.55, 2.020), (3.75, 1.950), (3.95, 1.860)]),
                roof=[(x, c.z(z)) for x, z in [(-.2, 3.930), (1.1, 3.930), (1.7, 3.910), (2.1, 3.850), (2.5, 3.740)]],
                half=[(x, y * c.k) for x, y in [(-.2, 1.555), (1.0, 1.555), (1.45, 1.547), (1.85, 1.505), (2.10, 1.455), (2.40, 1.380)]],
                tuck=zv([(.80, .972), (.99, .9985), (1.10, 1.0), (3.05, 1.0), (3.36, .997), (3.60, .980), (3.95, .930)]),
                bow=[(c.z(1.2), .045), (c.z(2.8), .050), (c.z(3.9), .070)], corner=zv([(1.0, .16), (2.3, .17), (3.3, .20), (3.9, .24)]),
                back=[(1.0, -.07), (3.9, -.07)], low=c.z(LOW), rt=.33, rb=.02, rl=.010, crown=.050, core=.42)


def outline(c: Size, n=40):
    """The section where the machine room begins, right half from the lower edge up to the middle: (y, z). The machine room's sides and shoulders are drawn from it."""
    B, m = body(c), 2.2
    a = np.radians(np.linspace(-62, 90, 400))
    D = np.stack([0 * a, np.cos(a), np.sin(a)], 1)
    lo, hi = np.zeros(len(a)), np.full(len(a), 3.0)
    for _ in range(30):
        q = (lo + hi) / 2
        out = B.field([.3, 0, m] + D * q[:, None]) > 0
        lo, hi = np.where(out, lo, q), np.where(out, q, hi)
    P = (D * lo[:, None])[:, 1:] + [0, m]
    return P


@lru_cache(8)
def _made(wide, floor, high, level):
    m = SHELF.get("head", "loco_seventy")
    v = Values(m, {"wide": wide, "floor": floor, "high": high, "end": "front"}, level)
    with detail(v):
        return _head(v)


def head(v):
    m = _made(v.wide, v.floor, v.high, v.level)
    other = {train_lamp("front", c): train_lamp(v.end, c) for c in ("white", "red")}
    return replace(m, parts=[replace(p) for p in m.parts], lamps=[replace(q, function=other[q.function]) for q in m.lamps], boxes=list(m.boxes))


def _head(v):
    s, c = Look(v, LIMITS["head"], 0, drop=("DESK", "SEAT")), Size(v.wide, v.floor, v.high)
    cab = Cab(v.level)
    q = cab.shell(body(c), keep=v.pick(.85, .55, .9))
    q.ahead = 9.0
    seam, frame_ = q.seam, q.frame
    q.seam = lambda *a, n=110, **k: seam(*a, n=v.pick(int(n * .62), 24, 0), **k) if v.near else None
    q.frame = lambda *a, n=100, **k: frame_(*a, n=v.pick(int(n * .7), 28, 0), **k) if v.near else None
    s.skin = q.S
    z, w = c.z, c.w
    q.room("MACHINE ROOM", cutter(rect(-1.0, .3, 0, 5, 0), SIDE, -2, 2))
    q.room("BEAM ROOM", cutter(rect(2.06, .3, 4.0, z(CHIN), 0), SIDE, -2, 2))                 # open under the front: the side sheets end at its corners
    near = v.pick(10, 5, 3)
    if v.near:                                                    # the lamps' holes
        for y, h, r in ((.672, 1.494, .088), (-.672, 1.494, .088), (.972, 1.494, .088), (-.972, 1.494, .088), (0, 2.700, .097)):
            q.room("LAMP HOLE", q.f(M.arc(y * c.k, z(h), r, 0, 360, v.pick(33, 17, 9))[:-1]))
    # ---- the front: two panes, each in its bright frame
    screen = rounded(c.yz(SCREEN), [.10, .11, .13, .10], near)
    q.pane("WINDSCREEN", screen, "pair", .012, lift=-.014, rubber=.010)
    q.frame("SCREEN FRAME", "alu", screen, [(-.016, -.010), (.002, -.012), (.009, -.004), (.009, .012), (.002, .022), (-.016, .022)], "pair", n=200)
    # ---- the sides: the door in its frame, two steps cut into the sheet
    x0, z0, x1, z1 = DOOR
    door = rounded(c.xz([(x0, z0), (x1, z0), (x1, z1), (x0, z1)]), .07, near)
    g = GLASS
    glass = rounded(c.xz([(g[0], g[1]), (g[2], g[1]), (g[2], g[3]), (g[0], g[3])]), .085, near)
    q.pane("DOOR GLASS", glass, "side", .012, lift=-.034, rubber=.012)
    q.frame("DOOR GLASS RUBBER FRAME", "rubber", glass, [(-.040, -.004), (-.014, -.006), (-.012, .012), (-.020, .030), (-.040, .034)], "side", n=200)
    q.cut("CAB DOOR", q.s2(door), "body", gap=.012, r=.004, depth=.030, lift=-.022)
    q.seam("DOOR SEAL", door, "side", out=-.022, w=.010, deep=.036, n=90)
    for a, b, d, e in STEPS:
        q.sunk("STEP POCKET", rounded(c.xz([(a, b), (d, b), (d, e), (a, e)]), .025, near), "side", .17, "body", "dark", gap=.0, r=.004)
    q.cut("CAB SIDE", cutter(np.array(c.xz([(-.5, .3), (1.86, .3), (1.86, 5), (-.5, 5)])), SIDE, -2, 2), "body", gap=0, r=0, depth=.02, lip=False)
    q.S.rest("CAB NOSE", "body", r=0, depth=.02)
    if v.near:
        q.backing(.060, "dark")
    face(s, q, c, v)
    sides(s, q, c, v)
    inside(s, q, c, v)
    beam(s, c, v)
    s.out += cab.out + cab.fixed
    s.lamps += cab.lamps
    s.boxes += [((2.25, v.wide * .985, z(3.45) - z(1.0)), (1.12, 0, (z(1.0) + z(3.45)) / 2)), ((2.0, v.wide * .72, z(3.90) - z(3.45)), (1.0, 0, (z(3.90) + z(3.45)) / 2)), ((.30, v.wide * .88, .40), (LONG - .13, 0, 1.03 + c.a))]
    return s.ready()


def round_line(B, z, x0, n):
    """A level line from one side round the front to the other: points on the body, their way out."""
    a = np.radians(np.linspace(-90, 90, 361))
    D = np.stack([np.cos(a), np.sin(a), 0 * a], 1)
    lo, hi = np.zeros(len(a)), np.full(len(a), 3.0)
    for _ in range(30):
        m = (lo + hi) / 2
        out = B.field([1.0, 0, z] + D * m[:, None]) > 0
        lo, hi = np.where(out, lo, m), np.where(out, m, hi)
    P = [1.0, 0, z] + D * lo[:, None]
    P = np.concatenate([[[x0, P[0, 1], z]], P, [[x0, P[-1, 1], z]]])
    turn = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.linspace(0, turn[-1], n)
    P = np.stack([np.interp(t, turn, P[:, i]) for i in range(3)], 1)
    N = slope(B, P)[1] * [1, 1, 0]
    return P, N / np.linalg.norm(N, axis=1, keepdims=True)


def lamp(s, q, v, name, colour, y, z, r, two=True, behind=.012):
    """A round lamp with a bright ring that stands out of the sheet."""
    P, N = front_line(q.S, [(y, z)])
    out_ = .030 if two else .012
    at = P[0] + [out_ - behind, 0, 0]
    side = ".L" if two else ""
    out = bowl("HEAD LAMP", name + side, at, r, .8 * r, 1, colour == "white")
    if colour == "red":
        for p in out:
            if p.mat in ("white_lamp", "lens_glass"):
                p.mat = "lens_red"
        out.append(tagged(revolve("HEAD LAMP GLASS", "lens_red", [(0, .014), (r * .7, .010), (r, -.002)], v.pick(32, 16, 8), "x").moved(t=at), name + side, "face"))
    if v.near:
        e = -out_ - .05
        out.append(revolve("HEAD LAMP RING", "stainless" if colour == "white" or not two else "blackpaint", [(r + .001, -.05), (r + .001, .006), (r + .007, .016), (r + .018, .017), (r + .026, .008), (r + .028, -.006), (r + .028, e)], v.pick(40, 18, 8), "x").moved(t=at))
    ls = [Lamp(name + side, "front_position" if colour == "white" else "tail", tuple(float(k) for k in at), (1.0, 0.0, 0.0), 2 * r, 2 * r, function=train_lamp(v.end, colour))]
    if two:
        out, ls = both_sides(out, ls)
    s.out += out
    s.lamps += ls


def face(s, q, c, v):
    z, k = c.z, c.k
    if v.near:                                                    # the raised plate a pair of lamps sits in
        plate = rounded(c.yz([(.530, 1.372), (1.115, 1.372), (1.115, 1.615), (.530, 1.615)]), [.10, .11, .11, .10], v.pick(9, 5, 3))
        q.over("LAMP PLATE", q.f2(plate), "body", lift=.020, gap=0, r=.010, depth=.030)
    lamp(s, q, v, "head", "white", .672 * k, z(1.494), .083)
    lamp(s, q, v, "tail", "red", .972 * k, z(1.494), .083)
    lamp(s, q, v, "top", "white", 0.0, z(2.700), .092, two=False, behind=.0)
    if not v.near:
        return
    n = v.pick(12, 7, 5)
    # the line round the locomotive, a rolled bead; the drip strip over the panes, bent down at its ends
    P, N = round_line(q.B, z(BELT), .004, v.pick(61, 25, 9))
    s.put(bar("BELT BEAD", "body", P, [(-.004, -.011), (.005, -.009), (.008, 0), (.005, .009), (-.004, .011)], N))
    ys = np.linspace(-1.16, 1.16, v.pick(31, 13, 5)) * k
    P, N = front_line(q.S, [(y, z(3.665) - .085 * max(0, abs(y / k) - .98) / .18) for y in ys])
    s.put(bar("DRIP STRIP", "body", P, [(-.004, -.006), (.020, -.004), (.022, .004), (.004, .008), (-.004, .008)], N))
    P, N = front_line(q.S, [(0, z(2.160))])
    s.put(fr_badge(P[0], N[0], .215, v.close))
    skin = lambda P: front_line(q.S, [(y, h) for _x, y, h in P])                                                                       # noqa: E731
    s.put(words.strip("number", .135, .84, (P[0][0], 0, z(1.494)), (1, 0, 0), name="FRONT NUMBER", lift=.0020, on=skin, bends=v.pick(10, 5, 1)))
    for sgn in (1, -1):
        wiper(s, q, c, v, sgn)
    # a grip over each pair of lamps, one upright under the right pane, two outside the panes; a socket for the train's cable
    def grip(a, b, out=.062, r=.0125):
        A, na = front_line(q.S, [(a[0] * k, z(a[1])), ((a[0] + b[0]) / 2 * k, z((a[1] + b[1]) / 2)), (b[0] * k, z(b[1]))])
        t = (A[2] - A[0]) * .10
        s.put(tube("FRONT GRIP", "body", [A[0] - na[0] * .02, A[0] + na[0] * out * .75, A[0] + t + na[0] * out, A[1] + na[1] * out, A[2] - t + na[2] * out, A[2] + na[2] * out * .75, A[2] - na[2] * .02], r, n, spline=v.pick(3, 0, 0)))
        for i in (0, 2):
            s.close(revolve("RAIL FOOT", "body", [(0, 0), (.030, 0), (.030, .006), (.018, .012), (0, .012)], 16, "x").moved(None, A[i]))
    for sgn in (1, -1):
        grip((sgn * .64, 1.700), (sgn * 1.02, 1.700))
    grip((-.53, 2.330), (-.53, 2.620))
    P, N = front_line(q.S, [(-.36 * k, z(2.560))])
    s.put(M.slab("CABLE SOCKET", "greypaint", rounded([(P[0][1] - .040, z(2.505)), (P[0][1] + .040, z(2.505)), (P[0][1] + .040, z(2.625)), (P[0][1] - .040, z(2.625))], .02, 4), FRONT, P[0][0] - .04, P[0][0] + .045, .008),
          tube("CABLE SOCKET HINGE", "zinc", [(P[0][0] + .035, P[0][1] - .045, z(2.630)), (P[0][0] + .035, P[0][1] + .045, z(2.630))], .009, n))
    # on the roof: two horns side by side, the aerial
    top = v.high - .05
    for y, long in ((.17, .30), (.30, .24)):
        s.put(revolve("HORN", "greypaint", [(0, 0), (.022, 0), (.022, long * .5), (.034, long * .8), (.066, long), (.060, long), (.028, long * .8), (0, long * .7)], v.pick(24, 12, 6), "x").moved(t=(1.62, y, top + .115)))
    s.put(M.slab("HORN FOOT", "greypaint", [(1.62, .10), (1.72, .10), (1.72, .37), (1.62, .37)], TOP, top - .02, top + .10, .008),
          revolve("AERIAL", "blackpaint", [(0, .105), (.030, .100), (.058, .078), (.078, .040), (.088, .0), (.088, -.05), (0, -.05)], v.pick(28, 14, 8), "z").moved(t=(1.35, -.35, top + .05)))
    if v.close:
        for x, h in ((1.60, 3.18), (.24, 3.18)):
            P, N = side_line(q.S, [(x, z(h))])
            s.both([M.laid(p, M.against(P[0] + N[0] * .001, N[0])) for p in M.sticker("warn", .125)])


def wiper(s, q, c, v, sgn):
    """One arm from a bearing at the pane's lower outer corner, parked slanting over the glass."""
    z, k = c.z, c.k
    F, NF = front_line(q.S, [(sgn * .34 * k, z(2.800))])
    F, nf = F[0], NF[0]
    a, na = front_line(q.S, [((sgn * (.34 + .15 * t)) * k, z(2.80 + .10 * t)) for t in (.3, 1)])
    b, nb = front_line(q.S, [((sgn * (.34 + .60 * t)) * k, z(2.835 + .185 * t)) for t in np.linspace(.05, 1, 9)])
    s.put(revolve("WIPER BEARING", "blackpaint", [(0, .070), (.018, .068), (.022, .050), (.030, .044), (.032, 0), (0, 0)], v.pick(20, 12, 6), "x").moved(t=F))
    s.put(tube("WIPER ARM", "blackpaint", np.array([F + [.058, 0, 0], a[0] + na[0] * .056, a[1] + na[1] * .048, b[4] + nb[4] * .034]), .0075, v.pick(8, 5, 4), spline=v.pick(4, 2, 0)))
    s.put(bar("WIPER BLADE", "black", b + nb * .012, [(.016, -.006), (.016, .006), (.004, .010), (-.012, .002), (-.012, -.002), (.004, -.010)], nb))


def rail(s, v, w, x, a, b, r=.0165, out=.060, name="DOOR RAIL"):
    n = v.pick(12, 6, 4)
    y = w + out
    s.both(tube(name, "stainless", [(x, w - .02, a), (x, y - .012, a + .004), (x, y, a + .035), (x, y, (a + b) / 2), (x, y, b - .035), (x, y - .012, b - .004), (x, w - .02, b)], r, n, spline=v.pick(3, 0, 0)))
    if v.near:
        for h in (a, b):
            s.both(revolve("RAIL FOOT", "stainless", [(0, .008), (.032, .008), (.036, .004), (.036, 0), (0, 0)], v.pick(14, 8, 6), "y").moved(t=(x, w - .002, h)))


def sides(s, q, c, v):
    z, w = c.z, c.w
    for x in (.440, 1.470):
        rail(s, v, w, x, z(1.830), z(3.050))
    for x in (.350, .930):
        rail(s, v, w, x, z(1.200), z(1.720), .0145)
    # the hanging steps under the sheet
    if v.near:
        hung_steps(s, v, c, w)
    else:
        s.box("LADDER", "chassis", (.44, .84), (w - .16, w - .04), (.46 + c.a, .86 + c.a), 0, 0, both=True)
        return
    for a, b, d, e in STEPS:                                      # a grating on the floor of each
        s.both(M.slab("STEP PLATE", "galv", rect(a + .01, w - .165, d - .01, w - .006, .006, 2), TOP, z(b) + .002, z(b) + .012, 0, holes=[M.arc(x, y, .011, 0, 360, 7)[:-1] for x in np.arange(a + .05, d - .02, .055) for y in (w - .125, w - .085, w - .045)] if v.close else []))
    # the strip that keeps the rain off the door
    P, N = side_line(q.S, [(x, z(3.530) - .05 * (x > 1.44)) for x in (.45, .47, .80, 1.10, 1.43, 1.47)])
    s.both(bar("DOOR DRIP", "body", P, [(-.004, -.006), (.024, -.004), (.026, .004), (.004, .008), (-.004, .008)], N))
    # handle, lock, hinges, a kick plate
    s.both(tube("DOOR GRIP", "stainless", [(1.300, w - .03, z(2.33)), (1.300, w + .026, z(2.33)), (1.290, w + .034, z(2.33)), (1.180, w + .034, z(2.325))], .010, v.pick(10, 6, 4), spline=v.pick(3, 0, 0)),
           revolve("DOOR LOCK", "zinc", [(0, .012), (.012, .012), (.024, .008), (.026, 0), (0, 0)], v.pick(20, 10, 6), "y").moved(t=(1.300, w - .022, z(2.22))))
    for h in (2.05, 2.62, 3.25):
        s.both(revolve("DOOR HINGE", "body", [(0, -.06), (.011, -.06), (.013, -.056), (.013, .056), (.011, .06), (0, .06)], v.pick(12, 7, 5), "z").moved(t=(DOOR[0] - .012, w + .003, z(h))))
    for sgn in (1, -1):
        s.put(words.strip("number", .070, .52, (1.180, sgn * w, z(1.360)), (0, sgn, 0), name="CAB NUMBER", lift=.0015))


def hung_steps(s, v, c, w):
    """Two treads between straps that hang from the frame below the side's sheet."""
    x0, x1, a = .440, .840, c.a
    y0, y1 = w - .205, w - .050
    for x in (x0, x1):
        s.both(M.slab("LADDER CHEEK", "chassis", rounded([(y0 + .05, .47 + a), (y1, .47 + a), (y1, .95 + a), (y0, .95 + a)], [.02, .02, 0, 0], 3), FRONT, x - .005, x + .005, .001, seg=1))
    for z in (.500, .715):
        s.both(M.slab("LADDER TREAD", "galv", rect(x0, y0 + .02, x1, y1 + .004, 0), TOP, z + a, z + a + .006, 0, holes=[M.arc(x, y, .012, 0, 360, 7)[:-1] for x in np.arange(x0 + .04, x1 - .02, .055) for y in (y0 + .06, y0 + .11)] if v.close else []),
               M.slab("LADDER NOSE", "galv", rect(x0, z + a - .030, x1, z + a + .006, 0), SIDE, y1, y1 + .005, .001, seg=1))


def inside(s, q, c, v):
    """What one sees through the panes: pale green-grey walls, the desk, two seats, rolled blinds."""
    z, w = c.z, c.w
    if not v.near:
        return s.box("CAB ROOM", "interior", (.10, 1.80), (-w + .25, w - .25), (z(1.60), z(2.30)), 0, 0)
    s.box("CAB WALL", "headliner", (.06, .09), (-w + .12, w - .12), (z(1.60), z(3.60)), 0, 0)
    s.box("CAB CEILING", "headliner", (.06, 1.75), (-1.05, 1.05), (z(3.62), z(3.65)), 0, 0)
    s.box("CAB FLOOR", "interior", (0, 2.10), (-w + .20, w - .20), (z(1.74), z(1.77)), 0, 0)
    s.put(M.slab("DESK", "interior", [(1.55, z(1.76)), (2.08, z(1.76)), (2.12, z(2.62)), (2.02, z(2.70)), (1.72, z(2.62)), (1.55, z(2.46))], SIDE, -1.22 * c.k, 1.22 * c.k, .02))
    pane = rounded(c.xz([(GLASS[0] - .03, GLASS[1] - .03), (GLASS[2] + .03, GLASS[1] - .03), (GLASS[2] + .03, GLASS[3] + .03), (GLASS[0] - .03, GLASS[3] + .03)]), .08, 4)
    s.both(M.slab("CAB LINING", "headliner", c.xz([(.06, 1.76), (1.80, 1.76), (1.85, 2.70), (1.62, 3.52), (.06, 3.52)]), SIDE, w - .150, w - .130, 0, holes=[pane]))
    for y0, y1, low in ((.17, 1.08, 3.38), (-1.08, -.17, 3.30)):
        P, _N = front_line(q.S, [(y * c.k, z(3.50)) for y in np.linspace(y0, y1, v.pick(7, 4, 2))])
        P = P - [.10, 0, 0]
        s.put(tube("BLIND ROLL", "headliner", P, .026, v.pick(10, 6, 4)), M.slab("BLIND", "headliner", [(P[0][0] - .004, z(low)), (P[0][0], z(low)), (P[0][0], z(3.50)), (P[0][0] - .004, z(3.50))], SIDE, y0 * c.k, y1 * c.k, 0))
    sg = v.pick(2, 0, 0)
    for y in (.62, -.62):
        s.put(rbox("SEAT", "seat", (.46, .46, .11), (1.10, y, z(2.24)), .05, sg), rbox("SEAT BACK", "seat", (.11, .44, .52), (.87, y, z(2.56)), .05, sg))
        s.close(revolve("SEAT POST", "black", [(0, 0), (.06, 0), (.05, .44), (0, .44)], 16, "z").moved(t=(1.10, y, z(1.77))))
    for y in (-.50, 0, .50) if v.close else ():
        s.box("DESK SCREEN", "gloss", (1.86, 1.90), (y - .13, y + .13), (z(2.62), z(2.78)), .02, 1)


def beam(s, c, v):
    """The open buffer beam: a deep plate across with the buffers' and the hook's own plates bolted on, a tread over it, corner struts, the shunter's red and white grips."""
    a, w, X = c.a, c.w, LONG
    h = 1.41 * c.k
    if not v.near:
        s.box("END BEAM", "chassis", (X - .30, X), (-h, h), (.80 + a, 1.26 + a), 0, 0)
        return
    n = v.pick(12, 7, 5)
    s.put(M.slab("END BEAM", "chassis", rounded([(-h, .87 + a), (-h + .10, .79 + a), (h - .10, .79 + a), (h, .87 + a), (h, 1.245 + a), (-h, 1.245 + a)], .015, 2), FRONT, X - .022, X, .004))
    s.box("END BEAM TOP", "chassis", (X - .52, X), (-h, h), (1.245 + a, 1.258 + a), 0, 0)
    s.box("CHIN", "dark", (2.02, 2.06), (-1.42 * c.k, 1.42 * c.k), (.62 + a, c.z(CHIN) + .02), 0, 0)
    s.box("FRAME FLOOR", "chassis", (0, 2.06), (-w + .06, w - .06), (1.02 + a, 1.05 + a), 0, 0)
    s.box("FRAME BEAM", "dark", (0, 2.10), (-1.10, 1.10), (.93 + a, 1.05 + a), 0, 0)
    for y in (h - .012, .50):                                     # the longitudinal webs one sees behind the hoses
        s.both(M.slab("BEAM WEB", "chassis", rounded([(2.04, .60 + a), (X - .16, .79 + a), (X - .02, .79 + a), (X - .02, 1.246 + a), (2.04, 1.246 + a)], .02, 2), SIDE, y - .012, y, .002, seg=1))
    # plates: under the buffers, round the hook
    s.both(M.slab("BUFFER PLATE", "castiron", rounded([(.875 - .245, .83 + a), (.875 + .245, .83 + a), (.875 + .245, 1.262 + a), (.875 - .245, 1.262 + a)], .025, 3), FRONT, X - .002, X + .016, .004))
    s.put(M.slab("DRAW PLATE", "castiron", rounded([(-.265, .86 + a), (.265, .86 + a), (.265, 1.235 + a), (-.265, 1.235 + a)], .03, 3), FRONT, X - .002, X + .014, .004))
    for y, hs in ((.215, (.905, 1.045, 1.190)),):
        for q in hs:
            s.close(M.bolt((X + .014, y, q + a), (1, 0, 0), .024), M.bolt((X + .014, -y, q + a), (1, 0, 0), .024))
    # the tread over the buffers
    holes = [M.arc(x, y, .014, 0, 360, 7)[:-1] for x in np.arange(X - .19, X - .01, .060) for y in np.arange(.66, 1.12, .062)] if v.close else []
    s.both(M.slab("BUFFER STEP", "galv", rect(X - .22, .62, X + .045, 1.15, .012, 3), TOP, 1.266 + a, 1.274 + a, 0, holes=holes), M.slab("BUFFER STEP EDGE", "galv", rect(.62, 1.236 + a, 1.15, 1.274 + a, .004, 2), FRONT, X + .040, X + .046, .001))
    # the grips a shunter holds on to, at the beam's ends; steps under them
    y = h - .055
    s.both(tube("SHUNTER GRIP", "tap_red", [(X - .02, y - .10, 1.10 + a), (X + .075, y - .10, 1.10 + a), (X + .085, y - .10, 1.13 + a), (X + .085, y - .10, 1.30 + a), (X + .085, y - .06, 1.345 + a), (X + .085, y + .02, 1.345 + a), (X + .085, y + .055, 1.30 + a), (X + .085, y + .055, 1.13 + a),
                                          (X + .075, y + .055, 1.10 + a), (X - .02, y + .055, 1.10 + a)], .0145, n, spline=v.pick(3, 0, 0)))
    s.both(M.slab("CORNER STEP", "galv", rect(X - .17, y - .13, X + .05, y + .06, .01, 2), TOP, .465 + a, .473 + a, 0), M.slab("CORNER STEP EDGE", "galv", rect(y - .13, .430 + a, y + .06, .473 + a, .004, 1), FRONT, X + .045, X + .051, 0),
           M.slab("CORNER STEP ARM", "chassis", [(X - .12, .47 + a), (X - .06, .47 + a), (X - .03, .80 + a), (X - .09, .80 + a)], SIDE, y - .125, y - .115, .002, seg=1), M.slab("CORNER STEP ARM", "chassis", [(X - .12, .47 + a), (X - .06, .47 + a), (X - .03, .80 + a), (X - .09, .80 + a)], SIDE, y + .040, y + .050, .002, seg=1))
    # the thick cable for heating the train: from its socket in the red grip down in a bow and up to its rest
    s.both(tube("HEATING CABLE", "rubber", [(X + .045, y - .02, 1.30 + a), (X + .055, y - .02, 1.05 + a), (X + .070, y - .06, .72), (X + .085, y - .20, .47), (X + .085, y - .36, .44), (X + .075, y - .47, .60), (X + .030, y - .49, .80 + a), (X - .02, y - .49, .83 + a)], .026, v.pick(14, 8, 5), spline=v.pick(5, 3, 0)),
           M.turned("HEATING PLUG", "castiron", [(0, -.10), (.040, -.10), (.046, -.08), (.046, .06), (.034, .09), (0, .09)], n).moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]]), (X + .045, y - .02, 1.21 + a)))
    # the second air pipe's taps, two sockets
    from .end_screw import pipe
    for k in (1, -1):
        pipe(s, v, -k, k * .450, .895 + a, X, "tap_yellow")
        s.put(M.slab("CABLE SOCKET", "castiron", rounded([(k * .375 - .055, 1.085 + a), (k * .375 + .055, 1.085 + a), (k * .375 + .055, 1.225 + a), (k * .375 - .055, 1.225 + a)], .020, 3), FRONT, X, X + .070, .008),
              M.slab("CABLE SOCKET LID", "greypaint", rounded([(k * .375 - .064, 1.092 + a), (k * .375 + .064, 1.092 + a), (k * .375 + .064, 1.235 + a), (k * .375 - .064, 1.235 + a)], .026, 3), FRONT, X + .072, X + .086, .005))
    # before the first wheel: sand boxes and the dark behind
    s.box("SAND BOX", "chassis", (1.50, 2.02), (.62, w - .14), (.60 + a, 1.03 + a), .03, v.pick(2, 0, 0), both=True)


MODULES = (
    Head("loco_seventy", "Cab, round, 1970s", head, version=1, says=("number",), weight=2, kinds=("rail_loco",), long=lambda v: LONG, mass=2.6, needs=(("box", "This cab needs a locomotive with one long box"),), asks=("wide", "floor", "high", "end")),
)
