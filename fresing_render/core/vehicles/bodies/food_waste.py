"""The small truck for food waste and street bins (0894e): a narrow tub that tips up over its rear end into a big refuse truck, a comb at the rear that lifts bins in; open with a
sheet, or closed with a lid and a hopper. Sizes: ``tasks/0894/REF-special.md``. Places: ``(d, y, z)``."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._special import SUB, loft
from ._vessel import within, zones
from ._works import math, noise, np, rect, rounded, turn
from .refuse import bin_small

W, FL, TIP = 1.0, SUB + .10, 82.0                                                       # half its width, its floor's lowest line
GEARED = {"rear": ("lamps", "underrun")}


def shape(v):
    g = SimpleNamespace(L=v.length, d0=.06, shut=v.style == "closed", tip=v.pose == "tipped", lift=v.pose == "lift")
    g.rim = FL + (1.42 if g.shut else 1.26)                                             # the tub's upper edge
    g.lip = FL + .92                                                                    # the edge at the rear the bins empty over
    g.c = g.L - .20                                                                     # where the rear wall begins to lean out
    g.pivot = (g.L - .10, 0.0, SUB + .22)
    g.A = (g.L - .16, 0.0, g.lip + .16)                                                 # the lifter's shaft
    n = max(2, round((g.c - g.d0) / .75))
    g.hoops = [g.d0 + .06 + (g.c - g.d0 - .12) * k / n for k in range(n + 1)]
    return g


def line(rim, w=W, n=9, floor=FL, low=.34):
    """The tub across: a round belly, upright flanks. (y, z) from the left rim to the right one."""
    a = np.linspace(0, math.pi, 2 * n + 1)
    y, z = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .55 * w, floor + low - low * np.abs(np.sin(a)) ** .62
    return np.array([(w, rim), *zip(y, z), (-w, rim)])


def tub(b, v, g):
    n = b.v.pick(11, 5, 2)
    a, c, lean = g.d0, g.c, .34
    rows = [(a, 1.0), (c, 1.0)]
    G = np.array([[(-d, y, z) for y, z in line(g.rim, W * k, n)] for d, k in rows])
    b.bent_plate("TUB", G, .010, "body", away=(-(a + c) / 2, 0, FL + .8), angle=38)
    o = [tuple(p) for p in line(g.rim, W - .004, n)]
    b.sheet("TUB FRONT", "body", o, "front", a - .002, a + .006)
    # the rear wall leans out to a lip; its cheeks go up to the rim
    y1 = W - .006
    top = [(c, FL + .02), (c + lean, g.lip), (c + lean + .06, g.lip + .015)]
    low = line(g.rim, W, n)[1:-1]
    P = np.array([[(-(c + lean * np.clip((z - FL) / (g.lip - FL), 0, 1) * t), y * (1 if t < 1 else .995), z + (g.lip - z) * t) for y, z in low] for t in np.linspace(0, 1, 5)])
    b.bent_plate("TUB REAR", P, .010, "body", away=(-c + .5, 0, FL + .8), angle=60)
    b.beam("TUB LIP", "body", (c + lean, -y1, g.lip), (c + lean, y1, g.lip), .07, .07, .016)
    b.sheet("TUB CHEEK", "body", [(c - .01, FL + .32), (c + .06, FL + .33), top[1], (c + lean, g.lip + .10), (c + .10, g.rim), (c - .01, g.rim)], "side", W - .010, W, both=True)
    b.beam("TUB RIM", "body", (a - .02, W + .005, g.rim), (c + .10, W + .005, g.rim), .065, .07, .016, both=True)
    b.beam("TUB RIM", "body", (a, -W, g.rim), (a, W, g.rim), .065, .07, .016)
    b.beam("CHEEK RIM", "body", (c + .10, W + .002, g.rim), (c + lean, W + .002, g.lip + .10), .055, .055, .012, both=True)
    for d in g.hoops if b.near else ():
        q = line(g.rim - .03, W + .002, n)
        e = line(g.rim - .03, W + .046, n, FL - .036, .36)
        b.sheet("TUB HOOP", "body", [tuple(p) for p in q] + [tuple(p) for p in e[::-1]], "front", d - .025, d + .025, .003)
    b.beam("TUB RUNNER", "body", (a + .02, .40, FL - .045), (g.pivot[0] + .04, .40, FL - .045), .09, .11, .008, both=True)
    b.box("TUB BEAM", "body", (g.pivot[0] - .05, g.pivot[0] + .05), (-.72, .72), (FL - .10, FL + .02), .010)
    b.sheet("FRONT GUARD", "body", [(-W + .05, g.rim), (W - .05, g.rim), (W - .20, g.rim + .20), (-W + .20, g.rim + .20)], "front", a - .004, a + .004) if not g.shut else None


def top_(b, v, g):
    a, c = g.d0, g.c
    if g.shut:                                                                              # a lid in one piece, its hopper stays open at the rear
        e = c - .52
        k = b.v.pick(17, 7, 3)
        t = np.linspace(-1, 1, k)
        with b.move("roof_lid", (a, 0, g.rim + .04), "y", -70.0, 0.0):
            G = np.array([[(-d, y * (W + .03), g.rim + .040 + .17 * (1 - abs(y) ** 3.2)) for y in t] for d in (a - .02, e)])
            b.bent_plate("ROOF LID", G, .005, "body", away=(-(a + e) / 2, 0, FL), angle=40)
            o = [(y * (W + .026), g.rim + .039 + .17 * (1 - abs(y) ** 3.2)) for y in t]
            for d in (a - .018, e - .006):
                b.sheet("LID END", "body", o, "front", d, d + .005)
            for d in np.linspace(a + .25, e - .25, 3) if b.near else ():
                H = np.array([[(-(d + q), y * (W + .02), g.rim + .052 + .17 * (1 - abs(y) ** 3.2)) for y in t] for q in (-.03, .03)])
                b.bent_plate("LID RIB", H, .010, "body", away=(-d, 0, FL), angle=40)
        return
    z = g.rim + .05
    if v.cover == "sheet" and not (g.lift or g.tip):
        n, k = b.v.pick(46, 16, 3), b.v.pick(17, 9, 3)
        x, t = np.linspace(a - .02, c + .08, n), np.linspace(-1, 1, k)
        bows = np.linspace(a, c + .06, 4)
        dip = np.min([np.abs(x - q) for q in bows], axis=0) / ((bows[1] - bows[0]) / 2)
        P = np.array([[(-d, y * (W + .045), z + .12 * (1 - abs(y) ** 2.4) - .035 * math.sin(min(1, s) * math.pi / 2) * (1 - abs(y) ** 4) - (.13 if abs(y) > .97 else 0)) for y in t] for d, s in zip(x, dip)])
        b.bent_plate("COVER SHEET", P, .003, "tarp", away=(-(a + c) / 2, 0, FL), angle=55)
        for d in np.arange(a + .25, c, .55) if b.near else ():
            b.box("COVER STRAP", "black", (d - .018, d + .018), (W + .048, W + .052), (g.rim - .22, g.rim - .06), 0, both=True)
            b.box("STRAP HOOK", "steel", (d - .02, d + .02), (W + .012, W + .05), (g.rim - .25, g.rim - .22), .002, both=True)
    elif v.cover == "sheet":                                                                # rolled up behind the guard
        b.pipe("COVER ROLL", "tarp", [(a + .14, -W + .02, z + .04), (a + .14, W - .02, z + .04)], .085, 14)


def waste(b, v, g):
    """What is in it: peel and leaves, lumps, a few whole things; tipped, it lies before the rear wall and hangs over the lip."""
    if v.carries == "empty":
        return
    n, k = b.v.pick(44, 14, 3), b.v.pick(30, 12, 4)
    D, T = np.meshgrid(np.linspace(g.d0 + .012, g.c - .02, n), np.linspace(-1, 1, k), indexing="ij")
    t = (D - g.d0) / (g.c - g.d0)
    if g.tip:
        z = FL + .05 + .95 * np.clip((t - .45) / .6, 0, 1) ** 1.2 + (noise(D * 7, T * 5, 3) - .5) * .12
    else:
        z = FL + .72 + .16 * np.exp(-((t - .7) / .3) ** 2 - (T / .7) ** 2) + (noise(D * 3, T * 2.5, 3) - .5) * .16 + (noise(D * 13, T * 10, 5, 2) - .5) * .09
    half = W * np.clip((np.clip(z - FL, .01, 1) / .30), .1, 1) ** .45 - .022
    P = np.stack([-D, T * half, z], 2)
    low = P.copy()
    low[..., 2] = FL + .03
    low[..., 1] *= .5
    if g.tip:                                                                               # it has slid down onto the rear wall, level with the world, and pours over the lip
        Z, T = np.meshgrid(np.linspace(FL + .012, g.lip + .06, n), np.linspace(-1, 1, k), indexing="ij")
        u = (Z - FL) / (g.lip - FL)
        half = W * np.clip(np.clip(Z - FL, .01, 1) / .30, .1, 1) ** .45 - .022
        D = g.c - .95 + 1.05 * u ** 1.25 - .14 * (1 - T ** 2) + (noise(Z * 6, T * 4, 3) - .5) * .16 + (noise(Z * 15, T * 11, 5, 2) - .5) * .08
        P = np.stack([-D, T * half, Z], 2)
        low = P.copy()
        low[..., 0] = -(g.c + .32 * np.clip(u, 0, 1) - .012)
        P = P[::-1]
        low = low[::-1]
    b.add(loft("WASTE", "peel", np.concatenate([P, low[:, ::-1]], 1), True, 60))
    if not b.near:
        return
    rng = np.random.default_rng(5)
    for q in range(46 if b.close else 9):
        i, j = rng.integers(3, n - 3), rng.integers(3, k - 3)
        x, y, h = P[i, j]
        mat = ("leaf_green", "orange_plate", "yellow_hose", "leaf_green", "linen", "red_hose")[q % 6]
        r = rng.uniform(.022, .05)
        if q % 3 == 0:                                                                     # leaves and rags
            u, w = rng.normal(0, 1, 3), rng.normal(0, 1, 3)
            u, w = u / np.linalg.norm(u) * .10, w / np.linalg.norm(w) * .08
            b.quad("SCRAP", mat, [tuple(np.array([-x, y, h + .03]) + s * u + e * w) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .003)
        else:
            b.lathe("SCRAP", mat, [(0, -r), (r * .7, -r * .7), (r, 0), (r * .7, r * .7), (0, r)], (-x, y, h + r * .5), "z", 8, angle=70)


def pouring(b, n, seed, place):
    """Peel, leaves and lumps in the air. ``place(rng)`` -> (d, y, z)."""
    rng = np.random.default_rng(seed)
    for q in range(n):
        at, r = place(rng), rng.uniform(.02, .055)
        mat = ("peel", "leaf_green", "peel", "orange_plate", "peel", "yellow_hose", "peel", "red_hose")[q % 8]
        if q % 2:
            u, w = rng.normal(0, 1, 3), rng.normal(0, 1, 3)
            u, w = u / np.linalg.norm(u) * .07, w / np.linalg.norm(w) * .05
            b.quad("SCRAP", mat, [tuple(np.array(at) + s * u + e * w) for s, e in ((-1, -1), (1, -1), (1, 1), (-1, 1))], .003)
        else:
            b.lathe("SCRAP", mat, [(0, -r), (r * .7, -r * .7), (r, 0), (r * .7, r * .7), (0, r)], at, "z", 7, angle=70)


def lifter(b, v, g):
    """A shaft across the lip, two arms, the comb the bins hang in; the arms swing right over."""
    A, Lb = g.A, g.L + .20
    two = v.bins == "two"
    ys = (.31, -.31) if two else (0.0,)
    b.pipe("LIFT SHAFT", "steel", [(A[0], -W + .02, A[2]), (A[0], W - .02, A[2])], .034, 14)
    for s in (1, -1):
        b.sheet("SHAFT LUG", "body", rounded([(A[0] - .10, g.lip - .10), (A[0] + .10, g.lip - .10), (A[0] + .07, A[2] + .07), (A[0] - .07, A[2] + .07)], .05, 4), "side", s * (W - .035) - .010, s * (W - .035) + .010)
        b.lathe("TURN MOTOR", "black", [(0, 0), (.075, 0), (.075, .10), (.055, .13), (0, .13)] if s > 0 else [(0, 0), (.075, 0), (.075, -.10), (.055, -.13), (0, -.13)], (A[0], s * (W - .16), A[2]), "y", 16)
    now = 124.0 if g.lift else 0.0
    zt = A[2] - .52
    with b.move("bin_lift", A, "y", 130.0, now):
        for s in (1, -1):
            b.beam("LIFT ARM", "galv", (A[0], s * .74, A[2]), (Lb, s * .74, A[2] - .05), .05, .09, .008)
            b.beam("LIFT ARM", "galv", (Lb, s * .74, A[2] - .02), (Lb, s * .74, zt - .36), .05, .08, .008)
            b.lathe("ARM HUB", "galv", [(0, -.04), (.065, -.04), (.065, .04), (0, .04)], (A[0], s * .74, A[2]), "y", 16)
        b.box("COMB PLATE", "galv", (Lb + .02, Lb + .034), (-.80, .80), (zt - .36, zt - .02), .004)
        for y in np.linspace(-.76, .76, 14) if b.near else (-.6, 0, .6):
            b.sheet("COMB TOOTH", "galv", [(Lb + .034, zt - .10), (Lb + .075, zt - .05), (Lb + .068, zt + .015), (Lb + .034, zt - .03)], "side", y - .016, y + .016)
        b.box("COMB BUFFER", "rubber", (Lb + .034, Lb + .075), (-.72, .72), (zt - .35, zt - .29), .010)
        b.beam("BIN HOLDER", "yellow_hose", (Lb + .05, -.70, zt + .10), (Lb + .05, .70, zt + .10), .035, .05, .010)
        for s in (1, -1):
            b.beam("HOLDER ARM", "galv", (Lb + .0, s * .70, zt - .02), (Lb + .05, s * .70, zt + .10), .025, .035, .004)
        if g.lift:
            for q, y in enumerate(ys):
                mat, lid = {"brown": ("bin_brown", "bin_brown"), "green": ("mark_green", "mark_green"), "grey": ("grey", "bin_brown")}[v.bin_look]
                bin_small(b, Lb + .062, y, zt + .03, mat, lid)
    if b.near:
        for s in (1, -1):
            b.box("LIFT CONTROL", "yellow_hose", (g.c - .02, g.c + .12), (s * (W + .012) - .02, s * (W + .012) + .06 * s) if s > 0 else (-W - .07, -W - .002), (FL + .52, FL + .80), .012)
            b.push_buttons(g.c + .05, s * (W + .074), FL + .70, "y" if s > 0 else "-y", 3, 1) if b.close else None
            b.hose([(A[0] - .02, s * (W - .24), A[2] - .06), (g.c + .10, s * (W - .30), g.lip - .28), (g.c + .02, s * .62, FL + .05), (g.c - .15, s * .44, SUB)], .011, "rubber", 6)


@within
def make(b, v):
    g = shape(v)
    b.keep = ("TUB", "TUB REAR", "TUB CHEEK", "ROOF LID", "COVER SHEET", "WASTE BIN", "WASTE") if b.near else ()
    b.subframe(.02, g.L - .06)
    for s in (1, -1):
        b.sheet("PIVOT LUG", "chassis", rounded([(g.pivot[0] - .13, SUB - .16), (g.pivot[0] + .09, SUB - .16), (g.pivot[0] + .06, g.pivot[2] + .06), (g.pivot[0] - .06, g.pivot[2] + .06)], .04, 4), "side", s * .53 - .010, s * .53 + .010)
        b.pipe("PIVOT", "steel", [(g.pivot[0], s * .47, g.pivot[2]), (g.pivot[0], s * .57, g.pivot[2])], .034, 14)
    now = -TIP if g.tip else 0.0
    with b.move("tub", g.pivot, "y", -TIP, now):
        tub(b, v, g)
        top_(b, v, g)
        waste(b, v, g)
        lifter(b, v, g)
        if v.livery == "band":
            for s in (1, -1):
                y0, y1 = sorted((s * (W + .002), s * (W + .005)))
                b.box("SECOND BAND", "body", (g.d0 + .02, g.c), (y0, y1), (g.rim - .30, g.rim - .10), 0)
        b.tape(g.d0 + .05, g.c - .02, W + (.0480 if b.near else .003), FL + .42, .045)
        b.beacon(g.d0 + .06, .62, g.rim + (.20 if g.shut else .19), "body_beacon", both=True) if not g.shut else b.beacon(g.d0 + .3, .0, g.rim + .20, "body_beacon")
        if v.used != "new":
            smeared(b, v, g)
    if g.tip and b.near and v.carries == "waste":                                           # what goes over the lip falls to the road and heaps up
        p = turn("y", now) @ np.array([-(g.c + .34 - g.pivot[0]), 0, g.lip + .06 - g.pivot[2]]) + [-g.pivot[0], 0, g.pivot[2]]
        zr = -v.frame_z
        pouring(b, 110 if b.close else 24, 8, lambda r: ((lambda h: (-p[0] + .10 + .10 * (p[2] - h) + r.normal(0, .07), r.uniform(-.70, .70), h))(r.uniform(zr + .15, p[2]))))
        P = b.heap("WASTE HEAP", "peel", (-p[0] + .22, 0, zr), .66, 1.05, .34)
        rng = np.random.default_rng(12)
        pouring(b, 40 if b.close else 6, 14, lambda r: tuple(P[rng.integers(0, len(P))] + (0, 0, .02)))
    if g.lift and b.near and v.carries == "waste":                                          # the bins' load on its way into the tub
        ys = (.31, -.31) if v.bins == "two" else (0.0,)
        pouring(b, 70 if b.close else 16, 6, lambda r: (g.A[0] - .42 + r.normal(0, .09), float(r.choice(ys)) + r.normal(0, .11), r.uniform(FL + .85, g.A[2] + .18)))
    e = turn("y", now) @ np.array([-(g.d0 + .55 - g.pivot[0]), 0, FL - .02 - g.pivot[2]]) + [-g.pivot[0], 0, g.pivot[2]]
    q = min(1.35, .5 * g.L)
    if g.tip:
        b.ram_stages((q, 0, SUB - .14), (-float(e[0]), 0, float(e[2])), True, (.075, .062, .050, .038), "chassis")
    else:
        b.lathe("TIP RAM", "chassis", [(0, -.42), (.075, -.42), (.075, .42), (0, .42)], (q, 0, SUB - .04), "x", 18)
    for s in (1, -1) if b.near else ():                                                     # guards over the frame's sides, a broom
        b.box("SIDE SILL", "chassis", (.05, g.L - .10), tuple(sorted((s * .84, s * .90))), (-.02, .05), .010)
        for d in np.linspace(.25, g.L - .35, 4):
            b.beam("SILL ARM", "chassis", (d, s * .42, .015), (d, s * .85, .015), .05, .05, .005)
    b.side_markers(.901, .015, .3, g.L - .5)
    if not g.tip:
        b.boxes = [((g.c, 2 * W, g.rim - FL), (-g.c / 2, 0, (g.rim + FL) / 2))]
        b.logo = [(s, -g.c / 2, FL + .80, .6 * g.c, .4, W + .002) for s in (1, -1)]
    lid = 5 if v.livery == "lid" else 4
    return zones(b.done(1), [("SECOND BAND", 5), ("ROOF LID", lid), ("LID", lid), ("TUB HOOP", 5 if v.livery == "hoops" else 4), ("SHAFT", 6), ("", 4)])


def smeared(b, v, g):
    """Runs below the lip where the bins empty, splashes on the cheeks."""
    much = .32 if v.used == "worked" else .60
    k = 9
    G = np.array([[(-(g.c + .34 * t + .013), y, FL + .30 + (g.lip - .05 - FL - .30) * t) for y in np.linspace(-W + .10, W - .10, 37)] for t in np.linspace(1, .25, k)])
    b.runs(G, np.full(G.shape, [-.94, 0, -.34]), much, 3, name="FOOD RUN", width=.026)
    G = np.array([[(-d, y, g.lip + .0365) for y in np.linspace(-W + .06, W - .06, 41)] for d in np.linspace(g.c + .31, g.c + .37, 3)])
    b.crust(G, np.full(G.shape, [0, 0, 1.0]), much, .003, 6, .05, None, "stain_dark", name="FOOD RUN")


def letters(v):
    g = shape(v)
    a = g.hoops
    k = len(a) // 2
    return [["side", -(a[k] - .06), -(a[k - 1] + .06), FL + .50, g.rim - .34 if v.livery == "band" else g.rim - .10, .003]]


def high(v):
    return shape(v).rim + (.37 if v.style == "closed" else .37)


def _ready(key, label, cab, tub_, second, livery="plain", style="open", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": tub_, "vessel": tub_, "second": second, "works": tub_, **more}, {"livery": livery, "style": style})


READY = (
    _ready("white_green", "White, green lid", "RAL 9016", "RAL 9016", "RAL 6018", "lid", "closed", frame="RAL 7021"),
    _ready("green", "All green", "RAL 6018", "RAL 6018", "RAL 6018", frame="RAL 7021"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", "RAL 2011", "plain", "closed", frame="RAL 7043"),
    _ready("white_brown", "White, a brown band", "RAL 9016", "RAL 9016", "RAL 8002", "band", frame="RAL 7021"),
    _ready("grey_lime", "Grey, lime hoops", "RAL 7016", "RAL 7035", "RAL 6018", "hoops", frame="RAL 7016"),
    _ready("blue_white", "Blue cab, white tub", "RAL 5015", "RAL 9010", "RAL 5015", "hoops", "open", frame="RAL 7021"),
)
O = Option
MODULE = Body("food_waste", "Food waste, tipping", make, weight=0, hangs=.10, length=(2.5, 4.0, .05, 3.2), high=high, width=lambda v: 2.15, usual=GEARED, gives=("closed", "refuse"), least=lambda v: 1.5,
              standing=lambda v: v.pose != "road", letters=letters, ready=READY, painted={"vessel": "Tub", "second": "Second colour"},
              fields=(Field("style", "Kind", (O("open", "Open tub", 6), O("closed", "With a lid, hopper at the rear", 5))), Field("cover", "Over the open tub", (O("sheet", "A sheet", 6), O("none", "Nothing", 4))),
                      Field("livery", "Paint", (O("plain", "One colour", 6), O("band", "A band in the second colour", 3), O("hoops", "Hoops in the second colour", 3), O("lid", "Lid in the second colour", 2))),
                      Field("pose", "Stands", (O("road", "On the road", 9), O("lift", "Emptying bins", 0), O("tipped", "Tipped over its rear end", 0))),
                      Field("bins", "Bins on it", (O("two", "Two of 240 litres", 6), O("one", "One of 240 litres", 3))), Field("bin_look", "Bins' colour", (O("brown", "Brown", 6), O("green", "Green", 4), O("grey", "Grey, brown lid", 3))),
                      Field("carries", "In the tub", (O("waste", "Peel and leaves", 6), O("empty", "Nothing", 4))), Field("used", "Dirt of work", (O("worked", "Some", 6), O("new", "None: new", 3), O("dirty", "Much", 2)))),
              mass=lambda v: .55 + .30 * v.bed, asks=("bed", "frame_z"))
