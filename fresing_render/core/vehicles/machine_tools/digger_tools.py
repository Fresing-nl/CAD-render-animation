"""What a digger carries instead of a bucket (task 0891h): hammer, auger, plate compactor, shears, magnet and grabs. Rigid ones sit on a head plate on
the two pins; what hangs – auger, magnet, clamshell, orange peel – hangs straight down from a ball of joints."""
from __future__ import annotations

from ._kit import (BOTH, OIL, Bench, Field, FRONT, Move, Node, Number, Option, Put, Ram, Rig, SIDE, TOP, Tool, WEAR, bar, carries, dig_scale, ears, goods, hose, level, load_mass, load_put, math, np, nut, pieces, pinned, plate, plumb, plus,  # noqa: F401
                   put, rbox, revolve, ring, rounded, tube)

MID = .165                              # the middle of the head plate over the end pin, metres at scale 1 (``_kit.ears``)
HANG = .30                              # the pin of what hangs, along the stick
HEAD = .13                              # the plate's place along the stick


def mid(s) -> float:
    return round(MID * s, 4)


# --------------------------------------------------------------------------------------------- heads
def d_plain(v):
    b, (s,) = Bench(v), v.sizes
    ears(b, s, HEAD * s)
    if v.close:
        b.add(*(nut(((HEAD + .027) * s, y * s, MID * s + z * s), .022 * s) for y in (-.18, -.06, .06, .18) for z in (-.20, .20)))
    b.boxes.append(((.25 * s, .5 * s, .6 * s), (.05 * s, 0, MID * s)))
    return b.done()


def d_turnhead(v):
    """The head plate with a ring under it."""
    b, (s, r, x) = Bench(v), v.sizes
    ears(b, s, HEAD * s)
    ring(b, (HEAD + .02) * s, MID * s, r, x - (HEAD + .02) * s)
    if v.near:
        b.add(tube("TURN MOTOR", "castiron", [((HEAD + .04) * s, r * .75, MID * s + r * .85), (.055 * s, r * .75, MID * s + r * .85)], .05 * s, v.pick(16, 10, 5)))
    b.boxes.append(((.35 * s, .5 * s, .6 * s), (.1 * s, 0, MID * s)))
    return b.done()


def d_hanghead(v):
    """The head plate with two ears for what hangs from it, their pin at ``x``."""
    b, (s, x) = Bench(v), v.sizes
    ears(b, s, HEAD * s)
    o = rounded([((HEAD + .02) * s, (MID - .16) * s), (x + .02 * s, (MID - .07) * s), (x + .07 * s, MID * s), (x + .02 * s, (MID + .07) * s), ((HEAD + .02) * s, (MID + .16) * s)], [0, .05 * s, .06 * s, .05 * s, 0], v.pick(5, 3, 1))
    b.add(*(plate("HANG EAR", "black", o, SIDE, *sorted((q * .115 * s, q * .145 * s)), .003 if v.close else 0) for q in BOTH), pinned(v, "TOOL PIN", (x, 0, MID * s), .175 * s, .045 * s))
    b.boxes.append(((.35 * s, .5 * s, .6 * s), (.1 * s, 0, MID * s)))
    return b.done()


def d_link(v):
    """The cross that a hanging tool swings on; 0 = the head plate's pin, it hangs down to -z."""
    b, (s, drop) = Bench(v), v.sizes
    b.add(tube("HANG BOSS", "castiron", [(0, -.105 * s, 0), (0, .105 * s, 0)], .075 * s, v.pick(22, 12, 6)))
    b.add(*(plate("HANG LINK", "castiron", rounded([(-.07 * s, 0), (-.06 * s, -drop - .05 * s), (.06 * s, -drop - .05 * s), (.07 * s, 0)], .04 * s, v.pick(5, 3, 1)), SIDE, *sorted((q * .07 * s, q * .10 * s)), 0) for q in BOTH), tube("HANG PIN", "steel", [(-.13 * s, 0, -drop), (.13 * s, 0, -drop)], .035 * s, v.pick(16, 10, 5)), rbox("HANG CROSS", "castiron", (.11 * s, .13 * s, .12 * s), (0, 0, -drop), .015, 2))
    return b.done()


def oil(base) -> tuple:
    """Where a tool's oil comes from: (node, metres behind the tool's pin and over it at scale 1). The stick; under something that tilts and turns: its lower
    side (task 0908a)."""
    return ("stick", .62, -.04) if base == "bucket" else (base, OIL, .21)


def feed(v, base, at) -> list:
    """The two hoses from the stick to a tool that needs oil, outside the link; their feet stand on the head plate (``d_plugs``)."""
    s = dig_scale(v)
    y = .33 * s
    on, back, up = oil(base)
    return [hose(f"tool_hose_{k + 1}", "Hose to the tool", on, (on, plus(at, -back * s, q * y, up * s)), (1, 0, 0), (base, plus(at, (HEAD + .02) * s, q * y, mid(s))), (0, 0, 1), .016 * max(s, .6), 1.04) for k, q in enumerate(BOTH)]


def d_plugs(v):
    """Where those hoses end: a pipe along the head plate's edge with a union each side; 0 = the head plate's middle."""
    b, (s,) = Bench(v), v.sizes
    r = .016 * max(s, .6)
    b.add(tube("OIL PIPE", "steel", [(0, -.33 * s, 0), (0, .33 * s, 0)], r * .9, v.pick(12, 8, 4)), *(rbox("HOSE UNION", "castiron", (3.2 * r, 3.2 * r, 3.4 * r), (0, q * .33 * s, -1.3 * r), .004, 1) for q in BOTH))
    return b.done()


def d_clips(v):
    """What holds them at the stick, 0 = its middle there."""
    b, (s,) = Bench(v), v.sizes
    r = .016 * max(s, .6)
    b.add(*(rbox("HOSE BRACKET", "black", (.05 * s, .20 * s, .02 * s), (-.035 * s, q * .25 * s, 0), .003, 1) for q in BOTH), *(rbox("HOSE CLIP", "castiron", (.07 * s, 3.4 * r, 3.4 * r), (-.030 * s, q * .33 * s, 0), .004, 1) for q in BOTH))
    return b.done()


def fed(rig):
    """A rig with those hoses."""
    def made(v, base, at):
        R, s, (on, back, up) = rig(v, base, at), dig_scale(v), oil(base)
        return Rig(R.moves, list(R.nodes.values()), [*R.puts, put("digger_tools", "plugs", (s,), base, plus(at, (HEAD + .02) * s, 0, mid(s))), *([put("digger_tools", "clips", (s,), on, plus(at, -back * s, 0, up * s))] if on == "stick" else [])], R.rams, [*R.lines, *feed(v, base, at)])
    return made


# --------------------------------------------------------------------------------------------- hammer
def d_hammer(v):
    """0 = the head plate's front, x on along the stick: the box, the front head, the chisel."""
    b, (s, L, r, wear) = Bench(v), v.sizes
    W, H, B = .36 * s, .44 * s, L * .60
    o = rounded([(-W / 2, -H / 2), (W / 2, -H / 2), (W / 2, H / 2), (-W / 2, H / 2)], .07 * s, v.pick(5, 3, 1))
    b.add(plate("HAMMER HOUSING", "body", o, FRONT, .0, B, .010 * s if v.near else 0))
    if v.near:
        for q in BOTH:                                                # openings with the bolts behind, wear plates, the hoses' ports
            b.add(plate("HAMMER WINDOW", "dark", rounded([(B * .18, -.09 * s), (B * .52, -.09 * s), (B * .52, .09 * s), (B * .18, .09 * s)], .03 * s, 4), SIDE, *sorted((q * (W / 2 - .01), q * (W / 2 + .001))), 0))
            b.add(*(tube("HAMMER BOLT", "steel", [(B * .18, q * (W / 2 - .002), z), (B * .52, q * (W / 2 - .002), z)], .014 * s, 8) for z in (-.045 * s, .045 * s)))
            b.add(rbox("WEAR PLATE", "castiron", (B * .30, .014 * s, H * .7), (B * .82, q * (W / 2 + .004 * s), 0), .006, 1), rbox("HAMMER PORT", "castiron", (.09 * s, .05 * s, .09 * s), (B * .08, q * (W / 2 + .02 * s), .10 * s), .008, 1))
        b.add(*(rbox("WEAR PLATE", "castiron", (B * .30, W * .6, .014 * s), (B * .82, 0, q * (H / 2 + .004 * s)), .006, 1) for q in BOTH))
    n = v.pick(32, 18, 8)
    b.add(revolve("HAMMER NOSE", "castiron", [(0, B - .02 * s), (.19 * s, B - .02 * s), (.18 * s, B + .06 * s), (.12 * s, B + .12 * s), (r * 1.35, B + .13 * s), (r * 1.3, B + .14 * s), (0, B + .14 * s)], n, "x", 35))
    e = L - (.10 * s if wear == "worn" else 0)
    b.add(revolve("CHISEL", "steel", [(0, B + .10 * s), (r, B + .10 * s), (r, e - .24 * s), (r * (.25 if wear != "worn" else .55), e - .01), (r * (.15 if wear != "worn" else .4), e), (0, e)], n, "x", 35))
    b.boxes += [((B, W, H), (B / 2, 0, 0)), ((L - B, 2 * r, 2 * r), ((L + B) / 2, 0, 0))]
    return b.done()


def r_hammer(v, base, at):
    s = dig_scale(v)
    return Rig([], [], [put("digger_tools", "plain", (s,), base, at), put("digger_tools", "hammer", (s, 2.05 * s, .068 * s, v.wear), base, plus(at, (HEAD + .027) * s, 0, mid(s)))])


# --------------------------------------------------------------------------------------------- compactor
def d_compactor(v):
    """0 = the head plate's front: the upper frame, four rubber blocks, the vibrating body, the sole."""
    b, (s, W, L) = Bench(v), v.sizes
    x1, x2 = .10 * s, .34 * s
    b.add(rbox("COMPACTOR FRAME", "body", (.05 * s, W * .80, L * .80), (.03 * s, 0, 0), .012, 2), *(plate("COMPACTOR SIDE", "body", rounded([(.03 * s, -L * .38), (x2 - .06 * s, -L * .32), (x2 - .06 * s, L * .32), (.03 * s, L * .38)], .05 * s, v.pick(5, 3, 1)), SIDE, *sorted((q * W * .38, q * (W * .38 + .025 * s))), .003 if v.close else 0) for q in BOTH))
    for q in BOTH:
        for z in (-L * .24, L * .24):
            b.add(tube("RUBBER BLOCK", "rubber", [((x1 + x2) / 2 + .01 * s, q * W * .38, z), ((x1 + x2) / 2 + .01 * s, q * W * .25, z)], .065 * s, v.pick(24, 14, 6)))
    b.add(rbox("VIBRATOR", "body", (.20 * s, W * .50, .24 * s), (x2 - .06 * s, 0, 0), .03 * s, 3), *(rbox("VIBRATOR WING", "body", (.16 * s, .03 * s, L * .62), (x2 - .06 * s, q * W * .245, 0), .006, 1) for q in BOTH), tube("VIBRATOR MOTOR", "castiron", [(x2 - .06 * s, W * .24, 0), (x2 - .06 * s, W * .36, 0)], .07 * s, v.pick(24, 14, 6)))
    t = .030 * s
    o = [(x2 + .02 * s, -L * .36), (x2 + .02 * s + t, -L * .36), (x2 + .02 * s + t, L * .36), (x2 + .02 * s, L * .36)]
    b.add(plate("COMPACTOR SOLE", "castiron", o, SIDE, -W / 2, W / 2, .004 if v.near else 0))
    for q in BOTH:                                                    # its two ends bent up
        b.add(plate("COMPACTOR SOLE", "castiron", [(x2 + .02 * s, q * L * .355), (x2 + .02 * s + t, q * L * .355), (x2 - .09 * s + t, q * L / 2), (x2 - .09 * s, q * L / 2)], SIDE, -W / 2, W / 2, .003 if v.near else 0))
    if v.near:
        b.add(*(plate("SOLE RIB", "body", [(x2 + .02 * s, -L * .33), (x2 + .02 * s, L * .33), (x2 - .05 * s, .13 * s), (x2 - .05 * s, -.13 * s)], SIDE, y - .010 * s, y + .010 * s, 0) for y in (-W * .30, W * .30)))
    b.boxes.append(((x2, W * .9, L * .8), (x2 / 2, 0, 0)))
    return b.done()


def r_compactor(v, base, at):
    s = dig_scale(v)
    return Rig([], [], [put("digger_tools", "plain", (s,), base, at), put("digger_tools", "compactor", (s, (v.wide or round(.70 * s, 2)), 1.05 * s), base, plus(at, (HEAD + .027) * s, 0, mid(s)))])


# --------------------------------------------------------------------------------------------- shears
def d_shearbody(v):
    """0 = the ring's front: the body and the jaw that stands still, below (-z)."""
    b, (s, wear) = Bench(v), v.sizes
    o = rounded([(0, -.24 * s), (.55 * s, -.30 * s), (.80 * s, -.24 * s), (1.50 * s, -.30 * s), (1.62 * s, -.20 * s), (1.58 * s, -.08 * s), (1.10 * s, -.08 * s), (.86 * s, -.02 * s), (.80 * s, .14 * s), (.55 * s, .20 * s), (.0, .24 * s)], [.05 * s, .1 * s, .08 * s, .05 * s, .04 * s, .02 * s, .1 * s, .1 * s, .08 * s, .1 * s, .05 * s], v.pick(6, 3, 1))
    b.add(*(plate("SHEAR BODY", "body", o, SIDE, *sorted((q * .070 * s, q * .115 * s)), .004 if v.near else 0) for q in BOTH), plate("SHEAR BODY", "body", [(0, -.23 * s), (.50 * s, -.27 * s), (.50 * s, -.18 * s), (0, -.10 * s)], SIDE, -.08 * s, .08 * s, 0), rbox("SHEAR FOOT", "body", (.04 * s, .34 * s, .56 * s), (.02 * s, 0, 0), .010, 1))
    b.add(tube("SHEAR PIN", "castiron", [(.72 * s, -.16 * s, .02 * s), (.72 * s, .16 * s, .02 * s)], .085 * s, v.pick(28, 16, 7)))
    if v.near:
        for q in BOTH:
            b.add(*(rbox("SHEAR BLADE", bright(wear), (.30 * s, .022 * s, .055 * s), (x * s, q * .078 * s, -.095 * s), .003, 1) for x in (1.02, 1.33)))
            b.add(*(nut((x * s, q * .115 * s - (.012 * s if q < 0 else 0), -.11 * s), .016 * s, "y") for x in (.95, 1.09, 1.26, 1.40)))
            b.add(*(nut((.72 * s + .125 * s * math.cos(a), q * .115 * s - (.010 * s if q < 0 else 0), .02 * s + .125 * s * math.sin(a)), .013 * s, "y") for a in np.radians(range(0, 360, 60))))
    b.boxes.append(((1.6 * s, .26 * s, .3 * s), (.8 * s, 0, -.12 * s)))
    return b.done()


def bright(wear):
    return "castiron" if wear == "new" else "steel"


def d_shearjaw(v):
    """The jaw that moves, 0 = its pin, drawn closed."""
    b, (s, wear) = Bench(v), v.sizes
    b.add(*(plate("JAW EAR", "body", rounded([(-.27 * s, .16 * s), (-.15 * s, .10 * s), (.0, -.10 * s), (.12 * s, .10 * s), (.10 * s, .28 * s), (-.10 * s, .30 * s), (-.22 * s, .28 * s)], .04 * s, v.pick(5, 3, 1)), SIDE, *sorted((q * .034 * s, q * .062 * s)), 0) for q in BOTH))
    o = rounded([(-.06 * s, .02 * s), (-.06 * s, -.02 * s), (-.05 * s, -.09 * s), (.12 * s, -.10 * s), (.34 * s, -.115 * s), (.80 * s, -.13 * s), (.94 * s, -.26 * s), (.98 * s, -.05 * s), (.70 * s, .14 * s), (.30 * s, .26 * s), (.06 * s, .27 * s)], [.02 * s, .02 * s, .03 * s, .03 * s, .02, .02, .01, .05 * s, .1 * s, .1 * s, .08 * s], v.pick(6, 3, 1))
    b.add(plate("SHEAR JAW", "body", o, SIDE, -.062 * s, .062 * s, .006 * s if v.near else 0))
    if v.near:
        b.add(*(rbox("SHEAR BLADE", bright(wear), (.28 * s, .012 * s, .055 * s), (x * s, q * .060 * s, -.085 * s), .003, 1) for x in (.30, .60) for q in BOTH), plate("JAW TIP", bright(wear), [(.80 * s, -.135 * s), (.94 * s, -.265 * s), (.985 * s, -.05 * s), (.90 * s, -.02 * s)], SIDE, -.066 * s, .066 * s, 0))
    b.boxes.append(((1.2 * s, .13 * s, .3 * s), (.3 * s, 0, .08 * s)))
    return b.done()


def r_shears(v, base, at):
    s = dig_scale(v)
    x = round((HEAD + .02 + .17) * s, 3)
    C = plus(at, x, 0, mid(s))
    P = plus(C, .72 * s, 0, .02 * s)
    N = [Node("tool_ring", "Shears, turning", base, C, "x", lambda p, _a: p["turn"]), Node("jaw", "Shears' jaw", "tool_ring", P, "y", lambda p, _a: p["open"])]
    Q = [put("digger_tools", "turnhead", (s, .24 * s, x), base, at), put("digger_tools", "shearbody", (s, v.wear), "tool_ring", C), put("digger_tools", "shearjaw", (s, v.wear), "jaw", P)]
    rams = [Ram("shear", "Shears' cylinder", ("tool_ring", plus(C, .09 * s, 0, -.03 * s)), ("jaw", plus(P, -.19 * s, 0, .21 * s)), .042 * s)]
    return Rig([Move("turn", "Tool turned", -180.0, 180.0), Move("open", "Tool opened", 0.0, 55.0, "°", 1.0, 25.0)], N, Q, rams)


# --------------------------------------------------------------------------------------------- sorting and timber grab: rigid, turning, two jaws
def d_grabbody(v):
    b, (s, y) = Bench(v), v.sizes
    w = .30 * s
    b.add(rbox("GRAB BODY", "body", (.05 * s, 2 * w, 2 * y + .20 * s), (.025 * s, 0, 0), .010, 1))
    for q in BOTH:
        b.add(plate("GRAB CHEEK", "body", rounded([(.03 * s, -y - .10 * s), (.20 * s, -y - .09 * s), (.27 * s, -y), (.20 * s, y * .2), (.27 * s, y), (.20 * s, y + .09 * s), (.03 * s, y + .10 * s)], .05 * s, v.pick(5, 3, 1)), SIDE, *sorted((q * w, q * (w + .03 * s))), .003 if v.close else 0))
        b.add(tube("GRAB PIN", "castiron", [(.20 * s, -w - .06 * s, q * y), (.20 * s, w + .06 * s, q * y)], .042 * s, v.pick(18, 10, 5)))
    b.boxes.append(((.25 * s, .66 * s, 2 * y), (.12 * s, 0, 0)))
    return b.done()


def d_shelljaw(v):
    """A sorting grab's upper jaw (+z), 0 = its pin, closed: a bent shell with slots, a flat edge."""
    b, (s, y, W, wear) = Bench(v), v.sizes
    P = [(-.02 * s, .05 * s), (.10 * s, .20 * s), (.36 * s, .24 * s), (.62 * s, .12 * s), (.80 * s, -.10 * s), (.86 * s, -y)]
    t = .018 * s
    if v.near:
        from .buckets import offset
        for lo, hi in ((0, 2), (3, 5)):
            Q = np.array(P[lo:hi + 1])
            b.add(plate("GRAB SHELL", "body", np.concatenate([Q, offset(Q, t)[::-1]]), SIDE, -W / 2 + .003, W / 2 - .003, 0))
        Q = np.array(P[2:4])
        n = v.pick(9, 7, 0)
        b.add(*(plate("GRAB SHELL", "body", np.concatenate([Q, offset(Q, t)[::-1]]), SIDE, c - W / n * .28, c + W / n * .28, 0) for c in (np.arange(n) + .5) / n * W - W / 2))
    else:
        from .buckets import offset
        Q = np.array(P)
        b.add(plate("GRAB SHELL", "body", np.concatenate([Q, offset(Q, t)[::-1]]), SIDE, -W / 2, W / 2, 0))
    o = [P[0], *P[1:], (P[-1][0] - .10 * s, -y + .004), (.62 * s, -.02 * s), (.34 * s, .08 * s), (.10 * s, .02 * s), (.05 * s, -.06 * s), (-.05 * s, -.04 * s)]
    b.add(*(plate("GRAB JAW", "body", o, SIDE, *sorted((q * (W / 2 - .025 * s), q * W / 2)), 0) for q in BOTH), *(plate("GRAB ARM", "body", rounded([(-.07 * s, -.05 * s), (.05 * s, -.07 * s), (.40 * s, .10 * s), (.36 * s, .25 * s), (-.02 * s, .16 * s)], .05 * s, v.pick(5, 3, 1)), SIDE, *sorted((q * .24 * s, q * .28 * s)), 0) for q in BOTH))
    b.add(tube("GRAB RAM PIN", "castiron", [(.26 * s, -.27 * s, .06 * s), (.26 * s, .27 * s, .06 * s)], .022 * s, v.pick(12, 8, 4)))
    b.add(plate("GRAB EDGE", bright(wear), [(P[-1][0] - .035 * s, -y + .22 * s), (P[-1][0] + .008 * s, -y + .22 * s), (P[-1][0] + .008 * s, -y + .003), (P[-1][0] - .012 * s, -y + .003)], SIDE, -W / 2 - .006 * s, W / 2 + .006 * s, 0))
    b.boxes.append(((.8 * s, W, .2 * s), (.42 * s, 0, .12 * s)))
    return b.done()


def d_timberjaw(v):
    """A timber grab's upper jaw: two bent arms with a tip."""
    b, (s, y, W, wear) = Bench(v), v.sizes
    a = np.radians(np.linspace(118, -38, v.pick(22, 11, 6)))
    C = np.array([.46 * s, -.10 * s])
    R = .46 * s
    P = np.array([(-.0, .0), *[C + R * np.array([math.cos(q), math.sin(q)]) for q in a]])
    from .buckets import offset
    h = np.interp(np.linspace(0, 1, len(P)), [0, .4, .8, 1], [.08 * s, .10 * s, .07 * s, .012 * s])
    out, inn = offset(P, 1), offset(P, 0)
    N = out - inn
    o = np.concatenate([P + N * h[:, None] * .5, (P - N * h[:, None] * .5)[::-1]])
    for q in (BOTH if W > .2 * s else (0,)):
        b.add(plate("GRAB ARM", "body", o, SIDE, q * W / 2 - .045 * s, q * W / 2 + .045 * s, .006 * s if v.near else 0))
    b.add(tube("GRAB BAR", "body", [(P[len(P) // 2][0], -W / 2, P[len(P) // 2][1]), (P[len(P) // 2][0], W / 2, P[len(P) // 2][1])], .035 * s, v.pick(12, 8, 4)), tube("GRAB BOSS", "body", [(0, -W / 2 - .05 * s, 0), (0, W / 2 + .05 * s, 0)], .075 * s, v.pick(18, 10, 5)))
    b.add(tube("GRAB RAM PIN", "castiron", [(.26 * s, -.125 * s, .06 * s), (.26 * s, .125 * s, .06 * s)], .022 * s, v.pick(12, 8, 4)),
          *(plate("GRAB EAR", "body", rounded([(-.04 * s, .0), (.02 * s, -.05 * s), (.30 * s, .01 * s), (.31 * s, .10 * s), (.20 * s, .29 * s), (.10 * s, .16 * s)], .03 * s, v.pick(4, 2, 1)), SIDE, *sorted((q * .105 * s, q * .127 * s)), 0) for q in BOTH))
    b.boxes.append(((.9 * s, W, .15 * s), (.46 * s, 0, .3 * s)))
    return b.done()


UPSIDE = (1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, -1.0)              # half round about x: the lower jaw is the upper one's shape


def jaws(kind):
    def rig(v, base, at):
        s = dig_scale(v)
        x = round((HEAD + .02 + .17) * s, 3)
        C = plus(at, x, 0, mid(s))
        y = .22 * s
        W = round({"shelljaw": 1.0, "timberjaw": .34}[kind] * s, 3)
        N = [Node("tool_ring", "Grab, turning", base, C, "x", lambda p, _a: p["turn"])]
        Q = [put("digger_tools", "turnhead", (s, .24 * s, x), base, at), put("digger_tools", "grabbody", (s, y), "tool_ring", C)]
        for q, name in ((1, "upper"), (-1, "lower")):
            P = plus(C, .20 * s, 0, q * y)
            N.append(Node(f"jaw_{name}", f"Grab's {name} jaw", "tool_ring", P, "y", lambda p, _a, q=q: q * p["open"]))
            p = put("digger_tools", kind, (s, y, W, v.wear), f"jaw_{name}", P)
            Q.append(p if q > 0 else Put(p.shape, p.v, p.on, p.at, p.kind, (1, 1), UPSIDE))
        rams = [Ram(f"grab_{name}", f"Grab's cylinder, {name}", ("jaw_upper", plus(C, .46 * s, q * .07 * s, y + .06 * s)), ("jaw_lower", plus(C, .46 * s, q * .07 * s, -y - .06 * s)), .032 * s) for q, name in ((1, "left"), (-1, "right"))]
        return Rig([Move("turn", "Tool turned", -180.0, 180.0), Move("open", "Tool opened", 0.0, 50.0, "°", 1.0, 25.0)], N, Q, rams)
    return rig


# --------------------------------------------------------------------------------------------- what hangs
def hanger(v, base, at, drop):
    """The node that hangs straight down from the head plate with its cross, and a second one that turns about the plumb line."""
    s = dig_scale(v)
    x = round(HANG * s, 3)
    H = plus(at, x, 0, mid(s))
    N = [*([level("tool_hang", "Tool, hanging", base, H, 185)] if base == "bucket" else plumb("tool_hang", "Tool, hanging", base, H)), Node("tool_ring", "Tool, turning", "tool_hang", plus(H, 0, 0, -drop), "z", lambda p, _a: p["turn"])]
    return s, H, N, [put("digger_tools", "hanghead", (s, x), base, at), put("digger_tools", "link", (s, .20 * s), "tool_hang", H)]


def round_it(H, s, r, low, high=.45) -> list:
    """Points round what hangs from ``H``: none of them may get into the machine's tracks or frame."""
    return [("tool_hang", plus(H, c * r * s, w * r * s, -q * s)) for q in np.linspace(high, low, 5) for c, w in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (.7, -.7), (-.7, .7), (-.7, -.7))]


def d_rotator(v):
    """The motor that turns what hangs; 0 = its underside."""
    b, (s, h) = Bench(v), v.sizes
    b.add(revolve("ROTATOR", "castiron", [(0, 0), (.13 * s, 0), (.13 * s, h * .30), (.10 * s, h * .34), (.10 * s, h * .80), (.06 * s, h * .86), (.06 * s, h), (0, h)], v.pick(32, 18, 7), "z"))
    if v.near:
        b.add(*(rbox("ROTATOR PORT", "steel", (.04 * s, .04 * s, .04 * s), (.105 * s * math.cos(a), .105 * s * math.sin(a), h * .55), .004, 1) for a in np.radians((20, 65, 200, 245))))
    return b.done()


def d_auger(v):
    """0 = the gearbox's top; the motor, then the auger with its flight and the pilot point."""
    b, (s, r, L) = Bench(v), v.sizes
    n = v.pick(28, 16, 7)
    b.add(revolve("AUGER DRIVE", "body", [(0, 0), (.10 * s, 0), (.12 * s, -.03 * s), (.12 * s, -.30 * s), (.15 * s, -.34 * s), (.15 * s, -.46 * s), (.07 * s, -.50 * s), (0, -.50 * s)][::-1], n, "z"))
    return b.done()


def d_flight(v):
    b, (s, r, L) = Bench(v), v.sizes
    return spiral(b, s, r, max(.030 * s, .16 * r), -.50 * s, -.50 * s - L, v.pick(28, 16, 7))


def spiral(b, s, r, c, z0, z1, n):
    v = b.v
    b.add(tube("AUGER SHAFT", "castiron", [(0, 0, z0 + .06 * s), (0, 0, z1 + .06 * s)], c, n), revolve("AUGER POINT", "steel", [(0, z1 - .10 * s), (c * .8, z1 + .02 * s), (c, z1 + .08 * s), (0, z1 + .08 * s)], n, "z"))
    pitch = 1.1 * r
    top, low = z0 - .10 * s, z1 + .05 * s
    k = max(8, int((top - low) / pitch * v.pick(36, 20, 7)))
    a = np.linspace(0, 2 * math.pi * (top - low) / pitch, k)
    z = np.linspace(low, top, k)
    t = max(.008 * s, .006)
    V = np.concatenate([np.stack([q * np.cos(a), q * np.sin(a), z + e], 1) for q, e in ((c * .7, -t / 2), (r, -t / 2), (r, t / 2), (c * .7, t / 2))])
    i = np.arange(k - 1)
    F = []
    for e in range(4):
        p, q = e * k, ((e + 1) % 4) * k
        F += [np.stack([p + i, q + i, q + i + 1], 1), np.stack([p + i, q + i + 1, p + i + 1], 1)]
    F += [np.array([[0, 2 * k, k], [0, 3 * k, 2 * k]]), np.array([[k - 1, 2 * k - 1, 3 * k - 1], [k - 1, 3 * k - 1, 4 * k - 1]])]
    T = np.concatenate(F)
    if np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() < 0:
        T = T[:, ::-1]
    from ..kit import part
    b.add(part("AUGER FLIGHT", "steel", V, T, 40))
    if v.near:                                                        # the teeth on its lower edge
        b.add(*(rbox("AUGER TOOTH", "castiron", (.05 * s, .03 * s, .09 * s), (q * x, 0, low - .02 * s), .004, 1) for q in BOTH for x in np.linspace(c * 1.6, r * .92, max(1, int(r / (.08 * s))))), rbox("AUGER BAR", "steel", (r * .95 - c * .5, .05 * s, .03 * s), (-(r * .95 + c * .5) / 2, 0, low + .02 * s), .004, 1))
    b.boxes.append(((1.6 * r, 1.6 * r, L_ := z0 - z1), (0, 0, z1 + L_ / 2)))
    return b.done()


def r_auger(v, base, at):
    s, at, N, Q = hanger(v, base, at, .20 * dig_scale(v))
    r = round((v.wide if v.wide is not None else .5 * s) / 2, 3)
    L = round(1.5 * s, 2)
    P = plus(at, 0, 0, -.26 * s)
    N[-1] = Node("tool_ring", "Auger, turning", "tool_hang", P, "z", lambda p, _a: p["turn"])
    return Rig([Move("turn", "Tool turned", -180.0, 180.0)], N, [*Q, put("digger_tools", "auger_drive", (s, r, L), "tool_hang", P), put("digger_tools", "auger", (s, r, L), "tool_ring", P)], feels=round_it(at, s, r / s, 1.75))


def d_magnet(v):
    """A round lifting magnet on three chains, 0 = where the chains meet."""
    b, (s, R, h) = Bench(v), v.sizes
    n = v.pick(48, 26, 10)
    t = .16 * s
    b.add(revolve("MAGNET", "castiron", [(0, -h - t), (R * .42, -h - t), (R * .42, -h - t + .015 * s), (R * .52, -h - t + .015 * s), (R * .52, -h - t), (R, -h - t), (R, -h - .05 * s), (R * .92, -h - .01 * s), (R * .5, -h), (0, -h)], n, "z", 30))
    if v.near:
        b.add(*(plate("MAGNET RIB", "castiron", [(R * .25, -h - .01 * s), (R * .95, -h - .045 * s), (R * .85, -h + .02 * s), (R * .3, -h + .045 * s)], SIDE, -.012 * s, .012 * s, 0).moved(turned(a)) for a in np.radians(range(0, 360, 45))))
        b.add(rbox("CABLE BOX", "castiron", (.14 * s, .12 * s, .10 * s), (R * .35, R * .30, -h + .06 * s), .008, 1), tube("MAGNET CABLE", "black", [(R * .35, R * .30, -h + .10 * s), (R * .30, R * .30, -h * .6), (.10 * s, .10 * s, -h * .2), (.05 * s, .05 * s, .02 * s)], .014 * s, 8, spline=5))
    for a in np.radians((90, 210, 330)):
        e = np.array([R * .72 * math.cos(a), R * .72 * math.sin(a), -h + .05 * s])
        if v.near:
            m = v.pick(13, 7, 0)
            for i in range(m):
                p, q = e * (i / m), e * ((i + 1.22) / m) if i < m - 1 else e
                u = (q - p) / np.linalg.norm(q - p)
                w = np.cross(u, [0, 0, 1.0]) if i % 2 else np.cross(u, np.cross(u, [0, 0, 1.0]))
                w = w / np.linalg.norm(w) * .022 * s
                b.add(tube("CHAIN LINK", "steel", [p + w * .6, p * .8 + q * .2 + w, p * .2 + q * .8 + w, q + w * .6, q - w * .6, p * .2 + q * .8 - w, p * .8 + q * .2 - w, p - w * .6], .008 * s, v.pick(6, 4, 3), closed=True))
        else:
            b.add(tube("CHAIN LINK", "steel", [(0, 0, 0), tuple(e)], .012 * s, 3))
        b.add(rbox("CHAIN LUG", "castiron", (.05 * s, .05 * s, .09 * s), (e[0], e[1], e[2] - .02 * s), .005, 1))
    b.boxes.append(((1.8 * R, 1.8 * R, t), (0, 0, -h - t / 2)))
    return b.done()


def turned(a):
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def r_magnet(v, base, at):
    d = dig_scale(v)
    s, at, N, Q = hanger(v, base, at, .28 * d)
    P = plus(at, 0, 0, -.28 * s)
    return Rig([Move("turn", "Tool turned", -180.0, 180.0)], N, [*Q, put("digger_tools", "magnet", (s, .58 * s, .62 * s), "tool_ring", P)], feels=round_it(at, s, .58, 1.06, .85))


# ---- grabs that hang: a clamshell with two shells, an orange peel with five
def d_clambody(v):
    """The middle of a hanging grab, 0 = its top: a post with the cylinders' feet, the lower pins at ``h`` below."""
    b, (s, h, y, n_) = Bench(v), v.sizes
    n = v.pick(24, 14, 7)
    b.add(revolve("GRAB POST", "body", [(0, -h - .05 * s), (.10 * s, -h - .05 * s), (.13 * s, -h + .06 * s), (.09 * s, -h + .14 * s), (.09 * s, -.10 * s), (.15 * s, -.05 * s), (.15 * s, 0), (0, 0)], n, "z"))
    for k in range(int(n_)):
        a = 2 * math.pi * k / n_
        R = turned(a)
        b.add(*(plate("PEEL LUG", "body", rounded([(.05 * s, -h - .06 * s), (y + .05 * s, -h - .05 * s), (y + .05 * s, -h + .05 * s), (.05 * s, -h + .10 * s)], .035 * s, v.pick(4, 2, 1)), SIDE, *sorted((e * .045 * s, e * .062 * s)), 0).moved(R) for e in BOTH), *(plate("PEEL LUG", "body", rounded([(.05 * s, -.14 * s), (.19 * s, -.13 * s), (.19 * s, -.05 * s), (.05 * s, -.03 * s)], .03 * s, v.pick(4, 2, 1)), SIDE, *sorted((e * .045 * s, e * .060 * s)), 0).moved(R) for e in BOTH))
        b.add(tube("PEEL PIN", "castiron", [(y, -.075 * s, -h), (y, .075 * s, -h)], .026 * s, v.pick(12, 8, 4)).moved(R), tube("PEEL PIN", "castiron", [(.155 * s, -.07 * s, -.09 * s), (.155 * s, .07 * s, -.09 * s)], .02 * s, v.pick(12, 8, 4)).moved(R))
    b.boxes.append(((.25 * s, .25 * s, h), (0, 0, -h / 2)))
    return b.done()


def d_clamshell(v):
    """One shell, on the +x side, 0 = its pin, closed: its edge under the middle."""
    b, (s, y, W, wear) = Bench(v), v.sizes
    from .buckets import offset
    P = [(.04 * s, -.02 * s), (.42 * s, -.06 * s), (.60 * s, -.22 * s), (.52 * s, -.50 * s), (.26 * s, -.74 * s), (-y, -.86 * s)]
    Q = np.array(P)
    b.add(plate("CLAMSHELL", "body", np.concatenate([Q[1:], offset(Q[1:], .018 * s)[::-1]]), SIDE, -W / 2 + .003, W / 2 - .003, 0), *(plate("CLAMSHELL CHEEK", "body", [(-y, -.30 * s), *P], SIDE, *sorted((q * (W / 2 - .018 * s), q * W / 2)), 0) for q in BOTH))
    b.add(*(plate("PEEL LUG", "body", rounded([(-.05 * s, -.05 * s), (-.04 * s, .05 * s), (.15 * s, .15 * s), (.25 * s, .14 * s), (.44 * s, .02 * s), (.46 * s, -.08 * s), (.12 * s, -.12 * s)], .03 * s, v.pick(4, 2, 1)), SIDE, *sorted((q * .036 * s, q * .056 * s)), 0) for q in BOTH), rbox("CLAMSHELL BEAM", "body", (.12 * s, W - .01, .07 * s), (.40 * s, 0, -.08 * s), .010, 1))
    b.add(plate("GRAB EDGE", bright(wear), [(-y + .002, -.88 * s), (-y + .002, -.85 * s), (-y + .20 * s, -.76 * s), (-y + .20 * s, -.80 * s)], SIDE, -W / 2 - .008 * s, W / 2 + .008 * s, 0))
    b.boxes.append(((.6 * s, W, .5 * s), (.22 * s, 0, -.38 * s)))
    return b.done()


def d_peel(v):
    """One of the leaves of an orange peel, on the +x side, 0 = its pin, closed: its tip under the middle."""
    b, (s, y, n_, wear) = Bench(v), v.sizes
    P = np.array([(.0, .0), (.32 * s, .03 * s), (.54 * s, -.12 * s), (.60 * s, -.38 * s), (.44 * s, -.66 * s), (.14 * s, -.88 * s), (-y + .02 * s, -1.0 * s)])
    k = v.pick(5, 3, 1)
    t = np.linspace(0, len(P) - 1, (len(P) - 1) * k + 1)
    from .buckets import offset
    Q = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]])
    C = []
    for u in t:
        i = min(int(u), len(P) - 2)
        u -= i
        a, c, d, e = Q[i:i + 4]
        C.append(.5 * (2 * c + (d - a) * u + (2 * a - 5 * c + 4 * d - e) * u * u + (3 * c - a - 3 * d + e) * u ** 3))
    C = np.array(C)
    N = offset(C, 1) - C
    x = (C[:, 0] + y)
    half = np.clip(x * math.tan(math.pi / n_) * .92, .012 * s, .23 * s)      # it widens with the distance from the middle
    half[: k + 1] = np.linspace(.035 * s, half[k + 1], k + 1)
    m = len(C)
    th = .020 * s
    V, F = [], []
    for e in (0, 1):
        for q in (-1, 0, 1):
            bow = (.05 * s) * (0 if q else 1) * np.clip(np.arange(m) / m * 3, 0, 1)
            V.append(np.stack([C[:, 0] + N[:, 0] * (bow + e * th), q * half, C[:, 1] + N[:, 1] * (bow + e * th)], 1))
    V = np.concatenate(V)
    i = np.arange(m - 1)
    rings = [0, 1, 2, 5, 4, 3]
    for g in range(6):
        p, q = rings[g] * m, rings[(g + 1) % 6] * m
        F += [np.stack([p + i, q + i, q + i + 1], 1), np.stack([p + i, q + i + 1, p + i + 1], 1)]
    for j, flip in ((0, 0), (m - 1, 1)):
        c = [r * m + j for r in rings]
        for tr in ((c[0], c[2], c[1]), (c[0], c[3], c[2]), (c[0], c[5], c[3]), (c[5], c[4], c[3])):
            F.append(np.array([tr[::-1] if flip else tr]))
    T = np.concatenate(F)
    if np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() < 0:
        T = T[:, ::-1]
    from ..kit import part
    b.add(part("PEEL LEAF", "body", V, T, 40))
    C2, N2 = C[k:], N[k:]
    o = np.concatenate([C2 + N2 * .075 * s, (C2 + N2 * .012 * s)[::-1]])
    C3 = np.array([C2[0] * .95 + C2[1] * .05, C2[0] * .05 + C2[1] * .95])
    b.add(plate("PEEL RIB", "body", o, SIDE, -.020 * s, .020 * s, 0), plate("PEEL RIB", "body", np.concatenate([C3 + N2[:2] * .070 * s, (C3 + N2[:2] * .014 * s)[::-1]]), SIDE, -.037 * s, .037 * s, 0), tube("PEEL BOSS", "body", [(0, -.036 * s, 0), (0, .036 * s, 0)], .05 * s, v.pick(14, 8, 4)))
    b.add(rbox("PEEL TIP", bright(wear), (.10 * s, .05 * s, .07 * s), (C[-1][0] + .04 * s, 0, C[-1][1] + .012 * s), .008, 1), *(plate("PEEL EAR", "body", rounded([(-.04 * s, -.045 * s), (-.04 * s, .05 * s), (.15 * s, .15 * s), (.25 * s, .14 * s), (.36 * s, .02 * s), (.30 * s, -.03 * s)], .03 * s, v.pick(4, 2, 1)), SIDE, *sorted((q * .036 * s, q * .056 * s)), 0) for q in BOTH))
    b.boxes.append(((.5 * s, .3 * s, .7 * s), (.3 * s, 0, -.45 * s)))
    return b.done()


def hung_grab(kind, n):
    def rig(v, base, at):
        d = dig_scale(v)
        s, at, N, Q = hanger(v, base, at, .46 * d)
        P = plus(at, 0, 0, -.46 * s)
        h, y = .62 * s, .16 * s
        Q += [put("digger_tools", "rotator", (s, .26 * s), "tool_hang", P), put("digger_tools", "clambody", (s, h, y, n), "tool_ring", P)]
        rams = []
        for k in range(n):
            a = 2 * math.pi * k / n
            c, w = math.cos(a), math.sin(a)
            A = plus(P, y * c, y * w, -h)
            spin, i = f"leaf_{k + 1}_at", f"leaf_{k + 1}"
            name = f"Grab's shell {k + 1}"
            N.append(Node(spin, name + ", its place", "tool_ring", A, "z", lambda p, _a, a=a: math.degrees(a)))
            N.append(Node(i, name, spin, A, "y", lambda p, _a: p["open"]))
            Q.append(put("digger_tools", kind, (s, y, round(1.0 * s, 3) if kind == "clamshell" else n, v.wear), i, A))
            # seen from its own place, every one is the first
            rams.append(Ram(f"leaf_{k + 1}", f"Cylinder of shell {k + 1}", (spin, plus(A, .155 * s - y, 0, h - .09 * s)), (i, plus(A, .20 * s, 0, .10 * s)), .034 * s))
        return Rig([Move("turn", "Tool turned", -180.0, 180.0), Move("open", "Tool opened", 0.0, 50.0, "°", 1.0, 0.0)], N, Q, rams, feels=round_it(at, s, .55, 1.75))
    return rig


def reach(x, r, z0=None):
    """A box round a tool that sits on the pins: ``x`` long, ``r`` to the sides."""
    def box(v):
        s = dig_scale(v)
        return (-.10 * s, -r * s, (mid(s) - r * s) if z0 is None else z0 * s), (x * s, r * s, mid(s) + r * s)
    return box


ASK = ("n", "lifts")
TURN, OPEN = Move("turn", "Tool turned", -180.0, 180.0), Move("open", "Tool opened", 0.0, 60.0)


def T(i, label, rig, box, weight=1.0, moves=(), fields=(), needs=()):
    return Tool(i, label, None, weight=weight, asks=ASK, heads=("pins",), box=box, rig=rig, digs=True, moves=moves, fields=fields, needs=needs)


MODULES = (
    pieces("digger_tools", "Digger's tools", {"plain": d_plain, "plugs": d_plugs, "clips": d_clips, "turnhead": d_turnhead, "hanghead": d_hanghead, "link": d_link, "hammer": d_hammer, "compactor": d_compactor, "shearbody": d_shearbody, "shearjaw": d_shearjaw, "grabbody": d_grabbody, "shelljaw": d_shelljaw,
                                              "timberjaw": d_timberjaw, "rotator": d_rotator, "auger": d_flight, "auger_drive": d_auger, "magnet": d_magnet, "clambody": d_clambody, "clamshell": d_clamshell, "peel": d_peel}),
    T("hammer", "Hammer", fed(r_hammer), reach(2.22, .24), 2, fields=(WEAR,)),
    T("auger", "Auger", fed(r_auger), lambda v: ((-.3 * dig_scale(v), -.3 * dig_scale(v), -.3 * dig_scale(v)), (.3 * dig_scale(v), .3 * dig_scale(v), .3 * dig_scale(v))), 1, (TURN,), (Number("wide", "Width of the hole", .15, 1.2, .05),)),
    T("compactor", "Plate compactor", fed(r_compactor), reach(.56, .5), 1, fields=(Number("wide", "Its width", .3, 1.2, .05),)),
    T("shears", "Shears", fed(r_shears), reach(1.95, .35), 1, (TURN, OPEN), (WEAR,)),
    T("magnet", "Magnet", r_magnet, lambda v: ((-.3 * dig_scale(v), -.5 * dig_scale(v), -.3 * dig_scale(v)), (.3 * dig_scale(v), .5 * dig_scale(v), .3 * dig_scale(v))), .7, (TURN,)),
    T("grab_sort", "Sorting grab", fed(jaws("shelljaw")), reach(1.40, .5), 1.5, (TURN, OPEN), (WEAR,)),
    T("grab_timber", "Timber grab", fed(jaws("timberjaw")), reach(1.45, .5), 1, (TURN, OPEN), (WEAR,)),
    T("grab_clam", "Clamshell grab", fed(hung_grab("clamshell", 2)), lambda v: ((-.3 * dig_scale(v), -.5 * dig_scale(v), -.3 * dig_scale(v)), (.3 * dig_scale(v), .5 * dig_scale(v), .3 * dig_scale(v))), 1, (TURN, OPEN), (WEAR,)),
    T("grab_peel", "Scrap grab with five leaves", fed(hung_grab("peel", 5)), lambda v: ((-.3 * dig_scale(v), -.5 * dig_scale(v), -.3 * dig_scale(v)), (.3 * dig_scale(v), .5 * dig_scale(v), .3 * dig_scale(v))), 1, (TURN, OPEN), (WEAR,)))
