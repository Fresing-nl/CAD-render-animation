"""Excavators' tools for earth and trenches (task 0908e): cable, ditch, trapezoid and rock bucket, levelling beam, asphalt cutter, packer wheel, trench cutter.
How each is built: ``_dig.py``; sizes: ``tasks/0908/REF-excavators.md`` part 3."""
from __future__ import annotations

from ._dig import HIGH
from ._dig import (BOTH, FACE, WEAR, Bench, Field, FRONT, Move, Node, Number, Option, Ram, Rig, SIDE, T, TOP, about, bent, between, bits, boxed, bright, bucket_ears, by, cheeks, cross, dig_scale, dig_view, ears, fed, frame,  # noqa: F401
                   front, m3, math, mid, motor, np, nut, offset, pick, pieces, pinned, plain, plate, plus, prism, put, rbox, revolve, rounded, sheet, shell, solid, spin, tooth, tube, turning, wide)
from ._kit import Shape

DOWN = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)            # a tooth drawn along +x -> along -z

CABLE = ((1.5, .24), (3, .29), (5, .32), (8, .40), (11, .43), (15, .53), (20, .62), (25, .60))
DITCH = ((1, .90), (5, 1.20), (8, 1.30), (12, 1.50), (15, 1.60), (20, 1.80), (29, 2.00), (50, 2.40))
TRAP = ((3, 1.00), (8, 1.30), (14, 1.60), (22, 1.90), (35, 2.20))
ROCK = ((14, .95), (23, 1.20), (32, 1.60), (50, 1.90), (100, 2.60))
BEAM = ((5, 1.35), (10, 2.00), (24, 2.75), (33, 3.00))


# --------------------------------------------------------------------------------------------- cable bucket
def d_cable(v):
    """Deep and narrow, 0 = the end pin; ``foot`` > 0: a foot that wide under a bucket of the usual width."""
    b, (W, s, wear, foot) = Bench(v), v.sizes
    t, n = .016 * s, v.pick(18, 10, 5)
    a = np.radians(np.linspace(100, 0, n))
    if foot:
        P = [(.15 * s, -.02 * s), (.15 * s, .40 * s), *[(.62 * s + .34 * s * math.cos(q), .02 * s + .46 * s * math.sin(q)) for q in a], (.965 * s, -.40 * s)]
        Q = [(.80 * s, -.36 * s), (.80 * s, .36 * s), (1.00 * s, .44 * s), *[(1.16 * s + .34 * s * math.cos(q), .06 * s + .36 * s * math.sin(q)) for q in np.radians(np.linspace(88, 0, n))], (1.51 * s, -.44 * s)]
        shell(b, "BUCKET", "body", P, W, t)
        shell(b, "BUCKET FOOT", "body", Q, foot, t)
        L = Q
    else:
        foot = W
        L = P = [(.15 * s, -.02 * s), (.15 * s, .40 * s), (.34 * s, .50 * s), *[(1.00 * s + .42 * s * math.cos(q), .02 * s + .48 * s * math.sin(q)) for q in a], (1.43 * s, -.46 * s)]
        shell(b, "BUCKET", "body", P, W, t)
    y = min(.222, W / 2 / s - .05)
    bucket_ears(b, s, y=y)
    b.add(rbox("BUCKET BEAM", "body", (.10 * s, W, .06 * s), (.19 * s, 0, 0), .010, 1))
    x, z = L[-1]
    b.add(plate("BUCKET EDGE", bright(v, wear), [(x - .012 * s, z + .18 * s), (x + .030 * s, z + .18 * s), (x + .030 * s, z - .03 * s), (x - .002 * s, z - .05 * s)], SIDE, -foot / 2 - .010 * s, foot / 2 + .010 * s, 0))
    m = max(2, round(foot / (.21 * s)))
    for q in np.linspace(-foot / 2 + .05 * s, foot / 2 - .05 * s, m):
        if v.near:
            b.add(*(p.moved(DOWN).moved(t=(x + .010 * s, q, z - .04 * s)) for p in tooth(v, s * .92, wear)))
        else:
            b.add(rbox("BUCKET TOOTH", "castiron", (.05 * s, .08 * s, .20 * s), (x + .01 * s, q, z - .13 * s), 0, 0))
    if v.near:
        Q = np.array(L[4:-1])
        b.add(*(plate("WEAR STRIP", "castiron", np.concatenate([offset(Q, t), offset(Q, t + .014 * s)[::-1]]), SIDE, y - .03 * s, y + .03 * s, 0) for y in (-foot * .30, foot * .30)))
        b.add(*(plate("SIDE CUTTER", bright(v, wear), rounded([(x - .24 * s, z + .02 * s), (x + .02 * s, z - .05 * s), (x + .03 * s, z + .20 * s), (x - .15 * s, z + .24 * s)], .02 * s, 3), SIDE, *sorted((q * foot / 2, q * (foot / 2 + .020 * s))), 0) for q in BOTH))
    b.boxes = [((1.2 * s, W, .8 * s), (.80 * s, 0, .05 * s))]
    return b.done()


def cable_size(v):
    s = dig_scale(v)
    W = wide(v, *CABLE)
    return (round(max(1.0 * s, W * 2.2), 2), s, round(W / 1.6, 3)) if v.kind == "foot" else (max(W, round(.30 * s, 2)), s, 0.0)


def r_cable(v, base, at):
    W, s, foot = cable_size(v)
    return Rig([], [], [put("earth", "cable", (W, s, v.wear, foot), base, at)])


def cable_box(v):
    W, s, foot = cable_size(v)
    return (-.07 * s, -W / 2, -.72 * s), (1.56 * s, W / 2, .54 * s)


# --------------------------------------------------------------------------------------------- ditch bucket without cylinders
def d_grading(v):
    """Wide and shallow, no teeth, 0 = the end pin: a box beam along its back, a bolted edge that can be turned round, holes for the water."""
    b, (W, s, wear, holes) = Bench(v), v.sizes
    t = .014 * s
    a = np.radians(np.linspace(97, 0, v.pick(18, 9, 4)))
    P = [(.16 * s, -.06 * s), (.155 * s, .38 * s), *[(.44 * s + .36 * s * math.cos(q), .08 * s + .38 * s * math.sin(q)) for q in a], (.82 * s, -.44 * s)]
    shell(b, "BUCKET", "body", P, W, t)
    bucket_ears(b, s)
    b.add(plate("BUCKET BEAM", "body", rounded([(.05 * s, .24 * s), (.20 * s, .20 * s), (.36 * s, .42 * s), (.34 * s, .505 * s), (.13 * s, .44 * s)], .025 * s, v.pick(4, 2, 1)), SIDE, -W * .46, W * .46, .004 * s if v.near else 0),
          tube("BUCKET LIP", "body", [(.155 * s, -W / 2 + .004, -.06 * s), (.155 * s, W / 2 - .004, -.06 * s)], .032 * s, v.pick(14, 8, 4)))
    x, z = P[-1]
    b.add(plate("BUCKET EDGE", bright(v, wear), [(x - .010 * s, z + .17 * s), (x + .018 * s, z + .17 * s), (x + .018 * s, z - .05 * s), (x - .002 * s, z - .07 * s)], SIDE, -W / 2 - .012 * s, W / 2 + .012 * s, 0))
    c = [(x - .32 * s, z + .10 * s), (x - .02 * s, z - .05 * s), (x + .012 * s, z - .05 * s), (x + .012 * s, z + .26 * s), (x - .06 * s, z + .30 * s)]
    b.add(*(plate("SIDE CUTTER", bright(v, wear), rounded(c, .02 * s, 3), SIDE, *sorted((q * W / 2, q * (W / 2 + .018 * s))), 0) for q in BOTH))
    if v.near:
        Q = np.array(P[3:-1])
        for y in np.linspace(-W * .40, W * .40, max(4, round(W / (.40 * s)))):
            b.add(plate("BUCKET RIB", "body", np.concatenate([offset(Q, t), offset(Q, t + .028 * s)[::-1]]), SIDE, y - .012 * s, y + .012 * s, 0))
        b.add(*(nut((x + .018 * s, y, z + .07 * s), .015 * s) for y in np.linspace(-W * .45, W * .45, max(6, round(W / (.20 * s))))))
        if holes:
            b.add(*(tube("DRAIN HOLE", "dark", [(x - .010 * s - t, y, q * s), (x + .009 * s, y, q * s)], .024 * s, v.pick(14, 8, 4)) for y in np.linspace(-W * .40, W * .40, max(5, round(W / (.22 * s)))) for q in (-.08, .04)))
    b.boxes = [((.65 * s, W, .8 * s), (.48 * s, 0, 0))]
    return b.done()


def r_grading(v, base, at):
    s = dig_scale(v)
    return Rig([], [], [put("earth", "grading", (wide(v, *DITCH), s, v.wear, int(v.holes == "yes")), base, at)])


# --------------------------------------------------------------------------------------------- trapezoid
def d_trapezoid(v):
    """The ditch in its final shape: narrow below, sides that lean out; open to -z. 0 = the end pin."""
    b, (W, w, H, s, wear) = Bench(v), v.sizes
    x0, x1 = .15 * s, .15 * s + H
    t = .016 * s

    def scoop(d):
        k = (W - w) / 2 / H                                           # how far a side leans out
        e = d * math.hypot(1, k)
        top = cross([(x0 - (.02 if d else 0) + d * 1.0, -W / 2 + e - (0 if d else 0)), (x1 - d, -w / 2 + e - d * k), (x1 - d, w / 2 - e + d * k), (x0 - (.02 if d else 0) + d * 1.0, W / 2 - e)])
        back = .46 * s - d
        a = np.radians(np.linspace(92, 0, v.pick(18, 10, 4)))
        r = min(.40 * s, H * .55) - d
        side = [(x0 + d, -.42 * s - (.05 if d else 0)), (x0 + d, back), *[(x1 - d - r + r * math.cos(q), back - r + r * math.sin(q)) for q in a], (x1 - d, -.42 * s - (.05 if d else 0))]
        return prism(top, TOP, -s, s) ^ prism(cross(side), SIDE, -W, W)
    b.add(solid("BUCKET", "body", scoop(0) - scoop(t), 38))
    bucket_ears(b, s)
    k = (W - w) / 2 / H
    z = -.42 * s
    b.add(rbox("BUCKET BEAM", "body", (.09 * s, W * .97, .10 * s), (.17 * s, 0, .30 * s), .010 * s, 1), rbox("BUCKET BEAM", "body", (.07 * s, W * .97, .07 * s), (.17 * s, 0, -.12 * s), .010 * s, 1))
    m = bright(v, wear)
    d = .024 * s
    for q in BOTH:                                                    # the edge round its open side: two that lean, one below
        o = [(x0 + .02 * s, q * (W / 2 - .02 * s * k)), (x1 + .004 * s, q * w / 2), (x1 + .004 * s, q * (w / 2 + d)), (x0 + .02 * s, q * (W / 2 + d - .02 * s * k))]
        b.add(plate("BUCKET EDGE", m, o, TOP, z - .06 * s, z + .12 * s, 0))
    b.add(rbox("BUCKET EDGE", m, (d, w + 2 * d, .18 * s), (x1 + d / 2, 0, z + .03 * s), .003, 1))
    if v.near:
        L = math.hypot(H, (W - w) / 2)
        for q in BOTH:
            for f in np.linspace(.18, .88, max(3, round(L / (.24 * s)))):
                b.add(nut((x0 + H * f, q * (W / 2 - H * f * k + d), z + .06 * s), .014 * s, "y") if q > 0 else nut((x0 + H * f, q * (W / 2 - H * f * k + d) - .011 * s, z + .06 * s), .014 * s, "y"))
        b.add(*(plate("BUCKET RIB", "body", rounded([(x0 + H * .10, .44 * s), (x0 + H * .55, .455 * s), (x0 + H * .55, .50 * s), (x0 + H * .10, .50 * s)], .01 * s, 2), SIDE, y - .012 * s, y + .012 * s, 0) for y in (-w * .42, 0, w * .42)))
    b.boxes = [((H, (W + w) / 2, .8 * s), (x0 + H / 2, 0, .02 * s))]
    return b.done()


def trap_size(v):
    """(over all above, below, deep, scale)"""
    s, W = dig_scale(v), wide(v, *TRAP)
    w = round(max(.30, W * .30), 2)
    return W, w, round((W - w) / 2 / {"45": 1.0, "34": 1.5}[v.sides], 3) if v.sides == "45" else round((W - w) / 2 / 1.0 * .67, 3), s


def r_trapezoid(v, base, at):
    W, w, H, s = trap_size(v)
    return Rig([], [], [put("earth", "trapezoid", (W, w, H, s, v.wear), base, at)])


def trap_box(v):
    W, _w, H, s = trap_size(v)
    return (-.07 * s, -W / 2 - .03 * s, -.50 * s), (.18 * s + H, W / 2 + .03 * s, .54 * s)


# --------------------------------------------------------------------------------------------- rock bucket
def d_rock(v):
    """Thick edges, long teeth with shields between them, wings, wear strips all round, shoes on its corners."""
    b, (W, s, wear) = Bench(v), v.sizes
    t = .026 * s
    P = dig_view(s, v.pick(18, 10, 5))
    shell(b, "BUCKET", "body", P, W, t)
    bucket_ears(b, s, t=.05)
    x, z = P[-1]
    m = bright(v, wear)
    b.add(rbox("BUCKET BEAM", "body", (.12 * s, W, .10 * s), (.19 * s, 0, .0), .014 * s, 1), plate("BUCKET EDGE", m, [(x - .022 * s, z + .24 * s), (x + .040 * s, z + .24 * s), (x + .040 * s, z - .04 * s), (x - .002 * s, z - .07 * s)], SIDE, -W / 2 - .03 * s, W / 2 + .03 * s, 0))
    b.add(*(plate("CHEEK RIM", "body", [(.15 * s, -.036 * s), (x, z - .010), (x, z + .15 * s), (.15 * s, .08 * s)], SIDE, *sorted((q * (W / 2 - .03 * s), q * (W / 2 + .022 * s))), 0) for q in BOTH))
    n = max(3, round(W / (.30 * s)))
    ys = np.linspace(-W / 2 + .06 * s, W / 2 - .06 * s, n)
    for y in ys:
        if v.near:
            b.add(*(p.moved(DOWN).moved(t=(x + .012 * s, y, z - .06 * s)) for p in tooth(v, 1.45 * s, wear)))
        else:
            b.add(rbox("BUCKET TOOTH", "castiron", (.08 * s, .12 * s, .30 * s), (x + .01 * s, y, z - .20 * s), 0, 0))
    if v.near:
        for y in (ys[1:] + ys[:-1]) / 2:                              # the shields between the teeth
            b.add(plate("LIP SHIELD", "castiron", [(x - .034 * s, z + .06 * s), (x + .055 * s, z + .10 * s), (x + .055 * s, z - .05 * s), (x + .010 * s, z - .15 * s), (x - .034 * s, z - .05 * s)], SIDE, y - .062 * s, y + .062 * s, .006 * s))
        Q = np.array(P[3:-1])
        for y in np.linspace(-W * .40, W * .40, max(4, round(W / (.24 * s)))):
            b.add(plate("WEAR STRIP", "castiron", np.concatenate([offset(Q, t), offset(Q, t + .024 * s)[::-1]]), SIDE, y - .045 * s, y + .045 * s, 0))
        for q in BOTH:
            for f in (.30, .55, .80):                                 # wear bars on its cheeks
                p = np.array([.15 * s, .0]) * (1 - f) + np.array([x, z]) * f
                b.add(rbox("CHEEK WEAR BAR", "castiron", (.05 * s, .020 * s, .26 * s), (p[0] - .06 * s, q * (W / 2 + .009 * s), p[1] + .30 * s), .005 * s, 1))
            b.add(plate("SIDE WING", m, rounded([(x - .36 * s, z + .02 * s), (x + .01 * s, z - .16 * s), (x + .05 * s, z + .24 * s), (x - .20 * s, z + .28 * s)], .02 * s, 3), SIDE, *sorted((q * (W / 2 + .022 * s), q * (W / 2 + .060 * s))), .004 * s))
            for a in (18, 40, 62):                                    # shoes round the two lower corners
                r = math.radians(a)
                c = np.array([.68 * s + (.48 * s + t + .034 * s) * math.cos(r), .02 * s + (.50 * s + t + .034 * s) * math.sin(r)])
                b.add(rbox("HEEL SHOE", "castiron", (.075 * s, .13 * s, .15 * s), (0, 0, 0), .014 * s, 1).moved(about(-r)).moved(t=(c[0], q * (W / 2 - .02 * s), c[1])))
    b.boxes = [((.9 * s, W, .8 * s), (.68 * s, 0, .05 * s))]
    return b.done()


def r_rock(v, base, at):
    s = dig_scale(v)
    return Rig([], [], [put("earth", "rock", (wide(v, *ROCK), s, v.wear), base, at)])


# --------------------------------------------------------------------------------------------- levelling beam
def beam_size(v):
    """(wide, from front to rear, high, roller's radius, scale)"""
    s = dig_scale(v)
    return wide(v, *BEAM), round(max(.62, min(1.0, 1.0 * s + .10)), 2), by(v, (5, .275), (14, .33), (33, .39)), by(v, (5, .089), (14, .105), (33, .122), step=.001), s


def d_beam(v):
    """A frame of two cross beams with blades below, tied by four; 0 = the head plate's front, along the stick is down."""
    b, (W, D, H, r, s) = Bench(v), v.sizes
    frame(b, s, .20 * s, .13 * s, .24, "body")
    zf = D / 2 - .05
    y0 = W / 2
    top = .10 * s
    for q in BOTH:
        o = [(top, q * zf - .045), (top, q * zf + .045), (H * .74, q * zf + .035), (H * .74, q * zf - .035)]
        b.add(plate("BEAM RAIL", "body", rounded(o, .012, v.pick(3, 2, 1)), SIDE, -y0, y0, .003 if v.near else 0))
        e = q * (zf + .048)
        b.add(plate("BEAM BLADE", "steel", [(H * .55, e - .010), (H * .55, e + .010), (H - .012, e + .010), (H, e - .004), (H, e - .010)], SIDE, -y0 - .004, y0 + .004, 0))
        if v.near:
            b.add(*(rbox("BLADE BOLT", "castiron", (.024, .024, .012), (H * .66, y, e + q * .012), .003, 1) for y in np.linspace(-y0 * .92, y0 * .92, max(6, round(W / .22)))))
    low = max(H - 1.96 * r - .014, top + .02)                         # over the rollers
    for y in (-W * .30, -W * .10, W * .10, W * .30):
        b.add(rbox("BEAM TIE", "body", (low - top, .06, 2 * zf - .06), ((low + top) / 2, y, 0), .006, 1))
    b.add(rbox("BEAM DECK", "body", (.012, min(.62 * s + .2, W * .55), D * .60), (top + .006, 0, 0), .003, 1))
    for q in BOTH:                                                    # the end plates hold both rollers
        o = rounded([(top + .02, -zf + .02), (H - r * 1.1, -zf + .10), (H - r * .72, -zf + .16 + r), (H - r * .72, zf - .16 - r), (H - r * 1.1, zf - .10), (top + .02, zf - .02)], .03, v.pick(4, 2, 1))
        b.add(plate("BEAM END", "body", o, SIDE, *sorted((q * (y0 - .016), q * y0)), 0))
        b.add(*(plate("LEVEL MARK", "yellow_hose", [(top + .03, z - .10), (top + .06, z - .10), (top + .06, z + .10), (top + .03, z + .10)], SIDE, *sorted((q * y0, q * (y0 + .003))), 0) for z in (0,)))
    b.boxes.append(((H, W, D), (H / 2, 0, 0)))
    return b.done()


def d_roller(v):
    """A smooth roller about y, its middle at 0."""
    b, (r, L) = Bench(v), v.sizes
    n = v.pick(40, 24, 9)
    b.add(revolve("ROLLER", "steel", [(0, -L / 2), (r * .30, -L / 2), (r * .30, -L / 2 + .012), (r * .90, -L / 2 + .012), (r * .90, -L / 2), (r, -L / 2 + .006), (r, L / 2 - .006), (r * .90, L / 2), (r * .90, L / 2 - .012), (r * .30, L / 2 - .012), (r * .30, L / 2), (0, L / 2)], n))
    b.add(tube("ROLLER PIN", "castiron", [(0, -L / 2 - .024, 0), (0, L / 2 + .024, 0)], r * .22, v.pick(14, 8, 4)))
    b.boxes.append(((1.8 * r, L, 1.8 * r), (0, 0, 0)))
    return b.done()


def d_wing(v):
    """A wing at the left end of the beam, folded out; 0 = its hinge."""
    b, (L, D, H) = Bench(v), v.sizes
    zf = D / 2 - .05
    for q in BOTH:
        b.add(rbox("WING RAIL", "body", (H * .42, L - .012, .06), (H * .30, L / 2 + .006, q * zf), .008, 1), rbox("WING BLADE", "steel", (H * .40, L - .012, .016), (H * .56, L / 2 + .006, q * (zf + .036)), .002, 1))
    b.add(rbox("WING TIE", "body", (H * .30, .05, 2 * zf), (H * .28, L - .04, 0), .006, 1), rbox("WING TIE", "body", (H * .30, .04, 2 * zf), (H * .28, .035, 0), .006, 1))
    b.add(tube("WING PIN", "steel", [(0, 0, -zf - .03), (0, 0, zf + .03)], .016, v.pick(14, 8, 4)), *(rbox("WING LUG", "body", (H * .22, .05, .03), (H * .06, .02, q * (zf - .05)), .004, 1) for q in BOTH))
    b.boxes.append(((H * .5, L, D), (H * .3, L / 2, 0)))
    return b.done()


def r_beam(v, base, at):
    W, D, H, r, s = beam_size(v)
    wing = round(min(.45, .20 * W), 2) if v.wings == "yes" else 0.0
    M = round(W - 2 * wing, 3) if wing else W
    C = front(at, s)
    zr = D / 2 - .05 - .10 - r
    N = [turning(f"roller_{n}", f"{n[:1].upper() + n[1:]} roller", base, plus(C, H - r * .96, 0, q * zr), move="roll_on") for n, q in (("front", 1), ("rear", -1))]
    Q = [plain(s, base, at), put("earth", "beam", (M, D, H, r, s), base, C), *(put("earth", "roller", (r, M - .034), n.id, n.at) for n in N)]
    moves = [ROLL]
    if wing:
        moves.append(WINGS)
        for q, n in ((1, "left"), (-1, "right")):
            P = plus(C, .10 * s + .02, q * (M / 2 + .004), 0)
            N.append(Node(f"wing_{n}", f"{n[:1].upper() + n[1:]} wing", base, P, "z", lambda p, _a, q=q: q * p["wings"]))
            Q.append(put("earth", "wing", (wing, D, H), f"wing_{n}", P, q))
    return Rig(moves, N, Q)


ROLL, WINGS = spin("Rollers turned", "roll_on"), Move("wings", "Wings folded up", 0.0, 100.0)


# --------------------------------------------------------------------------------------------- packer wheel and asphalt cutter
def packer_size(v):
    """(wide, radius over its feet, scale)"""
    return wide(v, (5, .40), (8, .61), (20, .915), (50, 1.10)), round(by(v, (3, .52), (5, .62), (8, .75), (12, .92), (25, 1.10), (50, 1.30)) / 2, 3), dig_scale(v)


def d_fork(v):
    """What holds a wheel: a beam under the head plate and two arms down to its axle at ``x``; ``half`` = to the outer side of an arm."""
    b, (s, half, x, k) = Bench(v), v.sizes
    t = .035 * s * k
    b.add(rbox("TOOL FOOT", "body", (.05 * s, 2 * half, .46 * s), (.025 * s, 0, 0), .010 * s, 1))
    o = rounded([(.0, -.22 * s), (.10 * s, -.22 * s), (x, -.10 * s * k), (x + .11 * s * k, 0), (x, .10 * s * k), (.10 * s, .22 * s), (.0, .22 * s)], [0, .06 * s, .08 * s, .09 * s, .08 * s, .06 * s, 0], v.pick(6, 3, 1))
    cheeks(b, "WHEEL ARM", "body", o, half, t, .004 * s)
    b.add(*(tube("ARM BOSS", "castiron", [(x, q * (half - .002), 0), (x, q * (half + .025 * s), 0)], .085 * s * k, v.pick(24, 14, 6)) for q in BOTH))
    if v.near:
        b.add(*(plate("ARM RIB", "body", [(.05 * s, -.02 * s), (.05 * s, .02 * s), (x * .62, .012 * s), (x * .62, -.012 * s)], SIDE, *sorted((q * half, q * (half + .03 * s))), 0) for q in BOTH))
    if v.close:
        b.add(*(nut((x, q * (half + .025 * s) - (.010 * s if q < 0 else 0), 0), .030 * s * k, "y") for q in BOTH))
    b.boxes.append(((x, 2 * half, .3 * s), (x / 2, 0, 0)))
    return b.done()


def d_packer(v):
    """The wheel about y: a drum between two rims, rows of feet that taper, a scraper's room between them. 0 = its middle."""
    b, (W, R, s, rings) = Bench(v), v.sizes
    h = R * .27
    r = R - h
    n = v.pick(48, 28, 9)
    d = W / 2
    b.add(revolve("PACKER DRUM", "castiron", [(0, -d * .55), (r * .45, -d * .55), (r * .50, -d * .92), (r - .02 * s, -d * .92), (r - .02 * s, -d), (r, -d), (r, d), (r - .02 * s, d), (r - .02 * s, d * .92), (r * .50, d * .92), (r * .45, d * .55), (0, d * .55)], n, angle=35))
    b.add(tube("WHEEL PIN", "steel", [(0, -d - .045 * s, 0), (0, d + .045 * s, 0)], .055 * s, v.pick(20, 12, 5)))
    m = 11 if v.near else 7
    ys = [(k - (rings - 1) / 2) * W / rings for k in range(int(rings))]
    fw = W / rings * (.62 if rings > 1 else .80)
    for k, y in enumerate(ys):
        for i in range(m):
            a = 2 * math.pi * (i + .5 * (k % 2)) / m
            foot = rbox("PACKER FOOT", "steel", (h * 1.12, fw, R * .27), (r + h * .44, y, 0), .012 * s if v.near else 0, 1, taper=lambda V: V * np.stack([np.ones(len(V)), 1 - .28 * (V[:, 0] / h > 0), 1 - .30 * (V[:, 0] / h > 0)], 1))
            b.add(foot.moved(about(a)))
    if v.near:
        b.add(*(rbox("DRUM RIB", "castiron", (r * .46, .02 * s, .03 * s), (r * .70, q * d * .925, 0), .003, 1).moved(about(a)) for q in BOTH for a in np.radians(range(0, 360, 60))))
    b.boxes.append(((1.6 * R, W, 1.6 * R), (0, 0, 0)))
    return b.done()


def r_packer(v, base, at):
    W, R, s = packer_size(v)
    x = round(R + .12 * s, 3)
    k = round(min(1.0, R / .40), 3)
    P = front(at, s, x)
    half = round(W / 2 + .025 * s + .035 * s * k, 4)
    rings = {"one": 1, "two": 2, "three": 3}[v.rings]
    return Rig([PACK], [turning("packer", "Packer wheel", base, P, move="wheel_on")], [plain(s, base, at), put("earth", "fork", (s, half, x, k), base, front(at, s)), put("earth", "scraper", (s, W, R, x, rings), base, front(at, s)), put("earth", "packer", (W, R, s, rings), "packer", P)])


def d_scraper(v):
    """Fingers that keep the ground from sticking between the feet: a bar across behind the wheel."""
    b, (s, W, R, x, rings) = Bench(v), v.sizes
    r = R * .73
    b.add(rbox("SCRAPER BAR", "black", (.05 * s, W + .06 * s, .05 * s), (.09 * s, 0, .13 * s), .006, 1))
    if v.near and rings > 1:
        for k in range(int(rings) - 1):
            y = (k + 1 - rings / 2) * W / rings
            a = math.asin(min(.9, .13 * s / (R * .9)))
            b.add(plate("SCRAPER", "steel", [(.09 * s, .10 * s), (.09 * s, .16 * s), (x - (r + .02) * math.cos(a), .15 * s), (x - (r + .02) * math.cos(a), .11 * s)], SIDE, y - W / rings * .10, y + W / rings * .10, 0))
    return b.done()


PACK = spin("Wheel turned", "wheel_on")


def cutter_size(v):
    """(radius, scale)"""
    return .185 if v.lifts <= 6 else .235, dig_scale(v)


def d_disc(v):
    """A cutting disc about y with an edge on one side, 0 = its middle."""
    b, (R, s) = Bench(v), v.sizes
    b.add(revolve("CUTTING DISC", "steel", [(0, -.012), (R * .80, -.012), (R, .0), (R * .985, .004), (R * .80, .010), (0, .010)], v.pick(64, 40, 12), angle=12), tube("DISC HUB", "castiron", [(0, -.045, 0), (0, .045, 0)], R * .33, v.pick(28, 16, 6)))
    if v.near:
        b.add(*(nut((R * .24 * math.cos(a), .045, R * .24 * math.sin(a)), R * .055, "y") for a in np.radians(range(0, 360, 60))))
    b.add(tube("DISC PIN", "steel", [(0, -.075, 0), (0, .075, 0)], R * .12, v.pick(16, 10, 5)))
    b.boxes.append(((1.7 * R, .03, 1.7 * R), (0, 0, 0)))
    return b.done()


def r_edge(v, base, at):
    R, s = cutter_size(v)
    x = round(.10 * s + R * .90, 3)
    P = front(at, s, x)
    return Rig([PACK], [turning("disc", "Cutting disc", base, P, move="wheel_on")], [plain(s, base, at), put("earth", "fork", (s, round(.055 + .030 * s, 4), x, round(max(.35, R / .42), 3)), base, front(at, s)), put("earth", "disc", (R, s), "disc", P)])


# --------------------------------------------------------------------------------------------- trench cutter
def trench_size(v):
    """(how deep, how wide, scale)"""
    return v.deep if v.deep is not None else by(v, (3, .60), (8, .95), (18, 1.40), (25, 1.60), (35, 2.00), step=.05), wide(v, (3, .15), (8, .22), (18, .28), (30, .35)), dig_scale(v)


def trench_way(L, s):
    """The chain's two wheels on the plate's frame: (upper x, its radius, lower x, its radius)."""
    r = .150 * s + .03
    return .43 * s, r, .43 * s + L, r * .72


def chain_path(L, s, run=0.0, n=0):
    """Points round the bar at even steps: up one side, down the other, from the plate's front middle; and the pitch."""
    x0, r0, x1, r1 = trench_way(L, s)
    e = math.asin((r0 - r1) / (x1 - x0))                              # the straight sides close in towards the tip
    A0, A1 = math.pi / 2 - e, -(math.pi / 2 - e)
    straight = (x1 - x0) * math.cos(e)
    arc1, arc0 = r1 * (A0 - A1), r0 * (2 * math.pi - (A0 - A1))
    whole = 2 * straight + arc1 + arc0
    n = n or 2 * round(whole / (.115 * s + .02) / 2)

    def at(d):
        d %= whole
        if d < straight:                                              # down the front side (+z)
            t = d / straight
            p, q = np.array([x0 + r0 * math.cos(A0), r0 * math.sin(A0)]), np.array([x1 + r1 * math.cos(A0), r1 * math.sin(A0)])
            return p + (q - p) * t, A0
        d -= straight
        if d < arc1:
            a = A0 - d / r1
            return np.array([x1 + r1 * math.cos(a), r1 * math.sin(a)]), a
        d -= arc1
        if d < straight:
            t = d / straight
            p, q = np.array([x1 + r1 * math.cos(A1), r1 * math.sin(A1)]), np.array([x0 + r0 * math.cos(A1), r0 * math.sin(A1)])
            return p + (q - p) * t, A1
        a = A1 - (d - straight) / r0
        return np.array([x0 + r0 * math.cos(a), r0 * math.sin(a)]), a
    return [at(run + whole * i / n) for i in range(n)], whole / n


def d_trenchframe(v):
    b, (L, W, s) = Bench(v), v.sizes
    x0, r0, x1, r1 = trench_way(L, s)
    frame(b, s, .23 * s, .30 * s, .25, "body")
    y = W / 2 + .035 * s
    b.add(rbox("TRENCHER GEARBOX", "body", (.13 * s, 2 * y + .05 * s, .24 * s), (.095 * s, 0, 0), .02 * s, 2), *(plate("TRENCHER CHEEK", "body", rounded([(.05 * s, -.12 * s), (x0 + .10 * s, -.10 * s), (x0 + .14 * s, 0), (x0 + .10 * s, .10 * s), (.05 * s, .12 * s)], .05 * s, v.pick(5, 3, 1)), SIDE, *sorted((q * y, q * (y + .03 * s))), 0) for q in BOTH))
    motor(b, (x0, y + .03 * s, 0), .10 * s, .20 * s)
    b.add(tube("TRENCHER PIN", "steel", [(x0, -y - .03 * s, 0), (x0, y + .03 * s, 0)], .05 * s, v.pick(16, 10, 5)))
    k = r1 * .78
    b.add(plate("TRENCHER BAR", "castiron", rounded([(x0 + r0 * 1.02, -k), (x1 - r1 * 1.06, -k * .8), (x1 - r1 * 1.06, k * .8), (x0 + r0 * 1.02, k)], .01, 2), SIDE, -.022 * s - .008, .022 * s + .008, .003 if v.near else 0),
          *(plate("BAR NOSE", "castiron", rounded([(x1 - r1 * 1.7, -k * .7), (x1, -k * .7), (x1 + r1 * .35, 0), (x1, k * .7), (x1 - r1 * 1.7, k * .7)], .02 * s, 3), SIDE, *sorted((q * (.021 * s + .005), q * (.031 * s + .010))), 0) for q in BOTH))
    # the foot it slides on, and the shield over the side that comes up
    zf = -(r0 + .16 * s)
    b.add(plate("TRENCHER SLEDGE", "body", rounded([(x0 + .22 * s, zf + .02 * s), (x0 + .22 * s, zf - .52 * s), (x0 + .14 * s, zf - .62 * s), (x0 + .12 * s, zf - .62 * s), (x0 + .20 * s, zf - .52 * s), (x0 + .20 * s, zf + .02 * s)], .01 * s, 2), SIDE, -y - .13 * s, y + .13 * s, 0),
          *(plate("SLEDGE ARM", "body", rounded([(.06 * s, -.10 * s), (.12 * s, -.24 * s), (x0 + .21 * s, zf - .40 * s), (x0 + .21 * s, zf + .01 * s), (x0 - .02 * s, -.10 * s)], .03 * s, 2), SIDE, *sorted((q * (y + .03 * s), q * (y + .055 * s))), 0) for q in BOTH))
    b.boxes += [((L, .05, 2 * r1), (x0 + L / 2, 0, 0)), ((.35 * s, 2 * y, .3 * s), (.2 * s, 0, 0))]
    return b.done()


def d_sprocket(v):
    b, (R, W, s) = Bench(v), v.sizes
    n = 9
    o = []
    for i in range(n):
        for f, r in ((-.34, .84), (-.16, 1.0), (.16, 1.0), (.34, .84)):
            a = 2 * math.pi * (i + f) / n
            o.append((R * r * math.cos(a), R * r * math.sin(a)))
    b.add(plate("SPROCKET", "steel", o, SIDE, -.018 * s - .004, .018 * s + .004, 0), tube("SPROCKET BOSS", "castiron", [(0, -W * .42, 0), (0, W * .42, 0)], R * .45, v.pick(20, 12, 6)))
    return b.done()


def d_trenchchain(v):
    """The cutting chain where it is now: links, and on every second one a plate with a bit to the left, the right or both."""
    b, (L, W, s, run) = Bench(v), v.sizes
    P, pitch = chain_path(L, s, run)
    h = .030 * s + .008
    for i, ((x, z), a) in enumerate(P):
        M = np.array([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]])                 # x = out, z = along
        out = []
        if v.near or i % 2 == 0:
            out.append(rbox("CHAIN LINK", "castiron", (h, .05 * s + .012, pitch * (.92 if v.near else 1.9)), (h * .3, 0, 0), .004 if v.close else 0, 1))
        if i % 2 == 0:
            k = (i // 2) % 3
            w = W / 2
            side = (0.0, 1.0, -1.0)[k]
            out.append(rbox("BIT PLATE", "castiron", (.014 * s + .004, W * (.80 if k == 0 else .62), pitch * .80), (h * .85, side * W * .16, 0), .003, 1))
            if v.near:
                for y in ((-w * .30, w * .30) if k == 0 else (side * w * .55, side * w * .90)):
                    out.append(plate("TRENCH BIT", "steel", [(h * .8, -pitch * .30), (h * .8 + .075 * s + .01, pitch * .02), (h * .8 + .070 * s + .01, pitch * .22), (h * .8, pitch * .36)], SIDE, y - .018 * s - .003, y + .018 * s + .003, 0))
        b.add(*(p.moved(M).moved(t=(x, 0, z)) for p in out))
    return b.done()


def r_trencher(v, base, at):
    from ._kit import Put
    from ..machine_parts._kit import Line
    L, W, s = trench_size(v)
    x0, r0, x1, r1 = trench_way(L, s)
    C = front(at, s)
    pitch = chain_path(L, s)[1]
    N = [turning("sprocket", "Drive wheel of the chain", base, plus(C, x0), move="chain_on", way=360 / (2 * math.pi * r0) * pitch * 6),
         turning("nose", "Lower wheel of the chain", base, plus(C, x1), move="chain_on", way=360 / (2 * math.pi * r1) * pitch * 6)]
    Q = [plain(s, base, at), put("earth", "trenchframe", (L, W, s), base, C), put("earth", "sprocket", (round(r0 * .96, 4), W, s), "sprocket", plus(C, x0)), put("earth", "sprocket", (round(r1 * .96, 4), W * .7, s), "nose", plus(C, x1))]
    del Put
    chain = Line("trench_chain", "Cutting chain", base, lambda _at, p: [C, (round(p["chain_on"] * pitch * 6, 4), 0.0, 0.0)], "trench_chain", {"sizes": (L, W, s)}, False)
    return Rig([CHAIN], N, Q, [], [chain])


def d_chain_at(v):
    """The chain on its place: ``points`` = (the middle of the head plate's front, (how far it has run, 0, 0))."""
    from types import SimpleNamespace
    C, (run, *_r) = v.points[0], v.points[1]
    L, W, s = v.sizes
    q = SimpleNamespace(sizes=(L, W, s, run), near=v.near, close=v.close, pick=v.pick)
    m = d_trenchchain(q)
    m.parts = [p.moved(t=C) for p in m.parts]
    return m


CHAIN = Move("chain_on", "Chain run on (rounds of six links)", 0.0, 1.0, "", .01)


def tip(x, z=0.0):
    return lambda v: (x * dig_scale(v), 0.0, z * dig_scale(v))


FOOT = Field("kind", "Shape", (Option("deep", "Narrow all the way", 3), Option("foot", "A narrow foot under a wider bucket", 1)))
MODULES = (
    pieces("earth", "Tools for earth", {"cable": d_cable, "grading": d_grading, "trapezoid": d_trapezoid, "rock": d_rock, "beam": d_beam, "roller": d_roller, "wing": d_wing, "fork": d_fork, "packer": d_packer, "scraper": d_scraper, "disc": d_disc,
                                       "trenchframe": d_trenchframe, "sprocket": d_sprocket}),
    Shape("trench_chain", "Cutting chain", d_chain_at, asks=("points", "sizes")),
    T("cable", "Cable bucket, deep and narrow", r_cable, cable_box, weight=2, fields=(Number("wide", "Width of the bucket", .20, .90, .01), FOOT, WEAR), fits=between(*CABLE, what="A cable bucket"), mass=lambda v: by(v, (1.5, .025), (3, .055), (8, .095), (15, .30), (20, .34), (50, .9)),
      tip=lambda v: ((1.52 if v.kind == "foot" else 1.44) * dig_scale(v), 0.0, -.68 * dig_scale(v)), points=(0.0, 0.0, -1.0)),
    T("grading", "Ditch bucket", r_grading, lambda v: ((-.07 * dig_scale(v), -wide(v, *DITCH) / 2, -.52 * dig_scale(v)), (.84 * dig_scale(v), wide(v, *DITCH) / 2, .54 * dig_scale(v))), weight=4,
      fields=(Number("wide", "Width of the bucket", .60, 3.20, .05), Field("holes", "Holes for the water", (Option("no", "No", 2), Option("yes", "Yes", 1))), WEAR), fits=between(*DITCH, what="A ditch bucket"), mass=lambda v: by(v, (1, .05), (5, .17), (8, .23), (12, .415), (20, 1.0), (29, 1.49)), tip=tip(.83, -.51), points=(0.0, 0.0, -1.0)),
    T("trapezoid", "Trapezoid bucket", r_trapezoid, trap_box, fields=(Number("wide", "Width above", .80, 3.00, .05), Field("sides", "Sides", (Option("45", "45°", 2), Option("34", "1 : 1.5, flatter", 1))), WEAR), fits=between(*TRAP, what="A trapezoid bucket"),
      takes=(2.5, 60.0), mass=lambda v: by(v, (3, .15), (8, .30), (22, 1.1), (50, 2.4)), tip=lambda v: (trap_size(v)[2] + .16 * dig_scale(v), 0.0, -.48 * dig_scale(v)), points=(0.0, 0.0, -1.0)),
    T("rock_bucket", "Rock bucket", r_rock, lambda v: ((-.07 * dig_scale(v), -wide(v, *ROCK) / 2 - .06 * dig_scale(v), -.82 * dig_scale(v)), (1.25 * dig_scale(v), wide(v, *ROCK) / 2 + .06 * dig_scale(v), .54 * dig_scale(v))), under=0,
      fields=(Number("wide", "Width of the bucket", .60, 3.20, .05), WEAR), fits=between(*ROCK, what="A rock bucket"), takes=(12.0, 1000.0), mass=lambda v: by(v, (14, .70), (23, 1.5), (32, 2.3), (50, 3.6), (100, 8.0)), tip=tip(1.18, -.80), points=(0.0, 0.0, -1.0)),
    T("level_beam", "Levelling beam with rollers", r_beam, boxed(0.0, lambda v: beam_size(v)[2] + .01, lambda v: beam_size(v)[0] / 2, lambda v: -beam_size(v)[1] / 2 - .02, lambda v: beam_size(v)[1] / 2 + .02), moves=(ROLL, WINGS),
      fields=(Number("wide", "Width of the beam", 1.00, 3.60, .05), Field("wings", "Wings at its ends that fold up", (Option("no", "No", 1), Option("yes", "Yes", 1)))), fits=between(*BEAM, what="A levelling beam"), gripper=False, takes=(4.0, 35.0),
      needs=(("tilts", "A levelling beam lies flat only under something that tilts and turns: choose a tiltrotator too"),), mass=lambda v: by(v, (5, .16), (10, .38), (24, .55), (33, .645))),
    T("packer_wheel", "Packer wheel", r_packer, boxed(0.0, lambda v: 2 * packer_size(v)[1] + .13 * dig_scale(v), lambda v: packer_size(v)[0] / 2 + .09 * dig_scale(v), lambda v: -packer_size(v)[1], lambda v: packer_size(v)[1]), moves=(PACK,), under=10,
      fields=(Number("wide", "Width of the wheel", .25, 1.50, .01), Field("rings", "Rings of feet", (Option("three", "Three", 2), Option("two", "Two", 2), Option("one", "One", 1)))), fits=between((5, .40), (8, .61), (20, .915), (50, 1.10), least=.45, what="A packer wheel"), takes=(3.0, 60.0),
      mass=lambda v: by(v, (5, .35), (8, .60), (20, 1.27), (50, 2.2))),
    T("asphalt_cutter", "Asphalt cutter, a disc", r_edge, boxed(0.0, lambda v: .10 * dig_scale(v) + 1.9 * cutter_size(v)[0], .12, lambda v: -cutter_size(v)[0], lambda v: cutter_size(v)[0]), moves=(PACK,), takes=(1.0, 24.0), weight=.5, mass=lambda v: .035 if v.lifts <= 6 else .10),
    T("trench_cutter", "Trench cutter with a chain", fed(r_trencher, 2, True), boxed(0.0, lambda v: trench_way(*trench_size(v)[::2])[2] + .20 * dig_scale(v), lambda v: trench_size(v)[1] / 2 + .24 * dig_scale(v), lambda v: -1.02 * dig_scale(v), lambda v: .30 * dig_scale(v)), under=0, moves=(CHAIN,), starts=HIGH, weight=.5,
      fields=(Number("deep", "How deep it cuts", .50, 2.40, .05), Number("wide", "How wide", .10, .45, .01)), takes=(2.5, 40.0), mass=lambda v: by(v, (3, .20), (10, .70), (20, 1.7), (35, 2.6))))
