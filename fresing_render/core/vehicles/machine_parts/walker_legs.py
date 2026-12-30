"""The four legs a walking excavator stands on (task 0908a): each swings out on an upright pin, goes up and down on a level one, and carries a wheel that steers by
itself; the front ones have a foot with claws that slides down beside the wheel. Joints, cylinders and limits; the shapes are plain ones (0908d draws the real ones).

A leg, seen from its upright pin (the front left one; the others are its mirror images): the block on the pin, the level pin ``HANG`` further out, the leg ``LONG``
to the head, which a bar beside the leg keeps upright, the kingpin ``PAST`` it. Sizes at scale 1 = 14 t: ``tasks/0908/REF-excavators.md`` part 2.
"""
from __future__ import annotations

from ..kit import Axle
from ..machine_stand import Leg
from ._kit import SIDE, TOP, Bench, Body, Legs, Move, Node, Put, Ram, Rig, Run, Shape, cast, math, np, pinned, plate, rbox, revolve, rounded, tube  # noqa: F401
from .bodies import SIZES, house

BOTH = (1, -1)
MOST_OUT = 70.0                                                       # a front wheel against its own foot, turned that far the other way
HANG, LONG, PAST, ASIDE = .14, 1.46, .10, .10                         # the level pin, the leg, the kingpin past its end and beside it
REST = 5.0                              # degrees the legs point down as it drives
FOOT = (.02, -.40, .42, .85)            # the front foot: past the leg's end, beside the leg (inwards), its sole under the wheel's middle, how far it slides out …
UP = .36                                # … and up from there, clear of the ground on the side of a slope
WHO = (("fl", 1, 1, "front left"), ("fr", 1, -1, "front right"), ("rl", -1, 1, "rear left"), ("rr", -1, -1, "rear right"))
SIDEWAYS, UPDOWN, MOST_IN = (-10.0, 50.0), (-28.0, 61.0), 10.0        # a wheel's rear comes against its own leg when it is turned that far the wrong way
LOW, BAR = (-.289, -.345), .17          # the lift cylinder's foot from the level pin; how high over it the bar's pin is
MOVES = tuple(q for i, _x, _y, t in WHO for q in (Move("lift_" + i, f"Leg {t}, down", *UPDOWN, "°", .5, REST), Move("side_" + i, f"Leg {t}, out to its side", *SIDEWAYS, "°", .5), Move("turn_" + i, f"Wheel {t}, turned", -85.0, 85.0, "°", .5))) + tuple(
    Move("foot_" + i, f"Foot {t}, slid out", -UP, FOOT[3], "m", .01, 0.0) for i, _x, _y, t in WHO[:2])


def pins(wheelbase, width, tyre_r, k) -> tuple:
    """(how far before the middle its upright pins are, how far beside it, how high)."""
    return wheelbase / 2 - k * (HANG + PAST + LONG * math.cos(math.radians(REST))), .20 * width, tyre_r * .985 + k * LONG * math.sin(math.radians(REST))


def scale_of(v) -> float:
    return dict(v.n).get("leg", 1.0)


def legs_of(v) -> list:
    """The four as ``machine_stand`` reckons with them."""
    k, mid = scale_of(v), -v.wheelbase / 2
    x, y, z = pins(v.wheelbase, v.width, v.tyre_r, k)
    out = []
    for i, sx, sy, name in WHO:
        out.append(Leg(i, name, sx, sy, (mid + sx * x, sy * y, z), k * HANG, k * LONG, k * PAST, k * ASIDE, v.width / 2 - v.tyre_w / 2 - y - k * ASIDE, v.tyre_r, v.tyre_w, UPDOWN, SIDEWAYS, MOST_IN,
                       (k * FOOT[0], k * FOOT[1], k * FOOT[2], round(k * FOOT[3], 2), .15 * k, math.floor(k * UP * 100) / 100) if sx > 0 else None))
    return out


def rig(v, base) -> Rig:
    k = scale_of(v)
    nodes, puts, rams, marks, groups = [], [], [], [], []
    for g in legs_of(v):
        i, sx, sy, (x, y, z), t = g.id, g.sx, g.sy, g.pin, (g.sx, g.sy)
        P = lambda a, b=0.0, c=0.0: (x + sx * k * a, y + sy * k * b, z + k * c)      # noqa: B023, E731  a place on the front left leg, for this one
        s = sx * sy                                                   # the front left and the rear right one turn the same way
        ways = ("side_" + i, "lift_" + i, "turn_" + i)
        side, lift = (lambda p, _a, m=ways[0], s=s: s * p[m]), (lambda p, _a, m=ways[1], s=sx: -s * p[m])
        name = f"Leg {g.name}"
        nodes += [Node(f"side_{i}", f"{name}, its block", base, P(0), "z", side), Node(f"leg_{i}", name, f"side_{i}", P(HANG), "y", lift), Node(f"bar_{i}", f"{name}, its bar", f"side_{i}", P(HANG, 0, BAR), "y", lift),
                  Node(f"head_{i}", f"{name}, its head", f"leg_{i}", P(HANG + LONG), "y", lambda p, a, f=lift: -f(p, a)), Node(f"wheel_{i}", f"Wheel, {g.name}", f"head_{i}", P(HANG + LONG + PAST, ASIDE), "z", lambda p, a, m=ways[2], f=side: p[m] - f(p, a))]
        look = {"scale": k}
        puts += [Put("walk_block", look, f"side_{i}", P(0), "leg", t), Put("walk_leg", look, f"leg_{i}", P(HANG), "leg", t), Put("walk_bar", look, f"bar_{i}", P(HANG, 0, BAR), "leg", t), Put("walk_head", {**look, "foot": bool(g.foot)}, f"head_{i}", P(HANG + LONG), "leg", t)]
        at = (P(HANG + LONG + PAST)[0], sy * (v.width - v.tyre_w) / 2, z)
        puts += [Put("wheel", {"tyre_r": v.tyre_r, "tyre_w": v.tyre_w, "tyre": v.tyre, "driven": True}, f"wheel_{i}", at, "wheel", (1, sy)),
                 Put("walk_hub", {**look, "long": round(g.wheel_out, 3), "wide": round(.4 * v.tyre_w - (.05 if v.tyre_r < .5 else .10) - .03, 3)}, f"wheel_{i}", at, "leg", t)]
        rams += [Ram(f"lift_{i}", f"Lift cylinder, {g.name}", (f"side_{i}", P(HANG + LOW[0], 0, LOW[1])), (f"leg_{i}", P(HANG + .80)), .052 * k), Ram(f"side_{i}", f"Swing cylinder, {g.name}", (base, P(-min(.65, abs(x + v.wheelbase / 2) / k - .08), .16)), (f"side_{i}", P(.02, .22)), .042 * k, (0.0, 0.0, 1.0))]
        marks += [(f"wheel_{i}", (at[0] + a, at[1] + sy * v.tyre_w / 2, at[2] + b)) for a, b in ((v.tyre_r, 0), (-v.tyre_r, 0), (0, v.tyre_r), (0, -v.tyre_r))]
        if g.foot:
            nodes.append(Node(f"foot_{i}", f"Foot, {g.name}", f"head_{i}", P(HANG + LONG + FOOT[0], FOOT[1]), "slide", lambda p, _a, m="foot_" + i: p[m], (0.0, 0.0, -1.0)))
            puts.append(Put("walk_foot", look, f"foot_{i}", P(HANG + LONG + FOOT[0], FOOT[1]), "leg", t))
            marks.append((f"foot_{i}", P(HANG + LONG + FOOT[0], FOOT[1], -FOOT[2])))
        groups.append(ways)
    moves = tuple(q if not q.id.startswith("foot_") else Move(q.id, q.label, -math.floor(k * UP * 100) / 100, round(k * FOOT[3], 2), q.unit, q.step, 0.0) for q in MOVES)
    return Rig(moves, nodes, puts, rams, marks=marks, groups=groups)


def poses(v, pose) -> list:
    """What of a pose its wheels do not do: [(the sentence, the numbers it is about)]."""
    out = []
    for g in legs_of(v):
        a = g.inwards(pose.get("side_" + g.id, 0.0), pose.get("turn_" + g.id, 0.0))
        if g.foot and a < -MOST_OUT - 1e-6:
            free = pose.get("turn_" + g.id, 0.0) - g.sx * g.sy * (a + MOST_OUT)
            out.append((f"The wheel {g.name} would turn into its own foot: with the leg {pose.get('side_' + g.id, 0.0):g}° out it goes to {free:g}° at most", (f"to_turn_{g.id}", f"to_side_{g.id}")))
        if a > MOST_IN + 1e-6:
            free = pose.get("turn_" + g.id, 0.0) - g.sx * g.sy * (a - MOST_IN)
            out.append((f"The wheel {g.name} would turn into its own leg: with the leg {pose.get('side_' + g.id, 0.0):g}° out it goes to {free:g}° at most", (f"to_turn_{g.id}", f"to_side_{g.id}")))
    return out


def axles(v) -> list:
    y = (v.width - v.tyre_w) / 2
    return [Axle(x, y, v.tyre_r, v.tyre_w, {"L": f"wheel_{e}l", "R": f"wheel_{e}r"}, True, True, False) for x, e in ((0.0, "f"), (-v.wheelbase, "r"))]


# --------------------------------------------------------------------------------------------- its shapes, all of the front left leg
def walk_block(v):
    """On the upright pin, 0 = the pin: the boss between the frame's two ears, the cheeks of the level pin, down to the lift cylinder's foot, the swing lever."""
    b, k = Bench(v), v.scale
    n = v.pick(5, 3, 1)
    if v.near:                                                        # (far away it is inside its block)
        b.add(tube("LEG PIN", "castiron", [(0, 0, -.16 * k), (0, 0, .16 * k)], .040 * k, v.pick(20, 12, 5)))
    b.add(tube("LEG BLOCK", "chassis", [(0, 0, -.11 * k), (0, 0, .11 * k)], .062 * k, v.pick(24, 14, 6)), rbox("LEG BLOCK", "chassis", (.030 * k, .29 * k, .20 * k), (.052 * k, 0, 0), .004, 1))
    lobe = rounded([(.045 * k, .10 * k), (.17 * k, .055 * k), (.20 * k, -.02 * k), (.16 * k, -.26 * k), (-.12 * k, -.405 * k), (-.205 * k, -.36 * k), (-.15 * k, -.285 * k), (.115 * k, -.20 * k), (.045 * k, -.10 * k)], .02 * k, n)
    b.add(*(plate("LEG CHEEK", "chassis", lobe, SIDE, *sorted((q * .056 * k, q * .074 * k)), .002 if v.near else 0) for q in BOTH))
    up = rounded([(.04 * k, -.09 * k), (.18 * k, -.06 * k), (.185 * k, .19 * k), (.11 * k, .21 * k), (.04 * k, .10 * k)], .02 * k, n)
    b.add(plate("LEG CHEEK", "chassis", up, SIDE, -.146 * k, -.126 * k, .002 if v.near else 0))
    b.add(tube("LEG PIN", "castiron", [(HANG * k, -.150 * k, 0), (HANG * k, .115 * k, 0)], .034 * k, v.pick(20, 12, 5)), tube("LEG PIN", "castiron", [(HANG * k, -.195 * k, BAR * k), (HANG * k, -.125 * k, BAR * k)], .018 * k, 10), pinned(v, "CYLINDER PIN", ((HANG + LOW[0]) * k, 0, LOW[1] * k), .080 * k, .024 * k))
    lever = rounded([(-.055 * k, .03 * k), (.055 * k, .03 * k), (.06 * k, .22 * k), (.02 * k, .26 * k), (-.02 * k, .22 * k)], .02 * k, n)
    b.add(*(plate("SWING LEVER", "chassis", lever, TOP, *sorted((q * .046 * k, q * .062 * k)), 0) for q in BOTH), tube("CYLINDER PIN", "castiron", [(.02 * k, .22 * k, -.068 * k), (.02 * k, .22 * k, .068 * k)], .020 * k, 10))
    return b.done()


def walk_leg(v):
    """The leg from its level pin at 0 to the head's at ``LONG``: two plates, closed above and beyond the cylinder."""
    b, k, L = Bench(v), v.scale, LONG
    o = rounded([(-.02 * k, -.075 * k), (.30 * k, -.105 * k), (.86 * k, -.12 * k), ((L - .06) * k, -.065 * k), ((L + .05) * k, -.03 * k), ((L + .05) * k, .03 * k), ((L - .06) * k, .065 * k), (.55 * k, .12 * k), (.12 * k, .085 * k), (-.06 * k, .03 * k)], .03 * k, v.pick(6, 4, 1))
    b.add(*(plate("LEG", "body", o, SIDE, *sorted((q * .083 * k, q * .108 * k)), .003 if v.near else 0) for q in BOTH))
    b.add(plate("LEG", "body", [(.34 * k, .085 * k), (.55 * k, .104 * k), ((L - .16) * k, .062 * k), ((L - .16) * k, .044 * k), (.55 * k, .086 * k), (.34 * k, .068 * k)], SIDE, -.084 * k, .084 * k, 0), plate("LEG", "body", [(1.02 * k, -.102 * k), ((L - .16) * k, -.074 * k), ((L - .16) * k, -.056 * k), (1.02 * k, -.084 * k)], SIDE, -.084 * k, .084 * k, 0),
          pinned(v, "CYLINDER PIN", (.80 * k, 0, 0), .118 * k, .026 * k), tube("OIL HOSE", "rubber", [(.10 * k, .118 * k, .02 * k), (.6 * k, .118 * k, .03 * k), ((L - .12) * k, .118 * k, .0)], .010 * k, v.pick(10, 6, 4)))
    b.far = [plate("LEG", "body", o[::2], SIDE, -.108 * k, .108 * k, 0)]
    return b.done()


def walk_bar(v):
    """The bar beside the leg that keeps its head upright, from pin to pin."""
    b, k = Bench(v), v.scale
    b.add(plate("LEG BAR", "chassis", rounded([(-.035 * k, -.03 * k), ((LONG + .035) * k, -.03 * k), ((LONG + .035) * k, .03 * k), (-.035 * k, .03 * k)], .028 * k, v.pick(6, 3, 1)), SIDE, -.186 * k, -.162 * k, 0))
    return b.done()


def walk_head(v):
    """The leg's end, 0 = its pin: two cheeks, the kingpin's sleeve before them and, on a front leg, the sleeve its foot slides in."""
    b, k, n = Bench(v), v.scale, v.pick(5, 3, 1)
    o = rounded([(-.055 * k, -.06 * k), (.10 * k, -.17 * k), (.10 * k, .23 * k), (-.045 * k, .21 * k), (-.055 * k, .02 * k)], .02 * k, n)
    b.add(plate("LEG HEAD", "chassis", o, SIDE, -.146 * k, -.126 * k, .002 if v.near else 0), plate("LEG HEAD", "chassis", rounded([(-.05 * k, -.05 * k), (.10 * k, -.17 * k), (.10 * k, .17 * k), (-.05 * k, .05 * k)], .02 * k, n), SIDE, .112 * k, .130 * k, .002 if v.near else 0),
          rbox("LEG HEAD", "chassis", (.025 * k, .272 * k, .30 * k), (.088 * k, -.008 * k, 0), .004, 1), tube("KINGPIN SLEEVE", "chassis", [(PAST * k, ASIDE * k, -.16 * k), (PAST * k, ASIDE * k, .16 * k)], .058 * k, v.pick(24, 14, 6)),
          tube("LEG PIN", "castiron", [(0, -.150 * k, 0), (0, .134 * k, 0)], .030 * k, v.pick(18, 12, 5)), tube("LEG PIN", "castiron", [(0, -.195 * k, BAR * k), (0, -.125 * k, BAR * k)], .018 * k, 10))
    if v.foot:
        x, y = FOOT[0] * k, FOOT[1] * k
        n = v.pick(28, 16, 6)
        b.add(revolve("FOOT SLEEVE", "body", [(.058 * k, .03 * k), (.078 * k, .03 * k), (.078 * k, .84 * k), (.058 * k, .84 * k)], n, "z", closed=True).moved(t=(x, y, 0)))
        b.add(*(rbox("LEG HEAD", "chassis", (.05 * k, .20 * k, .03 * k), (.062 * k, -.235 * k, z * k), .003, 1) for z in (.08, .21)))
    return b.done()


def walk_hub(v):
    """The arm from the kingpin to the wheel's disc, 0 = the wheel's middle; it turns with the wheel."""
    b, k, y = Bench(v), v.scale, -v.long
    b.add(tube("KINGPIN", "castiron", [(0, y, -.215 * k), (0, y, .215 * k)], .036 * k, v.pick(18, 12, 5)), *(rbox("WHEEL FORK", "chassis", (.13 * k, .11 * k, .035 * k), (0, y + .035 * k, q * .195 * k), .005, 1) for q in BOTH))
    b.add(rbox("WHEEL FORK", "chassis", (.13 * k, .025 * k, .425 * k), (0, y + .085 * k, 0), .005, 1), tube("WHEEL MOTOR", "castiron", [(0, y + .08 * k, 0), (0, v.wide, 0)], .115 * k, v.pick(28, 16, 6)))
    return b.done()


def walk_foot(v):
    """The rod with its foot, drawn slid in: the sole at z = -.42 k, claws forward."""
    b, k, z = Bench(v), v.scale, -FOOT[2] * v.scale
    b.add(tube("FOOT ROD", "chrome", [(0, 0, z + .04 * k), (0, 0, .99 * k)], .056 * k, v.pick(24, 14, 5)), rbox("FOOT PLATE", "chassis", (.22 * k, .20 * k, .04 * k), (0, 0, z + .03 * k), .006, 1))
    claw = rounded([(.02 * k, z + .05 * k), (.02 * k, z + .012 * k), (.13 * k, z), (.17 * k, z + .02 * k), (.12 * k, z + .05 * k)], .008 * k, 2)
    b.add(*(plate("FOOT CLAW", "castiron", claw, SIDE, q * .07 * k - .015 * k, q * .07 * k + .015 * k, 0) for q in (-1, 0, 1)))
    return b.done()


def walk_frame(v):
    """The short frame under the ring with an ear above and below each upright pin."""
    b, k = Bench(v), scale_of(v)
    x, _y, z = v.ring
    px, py, pz = pins(v.wheelbase, v.width, v.tyre_r, k)
    R, top, low = min(.52 * k, py), z - .10, pz - .17 * k
    b.add(cast(v, "FRAME", "chassis", [(rounded([(x - px + .24 * k, low), (x + px - .24 * k, low), (x + px - .24 * k, top), (x - px + .24 * k, top)], .03, v.pick(4, 2, 1)), SIDE, -.40 * k, .40 * k)], .02))
    b.add(revolve("SLEW RING", "steel", [(R * .8, top - .01), (R, top - .01), (R, z - .005), (R * .8, z - .005)], v.pick(64, 32, 10), "z", closed=True).moved(t=(x, 0, 0)))
    for sx in BOTH:
        for sy in BOTH:
            o = np.array([(px, py + .078 * k), (px - .12 * k, py + .10 * k), (px - .52 * k, .39 * k), (px - .52 * k, py - .34 * k), (px - .20 * k, py - .34 * k), (px + .074 * k, py - .02 * k), (px + .062 * k, py + .055 * k)]) * (sx, sy) + (x, 0)
            for q in BOTH:
                b.add(plate("FRAME EAR", "chassis", o if sx * sy > 0 else o[::-1], TOP, *sorted((pz + q * .114 * k, pz + q * .142 * k)), .002 if v.near else 0))
            mx, my = x + sx * (px - .65 * k), sy * (py + .16 * k)
            b.add(*(rbox("CYLINDER EAR", "chassis", (.09 * k, py + .21 * k - .38 * k, .018 * k), (mx, sy * (py + .21 * k + .38 * k) / 2, pz + q * .054 * k), .002, 1) for q in BOTH), tube("CYLINDER PIN", "castiron", [(mx, my, pz - .068 * k), (mx, my, pz + .068 * k)], .020 * k, 10))
    b.boxes = [((2 * px - .48 * k, .80 * k, top - low), (x, 0, (top + low) / 2))]
    return b.done(1)


FRAME = (*SIZES, "ring", "legs", "leg_z", "n")
MODULES = (
    Legs("walker", "Four walking legs", None, asks=("legs", "leg_z", "width", "wheelbase", "tyre_r", "tyre_w", "tyre", "n"), room=lambda v: .30, pairs=2, rig=rig, moves=MOVES, feet=legs_of, axles=axles, poses=poses, gives=("walks",)),
    Run("legs", "Wheels on legs", None, asks=("wheelbase",), wheels=lambda v: (), steers=("each",)), Body("walker", "Turning upper part", house, asks=(*SIZES, "ring"), base="walk_frame"), Shape("walk_frame", "Short frame", walk_frame, asks=FRAME),
    Shape("walk_block", "Leg's block", walk_block, asks=("scale",)), Shape("walk_leg", "Leg", walk_leg, asks=("scale",)), Shape("walk_bar", "Leg's bar", walk_bar, asks=("scale",)), Shape("walk_head", "Leg's head", walk_head, asks=("scale", "foot")),
    Shape("walk_hub", "Wheel's fork", walk_hub, asks=("scale", "long", "wide")), Shape("walk_foot", "Foot with claws", walk_foot, asks=("scale",)))
