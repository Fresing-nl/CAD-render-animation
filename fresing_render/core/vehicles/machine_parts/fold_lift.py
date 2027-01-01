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
from functools import lru_cache

import numpy as np

from ..machine_arm import Line, Move, Node, Put, Ram, Rig
from ..machine_frame import SLEW, Arm, Legs, Shape
from . import lift_services as S, lift_slides as D, lift_turntable as T
from ._lift import BOTH, FLAT, FRONT, SIDE, TOP, K, bent, bolt, circle, drawn, few, laid, rbox, revolve, rounded, slab, tube
from ._tele import ears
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


OFF = .24                               # the pipes along the lower arm begin and end so far from its pins


def arm_track(a) -> dict:
    """The cable track over the lower arm's slide, on its left; places along the arm from its pin. As ``lift_services.layout`` gives a boom's."""
    way, r = a["out"], .030
    fixed = round(min(way / 2 + a["L"] * .42, first_long(a) - .165), 4)
    m0 = round(fixed - way / 2, 4)
    return dict(a=m0, fixed=fixed, way=way, r=r, y=-round(a["w"] / 2 + .050, 4), long=round(way / 2 + .14, 4), z=-.010, bed=-.026, tube_z=.054, tray=(round(m0 - .10, 4), round(fixed + .03, 4)), tube=(m0, round(a["L"] - .17, 4)))


def way_up(P) -> dict:
    """Where the lines' fittings are, with the lower arm level: "root" on the turntable, "first" / "end" at the arm's two ends, "in" and "out" on its head; "back" = as "out", on its right, for the cylinder in the boom."""
    s, a, q = P.s, P.s.arms, places(P)
    A, t, piv, y = q["A"], q["t"], q["pivot"], S.side_of(s)
    at = lambda x, z, y=y: (round(x, 5), y, round(z, 5))                                               # noqa: E731
    k = arm_track(a) if a["out"] else None
    end = at(A[0] - k["tube"][1] - .024, A[1] + k["tube_z"], max(y, -k["y"])) if k else at(t[0] + OFF, A[1] + a["h"] * .10)
    return {"root": at(A[0] + .10, A[1] - .20), "first": at(A[0] - OFF, A[1] + (-a["h"] * .34 if k else a["h"] * .10)), "end": end, "in": at(t[0] - .02, t[1] + .24), "out": at(piv[0] + .02, piv[1] - .16),
            "back": at(piv[0] + .02, piv[1] - .16, -y)}


SADDLE_PIN = .026                       # the lug's hole under the lower arm


def saddle_at(P) -> tuple:
    """A trailer lift's road saddle, on its drawbar under the lower arm as that lies folded, turned half round: (how far along the arm from its pin, x there, the arm's middle there, its angle)."""
    a = P.s.arms
    rx, A, lo = P.x(P.s.ring), places(P)["A"], math.radians(a["lo"])
    x = -P.wb + 1.96 * P.wb / 3.08
    d = (x - (2 * rx - A[0])) / math.cos(lo)
    return round(d, 4), round(x, 4), round(A[1] + d * math.sin(lo), 4), lo


def ram_foot(P) -> tuple:
    """The foot of the lower arm's cylinder: its place from the arm's pin, but never lower than the turntable's plate leaves free."""
    a = P.s.arms
    return P.x(a["A"][0]) + a["ram"][0], max(P.z(a["A"][1]) + a["ram"][1], P.s.zr + .045 + lower_r(P.s) * .9 + .004)


def slide_push(s) -> tuple:
    """The cylinder in the lower arm that slides its inner section out: (its radius, from pin to pin when it is in)."""
    a = s.arms
    d = min(a["h"], a["w"]) * .16
    r = D.push_r(a["h"] - d, a["w"] - d, .040)
    return r, D.push_long(a["out"], r)


LEVEL = ((.33, -.62, -.06), (-.112, -.44, -.018))    # the level cylinder: its pin on the arm's stub and on the head, both from the far pin: x, z = a share of the arm's height and so much more


def rig(v, base) -> Rig:
    P = T.stood(v)
    s, a, q = P.s, P.s.arms, places(P)
    A, t = q["A"], q["t"]
    at = lambda p, y=0.0: (round(p[0], 5), y, round(p[1], 5))                                           # noqa: E731
    back = lambda p, at: -p["riser"]                                                                    # noqa: E731
    nodes = [Node("riser", "Lower arm", base, at(A), "y", back)]
    puts = [Put("fold_arm", {"part": 0, "look": P.name, "ahead": saddle_at(P)[0] if a["bar"] and not s.legs["swings"] else 0.0}, "riser", at(A), "arm", (1, 1), HALF)]
    last, rr, rams_ = "riser", lower_r(s), []
    moves = [Move("riser", "Lower arm at", a["lo"], a["hi"], "°", .5, a["lo"])]
    if a["out"]:
        nodes.append(Node("riser_2", "Lower arm, inner section", "riser", at(A), "slide", lambda p, at: p["reach"], (-1.0, 0.0, 0.0)))
        puts.append(Put("fold_arm", {"part": 1, "look": P.name, "ahead": 0.0}, "riser_2", at(A), "arm", (1, 1), HALF))
        moves.append(Move("reach", "Lower arm out", 0.0, a["out"], "m", .05))
        last = "riser_2"
        k, (r_, far_) = arm_track(a), slide_push(s)
        rams_ = [Ram("reach", "Cylinder in the lower arm", ("riser_2", at((A[0] - far_, A[1]))), ("riser", at(A)), r_)]
        w2 = (a["w"] - min(a["h"], a["w"]) * .16) / 2
        puts += [Put("lift_track_tray", {"long": round(k["tray"][1] - k["tray"][0], 4), "wide": .066, "side": -1, "count": 0, "drop": 0.0, "ahead": round(k["fixed"] - k["tray"][0], 4)}, "riser", at((A[0] - k["tray"][0], A[1] + k["bed"]), -k["y"]), "arm", (1, 1), HALF),
                 Put("lift_track_tray", {"long": round(k["tube"][1] - k["tube"][0], 4), "wide": round(-k["y"] - w2, 4), "side": -1, "count": 1, "ahead": round(1.0 + max(0.0, S.side_of(s) + k["y"]), 4), "drop": 0.0}, "riser_2", at((A[0] - k["tube"][0], A[1] + k["tube_z"]), -k["y"]), "arm", (1, 1), HALF)]
    nodes.append(Node("lift_tower", "Head of the lower arm", last, at(t), "y", lambda p, at: p["riser"]))
    _x, _z, along, down = a["ram"]
    over = (0.0, -1.0, 0.0)                                                   # its ports look up, away from the turntable
    rams = [*rams_, Ram("riser", "Lifting cylinder of the lower arm", (base, at(ram_foot(P))), ("riser", at((A[0] - along, A[1] - down))), rr, over)]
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
    rams.append(Ram("raise", "Lifting cylinder of the boom", ("lift_tower", at(q["foot"])), ("boom", (pin[0] + al, 0.0, pin[2] - dn)), T.ram_r(s), over))
    rams.append(T.push(s, pin))
    p3, lines = S.tracks(s, pin)
    W, G, down, o = way_up(P), S.layout(s)["root"], (0, 0, -1), .009
    if a["out"]:
        def path(at_, p, k=arm_track(a)):
            q = A[0] - float(at_("riser_2", (A[0] - k["a"], 0.0, A[1]), "riser")[0])
            r, lo, y = k["r"], A[1] + k["z"], -k["y"]
            xl, u = (q + k["fixed"] - k["long"]) / 2, np.linspace(math.pi / 2, 3 * math.pi / 2, 9)
            return [(A[0] - q, y, lo + 2 * r), *[(A[0] - xl - r * math.cos(c), y, lo + r + r * math.sin(c)) for c in u], (A[0] - k["fixed"], y, lo)]
        lines.append(Line("arm_track", "Cable track of the lower arm", "riser", path, "lift_track", {"wide": .046, "thick": .026}, True))
    lines += [S.tied("riser_hose", "Hoses to the lower arm", base, (base, W["root"]), (.5, 0, 1), ("riser", W["first"]), (1, 0, .2), o, 1.10), S.tied("tower_hose", "Hoses to the head", last, (last, W["end"]), (-1, 0, 0), ("lift_tower", W["in"]), (-.3, 0, -1), o, 1.05),
              S.tied("boom_hose", "Hoses to the boom", "lift_tower", ("lift_tower", W["out"]), (0, 0, 1), ("boom", (pin[0] + G[0], G[1], pin[2] + s.u)), (-1, 0, 0), o, 1.12), *T.push_hose(s, "lift_tower", pin, W["back"])]
    moves += [Move("raise", "Boom at", s.low, s.most, "°", .5, s.stow), Move("extend", "Boom out", 0.0, s.out, "m", .05)]
    marks = [("boom", (pin[0] - s.back, 0.0, pin[2] + s.u + s.h / 2)), ("lift_tower", at((t[0] - .13, t[1])))]
    return Rig(moves, [*nodes, *n2], [*puts, *p2, *p3], rams, lines, None, marks).add(T.front_end(s, P.name, end, tip, lambda p: p["raise"], T.level_at(s, tip), s.low, s.most))


UPS = {"riser": .6, "reach": .02, "raise": .6, "extend": .02, "turn": 2.0}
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
    if not s.legs["swings"] and pose.get("riser", rest["riser"]) < s.arms["lo"] + 11.0 and .6 < 180.0 - abs(pose.get("slew", 0.0)) < 14.0:
        return [("The lower arm lies in its saddle on the drawbar: raise it a little before it turns", ("to_riser", "to_slew"))]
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
        if not s.legs["swings"]:
            _d, x, z, _lo = saddle_at(P)
            blocks.append((R, (x - .10, x + .10, .10, z)))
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
def leg_y(P) -> float:
    """How far a leg's pin is from the machine's middle: on a narrow one so far that the brackets, which reach in behind their pins, stay clear of each other."""
    g = P.s.legs
    a = math.radians(max(g["yaw"]))
    return round(max(P.y(g["y"]), -inner(g)[0] * math.sin(a) + (max(g["w"] / 2 + .013, .052) + .014) * math.cos(a) + .018), 4)


def leg_pins(v) -> list:
    """[(id, name, end: 1 front, -1 rear, side, (x, y, z) of its pin), …]"""
    P = T.stood(v)
    g = P.s.legs
    dx = v.wheelbase - P.s.wb
    return [(f"{e[0]}{t[0]}", f"{e} {t}", q, s, (round(g["x"][k] - (dx if g["x"][k] < -.6 else 0.0), 4), round(s * leg_y(P), 4), g["z"])) for k, (e, q) in enumerate((("front", 1), ("rear", -1))) for s, t in ((1, "left"), (-1, "right"))]


def smooth(t) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


UPRIGHT, TOUCH = 88.0, 70.0                  # degrees as it is folded up; % down where the feet touch the ground: from there on it lifts


def print_at(g, p=100.0) -> float:
    """How far out from its pin, level over the ground, a leg's foot stands with the machine so far lifted: at its end, all of what slides out is out."""
    return math.sqrt((g["long"] + g["out"]) ** 2 - (g["z"] + g["lift"] * lifted(p) - g["foot"]) ** 2)


def leg_at(g, k, p) -> tuple:
    """(swung out, its angle over the ground, slid out, how far the machine is lifted) at ``p`` % down. From where the foot touches (``TOUCH``) it stands still on the ground: a leg that slides out
    keeps back the last of its stroke and gives it as the machine goes up; one of a single piece slides on its shoe (``shoe_at``)."""
    up = g["lift"] * lifted(p)
    high = g["z"] + up - g["foot"]
    if g["parts"] > 1:
        there = math.hypot(print_at(g), high) - g["long"]                    # so far out that the foot is where it stands in the end
        out = there * smooth((p - 20) / (TOUCH - 20))
    else:
        out = 0.0
    if p < TOUCH:
        touch = -math.degrees(math.asin(high / (g["long"] + (there if g["parts"] > 1 else 0.0))))
        a = UPRIGHT + (touch - UPRIGHT) * smooth(p / TOUCH)
    else:
        a = -math.degrees(math.asin(high / (g["long"] + out)))
    return g["yaw"][k] * (smooth(p / 45) if g["swings"] else 1.0), a, out, up


@lru_cache(64)
def _rests(h, foot, r, way) -> float:
    dish = [(foot - .034, 0.0, r + .004), (.048, 0.0, .036)] if way < 0 else [(foot - .031, 0.0, r), (foot - .041, r + SHOE - .012, r + SHOE + way)]
    for a in np.arange(UPRIGHT, -60.0, -.5):
        t, ok = math.radians(90.0 - a), True
        for d, s0, s1 in dish:                                               # what stands highest on the foot, from its middle to its edge: along the leg and square to it
            s = np.linspace(s0, s1, 12)
            u, w = d * math.cos(t) + s * math.sin(t), d * math.sin(t) - s * math.cos(t)
            ok = ok and bool((w >= np.interp(u, [-.045, -.010, .055, .060], [0.0, .043, .42 * h + .009, h / 2 + .010])).all())
        if ok:
            return float(a)
    return -60.0


def rest_at(g) -> float:
    """The leg's angle over the ground from which its foot hangs level. With the leg folded up further the foot lies against its stop and stands beside the leg's end, its sole outwards: hanging level it would
    stand in the leg."""
    a = _rests(beam_size(g, g["parts"] - 1)[0], g["foot"], g["pad"], shoe_way(g) if g["parts"] == 1 else -1.0)
    return max(a, leg_at(g, 0, TOUCH)[1] + .5)                              # (level before it touches, whatever its size)


def shoe_way(g) -> float:
    """How far a leg of a single piece draws its pin in over the ground as it lifts the machine: so far it slides on its shoe. 0 = a leg that slides out."""
    return 0.0 if g["parts"] > 1 else print_at(g, TOUCH) - print_at(g)


def shoe_at(g, p) -> float:
    """Where the shoe's middle is, out from the leg's pin: from half its way inside to half of it outside, and between them it stands still on the ground."""
    return 0.0 if g["parts"] > 1 else print_at(g, TOUCH) - print_at(g, max(p, TOUCH)) - shoe_way(g) / 2


def lifted(p) -> float:
    return min(1.0, max(0.0, (p - TOUCH) / (100 - TOUCH)))


CRANK, INNER = (.07, .012), (-.42, .055)      # the leg cylinder: its pin on the leg (along; over its top), on the bracket (a row's ``ram`` says others, and how thick it is: they stand close on a narrow one)


def crank(g) -> tuple:
    a, b = g.get("ram", (CRANK, INNER))[0]
    return a, round(g["h"] / 2 + .036 + b, 4)


def inner(g) -> tuple:
    return g.get("ram", (CRANK, INNER))[1]


def leg_ram(g) -> float:
    return (*g.get("ram", (CRANK, INNER)), .026)[2]


def legs(v, base) -> Rig:
    P = T.stood(v)
    g = P.s.legs
    nodes, puts, rams, marks, lines = [], [], [], [], []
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
        if n > 1:
            nodes.append(Node(f"foot_{i}", f"Foot, {name}", on, far, "y", lambda p, _at, q=q, e=e: -q * min(leg_at(g, e, p["legs"])[1], rest_at(g))))
            puts.append(Put("fold_foot", {"part": 0, **k}, f"foot_{i}", far, "leg", (q, s)))
        else:                                                                # the plate under its pin slides in a shoe that stays where it stands
            nodes += [Node(f"glide_{i}", f"Foot's plate, {name}", on, far, "y", lambda p, _at, q=q, e=e: -q * min(leg_at(g, e, p["legs"])[1], rest_at(g))),
                      Node(f"foot_{i}", f"Shoe, {name}", f"glide_{i}", far, "slide", lambda p, _at: shoe_at(g, p["legs"]), (float(q), 0.0, 0.0))]
            puts += [Put("fold_foot", {"part": 1, **k}, f"glide_{i}", far, "leg", (q, s)), Put("fold_foot", {"part": 2, **k}, f"foot_{i}", far, "leg", (q, s))]
        c, b = crank(g), inner(g)
        rams.append(Ram(f"leg_{i}", f"Leg cylinder, {name}", (f"swing_{i}", (round(x + q * b[0], 4), y, round(z + b[1], 4))), (f"leg_{i}", (round(x + q * c[0], 4), y, round(z + c[1], 4))), leg_ram(g)))
        half = shoe_way(g) / 2 + (SHOE if n == 1 else 0.0)
        marks += [(f"foot_{i}", (far[0] + (g["pad"] + half) * math.cos(a), far[1] + g["pad"] * math.sin(a), z - g["foot"])) for a in np.arange(8) * math.pi / 4]
        if n > 1:                                                            # to the cylinder in the leg: a bundle over its pin, pipes along its inner side
            (ax, ay, az), (bx, by, bz) = leg_lines(g)
            lines.append(S.tied(f"leg_{i}", f"Hoses to the leg, {name}", f"swing_{i}", (f"swing_{i}", (round(x + q * ax, 4), round(y + s * ay, 4), round(z + az, 4))), (q * .12, 0, 1), (f"leg_{i}", (round(x + q * bx, 4), round(y + s * by, 4), round(z + bz, 4))), (-q, 0, .3), .0075, 1.12))
    if not g["swings"]:                                                      # the pin that holds the lower arm in its saddle: out before the legs carry the machine
        _d, x, z, lo = saddle_at(P)
        c = P.s.arms["h"] / 2 + SADDLE_PIN
        at = (round(x + c * math.sin(lo), 4), 0.0, round(z - c * math.cos(lo), 4))
        nodes.append(Node("saddle_pin", "Pin of the arm's saddle", base, at, "slide", lambda p, _at: .10 * smooth(p["legs"] / 15), (0.0, 1.0, 0.0)))
        puts.append(Put("fold_saddle_pin", {}, "saddle_pin", at, "leg"))
    return Rig([Move("legs", "Legs down", 0.0, 100.0, "%", 5.0)], nodes, puts, rams, lines, marks=marks)


def leg_lines(g) -> tuple:
    """The two ends of the bundle over a telescoping leg's pin, seen from that pin with the leg along +x and the machine at -y: on its bracket and on the leg."""
    b, y = inner(g), max(g["w"] / 2 + .013, .052)
    return (round(b[0] * .30, 4), -round(y + .034, 4), round(max(.045, b[1] * .5) + .034, 4)), (.34, -round(y + .034, 4), 0.0)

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
        D.box(m, "RISER", -.03, x1 if tele else L - .02, h, w, t, "box", *((x1 / 2, x1 / 2 + .04) if tele else (0, 0)))
        if tele:
            D.mouth(m, x1, h, w, t, (h - d, w - d), "box", None, .010, "body", .08)
            services(m, a, h, w, S.side_of(s))
        else:
            S.flank(m, OFF, L - OFF, w / 2, -S.side_of(s), -S.side_of(s), h * .10)
        fx, fz, along, down = a["ram"]
        rr = lower_r(s)
        ears(m, along, -down, rr * 1.12 + .014, .014, .046, .018, -h / 2 + .008, "body", wide=.13, name="RISER EAR")
        m.box(0, x1, w / 2, -h / 2, h / 2)
        if v.ahead and m.near:                                               # the lug its saddle on the drawbar holds it by, on the road
            zl = -h / 2 - SADDLE_PIN
            m.add(slab("RISER EAR", "body", rounded([(v.ahead - .034, -h / 2 + .003), (v.ahead - .020, zl - .018), (v.ahead + .020, zl - .018), (v.ahead + .034, -h / 2 + .003)], [0, .014, .014, 0], 5), SIDE, -.006, .006, .001,
                       holes=[circle(v.ahead, zl, .0115, 16)] if m.close else ()))
        eyes = [0.0] if tele else [0.0, L]
    else:
        D.box(m, "RISER", .05, L - .02, h - d, w - d, t, "box", 0, L - .15)
        D.rubbed(m, .15, L - .20, h - d, w - d)
        D.heel(m, .05, (h, w), t, h - d, w - d)
        D.yoke(m, .054, h - d, w - d, t, slide_push(s)[0])
        m.box(L - STUB, L, w / 2 - d / 2, -h / 2, h / 2)
        (x, k, c), _ = LEVEL
        ears(m, L - x, k * h + c, .034, .010, .032, .012, -(h - d) / 2 + .006, "body", wide=.07, name="LEVEL EAR")
        eyes = [L]
    n = 28 if m.close else 14
    ww = w / 2 if v.part == 0 else (w - d) / 2
    for x in eyes:                                                           # its ends are round, a pin through each; round the inner cylinder's eye only two rings
        rows = [(-ww - .004, ww + .004)] if not (tele and v.part == 0) or m.light else [(-ww - .004, -ww + t), (ww - t, ww + .004)]
        m.add(*(tube("RISER BOSS", "body", [(x, y0, 0), (x, y1, 0)], r if v.part == 0 else r * .86, n) for y0, y1 in rows), tube("RISER PIN", "castiron", [(x, -tb_of(s) - .022, 0), (x, tb_of(s) + .022, 0)], .024, 16 if m.close else 8))


def services(m, a, h, w, y0):
    """Along the telescoping lower arm, on its left (its shape's -y): the pipes from its root to the cable track's fixed end."""
    if m.light:
        return
    k, z = arm_track(a), -h * .34
    yp = -(w / 2 + .014)
    for e in BOTH:
        zz, x = z + e * .0095, k["fixed"] + .050 + .008 * e
        P = [(OFF, -y0 + e * S.ACROSS / 2, z), (OFF + .05, -y0 + e * S.ACROSS / 2, z), (OFF + .15, yp, zz), (x, yp, zz), (x, k["y"] + e * .011, zz), (x, k["y"] + e * .011, k["z"]), (k["fixed"] - .010, k["y"] + e * .011, k["z"])]
        m.add(S.run(P, S.PIPE, "zinc", .020, (True, False), "PIPE"))
    S.port(m, (OFF - .010, -y0, z), (1, 0, 0), -w / 2)
    m.add(*(rbox("PIPE CLIP", "plastic", (.030, .028, .048), (x, -(w / 2 + .013), z), .003, 1) for x in np.linspace(OFF + .24, k["fixed"] - .06, max(2, round(k["fixed"] / .55)))))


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
    if m.near:                                                               # its fittings: the arm's hoses end, the boom's begin; two pipes between them; on their right, those to the cylinder in the boom
        q, t, yl = way_up(T.Stood(v.look, s.wb, s.wide, s.top)), places(T.Stood(v.look, s.wb, s.wide, s.top))["t"], S.side_of(s)
        i, u, k = ((q[c][0] - t[0], q[c][2] - t[1]) for c in ("in", "out", "back"))
        S.port(m, (i[0], yl, i[1]), (0, 0, 1), tb + .009)
        S.port(m, (u[0], yl, u[1]), (0, 0, 1), tb + .009)
        S.pair(m, [(i[0], yl, i[1] + .012), (i[0], yl, i[1] + .05), (u[0], yl, u[1] - .05), (u[0], yl, u[1] - .012)] if abs(i[0] - u[0]) > .01 and u[1] - i[1] > .14 else [(i[0], yl, i[1] + .012), (u[0], yl, u[1] - .012)], bend=.03)
        S.port(m, (k[0], -yl, k[1]), (0, 0, 1), -(tb + .009), .007, pitch=2.25 * .007)
        zb = k[1] - .070                                                     # through both plates to the other side
        for e in BOTH:
            m.add(S.run([(k[0], -yl + e * .008, k[1] - .012), (k[0], -yl + e * .008, zb + e * .009), (k[0], yl - .030, zb + e * .009)], .006, bend=.02))
    zw = max(.12, a["h"] / 2 + .05)
    m.add(rbox("RISER HEAD WEB", "body", (.014, 2 * tb, max(.08, piv[1] - s.h / 2 - .10 - zw)), (b + .030, 0, (zw + piv[1] - s.h / 2 - .10) / 2), .003, 1))
    pins(m, [(*piv, T.boom_pin(s)), (*foot, .020), (*third, .013)], -tb, tb, "RISER HEAD PIN")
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
    o = hull([(0, 0, h * .5 + .012), (*b, .040 if b[0] < -.3 else .032), (b[0] + .06, -.035, .025), (0, -.045, .045)], n)
    for q in BOTH:
        m.add(slab("LEG BRACKET", "body", o, SIDE, q * y - .008, q * y + .008, .003))
    m.add(rbox("LEG BRACKET WEB", "body", (abs(b[0]) - .10, 2 * y, .014), (b[0] / 2 - .03, 0, -.052), .003, 1))
    pins(m, [(0, 0, .024), (*b, .014)], -y, y, "LEG PIN")
    yc, zc = -(y + .008 + .020), max(.045, b[1] * .5)                         # the valve that holds the leg if a hose bursts: on the cheek's side to the machine
    if m.near:
        m.add(rbox("LEG CHECK BLOCK", "blackpaint", (.095, .040, .050), (b[0] * .42, yc, zc), .003, 1))
        if g["parts"] > 1:
            (ax, ay, az), _ = leg_lines(g)
            m.add(rbox("LEG CHECK BLOCK", "blackpaint", (.040, .044, .012), (ax, ay + .004, zc + .029), .001, 0))
            S.union(m, (ax, ay, az), (0, 0, 1), .0075, pitch=2.25 * .0075)
    if m.close:
        down = -.115 if g["swings"] else -.070                                   # two hoses out of the machine to it, two pipes on to the cylinder's pin, that has the oil's way in it
        ex, ey = (b[0] * .42, -(y + .012)) if g["swings"] else (min(b[0] * .42, -.13), -.047)
        for k in BOTH:
            xk = b[0] * .42 + k * .016
            m.add(S.run([(xk, yc, zc - .025), (xk, yc, down + .030), (ex + k * .016, yc, down), (ex + k * .016, ey, down)] if g["swings"] else [(xk, yc, zc - .025), (xk, yc, down + .05), (ex + k * .016 - .01, yc - .004, down), (ex + k * .016 - .01, ey, down)], .0065, bend=.025))
        m.add(rbox("PIN PORT", "zinc", (.040, .018, .026), (b[0], -(y + .008 + .009), b[1]), .002, 1), *(S.run([(b[0] * .42 - .0475, yc - k * .008, zc + k * .008), (b[0] + .060 - k * .012, yc - k * .008, zc + k * .008 + .004), (b[0] + k * .009, yc - .020, b[1] - .05), (b[0] + k * .009, -(y + .026), b[1])], .0055, "zinc", bend=.02, name="PIPE") for k in BOTH))
        leg_switch(m, g, y)
    if m.near:
        r = y + .012
        if g["swings"]:                                                      # the disc it swings on, under the leg as it points down
            m.add(revolve("LEG SWIVEL", "castiron", [(0, -.135), (r, -.135), (r, -.112), (r - .010, -.106), (r - .010, -.086), (0, -.086)], 32 if m.close else 14, "z"))


def leg_switch(m, g, y):
    """The plunger switch under a leg: on a slotted ear of the bracket's outer cheek, pressed by the leg's underside as soon as the leg is all the way down."""
    a, d, h = math.radians(leg_at(g, 0, 100.0)[1]), .19, g["h"]
    along, off = np.array([math.cos(a), math.sin(a)]), np.array([math.sin(a), -math.cos(a)])        # along the leg; away from its underside
    p = along * d + off * h / 2
    at = lambda u, w: tuple(p + along * u + off * w)                                                      # noqa: E731
    yb, r = g["w"] / 2 - .012, lambda *P: [at(*q) for q in P]                                                # noqa: E731
    m.add(slab("SWITCH EAR", "zinc", [at(-d + .045, .0), at(-.026, .022), at(.026, .022), at(.026, .080), at(-.026, .080), at(-d + .02, .052)], SIDE, y + .008, y + .013, .001))
    m.add(slab("LIMIT SWITCH", "blackpaint", r((-.019, .026), (.019, .026), (.019, .078), (-.019, .078)), SIDE, yb - .012, y + .009, .002), slab("SWITCH BOOT", "rubber", r((-.010, .012), (.010, .012), (.013, .027), (-.013, .027)), SIDE, yb - .002, yb + .018, .001), slab("SWITCH PLUNGER", "zinc", r((-.005, .0005), (.005, .0005), (.005, .013), (-.005, .013)), SIDE, yb + .003, yb + .013, 0))
    c = [(*at(-.012, .078), yb + .010), (*at(-.012, .098), yb + .010), (*at(-d + .05, .075), y + .020), (*at(-d + .03, .030), y + .020)]
    m.add(S.run([(x, yy, z) for x, z, yy in c], .0045, bend=.02, ends=(True, False)), rbox("PIPE CLIP", "plastic", (.024, .016, .016), (c[-1][0], y + .015, c[-1][1]), .002, 1))


def leaning(skin, x, z, W, g, high) -> tuple:
    """A cover's side at (``x``, ``z``) and the way it looks there: it leans, and what is ``high`` and laid on it leans with it, or one of its edges sinks in."""
    y, up, low = (T.side_at(skin, (x, q), W, g) for q in (z, z + high / 2, z - high / 2))
    return (x, g * (y + .005), z), (0.0, g * high, low - up)                    # (its middle stands out most)


def leg_lamps(m, at, to):
    """Four small lamps on the lower panel, laid out as the feet are: which leg stands. ``at`` on the skin, ``to`` = the way it looks."""
    if not m.close:
        return
    F, plate = K.against(at, to), rounded([(-.038, -.038), (.038, -.038), (.038, .038), (-.038, .038)], .007, 3)
    m.add(laid(slab("LEG LAMPS", "ink", plate, FLAT, -.004, .003, .001), F), laid(slab("LEG LAMPS", "plate_white", [(-.014, -.007), (.014, -.007), (.014, .007), (-.014, .007)], FLAT, .003, .0036, 0), F))
    m.add(*(revolve("LAMP LENS", "lens_white", [(0, 0), (.0075, 0), (.0065, .004), (0, .005)], 14, "z").moved(F[0], F[0] @ np.array([q * .024, e * .024, .003]) + F[1]) for q in BOTH for e in BOTH))


def saddle_pin(m, v):
    """The pin through the lug under the arm, along y, its yellow grip at the left end."""
    m.add(tube("SADDLE PIN", "zinc", [(0, -.076, 0), (0, .120, 0)], .010, 14 if m.close else 7))
    if m.light:
        return
    m.add(revolve("SADDLE PIN", "zinc", [(0, 0), (.017, 0), (.017, .006), (0, .006)], 16, "y").moved(t=(0, .096, 0)))
    m.add(tube("SADDLE GRIP", "signal", bent([(0, .114, 0), (0, .122, -.05), (0, .172, -.05), (0, .172, .05), (0, .122, .05), (0, .114, 0)], .015, 4), .0065, 10 if m.close else 6))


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
    D.box(m, "LEG", x0, x1, h, w, .006, "box", x1 - x0 - .08 if k < n - 1 else 0, .10 if k else 0, r=.014)
    m.box(x0, x1, w / 2, -h / 2, h / 2)
    if k < n - 1:
        D.mouth(m, x1, h, w, .006, beam_size(g, k + 1), "box", .014, .007, "body", .05, screws=False)
    if k:
        D.rubbed(m, x0 + .05, x1 - .07, h, w, r=.014)
    if k == 0:
        c = crank(g)
        y = w / 2 - .007
        # Keep the crank foot on the beam, above its 24 mm pivot pin.
        o = hull([(*c, .034), (c[0] - .06, max(h / 2 - .02, .056), .03), (c[0] + .13, h / 2 - .02, .02)], 16 if m.close else 7)
        for q in BOTH:
            m.add(slab("LEG CRANK", "body", o, SIDE, q * y - .007, q * y + .007, .002))
        pins(m, [(*c, .014)], -y, y, "LEG CRANK PIN")
        m.add(tube("LEG BOSS", "body", [(0, -w / 2 - .003, 0), (0, w / 2 + .003, 0)], h * .5, 26 if m.close else 12))
        if m.near:                                                           # a yellow and black mark, seen from beside
            for q in BOTH if n == 1 else (1,):
                xs = np.linspace(L * .52, L * .52 + .28, 5)
                m.add(*(rbox("LEG MARK", "signal" if j % 2 == 0 else "ink", (.068, .0016, h * .52), (x, q * (w / 2 + .0006), 0), 0, 0) for j, x in enumerate(xs)) if x1 > L * .52 + .34 else ())
    if k == 0 and n > 1 and m.near:                                          # two pipes on its inner side to the block at the mouth: the cylinder in it
        (bx, by, _), xe = leg_lines(g)[1], x1 - .16
        yp = -(w / 2 + .012)
        m.add(rbox("LEG CHECK BLOCK", "blackpaint", (.095, .036, .050), (xe + .050, -(w / 2 + .017), 0), .003, 1), rbox("UNION BRACKET", "zinc", (.012, abs(by) - w / 2 + .021, .040), (bx + .010, (by - w / 2 - .019) / 2, 0), .002, 1))
        S.union(m, (bx + .008, by, 0), (1, 0, 0), .0075, pitch=2.25 * .0075)
        for e in BOTH:
            m.add(S.run([(bx + .020, by + e * 1.125 * .0075, 0), (bx + .06, by + e * 1.125 * .0075, 0), (bx + .11, yp, e * .011), (xe + .003, yp, e * .011)], .008, "zinc", bend=.03, name="PIPE"))
        m.add(*(rbox("PIPE CLIP", "plastic", (.028, .024, .050), (x, yp + .001, 0), .003, 1) for x in np.linspace(bx + .17, xe - .10, 2)))
    if k == n - 1:
        o = rounded([(x1 - .05, -h * .42), (L + .010, -.034), (L + .038, 0), (L + .010, .034), (x1 - .05, h * .42)], [.004, .03, .034, .03, .004], 6 if m.close else 3)
        for q in BOTH:
            m.add(slab("LEG FORK", "body", o, SIDE, q * .032 - .006, q * .032 + .006, .002))
        pins(m, [(L, 0, .015)], -.032, .032, "FOOT PIN")


SHOE = .014                                                                  # what a shoe is longer than its plate and the plate's way: a stop at each end


@drawn("leg", limits=(1800, 420, 60))
def foot(m, v):
    """What a leg stands on, its pin = 0. ``part`` 0 = a round steel dish on a rubber sole; 1 and 2 = under a leg of a single piece: the plate under its pin, and the shoe it slides in – a folded
    steel tray with keepers over both edges, a stop at each end and a rubber sole. The shoe stays where it stands."""
    g = T.LOOKS[v.look].legs
    f, r = g["foot"], g["pad"]
    n = 40 if m.close else 20 if m.near else 9
    eye_ = [tube("FOOT EYE", "chassis", [(0, -.024, 0), (0, .024, 0)], .030, 20 if m.close else 9), rbox("FOOT EYE", "chassis", (.046, .040, .046), (0, 0, -.027), .004, 1)]
    if v.part == 0:
        m.add(revolve("FOOT PLATE", "chassis", [(0, -f + .012), (r, -f + .012), (r + .004, -f + .020), (r - .004, -f + .028), (r * .5, -f + .034), (.036, -.048), (0, -.048)], n, "z"),
              revolve("FOOT SOLE", "rubber", [(0, -f), (r * .94, -f), (r * .94, -f + .013), (0, -f + .013)], n, "z"), *eye_)
        return
    y, x = r * .80, r + shoe_way(g) / 2 + SHOE                               # half the plate's width; half the shoe's length
    z = -f + .0175                                                           # the tray's floor
    if v.part == 1:
        o = rounded([(-r, -y), (r, -y), (r, y), (-r, y)], .020, 5 if m.close else 2)
        m.add(slab("FOOT PLATE", "steel", o, TOP, z + .003, z + .013, .001), rbox("FOOT PAD", "black", (2 * r - .02, 2 * y - .02, .0035), (0, 0, z + .00175), 0, 0), *eye_)
        c = z + .013                                                         # the post under the pin with its two webs
        m.add(rbox("FOOT EYE", "chassis", (.050, .044, -.024 - c), (0, 0, (c - .024) / 2), .003, 1))
        w = rounded([(-r * .55, c - .001), (r * .55, c - .001), (.024, -.026), (-.024, -.026)], [.001, .001, .008, .008], 3)
        m.add(slab("FOOT EYE WEB", "chassis", w, SIDE, -.005, .005, .001))
        return
    yy = r - .004
    if m.light:
        m.add(rbox("FOOT PLATE", "chassis", (2 * x, 2 * yy, .020), (0, 0, -f + .010), 0, 0))
        return
    m.add(rbox("FOOT SOLE", "rubber", (2 * x - .016, 2 * yy - .012, .013), (0, 0, -f + .0065), .003, 1), rbox("FOOT TRAY", "chassis", (2 * x, 2 * yy, .005), (0, 0, z - .0025), .001, 0))
    lip = [(y + .003, z - .001), (yy, z - .001), (yy, z + .021), (y - .013, z + .021), (y - .013, z + .016), (y + .003, z + .016)]      # folded over the plate's edge
    for e in BOTH:
        m.add(slab("FOOT TRAY KEEPER", "chassis", [(e * a, b) for a, b in lip][::e], FRONT, -x, x, .001))
        m.add(rbox("FOOT TRAY STOP", "chassis", (.010, 2 * y - .03, .024), (e * (x - .005), 0, z + .011), .002, 1))
        m.add(rbox("FOOT TRACK", "steel", (2 * x - .03, .014, .0006), (0, e * y * .62, z + .0002), 0, 0))                  # rubbed bright where the plate runs
    if m.close:
        m.add(*(bolt((q * (x - .035), e * (yy + y + .003) / 2, z + .0205), (0, 0, 1), .010) for q in BOTH for e in BOTH))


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
    Shape("fold_arm", "Lower arm", arm, asks=("part", "look", "ahead"), budget=(9000, 1500, 260)), Shape("fold_bar", "Link bars", bar, asks=("long", "wide"), budget=(3000, 500, 60)), Shape("fold_tower", "Head of the lower arm", tower, asks=("look", "sizes")),
    Shape("fold_saddle_pin", "Pin of the arm's saddle", drawn("leg")(saddle_pin), budget=(1200, 330, 40)),
    Shape("fold_bracket", "Leg's bracket", bracket, asks=("look",), budget=(3200, 700, 90)), Shape("fold_leg_beam", "Leg", beam, asks=("part", "look"), budget=(3000, 600, 80)), Shape("fold_foot", "Foot", foot, asks=("part", "look"), budget=(1800, 420, 60)))
