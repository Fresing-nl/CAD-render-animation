"""Heavy recovery (task 0894f; first version 0883i): lockers along both sides, a boom that lifts (fixed, or turning on a ring with three sections), a winch, the underlift that
folds up behind and lies out flat under a broken-down truck, legs at the rear.

``shape(v)``: read off a maker's drawing (tasks/0894/REF-special.md, "Heavy recovery") – its picture's points through ``D`` and ``H``, so one can check it against the sheet at any time.
``stance(v)`` = how it stands: the drawing, the poses and a clip read both. Angles: ``lift`` = the boom above its rest, ``turn`` = the turning boom, ``fold`` = the underlift
(90 = upright as on the road, 0 = flat, −15 = tilted down), ``out`` / ``reach`` 0 … 1, ``low`` = the mast let down, ``legs`` = down.
"""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._booms import SUB, Rig, bend_line, hull, math, np, rect, rounded, turn
from .recovery import tools

S = .00654                                                  # metres of one step of the drawing
Y = 1.25
OVER = .56                                                 # what reaches behind the truck's frame: the mast stands there
WALL = .60                                                  # how deep the lockers are
ROOF, TOP = 1.92, 1.12                                      # the tall lockers in front, those along the sides
STANCES = {  # turn, lift, out, head, rope, fold, reach, low, legs, side legs
    "road": (0, 0, 0, 0, .16, 90, 0, 0, 0, 0),
    "tow": (0, 0, 0, 0, .16, 0, .45, .82, 0, 0),
    "work": (0, 22, .5, 0, 1.7, 0, .30, .82, 1, 1),
    "side": (68, 38, .7, 0, 2.4, 90, 0, 0, 1, 1),
}


def stance(v):
    k = ("turn", "lift", "out", "head", "rope", "fold", "reach", "low", "legs", "wide")
    got = getattr(v, "stand", None) or STANCES.get(v.pose, STANCES["road"])
    e = SimpleNamespace(**dict(zip(k, got)))
    if v.boom == "fixed":
        e.turn = 0
    return e


def shape(v):
    L = v.length
    D = lambda x: L - (1000 - x) * S                                      # noqa: E731
    H = lambda y: (742 - y) * S                                           # noqa: E731
    g = SimpleNamespace(L=L, D=D, H=H, front=.86)
    g.pin = (D(342), H(667))                                              # the boom's hinge, in front
    g.boom = [(D(x), H(y)) for x, y in ((372, 558), (972, 558), (966, 610), (944, 650), (905, 668), (872, 662), (838, 650), (780, 643), (500, 632), (470, 640), (412, 684), (318, 684), (236, 655), (236, 630), (345, 630), (362, 618))]
    g.ram = ((D(712), H(690)), (D(853), H(577)))
    g.sheave = (D(1000), H(606))
    # the mast with the underlift: slanting, let down along itself
    g.foot = (L - .14, -v.frame_z + .80)                                  # the underlift's pin on the road
    top = (L - .54, 1.04)
    u = np.array([g.foot[0] - top[0], g.foot[1] - top[1]])
    g.top, g.u = top, u / np.linalg.norm(u)
    g.travel = .30
    # the turning one: its ring's axis, the hinge, the boom's middle
    g.c = max(2.35, L * .47)
    g.zr = SUB + .34
    g.hinge = (g.c - .34, 1.60)
    g.zb = 1.66
    g.s = [(bend_line(.42 - .05 * k, .50 - .065 * k, .5, .62), g.hinge[0] - .22 + .5 * k, L - .62 + .14 * k) for k in range(3)]
    g.stroke = L - g.hinge[0] - 1.55
    g.gap = 1.02 if v.boom == "turning" else 0                            # where the side legs stand between the lockers
    return g


# ------------------------------------------------------------------------------------------------ the lockers
def cupboards(b, v, g):
    L, f, open_ = g.L, g.front, v.doors == "open"
    a = f + (.27 if v.boom == "turning" else .01)
    c = L - .96
    shut = "roller" if v.shutters == "roller" else "flap"
    n = max(2, round((c - a) / (1.15 if L < 7.3 else 1.55)))
    for s in (1, -1):
        b.lockers("LOCKER", "body", .02, f, SUB, ROOF, Y, WALL, 1, s, open_, "tall_locker", hinge="front", inside=tools, shut=shut)
        b.lockers("LOCKER", "body", a, c, SUB, TOP, Y, WALL, n, s, open_, "locker", inside=tools, shut=shut)
        b.box("TOP DECK", "alu", (a - .01, c + .01), tuple(sorted((s * (Y - WALL - .02), s * (Y + .010)))), (TOP, TOP + .014), .004)
        k = tuple(sorted((s * (Y - WALL + .02), s * (Y - .04))))
        b.chequer((a + .03, c - .03), k, TOP + .014, pitch=.075 + .006 * L)
        b.box("LOCKER SILL", "stainless", (a, c), tuple(sorted((s * (Y - .02), s * (Y + .012)))), (SUB - .014, SUB + .020), .003)
        for q in np.linspace(a + .5, c - .5, 2) if v.lights == "yes" and b.near else ():                # lamps that light the road beside it
            b.box("SCENE LAMP", "black", (q - .11, q + .11), tuple(sorted((s * (Y - .07), s * (Y + .004)))), (TOP + .016, TOP + .085), .008)
            b.box("SCENE LAMP GLASS", "white_lamp", (q - .095, q + .095), tuple(sorted((s * (Y + .003), s * (Y + .008)))), (TOP + .028, TOP + .073), 0)
        if not open_:
            b.stickers(c - .36, s * (Y + .0095), SUB + .17, "y", s, "wbp")
        if v.trim == "yes":                                               # bright strips along the lockers' foot and top
            for z in (SUB + .006, TOP - .012):
                b.box("TRIM", "chrome", (a, c), tuple(sorted((s * (Y + .001), s * (Y + .007)))), (z - .014, z + .014), .002)
    b.box("LOCKER ROOF", "alu", (.0, f + .01), (-Y - .008, Y + .008), (ROOF, ROOF + .030), .008)
    b.sheet("MIDDLE WALL", "body", [(-Y + WALL, SUB), (Y - WALL, SUB), (Y - WALL, ROOF), (-Y + WALL, ROOF)], "front", f - .03, f - .012)
    # the deck between them: plate on the subframe, seen under the boom
    b.box("MIDDLE DECK", "alu", (f, L - .66), (-Y + WALL, Y - WALL), (SUB + .10, SUB + .112), 0)
    b.chequer((f + .03, L - .70), (-Y + WALL + .03, Y - WALL - .03), SUB + .112, pitch=.085 + .006 * L)
    # the rear corners: lower cupboards with the levers, a step, grips
    for s in (1, -1):
        b.box("REAR CUPBOARD", "body", (c + .02, L - .42), tuple(sorted((s * (Y - WALL), s * (Y - .135)))), (SUB, .72), .012)
        d = (c + L - .42) / 2 + .01
        b.box("LEVER NICHE", "black", (c + .08, L - .48), tuple(sorted((s * (Y - .137), s * (Y - .130)))), (.30, .66), .006)
        for q in (c + .02, L - .43):                                      # its cheeks, a small roof over the levers
            b.sheet("NICHE CHEEK", "body", [(s * (Y - .136), SUB), (s * (Y - .02), SUB), (s * (Y - .004), .16), (s * (Y - .004), .66), (s * (Y - .03), .72), (s * (Y - .136), .72)], "front", q, q + .010)
        b.box("LEVER SHELF", "body", (c + .02, L - .42), tuple(sorted((s * (Y - .137), s * (Y - .006)))), (.255, .270), .003)
        if b.near:
            with b.set_at((d, s * (Y - .078), .34), None):
                b.levers(0, 0, -.06, 7, "y" if s > 0 else "-y", .046, .13)
            b.lathe("STOP BUTTON", "red_hose", [(0, .040), (.022, .036), (.026, .026), (.014, .018), (.014, 0), (0, 0)], (L - .52, s * (Y - .131), .60), (0, s, 0), 16)
        b.box("CUPBOARD TOP", "alu", (c + .01, L - .41), tuple(sorted((s * (Y - WALL), s * (Y + .002)))), (.72, .734), .003)
        b.pipe("GRAB HANDLE", "stainless", [(c + .06, s * (Y - .05), .734), (c + .06, s * (Y - .05), 1.42), (c + .06, s * (Y - .32), 1.42), (c + .06, s * (Y - .32), .734)], .017, 9, bend=.06)
        b.pipe("CLIMB BAR", "stainless", [(L - .40, s * (Y - .10), .16), (L - .36, s * (Y - .10), .16), (L - .36, s * (Y - .46), .16), (L - .40, s * (Y - .46), .16)], .013, 8)
        b.pipe("CLIMB BAR", "stainless", [(L - .40, s * (Y - .10), .46), (L - .36, s * (Y - .10), .46), (L - .36, s * (Y - .46), .46), (L - .40, s * (Y - .46), .46)], .013, 8)
    b.side_markers(Y + .012, SUB - .012, .5, L - 1.1)
    b.tape(.06, L - 1.0, Y + .0085, TOP - .040, .024)


def light_bridge(b, v, g):
    """The bridge over the cab's rear edge: two posts, the bar with its beacons and search lamps."""
    if v.lights != "yes":
        return
    z = ROOF + .20
    for s in (1, -1):
        b.pipe("LIGHT BRIDGE", "stainless", [(.22, s * 1.10, ROOF + .02), (.22, s * 1.10, z - .05), (.14, s * 1.0, z)], .026, 10, bend=.05)
    b.beam("LIGHT BRIDGE BAR", "stainless", (.14, -1.06, z), (.14, 1.06, z), .10, .05, .012)
    b.beacon(.14, .92, z + .025, "body_beacon", both=True)
    b.work_lamp(.19, .52, z + .09, "bridge_lamp", (1, 0, -.3), both=True, size=.10)


# ------------------------------------------------------------------------------------------------ the booms
def fixed(b, v, g, e):
    """The boom that lies along the body: a welded box, cranked in front, the winch on its nose, the sheave head at the rear."""
    D, H = g.D, g.H
    w = .21
    pd, pz = g.pin
    b.lugs("BOOM BRACKET", "works", g.pin, [(D(275), H(735)), (D(410), H(735)), (D(410), H(704)), (D(275), H(706))], .115, 2 * w + .03, .035)
    if b.close:
        for s in (1, -1):
            b.bolts([(D(x), s * (w + .052), H(726)) for x in (288, 315, 342, 369, 396)], "y", .016)
    for s in (1, -1):                                                     # the long beds the rams stand on
        b.box_beam("RAM BED", "works", [(D(640), .20), (D(662), H(688)), (D(895), H(688)), (D(900), .20)], *sorted((s * .235, s * .37)))
        b.lugs("RAM FOOT", "works", g.ram[0], [(g.ram[0][0] - .16, .34), (g.ram[0][0] + .12, .34)], .070, .115, .020, y=s * .30)
    t = math.radians(e.lift)
    at = lambda q: (pd + (q[0] - pd) * math.cos(t) - (q[1] - pz) * math.sin(t), pz + (q[0] - pd) * math.sin(t) + (q[1] - pz) * math.cos(t))          # noqa: E731
    q = at(g.ram[1])
    n0 = math.hypot(g.ram[1][0] - g.ram[0][0], g.ram[1][1] - g.ram[0][1])
    for s in (1, -1):
        b.cylinder((g.ram[0][0], s * .30, g.ram[0][1]), (q[0], s * .30, q[1]), .078, .66, stroke=n0, stages=2 if e.lift else 1, mat="steel_grey")
    with b.move("boom", (pd, 0, pz), "y", 25.0, e.lift):
        b.box_beam("BOOM", "second", g.boom, -w, w, web=.014, flange=.016)
        for s in (1, -1):
            b.sheet("RAM EAR", "second", hull([g.ram[1]], .085, [(D(805), H(566)), (D(895), H(566))]), "side", *sorted((s * (w - .012), s * (w + .022))), .003)
            b.pipe("RAM EAR PIN", "steel", [(g.ram[1][0], s * (w + .02), g.ram[1][1]), (g.ram[1][0], s * .385, g.ram[1][1])], .040, 16)
            b.sheet("RAM EAR", "second", hull([g.ram[1]], .085, [(D(815), H(566)), (D(888), H(566))]), "side", *sorted((s * .382, s * .404)), .003)
            b.box("RAM EAR ROOF", "second", (D(808), D(894)), tuple(sorted((s * (w - .01), s * .404))), (H(566) - .004, H(566) + .014), .003)
            b.lathe("PIN COLLAR", "steel", [(0, 0), (.058, 0), (.058, .018), (0, .018)], (g.ram[1][0], s * .404, g.ram[1][1]), (0, s, 0), 18)
            for x in (437, 472, 590, 700) if b.near else ():               # stiffeners welded on the web
                b.box("BOOM RIB", "second", (D(x) - .006, D(x) + .006), tuple(sorted((s * (w - .014), s * (w + .004)))), (H(628), H(560)), 0)
            b.pipe("LASHING EYE", "steel", [(D(603) - .05, s * (w - .05), H(556)), (D(603) - .05, s * (w - .05), H(530)), (D(603) + .05, s * (w - .05), H(530)), (D(603) + .05, s * (w - .05), H(556))], .012, 8, bend=.03)
        b.box("NOSE PLATE", "second", (D(232), D(345)), (-.36, .36), (H(631), H(631) + .018), .004)
        for s in (1, -1):
            b.sheet("NOSE GUSSET", "second", [(D(345), H(684) + .02), (D(345), H(631)), (D(236), H(631)), (D(236), H(655))], "side", *sorted((s * .30, s * .314)))
        big = b.winch(D(287), 0, H(630) + .016, .44, .125, .60, .022, "second", 1, 3, base="second")
        b.rope([(D(287), .05, big + .19), (D(372) + .02, .02, H(575)), (D(400), 0, H(585))], .011)
        spare(b, v, D(600), H(556), w)
        head(b, g, e, g.sheave, D(974), (0,), "second", e.lift, .165)


def head(b, g, e, at, d0, ropes, mat, back, r):
    """The sheave head that turns about the boom's own axis, a rope over each sheave with its hook; the rope hangs plumb whatever the boom does."""
    d, z = at
    b.pipe("HEAD FLANGE", "steel", [(d0 - .01, 0, z + .015), (d0 + .030, 0, z + .015)], .150, 22)
    b.bolts([(d0 + .030, .125 * math.cos(q), z + .015 + .125 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 10, endpoint=False)], "x", .012)
    with b.move("sheave_head", (d0, 0, z + .015), "x", 180.0, e.head):
        w = .052 + .115 * (len(ropes) - 1) / 2
        o = hull([(d, z)], r + .030, [(d0 + .022, z + .13), (d0 + .022, z - .10)])
        for s in (1, -1):
            b.sheet("SHEAVE PLATE", mat, o, "side", *sorted((s * w, s * (w + .016))), .003, holes=[rounded([(d0 + .06, z - .03), (d0 + .10, z - .06), (d0 + .10, z + .08), (d0 + .06, z + .05)], .01, 2)] if d - r - d0 > .05 else ())
        if len(ropes) > 1:
            b.sheet("SHEAVE PLATE", mat, o, "side", -.006, .006)
        b.pipe("SHEAVE PIN", "steel", [(d, -w - .034, z), (d, w + .034, z)], .036, 16)
        b.box("HEAD PLATE", mat, (d0 + .024, d0 + .040), (-w - .016, w + .016), (z - .11, z + .13), .003)
        if b.near:                                                        # what keeps the rope in its groove, the pin's keeper plates, the swivel's collar
            for t in (35, 100, 165):
                q = (d + (r + .012) * math.cos(math.radians(t)), z + (r + .012) * math.sin(math.radians(t)))
                b.pipe("ROPE GUARD", "steel", [(q[0], -w - .010, q[1]), (q[0], w + .010, q[1])], .009, 8)
            for s in (1, -1):
                b.lathe("PIN BOSS", mat, [(0, 0), (.072, 0), (.072, .014), (.060, .018), (0, .018)], (d, s * (w + .016), z), (0, s, 0), 20)
            b.pipe("SWIVEL COLLAR", mat, [(d0 + .026, 0, z + .015), (d0 + .052, 0, z + .015)], .118, 22)
        for k, y in enumerate(ropes):
            b.sheave((d, y, z), r, .062)
            q = (d + (r - .012) * (-1 if e.rope < .3 else 1), y, z)       # on the road the hook hangs before the sheave, between boom and underlift
            if e.rope < .3:
                q = (d - r + .012, y, z)
            with b.move("hook_line" + ("" if k == 0 else "_2"), (q[0], y, z), "y", 70.0, -back):
                n = e.rope + (.0 if k == 0 else .22 if e.rope > .3 else 0)
                b.rope([(q[0], y, z + .02), (q[0], y, z - n)], .011)
                b.lathe("ROPE SOCKET", "steel", [(0, 0), (.020, 0), (.032, -.075), (.032, -.10), (0, -.10)], (q[0], y, z - n + .02), "z", 14)
                b.hook((q[0], y, z - n - .07), 1.05)


def spare(b, v, d, z, w):
    if v.spare != "yes":
        return
    b.lathe("SPARE WHEEL", "rubber", [(.30, .0), (.47, .0), (.515, .035), (.515, .245), (.47, .28), (.30, .28), (.30, .0)], (d, 0, z + .030), "z", 34)
    b.lathe("SPARE RIM", "rim", [(0, .10), (.14, .10), (.17, .13), (.24, .13), (.285, .02), (.30, .02), (.30, .26), (.285, .26), (.24, .16), (0, .14)], (d, 0, z + .030), "z", 30)
    if b.close:                                                           # tread blocks, the clamp over the rim
        for q in np.linspace(0, 2 * math.pi, 40, endpoint=False):
            for h in (.085, .205):
                q1 = q + (.08 if h > .1 else 0)
                b.beam("SPARE TREAD", "rubber", (d + .511 * math.cos(q1 - .055), .511 * math.sin(q1 - .055), z + .03 + h - .03), (d + .511 * math.cos(q1 + .055), .511 * math.sin(q1 + .055), z + .03 + h + .03), .014, .085, 0)
    b.beam("SPARE CLAMP", "steel", (d - .20, 0, z + .215), (d + .20, 0, z + .215), .07, .025, .004)
    b.box("SPARE FOOT", "steel", (d - .20, d + .20), (-w + .02, w - .02), (z, z + .032), .004)
    b.lathe("SPARE NUT", "steel", [(0, 0), (.06, 0), (.06, .02), (.02, .03), (.02, .09), (0, .09)], (d, 0, z + .165), "z", 16)


def turning(b, v, g, e):
    """The boom on its ring: a box under it, the turret with the two winches behind, three sections, two ropes."""
    c, zr = g.c, g.zr
    b.sheet("RING BASE", "works", rounded([(c - .92, -.50), (c + .92, -.50), (c + .92, .50), (c - .92, .50)], .06, 3), "top", SUB + .02, zr - .02, .010)
    for s in (1, -1) if b.near else ():
        b.bolts([(c + q, s * .42, zr - .02) for q in np.linspace(-.82, .82, 7)], "z", .016)
    b.slew_ring(c, zr - .02, .56, .13, 32)
    b.slew_drive(c - .74, .24, zr - .02, .40)
    z0 = zr + .11
    with b.move("turret", (c, 0, zr), "z", 360.0, e.turn):
        hd, hz = g.hinge
        b.lathe("TURRET TABLE", "second", [(0, 0), (.57, 0), (.575, .01), (.575, .04), (.565, .05), (0, .05)], (c, 0, z0 - .004), "z", 40)
        w = .21 + .035
        o = [(c - .50, z0 + .04), (c + .50, z0 + .04), (c + .56, z0 + .20), (c + .46, 1.17), (c + .16, 1.22), *[(hd + .15 * math.cos(t), hz + .15 * math.sin(t)) for t in np.radians(np.linspace(-20, 180, 10))], (hd - .40, 1.34), (hd - .52, 1.20), (c - .55, 1.16)]
        for s in (1, -1):
            b.box_beam("TURRET CHEEK", "second", o, *sorted((s * w, s * (w + .075))), web=.010, flange=.014)
            b.lathe("PIN BOSS", "second", [(0, 0), (.115, 0), (.115, .018), (.10, .024), (0, .024)], (hd, s * (w + .075), hz), (0, s, 0), 24)
            b.lathe("BOOM PIN", "steel", [(0, 0), (.068, 0), (.068, .040), (.055, .046), (0, .046)], (hd, s * (w + .075), hz), (0, s, 0), 20)
            b.lugs("RAM FOOT", "second", (c + .40, 1.10), [(c + .20, 1.02), (c + .46, 1.02)], .065, .11, .018, y=s * .155, pin=False)
        b.box("TURRET WEB", "second", (c - .45, c + .45), (-w, w), (z0 + .05, z0 + .07), 0)
        b.box("TURRET WEB", "second", (c - .46, c - .44), (-w, w), (z0 + .05, 1.16), 0)
        b.box("WINCH FLOOR", "second", (hd - .86, hd - .10), (-.43, .43), (1.185, 1.205), .004)
        for s in (1, -1):
            b.sheet("FLOOR GUSSET", "second", [(hd - .80, 1.188), (hd - .05, 1.188), (hd - .05, .96), (hd - .30, 1.02)], "side", *sorted((s * .30, s * .316)))
            big = b.winch(hd - .56, s * .215, 1.204, .20, .10, .46, .016, "second", s, 3, base="second")
        t = math.radians(e.lift)
        at = lambda x, z: (hd + x * math.cos(t) - (z - hz) * math.sin(t), hz + x * math.sin(t) + (z - hz) * math.cos(t))                         # noqa: E731
        x0, z1 = 1.62, g.zb - .25 - .075
        q = at(x0, z1)
        n0 = math.hypot(hd + x0 - c - .40, z1 - 1.10)
        for s in (1, -1):
            b.cylinder((c + .40, s * .115, 1.10), (q[0], s * .115, q[1]), .070, .66, stroke=n0, stages=2 if e.lift > 20 else 1, mat="steel_grey")
            b.bundle([(c - .30, s * .19, z0 + .3), (c - .1, s * .20, 1.20), at(-.02, g.zb - .10)[:1] + (s * .19,) + at(-.02, g.zb - .10)[1:]], 2, .013)
        with b.move("boom", (hd, 0, hz), "y", 55.0, e.lift):
            for s in (1, -1):
                b.sheet("BOOM DOUBLER", "second", hull([(hd, hz)], .12, [(hd - .20, g.zb + .235), (hd + .95, g.zb + .235), (hd + 1.1, g.zb + .02)]), "side", *sorted((s * .209, s * .224)), .003)
            b.lugs("RAM LUG", "second", (hd + x0, z1), [(hd + x0 - .26, g.zb - .245), (hd + x0 + .26, g.zb - .245)], .072, .33, .020)
            b.rope([(hd - .50, .10, 1.204 + .24 + .14), (hd - .18, .09, g.zb + .30), (g.s[0][2] - .1, .09, g.zb + .285)], .009)
            b.rope([(hd - .50, -.10, 1.204 + .24 + .14), (hd - .18, -.09, g.zb + .30), (g.s[0][2] - .1, -.09, g.zb + .285)], .009)
            for d in (hd - .16, g.s[0][2] - .10):
                b.box("ROPE GUIDE", "second", (d - .05, d + .05), (-.17, .17), (g.zb + .25, g.zb + .272), .003)
                b.pipe("ROPE GUIDE", "steel", [(d, -.16, g.zb + .325), (d, .16, g.zb + .325)], .012, 8)
                for s in (1, -1):
                    b.box("ROPE GUIDE", "second", (d - .03, d + .03), (s * .165 - .005, s * .165 + .005), (g.zb + .27, g.zb + .345), .002)
            b.telescope("boom", g.s, g.zb, 0.0, g.stroke, e.out, 1, ("second", "inner"), "BOOM", tip=lambda: tip(b, g, e))
    _ = big


def tip(b, g, e):
    d = g.s[-1][2]
    w = .17
    for s in (1, -1):
        b.sheet("BOOM CHEEK", "second", rounded([(d - .30, g.zb - .16), (d + .05, g.zb - .19), (d + .05, g.zb + .24), (d - .30, g.zb + .20)], .03, 3), "side", *sorted((s * (w - .002), s * (w + .014))), .003)
    b.box("BOOM END", "second", (d + .030, d + .050), (-w, w), (g.zb - .19, g.zb + .24), .003)
    head(b, g, e, (d + .29, g.zb + .02), d + .05, (.0575, -.0575), "second", e.lift, .165)


# ------------------------------------------------------------------------------------------------ the underlift
def underlift(b, v, g, e):
    """The mast at the truck's end, the arm that folds, slides out twice and carries the cross head with axle forks or wheel frames."""
    L = g.L
    w = .150
    R = math.degrees(math.atan2(g.u[0], -g.u[1]))                         # how the mast slants
    n = float(np.hypot(g.foot[0] - g.top[0], g.foot[1] - g.top[1]))
    top, u = np.array(g.top), g.u
    P = lambda s: tuple(top + u * s)                                      # noqa: E731
    for s in (1, -1):                                                     # the plates that hold it to the frame's end
        b.sheet("MAST CARRIER", "works", rounded([(L - .98, -.16), (L - .98, .20), (L - .62, .46), (L - .30, .46), (L - .18, -.10), (L - .30, -.20)], .04, 3), "side", *sorted((s * (w + .012), s * (w + .034))), .003)
        b.bolts([(L - .92 + .10 * k, s * (w + .036), z) for k in range(3) for z in (-.08, .02, .12)], "y", .014)
    a, c = P(.0), P(n - .30)
    b.beam("MAST", "works", (a[0], 0, a[1]), (c[0], 0, c[1]), 2 * w, .27, .012, wall=.014)
    for s in (.35, n - .36):
        q0, q1 = P(s - .05), P(s + .05)
        b.beam("MAST BAND", "works", (q0[0], 0, q0[1]), (q1[0], 0, q1[1]), 2 * w + .036, .306, .006, wall=.02)
    if b.close:                                                           # the hoses that feed the underlift, in a bow down to its pin
        for k in range(4):
            y = -.12 + .08 * k
            b.hose([(a[0] - .20, y, a[1] - .10), (a[0] - .30, y, a[1] - .35), (c[0] - .30, y * .8, c[1] + .10), (g.foot[0] - .34, y * .8, g.foot[1] + .22), (g.foot[0] - .16, y * .7, g.foot[1] + .05)], .013)
    b.box("MAST CAP", "black", (a[0] - .10, a[0] + .12), (-w + .02, w - .02), (a[1] - .02, a[1] + .012), .006)
    far = (-g.travel * u[0], 0, g.travel * u[1])
    fd, fz = g.foot
    with b.move("mast", (0, 0, 0), "slide", far, e.low):
        a, c = P(n - .95), P(n - .06)
        b.beam("MAST INNER", "galv", (a[0], 0, a[1]), (c[0], 0, c[1]), 2 * w - .034, .225, .008)
        for s in (1, -1):
            b.sheet("MAST FORK", "works", hull([(fd, fz)], .095, [(fd - .26, fz + .26), (fd + .02, fz + .30), (fd - .30, fz + .06)]), "side", *sorted((s * .150, s * .174)), .003)
            b.lathe("ARM PIN", "steel", [(0, 0), (.050, 0), (.050, .030), (0, .030)], (fd, s * .245, fz), (0, s, 0), 18)
        b.pipe("ARM PIN", "steel", [(fd, -.245, fz), (fd, .245, fz)], .045, 18)
        with b.move("underlift", (fd, 0, fz), "y", 90.0, e.fold):
            arm(b, v, g, e, fd, fz)


def arm(b, v, g, e, d, z):
    A = lambda pts: [(d + p, z + q) for p, q in pts]                       # noqa: E731
    o = A([(-.30, -.458), (-.335, -.30), (-.27, -.02), (-.10, .088), *[(.095 * math.sin(t), .095 * math.cos(t)) for t in np.radians((-30, 0, 30, 60))], (.13, -.02), (.20, -.13), (.32, -.215), (.92, -.245), (1.02, -.30), (1.12, -.458)])
    for s in (1, -1):
        b.sheet("ARM SIDE", "works", o, "side", *sorted((s * .190, s * .233)), .004)
        if b.near:
            b.sheet("ARM COVER", "black", A([(-.22, -.42), (-.12, -.10), (-.02, -.08), (-.02, -.42)]), "side", *sorted((s * .232, s * .240)), .002)
            b.bolts([(d + p, s * .241, z + q) for p, q in ((-.19, -.39), (-.05, -.39), (-.05, -.25), (-.05, -.12), (-.13, -.16))], "y", .009)
            for k in range(2):
                b.pipe("CHAIN PEG", "steel", [(d + .44 + .30 * k, s * .23, z - .30), (d + .44 + .30 * k, s * .275, z - .30)], .020, 12)
    b.box("ARM BOTTOM", "works", (d - .30, d + 1.115), (-.195, .195), (z - .458, z - .444), 0)
    if v.stripes == "yes" and b.near:                                     # red and white on what looks to the rear while it is folded up
        for k in range(8):
            b.box("ARM BOARD", "lens_red" if k % 2 else "plate_white", (d + .12 + .09 * k, d + .21 + .09 * k), (-.15, .15), (z - .4592, z - .4570), 0)
    for s in (1, -1):
        b.stickers(d + .62, s * .2335, z - .40, "y", s, "wpl")
    b.box("ARM TOP", "works", (d + .30, d + .94), (-.195, .195), (z - .262, z - .248), 0)
    b.box("ARM STEP", "alu", (d + .34, d + .90), (-.185, .185), (z - .249, z - .243), 0)
    b.chequer((d + .35, d + .89), (-.18, .18), z - .243, pitch=.055)
    b.box("ARM FRONT", "works", (d - .312, d - .296), (-.195, .195), (z - .45, z - .22), 0)
    m = z - .350
    b.collar("works", rect_line(.176, .080), d + 1.12, m, wide=.07, thick=.014, pads=False, name="ARM COLLAR") if b.near else None
    with b.move("arm_2", (0, 0, 0), "slide", (-1.2, 0, 0), e.reach):
        b.beam("ARM INNER", "works_2", (d + .10, 0, m), (d + 1.17, 0, m), .335, .150, .010, wall=.012)
        b.collar("works_2", rect_line(.158, .066), d + 1.17, m, wide=.05, thick=.012, pads=False, name="ARM COLLAR") if b.near else None
        with b.move("arm_3", (0, 0, 0), "slide", (-1.2, 0, 0), e.reach):
            b.beam("ARM INNER", "works_2", (d + .20, 0, m), (d + 1.24, 0, m), .290, .118, .010)
            cross_head(b, v, d + 1.44, m, e)


def rect_line(a, c):
    return [(a, c), (-a, c), (-a, -c), (a, -c)]


def cross_head(b, v, d, z, e):
    """The head at the arm's end: two plates round its upright pin, the bar across, the holders with what grips the axle."""
    for s in (1, -1):
        b.sheet("HEAD TONGUE", "works", [(d - .24, -.145), (d - .24, .145), (d - .06, .085), (d + .02, .05), (d + .02, -.05), (d - .06, -.085)], "top", z + s * .052 - .008, z + s * .052 + .008, .002)
    with b.move("cross_head", (d, 0, z), "z", 40.0, 0.0):
        for s in (1, -1):
            b.sheet("CROSS PLATE", "works_2", rounded([(d - .10, -.09), (d - .10, .09), (d + .10, .27), (d + .23, .27), (d + .23, -.27), (d + .10, -.27)], .035, 3), "top", z + s * .070 - .008, z + s * .070 + .008, .002)
        b.lathe("CROSS PIN", "red_hose", [(0, -.095), (.074, -.095), (.074, .088), (.060, .096), (0, .096)], (d, 0, z), "z", 24)
        b.beam("CROSS BAR", "works_2", (d + .165, -.66, z), (d + .165, .66, z), .118, .118, .010)
        c = d + .165
        for s in (1, -1):
            y = s * .47
            b.beam("HOLDER SLEEVE", "works", (c, y - .115, z), (c, y + .115, z), .152, .152, .010)
            b.pipe("LOCK KNOB", "red_hose", [(c + .075, y, z + .03), (c + .125, y, z + .03)], .016, 10)
            if v.grip == "forks" or e.fold > 45:                           # an axle fork: a stem and its open cup
                b.beam("AXLE FORK", "steel", (c, y, z + .06), (c, y, z + .20), .07, .07, .008)
                a = np.radians(np.linspace(200, 340, 9))
                for q in (-.035, .035):
                    out = [(c + .110 * math.cos(t), z + .315 + .110 * math.sin(t)) for t in a] + [(c + .115, z + .375), (c + .070, z + .375)] + [(c + .066 * math.cos(t), z + .315 + .066 * math.sin(t)) for t in a[::-1]] + [(c - .070, z + .375), (c - .115, z + .375)]
                    b.sheet("AXLE FORK CUP", "steel", out, "side", y + q - .016, y + q + .016, .003)
            else:                                                          # a wheel frame: two bars round the tyre, a cross bar behind it
                y = s * .98
                b.beam("FRAME BAR", "works", (c, s * .60, z), (c, s * 1.16, z), .085, .085, .008)
                for q in (-.19, .19):
                    b.beam("WHEEL FRAME", "works", (c, y + q, z - .02), (c + .92, y + q, z - .02), .05, .10, .008)
                for q in (.22, .88):
                    b.pipe("WHEEL FRAME ROLL", "steel", [(c + q, y - .20, z - .01), (c + q, y + .20, z - .01)], .036, 14)
        for s in (1, -1):
            b.pipe("CHAIN EYE", "steel", [(d + .23, s * .15 - .035, z), (d + .285, s * .15 - .030, z), (d + .285, s * .15 + .030, z), (d + .23, s * .15 + .035, z)], .013, 8, bend=.02)


# ------------------------------------------------------------------------------------------------ legs, rear
def feet(b, v, g, e):
    """The rear legs, 2.45 m apart; the turning boom has two more in front that slide out."""
    d = g.L - .29
    zf = -v.frame_z
    b.box("REAR BEAM", "works", (d - .09, d + .09), (-1.02, 1.02), (.0, .20), .010)
    for s in (1, -1):
        n = "L" if s > 0 else "R"
        b.leg(f"leg_rear.{n}", d, s, 1.118, .10, .60, zf, e.legs if v.boom == "turning" else 0.0, e.legs, .55, beam=(.14, .17), post=.17, rest=.52, mat="works", beam_mat="works_2", tape=v.stripes == "yes", plates=.60 if v.boom == "turning" else 0)
        if v.boom == "turning":
            k = g.front + .14
            q = .09 * s
            b.box("LEG TUBE", "works", (k + q - .086, k + q + .086), (-1.0, 1.0), (.008, .222), .010)
            b.leg(f"leg_front.{n}", k, s, 1.118, .115, TOP - .10, zf, e.wide, e.legs, 1.62, beam=(.14, .18), post=.17, rest=.52, mat="works", beam_mat="works_2", tape=v.stripes == "yes", plates=.60)
    b.road_lamps(d + .115, -.115, .80, -.50, .02, d + .092)
    for s in (1, -1):
        b.box("LAMP BRACKET", "black", (d + .02, d + .06), tuple(sorted((s * .66, s * .94))), (-.10, .02), .004)
    b.box("FRAME END", "works", (g.L - .60, g.L - .585), (-.44, .44), (-.26, SUB), .004)
    if v.stripes == "yes":
        for s in (1, -1):
            b.stripes("front", tuple(sorted((s * (.42 if s > 0 else .77), s * 1.0))), (.03, .17), d + .091, step=.10, lean=s, out=1)
    b.tape_rear(d + .0935, .78, .98, .012, .016)


def make(v):
    b, g, e = Rig(v), shape(v), stance(v)
    b.keep = ("BOOM", "BOOM INNER", "BOOM WEB", "RAM BARREL", "RAM ROD", "MAST", "MAST INNER", "ARM SIDE", "ARM INNER", "CROSS BAR", "LOCKER DOOR", "LOCKER POST", "TURRET CHEEK", "SPARE WHEEL", "SPARE RIM", "SHEAVE", "SHEAVE PLATE", "HOOK", "ROPE", "WINCH CHEEK",
              "ROPE ON DRUM", "LEG POST", "LEG BEAM", "REAR CUPBOARD", "BOOM BRACKET", "RAM BED", "CROSS PLATE", "AXLE FORK", "WHEEL FRAME", "ARM BOTTOM", "ARM TOP", "GRAB HANDLE", "LEVER NICHE", "LIGHT BRIDGE") if v.near else ()
    b.subframe(0, g.L - .62)
    cupboards(b, v, g)
    light_bridge(b, v, g)
    (turning if v.boom == "turning" else fixed)(b, v, g, e)
    underlift(b, v, g, e)
    feet(b, v, g, e)
    if v.level == "light":
        less = ("ROPE", "LEG BEAM", "LEG POST", "LOCKER BACK") if v.boom == "turning" else ()
        names = ("LOCKER ROOF", "TOP DECK", "BOOM", "BOOM INNER", "TURRET CHEEK", "MAST", "MAST INNER", "ARM SIDE", "ARM INNER", "CROSS BAR", "LEG POST", "SPARE WHEEL", "RAM BARREL", "REAR CUPBOARD", "MIDDLE DECK", "MIDDLE WALL", "LIGHT BRIDGE BAR", "WINCH CHEEK", "ROPE ON DRUM", "SHEAVE PLATE", "HOOK", "ROPE", "LEG BEAM", "WHEEL FRAME", "LEG ROD")
        b.out = [p for p in b.out if p.lamp or p.name in (*names, "LOCKER DOOR", "LOCKER BACK") and p.name not in less]
    b.boxes = [((g.L - .96, 2 * Y, TOP - SUB), (-(g.L - .96) / 2, 0, (TOP + SUB) / 2)), ((g.front, 2 * Y, ROOF - SUB), (-g.front / 2, 0, (ROOF + SUB) / 2)), ((.55, 1.3, 1.5), (-(g.L - .05), 0, .2))]
    if e.lift == 0 and v.boom == "turning":                                # (the fixed one lies between the lockers; three boxes at most: the tail goes into the lockers' box)
        b.boxes = [((g.L, 2 * Y, TOP - SUB), (-g.L / 2, 0, (TOP + SUB) / 2)), b.boxes[1], ((g.L - 1.7, .45, .62), (-(g.L + 1.2) / 2, 0, 1.55))]
    b.logo = [(s, -(g.front + g.L - .96) / 2, (SUB + TOP) / 2, .4 * (g.L - 2.4), .4, Y - .002) for s in (1, -1)]
    m = b.done(1)
    zone = {"second": 5, "inner": 5, "works": 6, "works_2": 6}
    for p in m.parts:
        if p.mat in zone:
            p.zone = zone[p.mat]
            p.mat = "body"
        elif p.mat == "steel_grey":
            p.mat = "panel_grey"
        elif p.mat == "body":
            p.zone = 4
    return m


def high(v):
    top = ROOF + (.372 if v.lights == "yes" else .035)
    return max(top, 1.62 + (.36 if v.spare == "yes" and v.boom == "fixed" else 0), 2.03 if v.boom == "turning" else 0)


def check(v, lay):
    if v.pose == "side" and v.boom == "fixed":
        return (("Only the turning boom works to the side", ("body_boom", "body_pose")),)
    if lay is not None and lay.over < OVER - .02:
        return ((f"A recovery body of {v.length:.2f} m does not reach past this truck's frame, where its underlift stands", ("body_length", "axles", "wheelbase", "overhang")),)
    return ()


def _ready(key, label, cab, body, boom, under="RAL 9005", frame="RAL 7021", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, "vessel": body, "second": boom, "works": under, "frame": frame}, more)


READY = (
    _ready("yellow", "Yellow, black underlift", "RAL 1021", "RAL 1021", "RAL 1021"),
    _ready("white_red", "White, red boom", "RAL 9016", "RAL 9016", "RAL 3020"),
    _ready("red_white", "Red, white boom", "RAL 3020", "RAL 3020", "RAL 9016"),
    _ready("blue_yellow", "Blue, yellow boom", "RAL 5010", "RAL 5010", "RAL 1021"),
    _ready("orange", "Orange, grey boom", "RAL 2011", "RAL 2011", "RAL 7016"),
    _ready("black_chrome", "Black with bright strips", "RAL 9005", "RAL 9005", "RAL 9005", trim="yes"),
    _ready("green_white", "Green, white lockers", "RAL 6005", "RAL 9010", "RAL 6005", trim="yes"),
    _ready("silver_blue", "Silver, blue boom", "RAL 9006", "RAL 9006", "RAL 5002"),
)

O = Option
MODULE = Body("heavy_recovery", "Recovery, boom and underlift", make, weight=1, version=2, hangs=.06, length=(6.0, 8.4, .05, 6.8), high=high, width=lambda v: 2.55, over=OVER, usual={}, gives=("closed", "recovery", "low_tail"), least=lambda v: 1.5,
              fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("tow", "Underlift out", 0), O("work", "Boom up, on its legs", 0), O("side", "Lifting to the side", 0))),
                      Field("boom", "Boom", (O("fixed", "Fixed, along the truck", 6), O("turning", "Turning, three sections", 4))),
                      Field("grip", "Grips with", (O("forks", "Axle forks", 6), O("frames", "Wheel frames", 4))),
                      Field("shutters", "Lockers with", (O("flap", "Doors", 6), O("roller", "Roller shutters", 4))),
                      Field("doors", "Lockers", (O("shut", "Shut", 9), O("open", "Open", 0))),
                      Field("spare", "Spare wheel on the boom", (O("yes", "Yes", 5), O("no", "No", 5))),
                      Field("trim", "Bright strips", (O("no", "No", 6), O("yes", "Yes", 4))),
                      Field("stripes", "Red and white stripes", (O("yes", "Yes", 8), O("no", "No", 2))),
                      Field("lights", "Light bridge", (O("yes", "Yes", 9), O("no", "No", 1)))),
              check=check, mass=lambda v: (4.0 if v.boom == "fixed" else 6.5) + .75 * v.bed, asks=("bed", "frame_z"), ready=READY,
              painted={"vessel": "Lockers", "second": "Boom", "works": "Underlift and legs"})

_USED = (rect, turn)
