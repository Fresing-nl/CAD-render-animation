"""What a spider and a lift on a trailer have in common (task 0891d): four legs that swing out and press the machine off its tracks or wheels, a lower arm that goes up
backwards – with a section that slides out of it, or with link bars beside it – and at its end a head that stays upright and holds the boom.
Boom, jib and basket are the boom lift's (``lift_turntable``). Sizes: a row a machine in ``lift_turntable.LOOKS``, put there by ``spider`` and ``trailer_lift``;
their sources in ``tasks/0891/REF-spiders.md``.

A row's ``arms``: A = the lower arm's pin (x, z), L = to the pin at its other end, out = how far its second section slides, lo … hi = its travel, h, w = its section;
piv, foot = the boom's pin and its cylinder's foot from that far pin; s = the cylinder's upper pin along the boom; ram = the lower arm's cylinder: (its foot from A: x, z; its upper pin: back along
the arm, below its middle); bar = the link bars' pin from A, () = none: a cylinder keeps the head upright.
``legs``: x = the pins' places (front, rear), y, z, yaw = how far they are swung out (front, rear), long = pin to foot as they are up, out = how far they slide out, parts, h, w, foot = the foot's pin over the ground, lift."""
from __future__ import annotations

import math

import numpy as np

from ..machine_arm import Move, Node, Put, Ram, Rig, hose
from ..machine_frame import SLEW, Arm, Legs, Shape
from . import lift_turntable as T
from ._lift import BOTH, SIDE, TOP, K, drawn, few, rbox, revolve, rounded, slab, tube
from ._tele import collar, ears, section
from .lift_bent import hull, of, pins

STUB = .40                              # so much of the inner section always looks out: the level cylinder's ear sits there
HALF = (-1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0)             # turned half round: the lower arm goes backwards
ASKS = ("look", "ring", "wheelbase", "width", "top")


def fine(*ps) -> list:
    """Small things one sees from close by only."""
    return [q for p in ps for q in few(p)]


# --------------------------------------------------------------------------------------------- the lower arm
def places(P) -> dict:
    """Pins with the lower arm level: A, its far end t, the boom's pin, the foot of its cylinder."""
    a = P.s.arms
    A = (P.x(a["A"][0]), P.z(a["A"][1]))
    t = (A[0] - a["L"], A[1])
    piv = (t[0] + a["piv"][0], t[1] + a["piv"][1])
    return {"A": A, "t": t, "pivot": piv, "foot": (t[0] + a["foot"][0], t[1] + a["foot"][1])}


def tb_of(s) -> float:
    """The head's two plates: this far from the middle."""
    return round(max(s.w, s.arms["w"]) / 2 + (.036 if s.arms.get("bar") else .020), 4)


def lower_r(s) -> float:
    return round(.24 * s.arms["h"] + .004, 3)


def first_long(a) -> float:
    return round(a["L"] - (STUB if a["out"] else 0.0), 4)


LEVEL = ((.33, -.62, -.06), (-.100, -.40, -.014))    # the level cylinder: its pin on the arm's stub and on the head, both from the far pin: x, z = a share of the arm's height and so much more


def rig(v, base) -> Rig:
    P = T.stood(v)
    s, a, q = P.s, P.s.arms, places(P)
    A, t = q["A"], q["t"]
    at = lambda p, y=0.0: (round(p[0], 5), y, round(p[1], 5))                                           # noqa: E731
    back = lambda p, at: -p["riser"]                                                                    # noqa: E731
    nodes = [Node("riser", "Lower arm", base, at(A), "y", back)]
    puts = [Put("fold_arm", {"part": 0, "look": P.name}, "riser", at(A), "arm", (1, 1), HALF)]
    last, rr = "riser", lower_r(s)
    moves = [Move("riser", "Lower arm at", a["lo"], a["hi"], "°", .5, a["lo"])]
    if a["out"]:
        nodes.append(Node("riser_2", "Lower arm, inner section", "riser", at(A), "slide", lambda p, at: p["reach"], (-1.0, 0.0, 0.0)))
        puts.append(Put("fold_arm", {"part": 1, "look": P.name}, "riser_2", at(A), "arm", (1, 1), HALF))
        moves.append(Move("reach", "Lower arm out", 0.0, a["out"], "m", .05))
        last = "riser_2"
    nodes.append(Node("lift_tower", "Head of the lower arm", last, at(t), "y", lambda p, at: p["riser"]))
    fx, fz, along, down = a["ram"]
    rams = [Ram("riser", "Lifting cylinder of the lower arm", (base, at((A[0] + fx, A[1] + fz))), ("riser", at((A[0] - along, A[1] - down))), rr)]
    level = [(t[0] + x, t[1] + k * a["h"] + c) for x, k, c in LEVEL]
    if a["bar"]:
        bx, bz = a["bar"]
        B, y = (A[0] + bx, A[1] + bz), round(a["w"] / 2 + .014, 4)
        nodes.append(Node("riser_bar", "Lower arm's link bars", base, at(B), "y", back))
        puts.append(Put("fold_bar", {"long": a["L"], "wide": y}, "riser_bar", at(B), "arm", (1, 1), HALF))
        third = (t[0] + bx, t[1] + bz)
    else:
        rams.append(Ram("riser_level", "Level cylinder of the head", (last, at(level[0])), ("lift_tower", at(level[1])), .022))
        third = level[1]
    puts.append(Put("fold_tower", {"look": P.name, "sizes": of(t, third, q["pivot"], q["foot"])}, "lift_tower", at(t), "arm"))
    pin = at(q["pivot"])
    n2, p2, end, tip = T.sections(s, P.name, pin, "lift_tower", lambda p, at: p["raise"], lambda p: p["extend"])
    al, dn = T.lift_pin(s)
    rams.append(Ram("raise", "Lifting cylinder of the boom", ("lift_tower", at(q["foot"])), ("boom", (pin[0] + al, 0.0, pin[2] - dn)), T.ram_r(s)))
    p3, lines = T.track(s, pin)
    y = tb_of(s) + .030
    lines += [hose(f"riser_hose_{k + 1}", "Hoses to the lower arm", base, (base, at((A[0] + .10, A[1] - .20), y + .022 * k)), (.5, 0, 1), ("riser", at((A[0] - .22, A[1] + .02), y + .022 * k)), (1, 0, .2), .009, 1.12) for k in range(2)]
    lines += [hose(f"tower_hose_{k + 1}", "Hoses to the head", last, (last, at((t[0] + .20, t[1] + .02), y + .022 * k)), (-1, 0, .3), ("lift_tower", at((t[0] - .02, t[1] + .24), y + .022 * k)), (0, 0, -1), .009, 1.12) for k in range(2)]
    lines += [hose(f"boom_hose_{k + 1}", "Hoses to the boom", "lift_tower", ("lift_tower", at((pin[0] + .02, pin[2] - .20), y + .022 * k)), (0, 0, 1), ("boom", at((pin[0] + .30, pin[2] + s.u), y + .022 * k)), (-1, 0, 0), .009, 1.12) for k in range(2)]
    moves += [Move("raise", "Boom at", s.low, s.most, "°", .5, s.stow), Move("extend", "Boom out", 0.0, s.out, "m", .05)]
    marks = [("boom", (pin[0] - s.back, 0.0, pin[2] + s.u + s.h / 2)), ("lift_tower", at((t[0] - .13, t[1])))]
    return Rig(moves, [*nodes, *n2], [*puts, *p2, *p3], rams, lines, None, marks).add(T.front_end(s, P.name, end, tip, lambda p: p["raise"], T.level_at(s, tip), s.low, s.most))


UPS = {"riser": .6, "reach": .02, "raise": .6, "extend": .02}
_KEPT: dict = {}


def kept(v) -> tuple:
    """The arm and the legs of this machine, on the ring that turns, as one rig: to see where the basket is."""
    k = v.key()
    if k not in _KEPT:
        while len(_KEPT) > 40:
            _KEPT.pop(next(iter(_KEPT)))
        r = Rig([SLEW], [Node("upper", "Upper part", "body", v.ring, "z", lambda q, at: q.get("slew", 0.0))])
        _KEPT[k] = r.add(rig(v, "upper"))
    return _KEPT[k]


def poses(v, pose):
    """What does not go: up with the legs up; the basket in the machine or on its own legs."""
    P = T.stood(v)
    s = P.s
    rest = {"riser": s.arms["lo"], "raise": s.stow}
    out = []
    if P.name.startswith("spider") and v.top < s.top - .012:            # its cylinder would lie in the turntable
        return [(f"This lift does not get lower than {s.top:.2f} m: its arms lie as close as they can", ("top", "door"))]
    if pose.get("legs", 100.0) < 99.5:
        moved = [k for k, most in UPS.items() if abs(pose.get(k, 0.0) - rest.get(k, 0.0)) > most]
        if abs(pose.get("slew", 0.0) - s.slew) > .6 and abs(pose.get("slew", 0.0) + s.slew) > .6:
            moved.append("slew")
        if moved:
            return [("The arms go up and turn only when all four legs are down: put the legs down first", ("to_legs", *("to_" + k for k in moved)))]
    r = kept(v)
    at = r.solve(pose)
    C = np.array([at.at(n, p) for n, p in r.feels])                          # the floor's corners: rear right … seen on the machine as it stands on its legs
    if len(C) == 4:
        u = np.stack(np.meshgrid(np.linspace(0, 1, 7), np.linspace(0, 1, 9)), -1).reshape(-1, 2)
        Q = C[0] + u[:, :1] * (C[2] - C[0]) + u[:, 1:] * (C[1] - C[0])
        R = np.vstack([Q, Q + [0, 0, .5], Q + [0, 0, 1.1]])
        a = math.radians(-pose.get("slew", 0.0))
        X = R - v.ring
        X = X @ np.array([[math.cos(a), math.sin(a), 0], [-math.sin(a), math.cos(a), 0], [0, 0, 1]]) + v.ring         # seen on the part that turns
        blocks = [(X, b) for b in T.boxes(P)] + [(R, (P.x(x0), P.x(x1), P.y(h), P.z(z))) for x0, x1, h, z in s.under]
        if any(((G[:, 0] > x0 - .04) & (G[:, 0] < x1 + .04) & (np.abs(G[:, 1]) < h + .04) & (G[:, 2] < z + .04)).any() for G, (x0, x1, h, z) in blocks):
            out.append(("The basket would stand in the machine itself: raise the boom or slide it out", ("to_raise", "to_extend", "to_riser", "to_jib", "to_turn")))
        elif pose.get("legs", 0.0) > 50 and any(over_leg(R, a, b) for a, b in lines_of(v, pose)):
            out.append(("The basket would stand on one of the legs: raise the boom or turn it further", ("to_raise", "to_slew", "to_riser", "to_jib", "to_turn")))
    if not out and in_arm(P, at, v.ring):
        out.append(("The boom would lie in the lower arm: raise the boom, or the lower arm", ("to_raise", "to_riser", "to_extend", "to_jib")))
    most = s.out_most
    if most and len(C):
        have = float(np.hypot(C[:, 0] - v.ring[0], C[:, 1]).max())
        if have > most + .10:
            out.append((f"The basket would be {have:.1f} m out, and this one goes {most:g} m out at most: lift the boom higher or pull it in", ("to_raise", "to_extend", "to_reach", "to_riser", "to_jib")))
    return out


def in_arm(P, at, ring) -> bool:
    """Whether the boom, its cylinder's upper pin or the jib touch the lower arm or what it stands on; all of them move in one upright plane."""
    s, a, q = P.s, P.s.arms, places(P)
    p = lambda node, x: at.at(node, (x[0], 0.0, x[1]))                                                  # noqa: E731
    A, t = p("riser", q["A"]), p("riser_2" if a["out"] else "riser", q["t"])
    piv, last = q["pivot"], "boom" if s.n == 1 else f"boom_{s.n}"
    b0, b1, tip = p("boom", (piv[0], piv[1] + s.u)), p(last, (piv[0] + s.r0 - .30 * s.q, piv[1] + s.u)), p(last, (piv[0] + s.r0, piv[1] + s.c))
    al, dn = T.lift_pin(s)
    k = np.linspace(.12, 1, 24)[:, None]
    hs = np.linspace(s.h, T.of_section(s, s.n - 1)[0], 24)
    X, r = [b0 + k * (b1 - b0), p("boom", (piv[0] + al, piv[1] - dn))[None], tip[None]], [hs / 2 + .026, [T.ram_r(s) * 1.25], [.12 * s.q]]
    if s.jib:
        j = (piv[0] + s.r0 + .22 * s.q, piv[1] + s.c)
        e = p("jib", (j[0] + s.jib, j[1]))
        X += [p("jib", j) + k * (e - p("jib", j)), e[None]]
        r += [np.full(24, .07 * s.q), [.16 * s.q]]
    h = (piv[0] + s.r0 + ((.22 * s.q + s.jib) if s.jib else 0.0), 0.0, piv[1] + s.c)
    m = T.rotator(s, h)                                                      # what holds the basket, under its floor
    X.append(np.array([at.at("platform", (m[0] + u * s.gap, 0.0, h[2] + s.off + w)) for u in (0, .5, 1) for w in (-.02, .10)]))
    r.append(np.full(6, .06))
    X, r = np.concatenate(X), np.concatenate(r)
    d = t - A
    f = np.clip((X - A) @ d / (d @ d), 0, 1)
    return bool((np.linalg.norm(X - A - f[:, None] * d, axis=1) < r + a["h"] / 2).any() or ((X[:, 2] - r < s.zr + .05 + at.value.get("raised", 0.0)) & (np.hypot(X[:, 0] - ring[0], X[:, 1]) < .40)).any())


def over_leg(R, a, b) -> bool:
    d = b - a
    t = np.clip((R - a) @ d / (d @ d), 0, 1)
    return bool((np.linalg.norm(R - a - t[:, None] * d, axis=1) < .20).any())


# --------------------------------------------------------------------------------------------- the legs
def leg_pins(v) -> list:
    """[(id, name, end: 1 front, -1 rear, side, (x, y, z) of its pin), …]"""
    P = T.stood(v)
    g = P.s.legs
    dx = v.wheelbase - P.s.wb
    return [(f"{e[0]}{t[0]}", f"{e} {t}", q, s, (round(g["x"][k] - (dx if g["x"][k] < -.6 else 0.0), 4), round(s * P.y(g["y"]), 4), g["z"])) for k, (e, q) in enumerate((("front", 1), ("rear", -1))) for s, t in ((1, "left"), (-1, "right"))]


def smooth(t) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


UPRIGHT = 88.0


def leg_at(g, k, p) -> tuple:
    """(swung out, its angle over the ground, slid out, how far the machine is lifted) at ``p`` % down."""
    up = g["lift"] * lifted(p)
    out = g["out"] * smooth((p - 20) / 50)
    touch = -math.degrees(math.asin((g["z"] - g["foot"]) / (g["long"] + g["out"])))
    if p < 70:
        a = UPRIGHT + (touch - UPRIGHT) * smooth(p / 70)
    else:
        a = -math.degrees(math.asin((g["z"] + up - g["foot"]) / (g["long"] + out)))
    return g["yaw"][k] * (smooth(p / 45) if g["swings"] else 1.0), a, out, up


def lifted(p) -> float:
    return min(1.0, max(0.0, (p - 70) / 30))


CRANK, INNER = (.07, .012), (-.42, .055)      # the leg cylinder: its pin on the leg (along; over its top), on the bracket (a row's ``ram`` says another: they stand close on a narrow one)


def crank(g) -> tuple:
    a, b = g.get("ram", (CRANK, INNER))[0]
    return a, round(g["h"] / 2 + .036 + b, 4)


def inner(g) -> tuple:
    return g.get("ram", (CRANK, INNER))[1]


def legs(v, base) -> Rig:
    P = T.stood(v)
    g = P.s.legs
    nodes, puts, rams, marks = [], [], [], []
    n = g["parts"]
    k = {"look": P.name}
    for i, name, q, s, at in leg_pins(v):
        e = 0 if q > 0 else 1
        x, y, z = at
        far = (round(x + q * g["long"], 4), y, z)
        nodes += [Node(f"swing_{i}", f"Leg's bracket, {name}", base, at, "z", lambda p, _at, q=q, s=s, e=e: q * s * leg_at(g, e, p["legs"])[0]),
                  Node(f"leg_{i}", f"Leg, {name}", f"swing_{i}", at, "y", lambda p, _at, q=q, e=e: q * leg_at(g, e, p["legs"])[1])]
        puts += [Put("fold_bracket", k, f"swing_{i}", at, "leg", (q, s)), Put("fold_leg_beam", {"part": 0, **k}, f"leg_{i}", at, "leg", (q, s))]
        on = f"leg_{i}"
        for j in range(1, n):
            nodes.append(Node(f"leg_{i}_{j + 1}", f"Leg, {name}, " + ("inner part" if j == n - 1 else "middle part"), on, at, "slide", lambda p, _at, e=e: leg_at(g, e, p["legs"])[2] / (n - 1), (float(q), 0.0, 0.0)))
            on = f"leg_{i}_{j + 1}"
            puts.append(Put("fold_leg_beam", {"part": j, **k}, on, at, "leg", (q, s)))
        nodes.append(Node(f"foot_{i}", f"Foot, {name}", on, far, "y", lambda p, _at, q=q, e=e: -q * leg_at(g, e, p["legs"])[1]))
        puts.append(Put("fold_foot", k, f"foot_{i}", far, "leg", (q, s)))
        c, b = crank(g), inner(g)
        rams.append(Ram(f"leg_{i}", f"Leg cylinder, {name}", (f"swing_{i}", (round(x + q * b[0], 4), y, round(z + b[1], 4))), (f"leg_{i}", (round(x + q * c[0], 4), y, round(z + c[1], 4))), .026))
        marks += [(f"foot_{i}", (far[0] + g["pad"] * math.cos(a), far[1] + g["pad"] * math.sin(a), z - g["foot"])) for a in np.arange(8) * math.pi / 4]
    return Rig([Move("legs", "Legs down", 0.0, 100.0, "%", 5.0)], nodes, puts, rams, marks=marks)


def lines_of(v, pose) -> list:
    """Each leg as a line from its pin to its foot, seen on the machine as it stands (what lifts it is left out)."""
    g = T.LOOKS[v.look].legs
    out = []
    for _i, _name, q, s, (x, y, z) in leg_pins(v):
        w, a, o, _up = leg_at(g, 0 if q > 0 else 1, pose.get("legs", 0.0))
        L = g["long"] + o
        w, a = math.radians(w), math.radians(a)
        out.append((np.array([x, y, z]), np.array([x + q * L * math.cos(a) * math.cos(w), y + s * L * math.cos(a) * math.sin(w), z + L * math.sin(a)])))
    return out


# --------------------------------------------------------------------------------------------- shapes of the arm
@drawn("arm", limits=(9000, 1500, 260))
def arm(m, v):
    """The lower arm from its pin at 0 along +x. ``part`` 0 = the outer section with its cylinder's ears, 1 = the inner one that slides out, with the far pin's eye."""
    s = T.LOOKS[v.look]
    a = s.arms
    L, h, w, tele = a["L"], a["h"], a["w"], a["out"] > 0
    t = max(.006, h * .035)
    d = min(h, w) * .16
    r = h * .46
    if v.part == 0:
        x1 = first_long(a) if tele else L
        section(m, "RISER", "body", -.03, x1 if tele else L - .02, h, w, t, "box", open_=(False, tele), deep=x1 - .1)
        if tele:
            collar(m, x1, h, w, "body", "box", long=.08, grow=.010, inner=(h - d, w - d))
        fx, fz, along, down = a["ram"]
        rr = lower_r(s)
        ears(m, along, -down, rr * 1.12 + .014, .014, .046, .018, -h / 2 + .008, "body", wide=.13, name="RISER EAR")
        m.box(0, x1, w / 2, -h / 2, h / 2)
        eyes = [0.0] if tele else [0.0, L]
        if m.near:
            for q in BOTH:
                m.add(*(tube("RISER PIPE", "zinc", [(.24, q * (w / 2 + .010), z), (x1 - .25, q * (w / 2 + .010), z)], .007, 8 if m.close else 5) for z in (h * .10, h * .10 + .022)))
                m.add(*fine(*(rbox("PIPE CLIP", "plastic", (.03, .022, .056), (x, q * (w / 2 + .008), h * .10 + .011), .004, 1) for x in np.linspace(.45, x1 - .40, max(3, round(x1 / .8))))))
    else:
        section(m, "RISER", "body", .05, L - .02, h - d, w - d, t, "box", open_=(True, False), deep=.2)
        m.box(L - STUB, L, w / 2 - d / 2, -h / 2, h / 2)
        (x, k, c), _ = LEVEL
        ears(m, L - x, k * h + c, .034, .010, .032, .012, -(h - d) / 2 + .006, "body", wide=.07, name="LEVEL EAR")
        eyes = [L]
    n = 28 if m.close else 14
    ww = w / 2 if v.part == 0 else (w - d) / 2
    for x in eyes:                                                           # its ends are round, a pin through each
        m.add(tube("RISER BOSS", "body", [(x, -ww - .004, 0), (x, ww + .004, 0)], r if v.part == 0 else r * .86, n), tube("RISER PIN", "castiron", [(x, -tb_of(s) - .022, 0), (x, tb_of(s) + .022, 0)], .024, 16 if m.close else 8))


@drawn("arm", limits=(3000, 500, 60))
def bar(m, v):
    """The two flat link bars beside the lower arm that keep its head upright, from their pin at 0."""
    L, y = v.long, v.wide
    o = rounded([(-.036, -.034), (L + .036, -.034), (L + .036, .034), (-.036, .034)], .033, 6 if m.close else 2)
    for q in BOTH:
        m.add(slab("RISER LINK", "body", o, SIDE, q * y - .008, q * y + .008, .003))
    m.add(*fine(*(tube("RISER LINK CROSS", "body", [(x, -y, 0), (x, y, 0)], .012, 8) for x in (L * .36, L * .70))))


@drawn("arm")
def tower(m, v):
    """The head at the lower arm's end (its pin = 0): two plates that hold the boom's pin and its cylinder's foot, below them the level cylinder or the link bars."""
    s = T.LOOKS[v.look]
    a, tb = s.arms, tb_of(s)
    third, piv, foot = (v.sizes[k:k + 2] for k in (0, 2, 4))
    n = 22 if m.close else 14 if m.near else 7
    r = max(.055, .15 * (s.h / .40) ** .5 * .62)
    b = -.105                                                                # its straight back edge
    o = hull([(0, 0, .062), (*third, .042), (*piv, r * 1.35), (foot[0], foot[1], .055), (min(b, piv[0] - r * .6), piv[1] - .05, .05), (b, .02, .035)], n)
    hole = []
    if m.near and piv[1] > .5:                                               # an opening cut out of it, as they have
        z0, z1 = .16, piv[1] - .19
        if z1 - z0 > .14:
            hole = [rounded([(b + .055, z0), (min(foot[0], .10) - .03, max(z0, foot[1] - .02) if foot[1] < z1 else z0), (max(piv[0] + .02, -.02), z1), (b + .055, z1)], .035, 5)]
    for q in BOTH:
        m.add(slab("RISER HEAD", "body", o, SIDE, q * tb - .009, q * tb + .009, .003, holes=hole))
        m.add(tube("RISER HEAD BOSS", "body", [(piv[0], q * (tb + .006), piv[1]), (piv[0], q * (tb + .022), piv[1])], r * .80, 24 if m.close else 12))
        m.add(tube("RISER HEAD BOSS", "body", [(0, q * (tb + .006), 0), (0, q * (tb + .018), 0)], .046, 20 if m.close else 10))
    zw = max(.12, a["h"] / 2 + .05)
    m.add(rbox("RISER HEAD WEB", "body", (.014, 2 * tb, max(.08, piv[1] - s.h / 2 - .10 - zw)), (b + .030, 0, (zw + piv[1] - s.h / 2 - .10) / 2), .003, 1))
    pins(m, [(*piv, r * .40), (*foot, .020), (*third, .013)], -tb, tb, "RISER HEAD PIN")
    m.box(b, max(foot[0], .05), tb, -.06, piv[1] + r)


# --------------------------------------------------------------------------------------------- shapes of the legs
@drawn("leg", limits=(3200, 700, 90))
def bracket(m, v):
    """What a leg hangs in, its pin = 0, the leg to +x: two cheeks on an upright post it swings on, back to where its cylinder sits."""
    g = T.LOOKS[v.look].legs
    h, w = g["h"], g["w"]
    b = inner(g)
    y = max(w / 2 + .013, .052)
    n = 20 if m.close else 10 if m.near else 6
    o = hull([(0, 0, h * .5 + .012), (*b, .040), (b[0] + .06, -.035, .025), (0, -.045, .045)], n)
    for q in BOTH:
        m.add(slab("LEG BRACKET", "body", o, SIDE, q * y - .008, q * y + .008, .003))
    m.add(rbox("LEG BRACKET WEB", "body", (abs(b[0]) - .10, 2 * y, .014), (b[0] / 2 - .03, 0, -.052), .003, 1))
    pins(m, [(0, 0, .024), (*b, .014)], -y, y, "LEG PIN")
    if m.near:
        r = y + .012
        if g["swings"]:                                                      # the disc it swings on, under the leg as it points down
            m.add(revolve("LEG SWIVEL", "castiron", [(0, -.135), (r, -.135), (r, -.112), (r - .010, -.106), (r - .010, -.086), (0, -.086)], 32 if m.close else 14, "z"))


def beam_size(g, k) -> tuple:
    d = .024
    return round(g["h"] - k * d, 4), round(g["w"] - k * d, 4)


@drawn("leg", limits=(3000, 600, 80))
def beam(m, v):
    """A leg's part ``part`` along +x from its pin at 0: the box with the cylinder's crank on top; what slides out of it; the last one ends in the foot's fork."""
    g = T.LOOKS[v.look].legs
    n, k, L = g["parts"], v.part, g["long"]
    h, w = beam_size(g, k)
    x0, x1 = (-.02 if k == 0 else .10 + .05 * k), L - .06 if k == n - 1 else L - .22 + .05 * k
    section(m, "LEG", "body", x0, x1, h, w, .006, "box", r=.014, open_=(k > 0, k < n - 1), deep=x1 - x0 - .06 if k < n - 1 else .1)
    m.box(x0, x1, w / 2, -h / 2, h / 2)
    if k < n - 1:
        collar(m, x1, h, w, "body", "box", long=.05, grow=.007, r=.014, pads=False)
    if k == 0:
        c = crank(g)
        y = w / 2 - .007
        o = hull([(*c, .034), (c[0] - .06, h / 2 - .02, .03), (c[0] + .13, h / 2 - .02, .02)], 16 if m.close else 7)
        for q in BOTH:
            m.add(slab("LEG CRANK", "body", o, SIDE, q * y - .007, q * y + .007, .002))
        pins(m, [(*c, .014)], -y, y, "LEG CRANK PIN")
        m.add(tube("LEG BOSS", "body", [(0, -w / 2 - .003, 0), (0, w / 2 + .003, 0)], h * .5, 26 if m.close else 12))
        if m.near:                                                           # a yellow and black mark, seen from beside
            for q in BOTH:
                xs = np.linspace(L * .52, L * .52 + .28, 5)
                m.add(*(rbox("LEG MARK", "signal" if j % 2 == 0 else "ink", (.068, .0016, h * .52), (x, q * (w / 2 + .0006), 0), 0, 0) for j, x in enumerate(xs)) if x1 > L * .52 + .34 else ())
    if k == n - 1:
        o = rounded([(x1 - .05, -h * .42), (L + .010, -.034), (L + .038, 0), (L + .010, .034), (x1 - .05, h * .42)], [.004, .03, .034, .03, .004], 6 if m.close else 3)
        for q in BOTH:
            m.add(slab("LEG FORK", "body", o, SIDE, q * .032 - .006, q * .032 + .006, .002))
        pins(m, [(L, 0, .015)], -.032, .032, "FOOT PIN")


@drawn("leg", limits=(1800, 420, 60))
def foot(m, v):
    """The round foot under its pin at 0: a steel dish on a rubber sole."""
    g = T.LOOKS[v.look].legs
    f, r = g["foot"], g["pad"]
    m.add(revolve("FOOT PLATE", "chassis", [(0, -f + .012), (r, -f + .012), (r + .004, -f + .020), (r - .004, -f + .028), (r * .5, -f + .034), (.034, -.030), (0, -.030)], 40 if m.close else 20 if m.near else 9, "z"),
          revolve("FOOT SOLE", "rubber", [(0, -f), (r * .94, -f), (r * .94, -f + .013), (0, -f + .013)], 40 if m.close else 18 if m.near else 8, "z"),
          tube("FOOT EYE", "chassis", [(0, -.024, 0), (0, .024, 0)], .030, 20 if m.close else 9), rbox("FOOT EYE", "chassis", (.046, .040, .036), (0, 0, -.022), .004, 1))


# --------------------------------------------------------------------------------------------- the covers beside the arm
def covers(m, side, half, slot, r=.035, front=None, lean=.10, name="HOOD", mat="body", ends=.10):
    """Two painted covers, one on each side of the arm: ``side`` = their outline (x, z), ``half`` wide, free between ±``slot``; rounded at both ends in plan. -> {side: its skin}."""
    side = np.asarray(side, float)
    a, b, z0, top = side[:, 0].min(), side[:, 0].max(), side[:, 1].min(), side[:, 1].max()
    seg = 10 if m.close else 5
    so = rounded(side, min(.09, (top - z0) * .3), seg)
    po = rounded([(a, -half + ends), (a + ends * 1.3, -half), (b - ends * 1.3, -half), (b, -half + ends), (b, half - ends), (b - ends * 1.3, half), (a + ends * 1.3, half), (a, half - ends)], .10, seg + 2)
    fo = rounded([(half + .02, z0 - .1), (half + .005, z0 + .3 * (top - z0)), (half - lean * .5, top - .05), (half - lean - .10, top + .03), (-half + lean + .10, top + .03), (-half + lean * .5, top - .05), (-half - .005, z0 + .3 * (top - z0)), (-half - .02, z0 - .1)], .10, seg)
    skins, n0 = {}, len(m.parts)
    for q in BOTH:
        y0, y1 = sorted((q * slot, q * (half + .05)))
        if m.light:
            from ._lift import shell
            m.add(shell(name, mat, [(so, SIDE, y0, y1), (po, TOP, z0, top + .1)]))
            continue
        f = skins[q] = T.three_views(so, po, fo, r, .06, (y0, y1))
        if m.close:
            from .truck_small_hidden import skin
            m.add(skin(name, mat, f, .0075))
        else:
            m.add(K.cast(name, mat, f, .011, tol=1.2, even=2))
    for p in m.parts[n0:]:
        p.zone = 1                                                           # the second paint
    m.box(a, b, half, z0, top - .02)
    return skins


JIBS = Move("jib", "Jib at", -90.0, 85.0, "°", 1.0)
MOVES = (Move("riser", "Lower arm at", -12.0, 86.0, "°", .5), Move("reach", "Lower arm out", 0.0, 4.0, "m", .05), Move("raise", "Boom at", -30.0, 80.0, "°", .5), Move("extend", "Boom out", 0.0, 24.0, "m", .05), JIBS, T.TURN)
MODULES = (
    Arm("fold_arm", "Folding arm", None, asks=ASKS, rig=rig, moves=MOVES, head="deck", gives=("lifts_people",), high=lambda v: v.top, poses=poses,
        stands={"half": {"legs": 1.0, "riser": .45, "raise": .45, "extend": .3, "jib": .55}, "up": {"legs": 1.0, "riser": 1.0, "reach": 1.0, "raise": 1.0, "extend": 1.0, "jib": .9}, "out": {"legs": 1.0, "riser": .8, "raise": .55, "extend": .2, "jib": .5}}),
    Legs("fold_legs", "Four legs that swing out", None, asks=ASKS, pairs=2, rig=legs, moves=(Move("legs", "Legs down", 0.0, 100.0, "%", 5.0),), gives=("legs",), raises=lambda v: (T.LOOKS[v.look].legs["lift"], lambda p: lifted(p["legs"]))),
    Shape("fold_arm", "Lower arm", arm, asks=("part", "look"), budget=(9000, 1500, 260)), Shape("fold_bar", "Link bars", bar, asks=("long", "wide"), budget=(3000, 500, 60)), Shape("fold_tower", "Head of the lower arm", tower, asks=("look", "sizes")),
    Shape("fold_bracket", "Leg's bracket", bracket, asks=("look",), budget=(3200, 700, 90)), Shape("fold_leg_beam", "Leg", beam, asks=("part", "look"), budget=(3000, 600, 80)), Shape("fold_foot", "Foot", foot, asks=("look",), budget=(1800, 420, 60)))
