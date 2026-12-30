"""Tar sprayer (task 0894f, new): an insulated tank in an aluminium skin, burners and chimneys at its rear, and the spray bar across the tail with a nozzle every ten
centimetres, whose ends fold out. Everything at the rear is black. ``stance`` = how it stands."""
from __future__ import annotations

from types import SimpleNamespace

from ..paint import Ready
from ..truck_frame import Body, Field, Option
from ._booms import SUB, Rig, hull, math, np, rounded
from ._special import oval

W, Z0, Z1 = 2.30, SUB + .10, 1.62
TAIL = .92                                                  # the working place behind the tank
CENTRE, WING = 2.30, 1.05                                   # the bar's middle part and each end that folds
STANCES = {"road": (0, 0), "work": (1, 1), "narrow": (1, 0)}           # bar let down, its ends folded out


def stance(v):
    return SimpleNamespace(**dict(zip(("down", "out"), getattr(v, "stand", None) or STANCES.get(v.pose, STANCES["road"]))))


def shape(v):
    L = v.length
    return SimpleNamespace(L=L, a=.16, e=L - TAIL, bar=(L + .22, SUB + .16), road=-v.frame_z + .28)


def tank(b, v, g):
    a, e = g.a + .16, g.e - .16
    o = oval(W, Z0, Z1, 56 if b.close else 30 if b.near else 16, 2.5)
    skin = "alu" if v.skin == "alu" else "body"
    b.shell("TANK", skin, [(a, o), (e, o)], .15)
    b.keep += ("TANK",)
    n = max(3, round((e - a) / .95) + 1)
    for d in np.linspace(a + .02, e - .02, n) if b.near else ():          # bands over the joints of its skin
        b.hoop("SKIN BAND", "stainless" if v.skin == "alu" else "body", d, o, .008, .055)
    if v.skin == "alu":                                                   # a stripe in the truck's colour
        for s in (1, -1):
            k = (oval(W + .012, Z0 - .006, Z1 + .006, 120, 2.5))
            q = [p for p in k if p[0] * s > 0 and .72 < p[1] < 1.06]
            q.sort(key=lambda p: p[1])
            b.sheet("COLOUR BAND", "body", [*[(p[0], p[1]) for p in q], *[(p[0] - s * .006, p[1]) for p in q[::-1]]][::s], "front", a + .02, e - .02)
    for d in np.linspace(a + .35, e - .35, 3 if e - a > 3 else 2):         # saddles on the subframe
        i = [p for p in oval(W + .004, Z0 - .002, Z1, 80, 2.5) if p[1] < Z0 + .22 and abs(p[0]) < .92]
        i.sort(key=lambda p: p[0])
        b.sheet("TANK SADDLE", "body", [(-.52, SUB), (.52, SUB), *[(p[0], p[1]) for p in i[::-1]]], "front", d - .05, d + .05)
    # on top: a walkway, the manhole, a rail that folds, the filling pipe
    b.box("TOP WALKWAY", "alu", (a + .3, e - .06), (-.42, .42), (Z1 + .02, Z1 + .045), .004)
    b.chequer((a + .34, e - .10), (-.39, .39), Z1 + .045, pitch=.07)
    for d in np.linspace(a + .4, e - .2, 4) if b.near else ():
        b.beam("WALKWAY FOOT", "alu", (d, -.40, Z1 + .005), (d, .40, Z1 + .005), .04, .04, .003)
    m = a + (e - a) * .42
    b.manhole(m, Z1 + .045, .24, 0.0, "stainless", False, "lid_1")
    b.pipe("VENT PIPE", "stainless", [(m + .62, .22, Z1 + .04), (m + .62, .22, Z1 + .24), (m + .74, .22, Z1 + .24), (m + .74, .22, Z1 + .18)], .035, 12, bend=.05)
    for s in (1, -1):
        b.pipe("TOP RAIL", "stainless", [(a + .45, s * .46, Z1 + .03), (a + .45, s * .46, Z1 + .22), (e - .15, s * .46, Z1 + .22), (e - .15, s * .46, Z1 + .03)], .015, 8, bend=.05)
    if b.near:
        b.dial((a + .4, W / 2 + .004, .88), (0, 1, 0), .07, .6)
        b.dial((a + .4, -W / 2 - .004, .88), (0, -1, 0), .07, .6)
    # along the foot of the tank: steps with lockers under the bulge
    for s in (1, -1):
        b.box("SIDE STEP", "alu", (g.a, g.e), tuple(sorted((s * .86, s * 1.20))), (SUB + .0, SUB + .025), .004)
        b.chequer((g.a + .03, g.e - .03), tuple(sorted((s * .88, s * 1.18))), SUB + .025, pitch=.065)
        for d in np.linspace(g.a + .15, g.e - .15, 5) if b.near else ():
            b.beam("STEP BEARER", "chassis", (d, s * .42, SUB - .03), (d, s * 1.18, SUB - .015), .05, .05, .004)
        b.pipe("SIDE PIPE", "tar_dry", [(g.a + .3, s * 1.12, .22), (g.e + .02, s * 1.12, .22)], .032, 10)          # the return pipe in its jacket
        for d in np.linspace(g.a + .4, g.e - .3, 5) if b.near else ():
            b.box("PIPE CLIP", "galv", (d - .015, d + .015), tuple(sorted((s * 1.07, s * 1.17))), (SUB + .025, .26), .003)


def hot(b, at, m, z, face, out=-1):
    """The sign for hot stuff: a white triangle with a red edge and a thermometer."""
    if not b.near:
        return
    tri = lambda k: rounded([(m - .15 * k, z - .087 * k), (m + .15 * k, z - .087 * k), (m, z + .173 * k)], .012 * k, 3)       # noqa: E731
    if face == "side":
        at, m = m, at
        tri = lambda k: rounded([(m - .15 * k, z - .087 * k), (m + .15 * k, z - .087 * k), (m, z + .173 * k)], .012 * k, 3)   # noqa: E731
        lay = lambda a, c: tuple(sorted((at + out * a, at + out * c)))                                                       # noqa: E731
    else:
        lay = lambda a, c: (at + a, at + c)                                                                                   # noqa: E731
    b.sheet("HOT SIGN", "lens_red", tri(1), face, *lay(-.004, .002))
    b.sheet("HOT SIGN", "plate_white", tri(.78), face, *lay(-.004, .0028))
    if b.close:
        b.sheet("HOT SIGN", "lens_red", [(m - .006, z - .02), (m + .006, z - .02), (m + .006, z + .075), (m - .006, z + .075)], face, *lay(-.004, .0036))
        b.sheet("HOT SIGN", "lens_red", [(m + .016 * math.cos(q), z - .030 + .016 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 14, endpoint=False)], face, *lay(-.004, .0036))


def rear(b, v, g, e):
    """Behind the tank: the black cabinet with burner tubes, two chimneys, the pump, the platform with its levers and seat, the lance on its hose."""
    c, L = g.e, g.L
    b.sheet("REAR SHIELD", "tar_dry", rounded([(-1.06, .24), (1.06, .24), (1.06, 1.18), (.80, 1.46), (-.80, 1.46), (-1.06, 1.18)], .08, 4), "front", c + .01, c + .035)
    b.box("REAR DECK", "chassis", (c + .02, L - .30), (-1.18, 1.18), (SUB - .04, SUB + .006), .006)
    b.chequer((c + .05, L - .33), (-1.14, 1.14), SUB + .006, "tar_dry", pitch=.07)
    for y in (.52, -.52):                                                 # burner tubes with their flanges, chimneys going up
        b.lathe("BURNER TUBE", "worn_steel", [(0, .0), (.10, .0), (.115, .01), (.115, .10), (.15, .10), (.15, .14), (0, .14)], (c + .18, y, .50), (1, 0, 0), 26)
        if b.near:
            b.bolts([(c + .082, y + .132 * math.cos(q), .50 + .132 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 8, endpoint=False)], "x", .009)
            b.box("BURNER", "red_hose", (c + .18, c + .32), (y - .06, y + .06), (.45, .57), .012)
            b.hose([(c + .30, y, .46), (c + .36, y * .8, .30), (c + .30, y * .4, .22), (c + .10, y * .3, .20)], .010)
            b.lathe("BURNER FAN", "black", [(0, 0), (.085, 0), (.095, .015), (.095, .060), (.080, .075), (0, .075)], (c + .25, y + (.06 if y > 0 else -.135), .53), "y", 20)
            for q in (0, 2.1, 4.2):                                       # a cage nobody burns a hand on
                b.pipe("BURNER GUARD", "galv", [(c + .05, y + .20 * math.sin(q + .5), .52 + .20 * math.cos(q + .5)), (c + .36, y + .20 * math.sin(q + .5), .52 + .20 * math.cos(q + .5))], .008, 6)
            for d in (c + .20, c + .36):
                b.pipe("BURNER GUARD", "galv", [(d, y + .20 * math.sin(q), .52 + .20 * math.cos(q)) for q in np.linspace(.0, 2 * math.pi, 17)], .008, 6)
        x = y * 1.52
        b.pipe("CHIMNEY", "worn_steel", [(c + .10, x, 1.02), (c + .10, x, Z1 + .30)], .070, 20)
        b.lathe("CHIMNEY BASE", "tar_dry", [(.07, 0), (.12, 0), (.12, .05), (.07, .07)], (c + .10, x, 1.0), "z", 20)
        b.lathe("CHIMNEY CAP", "worn_steel", [(.115, 0), (.12, .012), (0, .09)], (c + .10, x, Z1 + .35), "z", 20)
        for q in (0, 2.1, 4.2) if b.near else ():
            b.pipe("CAP STAY", "worn_steel", [(c + .10 + .068 * math.cos(q), x + .068 * math.sin(q), Z1 + .28), (c + .10 + .09 * math.cos(q), x + .09 * math.sin(q), Z1 + .36)], .006, 5)
    b.lathe("TAR PUMP", "tar_dry", [(0, -.12), (.11, -.12), (.13, -.10), (.13, .10), (.11, .12), (0, .12)], (c + .28, 0, .36), "y", 26)
    b.lathe("PUMP MOTOR", "black", [(0, 0), (.07, 0), (.07, .16), (0, .16)], (c + .28, .12, .36), (0, 1, 0), 18)
    b.pipe("TAR PIPE", "tar_dry", [(c + .03, 0, .62), (c + .28, 0, .62), (c + .28, 0, .47)], .045, 14, bend=.10)
    b.tap((c + .16, 0, .665), (0, 0, 1), .045, "red_hose") if b.near else None
    b.pipe("LADDER", "galv", [(c + .06, -.18, .75), (c + .06, -.18, Z1 + .20)], .017, 8)
    b.pipe("LADDER", "galv", [(c + .06, .18, .75), (c + .06, .18, Z1 + .20)], .017, 8)
    for z in np.arange(.85, Z1, .28):
        b.pipe("LADDER RUNG", "galv", [(c + .06, -.18, z), (c + .06, .18, z)], .014, 7)
    # the stand with the levers and the wheel that sets how much is sprayed
    x = c + .40
    b.beam("LEVER STAND", "tar_dry", (x, .86, SUB), (x, .86, .82), .07, .07, .006)
    b.box("LEVER BOX", "black", (x - .07, x + .09), (.62, 1.10), (.80, .98), .015)
    if b.near:
        for k in range(6):
            b.pipe("LEVER", "steel", [(x + .08, .68 + .072 * k, .90), (x + .15, .68 + .072 * k, 1.03)], .007, 8)
            b.lathe("LEVER KNOB", "red_hose" if k in (0, 5) else "black", [(0, .02), (.013, .016), (.015, .004), (.010, -.012), (0, -.012)], (x + .155, .68 + .072 * k, 1.04), "z", 12)
        b.dial((x + .092, .74, .86), (-1, 0, 0), .035, .3)
        b.dial((x + .092, .98, .86), (-1, 0, 0), .035, .8)
    if v.seat == "yes":                                                   # he sits with his face to the levers
        m = c + .44
        b.box("SEAT FOOT", "black", (m - .09, m + .09), (.24, .42), (SUB, SUB + .012), .003)
        b.pipe("SEAT FRAME", "black", [(m, .33, SUB), (m, .33, .52)], .030, 10)
        b.box("SEAT", "black", (m - .17, m + .17), (.18, .52), (.52, .59), .03, 2)
        b.box("SEAT BACK", "black", (m - .16, m + .16), (.12, .17), (.64, .94), .025, 2)
        for q in (-.10, .10):
            b.pipe("SEAT FRAME", "black", [(m + q, .30, .54), (m + q, .13, .54), (m + q, .115, .80)], .011, 7, bend=.05)
    b.handrail([(L - .34, 1.14), (L - .34, -.40)], SUB, .95, "galv", .017, True, posts=.8)          # a rail behind him; one gets on at the right
    # what is dangerous stands on it: orange plates to the rear and the sign for hot stuff on three sides
    b.hazard(L - .325, .82, SUB + .72)
    hot(b, L - .325, .36, SUB + .70, "front")
    for s in (1, -1):
        hot(b, g.a + 1.25, s * (W / 2 + .003), .90, "side", s)
    if b.near:                                                            # plates and seams on the shield, tar that ran down from the pipes
        b.bolts([(c + .035, y, z) for y in (-1.02, -.34, .34, 1.02) for z in (.30, .60, .90, 1.14)], "x", .010)
        for y in (-.36, .36):
            b.box("SHIELD SEAM", "tar_dry", (c + .034, c + .042), (y - .02, y + .02), (.26, 1.44), .003)
        b.dirt("tar", c + .0425, (-1.0, 1.0), (.26, 1.10), .52, .10, 5.0, lambda u, w: .55 + .6 * u, .003, -1, 3)
        b.dirt("tar", (c + .04, L - .32), (-1.1, 1.1), SUB + .0075, .50, .17, 1.0, None, .004, 1, 4)
        b.stickers(c + .036, .42, 1.30, "x", -1, "wwb")
    # hand lance and its hose
    b.reel((c + .13, -1.0, .92), .36, .14, .12, .024, .8, flange="tar_dry", mat="rubber", axis="x")
    b.pipe("HAND LANCE", "worn_steel", [(c + .05, .98, .30), (c + .05, .98, 1.30), (c + .10, .98, 1.36)], .011, 8, bend=.03)


def nozzles(b, y0, y1, d, z):
    for y in np.arange(y0 + .05, y1 - .02, .10):
        if b.close:
            b.box("NOZZLE VALVE", "tar_dry", (d - .055, d - .035), (float(y) - .014, float(y) + .014), (z - .03, z + .045), .003)
            b.pipe("VALVE LEVER", "steel", [(d - .055, float(y), z + .03), (d - .085, float(y), z + .06)], .004, 5)
        b.lathe("NOZZLE", "steel", [(0, 0), (.012, 0), (.020, .02), (.020, .055), (0, .055)], (d, float(y), z - .075), "z", 8)


def bar(b, v, g, e):
    """The spray bar: a thick pipe in its beam, carried by two arms and rams, wings that hinge up at both ends, a shield against the wind."""
    d, z = g.bar
    z -= .02
    far = g.road - z
    q, foot = d - .09, min(-.50, g.road + .10)                              # two posts between the plate and the lamps, behind the bar that keeps cars out
    for s in (1, -1):
        b.beam("BAR GUIDE", "tar_dry", (q, s * .345, foot), (q, s * .345, z + .34), .055, .055, .005)
        b.beam("BAR GUIDE", "tar_dry", (g.L - .60, s * .345, SUB - .05), (q, s * .345, SUB - .05), .08, .08, .006)
        b.beam("BAR GUIDE", "tar_dry", (g.L - .36, s * .345, SUB), (q - .01, s * .345, z + .30), .05, .05, .005)
        b.lugs("RAM EAR", "tar_dry", (q - .070, z + .34), [(q - .02, z + .29), (q - .02, z + .37)], .028, .060, .010, y=s * .345, pin=False)
        b.cylinder((q - .070, s * .345, z + .34), (q - .070, s * .345, z + .02 + far * e.down), .024, .6, stroke=.29, stages=2 if e.down else 1, mat="black")
    b.beam("BAR GUIDE", "tar_dry", (q, -.40, z + .345), (q, .40, z + .345), .07, .06, .006)
    with b.move("spray_bar", (0, 0, 0), "slide", (0, 0, far), e.down):
        h = CENTRE / 2
        b.pipe("SPRAY BAR", "tar", [(d, -h, z), (d, h, z)], .042, 16)
        b.beam("BAR BEAM", "tar_dry", (d - .02, -h, z + .085), (d - .02, h, z + .085), .10, .07, .006)
        for y in (-.345, .345):                                           # a sleeve round each post, arms to the bar, the ear of its ram
            b.beam("BAR SLIDE", "steel", (q, y, z - .02), (q, y, z + .20), .080, .080, .006)
            for zz in (z + .085, z + .17) if b.near else (z + .085,):
                b.beam("BAR ARM", "tar_dry", (q, y, zz), (d - .02, y, z + .085), .05, .04, .004)
            b.lugs("RAM EAR", "tar_dry", (q - .070, z + .02), [(q - .035, z - .02), (q - .035, z + .06)], .028, .060, .010, y=y, pin=False)
        for y in np.linspace(-h + .2, h - .2, 5) if b.near else ():
            b.sheet("BAR CLAMP", "steel", hull([(d, z)], .052, [(d - .05, z + .06), (d + .04, z + .06)]), "side", y - .012, y + .012)
        if b.near:
            nozzles(b, -h, h, d, z)
        b.sheet("WIND SHIELD", "rubber", [(-h, z - .16), (h, z - .16), (h, z + .02), (-h, z + .02)], "front", d + .062, d + .068)
        b.beam("SHIELD RAIL", "tar_dry", (d + .058, -h, z + .03), (d + .058, h, z + .03), .02, .05, .003)
        for s in (1, -1):
            with b.move("bar_wing." + ("L" if s > 0 else "R"), (d, s * (h + .005), z + .045), "x", s * 96.0, s * 96.0 * (1 - e.out)):
                y0, y1 = h + .012, h + .012 + WING
                b.pipe("SPRAY BAR", "tar", [(d, s * y0, z), (d, s * y1, z)], .042, 16)
                b.beam("BAR BEAM", "tar_dry", (d - .02, s * y0, z + .085), (d - .02, s * y1, z + .085), .09, .05, .005)
                b.lathe("BAR CAP", "steel", [(0, 0), (.050, 0), (.050, .03), (0, .03)], (d, s * y1, z), (0, s, 0), 16)
                if b.near:
                    nozzles(b, *sorted((s * y0, s * y1)), d, z)
            if b.near:                                                    # hoses that bend with the hinge
                t = math.radians(96.0 * (1 - e.out))
                turned = lambda y, zz: (h + .005 + (y - h - .005) * math.cos(t) - (zz - z - .045) * math.sin(t), z + .045 + (y - h - .005) * math.sin(t) + (zz - z - .045) * math.cos(t))                    # noqa: E731, B023
                for k, off in enumerate((-.075, -.045)):
                    a1, a2, a3 = turned(h + .06, z + .20), turned(h + .16, z + .17), turned(h + .22, z + .10)
                    b.hose([(d + off, s * (h - .24), z + .10), (d + off, s * (h - .16), z + .18), (d + off, s * (h - .05), z + .22 + .05 * (1 - e.out)), *((d + off, s * a[0], a[1]) for a in (a1, a2, a3))], .014)
            b.sheet("WING HINGE", "steel", rounded([(d - .06, z - .02), (d + .05, z - .02), (d + .05, z + .13), (d - .06, z + .13)], .02, 2), "side", s * h - .016, s * h + .016)
    if b.near:
        b.hose([(g.e + .28, -.12, .32), (g.e + .50, -.16, .16), (g.L - .16, -.14, .10), (g.L + .10, -.12, z + .10 + far * e.down * .45), (d - .04, -.10, z + .16 + far * e.down), (d - .02, -.10, z + .04 + far * e.down)], .035)


def make(v):
    b, g, e = Rig(v), shape(v), stance(v)
    b.keep = ("SPRAY BAR", "BAR BEAM", "CHIMNEY", "TOP WALKWAY", "SIDE STEP", "REAR SHIELD", "REAR DECK", "BURNER TUBE", "TAR PUMP", "SEAT", "SEAT BACK", "LEVER BOX", "COLOUR BAND", "WIND SHIELD", "TOP RAIL", "LADDER", "SIDE PIPE", "BAR GUIDE") if v.near else ()
    b.subframe(0, g.L - .30)
    tank(b, v, g)
    rear(b, v, g, e)
    bar(b, v, g, e)
    b.side_markers(1.21, SUB + .0, .4, g.e - .1)
    b.tape(g.a, g.e, 1.2015, SUB + .004, .018)
    b.end_lamps(g.e + .035, .98, 1.12)
    if v.stripes == "yes":
        for s in (1, -1):
            b.board(g.e + .04, s * .56, 1.18, .30, .28, look=-1, lean=s)
    b.pipe("BEACON POST", "stainless", [(g.e + .06, 1.10, .25), (g.e + .06, 1.10, Z1 + .10)], .018, 8)
    b.beacon(g.e + .06, 1.10, Z1 + .10, "body_beacon")
    b.work_lamp(g.e + .08, .56, 1.52, "deck_work", (-1, 0, -.8), both=True)
    b.boxes = [((g.e - g.a, W, Z1 - SUB), (-(g.a + g.e) / 2, 0, (SUB + Z1) / 2)), ((TAIL - .3, 2.3, .06), (-(g.e + .3), 0, SUB)), ((.14, 2.4, .8), (-g.bar[0], 0, g.bar[1] + .3))]
    b.logo = [(s, -(g.a + g.e) / 2, .89, .55 * (g.e - g.a), .26, W / 2 + .004) for s in (1, -1)]
    if v.level == "light":
        names = ("TANK", "COLOUR BAND", "TANK SADDLE", "TOP WALKWAY", "SIDE STEP", "REAR SHIELD", "REAR DECK", "CHIMNEY", "SPRAY BAR", "BAR BEAM", "WIND SHIELD", "SEAT", "LEVER BOX", "BAR GUIDE")
        b.out = [p for p in b.out if p.lamp or p.name in names]
    m = b.done(1)
    for p in m.parts:
        if p.mat == "body":
            p.zone = 4
    return m


def high(v):
    return Z1 + .45


def _ready(key, label, cab, body, frame="RAL 7021", **more):
    return Ready(key, label, {"scheme": "cab", "c1": cab, "c2": body, "vessel": body, "frame": frame}, more)


READY = (
    _ready("alu_orange", "Bare metal, orange stripe", "RAL 2011", "RAL 2011"),
    _ready("alu_yellow", "Bare metal, yellow stripe", "RAL 1003", "RAL 1003"),
    _ready("alu_white", "Bare metal, white cab, blue stripe", "RAL 9016", "RAL 5017"),
    _ready("alu_red", "Bare metal, red stripe", "RAL 3020", "RAL 3020"),
    _ready("yellow", "All yellow", "RAL 1003", "RAL 1003", skin="body"),
    _ready("orange", "All orange", "RAL 2011", "RAL 2011", skin="body"),
    _ready("white", "All white", "RAL 9016", "RAL 9016", skin="body"),
    _ready("green", "Green, grey tank", "RAL 6018", "RAL 7035", skin="body"),
)
O = Option
MODULE = Body("tar_sprayer", "Tar sprayer", make, weight=1, version=1, hangs=.42, length=(4.6, 7.4, .05, 5.6), high=high, width=lambda v: 2.53, usual={"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}, gives=("closed", "works"), least=lambda v: 3.0,
              fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("narrow", "Bar down", 0), O("work", "Bar down, its ends folded out", 0))),
                      Field("skin", "The tank's skin", (O("alu", "Bare metal, a stripe in colour", 6), O("body", "Painted", 4))),
                      Field("seat", "Seat for the second man", (O("yes", "Yes", 6), O("no", "No", 4))),
                      Field("stripes", "Red and white boards", (O("yes", "Yes", 8), O("no", "No", 2)))),
              mass=lambda v: 1.8 + .45 * v.bed, asks=("bed", "frame_z"), ready=READY, painted={"vessel": "Tank and its stripe"})
