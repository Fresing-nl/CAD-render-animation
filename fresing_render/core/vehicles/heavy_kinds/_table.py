"""The table of a carrier (task 0889b): a steel deck on two long girders with cross beams, in two looks; what hangs under it – engine, tanks, low cabs.

Own zero: the middle of its front end, on its top; it reaches back to -``long``. Every number of the wheel pairs under it is told, so nothing it draws
stands in the way of a turning wheel.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import Model                                                                       # noqa: F401
from ._carrier import shape
from ._marks import lettering
from ._steel import BED, FRONT, GREY, SIDE, STEEL, TOP, Bench, badge, bar, bolts, cab, circle, engine_house, girder, join, louvres, plate, rbox, rect, revolve, rounded, slab, tube
from ..parts import seat

SKIN = .03


def _rim(L, W, r, n):
    """Points round a rectangle with round corners, and where each looks outwards."""
    P, N = [], []
    for cx, cy, a0 in ((-r, W / 2 - r, 90), (-L + r, W / 2 - r, 180), (-L + r, -W / 2 + r, 270), (-r, -W / 2 + r, 0)):
        for a in np.radians(np.linspace(a0 - 90, a0, n)):
            P.append((cx + r * math.cos(a), cy + r * math.sin(a), 0.0))
            N.append((math.cos(a), math.sin(a), 0.0))
    return np.array(P), np.array(N)


def _band(b, name, mat, L, W, r, sec, n=6):
    """A band that runs round the whole table; ``sec`` = [(out, up)] from its edge."""
    P, N = _rim(L, W, r, b.v.pick(n, 4, 2))
    b.add(bar(name, mat, P, [(o, u) for o, u in sec], up=N, closed=True, angle=32))


def _spots(d):
    return [(-x, y) for x, y in d.pairs]                          # (said as metres behind the front end)


def table(v, d):
    b = Bench(v)
    L, W, e, w = d.long, d.wide, d.edge, d.wide / 2
    near, close, smooth = v.near, v.close, d.look == "smooth"
    spots = _spots(d)
    xs = sorted({round(x, 3) for x, _y in spots}, reverse=True)
    rows = sorted({round(abs(y), 3) for _x, y in spots})
    b.boxes.append(((L, W, e), (-L / 2, 0, -e / 2)))
    rc = d.corner if smooth else 0.0
    # --- the deck: plates with seams, a lid over every pair, holes for pins in rows, strips that grip
    if smooth and near:
        P, _n = _rim(L, W - .05, rc, v.pick(7, 4, 2))
        b.add(slab("DECK", BED, [(x, y) for x, y, _z in P], TOP, -SKIN, 0, .006 if close else 0))
    else:
        b.add(slab("DECK", BED, rect(-L, -w + .004, 0, w - .004, .012, 1) if near else [(-L, -w), (0, -w), (0, w), (-L, w)], TOP, -SKIN, 0, .006 if close else 0))
    if near:
        n = max(2, round(L / 2.4))
        for k in range(1, n):
            b.block("DECK SEAM", "dark", (.008, W - .10, .0014), (-L * k / n, 0, .0002), 0, 0)
        for y in ((0,) if W < 4 else (-W / 4, W / 4)):
            b.block("DECK SEAM", "dark", (L - .10, .008, .0014), (-L / 2, y, .0002), 0, 0)
        rows_ = 1 if W < 4 else 3                                 # a rough dark coat in every field: nobody slips on it
        cuts = [-w + .30, w - .30] if rows_ == 1 else [-w + .30, -W / 4, W / 4, w - .30]
        for k in range(n):
            for p, q in zip(cuts, cuts[1:]):
                x1_, x0_ = -L * k / n - .07 - (.25 if k == 0 else 0), -L * (k + 1) / n + .07 + (.25 if k == n - 1 else 0)
                b.add(slab("DECK COAT", "deck_coat", rect(x0_, p + .06, x1_, q - .06, .06, v.pick(3, 1, 1)), TOP, 0, .0012))
        for x, y in spots:
            b.add(revolve("DECK LID", GREY, [(0, .004), (d.seat * .68, .004), (d.seat * .70, -.004)], v.pick(28, 14, 8), "z").moved(t=(x, y, 0)))
            if close:
                b.add(bolts("DECK LID BOLTS", [(x + d.seat * .59 * math.cos(a), y + d.seat * .59 * math.sin(a), .004) for a in np.arange(8) * math.pi / 4], "z", .010, .007))
        if d.grip:                                                # bars across: the load stands on them, not on the plate
            m = max(2, round(L / 1.6))
            for k in range(m):
                x = -L * (k + .5) / m
                if not any(abs(x - q) < d.seat + .05 for q in xs):
                    b.block("DECK BAR", GREY, (.26, W - .5, .028), (x, 0, .014), .006 if close else 0, 1)
                    if close:
                        b.add(bolts("DECK BAR BOLTS", [(x, y, .028) for y in np.linspace(-w + .4, w - .4, max(4, round(W)))], "z", .012, .008))
        if close:
            q = [revolve("PIN HOLE", "dark", [(0, .0012), (.036, .0012), (.038, 0)], 10, "z").moved(t=(-L + .35 + (L - .7) * k / max(1, round(L / 1.2)), s * (w - .24), 0)) for k in range(round(L / 1.2) + 1) for s in (1, -1)]
            b.add(join(q, "PIN HOLE"))
    # --- the long girders between the wheels, as far out as the turning wheels leave them
    inner = rows[0] - d.reach - .05 if rows else w * .5
    deep = d.deep
    gy = [0.0] if inner < .34 else [inner - .13, -(inner - .13)]
    gw = min(.60, 2 * inner) if len(gy) == 1 else .26
    if len(rows) > 1:                                             # four pairs in a line: a girder between each two as well
        m = (rows[0] + rows[1]) / 2
        if (rows[1] - rows[0]) / 2 - d.reach > .12:
            gy += [m, -m]
    x0, x1 = -.30 - d.nose, -L + .30 + d.tail
    for y in gy:
        girder(b, "LONG GIRDER", (x0, y, -(SKIN + deep) / 2), (x1, y, -(SKIN + deep) / 2), (min(gw, .26), deep - SKIN), mat=GREY if smooth else BED, lip=.04, ribs=max(2, round((x0 - x1) / 2.2)), far=False)
    if near:
        # cross beams: between the lines, at both ends, and in the space between the groups
        at = [x for x in _cross(L, xs, d.reach, d.nose, d.tail)]
        for x, wide_open in at:
            top = -SKIN
            low = -deep + .04 if wide_open else -e
            ys = max(gy) if gy else 0
            for s in (1, -1):
                o = [(s * (ys + .02), top), (s * (w - .10), top), (s * (w - .10), -e + .03), (s * (ys + .02), low)]
                b.add(slab("CROSS BEAM", BED, o, FRONT, x - .012, x + .012, 0))
                if close:                                         # its foot
                    a, c = np.array([x, s * (ys + .02), low]), np.array([x, s * (w - .10), -e + .03])
                    girder(b, "CROSS BEAM FOOT", a, c, (.13, .016), mat=BED, lip=0, far=False)
            if len(gy) > 1:
                b.block("CROSS BEAM", BED, (.024, 2 * ys, deep * .7), (x, 0, -SKIN - deep * .35), 0, 0)
        for x, y in spots:                                        # what a turntable hangs under: a drum with gussets
            b.add(revolve("TURNTABLE SEAT", BED, [(0, -e + .002), (d.seat, -e + .002), (d.seat, -e + .035), (d.seat * .85, -e + .05), (d.seat * .85, -SKIN)], v.pick(28, 14, 8), "z").moved(t=(x, y, 0)))
            for a in range(0, 360, 60) if close else ():
                q = plate("SEAT GUSSET", BED, [(d.seat * .83, -SKIN), (d.seat * 1.4, -SKIN), (d.seat, -e + .04), (d.seat * .83, -e + .04)], SIDE, -.007, .007)
                ca, sa = math.cos(math.radians(a + 30)), math.sin(math.radians(a + 30))
                b.add(q.moved([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]], (x, y, 0)))
        _pipes(b, d, gy, spots, x0, x1)
    (_smooth_edge if smooth else _ribbed_edge)(b, d)
    _ends(b, d)
    return b.done()


def _cross(L, xs, reach, nose, tail):
    """Where cross beams go: [(x, in the open: as deep as the girder)]."""
    out = [(-.06, False), (-L + .06, False)]
    edges = [-.06, *xs, -L + .06]
    for i, (a, c) in enumerate(zip(edges, edges[1:])):
        first, last = i == 0, i == len(edges) - 2
        lo, hi = a - (0 if first else .62), c + (0 if last else .62)
        n = max(1, round((lo - hi) / 1.1)) if lo - hi > .8 else 1
        for k in range(1, n + 1):
            x = lo + (hi - lo) * k / (n + 1) if n > 1 else (a + c) / 2
            free = all(abs(x - q) > reach + .05 for q in xs) and not (first and nose or last and tail)
            out.append((round(x, 4), free))
    return out


def _pipes(b, d, gy, spots, x0, x1):
    v = b.v
    z = -d.edge + .06
    y = max(gy) + .17 + .04
    for s in (1, -1):
        for k in range(4 if v.close else 2):
            b.add(tube("OIL PIPE", "galv" if k % 2 else STEEL, [(x0, s * (y + .036 * k - .05), z), (x1, s * (y + .036 * k - .05), z)], .012, v.pick(7, 4, 3)))
    if v.close:
        for x, yy in spots:
            s = 1 if yy > 0 else -1
            for k, dx in enumerate((-.06, 0, .06)):
                b.add(tube("TURNTABLE HOSE", "rubber", [(x + dx + .32, s * (y + .03 * k), z), (x + dx + .20, s * (y + .06), z - .05), (x + dx * .8, yy - s * .36, -d.edge - .035), (x + dx * .5, yy - s * .10, -d.edge - .02)], .013, 5, spline=2))


def _ribbed_edge(b, d):
    """A channel along the side: a wall set back, ribs, a lower flange, eyes for chains between the ribs."""
    v, L, w, e = b.v, d.long, d.wide / 2, d.edge
    if not v.near:
        b.block("SIDE BEAM", BED, (L, 2 * w - .06, e - SKIN), (-L / 2, 0, -(e + SKIN) / 2), 0, 0)
        return
    out = [rbox("SIDE BEAM", BED, (L - .01, .018, e - SKIN), (-L / 2, w - .105, -(e + SKIN) / 2), 0, 0), rbox("SIDE FLANGE", BED, (L - .004, .15, .024), (-L / 2, w - .078, -e + .012), .004 if v.close else 0, 1)]
    n = max(4, round(L / .62))
    for k in range(n + 1):
        x = -.012 - (L - .024) * k / n
        out.append(slab("SIDE RIB", BED, [(w - .10, -SKIN), (w - .012, -SKIN), (w - .012, -e * .45), (w - .035, -e + .024), (w - .10, -e + .024)], FRONT, x - .009, x + .009, 0))
        if k < n and k % 2 == 1:
            xm = x - (L - .024) / n / 2
            o = rounded([(xm - .085, -.060), (xm + .085, -.060), (xm + .062, -.215), (xm - .062, -.215)], .03, v.pick(3, 1, 1))
            out.append(slab("LASHING EYE", "yellow_hose", o, SIDE, w - .040, w - .012, .004 if v.close else 0, holes=(circle(xm, -.150, .036, v.pick(14, 8, 6)),)))
            out.append(rbox("LASHING EYE FOOT", BED, (.15, .07, .03), (xm, w - .066, -.050), 0, 0))
        if k < n and k % 4 == 2:
            xm = x - (L - .024) / n / 2
            out.append(rbox("SIDE REFLECTOR", "reflex_amber", (.10, .008, .045), (xm, w - .094, -e * .62), .003, 1))
    b.pair(out)
    s = min(.26, e * .52)
    for q in (1, -1):
        lettering(b, d.text, (-L / 2 + q * 1.2, q * (w - .094), -(e + SKIN) / 2), (0, q, 0), s)
        badge(b, (-L / 2 - q * 1.2, q * (w - .092), -(e + SKIN) / 2), (0, q, 0), s)


def _smooth_edge(b, d):
    """A closed side that runs round the corners: a rolled upper edge, a groove with a line of light, a lower half set in; pockets with rings."""
    v, L, W, e, r = b.v, d.long, d.wide, d.edge, d.corner
    w = W / 2
    if not v.near:
        b.block("SIDE BEAM", BED, (L, W - .04, e - .02), (-L / 2, 0, -e / 2), 0, 0)
        return
    m = -e * .52
    _band(b, "SIDE EDGE", BED, L, W, r, [(-.06, -.004), (-.018, -.004), (-.004, -.012), (0, -.028), (0, m + .03), (-.006, m + .024), (-.06, m + .024)] if v.close else [(-.06, -.004), (-.010, -.004), (0, -.02), (0, m + .024), (-.06, m + .024)])
    _band(b, "SIDE GROOVE", "dark", L, W, r, [(-.07, m + .035), (-.034, m + .035), (-.034, m - .035), (-.07, m - .035)])
    _band(b, "SIDE LINE", "white_lamp", L, W, r, [(-.036, m + .010), (-.026, m + .010), (-.026, m - .010), (-.036, m - .010)])
    _band(b, "SIDE SKIRT", "panel_grey", L, W, r, [(-.06, m - .024), (-.022, m - .024), (-.016, m - .030), (-.016, -e + .05), (-.045, -e), (-.075, -e), (-.06, -e + .05)] if v.close else [(-.06, m - .024), (-.018, m - .024), (-.016, -e + .05), (-.05, -e), (-.075, -e)])
    n = max(3, round((L - 2 * r) / 2.4))
    out = []
    for k in range(n + 1):                                        # joints between its panels, a pocket with a ring in each second one
        x = -r - (L - 2 * r) * k / n
        out.append(rbox("PANEL GAP", "dark", (.008, .012, e - .07), (x, w - .020, -e / 2 - .004), 0, 0))
        out[-1].V[:, 1] += np.where(out[-1].V[:, 2] > m, .0145, 0)
        if k < n:
            xm = x - (L - 2 * r) / n / 2
            for dx in (-.55, .55):
                out.append(slab("RING POCKET", "dark", rounded([(xm + dx - .09, m + .055), (xm + dx + .09, m + .055), (xm + dx + .09, -.045), (xm + dx - .09, -.045)], .03, v.pick(4, 2, 1)), SIDE, w - .001, w + .0015, 0))
                if v.close:
                    zc, rr = (m + .010) / 2, min(.050, -m * .2)
                    out.append(tube("LASHING RING", "chrome", [(xm + dx + rr * math.cos(a), w + .010, zc + rr * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)], .010, 6, closed=True))
            out.append(rbox("SIDE REFLECTOR", "reflex_amber", (.11, .008, .04), (xm, w - .014, (m - e) / 2), .003, 1))
    b.pair(out)
    s = min(.24, -m * .62)
    for q in (1, -1):
        lettering(b, d.text, (-L / 2 + q * .95, q * (w + .0005), m / 2), (0, q, 0), s)
        badge(b, (-L / 2 - q * .95, q * (w + .003), m / 2), (0, q, 0), s)


def _ends(b, d):
    """Both ends: a beam with warning stripes, headlamps, tail lamps, a beacon at two corners."""
    v, L, w, e = b.v, d.long, d.wide / 2, d.edge
    smooth = d.look == "smooth"
    zb = -(e + SKIN) / 2
    for x, s in ((0.0, 1), (-L, -1)):
        if not smooth:
            b.block("END BEAM", BED, (.05, 2 * w - .02, e - SKIN), (x - s * .026, 0, zb), .008 if v.close else 0, 1)
            if v.near:
                n = max(4, round(w / .16))
                h = min(.16, (e - SKIN) * .5)
                zz = -e + h / 2 + .025
                for y0, y1 in ((w * .30, w - .06), (-w + .06, -w * .30)):       # slanting stripes on both halves
                    b.add(slab("STRIPES", "yellow_hose", [(y0, zz - h / 2), (y1, zz - h / 2), (y1, zz + h / 2), (y0, zz + h / 2)], FRONT, x, x + s * .003, 0))
                    k = max(3, round((y1 - y0) / .22))
                    g = (y1 - y0) / k
                    for i in range(k):
                        a = y0 + g * i
                        b.add(slab("STRIPES", "black", [(a, zz - h / 2), (a + g * .5, zz - h / 2), (min(y1, a + g), zz + h / 2), (a + g * .5, zz + h / 2)], FRONT, x + s * .002, x + s * .0045, 0))
        for q in (1, -1):
            y = q * (w - (d.corner + .10 if smooth else .34))
            zl = (-e * .26 if smooth else -SKIN - (e - SKIN) * .28)
            name = f"{'f' if s > 0 else 'r'}{'l' if q > 0 else 'r'}"
            b.lamp("HEAD LAMP", f"work_{name}", "work", (.05, .20, min(.11, e * .3)), (x + s * .022, y, zl), (s, 0, -.25), .012, "white_lamp")
            b.lamp("TAIL LAMP", f"tail_{name}", "tail", (.04, .11, min(.09, e * .26)), (x + s * .017, y - q * .24, zl), (s, 0, 0), .010, "lens_red")
    if d.beacons:
        for x, q in ((-.30, 1), (-L + .30, -1)):
            if v.near:
                b.block("BEACON FOOT", GREY, (.14, .14, .05), (x, q * (w - .20), .025), .008, 1)
            b.lamp("BEACON", f"beacon_{'l' if q > 0 else 'r'}", "beacon", (.12, .12, .15), (x, q * (w - .20), .125), (1, 0, 0), .05, "lens_amber")


def porch(v, d):
    """The table's thin end, a cab hangs under it at y = -``cab``: a deck on brackets that taper. Its zero: the thick table's end, at the top."""
    b = Bench(v)
    L, w = d.long, d.wide / 2
    smooth = d.look == "smooth"
    r = .30 if smooth else .04
    b.add(slab("DECK", BED, rounded([(0, -w + .004), (L, -w + .004), (L, w - .004), (0, w - .004)], [0, r, r, 0], v.pick(7, 3, 1)) if v.near else [(0, -w), (L, -w), (L, w), (0, w)], TOP, -.035, 0, .006 if v.close else 0))
    b.boxes = [((L, 2 * w, .10), (L / 2, 0, -.05))]
    if not v.near:
        return b.done()
    b.block("PORCH EDGE", BED, (.035, 2 * w - 2 * r, .085), (L - .03, 0, -.075), .006 if v.close else 0, 1)
    ys = [y for y in np.linspace(-w + .06, w - .06, max(4, round(2 * w / 1.0)))]
    for y in ys:
        over = abs(y + d.cab) < .70                               # above the cab there is only a low rib
        h = .085 if over else d.edge - .06
        b.add(slab("PORCH BRACKET", BED, [(0, -.03), (L - .04, -.03), (L - .04, -.11), (0, -h - .03)], SIDE, y - .010, y + .010))
        if not over and v.close:
            girder(b, "PORCH BRACKET FOOT", (.0, y, -h - .03), (L - .04, y, -.115), (.11, .014), mat=BED, lip=0, far=False)
    for y in (-w * .3, w * .5):
        b.add(slab("STRIPES", "yellow_hose", rect(L - .30, y - .28, L - .06, y + .28, .02, 1), TOP, .0002, .0012))
        for k in range(3):
            b.add(slab("STRIPES", "black", [(L - .30, y - .26 + .18 * k), (L - .06, y - .20 + .18 * k), (L - .06, y - .11 + .18 * k), (L - .30, y - .17 + .18 * k)], TOP, .001, .002))
    return b.done()


# --------------------------------------------------------------------------------------------- what hangs under it
def power(v, d):
    """The engine with its pumps in a box under the table; its zero: the middle of its top. ``side`` 1: the doors look to the left."""
    b = Bench(v)
    L, W, H = d.long, d.wide, d.high
    if d.what == "tank":
        if v.near:
            o = rounded([(-W / 2, -H), (W / 2, -H), (W / 2, -.05), (-W / 2, -.05)], .12, v.pick(5, 3, 1))
            b.add(slab("OIL TANK", GREY if d.look != "smooth" else "panel_grey", o, FRONT, -L / 2, L / 2, .02 if v.close else 0, sides=2))
            for x in (-L * .32, L * .32):
                b.add(slab("TANK STRAP", STEEL, [(y * 1.012, z * 1.008 + .002) for y, z in o], FRONT, x - .03, x + .03, 0))
            if v.close:
                b.add(revolve("TANK CAP", "black", [(0, .05), (.07, .05), (.075, 0), (0, 0)], 18).moved(t=(L * .12, W / 2, -H * .28)), rbox("TANK GAUGE", "clear", (.03, .012, .30), (-L * .12, W / 2 + .006, -H * .5), .004, 1),
                      bolts("TANK FLANGE", [(-L * .02 + .10 * math.cos(a), W / 2, -H * .55 + .10 * math.sin(a)) for a in np.arange(6) * math.pi / 3], "y", .010, .010))
        else:
            b.block("OIL TANK", GREY, (L, W, H), (0, 0, -H / 2), 0, 0)
        b.boxes = [((L, W, H), (0, 0, -H / 2))]
        return b.done()
    engine_house(b, -L / 2, L / 2, -W / 2, W / 2, -H, -.02, mat=GREY if d.look != "smooth" else "panel_grey", doors=max(2, round(L / .8)), exhaust=False)
    if v.near:
        for x in (-L * .30, L * .30):
            b.block("ENGINE HANGER", BED, (.10, W + .05, .05), (x, 0, 0), 0, 0)
        b.add(tube("EXHAUST", "steel", [(-L / 2 + .02, 0, -H * .78), (-L / 2 - .14, 0, -H * .78), (-L / 2 - .24, W * .22, -H * .80)], .05, v.pick(14, 7, 4), spline=v.pick(3, 0, 0)))
    return b.done()


# --------------------------------------------------------------------------------------------- cabs
def low_cab(b, at, size, look, side):
    """The round one: its screen leans back in one curve with the roof, a door with a deep window. ``at`` = the middle of its floor."""
    v = b.v
    L, W, H = size
    R = np.diag([look, look, 1.0])
    side *= look
    q = []
    r = v.pick(6, 3, 1)
    o = rounded([(-L / 2, 0), (L / 2 - .02, 0), (L / 2 + .02, H * .34), (L / 2 - .20, H), (-L / 2, H)], [.05, .08, .10, .17, .07], r)
    w = W / 2
    b.boxes.append(((L, W, H), (at[0], at[1], at[2] + H / 2)))
    if not v.near:
        q += [slab("CAB BODY", BED, o, SIDE, -w, w), slab("CAB PANE", "gloss", [(x * .8 + .02, .42 * H + (z - .42 * H) * .86) for x, z in o if z > .42 * H], SIDE, -w - .004, w + .004)]
        b.add(*(p.moved(R, at) for p in q))
        return
    door = rounded([(-L * .36, .09), (L * .22, .09), (L * .28, H * .40), (L * .19, H - .10), (-L * .36, H - .10)], .06, v.pick(4, 2, 1))
    pane = rounded([(-L * .36 + .07, H * .44), (L * .27 - .06, H * .44), (L * .19 - .055, H - .165), (-L * .36 + .07, H - .165)], .05, v.pick(4, 2, 1))
    quarter = rounded([(L * .33, H * .44), (L / 2 - .06, H * .44), (L / 2 - .185, H * .80), (L * .285, H * .80)], .03, v.pick(3, 1, 1))
    for s in (1, -1):
        holes = [quarter, door if s == side else pane]
        q.append(slab("CAB SIDE", BED, o, SIDE, s * (w - .04), s * w, .008 if v.close else 0, holes=holes))
        q.append(slab("CAB PANE", "clear", quarter, SIDE, s * (w - .022), s * (w - .015)))
        q.append(slab("CAB PANE", "clear", pane, SIDE, s * (w - .018), s * (w - .011)))
        if s == side:
            c = door.mean(0) if hasattr(door, "mean") else np.mean(door, 0)
            q.append(slab("CAB DOOR", BED, c + (np.asarray(door) - c) * [.985, .990], SIDE, s * (w - .030), s * (w + .003), .006 if v.close else 0, holes=(pane,)))
            if v.close:
                q += [slab("DOOR HANDLE BOWL", "dark", rect(-L * .33, H * .33, -L * .33 + .16, H * .38, .02, 3), SIDE, s * (w + .002), s * (w + .005)), rbox("DOOR HANDLE", "black", (.13, .018, .022), (-L * .33 + .08, s * (w + .014), H * .358), .006, 1)]
    # the shell round it: floor, front, roof, back – the outline as a band, the screen left open
    P = np.asarray(o, float)
    lo, hi = H * .42, H * .955
    front = [p for p in P if p[0] > 0 and lo - .02 < p[1] < hi]
    ring = [p for p in P]
    t = .035

    def skin(name, mat, pts, inset=0.0, half=w - .040):
        pts = np.asarray(pts, float)
        T3 = np.stack([pts[:, 0], 0 * pts[:, 0], pts[:, 1]], 1)
        g = np.gradient(T3, axis=0)
        n = np.stack([g[:, 2], 0 * g[:, 0], -g[:, 0]], 1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        return bar(name, mat, T3 - n * inset, [(-t if mat != "clear" else -.006, -half), (0, -half), (0, half), (-t if mat != "clear" else -.006, half)], up=n)
    k = next(i for i, p in enumerate(ring) if p[0] > 0 and p[1] > H * .30)
    a = np.array([np.interp(H * .42, [ring[k + 0][1], P[P[:, 1] > H * .5][0][1]], [ring[k][0], P[P[:, 1] > H * .5][0][0]]), H * .42])
    low = [p for p in ring[:]if p[1] < H * .42 and p[0] > -L / 2 + .04]
    low = sorted([p for p in low if p[1] < .06 or p[0] > 0], key=lambda p: (p[1] > .09, p[0] if p[1] < .09 else p[1]))
    top = sorted([p for p in ring if p[1] > H * .5 and p[0] > -L / 2 + .04], key=lambda p: -p[0])
    q += [skin("CAB SHELL", BED, [*low, a]), skin("CAB PANE", "clear", [a, top[0], *top[1:max(2, len(top) // 3)]], .010)]
    q.append(skin("CAB ROOF", BED, top[max(1, len(top) // 3 - 1):] + [np.array([-L / 2 + .02, H])]))
    q.append(slab("CAB BACK", BED, rect(-w + .03, .03, w - .03, H - .02, .03, 3), FRONT, -L / 2 + .003, -L / 2 + .04, 0, holes=(rect(-w + .16, H * .46, w - .16, H - .16, .05, 3),)))
    q.append(slab("CAB PANE", "clear", rect(-w + .16, H * .46, w - .16, H - .16, .05, 3), FRONT, -L / 2 + .012, -L / 2 + .018))
    z = min(1.0, H / 1.75)
    q += [s.moved(np.eye(3) * z, (-.20, 0, .02)) for s in seat(near=v.close)]
    for s in (1, -1):
        q.append(rbox("CONSOLE", "interior", (.42, .13, .42 * z), (.02, s * .34, .04 + .21 * z), .03, 2))
        q.append(tube("JOYSTICK", "black", [(.16, s * .34, .04 + .42 * z), (.19, s * .34, .04 + .56 * z)], .016, 7))
    q.append(rbox("SCREEN POST", "black", (.03, .04, H * .50 - .02), (L * .28 + .015, -.22, H * .25), 0, 0))
    q.append(rbox("SCREEN", "black", (.03, .24, .17), (L * .28, -.22, H * .50), .01, 1))
    if v.close:
        f, g = np.array([a[0], 0, a[1]]), np.array([top[0][0], 0, top[0][1]])
        n = np.array([g[2] - f[2], 0, f[0] - g[0]])
        n /= np.linalg.norm(n)
        at_ = lambda s, y: f + (g - f) * s + [0, y, 0] + n * .015              # noqa: E731
        q += [tube("WIPER", "black", [at_(.02, .10), at_(.62, -.14)], .008, 6), tube("WIPER", "black", [at_(.28, -.26), at_(.92, -.04)], .010, 5)]
        q.append(tube("MIRROR ARM", "black", [(L * .38, side * w, H * .72), (L * .46, side * (w + .15), H * .74)], .012, 6)), q.append(rbox("MIRROR", "black", (.05, .15, .26), (L * .47, side * (w + .22), H * .70), .02, 2))
    b.add(*(p.moved(R, at) for p in q))


def the_cab(v, d):
    """A cab by itself: ``look`` ribbed / smooth, ``way`` 1 = it looks ahead. Its zero: the middle of its floor. ``step`` = the ground below."""
    b = Bench(v)
    size = (d.long, d.wide, d.high)
    if d.look == "smooth":
        low_cab(b, (0, 0, 0), size, d.way, d.side)
    else:
        cab(b, (0, 0, 0), size, (d.way, 0, 0), side=d.side * d.way, floor=False, roof=GREY)
        if d.hung:
            b.out = [p for p in b.out if not p.name.startswith("CAB COOLER")]
    if v.near:
        for x in (-d.long * .33, d.long * .25):                    # what it hangs on, or stands on
            if d.hung:
                b.block("CAB HANGER", GREY, (.10, d.wide * .8, max(.03, d.hung)), (x, 0, d.high + d.hung / 2), 0, 0)
        if d.step > .35:
            for k in range(1, max(2, round(d.step / .32)) + (0 if d.hung else 0)):
                b.block("CAB STEP", "galv", (.44, .20, .035), (-d.long * .28 * d.way, d.side * (d.wide / 2 + .12), -d.step * k / max(2, round(d.step / .32))), .004, 1)
            for x in (-.24, .24):
                b.add(tube("CAB LADDER", "yellow_hose", [(-d.long * .28 * d.way + x, d.side * (d.wide / 2 + .12), -d.step * .86), (-d.long * .28 * d.way + x, d.side * (d.wide / 2 + .12), .02), (-d.long * .28 * d.way + x, d.side * (d.wide / 2 - .02), .06)], .018, v.pick(8, 5, 3)))
    return b.done()


def big_wheel_(v, d):
    """One large wheel on its hub; its zero its middle, the dish looks to +y."""
    from ._steel import big_wheel, tyre_of
    from ..kit import Door
    b = Bench(v)
    big_wheel(b, tyre_of(d.r, d.w), "body", (0, 0, 0), 1, d.driven)
    if v.near:                                                     # a deep dish has a ring of bolts of its own
        rim = d.r * .575
        b.add(revolve("RIM RING", "rim", [(rim * .98, d.w * .47), (rim * .98, d.w * .40), (rim * .72, d.w * .26), (rim * .70, d.w * .30)], v.pick(40, 20, 8)))
        if v.close:
            b.add(bolts("RIM BOLTS", [(rim * .82 * math.cos(a), d.w * .345, rim * .82 * math.sin(a)) for a in np.arange(20) * math.pi / 10], "y", .020, .024))
            b.add(revolve("HUB", GREY, [(0, d.w * .44), (rim * .30, d.w * .44), (rim * .34, d.w * .40), (rim * .34, d.w * .10), (0, d.w * .10)], 28))
    b.boxes = [((2 * d.r, d.w, 2 * d.r), (0, 0, 0))]
    b.doors = {"itself": Door((0.0, 0.0, 0.0), "y", 360.0)}
    return b.done()


def castor(v, d):
    """Two small wheels of solid rubber on a turning plate, for what is lower than a truck's tyre (the transporter's rim has a least size). Zero: the ground."""
    from ..kit import Door
    b = Bench(v)
    r, w, H, y = d.r, d.w, d.ring, d.gap / 2
    n = v.pick(36, 18, 8)
    b.doors = {"itself": Door((0.0, 0.0, 0.0), "z", float(d.limit))}
    pw = max(.03, d.gap - w - .03)
    b.block("POST BOX", GREY, (1.1 * r, pw, H - r * .7 - .01), (0, 0, (H + r * .7) / 2 - .005), .008 if v.close else 0, 1, far=True)
    if v.near:
        b.add(revolve("SLEW RING", GREY, [(0, H), (d.gap * .62, H), (d.gap * .62, H - .03), (0, H - .03)], n, "z"))
    for k, s in enumerate((1, -1)):
        q = []
        q.append(revolve("TYRE", "rubber", [(r * .66, w * .46), (r * .97, w * .48), (r, w * .42), (r, -w * .42), (r * .97, -w * .48), (r * .66, -w * .46)], n, angle=38))
        q.append(revolve("RIM", "castiron", [(0, w * .30), (r * .24, w * .34), (r * .30, w * .22), (r * .56, w * .22), (r * .60, w * .46), (r * .68, w * .46), (r * .68, -w * .46), (0, -w * .46)], n))
        if v.close:
            q.append(bolts("RIM BOLTS", [(r * .42 * math.cos(a), w * .22, r * .42 * math.sin(a)) for a in np.arange(5) * 2 * math.pi / 5], "y", .008, .008))
        b.add(*(p.moved(np.diag([1., s, 1]), (0, s * y, r), node=f"wheel_{k + 1}") for p in q))
        b.doors[f"wheel_{k + 1}"] = Door((0.0, s * y, r), "y", 360.0)
    b.boxes = [((2 * r, 2 * y + w, 2 * r), (0, 0, r))]
    return b.done()


for _i, _l, _m in (("castor", "Small wheels", castor), ("table", "Table", table), ("porch", "Thin end", porch), ("power", "Engine or tank", power), ("cab_", "Cab", the_cab), ("big_wheel", "Wheel", big_wheel_)):
    shape(_i, _l, _m)
_ = (louvres,)
