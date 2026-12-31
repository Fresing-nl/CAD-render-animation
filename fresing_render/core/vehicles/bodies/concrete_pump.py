"""Concrete pump with its boom folded: four sections lying on each other behind the cab, the delivery line along them, four swinging legs, the hopper at the rear
(task 0883i; sizes and links: tasks/0883/REF-i.md)."""
from __future__ import annotations

from ..truck_frame import Body, Field, Option
from ._special import SUB, Shop, np, rounded

DECK = SUB + .10
LIES = (2.42, 1.99, 1.62, 1.31)                                          # the middle of each section when folded, over the frame
SIZE = ((.34, .44), (.30, .36), (.26, .30), (.20, .24))                  # across, high
AT_WORK = (62.0, -112.0, 50.0, -42.0)                                    # each section to the one before


def section(b, k, d0, d1, z):
    """One section: a welded box that gets lower to its end, stiffened at both hinges, the pipe with its couplings beside it."""
    w, h = SIZE[k]
    e = .74                                                              # its height at the far end
    back = d1 > d0
    s = 1 if back else -1
    o = [(d0 - s * .16, z - h * .42), (d0 + s * .5, z - h / 2), (d1 - s * .3, z - h / 2 * e), (d1 + s * .10, z - h * .34), (d1 + s * .10, z + h * .34), (d1 - s * .3, z + h / 2 * e), (d0 + s * .5, z + h / 2), (d0 - s * .16, z + h * .42)]
    b.sheet("BOOM SECTION", "body", rounded(o, .05, 3 if b.near else 1), "side", -w / 2, w / 2, .012)
    if not b.near:
        return
    for q in (1, -1):                                                     # doubler plates round the hinges, a seam plate along the web
        for a, r in ((d0, h * .40), (d1, h * .33)):
            b.sheet("HINGE DOUBLER", "body", rounded([(a - .24, z - r), (a + .24, z - r), (a + .24, z + r), (a - .24, z + r)], .08, 4), "side", q * (w / 2 - .002), q * (w / 2 + .014), .003)
        for a in (d0, d1):
            b.lathe("HINGE CAP", "steel", [(0, 0), (.055, 0), (.055, .025), (0, .03)], (a, q * (w / 2 + .012), z), "y" if q > 0 else "-y", 16)
    y = (w / 2 + .10) * (1 if k % 2 else -1)
    b.pipe("DELIVERY LINE", "steel", [(d0 + s * .10, y, z), (d1 - s * .10, y, z)], .066, 14)
    m = max(2, round(abs(d1 - d0) / 2.6))
    for a in np.linspace(d0 + s * .25, d1 - s * .25, m + 1):
        b.lathe("PIPE COUPLING", "castiron", [(.06, -.05), (.090, -.045), (.095, -.02), (.078, 0), (.095, .02), (.090, .045), (.06, .05)], (float(a), y, z), "x", 16)
    for a in np.linspace(d0 + s * .8, d1 - s * .8, m):
        b.box("PIPE BRACKET", "body", (a - .03, a + .03), (min(y, 0), max(y, 0)), (z - .05, z - .02), 0)
    for a in (d1 - s * 1.35,):                                            # the ram that turns the next one, its links
        b.ram((a, 0, z + h * (.62 if k % 2 == 0 else -.62) * (1 if k < 3 else 0)), (d1 - s * .22, 0, z + h * (.50 if k % 2 == 0 else -.50)), .055, .3) if k < 3 else None


def leg(b, d0, d1, s, out, node, far):
    """An outrigger swung on its post: box beam, the jack at its end with a round foot."""
    y0, y1, z = s * .92, s * 1.06, .44
    ang = {1: 1, -1: -1}[s] * far
    with b.move(node + (".L" if s > 0 else ".R"), (d0, y0, z), "z", ang, ang if out else 0.0):
        b.beam("LEG BEAM", "body", (d0, y0, z), (d1, y1, z), .22, .32, .025)
        t = 1 if d1 > d0 else -1
        b.beam("LEG END", "body", (d1 - t * .04, y1, z), (d1 + t * .06, y1, z), .23, .36, .012)
        a = d1 + t * .13
        b.box("JACK HOUSING", "body", (a - .085, a + .085), (y1 - .085, y1 + .085), (.12, .92), .02, 1)
        zz = -b.v.frame_z + .06 if out else .10
        b.pipe("JACK ROD", "chrome", [(a, y1, .30), (a, y1, zz + .04)], .055, 14)
        b.lathe("JACK FOOT", "steel", [(0, 0), (.13, 0), (.14, .02), (.07, .05), (.07, .08), (0, .08)], (a, y1, zz - .04), "z", 24)
        if out:
            b.box("FOOT PLATE", "black", (a - .34, a + .34), (y1 - .34, y1 + .34), (zz - .06, zz - .042), .006)
        b.stripes("side", (min(d1 - t * .75, d1), max(d1 - t * .75, d1)), (z - .12, z + .12), y1 + s * .112, step=.12, lean=s, out=s) if b.near and not out else None


def make(v):
    b, L = Shop(v), v.length
    y, n = 1.235, 5 if v.close else 2
    work = v.pose == "work"
    b.subframe(.0, L - .6)
    # ---- the deck: plate with an edge, a step rail, the pedestal and its slewing ring
    b.box("DECK", "alu", (.02, L - .95), (-y + .03, y - .03), (DECK - .012, DECK), 0)
    b.box("DECK EDGE", "body", (.0, L - .92), (y - .03, y), (DECK - .10, DECK + .03), .006, both=True)
    for d in np.arange(.08, L - 1.0, .07) if b.close else ():
        b.box("TREAD BAR", "alu", (d - .004, d + .004), (.70, y - .04), (DECK, DECK + .003), 0, both=True)
    p = .74
    b.sheet("PEDESTAL", "body", rounded([(p - .55, DECK), (p + .80, DECK), (p + .46, 1.02), (p - .46, 1.02)], .05, n), "side", -.48, .48, .02)
    for s in (1, -1):
        b.sheet("PEDESTAL RIB", "body", [(p - .40, DECK), (p + .58, DECK), (p + .36, .98), (p - .30, .98)], "side", s * .50, s * .525)
        b.lathe("LEG POST", "body", [(0, 0), (.16, 0), (.16, .56), (.13, .60), (0, .60)], (p + .55, s * .92, .16), "z", 24)
        b.beam("LEG POST ARM", "body", (p + .2, s * .40, .44), (p + .55, s * .92, .44), .26, .40)
    b.lathe("SLEW RING", "steel", [(0, 0), (.50, 0), (.50, .05), (.46, .06), (.46, .10), (0, .10)], (p, 0, 1.02), "z", 44)
    if b.close:
        for q in range(28):
            a = 2 * np.pi * q / 28
            b.pipe("RING BOLT", "steel", [(p + .48 * np.cos(a), .48 * np.sin(a), 1.05), (p + .48 * np.cos(a), .48 * np.sin(a), 1.088)], .013, 6)
    ends = [(p - .12, L - .75), (L - .75, 1.95), (1.95, L - 1.35), (L - 1.35, 2.35)]
    with b.move("turret", (p, 0, 1.12), "z", 370.0, 0.0):
        for s in (1, -1):
            o = rounded([(p - .45, 1.12), (p + .45, 1.12), (p + .30, 1.75), (p + .10, LIES[0] + .24), (p - .32, LIES[0] + .24), (p - .48, 1.9)], .10, n)
            b.sheet("TURRET CHEEK", "body", o, "side", s * .20, s * .24, .006)
        b.box("TURRET FLOOR", "body", (p - .45, p + .45), (-.24, .24), (1.12, 1.18), .01)
        b.sheet("TURRET BACK", "body", rounded([(-.20, 1.18), (.20, 1.18), (.20, 1.70), (-.20, 1.70)], .03, 2), "front", p - .42, p - .39)
        b.pipe("BOOM PIN", "steel", [(ends[0][0], -.29, LIES[0]), (ends[0][0], .29, LIES[0])], .06, 18)
        b.pipe("RISER", "steel", [(p, -.32, 1.0), (p, -.32, 2.0), (p - .10, -.30, LIES[0]), (p + .2, -.27, LIES[0])], .066, 14, bend=.14)
        with b.move("boom_1", (ends[0][0], 0, LIES[0]), "y", 88.0, AT_WORK[0] if work else 0.0):
            section(b, 0, *ends[0], LIES[0])
            with b.move("boom_2", (ends[0][1], 0, (LIES[0] + LIES[1]) / 2), "y", -180.0, AT_WORK[1] if work else 0.0):
                section(b, 1, *ends[1], LIES[1])
                with b.move("boom_3", (ends[1][1], 0, (LIES[1] + LIES[2]) / 2), "y", 180.0, AT_WORK[2] if work else 0.0):
                    section(b, 2, *ends[2], LIES[2])
                    with b.move("boom_4", (ends[2][1], 0, (LIES[2] + LIES[3]) / 2), "y", -235.0, AT_WORK[3] if work else 0.0):
                        section(b, 3, *ends[3], LIES[3])
                        e = ends[3][1]
                        b.pipe("END HOSE", "rubber", [(e - .05, .0, LIES[3]), (e - .22, .0, LIES[3] - .06), (e - .20, .0, LIES[3] - .24), (e + 2.4, .0, LIES[3] - .26)], .070, 14, bend=.10)
                    join(b, ends[2][1], LIES[2], LIES[3], .20)
                join(b, ends[1][1], LIES[1], LIES[2], .23)
            join(b, ends[0][1], LIES[0], LIES[1], .26)
        t = np.radians(AT_WORK[0] if work else 0.0)
        a = np.array([-(ends[0][0] + 1.5) + ends[0][0], -.24])
        for s in (0,):
            b.ram((p + .34, s, 1.40), (ends[0][0] - (a[0] * np.cos(t) + a[1] * np.sin(t)), s, LIES[0] - a[0] * np.sin(t) + a[1] * np.cos(t)), .085, .4)
    # ---- the rest the boom lies on, at the rear
    dr = L - 1.75
    for s in (1, -1):
        b.beam("BOOM REST", "body", (dr, s * .46, DECK), (dr, s * .30, 1.10), .09, .09)
    b.beam("BOOM REST", "body", (dr, -.36, 1.10), (dr, .36, 1.10), .10, .09)
    b.box("BOOM REST PAD", "rubber", (dr - .07, dr + .07), (-.20, .20), (1.145, 1.185), .01)
    # ---- the pump: two drive cylinders, the water box between, two delivery cylinders, all lying in the middle to the hopper
    for s in (1, -1):
        b.pipe("DELIVERY CYLINDER", "body", [(L - 2.55, s * .17, .46), (L - 1.02, s * .17, .46)], .135, 24)
        b.pipe("DRIVE CYLINDER", "black", [(2.45, s * .17, .46), (L - 3.0, s * .17, .46)], .085, 18)
        for d in (2.45, L - 3.05):
            b.lathe("CYLINDER HEAD", "steel", [(0, -.04), (.115, -.04), (.115, .04), (0, .04)], (d, s * .17, .46), "x", 18)
        if b.near:
            for q in range(4):
                a = np.pi / 4 + q * np.pi / 2
                b.pipe("TIE ROD", "steel", [(L - 2.55, s * .17 + .155 * np.cos(a), .46 + .155 * np.sin(a)), (L - 1.02, s * .17 + .155 * np.cos(a), .46 + .155 * np.sin(a))], .011, 6)
    b.box("WATER BOX", "body", (L - 3.0, L - 2.55), (-.38, .38), (DECK, .72), .015)
    if b.near:
        b.box("WATER BOX LID", "steel", (L - 2.96, L - 2.59), (-.33, .33), (.72, .735), .004)
    # tanks and coolers at both sides of the deck
    b.lathe("WATER TANK", "alu", [(0, -.80), (.18, -.79), (.26, -.72), (.27, -.66), (.27, .66), (.26, .72), (.18, .79), (0, .80)], (L * .5 + .25, .78, .56), "x", 30)
    for d in (L * .5 - .25, L * .5 + .75) if b.near else ():
        b.pipe("TANK STRAP", "steel", [(d, .78 + .278 * np.cos(a), .56 + .278 * np.sin(a)) for a in np.linspace(-.6, np.pi + .6, 16)], .012, 5)
        b.box("TANK CHAIR", "chassis", (d - .04, d + .04), (.60, .96), (DECK, .33), 0)
    b.box("OIL TANK", "body", (L * .5 - .45, L * .5 + .55), (-1.08, -.50), (DECK + .02, .92), .04, 2)
    if b.near:
        b.lathe("TANK CAP", "black", [(0, .05), (.06, .05), (.06, 0), (0, 0)], (L * .5 - .2, -.80, .92), "z", 16)
        b.box("OIL COOLER", "black", (L * .5 + .62, L * .5 + 1.02), (-1.10, -1.00), (DECK + .06, .86), .01)
        for z in np.arange(.32, .84, .045 if b.close else .09):
            b.box("COOLER FIN", "steel", (L * .5 + .64, L * .5 + 1.00), (-1.112, -1.10), (z - .006, z + .006), 0)
        b.box("COOLER FRAME", "body", (L * .5 + .58, L * .5 + 1.06), (-1.00, -.86), (DECK, .90), .012)
    # ---- the hopper with its grid, agitator, the S-pipe under it
    H = .52
    h0, h1 = L - 1.02, L - .10
    b.sheet("HOPPER SIDE", "body", [(h0, .10), (h0 + .20, -.10), (h1 - .24, -.10), (h1, .36), (h1, H), (h0, H)], "side", .86, .885, 0, both=True)
    b.sheet("HOPPER FLOOR", "steel", [(h0, .12), (h0 + .20, -.09), (h1 - .24, -.09), (h1 - .01, .36), (h1 - .01, H), (h1 - .03, H), (h1 - .03, .37), (h1 - .25, -.07), (h0 + .21, -.07), (h0 + .02, .13), (h0 + .02, H), (h0, H)], "side", -.87, .87)
    b.pipe("HOPPER RIM", "body", [(h0, -.89, H), (h1, -.89, H), (h1, .89, H), (h0, .89, H)], .032, 10)
    b.pipe("HOPPER RIM", "body", [(h0, .89, H), (h0, -.89, H)], .032, 10)
    b.sheet("HOPPER APRON", "rubber", [(h1 + .01, H - .02), (h1 + .03, H - .02), (h1 + .07, .20), (h1 + .05, .20)], "side", -.80, .80)
    for q in (np.arange(-.80, .81, .08 if b.close else .20) if b.near else ()):
        b.box("HOPPER GRID", "steel", (h0 + .03, h1 - .03), (q - .006, q + .006), (H - .06, H - .005), 0)
    for d in (h0 + .25, h1 - .25):
        b.pipe("HOPPER GRID", "steel", [(d, -.86, H - .035), (d, .86, H - .035)], .014, 6)
    b.pipe("AGITATOR", "steel", [(h0 + .46, -.98, .24), (h0 + .46, .98, .24)], .035, 12)
    for q in (-.55, -.2, .2, .55) if b.near else ():
        b.beam("AGITATOR BLADE", "steel", (h0 + .46, q, .24), (h0 + .46 + .15, q + .06, .40), .10, .012, 0)
    for s in (1, -1):
        b.lathe("AGITATOR MOTOR", "black", [(0, 0), (.09, 0), (.09, .12), (.06, .16), (0, .16)], (h0 + .46, s * .89, .24), "y" if s > 0 else "-y", 16)
    b.sheet("HOPPER LID", "body", [(h0 - .04, H + .03), (h0 - .02, H + .03), (h0 + .06, H + .52), (h0 + .04, H + .52)], "side", -.84, .84)
    b.pipe("DELIVERY LINE", "steel", [(h0 + .1, -.34, .06), (h0 - .30, -.46, .20), (h0 - .5, -.46, .40), (1.75, -.46, .40), (p + .1, -.32, .80), (p, -.32, 1.02)], .072, 14, bend=.16)
    # ---- the legs
    leg(b, p + .55, p + 3.05, 1, work, "front_leg", -118.0)
    leg(b, p + .55, p + 3.05, -1, work, "front_leg", -118.0)
    leg(b, L - 1.22, L - 3.35, 1, work, "rear_leg", 118.0)
    leg(b, L - 1.22, L - 3.35, -1, work, "rear_leg", 118.0)
    for s in (1, -1):
        b.lathe("LEG POST", "body", [(0, 0), (.15, 0), (.15, .52), (.12, .56), (0, .56)], (L - 1.22, s * .92, .17), "z", 24)
        b.beam("LEG POST ARM", "body", (L - 1.22, s * .40, .36), (L - 1.22, s * .92, .36), .30, .30)
    # ---- the rear and what makes it seen
    b.box("REAR BEAM", "body", (L - .16, L - .06), (-1.22, 1.22), (-.26, -.12), .012)
    for s in (1, -1):
        b.beam("REAR BEAM ARM", "chassis", (L - .62, s * .42, -.02), (L - .10, s * .42, -.18), .07, .12)
        b.panel(L - 1.05, s * 1.03, .34, "y" if s > 0 else "-y", .22, .30)
    b.tape_rear(L - .059, .3, 1.15, -.19)
    b.side_markers(y + .001, DECK - .035, .4, L - 1.1)
    b.tape(.2, L - 1.0, y + .001, DECK - .075, .018)
    if not work:
        b.work_lamp(dr, .42, 1.10, "hopper_work", (-1, 0, -.8), both=True)
        b.boxes = [((L - .95, 2.4, .5), (-(L - .95) / 2, 0, .40)), ((L - 1.4, .5, 1.5), (-(L - .1) / 2, 0, 1.95)), ((.92, 1.8, .6), (-(L - .55), 0, .22))]
    b.beacon(L - 1.05, .80, H + .02, "body_beacon", both=True)
    b.logo = [(s, -L / 2, LIES[0], .45 * L, .26, SIZE[0][0] / 2 + .01) for s in (1, -1)]
    return b.done(1)


def join(b, d, za, zb, w):
    """The link plates between two folded sections and the pipe's two bends round their hinge."""
    zm = (za + zb) / 2
    for s in (1, -1):
        b.sheet("BOOM LINK", "body", rounded([(d - .14, zb - .08), (d + .14, zb - .08), (d + .14, za + .08), (d - .14, za + .08)], .06, 4), "side", s * w * .92 - .010, s * w * .92 + .010, .002)
        if b.near:
            b.lathe("LINK PIN", "steel", [(0, 0), (.05, 0), (.05, .02), (0, .024)], (d, s * (w * .92 + .010), zm), "y" if s > 0 else "-y", 14)


MODULE = Body("concrete_pump", "Concrete pump", make, weight=0, hangs=1.15, length=(8.2, 9.4, .05, 8.6), high=lambda v: LIES[0] + .36, width=lambda v: 2.50, usual={"rear": ("lamps",)}, gives=("closed", "pump"), least=lambda v: .5,
              fields=(Field("pose", "Boom and legs", (Option("road", "Folded", 9), Option("work", "At work", 0))),), mass=lambda v: 8.0 + .75 * v.bed, asks=("bed", "frame_z"))
