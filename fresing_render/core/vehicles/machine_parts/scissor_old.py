"""An electric scissor lift as they were built about 1990 (task 0891d): square boxes with pressed louvres, a railing of square tube with hard corners, chains
across the way in, arms in the machine's colour, painted disc wheels with black tyres, a box of plain switches. Nothing on it is moulded and nothing lights up.

Its length, width and heights are from a data sheet, the rest is estimated from pictures (``tasks/0891/REF-scissors.md``).
"""
from __future__ import annotations

import math

import numpy as np

from . import _lift as D
from . import _people as P
from . import _scissor_fit as Q
from . import runs
from . import scissor_cable as C
from ._kit import Arm, Body, Run, Shape
from ._lift import FRONT, K, SIDE, bolt, circle, drawn, few, rbox, rounded, signs, slab, tube
from ._people import revolve
from .scissor_electric import BODY, BOTH, OUTR, chassis_fit, eyes, lock_y, rails_far, trough, under_floor
from .scissors import DECK, HOW, LIFT, STANDS, geo

BODY_MOST = (30000, 9000, 850)


def louvres(m, x0, x1, z0, z1, y, rows=4, cols=2):
    """Pressed louvres on the left side: short hoods that open downwards, rows of them."""
    w, h = (x1 - x0) / cols, (z1 - z0) / rows
    for i in range(cols):
        for j in range(rows):
            x, z = x0 + (i + .5) * w, z0 + (j + .5) * h
            m.add(slab("LOUVRE", "body", [(y - .002, z - h * .24), (y + .010, z - h * .24), (y + .010, z - h * .16), (y - .002, z + h * .30)],
                       FRONT, x - w * .42, x + w * .42, .0015), few(rbox("LOUVRE GAP", "dark", (w * .80, .002, h * .10), (x, y + .003, z - h * .285), 0, 0)))


def tee(m, x, y, z):
    """A T-handle that holds a lid, on its round plate."""
    m.add(revolve("LID HANDLE", "zinc", [(0, .003), (.026, .003), (.028, 0), (0, 0)], 22, "z").moved(OUTR, (x, y, z)), tube("LID HANDLE", "zinc", [(x, y, z), (x, y + .026, z)], .007, 10 if m.close else 6), tube("LID HANDLE", "zinc", [(x - .030, y + .026, z), (x + .030, y + .026, z)], .007, 10 if m.close else 6))


@drawn("body", limits=BODY_MOST)
def tub(m, v):
    g, n, W, wb, r = geo(v), dict(v.n), v.width, v.wheelbase, v.tyre_r
    x1, x0, zu, xr = v.nose - .012, v.rear + .115, v.under, -wb
    za, zt, deep = n["apron"], n["rim"], n["deep_z"]
    w = g.y_low + .036                                                 # the trough's half width: the wheels stand beside and under it
    xs, zs = -(r + .020), r * 1.985 + .036 - .012                      # ahead of ``xs`` it ends under the cylinder that steers, at ``zs``
    trough(m, g, 2 * w + .008, deep, za, x0, x1, xs, [(w - .008, zt - .002), (w, zt - .002), (w, za), (g.yi - g.t / 2 + .016, za)])
    lip = g.yo + g.t / 2 + .013
    m.two(slab("CHASSIS APRON", "body", [(w - .006, zt - .004), (w - .006, zt - .009), (lip, zt - .009), (lip, zt), (w + .004, zt), (w + .004, za), (w - .002, za), (w - .002, zt - .004)][::-1], FRONT, x0, x1, .001))
    m.box(x0, x1, w, za, zt)
    yi_ = v.clear - .012
    m.add(*(rbox("CHASSIS", "body", (b - a, 2 * min(yi_, .26), z - zu - .02), ((a + b) / 2, 0, (z + zu + .02) / 2), .004, 1 if m.near else 0) for a, b, z in ((x0 + .01, xs, za), (xs, x1 - .01, zs))))
    m.box(x0, x1, .26, zu, za)
    for s in BOTH:                                                     # the arms' fixed ears
        m.add(slab("CHASSIS EAR", "body", [(g.xf - .06, g.z0 - g.deep / 2 - .02), (g.xf + .045, g.z0 - g.deep / 2 - .02), (g.xf + .045, g.z0 + .036), (g.xf - .06, g.z0 + .036)], SIDE, *sorted((s * (g.yo - .016), s * (g.yo + .016))), .002))
    chassis_fit(m, g, "body", za - .002)
    # the boxes: batteries on the left, tank and pump on the right, a lid with louvres on each
    c = math.hypot(r, v.tyre_w / 2) + .035
    xa, xb = -c, xr + r + .045
    yo, z0 = W / 2 - .012, zu
    ym = min(yi_, .26) - .01
    n0 = len(m.parts)
    m.add(D.rbox("SIDE BOX", "body", (xa - xb, yo - ym, za - .012 - z0), ((xa + xb) / 2, (yo + ym) / 2, (za - .012 + z0) / 2), .005, 1 if m.near else 0))
    m.box(xb, xa, (yo - ym) / 2, z0, za, (yo + ym) / 2)
    m.box(xb, xa, (yo - ym) / 2, z0, za, -(yo + ym) / 2)
    m.add(D.rbox("SIDE BOX TOP", "body", (xa - xb + .008, yo + .005 - w - .006, .014), ((xa + xb) / 2, (yo + .005 + w + .006) / 2, za - .006), .003, 1 if m.near else 0))
    xm = xa - .62 * (xa - xb)
    if m.near:
        for a, b in ((xm + .006, xa - .018), (xb + .018, xm - .006)):  # two lids, their flat hinges below
            m.add(slab("LID", "body", [(a, z0 + .022), (b, z0 + .022), (b, za - .026), (a, za - .026)], SIDE, yo - .002, yo + .005, .0015))
            for x in (a + .10, b - .10):
                m.add(K.hinge((x, yo + .003, z0 + .022), (1, 0, 0), (0, 1, 0), .075, .006, .024, "body"))
            tee(m, (a + b) / 2 if b - a < .5 else a + .10, yo + .005, za - .066)
            tee(m, b - .10, yo + .005, za - .066) if b - a >= .5 else None
        louvres(m, xb + .040, xm - .030, z0 + .060, za - .105, yo + .005, 4, 2)
    m.parts += [p.mirrored() for p in m.parts[n0:]]
    # front: a flat bumper with two holes to tie it down and one to pull it; rear: another, the ladder, the charger's box
    bump = [(-W / 2 + .13, zu + .02), (W / 2 - .13, zu + .02), (W / 2 - .13, zu + .13), (W / 2 - .02, za - .055), (W / 2 - .02, za + .012), (w + .004, za + .012), (w + .004, zt), (.26, zt), (.20, deep - .02), (-.20, deep - .02), (-.26, zt), (-w - .004, zt), (-w - .004, za + .012), (-W / 2 + .02, za + .012), (-W / 2 + .02, za - .055), (-W / 2 + .13, zu + .13)]
    eyes = [circle(s * (W / 2 - .19), zu + .10, .022, 18) for s in BOTH] if m.near else []
    m.add(slab("FRONT PLATE", "body", bump, FRONT, x1, x1 + .012, .002, holes=eyes))
    m.add(slab("REAR PLATE", "body", bump, FRONT, x0 - .012, x0, .002, holes=eyes))
    hw, xl, zl = .20, x0 - .115, n["ladder_z"]
    for s in BOTH:
        m.add(rbox("LADDER SIDE", "body", (.008, .045, zl - zu - .05), (xl + .004, s * hw, (zl + zu + .05) / 2), .001, 1), *(rbox("LADDER SIDE", "body", (.108, .045, .008), (x0 - .058, s * hw, z), .001, 1) for z in (zu + .08, zt - .05)))
    for z in np.arange(zu + .10, zl - .02, .24):
        m.add(tube("STEP", "body", [(xl + .010, -hw - .012, z), (xl + .010, hw + .012, z)], .0135, 12 if m.close else 7))
    m.box(xl, x0, hw, zu + .05, zl)
    m.two(tube("REAR AXLE", "forged", [(xr, .20, r * .985), (xr, W / 2 - v.tyre_w * .49, r * .985)], .030, 18 if m.close else 8))
    trk = (W - v.tyre_w) / 2
    m.two(tube("YOKE BUSH", "body", [(0, trk, za - .0170), (0, trk, za + .010)], .044, 22 if m.close else 10), rbox("YOKE BUSH", "body", (.17, W / 2 - w + .03, .012), (0, (W / 2 - .02 + w - .01) / 2, za + .004), .002, 1))
    if m.light:
        return
    m.add(D.rbox("CHARGER BOX", "body", (.075, .26, .19), (x0 - .050, .385, zu + .22), .004, 1), D.vents((x0 - .0885, .385, zu + .24), (-1, 0, 0), (0, 1, 0), .17, .085, 4, "body"))
    switches(m, (xb + .20, -(yo + .006), za - .085), (0, -1, 0), .20, .11, 3)
    m.add(few(tube("STEER LINK", "forged", [(-.050, -trk + .22, zs + .024), (-.050, trk - .22, zs + .024)], .012, 12)), few(rbox("STEER LINK FOOT", "body", (.030, .040, za - zs - .020), (-.050, s * (trk - .26), (za + zs + .020) / 2 - .004), .003, 1) for s in BOTH))        # (the shaft the hoses of the steering cylinder are tied to)
    t = f"FR {round(n['lift'] * 3.2808)}"
    Q.lower_pull(m, (x0 - .012, .38, zu + .085), (-1, 0, 0))
    for s in BOTH:
        for x in (x0 + .050, x1 - .050):
            P.hazard(m, (x, s * (w + .004), (za + zt) / 2), (0, s, 0))
        P.fleet_plate(m, ((xm + xa) / 2, s * (yo + .0060), za - .155), (0, s, 0), t, .230, .140)
        signs(m, [("warn", .06, (xa - .11, s * (yo + .0055), z0 + .075), (0, s, 0)), ("load", .045, (xa - .20, s * (yo + .0055), z0 + .070), (0, s, 0))])
    signs(m, [("warn", .06, (x0 - .012, -.38, zu + .22), (-1, 0, 0))])


def switches(m, at, to, w, h, n):
    """A plate with toggle switches in a row, a key and a red mushroom."""
    F = D.against(at, to)
    put = lambda p, u, q: p.moved(F[0], F[0] @ np.array([u, q, .003]) + F[1])                              # noqa: E731
    m.add(D.laid(slab("SWITCH PLATE", "ink", rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .004, 2), D.FLAT, -.002, .003, .001), F))
    m.add(put(revolve("STOP BUTTON", "gasred", [(0, 0), (.009, 0), (.009, .012), (.022, .014), (.023, .020), (.014, .026), (0, .027)], 20, "z"), -w * .34, 0))
    for k in range(n):
        m.add(*(put(p, w * (-.06 + .19 * k), -.004) for p in few(revolve("TOGGLE", "zinc", [(0, 0), (.009, 0), (.009, .004), (.005, .006), (.0035, .008), (.0048, .030), (0, .032)], 12, "z"))))


@drawn("wheel", limits=(6200, 1300, 100))
def wheel(m, v):
    """The left wheel: a black solid tyre pressed on a painted steel disc with five bolts."""
    r, w = v.tyre_r, v.tyre_w
    h, q = w / 2, r * .62
    if m.light:
        m.add(revolve("TYRE", "solid_rubber", [(q, -h), (r, -h * .8), (r, h * .8), (q, h), (q, h * .4), (0, h * .4)], 12, angle=50))
        return
    m.add(K.turned("TYRE", "solid_rubber", [(q, -h * .92), (r * .80, -h), (r * .94, -h * .98), (r * .985, -h * .84), (r, -h * .60), (r, -h * .10), (r * .975, -h * .07), (r * .975, h * .07), (r, h * .10), (r, h * .60), (r * .985, h * .84), (r * .94, h * .98), (r * .80, h), (q + .006, h * .94), (q, h * .88)], 56, 36))
    m.add(K.turned("RIM", "body", [(q + .001, -h * .9), (q + .001, h * .80), (q + .006, h * .90), (q - .002, h * .94), (q - .010, h * .86), (q - .014, h * .30), (q - .034, h * .12), (r * .30, h * .12), (r * .27, h * .22), (.004, h * .22), (.004, 0), (q - .02, 0), (q - .01, -h * .9)], 48, 32))
    m.add(K.turned("HUB CAP", "forged", [(0, h * .62), (.020, h * .62), (.030, h * .52), (.032, h * .16), (0, h * .16)], 22, 32))
    if m.close:
        m.add(K.around(bolt((r * .38, h * .12, 0), (0, 1, 0), .012), 5))


# --------------------------------------------------------------------------------------------- the platform
SQ = .034


def bar(m, a, b, k=SQ, name="RAILING", mat="body"):
    """A square tube from corner to corner, along one axis."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = np.abs(b - a)
    m.add(rbox(name, mat, tuple(float(q) if q > 1e-6 else k for q in d), tuple(((a + b) / 2).tolist()), .003, 1 if m.near else 0))


def side_rail(m, x0, x1, y, posts, top, mid, z0=.012, k=SQ):
    """The left side of a railing of square tube: rails with posts between, a foot under each."""
    for z, q in ((top - k / 2, k), (mid, k * .85)):
        bar(m, (x0, y, z), (x1, y, z), q)
    for x in posts:
        bar(m, (x, y, z0), (x, y, top - k), k)


def chain(m, x, y, z, sag=.055):
    """A chain across the way in, from hook to hook."""
    t = np.linspace(-1, 1, 13 if m.close else 7)
    m.add(tube("GATE CHAIN", "chain", [(x, y * q, z - sag * (1 - q * q)) for q in t], .0045 if m.close else .006, 6))
    if m.close:
        P_ = np.array([(x, y * q, z - sag * (1 - q * q)) for q in np.linspace(-1, 1, 44)])
        m.add(rbox("GATE CHAIN", "zinc", (.016 if k % 2 else .005, .020, .005 if k % 2 else .016), p, .002, 0) for k, p in enumerate(P_[1:-1]))


@drawn("arm", limits=(15000, 3600, 300))
def deck(m, v):
    """The platform, 0 = the middle of its front edge at the floor: a floor of plywood in a steel frame, the railing of square tube, chains at the rear."""
    L, hw = v.long, v.wide / 2
    x0, top, mid = -L, P.HIGH, P.MID
    under_floor(m, v, hw, x0, 0.0)
    m.add(rbox("FLOOR", "plywood", (L - .012, 2 * hw - .024, .014), (x0 / 2, 0, -.007), .001, 0), *(few(rbox("FLOOR SEAM", "dark", (.003, 2 * hw - .03, .001), (x, 0, .0004), 0, 0) for x in (x0 * .33, x0 * .67))))
    m.two(few(bolt((x, q, 0), (0, 0, 1), .008, washer=False) for x in np.linspace(x0 + .06, -.08, 6) for q in (hw - .06,)))
    m.box(x0, 0, hw, -v.sizes[0] - .04, .10)
    rails_far(m, x0, 0, hw)
    m.two(slab("TOE BOARD", "body", [(hw - .004, .0), (hw - .004, .10), (hw, .10), (hw, .0)][::-1], FRONT, x0, 0.0, 0))
    m.add(rbox("TOE BOARD", "body", (.004, 2 * hw - .01, .10), (x0 + .002, 0, .05), 0, 0))
    y = hw - .004 - SQ / 2
    xs = [x0 + .025, x0 * .62, x0 * .33, -.022]
    n0 = len(m.parts)
    side_rail(m, x0 + .025 - SQ / 2, -.022 + SQ / 2, y, xs, top, mid)
    if m.near:
        for x in xs:                                                   # sleeves the railing stands in, each with its pin
            m.add(rbox("RAIL SOCKET", "body", (SQ + .012, .010, .13), (x, y - SQ / 2 - .004, .075), .001, 0), few(bolt((x, hw, .060), (0, 1, 0), .010)))
        m.add(slab("RAIL BRACE", "body", [(x0 + .042, mid - .15), (x0 + .19, mid - .01), (x0 + .16, mid - .01), (x0 + .042, mid - .12)], SIDE, y - .003, y + .003, 0))
    m.parts += [p.mirrored() for p in m.parts[n0:]]
    if m.light:
        m.add(rbox("GATE CHAIN", "chain", (.008, 2 * y, .012), (x0 + .025, 0, top - .05), 0, 0))
        return
    for z in (top - .04, mid + .01):
        chain(m, x0 + .025, y - SQ / 2, z)
        m.two(few(rbox("CHAIN HOOK", "zinc", (.012, .024, .030), (x0 + .025, y - SQ / 2 - .008, z), .003, 1)))
    m.add(rbox("SOCKET BOX", "greypaint", (.09, .050, .12), (x0 * .33 + .058, y - .010, .32), .003, 1), few(revolve("SOCKET", "plastic", [(0, .020), (.020, .020), (.024, .014), (.024, 0), (0, 0)], 18, "z").moved(OUTR, (x0 * .33 + .058, y + .012, .32))))
    Q.ways_fixed(m, hw - .078 + .014, .095, .028)
    at = [(-1.250, -(y - .105)), (x0 + .36, y - .105)]
    eyes(m, at)
    for x, q in at:
        P.hook_mark(m, (x, math.copysign(hw - .0042, q), .058), (0, -math.copysign(1, q), 0), .044)
    signs(m, [("load", .075, (x0 * .47, s * hw, .045), (0, s, 0)) for s in BOTH] + [(f"FR {v.count}", .065, (x0 * .80, s * hw, .050), (0, s, 0)) for s in BOTH])


@drawn("arm", limits=(17000, 3400, 240))
def deck_out(m, v):
    """The end that rolls out over the floor, 0 = the middle of the platform's front edge at the floor."""
    hw, L, zf = v.wide / 2, v.ahead + C.TAIL, .040
    top, mid, y = P.HIGH - SQ - .008, P.MID - SQ, hw - .078
    m.add(rbox("FLOOR", "plywood", (L - .006, 2 * y + .02, .012), (-L / 2, 0, zf - .006), .001, 0))
    Q.sheets(m, y + .014, v.ahead, .0255, .095, .004)
    m.add(rbox("FRONT TOE PLATE", "body", (.006, 2 * hw - .02, .125), (.004, 0, .042), .001, 1 if m.near else 0))
    m.box(-.01, .01, hw - .02, -.02, .11)
    n0 = len(m.parts)
    side_rail(m, -L + .03 - SQ / 2, -.016 + SQ / 2, y - .008, [-L + .03, -.016], top, mid, zf - .004)
    m.parts += [p.mirrored() for p in m.parts[n0:]]
    for z, q in ((top - SQ / 2, SQ), (mid, SQ * .85)):
        bar(m, (-.016, -y + .02, z), (-.016, y - .02, z), q)
    m.two(rbox("RAILING", "body", (SQ, SQ, top - SQ - zf), (-.016, .19, (top - SQ + zf) / 2), .003, 1 if m.near else 0))
    by = -.19 - .20
    if m.light:
        m.add(rbox("CONTROL BOX", "greypaint", (.12, .22, .16), (-.10, by + .02, .95), 0, 0))
        return
    # the box of switches hangs on the front rail
    m.add(rbox("CONTROL BOX", "greypaint", (.105, .230, .165), (-.095, by, .955), .004, 1), rbox("BOX HOOK", "greypaint", (.075, .180, .006), (-.070, by, top + .003), .001, 0),
          rbox("BOX HOOK", "greypaint", (.006, .180, .05), (-.106, by, top - .020), .001, 0))
    switches(m, (-.1475, by, .960), (-1, 0, 0), .20, .13, 4)
    m.add(tube("LEVER", "plastic", [(-.148, by - .06, .915), (-.185, by - .06, .930)], .009, 10), K.few(revolve("LEVER", "plastic", [(0, -.014), (.012, -.008), (.014, 0), (.012, .008), (0, .014)], 14, "z").moved(np.eye(3), (-.188, by - .06, .931))))
    m.add(tube("CABLE GLAND", "zinc", [(-.095, by - .04, .875), (-.095, by - .04, .855)], .010, 6))
    C.coil(m, (-.095, by - .04, .860), (-.095, by - .04, zf + .024))
    C.tray_under(m, C.lane(v.sizes[1], v.sizes[7]), v.ahead, zf, sheet=.012, to=(-.095, by - .04))
    P.anchor(m, (-.42, -(y - .080), zf + .001), (1, 0, 0), back=.012 + .0005)
    P.hook_mark(m, (-.42, -(y + .0095), .072), (0, 1, 0), .036)
    Q.lock(m, v.ahead, -lock_y(y), zf)
    signs(m, [("load", .080, (.0071, .12, .046), (1, 0, 0)), ("warn", .060, (.0071, -.12, .046), (1, 0, 0))])


MODULES = (Arm("scissor_old", "Scissor, about 1990", None, moves=(LIFT, DECK), stands=STANDS, **{**HOW, "version": 1}), Body("scissor_old_tub", "Square boxes between the wheels", tub, budget=BODY_MOST, asks=BODY),
           Run("scissor_old_run", "Four solid wheels on painted discs", None, asks=runs.ROWS, wheels=runs.four, steers=("front",), angle={"front": 58.0}, wheel="scissor_old_wheel", beam=False),
           Shape("scissor_old_wheel", "Solid wheel, painted disc", wheel, budget=(6200, 1300, 100), asks=("tyre_r", "tyre_w")), Shape("scissor_old_deck", "Platform", deck, version=2, budget=(15000, 3600, 300), asks=("long", "wide", "sizes", "count", "ahead")),
           Shape("scissor_old_out", "Platform's end", deck_out, version=2, budget=(17000, 3400, 240), asks=("wide", "ahead", "sizes")))
