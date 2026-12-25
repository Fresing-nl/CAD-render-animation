"""A work basket (task 0891h): a floor of grating, rails with a gate, a box with the levers; it can stand on a ring and turn."""
from __future__ import annotations

from ..machines import bent
from ._kit import BOTH, Bench, Field, Move, Node, Number, Option, Rig, Tool, back_of, hang, math, np, nut, pieces, plate, plus, put, rbox, revolve, tool_scale, tube      # noqa: F401


def size(v) -> tuple:
    s = tool_scale(v)
    W = v.wide if v.wide is not None else 1.2 if v.lifts < 3 else 2.2
    return s, round(W, 2), 1.0 if W < 1.6 else 1.15, round((.62 if v.turns == "yes" else .10) * s, 3)


def d_basket(v):
    """0 = the middle of its rear edge, on the floor's underside."""
    b, (W, D) = Bench(v), v.sizes
    t, H = .02, 1.12
    m = "yellow_hose"
    b.add(*(rbox("BASKET BEAM", m, (D, .06, .08), (D / 2, q * (W / 2 - .03), .04), .004, 1) for q in BOTH), *(rbox("BASKET BEAM", m, (.06, W - .124, .08), (x, 0, .04), .004, 1) for x in (.03, D / 2, D - .03)))
    if v.near:
        n = v.pick(round(W / .045), round(W / .09), 0)
        b.add(*(rbox("GRATING", "galv", (D - .08, .004, .025), (D / 2, y, .086), 0, 0) for y in np.linspace(-W / 2 + .05, W / 2 - .05, n)), *(rbox("GRATING", "galv", (.005, W - .08, .010), (x, 0, .094), 0, 0) for x in np.linspace(.08, D - .08, v.pick(12, 6, 0))))
    else:
        b.add(rbox("GRATING", "galv", (D - .04, W - .04, .02), (D / 2, 0, .09), 0, 0))
    a, c = (.025, D - .025), (-W / 2 + .025, W / 2 - .025)
    ring = [(a[0], c[0]), (a[1], c[0]), (a[1], c[1]), (a[0], c[1])]
    k = v.pick(10, 6, 4)
    for z, r in ((H, .021), (.62, .017)):
        P = [(*ring[i % 4], z) for i in range(5)]
        for i in range(4):
            p, q = np.array(P[i]), np.array(P[i + 1])
            if i == 3 and v.near:                                     # the gate at the rear, on the left half
                y0, y1 = W / 2 - .10, W / 2 - .10 - .55
                b.add(tube("BASKET RAIL", m, [p, (p[0], y0, z)], r, k), tube("BASKET RAIL", m, [(p[0], y1, z), q], r, k), tube("BASKET GATE", m, [(p[0], y0 - .01, z), (p[0], y1 + .01, z)], r * .85, k))
            else:
                b.add(tube("BASKET RAIL", m, [p, q], r, k))
    posts = {(*p,) for p in ring} | {(D / 2, y) for y in c} | ({(a[1], 0.0)} if W > 1.6 else set()) | ({(a[0], W / 2 - .10), (a[0], W / 2 - .65)} if v.near else set())
    b.add(*(tube("BASKET POST", m, [(x, y, .06), (x, y, H)], .019, k) for x, y in sorted(posts)))
    b.add(*(rbox("KICK PLATE", m, (D - .02, .004, .15), (D / 2, q * (W / 2 - .012), .15), 0, 0) for q in BOTH), rbox("KICK PLATE", m, (.004, W - .02, .15), (D - .012, 0, .15), 0, 0))
    if v.near:
        y = -W / 2 + .30
        b.add(rbox("CONTROL BOX", "grey", (.17, .34, .15), (D - .15, y, H - .06), .015, 2), *(rbox("BOX ARM", "black", (.10, .03, .02), (D - .05, y + e, H - .02), .002, 1) for e in (-.10, .10)), rbox("CONTROL FACE", "black", (.13, .30, .004), (D - .15, y, H + .017), .001, 1), revolve("STOP BUTTON", "red_hose", [(0, 0), (.02, 0), (.022, .012), (.014, .022), (0, .024)], 16, "z").moved(t=(D - .12, y + .11, H + .019)))
        b.add(*(tube("LEVER", "black", [(D - .16, y + e, H + .018), (D - .16, y + e, H + .075)], .006, 6) for e in (-.09, -.03, .03)), *(revolve("LEVER KNOB", "black", [(0, 0), (.011, .004), (.011, .016), (0, .022)], 12, "z").moved(t=(D - .16, y + e, H + .068)) for e in (-.09, -.03, .03)))
        b.add(tube("CONTROL GUARD", m, bent([(D - .06, y - .22, H), (D - .06, y - .22, H + .13), (D - .06, y + .22, H + .13), (D - .06, y + .22, H)], .05), .010, 8), rbox("GATE HINGE", "steel", (.03, .02, .07), (a[0], W / 2 - .10, .85), .003, 1))
        b.add(*(revolve("HARNESS EYE", "steel", [(.013, -.005), (.024, -.005), (.024, .005), (.013, .005)], 16, "y", closed=True).moved(t=(a[0] + .04, yy, .70)) for yy in c))
    b.boxes += [((D, W, .10), (D / 2, 0, .05)), ((.03, W, 1.0), (D - .02, 0, .6))]
    return b.done()


def d_mount(v):
    """The frame on the carriage or coupler, its two shoes under the basket; ``turn`` = an arm with a ring instead."""
    b, (s, x, W, turn) = Bench(v), v.sizes
    hang(b, s, min(.92 * s, W), "yellow_hose")
    if turn:
        z = .10 * s
        b.add(rbox("BASKET ARM", "yellow_hose", (x - .02 * s, .22 * s, .12 * s), ((x + .02 * s) / 2, 0, z - .02 * s), .012, 2), *(plate("BASKET ARM", "yellow_hose", [(.04 * s, .02 * s), (x * .8, .02 * s), (.04 * s, .40 * s)], np.array([[1., 0, 0], [0, 0, 1], [0, 1, 0]]), *sorted((q * .08 * s, q * .095 * s)), 0) for q in BOTH))
        b.add(revolve("SLEW RING", "castiron", [(0, z + .04 * s), (.17 * s, z + .04 * s), (.17 * s, z + .075 * s), (.155 * s, z + .08 * s), (.17 * s, z + .085 * s), (.17 * s, z + .12 * s), (0, z + .12 * s)], v.pick(40, 22, 8), "z").moved(t=(x, 0, 0)), tube("TURN MOTOR", "castiron", [(x - .23 * s, .10 * s, z + .03 * s), (x - .23 * s, .10 * s, z + .16 * s)], .04 * s, v.pick(16, 10, 5)))
    else:
        b.add(*(rbox("BASKET SHOE", "yellow_hose", (x + .55, .12 * s, .05), ((x + .55) / 2, q * .26 * s, .025), .006, 1) for q in BOTH))
    return b.done()


def rig(v, base, at):
    s, W, D, x = size(v)
    turn = v.turns == "yes"
    z = round(.22 * s, 3) if turn else .05
    X = round(.62 * s, 3)
    P = plus(at, X, 0, z)
    Q = [put("basket", "mount", (s, X if turn else x, W, turn), base, at)]
    if not turn:
        return Rig([], [], [*Q, put("basket", "basket", (W, D), base, plus(at, x, 0, z))])
    return Rig([Move("round", "Basket turned", -90.0, 90.0)], [Node("basket", "Basket", base, P, "z", lambda p, _a: p["round"])], [*Q, put("basket", "basket", (W, D), "basket", plus(P, -.18 * s))])


def box(v):
    s, W, D, x = size(v)
    x = .44 * s if v.turns == "yes" else x
    return (0.0, -W / 2, 0.0), (x + D, W / 2, 1.18 + (.22 * s if v.turns == "yes" else .05))


MODULES = (pieces("basket", "Work basket", {"basket": d_basket, "mount": d_mount}),
           Tool("basket", "Work basket", None, carried="level", weight=1.5, asks=("lifts", "width", "face"), heads=("carriage", "coupler"), box=box, rig=rig, takes=(1.0, 10.0), mass=lambda v: .25, least=lambda v: .3, moves=(Move("round", "Basket turned", -90.0, 90.0),),
                fields=(Number("wide", "Width of the basket", 1.0, 4.0, .1), Field("turns", "Can turn", (Option("no", "No", 2), Option("yes", "Yes", 1))))))
