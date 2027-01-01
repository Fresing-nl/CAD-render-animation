"""What one walks with in a warehouse (task 0891c): pallet trucks by hand, walked, ridden, their tiller, their forks that lift a hand's width; the stacker's
body is ``stacker.py``'s. Sizes: ``tasks/0891/REF-machines.md`` c."""
from __future__ import annotations

import math

import numpy as np

from .. import goods
from ..machine_arm import Move, Node, Put, Rig
from ..machine_frame import Arm, Body, Field, Mount, Number, Option, Place, Run, Shape, Tool                       # noqa: F401
from . import _lift as L
from ._kit import back_of
from ._lift import FLAT, FRONT, SIDE, TOP, K, arc, bolt, circle, cover, drawn, ext, few, less, pin, plate_, rbox, rect, revolve, rounded, shell, slab, soft, tube, turned              # noqa: F401

ASKS = ("wheelbase", "width", "rear", "nose", "deck", "under", "rear_r", "rear_w", "lifts", "face", "top")
UPX = np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]])       # a piece along z laid along x
HIGH = .085                                                     # the forks' upper side, down


def Rz(deg):
    return L.turn_z(deg)


def round_plan(x, r, x1, n=40, c=0.0):
    """From above: straight at x1 (its corners round with ``c``), a half circle round the drive wheel at x."""
    if c and not K.light():
        turn = arc(x, 0, r, 90, 270, n)
        return rounded([(x1, -r), (x1, r), *turn], [c, c, *[0] * len(turn)], 8)
    return np.concatenate([[(x1, -r), (x1, r)], arc(x, 0, r, 90, 270, n if not K.light() else 8)])


# --------------------------------------------------------------------------------------------- the tiller
def tiller_marks(x, z, long):
    """How far a tiller reaches, for the size: its head's rear, front and top."""
    return [("tiller", (x + d, 0.0, z + long + u)) for d, u in ((-.16, -.115), (0.0, .01), (.10, -.03))]


def tiller_nodes(base, x, reach, z, long, rest=8.0):
    """The head that turns with the drive wheel at ``x`` and the tiller on its pin, ``reach`` behind it at height ``z``."""
    at = (x - reach, 0.0, z)
    return [Node("tiller_foot", "Tiller, steering", base, (x, 0.0, z), "z", lambda p, q: p.get("steer", 0.0)), Node("tiller", "Tiller", "tiller_foot", at, "y", lambda p, q: p["tiller"])], \
        [Put("tiller", {"long": round(long, 3), "wide": .062, "part": 0, "r": round(reach, 3)}, "tiller", at, "arm"), Put("tiller", {"long": round(long, 3), "wide": .062, "part": 1, "r": round(reach, 3)}, "tiller_foot", at, "arm")], \
        Move("tiller", "Tiller down", 0.0, 82.0, "°", 1.0, rest)


@drawn("arm")
def tiller(m, v):
    """``part`` 0 the tiller itself, upright, its pin at 0; 1 what holds the pin."""
    w, h = v.wide, v.long
    if v.part == 1:
        m.add(rbox("TILLER FOOT", "blackpaint", (.064, .110, .044), (.034 + .032, 0, 0), .006, 1))
        m.two(slab("TILLER FOOT", "blackpaint", np.concatenate([arc(0, 0, .028, 90, 270, 12), [(.075, -.022), (.075, .022)]]), SIDE, w / 2 + .004, w / 2 + .015, .003))
        if m.near:
            m.add(pin((0, -w / 2 - .019, 0), (0, w / 2 + .019, 0), .011))
        return
    a = math.radians(24)
    top = np.array([0, 0, h - .16])
    if m.near:
        o = soft([(-.024, -.028), (.026, -.028), (.026, .05), (.020, h - .20), (-.004, h - .10), (-.034, h - .09), (-.024, h - .22)], [.02, .02, .05, .25, .04, .03, .25])
        m.add(slab("TILLER", "blackpaint", o, SIDE, -w / 2, w / 2, .010))
        m.two(slab("TILLER COVER", "plastic", soft([(-.0245, .10), (.0265, .10), (.0225, h - .26), (-.0245, h - .26)], .012), SIDE, w / 2 - .002, w / 2 + .003, .002))
        m.add(few([tube("HOSE", "hose", [(.03, .012, .02), (.034, .012, .20), (.030, .010, .34)], .006, 8)]))
    else:
        m.add(rbox("TILLER", "blackpaint", (.045, w, h - .10), (0, 0, (h - .16) / 2), 0, 0))
    m.box(-.03, .03, w / 2, 0, h - .10), m.box(-.10, .07, .17, h - .13, h - .05)
    X, Z = np.array([-math.sin(a), 0, math.cos(a)]), np.array([math.cos(a), 0, math.sin(a)])
    F = np.stack([X, np.cross(Z, X), Z], 1)
    m.add([p.moved(F, top + X * .085) for p in L.tiller_head()])


# --------------------------------------------------------------------------------------------- forks of bent sheet
@drawn("tool")
def forks(m, v):
    """Two forks of bent sheet, open below, their heel at x = 0, ``sizes`` = (length, width, height, between their middles); ``part`` 2 = in the machine's colour."""
    long, w, h, gap = v.sizes
    t, tip = .006, .118
    mat = "body" if v.part == 2 else "greypaint"
    y0 = gap / 2
    low = h - .058
    if m.light:
        m.two(rbox("FORK", mat, (long, w, h - low), (long / 2, y0, (h + low) / 2), 0, 0))
        m.box(0, long, w / 2, low, h, y0), m.box(0, long, w / 2, low, h, -y0)
        return
    out = rounded([(y0 - w / 2, low), (y0 - w / 2, h), (y0 + w / 2, h), (y0 + w / 2, low)], [0, .014, .014, 0], 6 if m.close else 3)
    inn = rounded([(y0 - w / 2 + t, low), (y0 - w / 2 + t, h - t), (y0 + w / 2 - t, h - t), (y0 + w / 2 - t, low)], [0, .009, .009, 0], 4 if m.close else 2)
    m.two(slab("FORK", mat, np.concatenate([out, inn[::-1]]), FRONT, 0, long - tip, .0015))
    nose = [(soft([(long - tip - .004, y0 - w / 2 + .0005), (long - .06, y0 - w / 2 + .006), (long - .004, y0 - w * .22), (long - .004, y0 + w * .22), (long - .06, y0 + w / 2 - .006), (long - tip - .004, y0 + w / 2 - .0005)], [0, .06, .03, .03, .06, 0]), TOP, 0, 1, .0),
            (soft([(long - tip - .004, low + .004), (long - .05, low + .006), (long - .004, low + .020), (long - .012, h - .010), (long - tip * .7, h), (long - tip - .004, h)], [0, .03, .010, .010, .06, 0]), SIDE, -9, 9, .0)]
    m.two(shell("FORK TIP", mat, nose, .008, h=.0065, even=1))
    m.two(few([slab("FORK RUB", "worn", soft([(long * .30, y0 - w * .30), (long * .84, y0 - w * .24), (long * .86, y0 + w * .10), (long * .34, y0 + w * .22)], .03), TOP, h, h + .0004, 0)]))
    m.two(few([slab("FORK MARK", "signal", rect(long - .80 - .006, y0 - w * .42, long - .80 + .006, y0 + w * .42, 0, 1), TOP, h, h + .0006, 0)]))
    if v.part == 1:                                                   # up a carriage: a heel that stands on the fork and hangs on the bars
        b = v.r
        m.two(slab("FORK HEEL", mat, rounded([(-b, h - .004), (.055, h - .004), (.004, h + .070), (.004, h + .30), (-b, h + .30)], [.003, .02, .03, .02, .003], 5), SIDE, y0 - w * .36, y0 + w * .36, .003))
    for s in L.BOTH:
        m.box(0, long, w / 2, low, h, s * y0)


@drawn("arm")
def rocker(m, v):
    """The two plates that press a load roller down, their hinge at 0, the roller ``long`` further on."""
    r, w = v.r, v.wide / 2
    if m.light:
        return
    m.two(slab("ROLLER ROCKER", "zinc", np.concatenate([arc(0, 0, r * .42, 90, 270, 8), arc(v.long, 0, r * .42, -90, 90, 8)]), SIDE, w + .003, w + .009, .001))
    m.add(tube("ROLLER ROCKER PIN", "steel", [(0, -w - .012, 0), (0, w + .012, 0)], .008, 10))


# --------------------------------------------------------------------------------------------- lifting a hand's width
def lift_rig(v, base, *, frame, steer_r=0.0, tiller_=None, kind=1):
    """The forks with their frame on one slide; rollers' rockers; a tiller when there is one."""
    y = v.arm_wide / 2
    nodes = [Node("lift", "Forks", base, (v.face, 0.0, HIGH), "slide", lambda p, at: p["lift"])]
    x = v.tyre_r * .985
    hinge = (-.150, HIGH - .022)

    def down(p, at):
        return -math.degrees(math.atan2(hinge[1] + p["lift"] - x, .150))
    puts = [Put(frame, {"wide": round(v.width, 3), "high": round(v.deck, 3), "long": round(v.face - v.nose, 3), "r": round(v.lifts, 2), "bend": round(v.arm_wide, 3)}, "lift", (v.face, 0.0, 0.0), "arm")]
    for s, t in ((1, "l"), (-1, "r")):
        nodes.append(Node(f"rocker_{t}", "Load roller's rocker", "lift", (hinge[0], s * y, hinge[1]), "y", down))
        puts.append(Put("roller_rocker", {"long": .165, "r": round(v.tyre_r, 4), "wide": round(v.tyre_w, 3)}, f"rocker_{t}", (hinge[0], s * y, hinge[1]), "arm"))
    moves = [Move("lift", "Forks up", 0.0, .125, "m", .005, .04)]
    if tiller_:
        n, p, mv = tiller_nodes(base, *tiller_)
        nodes += n
        puts += p
        moves.append(mv)
    marks = [("lift", (v.face, 0.0, v.deck))]
    if tiller_:
        x_, reach, z, long = tiller_
        marks += tiller_marks(x_ - reach, z, long)
    return Rig(moves, nodes, puts, head=("lift", (v.face, 0.0, 0.0)), marks=marks)


@drawn("arm")
def heel(m, v):
    """The upright frame at the forks' heel with the battery on it (``high``), x = 0 its front, ``long`` = to the drive's cover; ``bend`` = between the forks' middles."""
    w, h, d = v.wide, v.high, v.long
    half = min(w / 2, v.bend / 2 + .10)
    side = [(-d + .004, .05), (0, .035), (0, h - .06), (-.035, h), (-d + .004, h)]
    m.add(shell("BATTERY BOX", "body", [(rounded(side, [.01, .01, .03, .05, .01], 6), SIDE, -half, half), (soft([(-half, .03), (half, .03), (half, h), (-half, h)], [.02, .02, .05, .05]), FRONT, -2, 2)], .016))
    if m.near:
        m.add(slab("LOAD GUARD", "blackpaint", rounded([(-half + .03, .13), (half - .03, .13), (half - .03, h - .10), (-half + .03, h - .10)], .03, 5), FRONT, -.002, .006, .003),
              slab("BATTERY LID", "plastic", rounded([(-d + .012, -half + .03), (-.045, -half + .03), (-.045, half - .03), (-d + .012, half - .03)], .02, 4), TOP, h - .004, h + .008, .004))
        m.two(few([slab("HANDLE POCKET", "dark", rect(-d * .72, h - .15, -d * .28, h - .11, .016, 4), SIDE, half - .0005, half + .001, 0)]), L.seam((-d + .01, half + .0005, .16), (-.02, half + .0005, .16), (0, 1, 0)))
    m.box(-d, 0, half, .04, h)


# --------------------------------------------------------------------------------------------- the drive's cover
def places(v):
    """x of the drive wheel, the cover's radius round it, its front, its height."""
    return -v.wheelbase, v.width / 2 - .004, v.nose, v.deck


SLOT = .066                                                     # between the skirt and the cover: the tiller's foot swings round in it


def skirt(v):
    """The skirt's upper side; the cover begins ``SLOT`` higher."""
    return round(2 * v.rear_r + .032, 3)


def base(m, x, r, x1, z0=.045, slot=SLOT):
    """The chassis round the drive wheel: a skirt with the wheel in the middle and a castor to each side, the drum the tiller swings round."""
    z1 = skirt(m.v)
    m.add(shell("CHASSIS", "greypaint", [(round_plan(x, r, x1), TOP, z0, z1)], .014, holes=[(circle(x, 0, m.v.rear_r + .020, 32), TOP, -1, z1 - .024, .006)]))
    if slot:
        m.add(slab("CHASSIS DRUM", "blackpaint", round_plan(x, r - .055, x1 - .004), TOP, z1 - .004, z1 + slot + .006, 0))
    if m.near:
        for s in L.BOTH:
            y = r - .085
            m.add(turned("CASTOR", "poly_black", [(0, -.020), (.040, -.020), (.045, -.015), (.045, .015), (.040, .020), (0, .020)], 30).moved(t=(x - .02, s * y, .045)))


def buttons(m, x, y, z):
    """The red knob that stops everything, the key, on a sloping top."""
    if m.near:
        m.add(revolve("STOP RING", "signal", [(0, .004), (.026, .004), (.028, 0), (0, 0)], 26, "z").moved(t=(x, y, z)), revolve("STOP KNOB", "gasred", [(0, .034), (.017, .033), (.021, .028), (.014, .020), (.011, .004), (0, .004)], 24, "z").moved(t=(x, y, z)),
              few([revolve("KEY", "zinc", [(0, .006), (.010, .006), (.012, 0)], 16, "z").moved(t=(x, y - .075, z)), rbox("KEY", "plastic", (.024, .006, .018), (x, y - .075, z + .014), .002, 1)]))


@drawn("body")
def walked(m, v):
    """The electric pallet truck one walks in front of: a round cover, a dark skirt, a groove for the tiller."""
    x, r, x1, h = places(v)
    base(m, x, r, x1 - .004)
    X0 = x - r
    z0 = skirt(v) + SLOT
    side = soft([(X0, z0), (x1 - .004, z0), (x1 - .004, h), (x - .05, h), (x - r * .62, h - .034), (X0 + .055, h - .16), (X0, z0 + .12)], [.036, .036, .036, .30, .30, .40, .40], 2)
    m.add(shell("DRIVE COVER", "body", [(round_plan(x, r - .001, x1 - .004, c=.036), TOP, 0, 3), (side, SIDE, -2, 2)], .028))
    if m.near:
        z = h + .001
        m.add(slab("COVER TOP", "plastic", soft([(x + .045, -r + .075), (x1 - .03, -r + .055), (x1 - .03, r - .055), (x + .045, r - .075)], .035), TOP, h - .010, h + .007, .005))
        buttons(m, x + .09, r - .13, z + .005)
        m.add(L.screen((x + .10, 0, h + .022), (-.35, 0, 1), .12, .075), few([slab("CLIP TRAY", "dark", rect(x + .065, -r + .085, x1 - .045, -.075, .012, 4), TOP, h + .006, h + .0075, 0)]))
        L.badge(m, (X0 + .052, 0, h - .155), (-1, 0, .62), .040)
        for s in L.BOTH:
            m.add(L.seam((x + .01, s * (r - .001), z0 + .05), (x1 - .012, s * (r - .001), z0 + .05), (0, s, 0)))
        rows = [("FR T%d" % round(v.lifts * 10), .032, ((x + x1) / 2 - .024, s * (r - .001), z0 + .16), (0, s, 0)) for s in L.BOTH] + [("warn", .038, ((x + x1) / 2 + .035, r - .001, z0 + .022), (0, 1, 0))]
        L.signs(m, rows)
    m.box(X0, x1, r, .05, h)


def rows(v):
    """Load rollers in the forks, one driven wheel that steers."""
    return [(0.0, (dict(v.n)["over"] - .165) / 2, True, False, False, False), (-v.wheelbase, 0.0, False, True, True, False)]


def walk_rig(v, b):
    x, r, _x1, h = places(v)
    return lift_rig(v, b, frame="pallet_heel", tiller_=(x, r + .040, skirt(v) + SLOT / 2, 1.00))


# --------------------------------------------------------------------------------------------- the forks as a tool: what one carries on them
def tool_size(v):
    long = v.long or round(.17 - v.face, 3)                           # its tips just past the rollers
    return (long, .165 if v.lifts < 1.95 else .175, HIGH, round(v.arm_wide, 3))


def fork_rig(v, base, at):
    from ..machine_tools._kit import load_put, plus
    s = tool_size(v)
    z = 0.0 if v.load == "none" else max(HIGH - (goods.GOODS[v.load].pocket or 0.0), -.10)
    return Rig([], [], [Put("sheet_forks", {"part": 1 if v.top > 1.6 else 2 if v.deck < .5 else 0, "sizes": s, "r": round(back_of(v) - .001, 3)}, base, tuple(at), "tool"), *load_put(v, base, plus(at, .012, 0.0, z))])


def fork_fits(v):
    long = v.long or .17 - v.face
    tip = v.face + long
    return [] if -1e-6 <= tip - .099 and tip <= .50 else [(f"The rollers sit in the tips of this truck's forks: they are {.17 - v.face:.2f} m long, no other length fits it", ("long",))]


def fork_box(v):
    long, w, h, gap = tool_size(v)
    lo, hi = (0.0, -gap / 2 - w / 2, h - .058), (long, gap / 2 + w / 2, h)
    if v.load != "none":
        a, b, c = goods.GOODS[v.load].size
        hi = (max(hi[0], a + .012), max(hi[1], b / 2), h + c)
        lo = (lo[0], -hi[1], -.02)
    return lo, hi


MOVES = (Move("lift", "Forks up", 0.0, .125, "m", .005, .04), Move("tiller", "Tiller down", 0.0, 82.0, "°", 1.0, 8.0))
STANDS = {"half": {"lift": .5}, "up": {"lift": 1.0}, "out": {"lift": 1.0, "tiller": .6}}
AA = ("lifts", "face", "nose", "arm_wide", "width", "deck", "tyre_r", "tyre_w", "wheelbase", "rear_r")

MODULES = (
    Body("pallet_walk", "Pallet truck, walked", walked, asks=ASKS),
    Run("pallet_wheels", "One wheel that drives and steers, rollers in the forks", asks=("wheelbase", "n"), wheels=rows, steers=("rear",), angle={"rear": 80.0}, wheel="poly_wheel", beam=False),
    Arm("pallet_lift", "Lifts a hand's width", None, asks=AA, rig=walk_rig, moves=MOVES, high=lambda v: max(v.deck, skirt(v) + SLOT / 2 + 1.02), wide=.30, gives=("lifts_forks",), stands=STANDS),
    Shape("tiller", "Tiller", tiller, asks=("long", "wide", "part", "r")), Shape("roller_rocker", "Load roller's rocker", rocker, asks=("long", "r", "wide")), Shape("pallet_heel", "Battery on the forks", heel, asks=("wide", "high", "long", "r", "bend")),
    Shape("sheet_forks", "Forks of bent sheet", forks, asks=("sizes", "part", "r")),
    Tool("pallet_forks", "Forks for pallets", None, carried="level", heads=("carriage",), rig=fork_rig, box=fork_box, fits=fork_fits, asks=("lifts", "arm_wide", "face", "deck", "top"), takes=(0.0, 3.1),
         fields=(Number("long", "Length of the forks", .80, 2.4, .05), Field("load", "Carries", (Option("none", "Nothing", 4), *(Option(i, goods.GOODS[i].label, goods.GOODS[i].often) for i in ("pallet", "cartons", "bags", "drums")))))))
