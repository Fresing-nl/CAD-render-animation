"""The scissor of a scissor lift (task 0891d; its rig 0891a): pairs of steel tubes that cross, rollers on rails, cylinders between the arms, a cable along them.

Every scissor lift moves with ``rig``: the arms' **front** ends are pinned one over the other, their rear ends move forward as it goes up – the lowest on
rollers in the chassis' rails, the highest on rollers under the platform. One number, ``lift``, moves them all: the arms turn by the same angle, up or down.
Inner arms (``a``) rise to the rear, outer ones (``b``) to the front; the cylinder pushes between the inner arms of two pairs, one pair apart.
What differs from lift to lift stands in its size class (``geo``) and in ``STYLES``: the platform's shapes, how many cylinders, how the steel is painted.
"""
from __future__ import annotations

import math

from ._kit import Arm, Move, Node, Number, Put, Ram, Rig, Shape, hose
from ._lift import K, SIDE, drawn, few, rbox, revolve, rounded, slab, tube

MOST = 68.5                             # degrees the arms stand at when it is all the way up
GAP = .010                              # metres between an inner and an outer arm
STYLES = {  # look: (paint of the arms, the platform, its front end, its rear end, how far to the side its cylinders sit as a share of the room between the arms)
    "scissor_slab": ("rim", "scissor_deck", "scissor_deck_out", "", (0.0,)),
    "scissor_old": ("body", "scissor_old_deck", "scissor_old_out", "", (0.0,)),
    "scissor_rough": ("body", "scissor_rough_deck", "scissor_rough_out", "scissor_rough_out", (-.52, .52))}
LINK_MOST = (5200, 1150, 90)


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
    for k in range(1, n + 1):
        a, b = f"scissor_{k}a", f"scissor_{k}b"
        nodes += [Node(a, f"Scissor arm {k}, inner", base if k == 1 else f"scissor_{k - 1}b", (xf, 0.0, z0), "y", (lambda p, at: -angle(p)) if k == 1 else (lambda p, at: -2 * angle(p))),
                  Node(b, f"Scissor arm {k}, outer", a, (xf - L / 2, 0.0, z0), "y", lambda p, at: 2 * angle(p))]
        lower, upper = k in at_ram, k - 2 in at_ram
        side = round(abs(sides[0]) * g.room, 4)
        puts += [Put("scissor_link", {**one, "wide": g.yi, "part": 0, "sizes": (g.yo, g.r, s1 if lower else 0.0, d1, s2 if upper else 0.0, d2, side, 1 if k % 2 else 0)}, a, (xf, 0.0, z0), "arm"),
                 Put("scissor_link", {**one, "wide": g.yo, "part": 1, "sizes": (g.yi, g.r, 0.0, 0.0, 0.0, 0.0, 0.0, 0 if k % 2 else 1)}, b, (xf, 0.0, z0), "arm")]
    nodes += [Node("platform", "Platform", f"scissor_{n}b", (xf, 0.0, z0), "y", lambda p, at: -angle(p)), Node("deck_out", "Platform's end that slides out", "platform", (v.nose, 0.0, z0 + g.over), "slide", lambda p, at: p["deck"], (1.0, 0.0, 0.0))]
    roller = {"r": g.rr, "wide": .034, "thick": g.r}
    for s in (1, -1):
        puts += [Put("scissor_roller", {**roller, "long": round(g.y_low - g.yo, 4)}, "scissor_1b", (xf - L, s * g.y_low, z0), "arm", (1, s)), Put("scissor_roller", {**roller, "long": round(g.y_top - g.yi, 4)}, f"scissor_{n}a", (xf - L, s * g.y_top, z0), "arm", (1, s))]
    x1, Lp = v.nose, round(g.n["deck"] + v.wheelbase - g.n["wheelbase"], 4)
    slide = g.n["slide"]
    plain = {"long": Lp, "wide": round(g.n["deck_w"] * v.width / g.n["width"], 4), "look": v.look, "sizes": (g.over, g.yo, g.yi, g.rr, L, round(x1 - xf, 4), g.y_top), "ahead": slide, "count": round(v.height * 3.2808)}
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
    # the cable to the platform's box: clipped to the arms, a loop round every joint it passes
    r = g.n["cable"]
    off = .006 if r < .01 else OFF
    ya, yb, dz, e = g.room - r - off, g.yo + g.t / 2 + r + off, -.30 * g.deep, CLIP

    def near(k, end):
        """(node, point, the way out) of the cable at the front (0) or rear (1) end of the arm it takes in pair k."""
        return (f"scissor_{k}{'a' if k % 2 else 'b'}", (xf - (L - e if end else e), ya if k % 2 else yb, z0 + dz)), ((-1.0 if end else 1.0), 0.0, 0.0)
    for k in range(1, n):
        end = k % 2                                                    # pair 1 takes it from front to rear, pair 2 back to the front
        (A, da), (B, db) = near(k, end), near(k + 1, end)
        lines.append(hose(f"cable_{k}", f"Cable, joint {k}", A[0], A, da, B, db, r, 1.05 if r < .01 else SLACK))
    (A, da) = near(1, 0)
    lines.insert(0, hose("cable_0", "Cable out of the chassis", base, (base, (xf - .30 * L, ya, z0 - .5 * g.deep - .035)), (1.0, 0, 0), A, da, r, 1.12))
    if n % 2 == 0:                                                     # it ends at the front, where the platform is pinned
        B, db = near(n, 0)
        lines.append(hose("cable_top", "Cable to the platform", "platform", ("platform", (xf - .30 * L, yb, z0 + .5 * g.deep + .002)), (1.0, 0, 0), B, db, r, 1.10))
    steered(v, base, nodes, puts)
    feels = [("platform", (x1 - e * Lp, half * q, zf - .10)) for e in (0, 1) for q in (1, -1)]
    return Rig(moves, nodes, puts, rams, lines, ("platform", (x1 - Lp / 2, 0.0, zf)), marks, feels, look=v.look)


def steered(v, base, nodes, puts, guard="scissor_guard") -> None:
    """The yokes of the front wheels, which turn with them, and the plates that come down before a hole as soon as the platform goes up."""
    if v.look not in YOKES:
        return
    wb, y, z = v.wheelbase, round((v.width - v.tyre_w) / 2, 4), round(v.tyre_r * .985, 4)

    def turn(s):
        def value(p, at):                                              # as the frame turns the wheels: about a point beside the rear axle
            a = p.get("steer", 0.0)
            if abs(a) < 1e-6:
                return 0.0
            b = math.degrees(math.atan2(wb, abs(wb / math.tan(math.radians(abs(a)))) - s * y * (1 if a > 0 else -1)))
            return b if a > 0 else -b
        return value
    for s, t, i in ((1, "left", "l"), (-1, "right", "r")):
        nodes.append(Node(f"yoke_{i}", f"Wheel's yoke, {t}", base, (0.0, s * y, z), "z", turn(s)))
        puts.append(Put("scissor_yoke", {"r": v.tyre_r, "wide": v.tyre_w, "high": round(dict(v.n)["yoke"] - z, 4), "look": v.look}, f"yoke_{i}", (0.0, s * y, z), "arm", (1, s)))
    if "guard" in dict(v.n):
        nodes.append(Node("pothole", "Pothole plates", base, (0.0, 0.0, 0.0), "slide", lambda p, at: dict(v.n)["guard"] * min(1.0, p["lift"] / .15), (0.0, 0.0, -1.0)))
        puts.append(Put(guard, {"long": round(wb - 2 * v.tyre_r - .22, 4), "back": round(wb / 2 + .02, 4), "wide": round(v.width / 2 - .036, 4), "up": v.under}, "pothole", (0.0, 0.0, 0.0), "arm"))


YOKES = ("scissor_slab", "scissor_old", "mast_lift")
SLACK = 1.4                             # a thick cable's loop, against the straightest way it ever goes
OFF = .012                              # how far a thick cable stays off the arms
CLIP = .10                              # metres before a joint at which the cable leaves an arm


# --------------------------------------------------------------------------------------------- what it is made of
def lug(L, s0, rl, h, end, step=14.0):
    """The end of an arm: a plate as deep as the tube, round over its pin."""
    b = h / 2 - .004
    o = K.soft([(-s0 - .06, -b), (rl, -b), (rl, b), (-s0 - .06, b)], [0, rl * .80, rl * .80, 0], step)
    return [(-L - x, z) for x, z in o] if end else o


@drawn("arm", limits=LINK_MOST)
def link(m, v):
    """The two arms of a pair on one side of the crossing, along -x from the pin at 0 to the one at -``long``. ``part`` 0 = the inner ones (they hold the three pins
    of the pair, the tubes between them and the cylinder's seats), 1 = the outer ones."""
    L, h, t, y = v.long, v.high, v.thick, v.wide
    other, r, s1, d1, s2, d2, off, cable = v.sizes
    paint = STYLES[v.look][0]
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
        m.two(slab("LINK EAR", paint, lug(L, s0, rl, h, end, 6.0 if m.close else 20.0), SIDE, y - k, y + k, .003))
        m.two(tube("LINK BOSS", paint, [(-L * end, y - t / 2 - .002, 0), (-L * end, y + t / 2 + .002, 0)], r + .011, 20 if m.close else 12))
    m.two(tube("LINK BOSS", paint, [(-L / 2, y - t / 2 - .0035, 0), (-L / 2, y + t / 2 + .0035, 0)], r + .015, 22 if m.close else 12))
    if v.part == 0:
        a, b = y - t / 2 - .014, other + t / 2 + .006
        for x in (0, -L / 2, -L):
            m.two(tube("LINK PIN", "zinc", [(x, a, 0), (x, b, 0)], r, 20 if m.close else 10))
            m.two(few(revolve("LINK PIN", "zinc", [(0, .007), (r * .55, .007), (r * .72, .004), (r * .95, .004), (r * .95, 0)], 20, "z").moved([[1, 0, 0], [0, 0, 1], [0, -1, 0]], (x, b, 0))), few(rbox("LINK PIN KEEPER", "zinc", (.046, .004, .014), (x + (.030 if x > -L / 2 else -.030), b - .004, 0), .002, 1)))
        for s in ([.42 * L] if s1 and s2 else [.20 * L, .42 * L] if s1 else [.58 * L, .945 * L] if s2 else [.20 * L, .945 * L]):       # (none where the cylinder sweeps through)
            m.add(tube("LINK CROSS TUBE", paint, [(-s, -y + t / 2 - .003, 0), (-s, y - t / 2 + .003, 0)], .27 * h if h < .12 else .032, 18 if m.close else 10))
        w = y - t / 2                                                  # the plates that hold the cylinder, against the arms' inner faces
        for s, d, q in ((s1, d1, -1), (s2, d2, 1)):
            if not s:
                continue
            e = r + .024
            top = rounded([(-s - .5 * d - .05, q * (h / 2 - .012)), (-s + .5 * d + .05, q * (h / 2 - .012)), (-s + e, q * (d + e * .55)), (-s + e * .5, q * (d + e)), (-s - e * .5, q * (d + e)), (-s - e, q * (d + e * .55))][::q], .016, 3)
            seat = [w - .006] if not off else [w - .006, off + .5 * r + .052, off - .5 * r - .052]
            m.two(*(slab("LINK RAM EAR", paint, top, SIDE, a - .006, a + .006, 0) for a in seat))
            m.add(tube("LINK PIN", "zinc", [(-s, -w + .004, q * d), (-s, w - .004, q * d)], r * .95, 20 if m.close else 10))
            m.two(tube("LINK EAR", paint, [(-s, w + .004, q * d), (-s, max(seat[-1], off + .5 * r + .052) if off else .5 * w + .030, q * d)], r * 1.5, 20 if m.close else 10))
            if m.close:
                m.two(revolve("RAM SPACER", "zinc", [(r, 0), (r + .012, 0), (r + .012, .010), (r, .010)], 16, "z").moved([[1, 0, 0], [0, 0, 1], [0, -1, 0]], (-s, off + r + .030, q * d)))
    if cable:                                                          # the platform's cable, clipped along the arm on its left side
        rc = .011 if h > .15 else .0085
        off = .006 if rc < .01 else OFF
        yc = (y - t / 2 - rc - off) if v.part == 0 else (y + t / 2 + rc + off)
        z, e = -.30 * h, CLIP
        m.add(tube("CABLE", "hose", [(-e, yc, z), (-L + e, yc, z)], rc, 8 if m.close else 5))
        m.add(few([rbox("CABLE CLIP", "plastic", (.018, 2 * rc + 2 * off - .004, .026), (-x, yc, z), .003, 1) for x in [e + .01, .30 * L, .42 * L, .58 * L, .70 * L, L - e - .01]]))


@drawn("arm", limits=(700, 180, 24))
def roller(m, v):
    """A roller with its pin back to the arm, the left one, its middle at 0."""
    r, w = v.r, v.wide / 2
    m.add(revolve("LINK ROLLER", "poly_black", [(0, w), (r * .55, w), (r * .6, w * .8), (r * .86, w * .8), (r * .96, w * .7), (r, w * .4), (r, -w), (0, -w)], 28 if m.close else 14))
    if m.near:
        m.add(tube("LINK PIN", "zinc", [(0, -v.long, 0), (0, w + .006, 0)], v.thick, 16 if m.close else 8))


FIELDS = (Number("height", "Platform up to", 3.0, 20.0, .01),)
ASKS = ("arm", "face", "arm_wide", "width", "wheelbase", "nose", "under", "tyre_r", "tyre_w", "n", "look")
HOW = dict(asks=ASKS, work=work, rig=rig, head="deck", high=high, gives=("lifts_people",), fields=FIELDS, version=2)
STANDS = {"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": .8, "deck": 1.0}}
LIFT, DECK, DECK_REAR = Move("lift", "Platform up", 0.0, 20.0, "m", .05), Move("deck", "End slid out", 0.0, 1.6, "m", .01), Move("deck_rear", "Rear end slid out", 0.0, 1.6, "m", .01)
MODULES = (Arm("scissor", "Scissor", None, moves=(LIFT, DECK), stands=STANDS, **HOW),
           Shape("scissor_link", "Scissor arms", link, version=2, budget=LINK_MOST, asks=("long", "high", "thick", "wide", "part", "sizes", "look")), Shape("scissor_roller", "Roller", roller, budget=(700, 180, 24), asks=("r", "wide", "thick", "long")))
