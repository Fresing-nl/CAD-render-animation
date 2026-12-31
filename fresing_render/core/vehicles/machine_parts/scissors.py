"""The scissor of a scissor lift (task 0891d; its rig 0891a): pairs of steel tubes that cross, rollers on rails, cylinders between the arms, a cable along them.

Every scissor lift moves with ``rig``: the arms' **front** ends are pinned one over the other, their rear ends move forward as it goes up – the lowest on
rollers in the chassis' rails, the highest on rollers under the platform. One number, ``lift``, moves them all: the arms turn by the same angle, up or down.
Inner arms (``a``) rise to the rear, outer ones (``b``) to the front; the cylinder pushes between the inner arms of two pairs, one pair apart.
What differs from lift to lift stands in its size class (``geo``) and in ``STYLES``: the platform's shapes, how many cylinders, how the steel is painted.
"""
from __future__ import annotations

import math

import numpy as np

from . import scissor_cable as C
from . import scissor_steer as Z
from ._kit import Arm, Move, Node, Number, Put, Ram, Rig, Shape, hose
from ._lift import K, SIDE, drawn, few, rbox, rounded, slab, tube
from ._people import revolve

MOST = 68.5                             # degrees the arms stand at when it is all the way up
GAP = .010                              # metres between an inner and an outer arm
STYLES = {  # look: (paint of the arms, the platform, its front end, its rear end, how far to the side its cylinders sit as a share of the room between the arms)
    "scissor_slab": ("rim", "scissor_deck", "scissor_deck_out", "", (0.0,)),
    "scissor_old": ("body", "scissor_old_deck", "scissor_old_out", "", (0.0,)),
    "scissor_rough": ("body", "scissor_rough_deck", "scissor_rough_out", "scissor_rough_out", (-.52, .52))}
OUTR = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]                              # what is turned about z now looks to the left
LINK_MOST = (6400, 1500, 90)
INNER = {"rim": "scuffed"}               # the inner arms stand in the shadow of the outer ones: a darker grey


class geo:
    """The places of one scissor, all joints at zero, from its facts: ``xf`` = its fixed pins, ``z0`` = the lowest row of pins, ``L`` = from pin to pin, ``p`` = from
    row to row when it is down, ``over`` = the floor over the top row, ``deep`` x ``t`` = an arm's tube, ``yo`` / ``yi`` = the middle of the outer and inner arms."""
    def __init__(self, v):
        n = dict(v.n)
        (self.xf, _y, self.z0), self.n = v.arm, n
        self.L = round(self.xf - v.face, 4)
        self.p, self.over, self.deep, self.t, self.r, self.rr = (n[k] for k in ("pitch", "over", "deep", "thick", "pin", "roll"))
        self.yo = round(v.arm_wide / 2 - self.t / 2, 4)
        self.yi = round(self.yo - self.t - GAP, 4)
        self.room = self.yi - self.t / 2                               # half the way that is free between the inner arms
        self.y_low = round(self.yo + self.t / 2 + .030, 4)             # the lowest rollers run beside the outer arms, …
        self.y_top = round(self.yi + self.t / 2 + .036, 4)             # … the top ones beside the inner


def work(v):
    g = geo(v)
    bad, want = [], v.height or g.n["lift"]
    per = g.L * math.sin(math.radians(MOST))
    n = math.ceil((want - g.over - g.z0) / per - 1e-6)
    if n > 8:
        most = math.floor((g.z0 + g.over + 8 * per) * 10) / 10
        bad.append((f"With arms of {g.L:.2f} m this one goes up to {most:g} m, not {want:g}", ("height",)))
        n, want = 8, most
    return {"height": want, "pairs": max(n, 3)}, bad


def low(v, n) -> float:
    """How high its floor is when it is down."""
    g = geo(v)
    return g.z0 + n * g.p + g.over


def high(v) -> float:
    return low(v, work(v)[0]["pairs"]) + 1.118


def rams_of(n: int) -> tuple:
    """The pairs its cylinders push from (each to the second one above)."""
    return (1,) if n < 5 else (1, 3) if n == 5 else (1, 4)


def seats(g) -> tuple:
    """Where a cylinder's two eyes sit on the arms: (along the lower one, under it, along the upper one, over it)."""
    return .88 * g.L, round(min(.90 * g.p, .05 + g.deep * .45), 4), .08 * g.L, round(min(.66 * g.p, .03 + g.deep * .45), 4)


def rig(v, base) -> Rig:
    g = geo(v)
    xf, z0, L, n = g.xf, g.z0, g.L, work(v)[0]["pairs"]
    deck, front, back, sides = STYLES[v.look][1:]
    h0 = low(v, n)
    most = round(max(v.height - h0, .3), 2)

    def angle(p):
        return math.degrees(math.asin(min(.96, (n * g.p + p["lift"]) / (n * L))))
    nodes, puts, rams, lines = [], [], [], []
    one = {"long": L, "high": g.deep, "thick": g.t, "look": v.look}
    s1, d1, s2, d2 = seats(g)
    at_ram = rams_of(n)
    uppers = [j + 2 for j in at_ram]
    way = C.way(n, L)                                          # the platform's cable on the left, the oil's hose to the cylinders on the right
    oil = [(1, "a", CLIP, round(s1 - .100, 4))] + [w for w in C.way(at_ram[-1], L, s1 - .100) if w[:2] != (1, "a")] * (len(at_ram) > 1)
    span = lambda ws, k, arm: next((w[2:] for w in ws if w[:2] == (k, arm)), (0.0, 0.0))                              # noqa: E731
    bars = [any(w[1] == "bar" for w in ws) for ws in (way, oil)]
    aside = lambda ws, k: round(C.inside(g.room, g.t) - C.past_bar(g.room, g.t), 4) if any(w[:2] == (k - 1, "bar") for w in ws) else 0.0        # noqa: E731 (after the channel: stays inside its pin)
    for k in range(1, n + 1):
        a, b = f"scissor_{k}a", f"scissor_{k}b"
        nodes += [Node(a, f"Scissor arm {k}, inner", base if k == 1 else f"scissor_{k - 1}b", (xf, 0.0, z0), "y", (lambda p, at: -angle(p)) if k == 1 else (lambda p, at: -2 * angle(p))),
                  Node(b, f"Scissor arm {k}, outer", a, (xf - L / 2, 0.0, z0), "y", lambda p, at: 2 * angle(p))]
        lower, upper = k in at_ram, k - 2 in at_ram
        side = round(abs(sides[0]) * g.room, 4)
        puts += [Put("scissor_link", {**one, "wide": g.yi, "part": 0, "sizes": (g.yo, g.r, s1 if lower else 0.0, d1, s2 if upper else 0.0, d2, side, *span(way, k, "a"), *span(oil, k, "a"), 1 if k == 1 and any(bars) else 0, 1 if k - 1 in uppers else 0, *(aside(ws, k) for ws in (way, oil)), 1 if k == 1 and bars[1] else 0)}, a, (xf, 0.0, z0), "arm"),
                 Put("scissor_link", {**one, "wide": g.yo, "part": 1, "sizes": (g.yi, g.r, 0.0, 0.0, 0.0, 0.0, 0.0, *span(way, k, "b"), *span(oil, k, "b"), 0, 0, 0.0, 0.0, 0)}, b, (xf, 0.0, z0), "arm")]
    nodes += [Node("platform", "Platform", f"scissor_{n}b", (xf, 0.0, z0), "y", lambda p, at: -angle(p)), Node("deck_out", "Platform's end that slides out", "platform", (v.nose, 0.0, z0 + g.over), "slide", lambda p, at: p["deck"], (1.0, 0.0, 0.0))]
    roller = {"r": g.rr, "wide": .034, "thick": g.r}
    for s in (1, -1):
        puts += [Put("scissor_roller", {**roller, "long": round(g.y_low - g.yo, 4)}, "scissor_1b", (xf - L, s * g.y_low, z0), "arm", (1, s)), Put("scissor_roller", {**roller, "long": round(g.y_top - g.yi, 4)}, f"scissor_{n}a", (xf - L, s * g.y_top, z0), "arm", (1, s))]
    x1, Lp = v.nose, round(g.n["deck"] + v.wheelbase - g.n["wheelbase"], 4)
    slide = g.n["slide"]
    plain = {"long": Lp, "wide": round(g.n["deck_w"] * v.width / g.n["width"], 4), "look": v.look, "sizes": (g.over, g.yo, g.yi, g.rr, L, round(x1 - xf, 4), g.y_top, g.t, g.n.get("slide_rear", 0.0)), "ahead": slide, "count": round(v.height * 3.2808)}
    zf = round(z0 + g.over, 4)
    puts += [Put(deck, {**plain, "part": 0}, "platform", (x1, 0.0, zf), "arm"), Put(front, {**plain, "part": 1}, "deck_out", (x1, 0.0, zf), "arm")]
    moves = [Move("lift", "Platform up", 0.0, most, "m", .05), Move("deck", "End slid out", 0.0, slide, "m", .01)]
    half = plain["wide"] / 2
    marks = [("platform", (x1 - Lp, half * q, zf + 1.118)) for q in (1, -1)] + [("deck_out", (x1 + .01, 0.0, zf + 1.118))]
    if back:
        far = g.n["slide_rear"]
        nodes.append(Node("deck_back", "Platform's rear end that slides out", "platform", (x1 - Lp, 0.0, zf), "slide", lambda p, at: p["deck_rear"], (-1.0, 0.0, 0.0)))
        puts.append(Put(back, {**plain, "part": 2, "ahead": far}, "deck_back", (x1 - Lp, 0.0, zf), "arm"))
        moves.append(Move("deck_rear", "Rear end slid out", 0.0, far, "m", .01))
        marks.append(("deck_back", (x1 - Lp - .01, 0.0, zf + 1.118)))
    # the cylinders
    for i, j in enumerate(at_ram):
        for s in sides:
            y = round(s * g.room, 4)
            rams.append(Ram("lift" + ("" if not i else "_2") + ("" if not s else "_l" if s > 0 else "_r"), "Lifting cylinder" + (", upper" if i else ", lower" if len(at_ram) > 1 else "") + ("" if not s else ", left" if s > 0 else ", right"),
                            (f"scissor_{j}a", (xf - s1, y, z0 - d1)), (f"scissor_{j + 2}a", (xf - s2, y, z0 + d2)), g.n["ram"]))
    # the cable to the box on the platform and the oil to the cylinders: clipped to the arms, a loop round every joint
    ya, yb, yc, zc = C.inside(g.room, g.t), C.lane(g.yo, g.t), C.on_bar(g.room, g.t), C.under(g.deep, g.t)

    def lane(k, arm):
        return {"a": ya - aside(ws, k), "b": yb, "bar": yc}[arm]

    def end(w, last, q, lean=1.0):
        """((node, point), the way out) of the cable at the first or last end of one piece of its way."""
        k, arm, s0_, s1_ = w
        ahead = 1.0 if (s0_ > s1_) == last else -1.0
        return (f"scissor_{k}{'a' if arm == 'a' else 'b'}", (round(xf - (s1_ if last else s0_), 4), q * lane(k, arm), z0 + (0.0 if arm == "bar" or arm == "a" and not last and k - 1 in uppers else zc))), (ahead, q * lean * LEAN[arm], 0.0)
    for ws, i, label, q, r in ((way, "cable", "Cable", 1, C.thick(g.t)), (oil, "oil", "Hose to the cylinders", -1, C.OIL)):
        A, da = end(ws[0], False, q)
        lines.append(hose(f"{i}_0", f"{label} out of the chassis", base, (base, (C.leaves(g)[0], q * ya, C.leaves(g)[1])), (0, 0, 1.0), A, da, r, 1.10))
        for one_, two in zip(ws, ws[1:]):
            across = two[1] == "bar"
            if i == "oil" and across:                                  # a branch where the hose passes the crossing on its way to the lowest cylinder
                one_ = (1, "a", CLIP, round(.5 * L - .13, 4))
            (A, _da), (B, _db) = end(one_, True, q), end(two, False, q)
            if i == "oil" and one_ == oil[0] and not across:           # on from the lowest cylinder's valve
                A = (A[0], (round(xf - s1 + .002, 4), *A[1][1:]))
            if across:                                                 # from the inner arm into the channel on the outer one: behind the pin of the crossing, inside the channel's pins
                if i == "oil":
                    A = (A[0], (A[1][0], round(q * (ya - TEE), 4), A[1][2]))
                lines.append(C.round_joint(f"{i}_{two[0]}x", f"{label}, over to the outer arm", A, B, (round(xf - L / 2, 4), z0), [q * C.past_bar(g.room, g.t)] * 2, r, (.030, .030), 2 * math.asin(g.p / L), 5.0))        # (a tighter one: the next arm's cable lies close over it)
                continue
            lanes = [q * (C.past_bar(g.room, g.t) if w[1] == "bar" else lane(*w[:2]) + (0.0 if aside(ws, w[0]) else C.PAST[w[1]])) for w in (one_, two)]
            free = min(.47 * g.deep, g.r + .018) + r + .005, g.deep / 2 + r + .003
            lines.append(C.round_joint(f"{i}_{two[0]}", f"{label}, joint {two[0] - 1}", A, B, (xf if two[2] < .5 * L else round(xf - L, 4), z0), lanes, r, free, 2 * math.asin(g.p / L)))
        if any(w[1] == "bar" for w in ws):
            puts.append(Put("scissor_cable_bar", {"long": L, "high": g.deep, "thick": g.t, "wide": round(g.room, 4), "r": g.r, "part": 0 if q > 0 else 1}, "scissor_1b", (xf, 0.0, z0), "arm", (1, q)))
    A, da = end(way[-1], True, 1, 0.0)
    lines.append(hose("cable_top", "Cable to the platform", "platform", A, da, ("platform", (round(x1 + C.BOX + .030, 4), yb, zf - .066)), (-.4, 0, -1.0), C.thick(g.t), 1.10))
    lines.append(C.loop_line(x1, zf, yb, slide))
    steered(v, base, nodes, puts)
    feels = [("platform", (x1 - e * Lp, half * q, zf - .10)) for e in (0, 1) for q in (1, -1)]
    return Rig(moves, nodes, puts, rams, lines, ("platform", (x1 - Lp / 2, 0.0, zf)), marks, feels, look=v.look)


def turning(v, y):
    """turn(side) -> the value of a steered wheel's own node there: as the frame turns the wheels, about a point beside the rear axle."""
    wb = v.wheelbase

    def turn(s):
        def value(p, at):
            a = p.get("steer", 0.0)
            if abs(a) < 1e-6:
                return 0.0
            b = math.degrees(math.atan2(wb, abs(wb / math.tan(math.radians(abs(a)))) - s * y * (1 if a > 0 else -1)))
            return b if a > 0 else -b
        return value
    return turn


def yokes(v, base, nodes) -> tuple:
    """The nodes ``yoke_l`` / ``yoke_r``: what turns with a front wheel when it steers but does not roll with it hangs here, never on the wheel. -> (y, z of the wheels, turn)."""
    y, z = round((v.width - v.tyre_w) / 2, 4), round(v.tyre_r * .985, 4)
    turn = turning(v, y)
    nodes += [Node(f"yoke_{i}", f"Wheel's yoke, {t}", base, (0.0, s * y, z), "z", turn(s)) for s, t, i in ((1, "left", "l"), (-1, "right", "r"))]
    return y, z, turn


def steered(v, base, nodes, puts, guard="scissor_guard") -> None:
    """The yokes of the front wheels, which turn with them, the cylinder that turns them, and the plates that come down before a hole as soon as the platform goes up."""
    if v.look not in Z.YOKES:
        return
    y, z, turn = yokes(v, base, nodes)
    inner = math.radians(v.swing)
    most = math.degrees(math.atan2(v.wheelbase, v.wheelbase / math.tan(inner) + y))
    g = Z.linkage(v, base, nodes, puts, y, z + v.tyre_r + PLATE, round(most, 1), turn)
    for s, i in ((1, "l"), (-1, "r")):
        puts.append(Put("scissor_yoke", {"r": v.tyre_r, "wide": v.tyre_w, "high": round(dict(v.n)["yoke"] - z, 4), "look": v.look, "ahead": g.ahead, "over": g.over}, f"yoke_{i}", (0.0, s * y, z), "arm", (1, s)))
    if "guard" in dict(v.n):
        nodes.append(Node("pothole", "Pothole plates", base, (0.0, 0.0, 0.0), "slide", lambda p, at: dict(v.n)["guard"] * min(1.0, p["lift"] / .15), (0.0, 0.0, -1.0)))
        puts.append(Put(guard, {"long": round(v.wheelbase - 2 * v.tyre_r - .22, 4), "back": round(v.wheelbase / 2 + .02, 4), "wide": round(v.width / 2 - .036, 4), "up": v.under}, "pothole", (0.0, 0.0, 0.0), "arm"))


PLATE = .036                            # metres from a tyre's top to the upper face of the yoke's plate over it
LEAN = {"a": -.12, "b": .30, "bar": -.45}               # how it leaves its last clip, a little away from what it goes round
TEE = .0145                             # the second pair's hose leaves the one on the arm so far beside it
CLIP = C.CLIP


# --------------------------------------------------------------------------------------------- what it is made of
def lug(L, s0, rl, h, end, step=14.0):
    """The end of an arm: a plate as deep as the tube, round over its pin."""
    b = h / 2 - .004
    o = K.soft([(-s0 - .06, -b), (rl, -b), (rl, b), (-s0 - .06, b)], [0, rl * .98, rl * .98, 0], step)
    return [(-L - x, z) for x, z in o] if end else o


def seat_plate(s, half, foot, d, e, n, q):
    """A plate that holds a cylinder's pin: a foot ``half`` wide to each side on the arm's edge (z = ``foot``), its sides straight up to a round head, radius ``e`` about the pin at (-s, d). ``q`` -1 = below."""
    a = math.atan2(d - foot, half) + math.asin(min(1.0, e / math.hypot(half, d - foot)))                    # how far round the head goes to each side before a side leaves it straight
    top = [(-s + e * math.cos(t), d + e * math.sin(t)) for t in np.linspace(math.pi / 2 - a, math.pi / 2 + a, 2 * n + 1)]
    return [(x, q * z) for x, z in [(-s - half, foot), (-s + half, foot), *top][::q]]


@drawn("arm", limits=LINK_MOST)
def link(m, v):
    """The two arms of a pair on one side of the crossing, along -x from the pin at 0 to the one at -``long``. ``part`` 0 = the inner ones (they hold the three pins
    of the pair, the tubes between them and the cylinder's seats), 1 = the outer ones."""
    L, h, t, y = v.long, v.high, v.thick, v.wide
    other, r, s1, d1, s2, d2, off, c0, c1, o0, o1, bars, dive, *inw, tee = v.sizes
    paint = STYLES[v.look][0]
    paint = INNER.get(paint, paint) if v.part == 0 else paint
    s0, rl = .055 + .35 * h, min(h * .47, r + .018)
    tube_ = rounded([(-s0 - .30 * h, h / 2), (-s0, -h / 2), (-L + s0 + .30 * h, -h / 2), (-L + s0, h / 2)][::-1], .004, 2)
    m.two(slab("SCISSOR LINK", paint, tube_, SIDE, y - t / 2, y + t / 2, .009))
    if m.light:
        m.two(rbox("SCISSOR LINK", paint, (L, t * .7, rl * 1.4), (-L / 2, y, 0), 0, 0))
        m.box(-L, 0, t / 2, -h / 2, h / 2, y)
        m.box(-L, 0, t / 2, -h / 2, h / 2, -y)
        return
    k = .72 * t / 2
    for end in (0, 1):
        m.two(slab("LINK EAR", paint, lug(L, s0, rl, h, end, 7.2 if m.close else 20.0), SIDE, y - k, y + k, .003))
        m.two(tube("LINK BOSS", paint, [(-L * end, y - t / 2 - .002, 0), (-L * end, y + t / 2 + .002, 0)], r + .011, 20 if m.close else 12))
    m.two(tube("LINK BOSS", paint, [(-L / 2, y - t / 2 - .0035, 0), (-L / 2, y + t / 2 + .0035, 0)], r + .015, 22 if m.close else 12))
    if v.part == 0:
        a, b = y - t / 2 - .014, other + t / 2 + .006
        for x in (0, -L / 2, -L):
            m.two(tube("LINK PIN", "zinc", [(x, a, 0), (x, b, 0)], r, 20 if m.close else 10))
            # its turned end: a groove with a ring in it, a grease plug; rings between the arms
            m.two(few([revolve("LINK PIN", "worn", [(0, .0045), (r * .22, .0045), (r * .24, .0060), (r * .60, .0060), (r * .72, .0035), (r * .95, .0030), (r * .95, 0)], 20, "z").moved(OUTR, (x, b, 0)),
                      revolve("GREASE PLUG", "brass", [(0, .0085), (.0022, .0085), (.0045, .0050), (.0045, .0040), (0, .0040)], 8, "z").moved(OUTR, (x, b, 0)),
                      revolve("CIRCLIP", "dark", [(r - .001, 0), (r + .0035, 0), (r + .0035, .0016), (r - .001, .0016)], 18, "z", closed=True).moved(OUTR, (x, b - .0022, 0)),
                      revolve("THRUST RING", "zinc", [(r, 0), (r + .012, 0), (r + .012, .003), (r, .003)], 18, "z", closed=True).moved(OUTR, (x, y + t / 2 + (GAP - .003) / 2, 0))]))
            if x != -L / 2:
                m.two(few(rbox("LINK PIN KEEPER", "zinc", (.046, .004, .014), (x + (-.030 if x > -L / 2 else .030), b - .004, 0), .002, 1)))
        for s in ([.13 * L, .27 * L] if bars else [.42 * L] if s1 and s2 else [.20 * L, .42 * L] if s1 else [.58 * L, .945 * L] if s2 else [.26 * L, .945 * L]):       # (none where the cylinder sweeps through)
            m.add(tube("LINK CROSS TUBE", paint, [(-s, -y + t / 2 - .003, 0), (-s, y - t / 2 + .003, 0)], .27 * h if h < .12 else .032, 18 if m.close else 10))
        w = y - t / 2                                                  # the plates that hold the cylinder, against the arms' inner faces
        for s, d, q in ((s1, d1, -1), (s2, d2, 1)):
            if not s:
                continue
            e = r + .024
            top = seat_plate(s, .5 * d + .05, h / 2 - .012, d, e, 10 if m.close else 4, q)
            seat = [w - .006] if not off else [w - .006, off + .5 * r + .060, off - .5 * r - .060]
            m.two(*(slab("LINK RAM EAR", paint, top, SIDE, a - .006, a + .006, 0) for a in seat))
            m.add(tube("LINK PIN", "zinc", [(-s, -w + .004, q * d), (-s, w - .004, q * d)], r * .95, 20 if m.close else 10))
            m.two(tube("LINK EAR", paint, [(-s, w - .001, q * d), (-s, max(seat[-1], off + .5 * r + .060) if off else .5 * w + .030, q * d)], r * 1.5, 20 if m.close else 10))
            if m.close:
                m.two(revolve("RAM SPACER", "zinc", [(r, 0), (r + .012, 0), (r + .012, .010), (r, .010)], 16, "z").moved([[1, 0, 0], [0, 0, 1], [0, -1, 0]], (-s, off + r + .030, q * d)))
        if s1:
            C.valve(m, (-s1, -(w - .012), C.under(h, t)), d1, r * 1.5 if off else r, off + .5 * r + .080 if off else .5 * w + .010)
        if h < .10 and not s1 and not s2 and not bars:                 # the narrow one: the red prop that holds the arms up while someone works under them, folded away on the right
            prop(m, L, h, w, r)
    else:                                                              # a grey disc keeps the pin in at every crossing, its middle rubbed bright
        k = max(.030, r + .013)
        m.two(revolve("PIN KEEPER", "greypaint", [(r + .003, .0052), (k - .002, .0052), (k, .0036), (k, 0), (r + .003, 0)], 30 if m.close else 14, "z", closed=True).moved(OUTR, (-L / 2, y + t / 2, 0)),
              few(revolve("PIN KEEPER", "worn", [(r + .0035, .0054), (r + .0075, .0054), (r + .0075, .0050), (r + .0035, .0050)], 24, "z", closed=True).moved(OUTR, (-L / 2, y + t / 2, 0))))
    for q, s_, e_, rc in ((1, c0, c1, C.thick(t)), (-1, o0, o1, C.OIL)):       # the platform's cable on the left side, the oil on the right
        if s_ == e_:
            continue
        s_, e_ = sorted((s_, e_))
        more = inw[0 if q > 0 else 1]                                  # (it runs so much farther in)
        z, off_ = C.under(h, t), C.OFF_IN + more if v.part == 0 else C.OFF_OUT
        yc = q * (C.inside(y - t / 2, t) - more if v.part == 0 else C.lane(y, t))
        if tee and q < 0:
            x = -(.5 * L - .13)
            m.add(rbox("HOSE TEE", "zinc", (.022, TEE + 2 * rc + .004, 2 * rc + .005), (x + .008, yc + TEE / 2, z), .002, 1 if m.near else 0))
        ends = [(-s_, yc, z), (-e_, yc, z)] if not dive else [(-s_, yc, 0), (-.08 * L - .060, yc, 0), (-.08 * L - .130, yc, z), (-e_, yc, z)]        # over the eye of the cylinder below
        m.add(tube("CABLE", "hose", ends, rc, 8 if m.close else 5))
        mid = [x for x in np.arange(s_ + .012, e_ - .10, .30 if q < 0 else .36)] + [e_ - .012]
        wide, yk = 2 * rc + off_, yc + (off_ / 2 if v.part == 0 else -off_ / 2) * q          # from the arm's face to just round the cable
        m.add(few(rbox("CABLE CLIP", "plastic", (.018, wide + .0015, 2 * rc + .009), (-x, yk, 0 if dive and x < .08 * L + .060 else z), .003, 1) for x in mid if abs(x - L / 2) > .05 and not (dive and abs(x - .08 * L - .095) < .045)))


def prop(m, L, h, w, r):
    """The safety prop, folded away: a red bar of folded steel along the right inner arm on its own pin, a seat like a U at its free end, a spring clip that holds it."""
    a, b, y, z = .535 * L, .885 * L, -(w - .012), 0.0
    m.add(slab("SAFETY PROP", "gasred", rounded([(-b, z - .0225), (-a, z - .0225), (-a, z + .0225), (-b, z + .0225)], .018, 4), SIDE, y - .0015, y + .0015, .0008), *(rbox("SAFETY PROP", "gasred", (b - a - .06, .012, .003), (-(a + b) / 2 - .01, y - .006, z + q * .021), .001, 0) for q in (1, -1)))
    m.add(slab("PROP SEAT", "worn", [(-b - .030, z - .024), (-b + .030, z - .024), (-b + .030, z - .014), (-b - .014, z - .014), (-b - .014, z + .014), (-b + .030, z + .014), (-b + .030, z + .024), (-b - .030, z + .024)], SIDE, y - .010, y + .002, .001))
    m.add(tube("PROP PIN", "zinc", [(-a - .028, -w + .002, z), (-a - .028, y - .008, z)], .009, 12 if m.close else 7), few(rbox("PROP CLIP", "zinc", (.022, .017, .003), (-b + .11, y + .001, z + q * .0245), .001, 0) for q in (1, -1)), few(rbox("PROP CLIP", "zinc", (.022, .003, .052), (-b + .11, y - .0085, z), .001, 0)))


@drawn("arm", limits=(700, 180, 24))
def roller(m, v):
    """A roller with its pin back to the arm, the left one, its middle at 0."""
    r, w = v.r, v.wide / 2
    m.add(revolve("LINK ROLLER", "poly_black", [(0, w), (r * .55, w), (r * .6, w * .8), (r * .86, w * .8), (r * .96, w * .7), (r, w * .4), (r, -w), (0, -w)], 28 if m.close else 14))
    if m.near:
        m.add(tube("LINK PIN", "zinc", [(0, -v.long, 0), (0, w + .006, 0)], v.thick, 16 if m.close else 8))


FIELDS = (Number("height", "Platform up to", 3.0, 20.0, .01),)
ASKS = ("arm", "face", "arm_wide", "width", "wheelbase", "nose", "under", "tyre_r", "tyre_w", "swing", "n", "look")
HOW = dict(asks=ASKS, work=work, rig=rig, head="deck", high=high, gives=("lifts_people",), fields=FIELDS, version=4)
STANDS = {"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": .8, "deck": 1.0}}
LIFT, DECK, DECK_REAR = Move("lift", "Platform up", 0.0, 20.0, "m", .05), Move("deck", "End slid out", 0.0, 1.6, "m", .01), Move("deck_rear", "Rear end slid out", 0.0, 1.6, "m", .01)
MODULES = (Arm("scissor", "Scissor", None, moves=(LIFT, DECK), stands=STANDS, **HOW),
           Shape("scissor_link", "Scissor arms", link, version=4, budget=LINK_MOST, asks=("long", "high", "thick", "wide", "part", "sizes", "look")), Shape("scissor_roller", "Roller", roller, budget=(700, 180, 24), asks=("r", "wide", "thick", "long")))
