"""The four-way forklift for long loads (task 0891c): three wheels that all turn a quarter round, so it drives ahead and sideways; two decks the load rests
on, between them a mast that slides out ahead; engine and driver in the corners behind.

**Ahead = the way its forks look** (+x), as with every other forklift: size, ranges and hits are the frame's own. Driving sideways through a narrow aisle =
all wheels at 90° (``steer`` "crab": all wheels alike). ``Plan.face`` = the forks' front face, slid in."""
from __future__ import annotations

import numpy as np

from ..machine_arm import Move
from ..machine_frame import Arm, Body, Mount, Place, Run, Shape
from . import _lift as L
from ._kit import Number
from ._lift import FRONT, SIDE, TOP, K, bolt, drawn, few, rbox, rect, rounded, slab, soft, tube, turned
from .lift_mast import Way, height
from .side_loader import _mirror, across, air_wheel, cabin, long_rails, tow_pin

ASKS = ("wheelbase", "width", "rear", "nose", "floor", "deck", "top", "under", "tyre_r", "tyre_w", "rear_r", "rear_w", "face", "lifts", "n")


def lines(v) -> dict:
    n = dict(v.n)
    y, D, s = v.width / 2, v.deck, max(.75, (v.lifts / 3.5) ** .45)
    wide = .62 + .03 * v.lifts
    gh = (wide + .06) / 2 + .125
    back = v.face - .048 - .225 * s                                   # the mast's back, slid in
    return {"y": y, "D": D, "s": s, "wide": wide, "plate": wide + .06, "gh": gh, "back": back, "xb": back - .30, "rail": D - .245, "reach": np.floor(100 * min(n["reach"], v.nose - back - .150)) / 100, "yw": y - n["w1"] / 2 - .035, "xc": v.face - .055,
            "ra": float(np.hypot(v.rear_r, v.rear_w / 2 + .05)) + .02}


# --------------------------------------------------------------------------------------------- a wheel in its fork
def fork(m, r, w, drive):
    """What a wheel that turns right round hangs in: a leg on its inner side, a round plate on top of it, a motor in the hub."""
    y, t, z = -w / 2 - .030, .022, r + .030
    if m.light:
        m.add(rbox("WHEEL FORK", "blackpaint", (r * .7, .03, r + .03), (0, y, (r + .03) / 2), 0, 0))
        return
    leg = rounded([(-r * .26, -r * .24), (r * .26, -r * .24), (r * .46, z), (-r * .46, z)], [r * .24, r * .24, .004, .004], 5)
    m.add(slab("WHEEL FORK", "blackpaint", leg, SIDE, y - t / 2, y + t / 2, .005),
          slab("WHEEL FORK", "blackpaint", rounded([(-r * .46, y - t / 2), (r * .46, y - t / 2), (r * .46, .0), (r * .30, w * .42), (-r * .30, w * .42), (-r * .46, 0)], [.002, .002, .05, .06, .06, .05], 5), TOP, z - .004, z + .018, .004),
          turned("SLEWING RING", "castiron", [(0, .046), (r * .44, .046), (r * .46, .040), (r * .46, .016)], 28).moved(L.UP, (0, 0, z)),
          turned("WHEEL MOTOR", "blackpaint", [(0, .0), (r * .30, 0), (r * .32, -.01), (r * .32, -.05 - .05 * drive), (r * .24, -.07 - .05 * drive), (0, -.07 - .05 * drive)], 24).moved(t=(0, y + t / 2, 0)))
    if m.close:
        for a in range(6):
            q = np.radians(a * 60 + 30)
            m.add(bolt((r * .22 * np.cos(q), y - t / 2 - .0005 + 0, r * .22 * np.sin(q)), (0, -1, 0), .010) if not drive else None)
        m.add(tube("WHEEL HOSE", "hose", L.bent([(-r * .20, y - .045, -.02), (-r * .34, y - .045, r * .5), (-r * .22, y - .02, z + .006)], .05, 5), .009, 8), tube("WHEEL HOSE", "hose", L.bent([(-r * .10, y - .045, .04), (-r * .22, y - .045, r * .55), (-r * .12, y - .02, z + .006)], .05, 5), .009, 8))


@drawn("wheel")
def wheel(m, v):
    r, w = v.tyre_r, v.tyre_w
    air_wheel(m, v, "solid", mat="wheelpaint", rim=.62, dish=.42, nuts=8 if r > .27 else 6, hub=.44)
    fork(m, r, w, bool(v.driven))


# --------------------------------------------------------------------------------------------- the frame, decks, hood
@drawn("body")
def chassis(m, v):
    q = lines(v)
    y, D, gh, u, X1, X0, xb, xc, yw, ra = q["y"], q["D"], q["gh"], v.under, v.nose, v.rear, q["xb"], q["xc"], q["yw"], q["ra"]
    H, R, wb = D - .050, v.tyre_r, v.wheelbase                         # the frame's upper side
    fr = float(np.hypot(R, v.tyre_w / 2 + .05)) + .025                 # the room a front wheel needs to turn
    zt = 2 * R + .075                                                  # over a front wheel with its ring
    for s in L.BOTH:
        F = lambda o: [(a, s * b) for a, b in o]                         # noqa: E731,B023
        # the beam beside the mast from end to end, the box behind the front wheel, its rounded corner behind
        out = F([(-fr, gh + .015), (-fr, y - .004), (X0, y - .004), (X0, ra), (xb - .04, ra), (xb - .04, gh + .015)])
        o = rounded(out, [.004, .03, .16, .04, .02, .004], 12 if m.close else 6)
        if s > 0:                                                     # a niche with steps up to the cab
            a, b = xc - .44, xc - .92
            out = F([(-fr, gh + .015), (-fr, y - .004), (a, y - .004), (a, y - .17), (b, y - .17), (b, y - .004), (X0, y - .004), (X0, ra), (xb - .04, ra), (xb - .04, gh + .015)])
            o = rounded(out, [.004, .03, .012, .012, .012, .012, .16, .04, .02, .004], 12 if m.close else 6) if m.near else o
        m.add(slab("FRAME BOX", "greypaint", o, TOP, u + .02, H, .010))
        if s > 0 and m.near:
            m.add(rbox("STEP", "blackpaint", (a - b, .170, .020), ((a + b) / 2, y - .088, u + .11), .004, 1), few([rbox("STEP TOOTH", "zinc", (.012, .140, .006), (x, y - .088, u + .122), .001, 1) for x in np.linspace(b + .03, a - .03, 10)]),
                  rbox("STEP", "blackpaint", (a - b, .170, .020), ((a + b) / 2, y - .088, H - .010), .004, 1), few([rbox("STEP TOOTH", "zinc", (.012, .140, .006), (x, y - .088, H + .002), .001, 1) for x in np.linspace(b + .03, a - .03, 10)]))
        m.add(slab("FRAME BEAM", "greypaint", rounded([(xb - .05, u), (X1 - .012, u), (X1 - .012, H), (xb - .05, H)], [.004, .10, .004, .004], 14 if m.close else 5), SIDE, *sorted((s * gh, s * (gh + .030))), .004))
        m.add(tube("WHEEL PIVOT", "castiron", [(0, s * yw, 1.985 * R + .006), (0, s * yw, zt)], .030, 12))
        # over the front wheel: the plate its ring turns in, and the deck's edge round it
        m.add(rbox("WHEEL PLATE", "chassis", (fr + X1 - .01, y - gh - .03, H - zt), ((X1 - .01 - fr) / 2, s * (gh + y) / 2, (H + zt) / 2), .004, 1))
        if m.near:
            m.add(turned("WHEEL RING", "castiron", [(0, .0), (R * .52, 0), (R * .52, .014), (0, .014)], 40).moved(L.UP, (0, s * yw, zt - .0135)))
        edge = [(X1 - .022, gh), (X1, gh), (X1, y), (-fr - .02, y), (-fr - .02, y - .022), (X1 - .022, y - .022)]
        m.add(slab("DECK EDGE", "greypaint", rounded(F(edge), [.004, .010, .070, .004, .004, .050], 9 if m.close else 4), TOP, zt - .035, H + .002, .006))
        # the deck: tread plate, two hard strips the load lies on
        o = F([(xc, gh - .004), (X1, gh - .004), (X1, y), (xc, y)])
        m.add(slab("DECK", "greypaint", rounded(o, [.010, .010, .070, .010], 9 if m.close else 4), TOP, H - .002, D - .012, .004), slab("DECK PLATE", "plastic", rounded([(a, s * b) for a, b in ((xc + .03, gh + .03), (X1 - .03, gh + .03), (X1 - .03, y - .03), (xc + .03, y - .03))], .03, 5), TOP, D - .020, D - .008, .002) if m.near else None)
        if m.near:
            for b in (gh + .12, y - .13):
                m.add(rbox("DECK STRIP", "wood", (X1 - xc - .16, .090, .034), ((X1 + xc) / 2, s * b, D), .006, 2 if m.close else 1), few([p for x in np.linspace(xc + .16, X1 - .16, 4) for p in (turned("DECK SCREW", "zinc", [(0, .0015), (.010, .0015), (.011, 0)], 10).moved(L.UP, (x, s * b, D + .017)),)]))
            m.add(rbox("DECK MARK", "signal", (X1 - xc - .20, .0024, .022), ((X1 + xc) / 2, s * (y + .0002), D - .033), 0, 0), rbox("DECK MARK", "signal", (.0024, y - gh - .16, .022), (X1 + .0002, s * (y + gh) / 2 - s * .02, D - .033), 0, 0))
    long_rails(m, gh, xb + .02, X1 - .02, q["rail"])
    # ---- the frame's middle: a wall behind the mast, a bridge over the rear wheel
    zr = 2 * v.rear_r + .075
    m.add(slab("FRAME WALL", "chassis", rounded([(-gh - .02, zr - .30), (gh + .02, zr - .30), (gh + .02, D + .04), (-gh - .02, D + .04)], .02, 4), FRONT, xb - .05, xb - .025, .004) if m.near else rbox("FRAME WALL", "chassis", (.03, 2 * gh, D - zr + .30), (xb - .035, 0, (D + zr - .30) / 2), 0, 0),
          rbox("FRAME BRIDGE", "chassis", (xb - .03 - X0 - .02, 2 * ra + .03, .07), ((xb - .03 + X0 + .02) / 2, 0, zr + .035), .004, 1),
          slab("REAR PLATE", "greypaint", rounded([(-ra - .03, zr - .06), (ra + .03, zr - .06), (ra + .03, D + .05), (-ra - .03, D + .05)], .01, 3), FRONT, X0, X0 + .025, .004))
    m.add(tube("WHEEL PIVOT", "castiron", [(-wb, 0, 1.985 * v.rear_r + .006), (-wb, 0, zr)], .030, 12))
    if m.near:
        m.add(turned("WHEEL RING", "castiron", [(0, .0), (v.rear_r * .52, 0), (v.rear_r * .52, .014), (0, .014)], 40).moved(L.UP, (-wb, 0, zr - .0135)))
    # ---- the hood: over the engine in the right corner and across behind the mast
    ht, hy, hx = D + .66, -gh - .010, xc - .045
    yl = y - .004
    if m.near:
        side = soft([(X0 + .012, H - .05), (hx, H - .05), (hx, ht), (X0 + .24, ht - .015), (X0 + .06, ht - .09), (X0 + .012, ht - .30)], [.01, .01, .045, .30, .12, .20])
        plan = soft([(X0 + .012, -yl), (hx, -yl), (hx, hy), (X0 + .012, hy)], [.15, .05, .02, .02])
        gr = (rounded([(-yl + .17, D + .05), (hy - .06, D + .05), (hy - .06, ht - .28), (-yl + .17, ht - .28)], .035, 6), FRONT, X0 - .1, X0 + .066, .010)
        m.add(L.shell("HOOD", "body", [(plan, TOP, 0, 9), (side, SIDE, -9, 9)], .030, holes=[gr]))
        m.add(L.vents((X0 + .050, (hy - yl + .11) / 2, D + .05 + (ht - .33 - D) / 2), (-1, 0, 0), (0, -1, 0), hy + yl - .25, ht - .35 - D, 10))
        mz = D + .42                                                  # the low cover across, with the filler caps
        side = soft([(X0 + .014, H - .02), (xb - .07, H - .02), (xb - .07, mz), (X0 + .20, mz - .01), (X0 + .05, mz - .07), (X0 + .014, mz - .22)], [.01, .01, .04, .24, .10, .15])
        m.add(L.shell("MIDDLE COVER", "body", [(rect(X0 + .012, hy + .012, xb - .06, gh + .010, .02, 5), TOP, 0, 9), (side, SIDE, -9, 9)], .020))
        m.add(turned("FUEL CAP", "plastic", [(0, .040), (.030, .040), (.038, .034), (.040, .012), (.044, 0), (0, 0)], 30, 26).moved(L.UP, (xb - .24, -.16, mz - .005)), turned("OIL CAP", "plastic", [(0, .030), (.022, .030), (.028, .025), (.030, .008), (.034, 0), (0, 0)], 26, 26).moved(L.UP, (xb - .24, .16, mz - .005)))
        c0, c1 = X0 + .22, hx - .08                                   # the engine's door on the side
        m.add(L.cover("ENGINE DOOR", "body", rounded([(c0, D - .01), (c1, D - .01), (c1, ht - .11), (c0, ht - .11)], .05, 7), yl - .002, -1, .006), L.vents(((c0 + c1) / 2 + .02, -yl - .0045, D + .28), (0, -1, 0), (1, 0, 0), (c1 - c0) * .60, .17, 6),
              [K.hinge((x, -yl, ht - .108), (1, 0, 0), (0, -1, 0), .085, .008) for x in (c0 + .15, c1 - .15)])
        m.add([p.moved(t=((c0 + c1) / 2, -yl - .002, D + .08)) for p in (slab("LATCH", "plastic", rounded([(-.055, -.026), (.055, -.026), (.055, .026), (-.055, .026)], .012, 4), SIDE, -.006, .002, .003), slab("LATCH", "blackpaint", rounded([(-.036, -.012), (.036, -.012), (.036, .012), (-.036, .012)], .006, 3), SIDE, -.012, -.004, .002))])
        ex, ey = hx - .16, hy - .13                                   # the exhaust
        m.add(tube("EXHAUST", "castiron", [(ex, ey, ht - .05), (ex, ey, v.top - .32)], .032, 26 if m.close else 12), tube("EXHAUST GUARD", "blackpaint", [(ex, ey, ht + .08), (ex, ey, ht + .56)], .052, 30 if m.close else 12),
              turned("EXHAUST FOOT", "blackpaint", [(0, .020), (.056, .020), (.074, .008), (.076, 0), (0, 0)], 30).moved(L.UP, (ex, ey, ht - .004)), tube("EXHAUST END", "castiron", L.bent([(ex, ey, v.top - .33), (ex, ey, v.top - .25), (ex - .12, ey, v.top - .19)], .06, 8), .034, 24 if m.close else 10))
        for zz in np.linspace(ht + .14, ht + .50, 6):
            m.add(few([rbox("EXHAUST SLOT", "dark", (.0014, .014, .038), (0, 0, 0), 0, 0).moved(L.turn_z(a), (ex + .0520 * np.cos(np.radians(a)), ey + .0520 * np.sin(np.radians(a)), zz)) for a in range(0, 360, 45)]))
        # the tank and the box in the frame, behind the front wheels
        for s, nm in ((1, "BOX DOOR"), (-1, "TANK DOOR")):
            a, b = (xc - .40, -fr - .05) if s > 0 else (X0 + .24, -fr - .05)
            m.add(L.cover(nm, "greypaint", rounded([(a, u + .06), (b, u + .06), (b, H - .05), (a, H - .05)], .03, 6), y - .004, s, .006), [p for x in (a + .035, b - .035) for z in (u + .095, H - .085) for p in bolt((x, s * (y + .002), z), (0, s, 0), .011)])
        m.add(turned("TANK CAP", "plastic", [(0, .034), (.034, .034), (.042, .028), (.044, 0), (0, 0)], 30, 26).moved(np.diag([-1.0, -1, 1]), (-fr - .16, -y + .003, H - .16)))
        tow_pin(m, (X0 - .001, 0, D - .035), -1)
        L.signs(m, [("warn", .075, (-fr - .16, y + .003, u + .16), (0, 1, 0)), ("round", .075, (-fr - .26, y + .003, u + .16), (0, 1, 0)), ("hook", .055, (-fr - .09, y + .003, H - .10), (0, 1, 0)), ("load", .10, (hx + .001, (hy - yl) / 2, ht - .20), (1, 0, 0)),
                    ("warn", .075, (hx + .001, (hy - yl) / 2 - .14, ht - .20), (1, 0, 0))])
        L.signs(m, [("FR F%d" % round(v.lifts * 10), .075, ((c0 + c1) / 2 - .13, -yl - .0045, ht - .208), (0, -1, 0))])
        L.badge(m, (X0 + .011, 0, D + .14), (-1, 0, 0), .060)
    else:
        m.add(rbox("HOOD", "body", (hx - X0, yl + hy, ht - H), ((hx + X0) / 2, (hy - yl) / 2, (ht + H) / 2), 0, 0), rbox("HOOD", "body", (xb - .07 - X0, 2 * gh, D + .42 - H), ((xb - .07 + X0) / 2, 0, (D + .42 + H) / 2), 0, 0), tube("EXHAUST", "castiron", [(hx - .16, hy - .13, ht), (hx - .16, hy - .13, v.top - .2)], .045, 5))
    for s in L.BOTH:
        L.tail(m, "tail", (X0 - .002, s * (y - .235), H - .13), (-1, 0, 0), .07, .20, s)
        if m.near:
            m.add(rbox("REFLECTOR", "lens_red", (.004, .11, .032), (X0 - .001, s * (y - .235), H - .27), .002, 1), rbox("REFLECTOR", "lens_amber", (.09, .004, .030), (X0 + .28, s * (y - .002), H - .035), .002, 1))
    m.logo = []
    m.box(-fr, X1, (y - gh) / 2, zt - .03, D, (y + gh) / 2), m.box(-fr, X1, (y - gh) / 2, zt - .03, D, -(y + gh) / 2), m.box(X0, -fr, (y - gh) / 2, u, H, (y + gh) / 2), m.box(X0, -fr, (y - gh) / 2, u, H, -(y + gh) / 2)
    m.box(X0, hx, (yl + hy) / 2, H, ht, (hy - yl) / 2), m.box(X0, xb, gh, zr, D + .42)


@drawn("cab")
def place(m, v):
    """A narrow cab in the left corner, beside the mast; its door on the outside."""
    q = lines(v)
    x0, x1, y0, y1, z0 = v.rear + .03, q["xc"] - .045, q["gh"] + .015, q["y"] - .006, q["D"] - .050
    c = cabin(m, x0, x1, y0, y1, z0, v.top, z0 + .74, door=1, rake=.12, low=z0 + .40, door_x=(max(x0 + .34, x1 - .86), .065), seat_x=x0 + .44, wheel=.46, rear_low=z0 + .80)
    zr = c["zr"]
    if m.near:
        for s, t in ((1, "l"), (-1, "r")):
            L.work(m, f"work_front_{t}", (x1 - .06, c["yc"] + s * (y1 - y0) * .32, zr + .040), (1, 0, -.30), (.12, .085, .05), bow=False)
            m.add(rbox("WORK LAMP FOOT", "blackpaint", (.05, .04, .05), (x1 - .085, c["yc"] + s * (y1 - y0) * .32, zr + .020), .004, 1))
        a, b = np.array([c["fx"](zr - .16) - .04, y1 - .01, zr - .16]), np.array([c["fx"](zr - .16) + .10, y1 + .13, zr - .20])
        m.add(tube("MIRROR ARM", "blackpaint", L.bent([a, (a + b) / 2 + (0, 0, .03), b, b - (0, 0, .22)], .04, 5), .009, 10), [p.moved(L.turn_z(8), b - (0, 0, .13)) for p in _mirror()])
        L.signs(m, [("warn", .07, (x0 + .16, y1 + .001, z0 + .40), (0, 1, 0)), ("round", .07, (x0 + .16, y1 + .001, z0 + .30), (0, 1, 0))])


# --------------------------------------------------------------------------------------------- mast and wheels
def way(v) -> Way:
    q = lines(v)
    return Way(2, "small", v.height or 4.0, q["s"], .140 * q["s"], .062 * q["s"], q["wide"], q["plate"], foot=.17, reach=True, nod=True, side=False)


def work(v):
    return {"height": round(float(v.height or 4.0), 3)}, []


def rig(v, base):
    q = lines(v)
    return across(v, way(v), 0.0, v.face, q["reach"], (-4.0, round(6.4 / q["s"]) / 2), q["xb"] + .02, q["rail"], 2 * q["gh"], ahead=.20, left=False, stop=v.nose - .038)(base)


def wheels(v) -> list:
    return [(0.0, v.width / 2 - v.tyre_w / 2 - .035, True, True, True, False), (-v.wheelbase, 0.0, False, True, True, False)]


MOVES = (Move("lift", "Forks at", 0.0, 7.0, "m", .01, .08), Move("reach", "Mast slid out", 0.0, 1.60, "m", .01), Move("tilt", "Forks tilted back", -5.0, 8.0, "°", .5))
MODULES = (
    Body("four_way", "Four-way truck", chassis, gives=("engine",), asks=ASKS), Shape("four_wheel", "Wheel in a fork that turns", wheel, asks=("tyre_r", "tyre_w", "driven")),
    Place("four_cab", "Cab in the rear corner", place, gives=("cab",), asks=ASKS, mounts=lambda v: {"roof_rear": Mount((v.rear + .16, (lines(v)["gh"] + v.width / 2) / 2, v.top), half=.25)}),
    Run("four_wheels", "Three wheels that all turn", asks=("wheelbase", "width", "tyre_w"), wheels=wheels, steers=("crab", "rear"), angle={"crab": 90.0, "rear": 85.0}, wheel="four_wheel", beam=False),
    Arm("four_mast", "Mast that slides out between the decks", None, asks=("lifts", "face", "nose", "deck", "width", "wheelbase", "tyre_r", "tyre_w", "rear_r", "rear_w", "n"), work=work, rig=rig, moves=MOVES, high=lambda v: height(way(v)), wide=.6, gives=("lifts_forks",),
        stands={"half": {"lift": .5, "reach": 1.0}, "up": {"lift": 1.0, "reach": 1.0}, "out": {"reach": 1.0, "lift": .35}}, fields=(Number("height", "Lifts to", 3.0, 6.0, .05),)))
