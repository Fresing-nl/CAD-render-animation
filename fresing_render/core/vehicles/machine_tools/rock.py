"""Excavators' tools for rock (task 0908e): rippers, cutters with one drum or two, crusher bucket, two screening buckets. The drills: ``drills.py``.
How each is built: ``_dig.py``; sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from ._dig import HIGH
from ._dig import (BOTH, FACE, FRONT, SIDE, T, TOP, WEAR, Bench, Field, Move, Node, Number, Option, Ram, Rig, about, bent, bits, boxed, bright, bucket_ears, by, cheeks, dig_scale, ears, fed, frame, front, math, mid, motor,      # noqa: F401
                   np, nut, offset, pick, picks, pieces, pinned, plain, plate, plus, put, rbox, revolve, rounded, sheet, shell, solid, spin, spun, tooth, tube, turning, wide)

RIP = ((1.5, .54), (4, .62), (9, .80), (15, .96), (20, 1.20), (28, 1.33), (50, 1.60))          # along the stick, from its pin
VRIP = ((20, 2.00), (35, 2.30))
DRUMS = ((3, .55), (8, .66), (14, .80), (25, 1.05), (40, 1.25))
HEADS = ((3, .32), (8, .42), (15, .55))
CRUSH = ((10, .85), (18, 1.00), (30, 1.15))
SCREEN = ((9, 1.05), (20, 1.30))
SHAFTS = ((6, .80), (14, 1.30), (25, 1.70))


# --------------------------------------------------------------------------------------------- ripper
def shank(L, s, h):
    """The outline of a ripper's shank: from its pins down and round to the point; ``h`` = how deep it is along z."""
    return [(.10 * s, -.13 * s), (L * .50, -.16 * s), (L * .80, -.30 * s), (L * .97, -.52 * s), (L, -.50 * s), (L * .985, -.20 * s), (L * .86, .06 * s), (L * .62, h * .72), (.30 * s, h), (.10 * s, h)]


def d_ripper(v):
    """One tooth: 0 = the end pin; its point goes towards -z."""
    b, (L, s, wear, t) = Bench(v), v.sizes
    bucket_ears(b, s, t=.045)
    h = .50 * s
    o = rounded(shank(L, s, h), [.02 * s, .3 * s, .2 * s, .01 * s, .01 * s, .12 * s, .2 * s, .2 * s, .06 * s, .02 * s], v.pick(7, 4, 1))
    b.add(plate("RIPPER SHANK", "body", o, SIDE, -t / 2, t / 2, .010 * s if v.near else 0))
    b.add(plate("RIPPER HEAD", "body", rounded([(.11 * s, -.06 * s), (.22 * s, -.15 * s), (.30 * s, .10 * s), (.42 * s, .40 * s), (.38 * s, .52 * s), (.17 * s, .47 * s)], .05 * s, v.pick(5, 3, 1)), SIDE, -.262 * s, .262 * s, .005 * s if v.near else 0))
    d = np.array([.35, -1.0]) / math.hypot(.35, 1.0)                  # the way its point goes
    P = np.array([L * .97, -.45 * s])
    n = np.array([-d[1], d[0]])
    k = (.20 if wear == "worn" else .30) * s
    q = [P - d * .12 * s + n * .075 * s, P - d * .12 * s - n * .085 * s, P + d * .05 * s - n * .085 * s, P + d * k - n * .010 * s, P + d * k + n * .012 * s, P + d * .02 * s + n * .075 * s]
    b.add(plate("RIPPER POINT", bright(v, wear), q, SIDE, -t * .72, t * .72, .006 * s if v.near else 0))
    if v.near:
        b.add(tube("POINT PIN", "steel", [(*(P - d * .06 * s)[:1], -t * .78, (P - d * .06 * s)[1]), (*(P - d * .06 * s)[:1], t * .78, (P - d * .06 * s)[1])], .018 * s, v.pick(12, 8, 5)))
        S = np.array([(L * .55, -.165 * s), (L * .70, -.225 * s), (L * .82, -.325 * s), (L * .90, -.42 * s)])     # the shin guard on its working edge
        b.add(plate("SHIN GUARD", "castiron", np.concatenate([S + (.03 * s, .03 * s), S[::-1] + (-.018 * s, -.030 * s)]), SIDE, -t * .66, t * .66, .003 * s))
        b.add(*(plate("RIPPER RIB", "body", [(.30 * s, .12 * s), (L * .60, .02 * s), (L * .60, .05 * s), (.34 * s, .34 * s)], SIDE, *sorted((e * t / 2, e * (t / 2 + .035 * s))), 0) for e in BOTH))
    b.boxes = [((L * .8, t, .5 * s), (L * .5, 0, .1 * s)), ((.3 * s, .5 * s, .5 * s), (.2 * s, 0, .2 * s))]
    return b.done()


def rip(v):
    s = dig_scale(v)
    return by(v, *RIP), s, round(by(v, (1.5, .035), (8, .06), (20, .10), (50, .15), step=.005), 3)


def r_ripper(v, base, at):
    L, s, t = rip(v)
    return Rig([], [], [put("rock", "ripper", (L, s, v.wear, t), base, at)])


def d_vripper(v):
    """What shakes the tooth: 0 = the head plate's front. A frame, a block of oil springs, the heavy arm that carries the tooth."""
    b, (L, s) = Bench(v), v.sizes
    y = .30 * s
    frame(b, s, .30 * s, .30 * s, .34, "body", .045)
    o = rounded([(.03 * s, -.42 * s), (.40 * s, -.46 * s), (.96 * s, -.16 * s), (1.00 * s, .10 * s), (.86 * s, .34 * s), (.40 * s, .46 * s), (.03 * s, .38 * s)], [.05 * s, .10 * s, .16 * s, .12 * s, .12 * s, .1 * s, .05 * s], v.pick(6, 3, 1))
    cheeks(b, "RIPPER FRAME", "body", o, y, .045 * s, .006 * s)
    b.add(tube("ACCUMULATOR", "body", [(.185 * s, 0, .10 * s), (.185 * s, 0, .55 * s)], .105 * s, v.pick(30, 18, 7)), revolve("ACCUMULATOR CAP", "castiron", [(0, .0), (.08 * s, 0), (.08 * s, .03 * s), (.05 * s, .05 * s), (0, .05 * s)], v.pick(26, 14, 6), "z").moved(t=(.185 * s, 0, .55 * s)))
    b.add(rbox("ACCUMULATOR CLAMP", "body", (.05 * s, 2 * y - .06 * s, .06 * s), (.185 * s, 0, .38 * s), .006 * s, 1))
    b.add(rbox("RIPPER BRIDGE", "body", (.10 * s, 2 * y - .05 * s, .10 * s), (.40 * s, 0, -.36 * s), .012 * s, 1), rbox("RIPPER BRIDGE", "body", (.08 * s, 2 * y - .05 * s, .12 * s), (.80 * s, 0, .29 * s), .012 * s, 1))
    b.add(pinned(v, "RIPPER PIN", (.86 * s, 0, 0), y + .05 * s, .075 * s))
    if v.near:
        b.add(*(tube("PIN COVER", "castiron", [(.86 * s, q * (y - .002), 0), (.86 * s, q * (y + .035 * s), 0)], .13 * s, v.pick(28, 16, 6)) for q in BOTH))
        b.add(*(nut((.86 * s + .10 * s * math.cos(a), q * (y + .035 * s) - (.012 * s if q < 0 else 0), .10 * s * math.sin(a)), .014 * s, "y") for q in BOTH for a in np.radians(range(0, 360, 60))))
        b.add(*(plate("FRAME RIB", "body", [(.10 * s, -.03 * s), (.72 * s, -.03 * s), (.72 * s, .0), (.10 * s, .0)], SIDE, *sorted((q * y, q * (y + .03 * s))), 0) for q in BOTH))
    b.add(*(rbox("OIL SPRING", "rubber", (.20 * s, .060 * s, .16 * s), (.53 * s, q * .228 * s, -.02 * s), .012 * s, 1) for q in BOTH))
    motor(b, (.55 * s, y - .002, -.10 * s), .095 * s, .20 * s)
    b.boxes.append(((.95 * s, 2 * y, .85 * s), (.5 * s, 0, 0)))
    return b.done()


def d_vtooth(v):
    """Its arm with the tooth, 0 = the pin it swings on."""
    b, (L, s, wear) = Bench(v), v.sizes
    t = .15 * s
    o = rounded([(-.55 * s, -.16 * s), (-.10 * s, -.16 * s), (.20 * s, -.15 * s), (L * .72, -.24 * s), (L * .92, -.50 * s), (L, -.48 * s), (L * .98, -.12 * s), (L * .60, .16 * s), (.10 * s, .20 * s), (-.55 * s, .12 * s)], [.05 * s, .1 * s, .2 * s, .2 * s, .01, .01, .2 * s, .2 * s, .1 * s, .05 * s], v.pick(7, 4, 1))
    b.add(plate("RIPPER SHANK", "body", o, SIDE, -t / 2, t / 2, .010 * s if v.near else 0), rbox("SHAKER", "body", (.38 * s, .40 * s, .30 * s), (-.33 * s, 0, -.03 * s), .04 * s, 2))
    d = np.array([.30, -1.0]) / math.hypot(.30, 1.0)
    P, n = np.array([L * .955, -.42 * s]), np.array([1.0, .30]) / math.hypot(.30, 1.0)
    k = (.22 if wear == "worn" else .34) * s
    b.add(plate("RIPPER POINT", bright(v, wear), [P - d * .14 * s + n * .085 * s, P - d * .14 * s - n * .095 * s, P + d * .06 * s - n * .095 * s, P + d * k - n * .01 * s, P + d * k + n * .014 * s, P + d * .02 * s + n * .085 * s], SIDE, -t * .72, t * .72, .006 * s if v.near else 0))
    if v.near:
        S = np.array([(L * .55, -.215 * s), (L * .72, -.245 * s), (L * .84, -.385 * s)])
        b.add(plate("SHIN GUARD", "castiron", np.concatenate([S + (.03 * s, .03 * s), S[::-1] + (-.02 * s, -.032 * s)]), SIDE, -t * .66, t * .66, .003 * s))
    b.boxes = [((L * .9, t, .4 * s), (L * .45, 0, -.05 * s))]
    return b.done()


SHAKE = Move("shake", "Tooth swung by its shaker", -4.0, 4.0, "°", .5)


def r_vripper(v, base, at):
    s = dig_scale(v)
    L = round(by(v, *VRIP) - 1.0 * s, 2)
    P = front(at, s, .86 * s)
    return Rig([SHAKE], [Node("ripper", "Tooth, shaking", base, P, "y", lambda p, _a: p["shake"])], [plain(s, base, at), put("rock", "vripper", (L, s), base, front(at, s)), put("rock", "vtooth", (L, s, v.wear), "ripper", P)])


# --------------------------------------------------------------------------------------------- drum cutters
def d_cutterbody(v):
    """Two drums across: the narrow gearbox between them. 0 = the head plate's front, the drums' axis at ``x``."""
    b, (s, x, R, gap) = Bench(v), v.sizes
    frame(b, s, .20 * s, .20 * s, .24, "body")
    y = gap / 2 - .006
    o = rounded([(.04 * s, -.20 * s), (.22 * s, -.22 * s), (x - R * .30, -R * .52), (x + R * .52, -R * .30), (x + R * .52, R * .30), (x - R * .30, R * .52), (.22 * s, .22 * s), (.04 * s, .20 * s)], [.03 * s, .06 * s, .08 * s, R * .3, R * .3, .08 * s, .06 * s, .03 * s], v.pick(6, 3, 1))
    b.add(plate("CUTTER GEARBOX", "body", o, SIDE, -y, y, .008 * s if v.near else 0), rbox("CUTTER HOUSING", "body", (.26 * s, .36 * s, .36 * s), (.17 * s, 0, 0), .03 * s, 2))
    b.add(tube("CUTTER SHAFT", "steel", [(x, -gap * .5 - .04 * s, 0), (x, gap * .5 + .04 * s, 0)], R * .30, v.pick(24, 14, 6)))
    motor(b, (.17 * s, 0, .17 * s), .085 * s, .20 * s, "z")
    if v.near:
        a = np.radians([-62, -30, 0, 30, 62])
        b.add(*(nut((x + R * .40 * math.cos(q), y, R * .40 * math.sin(q)), .016 * s, "y") for q in a), *(nut((x + R * .40 * math.cos(q), -y - .012 * s, R * .40 * math.sin(q)), .016 * s, "y") for q in a))
        b.add(*(rbox("WEAR PLATE", "castiron", (.18 * s, .012 * s, .10 * s), (x - R * .75, q * y, 0), .003, 1) for q in BOTH))
    b.boxes += [((x, gap, .4 * s), (x / 2, 0, 0))]
    return b.done()


def d_cutdrum(v):
    """The left drum about y with its picks in a spiral, 0 = its inner side."""
    b, (R, W, s, n) = Bench(v), v.sizes
    r = R * .70
    b.add(revolve("CUTTING DRUM", "castiron", [(0, 0), (r * .92, 0), (r, .03 * s), (r, W * .72), (r * .90, W * .90), (r * .55, W), (0, W)], v.pick(36, 22, 9), angle=30))
    k = R - r + .02 * s
    picks(b, "PICK", "steel", r - .012 * s, .10 * W, W * .74, int(n), 2.0, lambda: pick(v, k))
    if v.near:
        for a in np.radians([0, 120, 240]):                           # some look outwards on its rounded end
            b.add(*(p.moved(about(a) @ np.array([[.62, .78, 0], [-.78, .62, 0], [0, 0, 1.0]]).T).moved(t=(r * .72 * math.cos(a), W * .93, -r * .72 * math.sin(a))) for p in pick(v, k * .9)))
        b.add(*(plate("SPIRAL", "castiron", [(r - .01, -.02 * s), (r + .028 * s, -.02 * s), (r + .028 * s, .02 * s), (r - .01, .02 * s)], SIDE, y0, y0 + W * .20, 0).moved(about(a)) for a, y0 in ((.6, W * .06), (2.2, W * .28), (3.8, W * .48), (5.4, W * .12), (1.4, W * .5))))
    b.boxes.append(((2 * r, W, 2 * r), (0, W / 2, 0)))
    return b.done()


def cutter(v):
    """(x of the axis, radius over the picks, each drum's width, gap between, scale)"""
    s = dig_scale(v)
    W = by(v, *DRUMS)
    R = round(W * .34, 3)
    return round(.30 * s + R, 3), R, round((W - .10 * s) / 2, 3), round(.13 * s, 3), s


def r_cutter(v, base, at):
    x, R, W, gap, s = cutter(v)
    P = front(at, s, x)
    N = [turning("cutter", "Cutting drums", base, P)]
    Q = [plain(s, base, at), put("rock", "cutterbody", (s, x, R, gap), base, front(at, s))]
    n = 40 if v.picks == "many" else 24
    Q += [put("rock", "cutdrum", (R, W, s, n), "cutter", plus(P, 0, q * gap / 2, 0), q) for q in BOTH]
    return Rig([SPIN], N, Q)


SPIN = spin("Drums turned")


def d_headbody(v):
    """One drum along: motor and gearbox in line behind it. 0 = the head plate's front; the drum begins at ``x``."""
    b, (s, x, r) = Bench(v), v.sizes
    frame(b, s, .17 * s, .22 * s, .22, "body")
    n = v.pick(36, 20, 8)
    b.add(revolve("CUTTER GEARBOX", "body", [(0, .03 * s), (.16 * s, .03 * s), (.17 * s, .06 * s), (.17 * s, x * .55), (r * .62, x * .72), (r * .62, x - .02 * s), (r * .50, x), (0, x)], n, "x", 30), revolve("GEARBOX RING", "castiron", [(0, 0), (.20 * s, 0), (.20 * s, .04 * s), (0, .04 * s)], n, "x").moved(t=(x * .50, 0, 0)))
    if v.near:
        b.add(*(nut((x * .50 + .04 * s, .185 * s * math.cos(a), .185 * s * math.sin(a)), .012 * s) for a in np.radians(range(0, 360, 45))))
        b.add(rbox("MOTOR PORT", "steel", (.10 * s, .10 * s, .06 * s), (.12 * s, 0, .17 * s), .006, 1))
    b.boxes.append(((x, .34 * s, .34 * s), (x / 2, 0, 0)))
    return b.done()


def d_cuthead(v):
    """A cone-like drum about x, 0 = where it begins."""
    b, (R, L, s, n) = Bench(v), v.sizes
    r = R * .78
    b.add(revolve("CUTTING HEAD", "castiron", [(0, 0), (r * .95, 0), (r, .03 * s), (r * .96, L * .45), (r * .72, L * .82), (r * .30, L), (0, L)], v.pick(32, 20, 8), "x", 30))
    if v.near:
        k = R - r + .03 * s
        turn_x = np.array([[0, 1.0, 0], [1.0, 0, 0], [0, 0, -1.0]])   # y -> x: drawn about y, laid along x
        for i in range(int(n)):
            t = (i + .5) / n
            a = 2 * math.pi * (3.0 * t + (i % 2) * .5)
            f = L * (.12 + .74 * t)
            rr = float(np.interp(f, [0, L * .45, L * .82, L], [r, r * .96, r * .72, r * .30])) - .012 * s
            lean = math.atan2(max(0, t - .35), .55)
            M = turn_x @ about(a) @ np.array([[math.cos(lean), -math.sin(lean), 0], [math.sin(lean), math.cos(lean), 0], [0, 0, 1.0]])
            C = turn_x @ np.array([rr * math.cos(a), f, -rr * math.sin(a)])
            b.add(*(p.moved(M).moved(t=C) for p in pick(v, k)))
    b.boxes.append(((L, 1.5 * r, 1.5 * r), (L / 2, 0, 0)))
    return b.done()


def head(v):
    s, W = dig_scale(v), by(v, *HEADS)
    return round(.46 * s, 3), round(W / 2, 3), round(W * .95, 3), s


def r_head(v, base, at):
    x, R, L, s = head(v)
    P = front(at, s, x)
    return Rig([HEADSPIN], [turning("cuthead", "Cutting head", base, P, "x")], [plain(s, base, at), put("rock", "headbody", (s, x, R), base, front(at, s)), put("rock", "cuthead", (R, L, s, 24), "cuthead", P)])


HEADSPIN = spin("Cutting head turned")


# --------------------------------------------------------------------------------------------- crusher bucket
def d_crusher(v):
    """A mouth in front (-z), two jaws inside, a gap behind where it falls out (+z). 0 = the head plate's front, x on along the stick."""
    b, (W, s) = Bench(v), v.sizes
    t, h = .035 * s, W / 2
    D = 1.18 * s
    frame(b, s, .24 * s, .10 * s, .30, "body")
    b.add(rbox("CRUSHER BACK", "body", (.05 * s, W, 1.10 * s), (.085 * s, 0, -.05 * s), .008 * s, 1))
    o = rounded([(.06 * s, -.66 * s), (.06 * s, .58 * s), (.22 * s, .74 * s), (.62 * s, .74 * s), (.90 * s, .52 * s), (D, -.72 * s), (D - .02 * s, -.86 * s), (D - .12 * s, -.86 * s)], [.06 * s, .06 * s, .08 * s, .08 * s, .1 * s, .03 * s, .02 * s, .1 * s], v.pick(6, 3, 1))
    cheeks(b, "CRUSHER CHEEK", "body", o, h, t, .004 * s)
    if v.near:                                                        # ribs that hold the cheeks, all round their edge
        b.add(*(plate("CHEEK RIB", "body", rounded(q, .01 * s, 2), SIDE, *sorted((e * h, e * (h + .030 * s))), 0) for e in BOTH for q in ([(.10 * s, -.30 * s), (.98 * s, -.34 * s), (.98 * s, -.29 * s), (.10 * s, -.25 * s)], [(.10 * s, .50 * s), (.66 * s, .50 * s), (.66 * s, .55 * s), (.10 * s, .55 * s)])))
    F = np.array([(.90 * s, .56 * s), (1.03 * s, .0), (D - .025 * s, -.70 * s), (D - .03 * s, -.88 * s)])        # the floor it scoops with: the still jaw lies on it
    bent(b, "CRUSHER FLOOR", "body", F, -t, h - .01 * s)
    b.add(plate("BUCKET EDGE", "steel", [(D - .055 * s, -.66 * s), (D - .01 * s, -.66 * s), (D - .005 * s, -.92 * s), (D - .03 * s, -.95 * s)], SIDE, -h - .02 * s, h + .02 * s, 0))
    for y in np.linspace(-h + .08 * s, h - .08 * s, max(4, round(W / (.24 * s)))):
        if v.near:
            b.add(*(p.moved(np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)).moved(t=(D - .03 * s, y, -.93 * s)) for p in tooth(v, .85 * s, "used")))
    jaw(b, [(.80 * s, .54 * s), (.93 * s, .0), (1.08 * s, -.62 * s)], h - .036 * s, .030 * s, -1, s)
    # a flywheel's box on each side, the motor on one
    P = (.42 * s, .34 * s)
    for q in BOTH:
        b.add(revolve("FLYWHEEL BOX", "body", [(0, h - .002), (.30 * s, h - .002), (.30 * s, h + .13 * s), (.27 * s, h + .16 * s), (0, h + .16 * s)], v.pick(40, 24, 9)).moved(np.diag([1.0, q, 1.0])).moved(t=(P[0], 0, P[1])))
        if v.near:
            b.add(revolve("BOX COVER", "castiron", [(0, h + .155 * s), (.13 * s, h + .155 * s), (.12 * s, h + .180 * s), (0, h + .180 * s)], v.pick(28, 16, 6)).moved(np.diag([1.0, q, 1.0])).moved(t=(P[0], 0, P[1])))
            b.add(*(nut((P[0] + .235 * s * math.cos(a), q * (h + .16 * s) - (.012 * s if q < 0 else 0), P[1] + .235 * s * math.sin(a)), .015 * s, "y") for a in np.radians(range(0, 360, 45))))
    motor(b, (P[0], h + .175 * s, P[1]), .085 * s, .17 * s)
    b.boxes += [((.95 * s, W, 1.4 * s), (.55 * s, 0, 0))]
    return b.done()


def jaw(b, P, half, t, side, s):
    """A jaw plate with ribs along it, following ``P``."""
    v, P = b.v, np.asarray(P, float)
    b.add(plate("JAW PLATE", "steel", sheet(P, side * t), SIDE, -half, half, 0))
    if v.near:
        n = max(6, round(2 * half / (.085 * s)))
        for y in np.linspace(-half + .03 * s, half - .03 * s, n):
            b.add(plate("JAW RIB", "steel", sheet(offset(P, side * t), side * .022 * s), SIDE, y - .016 * s, y + .016 * s, 0))


def d_crushjaw(v):
    """The jaw that moves, 0 = its shaft (y)."""
    b, (W, s) = Bench(v), v.sizes
    h = W / 2 - .05 * s
    b.add(tube("CRUSHER SHAFT", "steel", [(0, -h - .02 * s, 0), (0, h + .02 * s, 0)], .09 * s, v.pick(28, 16, 6)))
    o = [(-.10 * s, .10 * s), (.09 * s, .13 * s), (.22 * s, -.20 * s), (.24 * s, -.62 * s), (.12 * s, -.66 * s), (-.10 * s, -.30 * s)]
    b.add(plate("CRUSHER JAW", "body", rounded(o, .05 * s, v.pick(4, 2, 1)), SIDE, -h, h, 0))
    jaw(b, [(.095 * s, .11 * s), (.225 * s, -.20 * s), (.245 * s, -.60 * s)], h - .01 * s, .026 * s, 1, s)
    b.boxes.append(((.3 * s, 2 * h, .8 * s), (.05 * s, 0, -.25 * s)))
    return b.done()


JAW = Move("jaw", "Crushing jaw swung", 0.0, 6.0, "°", .5)


def r_crusher(v, base, at):
    s, W = dig_scale(v), wide(v, *CRUSH)
    P = front(at, s, .42 * s, 0, .34 * s)
    return Rig([JAW], [Node("jaw", "Jaw that moves", base, P, "y", lambda p, _a: -p["jaw"])], [plain(s, base, at), put("rock", "crusher", (W, s), base, front(at, s)), put("rock", "crushjaw", (W, s), "jaw", P)])


# --------------------------------------------------------------------------------------------- screening bucket with a drum
def screen_size(v):
    """(drum's radius, its length, scale)"""
    s, W = dig_scale(v), wide(v, *SCREEN)
    return round(W * .43, 3), round(W * .68, 3), W, s


def d_screener(v):
    """A scoop in front (-z), a cage of mesh that turns behind it, its drive at the rear. 0 = the head plate's front; the drum's axis runs along z at ``x``."""
    b, (R, L, W, s) = Bench(v), v.sizes
    x, h, t = .16 * s + R, W / 2, .025 * s
    z0 = -.20 * s                                                     # the drum's front end
    frame(b, s, .24 * s, .10 * s, .30, "body")
    b.add(rbox("SCREEN BACK", "body", (.06 * s, W * .72, L + .40 * s), (.075 * s, 0, z0 + L / 2), .01 * s, 1))
    n = v.pick(40, 24, 9)
    turn_z = spun((0, 0, 0), "z")
    b.add(*(revolve("SCREEN RING", "body", [(R + .02 * s, a), (R + .085 * s, a), (R + .085 * s, a + .05 * s), (R + .02 * s, a + .05 * s)], n, closed=True).moved(turn_z).moved(t=(x, 0, z0)) for a in (-.02 * s, L - .04 * s)))
    e = x + .55 * R
    # the scoop
    P = [(.06 * s, z0 - .02 * s), (.06 * s, z0 - .55 * s), (x + R * 1.02, z0 - .80 * s), (x + R * 1.08, z0 - .02 * s)]
    cheeks(b, "SCOOP CHEEK", "body", rounded(P, [.0, .10 * s, .02 * s, 0], v.pick(5, 3, 1)), h, t, .004 * s)
    b.add(plate("SCOOP FLOOR", "body", [(x + R * 1.03, z0 - .78 * s), (x + R * 1.08, z0 - .78 * s), (x + R * 1.08, z0 - .02 * s), (x + R * 1.03, z0 - .02 * s)], SIDE, -h + t, h - t, 0), rbox("SCOOP BACK", "body", (t, W - 2 * t, .52 * s), (.075 * s, 0, z0 - .28 * s), .003, 1))
    b.add(plate("BUCKET EDGE", "steel", [(x + R * 1.01, z0 - .70 * s), (x + R * 1.08 + .016 * s, z0 - .70 * s), (x + R * 1.08 + .016 * s, z0 - .86 * s), (x + R * 1.05, z0 - .92 * s)], SIDE, -h - .01 * s, h + .01 * s, 0))
    # the plate between scoop and drum: a square with a round hole
    b.add(plate("SCREEN FRONT", "body", rounded([(-h + t, .06 * s), (h - t, .06 * s), (h - t, x + R * 1.05), (-h + t, x + R * 1.05)], .02 * s, 2), FRONT_Z, z0 - .05 * s, z0 - .02 * s, 0, holes=(ring_o(x, R * .97, v.pick(40, 24, 10)),)))
    # the rear: four arms to the drive
    zr = z0 + L + .10 * s
    b.add(*(rbox("DRIVE ARM", "body", (.09 * s, .12 * s, R * 1.05), (0, 0, R * .55), .008 * s, 1).moved(spun((0, 0, 0), "y")).moved(np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])).moved(np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]])).moved(t=(x, 0, zr + .02 * s)) for a in np.radians((45, 135, 225, 315))))
    b.add(*(rbox("DRIVE STRUT", "body", (.07 * s, .07 * s, .20 * s), (x + (R + .045 * s) * math.cos(a), (R + .045 * s) * math.sin(a), z0 + L + .06 * s), .006 * s, 1) for a in np.radians((45, 135, 225, 315))))
    b.add(revolve("DRIVE GEARBOX", "castiron", [(0, -.02 * s), (.22 * s, -.02 * s), (.22 * s, .10 * s), (.17 * s, .12 * s), (.17 * s, .20 * s), (0, .20 * s)], v.pick(32, 18, 8), "z").moved(t=(x, 0, zr)))
    motor(b, (x, 0, zr + .19 * s), .10 * s, .20 * s, "z")
    b.add(*(rbox("SCREEN BEAM", "body", (.07 * s, .07 * s, L + .06 * s), (x + (R + .055 * s) * math.cos(a), (R + .055 * s) * math.sin(a), z0 + L / 2), .006 * s, 1) for a in np.radians((60, 120, 240, 300))))
    del e
    b.boxes += [((2 * R, W, L + .7 * s), (x, 0, z0 + L / 2 - .3 * s))]
    return b.done()


FRONT_Z = np.array([[0, 1.0, 0], [1.0, 0, 0], [0, 0, 1.0]])


def ring_o(x, r, n):
    return [(r * math.cos(a), x + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)][::-1]


def d_cage(v):
    """The drum of mesh about z, 0 = the middle of its front end."""
    b, (R, L, s) = Bench(v), v.sizes
    n = v.pick(40, 24, 10)
    M = spun((0, 0, 0), "z")
    b.add(*(revolve("CAGE RING", "castiron", [(R * .94, a), (R, a), (R, a + .045 * s), (R * .94, a + .045 * s)], n, closed=True).moved(M) for a in (0, L * .48, L - .045 * s)))
    m = v.pick(36, 28, 10)
    for i in range(m):
        a = 2 * math.pi * i / m
        b.add(tube("CAGE BAR", "steel", [(R * .955 * math.cos(a), R * .955 * math.sin(a), .01), (R * .955 * math.cos(a), R * .955 * math.sin(a), L - .01)], .011 * s, v.pick(6, 4, 3)))
    if v.near:
        for z in np.linspace(L * .08, L * .92, v.pick(11, 8, 0)):
            q = np.linspace(0, 2 * math.pi, n + 1)
            b.add(tube("CAGE WIRE", "steel", [(R * .935 * math.cos(a), R * .935 * math.sin(a), z) for a in q[:-1]], .009 * s, 4, closed=True))
    b.add(revolve("CAGE END", "castiron", [(0, L - .03 * s), (R * .95, L - .03 * s), (R * .95, L - .005), (0, L - .005)], n, "z"), tube("CAGE SHAFT", "steel", [(0, 0, L - .01), (0, 0, L + .09 * s)], .10 * s, v.pick(20, 12, 6)))
    b.boxes.append(((1.6 * R, 1.6 * R, L), (0, 0, L / 2)))
    return b.done()


def r_screener(v, base, at):
    R, L, W, s = screen_size(v)
    P = front(at, s, .16 * s + R, 0, -.20 * s)
    return Rig([CAGE], [turning("cage", "Screening drum", base, P, "z")], [plain(s, base, at), put("rock", "screener", (R, L, W, s), base, front(at, s)), put("rock", "cage", (R, L, s), "cage", P)])


CAGE = spin("Screening drum turned")


# --------------------------------------------------------------------------------------------- screening bucket with shafts
def d_sifter(v):
    """A bucket whose bottom is shafts with discs: 0 = the head plate's front."""
    b, (W, s, k) = Bench(v), v.sizes
    h, t = W / 2, .032 * s
    frame(b, s, .24 * s, .08 * s, .30, "body")
    o = rounded([(.05 * s, -.55 * s), (.05 * s, .56 * s), (.30 * s, .70 * s), (.80 * s, .60 * s), (1.10 * s, -.60 * s), (1.06 * s, -.70 * s)], [.05 * s, .08 * s, .1 * s, .16 * s, .03 * s, .05 * s], v.pick(6, 3, 1))
    cheeks(b, "BUCKET CHEEK", "body", o, h, t, .004 * s)
    b.add(rbox("BUCKET BACK", "body", (.04 * s, W - 2 * t, 1.08 * s), (.075 * s, 0, 0), .008 * s, 1), plate("BUCKET BACK", "body", sheet([(.07 * s, .54 * s), (.30 * s, .665 * s), (.50 * s, .62 * s)], -.03 * s), SIDE, -h + t, h - t, 0))
    b.add(plate("BUCKET FLOOR", "body", [(1.02 * s, -.51 * s), (1.06 * s, -.50 * s), (1.10 * s, -.58 * s), (1.06 * s, -.60 * s)], SIDE, -h + t, h - t, 0), plate("BUCKET EDGE", "steel", [(1.045 * s, -.52 * s), (1.105 * s, -.52 * s), (1.115 * s, -.72 * s), (1.08 * s, -.76 * s)], SIDE, -h - .015 * s, h + .015 * s, 0))
    for q in BOTH:                                                    # the box with the chains that drive the shafts
        b.add(plate("DRIVE BOX", "body", rounded([(.44 * s, .60 * s), (.86 * s, .54 * s), (1.06 * s, -.34 * s), (.72 * s, -.40 * s)], .08 * s, v.pick(5, 3, 1)), SIDE, *sorted((q * h, q * (h + .10 * s))), .010 * s if v.near else 0))
        if v.near:
            b.add(*(nut((x * s, q * (h + .10 * s) - (.012 * s if q < 0 else 0), z * s), .014 * s, "y") for x, z in ((.50, .53), (.82, .48), (1.0, -.29), (.77, -.34), (.66, .06), (.92, .08))))
    motor(b, (.60 * s, h + .10 * s, .42 * s), .085 * s, .17 * s)
    b.boxes += [((.95 * s, W, 1.2 * s), (.55 * s, 0, 0))]
    return b.done()


def shaft_places(s, k):
    """Where the shafts lie: along the open bottom."""
    A, B = np.array([.62, .46]) * s, np.array([.945, -.34]) * s
    return [tuple((A + (B - A) * f).round(4).tolist()) for f in np.linspace(0, 1, int(k))]


def d_sifter_shaft(v):
    """A shaft about y with its discs, 0 = its middle; ``shift`` = its discs stand between its neighbour's."""
    b, (W, r, s, shift) = Bench(v), v.sizes
    b.add(tube("SCREEN SHAFT", "steel", [(0, -W / 2, 0), (0, W / 2, 0)], r * .42, v.pick(18, 10, 5)))
    pitch = .105 * s
    m = int((W - .10 * s) / pitch)
    o = [(r * f * math.cos(a), r * f * math.sin(a)) for i in range(6) for f, a in ((.72, math.radians(60 * i - 17)), (1.0, math.radians(60 * i)), (.98, math.radians(60 * i + 12)))]
    for i in range(m):
        y = (i - (m - 1) / 2) * pitch + (pitch / 2 if shift else 0) - pitch / 4
        b.add(plate("SCREEN DISC", "castiron", o if v.near else o[1::3], SIDE, y - .014 * s, y + .014 * s, 0))
    b.boxes.append(((1.6 * r, W, 1.6 * r), (0, 0, 0)))
    return b.done()


def r_sifter(v, base, at):
    s, W, k = dig_scale(v), wide(v, *SHAFTS), int(v.shafts)
    P = shaft_places(s, k)
    step = math.dist(P[0], P[1])
    r = round(min(step * .66, .15 * s), 4)
    N = [turning(f"shaft_{i + 1}", f"Screening shaft {i + 1}", base, front(at, s, x, 0, z), move="shafts_on") for i, (x, z) in enumerate(P)]
    return Rig([SIFT], N, [plain(s, base, at), put("rock", "sifter", (W, s, k), base, front(at, s)), *(put("rock", "sifter_shaft", (W - .07 * s, r, s, i % 2), n.id, n.at) for i, n in enumerate(N))])


SIFT = spin("Shafts turned", "shafts_on")


PLENTY = Field("picks", "Picks", (Option("usual", "As usual", 2), Option("many", "Many, for a smooth face", 1)))
MODULES = (
    pieces("rock", "Tools for rock", {"ripper": d_ripper, "vripper": d_vripper, "vtooth": d_vtooth, "cutterbody": d_cutterbody, "cutdrum": d_cutdrum, "headbody": d_headbody, "cuthead": d_cuthead, "crusher": d_crusher, "crushjaw": d_crushjaw,
                                     "screener": d_screener, "cage": d_cage, "sifter": d_sifter, "sifter_shaft": d_sifter_shaft}),
    T("ripper", "Ripper tooth", r_ripper, lambda v: ((-.07 * dig_scale(v), -.27 * dig_scale(v), -.82 * dig_scale(v)), (rip(v)[0] + .09 * dig_scale(v), .27 * dig_scale(v), .56 * dig_scale(v))), weight=2, fields=(WEAR,), mass=lambda v: by(v, (1.5, .04), (4, .07), (9, .15), (15, .22), (20, .39), (30, .63)),
      tip=lambda v: (rip(v)[0] + .06 * dig_scale(v), 0.0, -.75 * dig_scale(v)), points=(.33, 0.0, -.94)),
    T("ripper_vibro", "Ripper that shakes", fed(r_vripper, 2, True), boxed(0, lambda v: by(v, *VRIP) - .10 * dig_scale(v), lambda v: .50 * dig_scale(v), lambda v: -.86 * dig_scale(v), lambda v: .62 * dig_scale(v)), under=0, moves=(SHAKE,), fields=(WEAR,), takes=(18.0, 60.0), weight=.6,
      mass=lambda v: by(v, (20, 2.62), (35, 3.45))),
    T("cutter_drums", "Drum cutter, two drums", fed(r_cutter, 2, True), boxed(0, lambda v: cutter(v)[0] + cutter(v)[1], lambda v: cutter(v)[3] / 2 + cutter(v)[2] + .04 * dig_scale(v), lambda v: -cutter(v)[1], lambda v: cutter(v)[1]), under=0, moves=(SPIN,), fields=(PLENTY,), takes=(3.0, 60.0),
      mass=lambda v: by(v, (3, .20), (8, .45), (14, .80), (30, 1.85), (45, 2.45))),
    T("cutter_head", "Cutter with one drum along", fed(r_head, 2, True), boxed(0, lambda v: head(v)[0] + head(v)[2] + .06 * dig_scale(v), lambda v: head(v)[1], lambda v: -head(v)[1], lambda v: head(v)[1]), under=6, moves=(HEADSPIN,), takes=(1.5, 24.0), weight=.7, mass=lambda v: by(v, (3, .15), (6, .25), (12, .41))),
    T("crusher", "Crusher bucket", fed(r_crusher, 2, True), boxed(0, lambda v: 1.26 * dig_scale(v), lambda v: wide(v, *CRUSH) / 2 + .37 * dig_scale(v), lambda v: -1.10 * dig_scale(v), lambda v: .78 * dig_scale(v)), under=0, moves=(JAW,), fields=(Number("wide", "Width of the mouth", .60, 1.60, .05),), takes=(9.0, 60.0),
      mass=lambda v: by(v, (10, 1.40), (18, 1.95), (30, 3.50)), points=(0.0, 0.0, -1.0)),
    T("screener", "Screening bucket with a drum", fed(r_screener, 2, True), boxed(0, lambda v: .22 * dig_scale(v) + 2.15 * screen_size(v)[0], lambda v: screen_size(v)[2] / 2 + .04, lambda v: -1.15 * dig_scale(v), lambda v: screen_size(v)[1] + .35 * dig_scale(v)), under=0, moves=(CAGE,), starts=HIGH, fields=(Number("wide", "Width of the scoop", .80, 1.80, .05),),
      takes=(7.0, 45.0), mass=lambda v: by(v, (8, .70), (15, 1.10), (30, 1.9)), points=(0.0, 0.0, -1.0)),
    T("screener_shafts", "Screening bucket with shafts", fed(r_sifter, 2), boxed(0, lambda v: 1.13 * dig_scale(v), lambda v: wide(v, *SHAFTS) / 2 + .29 * dig_scale(v), lambda v: -.78 * dig_scale(v), lambda v: .72 * dig_scale(v)), under=0, moves=(SIFT,), takes=(5.0, 50.0),
      fields=(Number("wide", "Width of the bucket", .60, 2.40, .05), Field("shafts", "Shafts", (Option("3", "Three", 3), Option("2", "Two", 1), Option("4", "Four", 1)))), mass=lambda v: by(v, (6, .55), (14, 1.2), (25, 2.5)), points=(0.0, 0.0, -1.0)))
