"""Bumpers, lamps and grilles of the large van of ten years ago (task 0887d). Its own: a grey bumper with fog lamps, two bowls one over the other, a grille like a ladder."""
from __future__ import annotations

import numpy as np

from ..kit import FRONT, bar, circle, cross, plate, prism, rbox, revolve, rounded, solid
from ..parts import bowl, fr_badge, lamp_over, number_plate, round_lamp, tagged
from ..slots import Part
from ..truck_frame import Mount
from ..van_kit import Cut, cutter, grown, through
from ..vans_new import large_old as LV
from ._sheet import SIDE, On

FITS = ("large_old",)
SLAT = [(-.030, -.008), (-.002, -.010), (.004, -.003), (.002, .006), (-.030, .003)]
OUTER = [(1.3, .1), (1.3, .700), (.944, .701), (.880, .728), (.800, .748), (.430, .757), (.372, .757), (.372, .10)]          # the van's own joint round its bumper, seen from the side


def nose(v, slot, pair=False):
    """The nose with what lies round bumper, lamps and grille already out of it."""
    d = On("large_old", v, slot, pair=pair)
    s = d.s
    s.gone(Cut(cutter(LV.opening(0), SIDE, .52, 1.7), True), False)
    if slot != "headlamps":
        d.take(s.wrap(LV.LAMP, LV.LAMP_SIDE))
    if slot != "grille":
        d.take(s.by("front", LV.GRILLE), .004, .004)
    d.take(LV.bonnet(s), .0045, .004)
    return d


# --------------------------------------------------------------------------------------------- bumpers
def _full(o):
    return Cut(cutter(np.asarray(o, float), SIDE, -1.7, 1.7))


def _middle(d, frame="bumper_black"):
    """Intake, the plate on its panel."""
    s = d.s
    s.sunk("INTAKE", s.by("front", LV.INTAKE), .100, "black", "dark", gap=.002, r=.008)
    s.across("INTAKE SLAT", "black", LV.INTAKE, (.592, .624, .656), SLAT, .020)
    x = float(s.front_x(0, .46)) + .016
    d.out.append(plate("BUMPER PLATE", frame, rounded([(-.285, .396), (.285, .396), (.285, .524), (-.285, .524)], .010, 3), FRONT, x - .055, x, .005))
    d.out.extend(number_plate(np.array([x, 0, .460]), np.array([1.0, 0, 0])))


def _fog(d):
    L = []
    P, N = d.at(.757, .608)
    n = N * [1, .35, 0]
    n /= np.linalg.norm(n)
    M = np.stack([n, np.cross([0, 0, 1.0], n), [0, 0, 1.0]], 1)
    lens = tagged(revolve("FOG LAMP", "lens_white", [(0, .016), (.020, .014), (.034, .008), (.040, 0), (.040, -.010)], 28 if d.near else 10, "x"), "fog.L", "face").moved(M, P - n * .022)
    L.append(lens)
    if d.near:
        L.append(revolve("FOG LAMP RING", "gloss", [(.041, -.012), (.041, .006), (.045, .010), (.050, .006), (.050, -.012)], 28, "x").moved(M, P - n * .022))
    d.van.pair(L, [lamp_over("fog.L", "front_fog", [lens], (1, 0, 0))])


def painted(v):
    """In the van's colour down to the number plate, grey below it; the fog lamps stay."""
    d = nose(v, "bumper")
    s = d.s
    _middle(d)
    s.sunk("BUMPER BOX", s.by("pair", LV.BOX), .034, "black", "black", gap=.002, r=.005)
    s.cut("BUMPER LOWER", Cut(lambda off=0.0, a=_full(OUTER), b=cutter([(1.3, .1), (1.3, .420), (.80, .432), (.37, .470), (.2, .470), (.2, .1)], SIDE, -1.7, 1.7): a.one(off) ^ b(off)), "bumper_black", gap=.003, r=.005, depth=.026, lift=.014)
    s.cut("FRONT BUMPER", _full(OUTER), "body", gap=.005, r=.005, depth=.030, lift=.010)
    _fog(d)
    return d.done()


def plain(v):
    """All grey, no fog lamps: a step in each corner to reach the screen, a bright tube along the lower edge."""
    d = nose(v, "bumper")
    s = d.s
    _middle(d)
    s.sunk("BUMPER STEP", s.by("pair", rounded([(.560, .560), (.835, .560), (.822, .672), (.572, .672)], .020, 4)), .055, "black", "bumper_black", gap=.002, r=.006)
    if d.near:
        for y in (.60, .65, .70, .75, .80):
            P, _N = d.at(y, .566)
            q = rbox("BUMPER STEP TREAD", "alu", (.040, .014, .005), P + [-.030, 0, .002], .002, 0)
            d.out += [q, q.mirrored()]
    s.cut("FRONT BUMPER", _full(OUTER), "bumper_black", gap=.005, r=.006, depth=.030, lift=.012)
    s.girdle("BUMPER TUBE", "chrome", .392, (.10, 0), 44, [(.030 + .021 * np.cos(a), .021 * np.sin(a)) for a in np.linspace(-np.pi, np.pi, 11 if d.near else 6)[:-1]], n=41, far=7)
    return d.done()


# --------------------------------------------------------------------------------------------- lamps
def shell(d, holes, trim, inside):
    """Cover, bowl and the plate in it; ``holes`` = outlines in the plate one looks through."""
    s = d.s
    c = d.left(s.wrap(LV.LAMP, LV.LAMP_SIDE))
    s.cut("HEAD LAMP COVER", c, "clear", gap=.005, r=.002, depth=.010, lift=-.001)
    s.sunk("HEAD LAMP", c, .130, inside, inside, (-1, -.30, 0), .86, cut=False)
    if d.near:
        room, eyes = s.wrap(grown(LV.LAMP, -.004), grown(LV.LAMP_SIDE, -.004)), None
        for o in holes:
            q = cutter(np.asarray(o, float), FRONT, 0, 1.3)(0)
            eyes = q if eyes is None else eyes + q
        s.inset("HEAD LAMP TRIM", trim, Cut(lambda off=0.0: room.one(off) - eyes), .024, .040)


def ribbon(d, nm, kind, yz, high, back, mat, fn="", tag="DAY LIGHT", frame="chrome"):
    """A flat guide of light let into the plate."""
    P, N = d.s.line(yz if d.near else yz[::max(1, len(yz) - 1)], "front")
    b = high / 2 if d.near else max(high / 2, .010)
    if d.near and frame:
        d.out.append(bar("HEAD LAMP MASK", frame, P - N * back, [(-.010, -b - .003), (.0015, -b - .003), (.0015, b + .003), (-.010, b + .003)], N))
    g = tagged(bar(tag, mat, P - N * back, [(-.006, -b), (.004, -b), (.0055, -.5 * b), (.0055, .5 * b), (.004, b), (-.006, b)], N), nm, "source" if d.near else "face")
    d.out.append(g), d.lamps.append(lamp_over(nm, kind, [g], function=fn))


def eye(d, nm, kind, y, z, r, back):
    c = d.at(y, z)[0] - [back, 0, 0]
    d.out += bowl("HEAD LAMP", nm, c, r, .75 * r, 1, True)
    d.lamps.append(round_lamp(nm, kind, c, r))
    if d.near:
        n = 40 if d.close else 20
        d.out.append(solid("HEAD LAMP MASK", "chrome", prism(cross(circle(y, z, r + .010, n)) - cross(circle(y, z, r + .001, n)), FRONT, c[0] - .012, c[0] + .010), 40))


def first(v):
    """As in its first years: a bright housing, one large bowl, a small one over it, the amber lamp in the upper corner."""
    d = nose(v, "headlamps", pair=True)
    low, high = (.760, .935, .076), (.752, 1.082, .044)
    turn = through([(.800, 1.150), (.835, 1.160), (.868, 1.176)], .02)
    shell(d, [circle(y, z, r + .010, 40) for y, z, r in (low, high)], "alu_paint", "reflector")
    eye(d, "dipped.L", "dipped", *low, .040), eye(d, "main.L", "main", *high, .040)
    ribbon(d, "turn_front.L", "indicator", turn, .052, .016, "lens_amber", "left", "INDICATOR", "")
    ribbon(d, "position.L", "front_position", [(.690, .846), (.76, .845), (.825, .845)], .012, .014, "white_lamp", tag="POSITION LAMP")
    return d.done()


def dark(v):
    """Dark inside, two equal lenses, under them a row of six small lights for the day."""
    d = nose(v, "headlamps", pair=True)
    a, b = (.765, .962, .050), (.788, 1.092, .046)
    shell(d, [circle(y, z, r + .010, 40) for y, z, r in (a, b)], "gloss", "bezel")
    eye(d, "dipped.L", "dipped", *a, .034), eye(d, "main.L", "main", *b, .036)
    for k in range(6 if d.near else 2):                                                                  # from afar two longer ones
        w = .020 if d.near else .070
        y = (.688 + .027 * k) if d.near else (.715 + .078 * k)
        ribbon(d, f"drl_{k}.L", "daytime", [(y - w / 2, .864 - .001 * k), (y, .864 - .001 * k), (y + w / 2, .864 - .001 * k)], .016, .014, "white_lamp", frame="chrome" if d.close else "")
    ribbon(d, "position.L", "front_position", [(.690, .842), (.76, .840), (.828, .840)], .006, .014, "white_lamp", tag="POSITION LAMP", frame="")
    ribbon(d, "turn_front.L", "indicator", through([(.690, .905), (.698, .980), (.708, 1.050)], .02), .020, .016, "lens_amber", "left", "INDICATOR")
    return d.done()


# --------------------------------------------------------------------------------------------- grilles
G = LV.GRILLE


def _hole(d):
    d.s.sunk("GRILLE", d.s.by("front", G), .100, "black", "dark", gap=.004, r=.004)


def _frame(d, mat, wide=.018, out=.007):
    P, N = d.s.ring(G, "front", 110 if d.close else 36)
    d.out.append(bar("GRILLE FRAME", mat, P, [(-.055, -.002), (.004, -.002), (out, .003), (out - .001, wide - .004), (-.003, wide), (-.055, .010)], N, closed=True))


def _badge(d):
    P, _N = d.at(0, .923)
    n = np.array([1.0, 0, .17]) / np.hypot(1, .17)
    if d.near:
        d.out.append(revolve("GRILLE BADGE FOOT", "black", [(0, .016), (.056, .016), (.062, .012), (.064, 0)], 28, "x").moved(np.stack([n, [0, 1.0, 0], np.cross(n, [0, 1.0, 0])], 1), P - n * .006))
    d.out.extend(fr_badge(P + n * .012, n, .105, d.close))


def blades(v):
    """Five lying blades of satin grey in a frame of the same."""
    d = nose(v, "grille")
    _hole(d)
    d.s.across("GRILLE BLADE", "alu_paint", G, [.822, .870, .918, .966, 1.014, 1.056][:5], [(-.046, -.006), (-.006, -.013), (.004, -.009), (.006, .004), (-.002, .011), (-.046, .006)], .006)
    if d.near:
        _frame(d, "alu_paint", .022, .009)
    _badge(d)
    return d.done()


def chrome(v):
    """Two broad black ribs with a bright line on each, a bright edge below the bonnet."""
    d = nose(v, "grille")
    _hole(d)
    s = d.s
    rib = [(-.050, -.018), (-.008, -.026), (.004, -.018), (.007, .008), (-.002, .022), (-.050, .016)]
    s.across("GRILLE RIB", "gloss", G, (.868, .978), rib, .004)
    s.across("GRILLE LINE", "chrome", G, (.862, .972), [(-.004, -.0055), (.003, -.0055), (.005, 0), (.003, .0055), (-.004, .0055)], -.004, short=.012)
    s.upright("GRILLE FIN", "black", grown(G, -.010), [k * .042 for k in range(-14, 15)] if d.close else [k * .084 for k in range(-7, 8)], [(-.022, -.0035), (.0, -.002), (.0, .002), (-.022, .0035)], .040)
    if d.near:
        P, N = s.line(through([(-.640, 1.092), (-.548, 1.074), (-.300, 1.0665), (0, 1.065), (.300, 1.0665), (.548, 1.074), (.640, 1.092)], .04), "front")
        d.out.append(bar("GRILLE EDGE", "chrome", P, [(-.020, -.008), (.004, -.008), (.007, -.002), (.004, .005), (-.020, .005)], N))
        _frame(d, "black")
    _badge(d)
    return d.done()


KIT = dict(fits=FITS)
MODULES = (
    Part("lold_bumper_painted", "Painted", painted, slot="bumper", **KIT, weight=4),
    Part("lold_bumper_step", "Grey with steps, no fog lamps", plain, slot="bumper", **KIT, weight=5, mounts=lambda v: {"bumper": Mount((.045, 0.0, .023), (1.0, 0.0, 0.0), .92, .25)}, ahead=lambda v: .035),
    Part("lold_lamps_first", "As in its first years", first, slot="headlamps", forms=("van_large_old",), **KIT, weight=6),
    Part("lold_lamps_dark", "Dark, with a row of lights", dark, slot="headlamps", forms=("van_large_old",), **KIT, weight=3),
    Part("lold_grille_blades", "Five grey blades", blades, slot="grille", forms=("van_large_old",), **KIT, weight=6),
    Part("lold_grille_chrome", "Bright lines", chrome, slot="grille", forms=("van_large_old",), **KIT, weight=3),
)
