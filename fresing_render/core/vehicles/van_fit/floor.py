"""On a van's load floor (task 0887f): pallets, cages, sacks, crates, machines. x = 0 the front end (they reach back), y = 0 the middle, z = 0 the floor."""
from __future__ import annotations

import numpy as np

from ..van_frame import Field, Option, Thing
from ._fit import FILL, Fit, laid, seed
from .walls import SHARE


def euro(b, L=1.20, W=.80):
    """A wooden pallet, 1.20 x 0.80 x 0.144 m."""
    for y in (-W / 2 + .05, 0, W / 2 - .05):
        b.box("PALLET", "wood", (L, .10, .022), (-L / 2, y, .011), 0)
        for x in (-.07, -L / 2, -L + .07):
            b.box("PALLET", "wood", (.145, .10, .078), (x, y, .061), 0)
    for x in (-.07, -L / 2, -L + .07):
        b.box("PALLET", "wood", (.145, W, .022), (x, 0, .111), 0)
    n = 5 if b.close else 1
    for k in range(n):
        b.box("PALLET", "wood", (L, (.145 if k % 2 == 0 else .10) if n > 1 else W, .022), (-L / 2, (k - (n - 1) / 2) * (W - .13) / max(1, n - 1), .133), 0, lod=0)


def carton(b, x, y, z, lx, ly, lz, lod=1, label=True):
    b.box("CARTONS", "carton", (lx - .004, ly - .004, lz - .003), (x, y, z + lz / 2), .003, lod=lod)
    b.box("CARTON TAPE", "tape", (lx - .003, .048, .001), (x, y, z + lz - .0008), 0, lod=2)
    if label:
        b.box("CARTON LABEL", "plate_white", (.002, .10, .07), (x - lx / 2 + .001, y - ly * .2, z + lz * .55), 0, lod=2)


def pallet(v):
    b, share = Fit(v), SHARE[v.fill]
    euro(b)
    top = .144
    if v.kind == "cartons":
        n = round(4 * share)
        for k in range(n):
            nx, ny, h = 3, 2, .20
            for i in range(nx if v.near else 0):
                for j in range(ny):
                    carton(b, -.02 - (i + .5) * 1.16 / nx, (j - .5) * .38, top + k * h, 1.16 / nx, .38, h, label=(i == nx - 1))
        if n and not v.near:
            b.box("CARTONS", "carton", (1.16, .76, .20 * n), (-.60, 0, top + .10 * n), 0, lod=0)
        if n and b.close:
            for x in (-.35, -.85):
                b.box("PALLET STRAP", "black", (.014, .768, .002), (x, 0, top + .20 * n + .001), 0)
                for s in (1, -1):
                    b.box("PALLET STRAP", "black", (.014, .002, .20 * n), (x, s * .3825, top + .10 * n), 0)
    elif v.kind == "sacks":
        n = round(6 * share)
        for k in range(n):
            for i in range(3 if v.near else 1):
                w = 1.12 / (3 if v.near else 1)
                b.box("SACK", "sack" if k % 3 else "plate_white", (w - .015, .74, .105), (-.04 - (i + .5) * w, .01 * (k % 2), top + .052 + .100 * k), .040, 3, lod=0)
                b.box("SACK PRINT", "bin_red", (.16, .0015, .040), (-.04 - (i + .5) * w, -.361 + .01 * (k % 2), top + .052 + .1 * k), 0, lod=2)
    else:                                                          # wrapped blocks of stone
        n = round(4 * share)
        for k in range(n):
            for i in range(4 if b.close else 2 if v.near else 1):
                q = 4 if b.close else 2 if v.near else 1
                for j in range(3 if b.close else 1):
                    m = 3 if b.close else 1
                    b.box("BLOCKS", "headliner" if (i + j + k) % 3 else "grey", (1.12 / q - .006, .72 / m - .006, .176), (-.04 - (i + .5) * 1.12 / q, (j - (m - 1) / 2) * .72 / m, top + .09 + .18 * k), .006, lod=0)
    b.boxes = [((1.2, .8, .144 + .8 * share), (-.6, 0, (.144 + .8 * share) / 2))]
    return b.done()


def cage(v):
    """A roll cage: two sides of wire on a base with four castors."""
    b, share, rng = Fit(v), SHARE[v.fill], seed("cage", v.fill)
    L, W, H = .80, .70, 1.62
    b.box("ROLL CAGE", "galv", (L, W, .030), (-L / 2, 0, .165), .004, lod=0)
    for x in (-.09, -L + .09):
        for y in (-.27, .27):
            b.can("CASTOR", "black", .052, .030, (x, y - .015, .054), 16, "y")
            b.box("CASTOR", "galv", (.050, .046, .090), (x, y, .110), .003)
    for y in (-W / 2 + .012, W / 2 - .012):
        for x in (-.015, -L + .015):
            b.pipe("ROLL CAGE", "galv", [(x, y, .16), (x, y, H)], .012, 10, lod=0)
        b.pipe("ROLL CAGE", "galv", [(-.015, y, H), (-L + .015, y, H)], .012, 10, lod=0)
        for z in np.linspace(.36, H - .16, 6 if b.close else 3):
            b.pipe("ROLL CAGE", "galv", [(-.015, y, float(z)), (-L + .015, y, float(z))], .0045, 5)
        for x in np.linspace(-.12, -L + .12, 7 if b.close else 3):
            b.pipe("ROLL CAGE", "galv", [(float(x), y, .17), (float(x), y, H)], .0045, 5)
    z = .182
    while z < .182 + (H - .30) * share:
        hh = float(rng.uniform(.18, .30))
        x = -.03
        while x > -L + .16:
            w = min(float(rng.uniform(.22, .40)), x + L - .03)
            for y0, y1 in ((-.32, -.32 + (q := float(rng.uniform(.26, .38)))), (-.32 + q, .31)):
                h = hh * float(rng.uniform(.85, 1.0))
                carton(b, x - w / 2, (y0 + y1) / 2, z, w - .006, y1 - y0 - .006, h)
            x -= w
        z += hh
    if share and not v.near:
        b.box("CARTONS", "carton", (L - .06, W - .08, (H - .30) * share), (-L / 2, 0, .18 + (H - .30) * share / 2), 0, lod=0)
    b.boxes = [((L, W, H - .15), (-L / 2, 0, H / 2))]
    return b.done()


def blob(b, name, mat, r, h, at, k=0):
    """A full sack: round, leaning, tied at the top."""
    x, y, z = at
    n = b.v.pick(18, 9, 5)
    from ..kit import revolve
    p = revolve(name, mat, [(0, h), (.028, h - .004), (.034, h - .050), (.030, h - .075), (r * .55, h * .80), (r * .90, h * .60), (r, h * .34), (r * .93, h * .10), (r * .78, .01), (0, 0)], n, "z", 60)
    a, V = np.arctan2(p.V[:, 1], p.V[:, 0]), p.V.copy()
    V[:, :2] *= (1 + .055 * np.sin(3 * a + k) + .035 * np.sin(5 * a + 2.1 * k))[:, None]
    V[:, 0] += .10 * np.sin(1.7 * k) * V[:, 2]
    V[:, 1] += .10 * np.cos(2.3 * k) * V[:, 2]
    b.add(laid(p, V, 60).moved(t=(x, y, z)))


def sacks(v):
    """Post sacks in a heap."""
    b = Fit(v)
    at = [(-.255, -.23, 0), (-.255, .22, 0), (-.69, -.22, 0), (-.69, .22, 0), (-.46, 0, .36)]
    for k, p in enumerate(at if v.near else at[:2]):
        blob(b, "POST SACK", "sack" if k % 3 else "bin_blue", .215, .62, p, k)
        b.box("SACK LABEL", "plate_white", (.002, .07, .05), (p[0] - .218, p[1], p[2] + .27), 0, lod=2)
    b.boxes = [((.9, .9, .6), (-.46, 0, .3))]
    return b.done()


def crates(v):
    """Folding crates for food, stacked four high: vegetables, bread, fish on ice."""
    b, share, rng = Fit(v), SHARE[v.fill], seed("crates", v.fill)
    n = max(1, round(5 * (share or .2)))
    for j, y in enumerate((-.205, .205)):
        for k in range(n if j == 0 else max(1, n - 1)):
            crate(b, rng, (-.30, y, .245 * k), "bin_green" if (j + k) % 3 else "bin_blue", bool(share), k >= (n if j == 0 else max(1, n - 1)) - 1)
    b.boxes = [((.6, .8, .245 * n), (-.3, 0, .122 * n))]
    return b.done()


def crate(b, rng, at, mat, full, top):
    x, y, z = at
    L, W, H = .60, .40, .235
    b.box("CRATE", mat, (L - .01, W - .01, .012), (x, y, z + .008), 0)
    for s in (1, -1):
        if b.close:                                                # slats round
            for q, h in ((.030, .040), (.095, .032), (.155, .032), (H - .020, .036)):
                b.box("CRATE", mat, (L, .010, h), (x, y + s * (W / 2 - .005), z + q), 0)
                b.box("CRATE", mat, (.010, W, h), (x + s * (L / 2 - .005), y, z + q), 0)
            for d in (-.20, 0, .20):
                b.box("CRATE", mat, (.030, .012, H), (x + d, y + s * (W / 2 - .006), z + H / 2), 0)
            for d in (-.12, .12):
                b.box("CRATE", mat, (.012, .030, H), (x + s * (L / 2 - .006), y + d, z + H / 2), 0)
            for t in (1, -1):
                b.box("CRATE", mat, (.03, .03, H), (x + s * (L / 2 - .015), y + t * (W / 2 - .015), z + H / 2), 0)
        else:
            b.box("CRATE", mat, (L, .010, H), (x, y + s * (W / 2 - .005), z + H / 2), 0)
            b.box("CRATE", mat, (.010, W, H), (x + s * (L / 2 - .005), y, z + H / 2), 0)
    if not b.near:
        b.box("CRATE", mat, (L, W, H), (x, y, z + H / 2), 0, lod=0)
    if full and b.near:
        food = ("bin_red", "mark_green", "orange_plate", "tape")[rng.integers(0, 4)]
        if top and b.close:
            for i in range(6):
                for j in range(4):
                    r = .043
                    b.turned("FOOD", food, [(0, r), (.6 * r, .8 * r), (r, .1 * r), (.8 * r, -.6 * r)], (x - .235 + .094 * i, y - .14 + .094 * j, z + .175 + .012 * float(rng.random())), 8)
        b.box("FOOD", food if not (top and b.close) else "dark", (L - .03, W - .03, .15), (x, y, z + .09), 0)


def cases(v):
    """Tool cases that click on to each other, on a trolley."""
    b, share = Fit(v), SHARE[v.fill]
    n = max(1, round(4 * (share or .25)))
    b.box("CASE TROLLEY", "black", (.62, .44, .050), (-.32, 0, .110), .012, 2, lod=0)
    for x in (-.08, -.56):
        for s in (1, -1):
            b.can("CASTOR", "grey", .042, .028, (x, s * .17 - .014, .044), 14, "y")
    z = .137
    for k, (h, mat) in enumerate((((.30, "black"), (.21, "bin_blue"), (.21, "black"), (.155, "bin_blue")))[:n]):
        c = (-.32, 0, z + h / 2)
        b.box("TOOL CASE", mat, (.56, .40, h - .012), c, .022, 3, lod=0)
        b.box("TOOL CASE", "grey", (.565, .405, .016), (c[0], 0, z + h * .62), .006, lod=1)
        for x in (-.18, -.46):
            b.box("CASE LATCH", "mark_yellow", (.055, .014, .060), (x, -.203, z + h * .62), .004)
        b.box("CASE HANDLE", "black", (.18, .024, .030), (-.32, -.208, z + h * .34), .008, 2)
        for q in range(4 if b.close else 0):
            b.box("TOOL CASE", mat, (.030, .41, h * .32), (-.08 - .16 * q, 0, z + h * .24), .004)
        z += h
    b.boxes = [((.6, .42, z), (-.32, 0, z / 2))]
    return b.done()


def drum(v):
    """A wooden cable drum of 1.0 m on its rims, wedged."""
    b, R, w = Fit(v), .50, .30
    fill = {"full": .43, "half": .33, "empty": .25}[v.fill]
    c = (-R - .02, 0, R)
    n = 40
    for s in (1, -1):
        b.can("CABLE DRUM", "wood", R, .040, (c[0], s * w - .020, c[2]), n, "y", lod=0)
        b.can("CABLE DRUM", "steel", .060, .008, (c[0], s * (w + .024) - .004, c[2]), 18, "y")
        if b.close:
            for q in np.linspace(-R + .10, R - .10, 7):                # the boards of its rims
                h = 2 * np.sqrt(R * R - q * q) - .02
                b.box("CABLE DRUM", "dark", (.004, .001, h), (c[0] + float(q), s * (w + .0205), c[2]), 0)
            for a in np.linspace(0, 2 * np.pi, 7)[:-1]:
                b.can("BOLT", "steel", .013, .008, (c[0] + .20 * np.cos(a), s * (w + .024) - .004, c[2] + .20 * np.sin(a)), 8, "y")
    m = 13 if b.close else 0
    if m and v.fill != "empty":
        p = [(0, w - .02)] + [(fill + .009 * (q % 2), w - .02 - (2 * w - .04) * q / (2 * m)) for q in range(2 * m + 1)] + [(0, -w + .02)]
        b.turned("DRUM CABLE", "black", p, c, n, "y")
    else:
        b.can("DRUM CABLE", "black" if v.fill != "empty" else "wood", fill, 2 * w - .04, (c[0], -w + .02, c[2]), n, "y", lod=0)
    for x, s in ((c[0] + .30, 1), (c[0] - .30, -1)):
        for y in (-w, w):
            from ..kit import SIDE, plate
            if v.near:
                b.add(plate("WEDGE", "wood", [(x - s * .05, 0), (x + s * .16, 0), (x + s * .16, .11)], SIDE, y - .05, y + .05))
    b.boxes = [((1.0, .64, 1.0), c)]
    return b.done()


def welder(v):
    """A welding machine on its trolley, cables rolled up, a mask on it."""
    b = Fit(v)
    b.box("WELDER", "bin_red", (.62, .30, .44), (-.38, 0, .42), .020, 2, lod=0)
    b.box("WELDER", "black", (.030, .28, .40), (-.700, 0, .42), .010, 1)
    b.box("WELDER", "grey", (.006, .20, .13), (-.717, 0, .52), .004, 1)
    for y, m in ((-.06, "black"), (.0, "bin_red"), (.06, "black")):
        b.can("WELDER KNOB", m, .018, .016, (-.735, y, .52), 14, "x")
    for y in (-.08, .08):
        b.can("WELDER SOCKET", "black", .026, .024, (-.738, y, .30), 14, "x")
    b.box("WELDER TROLLEY", "black", (.80, .34, .025), (-.42, 0, .185), .004)
    for x in (-.10, -.70):
        for s in (1, -1):
            b.can("WELDER WHEEL", "black", .085 if x > -.2 else .05, .035, (x, s * .19 - .0175, .087 if x > -.2 else .052), 18, "y")
    b.pipe("WELDER HANDLE", "steel", [(-.10, .13, .63), (-.06, .13, .78), (-.03, .13, .84), (-.03, -.13, .84), (-.06, -.13, .78), (-.10, -.13, .63)], .012, 10, 2)
    for k, (m, y) in enumerate((("black", -.175), ("bin_red", .175))):
        for q in range(3 if b.close else 1):
            b.pipe("WELDER CABLE", m, [(-.36 + (.105 + .016 * q) * np.cos(a), y + (.014 * q) * (1 if y > 0 else -1), .44 + (.125 + .012 * q) * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 17)[:-1]], .013, 8, closed=True)
    b.turned("WELDING MASK", "black", [(0, .16), (.05, .155), (.09, .13), (.115, .08), (.125, .0)], (-.42, 0, .64), 18)
    b.box("WELDING MASK", "glass", (.006, .10, .05), (-.535, 0, .715), 0, lod=2)
    b.boxes = [((.75, .34, .6), (-.4, 0, .4))]
    return b.done()


def paint(v):
    """Buckets of paint, rollers, a folding stand under a sheet."""
    b = Fit(v)
    cols = ("plate_white", "plate_white", "bin_blue", "mark_yellow", "plate_white", "bin_red")
    k = 0
    for z in (0, .335):
        for x, y in ((-.18, -.18), (-.18, .18), (-.54, -.18), (-.54, .18)) if z == 0 else ((-.18, -.18), (-.54, .18)):
            b.turned("PAINT BUCKET", "plate_white", [(0, .325), (.150, .325), (.155, .320), (.155, .305), (.150, .300), (.130, .005), (0, .0)] if v.near else [(0, .33), (.15, .33), (.13, 0)], (x, y, z), 24, lod=0 if z == 0 else 1)
            b.can("PAINT LID", cols[k % 6], .148, .010, (x, y, z + .322), 24)
            b.turned("PAINT LABEL", cols[(k + 2) % 6], [(.1455, .22), (.1385, .09)], (x, y, z), 24, lod=2)
            b.pipe("BUCKET HANDLE", "steel", [(x, y - .155, z + .29), (x - .10, y - .125, z + .24), (x - .155, y, z + .20), (x - .10, y + .125, z + .24), (x, y + .155, z + .29)], .003, 5, 3, lod=2)
            k += 1
    b.pipe("PAINT ROLLER", "plate_white", [(-.10, .08, .37), (-.30, .10, .37)], .030, 14)
    b.pipe("PAINT ROLLER", "steel", [(-.31, .10, .37), (-.35, .10, .37), (-.36, .16, .38), (-.24, .30, .39)], .004, 5, 2, lod=2)
    b.pipe("PAINT ROLLER", "bin_red", [(-.24, .30, .39), (-.14, .36, .40)], .013, 10)
    b.boxes = [((.72, .72, .4), (-.36, 0, .2))]
    return b.done()


def mower(v):
    """A lawn mower with a grass bag, its bar folded, and a fuel can."""
    b = Fit(v)
    b.box("MOWER", "bin_green", (.52, .46, .13), (-.40, 0, .175), .045, 3, lod=0)
    b.box("MOWER", "black", (.50, .48, .030), (-.40, 0, .115), .010, 1)
    b.turned("MOWER ENGINE", "black", [(0, .205), (.07, .200), (.105, .180), (.115, .13), (.115, 0)], (-.38, 0, .235), 22)
    b.turned("MOWER ENGINE", "bin_red", [(0, .222), (.045, .220), (.055, .205), (.055, .18)], (-.38, 0, .235), 18)
    for x, r in ((-.16, .090), (-.64, .105)):
        for s in (1, -1):
            b.can("MOWER WHEEL", "black", r, .045, (x, s * .255 - .0225, r), 22, "y")
            b.can("MOWER WHEEL", "mark_yellow", r * .55, .006, (x, s * .280 - .003, r), 16, "y")
    b.box("GRASS BAG", "black", (.36, .40, .28), (-.86, 0, .28), .05, 3, lod=0)
    P = [(-.62, .22, .24), (-.56, .23, .52), (-.30, .23, .60), (-.12, .20, .63), (-.10, 0, .635), (-.12, -.20, .63), (-.30, -.23, .60), (-.56, -.23, .52), (-.62, -.22, .24)]
    b.pipe("MOWER BAR", "black", P, .012, 10, 3)
    b.boxes = [((.95, .48, .4), (-.52, 0, .25))]
    return b.done()


def tank(v):
    """A water tank in its frame, a pressure washer with its lance, a hose reel."""
    b = Fit(v)
    b.box("WATER TANK", "plate_white", (.78, .86, .66), (-.42, 0, .37), .070, 4, lod=0)
    for x in (-.20, -.64):
        b.box("WATER TANK", "galv", (.045, .885, .010), (x, 0, .705), .002)
        for s in (1, -1):
            b.box("WATER TANK", "galv", (.045, .010, .70), (x, s * .438, .355), .002)
    b.can("TANK LID", "bin_blue", .085, .030, (-.42, 0, .700), 24)
    b.box("TANK FRAME", "galv", (.86, .92, .035), (-.43, 0, .020), .004)
    b.box("WASHER", "mark_yellow", (.34, .34, .40), (-1.06, -.24, .27), .040, 3)
    b.box("WASHER", "black", (.36, .36, .080), (-1.06, -.24, .075), .012, 1)
    b.can("WASHER WHEEL", "black", .070, .04, (-1.17, -.44, .072), 18, "y")
    for s in (1, -1):
        b.can("HOSE REEL", "bin_red", .185, .010, (-1.06, .235 + s * .115 - .005, .36), 30, "y")
    for k, r in enumerate((.10, .13, .155)):
        for q in range(6 if b.close else 2):
            y = .235 + (q - (5 if b.close else 1) / 2) * (.034 if b.close else .10)
            b.pipe("HOSE", "black" if k else "grey", [(-1.06 + r * np.cos(a), y, .36 + r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], .014, 6, closed=True, lod=2 if k == 0 else 1)
    b.box("HOSE REEL", "galv", (.05, .27, .20), (-1.06, .235, .10), .004)
    b.pipe("WASHER LANCE", "steel", [(-1.02, -.05, .80), (-.30, -.05, .74)], .007, 8)
    b.pipe("WASHER LANCE", "black", [(-1.02, -.05, .80), (-1.12, -.05, .77), (-1.15, -.05, .70)], .015, 8, 2)
    b.boxes = [((.8, .88, .68), (-.42, 0, .37)), ((.34, .7, .45), (-1.06, 0, .27))]
    return b.done()


def cones(v):
    """Traffic cones in stacks, signs on edge, a roll of barrier tape."""
    b = Fit(v)
    from ..kit import revolve
    for k, (x, y) in enumerate(((-.20, -.21), (-.20, .21))):
        for q in range(5 if v.near else 1):
            z = .072 * q
            b.box("CONE FOOT", "black", (.36, .36, .028), (x, y, z + .014), .008, 1, lod=0 if q == 0 else 1)
        b.turned("CONE", "orange_plate", [(.027, .75), (.045, .60), (.052, .545)], (x, y, z + .02), 22, lod=0)
        b.turned("CONE", "plate_white", [(.0525, .545), (.075, .40)], (x, y, z + .02), 22, lod=1)
        b.turned("CONE", "orange_plate", [(.074, .40), (.088, .31)], (x, y, z + .02), 22, lod=1)
        b.turned("CONE", "plate_white", [(.0885, .31), (.103, .215)], (x, y, z + .02), 22, lod=1)
        b.turned("CONE", "orange_plate", [(.102, .215), (.132, .02)], (x, y, z + .02), 22, lod=0)
    # signs in a stand, seen from the rear doors
    b.box("SIGN STAND", "galv", (.36, .70, .030), (-.60, 0, .015), .003)
    for k, x in enumerate((-.50, -.58, -.66)):
        if k == 1 and v.near:
            b.add(revolve("ROAD SIGN", "plate_white", [(0, -.002), (.30, -.002), (.30, .002), (0, .002)][::-1], v.pick(36, 14, 6), "x").moved(t=(x, .0, .40)))
        elif v.near:
            from ..kit import FRONT, plate, rounded
            T = lambda r: rounded([(-r, -.577 * r), (r, -.577 * r), (0, 1.155 * r)], .05, 5 if b.close else 2)      # noqa: E731
            b.add(plate("ROAD SIGN", "mark_red", T(.40), FRONT, x - .002, x + .002).moved(t=(0, 0, .30)))
            b.add(plate("ROAD SIGN", "plate_white", T(.29), FRONT, x - .0035, x - .002).moved(t=(0, 0, .30)))
            if k == 2 and b.close:
                b.box("ROAD SIGN", "black", (.002, .045, .16), (x - .0045, 0, .34), 0)
                b.box("ROAD SIGN", "black", (.002, .045, .045), (x - .0045, 0, .215), 0)
    b.boxes = [((.4, .8, .8), (-.2, 0, .4)), ((.2, .7, .7), (-.6, 0, .35))]
    return b.done()


def generator(v):
    """A generator in its tube frame."""
    b, L, W, H = Fit(v), .76, .54, .60
    for s in (1, -1):
        y = s * (W / 2 - .015)
        P = [(-.03, y, .06), (-.03, y, H - .06), (-.08, y, H), (-L + .08, y, H), (-L + .03, y, H - .06), (-L + .03, y, .06)]
        b.pipe("GENERATOR FRAME", "black", P, .015, 12, 2, lod=0)
        b.pipe("GENERATOR FRAME", "black", [(-.03, y, .08), (-L + .03, y, .08)], .015, 10)
    for x in (-.08, -L + .08):
        b.pipe("GENERATOR FRAME", "black", [(x, W / 2 - .015, H), (x, -W / 2 + .015, H)], .015, 10)
    b.box("GENERATOR TANK", "bin_red", (L - .16, W - .12, .13), (-L / 2, 0, H - .095), .035, 3, lod=0)
    b.can("GENERATOR TANK", "black", .035, .022, (-L / 2, 0, H - .032), 18)
    b.box("GENERATOR ENGINE", "castiron", (.30, .34, .32), (-.24, 0, .25), .020, 2)
    for k in range(7 if b.close else 0):
        b.box("GENERATOR ENGINE", "alu", (.16, .36, .006), (-.24, 0, .30 + .017 * k), 0)
    b.can("GENERATOR", "grey", .125, .30, (-.69, 0, .225), 24, "x")
    b.box("GENERATOR PANEL", "black", (.32, .030, .24), (-.52, -W / 2 + .035, .27), .006, 1)
    for x in (-.44, -.53, -.62):
        b.can("GENERATOR SOCKET", "bin_blue", .030, .014, (x, -W / 2 + .010, .225), 16, "y")
    b.box("GENERATOR PANEL", "mark_yellow", (.10, .004, .05), (-.52, -W / 2 + .019, .335), 0, lod=2)
    b.boxes = [((L, W, H - .05), (-L / 2, 0, H / 2))]
    return b.done()


PALLET = Field("kind", "On it", (Option("cartons", "Cartons", 4), Option("sacks", "Sacks", 2), Option("blocks", "Stones", 1)))
MODULES = (
    Thing("pallet", "Pallet", pallet, weight=3, where="floor", room=lambda v: 1.20, wide=lambda v: .80, high=lambda v: .95, most=4, fields=(PALLET, FILL),
          mass=lambda v: .025 + {"cartons": .12, "sacks": .45, "blocks": .60}[v.kind] * SHARE[v.fill]),
    Thing("roll_cage", "Roll cage", cage, weight=2, where="floor", room=lambda v: .80, wide=lambda v: .72, high=lambda v: 1.64, most=6, fields=(FILL,), mass=lambda v: .035 + .10 * SHARE[v.fill]),
    Thing("sacks", "Post sacks", sacks, weight=1, where="floor", room=lambda v: .96, wide=lambda v: .96, high=lambda v: 1.00, most=3, mass=.06),
    Thing("crates", "Crates with food", crates, weight=1.5, where="floor", room=lambda v: .60, wide=lambda v: .82, high=lambda v: 1.25, most=6, fields=(FILL,), mass=lambda v: .010 + .09 * SHARE[v.fill]),
    Thing("cases", "Tool cases", cases, weight=2, where="floor", room=lambda v: .64, wide=lambda v: .46, high=lambda v: 1.02, most=4, fields=(FILL,), mass=lambda v: .010 + .05 * SHARE[v.fill]),
    Thing("cable_drum", "Cable drum", drum, weight=1, where="floor", room=lambda v: 1.04, wide=lambda v: .70, high=lambda v: 1.00, most=3, fields=(FILL,), mass=lambda v: .04 + .25 * SHARE[v.fill]),
    Thing("welder", "Welding machine", welder, weight=1, where="floor", room=lambda v: .84, wide=lambda v: .50, high=lambda v: .86, mass=.07, most=1),
    Thing("paint", "Buckets of paint", paint, weight=1, where="floor", room=lambda v: .72, wide=lambda v: .72, high=lambda v: .68, mass=.09, most=3),
    Thing("mower", "Lawn mower", mower, weight=1, where="floor", room=lambda v: 1.06, wide=lambda v: .58, high=lambda v: .66, mass=.035, most=2),
    Thing("water_tank", "Water tank and pressure washer", tank, weight=1, where="floor", room=lambda v: 1.27, wide=lambda v: .94, high=lambda v: .84, mass=.32, most=1),
    Thing("cones", "Traffic cones and road signs", cones, weight=1, where="floor", room=lambda v: .80, wide=lambda v: .82, high=lambda v: 1.08, mass=.06, most=2),
    Thing("generator", "Generator", generator, weight=1, where="floor", room=lambda v: .76, wide=lambda v: .55, high=lambda v: .62, mass=.075, most=2),
)
