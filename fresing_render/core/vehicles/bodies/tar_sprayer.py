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
    return SimpleNamespace(L=L, a=.16, e=L - TAIL, bar=(L - .16, SUB + .16), road=-v.frame_z + .28)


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
    if v.seat == "yes":
        b.pipe("SEAT FRAME", "black", [(x + .02, -.72, SUB), (x + .02, -.72, .52)], .030, 10)
        b.box("SEAT", "black", (x - .16, x + .18), (-.92, -.52), (.52, .59), .03, 2)
        b.box("SEAT BACK", "black", (x - .18, x - .12), (-.90, -.54), (.64, .94), .025, 2)
    # hand lance and its hose
    b.reel((c + .13, -1.0, .92), .36, .14, .12, .024, .8, flange="tar_dry", mat="rubber", axis="x")
    b.pipe("HAND LANCE", "worn_steel", [(c + .05, .98, .30), (c + .05, .98, 1.30), (c + .10, .98, 1.36)], .011, 8, bend=.03)


def nozzles(b, y0, y1, d, z):
    for y in np.arange(y0 + .05, y1 - .02, .10):
        b.lathe("NOZZLE", "steel", [(0, 0), (.012, 0), (.020, .02), (.020, .055), (0, .055)], (d, float(y), z - .075), "z", 8)


def bar(b, v, g, e):
    """The spray bar: a thick pipe in its beam, carried by two arms and rams, wings that hinge up at both ends, a shield against the wind."""
    d, z = g.bar
    z -= .02
    far = g.road - z
    for s in (1, -1):
        b.beam("BAR GUIDE", "tar_dry", (d - .16, s * .62, -.32), (d - .16, s * .62, z + .24), .09, .07, .006)
        b.beam("BAR GUIDE", "tar_dry", (g.L - .60, s * .62, SUB - .05), (d - .16, s * .62, SUB - .05), .08, .08, .006)
        b.cylinder((d - .10, s * .36, z + .30), (d - .06, s * .36, z + .06 + far * e.down), .028, .6, stroke=.30, stages=2 if e.down else 1, mat="black")
    b.beam("BAR GUIDE", "tar_dry", (d - .16, -.66, z + .26), (d - .16, .66, z + .26), .07, .08, .006)
    with b.move("spray_bar", (0, 0, 0), "slide", (0, 0, far), e.down):
        h = CENTRE / 2
        b.pipe("SPRAY BAR", "tar", [(d, -h, z), (d, h, z)], .042, 16)
        b.beam("BAR BEAM", "tar_dry", (d - .02, -h, z + .085), (d - .02, h, z + .085), .10, .07, .006)
        for y in (-.62, .62):
            b.beam("BAR SLIDE", "tar_dry", (d - .10, y, z - .02), (d - .10, y, z + .34), .05, .10, .005)
        for y in np.linspace(-h + .2, h - .2, 5) if b.near else ():
            b.sheet("BAR CLAMP", "steel", hull([(d, z)], .052, [(d - .05, z + .06), (d + .04, z + .06)]), "side", y - .012, y + .012)
        if b.near:
            nozzles(b, -h, h, d, z)
        b.sheet("WIND SHIELD", "rubber", [(-h, z - .16), (h, z - .16), (h, z + .02), (-h, z + .02)], "front", d + .062, d + .068)
        b.beam("SHIELD RAIL", "tar_dry", (d + .058, -h, z + .03), (d + .058, h, z + .03), .02, .05, .003)
        for s in (1, -1):
            with b.move("bar_wing." + ("L" if s > 0 else "R"), (d, s * (h + .005), z + .06), "x", s * 96.0, s * 96.0 * (1 - e.out)):
                y0, y1 = h + .012, h + .012 + WING
                b.pipe("SPRAY BAR", "tar", [(d, s * y0, z), (d, s * y1, z)], .042, 16)
                b.beam("BAR BEAM", "tar_dry", (d - .02, s * y0, z + .085), (d - .02, s * y1, z + .085), .09, .05, .005)
                b.lathe("BAR CAP", "steel", [(0, 0), (.050, 0), (.050, .03), (0, .03)], (d, s * y1, z), (0, s, 0), 16)
                if b.near:
                    nozzles(b, *sorted((s * y0, s * y1)), d, z)
            b.sheet("WING HINGE", "steel", rounded([(d - .06, z - .02), (d + .05, z - .02), (d + .05, z + .13), (d - .06, z + .13)], .02, 2), "side", s * h - .016, s * h + .016)
    if b.near:
        b.hose([(g.e + .28, -.12, .32), (g.e + .45, -.30, .20), (d - .12, -.22, z + .20 + far * e.down * .5), (d - .02, -.16, z + .04 + far * e.down)], .035)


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
MODULE = Body("tar_sprayer", "Tar sprayer", make, weight=0, version=1, hangs=.42, length=(4.6, 7.4, .05, 5.6), high=high, width=lambda v: 2.50, usual={"rear": ("lamps", "underrun"), "left": ("side_guard",), "right": ("side_guard",)}, gives=("closed", "works"), least=lambda v: 3.0,
              fields=(Field("pose", "Stands", (O("road", "On the road", 9), O("narrow", "Bar down", 0), O("work", "Bar down, its ends folded out", 0))),
                      Field("skin", "The tank's skin", (O("alu", "Bare metal, a stripe in colour", 6), O("body", "Painted", 4))),
                      Field("seat", "Seat for the second man", (O("yes", "Yes", 6), O("no", "No", 4))),
                      Field("stripes", "Red and white boards", (O("yes", "Yes", 8), O("no", "No", 2)))),
              mass=lambda v: 1.8 + .45 * v.bed, asks=("bed", "frame_z"), ready=READY, painted={"vessel": "Tank and its stripe"})
