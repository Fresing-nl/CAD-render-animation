"""Front bumpers of the large van (task 0903c): grey, all painted, with a step, with a skid plate for four-wheel drive. Its own is painted above, grey below."""
from __future__ import annotations

import numpy as np

from ..kit import FRONT, TOP, bar, plate, rbox, revolve
from ..parts import number_plate
from ..slots import Part
from ..truck_frame import Mount
from ..van_kit import Cut, cutter, sym
from ._large import FITS, LV, front

GREY, BLACK = "bumper_black", "black"
BELOW = [(-.6, -.74), (.62, -.74), (.76, -.56), (.76, .56), (.62, .74), (-.6, .74)]
SLAT = [(-.030, -.010), (-.002, -.013), (.004, -.004), (.002, .008), (-.030, .004)]
SKID = sym([(0, .150), (.480, .150), (.560, .215), (.640, .345), (.520, .352), (0, .350)])
TREAD = sym([(0, .600), (.560, .600), (.585, .625), (.560, .716), (0, .718)])


def nose(v):
    d = front(v, "bumper")
    d.s.gone(Cut(cutter(BELOW, TOP, 0, .325)), False)                                    # the van's flat underside is nobody's bumper
    return d


def sensors(d, at=((.455, .498), (.800, .600)), lift=.018):
    if not d.near:
        return
    L = []
    for y, z in at:
        P, N = d.at(y, z)
        u = np.cross([0, 0, 1.0], N)
        u /= np.linalg.norm(u)
        L.append(revolve("PARK SENSOR", "gloss", [(0, .004), (.0105, .003), (.0125, -.006)], 18, "x").moved(np.stack([N, u, np.cross(N, u)], 1), P + N * lift))
    d.van.pair(L)


def vents(d, wall=BLACK):
    """The recess beside the intake, its slats; the fog lamp stands in it."""
    s = d.s
    s.sunk("BUMPER VENT", s.wrap(LV.VENT, LV.VENT_SIDE), .055, wall, "black", (-1, -.6, 0), .80, gap=.002, r=.006)
    L = []
    for z in (.405, .455, .505, .548):
        P, N = s.line([(y, z) for y in np.linspace(np.interp(z, [.38, .57], [.765, .640]), .925, 9)], "front")
        L.append(bar("VENT SLAT", "black", P - N * .010, [(-.030, -.005), (.002, -.007), (.004, .002), (-.030, .005)], N))
    d.van.pair(L)


def intake(d, slats=(.388, .428)):
    d.s.sunk("INTAKE", d.s.by("front", LV.INTAKE), .115, "black", "dark", gap=.002, r=.006)
    d.s.across("INTAKE SLAT", "black", LV.INTAKE, slats, SLAT, -.004)


def slot(d):
    d.s.sunk("BUMPER SLOT", d.s.by("front", LV.SLOT), .070, "black", "dark", gap=.002, r=.006)
    d.s.across("INTAKE SLAT", "black", LV.SLOT, (.645,), [(-.02, -.004), (0, -.004), (0, .004), (-.02, .004)], .03)


def number(d, z=.508, out=.016, mat=GREY, low=.444):
    """The panel in the intake that holds the number plate."""
    x = float(d.s.front_x(0, z)) + out
    d.out.append(plate("PLATE PANEL", mat, sym([(0, low), (.375, low), (.400, low + .011), (.440, .560), (.425, .574), (0, .577)]), FRONT, x - .055, x, .006))
    d.out.extend(number_plate(np.array([x, 0, z]), np.array([1.0, 0, 0])))


def lip(d, mat="black", z=.300, out=0.0):
    d.s.girdle("BUMPER LIP", mat, z, (d.s.B.front - .75, 0), 62, [(a + out, b) for a, b in ((-.03, -.030), (.020, -.026), (.034, -.010), (.030, .004), (.012, .012), (-.03, .012))])


def shells(d, upper, lower, up=.007, low=.018):
    d.s.cut("BUMPER", d.full(LV.UPPER), upper, gap=.005, r=.005, depth=.030, lift=up)
    d.s.cut("BUMPER LOWER", d.full(LV.LOWER), lower, gap=.005, r=.007, depth=.030, lift=low)


def plain(upper, lower):
    def make(v):
        d = nose(v)
        slot(d), intake(d), vents(d)
        shells(d, upper, lower)
        number(d), sensors(d), lip(d)
        return d.done()
    return make


def step(v):
    """A tread across the middle where the narrow slot is, with room for a foot over it: to stand on when the screen is washed."""
    d = nose(v)
    s = d.s
    s.sunk("STEP ROOM", s.by("front", TREAD), .085, "black", "black", gap=.002, r=.006)
    intake(d), vents(d)
    shells(d, "body", GREY)
    ys = np.linspace(-.565, .565, 25 if d.near else 7)
    x = s.front_x(ys, .600)
    x = np.polyval(np.polyfit(ys, x, 4), ys)
    P = np.stack([x, ys, 0 * ys + .600], 1)
    d.out.append(bar("BUMPER STEP", GREY, P, [(-.080, -.018), (.030, -.022), (.044, -.014), (.046, .008), (.036, .016), (-.080, .016)], np.array([1.0, 0, 0]), angle=30))
    if d.near:                                                                     # what the shoe holds on to
        for k, a in enumerate((-.052, -.030, -.008, .014)):
            q = P[1:-1] + [a, 0, .016]
            d.out.append(bar("STEP TREAD", "alu" if k == 3 else "black", q, [(-.005, 0), (.005, 0), (.004, .004), (-.004, .004)], np.array([1.0, 0, 0]), angle=30))
    number(d), sensors(d), lip(d)
    return d.done()


def four(v):
    """For four-wheel drive: no lip, the corners higher, a skid plate of folded aluminium under the intake, two eyes to be towed by."""
    d = nose(v)
    s = d.s
    slot(d), intake(d), vents(d)
    s.cut("SKID PLATE", s.by("front", SKID), "alu", gap=.004, r=.004, depth=.020, lift=.034)
    shells(d, "body", GREY, low=.024)
    if d.near:
        for y in (-.36, -.18, 0, .18, .36):                                        # pressed ribs, and holes the oil can run out of
            P, N = s.line([(y, z) for z in np.linspace(.290, .336, 4)], "front")
            d.out.append(bar("SKID PLATE", "alu", P + N * .034, [(-.004, -.030), (.006, -.022), (.006, .022), (-.004, .030)], N, angle=30))
        for y in (-.27, -.09, .09, .27):
            P, N = d.at(y, .300)
            d.out.append(rbox("SKID PLATE HOLE", "dark", (.003, .070, .018), P + N * .035, .001, 1))
    L = []
    P, N = d.at(.500, .400)
    a = np.linspace(-np.pi / 2, np.pi / 2, 13 if d.near else 5)
    eye = [[P[0] - .03, .500, .372]] + [[P[0] + .030 + .030 * np.cos(q), .500, .400 + .028 * np.sin(q)] for q in a] + [[P[0] - .03, .500, .428]]
    from ..kit import tube
    L.append(tube("TOW EYE", "red_hose", eye, .0085, 10 if d.near else 5))
    d.van.pair(L)
    number(d), sensors(d)
    return d.done()


KIT = dict(slot="bumper", fits=FITS)
MOUNT = lambda x: (lambda v: {"bumper": Mount((x, 0.0, -.05), (1.0, 0.0, 0.0), .925, .25)})                                      # noqa: E731
MODULES = (
    Part("bumper_grey", "Grey", plain(GREY, GREY), **KIT, weight=8),
    Part("bumper_painted", "Painted all over", plain("body", "body"), **KIT, weight=4),
    Part("bumper_step", "With a step", step, **KIT, weight=2, ahead=lambda v: .02, mounts=MOUNT(.055)),
    Part("bumper_four", "With a skid plate, for four-wheel drive", four, **KIT, weight=1.5, mass=.012, ahead=lambda v: .0, gives=("towing_eye",), mounts=MOUNT(.045)),
)
