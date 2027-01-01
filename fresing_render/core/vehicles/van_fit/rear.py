"""At a van's rear (task 0887f): steps, a tow bar, a lift, lamps, a ladder, marks and plates on the doors. x = 0 the van's end, z = 0 the road; the doors'
sheet lies ``v.panel`` ahead of the end and leans forward (``leaf``)."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..chassis.at_rear import lights
from ..kit import FRONT, plate, rbox, revolve
from ..van_frame import Field, Option, Thing
from ._fit import REAR, VAN, Fit, crown, flasher, laid, lamp, leaf, letters, stripes

DOORS = ("two_doors", "This is made for two rear doors, not for a tailgate")


def step(v):
    """Left and right of a tow ball: tread plates, a round tube, or a grating across the van."""
    b = Fit(v)
    if v.style == "tube":
        P = [(.16, .72, .46), (.04, .70, .44), (-.075, .62, .425), (-.10, .50, .42), (-.10, .24, .42), (-.075, .17, .425), (.02, .14, .44), (.12, .14, .45)]
        b.pair(_pipe(b, "REAR STEP", "stainless", P, .032, 18, 4))
        if v.near:
            b.pair([_box(b, "STEP TREAD", "black", (.055, .30, .006), (-.10, .37, .4535))])
    else:
        w0, w1 = (.17, .70) if v.style == "plates" else (.10, .86)
        c, w = (w0 + w1) / 2, w1 - w0
        b.pair([_box(b, "REAR STEP", "black", (.185, w, .045), (-.085, c, .420), .010, 2, True)])
        if v.near:
            for k in range(v.pick(5, 2, 0)):
                b.pair([_box(b, "STEP TREAD", "alu" if v.style == "plates" else "galv", (.012, w - .04, .005), (-.165 + k * .036 * (5 / max(1, v.pick(5, 2, 0))), c, .4445))])
            b.pair([_box(b, "STEP EDGE", "mark_yellow", (.006, w - .02, .020), (-.1795, c, .428))])
            for y in (w0 + .06, w1 - .06):
                b.pair([_box(b, "STEP ARM", "chassis", (.36, .045, .028), (.12, y, .415), .004)])
    b.boxes = [((.18, 1.4, .05), (-.09, 0, .42))]
    return b.done()


def _box(b, name, mat, size, at, r=.003, seg=1, far=False):
    from ..kit import rbox
    return rbox(name, mat, size, at, r if b.close else 0, seg if b.close else 0)


def _pipe(b, name, mat, pts, r, n, spline):
    from ..kit import tube
    return [tube(name, mat, pts, r, b.v.pick(n, max(6, n // 2), 4), spline=b.v.pick(spline, 2, 0))]


def towbar(v):
    b = Fit(v)
    b.box("TOW BAR", "chassis", (.075, 1.16, .075), (.22, 0, .36), .008, 1, lod=0)
    b.pair([_box(b, "TOW BAR ARM", "chassis", (.34, .010, .14), (.36, .56, .40), .002)] if v.near else [])
    b.pipe("TOW NECK", "castiron", [(.20, 0, .345), (.08, 0, .322), (-.02, 0, .315), (-.075, 0, .328), (-.098, 0, .352), (-.10, 0, .375)], .021, 14, 4, lod=0)
    n = v.pick(28, 12, 6)
    b.add(revolve("TOW BALL", "chrome", [(0, .425), (.0095, .4232), (.0175, .418), (.023, .410), (.025, .400), (.0235, .391), (.019, .3835), (.0145, .3795), (.0145, .355)], n, "z").moved(t=(-.10, 0, 0)))
    b.box("TOW SOCKET", "black", (.045, .075, .070), (.150, .155, .375), .008, 2)
    b.turned("TOW SOCKET", "black", [(0, -.020), (.030, -.020), (.034, -.014), (.034, .0)][::-1], (.128, .155, .378), 18, "x", lod=2)
    b.box("SOCKET PLATE", "chassis", (.006, .18, .085), (.176, .110, .372), .002)
    for s in (1, -1):
        b.pipe("CHAIN EYE", "chassis", [(.17, s * .075, .335), (.12, s * .078, .325), (.10, s * .090, .325), (.12, s * .105, .325), (.17, s * .105, .335)], .006, 6, 3, lod=2)
    return b.done()


def lift(v):
    """A lift that folds under the floor: its box, the plate in two parts, the arms, the control on a cable."""
    b = Fit(v)
    b.box("LIFT BOX", "chassis", (.42, .96, .13), (.27, 0, .33), .012, 2, lod=0)
    b.box("LIFT PLATE", "alu", (.30, 1.50, .028), (.12, 0, .245), .004, lod=0)
    b.box("LIFT PLATE", "alu", (.055, 1.50, .085), (-.020, 0, .345), .008, 2, lod=1)
    for k in range(9 if b.close else 0):
        b.box("LIFT PLATE", "grey", (.003, 1.46, .003), (-.0485, 0, .312 + .0085 * k), 0)
    for s in (1, -1):
        b.box("LIFT MARK", "mark_red", (.004, .20, .055), (-.049, s * .60, .345), 0)
        b.box("LIFT MARK", "plate_white", (.0045, .045, .055), (-.0492, s * .565, .345), 0, lod=2)
        b.box("LIFT MARK", "plate_white", (.0045, .045, .055), (-.0492, s * .655, .345), 0, lod=2)
        b.box("LIFT ARM", "chassis", (.40, .050, .070), (.24, s * .42, .285), .006)
        b.pipe("LIFT RAM", "steel", [(.40, s * .30, .300), (.12, s * .30, .280)], .018, 12, lod=2)
    b.box("LIFT CONTROL", "bin_red", (.050, .070, .110), (.050, -.80, .455), .006, 2, lod=2)
    b.boxes = [((.46, 1.5, .13), (.18, 0, .33))]
    return b.done()


class Low:
    """What the truck's lamp bar is drawn from, on a van's chassis: 0.60 m above the road, narrower."""
    frame_z = .89

    def __init__(self, v):
        self.near, self.close = v.near, v.close


def rear_lamps(v):
    m, k, up = lights("long")(Low(v)), .90, Low.frame_z - .10
    if not v.near:
        m.parts = [rbox(p.name, p.mat, np.ptp(p.V, axis=0), (p.V.min(0) + p.V.max(0)) / 2, 0, 0, p.node)
                   if p.name == "REAR LAMP HOUSING" else p for p in m.parts]
    m.parts = [replace(p, V=p.V * [1, k, 1] + [0, 0, up]) for p in m.parts]
    from ..kit import tube
    for i, p in enumerate(m.parts):
        if p.name == "LAMP CABLE":
            hand = np.sign(p.V[:, 1].mean())
            m.parts[i] = tube(p.name, p.mat, [(x, y * hand, z) for x, y, z in
                              ((-.015, .72, .6), (-.025, .49, .505), (.088, .38, .505), (.12, .356, .59))], .007, 10)
    m.lamps = [replace(q, at=(q.at[0], q.at[1] * k, q.at[2] + up)) for q in m.lamps]
    m.boxes = [((s[0], s[1] * k, s[2]), (a[0], a[1], a[2] + up)) for s, a in m.boxes]
    return m


# --------------------------------------------------------------------------------------------- lamps at the rear
def flash(v):
    """High on both doors: seen over the cars behind."""
    b, z = Fit(v), v.roof_z - .28
    for s, q in ((1, "L"), (-1, "R")):
        for k, y in enumerate((.60, .44)):
            flasher(b, f"flash_rear_{k + 1}.{q}", (leaf(v, z, y) - .020, s * y, z), 180, .125, .030)
    return b.done()


def work(v):
    """Over the rear doors, looking down on what is unloaded."""
    b = Fit(v)
    ys = (0.0,) if v.count == "one" else (.34, -.34)
    z = v.roof_z - .115
    x = leaf(v, z) - .045
    for y in ys:
        lamp(b, "work_rear" if not y else f"work_rear.{'L' if y > 0 else 'R'}", "work", (x, y, z), .135, .085, 180, 28, function="work", cells=(4, 2) if b.close else (2, 1), foot=0, mat="white_lamp")
        b.box("LAMP BRACKET", "black", (.10, .05, .010), (x + .075, y, z + .038), .002)
        b.box("LAMP BRACKET", "black", (.012, .05, .05), (x + .040, y, z + .020), .002, lod=2)
    return b.done()


# --------------------------------------------------------------------------------------------- on the doors
def ladder(v):
    """On the right door, hooked over the roof's edge."""
    b, m = Fit(v), "alu" if v.metal == "alu" else "bumper_black"
    y0, y1, top = -.70, -.36, v.roof_z
    zs = np.linspace(.74, top - .16, 6)
    for y in (y0, y1):
        P = [(leaf(v, z, y) - .070, y, float(z)) for z in zs]
        P += [(P[-1][0] + .008, y, top - .06), (P[-1][0] + .035, y, top + .005), (P[-1][0] + .085, y, top + .038), (P[-1][0] + .20, y, top + .042), (P[-1][0] + .30, y, top + .030), (P[-1][0] + .325, y, top - crown(y) + .004)]
        b.pipe("REAR LADDER", m, P, .0145, 12, 3, lod=0)
        for z in (.86, 1.45, top - .42):
            x = leaf(v, z, y)
            b.pipe("LADDER HOLDER", m, [(x - .070, y, z), (x + .002, y, z)], .010, 8)
            b.can("LADDER HOLDER", "black", .022, .008, (x - .008, y, z), 14, "x", lod=2)
    n = round((top - .30 - .80) / .285)
    for z in np.linspace(.82, top - .20, n + 1):
        x = leaf(v, z, -.53) - .070
        b.pipe("LADDER RUNG", m, [(x, y0, z), (x, y1, z)], .0125, 10, lod=1)
        b.box("RUNG TREAD", "black", (.020, .24, .004), (x, (y0 + y1) / 2, z + .013), 0, lod=2)
    return b.done()


MARKS = {"chevron": ("mark_red", "mark_yellow", .30), "red_white": ("mark_red", "plate_white", .20), "orange": ("orange_plate", "plate_white", .0)}


def marks(v):
    """Reflecting sheets on both doors: over their whole height, or under the windows."""
    b = Fit(v)
    stripe, ground, step_ = MARKS[v.style]
    z0, z1 = .92, (v.rear_glass[2] - .07 if v.rear_glass else v.roof_z - .27)
    ys = (.055, .765)
    if v.style == "orange":
        z0, z1 = 1.14, 1.32
    if v.how == "low" and v.style != "orange":
        z1 = min(z1, 1.32)
    if v.style == "red_white":                                      # a board at each outer edge
        ys = (.56, .765)
    n = v.pick(6, 3, 1) if z1 > 1.35 else 1
    w, h = ys[1] - ys[0], z1 - z0
    yc, zc = (ys[0] + ys[1]) / 2, (z0 + z1) / 2
    from ..kit import cross

    def lay(P, lift):
        """From the flat drawing (across, up) on to the door."""
        x = np.array([leaf(v, z + zc, y + yc) for _x, y, z in P])
        return np.stack([x - lift + np.asarray(P)[:, 0], P[:, 1] + yc, P[:, 2] + zc], 1)

    def rect(y0, y1, e0, e1):
        return cross([(y0, e0), (y1, e0), (y1, e1), (y0, e1)])
    for s in (1, -1):                                              # handle and badge stay free, on the door that has them
        holes = [(*sorted((s * y0 - yc, s * y1 - yc)), max(e0, z0) - zc, min(e1, z1) - zc) for y0, y1, e0, e1 in v.rear_free if s * (y0 + y1) > 0 and e1 > z0 and e0 < z1] if v.near else []
        zs = sorted({*(round(float(q) - zc, 5) for q in np.linspace(z0, z1, n + 1)), *(round(q, 5) for r in holes for q in r[2:])})
        zs = [q for k, q in enumerate(zs) if k == 0 or q - zs[k - 1] > 1e-3]
        for a, e in zip(zs, zs[1:]):
            row = rect(-w / 2, w / 2, a, e)
            for r in holes:
                if r[2] < (a + e) / 2 < r[3]:
                    row = row - rect(r[0], r[1], a - 1, e + 1)
            layers = [("MARK SHEET", ground, [row], -.0012, .012)]
            if v.style == "orange":
                layers.append(("MARK STRIPE", stripe, [row ^ rect(-w / 2, w / 2, -h / 2 + .022, h / 2 - .022)], -.0010, .0136))
            if step_:
                layers.append(("MARK STRIPE", stripe, [cross(o) ^ row for o in stripes(w, h, step_, -1.0)], -.0010, .0136))
            for name, mat, shapes, thick, up in layers:
                for c in shapes:
                    for q in c.to_polygons() if c.area() > 1e-4 else ():            # (a corner's sliver is no stripe)
                        if len(q) > 2:
                            p = plate(name, mat, q, FRONT, thick, 0)
                            p = laid(p, lay(p.V, up))
                            b.add(p if s > 0 else p.mirrored())
    return b.done()


def grilles(v):
    """Bars before the rear windows."""
    b = Fit(v)
    y0, y1, z0, z1 = v.rear_glass
    y0, y1, z0, z1 = y0 - .02, y1 + .02, z0 - .02, z1 + .02
    x = lambda z: leaf(v, z, .40) - .035                                                    # noqa: E731
    parts = []
    from ..kit import tube
    F = [(x(z), y, z) for y, z in ((y0, z0 + .04), (y0, z1 - .04), (y0 + .04, z1), (y1 - .07, z1), (y1 - .035, z1 - .05), (y1, z0 + .04), (y1 - .04, z0), (y0 + .04, z0))]
    parts.append(tube("WINDOW GRILLE", "black", F if v.near else F[::2], .009, v.pick(8, 5, 3), closed=True))
    n = v.pick(11, 6, 1)
    for z in np.linspace(z0, z1, n + 2)[1:-1]:
        e = y1 - .035 * (z - z0) / (z1 - z0)
        parts.append(tube("WINDOW GRILLE", "black", [(x(z), y0, z), (x(z), e, z)], .0055, v.pick(6, 4, 3)))
    if b.close:
        for y in np.linspace(y0, y1, 4)[1:-1]:
            parts.append(tube("WINDOW GRILLE", "black", [(x(z0) + .008, y, z0), (x(z1) + .008, y, z1)], .0055, 6))
        for y, z in ((y0 + .02, z0), (y1 - .03, z0), (y0 + .02, z1), (y1 - .06, z1)):
            parts.append(_box(b, "GRILLE FOOT", "black", (.040, .035, .030), (x(z) + .020, y, z), .004))
    b.pair(parts)
    return b.done()


def sensors(v):
    """Four round eyes in the bumper, a camera over the plate."""
    b = Fit(v)
    for y, x in ((.24, .0), (.62, .008)):
        for s in (1, -1):
            b.turned("PARKING SENSOR", "bumper_black", [(0, -.009), (.0125, -.009), (.0145, -.006), (.017, -.001), (.017, .02)], (x, s * y, .515), 16, "x", lod=1)
            b.turned("PARKING SENSOR", "gloss", [(0, -.0095), (.0095, -.0095), (.0095, 0)], (x, s * y, .515), 14, "x", lod=2)
    z = v.roof_z - .165
    b.box("CAMERA", "black", (.055, .085, .050), (leaf(v, z) - .030, 0, z), .010, 2, lod=0)
    b.turned("CAMERA", "gloss", [(0, -.012), (.013, -.010), (.016, 0)], (leaf(v, z) - .058, 0, z - .005), 14, "x", lod=2)
    return b.done()


def orange(v):
    """The orange plate on the left door, blank or with the two numbers of the load."""
    b = Fit(v)
    z, y, w, h = 1.075, .42, .40, .30
    x = leaf(v, z + h / 2, y) - .012
    b.box("WARNING PLATE", "black", (.004, w, h), (x, y, z), .002, lod=0)
    b.box("WARNING PLATE", "orange_plate", (.002, w - .024, h - .024), (x - .0025, y, z), 0, lod=0)
    if v.text == "numbers" and v.near:
        b.box("WARNING PLATE", "black", (.003, w - .02, .012), (x - .0032, y, z), 0)
        b.add(*letters("30", .095, (x - .0035, y, z + .070), 180, thick=.0015), *letters("1202", .095, (x - .0035, y, z - .070), 180, thick=.0015))
    for s in (1, -1):
        b.box("PLATE HOLDER", "galv", (.014, .030, .020), (x + .004, y + s * (w / 2 - .04), z - h / 2 - .004), .002, lod=2)
    return b.done()


METAL = Field("metal", "Colour", (Option("alu", "Aluminium", 3), Option("black", "Black", 3)))
MODULES = (
    Thing("step", "Step at the rear", step, weight=3, where="rear", slots=("step",), room=lambda v: .19, mass=.02, needs=(VAN,),
          fields=(Field("style", "Style", (Option("plates", "Two tread plates", 4), Option("tube", "Bent tube", 2), Option("wide", "Grating as wide as the van", 2))),)),
    Thing("towbar", "Tow bar", towbar, weight=4, where="rear", slots=("tow",), room=lambda v: .13, gives=("ball",), mass=.03),
    Thing("lift", "Lift under the floor", lift, weight=.5, where="rear", slots=("tow", "step", "low"), room=lambda v: .05, mass=.18),
    Thing("lamps", "Rear lamps", rear_lamps, weight=1, where="rear", slots=("lamps",), room=lambda v: .13, needs=(("-van", "A van has its rear lamps in its doors"),)),
    Thing("flash_rear", "Flashing lamps at the rear", flash, weight=1, where="rear", slots=("flash",), mass=.001, needs=(VAN,), asks=(*REAR, "roof_z"),
          road=lambda v: "On the road only the indicators and the hazard lamps may flash (UN R48 5.9); these are for work"),
    Thing("work_rear", "Work lamp over the rear doors", work, weight=1.5, where="rear", slots=("work",), mass=.001, needs=(VAN,), asks=(*REAR, "roof_z"),
          fields=(Field("count", "How many", (Option("one", "One", 3), Option("two", "Two", 2))),), road=lambda v: "Work lamps stay off while driving: white light to the rear means reversing (UN R48 5.10)"),
    Thing("rear_ladder", "Ladder on the rear door", ladder, weight=.8, where="rear", slots=("climb",), mass=.008, needs=(VAN, DOORS), asks=(*REAR, "roof_z"), fields=(METAL,), room=lambda v: .02),
    Thing("rear_marks", "Marks on the rear doors", marks, weight=1, where="rear", slots=("marks",), mass=.001, needs=(VAN, DOORS), asks=(*REAR, "roof_z", "rear_glass", "rear_free"),
          fields=(Field("style", "Marks", (Option("chevron", "Red and yellow", 3), Option("red_white", "Red and white boards", 2), Option("orange", "Orange and white band", 1))), Field("how", "How high", (Option("full", "The whole door", 3), Option("low", "The lower part", 2))))),
    Thing("grilles", "Bars before the rear windows", grilles, weight=1, where="rear", slots=("glass",), mass=.004, needs=(VAN, DOORS, ("rear_glass", "Bars need windows in the rear doors")), asks=(*REAR, "rear_glass")),
    Thing("sensors", "Parking sensors and camera", sensors, weight=2, where="rear", slots=("sensors",), mass=.001, needs=(VAN,), asks=(*REAR, "roof_z")),
    Thing("orange_rear", "Orange plate, dangerous goods", orange, weight=.4, where="rear", slots=("plate",), mass=.001, needs=(VAN, DOORS), asks=REAR,
          fields=(Field("text", "On it", (Option("blank", "Nothing", 3), Option("numbers", "Numbers", 1))),)),
)
