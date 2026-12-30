"""A lattice boom on ropes (task 0891a): the boom, its mast and pendants, the ropes, the hook that always hangs straight down.

For machines that lift with a grab or a hook on a rope and have no load chart; cranes with one are 0807's (``lifting_model/``).
"""
from __future__ import annotations

from ..kit import Model
from ._kit import SIDE, Arm, Bench, Line, Move, Node, Number, Put, Rig, Shape, bent, math, np, over, pinned, plate, rbox, revolve, rounded, tube  # noqa: F401


def work(v):
    return {"long": v.long if v.long is not None else round(dict(v.n).get("boom", 18.0), 1)}, []


def pendant_pin(length, height):
    # On the taper, behind the swept rim of the hoist wheel.
    back = .35 * height
    taper = min(2.6 * height, .28 * length)
    return length - back, height * (.22 + .78 * back / taper) / 2


def rig(v, base) -> Rig:
    (x, y, z), L = v.arm, v.long
    s = max(.6, min(1.5, L / 18.0))
    h = round(.95 * s, 2)
    nodes = [Node("boom", "Boom", base, (x, y, z), "y", lambda p, at: p["raise"]), Node("hook_line", "Hoist rope", "boom", (x + L + .16 * s, y, z - .10 * s), "y", lambda p, at: -p["raise"]),
             Node("hook", "Hook", "hook_line", (x + L + .16 * s + .22 * s, y, z - .10 * s), "slide", lambda p, at: p["drop"], (0.0, 0.0, -1.0))]
    puts = [Put("lattice_boom", {"long": round(L, 2), "high": h, "wide": round(v.arm_wide + .16, 3)}, "boom", (x, y, z), "arm"), Put("rope_wheel", {"r": round(.22 * s, 3), "wide": round(.09 * s, 3)}, "hook_line", (x + L + .16 * s, y, z - .10 * s), "arm"),
            Put("hook_block", {"r": round(.17 * s, 3)}, "hook", (x + L + .38 * s, y, z - .10 * s - .90 * s), "arm")]
    mx, mz = x - 1.9 * s, z + 3.1 * s                                 # the mast's head behind the boom's foot, on the upper part
    puts.append(Put("gantry", {"sizes": (round(mx - x, 3), round(mz - z, 3)), "wide": round(h * .9, 3), "r": round(.05 * s, 3), "drop": round(z - v.ring[2] - .08, 3)}, base, (x, y, z), "arm"))
    # The pendant pin spans the two upper chords at the tapered head.
    px, pz = pendant_pin(round(L, 2), h)
    lines = [Line(f"pendant_{k + 1}", "Pendant rope", base, lambda at, p, q=q: [(mx, y + q, mz), tuple(at("boom", (x + px, y + q * .61, z + pz), base))], "rope", {"r": round(.014 * s, 4)}, False) for k, q in enumerate((h * .36, -h * .36))]
    lines.append(Line("hoist_rope", "Hoist rope", base, lambda at, p: [(x - 1.0 * s, y, v.deck + .02), tuple(at("boom", (x + L * .5, y, z + h * .62), base)), tuple(at("boom", (x + L + .10 * s, y, z + h * .30), base)), tuple(at("hook_line", (x + L + .16 * s + .05 * s, y, z - .10 * s + .21 * s), base))], "rope", {"r": round(.011 * s, 4)}, False))
    lines.append(Line("hook_rope", "Hoist rope to the hook", "hook_line", lambda at, p: [(x + L + .38 * s, y, z - .10 * s), tuple(at("hook", (x + L + .38 * s, y, z - .10 * s - .74 * s), "hook_line"))], "rope", {"r": round(.011 * s, 4)}, False))
    low = z + L * math.sin(math.radians(MOVES[0].rest)) - 2.2 * s
    moves = [MOVES[0], Move("drop", "Hook down", 0.0, round(max(low - .4, 1.0), 1), "m", .1, 1.0)]
    return Rig(moves, nodes, puts, [], lines, ("hook", (x + L + .38 * s, y, z - .10 * s - 1.16 * s)), [*(("boom", (x + L * .97, y + q * (v.arm_wide / 2 + .08), z + d * h / 2)) for q in (1, -1) for d in (1, -1)), ("boom", (x + L, y, z + h / 2)), ("hook_line", (x + L + .40 * s, y, z - .10 * s)), ("hook_line", (x + L + .16 * s, y, z + .14 * s)), *((base, (mx, y + q * h * .45, mz + .06 * s)) for q in (1, -1)), *((base, (x + (mx - x) * 1.75 - .05 * s, y + q * (h * .45 + .05 * s), z)) for q in (1, -1)), *(("hook", (x + L + .38 * s + d * .17 * s, y + e * .06 * s, z - .10 * s - .90 * s)) for d in (1, -1) for e in (1, -1))])


MOVES = (Move("raise", "Boom at", 30.0, 78.0, "°", 1.0, 55.0), Move("drop", "Hook down", 0.0, 40.0, "m", .1, 1.0))


def lattice(v):
    """Four chords from the foot's pin at 0 to the head at ``long``, with their lacing; it tapers at both ends."""
    b, L, h = Bench(v), v.long, v.high / 2
    r = .055 * v.high
    f = min(2.6 * h * 2, .28 * L)
    n = max(3, round((L - 2 * f) / (2.0 * v.high))) if v.near else 2
    xs = np.array([0, f, *np.linspace(f, L - f, n + 1)[1:], L])
    k = lambda x: .22 + .78 * min(1.0, x / f, (L - x) / f)            # noqa: E731
    C = {(a, c): [(x, a * h * k(x), c * h * k(x)) for x in xs] for a in (1, -1) for c in (1, -1)}
    for q, P in C.items():
        b.add(tube("CHORD", "body", [P[0], P[1], P[-2], P[-1]], r, v.pick(12, 6, 3)))
    px, pz = pendant_pin(L, v.high)
    b.add(tube("PENDANT PIN", "steel", [(px, -.50 * h, pz), (px, .50 * h, pz)], r, v.pick(12, 6, 3)))
    if v.near:
        for i in range(len(xs) - 1):
            for q1, q2 in (((1, 1), (1, -1)), ((1, -1), (-1, -1)), ((-1, -1), (-1, 1)), ((-1, 1), (1, 1))):
                a, c = (q1, q2) if i % 2 else (q2, q1)
                b.add(tube("LACING", "body", [C[a][i], C[c][i + 1]], r * .5, v.pick(8, 4, 3), caps=False))
    else:
        b.add(rbox("LACING", "body", (L - 2 * f, .02, 1.4 * h), (L / 2, 0, 0), 0, 0))
    b.add(pinned(v, "BOOM PIN", (0, 0, 0), v.wide / 2, r * 1.3), *(rbox("BOOM HEAD", "body", (.50 * h, .05 * h, h * .5), (L + .05 * h, s * .20 * h, 0), .006, 1) for s in (1, -1)), rbox("BOOM HEAD", "body", (.08 * h, .44 * h, h * .5), (L - .20 * h, 0, 0), .006, 1))
    b.boxes = [((L * .92, 2 * r, 2 * r), (L / 2, a * h * .9, c * h * .9)) for a in (1, -1) for c in (1, -1)]
    return b.done()


def rope_wheel(v):
    r, w = v.r, v.wide / 2
    return Model([revolve("ROPE WHEEL", "castiron", [(0, -w), (r * 1.06, -w), (r * .92, -.2 * w), (r * .92, .2 * w), (r * 1.06, w), (0, w)], v.pick(40, 20, 8))])


def hook_block(v):
    """A small block with its hook; 0 = its middle, the rope comes in at the top (.16 r above)."""
    b, r = Bench(v), v.r
    b.add(revolve("HOOK BLOCK", "reflex_amber", [(0, -.3 * r), (.9 * r, -.3 * r), (r, -.2 * r), (r, .2 * r), (.9 * r, .3 * r), (0, .3 * r)], v.pick(32, 18, 8)), tube("HOOK SHANK", "castiron", [(0, 0, -.9 * r), (0, 0, -1.25 * r)], .16 * r, 10), tube("ROPE SOCKET", "steel", [(0, 0, .85 * r), (0, 0, 1.0 * r)], .12 * r, 8))
    a = np.radians(np.linspace(90, -150, v.pick(20, 12, 6)))
    b.add(tube("HOOK", "castiron", [(.34 * r * math.cos(t), 0, -1.55 * r + .34 * r * math.sin(t)) for t in a], .11 * r, v.pick(12, 8, 4)))
    b.boxes = [((1.8 * r, .6 * r, 2.4 * r), (0, 0, -.5 * r))]
    return b.done()


def gantry(v):
    """The frame that holds the pendants: its head at ``sizes`` from the boom's pin."""
    b, (x, z), w = Bench(v), v.sizes, v.wide / 2
    for s in (1, -1):
        b.add(tube("GANTRY", "body", [(x * .25, s * w, -v.drop), (x, s * w, z)], v.r, v.pick(12, 8, 4)), tube("GANTRY", "body", [(x * 1.75, s * w, -v.drop), (x, s * w, z)], v.r * .8, v.pick(12, 8, 4)))
    b.add(tube("GANTRY", "body", [(x, -w, z), (x, w, z)], v.r * 1.3, v.pick(14, 8, 4)))
    b.boxes = [((.12, 2 * w, z), (x, 0, z / 2))]
    return b.done()


MODULES = (Arm("lattice", "Lattice boom", None, asks=("n", "arm", "deck", "arm_wide", "ring"), work=work, rig=rig, moves=MOVES, head="hook", gives=("on_ropes",), stands={"half": {"drop": .4}, "up": {"raise": 1.0, "drop": .1}, "out": {"raise": (35.0,), "drop": .3}},
               fields=(Number("long", "Boom", 9.0, 36.0, 1.0),)),
           Shape("lattice_boom", "Lattice boom", lattice, asks=("long", "high", "wide")), Shape("rope_wheel", "Rope wheel", rope_wheel, asks=("r", "wide")), Shape("hook_block", "Hook block", hook_block, asks=("r",)),
           Shape("gantry", "Gantry", gantry, asks=("sizes", "wide", "r", "drop")))
