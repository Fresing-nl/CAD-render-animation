"""What tilts and turns a digger's tool (task 0908a): tiltrotators with two cylinders, one or none, a coupler that only tilts, the low coupler under them with
or without a gripper, and the thumb on the stick. Plain shapes; their real look is 0908e's.

Drawn in the tool's frame (joints at zero): 0 = the pin at the stick's end, x on along the stick, the link's pin above it (+z). It tilts about the line
through its two pins (z), half a metre further on it turns about x, through the middle between the pins, so what hangs under it hangs the same way after
half a turn. ``s`` = the machine's scale (its pins), ``c`` = the head's own (its size class). Notes: ``tasks/0908/JOINTS-API.md``.
"""
from __future__ import annotations

from ..kit import TOP
from ..machine_tools import _kit as T
from ..machine_tools.couplers import hitch
from ._kit import SIDE, Bench, Field, Move, Node, Option, Ram, Rig, Thumb, TiltHead, Under, hose, math, np, pinned, plate, rbox, revolve, rounded, tube
from .digger_arms import bits

BOTH = (1, -1)
MID = .21                               # the middle between the two pins, metres at scale 1: what it turns about
LUG, WING, AHEAD = .13, .45, .10         # where the tilt cylinders are pinned: behind the tilt axis; out on the turning gear's housing, and that far ahead of the axis
HOSES = (.13, .33)                      # where the hoses from the stick end: along the stick and sideways
LOW = .17                               # how far the low coupler brings the tool out

# (id, from t, to t, its weight in t, its own scale, seconds for one turn): real ones, tasks/0908/REF-excavators.md part 4; the scale makes them as high
SIZES = (("2", 1.0, 2.5, .09, .33, 6.0), ("4", 2.0, 4.0, .13, .42, 6.0), ("6", 4.0, 6.0, .20, .48, 6.5), ("9", 6.0, 9.0, .33, .57, 7.0), ("14", 9.0, 14.0, .44, .62, 7.0), ("19", 14.0, 19.0, .54, .68, 7.5),
         ("26", 19.0, 26.0, .79, .75, 8.0), ("33", 24.0, 33.0, 1.00, .85, 8.0))
MADE_FOR = Field("size", "Made for machines", (Option("fit", "Of this size", 8), *(Option(i, f"{a:g} to {b:g} t", 0) for i, a, b, *_r in SIZES)))


def size_of(v) -> tuple:
    """The row of ``SIZES`` it is: the one asked for, else the first that takes this machine (the nearest when none does: ``fits`` says so)."""
    got = next((r for r in SIZES if r[0] == getattr(v, "size", "fit")), None)
    return got or next((r for r in SIZES if r[1] <= v.lifts <= r[2]), SIZES[-1] if v.lifts > SIZES[-1][2] else SIZES[0])


def fits(name: str):
    def say(v):
        i, lo, hi, kg, *_r = size_of(v)
        if lo - 1e-6 <= v.lifts <= hi + 1e-6:
            return ()
        if v.size == "fit":
            return ((f"{name}: made for machines from {SIZES[0][1]:g} to {SIZES[-1][2]:g} t, not for one of {v.lifts:g} t", ()),)
        if v.lifts < lo:
            return ((f"{name} for machines of {lo:g} to {hi:g} t: it weighs {kg:.2f} t, too much on the arm of one of {v.lifts:g} t", ("size",)),)
        return ((f"{name} for machines of {lo:g} to {hi:g} t: too weak for the tools of one of {v.lifts:g} t", ("size",)),)
    return say


def loop(kind: str) -> float:
    """How far beside the middle the hoses over the tilt axis go: clear of the tube there without cylinders."""
    return .10 if kind == "none" else .045


def places(s: float, c: float) -> dict:
    """Metres along the stick from its end pin: the tilt axis, the turning gear's two ends, the pins under it; and the height all turns about."""
    x = .15 * s + .27 * c
    return {"tilt": round(x, 4), "ring": round(x + .15 * c, 4), "plate": round(x + .225 * c, 4), "out": round(x + .225 * c + .09 * s, 4), "mid": round(MID * s, 4)}


# --------------------------------------------------------------------------------------------- its rig
def rig(kind: str, turns: bool = True):
    def made(v, base, at) -> Rig:
        s, c = T.dig_scale(v), size_of(v)[4]
        q = places(s, c)
        C = T.plus(at, q["tilt"], 0, q["mid"])
        put = lambda part, on, p: T.Put("tilt_heads", {"part": part, "sizes": (round(s, 4), c, kind)}, on, tuple(p), "tool")      # noqa: E731
        N = [Node("tilt_head", "Tool, tilting", base, C, "z", lambda p, _a: p["tilt_head"])]
        Q = [put("upper", base, at), put("housing" if turns else "tongue", "tilt_head", C)]
        rams, r = [], (.055 if kind == "one" else .045) * c
        for k, side in enumerate({"two": BOTH, "one": (1,)}.get(kind, ())):
            z = side * .13 * c
            rams.append(Ram(f"tilt_{k + 1}", "Tilt cylinder" + (", left" if side > 0 else ", right") * (kind == "two"), (base, T.plus(C, -LUG * c, 0, z)), ("tilt_head", T.plus(C, AHEAD * c, side * WING * c, z)), round(r, 4), (0.0, 0.0, 1.0)))
        node, moves, group = "tilt_head", [TILTS[kind] if turns else TILT_ONLY], ["tilt_head"]
        if turns:
            node = "rotor"
            N.append(Node("rotor", "Tool, turning", "tilt_head", T.plus(at, q["ring"], 0, q["mid"]), "x", lambda p, _a: p["rotor"]))
            Q.append(put("rotor", "rotor", T.plus(at, q["out"])))
            moves.append(ROTOR)
            group.append("rotor")
        hr = .016 * max(s, .6)
        lines = [hose(f"tilt_hose_{k + 1}", "Hose to the tiltrotator" if turns else "Hose to the coupler", "stick", ("stick", T.plus(at, -.62 * s, e * HOSES[1] * s, -.04 * s)), (1, 0, 0), (base, T.plus(at, HOSES[0] * s, e * HOSES[1] * s, q["mid"])), (-1, 0, 0), hr, 1.04) for k, e in enumerate(BOTH)]
        lines += [hose(f"tilt_loop_{k + 1}", "Hose over the tilt", base, (base, T.plus(at, .165 * s, e * loop(kind) * s, q["mid"])), (1, 0, 0), ("tilt_head", T.plus(C, .065 * c, e * loop(kind) * s, 0)), (-1, 0, 0), hr * .8, 1.03) for k, e in enumerate(BOTH)]
        Q.append(T.Put("tilt_heads", {"part": "clips", "sizes": (round(s, 4),)}, "stick", T.plus(at, -.62 * s, 0, -.04 * s), "arm"))
        w = WING * c + .06 * c
        marks = [("tilt_head", T.plus(C, AHEAD * c, e * w, 0)) for e in BOTH] + [(node, T.plus(at, q["out"] + .06 * s, 0, z)) for z in (0.0, 2 * q["mid"])]
        return Rig(moves, N, Q, rams, lines, (node, T.plus(at, q["out"])), marks, groups=[(i,) for i in group])
    return made


TILTS = {"two": Move("tilt_head", "Tool tilted", -45.0, 45.0), "one": Move("tilt_head", "Tool tilted", -40.0, 40.0), "none": Move("tilt_head", "Tool tilted", -50.0, 50.0)}
TILT_ONLY = Move("tilt_head", "Tool tilted", -60.0, 60.0)
ROTOR = Move("rotor", "Tool turned round", -180.0, 180.0)
GRIP = Move("grip", "Gripper opened", 0.0, 40.0, "°", 1.0, 0.0)
THUMB = Move("thumb", "Thumb out", 0.0, 110.0, "°", 1.0, 0.0)


# --------------------------------------------------------------------------------------------- its shapes
def d_upper(v):
    """What sits on the stick's two pins: the head plate, two arms that hold the tilt pin, the lugs of the cylinders. 0 = the stick's end pin."""
    b, (s, c, kind) = Bench(v), v.sizes
    q = places(s, c)
    x, z, x0 = q["tilt"], q["mid"], .145 * s
    T.ears(b, s, .13 * s, "castiron")
    for e in BOTH:
        z0 = z + e * .255 * c
        b.add(plate("TILT BRACKET", "castiron", rounded([(x0 - .02 * s, -.17 * c), (x + .02 * c, -.075 * c), (x + .075 * c, 0), (x + .02 * c, .075 * c), (x0 - .02 * s, .17 * c)], .04 * c, v.pick(5, 3, 1)), TOP, z0 - .022 * c, z0 + .022 * c, .003 if v.close else 0))
    b.add(tube("TILT PIN", "steel", [(x, 0, z - .295 * c), (x, 0, z + .295 * c)], .030 * c, v.pick(18, 10, 5)) if kind != "none" else tube("TILT DRIVE", "castiron", [(x, 0, z - .30 * c), (x, 0, z + .30 * c)], .040 * c, v.pick(18, 10, 5)))
    for e in {"two": BOTH, "one": (1,)}.get(kind, ()):                # a fork for each cylinder
        T.lugs(b, "CYLINDER EAR", (x - LUG * c, 0, z + e * .13 * c), .022 * c, .052 * c, (x0 - .01 * s, 0, z), "castiron", "z")
        b.add(tube("CYLINDER PIN", "castiron", [(x - LUG * c, 0, z + e * .13 * c - .064 * c), (x - LUG * c, 0, z + e * .13 * c + .064 * c)], .022 * c, v.pick(14, 8, 5)))
    r = .016 * max(s, .6)
    hx, hy = HOSES[0] * s, HOSES[1] * s
    b.add(*(rbox("HOSE BRACKET", "castiron", (.03 * s, hy - .25 * s, .03 * s), (hx + .012 * s, e * (hy + .25 * s) / 2, z), .003, 1) for e in BOTH), *(rbox("HOSE UNION", "castiron", (3.4 * r, 3.2 * r, 3.2 * r), (hx + 1.0 * r, e * hy, z), .004, 1) for e in BOTH))
    if v.near:
        b.add(*(rbox("HOSE UNION", "castiron", (.03 * s, 2.6 * r, 2.6 * r), (.152 * s, e * loop(kind) * s, z), .003, 1) for e in BOTH))
    b.boxes.append(((x + .06 * c, .5 * s, .6 * s), ((x + .06 * c) / 2, 0, z)))
    return b.done()


def wing(c: float, e: int, v) -> np.ndarray:
    """The plate that holds a cylinder's far end, seen along the tilt axis."""
    x, y = AHEAD * c, e * WING * c
    return rounded([(.085 * c, e * .12 * c), (.145 * c, e * .12 * c), (x + .045 * c, y), (x + .02 * c, y + e * .045 * c), (x - .02 * c, y + e * .045 * c), (x - .045 * c, y)][::e], .025 * c, v.pick(4, 2, 1))


def d_clips(v):
    """What holds its hoses at the stick, 0 = its middle there: long enough for the stick's slim end."""
    b, (s,) = Bench(v), v.sizes
    r, y = .016 * max(s, .6), HOSES[1] * s
    b.add(*(rbox("HOSE BRACKET", "black", (.05 * s, y - .08 * s, .02 * s), (-.035 * s, e * (y + .08 * s) / 2, 0), .003, 1) for e in BOTH), *(rbox("HOSE CLIP", "castiron", (.07 * s, 3.4 * r, 3.4 * r), (-.030 * s, e * y, 0), .004, 1) for e in BOTH))
    return b.done()


def d_housing(v):
    """The turning gear in its housing, 0 = the tilt axis at the height it turns about: two ears on the tilt pin, two wings for the cylinders."""
    b, (s, c, kind) = Bench(v), v.sizes
    n = v.pick(40, 24, 9)
    b.add(revolve("TURNING GEAR", "castiron", [(0, .058 * c), (.17 * c, .058 * c), (.235 * c, .080 * c), (.235 * c, .15 * c), (0, .15 * c)], n, "x", 35))
    for e in BOTH:
        z0 = e * .205 * c
        b.add(plate("TILT EAR", "castiron", rounded([(-.05 * c, -.05 * c), (.02 * c, -.07 * c), (.10 * c, -.12 * c), (.10 * c, .12 * c), (.02 * c, .07 * c), (-.05 * c, .05 * c)], .035 * c, v.pick(5, 3, 1)), TOP, z0 - .020 * c, z0 + .020 * c, 0))
    if v.near:                                                        # the motor and the worm beside the ring
        b.add(tube("WORM", "castiron", [(.105 * c, -.10 * c, .225 * c), (.105 * c, .13 * c, .225 * c)], .040 * c, v.pick(20, 12, 6)), tube("TURN MOTOR", "castiron", [(.105 * c, .13 * c, .225 * c), (.105 * c, .22 * c, .225 * c)], .034 * c, v.pick(18, 10, 6)))
        b.add(*(rbox("HOSE UNION", "castiron", (.02 * c, .032 * s, .032 * s), (.060 * c, e * loop(kind) * s, 0), .003, 1) for e in BOTH))
    for e in {"two": BOTH, "one": (1,)}.get(kind, ()):
        z0, y = e * .13 * c, e * WING * c
        o = wing(c, e, v)
        b.add(*(plate("TILT WING", "castiron", o, TOP, z0 + k * .060 * c - .009 * c, z0 + k * .060 * c + .009 * c, 0) for k in BOTH), tube("CYLINDER PIN", "steel", [(AHEAD * c, y, z0 - .074 * c), (AHEAD * c, y, z0 + .074 * c)], .020 * c, v.pick(14, 8, 5)))
    b.boxes.append(((.15 * c, .5 * c, .5 * c), (.075 * c, 0, 0)))
    return b.done()


def ports(b, s: float, y0: float, z: float) -> None:
    """Where the oil for the tool comes out: an arm to each side, just behind the pins the tool hangs on (``digger_tools.oil``)."""
    x, y, r = -T.OIL * s, .33 * s, .016 * max(s, .6)
    b.add(*(rbox("HOSE BRACKET", "castiron", (.03 * s, y - y0 * s, .05 * s), (x, e * (y + y0 * s) / 2, z), .003, 1) for e in BOTH), *(rbox("HOSE UNION", "castiron", (.034 * s, 3.4 * r, 3.4 * r), (x, e * y, z), .004, 1) for e in BOTH))


def holder(b, s: float, x: float, z: float, r: float) -> None:
    """Two pairs of lugs under a plate at ``x``, their bores where the stick's end and its link are: what is hung on with two pins hangs here."""
    v, k = b.v, bits(s)["ear"]
    b.add(rbox("ROTOR PLATE", "castiron", (.030 * s, .30 * s, k[1] + .10 * s), (x + .012 * s, 0, z), .006, 1))
    ports(b, s, .14, z)
    for px, pz in ((0.0, 0.0), k):
        b.add(*(plate("ROTOR LUG", "castiron", rounded([(x + .01 * s, pz - .065 * s), (px + .02 * s, pz - .065 * s), (px + .065 * s, pz), (px + .02 * s, pz + .065 * s), (x + .01 * s, pz + .065 * s)], .03 * s, v.pick(4, 2, 1)), SIDE, *sorted((e * .085 * s, e * .120 * s)), 0) for e in BOTH), pinned(v, "TOOL PIN", (px, 0, pz), .19 * s, .042 * s))


def d_rotor(v):
    """What turns: a flange on the gear and the holder for the next. 0 = its lower pin."""
    b, (s, c, kind) = Bench(v), v.sizes
    q = places(s, c)
    x, z = q["ring"] - q["out"], q["mid"]
    b.add(revolve("ROTOR", "steel", [(0, x), (.205 * c, x), (.205 * c, x + .045 * c), (.17 * c, x + .078 * c), (0, x + .078 * c)], v.pick(36, 20, 8), "x", 35).moved(t=(0, 0, z)))
    holder(b, s, q["plate"] - q["out"], z, .042 * s)
    if v.close:
        b.add(*(T.nut((x + .045 * c, .185 * c * math.cos(a), z + .185 * c * math.sin(a)), .013 * c) for a in np.radians(np.arange(15, 360, 30))))
    b.boxes.append(((-x, .4 * c, .5 * s), (x / 2, 0, z)))
    return b.done()


def d_tongue(v):
    """Under a coupler that only tilts: from the tilt pin to the holder. 0 = the tilt axis, half way between the pins."""
    b, (s, c, kind) = Bench(v), v.sizes
    q = places(s, c)
    x, z = q["plate"] - q["tilt"], q["mid"]
    b.add(plate("TILT BODY", "castiron", rounded([(.066 * c, -.12 * c), (.13 * c, -.17 * c), (x, -.17 * c), (x, .17 * c), (.13 * c, .17 * c), (.066 * c, .12 * c)], .015 * c, v.pick(4, 2, 1)), TOP, -.23 * c, .23 * c, .004 if v.near else 0))
    for e in BOTH:
        z0 = e * .205 * c
        b.add(plate("TILT EAR", "castiron", rounded([(-.05 * c, -.05 * c), (.02 * c, -.07 * c), (.10 * c, -.12 * c), (.10 * c, .12 * c), (.02 * c, .07 * c), (-.05 * c, .05 * c)], .035 * c, v.pick(5, 3, 1)), TOP, z0 - .020 * c, z0 + .020 * c, 0))
        if kind in ("two", "one") and (e > 0 or kind == "two"):
            zc, y = e * .13 * c, e * WING * c
            o = wing(c, e, v)
            b.add(*(plate("TILT WING", "castiron", o, TOP, zc + k * .060 * c - .009 * c, zc + k * .060 * c + .009 * c, 0) for k in BOTH), tube("CYLINDER PIN", "steel", [(AHEAD * c, y, zc - .074 * c), (AHEAD * c, y, zc + .074 * c)], .020 * c, v.pick(14, 8, 5)))
    m = Bench(v)
    holder(m, s, 0.0 - .09 * s, z, .042 * s)
    b.add(*(p.moved(t=(q["out"] - q["tilt"], 0, -z)) for p in m.done().parts))
    if v.near:
        b.add(*(rbox("HOSE UNION", "castiron", (.02 * c, .032 * s, .032 * s), (.060 * c, e * loop(kind) * s, 0), .003, 1) for e in BOTH))
    b.boxes.append(((x, .34 * c, .46 * c), (x / 2, 0, 0)))
    return b.done()


# --------------------------------------------------------------------------------------------- under it
def low_ahead(v) -> float:
    return round(LOW * T.dig_scale(v), 4)


def low_hitch(v):
    m, b, s = hitch(v, low_ahead(v)), Bench(v), T.dig_scale(v)
    ports(b, s, .19, MID * s)
    m.parts += [p.moved(t=(low_ahead(v), 0, 0)) for p in b.done().parts]
    return m


def r_gripper(v, base, at) -> Rig:
    """The low coupler with a gripper on its rear side: two fingers that open to both sides."""
    s = T.dig_scale(v)
    put = lambda part, on, p, side=1: T.Put("tilt_heads", {"part": part, "sizes": (round(s, 4),)}, on, tuple(p), "tool", (1, side))      # noqa: E731
    N, Q, rams = [], [T.Put("under/low", {k: getattr(v, k) for k in ("n", "lifts")}, base, tuple(at), "tool"), put("cassette", base, at)], []
    for e, name in ((1, "left"), (-1, "right")):
        P = T.plus(at, .16 * s, e * .10 * s, GRIP_Z * s)
        N.append(Node(f"finger_{name}", f"Gripper's {name} finger", base, P, "z", lambda p, _a, e=e: e * p["grip"]))
        Q.append(put("finger", f"finger_{name}", P, e))
        rams.append(Ram(f"grip_{name}", f"Gripper's cylinder, {name}", (base, T.plus(at, -.075 * s, e * .175 * s, GRIP_Z * s)), (f"finger_{name}", T.plus(P, .10 * s, e * .105 * s, 0)), .027 * s, (0.0, 0.0, 1.0)))
    return Rig([GRIP], N, Q, rams, [], (base, T.plus(at, low_ahead(v))), [(f"finger_{n}", T.plus(at, .60 * s, 0, GRIP_Z * s)) for n in ("left", "right")], groups=[("grip",)])


GRIP_Z = .66


def d_cassette(v):
    """The gripper's box on the coupler's rear side. 0 = the pin above it."""
    b, (s,) = Bench(v), v.sizes
    z, h = GRIP_Z * s, .085 * s
    for e in BOTH:
        b.add(plate("GRIPPER PLATE", "castiron", rounded([(-.11 * s, -.215 * s), (.10 * s, -.215 * s), (.215 * s, -.13 * s), (.215 * s, .13 * s), (.10 * s, .215 * s), (-.11 * s, .215 * s)], .03 * s, v.pick(5, 3, 1)), TOP, z + e * h - .010 * s, z + e * h + .010 * s, 0))
        b.add(tube("GRIPPER PIN", "steel", [(.16 * s, e * .10 * s, z - h - .02 * s), (.16 * s, e * .10 * s, z + h + .02 * s)], .022 * s, v.pick(14, 8, 5)), tube("CYLINDER PIN", "steel", [(-.075 * s, e * .175 * s, z - h - .015 * s), (-.075 * s, e * .175 * s, z + h + .015 * s)], .012 * s, v.pick(12, 8, 5)))
    b.add(rbox("GRIPPER BODY", "castiron", (.16 * s, .20 * s, 2 * h - .02 * s), (-.02 * s, 0, z), .01 * s, 1))
    x1, z0 = .10 * s, bits(s)["ear"][1]
    b.add(*(plate("GRIPPER FOOT", "castiron", [(-.02 * s, z0 + .03 * s), (x1, z0 + .03 * s), (x1, z - h), (-.05 * s, z - h)], SIDE, *sorted((e * .165 * s, e * .19 * s)), 0) for e in BOTH))
    b.boxes.append(((.3 * s, .4 * s, .2 * s), (.05 * s, 0, z)))
    return b.done()


def d_finger(v):
    """The left finger, 0 = its pin, closed: it points on along the stick."""
    b, (s,) = Bench(v), v.sizes
    o = rounded([(-.035 * s, -.02 * s), (.03 * s, -.03 * s), (.16 * s, .0), (.36 * s, -.075 * s), (.44 * s, -.095 * s), (.44 * s, -.07 * s), (.30 * s, .03 * s), (.13 * s, .125 * s), (.075 * s, .13 * s), (.03 * s, .04 * s), (-.03 * s, .03 * s)], .015 * s, v.pick(4, 2, 1))
    b.add(*(plate("GRIPPER FINGER", "steel", o, TOP, e * .045 * s - .014 * s, e * .045 * s + .014 * s, 0) for e in BOTH), rbox("GRIPPER TIP", "steel", (.09 * s, .02 * s, .11 * s), (.385 * s, -.073 * s, 0), .004, 1), tube("GRIPPER BOSS", "steel", [(0, 0, -.065 * s), (0, 0, .065 * s)], .032 * s, v.pick(16, 10, 5)), tube("CYLINDER PIN", "steel", [(.10 * s, .105 * s, -.06 * s), (.10 * s, .105 * s, .06 * s)], .011 * s, v.pick(12, 8, 5)))
    b.boxes.append(((.45 * s, .1 * s, .11 * s), (.2 * s, 0, 0)))
    return b.done()


# --------------------------------------------------------------------------------------------- the thumb
def r_thumb(v, end) -> Rig:
    """A finger under the stick, at zero folded back along it; it comes round against the bucket."""
    s, (x, y, z) = T.dig_scale(v), end[1]
    P = (round(x - .16 * s, 4), y, round(z - .25 * s, 4))
    A, B = (P[0] - .98 * s, y, P[2] + .05 * s), (P[0] - .24 * s * math.cos(math.radians(32)), y, P[2] - .24 * s * math.sin(math.radians(32)))
    put = lambda part, on, p: T.Put("tilt_heads", {"part": part, "sizes": (round(s, 4),)}, on, tuple(p), "arm")      # noqa: E731
    return Rig([THUMB], [Node("thumb", "Thumb", "stick", P, "y", lambda p, _a: p["thumb"])], [put("thumb_foot", "stick", P), put("thumb_ear", "stick", A), put("thumb", "thumb", P)],
               [Ram("thumb", "Thumb's cylinder", ("stick", A), ("thumb", B), .045 * s)], [], None, [("thumb", (P[0] - 1.05 * s, y, P[2]))], groups=[("thumb",)])


def d_thumb_foot(v):
    b, (s,) = Bench(v), v.sizes
    b.add(*(plate("THUMB EAR", "body", rounded([(-.22 * s, .13 * s), (-.055 * s, -.03 * s), (0, -.055 * s), (.055 * s, 0), (.03 * s, .19 * s), (-.22 * s, .19 * s)], .03 * s, v.pick(4, 2, 1)), SIDE, *sorted((e * .075 * s, e * .10 * s)), 0) for e in BOTH), pinned(v, "THUMB PIN", (0, 0, 0), .20 * s, .035 * s))
    return b.done()


def d_thumb_ear(v):
    b, (s,) = Bench(v), v.sizes
    b.add(*(plate("CYLINDER EAR", "body", rounded([(-.09 * s, .13 * s), (-.045 * s, -.03 * s), (.045 * s, -.03 * s), (.09 * s, .13 * s)], .03 * s, 3), SIDE, *sorted((e * .052 * s, e * .074 * s)), 0) for e in BOTH), pinned(v, "CYLINDER PIN", (0, 0, 0), .085 * s, .024 * s))
    return b.done()


def d_thumb(v):
    """Two bent tines, folded back (-x). 0 = its pin."""
    b, (s,) = Bench(v), v.sizes
    o = rounded([(.05 * s, .04 * s), (-.10 * s, .05 * s), (-.55 * s, .06 * s), (-1.02 * s, -.05 * s), (-1.05 * s, -.13 * s), (-.62 * s, -.07 * s), (-.30 * s, -.10 * s), (-.10 * s, -.07 * s), (.05 * s, -.04 * s)], .03 * s, v.pick(5, 3, 1))
    b.add(*(plate("THUMB", "castiron", o, SIDE, *sorted((e * .125 * s, e * .165 * s)), .004 * s if v.near else 0) for e in BOTH), *(tube("THUMB BAR", "castiron", [(x * s, -.13 * s, z * s), (x * s, .13 * s, z * s)], .028 * s, v.pick(12, 8, 5)) for x, z in ((-.10, .0), (-1.0, -.095))))
    B = (-.24 * s * math.cos(math.radians(32)), -.24 * s * math.sin(math.radians(32)))
    b.add(*(plate("CYLINDER EAR", "castiron", rounded([(B[0] - .10 * s, -.07 * s), (B[0] - .03 * s, B[1] - .035 * s), (B[0] + .03 * s, B[1] - .035 * s), (B[0] + .10 * s, -.05 * s)], .02 * s, 3), SIDE, *sorted((e * .127 * s, e * .155 * s)), 0) for e in BOTH), tube("CYLINDER PIN", "steel", [(B[0], -.15 * s, B[1]), (B[0], .15 * s, B[1])], .022 * s, v.pick(12, 8, 5)))
    b.boxes.append(((1.05 * s, .33 * s, .14 * s), (-.5 * s, 0, 0)))
    return b.done()


def head(i: str, label: str, kind: str, name: str, turns: bool = True, often: float = 1, moves=None) -> TiltHead:
    return TiltHead(i, label, None, often, asks=("n", "lifts"), fields=(MADE_FOR,), rig=rig(kind, turns), moves=moves or (TILTS[kind], *([ROTOR] if turns else [])), fits=fits(name), heads=("pins",), gives=("tilts",), mass=lambda v: size_of(v)[3] * (1.0 if turns else .55))


WHY = "A thumb closes against a bucket on the stick itself: it does not go with a tool that tilts or turns there"
MODULES = (
    head("rotor_two", "Tiltrotator, two cylinders", "two", "A tiltrotator", often=4), head("rotor_one", "Tiltrotator, one cylinder", "one", "A tiltrotator"), head("rotor_none", "Tiltrotator without cylinders", "none", "A tiltrotator"),
    head("tilt_only", "Tilting coupler", "none", "A tilting coupler", False, 1, moves=(TILT_ONLY,)),
    Under("low", "Quick coupler", low_hitch, 3, asks=("n", "lifts"), ahead=low_ahead, heads=("pins",), needs=(("tilts", "The low coupler goes under something that tilts or turns: this machine has a quick coupler of its own"),), mass=lambda v: .009 * v.lifts),
    Under("gripper", "Quick coupler with a gripper", None, 2, asks=("n", "lifts"), rig=r_gripper, moves=(GRIP,), heads=("pins",), needs=(("tilts", "The gripper sits under something that tilts or turns: choose a tiltrotator too"),), mass=lambda v: .017 * v.lifts),
    Thumb("thumb", "Thumb", None, asks=("n", "lifts"), rig=r_thumb, moves=(THUMB,), needs=(("-tilts", WHY), ("-arm:digger_shovel", "A thumb closes against a bucket that curls towards the machine: the bucket of a front shovel goes the other way"), *(("-arm:" + i, "A thumb's cylinder sits where the cylinder of a stick that slides out is: it goes on an arm whose stick keeps its length") for i in ("digger_slide", "digger_tele"))), mass=lambda v: .010 * v.lifts),
    T.pieces("tilt_heads", "Tilting head", {"upper": d_upper, "clips": d_clips, "housing": d_housing, "rotor": d_rotor, "tongue": d_tongue, "cassette": d_cassette, "finger": d_finger, "thumb_foot": d_thumb_foot, "thumb_ear": d_thumb_ear, "thumb": d_thumb}))
