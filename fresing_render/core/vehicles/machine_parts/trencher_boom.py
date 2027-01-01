"""The digging boom of a ride-on trencher (task 0891g): a bar with a chain of real links round it, teeth on every second one, augers beside it that push the earth away.

The boom hangs on the shaft that drives the chain, behind the machine, and is drawn level, backwards from there. ``way`` = the chain's line through its pins; it runs:
each link goes along it with the pose.
"""
from __future__ import annotations

import functools

import numpy as np

from .. import earth_kit as X
from ..earth_kit import BOTH, K, drawn, math, pick, rounded, tube
from ..kit import SIDE, Model, part, rbox
from ._kit import Arm, Line, Move, Node, Number, Put, Ram, Rig, Shape
from .rig_house import few, flat

LONG, R0, R1 = 2.80, .215, .125                                       # between the wheels; the chain's pins round the driving and the far wheel
TEETH, LINKS, PIECES = .110, 64, 4                                    # how far the teeth stand out from the pins; links; drawn in so many pieces
EAR, FOOT = (-.12, .52), (.72, .05)                                   # where the cylinders push; where they stand on the machine, from the shaft
AUGER = -.62
ASKS = ("arm", "rear", "n")
MOVES = (Move("boom", "Digging boom down", -18.0, 61.0, "°", 1.0, -12.0), Move("chain", "Digging chain run", 0.0, 6.0, "m", .1, 0.0))


@functools.lru_cache(1)
def way() -> tuple:
    """The chain's line, closed, (x, z) from the shaft, and how far along each point is: over the top backwards, round the far wheel, back below."""
    a = math.asin((R0 - R1) / LONG)
    big, small = np.linspace(-math.pi / 2 - a, math.pi / 2 + a, 60), np.linspace(math.pi / 2 + a, 3 * math.pi / 2 - a, 40)
    P = np.vstack([np.stack([R0 * np.cos(big), R0 * np.sin(big)], 1), np.stack([-LONG + R1 * np.cos(small), R1 * np.sin(small)], 1)])
    P = np.vstack([P, P[:1]])
    return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def along(s) -> np.ndarray:
    P, d = way()
    s = np.asarray(s, float) % d[-1]
    return np.stack([np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])], 1)


def turned(c, r) -> float:
    return (math.degrees(c / r) + 180) % 360 - 180


def work(v):
    return {"wide": v.wide if v.wide is not None else .46}, []


def rig(v, base) -> Rig:
    P = tuple(v.arm)
    wide = v.wide if v.wide is not None else .46
    at = lambda x, y, z: (round(P[0] + x, 4), y, round(P[2] + z, 4))  # noqa: E731
    total = way()[1][-1]
    pitch = total / LINKS
    nodes = [Node("boom", "Digging boom", base, P, "y", lambda c, a: c["boom"]), Node("chain_wheel", "Chain's driving wheel", "boom", P, "y", lambda c, a: -turned(c["chain"], R0)),
             Node("nose_wheel", "Chain's far wheel", "boom", at(-LONG, 0, 0), "y", lambda c, a: -turned(c["chain"], R1)), Node("augers", "Augers", "boom", at(AUGER, 0, 0), "y", lambda c, a: turned(c["chain"], .30))]
    puts = [Put("dig_bar", {"wide": wide}, "boom", P, "arm"), Put("dig_head", {"wide": wide}, "boom", P, "arm"), Put("dig_scraper", {"wide": wide}, "boom", P, "arm"),
            Put("dig_wheel", {"r": R0, "count": 13}, "chain_wheel", P, "arm"), Put("dig_wheel", {"r": R1, "count": 0}, "nose_wheel", at(-LONG, 0, 0), "arm"),
            *(Put("dig_auger", {"side": e, "wide": wide}, "augers", at(AUGER, 0, 0), "arm") for e in BOTH)]
    n = LINKS // PIECES
    lines = []
    for k in range(PIECES):
        def path(a, c, k=k):
            return [at(x, 0, z) for x, z in along((np.arange(n + 1) + k * n) * pitch + c["chain"])]
        lines.append(Line(f"dig_chain_{k + 1}", "Digging chain", "boom", path, "dig_chain", {"wide": wide}, False))
    rams = [Ram(f"boom_{'l' if e > 0 else 'r'}", f"Boom's cylinder, {'left' if e > 0 else 'right'}", (base, at(FOOT[0], e * .30, FOOT[1])), ("boom", at(EAR[0], e * .30, EAR[1])), .038) for e in BOTH]
    end = at(-LONG - .345, 0, 0)
    marks = [("boom", end), ("boom", at(-LONG, 0, .345)), ("boom", at(-LONG, 0, -R1 - TEETH)), *(("boom", at(AUGER, e * .62, 0)) for e in BOTH)]
    return Rig([MOVES[0], MOVES[1]], nodes, puts, rams, lines, ("boom", end), marks, [("boom", at(EAR[0], e * .3, EAR[1])) for e in BOTH])


# --------------------------------------------------------------------------------------------- the chain
@functools.lru_cache(16)
def _links(wide, level) -> tuple:
    """(what every link has, what the links with teeth have more, by which one): x along the way, z out of the loop, 0 = the link's first pin."""
    p = way()[1][-1] / LINKS
    if level == "near":
        one = [rbox("CHAIN LINK", "chain", (p, .078, .040), (p / 2, 0, 0), 0, 0)]
    else:
        q = lambda y: X.slab("CHAIN LINK", "chain", rounded([(-.017, -.020), (p + .017, -.020), (p + .017, .020), (-.017, .020)], .018, 1), SIDE, *sorted((y, y + math.copysign(.009, y))), 0)     # noqa: E731
        one = [q(.026), q(-.026), tube("CHAIN PIN", "steel", [(0, -.043, 0), (0, .043, 0)], .012, 6)]
    more = []
    m = 5 if wide > .3 else 3
    for i in range(m):                                                # each tooth cuts another strip of the ditch
        f = [0, 1, -.55, .55, -1][i] if m == 5 else [0, 1, -1][i]
        w = max(.05, abs(f) * (wide / 2 - .017))
        y = f * (wide / 2 - .017)
        ps = [X.slab("TOOTH CARRIER", "forged", [(.004, .021), (p - .004, .021), (p - .004, .034), (.004, .034)], SIDE, -w - .012, w + .012, 0)]
        for e in ((1, -1) if .1 < abs(f) < .9 else (1,)):
            o = [(.004, .030), (.050, .030), (.092, TEETH - .008), (.078, TEETH), (.030, .070)]
            if level == "near":
                o = [(.004, .030), (.050, .030), (.085, TEETH)]
            ps.append(X.slab("DIGGING TOOTH", "worn", o, SIDE, e * y - .017, e * y + .017, 0))
            if level == "close":
                ps.append(rbox("TOOTH HOLDER", "forged", (.052, .052, .030), (.030, e * y, .046), 0, 0))
        more.append(ps)
    return one, more


@drawn
def chain(v):
    P = np.asarray(v.points, float)
    if not X.near():
        Q = P[[0, len(P) // 3, 2 * len(P) // 3, -1]]
        return [tube("DIGGING CHAIN", "chain", Q, .055, 3)]
    one, more = _links(v.wide, "close" if K.close() else "near")
    out = []
    for i, (a, b) in enumerate(zip(P, P[1:])):
        d = (b - a) / np.linalg.norm(b - a)
        R = np.array([[d[0], 0, d[2]], [0, -1.0, 0], [d[2], 0, -d[0]]])      # (turned, not mirrored)
        for q in [*one, *(more[(i // 2) % len(more)] if i % 2 == 0 else ())]:
            out.append(q.moved(R, a))
    return Model(out)


@drawn
def wheel(v):
    """A wheel the chain runs round, ``r`` to its pins; ``count`` teeth between its rollers, 0 = the smooth one at the far end."""
    r, n = v.r, pick(36, 18, 8)
    shaft = [tube("SHAFT PIN", "steel", [(0, -.46, 0), (0, .46, 0)], .045, pick(20, 9, 5)) if v.count else tube("WHEEL PIN", "steel", [(0, -.060, 0), (0, .060, 0)], .022, pick(12, 7, 4))]
    if v.count and K.close():
        o = []
        for i in range(int(v.count)):
            for d, c in ((-.30, r - .030), (-.13, r + .008), (.13, r + .008), (.30, r - .030)):
                t = 2 * math.pi * (i + d) / v.count
                o.append((c * math.cos(t), c * math.sin(t)))
        return shaft + [X.slab("CHAIN WHEEL", "worn", o, SIDE, -.019, .019, 0), X.turned("CHAIN WHEEL", "castiron", [(0, -.06), (.10, -.06), (.11, -.05), (.11, .05), (.10, .06), (0, .06)], n)]
    return shaft + [X.turned("CHAIN WHEEL", "worn", [(0, -.024), (r - .030, -.024), (r - .022, -.019), (r - .022, .019), (r - .030, .024), (0, .024)], n)]


# --------------------------------------------------------------------------------------------- the bar
@drawn
def bar(v):
    """The bar the chain runs round: a box with wearing strips on which the links slide, its far end on a slide with a grease cylinder that keeps the chain tight."""
    hh = lambda x: R0 + (R0 - R1) * x / LONG - .034                   # noqa: E731    (half its height at x)
    a, c, e_ = -.285, -LONG + .52, -LONG + .17
    out = []
    n = pick(5, 2, 1)
    if X.near():
        for s in BOTH:
            o = [(a, -hh(a) * .72), (a - .08, -hh(a - .08)), (c, -hh(c)), (c, hh(c)), (a - .08, hh(a - .08)), (a, hh(a) * .72)]
            hole = [[(x + .11 * math.cos(t) * k, .075 * math.sin(t)) for t in np.arange(14) * math.pi / 7] for x, k in ((-1.02, 1.5), (-1.60, 1.5))]
            out.append(X.slab("BOOM", "body", rounded(o, [.05, .05, .01, .01, .05, .05], n), SIDE, *sorted((s * .040, s * .052)), 0, holes=[h[::-1] for h in hole] if K.close() else ()))
            z0, z1 = hh(a - .08) + .008, hh(c) + .008                 # wearing strips above and below
            out.append(X.slab("WEAR STRIP", "worn", [(a - .08, s * (z0 - .016)), (a - .08, s * z0), (c, s * z1), (c, s * (z1 - .016))][::s], SIDE, -.055, .055, 0))
        out.append(rbox("BOOM", "body", (c - a - .1, .082, .03) if c > a else (a - c - .1, .082, .03), ((a + c) / 2, 0, -.02), 0, 0))
        for x in (-1.32, c + .02):
            out.append(rbox("BOOM", "body", (.016, .082, 1.9 * hh(x)), (x, 0, 0), 0, 0))
        for s in BOTH:                                                # the far end: two cheeks that slide on the bar
            o = [(c + .24, -hh(c) * .62), (c - .02, -hh(c) * .62), (e_ + .02, -.055), (-LONG - .035, -.045), (-LONG - .055, 0), (-LONG - .035, .045), (e_ + .02, .055), (c - .02, hh(c) * .62), (c + .24, hh(c) * .62)]
            out.append(X.slab("BOOM END", "castiron", rounded(o, [.02, .02, .03, .03, .04, .03, .03, .02, .02], n), SIDE, *sorted((s * .053, s * .066)), pick(.002, 0, 0), seg=1))
            out += few(X.screw((c + x, s * .066, z), (0, s, 0), .018, "castiron") for x in (.06, .18) for z in (-.045, .045))
        out += flat(X.pin("WHEEL PIN", (-LONG, 0, 0), .070, .022, 0))
        out += [tube("TENSION CYLINDER", "body", [(c + .02, 0, 0), (c - .13, 0, 0)], .032, pick(16, 8, 4)), tube("TENSION ROD", "chrome", [(c - .13, 0, 0), (e_ + .02, 0, 0)], .020, pick(12, 6, 4)), rbox("BOOM END", "castiron", (.03, .11, .07), (e_ + .01, 0, 0), 0, 0)]
        out += [X.boss("SHAFT BEARING", (AUGER, s * .072, 0), .026, .075, mat="castiron") for s in BOTH]
    else:
        out.append(X.slab("BOOM", "body", [(a, -hh(a)), (-LONG, -R1 + .03), (-LONG, R1 - .03), (a, hh(a))], SIDE, -.05, .05, 0))
    m = Model(flat(out))
    m.boxes = [((LONG - .3, .12, .28), (-LONG / 2 - .1, 0, 0))]
    return m


@drawn
def head(v):
    """What turns on the driving shaft: two cheeks with the levers the cylinders push on, the plate over the wheel, the case with its motor on the right."""
    out = []
    n = pick(6, 2, 1)
    near = X.near()
    for s in BOTH:                                                    # levers, outside the teeth
        o = [(-.375, -.055), (-.05, -.13), (.08, -.10), (.12, .02), (.05, .30), (EAR[0] + .075, EAR[1] + .02), (EAR[0], EAR[1] + .075), (EAR[0] - .085, EAR[1] + .02), (-.36, .40), (-.40, .28), (-.375, .055)]
        out.append(X.slab("BOOM LEVER", "body", rounded(o, [.05, .08, .08, .1, .2, .07, .06, .07, .04, .04, .05], n), SIDE, *sorted((s * .345, s * .370)), pick(.004, 0, 0), seg=1))
        if near:
            out.append(X.slab("BOOM LEVER", "body", rounded([(EAR[0] - .075, EAR[1] - .16), (EAR[0] + .085, EAR[1] - .16), (EAR[0] + .07, EAR[1] + .04), (EAR[0], EAR[1] + .07), (EAR[0] - .07, EAR[1] + .04)], [.02, .02, .06, .06, .06], n), SIDE, *sorted((s * .234, s * .255)), 0))
            out.append(rbox("BOOM LEVER", "body", (.12, .12, .022), (EAR[0] + .005, s * .295, EAR[1] - .15), 0, 0))
            out += flat(X.pin("CYLINDER PIN", (*(EAR[0], s * .302), EAR[1]), .070, .026, s, 90, side=(s,)))
            out.append(X.boss("SHAFT BEARING", (0, s * .373, 0), .036, .105, mat="castiron"))
    out.append(tube("BOOM CROSS TUBE", "body", [(-.322, -.352, 0), (-.322, .352, 0)], .042, pick(16, 8, 4)))              # through between the chain's two strands
    # ---- the plate over the wheel
    a = np.radians(np.linspace(38, 112, pick(14, 6, 3)))
    R = .375
    o = [(R * math.cos(t), R * math.sin(t)) for t in a] + [((R - .008) * math.cos(t), (R - .008) * math.sin(t)) for t in a[::-1]]
    out.append(X.slab("CHAIN COVER", "signal", o, SIDE, -.350, .350, 0))
    m = Model(flat(out))
    m.boxes = [((.4, .7, .6), (-.05, 0, .2))]
    return m


@drawn
def scraper(v):
    """The arm over the chain and the shoe behind the boom's end, that keeps the ditch's floor clean."""
    w = max(.09, v.wide / 2 - .035)
    out = [X.slab("SCRAPER ARM", "body", [(-.30, .355), (-.30, .425), (-LONG + .10, .425), (-LONG + .10, .355)], SIDE, -.045, .045, pick(.006, 0, 0), seg=1)]
    a = np.radians(np.linspace(78, 172, pick(16, 7, 3)))
    R = .300
    o = [(-LONG + (R + .012) * math.cos(t), (R + .012) * math.sin(t)) for t in a] + [(-LONG + R * math.cos(t), R * math.sin(t)) for t in a[::-1]]
    out.append(X.slab("SCRAPER SHOE", "castiron", o, SIDE, -w, w, 0))
    if X.near():
        b = np.radians(np.linspace(80, 160, pick(12, 5, 2)))
        q = [(-LONG + (R + .010) * math.cos(t), (R + .010) * math.sin(t)) for t in b] + [(-LONG + (R + .075 * math.sin((t - b[0]) / (b[-1] - b[0]) * math.pi) + .012) * math.cos(t), (R + .075 * math.sin((t - b[0]) / (b[-1] - b[0]) * math.pi) + .012) * math.sin(t)) for t in b[::-1]]
        out += [X.slab("SCRAPER RIB", "body", q, SIDE, *sorted((s * w * .55, s * (w * .55 + .012))), 0) for s in BOTH]
        for x in (-.36, -LONG + .30):
            out.append(rbox("ARM CLAMP", "blackpaint", (.09, .115, .095), (x, 0, .390), .006, 1))
            out += few(X.screw((x + d * .025, s * .030, .4375), (0, 0, 1), .014, "zinc") for d in BOTH for s in BOTH)
        out.append(rbox("SCRAPER RIB", "body", (.17, 1.1 * w + .03, .060), (-LONG + .055, 0, .333), .006, 1))
        out.append(rbox("SCRAPER ARM", "body", (.16, .10, .075), (-.33, 0, .335), 0, 0))
        out += few(X.screw((x, .045, .39), (0, 1, 0), .016, "zinc") for x in (-LONG + .14, -LONG + .22))
    out.append(rbox("SCRAPER ARM", "body", (.10, .705, .05), (-.345, 0, .350), 0, 0))
    return Model(flat(out), boxes=[((LONG - .3, .09, .07), (-LONG / 2 - .1, 0, .39)), ((.12, 2 * w, .3), (-LONG - .28, 0, .15))])


@drawn
def auger(v):
    """The screw beside the bar that pushes the earth away from the ditch."""
    s, r0, R, t = v.side, .045, .185, .012
    y0, y1 = max(.13, v.wide / 2 - .10), .625
    y0 = .265 if v.wide > .3 else y0
    out = [tube("SHAFT PIN", "steel", [(0, s * .045, 0), (0, s * (y0 + .01), 0)], .030, pick(18, 9, 5)), tube("AUGER TUBE", "forged", [(0, s * y0, 0), (0, s * y1, 0)], r0, pick(18, 9, 4))]
    n = pick(44, 18, 6)
    q = np.linspace(0, 1, n + 1)
    a, y = q * 1.35 * 2 * math.pi * s, y0 + .01 + q * (y1 - y0 - .035)
    c, d = np.cos(a), np.sin(a)
    ring = lambda R_, dy: np.stack([R_ * c, s * (y + dy), R_ * d], 1)  # noqa: E731
    G = np.stack([ring(r0 * .8, 0), ring(R, 0), ring(R, t), ring(r0 * .8, t)], 1)
    V, T = G.reshape(-1, 3), []
    for i in range(n):
        for j in range(4):
            e, f = i * 4 + j, i * 4 + (j + 1) % 4
            T += [(e, e + 4, f + 4), (e, f + 4, f)]
    T = np.array(T + [(0, 1, 2), (0, 2, 3), (n * 4, n * 4 + 2, n * 4 + 1), (n * 4, n * 4 + 3, n * 4 + 2)])
    out.append(part("AUGER FLIGHT", "worn", V, T if np.einsum("ij,ij->", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])) > 0 else T[:, ::-1], 40))
    if X.near():
        out += [X.turned("AUGER END", "forged", [(0, 0), (.060, 0), (.060, .016), (0, .016)], pick(18, 9, 5)).moved(t=(0, s * y1 - (0 if s > 0 else .016), 0))]
        out += few(X.screw((0, s * (y1 + .016), 0), (0, s, 0), .026, "zinc"))
    return Model(flat(out), boxes=[((2 * R, y1 - y0, 2 * R), (0, s * (y0 + y1) / 2, 0))])


STANDS = {"half": {"boom": .6, "chain": .3}, "up": {"boom": 0.0, "chain": 0.0}, "out": {"boom": 1.0, "chain": .5}}
MODULES = (
    Arm("dig_boom", "Boom with a digging chain", None, weight=1, asks=ASKS, work=work, rig=rig, moves=MOVES, head="hook", stands=STANDS, digs=True, fields=(Number("wide", "Ditch", .20, .46, .02, "m"),)),
    Shape("dig_chain", "Digging chain", chain, asks=("points", "wide")), Shape("dig_wheel", "Chain's wheel", wheel, asks=("r", "count")), Shape("dig_bar", "Boom's bar", bar, asks=("wide",)), Shape("dig_head", "Boom's head", head, asks=("wide",)),
    Shape("dig_scraper", "Scraper behind the boom", scraper, asks=("wide",)), Shape("dig_auger", "Auger", auger, asks=("side", "wide")))
