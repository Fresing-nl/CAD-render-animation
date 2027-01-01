"""What tilts and turns a digger's tool (task 0908a): tiltrotators with two cylinders, one or none, a coupler that only tilts, the low coupler under them with
or without a gripper, and the thumb on the stick.

What it looks like: ``_heads.py`` (task 0908e).

Drawn in the tool's frame (joints at zero): 0 = the pin at the stick's end, x on along the stick, the link's pin above it (+z). It tilts about the line
through its two pins (z), half a metre further on it turns about x, through the middle between the pins, so what hangs under it hangs the same way after
half a turn. ``s`` = the machine's scale (its pins), ``c`` = the head's own (its size class). Notes: ``tasks/0908/JOINTS-API.md``.
"""
from __future__ import annotations

from ..machine_tools import _kit as T
from ..machine_tools.couplers import hitch
from ._heads import AHEAD, GRIP_Z, HOSES, LUG, MID, WING, d_cassette, d_clips, d_finger, d_housing, d_rotor, d_thumb, d_thumb_ear, d_thumb_foot, d_tongue, d_upper, loop, places, ports      # noqa: F401
from ._kit import Bench, Field, Move, Node, Option, Ram, Rig, Thumb, TiltHead, Under, hose, math

BOTH = (1, -1)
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
        rams.append(Ram(f"grip_{name}", f"Gripper's cylinder, {name}", (base, T.plus(at, -.105 * s, e * .175 * s, GRIP_Z * s)), (f"finger_{name}", T.plus(P, .10 * s, e * .105 * s, 0)), max(.020 * s, .0175), (0.0, 0.0, 1.0)))
    return Rig([GRIP], N, Q, rams, [], (base, T.plus(at, low_ahead(v))), [(f"finger_{n}", T.plus(at, .60 * s, 0, GRIP_Z * s)) for n in ("left", "right")], groups=[("grip",)])


# --------------------------------------------------------------------------------------------- the thumb
def r_thumb(v, end) -> Rig:
    """A finger under the stick, at zero folded back along it; it comes round against the bucket."""
    s, (x, y, z) = T.dig_scale(v), end[1]
    P = (round(x - .16 * s, 4), y, round(z - .25 * s, 4))
    A, B = (P[0] - .98 * s, y, P[2] + .05 * s), (P[0] - .24 * s * math.cos(math.radians(32)), y, P[2] - .24 * s * math.sin(math.radians(32)))
    put = lambda part, on, p: T.Put("tilt_heads", {"part": part, "sizes": (round(s, 4),)}, on, tuple(p), "arm")      # noqa: E731
    return Rig([THUMB], [Node("thumb", "Thumb", "stick", P, "y", lambda p, _a: p["thumb"])], [put("thumb_foot", "stick", P), put("thumb_ear", "stick", A), put("thumb", "thumb", P)],
               [Ram("thumb", "Thumb's cylinder", ("stick", A), ("thumb", B), .045 * s)], [], None, [("thumb", (P[0] - 1.05 * s, y, P[2]))], groups=[("thumb",)])


def head(i: str, label: str, kind: str, name: str, turns: bool = True, often: float = 1, moves=None) -> TiltHead:
    return TiltHead(i, label, None, often, asks=("n", "lifts"), fields=(MADE_FOR,), rig=rig(kind, turns), moves=moves or (TILTS[kind], *([ROTOR] if turns else [])), fits=fits(name), heads=("pins",), gives=("tilts",), mass=lambda v: size_of(v)[3] * (1.0 if turns else .55))


WHY = "A thumb closes against a bucket on the stick itself: it does not go with a tool that tilts or turns there"
MODULES = (
    head("rotor_two", "Tiltrotator, two cylinders", "two", "A tiltrotator", often=4), head("rotor_one", "Tiltrotator, one cylinder", "one", "A tiltrotator"), head("rotor_none", "Tiltrotator without cylinders", "none", "A tiltrotator"),
    head("tilt_only", "Tilting coupler", "none", "A tilting coupler", False, 1, moves=(TILT_ONLY,)),
    Under("low", "Quick coupler", low_hitch, 3, asks=("n", "lifts"), ahead=low_ahead, heads=("pins",), needs=(("tilts", "The low coupler goes under something that tilts or turns: this machine has a quick coupler of its own"),), mass=lambda v: .009 * v.lifts),
    Under("gripper", "Quick coupler with a gripper", None, 2, asks=("n", "lifts"), rig=r_gripper, moves=(GRIP,), gives=("grips",), heads=("pins",), needs=(("tilts", "The gripper sits under something that tilts or turns: choose a tiltrotator too"),), mass=lambda v: .017 * v.lifts),
    Thumb("thumb", "Thumb", None, asks=("n", "lifts"), rig=r_thumb, moves=(THUMB,), needs=(("-tilts", WHY), ("-arm:digger_shovel", "A thumb closes against a bucket that curls towards the machine: the bucket of a front shovel goes the other way"), *(("-arm:" + i, "A thumb's cylinder sits where the cylinder of a stick that slides out is: it goes on an arm whose stick keeps its length") for i in ("digger_slide", "digger_tele"))), mass=lambda v: .010 * v.lifts),
    T.pieces("tilt_heads", "Tilting head", {"upper": d_upper, "clips": d_clips, "housing": d_housing, "rotor": d_rotor, "tongue": d_tongue, "cassette": d_cassette, "finger": d_finger, "thumb_foot": d_thumb_foot, "thumb_ear": d_thumb_ear, "thumb": d_thumb}))
