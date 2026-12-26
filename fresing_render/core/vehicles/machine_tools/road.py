"""For the road and the yard (task 0891h): a broom that turns, a snow plough. Both stand on the ground and can be set at an angle."""
from __future__ import annotations

from ._kit import BOTH, Bench, Field, Move, Node, Number, Option, Ram, Rig, SIDE, Tool, hang, math, np, nut, pieces, plate, plus, put, rbox, revolve, rounded, tool_scale, tube, valve  # noqa: F401
from .buckets import offset

BIG = ("lifts", "width")


def size(v) -> tuple:
    s = tool_scale(v)
    return round(s ** .6, 3), round(v.wide if v.wide is not None else v.width + .45, 2)


def d_frame(v):
    """The frame on the carriage with the upright pin the rest swings about, at ``x``."""
    b, (s, x, S) = Bench(v), v.sizes
    hang(b, S, .92 * S, "body")
    b.add(*(rbox("SLIDE RAIL", "steel", (.03 * S, .05 * S, .42 * S), (.060 * S, q * .30 * S, .245 * S), .003, 1) for q in BOTH))
    return b.done()


def d_float(v):
    """What slides down that frame until the tool stands on the ground."""
    b, (s, x, S) = Bench(v), v.sizes
    z = .22 * S
    b.add(rbox("SLIDE PLATE", "body", (.030 * S, .84 * S, .26 * S), (.070 * S, 0, z + .08 * s), .004, 1))
    b.add(plate("SWING ARM", "body", rounded([(.06 * S, -.34 * S), (x, -.10 * s), (x + .08 * s, 0), (x, .10 * s), (.06 * S, .34 * S)], [0, .06 * s, .08 * s, .06 * s, 0], v.pick(6, 3, 1)), np.array([[1., 0, 0], [0, 1, 0], [0, 0, 1]]), z - .02 * s, z + .02 * s, 0),
          plate("SWING ARM", "body", rounded([(.06 * S, -.34 * S), (x, -.10 * s), (x + .08 * s, 0), (x, .10 * s), (.06 * S, .34 * S)], [0, .06 * s, .08 * s, .06 * s, 0], v.pick(6, 3, 1)), np.array([[1., 0, 0], [0, 1, 0], [0, 0, 1]]), z + .14 * s, z + .18 * s, 0), tube("SWING PIN", "castiron", [(x, 0, z - .06 * s), (x, 0, z + .23 * s)], .035 * s, v.pick(18, 10, 5)))
    b.add(*(rbox("RAM FOOT", "body", (.09 * S, .05 * S, .10 * s), (.075 * S, q * .39 * S, z + .08 * s), .005, 1) for q in BOTH))
    b.boxes.append(((x, .6 * S, .2 * s), (x / 2, 0, z + .08 * s)))
    return b.done()


FLOAT = Move("float", "Down to the ground", 0.0, .16, "m", .005)


def floats(base, at):
    return Node("float", "Frame that floats", base, at, "slide", lambda p, _a: p["float"], (0.0, 0.0, -1.0))


# ---- broom
def d_hood(v):
    """The broom's hood with its ends, two small wheels, the water pipe; 0 = the swing pin on the ground."""
    b, (s, W, r, cx) = Bench(v), v.sizes
    cz = r + .01
    a = np.radians(np.linspace(-5, 185, v.pick(20, 11, 6)))
    R = r + .05
    P = np.array([(cx + R * math.cos(q), cz + R * math.sin(q)) for q in a])
    b.add(plate("BROOM HOOD", "body", np.concatenate([P, offset(P, -.012)[::-1]]), SIDE, -W / 2, W / 2, 0))
    end = [*P, (cx - R, cz - .06), (cx + R * .8, cz - .06)]
    b.add(*(plate("BROOM END", "body", end, SIDE, *sorted((q * W / 2, q * (W / 2 + .012))), .002 if v.close else 0) for q in BOTH))
    b.add(tube("BROOM MOTOR", "castiron", [(cx, W / 2 + .01, cz), (cx, W / 2 + .13, cz)], .06, v.pick(20, 12, 6)), tube("BROOM BEARING", "castiron", [(cx, -W / 2 - .01, cz), (cx, -W / 2 - .05, cz)], .045, v.pick(20, 12, 6)))
    S = s ** (1 / .6)                                                 # (the machine's own scale)
    z = .22 * S
    b.add(rbox("BROOM BEAM", "body", (.10 * s, W * .72, .12 * s), (.12 * s, 0, cz + R * .55), .010, 2), rbox("SWING HEAD", "body", (.16 * s, .21 * s, .11 * s), (.05 * s, 0, z + .08 * s), .012, 2), *(plate("BROOM LINK", "body", [(.02, z + .04 * s), (.16 * s, z + .04 * s), (.17 * s, cz + R * .55), (.07 * s, cz + R * .55 + .05)], SIDE, *sorted((q * .10 * s, q * .125 * s)), 0) for q in BOTH))
    x0, x1 = .15 * s, cx - .80 * R                                    # the hood hangs on the beam
    b.add(*(rbox("HOOD ARM", "body", (x1 - x0, .06 * s, .07 * s), ((x0 + x1) / 2, y, cz + R * .55), .004, 1) for y in (-.30 * W, 0, .30 * W)))
    y, z = .24 * W, z + .08 * s                                       # what its swing cylinder pushes
    lo, hi = min(cz + R * .55, z - .030 * S) - .02 * s, max(cz + R * .55, z + .030 * S) + .02 * s
    b.add(rbox("RAM EAR", "body", (.04 * s, .07 * s, hi - lo), (.22 * s + .01 * S, y, (lo + hi) / 2), .004, 1), rbox("RAM EAR", "body", (.12 * s + .01 * S, .07 * s, .05 * s), (.17 * s + .005 * S, y, cz + R * .55), .004, 1),
          *(rbox("RAM EAR", "body", (.10 * s, .07 * s, .018 * s), (.18 * s, y, z + e * (.030 * S + .009 * s)), .003, 1) for e in BOTH))
    if v.near:
        for q in BOTH:
            y = q * W * .34
            b.add(tube("BROOM WHEEL", "rubber", [(.02, y - .03, .10), (.02, y + .03, .10)], .10, v.pick(24, 14, 6)), tube("WHEEL HUB", "galv", [(.02, y - .034, .10), (.02, y + .034, .10)], .045, 12), *(rbox("WHEEL FORK", "body", (.04, .008, .20), (.02, y + e * .042, .18), .002, 1) for e in BOTH), rbox("WHEEL POST", "body", (.05, .08, cz + R * .55 - .24), (.03, y, (cz + R * .55 + .24) / 2), .004, 1))
            b.add(rbox("WHEEL ARM", "body", (.14, .05, .05), (.08, y, cz + R * .55), .004, 1))
        b.add(tube("WATER PIPE", "black", [(cx + R + .02, -W * .46, cz + .04), (cx + R + .02, W * .46, cz + .04)], .012, 8), *(revolve("WATER NOZZLE", "yellow_hose", [(0, 0), (.012, 0), (.008, .03), (0, .03)], 10, "x").moved(t=(cx + R + .02, y, cz + .04)) for y in np.linspace(-W * .42, W * .42, max(3, round(W / .4)))))
        b.add(rbox("RUBBER FLAP", "rubber", (.008, W, .10), (cx + R + .002, 0, cz - .06), .002, 1))
    b.boxes.append(((2 * R, W, R), (cx, 0, cz + R / 2)))
    return b.done()


def d_brush(v):
    """The brush, 0 = its middle: rings of bristles, every second one another colour."""
    b, (s, W, r) = Bench(v), v.sizes
    k = v.pick(round(W / .045), round(W / .09), 1)
    n = v.pick(56, 26, 9)
    if v.near:
        b.add(tube("BRUSH SHAFT", "castiron", [(0, -W / 2, 0), (0, W / 2, 0)], .035, 16))
    if k < 2:
        b.add(revolve("BRISTLES", "orange_plate", [(0, -W / 2 + .02), (r, -W / 2 + .02), (r, W / 2 - .02), (0, W / 2 - .02)], n, "y"))
    else:
        w = (W - .05) / k
        rng = np.random.default_rng(4)
        for i in range(k):
            y = -W / 2 + .025 + i * w
            a = np.linspace(0, 2 * math.pi, n, endpoint=False) + (i % 2) * math.pi / n
            R = np.where(np.arange(n) % 2 == 0, r, r * .90) * rng.uniform(.98, 1.0, n)
            o = np.stack([R * np.cos(a), R * np.sin(a)], 1)
            b.add(plate("BRISTLES", "orange_plate" if i % 2 else "black", o, SIDE, y, y + w * .94, 0))
    return b.done()


def r_broom(v, base, at):
    s, W = size(v)
    S = tool_scale(v)
    r, cx = round(.27 * s, 3), round(.60 * s, 3)
    x = round(.42 * S, 3)
    P = plus(at, x)
    C = plus(P, cx, 0, r + .01)
    N = [floats(base, at), Node("swing", "Broom, set at an angle", "float", P, "z", lambda p, _a: p["swing"]), Node("brush", "Brush", "swing", C, "y", lambda p, _a: -p["spin"])]
    rams = [Ram("swing", "Swing cylinder", ("float", plus(at, .10 * S, .39 * S, .22 * S + .08 * s)), ("swing", plus(P, .16 * s, .24 * W, .22 * S + .08 * s)), .024 * S, (0.0, 0.0, 1.0))]
    return Rig([FLOAT, Move("swing", "Set at an angle", -25.0, 25.0), Move("spin", "Brush turned", 0.0, 360.0)], N, [put("road", "frame", (s, x, S), base, at), put("road", "float", (s, x, S), "float", at), put("road", "hood", (s, W, r, cx), "swing", P), put("road", "brush", (s, W, r), "brush", C)], rams, marks=[("swing", plus(C, a, q * W / 2, b)) for a, b in ((r, 0), (-r, 0), (0, r)) for q in BOTH])


def broom_box(v):
    s, W = size(v)
    x = .42 * tool_scale(v)
    return (0.0, -W / 2, 0.0), (x + .94 * s, W / 2, .72 * s)


# ---- plough
def blade(H, n):
    a = np.radians(np.linspace(-62, 38, n))
    R = .66 * H
    return np.array([(-R * math.cos(q) + R * .47, .10 * H + .55 * H + R * math.sin(q)) for q in a])


def d_plough(v):
    """0 = the swing pin on the ground; the blade's hollow side in front."""
    b, (s, W, H, cx, edge) = Bench(v), v.sizes[:5]
    P = blade(H, v.pick(20, 11, 5)) + [cx, 0]
    P[:, 1] += .02
    P = np.concatenate([[[P[0][0] + .01, .06]], P])
    t = .008
    b.add(plate("PLOUGH BLADE", "body", np.concatenate([P, offset(P, t)[::-1]]), SIDE, -W / 2, W / 2, 0))
    x0 = P[0][0]
    b.add(rbox("PLOUGH EDGE", "rubber" if edge == "rubber" else "steel", (.028 if edge == "rubber" else .016, W, .16), (x0 + .018, 0, .08), .003, 1), rbox("EDGE CLAMP", "galv", (.010, W - .04, .05), (x0 + .037, 0, .125), .002, 1))
    if v.near:
        b.add(*(nut((x0 + .042, y, .125), .013) for y in np.linspace(-W / 2 + .08, W / 2 - .08, max(4, round(W / .28)))))
        m = max(5, round(W / .42))
        back = offset(P[1:], t)
        rib = np.concatenate([back, offset(P[1:], .06 * s)[::-1]])
        b.add(*(plate("PLOUGH RIB", "body", rib, SIDE, y - .005, y + .005, 0) for y in np.linspace(-W / 2 + .006, W / 2 - .006, m)))
        top = P[-1]
        b.add(tube("PLOUGH RIM", "body", [(top[0], -W / 2, top[1]), (top[0], W / 2, top[1])], .016, 10))
        for q in BOTH:                                                # poles the driver sees its corners by
            b.add(tube("MARKER POLE", "white_lamp", [(top[0] - .03, q * (W / 2 - .03), top[1]), (top[0] - .03, q * (W / 2 - .03), top[1] + .42)], .009, 8), tube("MARKER POLE", "red_hose", [(top[0] - .03, q * (W / 2 - .03), top[1] + .28), (top[0] - .03, q * (W / 2 - .03), top[1] + .425)], .011, 8))
            y = q * W * .30                                           # springs: it folds when it meets a kerb
            b.add(tube("TRIP SPRING", "red_hose", [(cx - .44 * s, y, .32 * H), (cx - .39 * s, y, .64 * H)], .030 * s, v.pick(14, 8, 5)), tube("SPRING ROD", "chrome", [(cx - .448 * s, y, .26 * H), (cx - .372 * s, y, .76 * H)], .011 * s, 8),
                  rbox("SPRING LUG", "body", (.13 * s, .05 * s, .03 * s), (cx - .395 * s, y, .30 * H), .003, 1), rbox("SPRING LUG", "body", (.14 * s, .05 * s, .03 * s), (cx - .32 * s, y, .74 * H), .003, 1))
            b.add(tube("SHOE POST", "castiron", [(cx - .37 * s, q * W * .40, .03), (cx - .37 * s, q * W * .40, .34 * H)], .020, 10), revolve("PLOUGH SHOE", "castiron", [(0, 0), (.07, 0), (.085, .02), (.05, .035), (0, .04)], 20, "z").moved(t=(cx - .37 * s, q * W * .40, 0)))
    z = .22 * v.sizes[5]
    b.add(rbox("PLOUGH BEAM", "body", (.10 * s, W * .84, .10 * s), (cx - .32 * s, 0, .30 * H), .008, 1), rbox("SWING HEAD", "body", (cx - .28 * s, .16 * s, .11 * s), ((cx - .28 * s) / 2, 0, z + .08 * s), .012, 2), *(rbox("PLOUGH ARM", "body", (.05 * s, .08 * s, abs(z + .08 * s - .30 * H) + .10 * s), (cx - .32 * s, q * .07 * s, (z + .08 * s + .30 * H) / 2), .005, 1) for q in BOTH))
    b.add(*(rbox("BLADE FOOT", "body", (.16 * s, .05 * s, .06 * s), (cx - .24 * s, q * W * .22, .30 * H), .005, 1) for q in BOTH), *(rbox("RAM EAR", "body", (.12 * s, .05 * s, .07 * s), (cx - .42 * s, q * .19 * v.sizes[5], .30 * H), .004, 1) for q in BOTH))
    b.boxes.append(((.12, W, H), (cx, 0, H * .55)))
    return b.done()


def r_plough(v, base, at):
    s, W = size(v)
    S = tool_scale(v)
    H = round(.80 * s, 3)
    x, cx = round(.42 * S, 3), round(.52 * s, 3)
    P = plus(at, x)
    z = .22 * S + .08 * s
    N = [floats(base, at), Node("swing", "Plough, set at an angle", "float", P, "z", lambda p, _a: p["swing"])]
    rams = [Ram(f"swing_{name}", f"Swing cylinder, {name}", ("float", plus(at, .10 * S, q * .39 * S, z)), ("swing", plus(P, cx - .47 * s, q * .19 * S, .30 * H)), .026 * S, (0.0, 0.0, 1.0)) for q, name in ((1, "left"), (-1, "right"))]
    return Rig([FLOAT, Move("swing", "Set at an angle", -30.0, 30.0)], N, [put("road", "frame", (s, x, S), base, at), put("road", "float", (s, x, S), "float", at), put("road", "plough", (s, W, H, cx, v.edge, S), "swing", P)], rams, marks=[("swing", plus(P, a, q * W / 2, b)) for a, b in ((cx + .20 * s, 0), (cx - .1 * s, H)) for q in BOTH])


def plough_box(v):
    s, W = size(v)
    x = .42 * tool_scale(v)
    return (0.0, -W / 2, 0.0), (x + .72 * s, W / 2, 1.25 * s)


WIDE = Number("wide", "Its width", 1.2, 4.2, .05)
MODULES = (pieces("road", "Broom and plough", {"frame": d_frame, "float": d_float, "hood": d_hood, "brush": d_brush, "plough": d_plough}),
           Tool("broom", "Broom", None, carried="ground", weight=1.5, asks=BIG, heads=("carriage", "coupler"), box=broom_box, rig=r_broom, takes=(1.0, 13.0), mass=lambda v: .10 * v.lifts, least=lambda v: .2 * v.lifts, moves=(FLOAT, Move("swing", "Set at an angle", -25.0, 25.0), Move("spin", "Brush turned", 0.0, 360.0)), fields=(WIDE,)),
           Tool("plough", "Snow plough", None, carried="ground", weight=1, asks=BIG, heads=("carriage", "coupler"), box=plough_box, rig=r_plough, takes=(1.0, 20.0), mass=lambda v: .12 * v.lifts, least=lambda v: .2 * v.lifts, moves=(FLOAT, Move("swing", "Set at an angle", -30.0, 30.0),),
                fields=(WIDE, Field("edge", "Its edge", (Option("rubber", "Rubber", 2), Option("steel", "Steel", 1))))))
