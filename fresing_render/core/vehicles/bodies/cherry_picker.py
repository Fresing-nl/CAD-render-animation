"""Cherry picker: the turret behind the cab, a telescopic boom lying over the bed, a jib and its basket, four outriggers (task 0883i)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import SUB, Shop, math, np, rounded, turn

DECK = SUB + .16


def make(v):
    b, L = Shop(v), v.length
    y, n = 1.225, 5 if v.close else 2
    work = v.pose == "work"
    b.subframe()
    # ---- the deck: checker plate over lockers, the edges turned down
    b.box("DECK", "alu", (.0, L - .02), (-y, y), (DECK - .012, DECK), 0)
    b.box("DECK EDGE", "body", (.0, L), (y - .02, y + .010), (DECK - .10, DECK + .004), .006, both=True)
    b.box("DECK EDGE", "body", (L - .03, L), (-y, y), (DECK - .10, DECK + .004), .006)
    for d in np.arange(.06, L - .05, .062) if b.close else ():
        for s in (1, -1):
            b.box("TREAD BAR", "alu", (d - .004, d + .004), (s * .95 - .22, s * .95 + .22), (DECK, DECK + .003), 0)
    # ---- outriggers: H-shaped, their beams slide out, plates under the feet
    for k, d in enumerate((.085, L - .32)):
        b.box("OUTRIGGER BOX", "body", (d - .08, d + .08), (-y + .02, y - .02), (-.20, .02), .012)
        for s in (1, -1):
            o = 1.0 if work else 0.0
            with b.move(f"outrigger_{k + 1}" + (".L" if s > 0 else ".R"), (d, 0, 0), "slide", (0, s * 1.0, 0), o):
                if work:
                    b.box("OUTRIGGER BEAM", "steel", (d - .06, d + .06), (s * .2, s * (y - .03)) if s > 0 else (s * (y - .03), s * .2), (-.175, -.005), .008)
                b.box("OUTRIGGER LEG", "body", (d - .075, d + .075), (s * (y - .03) - .09 * (s > 0), s * (y - .03) + .09 * (s < 0)) if False else ((y - .12, y + .012) if s > 0 else (-y - .012, -y + .12)), (-.52, .06), .015)
                g = -v.frame_z + .05
                z = g if work else -.62
                b.box("OUTRIGGER STEM", "chrome", (d - .04, d + .04), (s * (y - .054) - .04, s * (y - .054) + .04), (z, -.50), .012, 2)
                b.lathe("OUTRIGGER FOOT", "steel", [(0, 0), (.085, 0), (.09, .02), (.06, .05), (.05, .09), (0, .09)], (d, s * (y - .054), z - .04), "z", 22)
                if work:
                    b.box("FOOT PLATE", "black", (d - .24, d + .24), (s * (y - .054) - .24, s * (y - .054) + .24), (g - .05, g - .035), .006)
                b.stripes("side", (d - .072, d + .072), (-.50, -.16), s * (y + .012), step=.09, lean=s, out=s)
    # ---- the turret: slewing ring, two cheeks, the machinery in them, the operator's panel
    p = np.array([.95, 0, DECK])
    sl = 38.0 if work else 0.0
    b.lathe("SLEW RING", "steel", [(0, 0), (.46, 0), (.46, .05), (.42, .06), (.42, .09), (0, .09)], (p[0], 0, DECK), "z", 40)
    if b.close:
        for q in range(24):
            a = 2 * math.pi * q / 24
            b.pipe("RING BOLT", "steel", [(p[0] + .44 * math.cos(a), .44 * math.sin(a), DECK + .04), (p[0] + .44 * math.cos(a), .44 * math.sin(a), DECK + .068)], .012, 6)
    zb = DECK + 1.10                                                      # the boom's hinge, at the front of the turret
    with b.move("turret", tuple(p), "z", 400.0, sl):
        for s in (1, -1):
            o = rounded([(p[0] - .42, DECK + .09), (p[0] + .42, DECK + .09), (p[0] + .30, DECK + .62), (p[0] - .18, zb + .15), (p[0] - .46, zb + .15), (p[0] - .52, DECK + .75)], .08, n)
            b.sheet("TURRET CHEEK", "body", o, "side", s * .27 - .015, s * .27 + .015, .005)
            b.sheet("TURRET COVER", "body", rounded([(p[0] - .36, DECK + .14), (p[0] + .34, DECK + .14), (p[0] + .24, DECK + .58), (p[0] - .20, DECK + .84), (p[0] - .42, DECK + .80)], .10, n), "side", min(s * .285, s * .42), max(s * .285, s * .42), .035)
        b.box("TURRET FLOOR", "body", (p[0] - .42, p[0] + .42), (-.27, .27), (DECK + .09, DECK + .13), .006)
        b.lathe("SLEW MOTOR", "black", [(0, 0), (.07, 0), (.07, .22), (0, .22)], (p[0] + .30, .12, DECK + .13), "z", 14)
        hinge = np.array([p[0] - .32, 0, zb])
        b.pipe("BOOM PIN", "steel", [(hinge[0], -.31, zb), (hinge[0], .31, zb)], .05, 16)
        # ---- the boom: three boxes one in the other, energy chain on its side
        up, out = (52.0, 3.4) if work else (0.0, 0.0)
        BL = L - hinge[0] - .55
        with b.move("boom", tuple(hinge), "y", 80.0, up):
            d0 = hinge[0] - .16
            for k, (w, h, mat) in enumerate(((.30, .36, "body"), (.24, .29, "plate_white"), (.18, .22, "plate_white"))):
                e0, e1 = d0 + (.35 * k if not work else 0), d0 + BL + .14 * k
                with b.move(f"boom_{k + 1}", (0, 0, 0), "slide", (-3.4 * k / 2, 0, 0), (out / 3.4) if k else 0.0) if k else _nothing():
                    b.beam("BOOM", mat, (e0 + (1.0 if k else 0), 0, zb + .10), (e1, 0, zb + .10), w, h, .022, wall=.010)
                    if b.near:
                        for s in (1, -1):
                            b.box("BOOM COLLAR", mat, (e1 - .09, e1), (s * w / 2 - .004, s * w / 2 + .014) if s > 0 else (s * w / 2 - .014, s * w / 2 + .004), (zb + .10 - h / 2 - .012, zb + .10 + h / 2 + .012), .003)
                        b.box("BOOM COLLAR", mat, (e1 - .09, e1), (-w / 2, w / 2), (zb + .10 + h / 2 - .002, zb + .10 + h / 2 + .014), .003)
            if b.near:
                b.box("HOSE CHAIN TRAY", "galv", (d0 + .5, d0 + BL - .1), (.155, .235), (zb - .05, zb - .03), 0)
                for d in np.arange(d0 + .55, d0 + BL - .15, .07 if b.close else .21):
                    b.box("CHAIN LINK", "black", (d, d + (.058 if b.close else .19)), (.16, .23), (zb - .03, zb + .02), .006)
            # the jib and the basket at its end
            tip = np.array([d0 + BL + .28 + 0.0, 0, zb + .10])
            with b.move("boom_tip", (0, 0, 0), "slide", (-3.4, 0, 0), out / 3.4):
                with b.move("jib", tuple(tip), "y", 170.0, -52.0 + 14.0 if work else 0.0):
                    # on the road it lies folded back under the boom's side
                    s = 1 if work else -1
                    b.beam("JIB", "body", (tip[0] - .10 * s, .0, tip[2] - (.0 if work else .33)), (tip[0] + s * 1.45, .0, tip[2] - (.0 if work else .33)), .16, .19, .015, wall=.008)
                    if not work:
                        b.sheet("JIB KNEE", "body", rounded([(tip[0] - .12, tip[2] - .44), (tip[0] + .10, tip[2] - .44), (tip[0] + .10, tip[2] + .12), (tip[0] - .12, tip[2] + .12)], .04, n), "side", -.13, -.105)
                        b.sheet("JIB KNEE", "body", rounded([(tip[0] - .12, tip[2] - .44), (tip[0] + .10, tip[2] - .44), (tip[0] + .10, tip[2] + .12), (tip[0] - .12, tip[2] + .12)], .04, n), "side", .105, .13)
                    b.pipe("JIB PIN", "steel", [(tip[0], -.14, tip[2]), (tip[0], .14, tip[2])], .035, 12)
                    if work:
                        q = (tip[0] + 1.50, 0, tip[2])
                        with b.set_at(q, turn("y", -14.0)):
                            basket(b, .0, .0, -.35, n)
        if not work:                                                      # the basket stands behind the turret's side, over the deck
            pass
        t = math.radians(up)
        a = np.array([-(hinge[0] + 1.15) + hinge[0], -.09])
        b.ram((p[0] + .28, 0, DECK + .30), (hinge[0] - (a[0] * math.cos(t) + a[1] * math.sin(t)), 0, zb - a[0] * math.sin(t) + a[1] * math.cos(t)), .06, .5 if work else .2)
    if not work:
        basket(b, L - .92, 0, DECK + .10 if False else DECK + .02, n, low=True)
        b.beam("BOOM REST", "body", (L - 1.9, -.20, DECK), (L - 1.9, -.20, zb - .10), .06, .06)
        b.beam("BOOM REST", "body", (L - 1.9, .20, DECK), (L - 1.9, .20, zb - .10), .06, .06)
        b.box("BOOM REST PAD", "rubber", (L - 1.95, L - 1.85), (-.24, .24), (zb - .115, zb - .08), .008)
    b.box("PANEL POST", "body", (.34, .42), (y - .16, y - .08), (DECK, DECK + .46), .008)
    b.panel(.38, y - .02, DECK + .62, "y", .30, .34, "body")
    b.side_markers(y + .012, DECK - .055)
    b.tape(.2, L - .2, y + .012, DECK - .085, .02)
    b.tape_rear(L + .001, .3, 1.15, DECK - .05)
    b.box("STEP", "galv", (L - .02, L + .0), (-.3, .3), (-.3, -.27), 0)
    b.beacon(.10, 1.05, DECK, "body_beacon", both=True)
    b.boxes = [((L, 2.45, .5), (-L / 2, 0, -.12)), ((.9, .6, 1.1), (-.95, 0, DECK + .6)), *([((L - .9, .34, .4), (-(L + .5) / 2, 0, zb + .08)), ((.9, 1.6, 1.0), (-(L - .5), 0, DECK + .55))] if not work else [])]
    b.logo = [(s, -(L) / 2, -.2, .3 * L, .3, y + .003) for s in (1, -1)]
    return b.done(1)


class _nothing:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def basket(b, d, y, z, n, low=False):
    """The basket: a floor of plate, tubes round it with toe boards, its control box, on its turning post."""
    W, D, H = 1.70, .86, 1.10
    n0 = len(b.out)
    a, e = d + .0, d + D
    b.box("BASKET FLOOR", "alu", (a, e), (y - W / 2, y + W / 2), (z, z + .03), .006)
    for q in ((a, a + .012), (e - .012, e)):
        b.box("TOE BOARD", "alu", q, (y - W / 2, y + W / 2), (z + .03, z + .18), 0)
    for q in (-W / 2, W / 2 - .012):
        b.box("TOE BOARD", "alu", (a, e), (y + q, y + q + .012), (z + .03, z + .18), 0)
    c = [(a + .02, y - W / 2 + .02), (e - .02, y - W / 2 + .02), (e - .02, y + W / 2 - .02), (a + .02, y + W / 2 - .02)]
    for zz, r in ((z + H, .021), (z + .62, .014)):
        for p, q in zip(c, c[1:] + c[:1]):
            b.pipe("BASKET RAIL", "body", [(*p, zz), (*q, zz)], r, 8)
    for p in [*c, (a + .02, y - .3), (a + .02, y + .3), (e - .02, y)]:
        b.pipe("BASKET POST", "body", [(*p, z), (*p, z + H)], .017, 8)
    b.box("BASKET CONTROL", "black", (a + .03, a + .20), (y - .24, y + .24), (z + .86, z + 1.06), .02, 1)
    if b.near:
        for k in range(4):
            b.pipe("JOYSTICK", "black", [(a + .11, y - .16 + k * .105, z + 1.06), (a + .11, y - .16 + k * .105, z + 1.13)], .009, 6)
        b.lathe("STOP BUTTON", "red_hose", [(0, .03), (.018, .03), (.018, 0), (0, 0)], (a + .16, y + .19, z + 1.06), "z", 12)
    b.box("BASKET MOUNT", "body", (a - .14, a), (y - .12, y + .12), (z + .12, z + .62), .014)
    if low:
        b.beam("BASKET ARM", "body", (a - .12, y, z + .42), (a - .45, y, z + .74), .12, .14)
    _ = (n, n0)


MODULE = Body("cherry_picker", "Cherry picker", make, weight=2, length=(4.4, 6.6, .05, 5.4), high=lambda v: DECK + 1.40, width=lambda v: 2.48, usual={"rear": ("lamps", "underrun"), "left": ("side_locker",), "right": ("side_locker",)}, gives=("open", "lifts_people"), least=lambda v: 2.0,
              fields=(Field("pose", "Stands", (Option("road", "On the road", 9), Option("work", "Up, on its feet", 0))),),
              mass=lambda v: 3.0 + .55 * v.bed, asks=("bed", "frame_z"))
