"""Clamps and spikes (task 0891h): for bales and boxes (plates that slide together), for paper rolls and drums (arms that swing), a ram for coils and
prongs for bales, and the grab that holds pipes and logs down on their forks."""
from __future__ import annotations

from ..machines import fork
from ._kit import (BOTH, Bench, Field, Move, Node, Number, Option, Ram, Rig, SIDE, TOP, Tool, bar, beside, carries, goods, hang, hose, load_mass, load_put, lugs, math, np, nut, pieces, plate, plus, put, rbox,  # noqa: F401
                   revolve, ring, rounded, tool_scale, tube, valve)

BIG = ("lifts", "width", "face")


def held(v, at_x: float) -> float:
    """What must be left to carry."""
    d = v.face + .5
    return .35 * v.lifts if v.load == "none" else load_mass(v) * (d + beside(v, at_x)) / d


def with_load(v, at, lo, hi):
    if v.load == "none":
        return lo, hi
    a, b, c = goods.GOODS[v.load].size
    return (lo[0], min(lo[1], -b / 2), min(lo[2], at[2])), (max(hi[0], at[0] + a), max(hi[1], b / 2), max(hi[2], at[2] + c))


# --------------------------------------------------------------------------------------------- plates that slide
def bale_size(v) -> tuple:
    """(frame width, plate's length and height, its height over 0, x of its rear end, the opening that suits)."""
    s = tool_scale(v)
    g = goods.GOODS.get(v.load)
    W = round(min(v.width * .98, 2.4), 3)
    L = v.long if v.long is not None else round(1.15 * min(s, 1.3) / .05) * .05
    return W, L, round(.52 * s, 3), 0.0, round(.20 * s, 3), g.size[1] if g else 1.0


def d_slideway(v):
    b, (W, s) = Bench(v), v.sizes
    hang(b, s, W * .9, "black", deep=.06)
    for z in (.10 * s, .36 * s):                                      # four beams in one another: two for each side
        for k, q in enumerate(BOTH):
            b.add(rbox("SLIDE HOUSING", "black", (.09 * s, W, .075 * s), (.105 * s, 0, z + q * .042 * s), .006, 1))
            if v.near:
                b.add(rbox("SLIDE MOUTH", "dark", (.07 * s, .004, .055 * s), (.105 * s, q * (W / 2 + .001), z + q * .042 * s), 0, 0))
    valve(b, s, .09 * s, .52 * s, 2)
    return b.done()


def d_plate(v):
    """One arm: two bars that slide in the housing, the corner, the plate with its ribs. 0 = the plate's inner face at the frame; the left one."""
    b, (s, L, H, long, x) = Bench(v), v.sizes
    for z in (.10 * s, .36 * s):
        b.add(rbox("SLIDE BAR", "chrome", (.062 * s, long, .050 * s), (.105 * s, .05 * s - long / 2, z + .042 * s), .003, 1))
    b.add(rbox("CLAMP CORNER", "black", (.16 * s, .05 * s, .48 * s), (.10 * s, .048 * s, .25 * s), .010, 2))
    o = rounded([(x * .3, 0), (x + L * .80, 0), (x + L, H * .14), (x + L, H * .86), (x + L * .80, H), (x * .3, H)], [.0, .08, .08, .08, .08, 0], v.pick(6, 4, 1))
    b.add(plate("CLAMP PLATE", "black", o, SIDE, .002, .020, .002 if v.near else 0))
    if v.near:
        for z in (.18, .5, .82):
            b.add(plate("CLAMP RIB", "black", [(x * .3, .02), (x + L * .82, .02), (x + L * .74, .03), (x * .9, .055 * s), (x * .3, .055 * s)], TOP, H * z - .008, H * z + .008, 0))
        n = v.pick(12, 6, 0)
        b.add(*(rbox("CLAMP GRIP", "rubber", (L * .84 / n - .012, .010, H * .84), (x + .03 + (k + .5) * L * .84 / n, -.003, H / 2), .003, 1) for k in range(n)))
    b.boxes.append(((L, .03, H), (x + L / 2, .012, H / 2)))
    return b.done()


def r_bale(v, base, at):
    s = tool_scale(v)
    W, L, H, _z, x, fit = bale_size(v)
    lo, hi = round(.45 * s, 2), round(.9 * W + .45 * W, 2)
    rest = min(hi, max(lo, round(fit + (0 if v.load != "none" else .1), 2)))
    long = round(W * .72, 3)
    Q, N, rams = [put("clamps", "slideway", (W, s), base, at)], [], []
    for q, name in ((1, "left"), (-1, "right")):
        N.append(Node(f"clamp_{name}", f"Clamp plate, {name}", base, plus(at, x, q * rest / 2, H / 2), "slide", lambda p, _a, q=q: q * (p["open"] - rest) / 2, (0.0, 1.0, 0.0)))
        Q.append(put("clamps", "plate", (s, L, H, min(long, W / 2 + .30 * s), x), f"clamp_{name}", plus(at, 0, q * rest / 2, 0), q))
    P = plus(at, x + .01, 0, .0)
    return Rig([Move("open", "Between the plates", lo, hi, "m", .01, rest)], N, Q + load_put(v, base, P), rams, marks=[(f"clamp_{name}", plus(at, x + L, q * (rest / 2 + .073 * s), z)) for q, name in ((1, "left"), (-1, "right")) for z in (0, H)])


def bale_box(v):
    W, L, H, z, x, _f = bale_size(v)
    return with_load(v, (x + .01, 0, 0), (0.0, -W / 2, 0.0), (x + L, W / 2, H + .05))


# --------------------------------------------------------------------------------------------- arms that swing round something round
def roll_size(v, r0) -> tuple:
    """(scale, radius gripped, x of its middle, z of the arms' middle, half the pads' height)"""
    s = tool_scale(v)
    if r0 < .4:                                                       # drums
        return s, r0, round(.24 * s + r0 + .03, 3), round(.25 * s, 3), .17
    return s, r0, round(.36 * s + r0 + .02, 3), round(.25 * s, 3), round(.30 * s, 3)


def d_ringhead(v):
    b, (s, r, x) = Bench(v), v.sizes
    hang(b, s, .95 * s, "black")
    b.add(rbox("RING PLATE", "black", (.03 * s, .60 * s, .44 * s), (.055 * s, 0, .25 * s), .006, 1))
    ring(b, .07 * s, .25 * s, r, x - .07 * s)
    if v.near:
        b.add(tube("TURN MOTOR", "castiron", [(.13 * s, .17 * s, .25 * s + r * .96), (.02 * s, .17 * s, .25 * s + r * .96)], .045 * s, v.pick(18, 10, 5)))
    valve(b, s, .06 * s, .51 * s, 2)
    return b.done()


def d_flathead(v):
    b, (s, x) = Bench(v), v.sizes
    hang(b, s, .95 * s, "black")
    valve(b, s, .06 * s, .51 * s, 2)
    return b.done()


def d_yoke(v):
    """What the two arms hinge on; 0 = the middle of what it turns about, its rear face."""
    b, (s, y, x, h) = Bench(v), v.sizes
    b.add(rbox("CLAMP BODY", "black", (.035 * s, 2 * y + .10 * s, 2 * h + .02 * s), (.0175 * s, 0, 0), .010, 2))
    for q in BOTH:
        for z in (-h * .8, h * .8):
            o = rounded([(.0, -.07 * s), (x, -.055 * s), (x + .05 * s, 0), (x, .055 * s), (.0, .07 * s)], [0, .03 * s, .05 * s, .03 * s, 0], v.pick(6, 3, 1))
            b.add(plate("CLAMP HINGE", "black", o, TOP, z - .012 * s, z + .012 * s, .002 if v.close else 0).moved(t=(0, q * y, 0)))
        b.add(tube("CLAMP PIN", "castiron", [(x, q * y, -h * .92), (x, q * y, h * .92)], .024 * s, v.pick(16, 10, 5)))
        for z in (-h * .30, h * .30):
            b.add(rbox("RAM FOOT", "black", (.09 * s, .05 * s, .018 * s), (.075 * s, q * (y - .26 * s) if y > .3 * s else q * .04 * s, z), .003, 1))
    return b.done()


def arm_way(y, x, cx, r) -> list:
    """The middle line of a left arm: from its pin round to where its pad sits on the roll. (x, y)"""
    a = np.radians(np.linspace(150, 78, 7))
    R = r + .085
    ring_ = [(cx + R * math.cos(q), R * math.sin(q)) for q in a]
    return [(x, y), *[p for p in ring_ if p[0] > x + .02]]


def d_arm(v):
    """The left arm with its rubber pad, 0 = its pin (the roll's middle is ``cx`` ahead and ``y`` to the right)."""
    b, (s, y, cx, r, h) = Bench(v), v.sizes
    P = [(px, py - y) for px, py in arm_way(y, 0.0, cx, r)]
    n = v.pick(3, 2, 0)
    P3 = np.array([(px, py, 0) for px, py in P])
    if n:                                                             # rounded
        t = np.linspace(0, len(P3) - 1, len(P3) * n)
        P3 = np.stack([np.interp(t, np.arange(len(P3)), P3[:, k]) for k in range(3)], 1)
    k = .035 * s if r > .4 else .024
    for z in ((-h * .55, h * .55) if r > .4 else (0,)):
        b.add(bar("CLAMP ARM", "black", P3 + [0, 0, z], [(-.05 * s if r > .4 else -.05, -k), (.05 * s if r > .4 else .05, -k), (.05 * s if r > .4 else .05, k), (-.05 * s if r > .4 else -.05, k)], (0, 0, 1)))
    b.add(tube("CLAMP BOSS", "black", [(0, 0, -h * .72), (0, 0, h * .72)], .045 * s, v.pick(16, 10, 5)))
    lever = rounded([(.045 * s, -.02 * s), (.05 * s, .10 * s), (-.05 * s, .20 * s), (-.110 * s, .19 * s), (-.110 * s, .13 * s), (-.035 * s, .0)], .025 * s, v.pick(5, 3, 1))
    b.add(*(plate("LEVER EAR", "black", lever, TOP, *sorted((q * .022 * s, q * .036 * s)), 0) for q in BOTH))      # behind the pin: the cylinder pushes it open
    a = np.radians(np.linspace(118, 62, v.pick(18, 9, 4)))
    o = [*[(cx + r * math.cos(q), r * math.sin(q) - y) for q in a], *[(cx + (r + .022) * math.cos(q), (r + .022) * math.sin(q) - y) for q in a[::-1]]]
    o2 = [*[(cx + (r + .022) * math.cos(q), (r + .022) * math.sin(q) - y) for q in a], *[(cx + (r + .036) * math.cos(q), (r + .036) * math.sin(q) - y) for q in a[::-1]]]
    b.add(plate("CLAMP PAD", "rubber", o, TOP, -h, h, 0), plate("CLAMP SHOE", "black", o2, TOP, -h, h, .002 if v.close else 0))
    m = np.array([cx, r + .06 - y])
    b.add(tube("SHOE PIN", "castiron", [(m[0], m[1], -h * .65), (m[0], m[1], h * .65)], .022 * s, v.pick(14, 8, 4)))
    b.boxes.append(((r * 1.1, .06, 2 * h), (cx - .1 * r, r + .04 - y, 0)))
    return b.done()


def r_roll(r0, turns, two):
    def rig(v, base, at):
        s, r, cx, z, h = roll_size(v, r0)
        y = round(.33 * s if r > .4 else .20 * s, 3)
        x0 = round(.17 * s if turns else .05 * s, 3)                  # the front of what does not turn
        px = round(x0 + .16 * s, 3)
        node, N, M = base, [], []
        C = plus(at, x0, 0, z)
        if turns:
            node = "roll_ring"
            N.append(Node(node, "Clamp, turning", base, C, "x", lambda p, _a: p["turn"]))
            M.append(Move("turn", "Clamp turned", -180.0, 180.0))
        Q = [put("clamps", "ringhead", (s, .20 * s, x0), base, at) if turns else put("clamps", "flathead", (s, x0), base, at), put("clamps", "yoke", (s, y, px - x0, h * .75), node, C)]
        most = 26.0 if r > .4 else 34.0
        M.append(Move("open", "Clamp opened", 0.0, most, "°", 1.0, 0.0 if v.load != "none" else 12.0))
        rams = []
        for q, name in ((1, "left"), (-1, "right")):
            i = f"arm_{name}"
            A = plus(at, px, q * y, z)
            N.append(Node(i, f"Clamp arm, {name}", node, A, "z", lambda p, _a, q=q: q * p["open"]))
            Q.append(put("clamps", "arm", (s, y, cx - px, r, h), i, A, q))
            foot = plus(at, x0 + .085 * s, q * (y - .26 * s if y > .3 * s else .04 * s), z)
            rams.append(Ram(f"clamp_{name}", f"Clamp's cylinder, {name}", (node, foot), (i, plus(A, -.080 * s, q * .16 * s, 0)), round(max((.030 if r > .4 else .020) * s, .0175), 4), (0.0, 0.0, 1.0)))
        zl = z - (goods.GOODS[v.load].size[2] / 2 if v.load != "none" else 0)
        return Rig(M, N, Q + load_put(v, node, plus(at, cx - r, 0, zl)), rams)

    def box(v):
        s, r, cx, z, h = roll_size(v, r0)
        lo, hi = (0.0, -r - .10 * s, z - h), (cx + .35 * r, r + .10 * s, z + h)
        return with_load(v, (cx - r, 0, z - (goods.GOODS[v.load].size[2] / 2 if v.load != "none" else 0)), lo, hi)
    return rig, box


# --------------------------------------------------------------------------------------------- spikes
def d_ram(v):
    """A ram for coils: one thick round bar."""
    b, (s, r, L, z, n) = Bench(v), v.sizes
    hang(b, s, .80 * s, "black")
    b.add(rbox("SPIKE PLATE", "black", (.05 * s, .60 * s, .44 * s), (.06 * s, 0, .25 * s), .008, 1))
    if n < 2:
        k = v.pick(32, 18, 8)
        b.add(revolve("COIL RAM", "castiron", [(0, .08 * s), (r * 1.5, .08 * s), (r * 1.5, .12 * s), (r * 1.02, .16 * s), (r, .20 * s), (r, L - r), (r * .9, L - .5 * r), (r * .55, L - .1 * r), (0, L)], k, "x", 40).moved(t=(0, 0, z)))
        if v.near:
            for a in range(4):
                o = [(.08 * s, r), (.24 * s, r), (.08 * s, 2.2 * r)]
                p = plate("RAM RIB", "black", o, SIDE, -.012 * s, .012 * s, 0)
                q = math.radians(45 + 90 * a)
                R = np.array([[1, 0, 0], [0, math.cos(q), -math.sin(q)], [0, math.sin(q), math.cos(q)]])
                b.add(p.moved(R).moved(t=(0, 0, z)))
    else:
        for y in (-.42 * s, .42 * s) if n == 2 else (-.42 * s, 0, .42 * s):
            b.add(revolve("BALE SPIKE", "castiron", [(0, .08 * s), (.035, .08 * s), (.035, .13 * s), (.021, .15 * s), (.021, L * .55), (.004, L), (0, L)], v.pick(16, 10, 5), "x", 40).moved(t=(0, y, z)))
        b.add(rbox("SPIKE BEAM", "black", (.08 * s, 1.0 * s, .09 * s), (.085 * s, 0, z), .008, 1))
    b.boxes.append(((L, 2 * r, 2 * r), (L / 2, 0, z)))
    return b.done()


def ram_size(v):
    s = tool_scale(v)
    return s, round(.055 * s ** 1.3, 3), v.long if v.long is not None else 1.2, round(.25 * s, 3), 1


def spike_size(v):
    s = tool_scale(v)
    return s, .02, v.long if v.long is not None else 1.1, round(.12 * s, 3), int(v.count)


def on_ram(v) -> tuple:
    s, r, L, z, n = ram_size(v)
    if v.load == "coil":
        return round(.10 * s, 3), 0.0, round(z + r - .62 - .255, 3)   # the hole's upper side rests on it
    return round(.10 * s, 3), 0.0, 0.0


def on_spikes(v) -> tuple:
    s, _r, _L, z, _n = spike_size(v)
    return round(.135 * s, 3), 0.0, round(z - (.40 if v.load == "bale_round" else .30), 3)


def spike(size, where):
    def rig(v, base, at):
        return Rig([], [], [put("clamps", "ram", size(v), base, at), *load_put(v, base, plus(at, *where(v)))])

    def box(v):
        s, r, L, z, n = size(v)
        return with_load(v, where(v), (0.0, -.42 * s, .02), (L, .42 * s, .48 * s))
    return rig, box


# --------------------------------------------------------------------------------------------- forks below, arms above
def grab_size(v) -> tuple:
    """(scale, forks' length, between them, blade's width and thickness, what is held: long and high)"""
    s = tool_scale(v)
    g = goods.GOODS.get(v.load)
    W, H = (g.size[0], g.size[2]) if g else (1.0 * min(s, 1.3), .55 * s)
    L = v.long if v.long is not None else round(max(1.2, W + .1) / .05) * .05
    return s, round(L, 2), round(min(v.width * .92 - .12 * s, 1.10 * s), 3), round(.11 * s, 3), round(.05 * s, 3), round(W, 3), round(H, 3)


def d_grabframe(v):
    """The frame the forks and the arms stand on: a wall for the load with two horns for the arms."""
    b, (s, gap, zh, w) = Bench(v), v.sizes
    W = gap + w + .06 * s
    hang(b, s, W, "black")
    for q in BOTH:
        b.add(rbox("GRAB POST", "black", (.075 * s, .09 * s, zh), (.0375 * s, q * gap / 2, zh / 2), .008, 1))
        b.add(*(plate("ARM EAR", "black", rounded([(0, zh - .12 * s), (.03 * s, zh - .14 * s), (.10 * s, zh), (.06 * s, zh + .055 * s), (0, zh + .05 * s)], .02 * s, v.pick(4, 2, 1)), SIDE, *sorted((q * gap / 4 + e * .040 * s, q * gap / 4 + e * .055 * s)), 0) for e in BOTH))
        b.add(rbox("RAM FOOT", "black", (.07 * s, .10 * s, .06 * s), (.035 * s, q * gap / 4, .52 * s), .004, 1))
    b.add(*(rbox("GRAB BEAM", "black", (.07 * s, W, .09 * s), (.035 * s, 0, z), .008, 1) for z in (zh - .08 * s, .52 * s)))
    # Seat the sockets in a 1 mm register so the joint survives rounding when the grab turns.
    if v.near:
        b.add(rbox("FEED BLOCK", "castiron", (.096 * s, .14 * s, .115 * s), (-.032 * s, 0, .6225 * s - .001), .005, 1))
    valve(b, s, .06 * s, .62 * s, 2)
    b.boxes.append(((.07 * s, W, zh), (.035 * s, 0, zh / 2)))
    return b.done()


def grab_way(s, zh, W, H, t) -> np.ndarray:
    """The upper arm's middle line, closed: from its pin over the load and down before it. (x, z), seen from the pin."""
    top = max(zh + .02, t + H + .14 * s)
    P = np.array([(0, 0), (.16 * s, top - zh), (.55 * W, top - zh + .02), (W * .92 + .10 * s, t + H * .78 - zh), (W + .13 * s, t + H * .40 - zh), (W + .07 * s, t + H * .16 - zh)])
    return P


def d_upper(v):
    b, (s, zh, W, H, t) = Bench(v), v.sizes
    P = grab_way(s, zh, W, H, t)
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    n, C = v.pick(6, 3, 1), []
    for i in range(1, len(Q) - 2):
        for u in np.linspace(0, 1, n, endpoint=False):
            a, c, d, e = Q[i - 1:i + 3]
            C.append(.5 * (2 * c + (d - a) * u + (2 * a - 5 * c + 4 * d - e) * u * u + (3 * c - a - 3 * d + e) * u ** 3))
    C = np.array([*C, P[-1]])
    T = np.gradient(C, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    h = np.interp(np.linspace(0, 1, len(C)), [0, .3, .75, 1], [.05 * s, .065 * s, .05 * s, .012])
    o = np.concatenate([C + N * h[:, None], (C - N * h[:, None])[::-1]])
    b.add(*(plate("GRAB ARM", "black", o, SIDE, *sorted((q * .012 * s, q * .036 * s)), .002 if v.close else 0) for q in BOTH))
    if v.near:
        inner = np.concatenate([C[1:-1] + N[1:-1] * h[1:-1, None] * .96, C[1:-1] + N[1:-1] * h[1:-1, None] * .70])
        k = len(C) - 2
        b.add(plate("GRAB ARM", "black", [*inner[:k], *inner[k:][::-1]], SIDE, -.013 * s, .013 * s, 0))
    b.add(tube("ARM PIN", "castiron", [(0, -.062 * s, 0), (0, .062 * s, 0)], .024 * s, v.pick(14, 8, 4)))
    q = P[1] * .5 + P[2] * .5
    b.add(tube("RAM PIN", "castiron", [(P[1][0], -.040 * s, P[1][1] - .10 * s), (P[1][0], .040 * s, P[1][1] - .10 * s)], .02 * s, 8), *(rbox("RAM EAR", "black", (.06 * s, .012 * s, .13 * s), (P[1][0], e * .030 * s, P[1][1] - .07 * s), .003, 1) for e in BOTH))
    del q
    b.boxes.append(((W, .08 * s, .1 * s), (W / 2, 0, P[2][1])))
    return b.done()


def d_tine(v):
    b, (L, w, t, h) = Bench(v), v.sizes
    b.add(fork(L, w, t, h, (0, 0, 0), "body"))
    b.boxes.append(((L, w, t), (L / 2, 0, t / 2)))
    return b.done()


def r_grab(v, base, at):
    s, L, gap, w, t, W, H = grab_size(v)
    zh = round(max(.92 * s, t + H * .85), 3)
    x = .075 * s
    P = grab_way(s, zh, W, H, t)
    pin = plus(at, x, 0, zh)
    Q = [put("clamps", "grabframe", (s, gap, zh, w), base, at)] + [put("clamps", "tine", (L, w, t, .40 * s), base, plus(at, x + t, q * gap / 2)) for q in BOTH]
    Q += [put("clamps", "upper", (s, zh, W, H, t), "grab_top", plus(pin, 0, q * gap / 4)) for q in BOTH]
    N = [Node("grab_top", "Upper arms", base, pin, "y", lambda p, _a: p["open"])]
    lug = (P[1][0], P[1][1] - .10 * s)
    rams = [Ram(f"grab_{name}", f"Grab's cylinder, {name}", (base, plus(at, .10 * s, q * gap / 4, .54 * s)), ("grab_top", plus(pin, lug[0], q * gap / 4, lug[1])), .028 * s) for q, name in ((1, "left"), (-1, "right"))] if zh > 1.4 * s else []
    return Rig([Move("open", "Upper arms opened", 0.0, 75.0, "°", 1.0, 0.0 if v.load != "none" else 20.0)], N, Q + load_put(v, base, plus(at, x + t + .005, 0, t)), rams, marks=[("grab_top", plus(pin, a, q * gap / 4, b)) for a, b in P for q in BOTH])


def grab_box(v):
    s, L, gap, w, t, W, H = grab_size(v)
    return with_load(v, (.08 * s + t, 0, t), (0.0, -gap / 2 - w, 0.0), (L + .08 * s + t, gap / 2 + w, max(.98 * s, H + .2 * s)))


LONG = Number("long", "Its length", .6, 2.4, .05)
rr, rb = r_roll(.60, True, True)
dr, db = r_roll(.29, False, True)
cr, cb = spike(ram_size, on_ram)
sr, sb = spike(spike_size, on_spikes)
OPEN = Move("open", "Clamp opened", 0.0, 34.0, "°", 1.0)
MODULES = (
    pieces("clamps", "Clamps", {"slideway": d_slideway, "plate": d_plate, "ringhead": d_ringhead, "flathead": d_flathead, "yoke": d_yoke, "arm": d_arm, "ram": d_ram, "grabframe": d_grabframe, "upper": d_upper, "tine": d_tine}),
    Tool("clamp_bale", "Clamp for bales and boxes", None, carried="level", weight=1.5, asks=BIG, heads=("carriage", "coupler"), box=bale_box, rig=r_bale, takes=(0, 10.0), ahead=lambda v: bale_size(v)[4], mass=lambda v: .14 * v.lifts, least=lambda v: held(v, 0), moves=(Move("open", "Between the plates", .3, 3.3, "m", .01, 1.0),),
         fields=(LONG, carries("bale_square", "big_bag", "crate", "ibc"))),
    Tool("clamp_roll", "Clamp for paper rolls, turning", None, carried="level", weight=1.5, asks=BIG, heads=("carriage",), box=rb, rig=rr, takes=(0, 10.0), ahead=lambda v: .36 * tool_scale(v), mass=lambda v: .20 * v.lifts, least=lambda v: held(v, 0), moves=(Move("turn", "Clamp turned", -180.0, 180.0), OPEN), fields=(carries("paper_roll", "bale_round"),)),
    Tool("clamp_drum", "Clamp for a drum", None, carried="level", weight=1, asks=BIG, heads=("carriage", "coupler"), box=db, rig=dr, takes=(0, 5.0), ahead=lambda v: .24 * tool_scale(v), mass=lambda v: .06 * v.lifts, least=lambda v: held(v, 0), moves=(OPEN,), fields=(carries("drum"),)),
    Tool("coil_ram", "Ram for coils", None, carried="level", weight=1.5, asks=BIG, heads=("carriage", "coupler"), box=cb, rig=cr, mass=lambda v: .05 * v.lifts, least=lambda v: held(v, .1), fields=(LONG, carries("coil"))),
    Tool("bale_spikes", "Spikes for bales", None, carried="level", weight=1, asks=BIG, heads=("carriage", "coupler"), box=sb, rig=sr, takes=(0, 13.0), mass=lambda v: .04 * v.lifts, least=lambda v: held(v, .1), fields=(LONG, Field("count", "Spikes", (Option("2", "Two"), Option("3", "Three"))), carries("bale_round", "bale_square"))),
    Tool("pipe_grab", "Grab for pipes and poles", None, carried="level", weight=2, asks=BIG, heads=("carriage", "coupler"), box=grab_box, rig=r_grab, ahead=lambda v: .13 * tool_scale(v), mass=lambda v: .13 * v.lifts, least=lambda v: held(v, .1), moves=(Move("open", "Upper arms opened", 0.0, 75.0),), fields=(LONG, carries("pipes", "logs", "timber"))))
