"""What a tiltrotator, a tilting coupler, a gripper and a thumb look like (task 0908e); how they move: ``tilt_heads.py`` (0908a), whose frame and pins these keep.

From the stick down: a head plate on its two pins with a cast yoke, the tilt pin in it, two cylinders that lean outwards, the turning gear in a round housing
with its worm and motor beside it, the ring that turns, two pins for what hangs on. ``s`` = the machine's scale (its pins), ``c`` = the head's own.
"""
from __future__ import annotations

from ..kit import TOP
from ..machine_tools import _kit as T
from ._kit import FRONT, SIDE, Bench, cast, circle, math, np, pinned, plate, rbox, revolve, rounded, tube
from .digger_arms import bits

BOTH = (1, -1)
MID = .21                               # the middle between the two pins, metres at scale 1: what it turns about
LUG, WING, AHEAD = .13, .45, .10         # where the tilt cylinders are pinned: behind the tilt axis; out on the turning gear's housing, and that far ahead of the axis
HOSES = (.13, .33)                      # where the hoses from the stick end: along the stick and sideways
GRIP_Z = .66                            # how high the gripper sits behind the tool's pin


def loop(kind: str) -> float:
    """How far beside the middle the hoses over the tilt axis go: clear of the tube there without cylinders."""
    return .10 if kind == "none" else .045


def places(s: float, c: float) -> dict:
    """Metres along the stick from its end pin: the tilt axis, the turning gear's two ends, the pins under it; and the height all turns about."""
    x = .15 * s + .27 * c
    return {"tilt": round(x, 4), "ring": round(x + .15 * c, 4), "plate": round(x + .225 * c, 4), "out": round(x + .225 * c + .09 * s, 4), "mid": round(MID * s, 4)}


def bolts(b, x: float, r: float, n: int, size: float, z: float = 0.0, a0: float = 0.0, back: bool = False) -> None:
    """A ring of bolts round x, their heads on from ``x`` (``back``: heads the other way)."""
    for a in np.radians(np.arange(n) * 360 / n + a0):
        b.add(T.nut((x - (size * .8 if back else 0), r * math.cos(a), z + r * math.sin(a)), size))


def boss(name: str, at, r: float, z0: float, z1: float, v, mat="castiron"):
    """A cast eye round a pin along z: its edges broken."""
    e = min(.12 * r, (z1 - z0) * .2)
    return revolve(name, mat, [(0, z0), (r - e, z0), (r, z0 + e), (r, z1 - e), (r - e, z1), (0, z1)], v.pick(26, 14, 6), "z", 35).moved(t=(at[0], at[1], 0))


# --------------------------------------------------------------------------------------------- the head on the stick
def d_upper(v):
    """What sits on the stick's two pins: the head plate, a cast yoke that holds the tilt pin, the lugs of the cylinders. 0 = the stick's end pin."""
    b, (s, c, kind) = Bench(v), v.sizes
    q = places(s, c)
    x, z, x0 = q["tilt"], q["mid"], .145 * s
    T.ears(b, s, .13 * s, "castiron")
    for e in BOTH:
        z0, t = z + e * .255 * c, .022 * c
        o = rounded([(x0, -.205 * c), (x0 + .05 * c, -.205 * c), (x + .01 * c, -.080 * c), (x + .078 * c, -.03 * c), (x + .078 * c, .03 * c), (x + .01 * c, .080 * c), (x0 + .05 * c, .205 * c), (x0, .205 * c)], [.004, .04 * c, .09 * c, .03 * c, .03 * c, .09 * c, .04 * c, .004], v.pick(6, 3, 1))
        b.add(plate("TILT YOKE", "castiron", o, TOP, z0 - t, z0 + t, .006 * c if v.near else 0))
        if v.near:                                                    # the eye round the pin, a web behind the arm, the cap with its bolts
            b.add(boss("YOKE EYE", (x, 0), .070 * c, *sorted((z0 + e * (t - .001), z0 + e * (t + .016 * c))), v))
            for y in BOTH:
                b.add(plate("YOKE WEB", "castiron", rounded([(x0, z0 + e * t * .8), (x0, z0 + e * (t + .085 * c)), (x0 + .025 * c, z0 + e * (t + .085 * c)), (x - .085 * c, z0 + e * t * .8)][::e], .010 * c, 3), SIDE, *sorted((y * .110 * c, y * .135 * c)), 0))
            b.add(*(T.nut((x + .034 * c * math.cos(a), .034 * c * math.sin(a), z + e * .3085 * c - (.0088 * c if e < 0 else 0)), .011 * c, "z") for a in np.radians((60, 180, 300))))
    pin = [(x, 0, z - .309 * c), (x, 0, z + .309 * c)]
    b.add(tube("TILT PIN", "steel", pin, .052 * c if v.near else .040 * c, v.pick(24, 14, 5)) if kind != "none" else tube("TILT PIN", "steel", pin, .040 * c, v.pick(24, 14, 5)))
    if kind == "none":                                                # the screw drive: a tube with a cap at each end, between the eyes of what tilts
        b.add(tube("TILT DRIVE", "castiron", [(x, 0, z - .160 * c), (x, 0, z + .160 * c)], .056 * c, v.pick(28, 16, 6)))
        if v.near:
            b.add(*(boss("DRIVE CAP", (x, 0), .066 * c, *sorted((z + e * .145 * c, z + e * .166 * c)), v) for e in BOTH))
    for e in {"two": BOTH, "one": (1,)}.get(kind, ()):                # a fork for each cylinder
        T.lugs(b, "CYLINDER EAR", (x - LUG * c, 0, z + e * .13 * c), .022 * c, .052 * c, (x0 - .01 * s, 0, z), "castiron", "z")
        b.add(tube("CYLINDER PIN", "steel", [(x - LUG * c, 0, z + e * .13 * c - .064 * c), (x - LUG * c, 0, z + e * .13 * c + .064 * c)], .022 * c, v.pick(14, 8, 5)))
    r = .016 * max(s, .6)
    hx, hy = HOSES[0] * s, HOSES[1] * s
    b.add(*(rbox("HOSE BRACKET", "castiron", (.03 * s, hy - .25 * s, .03 * s), (hx + .012 * s, e * (hy + .25 * s) / 2, z), .003, 1) for e in BOTH), *(rbox("HOSE UNION", "castiron", (3.4 * r, 3.2 * r, 3.2 * r), (hx + 1.0 * r, e * hy, z), .004, 1) for e in BOTH))
    if v.near:                                                        # the pipes behind the plate that take the oil to the middle, and where the hoses start there
        b.add(*(rbox("HOSE UNION", "castiron", (.03 * s, 2.6 * r, 2.6 * r), (.152 * s, e * loop(kind) * s, z), .003, 1) for e in BOTH))
        b.add(*(tube("OIL PIPE", "steel", [(hx + 1.4 * r, e * (hy - 1.4 * r), z), (.172 * s, e * (hy - 2.8 * r), z), (.172 * s, e * (loop(kind) * s + 1.2 * r), z)], .55 * r, v.pick(10, 6, 4), spline=v.pick(5, 3, 0)) for e in BOTH))
        k = bits(s)["ear"]
        b.add(*(T.nut((.157 * s, e * y * s, w * s), .014 * s) for e in BOTH for y, w in ((.19, -.06), (.19, k[1] / s + .05))))
    b.boxes.append(((x + .06 * c, .5 * s, .6 * s), ((x + .06 * c) / 2, 0, z)))
    return b.done()


def d_clips(v):
    """What holds its hoses at the stick, 0 = its middle there: long enough for the stick's slim end."""
    b, (s,) = Bench(v), v.sizes
    r, y = .016 * max(s, .6), HOSES[1] * s
    b.add(*(rbox("HOSE BRACKET", "black", (.05 * s, y - .08 * s, .02 * s), (-.035 * s, e * (y + .08 * s) / 2, 0), .003, 1) for e in BOTH), *(rbox("HOSE CLIP", "castiron", (.07 * s, 3.4 * r, 3.4 * r), (-.030 * s, e * y, 0), .004, 1) for e in BOTH))
    if v.near:
        b.add(*(T.nut((-.030 * s + k * .021 * s, e * y, 1.7 * r), .40 * r, "z") for e in BOTH for k in BOTH))
    return b.done()


# --------------------------------------------------------------------------------------------- the turning gear
def tilt_eyes(b, c: float) -> None:
    """The two eyes on the tilt pin that carry what tilts, from the housing's back."""
    v = b.v
    for e in BOTH:
        z0 = e * .205 * c
        o = rounded([(-.052 * c, -.035 * c), (.0, -.075 * c), (.105 * c, -.165 * c), (.105 * c, .165 * c), (.0, .075 * c), (-.052 * c, .035 * c)], [.035 * c, .06 * c, .02 * c, .02 * c, .06 * c, .035 * c], v.pick(6, 3, 1))
        b.add(plate("TILT EAR", "castiron", o, TOP, z0 - .022 * c, z0 + .022 * c, .005 * c if v.near else 0))
        if v.near:
            b.add(boss("TILT EYE", (0, 0), .068 * c, *sorted((z0 - e * .021 * c, z0 - e * .034 * c)), v))


def wings(b, c: float, kind: str) -> None:
    """What holds the cylinders' far ends: a fork of two cast arms to each side."""
    v = b.v
    for e in {"two": BOTH, "one": (1,)}.get(kind, ()):
        z0, x, y = e * .13 * c, AHEAD * c, e * WING * c
        o = rounded([(.075 * c, e * .10 * c), (.148 * c, e * .10 * c), (.148 * c, e * .24 * c), (x + .048 * c, y), (x + .022 * c, y + e * .046 * c), (x - .022 * c, y + e * .046 * c), (x - .046 * c, y - e * .01 * c), (.078 * c, e * .26 * c)][::e], .025 * c, v.pick(5, 2, 1))
        hole = [circle(.112 * c, e * .305 * c, .020 * c, v.pick(18, 10, 6))] if v.near else ()
        b.add(*(plate("TILT WING", "castiron", o, TOP, z0 + k * .060 * c - .010 * c, z0 + k * .060 * c + .010 * c, .003 * c if v.near else 0, holes=hole) for k in BOTH), tube("CYLINDER PIN", "steel", [(x, y, z0 - .076 * c), (x, y, z0 + .076 * c)], .020 * c, v.pick(14, 8, 5)))
        if v.near:                                                    # the web between the two arms, behind the cylinder's reach
            b.add(rbox("WING WEB", "castiron", (.016 * c, .16 * c, .104 * c), (.140 * c, e * .27 * c, z0), .003, 1))


def d_housing(v):
    """The turning gear in its housing, 0 = the tilt axis at the height it turns about: two eyes on the tilt pin, two wings for the cylinders, the worm beside it."""
    b, (s, c, kind) = Bench(v), v.sizes
    n = v.pick(48, 28, 9)
    b.add(revolve("TURNING GEAR", "castiron", [(0, .060 * c), (.120 * c, .060 * c), (.150 * c, .072 * c), (.196 * c, .080 * c), (.210 * c, .092 * c), (.210 * c, .112 * c), (.244 * c, .118 * c), (.248 * c, .123 * c), (.248 * c, .143 * c), (.243 * c, .149 * c), (0, .149 * c)] if v.near else [(0, .06 * c), (.17 * c, .06 * c), (.245 * c, .10 * c), (.245 * c, .149 * c), (0, .149 * c)], n, "x", 35))
    tilt_eyes(b, c)
    if v.near:
        bolts(b, .1185 * c, .228 * c, v.pick(16, 10, 0), .010 * c, back=True, a0=11.25)
        # the worm in its own round case along the gear's edge, its cap and its motor
        zw, xw = .232 * c, .121 * c
        b.add(cast(v, "WORM CASE", "castiron", [(rounded([(-.17 * c, zw - .065 * c), (.15 * c, zw - .065 * c), (.15 * c, zw + .050 * c), (-.17 * c, zw + .050 * c)], .045 * c, 5), FRONT, .087 * c, .146 * c)], .012 * c))
        b.add(revolve("WORM CAP", "castiron", [(0, 0), (.041 * c, 0), (.041 * c, .010 * c), (.034 * c, .018 * c), (0, .018 * c)], v.pick(24, 14, 6), "y", 35).moved(np.diag([1.0, -1.0, 1.0])).moved(t=(xw - .015 * c, -.169 * c, zw - .008 * c)))
        b.add(*(T.nut((xw - .015 * c + .030 * c * math.cos(a), -.187 * c - .0048 * c, zw - .008 * c + .030 * c * math.sin(a)), .006 * c, "y") for a in np.radians((45, 135, 225, 315))) if v.close else ())
        m = (xw - .015 * c, zw - .008 * c)
        b.add(revolve("TURN MOTOR", "castiron", [(0, .148 * c), (.041 * c, .148 * c), (.041 * c, .166 * c), (.036 * c, .170 * c), (.036 * c, .235 * c), (.030 * c, .244 * c), (0, .244 * c)], v.pick(24, 14, 6), "y", 35).moved(t=(m[0], 0, m[1])))
        b.add(rbox("MOTOR PORT", "castiron", (.030 * c, .048 * c, .026 * c), (m[0] - .040 * c, .205 * c, m[1]), .004 * c, 1))
        # the swivel in the middle: the block the hoses over the tilt come to
        b.add(*(rbox("HOSE UNION", "castiron", (.02 * c, .032 * s, .032 * s), (.060 * c, e * loop(kind) * s, 0), .003, 1) for e in BOTH))
        # a foot and a cover low on the other side, so that it is no bare disc
        b.add(rbox("GEAR COVER", "castiron", (.020 * c, .16 * c, .055 * c), (.096 * c, 0, -.225 * c), .010 * c, 2), *(T.nut((.106 * c - .021 * c, e * .058 * c, -.225 * c), .008 * c) for e in BOTH) if v.close else ())
    wings(b, c, kind)
    b.boxes.append(((.15 * c, .5 * c, .5 * c), (.075 * c, 0, 0)))
    return b.done()


# --------------------------------------------------------------------------------------------- what turns
def ports(b, s: float, y0: float, z: float) -> None:
    """Where the oil for the tool comes out: an arm to each side, just behind the pins the tool hangs on (``digger_tools.oil``)."""
    x, y, r = -T.OIL * s, .33 * s, .016 * max(s, .6)
    b.add(*(rbox("HOSE BRACKET", "castiron", (.03 * s, y - y0 * s, .05 * s), (x, e * (y + y0 * s) / 2, z), .003, 1) for e in BOTH), *(rbox("HOSE UNION", "castiron", (.034 * s, 3.4 * r, 3.4 * r), (x, e * y, z), .004, 1) for e in BOTH))


def holder(b, s: float, x: float, z: float, r: float) -> None:
    """Two pairs of lugs under a plate at ``x``, their bores where the stick's end and its link are: what is hung on with two pins hangs here."""
    v, k = b.v, bits(s)["ear"]
    b.add(rbox("ROTOR PLATE", "castiron", (.030 * s, .30 * s, k[1] + .10 * s), (x + .012 * s, 0, z), .010 * s, 2))
    ports(b, s, .14, z)
    for px, pz in ((0.0, 0.0), k):
        o = rounded([(x + .01 * s, pz - .085 * s), (px - .01 * s, pz - .066 * s), (px + .045 * s, pz - .052 * s), (px + .066 * s, pz), (px + .045 * s, pz + .052 * s), (px - .01 * s, pz + .066 * s), (x + .01 * s, pz + .085 * s)], .03 * s, v.pick(5, 2, 1))
        b.add(*(plate("ROTOR LUG", "castiron", o, SIDE, *sorted((e * .085 * s, e * .120 * s)), .004 * s if v.near else 0) for e in BOTH), pinned(v, "TOOL PIN", (px, 0, pz), .19 * s, .042 * s))


def d_rotor(v):
    """What turns: a flange on the gear and the holder for the next. 0 = its lower pin."""
    b, (s, c, kind) = Bench(v), v.sizes
    q = places(s, c)
    x, z = q["ring"] - q["out"], q["mid"]
    b.add(revolve("ROTOR", "steel", [(0, x), (.214 * c, x), (.222 * c, x + .006 * c), (.222 * c, x + .030 * c), (.214 * c, x + .036 * c), (.185 * c, x + .040 * c), (.165 * c, x + .078 * c), (0, x + .078 * c)] if v.near else [(0, x), (.21 * c, x), (.21 * c, x + .04 * c), (.17 * c, x + .078 * c), (0, x + .078 * c)], v.pick(48, 26, 8), "x", 35).moved(t=(0, 0, z)))
    holder(b, s, q["plate"] - q["out"], z, .042 * s)
    if v.near:
        bolts(b, x + .036 * c, .200 * c, v.pick(18, 10, 0), .0105 * c, z)
    b.boxes.append(((-x, .4 * c, .5 * s), (x / 2, 0, z)))
    return b.done()


def d_tongue(v):
    """Under a coupler that only tilts: from the tilt pin to the holder. 0 = the tilt axis, half way between the pins."""
    b, (s, c, kind) = Bench(v), v.sizes
    q = places(s, c)
    x, z = q["plate"] - q["tilt"], q["mid"]
    side = rounded([(.066 * c, -.215 * c), (.11 * c, -.24 * c), (x, -.24 * c), (x, .24 * c), (.11 * c, .24 * c), (.066 * c, .215 * c)], .03 * c, v.pick(5, 3, 1))
    top = rounded([(.066 * c, -.12 * c), (.13 * c, -.18 * c), (x, -.18 * c), (x, .18 * c), (.13 * c, .18 * c), (.066 * c, .12 * c)], .02 * c, v.pick(5, 3, 1))
    b.add(cast(v, "TILT BODY", "castiron", [(top, TOP, -.24 * c, .24 * c), (side, SIDE, -.19 * c, .19 * c)], .012 * c))
    tilt_eyes(b, c)
    wings(b, c, kind)
    m = Bench(v)
    holder(m, s, 0.0 - .09 * s, z, .042 * s)
    b.add(*(p.moved(t=(q["out"] - q["tilt"], 0, -z)) for p in m.done().parts))
    if v.near:
        b.add(*(rbox("HOSE UNION", "castiron", (.02 * c, .032 * s, .032 * s), (.060 * c, e * loop(kind) * s, 0), .003, 1) for e in BOTH))
        b.add(*(T.nut((.155 * c, e * .18 * c - (.0096 * c if e < 0 else 0), w * c), .012 * c, "y") for e in BOTH for w in (-.17, -.06, .06, .17)))
    b.boxes.append(((x, .34 * c, .46 * c), (x / 2, 0, 0)))
    return b.done()


# --------------------------------------------------------------------------------------------- the gripper under it
def d_cassette(v):
    """The gripper's box on the coupler's rear side. 0 = the pin above it."""
    b, (s,) = Bench(v), v.sizes
    z, h = GRIP_Z * s, .085 * s
    for e in BOTH:
        o = rounded([(-.14 * s, -.205 * s), (.06 * s, -.215 * s), (.17 * s, -.165 * s), (.215 * s, -.08 * s), (.18 * s, 0), (.215 * s, .08 * s), (.17 * s, .165 * s), (.06 * s, .215 * s), (-.14 * s, .205 * s)], .035 * s, v.pick(6, 3, 1))
        b.add(plate("GRIPPER PLATE", "castiron", o, TOP, z + e * h - .011 * s, z + e * h + .011 * s, .003 * s if v.near else 0))
        b.add(tube("GRIPPER PIN", "steel", [(.16 * s, e * .10 * s, z - h - .022 * s), (.16 * s, e * .10 * s, z + h + .022 * s)], .022 * s, v.pick(16, 10, 5)), tube("CYLINDER PIN", "steel", [(-.105 * s, e * .175 * s, z - h - .017 * s), (-.105 * s, e * .175 * s, z + h + .017 * s)], .012 * s, v.pick(12, 8, 5)))
        if v.near:
            b.add(boss("GRIPPER EYE", (.16 * s, e * .10 * s), .038 * s, z + h + .010 * s, z + h + .017 * s, v))
            b.add(*(T.nut((px * s, e * .05 * s, z + h + .011 * s), .010 * s, "z") for px in (-.07, .02)))
    b.add(rbox("GRIPPER BODY", "castiron", (.16 * s, .20 * s, 2 * h - .02 * s), (-.02 * s, 0, z), .020 * s, v.pick(3, 2, 1)))
    if v.near:                                                        # its valve and the two hoses from it to the cylinders
        b.add(rbox("GRIPPER VALVE", "castiron", (.05 * s, .10 * s, .07 * s), (-.125 * s, 0, z), .005 * s, 1))
        b.add(*(tube("HOSE", "black", [(-.135 * s, e * .03 * s, z + .030 * s), (-.150 * s, e * .045 * s, z + .055 * s), (-.150 * s, e * .11 * s, z + .056 * s), (-.125 * s, e * .150 * s, z + .030 * s)], .0085 * s, v.pick(10, 6, 3), spline=v.pick(5, 3, 0)) for e in BOTH))
    x1, z0 = .10 * s, bits(s)["ear"][1]
    b.add(*(plate("GRIPPER FOOT", "castiron", rounded([(-.02 * s, z0 + .03 * s), (x1, z0 + .03 * s), (x1 + .03 * s, z - h), (-.08 * s, z - h)], .02 * s, v.pick(4, 2, 1)), SIDE, *sorted((e * .160 * s, e * .19 * s)), .003 * s if v.near else 0) for e in BOTH))
    b.boxes.append(((.3 * s, .4 * s, .2 * s), (.05 * s, 0, z)))
    return b.done()


def d_finger(v):
    """The left finger, 0 = its pin, closed: it points on along the stick."""
    b, (s,) = Bench(v), v.sizes
    o = rounded([(-.035 * s, -.02 * s), (.03 * s, -.03 * s), (.16 * s, .0), (.36 * s, -.075 * s), (.44 * s, -.095 * s), (.44 * s, -.07 * s), (.30 * s, .03 * s), (.13 * s, .125 * s), (.075 * s, .13 * s), (.03 * s, .04 * s), (-.03 * s, .03 * s)], .018 * s, v.pick(6, 3, 1))
    hole = [circle(.215 * s, .024 * s, .017 * s, 16)] if v.near else ()
    b.add(*(plate("GRIPPER FINGER", "steel", o, TOP, e * .045 * s - .015 * s, e * .045 * s + .015 * s, .003 * s if v.near else 0, holes=hole) for e in BOTH), rbox("GRIPPER TIP", "steel", (.09 * s, .02 * s, .11 * s), (.385 * s, -.073 * s, 0), .004, 1), tube("GRIPPER BOSS", "steel", [(0, 0, -.065 * s), (0, 0, .065 * s)], .032 * s, v.pick(18, 10, 5)), tube("CYLINDER PIN", "steel", [(.10 * s, .105 * s, -.06 * s), (.10 * s, .105 * s, .06 * s)], .011 * s, v.pick(12, 8, 5)))
    if v.near:                                                        # ridges across the tip, a web between the two plates
        b.add(*(rbox("TIP RIDGE", "steel", (.008 * s, .008 * s, .10 * s), ((.352 + k * .022) * s, -.085 * s, 0), .002 * s, 1) for k in range(4)), rbox("FINGER WEB", "steel", (.10 * s, .018 * s, .064 * s), (.285 * s, -.020 * s, 0), .003, 1))
    b.boxes.append(((.45 * s, .1 * s, .11 * s), (.2 * s, 0, 0)))
    return b.done()


# --------------------------------------------------------------------------------------------- the thumb on the stick
def d_thumb_foot(v):
    b, (s,) = Bench(v), v.sizes
    b.add(*(plate("THUMB EAR", "body", rounded([(-.22 * s, .13 * s), (-.055 * s, -.03 * s), (0, -.055 * s), (.055 * s, 0), (.03 * s, .19 * s), (-.22 * s, .19 * s)], .03 * s, v.pick(5, 2, 1)), SIDE, *sorted((e * .075 * s, e * .10 * s)), .003 * s if v.near else 0) for e in BOTH), pinned(v, "THUMB PIN", (0, 0, 0), .20 * s, .035 * s))
    return b.done()


def d_thumb_ear(v):
    b, (s,) = Bench(v), v.sizes
    b.add(*(plate("CYLINDER EAR", "body", rounded([(-.09 * s, .13 * s), (-.045 * s, -.03 * s), (.045 * s, -.03 * s), (.09 * s, .13 * s)], .03 * s, v.pick(5, 3, 2)), SIDE, *sorted((e * .052 * s, e * .074 * s)), .003 * s if v.near else 0) for e in BOTH), pinned(v, "CYLINDER PIN", (0, 0, 0), .085 * s, .024 * s))
    return b.done()


def d_thumb(v):
    """Two bent tines with teeth on their inner side, folded back (-x). 0 = its pin."""
    b, (s,) = Bench(v), v.sizes
    top = [(.05 * s, .04 * s), (-.10 * s, .05 * s), (-.55 * s, .06 * s), (-1.02 * s, -.05 * s), (-1.05 * s, -.13 * s)]
    low = [(-.62 * s, -.07 * s), (-.30 * s, -.10 * s), (-.10 * s, -.07 * s), (.05 * s, -.04 * s)]
    o = rounded([*top, *low], .03 * s, v.pick(5, 3, 1))
    b.add(*(plate("THUMB", "castiron", o, SIDE, *sorted((e * .125 * s, e * .165 * s)), .004 * s if v.near else 0) for e in BOTH), *(tube("THUMB BAR", "castiron", [(x * s, -.13 * s, z * s), (x * s, .13 * s, z * s)], .028 * s, v.pick(14, 8, 5)) for x, z in ((-.10, .0), (-.50, -.005), (-1.0, -.095))))
    if v.near:                                                        # teeth where it closes against the bucket, a wear strip along each tine
        A, B = np.array([-.60, .0475]), np.array([-1.00, -.0455])
        u = (B - A) / np.linalg.norm(B - A)
        n = np.array([u[1], -u[0]])                                   # away from the stick's side: up
        for k in range(5):
            p = A + (B - A) * (k + .5) / 5
            t = [p - u * .030 - n * .006, p + u * .030 - n * .006, p + u * .010 + n * .034, p - u * .014 + n * .034]
            b.add(*(plate("THUMB TOOTH", "steel", [tuple(q * s) for q in t[::-1]], SIDE, *sorted((e * .131 * s, e * .159 * s)), 0) for e in BOTH))
    B = (-.24 * s * math.cos(math.radians(32)), -.24 * s * math.sin(math.radians(32)))
    b.add(*(plate("CYLINDER EAR", "castiron", rounded([(B[0] - .10 * s, -.07 * s), (B[0] - .03 * s, B[1] - .035 * s), (B[0] + .03 * s, B[1] - .035 * s), (B[0] + .10 * s, -.05 * s)], .02 * s, 3), SIDE, *sorted((e * .127 * s, e * .155 * s)), 0) for e in BOTH), tube("CYLINDER PIN", "steel", [(B[0], -.15 * s, B[1]), (B[0], .15 * s, B[1])], .022 * s, v.pick(12, 8, 5)))
    b.boxes.append(((1.05 * s, .33 * s, .14 * s), (-.5 * s, 0, 0)))
    return b.done()
