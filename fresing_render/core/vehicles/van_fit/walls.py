"""Along a van's walls (task 0887f): shelves for a workshop, shelves for parcels, a bench, gas bottles, boards and hooks. x = 0 the front end, y = 0 the wall
(they reach to -y), z = 0 the load floor."""
from __future__ import annotations

import numpy as np

from ..van_frame import Field, Number, Option, Thing
from ._fit import FILL, Fit, seed

FOOT = .28                                   # shelves hang on the wall, clear of a wheel box
SHARE = {"full": 1.0, "half": .55, "empty": 0.0}
BINS = ("bin_blue", "bin_red", "mark_yellow", "bin_green")


def ends(b, xs, d, z0, h, mat="alu"):
    """Upright side plates, holes in them, a rail at the front edge."""
    for k, x in enumerate(xs):
        b.box("RACK END", mat, (.018, d, h - z0), (x, -d / 2, (h + z0) / 2), .004, lod=0)
        if b.close and k in (0, len(xs) - 1):
            s = 1 if k == 0 else -1
            for z in np.arange(z0 + .10, h - .06, .12):
                b.box("RACK HOLE", "dark", (.0015, d - .14, .035), (x + s * .0092, -d / 2, float(z)), 0)


def goods(b, rng, x0, x1, y0, d, z, room, share):
    """Loose things on a shelf: cases, coils, cans."""
    x = x0
    while x - x1 > .12:
        w = float(rng.uniform(.10, .26))
        w = min(w, x - x1)
        if rng.random() < share:
            k, h = rng.integers(0, 5), min(room - .02, float(rng.uniform(.10, .22)))
            c = x - w / 2
            if k == 0 and b.close:
                r = min(w, .20, d) / 2 - .01
                b.pipe("CABLE COIL", ("black", "bin_red", "grey", "mark_yellow")[rng.integers(0, 4)], [(c + (r - .015) * np.cos(a), y0 - d / 2 + (r - .015) * np.sin(a), z + .025) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], .020, 8, closed=True)
            elif k == 1 and b.close:
                for q in range(max(1, int(w / .085))):
                    b.can("SPRAY CAN", BINS[rng.integers(0, 4)], .032, min(h, .20), (x - .045 - .085 * q, y0 - d / 2 - .03, z), 14, edge=.012)
            elif k == 2:
                b.box("CARTON", "carton", (w - .01, d * .8, h), (c, y0 - d / 2, z + h / 2), 0)
            else:
                m = "bin_blue" if k == 3 else "black"
                b.box("TOOL CASE", m, (w - .012, d * .85, h), (c, y0 - d / 2, z + h / 2), .010, 2)
                b.box("TOOL CASE", "grey", (.03, .010, .03), (c + w * .22, y0 - d * .93, z + h * .72), 0, lod=2)
                b.box("TOOL CASE", "grey", (.03, .010, .03), (c - w * .22, y0 - d * .93, z + h * .72), 0, lod=2)
        x -= w + .006


def shelves(v):
    """A workshop's shelves: drawers low, bins with labels, a tray for what is loose on top."""
    b, L, h, d = Fit(v), v.length, v.height or 1.10, v.depth or .35
    rng, share = seed("shelves", L, h, v.fill), SHARE[v.fill]
    n = max(1, round(L / .95)) if L > 1.3 else 1
    xs = np.linspace(-.012, -L + .012, n + 1)
    ends(b, [float(x) for x in xs], d, FOOT, h)
    m = max(2, int((h - FOOT) / .23))
    zs = np.linspace(FOOT + .015, h - .13, m)
    for k, z in enumerate(zs):
        b.box("RACK SHELF", "grey", (L - .04, d - .01, .012), (-L / 2, -d / 2, z), 0, lod=0 if k % 2 == 0 else 1)
        b.box("RACK LIP", "alu", (L - .04, .008, .032), (-L / 2, -d + .004, z + .010), .002, lod=1)
    room = float(zs[1] - zs[0])
    for c in range(n):
        x0, x1 = float(xs[c]) - .012, float(xs[c + 1]) + .012
        w = x0 - x1
        what = ["drawers", "bins", "mixed"] if v.kind == "workshop" else ["bins"] * 3 if v.kind == "bins" else ["mixed"] * 3
        for k, z in enumerate(zs):
            z = float(z) + .006
            how = "top" if k == m - 1 else what[(c + k) % 3] if k else what[0]
            if v.kind == "workshop" and how == "drawers" and k < 2 or v.kind == "workshop" and k == 0:
                q = 3 if w > .7 else 2
                for i in range(q):
                    a = w / q
                    c0 = x0 - (i + .5) * a
                    b.box("DRAWER", "alu_paint", (a - .010, .014, room - .030), (c0, -d + .010, z + room / 2 - .002), .004, 1)
                    b.box("DRAWER HANDLE", "black", (a * .55, .014, .016), (c0, -d - .001, z + room * .70), .004, 1)
                    b.box("DRAWER LABEL", "plate_white", (.05, .002, .022), (c0 + a * .25, -d + .002, z + room * .35), 0, lod=2)
            elif how == "bins":
                q = max(2, round(w / .118))
                a, col, there = w / q, BINS[(c + k) % 4], {"full": 1.0, "half": .55}.get(v.fill, 0.0)
                for i in range(q if v.near else 0):
                    c0, hb = x0 - (i + .5) * a, room - .055
                    if rng.random() >= there:
                        continue
                    b.box("BIN", col, (a - .008, .006, hb * .62), (c0, -d + .020, z + hb * .31), 0)
                    b.box("BIN", col, (.004, d - .05, hb), (c0 + a / 2 - .004, -d / 2, z + hb / 2), 0, lod=2)
                    b.box("BIN LABEL", "plate_white", (.045, .002, .020), (c0, -d + .0165, z + hb * .42), 0, lod=2)
                    if rng.random() < share:
                        b.box("PARTS", ("steel", "castiron", "bin_red", "grey")[rng.integers(0, 4)], (a - .02, d * .6, .03), (c0, -d / 2 - .05, z + hb * float(rng.uniform(.4, .62))), 0, lod=2)
                if not v.near and there:
                    b.box("BIN", col, (w - .01, .01, room * .5), ((x0 + x1) / 2, -d + .02, z + room * .25), 0, lod=0)
            else:
                goods(b, rng, x0 - .01, x1 + .01, 0, d - .02, z, room if how != "top" else .145, share)
    if v.near:
        for x in xs[:: max(1, len(xs) - 1)]:
            b.box("RACK FOOT", "alu", (.030, .030, FOOT), (float(x) + (-.004 if x < -.1 else .004), -d + .020, FOOT / 2), .002)
    b.boxes = [((L, d, h - FOOT), (-L / 2, -d / 2, (h + FOOT) / 2))]
    return b.done()


def parcels(v):
    """Tall light shelves, their boards folded down where a wheel box is; parcels of every size."""
    b, L, h, d = Fit(v), v.length, v.height or 1.60, .42
    rng, share = seed("parcels", L, h, v.fill), SHARE[v.fill]
    n = max(1, round(L / 1.0))
    xs = [float(x) for x in np.linspace(-.015, -L + .015, n + 1)]
    for x in xs:
        for y, z0 in ((-.015, FOOT), (-d + .015, 0)):               # (the rear posts stand on the wheel box)
            b.box("PARCEL SHELF", "galv", (.030, .030, h - z0), (x, y, (h + z0) / 2), .003, lod=0 if y < -.1 else 1)
        for z in (.40, h - .10):
            b.box("PARCEL SHELF", "galv", (.012, d - .03, .03), (x, -d / 2, z), 0, lod=2)
    m = 4 if h > 1.45 else 3
    zs = np.linspace(.32, h - .30, m)
    room = float(zs[1] - zs[0])
    for k, z in enumerate(zs):
        z = float(z)
        b.box("PARCEL SHELF", "galv", (L - .03, d, .014), (-L / 2, -d / 2, z), 0, lod=0)
        b.box("PARCEL SHELF", "bin_blue", (L - .03, .010, .036), (-L / 2, -d - .004, z + .010), .002)
        for c in range(n):
            x = xs[c] - .025
            while x - xs[c + 1] > .16:
                w = min(float(rng.uniform(.15, .42)), x - xs[c + 1] - .02)
                top = min(room, h - z - .012)
                hb = float(rng.uniform(.10, top - .05))
                if rng.random() < share:
                    dd = float(rng.uniform(.25, d - .02))
                    y = -d + dd / 2 + float(rng.uniform(.0, .02))
                    mat = "carton" if rng.random() < .82 else ("sack" if rng.random() < .5 else "white_panel")
                    b.box("PARCEL", mat, (w - .008, dd, hb), (x - w / 2, y, z + .007 + hb / 2), .004, lod=1)
                    if mat == "carton":
                        b.box("PARCEL TAPE", "tape", (.045, .002, hb * .5), (x - w / 2, y - dd / 2 - .001, z + .007 + hb * .76), 0, lod=2)
                    b.box("PARCEL LABEL", "plate_white", (min(.10, w * .5), .002, min(.07, hb * .5)), (x - w * .40, y - dd / 2 - .0012, z + .007 + hb * .36), 0, lod=2)
                    if hb < room * .42 and rng.random() < .7 and b.near:
                        h2 = float(rng.uniform(.04, max(.05, top - hb - .05)))
                        b.box("PARCEL", "carton", (w * .8, dd * .85, h2), (x - w / 2, y, z + .008 + hb + h2 / 2), .003)
                x -= w + float(rng.uniform(.004, .02))
    b.boxes = [((L, d, h - .3), (-L / 2, -d / 2, (h + .3) / 2))]
    return b.done()


def bench(v):
    """A worktop with drawers under it, a vice, a lamp-black mat, tools left on it."""
    b, L, d, z = Fit(v), v.length or 1.2, .46, .90
    ends(b, [-.012, -L + .012], d - .04, FOOT, z - .02)
    b.box("WORK TOP", "wood", (L, d, .040), (-L / 2, -d / 2, z), .006, 2, lod=0)
    b.box("WORK TOP", "alu", (L, .006, .042), (-L / 2, -d - .001, z), .002)
    q, m = 2 if L > 1.0 else 1, 3
    for i in range(q):
        for k in range(m):
            a, hh = (L - .05) / q, (z - .04 - FOOT) / m
            c, zc = -.025 - (i + .5) * a, FOOT + (k + .5) * hh
            b.box("DRAWER", "alu_paint", (a - .010, .016, hh - .010), (c, -d + .045, zc), .004)
            b.box("DRAWER HANDLE", "black", (a * .6, .016, .018), (c, -d + .034, zc + hh * .22), .004)
    b.box("BENCH BOX", "grey", (L - .05, d - .08, z - .04 - FOOT), (-L / 2, -d / 2 + .03, (z - .04 + FOOT) / 2), 0)
    for x in (-.03, -L + .03):
        b.box("RACK FOOT", "alu", (.035, .035, FOOT), (x, -d + .06, FOOT / 2), .002)
    vice(b, (-.28, -d + .12, z + .020))
    b.box("BENCH MAT", "black", (.40, .28, .005), (-L + .30, -d / 2 - .03, z + .0225), .002)
    b.pipe("HAMMER", "wood", [(-L + .18, -.32, z + .036), (-L + .44, -.24, z + .036)], .011, 8, lod=2)
    b.box("HAMMER", "castiron", (.030, .11, .028), (-L + .455, -.236, z + .038), .005, 1, lod=2)
    b.box("TOOL CASE", "bin_red", (.36, .20, .15), (-L + .62 if L > 1.0 else -L + .25, -.125, z + .095), .014, 2)
    b.boxes = [((L, d, .65), (-L / 2, -d / 2, .6))]
    return b.done()


def vice(b, at):
    x, y, z = at
    b.can("VICE", "bin_blue", .055, .030, (x, y + .03, z), 20)
    b.box("VICE", "bin_blue", (.105, .130, .055), (x, y + .025, z + .055), .012, 2)
    b.box("VICE", "bin_blue", (.120, .035, .060), (x, y + .000, z + .105), .008, 2)
    b.box("VICE", "bin_blue", (.120, .032, .060), (x, y - .062, z + .105), .008, 2)
    b.box("VICE", "steel", (.120, .007, .025), (x, y - .021, z + .128), 0)
    b.box("VICE", "steel", (.120, .007, .025), (x, y - .043, z + .128), 0)
    b.box("VICE", "castiron", (.060, .110, .035), (x, y - .030, z + .070), .004)
    b.can("VICE", "steel", .012, .060, (x, y - .125, z + .070), 12, "y")
    b.pipe("VICE", "steel", [(x - .085, y - .112, z + .055), (x + .085, y - .112, z + .085)], .006, 8, lod=2)


def bottles(v):
    """Two gas bottles upright in their holder, strapped."""
    b, r, n = Fit(v), .112, v.pick(28, 12, 6)
    H = 1.36
    for x, mat, top in ((-.155, "gas_grey", "white_panel"), (-.425, "gas_grey", "gas_maroon")):
        y = -.150
        b.turned("GAS BOTTLE", mat, [(r, .965 * H * .86), (r, .03), (r - .012, .008), (0, .008)], (x, y, .02), n, lod=0)
        b.turned("GAS BOTTLE", top, [(.022, H * .955), (.030, H * .945), (.050, H * .925), (.085, H * .885), (r - .006, H * .845), (r, .965 * H * .86)], (x, y, .02), n, lod=0)
        b.can("BOTTLE CAP", "grey", .040, .13, (x, y, H * .95), 18, edge=.014)
        for a in range(0, 4 if b.close else 0):
            b.box("BOTTLE CAP", "dark", (.012, .083, .05), (x, y, H * .95 + .06), 0) if a == 0 else None
        for z in (.45, 1.02):
            b.pipe("BOTTLE STRAP", "black", [(x + (r + .003) * np.cos(t), y + (r + .003) * np.sin(t), z) for t in np.linspace(np.pi + .3, 2 * np.pi - .3, 10)], .008, 6, lod=1)
    b.box("BOTTLE HOLDER", "galv", (.58, .30, .018), (-.29, -.150, .010), .003)
    for z in (.45, 1.02):
        b.box("BOTTLE HOLDER", "galv", (.58, .020, .060), (-.29, -.012, z), .003)
        for x in (-.02, -.29, -.56):
            b.box("BOTTLE HOLDER", "galv", (.010, .12, .050), (x, -.070, z), .002)
    b.box("WARNING SIGN", "mark_yellow", (.12, .002, .12), (-.29, -.024, 1.25), 0, lod=2)
    b.boxes = [((.56, .25, 1.35), (-.29, -.15, .70))]
    return b.done()


def board(v):
    """A board with holes, hand tools on hooks."""
    b, L, z0, z1 = Fit(v), 1.00, .62, 1.52
    b.box("TOOL BOARD", "alu_paint", (L, .014, z1 - z0), (-L / 2, -.010, (z0 + z1) / 2), .003, lod=0)
    for x in np.arange(-.05, -L + .02, -.075) if b.close else ():
        for z in np.arange(z0 + .05, z1, .10):
            b.box("BOARD HOLE", "dark", (.012, .001, .012), (float(x), -.0175, float(z)), 0)
    y = -.040
    for k in range(6):                                               # spanners by size
        x, h = -.10 - .062 * k, .26 - .025 * k
        b.box("SPANNER", "steel", (.014, .006, h), (x, y, 1.40 - h / 2), 0)
        b.can("SPANNER", "steel", .017 - .001 * k, .007, (x, y - .0035, 1.40 - h), 10, "y")
        b.can("SPANNER", "steel", .019 - .001 * k, .007, (x, y - .0035, 1.40), 10, "y")
    for k in range(4):                                               # screwdrivers
        x = -.12 - .06 * k
        b.pipe("SCREWDRIVER", "steel", [(x, y, 1.02), (x, y, .90)], .004, 6)
        b.can("SCREWDRIVER", ("bin_red", "mark_yellow", "bin_blue", "black")[k], .014, .10, (x, y, 1.02), 10, edge=.008)
    b.pipe("HAMMER", "wood", [(-.56, y, 1.30), (-.56, y, 1.02)], .013, 8)
    b.box("HAMMER", "castiron", (.12, .030, .032), (-.56, y, 1.32), .006, 1)
    b.box("SAW", "steel", (.10, .003, .42), (-.72, y + .01, 1.06), 0)                # a hand saw
    b.box("SAW", "bin_red", (.12, .026, .12), (-.72, y + .008, 1.33), .020, 2)
    b.box("SPIRIT LEVEL", "mark_yellow", (.60, .024, .055), (-.55, y, .74), .003, 1)
    b.box("SPIRIT LEVEL", "lens_glass", (.05, .026, .020), (-.55, y, .755), 0, lod=2)
    b.pipe("CABLE COIL", "mark_yellow", [(-.88 + .085 * np.cos(a), y - .01, 1.28 + .11 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 17)[:-1]], .018, 8, closed=True)
    b.boxes = [((L, .06, z1 - z0), (-L / 2, -.03, (z0 + z1) / 2))]
    return b.done()


def reels(v):
    """Three reels of cable on a bar, so it pays out through the door."""
    b, L, d = Fit(v), .90, .44
    for x in (-.015, -L + .015):
        b.box("REEL FRAME", "galv", (.030, .040, 1.22 - FOOT), (x, -d / 2, (1.22 + FOOT) / 2), .003, lod=1)
        b.box("REEL FRAME", "galv", (.030, d - .02, .040), (x, -d / 2, FOOT + .02), .003, lod=1)
        b.box("REEL FRAME", "galv", (.030, .030, FOOT), (x, -d + .025, FOOT / 2), .003, lod=1)
        b.box("REEL FRAME", "galv", (.030, d / 2, .035), (x, -d / 4, 1.20), .003, lod=1)
    rows = ((.985, ("orange_plate", "black", "bin_blue")), (.530, ("grey", "mark_green", "black")))
    for z, cols in rows:
        b.pipe("REEL BAR", "steel", [(-.01, -d / 2, z), (-L + .01, -d / 2, z)], .014, 10)
        for k, c in enumerate(cols):
            x = -.045 - (k + .5) * (L - .09) / 3
            w, R = .115, .200
            n = 26
            for s in (1, -1):
                b.can("REEL", "wood" if z > .5 else "black", R, .012, (x + s * w - .006, -d / 2, z), n, "x", lod=0 if s > 0 else 1)
            fill = {"full": .175, "half": .125, "empty": .075}[v.fill]
            if b.close:                                            # layers of cable: a wavy drum
                m = 7
                p = [(0, w - .006)] + [(fill + .007 * (q % 2), w - .006 - (2 * w - .012) * q / (2 * m)) for q in range(2 * m + 1)] + [(0, -w + .006)]
                b.turned("REEL CABLE", c if v.fill != "empty" else "wood", p, (x, -d / 2, z), n, "x")
            else:
                b.can("REEL CABLE", c if v.fill != "empty" else "wood", fill, 2 * w - .012, (x - w + .006, -d / 2, z), n, "x")
            if v.fill != "empty":
                b.pipe("REEL CABLE", c, [(x, -d / 2 - fill, z), (x + .02, -d / 2 - fill - .010, z - .14), (x + .05, -d / 2 - fill + .02, z - .24)], .007, 6, 3, lod=2)
    b.boxes = [((L, .4, 1.0), (-L / 2, -d / 2, .6))]
    return b.done()


def hooks(v):
    """Harnesses, ropes and helmets of a crew that climbs."""
    b, L = Fit(v), 1.10
    b.box("HOOK RAIL", "alu", (L, .020, .070), (-L / 2, -.012, 1.55), .004, lod=0)
    for k in range(5):
        x = -.12 - .215 * k
        b.pipe("HOOK", "black", [(x, -.02, 1.55), (x, -.085, 1.535), (x, -.10, 1.565)], .007, 6, 2, lod=2)
        if k in (0, 2):                                              # a harness: two loops at the shoulders, belt, two at the legs
            for s in (-1, 1):
                b.pipe("HARNESS", "mark_yellow", [(x, -.075, 1.52), (x + s * .055, -.085, 1.38), (x + s * .075, -.090, 1.20), (x + s * .045, -.095, 1.06), (x, -.09, 1.03)], .012, 6, 3)
                b.pipe("HARNESS", "black", [(x + s * .015, -.09, 1.02), (x + s * .075, -.095, .94), (x + s * .065, -.10, .82), (x + s * .015, -.095, .80), (x + s * .008, -.09, .92)], .013, 6, 3)
            b.box("HARNESS", "bin_red", (.21, .045, .055), (x, -.092, 1.045), .008, 1)
            b.box("HARNESS", "steel", (.030, .012, .045), (x, -.118, 1.20), .003, lod=2)
        elif k in (1, 3):                                            # a rope in a bundle
            for q in range(4 if b.close else 0):
                r = .055 + .010 * q
                b.pipe("ROPE", "plate_white" if k == 1 else "bin_red", [(x + r * np.cos(a), -.075 - .010 * (q % 2), 1.24 + (.26 + .008 * q) * np.sin(a)) for a in np.linspace(0, 2 * np.pi, b.v.pick(15, 9, 6))[:-1]], .0075, 6, closed=True)
            b.can("ROPE", "plate_white" if k == 1 else "bin_red", .050, .09, (x, -.080, 1.30), 14)
        else:
            helmet(b, (x, -.132, 1.50), "plate_white")
    helmet(b, (-.23, -.132, .60), "mark_yellow")
    b.box("HOOK RAIL", "alu", (L, .230, .018), (-L / 2, -.115, .55), .003)
    helmet(b, (-.50, -.132, .60), "plate_white")
    b.box("TOOL BAG", "black", (.34, .20, .22), (-.86, -.115, .67), .030, 3 if b.close else 1)
    b.boxes = [((L, .16, .9), (-L / 2, -.09, 1.1))]
    return b.done()


def helmet(b, at, mat):
    b.turned("HELMET", mat, [(0, .125), (.045, .118), (.085, .092), (.108, .045), (.112, 0), (.128, -.008), (.126, -.014), (.105, -.010)], (at[0], at[1], at[2] - .03), 20)


def _num(n, label, lo, hi, step=.05):
    return Number(n, label, lo, hi, step)


KIND = Field("kind", "What for", (Option("workshop", "Drawers, bins, cases", 4), Option("bins", "Bins for small parts", 2), Option("open", "Open shelves", 2)))
MODULES = (
    Thing("shelves", "Shelves", shelves, weight=5, where="wall", room=lambda v: v.length or 1.0, grow="length", likes=2.4, deep=lambda v: v.depth or .35, high=lambda v: v.height or 1.10, most=3,
          fields=(_num("length", "Length", .50, 4.0), _num("height", "Height", .80, 2.00), _num("depth", "Depth", .25, .50), KIND, FILL),
          mass=lambda v: (.030 + .035 * SHARE[v.fill]) * (v.length or 1.0) * (v.height or 1.10)),
    Thing("parcel_shelves", "Shelves for parcels", parcels, weight=2, where="wall", room=lambda v: v.length or 1.0, grow="length", likes=3.4, deep=lambda v: .44, high=lambda v: v.height or 1.60, most=2,
          fields=(_num("length", "Length", .80, 4.2), _num("height", "Height", 1.20, 1.90), FILL), mass=lambda v: (.020 + .060 * SHARE[v.fill]) * (v.length or 1.0)),
    Thing("bench", "Work bench with vice", bench, weight=2, where="wall", room=lambda v: v.length or 1.2, grow="length", likes=1.4, deep=lambda v: .47, high=lambda v: 1.08, mass=.045, most=1, fields=(_num("length", "Length", .80, 2.4, .1),)),
    Thing("bottles", "Gas bottles in their holder", bottles, weight=1, where="wall", room=lambda v: .58, deep=lambda v: .31, high=lambda v: 1.46, mass=.13, most=2, over=False),
    Thing("tool_board", "Board with hand tools", board, weight=1.5, where="wall", room=lambda v: 1.00, deep=lambda v: .10, high=lambda v: 1.53, mass=.014, most=2),
    Thing("reels", "Cable reels on bars", reels, weight=1, where="wall", room=lambda v: .90, deep=lambda v: .45, high=lambda v: 1.23, mass=lambda v: .02 + .12 * SHARE[v.fill], most=2, fields=(FILL,)),
    Thing("hooks", "Harnesses, ropes and helmets", hooks, weight=.8, where="wall", room=lambda v: 1.10, deep=lambda v: .25, high=lambda v: 1.63, mass=.030, most=2),
)
