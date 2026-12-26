"""The four legs a walking excavator stands on (task 0908a): each swings out on an upright pin, goes up and down on a level one, and carries a wheel that steers by
itself; the front ones have a foot with claws that slides down beside the wheel. Joints, cylinders and limits (0908a), and its shapes as real
ones are welded (0908b); the frame between the legs and the wheels are in ``walker_frame.py``.

A leg, seen from its upright pin (the front left one; the others are its mirror images): the block on the pin, the level pin ``HANG`` further out, the leg ``LONG``
to the head, which a bar beside the leg keeps upright, the kingpin ``PAST`` it. Sizes at scale 1 = 14 t: ``tasks/0908/REF-excavators.md`` part 2.
"""
from __future__ import annotations

from .. import excavator_kit as X
from ..excavator_kit import BOTH, tube
from ..kit import FRONT, SIDE, TOP, Axle, Model, rbox, rounded
from ..machine_stand import Leg
from ._kit import Legs, Move, Node, Put, Ram, Rig, Run, Shape, hose, math, np
from .walker_frame import disc, edge, every, few, upright

K = X.K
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
    nodes, puts, rams, lines, marks, groups = [], [], [], [], [], []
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
        puts += [Put("walk_block", look, f"side_{i}", P(0), "leg", t), Put("walk_leg", {**look, "foot": bool(g.foot)}, f"leg_{i}", P(HANG), "leg", t), Put("walk_bar", look, f"bar_{i}", P(HANG, 0, BAR), "leg", t), Put("walk_head", {**look, "foot": bool(g.foot)}, f"head_{i}", P(HANG + LONG), "leg", t)]
        at = (P(HANG + LONG + PAST)[0], sy * (v.width - v.tyre_w) / 2, z)
        puts += [Put("walk_wheel", {"tyre_r": v.tyre_r, "tyre_w": v.tyre_w}, f"wheel_{i}", at, "wheel", (1, sy)), Put("walk_rim", {"tyre_r": v.tyre_r, "tyre_w": v.tyre_w}, f"wheel_{i}", at, "leg", (1, sy)),
                 Put("walk_hub", {**look, "long": round(g.wheel_out, 3), "wide": round(.4 * v.tyre_w - (.05 if v.tyre_r < .5 else .10) - .03, 3)}, f"wheel_{i}", at, "leg", t)]
        rams += [Ram(f"lift_{i}", f"Lift cylinder, {g.name}", (f"side_{i}", P(HANG + LOW[0], 0, LOW[1])), (f"leg_{i}", P(HANG + .80)), .052 * k), Ram(f"side_{i}", f"Swing cylinder, {g.name}", (base, P(-min(.65, abs(x + v.wheelbase / 2) / k - .08), .16)), (f"side_{i}", P(.02, .22)), .042 * k, (0.0, 0.0, 1.0))]
        lines += hoses(k, g, base, P, rams[-2], rams[-1])
        marks += [(f"wheel_{i}", (at[0] + a, at[1] + sy * v.tyre_w / 2, at[2] + b)) for a, b in ((v.tyre_r, 0), (-v.tyre_r, 0), (0, v.tyre_r), (0, -v.tyre_r))]
        if g.foot:
            nodes.append(Node(f"foot_{i}", f"Foot, {g.name}", f"head_{i}", P(HANG + LONG + FOOT[0], FOOT[1]), "slide", lambda p, _a, m="foot_" + i: p[m], (0.0, 0.0, -1.0)))
            puts.append(Put("walk_foot", look, f"foot_{i}", P(HANG + LONG + FOOT[0], FOOT[1]), "leg", t))
            marks.append((f"foot_{i}", P(HANG + LONG + FOOT[0], FOOT[1], -FOOT[2])))
        groups.append(ways)
    moves = tuple(q if not q.id.startswith("foot_") else Move(q.id, q.label, -math.floor(k * UP * 100) / 100, round(k * FOOT[3], 2), q.unit, q.step, 0.0) for q in MOVES)
    return Rig(moves, nodes, puts, rams, lines, marks=marks, groups=groups)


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
PAINT = "greypaint"
PIPES = {True: (-.0775, -.0465, -.0155, .0155, .0465, .0775), False: (-.0465, -.0155, .0155, .0465)}      # the oil's ways along a leg, beside its middle: with a foot, without
FROM, ONTO = (-.170, .205), (.250, .150)                             # (x, z) where the hoses leave the frame's ear, from the upright pin; … where they reach the leg, from the level pin
OFF, HEAD_IN = (LONG - .235, .128), (.052, .205)                      # … where they leave it again, and where they reach the head, from the head's pin
LIFT_AT, SIDE_AT = ((.335, .012), (.255, .012)), ((-.43, .105), (-.58, .105))


def on_ram(line, c):
    """A hose whose second end sits on the barrel of a cylinder: (along it, along its pins, off its middle)."""
    A, side, run = np.array(c.a[1], float), np.array(c.axis, float), line.path

    def seen(at):
        def there(node, p, base=""):
            if node != "barrel":
                return at(node, p, base)
            d = at(*c.b, base) - A
            d = d / np.linalg.norm(d, axis=-1, keepdims=True)
            return A + d * p[0] + side * p[1] + np.cross(d, side) * p[2]
        return there

    def path(at, p):
        return run(seen(at), p)
    path.measure, path.kept = lambda at: run.measure(seen(at)), run.kept
    line.path = path
    return line


def hoses(k, g, base, P, lift, side) -> list:
    """Every hose of a leg: over the upright and the level pin, on over the head's pin, to the lift and the swing cylinder."""
    i, sx, sy = g.id, g.sx, g.sy
    way = lambda a, b=0.0, c=0.0: (sx * a, sy * b, c)                 # noqa: E731
    rows, r, out = PIPES[bool(g.foot)], .0105 * k, []
    mine = rows[1:-1]
    for n, y in enumerate(rows):
        out.append(hose(f"leg_hose_{i}_{n + 1}", "Hose to the leg", f"side_{i}", (base, P(FROM[0], y, FROM[1])), way(1, 0, .45), (f"leg_{i}", P(HANG + ONTO[0], y, ONTO[1])), way(-1, 0, .45), r, 1.0, "walk_hose"))
    for n, y in enumerate(mine):
        out.append(hose(f"head_hose_{i}_{n + 1}", "Hose to the leg's head", f"leg_{i}", (f"leg_{i}", P(HANG + OFF[0], y, OFF[1])), way(1, 0, .9), (f"head_{i}", P(HANG + LONG + HEAD_IN[0], y, HEAD_IN[1])), way(-.9, 0, 1), r, 1.0, "walk_hose"))
    for n, ((x, z), u) in enumerate(zip(LIFT_AT, (.52, .10))):
        out.append(on_ram(hose(f"lift_hose_{i}_{n + 1}", "Hose to the lift cylinder", f"side_{i}", (f"leg_{i}", P(HANG + x, .034 * (1 - 2 * n), z)), way(-.3, 0, -1), ("barrel", (u * k, .022 * k * (1 - 2 * n), sx * .056 * k)), way(-.2, 0, 1), .009 * k, 1.05, "walk_hose"), lift))
    for n, ((x, z), u) in enumerate(zip(SIDE_AT, (.42, .10))):
        out.append(on_ram(hose(f"swing_hose_{i}_{n + 1}", "Hose to the swing cylinder", base, (base, P(x, .040, z)), way(0, 1, -.1), ("barrel", (u * k, .046 * k, 0)), way(0, -.3, 1), .009 * k, 1.05, "walk_hose"), side))
    return out


def keeper_pin(name, at, a, b, r, keeper=1, turn=90, side=(1, -1)) -> list:
    """A pin along y from ``a`` to ``b``."""
    return X.pin(name, (at[0], (a + b) / 2, at[1]), (b - a) / 2, r, keeper, turn, side, mat="zinc")


def rounds(n) -> int:
    return X.pick(n, 3, 1)


@X.drawn
def walk_hose(v):
    """One of a leg's many hoses: as every hose from close by, a plain bend from further off."""
    if X.near() and not K.close():
        P = np.array(v.points)
        return Model([tube("HOSE", "hose", P[np.unique(np.linspace(0, len(P) - 1, 7).astype(int))], v.r * 1.05, 3)])
    from .cylinders import hose as drawn_as
    return drawn_as(v)


@X.drawn
def walk_block(v):
    """On the upright pin, 0 = the pin: the boss between the frame's two ears, the cheeks of the level pin, down to the lift cylinder's foot, the swing lever."""
    k, out = v.scale, []
    q_ = lambda *p: np.array(p, float) * k                            # noqa: E731
    if not X.near():
        return Model([X.slab("LEG BLOCK", PAINT, q_((.16, .07), (.18, -.20), (-.13, -.40), (-.19, -.36), (.0, -.16), (-.05, .11)), SIDE, -.07 * k, .07 * k, 0), rbox("SWING LEVER", PAINT, (.10 * k, .24 * k, .12 * k), (0, .13 * k, 0), 0, 0)])
    e = .004 if X.near() else 0
    if X.near():
        out += upright(X.pin("LEG PIN", (0, 0, 0), .163 * k, .040 * k, 1, 215, mat="zinc"), (0, 0, 0))
    out += upright(X.boss("LEG BLOCK", (0, 0, 0), .110 * k, .064 * k, mat=PAINT, collar=.006 * k), (0, 0, 0))
    lobe = rounded(q_((.045, .10), (.17, .055), (.20, -.02), (.16, -.26), (-.12, -.405), (-.205, -.36), (-.15, -.285), (.115, -.20), (.045, -.10)), [.01 * k, .05 * k, .03 * k, .10 * k, .05 * k, .045 * k, .05 * k, .05 * k, .01 * k], rounds(6))
    foot = ((HANG + LOW[0]) * k, LOW[1] * k)
    out += X.ear("LEG CHEEK", lobe, .056 * k, .018 * k, r=e, mat=PAINT)
    if X.near():
        for q in BOTH:
            out += disc("LEG CHEEK", (foot[0], q * .074 * k, foot[1]), q, .006 * k, .046 * k)
        out.append(X.slab("LEG CHEEK", PAINT, q_((.02, -.30), (.13, -.255), (.12, -.235), (.02, -.275)), SIDE, -.057 * k, .057 * k, 0))      # the web under the cylinder
        for q in BOTH:
            out += X.bead(q_((.045, .095), (.045, -.095)), q * .074 * k, -1, q, .006, PAINT)
    out.append(X.slab("LEG BLOCK", PAINT, q_((.040, -.145), (.067, -.145), (.067, .095), (.040, .095)), TOP, -.10 * k, .10 * k, edge(e), seg=1))
    up = rounded(q_((.04, -.09), (.18, -.06), (.185, .19), (.11, .21), (.04, .10)), [0, .05 * k, .04 * k, .04 * k, .06 * k], rounds(5))
    out.append(X.slab("LEG CHEEK", PAINT, up, SIDE, -.146 * k, -.126 * k, edge(e), seg=1))
    out += keeper_pin("LEG PIN", (HANG * k, 0), -.152 * k, .121 * k, .034 * k, 1, 140)
    out += keeper_pin("LEG PIN", (HANG * k, BAR * k), -.190 * k, -.125 * k, .018 * k, 0, 0, (-1,))
    out += keeper_pin("CYLINDER PIN", foot, -.084 * k, .084 * k, .024 * k, 1, 60)
    if X.near():
        for q in BOTH:
            out += X.shim((HANG * k, 0, 0), .036 * k, .056 * k, *sorted((q * .0745 * k, q * .0825 * k)))
    lever = rounded(q_((-.055, .03), (.055, .03), (.060, .20), (.045, .255), (-.010, .255), (-.030, .20)), [0, 0, .04 * k, .032 * k, .032 * k, .04 * k], rounds(5))
    for q in BOTH:
        out.append(X.slab("SWING LEVER", PAINT, lever, TOP, *sorted((q * .046 * k, q * .062 * k)), .003 if X.near() else 0, seg=1))
    out += upright(X.pin("CYLINDER PIN", (0, 0, 0), .070 * k, .020 * k, 1, 90, mat="zinc"), (.02 * k, .22 * k, 0))
    return Model(every(out))


@X.drawn
def walk_leg(v):
    """The leg from its level pin at 0 to the head's at ``LONG``: a welded box, open below where the lift cylinder works, with a pocket in both sides, the oil's pipes on its back."""
    k, L, out = v.scale, LONG, []
    q_ = lambda *p: np.array(p, float) * k                            # noqa: E731
    o = q_((-.040, -.062), (.30, -.112), (.86, -.125), (L - .10, -.072), (L + .046, -.040), (L + .046, .040), (L - .12, .070), (.52, .120), (.12, .092), (-.050, .045))
    rr = [.05 * k, .3 * k, .4 * k, .2 * k, .036 * k, .036 * k, .2 * k, .5 * k, .2 * k, .045 * k]
    if not X.near():
        return Model([X.slab("LEG", "body", o[::2], SIDE, -.108 * k, .108 * k, 0)])
    o = rounded(o, rr, rounds(7) if K.close() else 2)
    a, b = 1.00, 1.30                                                 # the pocket
    hole = rounded(q_((a, -.058), (b, -.036), (b, .036), (a, .056)), [.05 * k, .034 * k, .034 * k, .05 * k], rounds(6))
    pocket = K.close()
    for q in BOTH:
        out.append(X.slab("LEG", "body", o, SIDE, *sorted((q * .083 * k, q * .108 * k)), edge(.004), seg=1, holes=[hole] if pocket else ()))
        if pocket:
            out.append(X.slab("LEG", "body", q_((a - .02, -.075), (b + .02, -.055), (b + .02, .055), (a - .02, .075)), SIDE, *sorted((q * .080 * k, q * .086 * k)), 0))
        out += [p for x, z, r in ((0, 0, .066), (.80, 0, .058), (L, 0, .052))[:3 if K.close() else 1] for p in disc("LEG", (x * k, q * .1078 * k, z * k), q, .009 * k, r * k, "body")]
        out += X.seam((.62 * k, -.115 * k), (.62 * k, .110 * k), q * .108 * k, q, .006)
    top = q_((.20, .098), (.52, .1165), (L - .12, .0665), (L - .12, .0505), (.52, .1005), (.20, .082))
    low = q_((.955, -.116), (L - .13, -.072), (L - .13, -.056), (.955, -.100))
    out += [X.slab("LEG", "body", top, SIDE, -.0835 * k, .0835 * k, 0), X.slab("LEG", "body", low, SIDE, -.0835 * k, .0835 * k, 0)]
    for q in BOTH:
        out += X.bead(q_((.22, .0985), (.52, .1155), (L - .13, .0665)), q * .083 * k, 1, -q, .006, "body")
    out += [X.slab("LEG RIB", "body", q_((.945, -.120), (.961, -.120), (.961, .083), (.945, .083)), SIDE, -.0835 * k, .0835 * k, 0),
            X.slab("LEG RIB", "body", q_((L - .14, -.068), (L - .125, -.066), (L - .125, .062), (L - .14, .064)), SIDE, -.0835 * k, .0835 * k, 0)]
    out += keeper_pin("CYLINDER PIN", (.80 * k, 0), -.121 * k, .121 * k, .026 * k, 1, 55)
    rows = PIPES[bool(v.foot)]
    # the pipes on its back, from the hoses at its root to those at its end
    ends, r = rows[1:-1], .0085 * k
    for n, y in enumerate(rows):
        if y in ends:
            out.append(tube("PIPE", "blackpaint", np.array([(ONTO[0], y, ONTO[1]), (.300, y, .142), (.52, y, .1425), (L - .33, y, .1005), (L - .28, y, .104), (OFF[0], y, OFF[1])]) * k, r, X.pick(8, 3, 3)))
        else:                                                         # to the lift cylinder: down between the plates
            out.append(tube("PIPE", "blackpaint", np.array([(ONTO[0], y, ONTO[1]), (.300, y, .142), (.36, y, .142), (.385, y, .125), (.385, y, .09)]) * k, r, X.pick(8, 3, 3)))
        out += few(tube("PIPE NUT", "zinc", np.array([(ONTO[0] - .002, y, ONTO[1] + .001), (ONTO[0] + .022, y, ONTO[1] - .003)]) * k, r * 1.65, 6))
        if y in ends:
            out += few(tube("PIPE NUT", "zinc", np.array([(OFF[0] - .022, y, OFF[1] - .012), (OFF[0] + .002, y, OFF[1] + .001)]) * k, r * 1.65, 6))
    w = abs(rows[0]) + .020
    for x, z, h in ((.325, .1055, .050), (.72, .101, .046), (L - .36, .073, .040)):
        tilt = -.0532 if x > .5 else .05
        z = .1165 + (x - .52) * tilt if x > .5 else .098 + (x - .20) * .058
        ww = w if x < .4 else abs(ends[0]) + .020
        out += few(rbox("PIPE CLAMP", "plastic", (.034 * k, 2 * ww * k, h * k), (x * k, 0, (z + h / 2 - .003) * k), .004, 1), *(p for q in BOTH for p in X.screw((x * k, q * (ww - .009) * k, (z + h - .003) * k), (0, 0, 1), .011, "zinc")))
    out += lift_hoses(k)
    # a warning on both sides, a grease block for its pins
    for q in BOTH:
        out += few(p.moved(*K.against((.47 * k, q * .1085 * k, .015 * k), (0, q, 0))) for p in K.sticker("warn", .085 * k))
        out += few(p.moved(*K.against((.885 * k, q * .1085 * k, .0), (0, q, 0))) for p in stripes(.10 * k, .15 * k))
    return Model(every(out))


def lift_hoses(k) -> list:
    """The plate under the leg's back where the lift cylinder's hoses begin."""
    return few(rbox("HOSE PLATE", PAINT, (.16 * k, .166 * k, .010 * k), (.295 * k, 0, .028 * k), .002, 1), *(tube("HOSE NUT", "zinc", [(x * k, q * .034 * k, .034 * k), (x * k, q * .034 * k, .010 * k)], .015 * k, 6) for (x, _z), q in zip(LIFT_AT, BOTH)))


def stripes(w, h) -> list:
    """A reflecting sign, red and white across, its middle at 0."""
    out = [X.slab("SIGN", "white", [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], K.FLAT, 0, .0007, 0)]
    c = X.cross(np.array([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]))
    s = h / 3
    for i in range(-3, 4):
        y = i * s * 1.0
        d = c ^ X.cross(np.array([(-w, y - w), (w, y + w), (w, y + w + s / 2), (-w, y - w + s / 2)]))
        for q in d.to_polygons():
            out.append(X.slab("SIGN", "lens_red", q, K.FLAT, .0007, .0011, 0))
    return out


@X.drawn
def walk_bar(v):
    """The bar beside the leg that keeps its head upright, from pin to pin: forged, its eyes thicker than its shaft."""
    k, L = v.scale, LONG
    if not X.near():
        return Model([X.slab("LEG BAR", PAINT, [(-.03 * k, -.03 * k), ((L + .03) * k, -.03 * k), ((L + .03) * k, .03 * k), (-.03 * k, .03 * k)], SIDE, -.186 * k, -.162 * k, 0)])
    o = X.arc(0, 0, .036 * k, 60, 300, X.pick(12, 6, 3)).tolist() + [(.075 * k, -.021 * k), ((L - .075) * k, -.021 * k)] + X.arc(L * k, 0, .036 * k, -120, 120, X.pick(12, 6, 3)).tolist() + [((L - .075) * k, .021 * k), (.075 * k, .021 * k)]
    out = [X.slab("LEG BAR", PAINT, o, SIDE, -.186 * k, -.162 * k, edge(.004), seg=1)]
    return Model(every(out))


@X.drawn
def walk_head(v):
    """The leg's end, 0 = its pin: two cheeks, the turning drive of the wheel upright before them and, on a front leg, the sleeve its foot slides in."""
    k, out = v.scale, []
    q_ = lambda *p: np.array(p, float) * k                            # noqa: E731
    e = .004 if X.near() else 0
    o = rounded(q_((-.055, -.06), (.10, -.17), (.10, .23), (-.045, .215), (-.055, .02)), [.05 * k, .02 * k, .01 * k, .035 * k, .1 * k], rounds(6))
    i = rounded(q_((-.055, -.05), (.10, -.17), (.10, .17), (-.055, .05)), [.05 * k, .02 * k, .02 * k, .05 * k], rounds(6))
    out += [X.slab("LEG HEAD", PAINT, o, SIDE, -.146 * k, -.126 * k, edge(e), seg=1), X.slab("LEG HEAD", PAINT, i, SIDE, .1205 * k, .1375 * k, edge(e), seg=1),
            X.slab("LEG HEAD", PAINT, q_((.0755, -.142), (.1005, -.142), (.1005, .134), (.0755, .134)), TOP, -.152 * k, .152 * k, edge(e), seg=1)]
    if X.near():
        for q, y in ((-1, -.146), (1, .1375)) if K.close() else ():
            out += disc("LEG HEAD", (0, y * k, 0), q, .006 * k, .048 * k)
            out += X.bead(q_((.0755, -.145), (.0755, .145)), (y + (.020 if q < 0 else -.017)) * k, -1, -q, .006, PAINT)
    c = (PAST * k, ASIDE * k)
    # the drive that turns the wheel's fork: a round housing with flanges, its worm's housing across
    if X.near():
        prof = [(.030, -.166), (.068, -.166), (.068, -.140), (.060, -.132), (.060, .132), (.068, .140), (.068, .166), (.030, .166)] if K.close() else [(0, -.166), (.066, -.166), (.066, .166), (0, .166)]
        out.append(X.revolve("KINGPIN SLEEVE", PAINT, np.array(prof) * k, X.pick(36, 12, 6), "z", 32).moved(t=(*c, 0)))
        out += few(tube("STEER DRIVE", PAINT, [(.150 * k, -.075 * k, .06 * k), (.150 * k, .055 * k, .06 * k)], .034 * k, 20), tube("STEER DRIVE", "castiron", [(.150 * k, -.120 * k, .06 * k), (.150 * k, -.074 * k, .06 * k)], .028 * k, 16),
                   *(p for a in range(4) for p in X.screw((.150 * k + .024 * k * math.cos(a * math.pi / 2 + .8), .055 * k, .06 * k + .024 * k * math.sin(a * math.pi / 2 + .8)), (0, 1, 0), .008, "zinc", washer=False)))
    else:
        out.append(tube("KINGPIN SLEEVE", PAINT, [(*c, -.16 * k), (*c, .16 * k)], .058 * k, 6))
    out += keeper_pin("LEG PIN", (0, 0), -.153 * k, .1435 * k, .030 * k, 1, 110)
    out += keeper_pin("LEG PIN", (0, BAR * k), -.190 * k, -.125 * k, .018 * k, 0, 0, (-1,))
    if not X.near():
        if v.foot:
            out.append(rbox("FOOT SLEEVE", "body", (.15 * k, .15 * k, .81 * k), (FOOT[0] * k, FOOT[1] * k, .435 * k), 0, 0))
        return Model(every(out))
    # where the hoses over the leg's pin end: a block on the cross plate, pipes on from it
    rows = PIPES[bool(v.foot)][1:-1]
    x, z = HEAD_IN
    out.append(X.slab("HOSE PLATE", PAINT, rounded(q_((.0755, .145), (.0875, .145), (.0875, .212), (.0755, .212)), 0, 1), SIDE, -.126 * k, .075 * k, 0))
    out.append(rbox("OIL BLOCK", "zinc", (.044 * k, 2 * (rows[-1] + .018) * k, .034 * k), (.056 * k, 0, .189 * k), .003 if K.close() else 0, 1 if K.close() else 0))
    for n_, y in enumerate(rows):
        out += few(tube("HOSE NUT", "zinc", np.array([(x, y, z), (x - .009, y, z + .012)]) * k, .0145 * k, 6))
    r = .0085 * k
    for y in rows[-2:]:                                               # to the fork's turning joint: into its cap, on the axis it turns on
        d = .012 if y == rows[-1] else -.012
        P = np.array([(.078, y, .190), (.090, y + .010, .195), (PAST + d, ASIDE - .035, .262), (PAST + d, ASIDE, .262)]) * k
        out += few(tube("PIPE", "blackpaint", K.through(P, .02), r * .85, 7))
    if v.foot:
        fx, fy = FOOT[0] * k, FOOT[1] * k
        for y, zz in zip(rows[:2], (.32, .24)):
            P = np.array([(.078, y, .192), (.115, -.13, zz - .05), (.085, -.24, zz), (FOOT[0], FOOT[1] + .072, zz)]) * k
            out += few(tube("PIPE", "blackpaint", K.through(P, .02), r, 7), tube("PIPE NUT", "zinc", np.array([(FOOT[0], FOOT[1] + .098, zz), (FOOT[0], FOOT[1] + .074, zz)]) * k, r * 1.8, 6))
        # the sleeve: square, a collar with screws at both ends, a rib down its side
        w, t = .078 * k, .014 * k
        ring = lambda a, r_: rounded([(-a, -a), (a, -a), (a, a), (-a, a)], r_, rounds(5))      # noqa: E731
        S = lambda name, mat, a, h, z0, z1: X.slab(name, mat, ring(a, .02 * k), TOP, z0 * k, z1 * k, .003 if K.close() else 0, seg=1, holes=[ring(h, .010 * k)]).moved(t=(fx, fy, 0))      # noqa: E731
        out += [S("FOOT SLEEVE", "body", w, w - t, .055, .815), *few(S("FOOT SLEEVE", "body", .098 * k, .058 * k, .030, .062), S("FOOT SLEEVE", "body", .094 * k, .058 * k, .806, .834))]
        out += few(S("FOOT SEAL", "seal", .070 * k, .0545 * k, .834, .842), S("FOOT SEAL", "seal", .070 * k, .0545 * k, .022, .031))
        for q in BOTH:
            for u in BOTH:
                for zz, to in ((.834, 1), (.030, -1)):
                    out += few(X.screw((fx + q * .084 * k, fy + u * .076 * k, zz * k), (0, 0, to), .012, "zinc"))
        out += few(X.slab("FOOT SLEEVE", "body", q_((FOOT[0] - .105, .10), (FOOT[0] - .077, .06), (FOOT[0] - .077, .79), (FOOT[0] - .105, .74)), SIDE, fy - .006, fy + .006, edge(.002), seg=1))
        for zz in (.085, .205):                                       # what holds it on the head
            out.append(X.slab("LEG HEAD", PAINT, rounded(q_((.030, -.323), (.092, -.323), (.100, -.145), (.0755, -.140), (.030, -.150)), [0, 0, 0, 0, .02 * k], 2), TOP, (zz - .013) * k, (zz + .013) * k, edge(.003), seg=1))
        out.append(X.slab("LEG HEAD", PAINT, q_((.080, -.322), (.094, -.322), (.1005, -.143), (.086, -.143)), TOP, .072 * k, .218 * k, 0))
        out += few(p.moved(*K.against((fx, fy - w - .0004, .60 * k), (0, -1, 0))) for p in stripes(.10 * k, .26 * k))
        out += few(p.moved(*K.against((fx + w + .0004, fy, .60 * k), (1, 0, 0))) for p in stripes(.10 * k, .26 * k))
    return Model(every(out))


@X.drawn
def walk_hub(v):
    """The fork from the kingpin to the wheel's disc, 0 = the wheel's middle; it turns with the wheel and carries its motor."""
    k, y, out = v.scale, -v.long, []
    if not X.near():
        return Model([rbox("WHEEL FORK", PAINT, (.13 * k, .11 * k, .425 * k), (0, y + .045 * k, 0), 0, 0), tube("WHEEL MOTOR", PAINT, [(0, y + .08 * k, 0), (0, v.wide, 0)], .115 * k, 6)])
    out += upright(X.pin("KINGPIN", (0, 0, 0), .222 * k, .034 * k, 0, 0, side=(-1,), mat="zinc"), (0, y, 0))
    o = rounded([(-.070 * k, .100 * k), (-.070 * k, .0), (-.050 * k, -.050 * k), (.050 * k, -.050 * k), (.070 * k, .0), (.070 * k, .100 * k)], [0, .04 * k, .045 * k, .045 * k, .04 * k, 0], rounds(6))
    e = .005 if K.close() else 0
    for q in BOTH:
        out.append(X.slab("WHEEL FORK", PAINT, [(a, b + y) for a, b in o], TOP, *sorted((q * .1775 * k, q * .2125 * k)), edge(e), seg=1))
        for u in BOTH:                                                # a rib under each arm
            out += few(X.slab("WHEEL FORK", PAINT, [(a * k, b * k) for a, b in ((-.0, .2115), (.096, .2115), (.096, .245), (.070, .245))], FRONT, u * .050 * k - .006 * k, u * .050 * k + .006 * k, 0).moved(np.diag([1, 1, float(q)]), (0, y, 0)))
    web = rounded([(-.070 * k, -.2125 * k), (.070 * k, -.2125 * k), (.084 * k, -.12 * k), (.110 * k, 0), (.084 * k, .12 * k), (.070 * k, .2125 * k), (-.070 * k, .2125 * k), (-.084 * k, .12 * k), (-.110 * k, 0), (-.084 * k, -.12 * k)], [.01 * k, .01 * k, .1 * k, .1 * k, .1 * k, .01 * k, .01 * k, .1 * k, .1 * k, .1 * k], rounds(4))
    out.append(X.slab("WHEEL FORK", PAINT, web, SIDE, y + .0735 * k, y + .0985 * k, edge(e), seg=1))
    m = .115 * k                                                      # the motor: a flange with screws, a ribbed case into the wheel
    a = y + .098 * k
    out.append(X.turned("WHEEL MOTOR", "castiron", [(0, a), (.138 * k, a), (.138 * k, a + .020), (.126 * k, a + .024), (m, a + .030), (m, a + .060), (m * .93, a + .066), (m * .93, a + .078), (m, a + .084), (m, v.wide), (0, v.wide)], X.pick(40, 18, 6)))
    for j in range(10 if K.close() else 0):
        t = (j + .5) * math.pi / 5
        out += X.screw((.128 * k * math.cos(t), a + .001, .128 * k * math.sin(t)), (0, -1, 0), .012, "zinc")
    # the turning joint on its top, two pipes from it round the fork to the motor
    out.append(X.revolve("SWIVEL", "castiron", [(0, .2115 * k), (.046 * k, .2115 * k), (.046 * k, .222 * k), (.030 * k, .226 * k), (.030 * k, .250 * k), (.036 * k, .252 * k), (.036 * k, .272 * k), (.030 * k, .277 * k), (0, .277 * k)], X.pick(24, 12, 6), "z", 35).moved(t=(0, y, 0)))
    for q in BOTH:
        P = np.array([(q * .028, .0, .236), (q * .060, .010, .236), (q * .092, .060, .215), (q * .100, .070, .150), (q * .098, .070, .100), (q * .075, .062, .072)]) * k + [0, y, 0]
        out += few(tube("HOSE", "hose", K.through(P, .025), .0085 * k, 8), tube("HOSE NUT", "zinc", [P[-1], P[-1] + np.array([-q * .006, .012, -.006]) * k], .015 * k, 6), tube("HOSE NUT", "zinc", [P[0], P[0] + np.array([q * .012, 0, 0]) * k], .015 * k, 6))
    return Model(every(out))


@X.drawn
def walk_foot(v):
    """The square leg with its foot, drawn slid in: the sole at z = -.42 k, a fan of claws forward, worn bright at their tips."""
    k, z, out = v.scale, -FOOT[2] * v.scale, []
    if not X.near():
        return Model([rbox("FOOT ROD", "steel", (.10 * k, .10 * k, 1.36 * k), (0, 0, .28 * k), 0, 0), rbox("FOOT PLATE", PAINT, (.26 * k, .26 * k, .03 * k), (.03 * k, 0, z + .02 * k), 0, 0)])
    a = .053 * k
    sq = lambda q, r: rounded([(-q, -q), (q, -q), (q, q), (-q, q)], r, rounds(5))      # noqa: E731
    out += [X.slab("FOOT ROD", "steel", sq(a, .012 * k), TOP, z + .060 * k, .985 * k, edge(.002), seg=1), *few(X.slab("FOOT ROD", PAINT, sq(a - .006 * k, .010 * k), TOP, .984 * k, .994 * k, edge(.002), seg=1))]
    out += few(p for q in BOTH for p in X.screw((q * .028 * k, 0, .994 * k), (0, 0, 1), .012, "zinc"))
    out.append(X.slab("FOOT ROD", PAINT, sq(.066 * k, .016 * k), TOP, z + .056 * k, z + .078 * k, edge(.003), seg=1))
    # the plate, a fan; the edge turned up at its rear, ribs from the rod
    n = X.pick(4, 3, 2)
    fan = [(-.115, -.085), (-.02, -.135), (.075, -.140), (.115, -.085), (.130, 0), (.115, .085), (.075, .140), (-.02, .135), (-.115, .085)]
    out.append(X.slab("FOOT PLATE", PAINT, rounded([(p * k, q * k) for p, q in fan], .03 * k, n), TOP, z + .016 * k, z + .036 * k, edge(.004), seg=1))
    for g in (0, 90, 180, 270):
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        out += few(X.slab("FOOT RIB", PAINT, [(.050 * k, z + .035 * k), (.108 * k, z + .035 * k), (.108 * k, z + .042 * k), (.064 * k, z + .074 * k), (.050 * k, z + .074 * k)], SIDE, -.007 * k, .007 * k, edge(.002), seg=1).moved([[c, -s, 0], [s, c, 0], [0, 0, 1]]))
    for g in (-58, -30, 0, 30, 58):                                   # the claws
        c, s = math.cos(math.radians(g)), math.sin(math.radians(g))
        far = .184 - .022 * abs(g) / 58
        o = rounded([(q * k, z + w * k) for q, w in ((.050, .036), (.060, .012), (far - .030, 0), (far, .0), (far - .008, .024), (far - .055, .050), (.075, .050))], [.002, .004, .006, .004, .02 * k, .03 * k, .01 * k], X.pick(3, 1, 1))
        out.append(X.slab("FOOT CLAW", "forged", o, SIDE, -.014 * k, .014 * k, edge(.003), seg=1).moved([[c, -s, 0], [s, c, 0], [0, 0, 1]]))
        tip = [((far - .040) * k, z - .0006), ((far + .0006) * k, z - .0006), ((far - .004) * k, z + .014 * k), ((far - .030) * k, z + .011 * k)]
        out += few(X.slab("FOOT CLAW", "worn", tip, SIDE, -.0146 * k, .0146 * k, 0).moved([[c, -s, 0], [s, c, 0], [0, 0, 1]]))
    return Model(every(out))


MODULES = (
    Legs("walker", "Four walking legs", None, asks=("legs", "leg_z", "width", "wheelbase", "tyre_r", "tyre_w", "tyre", "n"), room=lambda v: .30, pairs=2, rig=rig, moves=MOVES, feet=legs_of, axles=axles, poses=poses, gives=("walks",)),
    Run("legs", "Wheels on legs", None, asks=("wheelbase",), wheels=lambda v: (), steers=("each",)),
    Shape("walk_hose", "Hose of a leg", walk_hose, asks=("points", "r")), Shape("walk_block", "Leg's block", walk_block, version=2, asks=("scale",)), Shape("walk_leg", "Leg", walk_leg, version=2, asks=("scale", "foot")), Shape("walk_bar", "Leg's bar", walk_bar, version=2, asks=("scale",)), Shape("walk_head", "Leg's head", walk_head, version=2, asks=("scale", "foot")),
    Shape("walk_hub", "Wheel's fork", walk_hub, version=2, asks=("scale", "long", "wide")), Shape("walk_foot", "Foot with claws", walk_foot, version=2, asks=("scale",)))
