"""The cab of a six-axle diesel for heavy goods with a low, round roof (task 0905c1): a flat front with two panes under a visor, a folded nose, the lamps on two plates, a black apron with
round corners, a sliding window in the side and the door behind it between two rails. Sizes: ``tasks/0905/REF-looks.md`` (from photographs); the face, its badge and its lettering are ours.

x = 0 where the machine room begins, forward; z from the rail. Drawn 2.64 m wide with a roof at 3.905; other widths and heights move it."""
from __future__ import annotations

from dataclasses import replace
from functools import lru_cache

import numpy as np

from .. import machine_kit as M, words
from ..cab_kit import Body, Cab, side_line
from ..kit import FRONT, SIDE, TOP, cutter, rbox, rect, revolve, rounded, tube
from ..modular import Values
from ..parts import bar, fr_badge
from ..train_frame import SHELF, Field, Head, Option
from ._look import LIMITS, Look, detail, train_lamp
from .cab_box import front_line
from .cab_seventy import Size as _Size, lamp, rail

LONG, WIDE, HIGH = 3.315, 2.64, 3.905
SILL, NOSE_LOW, NOSE_TOP = 1.660, 1.345, 2.365
SCREEN = [(.115, 2.440), (1.125, 2.440), (1.130, 3.200), (.115, 3.200)]
GLASS = [(1.930, 2.410), (2.980, 2.410), (3.100, 2.540), (3.020, 3.060), (1.930, 3.060)]
SLOT = (1.560, 2.720, 1.690, 3.040)
DOOR = (.030, 1.760, .660, 3.340)


class Size(_Size):
    def __init__(self, wide, floor, high):
        super().__init__(wide, floor, high)
        self.k, self.b = wide / WIDE, high - HIGH


def body(c: Size) -> Body:
    zv = lambda t: [(c.z(z), v) for z, v in t]                                                                        # noqa: E731
    return Body(front=zv([(1.30, 3.250), (1.64, 3.262), (2.30, 3.268), (2.44, 3.262), (3.20, 3.172), (3.50, 3.135), (3.95, 3.080)]),
                roof=[(-.2, c.z(HIGH)), (3.5, c.z(HIGH))], half=[(x, y * c.k) for x, y in [(-.2, 1.320), (2.5, 1.320), (3.0, 1.312), (3.3, 1.300)]],
                tuck=zv([(1.0, 1.0), (3.00, 1.0), (3.10, .999), (3.17, .975), (3.28, .905), (3.45, .795), (3.60, .700), (3.80, .56), (3.95, .44)]),
                bow=[(c.z(1.2), .040), (c.z(3.9), .040)], corner=zv([(1.0, .055), (3.9, .055)]), back=[(1.0, -.07), (3.95, -.07)], low=c.z(NOSE_LOW), rt=.14, rb=.02, rl=.010, crown=.215, core=.42)


def outline(c: Size):
    """The section of the machine room, right half from the side's lower edge up to the middle: (y, z)."""
    B, m = body(c), c.z(2.2)
    a = np.radians(np.linspace(-20, 90, 360))
    D = np.stack([0 * a, np.cos(a), np.sin(a)], 1)
    lo, hi = np.zeros(len(a)), np.full(len(a), 3.0)
    for _ in range(30):
        q = (lo + hi) / 2
        out = B.field([.5, 0, m] + D * q[:, None]) > 0
        lo, hi = np.where(out, lo, q), np.where(out, q, hi)
    return (D * lo[:, None])[:, 1:] + [0, m]


@lru_cache(8)
def _made(wide, floor, high, cooler, level):
    m = SHELF.get("head", "loco_low")
    v = Values(m, {"wide": wide, "floor": floor, "high": high, "end": "front", "cooler": cooler}, level)
    with detail(v):
        return _head(v)


def head(v):
    m = _made(v.wide, v.floor, v.high, v.cooler, v.level)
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
    z, w, near = c.z, c.w, v.pick(9, 5, 3)
    q.room("MACHINE ROOM", cutter(rect(-1.0, .3, 0, 5, 0), SIDE, -2, 2))
    q.room("BELOW", cutter(np.array([(-1.0, .3), (2.960, .3), (3.000, z(SILL)), (-1.0, z(SILL))]), SIDE, -2, 2))
    if v.near:
        for y, h, r in ((1.027, 1.636, .102), (-1.027, 1.636, .102), (.767, 1.636, .102), (-.767, 1.636, .102), (0, 3.330, .096)):
            q.room("LAMP HOLE", q.f(M.arc(y * c.k, z(h), r, 0, 360, v.pick(33, 17, 9))[:-1]))
    # ---- the front: two panes in black rubber, the nose a sheet of its own that stands a little before them
    screen = rounded(c.yz(SCREEN), [.11, .11, .09, .11], near)
    q.pane("WINDSCREEN", screen, "pair", .012, lift=-.016, rubber=.010)
    q.frame("SCREEN FRAME", "rubber", screen, [(-.018, -.012), (.004, -.014), (.012, -.002), (.010, .022), (.002, .030), (-.018, .030)], "pair", n=200)
    nose = lambda e=0.0: cutter(np.array([(3.000 - e, z(SILL) - .01), (2.955 - e, z(1.0)), (4, z(1.0)), (4, z(NOSE_TOP) + e), (3.010 - e, z(NOSE_TOP) + e)]), SIDE, -2, 2)(0)                                  # noqa: E731
    if v.near:                                                    # before the nose is cut: the plate each pair of lamps is bolted to
        plate = rounded(c.yz([(.590, 1.500), (1.165, 1.500), (1.165, 2.040), (.590, 2.040)]), [.10, .10, .012, .012], v.pick(8, 5, 3))
        q.over("LAMP PLATE", q.f2(plate), "body", lift=.036, gap=0, r=.004, depth=.030)
    q.cut("CAB NOSE", nose, "body", gap=.008, r=.004, depth=.030, lift=.024)
    # ---- the sides: the window, a slot of glass, the door set back between its rails
    glass = rounded(c.xz(GLASS), [.05, .05, .06, .08, .05], near)
    q.pane("SIDE GLASS", glass, "side", .010, lift=-.020, rubber=.010)
    q.frame("SIDE GLASS FRAME", "alu", glass, [(-.022, -.008), (.003, -.010), (.008, -.002), (.008, .012), (.003, .020), (-.022, .020)], "side", n=200)
    slot = rounded(c.xz([(SLOT[0], SLOT[1]), (SLOT[2], SLOT[1]), (SLOT[2], SLOT[3]), (SLOT[0], SLOT[3])]), .055, near)
    q.pane("SLOT GLASS", slot, "side", .008, lift=-.012, rubber=.010)
    x0, z0, x1, z1 = DOOR
    for h in (2.070, 2.530):
        q.sunk("DOOR POCKET", rounded(c.xz([(.26, h - .07), (.43, h - .07), (.43, h + .07), (.26, h + .07)]), .015, near), "side", .075, "body", "dark", gap=.002, r=.003, lift=-.050)
    q.cut("CAB DOOR", q.s2(rounded(c.xz([(x0, z0), (x1, z0), (x1, z1), (x0, z1)]), .05, near)), "body", gap=.016, r=.004, depth=.030, lift=-.052)
    q.cut("CAB SIDE", cutter(np.array(c.xz([(-.5, .3), (2.70, .3), (2.70, 3.470), (-.5, 3.470)])), SIDE, -2, 2), "body", gap=0, r=0, depth=.02, lip=False)
    q.cut("CAB ROOF", cutter(np.array(c.xz([(-.5, 3.470), (3.050, 3.470), (3.050, 5), (-.5, 5)])), SIDE, -2, 2), "roofgrey", gap=.003, r=.002, depth=.02)
    q.S.rest("CAB FRONT", "body", r=0, depth=.02)
    if v.near:
        q.backing(.070, "dark")
    face(s, q, c, v)
    visor(s, c, v)
    sides(s, q, c, v)
    inside(s, q, c, v)
    apron(s, c, v)
    if v.cooler == "box":
        cooler(s, c, v)
    s.out += cab.out + cab.fixed
    s.lamps += cab.lamps
    s.boxes += [((3.25, v.wide, z(3.15) - z(SILL)), (1.625, 0, (z(SILL) + z(3.15)) / 2)), ((3.2, v.wide * .74, z(3.86) - z(3.15)), (1.6, 0, (z(3.86) + z(3.15)) / 2)), ((.35, v.wide * .95, z(SILL) - .30), (LONG - .18, 0, (z(SILL) + .30) / 2))]
    return s.ready()


def face(s, q, c, v):
    z, k = c.z, c.k
    n = v.pick(12, 7, 5)
    lamp(s, q, v, "head", "white", 1.027 * k, z(1.636), .092, behind=-.024)
    lamp(s, q, v, "tail", "red", .767 * k, z(1.636), .092, behind=-.024)
    lamp(s, q, v, "top", "white", 0.0, z(3.350), .088, two=False, behind=-.006)
    if not v.near:
        return
    at = lambda y, h, out=.024: (lambda P, N: P[0] + N[0] * out)(*front_line(q.S, [(y * k, z(h))]))                                 # noqa: E731
    # the folded edge along the nose's top and down its sides; the fold near its lower edge
    line = [(-1.255, 1.72), (-1.255, 2.20), (-1.235, 2.315), (-1.14, 2.350), (-.6, 2.352), (0, 2.352), (.6, 2.352), (1.14, 2.350), (1.235, 2.315), (1.255, 2.20), (1.255, 1.72)]
    P, N = front_line(q.S, [(y * k, z(h)) for y, h in line])
    s.put(bar("NOSE EDGE", "body", P + N * .024, [(-.006, -.013), (.016, -.011), (.022, 0), (.016, .011), (-.006, .013)], N))
    P, N = front_line(q.S, [(y * k, z(1.655)) for y in np.linspace(-.56, .56, 7)])
    s.put(bar("NOSE FOLD", "body", P + N * .024, [(-.004, -.010), (.012, -.008), (.004, .010), (-.004, .010)], N))
    # the badge, the number, a socket for the train's cable, two treads over the buffers with braces, grips
    P, N = front_line(q.S, [(0, z(2.130))])
    s.put(fr_badge(P[0] + N[0] * .024, N[0], .200, v.close))
    skin = lambda P: front_line(q.S, [(y, h) for _x, y, h in P])                                                                       # noqa: E731
    P, N = front_line(q.S, [(.90 * k, z(2.200))])
    s.put(words.strip("number", .150, .62, (P[0][0], .90 * k, z(2.200)), (1, 0, 0), name="FRONT NUMBER", lift=.0258, on=skin, bends=v.pick(8, 4, 1)))
    p = at(0, 1.835)
    s.put(M.slab("CABLE SOCKET", "body", rounded([(p[1] - .105, p[2] - .11), (p[1] + .105, p[2] - .11), (p[1] + .105, p[2] + .11), (p[1] - .105, p[2] + .11)], .012, 2), FRONT, p[0] - .03, p[0] + .045, .006),
          revolve("CABLE SOCKET LID", "greypaint", [(0, .085), (.060, .082), (.080, .070), (.086, .040), (.074, .036), (.074, -.02), (0, -.02)], v.pick(28, 14, 6), "x").moved(t=p + [.040, 0, 0]))
    for sgn in (1, -1):
        p = at(sgn * .70, 1.40)
        holes = [M.arc(x, y, .013, 0, 360, 7)[:-1] for x in np.arange(p[0] + .035, p[0] + .16, .05) for y in np.arange(p[1] - .23, p[1] + .24, .056)] if v.close else []
        s.put(M.slab("NOSE STEP", "body", rect(p[0] - .02, p[1] - .27, p[0] + .19, p[1] + .27, .012, 2), TOP, z(1.365), z(1.373), 0, holes=holes), M.slab("NOSE STEP EDGE", "body", rect(p[1] - .27, z(1.335), p[1] + .27, z(1.373), .003, 1), FRONT, p[0] + .185, p[0] + .191, .001))
        for d in (-.29, .29):
            s.put(M.slab("NOSE STEP ARM", "body", [(p[0] - .02, z(1.35)), (p[0] + .17, z(1.35)), (p[0] + .17, z(1.375)), (p[0] - .02, z(1.480))], SIDE, p[1] + d - .006, p[1] + d + .006, .001, seg=1))
        for y in (.24, .46):
            p = at(sgn * y, 1.52)
            s.close(M.slab("NOSE CLEAT", "body", rounded([(p[1] - .075, p[2] - .045 * sgn), (p[1] - .055, p[2] - .045 * sgn - .03), (p[1] + .075, p[2] + .045 * sgn), (p[1] + .055, p[2] + .045 * sgn + .03)], .004, 2), FRONT, p[0] - .01, p[0] + .045, .004))
        # the grip round the nose's corner
        a, b = at(sgn * 1.23, 1.76), at(sgn * 1.23, 2.24)
        o = np.array([.035, sgn * .060, 0])
        s.put(tube("NOSE GRIP", "body", [a, a + o * .9, a + o + [0, 0, .04], (a + b) / 2 + o, b + o - [0, 0, .04], b + o * .9, b], .0125, n, spline=v.pick(3, 0, 0)))
        wiper(s, q, c, v, sgn)
    if v.close:
        for x, h in ((1.35, 2.88), (2.72, 1.90)):
            P, N = side_line(q.S, [(x, z(h))])
            s.both([M.laid(p, M.against(P[0] + N[0] * .001, N[0])) for p in M.sticker("warn", .115)])


def wiper(s, q, c, v, sgn):
    """Two thin arms from a bearing over the pane's outer corner, the blade parked upright beside the frame."""
    z, k = c.z, c.k
    F, NF = front_line(q.S, [(sgn * .980 * k, z(3.255))])
    F, nf = F[0], NF[0]
    b, nb = front_line(q.S, [(sgn * (1.045 - .015 * t) * k, z(3.08 - .52 * t)) for t in np.linspace(0, 1, 9)])
    m = b[4] + nb[4] * .034
    s.put(revolve("WIPER BEARING", "blackpaint", [(0, .070), (.018, .068), (.022, .050), (.032, .044), (.034, 0), (0, 0)], v.pick(20, 12, 6), "x").moved(t=F))
    for d in (0, .030):
        s.put(tube("WIPER ARM", "blackpaint", np.array([F + [.055, -d * sgn, 0], F * .7 + m * .3 + [.052, -d * sgn, 0], m + [.004, -d * sgn * .4, 0]]), .0060, v.pick(8, 5, 4), spline=v.pick(3, 0, 0)))
    s.put(bar("WIPER BLADE", "black", b + nb * .012, [(.016, -.006), (.016, .006), (.004, .010), (-.012, .002), (-.012, -.002), (.004, -.010)], nb))


def visor(s, c, v):
    """The roof goes on over the panes and hangs down before them, highest in the middle; in it a black bulge with a mesh, behind which the horns sit."""
    z, k = c.z, c.k
    o = outline(c)
    o = o[o[:, 1] > z(3.150)][::v.pick(6, 14, 30)]
    o = np.concatenate([o[o[:, 0] > .02], [[0, z(HIGH) + .002]]])
    top = [(y + .006, h + .004) for y, h in o]
    low = [(y * k, z(h)) for y, h in ((0, 3.560), (.35, 3.548), (.70, 3.475), (1.00, 3.330), (1.20, 3.195), (1.285, 3.120))]
    low = low if not v.near else [tuple(p) for p in M.through(low, .06)]
    half = [*low, *top]
    ring = [*half, *[(-y, h) for y, h in half[::-1] if y > 1e-6]]
    s.put(M.slab("VISOR", "body", ring, FRONT, 3.020, 3.330, v.pick(.012, .008, 0), seg=v.pick(3, 1, 1)))
    if not v.near:
        return
    frame = rounded([(y * k, z(h)) for y, h in ((-.565, 3.715), (-.470, 3.560), (.470, 3.560), (.565, 3.715), (.300, 3.885), (-.300, 3.885))], .055, v.pick(5, 3, 1))
    inner = M.grown(frame, -.045)
    s.put(M.slab("HORN FRAME", "blackpaint", frame, FRONT, 3.300, 3.395, .012, holes=[inner]), M.slab("HORN BACK", "dark", M.grown(frame, -.03), FRONT, 3.331, 3.336, 0))
    lo, hi = inner.min(0), inner.max(0)
    step, m = v.pick(.034, .07, 1), M.cross(inner)
    bars = []
    for t in np.arange(lo[0] - (hi[1] - lo[1]), hi[0] + (hi[1] - lo[1]), step):                         # a mesh of slanting wires, both ways
        for sgn in (1, -1):
            a, b = (t, lo[1] if sgn > 0 else hi[1]), (t + (hi[1] - lo[1]), hi[1] if sgn > 0 else lo[1])
            e = .0035
            for r in (M.cross([(a[0] - e, a[1]), (a[0] + e, a[1]), (b[0] + e, b[1]), (b[0] - e, b[1])]) ^ m).to_polygons():
                bars.append(M.slab("HORN MESH", "chassis", r, FRONT, 3.380 + .003 * (sgn > 0), 3.383 + .003 * (sgn > 0), 0))
    s.put(bars)


def sides(s, q, c, v):
    z, w = c.z, c.w
    for x in (.012, .712):
        rail(s, v, w, x, z(1.980), z(3.000), .0165, .058)
    # the sill under the sheet, black; the lower rails; the steps that hang from it
    s.both(M.slab("CAB SILL", "chassis", rect(0, 1.545 + c.a, 2.975, z(SILL) - .002, 0), SIDE, w - .055, w - .012, v.pick(.004, 0, 0), seg=1))
    s.box("CAB SILL FLOOR", "chassis", (0, 2.99), (-w + .05, w - .05), (1.560 + c.a, 1.585 + c.a), 0, 0)
    a = c.a
    s.box("FRAME DECK", "dark", (0, 2.95), (-w + .34, w - .34), (1.152 + a, 1.565 + a), 0, 0)
    if not v.near:
        s.box("LADDER", "chassis", (.03, .45), (w - .14, w - .02), (.42 + a, 1.45 + a), 0, 0, both=True)
        return
    n = v.pick(12, 6, 4)
    for x in (.012, .712):
        s.both(tube("LOW RAIL", "stainless", [(x, w - .02, 1.600 + a), (x, w + .028, 1.590 + a), (x, w + .034, 1.55 + a), (x, w + .034, 1.32 + a), (x, w + .026, 1.262 + a), (x, w - .09, 1.250 + a)], .0145, n, spline=v.pick(3, 0, 0)))
    y0, y1 = w - .185, w - .028
    for x in (.040, .455):
        s.both(M.slab("LADDER CHEEK", "chassis", rounded([(y0 + .02, .420 + a), (y1, .420 + a), (y1, 1.56 + a), (y0 + .02, 1.56 + a)], [.03, .03, 0, 0], 3), FRONT, x - .005, x + .005, .001, seg=1))
    for h in (.430, .780, 1.140, 1.420):
        s.both(M.slab("LADDER TREAD", "galv", rect(.040, y0 + .02, .455, y1 + .004, 0), TOP, h + a, h + a + .006, 0, holes=[M.arc(x, y, .012, 0, 360, 7)[:-1] for x in np.arange(.08, .44, .055) for y in (y0 + .06, y0 + .11)] if v.close else []),
               M.slab("LADDER NOSE", "tap_yellow", rect(.040, h + a - .030, .455, h + a + .006, 0), SIDE, y1, y1 + .005, .001, seg=1))
    for x0, x1, h in ((.80, 1.55, .22), (1.62, 2.36, .27)):        # boxes under the driver's floor
        s.both(M.slab("DUCT", "chassis", rounded(rect(x0, 1.56 + a - h, x1, 1.56 + a, 0), .03, 2), SIDE, w - .42, w - .16, .010, seg=1))
    # posts in the window, the strip over it, the hump of a gutter over the door
    for x in (2.420, 2.860):
        P, N = side_line(q.S, [(x, z(h)) for h in (2.415, 2.75, 3.055)])
        s.both(bar("SIDE GLASS POST", "alu", P, [(-.022, -.014), (.004, -.014), (.004, .014), (-.022, .014)], N))
    P, N = side_line(q.S, [(x, z(3.108)) for x in (.76, 1.3, 1.9, 2.5, 2.95)])
    s.both(bar("WINDOW DRIP", "body", P, [(-.004, -.006), (.018, -.004), (.020, .004), (.004, .008), (-.004, .008)], N))
    P, N = side_line(q.S, [(x, z(h)) for x, h in ((-.0, 3.10), (.045, 3.13), (.075, 3.24), (.12, 3.33), (.20, 3.375), (.345, 3.385), (.49, 3.375), (.57, 3.33), (.615, 3.24), (.645, 3.13), (.74, 3.10))])
    s.both(bar("DOOR DRIP", "body", P, [(-.03, -.008), (.030, -.006), (.034, .002), (.004, .010), (-.03, .010)], N))
    s.both(tube("DOOR GRIP", "stainless", [(.575, w - .06, z(2.26)), (.575, w - .012, z(2.26)), (.565, w - .006, z(2.26)), (.480, w - .006, z(2.255))], .010, n, spline=v.pick(3, 0, 0)),
           revolve("DOOR LOCK", "zinc", [(0, .012), (.012, .012), (.022, .008), (.024, 0), (0, 0)], v.pick(20, 10, 6), "y").moved(t=(.575, w - .052, z(2.16))))
    for sgn in (1, -1):
        s.put(words.strip("number", .135, .72, (1.250, sgn * w, z(2.310)), (0, sgn, 0), name="CAB NUMBER", lift=.0015), words.strip("name", .110, .95, (2.200, sgn * w, z(2.130)), (0, sgn, 0), name="CAB NAME", lift=.0015))
        if v.close:
            R = np.stack([np.array([-sgn, 0, 0.]), np.array([0, 0, 1.]), np.array([0, sgn, 0.])], 1)
            for i, line in enumerate(("130 T  120 KM/H", "P 129 T  G 126 T")):
                s.put([p.moved(R, (1.25 + sgn * .22, sgn * (w + .001), z(1.88) - .042 * i)) for p in M.letters(line, .024, "white", weight=.15)])


def inside(s, q, c, v):
    z, w = c.z, c.w
    if not v.near:
        return s.box("CAB ROOM", "interior", (1.0, 2.80), (-w + .22, w - .22), (z(1.80), z(2.30)), 0, 0)
    s.box("CAB WALL", "headliner", (.98, 1.01), (-w + .11, w - .11), (z(1.68), z(3.25)), 0, 0)
    s.box("CAB WALL DOOR", "greypaint", (1.006, 1.020), (-.30, .30), (z(1.70), z(3.18)), .02, 1)
    s.box("CAB CEILING", "headliner", (.98, 2.95), (-1.02, 1.02), (z(3.30), z(3.33)), 0, 0)
    s.box("CAB FLOOR", "interior", (.98, 3.10), (-w + .10, w - .10), (z(1.68), z(1.70)), 0, 0)
    s.put(M.slab("DESK", "interior", [(2.52, z(1.70)), (3.05, z(1.70)), (3.12, z(2.28)), (3.05, z(2.36)), (2.72, z(2.30)), (2.52, z(2.16))], SIDE, -1.10 * c.k, 1.10 * c.k, .02))
    pane = rounded([(x + (.03 if x > 2.5 else -.03), z(h) + (.03 if h > 2.8 else -.03)) for x, h in GLASS], .06, 4)
    slot = c.xz([(SLOT[0] - .02, SLOT[1] - .02), (SLOT[2] + .02, SLOT[1] - .02), (SLOT[2] + .02, SLOT[3] + .02), (SLOT[0] - .02, SLOT[3] + .02)])
    s.both(M.slab("CAB LINING", "headliner", c.xz([(.99, 1.70), (3.12, 1.70), (3.12, 2.60), (3.05, 3.12), (.99, 3.12)]), SIDE, w - .140, w - .120, 0, holes=[pane, slot]))
    sg = v.pick(2, 0, 0)
    for y in (.60, -.60):
        s.put(rbox("SEAT", "seat", (.46, .46, .12), (2.02, y, z(2.12)), .05, sg), rbox("SEAT BACK", "seat", (.12, .44, .60), (1.78, y, z(2.48)), .05, sg), rbox("SEAT HEAD", "seat", (.09, .26, .16), (1.75, y, z(2.88)), .04, sg))
        s.close(revolve("SEAT POST", "black", [(0, 0), (.06, 0), (.05, .40), (0, .40)], 16, "z").moved(t=(2.02, y, z(1.70))))
    for y in (-.58, -.20, .20, .58) if v.close else ():
        s.box("DESK SCREEN", "gloss", (2.86, 2.90), (y - .15, y + .15), (z(2.30), z(2.46)), .012, 1)
    for y0, y1, low in ((.14, 1.08, 3.05), (-1.08, -.14, 2.98)):
        P, _N = front_line(q.S, [(y * c.k, z(3.18)) for y in np.linspace(y0, y1, v.pick(5, 3, 2))])
        P = P - [.09, 0, 0]
        s.put(M.slab("BLIND", "headliner", [(P[0][0] - .004, z(low)), (P[0][0], z(low)), (P[0][0], z(3.20)), (P[0][0] - .004, z(3.20))], SIDE, y0 * c.k, y1 * c.k, 0))


def apron(s, c, v):
    """The black plate below the nose: down to a hand over the rail with round corners, the hook in a hole of it, the buffers bolted on, two white grips."""
    a, X, h = c.a, LONG, 1.265 * c.k
    top = c.z(NOSE_LOW) + .012
    o = [(-h, .74 + a * .5), (-h + .10, .44), (-h + .40, .200), (-.5, .170), (.5, .170), (h - .40, .200), (h - .10, .44), (h, .74 + a * .5), (h, top), (-h, top)]
    mouth = rounded(rect(-.230, .84 + a, .230, 1.230 + a, 0), .04, 4)
    if not v.near:
        s.put(M.slab("APRON", "chassis", o, FRONT, X - .02, X, 0))
        s.box("APRON SIDE", "chassis", (2.90, X - .02), (h - .02, h), (.50, top), 0, 0, both=True)
        return
    n = v.pick(12, 7, 5)
    s.put(M.slab("APRON", "chassis", rounded(o, [.10, .16, .22, 0, 0, .22, .16, .10, .01, .01], v.pick(6, 3, 1)), FRONT, X - .022, X, .005, holes=[mouth]))
    s.both(M.slab("APRON SIDE", "chassis", rounded([(2.42, .70 + a), (X - .30, .52), (X - .02, .46), (X - .02, 1.55 + a), (2.42, 1.55 + a)], .03, 2), SIDE, h - .020, h - .006, .003))
    s.box("DRAW BOX", "dark", (X - .22, X - .20), (-.30, .30), (.78 + a, 1.28 + a), 0, 0)
    s.box("CHIN", "dark", (X - .40, X - .34), (-1.15 * c.k, 1.15 * c.k), (.40, top), 0, 0)
    s.put(M.slab("DRAW PLATE", "castiron", M.grown(mouth, .055), FRONT, X - .002, X + .016, .004, holes=[M.grown(mouth, -.045)]))
    s.both(M.slab("BUFFER PLATE", "castiron", rounded(rect(.875 - .225, .855 + a, .875 + .225, 1.265 + a, 0), .025, 3), FRONT, X - .002, X + .018, .004))
    for y in (-.275, .275):
        for q in (.88, 1.035, 1.19):
            s.close(M.bolt((X + .001, y, q + a), (1, 0, 0), .022))
    for k in (1, -1):
        s.put(tube("APRON GRIP", "white", [(X - .02, k * .700, .800 + a), (X + .075, k * .700, .800 + a), (X + .085, k * .720, .800 + a), (X + .085, k * .92, .815 + a), (X + .085, k * 1.120, .800 + a), (X + .075, k * 1.140, .800 + a), (X - .02, k * 1.140, .800 + a)], .0135, n, spline=v.pick(3, 0, 0)))
        from .end_screw import pipe
        pipe(s, v, -k, k * .470, .895 + a, X, "tap_yellow")
        for i, y in enumerate((.36, .48)):                         # small plates that say which tap is which
            s.close(M.slab("SIGN", "white", rect(k * y - .045, 1.255 + a, k * y + .045, 1.300 + a, .003, 1), FRONT, X, X + .0015, 0))
    s.box("SAND BOX", "chassis", (2.45, 2.88), (.62, h - .04), (.80 + a, 1.52 + a), .03, v.pick(2, 0, 0), both=True)


def cooler(s, c, v):
    """The cab's air conditioning, a steel box with slots on the roof."""
    z0 = c.z(3.780)
    x0, x1, w = 1.90, 2.50, .60
    s.boxes.append(((x1 - x0, 2 * w, .44), ((x0 + x1) / 2, 0, z0 + .22)))
    s.box("COOLER FOOT", "chassis", (x0 - .02, x1 + .04), (-w + .05, w - .05), (z0, z0 + .16), .01, v.pick(1, 0, 0))
    s.put(M.slab("COOLER BOX", "blackpaint", rounded([(-w + .04, z0 + .15), (w - .04, z0 + .15), (w, z0 + .44), (-w, z0 + .44)], .02, v.pick(3, 1, 1)), FRONT, x0, x1, v.pick(.008, .004, 0)))
    if v.near:
        for y in (-.28, .28):
            for h in (.24, .35):
                s.put(M.slab("COOLER SLOT", "dark", rect(y - .20, z0 + h - .030, y + .20, z0 + h + .030, .02, 2), FRONT, x1, x1 + .003, 0), M.slab("COOLER SLOT RIM", "blackpaint", rect(y - .215, z0 + h - .045, y + .215, z0 + h + .045, .03, 2), FRONT, x1, x1 + .010, .002, seg=1, holes=[rect(y - .20, z0 + h - .030, y + .20, z0 + h + .030, .02, 2)]))


COOLERS = Field("cooler", "On its roof", (Option("no", "Nothing"), Option("box", "Air conditioning")))
MODULES = (
    Head("loco_low", "Cab, flat, under a low round roof", head, version=1, says=("number", "name"), fields=(COOLERS,), weight=2, kinds=("rail_loco",), long=lambda v: LONG, over=lambda v: .32 if v.cooler == "box" else 0.0, mass=3.4, needs=(("box", "This cab needs a locomotive with one long box"),), asks=("wide", "floor", "high", "end")),
)
