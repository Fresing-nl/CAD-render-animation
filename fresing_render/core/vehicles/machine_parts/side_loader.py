"""The side loader (task 0891c): a long flat deck, the driver in a corner cab in front, the engine behind him, and the mast in a gap in the middle
that slides out to the left. Sizes: ``tasks/0891/REF-machines.md`` c, ``tasks/0891/REF-trucks-special.md``.

It drives along x like every machine of the frame; its load hangs to the LEFT. The mast stands on a node "turned" whose joint is always 90 degrees: all
the mast's places are given as if it looked forward, about the point (middle of the gap, 0) – so ``lift_mast.stand`` draws it as any other. Ahead for the
mast = +y of the machine: ``Plan.face`` is that y of the forks' front face, slid in.

Here too: what the four special trucks share – a truck's wheel on air (``air_wheel``), a glazed cab (``cabin``), the rails across a gap and the mast's sled."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np

from ..machine_arm import Move, Node, Put, Rig, hose
from ..machine_frame import Arm, Body, Mount, Place, Run, Shape
from . import _lift as L
from ._kit import Number
from ._lift import FLAT, FRONT, SIDE, TOP, K, around, bolt, circle, drawn, few, pane_in, pin, plane, rbox, rect, revolve, rounded, shell, slab, soft, tube, turned
from ..machine_kit import tyre
from .lift_mast import Way, height, stand
from .reach import _name

ASKS = ("wheelbase", "width", "rear", "nose", "floor", "deck", "top", "under", "tyre_r", "tyre_w", "rear_r", "rear_w", "face", "lifts", "n")


# --------------------------------------------------------------------------------------------- a wheel on air
ROAD = ([(.06, -1.005), (.94, -1.005), (.94, -.56), (.70, -.50), (.30, -.56), (.06, -.50)], [(.56, -.42), (.98, -.36), (1.40, -.42), (1.44, -.04), (1.0, -.08), (.56, -.03)],
        [(.06, .03), (.50, .08), (.94, .03), (.94, .42), (.50, .36), (.06, .42)], [(.56, .50), (.80, .56), (1.20, .50), (1.44, .56), (1.44, 1.005), (.56, 1.005)])
GRIP = [(-.30, 1.005), (-.34, .62), (-.14, .20), (.02, -.10), (.34, -.06), (.36, .16), (.22, .56), (.28, 1.005)]


def air_wheel(m, v, kind="road", mat="rim", rim=.56, dish=.35, nuts=8, hub=.42, planet=False, text="FR AIR"):
    """A tyre with its blocks on a pressed steel wheel. ``rim`` = the bead's share of the radius, ``dish`` = how far out the disc lies (share of half the width)."""
    R, w = v.tyre_r, v.tyre_w
    b, rr, k = w / 2, R * rim, R / .40
    if kind == "road":
        t = tyre(R, w, rr, [(o, 0) for o in ROAD], 26, .011 * k, sidewall=1.0, crown=.05, text=text, mat="rubber", bulge=.02)
    elif kind == "grip":
        t = tyre(R, w, rr, [(GRIP, 0), ([(u + .5, -y) for u, y in GRIP[::-1]], 0)], 17, .026 * k, crown=.045, text=text, mat="rubber", bulge=.03)
    else:
        t = tyre(R, w, rr, [([(.04, -1.005), (.96, -1.005), (.96, -.42), (.5, -.30), (.04, -.42)], 0), ([(.54, -.20), (1.0, -.10), (1.46, -.20), (1.46, .20), (1.0, .10), (.54, .20)], 0), ([(.04, .42), (.5, .30), (.96, .42), (.96, 1.005), (.04, 1.005)], 0)], 22, .010 * k, crown=.05, text=text)
    m.add(t)
    f = b * dish
    m.add(turned("RIM", mat, [(rr * .70, f - .012), (rr * .80, f + .003), (rr * .865, f + .012), (rr * .905, max(b * .62, f + .016)), (rr * .930, max(b * .76, f + .02)), (rr * .985, b * .84), (rr * 1.015, b * .885), (rr * 1.03, b * .87), (rr * 1.0, b * .79),
                              (rr * .955, b * .72), (rr * .94, -b * .8), (rr * .80, -b * .8), (rr * .80, f - .03), (rr * .70, f - .024)], 52),
          turned("DISC", mat, [(0, f - .010), (rr * hub, f - .010), (rr * hub + .010, f - .006), (rr * .72, f - .006), (rr * .75, f - .012), (rr * .75, f - .03), (0, f - .03)], 44, 15))
    if m.light:
        return
    c = rr * hub
    if planet:                                                        # a driven wheel's gear in its hub
        h = min(b * .95 - f, .10 * k)
        m.add(turned("HUB", "castiron", [(0, f + h), (c * .50, f + h), (c * .58, f + h - .006), (c * .62, f + h - .02), (c * .80, f + h * .42), (c * .84, f + h * .30), (c * .84, f - .01), (0, f - .01)], 48),
              few(around(_nut(c * .36, f + h, .0052 * k, "zinc"), 6)), few(turned("HUB PLUG", "zinc", [(0, f + h + .008), (.010 * k, f + h + .008), (.012 * k, f + h), (0, f + h)], 14)))
    else:
        h = .055 * k
        m.add(turned("HUB", "castiron", [(0, f + h), (c * .40, f + h), (c * .48, f + h - .006), (c * .52, f + h * .35), (c * .66, f + .010), (c * .70, f - .002), (c * .70, f - .02), (0, f - .02)], 44),
              few(turned("HUB CAP", "zinc", [(0, f + h + .010), (c * .22, f + h + .009), (c * .30, f + h + .003), (c * .30, f + h - .01), (0, f + h - .01)], 26)))
    m.add(around(_nut(rr * (.56 if planet else .47), f - .006, .0095 * k if m.close else .010 * k, "zinc", True), nuts))
    if m.close:
        m.add(around([revolve("RIM HOLE", "dark", [(0, .0006), (.014 * k, .0006), (.014 * k, 0)], 18).moved(t=(rr * .63, f - .0058, 0))] if hub < .5 else [], 6, .3),
              tube("VALVE", "seal", [(rr * .80, f + .002, .02), (rr * .815, f + .034, .02)], .005 * k, 8))


def _nut(r, y, d, mat, stud=False):
    if not K.close():
        return [revolve("WHEEL NUT", mat, [(0, 2.0 * d), (1.8 * d, 2.0 * d), (1.8 * d, 0)], 6, "y", 20).moved(t=(r, y, 0))]
    ps = [revolve("WHEEL NUT", mat, [(0, 1.9 * d), (1.5 * d, 1.9 * d), (1.8 * d, 1.6 * d), (1.8 * d, .3 * d), (0, .3 * d)], 6, "y", 20), revolve("WHEEL NUT", mat, [(0, .5 * d), (2.3 * d, .4 * d), (2.4 * d, 0)], 12)]
    if stud:
        ps.append(revolve("WHEEL NUT", mat, [(0, 2.8 * d), (.8 * d, 2.8 * d), (.95 * d, 2.5 * d), (.95 * d, 1.8 * d)], 10))
    return [p.moved(t=(r, y, 0)) for p in ps]


# --------------------------------------------------------------------------------------------- what the driver holds
def skin(name, mat, cut, r=.02, holes=(), h=.010, more=None, tol=1.4):
    """``shell`` for large flat-sided bodies with openings: far fewer triangles; only its round edges carry the light."""
    p = shell(name, "plastic", cut, r, holes, h if K.close() else h * .77, tol, even=2 if K.close() else 0, more=more)
    p.mat = mat
    return p


def steering(at, turn=0.0, long=.60, r=.170, lean=30.0):
    """A steering wheel with its knob on a column that comes down ``long`` to the front; ``at`` = the wheel's middle."""
    a = np.radians(lean)
    t = np.array([-np.sin(a), 0, np.cos(a)])
    R = L.turn_z(turn) @ np.stack([[np.cos(a), 0, np.sin(a)], [0, 1.0, 0], t], 1)
    b = np.linspace(0, 2 * np.pi, 40 if K.close() else 20 if not K.light() else 8, endpoint=False)
    ps = [tube("STEERING WHEEL", "rubber", np.stack([r * np.cos(b), r * np.sin(b), 0 * b], 1), .0145, 10 if K.close() else 6, closed=True), tube("COLUMN", "plastic", [(0, 0, -.02), (0, 0, -.12), (0, 0, -long)], [.030, .036, .040], 18 if K.close() else 8)]
    if not K.light():
        k = r / .17
        sp = rounded([(-.165 * k, -.034), (-.05, -.048), (.02, -.165 * k), (.062, -.158 * k), (.052, -.02), (.052, .02), (.062, .158 * k), (.02, .165 * k), (-.05, .048), (-.165 * k, .034)], [.01, .04, .01, .01, .04, .04, .01, .01, .04, .01], 5)
        ps += [slab("STEERING WHEEL", "plastic", sp, FLAT, -.020, .000, .007), slab("STEERING WHEEL", "greypaint", circle(0, 0, .040, 24), FLAT, 0, .007, .003), revolve("STEERING KNOB", "plastic", [(0, .062), (.014, .060), (.022, .050), (.022, .040), (.012, .022), (.012, 0), (0, 0)], 20, "z").moved(t=(-.09 * k, .138 * k, .010)),
               revolve("COLUMN", "plastic", [(.030, -.03), (.050, -.05), (.062, -.10), (.062, -.22), (.045, -.26), (.03, -.26)], 28 if K.close() else 12, "z")]
        ps += few([tube("COLUMN LEVER", "plastic", [(0, .05, -.10), (.0, .14, -.085), (.0, .21, -.070)], [.006, .006, .010], 10)])
    return [p.moved(R, at) for p in ps]


def rest(at, turn=0.0, n=3, side=-1):
    """An armrest with ``n`` small levers before the hand; ``at`` = where the seat stands."""
    if K.light():
        return []
    y = side * .305
    ps = [slab("ARMREST", "vinyl", rounded([(-.20, y - .048), (.12, y - .048), (.12, y + .048), (-.20, y + .048)], .035, 6), TOP, .335, .375, .014), slab("ARMREST SHELL", "plastic", rounded([(-.18, .20), (-.10, .20), (.02, .29), (.20, .30), (.27, .315), (.27, .345), (.12, .337), (-.18, .337)], .02, 4), SIDE, y - .044, y + .044, .008),
          slab("ARMREST SHELL", "plastic", rounded([(.10, y - .055), (.275, y - .055), (.275, y + .055), (.10, y + .055)], .025, 5), TOP, .318, .352, .010), rbox("ARMREST FOOT", "blackpaint", (.05, .03, .24), (-.14, y * .86, .10), .006, 1)]
    for k in range(n):
        ps += L.stick((.165 + .030 * k, y + .022 - .022 * k, .345), .062, (.18, 0, 1), mat=("plastic", "plastic", "gasred", "plastic")[k])
    ps += few([rbox("SWITCH", "greypaint", (.018, .012, .006), (.255, y - .03 + .02 * k, .354), .002, 1) for k in range(4)])
    return [p.moved(L.turn_z(turn), at) for p in ps]


def floor_mat(x0, x1, y0, y1, z, n=13):
    out = [rbox("FLOOR MAT", "rubber", (x1 - x0, y1 - y0, .010), ((x0 + x1) / 2, (y0 + y1) / 2, z + .005), .004, 1)]
    return out + few([rbox("FLOOR MAT RIB", "rubber", (.014, y1 - y0 - .04, .005), (x, (y0 + y1) / 2, z + .012), .002, 0) for x in np.linspace(x0 + .03, x1 - .03, n)])


def treads(at, turn=0.0, n=2):
    """Pedals: ribbed plates on their levers; ``at`` = on the floor under their middle."""
    if K.light():
        return []
    R = np.array([[.80, 0, .60], [0, 1.0, 0], [-.60, 0, .80]])                      # leaning back to the foot
    ps = []
    for k in range(n):
        y, w, hh = (-.13 + .20 * k, .036 if k else .032, .075 if k else .105)
        one = [slab("PEDAL", "blackpaint", rounded([(-hh, -w), (hh, -w), (hh, w), (-hh, w)], .010, 3), TOP, -.004, .004, .002), *[rbox("PEDAL RIB", "rubber", (.010, 2 * w - .010, .006), (x, 0, .006), .002, 1) for x in np.linspace(-hh + .018, hh - .018, 5)]]
        ps += [p.moved(R, (0, y, .115)) for p in one] + [tube("PEDAL LEVER", "blackpaint", [(.02, y, .10), (.09, y, .16), (.13, y, .30)], .008, 8)]
    return [p.moved(L.turn_z(turn), at) for p in ps]


# --------------------------------------------------------------------------------------------- a glazed cab
def cabin(m, x0, x1, y0, y1, z0, zt, sill, door=-1, rake=.10, mat="body", roof="greypaint", low=None, seat_x=None, wheel=.52, name="CAB", door_x=None, rear_low=None):
    """A welded cab with rounded corners: windscreen (leaning back by ``rake``), a window to each side and behind, a door on side ``door``, the roof with
    its gutter, and what is in it. ``sill`` = the side windows' lower edge, ``low`` = the windscreen's, ``rear_low`` = the rear one's; ``wheel`` = how
    far before the seat the steering wheel stands."""
    low, rear_low = low or sill, rear_low or sill
    t, yc, W = .045, (y0 + y1) / 2, y1 - y0
    zr = zt - .055                                                    # the roof stands on this
    lean = lambda z: rake * np.clip((z - low + .02) / (zr - low + .02), 0, 1)              # noqa: E731
    fx = lambda z: x1 - lean(z)                                                           # noqa: E731
    prof = [(x0, z0), (x1, z0), (x1, low - .02), (x1 - rake, zr), (x0, zr)]
    plan = soft([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], .055)
    ws = rounded([(y0 + .065, low), (y1 - .065, low), (y1 - .065, zr - .075), (y0 + .065, zr - .075)], .055, 7)
    rw = rounded([(y0 + .075, rear_low), (y1 - .075, rear_low), (y1 - .075, zr - .085), (y0 + .075, zr - .085)], .055, 7)
    side = lambda a, b, z, g=0.0: rounded([(a, z), (fx(z) - b, z), (fx(zr - .085) - b, zr - .085 - g), (a, zr - .085 - g)], .055, 7)              # noqa: E731
    sw = side(x0 + .085, .085, sill)
    da, db = door_x or (x0 + .075, .070)
    do = rounded([(da, z0 + .05), (fx(low) - db, z0 + .05), (fx(low) - db, low), (fx(zr - .055) - db, zr - .055), (da, zr - .055)], .05, 7)
    ys, yo = (y1, y0) if door < 0 else (y0, y1)                       # the wall without a door, the one with it
    so = -1 if door < 0 else 1
    holes = [(rounded([(x0 + t, y0 + t), (x1 - t, y0 + t), (x1 - t, y1 - t), (x0 + t, y1 - t)], .03, 4), TOP, z0 + .03, zr - .001, .002),
             (ws, FRONT, x1 - rake - .12, x1 + .1, .010), (rw, FRONT, x0 - .1, x0 + .10, .010), (sw, SIDE, *sorted((ys - so * -.10, ys + so * -.10)), .010), (do, SIDE, *sorted((yo - so * .10, yo + so * .10)), .008)]
    m.add(skin(name, mat, [(plan, TOP, z0 - 1, zt + 1), (np.array(prof), SIDE, y0 - 1, y1 + 1)], .012, holes))
    # ---- glass in its rubber
    k = np.hypot(rake, zr - low + .02) / (zr - low + .02)
    P = plane((x1, yc, low - .02), (0, 1, 0), (-rake, 0, zr - low + .02))
    m.add([p.moved(P[0], P[1]) for p in pane_in(name + " FRONT", np.array([(a - yc, (z - low + .02) * k) for a, z in ws]), None, deep=.030)])
    P = plane((x0 + .004, yc, 0), (0, -1, 0), (0, 0, 1))
    m.add([p.moved(P[0], P[1]) for p in pane_in(name + " REAR", np.array([(yc - a, z) for a, z in rw]), None, deep=.026)])
    for o, y, s, nm in ((sw, ys - so * -.004, -so, " SIDE"),):
        P = plane((0, y, 0), (-s, 0, 0), (0, 0, 1))
        m.add([p.moved(P[0], P[1]) for p in pane_in(name + nm, np.array([(-s * a, z) for a, z in o]), None, deep=.026)])
    # ---- the door
    d = K.grown(do, -.007)
    dw = rounded([(da + .065, sill - .10), (fx(sill - .10) - db - .065, sill - .10), (fx(zr - .12) - db - .065, zr - .12), (da + .065, zr - .12)], .05, 7)
    a, b = sorted((yo - so * .034, yo + so * .004))
    m.add(slab(name + " DOOR", mat, d, SIDE, a, b, .007, holes=[dw]) if m.near else slab(name + " DOOR", mat, [(da, z0 + .05), (x1 - db, z0 + .05), (x1 - db, sill - .10), (da, sill - .10)], SIDE, a, b, 0))
    P = plane((0, yo - so * .001, 0), (-so, 0, 0), (0, 0, 1))
    m.add([p.moved(P[0], P[1]) for p in pane_in(name + " DOOR WINDOW", np.array([(-so * q, z) for q, z in dw]), None, deep=.018)])
    if m.near:
        m.add(slab("DOOR SEAL", "seal", K.grown(do, .001), SIDE, *sorted((yo - so * .040, yo - so * .018)), .002, holes=[K.grown(do, -.022)]))
        for z in (z0 + .20, sill + .02, zr - .22):
            m.add(L.K.hinge((da - .004, yo + so * .002, z), (0, 0, 1), (0, so, 0), .080, .008))
        hx = fx(sill - .10) - db - .035
        m.add(slab("DOOR HANDLE", "plastic", rounded([(hx - .115, sill - .175), (hx + .012, sill - .175), (hx + .012, sill - .125), (hx - .115, sill - .125)], .014, 4), SIDE, *sorted((yo + so * .003, yo + so * .012)), .004),
              tube("DOOR HANDLE", "blackpaint", L.bent([(hx - .10, yo + so * .010, sill - .150), (hx - .09, yo + so * .042, sill - .150), (hx - .02, yo + so * .042, sill - .150), (hx - .008, yo + so * .010, sill - .150)], .016, 5), .0075, 12 if m.close else 7),
              few(turned("DOOR LOCK", "zinc", [(0, .006), (.010, .006), (.012, .002), (.012, 0), (0, 0)], 20).moved(np.diag([1.0, so, 1]) if so > 0 else np.diag([-1.0, -1, 1]), (hx + .001, yo + so * .012, sill - .150))),
              tube("GRAB HANDLE", "blackpaint", L.bent([(fx(sill + .02) - .036, yo + so * .002, sill + .02), (fx(sill + .06) - .036, yo + so * .060, sill + .06), (fx(zr - .24) - .036, yo + so * .060, zr - .24), (fx(zr - .20) - .036, yo + so * .002, zr - .20)], .03, 6), .011, 12 if m.close else 7))
    # ---- the roof
    o = soft([(x0 - .030, y0 - .022), (x1 - rake + .075, y0 - .022), (x1 - rake + .075, y1 + .022), (x0 - .030, y1 + .022)], .07)
    pr = soft([(x0 - .030, zr - .006), (x1 - rake + .075, zr - .006), (x1 - rake + .075, zt - .022), (x1 - rake - .10, zt), (x0 + .10, zt), (x0 - .030, zt - .022)], [.006, .006, .015, .2, .2, .015])
    m.add(shell(name + " ROOF", roof, [(o, TOP, 0, 9), (pr, SIDE, y0 - 1, y1 + 1)], .016, h=.010))
    if m.near:
        m.add(slab("ROOF HATCH", "gloss", rounded([(x0 + .16, yc - W * .28), (x1 - rake - .20, yc - W * .28), (x1 - rake - .20, yc + W * .28), (x0 + .16, yc + W * .28)], .04, 5), TOP, zt - .004, zt + .010, .005))
        # the wiper over the windscreen
        a0 = np.array([fx(low - .06) + .014, yc, low - .055])
        z = low + .30
        a1 = np.array([fx(z) + .012, yc - W * .20, z])
        q0, q1 = np.array([fx(low + .06) + .009, yc - W * .10 - .02, low + .06]), np.array([fx(low + .60) + .009, yc - W * .31, low + .60])
        m.add(turned("WIPER", "plastic", [(0, .020), (.016, .018), (.020, .008), (.020, -.01), (0, -.01)], 20).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), a0), tube("WIPER ARM", "blackpaint", [a0 + (.012, 0, 0), a0 * .5 + a1 * .5 + (.012, 0, 0), a1 + (.004, 0, 0)], .006, 8), tube("WIPER BLADE", "seal", [q0, a1, q1], .006, 6))
    m.box(x0, x1, W / 2, z0, zt, yc)
    # ---- inside
    sx = seat_x if seat_x is not None else x0 + .40
    ow = yc
    m.add(L.seat((sx, ow, z0 + .24), 0, .95), rbox("SEAT BOX", "plastic", (.42, .42, .21), (sx, ow, z0 + .135), .02, 4), steering((sx + wheel, ow, z0 + .70), 0, min(.62, (x1 - sx - wheel - .04) / .5)), rest((sx, ow, z0 + .24)))
    if m.near:
        m.add(floor_mat(x0 + t + .012, x1 - t - .012, y0 + t + .012, y1 - t - .012, z0 + .03), treads((min(sx + wheel + .12, x1 - .22), ow, z0 + .045)),
              slab("CAB LINING", "greypaint", rounded([(y0 + t + .012, z0 + .04), (y1 - t - .012, z0 + .04), (y1 - t - .012, zr - .012), (y0 + t + .012, zr - .012)], .02, 3), FRONT, x0 + t + .001, x0 + t + .009, .002, holes=[K.grown(rw, .016)]),
              slab("CAB LINING", "greypaint", rounded([(x0 + t + .02, z0 + .04), (x1 - t - .02, z0 + .04), (x1 - t - .02, sill - .02), (x0 + t + .02, sill - .02)], .02, 3), SIDE, *sorted((ys + so * (t + .001), ys + so * (t + .009))), .002),
              slab("CAB LINING", "plastic", rounded([(da + .02, z0 + .08), (fx(low) - db - .02, z0 + .08), (fx(low) - db - .02, sill - .13), (da + .02, sill - .13)], .02, 3), SIDE, *sorted((yo - so * .036, yo - so * .044)), .002),
              slab("DASH", "plastic", rounded([(x1 - t - .10, low - .24), (x1 - t - .002, low - .26), (x1 - t - .002, low - .03), (x1 - t - .10, low - .055), (x1 - t - .16, low - .12)], .03, 5), SIDE, y0 + t + .012, y1 - t - .012, .008),
              L.screen((x1 - .20, yc - W * .27, low + .10), (-.9, .30, .18), .17, .12, (x1 - .13, yc - W * .27, low - .05)))
    return {"seat": (sx, ow, z0), "fx": fx, "zr": zr, "yc": yc}


# --------------------------------------------------------------------------------------------- the rails across a gap, the sled in them
def cross_rails(m, faces, y0, y1, z, h=.150, d=.060):
    """In each wall of the gap – ``faces`` = [(x, which way it looks), …] – a channel along y in which the sled's rollers run, and under it the chain that pulls it."""
    for x, s in faces:
        c = [(x - s * .01, z - h / 2), (x + s * d, z - h / 2), (x + s * d, z - h / 2 + .016), (x + s * .014, z - h / 2 + .016), (x + s * .014, z + h / 2 - .016), (x + s * d, z + h / 2 - .016), (x + s * d, z + h / 2), (x - s * .01, z + h / 2)]
        if m.light:
            m.add(rbox("CROSS RAIL", "blackpaint", (d, y1 - y0, h), (x + s * d / 2, (y0 + y1) / 2, z), 0, 0))
            continue
        m.add(slab("CROSS RAIL", "blackpaint", np.array(c), SIDE, y0, y1, .002), slab("CROSS RAIL RUN", "greased", np.array([(x + s * .020, z - h / 2 + .0155), (x + s * (d - .004), z - h / 2 + .0155), (x + s * (d - .004), z - h / 2 + .0168), (x + s * .020, z - h / 2 + .0168)]), SIDE, y0 + .02, y1 - .02, 0),
              *[rbox("RAIL STOP", "blackpaint", (d - .016, .016, h - .034), (x + s * (d / 2 + .006), y, z), .003, 1) for y in (y0 + .010, y1 - .010)])
        zc, r = z - h / 2 - .062, .036                                 # the chain's two runs and its wheels
        for y in (y0 + .06, y1 - .06):
            m.add(turned("REACH WHEEL", "castiron", [(0, -.010), (r, -.010), (r + .006, -.004), (r + .006, .004), (r, .010), (0, .010)], 26 if m.close else 12).moved(np.array([[0, 1.0, 0], [-1.0, 0, 0], [0, 0, 1.0]]), (x + s * .026, y, zc)),
                  rbox("REACH WHEEL LUG", "blackpaint", (.012, .06, .10), (x + s * .008, y, zc), .003, 1), bolt((x + s * .036, y, zc), (s, 0, 0), .014))
        for q in (1, -1):
            m.add(rbox("REACH CHAIN", "chain", (.014, y1 - y0 - .12, .011), (x + s * .026, (y0 + y1) / 2, zc + q * r), .002, 1))


@drawn("arm")
def sled(m, v):
    """What a mast stands on that slides across: a cheek on each side with its rollers, a frame behind the mast. x = 0 the mast's back, z = 0 the road.
    ``wide`` = the gap, ``long`` = how far the cheeks reach forward, ``high`` = the rails' height, ``bend`` = the mast's width, ``foot`` = its foot."""
    g, a, z, w, f, s = v.wide / 2, v.long, v.high, v.bend / 2, v.foot, v.r
    y = g - .078                                                      # the cheek's middle
    lo = min(z - .085, f - .03)
    ch = rounded([(-.23, z - .095), (-.10, lo), (a * .62, lo), (a, z - .075), (a, z + .070), (a - .05, z + .100), (.02, z + .16), (-.05, z + .42), (-.13, z + .42), (-.23, z + .20)], [.03, .05, .06, .03, .03, .04, .06, .04, .04, .08], 6)
    m.two(slab("SLED CHEEK", "blackpaint", ch if m.near else [(-.23, lo), (a, lo), (a, z + .08), (-.23, z + .3)], SIDE, y - .012, y + .010, .004, holes=[rounded([(-.17, z + .10), (-.07, z + .10), (-.07, z + .33), (-.13, z + .33), (-.17, z + .20)], .025, 4)] if m.near else ()))
    for x in (-.185, a - .045):
        m.two(turned("SLED ROLLER", "greased", [(0, y + .012), (.024, y + .012), (.024, y + .022), (.054, y + .024), (.057, y + .029), (.057, y + .056), (.054, y + .060), (0, y + .060)], 32 if m.close else 14).moved(t=(x, 0, z)))
        if m.near:
            m.two(bolt((x, y - .012, z), (0, -1, 0), .020), turned("SLED ROLLER PIN", "zinc", [(0, y + .064), (.018, y + .064), (.020, y + .06), (0, y + .06)], 18).moved(t=(x, 0, z)))
    for zz, h in ((z - .02, .11), (z + .36, .09)):
        m.add(rbox("SLED BEAM", "blackpaint", (.075, 2 * y - .02, h), (-.165, 0, zz), .010, 2 if m.near else 0))
    if m.near:
        m.two(slab("SLED GUSSET", "blackpaint", rounded([(-.135, z - .07), (.0, z - .07), (.03, z - .02), (.03, z + .30), (0, z + .40), (-.135, z + .40)], .02, 4), SIDE, w + .004, w + .020, .003),
              slab("SLED FOOT", "blackpaint", rounded([(-.13, w - .10), (a * .55, w - .10), (a * .55, y - .012), (-.13, y - .012)], .02, 4), TOP, f - .022, f - .001, .004),
              bolt((a * .40, (w + y) / 2, f - .001), (0, 0, 1), .014), [q for zz in (z + .02, z + .14, z + .26) for q in bolt((-.02, w + .020, zz), (0, 1, 0), .014)],
              rbox("REACH CHAIN CLAMP", "zinc", (.09, .030, .035), (-.06, g - .040, z - .098), .004, 1))
        m.add(rbox("VALVE BLOCK", "alu", (.05, .13, .08), (-.225, .10, z + .02), .006, 2), few([revolve("VALVE CAP", "zinc", [(0, .014), (.012, .014), (.014, .010), (.014, 0)], 6, "z", 20).moved(t=(-.225, .06 + .04 * q, z + .06)) for q in range(3)]))
    assert s
    m.box(-.23, -.12, y, z - .08, z + .4)


def across(v, o, xm, face, reach, tilt, foot_x, rail, gap, ahead=.30):
    """A mast ``o`` that stands in a gap whose middle is ``xm`` and slides out to the left: (its Rig, the base it stands on = "turned")."""
    w = SimpleNamespace(face=xm + face, lifts=v.lifts, tyre_r=v.tyre_r, nose=0.0)

    def rig(base):
        r = stand(w, "turned", o)
        r.nodes = {"turned": Node("turned", "Mast looks to the left", base, (xm, 0.0, 0.0), "z", lambda p, at: 90.0), **r.nodes}
        x0 = r.nodes["mast"].at[0]
        r.puts.insert(0, Put("side_sled", {"wide": round(gap, 4), "long": ahead, "high": rail, "bend": round(o.wide, 4), "foot": o.foot, "r": round(o.s, 3)}, "reach", (x0, 0.0, 0.0), "arm"))
        for k, y in enumerate((.06, .10, .14)):
            r.lines.append(hose(f"reach_hose_{k}", "Hose to the mast", "turned", ("turned", (xm + foot_x, y, rail + .10)), (.8, 0, .6), ("reach", (x0 - .235, y - .02 * k, rail + .06)), (-1, 0, .3), .009, 1.10))
        r.moves = [Move("lift", "Forks at", 0.0, o.lift, "m", .01, .08), Move("reach", "Mast slid out", 0.0, round(reach, 2), "m", .01), Move("tilt", "Forks tilted back", *tilt, "°", .5)]
        return r
    return rig


# --------------------------------------------------------------------------------------------- the side loader's places
def lines(v) -> dict:
    n = dict(v.n)
    y, D = v.width / 2, v.deck
    s = max(.75, (v.lifts / 3.5) ** .45)
    wide = .70 + .05 * v.lifts
    plate = wide + .10
    gh = plate / 2 + .125
    xm = -v.wheelbase * n["gap"]
    yi = y - n["deckw"]                                               # the deck's inner edge = the forks' front face, slid in
    back = yi - .048 - .225 * s                                       # the mast's back
    return {"y": y, "D": D, "s": s, "wide": wide, "plate": plate, "gh": gh, "xm": xm, "g0": xm - gh, "g1": xm + gh, "yi": yi, "back": back, "yb": back - .24, "rail": D - .30}


@drawn("body")
def chassis(m, v):
    q = lines(v)
    y, D, g0, g1, yi, u, X1, X0 = q["y"], q["D"], q["g0"], q["g1"], q["yi"], v.under, v.nose, v.rear
    H = D - .055                                                      # the frame's upper side; the deck lies on it
    R, w = v.tyre_r, v.tyre_w
    # ---- the frame: a block before the gap, one behind it, a strong beam on the right between them
    step = (rounded([(R + .13, u - .1), (X1 - .06, u - .1), (X1 - .06, D + .1), (R + .13, D + .1)], .03, 4), SIDE, -y - .1, -y + .20, .006)
    arch = lambda x, r, deep: (rounded([*[(x + r * np.cos(a), R + r * np.sin(a)) for a in np.radians(np.linspace(-8, 188, 40))], (x - r, -.2), (x + r, -.2)], .001, 1), SIDE, y - deep, y + .2, .012)          # noqa: E731
    front = soft([(g1, u + .05), (g1 + .10, u), (X1 - .13, u), (X1, u + .16), (X1, H), (g1, H)], [.01, .03, .05, .05, .02, .01])
    m.add(skin("FRAME FRONT", "greypaint", [(soft([(g1, -y), (X1, -y), (X1, y), (g1, y)], [.012, .09, .09, .012]), TOP, 0, 3), (front, SIDE, -9, 9)], .014, holes=[arch(0, R + .07, .50), step],
                more=lambda f: K.less(f, K.ext(arch(0, R + .07, .50)[0], SIDE, -y - .2, -y + .50, .004), .012)))
    rear = soft([(X0, u + .14), (X0 + .10, u), (g0 - .10, u), (g0, u + .05), (g0, H), (X0, H)], [.05, .05, .03, .01, .01, .02])
    da = 2 * w + .03 + .07
    m.add(skin("FRAME REAR", "greypaint", [(soft([(X0, -y), (g0, -y), (g0, y), (X0, y)], [.09, .012, .012, .09]), TOP, 0, 3), (rear, SIDE, -9, 9)], .014, holes=[arch(-v.wheelbase, R + .06, da)],
                more=lambda f: K.less(f, K.ext(arch(-v.wheelbase, R + .06, da)[0], SIDE, -y - .2, -y + da, .004), .012)))
    yb = q["yb"]
    m.add(skin("FRAME BEAM", "greypaint", [(rect(g0 - .02, -y + .012, g1 + .02, yb, .01, 3), TOP, 0, 3), (rounded([(g0 - .02, u + .06), (g1 + .02, u + .06), (g1 + .02, H), (g0 - .02, H)], .01, 3), SIDE, -9, 9)], .012,
                holes=[(rounded([(g0 + .07, u + .13), (g1 - .07, u + .13), (g1 - .07, H - .06), (g0 + .07, H - .06)], .05, 6), SIDE, -y - .1, -y + .055, .010)]))
    if m.near:                                                        # the oil tank behind its cover in the beam
        m.add(L.cover("TANK COVER", "body", rounded([(g0 + .085, u + .145), (g1 - .085, u + .145), (g1 - .085, H - .075), (g0 + .085, H - .075)], .04, 6), y - .040, -1, .006),
              turned("TANK GLASS", "zinc", [(0, .008), (.020, .008), (.024, .004), (.024, 0), (0, 0)], 26).moved(np.diag([-1.0, -1, 1]), (g0 + .16, -y + .034, (u + H) / 2)),
              few(turned("TANK GLASS", "lens_amber", [(0, .009), (.013, .009), (.013, .007), (0, .007)], 20).moved(np.diag([-1.0, -1, 1]), (g0 + .16, -y + .034, (u + H) / 2))),
              [p for x in (g0 + .115, g1 - .115) for z in (u + .175, H - .105) for p in bolt((x, -y + .034, z), (0, -1, 0), .011)])
    cross_rails(m, [(g1, -1), (g0, 1)], -y + .10 if yb < -y + .4 else yb + .01, y - .012, q["rail"])
    # ---- the deck: plate in a steel frame, hard wood across it for the load to lie on
    for a, b in ((g1, X1), (X0, g0)):
        o = soft([(a, yi), (b, yi), (b, y), (a, y)], [.012, .012, .012 if b == g0 else .09, .09 if a == X0 else .012])
        m.add(slab("DECK FRAME", "greypaint", o, TOP, H - .004, D - .012, .004), slab("DECK", "plastic", K.grown(o, -.030), TOP, D - .020, D - .006, .002) if m.near else None)
        if m.near:
            n = max(3, round((b - a) / .42))
            for x in np.linspace(a + .10, b - .12, n):
                m.add(rbox("DECK BOARD", "wood", (.115, y - yi - .06, .034), (x, (y + yi) / 2, D - .001), .006, 2), few([p for yy in np.linspace(yi + .10, y - .12, 4) for p in (turned("DECK SCREW", "zinc", [(0, .0015), (.010, .0015), (.011, 0), (0, 0)], 12).moved(L.UP, (x, yy, D + .016)),)]))
        else:
            m.add(rbox("DECK", "wood", (b - a - .1, y - yi - .08, .02), ((a + b) / 2, (y + yi) / 2, D), 0, 0))
        if m.near:
            m.add(slab("DECK EDGE", "signal", rect(a + .02, D - .044, b - (.10 if b == X1 else .02), D - .020, 0, 1) if a != X0 else rect(a + .10, D - .044, b - .02, D - .020, 0, 1), SIDE, y - .0012, y + .0010, 0))
    # ---- the bonnet over the engine, right behind
    hx, hy, ht = g0 - .035, yi - .035, D + .60
    sideo = soft([(X0 + .035, H - .002), (hx, H - .002), (hx, ht - .03), (hx - .06, ht), (X0 + .34, ht - .01), (X0 + .10, ht - .10), (X0 + .035, ht - .26)], [.01, .01, .05, .05, .30, .16, .12])
    grille = (rounded([(-y + .13, D + .06), (hy - .11, D + .06), (hy - .11, ht - .23), (-y + .13, ht - .23)], .05, 6), FRONT, X0 - .1, X0 + .075, .010)
    m.add(shell("BONNET", "body", [(soft([(X0 + .035, -y + .004), (hx, -y + .004), (hx, hy), (X0 + .035, hy)], [.11, .04, .04, .11]), TOP, 0, 9), (sideo, SIDE, -9, 9)], .030, holes=[grille]))
    if m.near:
        m.add(L.vents((X0 + .066, (hy - y) / 2 + .01, D + .06 + (ht - .23 - D - .06) / 2), (-1, 0, 0), (0, -1, 0), hy + y - .30, ht - .33 - D, 8))
        c0, c1 = X0 + .30, hx - .10
        m.add(L.cover("ENGINE DOOR", "body", rounded([(c0, D + .02), (c1, D + .02), (c1, ht - .10), (c0, ht - .10)], .05, 7), y - .006, -1, .006),
              L.vents(((c0 + c1) / 2, -y - .001, D + .33), (0, -1, 0), (1, 0, 0), (c1 - c0) * .62, .17, 6))
        for x in (c0 + .16, c1 - .16):
            m.add(L.K.hinge((x, -y + .000, ht - .098), (1, 0, 0), (0, -1, 0), .085, .008))
        m.add([p.moved(t=((c0 + c1) / 2, -y - .002, D + .10)) for p in (slab("LATCH", "plastic", rounded([(-.055, -.026), (.055, -.026), (.055, .026), (-.055, .026)], .012, 4), SIDE, -.006, .002, .003), slab("LATCH", "blackpaint", rounded([(-.036, -.012), (.036, -.012), (.036, .012), (-.036, .012)], .006, 3), SIDE, -.012, -.004, .003))],
              L.seam((X0 + .20, hy + .0005, ht - .20), (hx - .04, hy + .0005, ht - .20), (0, 1, 0)))
        m.add(turned("FUEL CAP", "plastic", [(0, .040), (.030, .040), (.038, .034), (.040, .012), (.044, 0), (0, 0)], 30, 26).moved(L.UP, (hx - .22, -y + .17, ht - .006)))
        # the exhaust, up beside the bonnet
        ex, ey = hx - .11, hy - .13
        m.add(tube("EXHAUST", "castiron", [(ex, ey, ht - .05), (ex, ey, v.top - .42)], .034, 26 if m.close else 12), tube("EXHAUST GUARD", "blackpaint", [(ex, ey, ht + .10), (ex, ey, ht + .70)], .056, 30 if m.close else 12),
              turned("EXHAUST FOOT", "blackpaint", [(0, .020), (.060, .020), (.078, .008), (.080, 0), (0, 0)], 30).moved(L.UP, (ex, ey, ht - .004)), tube("EXHAUST END", "castiron", L.bent([(ex, ey, v.top - .43), (ex, ey, v.top - .34), (ex - .13, ey, v.top - .27)], .07, 8), .036, 24 if m.close else 10))
        for zz in np.linspace(ht + .17, ht + .63, 7):
            m.add(few([rbox("EXHAUST SLOT", "dark", (.0014, .014, .038), (0, 0, 0), 0, 0).moved(L.turn_z(a), (ex + .0560 * np.cos(np.radians(a)), ey + .0560 * np.sin(np.radians(a)), zz)) for a in range(0, 360, 45)]))
    else:
        m.add(tube("EXHAUST", "castiron", [(hx - .11, hy - .13, ht), (hx - .11, hy - .13, v.top - .3)], .045, 5))
    # ---- in front: bumper, lamps, steps to the cab
    if m.near:
        zb = (u + .16 + H) / 2
        m.add(shell("BUMPER", "blackpaint", [(soft([(X1 - .02, -y + .07), (X1 + .055, -y + .11), (X1 + .055, y - .11), (X1 - .02, y - .07)], [.01, .04, .04, .01]), TOP, 0, 3), (soft([(X1 - .02, u + .13), (X1 + .055, u + .15), (X1 + .055, u + .27), (X1 - .02, u + .29)], [.005, .02, .02, .005]), SIDE, -9, 9)], .008))
        for s, t in ((1, "L"), (-1, "R")):
            head_lamp(m, (X1 + .001, s * (y - .30), zb + .13), (1, 0, 0), t)
        tow_pin(m, (X1 + .056, 0, u + .21), 1)
        L.badge(m, (X1 + .001, 0, zb + .13), (1, 0, 0), .060)
        x0, x1 = R + .14, X1 - .07
        for z in ((u + D) / 2 - .16, (u + D) / 2 + .13):
            m.add(rbox("STEP", "blackpaint", (x1 - x0, .175, .022), ((x0 + x1) / 2, -y + .10, z), .004, 1), few([rbox("STEP TOOTH", "zinc", (.012, .15, .006), (x, -y + .10, z + .013), .001, 1) for x in np.linspace(x0 + .02, x1 - .02, 11)]))
    # ---- behind: bumper, lamps, name
    if m.near:
        m.add(shell("BUMPER", "blackpaint", [(soft([(X0 + .02, -y + .07), (X0 - .045, -y + .11), (X0 - .045, y - .11), (X0 + .02, y - .07)], [.01, .04, .04, .01]), TOP, 0, 3), (soft([(X0 + .02, u + .13), (X0 - .045, u + .15), (X0 - .045, u + .27), (X0 + .02, u + .29)], [.005, .02, .02, .005]), SIDE, -9, 9)], .008))
        tow_pin(m, (X0 - .046, 0, u + .21), -1)
    for s in L.BOTH:
        L.tail(m, "tail", (X0 - .002, s * (y - .16), (u + .30 + H) / 2 + .01), (-1, 0, 0), .07, H - u - .36, s)
        if m.near:
            m.add(rbox("REFLECTOR", "lens_red", (.004, .13, .036), (X0 - .001, s * (y - .34), H - .05), .002, 1), *[rbox("REFLECTOR", "lens_amber", (.09, .004, .034), (x, s * (y + .0006), H - .06), .002, 1) for x in (g1 - .12 if s < 0 else g1 + .10, X0 + .22)])
    n = "FR S%d" % round(v.lifts * 10)
    m.logo = []
    if m.near:
        m.add(_name(n, .070, (g0 - .17, y + .0012, H - .11), (0, 1, 0)), _name(n, .070, (hx - .24, hy + .0012, ht - .11), (0, 1, 0)))
        L.badge(m, (X0 - .001, 0, H - .10), (-1, 0, 0), .060)
        L.signs(m, [("warn", .085, (g1 + .13, y + .001, H - .13), (0, 1, 0)), ("round", .080, (g1 + .23, y + .001, H - .13), (0, 1, 0)), ("load", .11, (hx - .20, hy + .001, ht - .30), (0, 1, 0)), ("hook", .06, (X1 - .30, y + .001, H - .06), (0, 1, 0)), ("hook", .06, (X0 + .36, y + .001, H - .06), (0, 1, 0)), ("warn", .075, (hx + .001, hy - .16, ht - .20), (1, 0, 0))])
    m.box(g1, X1, y, u + .1, D), m.box(X0, g0, y, u + .1, D), m.box(X0, hx, (hy + y) / 2, D, ht, (hy - y) / 2), m.box(g0, g1, .12, u + .1, H, -y + .12)


def head_lamp(m, at, to, t, w=.19, h=.115):
    """A driving lamp behind glass, its indicator beside it, in a black frame."""
    F = L.against(at, to)
    s = 1 if t == "L" else -1
    o = rect(-w / 2, -h / 2, w / 2, h / 2, .022, 5)
    m.add([L.laid(p, F) for p in (slab("HEADLAMP FRAME", "plastic", K.grown(o, .012), FLAT, -.02, .010, .005, holes=[K.grown(o, -.004)]), slab("HEADLAMP", "reflector", o, FLAT, -.02, -.012, 0))])
    x = -s * w * .14
    m.add([L.laid(p, F) for p in (revolve("HEADLAMP", "chrome", [(.012, -.012), (h * .28, -.004), (h * .40, .004), (h * .42, .004), (h * .42, -.012)], 28, "z").moved(t=(x, 0, 0)), L.tagged(slab("HEADLAMP", "led", circle(x, 0, .012, 16), FLAT, -.011, -.006, 0), f"dipped.{t}", "source"),
                                  slab("INDICATOR", "lens_amber", rect(min(s * w * .27, s * w * .47), -h * .42, max(s * w * .27, s * w * .47), h * .42, .008, 3), FLAT, -.010, .003, .003),
                                  L.tagged(slab("HEADLAMP GLASS", "clear", K.grown(o, -.002), FLAT, .004, .006, 0), f"dipped.{t}", "lens"))])
    m.lamps.append(L.Lamp(f"dipped.{t}", "dipped", tuple(np.asarray(at, float).tolist()), tuple(np.asarray(to, float).tolist()), w * .5, h * .8))


def tow_pin(m, at, s):
    """A pocket with a pin to tow it by."""
    x, y, z = at
    m.add(rbox("TOW POCKET", "castiron", (.012, .16, .11), (x, y, z), .006, 2), rbox("TOW POCKET", "dark", (.004, .10, .06), (x + s * .006, y, z), .002, 1), tube("TOW PIN", "zinc", [(x + s * .022, y, z - .062), (x + s * .022, y, z + .075)], .012, 14),
          tube("TOW PIN", "zinc", L.bent([(x + s * .022, y, z + .072), (x + s * .022, y, z + .100), (x + s * .022, y + .045, z + .100), (x + s * .022, y + .045, z + .078)], .018, 5), .006, 10), *[rbox("TOW POCKET", "castiron", (.036, .05, .012), (x + s * .018, y, z + q * .046), .003, 1) for q in (1, -1)])


@drawn("cab")
def place(m, v):
    q = lines(v)
    x0, x1 = q["g1"] + .045, v.nose - .05
    y0, y1, z0 = -q["y"] + .012, q["yi"] - .035, v.deck - .055
    c = cabin(m, x0, x1, y0, y1, z0, v.top, z0 + .78, door=-1, rake=.12, low=z0 + .42, door_x=(max(x0 + .30, .02), .065), seat_x=x0 + .46, wheel=.50, rear_low=z0 + .82)
    zr = c["zr"]
    if m.near:
        for s, t in ((1, "l"), (-1, "r")):
            L.work(m, f"work_front_{t}", (x1 - .12 + .060, c["yc"] + s * (y1 - y0) * .34, zr - .045 + .085), (1, 0, -.30), (.12, .085, .05), bow=False)
        L.work(m, "work_side", (x0 + .28, y1 + .052, zr - .010), (0, 1, -.45), (.115, .080, .045), bow=False)
        a, b = np.array([c["fx"](zr - .16) - .04, y0 + .01, zr - .16]), np.array([c["fx"](zr - .16) + .10, y0 - .15, zr - .20])
        m.add(tube("MIRROR ARM", "blackpaint", L.bent([a, (a + b) / 2 + (0, 0, .03), b, b - (0, 0, .22)], .04, 5), .009, 10), [p.moved(L.turn_z(-8), b - (0, 0, .13)) for p in _mirror()])
        L.signs(m, [("round", .07, (x0 + .16, y0 - .001, z0 + .34), (0, -1, 0)), ("warn", .07, (x0 + .16, y0 - .001, z0 + .46), (0, -1, 0))])
        _bars(m, x0 + .07, x1 - .17, y1 + .030, z0 + .30, z0 + .80)


def _bars(m, x0, x1, y, z0, z1):
    """Tubes that keep the load off the cab."""
    for z in (z0, z0 + .16):
        m.add(tube("CAB GUARD", "blackpaint", [(x0, y, z), (x1, y, z)], .014, 14 if m.close else 7))
    for x in np.linspace(x0 + .02, x1 - .02, 3):
        m.add(rbox("CAB GUARD", "blackpaint", (.035, .038, .24), (x, y - .014, z0 + .08), .004, 1))


def _mirror(h=.25, w=.15):
    f = shell("MIRROR", "plastic", [(soft([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .03), FRONT, -.02, .035)], .016, h=.007)
    return [f, slab("MIRROR GLASS", "mirror", rect(-w / 2 + .012, -h / 2 + .012, w / 2 - .012, h / 2 - .012, .02, 4), FRONT, -.0212, -.0195, 0)]


# --------------------------------------------------------------------------------------------- mast and wheels
def way(v) -> Way:
    q = lines(v)
    return Way(2, "small", v.height or 4.0, q["s"], .140 * q["s"], .062 * q["s"], q["wide"], q["plate"], foot=.20, reach=True, nod=True, side=False)


def work(v):
    return {"height": round(float(v.height or 4.0), 3)}, []


def rig(v, base) -> Rig:
    q = lines(v)
    return across(v, way(v), q["xm"], q["yi"], dict(v.n)["deckw"] + .03, (-3.0, 5.0), q["yb"] + .03, q["rail"], 2 * q["gh"])(base)


def wheels(v):
    y = v.width / 2
    return [(0.0, y - v.tyre_w / 2 - .012, True, True, False, False), (-v.wheelbase, y - v.rear_w / 2 - .012, False, False, True, True)]


@drawn("wheel")
def wheel(m, v):
    air_wheel(m, v, "road", dish=.30 if not v.driven else .10, nuts=8, planet=v.driven, hub=.42 if not v.driven else .50)


@drawn("tyre")
def inner(m, v):
    air_wheel(m, v, "road", dish=-.2, nuts=8, hub=.3)


MOVES = (Move("lift", "Forks at", 0.0, 7.0, "m", .01, .08), Move("reach", "Mast slid out", 0.0, 1.60, "m", .01), Move("tilt", "Forks tilted back", -5.0, 8.0, "°", .5))
MODULES = (
    Body("side_loader", "Side loader", chassis, asks=ASKS), Shape("side_sled", "Sled of a mast that slides out sideways", sled, asks=("wide", "long", "high", "bend", "foot", "r")), Shape("side_wheel", "Side loader's wheel", wheel, asks=("tyre_r", "tyre_w", "driven")), Shape("side_twin", "Side loader's inner wheel", inner, asks=("tyre_r", "tyre_w", "driven")),
    Place("side_cab", "Cab in the front corner", place, gives=("cab",), asks=ASKS, mounts=lambda v: {"roof_rear": Mount((lines(v)["g1"] + .16, (lines(v)["yi"] - .035 - v.width / 2 + .012) / 2, v.top), half=.30)}),
    Run("side_wheels", "Four wheels, twins behind", asks=("wheelbase", "width", "tyre_w", "rear_w"), wheels=wheels, steers=("front",), angle={"front": 34.0}, wheel="side_wheel", second="side_twin"),
    Arm("side_mast", "Mast that slides out to the side", None, asks=("lifts", "face", "deck", "width", "wheelbase", "tyre_r", "n"), work=work, rig=rig, moves=MOVES, high=lambda v: height(way(v)), wide=.7, gives=("lifts_forks",),
        stands={"half": {"lift": .5, "reach": 1.0}, "up": {"lift": 1.0, "reach": 1.0}, "out": {"reach": 1.0, "lift": .35}}, fields=(Number("height", "Lifts to", 3.0, 6.0, .05),)))
assert pin
