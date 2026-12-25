"""The power pack of a modular transporter (task 0889a): diesel, pumps and oil tank in one flat box that hangs on a train's end or stands on its bed.

Own zero: the middle of the end that is coupled, on the bed's top; it reaches back to −its length. Two sizes. The grille of slanted slats is our own.
"""
from __future__ import annotations

import math

import numpy as np

from ..parts import fr_badge
from ..spmt_frame import PACKS, Pack, pack_high
from ._kit import BED, CAPS, FRAME, FRONT, SIDE, TOP, TYPES, Bench, circle, hang, rbox, rect, revolve, rounded, slab, tube

W = 1.17                                                        # half its width
COVER = "panel_grey"


def grille(b, x0, x1, z0, z1, y, side, name="GRILLE"):
    """Slanted slats in a frame, leaning like the badge's letters: two fields that meet in the middle."""
    v = b.v
    b.add(slab(name + " FRAME", "black", rect(x0, z0, x1, z1, .02 if v.close else 0, 2), SIDE, side * (y - .012), side * (y + .004), .003 if v.close else 0,
               holes=(rect(x0 + .03, z0 + .03, x1 - .03, z1 - .03, .012 if v.close else 0, 2),) if v.near else ()))
    if not v.near:
        return
    n = v.pick(max(5, round((z1 - z0) / .042)), 6, 0)
    mid, dz = (x0 + x1) / 2, (z1 - z0 - .06) / n
    for k in range(n):
        z = z0 + .03 + dz * (k + .5)
        for a, c in ((x0 + .025, mid), (mid, x1 - .025)):
            lift = .020 if a < mid - 1e-6 else -.030
            q = rbox(name, "black", (c - a, .006, dz * .86), ((a + c) / 2, side * (y - .024), z), 0, 0)
            q.V[:, 2] += (q.V[:, 0] - (a + c) / 2) / (c - a) * lift
            q.V[:, 1] += -side * (q.V[:, 2] - z) * .55
            b.add(q)
    b.block(name + " POST", "black", (.022, .020, z1 - z0 - .04), (mid, side * (y - .012), (z0 + z1) / 2), .004, 1)
    b.block(name + " DEEP", "dark", (x1 - x0 - .04, .01, z1 - z0 - .04), ((x0 + x1) / 2, side * (y - .16), (z0 + z1) / 2), 0, 0)


def cover(b, x0, x1, z0, z1, side, hinge=1, latch=True, o=()):
    """A cover plate standing proud of the frame, on two hinges, with its latch. ``o`` = its outline (x, z)."""
    v, y = b.v, W - .030
    b.add(slab("PACK COVER", COVER, o, SIDE, side * y, side * (y + .018), .005 if v.close else .004 if v.near else 0))
    if v.close:
        hx = x0 + .012 if hinge < 0 else x1 - .012
        for z in (z0 + .16, z1 - .16):
            b.add(tube("COVER HINGE", "steel", [(hx, side * (y + .018), z - .04), (hx, side * (y + .018), z + .04)], .010, 8))
        if latch:
            lx, zm = (x1 - .09, (z0 + z1) / 2) if hinge < 0 else (x0 + .09, (z0 + z1) / 2)
            b.add(slab("COVER LATCH", "black", rect(lx - .045, zm - .06, lx + .045, zm + .06, .012, 2), SIDE, side * (y + .012), side * (y + .021), .002))
            b.block("COVER LATCH HANDLE", "steel", (.018, .010, .075), (lx + .012, side * (y + .024), zm), 0, 0)


def make(v):
    b, t = Bench(v), TYPES[v.type]
    L = PACKS[v.size][1]
    hang_ = v.stands != "bed"
    slope = min(1.5, L * .34) if hang_ else 0.0
    rise = .30 if hang_ else 0.0                                # the free end's underside goes up: ramps and ship's edges
    H = pack_high(v.type, v.stands)
    zb = -H
    p = .055                                                    # half a frame tube
    free = -L + p
    # --- the frame: tubes round every edge, in the bed's paint
    r = .012 if v.close else 0
    for side in (1, -1):
        y = side * (W - p)
        for z in (-p,):
            b.block("PACK FRAME", BED, (L - .02, 2 * p, 2 * p), (-L / 2, y, z), r, 1)
        b.add(slab("PACK FRAME", BED, [(-.01, zb), (-.01, zb + .15), (-L + slope, zb + .15), (-L + .01, zb + rise + .15), (-L + .01, zb + rise), (-L + slope, zb)], SIDE, side * (W - 2 * p), side * W, .008 if v.close else 0))
        for x, z0 in ((-p - .01, zb + .1), (free, zb + rise + .1)):
            b.block("PACK POST", BED, (2 * p - .004, 2 * p - .004, -z0 - .004), (x, y, z0 / 2), r, 1)
    for x, z in ((-p - .01, -p), (free, -p), (-p - .01, zb + .075), (free, zb + rise + .075)):
        b.block("PACK FRAME", BED, (2 * p - .008, 2 * W - 2 * p, 2 * p - .008), (x, 0, z), r, 1)
    # --- top: sheets with a walkway, round openings over the cooler
    top = [(-L + 2 * p, -L * .58), (-L * .58, -L * .28), (-L * .28, -2 * p - .01)]
    for k, (a, c) in enumerate(top):
        cut = []
        if v.near and k < 2:
            step = .080 if v.close else .22
            nx, ny = min(10, int((c - a - .3) / step)), 6 if v.close else 2
            for i in range(nx):
                for j in range(ny - (i % 2 if v.close else 0)):
                    for side in (1, -1):
                        cut.append(circle((a + c) / 2 + (i - (nx - 1) / 2) * step, side * (.36 + (j + .5 * (i % 2 if v.close else 0)) * step), step * .32, v.pick(7, 4, 3)))
        b.add(slab("PACK TOP", COVER, rect(a + .004, -W + 2 * p, c - .004, W - 2 * p, .01, 1), TOP, -.030, -.014, .003 if v.close else 0, holes=cut))
    b.block("PACK DARK", "dark", (L - .3, 2 * W - .4, .02), (-L / 2, 0, -.20), 0, 0)
    if v.close:
        for i in range(int((L - .5) / .20)):                    # a walkway with a raised pattern
            for j in range(3):
                q = rbox("WALKWAY RIB", "steel", (.045, .010, .003), (-L + .28 + .20 * i, (j - 1) * .12, -.0145), 0, 0)
                a = .6 if (i + j) % 2 else -.6
                q.V[:, :2] = (q.V[:, :2] - [-L + .28 + .20 * i, (j - 1) * .12]) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + [-L + .28 + .20 * i, (j - 1) * .12]
                b.add(q)
        for x in (-.2, -L + .2):
            for side in (1, -1):
                b.add(tube("LIFTING EYE", "steel", [(x - .05, side * (W - .055), 0), (x - .05, side * (W - .055), .035), (x - .025, side * (W - .055), .062), (x + .025, side * (W - .055), .062), (x + .05, side * (W - .055), .035), (x + .05, side * (W - .055), 0)], .012, 8))
    # --- the sides: tank and filler, covers, the cooler's grille; their lower edge follows the frame
    z1 = -2 * p - .01
    n = 4 if L > 4 else 3
    xs = np.linspace(-2 * p - .02, -L + 2 * p + .01, n + 1)

    def low(x):
        return zb + .165 + rise * float(np.clip((-L + slope - x) / max(slope, .01), 0, 1))
    for side in (1, -1):
        for k in range(n):
            x1, x0 = xs[k], xs[k + 1]
            what = "tank" if k == 0 and side > 0 else "grille" if k == n - 1 or k == 1 and side < 0 else "cover"
            z0 = max(low(x0), low(x1)) if what == "grille" else (low(x0) + low(x1)) / 2
            cuts = [x0, *([-L + slope] if x0 < -L + slope < x1 else []), x1]
            o = [(x0 + .006, z1 - .006), *[(min(max(x, x0 + .006), x1 - .006), low(x) + .006) for x in cuts], (x1 - .006, z1 - .006)]
            if what == "grille":
                if z0 - low(x1) > .02:                          # the plate under it, where the frame goes up
                    b.add(slab("PACK COVER", COVER, [(x0 + .006, z0 - .004), *o[1:-1], (x1 - .006, z0 - .004)], SIDE, side * (W - .034), side * (W - .016), .004 if v.close else 0))
                grille(b, x0 + .02, x1 - .02, z0 + .01, z1 - .01, W - .020, side)
            else:
                cover(b, x0, x1, z0, z1, side, 1 if k % 2 else -1, what != "tank", o)
            if what == "tank" and v.near:
                b.add(tube("TANK CAP", "black", [(x0 + .22, side * (W - .02), z1 - .16), (x0 + .22, side * (W + .035), z1 - .15)], .052, v.pick(18, 6, 5)))
                b.block("OIL GLASS", "steel", (.045, .006, .23), (x1 - .16, side * (W - .011), (z0 + z1) / 2), 0, 0)
                b.block("OIL GLASS", "lens_amber", (.03, .008, .20), (x1 - .16, side * (W - .010), (z0 + z1) / 2), 0, 0)
            if v.near and k == (1 if side > 0 else 2 if n > 3 else 0):
                b.add(*fr_badge(((x0 + x1) / 2, side * (W - .012), (z0 + z1) / 2 + .06), (0, side, 0), .24, v.close))
    b.add(slab("PACK FLOOR", FRAME, [(-.04, zb + .03), (-L + slope, zb + .03), (-L + .04, zb + rise + .03), (-L + .04, zb + rise + .05), (-L + slope, zb + .05), (-.04, zb + .05)], SIDE, -W + .04, W - .04))
    # red and white along the lower edge
    m = int((L - slope - .1) / .28)
    for side in (1, -1) if v.near else ():
        for k in range(m) if v.close else (0,):
            b.block("WARNING STRIP", "lens_red" if k % 2 else "white_lamp", (.279 if v.close else .28 * m, .003, .07), (-.15 - (.28 * k if v.close else .14 * m - .14), side * (W + .001), zb + .055), 0, 0)
    # --- the free end: a wide grille and the lamps above it
    end_z0 = zb + rise + .165
    b.add(slab("PACK END FRAME", "black", rect(-W + .16, end_z0, W - .16, z1 - .10, .03 if v.close else 0, 3), FRONT, -L + .030, -L + .012, 0, holes=(rect(-W + .20, end_z0 + .04, W - .20, z1 - .14, .02 if v.close else 0, 2),) if v.near else ()))
    m = v.pick(13, 7, 0)
    for k in range(m):
        z = end_z0 + .04 + (z1 - .14 - end_z0 - .04) * (k + .5) / m
        for side in (1, -1):
            s = rbox("GRILLE", "black", (.006, W - .21, (z1 - end_z0) / m * .70), (-L + .035, side * (W - .20) / 2, z), 0, 0)
            s.V[:, 2] += side * (s.V[:, 1] - side * (W - .20) / 2) * .045
            s.V[:, 0] -= (s.V[:, 2] - z) * .5
            b.add(s)
    b.block("PACK DARK", "dark", (.02, 2 * W - .36, z1 - end_z0 - .02), (-L + .17, 0, (z1 + end_z0) / 2), 0, 0)
    if v.near:
        b.add(*fr_badge((-L + .010, 0, (end_z0 + z1 - .1) / 2), (-1, 0, 0), .15, v.close))
    for side, s in ((1, ".L"), (-1, ".R")):
        fn = "left" if side > 0 else "right"
        look = (-1, 0, 0)
        b.lamp("PACK WORK LAMP", "work_1" + s, "work", (.03, .15, .075), (-L + .004, side * .80, z1 - .045), look, .010, "white_lamp")
        b.lamp("PACK LAMP", "tail" + s, "tail", (.022, .10, .06), (-L + .006, side * (W - .055), end_z0 + .02), look, .008, "lens_red")
        b.lamp("PACK LAMP", "indicator_rear" + s, "indicator", (.022, .10, .06), (-L + .006, side * (W - .055), end_z0 + .095), look, .008, "lens_amber", function=fn)
    # --- the exhaust on top, its shield; the beacon stands beside it
    if v.near:
        ex, ey = -L * .30, -W + .34
        c = [(ex, ey, -.10), (ex, ey, .20), (ex - .03, ey, .27), (ex - .13, ey, .33)]
        b.add(tube("EXHAUST", "steel", c, .050, v.pick(18, 8, 5), spline=v.pick(4, 1, 0), caps=False), tube("EXHAUST", "dark", [c[-2], np.array(c[-1]) + [.004, 0, -.003]], .043, 10))
        b.add(revolve("EXHAUST SHIELD", "galv", [(.075, 0), (.075, .20), (.070, .20), (.070, 0)], v.pick(20, 8, 5), "z", closed=True).moved(t=(ex, ey, 0)))
    b.lamp("BEACON", "beacon_1", "beacon", (.11, .11, .13), (-L + .25, W - .16, .095), (1, 0, 0), .03, "lens_amber")
    b.block("BEACON FOOT", "black", (.12, .12, .045), (-L + .25, W - .16, .008), .01, 1)
    if v.near:                                                  # the operator's emergency stop and a control box
        b.block("CONTROL BOX", "yellow_hose", (.16, .06, .20), (-L + .30, -W - .015, z1 - .25), .010, 1)
        b.add(revolve("EMERGENCY STOP", "lens_red", [(0, .05), (.032, .05), (.036, .04), (.018, .03), (.018, 0)], 16).moved(np.diag([1, -1, 1]), (-L + .30, -W - .045, z1 - .21)))
    # --- how it hangs: two arms with plates that go over the bed's pin, a ram that swings it up, hoses across
    if hang_:
        ez = -t.eye
        for side in (1, -1):
            o = [(.09, ez + .09), (.115, ez), (.09, ez - .10), (-.02, ez - .125), (-.40, ez - .10), (-.62, zb + .04), (-.62, zb + .30), (-.30, ez + .16)]
            b.add(slab("PACK ARM", FRAME, rounded(o, [.05, .08, .05, .08, .1, 0, 0, .1] if v.close else 0, 3), SIDE, side * .200, side * .240, .004 if v.close else 0,
                       holes=(circle(0, ez, .062, v.pick(18, 8, 4)),)))
            if v.near:
                b.add(tube("PACK RAM", FRAME, [(-.12, side * .62, -t.edge - .10), (-.42, side * .62, -t.edge - .18)], .045, v.pick(16, 7, 4)),
                      tube("PACK RAM", "chrome", [(.0, side * .62, -t.edge * .55), (-.14, side * .62, -t.edge - .11)], .028, v.pick(14, 6, 4)))
        for k in range(v.pick(6, 3, 0)):
            y = .42 + .055 * k
            b.add(tube("PACK HOSE", "rubber", hang((.05, y, -t.edge - .06 - .05 * (k % 2)), (-.20, y, zb + .62), .16 + .02 * (k % 3), 7), .015, v.pick(8, 5, 4)))
    else:
        for x in (-.5, -L + .5):
            b.block("PACK FOOT", FRAME, (.16, 2 * W - .1, .05), (x, 0, zb - .024), .004, 1)
    b.boxes = [((L - .02, 2 * W, H - .02), (-L / 2, 0, -H / 2))]
    return b.done()


MODULES = (Pack("pack", "Power pack", make, asks=("type", "size", "stands")),)
