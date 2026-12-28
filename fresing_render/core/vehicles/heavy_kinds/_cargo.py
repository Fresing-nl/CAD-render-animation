"""What the carriers carry (task 0889b), all invented: a section of a ship, slabs, coils, a machine, a transformer, a box girder, a reel, tubes, a
cassette. Every load has its zero under its middle, at its lowest point; ``long`` runs along x.
"""
from __future__ import annotations

import math

import numpy as np

from ._carrier import shape
from ._marks import lettering
from ._steel import BED, FRONT, GREY, SIDE, STEEL, TOP, Bench, bar, bolts, circle, girder, join, rbox, rect, revolve, rounded, slab, tube


def _timber(b, at, size):
    b.block("TIMBER", "wood", size, at, .012 if b.v.close else 0, 1)


def _arc(c, r, a0, a1, n):
    a = np.radians(np.linspace(a0, a1, n))
    return [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in a]


# --------------------------------------------------------------------------------------------- a ship
def section(v, d):
    """A section of a ship's hull in primer, open at both ends: double bottom, round bilge, a side with its wing tank, frames with holes, stiffeners."""
    b = Bench(v)
    L, w, H, r = d.long, d.wide / 2, d.high, d.bilge
    db, wing, z0 = d.bottom, d.wing, .30                            # double bottom, wing tank, the timber under it
    n = v.pick(12, 6, 3)
    m = max(2, round(L / 2.6))
    for k in range(m):                                              # what it stands on
        x = -L / 2 + L * (k + .5) / m
        for s in (1, -1):
            _timber(b, (x, s * w * .42, z0 / 2), (.34, w * .56, z0))
    outer = [(-w, 0), (w - r, 0), *_arc((w - r, r), r, -90, 0, n)[1:], (w, H)]
    inner = [(w - wing, H), (w - wing, db + .7), (w - wing - .7, db), (-w, db)]
    y = lambda P: np.array([(0, p, q + z0) for p, q in P])          # noqa: E731
    t = .014
    N = [np.array(q, float) for q in outer]

    def shell(name, P, inward, mat="primer"):
        P = [np.array(p, float) for p in P]
        g = np.gradient(np.array(P), axis=0)
        up = np.stack([0 * g[:, 0], g[:, 1], -g[:, 0]], 1)
        up /= np.linalg.norm(up, axis=1, keepdims=True)
        b.add(bar(name, mat, y(P), [(-t, -L / 2), (t, -L / 2), (t, L / 2), (-t, L / 2)], up=up * inward, angle=32))
    shell("SHELL PLATE", N, 1)
    shell("INNER BOTTOM", [(-w, db), (w - wing - .7, db)], 1)
    shell("HOPPER PLATE", [(w - wing - .7, db), (w - wing, db + .7)], 1)
    shell("LONG BULKHEAD", [(w - wing, db + .7), (w - wing, H)], 1)
    b.add(slab("DECK STRIP", "primer", [(w - wing - .9, H - .015), (w + .01, H - .015), (w + .01, H + .015), (w - wing - .9, H + .015)], FRONT, -L / 2, L / 2).moved(t=(0, 0, z0)))
    if not v.near:
        b.boxes = [((L, 2 * w, db), (0, 0, z0 + db / 2)), ((L, wing, H), (0, w - wing / 2, z0 + H / 2))]
        for x in (-L / 2 + .05, L / 2 - .05, 0):
            b.add(slab("WEB FRAME", "primer", [*outer, *inner], FRONT, x - .02, x + .02).moved(t=(0, 0, z0)))
        return b.done()
    k = max(3, round(L / (.80 if v.close else 1.2)))
    holes, hn = [], v.pick(16, 8, 6)
    q = -w + .55
    while q < w - r - .30:                                          # lightening holes in the floors
        holes.append(rounded(rect(q - .26, db * .5 - .20, q + .26, db * .5 + .20), .19, v.pick(5, 2, 1)))
        q += 1.05
    z = db + 1.35
    while z < H - .45:
        holes.append(circle(w - wing / 2, z, min(.30, wing * .28), hn))
        z += 1.15
    one = slab("WEB FRAME", "primer", [*outer, *inner], FRONT, -.008, .008, 0, holes=holes).moved(t=(0, 0, z0))
    b.add(join([one.moved(t=(-L / 2 + .06 + (L - .12) * i / k, 0, 0)) for i in range(k + 1)], "WEB FRAME"))
    out = []                                                       # bulb flats along
    for p in np.arange(-w + .5, w - r, .72):
        out += [rbox("STIFFENER", "primer", (L - .02, .012, .16), (0, p, z0 + .09), 0, 0), rbox("STIFFENER", "primer", (L - .02, .05, .02), (0, p + .02, z0 + .17), 0, 0)]
        if p < w - wing - .8:
            out += [rbox("STIFFENER", "primer", (L - .02, .012, .16), (0, p, z0 + db - .09), 0, 0), rbox("STIFFENER", "primer", (L - .02, .05, .02), (0, p + .02, z0 + db - .17), 0, 0)]
    for z in np.arange(r + .25, H - .2, .72):
        out += [rbox("STIFFENER", "primer", (L - .02, .16, .012), (0, w - .09, z0 + z), 0, 0)]
        if z > db + .8:
            out += [rbox("STIFFENER", "primer", (L - .02, .14, .012), (0, w - wing - .08, z0 + z), 0, 0), rbox("STIFFENER", "primer", (L - .02, .02, .05), (0, w - wing - .15, z0 + z - .02), 0, 0)]
    b.add(join(out, "STIFFENER"))
    for x in (-L * .32, L * .32):                                   # eyes it was lifted by, a chalk mark
        for p in (-w + .5, 0):
            b.add(slab("LIFTING EYE", "primer", rounded([(x - .22, db), (x + .22, db), (x + .10, db + .36), (x - .10, db + .36)], .06, 3), SIDE, p - .014, p + .014, 0, holes=(circle(x, db + .22, .065, hn),)).moved(t=(0, 0, z0)))
    lettering(b, "417", (L * .24, w + .013, z0 + H * .62), (0, 1, 0), min(.8, H * .2))
    b.boxes = [((L, 2 * w, db), (0, 0, z0 + db / 2)), ((L, wing, H), (0, w - wing / 2, z0 + H / 2))]
    return b.done()


# --------------------------------------------------------------------------------------------- steel
def slabs(v, d):
    """A pile of rolled slabs, wood between them; each a little beside the one below. ``n`` pieces of ``thick``."""
    b = Bench(v)
    rng = np.random.default_rng(7)
    L, W, t, z = d.long, d.wide, d.thick, 0.0
    for k in range(d.n):
        if k or d.foot:
            for x in (-L * .36, -L * .12, L * .12, L * .36):
                if v.near:
                    b.block("SPACER", "castiron", (.12, W * .96, d.gap), (x, 0, z + d.gap / 2), 0, 0)
            z += d.gap
        dx, dy = rng.uniform(-.05, .05), rng.uniform(-.03, .03)
        dl, dw = rng.uniform(-.16, 0), rng.uniform(-.05, 0)
        b.block("SLAB", "slab_steel", (L + dl, W + dw, t), (dx, dy, z + t / 2), .018 if v.close else 0, 2)
        if v.close and k == d.n - 1:
            for x in (-L * .2, L * .3):
                b.add(slab("CHALK", "white_lamp", rect(x, dy - .05, x + .5, dy + .05, .02, 2), TOP, z + t, z + t + .001))
        z += t
    b.boxes = [((L, W, z), (0, 0, z / 2))]
    return b.done()


def coils(v, d):
    """Steel coils in a row, holes across the way it drives, each in a V-shaped trough. ``n`` coils ``r``, ``wide``."""
    b = Bench(v)
    n = v.pick(72, 32, 12)
    r, W, c = d.r, d.wide, r_hole(d.r)
    pitch = 2 * r + .22
    for k in range(d.n):
        x = (k - (d.n - 1) / 2) * pitch
        for s in (1, -1):                                          # the trough's two flanks
            o = [(x + s * r * .30, 0), (x + s * r * .98, 0), (x + s * r * .98, r * .30), (x + s * r * .80, r * .36)]
            b.add(slab("COIL TROUGH", GREY, o, SIDE, -W * .46, W * .46, .01 if v.close else 0, sides=2))
        zc = r * 1.02 + .05
        if v.near:
            m = v.pick(14, 5, 1)
            q = np.linspace(c, r, m + 1)
            a = [(p, W / 2 - .008 * (i % 2)) for i, p in enumerate(q)]
            e = [(p, -W / 2 + .008 * (i % 2)) for i, p in enumerate(q)][::-1]
            b.add(revolve("STEEL COIL", "steel", [*a, *e], n, "y", 25, closed=True).moved(t=(x, 0, zc)))
            for y in (-W * .27, W * .27):
                b.add(revolve("COIL BAND", "black", [(r + .003, y + .022), (r + .003, y - .022), (r - .002, y - .022), (r - .002, y + .022)], n, "y", closed=True).moved(t=(x, 0, zc)))
        else:
            b.add(revolve("STEEL COIL", "steel", [(c, W / 2), (r, W / 2), (r, -W / 2), (c, -W / 2)], n, "y", closed=True).moved(t=(x, 0, zc)))
        b.boxes.append(((1.7 * r, W, 2 * r), (x, 0, zc)))
    return b.done()


def r_hole(r):
    return min(.38, r * .42)


def pallet(v, d):
    """The steel table on two rows of legs a carrier drives under; its zero: the ground under its middle (or as high as it is lifted). ``inside`` clear
    between the legs, ``high`` its underside, ``thick``."""
    b = Bench(v)
    L, w, h, t = d.long, d.inside / 2, d.high, d.thick
    W = 2 * w + .56
    b.block("PALLET PLATE", GREY, (L, W, .05), (0, 0, h + t - .025), .008 if v.close else 0, 1)
    for s in (1, -1):
        girder(b, "PALLET BEAM", (-L / 2 + .02, s * (w + .15), h + t / 2 - .03), (L / 2 - .02, s * (w + .15), h + t / 2 - .03), (.20, t - .06), mat=GREY, far=False, ribs=max(2, round(L / 1.2)))
        n = max(2, round(L / 2.6) + 1)
        for k in range(n):
            x = -L / 2 + .45 + (L - .9) * k / (n - 1)
            b.block("PALLET LEG", GREY, (.30, .22, h), (x, s * (w + .16), h / 2), .01 if v.close else 0, 1)
            b.block("PALLET FOOT", GREY, (.46, .38, .04), (x, s * (w + .16), .02), 0, 0)
            if v.near:
                for q in (1, -1):
                    b.add(slab("PALLET GUSSET", GREY, [(x + q * .15, h), (x + q * .50, h), (x + q * .15, h - .35)], SIDE, s * (w + .16) - .012, s * (w + .16) + .012))
    if v.near:
        for k in range(max(3, round(L / 1.1)) + 1):
            m = max(3, round(L / 1.1))
            b.block("PALLET CROSS BEAM", GREY, (.14, 2 * w + .1, t - .09), (-L / 2 + .10 + (L - .2) * k / m, 0, h + (t - .09) / 2 + .01), 0, 0)
        for s in (1, -1):                                          # posts that keep the load on it
            for x in (-L * .42, -L * .14, L * .14, L * .42) if d.posts else ():
                b.block("PALLET POST", GREY, (.16, .16, d.posts), (x, s * (w + .16), h + t + d.posts / 2), .01 if v.close else 0, 1)
    b.boxes = [((L, W, t), (0, 0, h + t / 2)), *(((L * .8, .22, h), (0, s * (w + .16), h / 2)) for s in (1, -1))]
    return b.done()


# --------------------------------------------------------------------------------------------- a factory
def press(v, d):
    """A frame of a press on a plate, half built: two uprights, a table, a crown with its cylinders, pipes; on timber."""
    b = Bench(v)
    L, W, H, z0 = d.long, d.wide, d.high, .16
    c = .02 if v.close else 0
    for x in (-L * .38, 0, L * .38):
        _timber(b, (x, 0, z0 / 2), (.24, W * .98, z0))
    M = "panel_grey"
    b.block("PRESS BED", M, (L, W * .92, H * .22), (0, 0, z0 + H * .11), c, 2)
    for x in (-L * .36, L * .36):
        for y in (1, -1):
            b.block("PRESS COLUMN", M, (L * .22, W * .24, H * .50), (x, y * W * .33, z0 + H * .47), c, 2)
    b.block("PRESS CROWN", M, (L * .98, W * .90, H * .22), (0, 0, z0 + H * .83), c, 2)
    if v.near:
        n = v.pick(36, 18, 8)
        b.block("PRESS SLIDE", "yellow_hose", (L * .48, W * .72, H * .16), (0, 0, z0 + H * .52), c, 2)
        for x in (-L * .13, L * .13):
            b.add(revolve("PRESS ROD", "chrome", [(0, 0), (L * .045, 0), (L * .045, H * .14), (0, H * .14)], n, "z").moved(t=(x, 0, z0 + H * .60)))
            b.add(revolve("PRESS CYLINDER", "castiron", [(0, 0), (L * .08, 0), (L * .08, H * .09), (L * .06, H * .11), (0, H * .11)], n, "z").moved(t=(x, 0, z0 + H * .94)))
        for k in range(5):                                          # slots in its table
            b.block("PRESS SLOT", "dark", (L * .46, .03, .004), (0, (k - 2) * W * .15, z0 + H * .221), 0, 0)
        for s in (1, -1):
            b.block("PRESS COVER", BED, (L * .30, .02, H * .13), (0, s * W * .455, z0 + H * .83), .01 if v.close else 0, 1)
            for x in (-L * .36, L * .36):
                b.add(tube("PRESS TIE ROD NUT", STEEL, [(x, s * W * .33, z0 + H * .94), (x, s * W * .33, z0 + H * .985)], L * .055, 6))
        if v.close:
            for k, s in enumerate((1, -1)):
                b.add(tube("PRESS PIPE", STEEL, [(-L * .13, s * .1, z0 + H * 1.0), (-L * .30, s * W * .20, z0 + H * 1.0), (-L * .44, s * W * .20, z0 + H * .96), (-L * .51, s * W * .20, z0 + H * .84), (-L * .51, s * W * .20, z0 + H * .30)], .035, 12, spline=3))
            b.add(bolts("PRESS BOLTS", [(x, s * W * .46, z) for s in (1,) for x in np.linspace(-L * .46, L * .46, 9) for z in (z0 + H * .04, z0 + H * .18)], "y", .018, .02), bolts("PRESS BOLTS", [(x, -W * .46, z) for x in np.linspace(-L * .46, L * .46, 9) for z in (z0 + H * .04, z0 + H * .18)], "-y", .018, .02))
    b.boxes = [((L, W * .92, H * .22), (0, 0, z0 + H * .11)), ((L, W * .9, H * .22), (0, 0, z0 + H * .83)), ((L * .5, W * .6, H * .5), (0, 0, z0 + H * .47))]
    return b.done()


def transformer(v, d):
    """A transformer on its two skids: a ribbed tank, coolers at both sides, bushings, an oil vessel on top."""
    b = Bench(v)
    L, W, H = d.long, d.wide, d.high
    c, z0, M = .02 if v.close else 0, .22, "panel_grey"
    n = v.pick(28, 14, 7)
    hb = H * .62
    for y in (W * .24, -W * .24):
        b.block("SKID", "frame_grey", (L * .96, .26, z0), (0, y, z0 / 2), c, 1)
    b.block("TANK", M, (L * .86, W * .60, hb), (0, 0, z0 + hb / 2), c, 2)
    b.block("TANK COVER", M, (L * .90, W * .64, .06), (0, 0, z0 + hb + .03), c, 1)
    if v.near:
        m = max(4, round(L / .55))
        for k in range(m + 1):
            for s in (1, -1):
                b.block("TANK RIB", M, (.05, .07, hb - .1), (-L * .42 + L * .84 * k / m, s * (W * .30 + .035), z0 + hb / 2), 0, 0)
        for s in (1, -1):                                          # coolers: many thin panels
            k = max(6, round(L * .7 / (.07 if v.close else .20)))
            b.add(join([rbox("COOLER", M, (.022 if v.close else .10, W * .13, hb * .78), (-L * .35 + L * .70 * i / k, s * W * .425, z0 + hb * .52), 0, 0) for i in range(k + 1)], "COOLER"))
            for z in (.16, .88):
                b.add(tube("COOLER PIPE", M, [(-L * .38, s * W * .425, z0 + hb * z), (L * .38, s * W * .425, z0 + hb * z)], .07, n))
                for x in (-L * .28, L * .28):
                    b.add(tube("COOLER PIPE", M, [(x, s * W * .28, z0 + hb * z), (x, s * W * .425, z0 + hb * z)], .06, n))
        zc = z0 + hb + .06
        for i, x in enumerate((-L * .26, 0, L * .26)):
            sh = (H - hb - z0) * .82
            p = [(0, 0), (.13, 0), (.13, .10)]
            q = v.pick(9, 5, 2)
            for j in range(q):
                a = .12 + (sh - .2) * j / q
                p += [(.075, a), (.15, a + (sh - .2) / q * .35), (.075, a + (sh - .2) / q * .5)]
            p += [(.05, sh - .06), (.03, sh), (0, sh)]
            b.add(revolve("BUSHING", "castiron", p, n, "z").moved(t=(x, -W * .14, zc)))
        b.add(tube("OIL VESSEL", M, [(-L * .30, W * .18, zc + .55), (L * .22, W * .18, zc + .55)], .22, v.pick(28, 14, 7)))
        for x in (-L * .22, L * .14):
            b.block("VESSEL FOOT", M, (.08, .30, .40), (x, W * .18, zc + .18), 0, 0)
    else:
        for s in (1, -1):
            b.block("COOLER", M, (L * .7, W * .13, hb * .78), (0, s * W * .425, z0 + hb * .52), 0, 0)
    b.boxes = [((L * .88, W, hb), (0, 0, z0 + hb / 2)), ((L * .6, W * .4, H - hb - z0), (0, 0, (H + hb + z0) / 2))]
    return b.done()


# --------------------------------------------------------------------------------------------- a bridge
def box_girder(v, d):
    """A concrete box girder of a railway bridge: a wide deck on a hollow trough, ``long``."""
    b = Bench(v)
    L, W, H = d.long, d.wide, d.high
    w, f = W / 2, W * .235                                        # half the deck, half the trough's floor
    o = [(-w, H), (-w, H - .22), (-w * .56, H - .52), (-f, .10), (-f + .10, 0), (f - .10, 0), (f, .10), (w * .56, H - .52), (w, H - .22), (w, H)]
    i = [(-w * .44, H - .32), (-w * .44, H - .62), (-f + .32, .48), (-f + .50, .30), (f - .50, .30), (f - .32, .48), (w * .44, H - .62), (w * .44, H - .32)]
    if v.near:
        b.add(slab("CONCRETE GIRDER", "concrete", o, FRONT, -L / 2, L / 2, .03 if v.close else 0, holes=(rounded(i, .12, v.pick(3, 1, 1)),), sides=2))
        for s in (1, -1):                                          # the kerbs, form-work joints, eyes on top, ends of the cables in it
            b.block("KERB", "concrete", (L - .1, .28, .30), (0, s * (w - .16), H + .15), .02 if v.close else 0, 1)
        m = max(3, round(L / 3.2))
        for k in range(1, m):
            for s in (1, -1):
                p, q = np.array([w * .56, H - .52]), np.array([f, .10])
                e = (q - p) / np.linalg.norm(q - p)
                nn = np.array([-e[1], e[0]]) * (1 if -e[1] > 0 else -1)
                g = [p + e * .05 + nn * .002, q - e * .05 + nn * .002, q - e * .05 - nn * .01, p + e * .05 - nn * .01]
                b.add(slab("FORM JOINT", "castiron", [(s * y, z) for y, z in g], FRONT, -L / 2 + L * k / m - .006, -L / 2 + L * k / m + .006))
        if v.close:
            for x in (-L / 2, L / 2):
                s = 1 if x > 0 else -1
                b.add(bolts("CABLE HEAD", [(x, y, z) for z in (.15,) for y in np.linspace(-f + .5, f - .5, 7)], "x" if s > 0 else "-x", .055, .05))
            for x in (-L * .42, -L * .38, L * .38, L * .42):
                for y in (-w * .4, w * .4):
                    b.add(tube("LIFTING LOOP", STEEL, [(x - .12, y, H - .02), (x - .12, y, H + .16), (x + .12, y, H + .16), (x + .12, y, H - .02)], .02, 7, spline=3))
    else:
        b.add(slab("CONCRETE GIRDER", "concrete", o, FRONT, -L / 2, L / 2))
    b.boxes = [((L, W, .5), (0, 0, H - .25)), ((L, 2 * f + 1.0, H - .5), (0, 0, (H - .5) / 2))]
    return b.done()


def i_girder(v, d):
    """A concrete I-girder, ``long``, with bars standing out of its top."""
    b = Bench(v)
    H, L = d.high, d.long
    k = H / 1.8
    o = [(-.42 * k, 0), (.42 * k, 0), (.42 * k, .20 * k), (.11 * k, .38 * k), (.10 * k, H - .24 * k), (.45 * k, H - .12 * k), (.45 * k, H), (-.45 * k, H), (-.45 * k, H - .12 * k), (-.10 * k, H - .24 * k), (-.11 * k, .38 * k), (-.42 * k, .20 * k)]
    b.add(slab("CONCRETE GIRDER", "concrete", o, FRONT, -L / 2, L / 2, .015 if v.close else 0, sides=2))
    if v.close:
        n = round(L / .40)
        b.add(join([tube("STIRRUP", "castiron", [(x, -.16, H - .02), (x, -.16, H + .14), (x, .16, H + .14), (x, .16, H - .02)], .008, 4) for x in -L / 2 + L * (np.arange(n) + .5) / n], "STIRRUP"))
    if v.near:
        for x in (-L / 2 + .6, L / 2 - .6, 0):
            for s in (1, -1):
                b.add(slab("WEB STIFFENER", "concrete", [(s * .08 * k, .36 * k), (s * .36 * k, .20 * k), (s * .36 * k, H - .13 * k), (s * .08 * k, H - .26 * k)], FRONT, x - .12, x + .12, .01 if v.close else 0, sides=2))
    b.boxes = [((L, .8 * k, H), (0, 0, H / 2))]
    return b.done()


# --------------------------------------------------------------------------------------------- a harbour
def big_reel(v, d):
    """A steel reel full of cable, its axle across; its zero: under its flanges. ``r`` flange, ``wide`` over all, ``core``."""
    b = Bench(v)
    r, W, c = d.r, d.wide, d.core
    n = v.pick(96, 40, 16)
    q = []
    for s in (1, -1):
        y = s * (W / 2 - .12)
        if v.near:                                                 # a flange: rim, inner ring, spokes of channel, plates
            q.append(revolve("REEL RIM", "reel_grey", [(r - .16, .10), (r, .10), (r, -.10), (r - .16, -.10)], n, "y", closed=True).moved(t=(0, y, r)))
            q.append(revolve("REEL RING", "reel_grey", [(c - .05, .07), (c + .16, .07), (c + .16, -.07), (c - .05, -.07)], n, "y", closed=True).moved(t=(0, y, r)))
            q.append(revolve("REEL RING", "reel_grey", [((r + c) / 2 - .06, .05), ((r + c) / 2 + .06, .05), ((r + c) / 2 + .06, -.05), ((r + c) / 2 - .06, -.05)], n, "y", closed=True).moved(t=(0, y, r)))
            m = max(8, round(r * 5 / 2) * 2)
            for k in range(m):
                a = 2 * math.pi * (k + .5) / m
                ca, sa = math.cos(a), math.sin(a)
                sp = rbox("REEL SPOKE", "reel_grey", (r - c - .20, .12, .13), ((r + c) / 2, 0, 0), .008 if v.close else 0, 1)
                q.append(sp.moved([[ca, 0, -sa], [0, 1, 0], [sa, 0, ca]], (0, y, r)))
            q.append(revolve("REEL HUB", "castiron", [(.10, .16), (.34, .16), (.38, .10), (.38, -.10), (.10, -.10)], v.pick(40, 20, 10), "y", closed=True).moved(np.diag([1., s, 1]), (0, y, r)))
            for k in range(6):
                a = math.pi * k / 3
                sp = rbox("REEL SPOKE", "reel_grey", (c - .30, .10, .14), ((c + .30) / 2, 0, 0), .008 if v.close else 0, 1)
                q.append(sp.moved([[math.cos(a), 0, -math.sin(a)], [0, 1, 0], [math.sin(a), 0, math.cos(a)]], (0, y, r)))
        else:
            q.append(revolve("REEL RIM", "reel_grey", [(0, .08), (r, .08), (r, -.08), (0, -.08)], n, "y").moved(t=(0, y, r)))
    w = W - .44
    full = r * .90
    if v.near and d.cable:
        t = d.cable
        m = round(w / t) if v.close else max(6, round(w / t / 3))
        P = [(c, w / 2)]
        for k in range(m):
            y1, y0 = w / 2 - w * k / m, w / 2 - w * (k + 1) / m
            P += [(full - w / m * .28, y1 - .002), (full, y1 - w / m * .30), (full, y1 - w / m * .70), (full - w / m * .28, y0 + .002)]
        P.append((c, -w / 2))
        q.append(revolve("CABLE", "black", P, n, "y", 38, closed=True).moved(t=(0, 0, r)))
    else:
        q.append(revolve("CABLE", "black", [(c, w / 2), (full if d.cable else c + .05, w / 2), (full if d.cable else c + .05, -w / 2), (c, -w / 2)], n, "y", closed=True).moved(t=(0, 0, r)))
    b.add(*q)
    b.boxes = [((1.5 * r, W, 2 * r), (0, 0, r)), ((2 * r, W, 1.1 * r), (0, 0, r))]
    return b.done()


def big_tube(v, d):
    """One large steel tube with its rolled rings and the seams between them; its zero: its lowest line."""
    b = Bench(v)
    r, L, t = d.r, d.long, max(.04, d.r * .025)
    n = v.pick(112, 48, 16)
    b.add(revolve("STEEL TUBE", "primer" if d.coat else "slab_steel", [(r - t, L / 2), (r, L / 2), (r, -L / 2), (r - t, -L / 2)], n, "x", 30, closed=True).moved(t=(0, 0, r)))
    if v.near:
        m = max(2, round(L / 3.4))
        for k in range(1, m):
            b.add(revolve("WELD SEAM", "steel", [(r - .002, .014), (r + .005, .008), (r + .005, -.008), (r - .002, -.014)], n, "x", closed=True).moved(t=(-L / 2 + L * k / m, 0, r)))
        for k in range(m):                                        # its lengthwise seams, never in one line
            a = math.radians(60 + 75 * (k % 3))
            b.add(_seam(L, m, k, r, a))
        for x in (-L / 2, L / 2):                                  # a cross of tubes that keeps its end round
            s = 1 if x < 0 else -1
            for a in (45, 135):
                c, e = math.cos(math.radians(a)) * (r - t), math.sin(math.radians(a)) * (r - t)
                b.add(tube("END BRACE", "yellow_hose", [(x + s * .5, -c, r - e), (x + s * .5, c, r + e)], .07 if r > 1.2 else .035, v.pick(14, 7, 4)))
    b.boxes = [((L, 1.5 * r, 2 * r), (0, 0, r)), ((L, 2 * r, 1.1 * r), (0, 0, r))]
    return b.done()


def _seam(L, m, k, r, a):
    q = rbox("WELD SEAM", "steel", (L / m - .03, .024, .010), (0, 0, r), 0, 0)
    c, s = math.sin(a), math.cos(a)
    return q.moved([[1, 0, 0], [0, c, s], [0, -s, c]], (-L / 2 + L * (k + .5) / m, 0, r))


def pipes(v, d):
    """Pipes in a pile, ``rows`` upon each other, wood between, straps round; a cap on the ends of some. ``r`` each, ``n`` in the lowest row."""
    b = Bench(v)
    n = v.pick(32, 16, 8)
    r, L, t = d.r, d.long, .10
    z = 0.0
    for j in range(d.rows):
        for k in range(d.n):
            y = (k - (d.n - 1) / 2) * (2 * r + .025)
            far = 0 < k < d.n - 1 and 0 < j < d.rows - 1
            prof = [(r * .90, L / 2), (r, L / 2), (r, -L / 2), (r * .90, -L / 2)]
            b.add(revolve("PIPE", "slab_steel" if d.bare else "black", prof, n if not far else max(8, n // 2), "x", 40, closed=True).moved(t=(0, y, z + r)))
            if v.near:
                for s in (1, -1):
                    b.add(revolve("PIPE CAP", "yellow_hose", [(0, .012), (r * .90, .012), (r * 1.004, .012), (r * 1.004, -.10), (r * .998, -.10)], n, "x").moved(np.diag([s, 1., 1]), (s * L / 2, y, z + r)))
        z += 2 * r
        if j < d.rows - 1:
            for x in (-L * .36, -L * .12, L * .12, L * .36):
                _timber(b, (x, 0, z + t / 2), (.10, d.n * (2 * r + .025), t))
            z += t
    b.boxes = [((L, d.n * (2 * r + .025), z), (0, 0, z / 2))]
    return b.done()


for _i, _l, _m in (("load_section", "Section of a ship", section), ("load_slabs", "Slabs", slabs), ("load_coils", "Coils", coils), ("load_pallet", "Pallet on legs", pallet), ("load_press", "Press", press),
                   ("load_transformer", "Transformer", transformer), ("load_box_girder", "Box girder", box_girder), ("load_i_girder", "I-girder", i_girder), ("load_reel", "Cable reel", big_reel),
                   ("load_tube", "Tube", big_tube), ("load_pipes", "Pipes", pipes)):
    shape(_i, _l, _m)
