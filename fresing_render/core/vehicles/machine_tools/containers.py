"""A frame for sea containers (task 0891h): a middle beam and two that slide out of it, from 20 to 45 ft; at its ends the four locks that hold a box by its
upper corners. A 45 ft box is held where a 40 ft one is: there it has corners too."""
from __future__ import annotations

from ._kit import BOTH, Bench, Field, Move, Node, Option, Ram, Rig, Tool, back_of, carries, goods, hang, load_mass, load_put, math, np, nut, pieces, plate, plus, put, rbox, revolve, tool_scale, tube, valve  # noqa: F401

LOCKS = {"c20": 5.853, "c40": 11.985, "c45": 11.985}                  # between the middles of the locks, along the box (ISO 668)
ACROSS = 2.259
LOW = 1.0                               # the frame's height over the tool's 0


def d_middle(v):
    b, (s, W, x, z) = Bench(v), v.sizes
    hang(b, s, 1.5, "body", deep=.08)
    b.add(*(rbox("FRAME POST", "body", (.16, .16, z + .15), (.10, q * .55, (z + .15) / 2 + .05), .015, 2) for q in BOTH))
    for q in BOTH:                                                    # out to the middle of the box
        b.add(rbox("FRAME ARM", "body", (x + .32, .20, .28), ((x + .32) / 2, q * .55, z + .16), .015, 2), plate("FRAME ARM", "body", [(.10, z - .45), (.18, z - .45), (x * .8, z + .05), (.10, z + .05)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), *sorted((q * .50, q * .53)), 0))
    for e in BOTH:                                                    # two open boxes side by side: one for each sliding beam
        c = x + e * .17
        b.add(*(rbox("FRAME BEAM", "body", (.32, W, .018), (c, 0, z + h), .004, 1) for h in (-.16, .16)), *(rbox("FRAME BEAM", "body", (.018, W, .32), (c + f * .15, 0, z), .004, 1) for f in BOTH))
        b.add(*(rbox("BEAM COLLAR", "body", (.36, .05, .37), (c, q * (W / 2 - .03), z), .006, 1) for q in BOTH) if v.close else ())
    if v.near:
        b.add(rbox("FRAME BOX", "grey", (.35, .50, .30), (x, 0, z + .34), .015, 2), *(tube("RAILING", "yellow_hose", [(x - .30, q * .9, z + .18), (x - .30, q * .9, z + .50), (x + .30, q * .9, z + .50), (x + .30, q * .9, z + .18)], .017, 8) for q in BOTH))
    valve(b, s, .07 * s, .52 * s, 3)
    b.boxes += [((.68, W, .34), (x, 0, z)), ((x, 1.3, .3), (x / 2, 0, z + .1))]
    return b.done()


def d_end(v):
    """The left sliding beam with its cross-beam and two locks. 0 = the middle of its cross-beam, at the locks' line."""
    b, (long, e) = Bench(v), v.sizes
    b.add(rbox("SLIDE BEAM", "yellow_hose", (.26, long, .28), (e, -long / 2, 0), .010, 1), rbox("END BEAM", "body", (ACROSS + .20, .26, .24), (0, 0, -.02), .018, 2))
    for q in BOTH:
        x = q * ACROSS / 2
        b.add(rbox("LOCK HOUSING", "body", (.26, .28, .20), (x, 0, -.06), .015, 2), rbox("LOCK SHOE", "castiron", (.17, .17, .035), (x, 0, -.175), .008, 1))
        if v.near:                                                    # the lock itself, turned across: closed
            b.add(tube("TWIST LOCK", "castiron", [(x, 0, -.19), (x, 0, -.225)], .025, 12), rbox("TWIST LOCK", "castiron", (.055, .10, .045), (x, 0, -.245), .015, 2))
            b.add(plate("GUIDE FLAP", "yellow_hose", [(-.12, -.42), (.0, -.42), (.06, -.05), (-.18, -.05)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), .150, .170, .003).moved(t=(x + (.06 if q < 0 else .0), 0, 0)))
            b.add(rbox("WORK LAMP", "black", (.09, .06, .07), (x * .72, .05, -.17), .010, 1), rbox("LAMP FACE", "white_lamp", (.075, .045, .004), (x * .72, .05, -.206), 0, 0))
    b.boxes += [((.26, long, .28), (e, -long / 2, 0)), ((ACROSS + .2, .26, .24), (0, 0, 0))]
    return b.done()


def size(v) -> tuple:
    s = tool_scale(v)
    return s, 5.40, round(.24 + 2.438 / 2, 3), round(LOW, 3)


def rig(v, base, at):
    s, W, x, z = size(v)
    L = LOCKS.get(v.load, 5.853)
    N, Q, rams = [], [put("containers", "middle", (s, W, x, z), base, at)], []
    lo, hi = LOCKS["c20"], LOCKS["c40"]
    for q, name in ((1, "left"), (-1, "right")):
        P = plus(at, x, q * lo / 2, z)
        N.append(Node(f"frame_{name}", f"Frame's {name} end", base, P, "slide", lambda p, _a, q=q: q * (p["long"] - lo) / 2, (0.0, 1.0, 0.0)))
        # each beam runs in its own box: the right one is the left one turned half round
        Q.append(put("containers", "end", (4.95, .17), f"frame_{name}", P) if q > 0 else _turned(put("containers", "end", (4.95, .17), f"frame_{name}", P)))
    c = goods.GOODS[v.load].size if v.load != "none" else None
    return Rig([Move("long", "Between the locks", lo, hi, "m", .001, L)], N, Q + (load_put(v, base, plus(at, x - c[0] / 2, 0, z - .195 - c[2])) if c else []), rams)


def _turned(p):
    from ._kit import Put
    return Put(p.shape, p.v, p.on, p.at, p.kind, (1, 1), (-1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0))


def box(v):
    s, W, x, z = size(v)
    if v.load == "none":
        return (0.0, -3.06, z - .30), (x + 1.25, 3.06, z + .5)
    a, b, c = goods.GOODS[v.load].size
    return (.0, -b / 2, z - .195 - c), (x + a / 2, b / 2, z + .5)


def least(v):
    d = v.face + .5
    return .30 * v.lifts if v.load == "none" else load_mass(v) * (v.face + 1.46) / d


MODULES = (pieces("containers", "Container frame", {"middle": d_middle, "end": d_end}),
           Tool("container_frame", "Container frame, 20 to 45 ft", None, carried="level", weight=1, asks=("lifts", "width", "face"), heads=("carriage", "coupler"), box=box, rig=rig, takes=(12.0, 60.0), mass=lambda v: 3.0 if v.lifts < 25 else 7.5, least=least,
                moves=(Move("long", "Between the locks", 5.853, 11.985, "m", .001, 5.853),), fields=(carries("c20", "c40", "c45", often=2),)))
