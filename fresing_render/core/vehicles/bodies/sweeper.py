"""The road sweeper (0883i, made again in 0894e): a fan and water room behind the cab and a hopper under one round shell; the hopper tips, its rear door opens upwards; a wide
brush across under the frame, a hose for leaves on the roof. What hangs at its sides – channel brush, suction mouth, the thick trunk – is ``sweep_gear``.
Sizes and links: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option, Thing
from ._special import SUB
from ._vessel import top_at, wide_at, with_levels, within, zones
from ._works import math, normals, np, rect, replace, rounded, turn

W, LOW, TOP, F, TIP = 1.16, .13, 2.04, 1.30, 52.0                                 # half its width, foot and roof, the room before the hopper


def outline(v, rs):
    """The shell's section: straight sides, a round shoulder, a roof with a little fall to both sides."""
    n = v.pick(12, 5, 3)
    half = [(W - .05, LOW), (W, LOW + .05), *[(W, z) for z in (.55, .95, 1.35)]]
    half += [(W - rs + rs * math.cos(t), TOP - .03 - rs + rs * math.sin(t)) for t in np.linspace(0, math.pi / 2, n)] + [(W * .4, TOP - .008), (0, TOP)]
    return np.array([(0, LOW), *half, *[(-y, z) for y, z in half[-2::-1]]], float)


def shape(v):
    g = SimpleNamespace(L=v.length, slope=v.style == "sloping", up=v.pose == "tipped")
    L = g.L
    P = [(LOW, L - .36), (.60, L - .04), (1.02, L - .06), (1.62, L - .52), (TOP - .06, L - .98), (TOP + .2, L - 1.40)] if g.slope else \
        [(LOW, L - .26), (.62, L - .03), (1.20, L - .03), (1.80, L - .10), (TOP - .06, L - .24), (TOP + .2, L - .42)]
    zz = np.linspace(LOW - .2, TOP + .2, 400)
    dd = np.interp(zz, [p[0] for p in P], [p[1] for p in P])
    k = 33
    dd = np.convolve(np.pad(dd, k // 2, mode="edge"), np.ones(k) / k, "valid")
    g.rear = lambda z: float(np.interp(z, zz, dd))                                   # how far back its rear stands at a height
    o = outline(v, .30 if g.slope else .17)
    g.o = with_levels(o, list(np.linspace(LOW + .08, TOP - .40, v.pick(14, 6, 3))))
    g.pivot = (L - .50, 0.0, SUB + .05)
    g.z0, g.z1 = LOW + .07, TOP - .10                                                 # the door's foot and head
    g.hinge = (g.rear(g.z1) + .02, 0.0, g.z1 + .02)
    g.far = 100.0
    g.now = 78.0 if g.up else 0.0
    return g


def shell(b, v, g, name, f0, f1, mat="body", o=None, node="body"):
    b.hull(name, mat, g.o if o is None else o, 0, 0, 0, node=node, field=[("", f0, f1)], bands=[(LOW - .01, .50)] if v.livery == "low" and mat == "body" else (), bead=False)


def rear_grid(b, g, z0, z1, rim=.0, proud=.0):
    """The rear's face between two heights as rows of points, ``rim`` inside the shell's edge, ``proud`` of it."""
    zs = np.linspace(z0, z1, max(3, round((z1 - z0) / (.10 if b.close else .28))))
    ts = np.linspace(-1, 1, 9 if b.close else 3)
    G = np.array([[(-g.rear(z), t * (wide_at(g.o, min(z, TOP - .012)) - rim), z) for t in ts] for z in zs])
    N = normals(G, np.array([-g.L - 5, 0, 1.2]))
    away = np.einsum("ijk,k->ij", N, [-1.0, 0, .3]) < 0
    N[away] *= -1
    return G + N * proud, N


def hopper(b, v, g):
    a = F + .010
    shell(b, v, g, "HOPPER", lambda z: a, g.rear)
    b.sheet("HOPPER FRONT", "body", [tuple(p) for p in g.o * .996], "front", a, a + .008)
    if g.up and b.near:
        shell(b, v, g, "HOPPER INSIDE", lambda z: a + .02, lambda z: g.rear(z) - .01, "stainless", (g.o - [0, 1.08]) * .985 + [0, 1.08])
        b.box("HOPPER SCREEN", "galv", (a + .05, g.rear(1.7) - .1), (-.95, .95), (1.62, 1.63), 0)
    for s in (1, -1):                                                                  # an inspection door high in the side, the round caps, handles
        n0, had = len(b.out), dict(b.doors)
        q = a + .62
        b.box("HATCH SHADOW", "black", (q - .33, q + .33), (W - .006, W + .0006), (.94, 1.46), 0)
        with b.move("side_hatch" + (".L" if s > 0 else ".R"), (q - .32, W + .006, 1.2), "z", -110.0, 0.0):
            b.sheet("HOPPER HATCH", "body", rounded(rect(q - .32, .95, q + .32, 1.45, 0), .05, 4 if b.close else 1), "side", W, W + .014, .004)
            for z in (1.05, 1.35):
                b.latch(q + .24, W + .014, z)
        for z in (1.06, 1.34) if b.near else ():
            b.pipe("HATCH HINGE", "steel", [(q - .33, W + .010, z - .04), (q - .33, W + .010, z + .04)], .011, 8)
        b.lathe("ROUND CAP", "black", [(0, .020), (.075, .020), (.095, .012), (.100, 0), (0, 0)], (min(g.L - .85, a + 1.55), W, .78), "y", 20)
        if b.near:
            b.box("HOPPER GUTTER", "body", (a + .02, g.rear(1.70) - .10), (W - .002, W + .018), (1.700, 1.712), 0)
            b.box("SPLASH RUBBER", "rubber", (a + .06, g.rear(LOW + .06) - .08), (W - .030, W - .018), (LOW - .12, LOW + .04), 0)
        if s < 0:
            b.flip(n0, had)
    G, N = rear_grid(b, g, g.z1 - .004, TOP - .006, .002)                             # over the door: the roof comes down to its hinge
    b.bent_plate("HOPPER LINTEL", G, .010, "body", away=(-g.L + 1.5, 0, 1.0), angle=40)
    rear_door(b, v, g)
    if v.hose == "yes":
        leaf_hose(b, v, g)


def rear_door(b, v, g):
    with b.move("rear_door", g.hinge, "y", g.far, g.now):
        G, N = rear_grid(b, g, g.z0, g.z1, .004, .010)
        b.bent_plate("REAR DOOR", G, .006, "body", away=(-g.L + 1.5, 0, 1.0), angle=40)
        for y in (.42, -.42):                                                         # two box ribs from the hinge to the foot, bars across
            Q = [(z, g.rear(z)) for z in np.linspace(g.z0 + .06, g.z1 - .02, 12 if b.close else 5)]
            b.sheet("DOOR RIB", "body", [*[(d + .008, z) for z, d in Q], *[(d + .055, z) for z, d in Q[::-1]]], "side", y - .035, y + .035, .004)
        for z in (.70, 1.24, 1.62) if b.near else ():
            w = wide_at(g.o, z) - .06
            b.beam("DOOR BAR", "body", (g.rear(z) + .026, -w, z), (g.rear(z) + .026, w, z), .060, .040, .008)
        for s in (1, -1):                                                              # a rubber lip at its foot, two claws that lock it
            b.box("DOOR CLAW", "steel", (g.rear(g.z0) + .010, g.rear(g.z0) + .050), tuple(sorted((s * .78, s * .86))), (g.z0 - .05, g.z0 + .10), .008)
        b.box("DOOR LIP", "rubber", (g.rear(g.z0) - .004, g.rear(g.z0) + .016), (-W + .10, W - .10), (g.z0 - .05, g.z0 + .03), 0)
        zb = .86
        d = max(g.rear(zb - .1), g.rear(zb + .1)) + .062
        b.box("BOARD PLATE", "alu", (d - .012, d), (-1.02, 1.02), (zb - .075, zb + .075), .003)
        b.stripes("front", (-1.015, -.02), (zb - .07, zb + .07), d, lean=-1, out=-1)
        b.stripes("front", (.02, 1.015), (zb - .07, zb + .07), d, lean=1, out=-1)
        if b.near:
            y, z = -.02, .50
            b.lathe("DRAIN", "steel", [(0, .06), (.05, .06), (.05, .02), (.075, .02), (.075, 0), (0, 0)], (g.rear(z) + .01, y, z), (-1, 0, 0), 14)
            for q in (.80, -.80):
                b.pipe("DOOR HANDLE", "black", [(g.rear(1.42) + .01, q - .09, 1.42), (g.rear(1.42) + .06, q - .09, 1.43), (g.rear(1.42) + .06, q + .09, 1.43), (g.rear(1.42) + .01, q + .09, 1.42)], .010, 8, bend=.03)
    for s in (1, -1):
        y0, y1 = sorted((s * .30, s * .54))
        b.box("DOOR HINGE", "body", (g.hinge[0] - .16, g.hinge[0] + .02), (y0, y1), (g.hinge[2] - .010, g.hinge[2] + .035), .006)
        b.pipe("HINGE PIN", "steel", [(g.hinge[0], y0 - .02, g.hinge[2] + .008), (g.hinge[0], y1 + .02, g.hinge[2] + .008)], .020, 10)
        if g.up:
            p = np.array([g.rear(.95) + .0, s * (W - .12), .95])
            c = np.array([-g.hinge[0], 0, g.hinge[2]])
            q = turn("y", g.now) @ (np.array([-p[0], p[1], p[2]]) - c) + c
            b.ram((g.rear(1.0) - .55, s * (W - .10), .92), (-q[0], q[1], q[2]), .026, .5, "black")


def leaf_hose(b, v, g):
    """Ø 200 out of the hopper's roof, on an arm that turns: over the slope and down behind the door, its steel mouth hooked up at the right."""
    d0, z, r = F + .55, TOP, .095
    e = g.rear(1.5) + .22
    b.lathe("HOSE FOOT", "body", [(0, -.06), (.17, -.06), (.17, .015), (.13, .02), (.13, .10), (0, .10)], (d0, 0, z), "z", 22)
    with b.move("leaf_hose", (d0, 0, z + .1), "z", 180.0, 90.0 if g.up else 0.0):
        far = max(e, g.L + .13)
        pts = [(d0, 0, z + .05), (d0 + .02, -.02, z + .15), (d0 + .30, -.10, z + .20), (.55 * d0 + .45 * g.rear(TOP - .1), -.24, z + .16), (g.rear(TOP - .06) + .02, -.50, z + .13), (g.rear(1.62) + .24, -.76, 1.70), (far + .02, -.88, 1.22), (far + .02, -.86, .82), (far, -.70, .52), (far - .02, -.34, .43)]
        b.ribbed("LEAF HOSE", pts, r)
        b.lathe("HOSE MOUTH", "steel", [(0, -.02), (r * 1.04, -.02), (r * 1.10, 0), (r * 1.04, .02), (r * 1.04, .34), (r * 1.16, .36), (r * 1.16, .38), (0, .38)], (far - .02, -.33, .43), (.0, 1, -.06), 20)
        if b.near:
            for q in (-.05, .22):
                b.pipe("MOUTH HANDLE", "black", [(far + .07, -.28 + q, .46), (far + .15, -.28 + q, .50), (far + .15, -.28 + q + .10, .50), (far + .07, -.28 + q + .10, .46)], .011, 8, bend=.03)
            for k in (3, 4):
                d, y, zz = pts[k]
                b.lathe("HOSE BAND", "steel", [(r + .001, -.025), (r + .010, -.025), (r + .010, .025), (r + .001, .025)], (d, y, zz), (-1, -.25, -.12), 18)
                b.beam("HOSE ARM", "galv", (d - .02, y, zz - r - .01), (d - .02, y, top_at(g.o, y) - .01 if k == 3 else TOP - .06), .05, .03, .004) if k == 3 else None
        a = (d0 + .08, .17, z + .10)
        b.pipe("HOSE BEAM", "galv", [a, (d0 + .30, .10, z + .30), (g.rear(TOP - .1) + .05, -.32, z + .29), (g.rear(1.62) + .28, -.70, 1.88)], .024, 10, bend=.2)
        if b.near:
            b.pipe("HOSE STRAP", "black", [(g.rear(TOP - .06) + .02, -.46, z + .29), (g.rear(TOP - .06) + .02, -.50, z + .02)], .008, 5)


def room(b, v, g):
    """Behind the cab: water in a tank up in the shell, the fan and its hydraulics behind a louvred door on the left, the lance and its reel on the right."""
    lo, hi, a, e = .56, 1.42, .16, F - .13
    op = v.doors == "open"
    if op:                                                                           # the sides get real openings
        b.hull("FRONT ROOM", "body", g.o, 0, 0, 0, field=[("", lambda z: .03, lambda z: F)], bands=[(LOW - .01, .50), (lo - .03, hi + .03)], bead=False)
        keep = []
        for p in b.out:
            if p.name == "FRONT ROOM STRIPE":
                k = p.V[p.T].mean(1)[:, 2] < .505
                p = replace(p, name="FRONT ROOM STRIPE" if v.livery == "low" else "FRONT ROOM", T=p.T[k])
            keep.append(p)
        b.out = keep
        b.sheet("FRONT ROOM", "body", [(.03, lo - .03), (F, lo - .03), (F, hi + .03), (.03, hi + .03)], "side", W - .010, W, holes=[rounded(rect(a + .02, lo + .02, e - .02, hi - .02, 0), .05, 4)], both=True)
        b.box("ROOM BACK", "interior", (.06, F - .02), (.40, .41), (lo - .06, hi + .06), 0, both=True)
        b.box("ROOM FLOOR", "dark", (.06, F - .02), (.40, W - .02), (lo - .06, lo - .04), 0, both=True)
    else:
        shell(b, v, g, "FRONT ROOM", lambda z: .03, lambda z: F)
    for d, w in ((.03, .008), (F - .008, .008)):
        b.sheet("FRONT ROOM END", "body", [tuple(p) for p in g.o * .996], "front", d, d + w)
    for s in (1, -1):
        n0, had = len(b.out), dict(b.doors)
        name = "fan_door.L" if s > 0 else "reel_door.R"
        if op and s > 0:                                                                 # the fan in its snail, the engine that drives it, filters
            b.lathe("FAN CASE", "castiron", [(0, -.18), (.34, -.18), (.36, -.16), (.36, .02), (.34, .04), (.17, .05), (.15, .12), (0, .12)], (.56, .86, lo + .42), "y", 26)
            b.box("FAN NECK", "castiron", (.24, .52), (.68, .90), (lo + .60, hi), .02)
            b.box("ENGINE", "castiron", (.86, e + .02), (.62, .96), (lo + .06, lo + .50), .03)
            for q in np.linspace(lo + .12, lo + .44, 6):
                b.box("ENGINE FIN", "castiron", (.87, e + .01), (.96, .985), (q, q + .012), 0)
            b.lathe("FILTER", "mark_blue", [(0, 0), (.05, 0), (.05, .16), (.04, .18), (0, .18)], (.94, 1.02, lo - .02), "z", 14)
            b.lathe("AIR FILTER", "black", [(0, -.16), (.10, -.16), (.11, -.14), (.11, .14), (.10, .16), (0, .16)], (.98, .86, hi - .16), "x", 18)
            for q in (.0, .05):
                b.hose([(.30 + q, .98, lo), (.32 + q, 1.06, lo + .12), (.62 + q, 1.04, lo + .24), (.90 + q, 1.0, lo + .20)], .013, "rubber", 6)
        elif op:
            b.hose_drum((.62, .92, lo + .44), .27, .26, .024, .88, "y", "mark_blue", "galv", "lance_reel")
            b.pipe("LANCE", "stainless", [(.24, 1.07, lo + .06), (1.10, 1.07, lo + .08)], .011, 8)
            b.box("WATER PUMP", "mark_blue", (.94, 1.14), (.70, 1.0), (lo + .16, lo + .40), .03)
        with b.move(name, (a, W + .006, .8), "z", -110.0, -100.0 if op else 0.0):
            b.sheet("ROOM DOOR", "body", rounded(rect(a, lo, e, hi, 0), .06, 4 if b.close else 1), "side", W + .001, W + .016, .004)
            for z in (lo + .16, hi - .16):
                b.latch(e - .10, W + .016, z)
            for z in np.arange(lo + .14, hi - .16, .062) if b.near and s > 0 else ():
                b.quad("LOUVRE", "black", [(a + .16, W + .017, z), (e - .24, W + .017, z), (e - .24, W + .017, z + .030), (a + .16, W + .017, z + .030)], .001)
                b.quad("LOUVRE", "body", [(a + .15, W + .034, z + .004), (e - .23, W + .034, z + .004), (e - .23, W + .015, z + .040), (a + .15, W + .015, z + .040)], .002) if b.close else None
        if b.near:
            for z in (lo + .14, hi - .14):
                b.pipe("ROOM HINGE", "steel", [(a - .010, W + .010, z - .045), (a - .010, W + .010, z + .045)], .011, 8)
            b.box("STEP", "galv", (.46, .90), (W - .10, W + .03), (LOW - .10, LOW - .085), .004)
            for d in (.48, .88):
                b.box("STEP", "galv", (d - .004, d + .004), (W - .06, W + .02), (LOW - .10, LOW + .02), 0)
        if s < 0:
            b.flip(n0, had)
    # the roof: two slanting grilles the fan blows out of, the water tank's cap and level tube
    if b.near:
        for s in (1, -1):
            for k in range(5):
                d, y = .34 + .15 * k, s * .55
                b.quad("ROOF GRILLE", "black", [(d, y + .20, TOP + .002), (d + .07, y + .20, TOP + .002), (d + .15, y - .20, TOP + .010), (d + .08, y - .20, TOP + .010)], .02)
        b.lathe("WATER CAP", "mark_blue", [(0, .05), (.07, .05), (.08, .04), (.08, -.01), (0, -.01)], (.20, .0, TOP), "z", 18)
        b.pipe("LEVEL TUBE", "clear", [(F - .07, W + .02, .50), (F - .07, W + .02, 1.62)], .012, 8)
        for z in (.50, 1.62):
            b.pipe("LEVEL ELBOW", "brass", [(F - .07, W - .01, z), (F - .07, W + .022, z)], .015, 8)
        b.camlock((F - .20, -W + .018, .22), (0, -1, 0), .036, "mark_blue", "alu")


def under(b, v, g):
    down = v.pose == "sweeping"
    q = -v.frame_z + (.0 if down else .17)
    dw = 1.22
    with b.move("wide_brush", (dw - .35, 0, -.10), "y", 12.0, 0.0):
        b.roll_brush((dw + .11, -.44, q + .205), (dw - .06, .44, q + .205), .205, .085, ("black", "mark_blue"))
        for p in ((dw + .115, -.47), (dw - .065, .47)):
            b.beam("ROLL ARM", "body", (p[0], p[1], q + .205), (dw - .42, p[1] * .82, -.14), .05, .07, .006)
        b.lathe("ROLL MOTOR", "black", [(0, 0), (.07, 0), (.07, .12), (0, .12)], (dw - .07, .49, q + .205), "y", 14)
        b.sheet("ROLL HOOD", "body", [(dw + .02 + .25 * math.cos(t), q + .21 + .25 * math.sin(t)) for t in np.linspace(.3, 2.6, 8)] + [(dw + .02 + .235 * math.cos(t), q + .21 + .235 * math.sin(t)) for t in np.linspace(2.6, .3, 8)], "side", -.40, .40) if b.near else None


def rear(b, v, g):
    L = g.L
    b.box("REAR BEAM", "chassis", (L - .50, L - .40), (-1.12, 1.12), (-.06, .02), .010)
    b.end_lamps(L - .399, 1.03, -.03)
    b.tape_rear(L - .398, .42, .98, -.03, .05)
    b.sheet("HINGE PLATE", "chassis", [(g.pivot[0] - .20, -.16), (g.pivot[0] + .10, -.16), (g.pivot[0] + .07, g.pivot[2] + .05), (g.pivot[0] - .07, g.pivot[2] + .05)], "side", .50, .52, both=True)
    b.pipe("TIP SHAFT", "steel", [(g.pivot[0], -.56, g.pivot[2]), (g.pivot[0], .56, g.pivot[2])], .032, 12)


def make_sweeper(b, v):
    g = shape(v)
    b.keep = ("REAR DOOR", "DOOR RIB", "LEAF HOSE", "HOPPER", "ROLL BRUSH", "HOPPER HATCH", "ROOM DOOR", "BOARD PLATE", "WARNING BOARD") if b.near else ()
    b.subframe(.05, g.L - .42)
    room(b, v, g)
    with b.move("hopper", g.pivot, "y", -TIP, -TIP if g.up else 0.0):
        hopper(b, v, g)
        z = TOP - .10
        b.lathe("BEACON FOOT", "black", [(0, 0), (.05, 0), (.05, .02), (0, .02)], (g.rear(z) - .22, .66, top_at(g.o, .66) - .004), "z", 12, both=True)
        b.beacon(g.rear(z) - .22, .66, top_at(g.o, .66) + .012, "rear_beacon", both=True)
        if v.used != "new":
            dust(b, v, g)
    c = np.array([-g.pivot[0], 0, g.pivot[2]])
    q = turn("y", -TIP if g.up else 0) @ (np.array([-(F + .30), 0, LOW + .02]) - c) + c
    b.ram_stages((F + .95, 0, -.12), (-q[0], 0, q[2]), g.up, (.075, .058))
    under(b, v, g)
    rear(b, v, g)
    b.side_markers(W + .003, .24, .35, g.L - .75) if not g.up else b.side_markers(W + .003, .24, .35, F - .1)
    b.work_lamp(.70, W - .04, LOW - .06, "gear_work", (-.1, .5, -1), both=True)
    if not g.up:
        b.boxes = [((g.rear(1.0) - F, 2.3, TOP - LOW), (-(F + g.rear(1.0)) / 2, 0, (TOP + LOW) / 2)), ((F, 2.3, TOP - LOW), (-F / 2, 0, (TOP + LOW) / 2))]
        b.logo = [(s, -(F + 1.0 + g.rear(1.5)) / 2, 1.24, g.rear(1.5) - F - 1.15, .55, W + .002) for s in (1, -1)]
    front = 5 if v.livery == "front" else 4
    return zones(b.done(1), [("HOPPER STRIPE", 5), ("FRONT ROOM STRIPE", 5), ("FRONT ROOM", front), ("ROOM DOOR", front), ("LOUVRE", front), ("HOPPER", 4), ("REAR DOOR", 4), ("DOOR RIB", 6), ("DOOR BAR", 6), ("", 6)])


def dust(b, v, g):
    """What the brushes throw up: a grey film low on the sides, wet runs under the door."""
    much = .16 if v.used == "worked" else .34
    for s in (1, -1):
        G = np.array([[(-d, s * W, z) for d in np.linspace(F + .03, g.rear(.6) - .06, 17)] for z in np.linspace(.66, LOW + .05, 7)])
        b.crust(G, np.full(G.shape, [0, s, 0], float), much, .0012, 4 + s, .045, lambda u, w: u ** 1.4, "dried", node="hopper", name="ROAD DUST", run=2.0)


def letters(v):
    g = shape(v)
    if g.up:
        return []
    return [["side", -(g.rear(1.5) - .08), -(F + 1.02), .92, 1.42, .003]]


def high(v):
    return TOP + (.36 if v.hose == "yes" else .23)


# --------------------------------------------------------------------------------------------- what hangs at its side
@within
def sweep_gear(b, v):
    down = v.pose == "down"
    g = -v.frame_z + (.0 if down else .17)
    yb, db, dn = .90 + (.30 if down else 0.0), .38, .84
    with b.move("channel_brush", (db + .20, .50, -.18), "x", 25.0, 0.0):
        lean = turn("x", -5.0 if down else 0.0)
        with b.set_at((db, yb, g), lean):
            b.disc_brush((0, 0, 0), .20, .355, .20)
            b.lathe("BRUSH PLATE", "body", [(0, .20), (.215, .20), (.215, .222), (.09, .235), (.075, .27), (0, .27)], (0, 0, 0), "z", 20)
            b.lathe("BRUSH MOTOR", "black", [(0, .27), (.062, .27), (.062, .38), (.045, .40), (0, .40)], (0, 0, 0), "z", 12)
        b.beam("BRUSH ARM", "body", (db + .20, .50, -.18), (db + .02, yb - .06, g + .36), .06, .08, .008)
        b.ram((db + .32, .50, -.10), (db + .10, yb - .20, g + .47), .022, .5, "black")
        b.sheet("BRUSH GUARD", "rubber", [(db - .36, g + .28), (db + .10, g + .28), (db + .10, g + .30), (db - .36, g + .30)], "side", yb - .30, yb - .05) if b.close else None
        for w in (.0, .03) if b.near else ():
            b.hose([(db + w, yb, g + .40), (db + .14 + w, yb - .10, g + .62), (db + .28, .58, -.22), (db + .36, .50, -.04)], .009, "rubber", 6)
        if b.close:
            b.pipe("SPRAY PIPE", "brass", [(db - .20, yb - .16, g + .36), (db - .33, yb - .02, g + .34), (db - .35, yb + .10, g + .28)], .008, 6)
            b.lathe("SPRAY HEAD", "brass", [(0, 0), (.014, 0), (.018, .03), (0, .035)], (db - .35, yb + .10, g + .25), "z", 8)
    # the mouth: a box as wide as a shoe box is long, open below, on its own wheels, chains to lift it
    w0, w1 = .56, 1.24
    b.sheet("SUCTION MOUTH", "body", rounded([(dn - .20, g + .05), (dn + .17, g + .05), (dn + .15, g + .15), (dn + .06, g + .30), (dn - .08, g + .30), (dn - .19, g + .13)], .02, 2), "side", w0, w1, .006)
    b.box("MOUTH RIM", "steel", (dn - .21, dn + .18), (w0 - .012, w1 + .012), (g + .030, g + .055), 0)
    b.box("MOUTH FLAP", "rubber", (dn - .235, dn - .222), (w0 + .02, w1 - .02), (g + .015, g + .20), 0)
    for q in (w0 - .06, w1 + .06):
        b.lathe("MOUTH WHEEL", "rubber", [(.045, -.028), (.098, -.028), (.105, -.018), (.105, .018), (.098, .028), (.045, .028)], (dn + .05, q, g + .105), "y", 18)
        b.lathe("MOUTH HUB", "steel", [(0, -.024), (.050, -.024), (.050, .024), (0, .024)], (dn + .05, q, g + .105), "y", 12)
    b.lathe("TRUNK COLLAR", "steel", [(.10, 0), (.137, 0), (.137, .06), (.10, .06)], (dn, .90, g + .30), "z", 20)
    # the trunk goes up to an opening in the hopper's floor; a rubber lip closes it, so the hopper can tip away from it
    b.ribbed("SUCTION TRUNK", [(dn, .90, g + .33), (dn, .905, g + .50), (dn + .01, .925, -.12), (dn + .01, .93, .06)], .125, pitch=.055, n=16)
    b.lathe("TRUNK RING", "steel", [(.118, .02), (.150, .02), (.150, .05), (.118, .05)], (dn + .01, .93, 0), "z", 20)
    b.lathe("TRUNK LIP", "rubber", [(.112, .05), (.158, .05), (.150, .10), (.112, .10)], (dn + .01, .93, 0), "z", 20)
    b.beam("TRUNK BRACKET", "black", (dn + .01, .80, .0), (dn + .01, .45, .0), .06, .05, .004)
    if b.near:
        for q in (.62, 1.16):
            b.pipe("LIFT CHAIN", "steel", [(dn - .10, q, g + .28), (dn - .16, q - .06, -.02)], .009, 5)
        b.beam("DRAW BAR", "body", (dn - .16, .66, g + .14), (dn - .58, .52, -.24), .035, .05, .004)
    b.boxes = [((1.0, .7, .5), (-.55, .9, g + .3))]
    return b.done()


def usual(own):
    """Its brushes go down with it."""
    gear = ["sweep_gear", {"pose": "down"}] if own.get("pose") == "sweeping" else "sweep_gear"
    return {"rear": ("lamps", "underrun"), "left": (gear,), "right": (gear,)}


def _ready(key, label, cab, body, second, works, livery, **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, "vessel": body, "second": second, "works": works, **more}, {"livery": livery})


READY = (
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 9010", "RAL 2011", "plain", frame="RAL 7021"),
    _ready("white", "All white", "RAL 9016", "RAL 9016", "RAL 5015", "RAL 9016", "plain", frame="RAL 7021"),
    _ready("white_green", "White, green foot", "RAL 9016", "RAL 9016", "RAL 6018", "RAL 6018", "low", frame="RAL 7021"),
    _ready("blue", "Blue", "RAL 5015", "RAL 5015", "RAL 9016", "RAL 5015", "plain", frame="RAL 7043"),
    _ready("yellow_grey", "Yellow, grey behind the cab", "RAL 1023", "RAL 1023", "RAL 7037", "RAL 1023", "front", frame="RAL 7021"),
    _ready("white_blue", "White cab, blue foot", "RAL 9016", "RAL 9016", "RAL 5010", "RAL 5010", "low", frame="RAL 7016"),
)

O = Option
MODULES = (
    Body("sweeper", "Road sweeper", within(make_sweeper), weight=1, version=2, length=(4.2, 6.0, .05, 5.2), high=high, width=lambda v: 2.45, asks=("bed", "frame_z"), letters=letters, ready=READY,
         usual=usual, gives=("closed", "sweeps"), least=lambda v: 4.0, standing=lambda v: v.pose == "tipped",
         painted={"vessel": "Hopper", "second": "Foot or front", "works": "Frames and brushes"},
         fields=(Field("style", "Hopper", (O("sloping", "Round, sloping rear", 6), O("upright", "Square, upright rear", 4))),
                 Field("hose", "Hose for leaves on the roof", (O("yes", "Yes", 6), O("no", "No", 4))),
                 Field("livery", "Paint", (O("plain", "One colour", 6), O("low", "Its foot in the second colour", 4), O("front", "Behind the cab in the second colour", 2))),
                 Field("pose", "Stands", (O("road", "On the road", 9), O("sweeping", "Sweeping", 0), O("tipped", "Hopper tipped", 0))),
                 Field("doors", "Doors", (O("shut", "Shut", 9), O("open", "Open", 0))),
                 Field("used", "Dust", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
         mass=lambda v: 2.6 + .5 * v.bed),
    Thing("sweep_gear", "Brush and suction mouth", sweep_gear, weight=0, where="side", asks=("frame_z",), room=lambda v: 1.15, mass=.2, needs=(("sweeps", "Brush and mouth belong to a road sweeper"),),
          fields=(Field("pose", "Stands", (O("up", "Lifted", 9), O("down", "On the road, sweeping", 0))),)),
)
