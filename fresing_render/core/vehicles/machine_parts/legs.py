"""Legs (task 0891a): two that fold down in front, four that slide out and push down. "Legs down": 0 = up, 100 = on the ground."""
from __future__ import annotations

from ._kit import FRONT, SIDE, Bench, Field, Legs, Move, Node, Number, Option, Put, Ram, Rig, Shape, math, np, plate, rbox, revolve, rounded, tube  # noqa: F401
from ..kit import Model
from . import telehandler_17 as T17

MOVES = (Move("legs", "Legs down", 0.0, 100.0, "%", 5.0),)


def folding(v, base) -> Rig:
    """A leg on each side of the nose, hinged on the frame along the machine, swung up beside it."""
    if v.look == T17.LOOK:
        return T17.leg_rig(v, base, MOVES)
    x0, x1 = v.legs[0]
    x, z = (x0 + x1) / 2, v.leg_z
    y = .44 * v.width / 2.38 + .08                                    # beside the frame
    L = round(max(.55, min(v.width * .42, 1.6)), 3)
    down = -math.degrees(math.asin(min(.9, (z - .085) / L)))
    up = math.degrees(math.acos(max(.2, min(.8, (v.width / 2 - y - .17) / L))))        # folded within the machine's width
    q, _far = fold_pins(L, down, up, y)
    nodes, puts, rams = [], [], []
    for s, t, i in ((1, "left", "l"), (-1, "right", "r")):
        puts.append(Put("leg_post", {"high": round(q[1], 3), "wide": round(q[0], 3)}, base, (x, s * y, z), "leg", (1, s)))
        nodes += [Node(f"leg_{i}", f"Leg, {t}", base, (x, s * y, z), "x", lambda p, at, s=s: s * (up + (down - up) * p["legs"] / 100)), Node(f"foot_{i}", f"Foot, {t}", f"leg_{i}", (x, s * (y + L), z), "x", lambda p, at, s=s: -s * (up + (down - up) * p["legs"] / 100))]
        puts += [Put("fold_leg", {"long": L, "wide": .16}, f"leg_{i}", (x, s * y, z), "leg", (1, s)), Put("foot_plate", {"long": .40, "wide": .30}, f"foot_{i}", (x, s * (y + L), z), "leg", (1, s))]
        rams.append(Ram(f"leg_{i}", f"Leg cylinder, {t}", (base, (x, s * (y - q[0]), z + q[1])), (f"leg_{i}", (x, s * (y + q[2] * L), z + .03)), .042, (1.0, 0.0, 0.0)))
    return Rig(MOVES, nodes, puts, rams, marks=[(f"foot_{i}", (x + d, s * (y + L + .15), z - .085)) for s, i in ((1, "l"), (-1, "r")) for d in (.2, -.2)])


def fold_pins(L, down, up, room) -> tuple:
    """Where a folding leg's cylinder sits: ((its upper pin this far in from the hinge, this high above it, its lower pin at this share of the leg), longest by
    shortest) – the first place on which one rod is long enough."""
    best = None
    a = np.radians(np.linspace(down, up, 9))
    for high in (.62, .55, .72, .48, .82):
        for deep in (.02, .12, .22, .32):
            for f in (.56, .48, .40, .32):
                if deep > room - .06:
                    continue
                D = np.hypot(f * L * np.cos(a) - .03 * np.sin(a) + deep, f * L * np.sin(a) + .03 * np.cos(a) - high)
                got = D.max() / D.min()
                share = (deep - .06) / (deep + f * L * np.cos(a))     # over the frame's edge, .06 in from the hinge
                over = high + share * (f * L * np.sin(a) + .03 - high) if deep > .06 else np.array([1.0])
                if over.min() > .36 and D.min() > .30 and (best is None or got < best[1]):
                    best = (deep, high, f), got
                    if got < 1.68:
                        return best
    return best


def sliding(v, base) -> Rig:
    """A box across the frame at each end, a beam that slides out of it on both sides, a leg on each beam's end."""
    out = v.out if v.out is not None else round(.55 * v.width, 2)
    z, tuck = v.leg_z, v.width / 2 - .20
    foot = .30
    nodes, puts, marks = [], [], []
    for k, (x0, x1) in enumerate(v.legs[:2]):
        x, e = (x0 + x1) / 2, "front" if k == 0 else "rear"
        puts.append(Put("leg_box", {"wide": round(v.width * .78, 3)}, base, (x, 0.0, z), "leg"))
        for s, t in ((1, "left"), (-1, "right")):
            i = f"{e[0]}{t[0]}"
            dx = .055 * s                                             # the two beams lie side by side in the box
            nodes += [Node(f"beam_{i}", f"Outrigger, {e} {t}", base, (x + dx, s * tuck, z), "slide", lambda p, at: out * min(1.0, p["legs"] / 60), (0.0, float(s), 0.0)),
                      Node(f"leg_{i}", f"Leg, {e} {t}", f"beam_{i}", (x + dx, s * tuck, z), "slide", lambda p, at: foot * max(0.0, (p["legs"] - 60) / 40), (0.0, 0.0, -1.0))]
            puts += [Put("leg_beam", {"long": round(min(out + .35, 2 * tuck - .10), 3)}, f"beam_{i}", (x + dx, s * tuck, z), "leg", (1, s)), Put("push_leg", {"high": round(z, 3), "drop": round(z - foot, 3)}, f"leg_{i}", (x + dx, s * tuck, z), "leg", (1, s))]
            marks += [(f"leg_{i}", (x + dx + d, s * (tuck + .03 + e), .3)) for d, e in ((.17, 0), (-.17, 0), (0, .17))]
    return Rig(MOVES, nodes, puts, marks=marks)


def in_the_box(v) -> list:
    """How far a beam comes out and still has 35 cm in the other end of its box."""
    most = math.floor((2 * (v.width / 2 - .20) - .45) * 20) / 20
    return [(f"On a machine {v.width:.2f} m wide the outriggers slide out at most {most:g} m, not {v.out:g}", ("out",))] if v.out is not None and v.out > most + 1e-6 else []


def fold_leg(v):
    """The left leg lying outwards from its hinge at 0: two plates, the foot's pin at y = ``long``."""
    b, L, w = Bench(v), v.long, v.wide / 2
    o = rounded([(0, -.09), (L * .5, -.10), (L, -.045), (L + .045, 0), (L, .045), (L * .45, .10), (0, .10), (-.06, 0)], .04, v.pick(6, 3, 1))
    for x in (-w, w):
        b.add(plate("STABILISER", "body", o, FRONT, x - .012, x + .012, .003 if v.near else 0))
    b.add(tube("STABILISER PIN", "castiron", [(-w - .05, 0, 0), (w + .05, 0, 0)], .036, v.pick(20, 12, 5)), tube("STABILISER PIN", "castiron", [(-w - .03, L, 0), (w + .03, L, 0)], .026, v.pick(20, 12, 5)), tube("STABILISER PIN", "castiron", [(-w - .02, .56 * L, .03), (w + .02, .56 * L, .03)], .02, 8))
    b.boxes = [((2 * w, L, .16), (0, L / 2, 0))]
    return b.done()


def leg_post(v):
    """On the frame: the plates round the left leg's hinge at 0, up to its cylinder's pin (``wide`` further in, ``high`` up)."""
    b, y, z = Bench(v), -v.wide, v.high
    for x in (-.112, .112):
        b.add(plate("LEG POST", "chassis", rounded([(-.10, -.10), (.06, -.10), (.06, .07), (y + .06, z + .06), (y - .06, z + .06), (min(y - .06, -.12), 0)], .03, v.pick(5, 3, 1)), FRONT, x - .010, x + .010, 0))
    b.add(tube("LEG PIN", "castiron", [(-.125, y, z), (.125, y, z)], .022, 10))
    return b.done()


def foot_plate(v):
    """The foot under its pin at 0, its sole at z = -.085."""
    b = Bench(v)
    b.add(rbox("FOOT PLATE", "chassis", (v.long, v.wide, .025), (0, 0, -.0725), .006, 1), *(rbox("FOOT EAR", "chassis", (.018, .10, .075), (x, 0, -.03), .004, 1) for x in (-.045, .045)))
    return b.done()


def leg_box(v):
    b, w = Bench(v), v.wide / 2
    if not v.near:
        return Model([rbox("OUTRIGGER BOX", "chassis", (.26, 2 * w, .24), (0, 0, 0), 0, 0)])
    for z in (-.11, .11):
        b.add(rbox("OUTRIGGER BOX", "chassis", (.26, 2 * w, .02), (0, 0, z), .003, 1))
    for x in (-.12, 0, .12):
        b.add(rbox("OUTRIGGER BOX", "chassis", (.012, 2 * w - .01, .21), (x, 0, 0), .002, 0))
    return b.done()


def leg_beam(v):
    """The left beam: its end with the leg's sleeve at 0, the beam back into the box."""
    b, L = Bench(v), v.long
    b.add(rbox("OUTRIGGER BEAM", "body", (.095, L - .06, .17), (0, -L / 2 - .03, 0), .006, 1), tube("LEG SLEEVE", "body", [(0, .03, -.13), (0, .03, .42)], .085, v.pick(28, 16, 6)))
    return b.done()


def push_leg(v):
    """The leg's rod and its foot, the sleeve's middle at 0; the foot's sole ``high`` - ``drop`` above … on the ground when it is out."""
    b, z = Bench(v), -v.drop
    b.add(tube("OUTRIGGER ROD", "chrome", [(0, .03, z + .06), (0, .03, .20)], .052, v.pick(24, 14, 5)), revolve("FOOT PLATE", "chassis", [(0, 0), (.17, 0), (.17, .025), (.09, .05), (.07, .10), (0, .10)], v.pick(36, 20, 8), "z").moved(t=(0, .03, z)))
    return b.done()


MODULES = (
    Legs("fold", "Two legs in front", None, asks=("legs", "leg_z", "width", "look"), room=lambda v: .42, pairs=1, rig=folding, moves=MOVES, gives=("legs",)),
    Legs("slide", "Four outriggers", None, asks=("legs", "leg_z", "width"), room=lambda v: .30, pairs=2, rig=sliding, fits=in_the_box, moves=MOVES, gives=("legs",), fields=(Number("out", "Slide out", .6, 2.5, .05),)),
    Shape("fold_leg", "Leg", fold_leg, asks=("long", "wide")), Shape("leg_post", "Leg post", leg_post, asks=("high", "wide")), Shape("foot_plate", "Foot", foot_plate, asks=("long", "wide")), Shape("leg_box", "Outrigger box", leg_box, asks=("wide",)),
    Shape("leg_beam", "Outrigger beam", leg_beam, asks=("long",)), Shape("push_leg", "Outrigger leg", push_leg, asks=("high", "drop")))
