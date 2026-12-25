"""Gritter: the V-shaped hopper for salt, its spinner at the rear, brine tanks along the sides – and the snow plough as a thing on the front (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Number, Option, Thing
from ._special import SUB, Shop, loft, math, np, rounded


def make(v):
    b, L = Shop(v), v.length
    W, T, z0 = 2.30, 1.55, SUB + .10
    d1 = L - .95                                                          # behind the hopper: the spreader
    b.subframe()
    b.box("SOLE", "body", (.0, d1 + .1), (.36, .50), (SUB, z0), .006, both=True)
    # ---- the hopper: two plates leaning out, end walls, a rolled rim, upright ribs that stand on the sole
    zt, h, low = z0 + T, W / 2, .30
    knee = z0 + T * .62
    prof = [(low, z0 + .06), (h, knee), (h, zt)]
    t = .010
    for s in (1, -1):
        o = [(s * y, z) for y, z in prof] + [(s * (y - t * 1.4), z + (.012 if k == 2 else 0)) for k, (y, z) in enumerate(prof[::-1])]
        b.sheet("HOPPER SIDE", "body", o, "front", .06, d1)
        b.pipe("HOPPER RIM", "body", [(.02, s * h, zt), (d1 + .04, s * h, zt)], .035, 12)
        for d in np.linspace(.14, d1 - .08, max(4, round(L / .8))) if b.near else (.14, d1 - .08):
            b.sheet("HOPPER RIB", "body", [(s * .42, z0), (s * .56, z0), (s * (h + .055), knee - .02), (s * (h + .055), zt - .03), (s * (h - .003), zt - .03), (s * (h - .003), knee), (s * .42, z0 + .13)], "front", d - .006, d + .006)
            if b.near:
                b.box("RIB EDGE", "body", (d - .030, d + .030), (min(s * (h + .049), s * (h + .058)), max(s * (h + .049), s * (h + .058))), (knee - .02, zt - .03), 0)
    for d in (.05, d1 - .01):
        b.sheet("HOPPER END", "body", [(-low, z0 + .05), (low, z0 + .05), (h - .01, knee), (h - .01, zt), (-h + .01, zt), (-h + .01, knee)], "front", d, d + .012)
    for y in (-.6, 0, .6) if b.near else ():
        b.box("END RIB", "body", (.02, .05), (y - .03, y + .03), (knee - .30, zt), .004)
        b.box("END RIB", "body", (d1, d1 + .035), (y - .03, y + .03), (knee - .30, zt), .004)
    # ---- in it: the belt, a grid on top, the salt or a rolled cover
    b.box("SCREW TROUGH", "steel", (.06, d1 + .30), (-low, low), (z0 + .02, z0 + .05), 0)
    if v.top == "grid" or v.carries == "salt" and v.top != "cover":
        if v.carries == "salt":
            m, k = v.pick(26, 14, 6), v.pick(12, 7, 4)
            D = np.linspace(.08, d1 - .03, m)
            Y = np.linspace(-1, 1, k)
            rng = np.random.default_rng(5)
            heap = .24 * (1 - np.abs(Y)) * 1.0
            Z = zt - .16 + heap[None, :] * (1 - ((D - D.mean()) / (D.max() - D.min()) * 1.7)[:, None] ** 4) + rng.normal(0, .016, (m, k))
            P = np.stack([-np.repeat(D[:, None], k, 1), np.repeat(Y[None, :] * (h - .02), m, 0), Z], 2)
            foot = P.copy()
            foot[..., 2] = zt - .45
            foot[..., 1] *= .8
            b.add(loft("SALT", "plate_white", np.concatenate([P, foot[:, ::-1]], 1), True, 60))
        if b.near:
            step = .12 if b.close else .24
            for d in np.arange(.15, d1 - .1, step):
                b.pipe("HOPPER GRID", "galv", [(d, -h + .03, zt - .02), (d, 0, zt + .14), (d, h - .03, zt - .02)], .008, 5)
            for y, z in ((0, .14), (.55, .062), (-.55, .062)):
                b.box("HOPPER GRID", "galv", (.06, d1 - .02), (y - .02, y + .02), (zt + z - .010, zt + z + .012), 0)
    if v.top == "cover":
        n, q = v.pick(60, 24, 4), v.pick(9, 7, 5)
        D, Y = np.linspace(.03, d1 + .02, n), np.linspace(-1, 1, q)
        sag = .016 * np.abs(np.sin(np.pi * max(2, round(L / .8)) * (D - D[0]) / (D[-1] - D[0])))
        P = np.stack([-np.repeat(D[:, None], q, 1), np.repeat(Y[None] * (h + .02), n, 0), zt + .03 + .16 * (1 - np.abs(Y[None]) ** 1.6) - sag[:, None] * (1 - np.abs(Y[None]))], 2)
        foot = P[:, ::-1] - [0, 0, .015]
        b.add(loft("HOPPER COVER", "tarp", np.concatenate([P, foot], 1), True, 40))
        arch = [(y * (h + .02), zt + .02 + .16 * (1 - abs(y) ** 1.6)) for y in np.linspace(-1, 1, v.pick(17, 9, 5))]
        for d in (.05, d1 - .01):                                         # the end walls rise into the cover's arch
            b.sheet("COVER END", "body", [(-h, zt - .02), *arch, (h, zt - .02)], "front", d, d + .012)
        b.pipe("COVER ROLL", "tarp", [(.05, h + .05, zt - .02), (d1, h + .05, zt - .02)], .045, 12)
        for d in np.arange(.4, d1, .7) if b.near else ():
            b.box("COVER STRAP", "black", (d - .02, d + .02), (-h - .025, -h - .018), (zt - .30, zt + .02), 0)
    # ---- brine tanks in the corner under the leaning plates
    for s in (1, -1) if v.brine == "yes" else ():
        o = rounded([(s * .52, z0 + .06), (s * (h + .02), z0 + .06), (s * (h + .02), knee - .10), (s * (h - .06), knee - .10)], .06, 5 if b.close else 2)
        n = 2 if L > 3.6 else 1
        w = (d1 - .30) / n
        for k in range(n):
            b.sheet("BRINE TANK", "yellow_hose" if v.style == "bright" else "grey", o, "front", .18 + k * w, .18 + (k + 1) * w - .06, .03)
            if b.near:
                for d in (.18 + (k + .28) * w, .18 + (k + .70) * w):
                    b.sheet("TANK STRAP", "steel", [(s * .54, z0 + .056), (s * (h + .026), z0 + .056), (s * (h + .026), knee - .16), (s * (h + .018), knee - .16), (s * (h + .018), z0 + .064), (s * .54, z0 + .064)], "front", d - .025, d + .025)
                b.lathe("TANK CAP", "black", [(0, .04), (.06, .04), (.06, 0), (0, 0)], (.18 + (k + .5) * w, s * (h - .13), knee - .11), "z", 14)
    # ---- the spreader: gearbox, chute, disc with its vanes, over the road
    ds, g = L - .42, -.60
    b.box("SPREADER HEAD", "stainless", (d1 + .02, d1 + .42), (-.42, .42), (SUB - .04, z0 + .52), .02)
    b.lathe("BELT MOTOR", "black", [(0, 0), (.08, 0), (.08, .16), (.05, .20), (0, .20)], (d1 + .22, .42, z0 + .22), "y", 16)
    with b.move("spreader", (d1 + .30, 0, SUB), "y", 100.0, 0.0):
        b.sheet("SPREADER CHUTE", "stainless", [(d1 + .08, SUB - .02), (d1 + .44, SUB - .02), (ds + .14, g + .16), (ds - .14, g + .16)], "side", -.17, .17, .01)
        for s in (1, -1):
            b.sheet("CHUTE RIB", "stainless", [(d1 + .10, SUB - .04), (d1 + .16, SUB - .04), (ds - .06, g + .2), (ds - .12, g + .2)], "side", s * .17, s * .19)
        with b.move("disc", (ds, 0, g), "z", 360.0, 0.0):
            b.lathe("SPREADER DISC", "stainless", [(0, 0), (.30, 0), (.33, .015), (.33, .025), (.06, .02), (.06, .10), (0, .10)], (ds, 0, g), "z", 28)
            for k in range(6) if b.near else ():
                a = 2 * math.pi * k / 6
                b.beam("DISC VANE", "stainless", (ds + .07 * math.cos(a), .07 * math.sin(a), g + .05), (ds + .32 * math.cos(a + .3), .32 * math.sin(a + .3), g + .05), .008, .06, 0)
        b.sheet("SPREADER HOOD", "rubber", rounded([(ds - .38, -.42), (ds + .40, -.42), (ds + .40, .42), (ds - .38, .42)], .12, 4), "top", g + .16, g + .175)
        b.hose([(d1 + .2, .3, SUB + .1), (ds - .2, .26, SUB - .3), (ds - .15, .16, g + .2)], .012)
    # ---- rear: beam, boards, lamps, the ladder and a step to look in
    b.box("REAR BEAM", "chassis", (L - .10, L - .02), (-1.2, 1.2), (-.04, SUB), .012)
    b.beam("REAR BEAM ARM", "chassis", (d1 - .1, .42, .02), (L - .06, .42, .03), .07, .10, both=True)
    for s in (1, -1):
        b.board(L - .02, s * 1.0, .32, .36, .36, lean=-s)
        b.box("BOARD POST", "chassis", (L - .08, L - .03), (s * 1.0 - .03, s * 1.0 + .03), (SUB - .02, .50), .004)
    b.ladder(d1 + .10, .86, -.10, zt - .1, .34, off=-.02)
    b.grating((d1 + .06, d1 + .42), (-1.10, -.50), z0 + .60) if False else None
    b.tape_rear(L - .019, .3, 1.15, .03)
    b.side_markers(h + .06, z0 + .02, .4, d1 - .2)
    b.box("MARKER RAIL", "chassis", (.05, d1), (h + .02, h + .058), (z0 - .02, z0 + .05), .004, both=True)
    b.beam("BEACON POST", "body", (.08, .95, zt), (.08, .95, zt + .10), .05, .05, both=True)
    b.beacon(.08, .95, zt + .10, "body_beacon", both=True)
    b.work_lamp(d1 + .06, -.55, zt - .10, "spread_work", (-1, 0, -1.2))
    b.boxes = [((d1, W, T * .5), (-d1 / 2, 0, zt - T * .25)), ((d1, W * .6, T * .5), (-d1 / 2, 0, z0 + T * .25))]
    b.logo = [(s, -d1 / 2, (knee + zt) / 2, .5 * d1, .34, h + .004) for s in (1, -1)]
    return b.done(1)


def plough(v):
    """Its 0 is the middle of the front bumper: the plate on the truck, the lifting arm, the blade across, at an angle."""
    b = Shop(v)
    g = -.78                                                              # the road under the bumper's middle
    down = v.pose == "down"
    W, H = v.width or 3.0, 1.05
    up = 0.0 if down else .34
    b.lathe("PLOUGH PLATE PIN", "steel", [(0, -.40), (.03, -.40), (.03, .40), (0, .40)], (-.24, 0, -.18 + up * .3), "y", 12)
    b.sheet("PLOUGH PLATE", "orange_plate", rounded([(-.44, -.31), (.44, -.31), (.44, .16), (-.44, .16)], .04, 3), "front", -.08, -.04, .006)
    for s in (1, -1):
        b.beam("PLOUGH ARM", "orange_plate", (-.10, s * .34, -.28), (-.66, s * .34, g + .42 + up), .08, .11)
        b.sheet("PLOUGH CHEEK", "orange_plate", rounded([(-.06, -.30), (-.06, .12), (-.22, .02), (-.30, -.22), (-.20, -.31)], .03, 3), "side", s * .30 - .008, s * .30 + .008)
    b.ram((-.10, 0, .10), (-.56, 0, g + .52 + up), .045, .4)
    b.box("PLOUGH BEAM", "orange_plate", (-.74, -.62), (-.70, .70), (g + .34 + up, g + .48 + up), .012)
    ang = {"left": 26.0, "right": -26.0, "straight": 0.0}[v.side]
    n, m = v.pick(26, 12, 5), v.pick(13, 8, 4)
    with b.move("blade", (-.72, 0, g + .4 + up), "z", 32.0, ang):
        a = np.linspace(-58, 66, m)
        ys = np.linspace(-W / 2, W / 2, n)
        f = lambda r, t, y: (.72 + .62 - .02 + r * -np.cos(np.radians(t)) + .10, y, g + .54 + up + r * np.sin(np.radians(t)))          # noqa: E731
        front = lambda y, k, o: [f(.60 + o, t, y) for t in a]                # noqa: E731
        rings = []
        for y in ys:
            k = 1 + .22 * (y / W + .5)                                        # taller at the side it throws to
            c = [(x, yy, g + up + (z - g - up) * k) for x, yy, z in front(y, k, 0)]
            d = [(x, yy, g + up + (z - g - up) * k) for x, yy, z in front(y, k, .022)][::-1]
            rings.append(c + d)
        b.add(loft("PLOUGH BLADE", "orange_plate", np.array(rings), True, 30))
        for y in np.linspace(-W / 2 + .03, W / 2 - .03, 7 if b.near else 3):      # ribs behind
            k = 1 + .22 * (y / W + .5)
            o = [(-x, g + up + (z - g - up) * k) for x, _y, z in front(y, k, .02)] + [(-x, g + up + (z - g - up) * k) for x, _y, z in front(y, k, .11)][::-1]
            b.sheet("PLOUGH RIB", "orange_plate", o, "side", y - .008, y + .008)
        b.pipe("PLOUGH TUBE", "orange_plate", [(-.80, -W / 2 + .05, g + .62 + up), (-.80, W / 2 - .05, g + .66 + up)], .05, 12)
        m2 = 4
        w = W / m2
        for k in range(m2):                                                 # the edge in pieces that spring back over a stone
            b.box("PLOUGH EDGE", "steel", (-1.16, -1.12), (-W / 2 + k * w + .01, -W / 2 + (k + 1) * w - .01), (g + .015 + up, g + .20 + up), .006)
            if b.near:
                b.pipe("EDGE SPRING", "steel", [(-.98, -W / 2 + (k + .5) * w, g + .16 + up), (-.86, -W / 2 + (k + .5) * w, g + .48 + up)], .035, 10)
        for s in (1, -1):                                                   # the wands that show its ends to the driver, flags, lamps
            y = s * (W / 2 - .04)
            b.pipe("PLOUGH WAND", "galv", [(-.90, y, g + .9 + up), (-.90, y, g + 1.55 + up)], .010, 6)
            b.box("PLOUGH FLAG", "lens_red", (-.915, -.885), (y - .12, y + .12), (g + 1.38 + up, g + 1.62 + up), 0)
            b.lamp("PLOUGH LAMP", "plough" + (".L" if s > 0 else ".R"), "front_position", (.03, .08, .08), (.90, y, g + 1.28 + up), (1, 0, 0), .01, "lens_white")
        b.sheet("SPLASH FLAP", "rubber", [(-1.12, g + 1.20 + up), (-1.24, g + 1.10 + up), (-1.26, g + 1.12 + up), (-1.12, g + 1.24 + up)], "side", -W / 2 + .05, W / 2 - .05)
    if b.near:
        for y in (-.05, .06):
            b.hose([(-.05, y, .05), (-.30, y + .05, .02), (-.50, y, g + .62 + up)], .012, "rubber")
    b.boxes = [((.35, W * .92, H), (1.0, 0, g + H / 2 + up))]
    return b.done()


PL = (Option("left", "Throws to the left", 1), Option("right", "Throws to the right", 6), Option("straight", "Straight", 2))
MODULES = (
    Body("gritter", "Gritter", make, weight=2, length=(3.4, 5.6, .05, 4.4), high=lambda v: SUB + .10 + 1.55 + .26, width=lambda v: 2.45, usual={"rear": ("lamps",), "front": ("plough",)}, gives=("open", "winter"), least=lambda v: 5.0,
         fields=(Field("carries", "Salt", (Option("salt", "Full", 6), Option("empty", "Empty", 3))), Field("top", "On top", (Option("grid", "Grid", 6), Option("cover", "Cover", 4))),
                 Field("brine", "Brine tanks", (Option("yes", "Yes", 7), Option("no", "No", 3))), Field("style", "Tank colour", (Option("bright", "Yellow", 5), Option("grey", "Grey", 4)))),
         mass=lambda v: 1.0 + .32 * v.bed, asks=("bed",)),
    Thing("plough", "Snow plough", plough, weight=0, where="front", mount="bumper", room=lambda v: 1.95 if v.side != "straight" else 1.40, area=lambda v: ((-.44, .44, -.31, .16),), mass=.75,
          needs=(("winter", "A snow plough comes with a gritter"),),
          fields=(Field("pose", "Stands", (Option("up", "Lifted", 9), Option("down", "Down, at work", 0))), Field("side", "Blade", PL[1:] + PL[:1]), Number("width", "Width", 2.6, 3.4, .1))),
)
