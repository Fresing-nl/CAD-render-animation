"""Excavators' tools for foundations and under water (task 0908e): a vibrating pile driver that grips at the side, one that hangs, a dredge pump. Drills:
``drills.py``. How each is built: ``_dig.py``; sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from ._dig import (BOTH, FRONT, SIDE, T, TOP, TURN, Bench, Field, Move, Node, Number, Option, Ram, Rig, bent, boxed, by, cheeks, dig_scale, fed, frame, front, hanger, hanging, math, mid, motor, np, nut, pieces, pinned, plain, plate,  # noqa: F401
                   plus, put, rbox, revolve, ring, rounded, sheet, spin, tube, turner, turning)
from .forest import arc, claw


def piler(v):
    """(its scale: 1 = 2.62 m high, the pins' scale)"""
    return by(v, (15, .78), (20, .92), (33, 1.0), (50, 1.10)), dig_scale(v)


def d_pilehead(v):
    """Under the ring: a yoke with the pin the driver leans on; 0 = the ring's middle, the pin ``u`` on."""
    b, (g, s, u) = Bench(v), v.sizes
    b.add(revolve("TURN RING", "castiron", [(0, 0), (.27 * g, 0), (.27 * g, .045 * g), (0, .045 * g)], v.pick(40, 22, 8), "x"), rbox("YOKE PLATE", "body", (.05 * g, .52 * g, .46 * g), (.065 * g, 0, 0), .01 * g, 1))
    o = rounded([(.06 * g, -.20 * g), (u, -.11 * g), (u + .10 * g, 0), (u, .11 * g), (.06 * g, .20 * g)], [.01 * g, .10 * g, .10 * g, .10 * g, .01 * g], v.pick(6, 3, 1))
    b.add(*(plate("YOKE", "body", o, SIDE, *sorted((q * .19 * g, q * .235 * g)), .004 if v.near else 0) for q in BOTH), pinned(v, "YOKE PIN", (u, 0, 0), .27 * g, .05 * g))
    b.add(*(plate("CYLINDER EAR", "body", rounded([(.06 * g, -.20 * g), (.10 * g, -.41 * g), (.18 * g, -.41 * g), (.20 * g, -.20 * g)], .03 * g, 3), SIDE, y * g - .012 * g, y * g + .012 * g, 0) for y in (-.05, .05)), tube("CYLINDER PIN", "castiron", [(.14 * g, -.08 * g, -.36 * g), (.14 * g, .08 * g, -.36 * g)], .028 * g, v.pick(14, 9, 5)))
    b.boxes.append(((.15 * g, .5 * g, .45 * g), (.08 * g, 0, 0)))
    return b.done()


def d_pileframe(v):
    """The housing that hangs still, 0 = the yoke's pin: two cheeks in a C, closed at the back (-z), its rubber blocks and hoses."""
    b, (g,) = Bench(v), v.sizes
    H = 2.05 * g
    o = rounded([(-.10 * g, -.10 * g), (-.10 * g, .10 * g), (.16 * g, .13 * g), (1.76 * g, .13 * g), (H - .10 * g, .08 * g), (H - .10 * g, -.20 * g), (1.76 * g, -.40 * g), (.30 * g, -.40 * g)], .06 * g, v.pick(5, 3, 1))
    cheeks(b, "DRIVER CHEEK", "body", o, .340 * g, .035 * g, .004)
    b.add(rbox("DRIVER BACK", "body", (1.42 * g, .62 * g, .03 * g), (1.03 * g, 0, -.375 * g), .006 * g, 1), *(rbox("DRIVER BRIDGE", "body", (.05 * g, .62 * g, d * g), (x * g, 0, z * g), .008 * g, 1) for x, z, d in ((.20, -.06, .58), (1.80, -.12, .40))))
    b.add(*(tube("YOKE BOSS", "castiron", [(0, q * .240 * g, 0), (0, q * .305 * g, 0)], .10 * g, v.pick(24, 14, 6)) for q in BOTH))
    b.add(*(rbox("RUBBER BLOCK", "rubber", (.14 * g, .060 * g, .14 * g), (x * g, q * .275 * g, z * g), .010 * g, 1) for q in BOTH for x in (.46, .82, 1.18, 1.54) for z in (-.24, .02)))
    b.add(*(plate("CYLINDER EAR", "body", rounded([(.56 * g, -.38 * g), (.58 * g, -.57 * g), (.66 * g, -.57 * g), (.72 * g, -.38 * g)], .03 * g, 3), SIDE, y * g - .012 * g, y * g + .012 * g, 0) for y in (-.05, .05)), tube("CYLINDER PIN", "castiron", [(.62 * g, -.08 * g, -.53 * g), (.62 * g, .08 * g, -.53 * g)], .028 * g, v.pick(14, 9, 5)))
    if v.near:
        b.add(*(nut((x * g, q * .340 * g - (.012 * g if q < 0 else 0), z * g), .020 * g, "y") for q in BOTH for x in (.46, .82, 1.18, 1.54) for z in (-.24, .02)))
        b.add(*(tube("DRIVER HOSE", "black", [(.06 * g, (.05 + .05 * k) * q * g, -.12 * g), (.12 * g, (.10 + .05 * k) * q * g, -.42 * g), (.30 * g, (.16 + .05 * k) * q * g, -.47 * g), (.50 * g, (.16 + .05 * k) * q * g, -.40 * g)], .017 * g, v.pick(8, 6, 4), spline=v.pick(5, 3, 0)) for q in BOTH for k in (0, 1)))
    b.boxes += [((1.8 * g, .62 * g, .3 * g), (.95 * g, 0, -.2 * g))]
    return b.done()


def d_pileblock(v):
    """The block that shakes, between the cheeks on its rubber: the gear case, two motors, the arms at the side that hold a pile and the jaw below. 0 = the yoke's pin."""
    b, (g,) = Bench(v), v.sizes
    b.add(rbox("VIBRATING BLOCK", "castiron", (1.26 * g, .44 * g, .44 * g), (1.0 * g, 0, -.11 * g), .03 * g, 2), rbox("JAW POST", "castiron", (.62 * g, .30 * g, .26 * g), (1.86 * g, 0, -.03 * g), .02 * g, 2))
    for x in (.62, 1.38):
        b.add(tube("GEAR COVER", "castiron", [(x * g, 0, .10 * g), (x * g, 0, .145 * g)], .15 * g, v.pick(30, 18, 7)))
        if v.near:
            b.add(*(nut((x * g + .125 * g * math.cos(a), .125 * g * math.sin(a), .145 * g), .013 * g, "z") for a in np.radians(range(0, 360, 60))))
    for x in (.40, 1.62):                                             # the brackets of its side arms
        b.add(rbox("SIDE BRACKET", "castiron", (.17 * g, .20 * g, .14 * g), (x * g, 0, .17 * g), .015 * g, 1), *(rbox("ARM LUG", "castiron", (.022 * g, .20 * g, .12 * g), ((x + e * .098) * g, q * .125 * g, .165 * g), .008 * g, 1) for e in BOTH for q in BOTH), rbox("SIDE PAD", "steel", (.15 * g, .19 * g, .030 * g), (x * g, 0, .255 * g), .004, 1), *(tube("ARM PIN", "steel", [((x - .11) * g, q * .165 * g, .19 * g), ((x + .11) * g, q * .165 * g, .19 * g)], .030 * g, v.pick(14, 9, 5)) for q in BOTH))
    # the jaw below: a fork whose left side stands still
    H = 2.17
    b.add(plate("FIXED JAW", "castiron", rounded([(-.03 * g, 0), (-.19 * g, 0), (-.19 * g, .12 * g), (-.14 * g, .32 * g), (-.03 * g, .32 * g)], .03 * g, v.pick(4, 2, 1)), JAWP, -.13 * g, .13 * g, .004 if v.near else 0).moved(t=(H * g, 0, -.03 * g)))
    b.add(plate("JAW HOUSING", "castiron", rounded([(.10 * g, 0), (.27 * g, 0), (.27 * g, .24 * g), (.10 * g, .24 * g)], .03 * g, v.pick(4, 2, 1)), JAWP, -.13 * g, .13 * g, .004 if v.near else 0).moved(t=(H * g, 0, -.03 * g)), rbox("JAW FACE", "steel", (.13 * g, .02 * g, .22 * g), ((H + .23) * g, -.025 * g, -.03 * g), .003, 1))
    b.boxes += [((1.2 * g, .42 * g, .42 * g), (1.0 * g, 0, -.11 * g)), ((.3 * g, .3 * g, .2 * g), (2.2 * g, 0, -.03 * g))]
    return b.done()


JAWP = np.array([[0, 1.0, 0], [1.0, 0, 0], [0, 0, 1.0]])                # an outline (y, u) drawn thick along z


def d_piston(v):
    """The jaw below that pushes, 0 = where it comes out of its housing (y = its face, closed)."""
    b, (g,) = Bench(v), v.sizes
    b.add(tube("JAW PISTON", "chrome", [(0, .02 * g, 0), (0, .20 * g, 0)], .070 * g, v.pick(26, 16, 6)), rbox("MOVING JAW", "steel", (.13 * g, .03 * g, .22 * g), (0, .012 * g, 0), .003, 1))
    return b.done()


def d_sidearm(v):
    """The left arm that closes round a pile, 0 = its pin (along x)."""
    b, (g,) = Bench(v), v.sizes
    n = v.pick(12, 7, 4)
    P = np.concatenate([[(.0, -.01 * g), (.05 * g, .05 * g)], arc((-.165 * g, .16 * g), .245 * g, -8, 78, n)])
    o = claw(P, np.concatenate([[.045 * g, .05 * g], np.linspace(.045, .020, n) * g]))
    b.add(plate("SIDE ARM", "castiron", o, FRONT, -.075 * g, .075 * g, .005 * g if v.near else 0), tube("ARM BOSS", "castiron", [(-.082 * g, 0, 0), (.082 * g, 0, 0)], .052 * g, v.pick(18, 10, 5)))
    if v.near:
        b.add(rbox("ARM PAD", "steel", (.13 * g, .10 * g, .02 * g), (0, P[-1][0] + .02 * g, P[-1][1] - .025 * g), .003, 1))
    return b.done()


def d_sheetpile(v):
    """A sheet pile (a U of steel with its locks), its top's middle at 0, along x."""
    b, (W, h, L) = Bench(v), v.sizes
    t = .012
    P = [(-W / 2, 0), (-W * .33, 0), (-W * .20, h), (W * .20, h), (W * .33, 0), (W / 2, 0)]
    b.add(plate("SHEET PILE", "steel", sheet(P, t), FRONT, 0, L, 0), *(tube("PILE LOCK", "steel", [(0, q * (W / 2 + .008), .006), (L, q * (W / 2 + .008), .006)], .016, v.pick(8, 6, 4)) for q in BOTH))
    return b.done()


LEAN = Move("lean_over", "Driver leaned", -30.0, 30.0)
ARMS = Move("open", "Side arms opened", 0.0, 65.0, "°", 1.0, 0.0)
JAW = Move("jaw", "Lower jaw opened", 0.0, .06, "m", .005, 0.0)


def r_piler(v, base, at):
    g, s = piler(v)
    P, x = turner(s, base, at, .25)
    C = plus(at, x, 0, mid(s))
    u = .26 * g
    Y = plus(C, u)
    N = [Node("pile_ring", "Pile driver, turning", base, C, "x", lambda p, _a: p["turn"]), Node("pile_lean", "Pile driver, leaning", "pile_ring", Y, "y", lambda p, _a: p["lean_over"])]
    Q = [P, put("piling", "pilehead", (g, s, u), "pile_ring", C), put("piling", "pileframe", (g,), "pile_lean", Y), put("piling", "pileblock", (g,), "pile_lean", Y)]
    for i, dx in ((1, .40), (2, 1.62)):
        for q, side in ((1, "left"), (-1, "right")):
            A = plus(Y, dx * g, q * .165 * g, .19 * g)
            N.append(Node(f"side_{i}_{side}", f"Side arm {i}, {side}", "pile_lean", A, "x", lambda p, _a, q=q: -q * p["open"]))
            Q.append(put("piling", "sidearm", (g,), f"side_{i}_{side}", A, q))
    J = plus(Y, 2.40 * g, 0, -.03 * g)
    N.append(Node("pile_jaw", "Lower jaw", "pile_lean", J, "slide", lambda p, _a: p["jaw"], (0.0, 1.0, 0.0)))
    Q.append(put("piling", "piston", (g,), "pile_jaw", J))
    if v.holds == "pile":
        Q.append(put("piling", "sheetpile", (.60, .20, 6.0), "pile_lean", plus(Y, 2.30 * g, -.006, -.03 * g)))
    return Rig([TURN, LEAN, ARMS, JAW], N, Q, [Ram("pile_lean", "Cylinder that leans the driver", ("pile_ring", plus(C, .14 * g, 0, -.36 * g)), ("pile_lean", plus(Y, .62 * g, 0, -.53 * g)), .042 * g)])


# --------------------------------------------------------------------------------------------- the one that hangs
def hung(v):
    return by(v, (3, .45), (8, .62), (20, .90), (40, 1.10)), dig_scale(v)


def d_bridle(v):
    """The bow that hangs still, 0 = under the rotator; the block sits in it on rubber."""
    b, (g,) = Bench(v), v.sizes
    b.add(rbox("BRIDLE TOP", "body", (.40 * g, 1.10 * g, .09 * g), (0, 0, -.045 * g), .015 * g, 2), *(rbox("BRIDLE SIDE", "body", (.40 * g, .045 * g, .78 * g), (0, q * .528 * g, -.46 * g), .010 * g, 1) for q in BOTH))
    b.add(*(rbox("RUBBER BLOCK", "rubber", (.11 * g, .085 * g, .15 * g), (x * g, q * .463 * g, z * g), .008 * g, 1) for q in BOTH for x in (-.12, .12) for z in (-.38, -.64)))
    if v.near:
        b.add(*(plate("BRIDLE GUSSET", "body", [(q * .505 * g, -.09 * g), (q * .30 * g, -.09 * g), (q * .505 * g, -.26 * g)][::q], FRONT, x * g - .010 * g, x * g + .010 * g, 0) for q in BOTH for x in (-.17, .17)), *(nut((x * g, q * .550 * g - (.012 * g if q < 0 else 0), z * g), .016 * g, "y") for q in BOTH for x in (-.12, .12) for z in (-.38, -.64)))
    b.boxes.append(((.4 * g, 1.1 * g, .09 * g), (0, 0, -.045 * g)))
    return b.done()


def d_hungblock(v):
    """The block that shakes and the clamp under it, 0 = under the rotator."""
    b, (g,) = Bench(v), v.sizes
    b.add(rbox("VIBRATING BLOCK", "castiron", (.38 * g, .84 * g, .56 * g), (0, 0, -.52 * g), .03 * g, 2), rbox("CLAMP PLATE", "castiron", (.36 * g, .52 * g, .07 * g), (0, 0, -.835 * g), .01 * g, 1))
    b.add(*(tube("GEAR COVER", "castiron", [(.19 * g, y * g, -.52 * g), (.22 * g, y * g, -.52 * g)], .15 * g, v.pick(30, 18, 7)) for y in (-.20, .20)))
    motor(b, (-.19 * g, .20 * g, -.52 * g), .085 * g, .20 * g, "x", -1)
    b.add(rbox("FIXED JAW", "castiron", (.24 * g, .15 * g, .36 * g), (0, -.095 * g, -1.03 * g), .02 * g, 1), rbox("JAW HOUSING", "castiron", (.24 * g, .24 * g, .22 * g), (0, .24 * g, -.97 * g), .03 * g, 2), rbox("JAW FACE", "steel", (.20 * g, .02 * g, .14 * g), (0, -.012 * g, -1.12 * g), .003, 1))
    if v.near:
        b.add(*(nut((.22 * g, (y + .125 * math.cos(a)) * g, (-.52 + .125 * math.sin(a)) * g), .012 * g) for y in (-.20, .20) for a in np.radians(range(0, 360, 60))), rbox("BLOCK PLATE", "alu", (.003, .16 * g, .10 * g), (.1915 * g, 0, -.30 * g), 0, 0))
    b.boxes.append(((.36 * g, .8 * g, .56 * g), (0, 0, -.52 * g)))
    return b.done()


def r_hung(v, base, at):
    g, s0 = hung(v)
    s, H, N, Q = hanger(v, base, at, .20 * s0)
    R0 = plus(H, 0, 0, -.40 * s)
    J = plus(R0, 0, .012 * g, -1.02 * g)
    N.append(Node("pile_jaw", "Clamp's jaw", "tool_ring", J, "slide", lambda p, _a: p["jaw"], (0.0, 1.0, 0.0)))
    Q += [put("digger_tools", "rotator", (s, .18 * s), "tool_ring", R0), put("piling", "bridle", (g,), "tool_ring", R0), put("piling", "hungblock", (g,), "tool_ring", R0), put("piling", "hungjaw", (g,), "pile_jaw", J)]
    if v.holds == "pile":
        Q.append(put("piling", "hungpile", (.60, .20, 5.0), "tool_ring", plus(R0, 0, .004, -.90 * g)))
    return Rig([TURN, JAW], N, Q)


def d_hungjaw(v):
    b, (g,) = Bench(v), v.sizes
    b.add(tube("JAW PISTON", "chrome", [(0, .02 * g, 0), (0, .17 * g, 0)], .075 * g, v.pick(26, 16, 6)), rbox("MOVING JAW", "steel", (.20 * g, .03 * g, .14 * g), (0, .012 * g, 0), .003, 1))
    return b.done()


def d_hungpile(v):
    """The same sheet pile, hanging: along -z, its web across y."""
    m = d_sheetpile(v)
    M = np.array([[0, 1.0, 0], [0, 0, 1.0], [-1.0, 0, 0]])
    b = Bench(v)
    b.add(*(p.moved(M) for p in m.parts))
    return b.done()


# --------------------------------------------------------------------------------------------- dredge pump
def d_pump(v):
    """The pump about the stick's line, 0 = the head plate's front: its motor on top, the snail, the mouth with a grid and the two arms of the cutters."""
    b, (g, s) = Bench(v), v.sizes
    n = v.pick(36, 22, 9)
    frame(b, s, .24 * s, .16 * s, .28, "body")
    b.add(*(tube("PUMP POST", "body", [(.05 * g, y * g, z * g), (.62 * g, y * g, z * g)], .035 * g, v.pick(14, 9, 5)) for y, z in ((.20, .20), (.20, -.20), (-.20, .20), (-.20, -.20))))
    b.add(revolve("PUMP MOTOR", "castiron", [(0, .05 * g), (.12 * g, .05 * g), (.13 * g, .08 * g), (.13 * g, .30 * g), (.09 * g, .34 * g), (.09 * g, .56 * g), (0, .56 * g)], n, "x"), revolve("PUMP COVER", "castiron", [(0, .56 * g), (.32 * g, .56 * g), (.34 * g, .59 * g), (.34 * g, .63 * g), (0, .63 * g)], n, "x"))
    # the snail: a tube that grows round the wheel, then out to the side and up
    m = v.pick(30, 18, 8)
    a = np.linspace(-60, 250, m)
    r = np.linspace(.05, .125, m) * g
    R = .30 * g
    P = [(.74 * g, (R + q * .35) * math.cos(math.radians(t)), (R + q * .35) * math.sin(math.radians(t))) for t, q in zip(a, r)]
    A, E = np.array(P[-1]), np.array([.36, .04, -.66]) * g            # from the housing round into the pipe up along the stick, one smooth bend
    U, W = np.array([0, .94, -.34]) * .55 * g, np.array([-1.0, 0, 0]) * .75 * g
    f = np.linspace(0, 1, v.pick(14, 9, 4))[1:]
    P += [tuple((2 * t ** 3 - 3 * t ** 2 + 1) * A + (t ** 3 - 2 * t ** 2 + t) * U + (3 * t ** 2 - 2 * t ** 3) * E + (t ** 3 - t ** 2) * W) for t in f] + [(-.06 * g, .04 * g, -.66 * g)]
    r = np.concatenate([r, [.125 * g] * (len(f) + 1)])
    b.add(tube("PUMP HOUSING", "body", P, r, v.pick(20, 12, 6)), revolve("PUMP BODY", "body", [(0, .62 * g), (.30 * g, .62 * g), (.30 * g, .86 * g), (.20 * g, .90 * g), (.17 * g, 1.02 * g), (.21 * g, 1.08 * g), (0, 1.08 * g)], n, "x"))
    e = P[-1]
    b.add(tube("PIPE FLANGE", "steel", [(e[0] - .005 * g, e[1], e[2]), (e[0] - .035 * g, e[1], e[2])], .19 * g, n))
    for q in BOTH:
        b.add(plate("CUTTER ARM", "body", rounded([(.66 * g, q * .28 * g), (1.02 * g, q * .50 * g), (1.12 * g, q * .50 * g), (1.12 * g, q * .36 * g), (.86 * g, q * .20 * g)][::q], .04 * g, v.pick(4, 2, 1)), TOP, -.08 * g, .08 * g, .004 if v.near else 0))
        motor(b, (1.0 * g, q * .43 * g, 0), .085 * g, .20 * g, "x", -1)
    if v.near:
        k = 10                                                        # the grid over its mouth
        b.add(*(tube("MOUTH GRID", "steel", [(1.05 * g, .20 * g * math.cos(t), .20 * g * math.sin(t)), (1.17 * g, .16 * g * math.cos(t), .16 * g * math.sin(t)), (1.24 * g, .04 * g * math.cos(t), .04 * g * math.sin(t))], .010 * g, 6) for t in np.linspace(0, 2 * math.pi, k, endpoint=False)), tube("GRID RING", "steel", [(1.16 * g, .165 * g * math.cos(t), .165 * g * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .010 * g, 6, closed=True))
        b.add(*(nut((e[0] - .035 * g - .014 * g, e[1] + .155 * g * math.cos(t), e[2] + .155 * g * math.sin(t)), .016 * g) for t in np.radians(range(0, 360, 45))))
        b.add(*(tube("CUTTER HOSE", "black", [(.18 * g, q * .12 * g, .10 * g), (.30 * g, q * .36 * g, .22 * g), (.66 * g, q * .46 * g, .22 * g), (.88 * g, q * .43 * g, .09 * g)], .018 * g, v.pick(8, 6, 4), spline=v.pick(5, 3, 0)) for q in BOTH))
    b.boxes += [((.8 * g, .5 * g, .5 * g), (.6 * g, 0, 0))]
    return b.done()


def d_dredgecut(v):
    """A cutter head with teeth about x, 0 = its foot."""
    b, (g,) = Bench(v), v.sizes
    n = v.pick(24, 14, 7)
    b.add(revolve("CUTTER HEAD", "castiron", [(0, 0), (.13 * g, 0), (.15 * g, .05 * g), (.13 * g, .20 * g), (.05 * g, .27 * g), (0, .27 * g)], n, "x"))
    if v.near:
        for i in range(18):
            t = i / 18
            a, x = 2 * math.pi * .382 * i, (.04 + .20 * t) * g
            r = float(np.interp(x, [.05 * g, .20 * g, .27 * g], [.145 * g, .125 * g, .05 * g]))
            b.add(rbox("CUTTER TOOTH", "steel", (.045 * g, .030 * g, .075 * g), (.012 * g + i * .0007, 0, .025 * g), .003, 1, taper=lambda V: V * np.stack([1 - .5 * (V[:, 2] > 0), 1 - .5 * (V[:, 2] > 0), np.ones(len(V))], 1)).moved(np.array([[1, 0, 0], [0, math.cos(a), math.sin(a)], [0, -math.sin(a), math.cos(a)]])).moved(t=(x, r * math.sin(a), r * math.cos(a))))
    b.boxes.append(((.2 * g, .2 * g, .2 * g), (.1 * g, 0, 0)))
    return b.done()


CUTTERS = spin("Cutters turned", "cutters_on")


def dredge(v):
    return by(v, (18, .90), (30, 1.10), (60, 1.55), (95, 1.75)), dig_scale(v)


def r_dredge(v, base, at):
    g, s = dredge(v)
    C = front(at, s)
    N = [turning(f"cutter_{n}", f"Cutter, {n}", base, plus(C, 1.12 * g, q * .43 * g), "x", "cutters_on", q) for q, n in ((1, "left"), (-1, "right"))]
    return Rig([CUTTERS], N, [plain(s, base, at), put("piling", "pump", (g, s), base, C), *(put("piling", "dredgecut", (g,), q.id, q.at) for q in N)])


S = dig_scale
PILE = Field("holds", "Holds", (Option("none", "Nothing", 3), Option("pile", "A sheet pile", 1)))
MODULES = (
    pieces("piling", "Tools for foundations", {"pilehead": d_pilehead, "pileframe": d_pileframe, "pileblock": d_pileblock, "piston": d_piston, "sidearm": d_sidearm, "sheetpile": d_sheetpile, "bridle": d_bridle, "hungblock": d_hungblock, "hungjaw": d_hungjaw, "hungpile": d_hungpile,
                                              "pump": d_pump, "dredgecut": d_dredgecut}),
    T("piler", "Vibrating pile driver, gripping at its side", fed(r_piler, 6, True), boxed(0, lambda v: .20 * S(v) + 2.75 * piler(v)[0], lambda v: .60 * piler(v)[0], lambda v: -.62 * piler(v)[0], lambda v: .66 * piler(v)[0]), under=0, moves=(TURN, LEAN, ARMS, JAW), fields=(PILE,), takes=(15.0, 55.0),
      mass=lambda v: by(v, (17, 1.81), (20, 2.6), (28, 2.8), (50, 3.6)), starts=(("curl", 8.0),)),
    T("piler_hung", "Vibrating pile driver, hanging", fed(r_hung, 2, True), hanging, under=0, moves=(TURN, JAW), fields=(PILE,), takes=(3.0, 60.0), weight=.7, mass=lambda v: by(v, (3, .18), (8, .42), (20, 1.1), (40, 2.0))),
    T("dredge", "Dredge pump", fed(r_dredge, 4, True), boxed(0, lambda v: 1.42 * dredge(v)[0], lambda v: .62 * dredge(v)[0], lambda v: -.88 * dredge(v)[0], lambda v: .48 * dredge(v)[0]), under=0, moves=(CUTTERS,), takes=(18.0, 95.0), weight=.7, mass=lambda v: by(v, (20, 1.3), (45, 1.6), (60, 3.6), (95, 4.3)), starts=(("curl", 8.0),)))
