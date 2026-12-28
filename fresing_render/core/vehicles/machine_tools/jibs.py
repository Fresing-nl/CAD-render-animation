"""What lifts on a hook (task 0891h): a hook on its frame, a lattice-free crane jib that slides out, a winch with its rope. What hangs, hangs straight down."""
from __future__ import annotations

from ._kit import (BOTH, Bench, Field, Line, Move, Node, Number, Option, Put, Rig, SIDE, Tool, carries, goods, hang, level, load_mass, load_put, math, np, nut, pieces, plate, plus, put, rbox, revolve, rounded,  # noqa: F401
                   tool_scale, tube, valve)

BIG = ("lifts", "width", "face")
HANG = ("big_bag", "crate", "timber", "pipes", "beams")
CHAIN = {"big_bag": (0, 0, .0), "crate": (1.1, .9, .85), "timber": (0, 2.2, 1.2), "pipes": (0, 3.0, 1.4), "beams": (0, 3.0, 1.4)}


def hung(v) -> float:
    """From the hook's pin down to the load's upper side."""
    s = tool_scale(v)
    return .40 * s + (CHAIN[v.load][2] if v.load != "none" else 0.0) - (.19 if v.load == "big_bag" else 0.0)


def down(v) -> float:
    return hung(v) + goods.GOODS[v.load].size[2] if v.load != "none" else .46 * tool_scale(v)


def hanging(v, on, at) -> list:
    """The hook at ``at`` with what it carries."""
    s = tool_scale(v)
    out = [put("jibs", "hook", (s,), on, at)]
    if v.load != "none":
        g = goods.GOODS[v.load]
        a, w, h = CHAIN[v.load]
        bowl = -.395 * s
        if h:
            out.append(Put("slings", {"sizes": (a, w, h)}, on, plus(at, 0, 0, bowl), "tool"))
        out += load_put(v, on, plus(at, -g.size[0] / 2, 0, -hung(v) - g.size[2]))
    return out


def corners(v, on, at) -> list:
    """Where that load ends, for the machine's size over all: it hangs straight down, however the arm stands (0891f)."""
    if v.load == "none":
        return []
    a, b, _h = goods.GOODS[v.load].size
    return [(on, plus(at, p * a / 2, q * b / 2, -down(v))) for p in (-1, 1) for q in (-1, 1)]


def need(v, x) -> float:
    d = v.face + .5
    return .2 * v.lifts * d / (v.face + x) if v.load == "none" else load_mass(v) * max(1.0, (v.face + x) / d)


# ---- drawn
def d_hook(v):
    """A swivel hook with its safety latch, 0 = the pin it hangs from."""
    b, s = Bench(v), v.sizes[0]
    b.add(tube("SHACKLE", "castiron", [(0, -.035 * s, .0), (0, -.045 * s, -.06 * s), (0, -.03 * s, -.115 * s), (0, .03 * s, -.115 * s), (0, .045 * s, -.06 * s), (0, .035 * s, 0)], .014 * s, v.pick(12, 7, 4)), tube("SHACKLE PIN", "steel", [(0, -.07 * s, 0), (0, .07 * s, 0)], .015 * s, v.pick(12, 8, 4)))
    b.add(revolve("HOOK SWIVEL", "red_hose", [(0, -.18 * s), (.032 * s, -.175 * s), (.040 * s, -.15 * s), (.036 * s, -.115 * s), (.018 * s, -.10 * s), (0, -.10 * s)], v.pick(24, 14, 6), "z"))
    n = v.pick(26, 14, 6)
    a = np.radians(np.linspace(95, -165, n))
    R, c = .075 * s, -.30 * s
    P = [(0, 0, -.17 * s), (0, 0, -.20 * s), *[(R * math.cos(t), 0, c + R * math.sin(t)) for t in a]]
    r = np.interp(np.linspace(0, 1, len(P)), [0, .15, .5, .8, 1], [.020 * s, .020 * s, .028 * s, .020 * s, .010 * s])
    b.add(tube("HOOK", "red_hose", P, r if v.near else .022 * s, v.pick(14, 8, 4)))
    if v.near:
        b.add(tube("HOOK LATCH", "steel", [(-.012 * s, 0, -.215 * s), (-.065 * s, 0, -.305 * s)], .007 * s, 6))
    return b.done()


def d_frame(v):
    """The short arm with the hook's eye at (x, z)."""
    b, (s, x, z) = Bench(v), v.sizes
    hang(b, s, .80 * s, "body")
    o = rounded([(.04 * s, .05 * s), (.09 * s, .05 * s), (x + .07 * s, z - .05 * s), (x + .07 * s, z + .05 * s), (x - .04 * s, z + .10 * s), (.04 * s, z + .10 * s)], [0, .03 * s, .04 * s, .05 * s, .05 * s, 0], v.pick(6, 3, 1))
    b.add(*(plate("HOOK FRAME", "body", o, SIDE, *sorted((q * .072 * s, q * .090 * s)), .003 if v.close else 0) for q in BOTH), rbox("HOOK FRAME", "body", (x * .6, .15 * s, .02 * s), (x * .34 + .04 * s, 0, z + .085 * s), .004, 1), tube("EYE BUSH", "castiron", [(x, -.10 * s, z), (x, .10 * s, z)], .026 * s, v.pick(16, 10, 5)))
    b.boxes.append(((x, .18 * s, .3 * s), (x / 2, 0, z - .02 * s)))
    return b.done()


def d_jib(v):
    """The jib's outer beam: a box that rises a little, its foot braced against the frame. ``x`` = where the inner one comes out."""
    b, (s, x, up, h) = Bench(v), v.sizes
    hang(b, s, .92 * s, "body")
    z0 = .33 * s
    d = np.array([x, up]) / math.hypot(x, up)
    n = np.array([-d[1], d[0]])
    A, B = np.array([.03 * s, z0]), np.array([x, z0 + up])
    o = [A - n * h / 2, B - n * h / 2, B + n * h / 2, A + n * h / 2]
    b.add(*(plate("JIB", "body", o, SIDE, *sorted((q * h * .40, q * (h * .40 + .012 * s))), 0) for q in BOTH))
    for e in (-1, 1):
        p = [A + n * e * h / 2, B + n * e * h / 2, B + n * e * (h / 2 - .012 * s), A + n * e * (h / 2 - .012 * s)]
        b.add(plate("JIB", "body", p, SIDE, -h * .40, h * .40, 0))
    b.add(plate("JIB COLLAR", "body", [B - d * .07 * s - n * h * .60, B - d * .003 - n * h * .60, B - d * .003 + n * h * .60, B - d * .07 * s + n * h * .60], SIDE, -h * .52, -h * .42, 0), plate("JIB COLLAR", "body", [B - d * .07 * s - n * h * .60, B - d * .003 - n * h * .60, B - d * .003 + n * h * .60, B - d * .07 * s + n * h * .60], SIDE, h * .42, h * .52, 0))
    for q in BOTH:                                                    # braces to the lower corners
        b.add(tube("JIB BRACE", "body", [(.05 * s, q * .36 * s, .09 * s), (x * .55, q * h * .36, z0 + up * .55 - h * .4)], .024 * s, v.pick(12, 8, 4)), tube("JIB BRACE", "body", [(.05 * s, q * .36 * s, .40 * s), (x * .45, q * h * .40, z0 + up * .45)], .018 * s, v.pick(12, 8, 4)))
    b.boxes.append(((x, h, h + up), (x / 2, 0, z0 + up / 2)))
    return b.done()


def d_inner(v):
    """What slides out of the jib, 0 = its hook's pin; it lies along the jib."""
    b, (s, long, x, up, h) = Bench(v), v.sizes
    d = np.array([x, up]) / math.hypot(x, up)
    n = np.array([-d[1], d[0]])
    c = np.array([0, .115 * s])
    A, B = c - d * long, c + d * .05 * s
    k = h * .36
    b.add(plate("JIB INNER", "yellow_hose", [A - n * k, B - n * k, B + n * k, A + n * k], SIDE, -h * .33, h * .33, .003 if v.near else 0))
    b.add(*(plate("JIB EYE", "yellow_hose", rounded([(-.06 * s, .10 * s), (-.04 * s, -.035 * s), (.04 * s, -.035 * s), (.06 * s, .10 * s)], .025 * s, v.pick(5, 3, 1)), SIDE, *sorted((q * .050 * s, q * .066 * s)), 0) for q in BOTH))
    if v.near:
        m = max(2, int(long / (.30 * s)))
        for i in range(m):
            p = c - d * (.18 * s + i * .30 * s)
            b.add(*(tube("JIB HOLE", "dark", [(p[0], q * h * .33, p[1]), (p[0], q * (h * .33 + .002), p[1])], .017 * s, 10) for q in BOTH))
    b.boxes.append(((.4 * s, h * .7, h * .7), (-.2 * s, 0, .1 * s)))
    return b.done()


def d_winch(v):
    """A drum on its frame with a motor, over it an arm with the rope's wheel at (x, z)."""
    b, (s, x, z) = Bench(v), v.sizes
    hang(b, s, .92 * s, "body")
    cx, cz, w, r = .24 * s, .20 * s, .20 * s, .085 * s
    k = v.pick(40, 20, 8)
    for q in BOTH:
        b.add(plate("WINCH CHEEK", "black", rounded([(.04 * s, cz - .13 * s), (cx + .13 * s, cz - .13 * s), (cx + .13 * s, cz + .10 * s), (.04 * s, cz + .15 * s)], [0, .05 * s, .06 * s, 0], v.pick(5, 3, 1)), SIDE, *sorted((q * (w + .012 * s), q * (w + .03 * s))), 0))
        b.add(revolve("DRUM FLANGE", "castiron", [(0, 0), (r * 1.45, 0), (r * 1.45, .012 * s), (0, .012 * s)], k, "y").moved(t=(cx, q * w - .006 * s, cz)))
    m = v.pick(14, 9, 1)
    prof = [(0, -w)]
    for i in range(m):
        a, e = -w + 2 * w * i / m, 2 * w / m
        prof += [(r * 1.12, a + .1 * e), (r * 1.22, a + .5 * e), (r * 1.12, a + .9 * e)]
    b.add(revolve("ROPE ON DRUM", "steel", [*prof, (0, w)], k, "y", 50).moved(t=(cx, 0, cz)), tube("WINCH MOTOR", "castiron", [(cx, w + .03 * s, cz), (cx, w + .20 * s, cz)], .060 * s, v.pick(24, 14, 6)), tube("WINCH MOTOR", "castiron", [(cx, w + .20 * s, cz), (cx, w + .28 * s, cz)], .040 * s, v.pick(20, 12, 6)))
    o = rounded([(.04 * s, .40 * s), (.13 * s, .38 * s), (x + .05 * s, z - .06 * s), (x + .05 * s, z + .05 * s), (.04 * s, .58 * s)], [0, .02 * s, .04 * s, .04 * s, 0], v.pick(5, 3, 1))
    b.add(*(plate("WINCH ARM", "body", o, SIDE, *sorted((q * .050 * s, q * .064 * s)), 0) for q in BOTH))
    R = .085 * s
    b.add(revolve("ROPE WHEEL", "castiron", [(0, -.03 * s), (R * 1.15, -.03 * s), (R, -.008 * s), (R, .008 * s), (R * 1.15, .03 * s), (0, .03 * s)], k, "y").moved(t=(x, 0, z)), tube("WHEEL PIN", "castiron", [(x, -.07 * s, z), (x, .07 * s, z)], .018 * s, v.pick(12, 8, 4)))
    b.boxes += [((.3 * s, .5 * s, .3 * s), (.2 * s, 0, .2 * s)), ((x, .13 * s, .15 * s), (x / 2, 0, z))]
    return b.done()


# ---- put together
def r_hook(v, base, at):
    s = tool_scale(v)
    x, z = round(.42 * s, 3), round(.46 * s, 3)
    p = plus(at, x, 0, z)
    return Rig([], [level("tool_hook", "Hook", base, p)], [put("jibs", "frame", (s, x, z), base, at), *hanging(v, "tool_hook", p)])


def hook_box(v):
    s = tool_scale(v)
    return around(v, .42 * s, .46 * s, 0.0, .60 * s)


def around(v, x, z, drop, high):
    a, b = goods.GOODS[v.load].size[:2] if v.load != "none" else (.2, .2)
    return (0.0, -max(b / 2, .3 * tool_scale(v)), z - drop - down(v)), (x + max(a / 2, .08), max(b / 2, .3 * tool_scale(v)), high)


def jib_size(v):
    s = tool_scale(v)
    L = v.long if v.long is not None else round((1.6 + .35 * s) / .1) * .1
    return s, round(L, 2), round(L * .16, 3), round(.17 * s ** .8, 3)


def r_jib(v, base, at):
    s, L, up, h = jib_size(v)
    way = round(.62 * L, 2)
    d = np.array([L, up]) / math.hypot(L, up)
    P = plus(at, L + .10 * s, 0, .33 * s + up * (L + .10 * s) / L - .115 * s)
    N = [Node("jib_out", "Jib, slid out", base, P, "slide", lambda p, _a: p["out"], (float(d[0]), 0.0, float(d[1]))), level("tool_hook", "Hook", "jib_out", P)]
    Q = [put("jibs", "jib", (s, L, up, h), base, at), put("jibs", "inner", (s, round(L * .93, 3), L, up, h), "jib_out", P), *hanging(v, "tool_hook", P)]
    return Rig([Move("out", "Jib slid out", 0.0, way, "m", .01)], N, Q, marks=corners(v, "tool_hook", P))


def jib_box(v):
    s, L, up, h = jib_size(v)
    return around(v, L + .10 * s, .33 * s + up, 0.0, .5 * s + up)


def r_winch(v, base, at):
    s = tool_scale(v)
    x, z = round(.55 * s, 3), round(.66 * s, 3)
    R = .085 * s
    p = plus(at, x, 0, z)
    lp = plus(p, R)
    r = round(.0065 * s, 4)
    a, c = np.array([.24 * s, .20 * s]), np.array([x, z])              # the rope: from the drum's rear upper side to the wheel's
    u = (c - a) / np.linalg.norm(c - a)
    n = np.array([-u[1], u[0]])
    A, B = a + n * .10 * s, c + n * R
    N = [level("rope_top", "Rope", base, p), Node("tool_hook", "Hook", "rope_top", lp, "slide", lambda q, _a: q["down"], (0.0, 0.0, -1.0))]

    def up(at_, q):
        """Over the wheel to where it hangs down."""
        e = np.linspace(math.atan2(n[1], n[0]), 0, 7)[:-1]
        P = [plus(at, A[0], 0, A[1]), *[plus(p, R * math.cos(t), 0, R * math.sin(t)) for t in e]]
        return [*P, tuple(at_("rope_top", lp, base))]
    lines = [Line("winch_rope", "Winch rope", base, up, "rope", {"r": r}, False), Line("winch_hook_rope", "Winch rope to the hook", "rope_top", lambda at_, q: [lp, tuple(at_("tool_hook", plus(lp, 0, 0, -.30 * s), "rope_top"))], "rope", {"r": r}, False)]
    Q = [put("jibs", "winch", (s, x, z), base, at), put("jibs", "ball", (s,), "tool_hook", plus(lp, 0, 0, -.30 * s)), *hanging(v, "tool_hook", plus(lp, 0, 0, -.46 * s))]
    most = 25.0 if v.lifts >= 3 else 12.0
    return Rig([Move("down", "Rope let out", 0.0, most, "m", .05)], N, Q, [], lines)


def d_ball(v):
    """The weight on the rope's end, 0 = its upper side."""
    b, s = Bench(v), v.sizes[0]
    b.add(revolve("ROPE BALL", "yellow_hose", [(0, -.15 * s), (.03 * s, -.15 * s), (.062 * s, -.11 * s), (.065 * s, -.06 * s), (.035 * s, -.015 * s), (.014 * s, 0), (0, 0)], v.pick(28, 16, 7), "z"))
    b.add(tube("BALL EYE", "steel", [(0, 0, -.14 * s), (0, 0, -.165 * s)], .02 * s, v.pick(10, 7, 4)))
    return b.done()


def winch_box(v):
    s = tool_scale(v)
    return around(v, .64 * s, .66 * s, .46 * s, .78 * s)


MODULES = (
    pieces("jibs", "Jibs and hooks", {"hook": d_hook, "frame": d_frame, "jib": d_jib, "inner": d_inner, "winch": d_winch, "ball": d_ball}),
    Tool("hook", "Hook", None, carried="level", weight=1, version=2, asks=BIG, heads=("carriage", "coupler"), box=hook_box, rig=r_hook, mass=lambda v: .02 * v.lifts, least=lambda v: need(v, .42 * tool_scale(v)), fields=(carries(*HANG),)),
    Tool("jib", "Crane jib", None, carried="level", weight=1.5, asks=BIG, heads=("carriage", "coupler"), box=jib_box, rig=r_jib, mass=lambda v: .06 * v.lifts, least=lambda v: need(v, jib_size(v)[1]), moves=(Move("out", "Jib slid out", 0.0, 3.2, "m", .01),), fields=(Number("long", "Its length, slid in", 1.0, 5.0, .1), carries(*HANG))),
    Tool("winch", "Winch", None, carried="level", weight=1, asks=BIG, heads=("coupler",), box=winch_box, rig=r_winch, mass=lambda v: .06 * v.lifts, least=lambda v: need(v, .6 * tool_scale(v)), moves=(Move("down", "Rope let out", 0.0, 25.0, "m", .05),), fields=(carries(*HANG),)))
