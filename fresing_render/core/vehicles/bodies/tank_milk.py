"""The milk tanker (0883i, made again in 0894e): a double-walled tank without weld rings, lids held by wing nuts in a row, the arched cabinet at the rear with pump, air
separator and the blue hose, lockers along its foot. Sizes and links: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)`` as in ``_special``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._special import REAR, SUB
from ._vessel import area, section, top_at, wide_at, within, zones
from ._works import math, np, rect, rounded, turn

SIZES = {"oval": (2.46, 1.72, 2.7), "round": (2.02, 1.98, 2.0)}
Z0, WORKS = SUB + .09, .94


def shape(v):
    W, H, e = SIZES[v.style]
    n = v.pick(96, 44, 20)
    g = SimpleNamespace(L=v.length, W=W, H=H, z1=Z0 + H, zm=Z0 + H / 2, a=.32, c=v.length - WORKS)
    g.o = section("oval", W, Z0, H, n, e)
    g.box = g.o if v.style == "oval" else section("oval", 2.42, Z0, H + .02, n, 2.5)             # the cabinet is as wide as the truck
    g.rooms = max(1, round(v.length / 2.5))
    g.lids = [g.a + (g.c - g.a) * (k + .5) / g.rooms for k in range(g.rooms)]
    g.band = [(g.zm - .02, g.zm + (.46 if v.style == "oval" else .52))]
    g.foot = Z0 + .52 if v.style == "oval" else Z0 + .46                                   # the upper edge of the lockers
    g.walk = g.z1 + .045
    return g


def vessel(b, v, g):
    skin = "stainless" if v.finish == "bright" else "body"
    band = v.livery == "band"
    b.hull("TANK", skin, g.o, g.a, g.c, .11, bands=g.band if band else (), stripe="body", bead=False)
    if b.near:                                                             # the outer skin is laid round in courses, a flat strip over every joint; nothing over the painted band
        for d in np.linspace(g.a, g.c - .02, max(3, round((g.c - g.a) / 1.35)) + 1):
            if band:
                b.ring("TANK STRIP", skin, d, g.o, .003, .035, part=(-9, g.band[0][0]))
                b.ring("TANK STRIP", skin, d, g.o, .003, .035, part=(g.band[0][1], 99))
            else:
                b.ring("TANK STRIP", skin, d, g.o, .003, .035)
    for d in np.linspace(g.a + .25, g.c - .25, max(3, round((g.c - g.a) / 1.6))):
        b.saddle(d, g.o, up=.30)


def on_top(b, v, g):
    z, up = g.z1 - .012, v.rail == "up"
    for k, d in enumerate(g.lids):
        b.swing_lid(float(d), 0, z, k + 1, .25, .11, open_=v.lids == "open", bolts=5)
        if b.near:                                                             # beside each lid: the breather, the head of the wash ball
            b.lathe("BREATHER", "stainless", [(0, .21), (.05, .20), (.075, .17), (.075, .14), (.035, .13), (.035, -.03), (0, -.03)], (d + .44, .0, z), "z", 16)
            b.pipe_run("WASH HEAD", "stainless", [(d - .50, -.16, z + .14), (d - .50, 0, z + .14), (d - .50, 0, z - .03)], .022, .06)
    if b.near:                                                                           # the pipe that brings the wash water, clipped along the walkway
        b.pipe_run("WASH PIPE", "stainless", [(g.lids[0] - .50, -.16, z + .14), (g.c + .10, -.16, z + .14), (g.c + .24, -.16, z - .06)], .022, .12)
        b.pipe_run("AIR PIPE", "stainless", [(g.lids[0] - .2, .20, z + .09), (g.c + .06, .20, z + .09), (g.c + .20, .20, z - .06)], .030, .14)
        for d in g.lids:
            for y, zz, r in ((-.16, z + .14, .022), (.20, z + .09, .030)):
                q = min(d + .62, g.c - .1)
                b.box("PIPE CLIP", "stainless", (q - .012, q + .012), (y - r - .006, y + r + .006), (top_at(g.o, y) - .02, zz + r + .004), 0)
    y0, y1 = .33, .66
    b.gangway((g.a + .06, g.c + WORKS - .22), (y0, y1), g.walk, "alu")
    if b.near:
        for d in np.arange(g.a + .20, g.c, .8):
            b.box("GANGWAY FOOT", "stainless", (d - .02, d + .02), (y0 + .01, y0 + .014), (top_at(g.o, y0) - .02, g.walk - .02), 0)
            b.box("GANGWAY FOOT", "stainless", (d - .02, d + .02), (y1 - .014, y1 - .01), (top_at(g.o, y1) - .02, g.walk - .02), 0)
    b.folding_rail(g.a + .15, g.c + WORKS - .30, y1 - .02, g.walk + .03, up, 1.0, flat=80.0)


def along(b, v, g):
    y, z0, z1 = 1.235, SUB - .06, g.foot
    d0, d1 = .32, g.c - .04
    if v.side == "lockers":
        n = max(3, round((d1 - d0) / 1.25))
        mat = "body" if v.finish == "paint" or v.livery == "band" else "stainless"
        w = (d1 - d0) / n
        top = wide_at(g.o, z1)
        for s in (1, -1):
            n0, had = len(b.out), dict(b.doors)
            b.quad("LOCKER ROOF", mat, [(d0, y - .002, z1), (d0, top - .01, z1 + .035), (d1, top - .01, z1 + .035), (d1, y - .002, z1)], .003)
            for d in (d0, d1):
                b.sheet("LOCKER END", mat, [(y - .004, z0), (y - .004, z1), (top - .02, z1 + .03), (min(wide_at(g.o, Z0 + .10), y - .3) - .1, Z0 + .10), (.62, z0)], "front", d - .003, d + .003)
            if b.near:
                b.box("LOCKER FLOOR", "alu", (d0, d1), (.55, y - .01), (z0, z0 + .006), 0)
            for k in range(n):
                a, c = d0 + k * w + .004, d0 + (k + 1) * w - .004
                b.sheet("LOCKER DOOR", mat, rect(a, z0 + .004, c, z1 - .004, 0), "side", y - .016, y, .003)
                if b.near:
                    b.sheet("LOCKER DOOR FIELD", mat, rounded(rect(a + .05, z0 + .05, c - .05, z1 - .05, 0), .02, 3), "side", y - .001, y + .004, .003)
                    for t in (a + .16, c - .16):
                        b.box("LOCKER HINGE", "stainless", (t - .045, t + .045), (y - .010, y + .010), (z1 - .040, z1 + .004), .003)
                        b.latch(t, y + .004, z0 + .085)
            if s < 0:
                b.flip(n0, had)
        for d in np.linspace(d0 + .2, d1 - .2, max(3, round((d1 - d0) / 1.1))) if b.near else ():
            b.beam("LOCKER ARM", "chassis", (d, .46, SUB - .045), (d, y - .03, max(z0 + .01, .05)), .05, .035, .004, both=True)
        b.tape(d0 + .03, d1 - .03, y + .0045, z0 + .030, .05)
        b.side_markers(y + .004, z1 - .08, d0 + .55, d1 - .55)
        return
    z = SUB
    b.box("SIDE RAIL", "stainless", (d0, d1), (1.205, 1.238), (z - .06, z + .06), .012, 2, both=True)
    b.tape(d0 + .04, d1 - .04, 1.2395, z, .05)
    b.side_markers(1.238, z, d0 + .4, d1 - .4)
    for d in np.linspace(d0 + .12, d1 - .12, max(3, round((d1 - d0) / 1.0))) if b.near else ():
        b.beam("SIDE RAIL STAY", "chassis", (d, .46, SUB - .03), (d, 1.21, z), .05, .040, .004, both=True)
    # pipes from every room's foot along the tank to the rear, and the loose hose on its hooks
    for k, d in enumerate(g.lids):
        s = .80 - .085 * k
        b.pipe_run("MILK PIPE", "stainless", [(d, .30, Z0 + .06), (d, s, SUB + .01), (g.c + .10, s, SUB + .01)], .032, .11, (.5,)) if b.near else None
    if v.side == "hose":
        dc = g.a + 1.05                                                                     # a long coil on two brackets at the foot, where the tank curves away
        t = np.linspace(-math.pi * .5, math.pi * 5.5, 82 if b.close else 26)
        pts = []
        for a in t:
            q = a / (2 * math.pi)
            c, si = math.cos(a), math.sin(a)
            pts.append((dc + (.58 - .035 * q) * math.copysign(abs(c) ** .6, c), 1.07 + .022 * q, .325 + (.135 - .012 * q) * math.copysign(abs(si) ** .8, si)))
        b.pipe("COILED HOSE", "food_hose", [*pts, (dc + .30, 1.16, .205), (dc + .70, 1.16, .185)], .030, 9)
        b.camlock((dc + .74, 1.16, .185), (-1, 0, 0), .036, "stainless", "stainless")
        for e in (-.44, 0, .44):                                                     # straps round the whole coil
            b.box("HOSE STRAP", "black", (dc + e - .022, dc + e + .022), (1.030, 1.185), (.150, .156), 0)
            b.box("HOSE STRAP", "black", (dc + e - .022, dc + e + .022), (1.182, 1.188), (.150, .505), 0)
            b.box("HOSE STRAP", "black", (dc + e - .022, dc + e + .022), (1.030, 1.185), (.500, .506), 0)
        for e in (-.36, .36):
            b.pipe("HOSE HOOK", "stainless", [(dc + e, .46, .145), (dc + e, 1.20, .145), (dc + e, 1.215, .27)], .014, 8, bend=.03)


# --------------------------------------------------------------------------------------------- the cabinet
def cabinet(b, v, g):
    low, d1 = -.13, g.L - .035
    mat = "body" if v.finish == "paint" else "stainless"
    face, high_at = b.rear_box("CABINET", mat, g.box, g.c - .02, d1, low)
    up = v.lids != "shut"
    shown = b.close or b.near and up
    flap = v.works == "flap"
    y1, z0 = (1.05, low + .17) if flap else (.68, low + .30)
    yc = 0 if flap else -.10
    z1 = min(high_at(y1 if flap else .8) - .12, 1.60)
    hole = rounded(rect(yc - y1, z0, yc + y1, z1, 0), .06 if flap else .02, 4 if b.close else 2)
    b.sheet("CABINET FACE", mat, face, "front", d1 - .004, d1, holes=[hole] if shown else ())
    if v.style == "round":                                                       # wider than the tank: a wall round it closes the cabinet's front
        rim = section("oval", 2.416, Z0, g.H + .016, len(g.o), 2.5)
        b.sheet("CABINET FRONT", mat, [(1.20, low + .01), *[p for p in map(tuple, rim[:len(rim) // 2 + 1]) if p[1] > g.zm], *[(-y, z) for y, z in map(tuple, rim[:len(rim) // 2 + 1][::-1]) if z > g.zm and y > 1e-6], (-1.20, low + .01)], "front", g.c - .02, g.c - .016, holes=[[tuple(p) for p in g.o * (.995, 1) + (0, 0)]] if b.near else ())
    if b.near:
        b.box("CABINET FLOOR", "chassis", (g.c + .05, d1 - .03), (-1.15, 1.15), (low + .012, low + .030), 0)
        b.box("CABINET FRAME", "chassis", (g.c - .10, d1 - .05), (.385, .455), (-.06, -.004), 0, both=True)
    if shown:
        b.door_rim("CABINET RIM", mat, hole, d1)
        inside(b, v, g, d1, yc, y1, z0, z1)
    if flap:
        with b.rear_flap("CABINET FLAP", "body", d1, y1, z0, z1, up) as out:
            b.tape_rear(out + .001, .30, y1 - .02, z0 + .02, .05)
    else:
        shutter(b, d1, yc, y1, z0, z1, up)
        if b.near:                                                              # the little door of the sample box beside it
            b.sheet("SAMPLE DOOR", mat, rounded(rect(-1.13, z0 + .20, -.86, z0 + .92, 0), .02, 3), "front", d1 + .001, d1 + .018, .003)
            b.sheet("SAMPLE DOOR FIELD", "orange_plate", rounded(rect(-1.08, z0 + .42, -.91, z0 + .85, 0), .01, 2), "front", d1 + .016, d1 + .020)
            with b.set_at((d1 + .018, -.995, z0 + .30), turn("z", 90)):
                b.latch(0, 0, 0)
            b.box("REAR BOARD", "orange_plate", (d1, d1 + .004), (.70, .98), (z0 + .10, z0 + .60), .004)
        for y0, y in ((.40, 1.12), (-1.12, -.40)) if b.near else ():
            b.box("BOARD PLATE", "alu", (d1, d1 + .008), (y0, y), (low + .06, low + .22), .003)
            b.stripes("front", (y0 + .008, y - .008), (low + .068, low + .212), d1 + .008, lean=1 if y0 > 0 else -1, out=-1)
    # the ladder at the rear's left, its rails bent over to the walkway
    d, y, zt = d1 + .115, .90, g.walk + .02
    top = min(zt, high_at(.70) + .10)
    b.ladder(d, y - .06 if v.works == "flap" else y - .05, .02, top, .34, "rear", "alu", off=.02) if not flap else None
    b.end_lamps(d1 + .004, 1.05, high_at(1.05) - .16)


def shutter(b, d1, yc, y1, z0, z1, up):
    """A roller shutter in its frame: white slats, the bar with its grip, the guides."""
    if b.near:
        b.box("SHUTTER FRAME", "alu", (d1 - .010, d1 + .016), (yc - y1 - .045, yc - y1 + .005), (z0 - .045, z1 + .045), .004)
        b.box("SHUTTER FRAME", "alu", (d1 - .010, d1 + .016), (yc + y1 - .005, yc + y1 + .045), (z0 - .045, z1 + .045), .004)
        b.box("SHUTTER FRAME", "alu", (d1 - .010, d1 + .016), (yc - y1, yc + y1), (z1 - .005, z1 + .045), .004)
        b.box("SHUTTER SILL", "alu", (d1 - .010, d1 + .024), (yc - y1, yc + y1), (z0 - .045, z0), .004)
    lo = z1 - .16 if up else z0
    step = .045 if b.close else .11 if b.near else 9
    for z in np.arange(lo + .06, z1, step):
        e = min(z + step, z1)
        if e - z > .012:
            b.sheet("SHUTTER SLAT", "linen", [(yc - y1 + .004, z + .003), (yc + y1 - .004, z + .003), (yc + y1 - .004, e), (yc - y1 + .004, e)], "front", d1 - .012, d1 - .002, .003)
    if b.near:
        b.box("SHUTTER BACK", "dark", (d1 - .018, d1 - .013), (yc - y1 + .004, yc + y1 - .004), (lo + .02, z1), 0)
        b.box("SHUTTER BAR", "alu", (d1 - .016, d1 + .006), (yc - y1 + .004, yc + y1 - .004), (lo, lo + .062), .006)
        b.pipe("SHUTTER GRIP", "steel", [(d1 + .004, yc - .16, lo + .03), (d1 + .035, yc - .16, lo + .03), (d1 + .035, yc + .16, lo + .03), (d1 + .004, yc + .16, lo + .03)], .009, 8, bend=.02)


def inside(b, v, g, d1, yc, y1, z0, z1):
    """Behind the shutter: the blue hose on its reel, the air separator with its sight glass, the pump with its motor, a row of valves, the computer, the sample box."""
    st, deep = "stainless", g.c + .14
    for s in (1, -1):
        b.box("CABINET WALL", st, (deep, d1 - .05), tuple(sorted((yc + s * (y1 + .020), yc + s * (y1 + .024)))), (z0 - .03, z1 + .03), 0)
    b.box("CABINET TRAY", st, (g.c + .10, d1 - .05), (yc - y1 - .02, yc + y1 + .02), (z0 - .035, z0 - .030), 0)
    b.box("CABINET BACK", st, (deep, deep + .004), (yc - y1 - .02, yc + y1 + .02), (z0 - .03, z1 + .03), 0)
    k = y1 / 1.05
    Y = lambda y: yc + y * k                                                                         # noqa: E731
    # the reel turns about an upright axis: rings of blue hose one over the other
    R, zr, at = .27, z0 + .66, (d1 - .40, Y(.42))
    n = 6
    for q in range(n):
        for r in (R, R - .062):
            a = np.linspace(0, 2 * math.pi, 28 if b.close else 14)
            b.pipe("REEL HOSE", "food_hose", [(at[0] + r * math.cos(t), at[1] + r * math.sin(t), zr + .055 * q) for t in a], .0265, 7)
    with b.move("hose_reel", (*at, zr), "z", 360.0):
        b.lathe("REEL PLATE", st, [(0, -.05), (R + .05, -.05), (R + .06, -.040), (R + .05, -.034), (0, -.034)], (*at, zr), "z", 24)
        for t in np.arange(6) * math.pi / 3 + .3:
            b.pipe("REEL ROD", st, [(at[0] + (R + .045) * math.cos(t), at[1] + (R + .045) * math.sin(t), zr - .04), (at[0] + (R + .045) * math.cos(t), at[1] + (R + .045) * math.sin(t), zr + .055 * n)], .009, 6)
    b.lathe("REEL HUB", st, [(0, -.30), (.05, -.30), (.05, -.05), (0, -.05)], (*at, zr), "z", 14)
    b.box("REEL ARM", st, (deep, at[0] + .05), (at[1] - .03, at[1] + .03), (zr - .34, zr - .30), .004)
    e = d1 - .075
    b.pipe("MILK HOSE", "food_hose", [(at[0] + R, at[1] - .02, zr + .27), (e - .03, at[1] + .10, zr + .30), (e, at[1] + .20, zr + .10), (e, at[1] + .21, z0 + .34), (e - .01, at[1] + .20, z0 + .22)], .030, 9, spline=6)
    b.camlock((e - .01, at[1] + .20, z0 + .18), (0, 0, -1), .034, st, st)
    # the air separator with its sight glass
    c = (d1 - .38, Y(-.22))
    b.lathe("AIR SEPARATOR", st, [(0, 0), (.06, .005), (.135, .05), (.150, .10), (.150, .72), (.135, .77), (.06, .81), (0, .815)], (*c, z0 + .52), "z", 24)
    b.lathe("SIGHT GLASS", st, [(0, .05), (.062, .05), (.062, -.03), (0, -.03)], (c[0] + .145, c[1], z0 + 1.05), (-1, 0, 0), 18)
    b.lathe("SIGHT GLASS", "gloss", [(0, .053), (.044, .053), (.044, .04), (0, .04)], (c[0] + .145, c[1], z0 + 1.05), (-1, 0, 0), 16)
    for z in (.62, 1.22):
        b.lathe("SEPARATOR BAND", st, [(.150, -.02), (.157, -.02), (.157, .02), (.150, .02)], (*c, z0 + z), "z", 22)
    # the pump and its motor, pipes with their clamps
    p = (d1 - .30, Y(.34), z0 + .20)
    b.pump(p, (-1, 0, 0), .105, st, ports=False)
    b.pipe("PUMP MOTOR", "mark_blue", [(p[0] - .10, p[1], p[2]), (p[0] - .34, p[1], p[2])], .085, 18)
    b.box("PUMP FOOT", st, (p[0] - .30, p[0] + .02), (p[1] - .10, p[1] + .10), (z0 - .03, z0 + .10), .004)
    b.pipe_run("MILK PIPE", st, [(p[0] + .02, p[1] - .04, p[2] + .06), (p[0] + .02, Y(.02), p[2] + .10), (p[0] + .02, Y(.02), z0 + .46), (c[0], c[1] + .02, z0 + .56)], .030, .08, (.3, .75))
    b.pipe_run("MILK PIPE", st, [(p[0] - .02, p[1] + .06, p[2] + .04), (p[0] - .02, Y(.62), p[2] + .04), (p[0] - .02, Y(.62), zr - .10), (at[0], at[1] + .10, zr - .10)], .030, .09, (.35,))
    b.pipe_run("MILK PIPE", st, [(c[0] + .06, c[1] - .20, z1 - .02), (c[0] + .06, c[1] - .20, z0 + .50), (c[0] + .06, c[1] - .05, z0 + .34), (p[0] + .02, Y(.0), z0 + .30)], .032, .10, (.4,))
    m = 5 if y1 > .9 else 4                                               # a valve for every room and for the hose, in a row along the sill
    for q in range(m):
        y = Y(.72 - q * .27) if y1 > .9 else Y(.66 - q * .33)
        f = (d1 - .15, y, z0 + .055)
        b.pipe_run("VALVE PIPE", st, [(f[0], y, f[2]), (f[0] - .075, y, f[2])], .026, .05)
        b.lathe("VALVE", st, [(0, -.03), (.044, -.03), (.044, -.018), (.034, -.014), (.034, .014), (.044, .018), (.044, .04), (.030, .046), (0, .046)], f, (-1, 0, 0), 18)
        b.pipe("VALVE LEVER", st, [(f[0], y, f[2] + .03), (f[0], y, f[2] + .075), (f[0] + .02, y + .07, f[2] + .080)], .006, 6)
    ys = [Y(.72 - q * .27) if y1 > .9 else Y(.66 - q * .33) for q in range(m)]                 # they all come out of one pipe across, which goes to the pump
    b.pipe("MANIFOLD", st, [(d1 - .225, max(ys) + .09, z0 + .055), (d1 - .225, min(ys) - .09, z0 + .055)], .036, 10)
    for y, s in ((max(ys) + .09, 1), (min(ys) - .09, -1)):
        b.lathe("MANIFOLD CAP", st, [(0, 0), (.048, 0), (.048, .014), (0, .020)], (d1 - .225, y, z0 + .055), (0, s, 0), 16)
    # the driver's side: the computer, a printer, the sample box with its bottles
    w = .27 if y1 > .9 else .22
    q = yc - y1 + .035 + w / 2 + (.02 if y1 > .9 else 0)
    b.box("CONTROL CABINET", st, (d1 - .42, d1 - .10), (q - w / 2, q + w / 2), (z0 + .48, z1 - .06), .010, 2)
    b.screen((d1 - .098, q, z1 - .22), "x", w * .80, .17, "black")
    b.screen((d1 - .098, q, z1 - .44), "x", w * .80, .15, "panel_grey")
    b.lines((d1 - .099, q, z0 + .60), "x", w * .7, (1, .6), .014)
    b.box("SAMPLE BOX", "plate_white", (d1 - .38, d1 - .10), (q - w / 2, q + w / 2), (z0 + .02, z0 + .40), .012, 2)
    b.box("SAMPLE BOX INSIDE", "dark", (d1 - .104, d1 - .096), (q - w * .36, q + w * .36), (z0 + .07, z0 + .35), .010)
    for i in range(4):
        b.lathe("SAMPLE BOTTLE", "plate_white" if i % 2 else "mark_blue", [(0, .09), (.014, .088), (.014, .07), (.019, .06), (.019, 0), (0, 0)], (d1 - .096, q - w * .24 + i * w * .16, z0 + .10), "z", 8)


@within
def make(b, v):
    g = shape(v)
    b.keep = ("LOCKER DOOR", "LOCKER ROOF", "LOCKER END", "SADDLE", "LID", "LID NECK", "HAND RAIL", "RAIL POST", "COILED HOSE", "TANK STRIP") if b.near else ()
    b.subframe(.05, g.c + .05, mat="galv")
    vessel(b, v, g)
    on_top(b, v, g)
    along(b, v, g)
    cabinet(b, v, g)
    b.boxes = [((g.c - g.a, g.W * .94, g.H * .9), (-(g.a + g.c) / 2, 0, g.zm))]
    b.logo = [(s, -(g.a + g.c) / 2, g.zm + .22, .7 * (g.c - g.a), .30, g.W / 2 + .002) for s in (1, -1)]
    return zones(b.done(1), [("TANK STRIPE", 5), ("TANK", 4), ("", 6)])


def litres(v):
    g = shape(v)
    return round(area(g.o) * .93 ** 2 * (g.c - g.a + .10) * 1000, -2)                          # two walls with 60 mm between them


def high(v):
    return shape(v).z1 + .26


def letters(v):
    g = shape(v)
    if v.finish == "bright" and v.livery == "plain":
        return []
    lo, hi = g.band[0]
    return [["side", -(g.c - .12), -(g.a + .12), lo + .06, hi - .06, 0.0]]


def _ready(key, label, cab, tank, second, works, livery, finish, **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": tank, "vessel": tank, "second": second, "works": works, **more}, {"livery": livery, "finish": finish})


READY = (
    _ready("steel_blue", "Stainless steel with a blue band", "RAL 9016", "RAL 9010", "RAL 5002", "RAL 5015", "band", "bright", frame="RAL 7043"),
    _ready("steel", "Stainless steel, silver cab", "RAL 9006", "RAL 9010", "RAL 5002", "RAL 9006", "plain", "bright", frame="RAL 7021"),
    _ready("white_blue", "White, blue band", "RAL 9016", "RAL 9016", "RAL 5010", "RAL 9016", "band", "paint", frame="RAL 5010"),
    _ready("green", "Stainless steel with a green band", "RAL 6029", "RAL 9010", "RAL 6029", "RAL 6018", "band", "bright", frame="RAL 7021"),
    _ready("red", "Stainless steel, red cab and band", "RAL 3020", "RAL 9010", "RAL 3020", "RAL 9016", "band", "bright", frame="RAL 7021"),
    _ready("cream", "Cream, brown lockers", "RAL 1015", "RAL 1015", "RAL 8017", "RAL 8017", "plain", "paint", frame="RAL 8019"),
)

O = Option
MODULE = Body("tank_milk", "Tank for milk", make, weight=0, version=2, hangs=WORKS, length=(4.6, 8.8, .05, 7.0), high=high, gives=("closed", "tank"), usual=REAR, letters=letters, ready=READY,
              painted={"vessel": "Tank", "second": "Band", "works": "Lockers and cabinet"},
              fields=(Field("style", "Shape", (O("oval", "Oval", 6), O("round", "Round", 4))),
                      Field("finish", "Outside", (O("bright", "Stainless steel", 8), O("paint", "Painted", 2))),
                      Field("livery", "Band along the sides", (O("band", "Yes", 6), O("plain", "None", 4))),
                      Field("side", "Along its foot", (O("lockers", "Lockers", 6), O("rail", "A rail", 3), O("hose", "A rail, the hose on hooks", 3))),
                      Field("works", "Cabinet at the rear", (O("shutter", "Roller shutter", 6), O("flap", "One large flap", 4))),
                      Field("lids", "Lids and doors", (O("shut", "Shut", 9), O("work", "Cabinet open", 0), O("open", "Lids and cabinet open", 0))),
                      Field("rail", "Rail on top", (O("down", "Folded down", 9), O("up", "Up", 0)))),
              mass=lambda v: 1.0 + .31 * v.bed, asks=("bed",), least=lambda v: 6.0)
