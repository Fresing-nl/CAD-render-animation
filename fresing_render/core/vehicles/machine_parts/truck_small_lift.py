"""Wheels, masts and what one sees of the drive of today's small forklifts (task 0891c)."""
from __future__ import annotations

import math

import numpy as np

from ..machine_arm import Move, Put
from ..machine_frame import Arm, Drive, Run, Shape
from . import _lift as L
from ._kit import Number, back_of
from ._lift import FLAT, FRONT, SIDE, TOP, K, bolt, both, cast, circle, drawn, ext, few, join, less, pin, plate_, rbox, rect, revolve, rounded, slab, soft, tube, turned    # noqa: F401
from .lift_mast import FREE, STAGES, Way, height, stand, tall
from .runs import four, three, tracks_of
from .truck_small import ears_y, mast_scale, mast_wide, tilt_rams


# --------------------------------------------------------------------------------------------- wheels
LUG = [(-.375, 1.005), (-.385, .56), (-.22, .15), (.13, .07), (.35, .19), (.375, .58), (.36, 1.005)]
AIR = [(-.30, 1.005), (-.36, .60), (-.40, .22), (-.20, .16), (.02, .20), (.08, .52), (.18, 1.005)]


def rim_of(v) -> float:
    return v.tyre_r * (.50 if v.tyre_r < .26 else .56)


WHEEL = (5600, 1450, 110)                                                # triangles


@drawn("wheel", limits=WHEEL)
def wheel(m, v):
    """The left wheel (the right one is its mirror image: no letters on it), its outer side +y: a solid tyre with heavy lugs or one with air, a pressed disc in its rim, a hub with its nuts."""
    R, W, rim = v.tyre_r, v.tyre_w, rim_of(v)
    air = v.tyre == "air"
    lug = AIR if air else LUG
    other = [(u + .5, -y) for u, y in lug[::-1]]
    n = 26 if air else 21 if R > .26 else 17
    m.add(K.tyre(R, W, rim, [(lug, 0), (other, 0)], n, (.016 if air else .021) * (R / .366) ** .5, crown=.060, bulge=.035 if air else 0))
    b, k = W / 2, rim / .205
    f = v.driven
    face = b * (.56 if f else .38)
    mat = "rim"
    X = lambda P: [(r * k, y) for r, y in P]                                                       # noqa: E731
    m.add(turned("RIM", mat, X([(.150, face - .012), (.176, face + .004), (.186, face + .012), (.190, b * .77), (.204, b * .84), (.212, b * .86), (.2135, b * .83), (.206, b * .77), (.196, b * .72), (.194, -b * .8), (.170, -b * .8), (.170, face - .03), (.150, face - .024)]), 44 if m.close else 24)) if m.near else None
    hub = (.128 if f else .112)
    m.add(turned("DISC", mat, X([(0, face - .010), (hub, face - .010), (hub + .010, face - .006), (.150, face - .006), (.156, face - .012), (.156, face - .03), (0, face - .03)]), 44 if m.close else 24 if m.near else 10, 15))
    if m.light:
        return
    if f:
        m.add(turned("HUB", "castiron", X([(0, face + .034), (.040, face + .034), (.052, face + .028), (.060, face + .012), (hub - .012, face + .004), (hub, face - .004), (hub, face - .02), (0, face - .02)]), 40), turned("HUB CAP", "zinc", X([(0, face + .038), (.012, face + .038), (.016, face + .035), (.016, face + .02), (0, face + .02)]), 20))
    else:
        m.add(turned("HUB", "castiron", X([(0, face + .050), (.034, face + .050), (.044, face + .044), (.050, face + .018), (.062, face + .010), (hub, face - .002), (hub, face - .02), (0, face - .02)]), 40))
    e = max(.72, k)
    nut = [revolve("WHEEL NUT", "zinc", [(.0, .024 * e), (.0075 * e, .024 * e), (.0085 * e, .022 * e), (.0085 * e, .016 * e), (.0145 * e, .015 * e), (.0165 * e, .012 * e), (.0165 * e, 0)], 6, "y", 20), revolve("WHEEL NUT", "zinc", [(0, .004), (.021 * e, .003), (.022 * e, 0)], 10)] if m.close else [revolve("WHEEL NUT", "zinc", [(.0, .018 * e), (.0165 * e, .018 * e), (.0165 * e, 0)], 6, "y", 20)]
    c = (.106 if f else .090) * k
    m.add(K.around([p.moved(t=(c, face - .006, 0)) for p in nut], (10 if R > .32 else 6) if f else 5))
    m.add(few(K.around([revolve("RIM HOLE", "dark", [(0, .0006), (.010 * k, .0006), (.010 * k, 0)], 14).moved(t=(.138 * k, face - .0058, 0))], 5, .3)), few([tube("VALVE", "seal", [(.164 * k, face - .004, .02 * k), (.168 * k, face + .016, .02 * k)], .0045, 8)]))


# --------------------------------------------------------------------------------------------- the mast
def way(v) -> Way:
    s, n = mast_scale(v), int(v.stages)
    deep, wall = .135 * s, .060 * s ** .7
    lift = v.height or 3.0
    fx, y, fz, mz, cr = tilt_rams(v)
    return Way(n, v.free, lift, s, deep, wall, mast_wide(v), min(v.width - .05, .88 + .075 * v.lifts), tilt=(0.0, v.tyre_r * .985), cylinders=(fx, y, fz, mz, cr), ears=round(ears_y(v), 4))


MOST = {2: 5.0, 3: 7.0}


def work(v):
    n, s, bad, free = int(v.stages), mast_scale(v), [], v.free
    if n > 2 and free == "small":
        bad.append(("Three sections always come with full free lift", ("free", "stages")))
        free = "full"
    lift = v.height
    if lift is None:
        lift = max(2.0, min(MOST[n], tall(v, n, free, s)))
    elif lift > MOST[n] + 1e-6:
        bad.append((f"{('Two', 'Three')[n - 2]} sections lift to at most {MOST[n]:g} m, not {lift:g}", ("height", "stages")))
    return {"height": round(float(lift), 3)}, bad


MOVES = (Move("lift", "Forks at", 0.0, 7.0, "m", .01, .08), Move("tilt", "Mast tilted back", -6.0, 9.0, "°", .5), Move("side", "Forks to the left", -.10, .10, "m", .01))


def joined_up(v, r, o):
    """What the forks' bars slide on, what the steered wheels turn on."""
    b, s = v.face - back_of(v), o.s
    y, c = (v.rear_w / 2 + .028, 0.0) if v.run == "truck_three" else (tracks_of(v)[1], v.clear - .012)
    for a, n in ((1, "l"), (-1, "r")):                                 # what each steered wheel turns on
        r.puts.append(Put("truck_knuckle", {"long": round(y - c, 3), "wide": round(max(.4 * v.rear_w - .080, .02), 3), "r": round(v.rear_r * .145, 3), "thick": round(v.rear_w / 2, 3), "part": int(v.run == "truck_three")},
                          "wheel_r" + n, (-v.wheelbase, a * y, v.rear_r * .985), "axle", (1, a)))
    r.puts.append(Put("truck_hooks", {"r": round(s, 3), "high": round(.46 * s, 3), "thick": round(.040 * s, 3), "wide": round(o.wide * .5, 3)}, "carriage", (b, 0.0, .05), "arm"))


@drawn("axle")
def knuckle(m, v):
    """What a steered wheel turns on and is turned by: the hub from its disc inwards and, beside the tyre, the steering plate whose round edge runs on the
    axle's end at every angle. 0 = the wheel's middle, -y = inwards."""
    m.add(tube("HUB", "castiron", [(0, -v.long - .030, 0) if v.part else (0, -v.thick - .040, 0), (0, v.wide, 0)], v.r, 18 if m.close else 12 if m.near else 4))
    if v.part or m.light:
        return
    R, y = v.long + .014, v.thick + .014
    a0 = math.asin(min(y / R, .95))
    arc = [(R * math.cos(a), -R * math.sin(a)) for a in np.linspace(a0, math.pi - a0, 26 if m.close else 14)]
    hole = [circle(q * R * .40, -(y + (R - y) * .42), (R - y) * .24, 14 if m.close else 8) for q in (1, -1)] if R - y > .08 else []
    m.add(slab("KNUCKLE PLATE", "castiron", arc, TOP, -.010, .010, .003 if m.close else 0, seg=1, holes=hole))


@drawn("arm")
def hooks(m, v):
    """The slides the forks' bars run on: 0 = their front, at the carriage's foot."""
    if m.light:
        return
    s, z, t = v.r, v.high, v.thick
    for y in (1, -1):
        for zz, h in ((.095 * s, .060 * s), (z - .072 * s, .050 * s)):
            m.add(rbox("FORK BAR SLIDE", "greased", (t * .40, v.wide * .28, h), (-t * .88, y * v.wide * .36, zz), .003, 1))


def rig(v, base):
    o = way(v)
    r = stand(v, base, o)
    joined_up(v, r, o)
    back, w = 7.0 if v.lifts < 2.01 else 8.0, .09 if o.s < 1.1 else .04
    r.moves = [Move("lift", "Forks at", 0.0, o.lift, "m", .01, .08), Move("tilt", "Mast tilted back", -5.0, back, "°", .5), Move("side", "Forks to the left", -w, w, "m", .01)]
    return r


# --------------------------------------------------------------------------------------------- the drive
@drawn("drive")
def battery(m, v):
    """The charging socket behind its flap, low on the left cover."""


@drawn("drive")
def diesel(m, v):
    """Its exhaust ends in the counterweight, low on the right."""


@drawn("drive")
def gas(m, v):
    """The bottle lies across the counterweight in a cradle that swings out: two straps with their toggles, collar, valve, hose to the hood."""
    bottle(m, v.bottle)


def bottle(m, at, r=.150, h=.27, mat="alu"):
    x, y, z = at
    zc = z + r + .042
    t = np.linspace(0, .5 * math.pi, 13 if m.close else 6)                          # its ends are flat bowls
    low = [(r * math.sin(a), -h + .030 - .085 * math.cos(a)) for a in t]
    top = [(r * math.cos(a), h - .045 + .092 * math.sin(a)) for a in t if r * math.cos(a) > .036]
    prof = [*low, *top, (.034, h + .046), (.034, h + .066), (0, h + .066)]
    m.add(turned("GAS BOTTLE", mat, prof, 60 if m.close else 26 if m.near else 9).moved(t=(x, y, zc)))
    for s in (-.165, .130):
        if m.light:
            m.add(rbox("BOTTLE CRADLE", "blackpaint", (.30, .04, .10), (x, y + s, z + .05), 0, 0))
            continue
        t = np.radians(np.linspace(-32, -148, 30 if m.close else 12))
        o = [(x - .155, z), (x + .155, z), (x + .150, z + .108), *[(x + (r + .003) * math.cos(c), zc + (r + .003) * math.sin(c)) for c in t], (x - .150, z + .108)]
        m.add(slab("BOTTLE CRADLE", "blackpaint", rounded(o, [.012, .012, .008, *[0] * len(t), .008], 4), SIDE, y + s - .022, y + s + .022, .0035))
        a = np.radians(np.linspace(-14, 194, 40 if m.close else 18))
        m.add(K.bar("BOTTLE STRAP", "steel", np.stack([x + (r + .0032) * np.cos(a), 0 * a + y + s, zc + (r + .0032) * np.sin(a)], 1), [(-.0015, -.017), (.0015, -.017), (.0015, .017), (-.0015, .017)], np.stack([np.cos(a), 0 * a, np.sin(a)], 1)))
        m.add(rbox("BOTTLE TOGGLE", "zinc", (.016, .026, .075), (x - r - .010, y + s, zc + .012), .003, 1), few([tube("BOTTLE TOGGLE", "zinc", [(x - r - .012, y + s - .016, zc + .052), (x - r - .012, y + s + .016, zc + .052)], .004, 8)]))
    if m.light:
        return
    m.add(slab("BOTTLE BASE", "blackpaint", rounded([(x - .16, y - .215), (x + .16, y - .215), (x + .16, y + .180), (x - .16, y + .180)], .02, 4), TOP, z - .004, z + .006, .002))
    # the collar round the valve, open below
    a = np.radians(np.linspace(-50, 230, 36 if m.close else 14))
    q = [(math.cos(t), 0, math.sin(t)) for t in a]
    m.add(K.bar("BOTTLE COLLAR", "alu", [(x + .098 * c, y + h + .070, zc + .098 * s_) for c, _0, s_ in q], [(-.002, -.050), (.002, -.050), (.002, .050), (-.002, .050)], np.array(q)))
    m.add(tube("BOTTLE VALVE", "brass", [(x, y + h + .06, zc), (x, y + h + .105, zc)], .014, 16), rbox("BOTTLE VALVE", "brass", (.030, .030, .044), (x, y + h + .092, zc), .005, 1), turned("BOTTLE VALVE", "gasred", [(0, .016), (.018, .016), (.024, .012), (.024, .0), (0, 0)], 20).moved(L.UP, (x, y + h + .092, zc + .022)))
    m.add(K.hose([(x + .014, y + h + .092, zc), (x + .075, y + h + .100, zc - .005), (x + .150, y + h + .060, zc - .070), (x + .178, y + h - .02, z + .035), (x + .185, y + h - .05, z + .0)], .0085, mat="hose"))


ASKED = ("lifts", "face", "arm_wide", "width", "tyre_r", "floor", "top", "door", "nose", "run", "clear", "wheelbase", "rear_r", "rear_w", "tyre_w", "steer")
ROWS = ("wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w", "steer")
FIELDS = (STAGES, FREE, Number("height", "Lifts to", 2.0, 7.0, .05))
MODULES = (
    Shape("truck_wheel", "Forklift wheel", wheel, budget=WHEEL, asks=("tyre_r", "tyre_w", "tyre", "driven")),
    Shape("truck_knuckle", "Steered hub with its plate", knuckle, asks=("long", "wide", "r", "thick", "part")),
    Shape("truck_hooks", "Slides of the forks' bars", hooks, asks=("r", "high", "thick", "wide")),
    Run("truck_four", "Four wheels", None, asks=ROWS, wheels=four, steers=("rear",), angle={"rear": 80.0}, wheel="truck_wheel", second="truck_wheel", beam=False),
    Run("truck_three", "Three wheels, the rear pair together", None, asks=ROWS, wheels=three, steers=("rear",), angle={"rear": 85.0}, most=2.0, pair=True, wheel="truck_wheel", second="truck_wheel", beam=False),
    Arm("truck_mast", "Mast", None, asks=ASKED, work=work, rig=rig, moves=MOVES, high=lambda v: height(way(v)), wide=.50, gives=("lifts_forks",), stands={"half": {"lift": .5}, "up": {"lift": 1.0}}, fields=FIELDS),
    Drive("truck_battery", "Battery", battery, gives=("battery",)), Drive("truck_diesel", "Diesel", diesel, gives=("engine",)), Drive("truck_gas", "Gas", gas, asks=("bottle",), gives=("engine", "bottle")))
