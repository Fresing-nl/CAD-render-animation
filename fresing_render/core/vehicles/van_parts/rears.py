"""The rear end of the large van (task 0903c): bumpers with and without a step, a step with a tow bar; lamps with bulbs and with LED; the number plate up on the door."""
from __future__ import annotations

import math

import numpy as np

from ..kit import SIDE, FRONT, bar, join, plate, rbox, rect, revolve, rounded, tube
from ..parts import dress, lamp_box, lamp_over, number_plate, tagged
from ..slots import Part
from ..van_kit import Cut, cutter, grown_cut, through
from ._large import FITS, LV, On

GREY = "bumper_black"
SHELL = [(-1.3, .1), (1.3, .1), (1.3, .744), (.826, .744), (.826, .560), (.790, .506), (-.790, .506), (-.826, .560), (-.826, .744), (-1.3, .744)]


def bumper(v, mat):
    """The rear with its bumper cut out as the van's own is."""
    d = On(v, "rearbumper", end=None)
    s, t = d.s, d.tail
    s.gone(Cut(cutter(np.array([(t + .10, -.80), (0, -.80), (0, .80), (t + .10, .80)]), LV.TOP, 0, .36)), False)        # the flat underside
    s.cut("REAR BUMPER", Cut(cutter(np.array(SHELL), FRONT, s.B.rear - .4, t + .335)), mat, gap=.005, r=.006, depth=.024, lift=.012)
    return d


def reflectors(d, y=.60, z=.455, lift=.016):
    P, N = d.at(y, z, "back")
    p = tagged(dress(d.s.S, "REFLECTOR", "lens_red", P + N * lift, N, (.13, .038, .008), .002), "reflector.L", "face")
    d.van.pair([p], [lamp_over("reflector.L", "reflector_red", [p], (-1, 0, 0))])


def beam(d, name, mat, z, sec, wide=.82, n=25):
    """A bar right across the rear, its ends turned round to the line of the sides."""
    P, _N = d.s.line([(y, z) for y in np.linspace(-wide, wide, n if d.near else 5)], "back")
    P = np.concatenate([P[:1] + [[.052, -.070, 0]], P[:1] + [[.012, -.045, 0]], P, P[-1:] + [[.012, .045, 0]], P[-1:] + [[.052, .070, 0]]])
    d.out.append(bar(name, mat, P, sec, np.array([-1.0, 0, 0])))
    return P


def low(d, mat):
    beam(d, "REAR STEP", mat, .362, [(-.05, -.052), (.012, -.046), (.026, -.030), (.028, .030), (.018, .046), (-.05, .046)])


def smooth(mat, lower):
    def make(v):
        d = bumper(v, mat)
        low(d, lower)
        reflectors(d)
        if d.near:                                                                 # four sensors for parking
            for y in (.28, .74):
                P, N = d.at(y, .470, "back")
                u = np.cross([0, 0, 1.0], N)
                u /= np.linalg.norm(u)
                d.van.pair([revolve("PARK SENSOR", "gloss", [(0, .004), (.0105, .003), (.0125, -.006)], 18, "x").moved(np.stack([N, u, np.cross(N, u)], 1), P + N * .012)])
        return d.done()
    return make


def tread(d, x, deep, wide, z, mat="alu"):
    """A step's top: folded, pressed in rows of small teeth. ``x`` = its front edge."""
    d.out.append(rbox("REAR STEP", mat, (deep, 2 * wide, .034), (x - deep / 2, 0, z - .017), .010, 2 if d.near else 1))
    if d.near:
        L = []
        for i, a in enumerate(np.linspace(.03, deep - .025, 5 if d.close else 3)):
            for y in np.arange(-wide + .05 + .02 * (i % 2), wide - .04, .055 if d.close else .16):
                L.append(rbox("REAR STEP TREAD", "black" if mat != "alu" else "alu", (.010, .030, .005), (x - a, y, z + .001), .001, 0))
        d.out.append(join(L))
        d.out.append(rbox("REAR STEP EDGE", "black", (.008, 2 * wide - .03, .026), (x - deep - .001, 0, z - .017), .003, 1))


def deep(v):
    """A step a whole foot deep, on two brackets."""
    d = bumper(v, GREY)
    low(d, GREY)
    x = float(d.at(0, .362, "back")[0][0])
    tread(d, x + .01, .235, .74, .420)
    if d.near:
        d.van.pair([bar("REAR STEP BRACKET", "black", [(x + .10, .50, .30), (x - .02, .50, .33), (x - .20, .50, .385)], [(-.020, -.004), (.020, -.004), (.020, .004), (-.020, .004)], np.array([0, 1.0, 0]))])
    reflectors(d)
    return d.done()


BALL = (-.145, 0.0, -.142)                       # from the slot's zero: the middle of the ball


def tow(v):
    """A narrower step at each side, a galvanised beam under it, the ball in the middle, its socket for the trailer's lamps."""
    d = bumper(v, GREY)
    x = float(d.at(0, .362, "back")[0][0])
    low(d, GREY)
    c = np.array(BALL) - d.move
    if d.near:
        d.out.append(rbox("TOW BEAM", "galv", (.070, 1.16, .070), (x + .06, 0, .318), .008, 2))
        d.out.append(tube("TOW BAR", "black", through([(x + .06, 0, .318), (x - .05, 0, .306), (c[0] - .001, 0, c[2] - .078), (c[0], 0, c[2] - .050)], .02), .019, 14))
        d.out.append(revolve("TOW BALL", "chrome", [(0, .025), *[(.025 * math.sin(a), .025 * math.cos(a)) for a in np.linspace(.3, 2.45, 10)], (.0145, -.030), (.0145, -.050), (.024, -.052), (.024, -.062)], 24 if d.close else 14, "z", 40).moved(t=c))
        d.out.append(plate("TOW SOCKET PLATE", "galv", rect(.13, .268, .245, .378, .012, 3), FRONT, x - .032, x - .026, .001))
        d.out.append(revolve("TOW SOCKET", "black", [(0, .046), (.030, .046), (.034, .040), (.034, 0)], 20, "x").moved([[-1, 0, 0], [0, 1, 0], [0, 0, -1]], (x - .030, .188, .320)))
        d.out.append(rbox("TOW SOCKET", "black", (.012, .030, .012), (x - .074, .188, .356), .003, 1))
    else:
        d.out.append(rbox("TOW BAR", "black", (.16, .05, .05), (c[0] + .08, 0, c[2] - .06), .0, 0))
        d.out.append(rbox("TOW BALL", "chrome", (.05, .05, .09), (c[0], 0, c[2] - .02), .0, 0))
    for s in (1, -1):
        d.out.append(rbox("REAR STEP", "alu", (.175, .46, .034), (x - .075, s * .50, .403), .010, 2 if d.near else 1))
        if d.near:
            d.out.append(join([rbox("REAR STEP TREAD", "alu", (.010, .030, .005), (x - a, s * (.31 + .075 * k + .02 * (i % 2)), .421), .001, 0) for i, a in enumerate((.02, .065, .11, .145)) for k in range(6)]))
            d.out.append(rbox("REAR STEP BRACKET", "black", (.10, .008, .09), (x - .03, s * .42, .355), .002, 1))
    reflectors(d)
    return d.done()


# --------------------------------------------------------------------------------------------- lamps
Z0, Z1 = .757, 1.183


def lamp(v):
    d = On(v, "taillamps", end=None, pair=True)
    t = d.tail
    c = d.s.wrap([(.826, Z0 - .01), (1.3, Z0 - .01), (1.3, Z1), (.90, Z1), (.834, Z1 - .018)], rounded([(t - .5, Z0), (t + .250, Z0), (t + .250, Z1), (t - .5, Z1)], [0, .03, .03, 0], 4), True)
    return d, c


def chamber(d, c, z0, z1, nm, kind, mat, glow, inner=None):
    """One field of the cover, its lamp behind it. ``inner`` = (from y, to y) when it does not go right across."""
    t = d.tail
    band = cutter(rect(t - 1, z0 + .0015, t + 1, z1 - .0015, 0, 1), SIDE, -1.7, 1.7)(0)
    if inner:
        band = band ^ cutter(rect(inner[0], 0, inner[1], 3, 0, 1), FRONT, t - 1, t + 1)(0)
    a = grown_cut(c, -.011)
    p = d.s.S.cut("TAIL LAMP " + nm.upper(), Cut(lambda off=0.0: a.one(min(off, 0)) ^ band), mat, gap=0, r=.0015, depth=.006, lift=.004)
    p.name = "TAIL LAMP LENS"
    d.lens.append((p, f"{nm}.L", kind, glow, z0, z1))


def shut(d, c):
    """Frame and bowl round the fields, then what shines in each."""
    if d.near:
        d.s.cut("TAIL LAMP FRAME", d.left(c), "gloss", gap=.005, r=.002, depth=.014)
    g = grown_cut(c, -.008)
    d.s.sunk("TAIL LAMP BOWL", d.left(g), .060, "bezel", "bezel", (1, -.55, 0), .90, cut=False)
    for p, nm, kind, glow, z0, z1 in d.lens:
        d.out.remove(p)
        d.out.append(tagged(p, nm, "lens" if d.near else "face"))
        if d.near:
            glow(d, nm, z0, z1)
        d.lamps.append(lamp_over(nm, kind, [p], (-1, 0, 0), **({"function": "left"} if kind == "indicator" else {})))


OUT = np.array([-1.0, .55, 0]) / math.hypot(1, .55)


def bulb(d, nm, z0, z1):
    """A bulb before a stepped mirror."""
    m, h = (z0 + z1) / 2, z1 - z0
    P, _N = d.at(.900, m, "back")
    d.out.append(tagged(dress(d.s.S, "TAIL LAMP REFLECTOR", "reflector", P - OUT * .040, OUT, (.078, h * .84, .012), .012), nm, "reflector"))
    R = np.stack([OUT, np.cross([0, 0, 1.0], OUT), [0, 0, 1.0]], 1)
    r = min(.012, h * .22)
    d.out.append(tagged(revolve("TAIL LAMP SOURCE", "white_lamp", [(0, .026), (r * .6, .023), (r, .012), (r * .6, -.004), (r * .55, -.012)], 14, "x", 60).moved(R, P - OUT * .036), nm, "source"))


def guides(rows):
    """Tubes of light: ``rows`` = lines of (y, share of the field's height)."""
    def glow(d, nm, z0, z1):
        for line in rows:
            q = d.s.line(through([(y, z0 + s * (z1 - z0)) for y, s in line], .012), "back")
            d.out.append(tagged(tube("TAIL LAMP GUIDE", "white_lamp", q[0] - q[1] * .012, .0055, 8), nm, "source"))
        P, _N = d.at(.905, (z0 + z1) / 2, "back")
        d.out.append(tagged(dress(d.s.S, "TAIL LAMP REFLECTOR", "bezel", P - OUT * .036, OUT, (.070, (z1 - z0) * .8, .010), .008), nm, "reflector"))
    return glow


def eyes(n):
    """Small lenses in a row."""
    def glow(d, nm, z0, z1):
        for z in np.linspace(z0, z1, n + 2)[1:-1]:
            P, _N = d.at(.898, z, "back")
            r = min(.011, .4 * (z1 - z0) / n)
            d.out.append(tagged(dress(d.s.S, "TAIL LAMP REFLECTOR", "white_lamp", P - OUT * .020, OUT, (.046, 1.6 * r, .010), .004), nm, "source"))
    return glow


def bulbs(v):
    """Five plain fields one above the other, coloured lenses, a bulb in each."""
    d, c = lamp(v)
    d.lens = []
    for z0, z1, nm, kind, mat in ((1.098, 1.183, "stop", "stop", "lens_red"), (1.000, 1.095, "turn_rear", "indicator", "lens_amber"), (.918, .997, "reverse", "reversing", "lens_white"),
                                  (.838, .915, "tail", "tail", "lens_red"), (.757, .835, "rear_fog", "rear_fog", "lens_red")):
        chamber(d, c, z0, z1, nm, kind, mat, bulb)
    shut(d, c)
    return d.done()


def led(v):
    """A smoked cover; the tail light a frame of two uprights with a bar between them, brake light and indicator rows of small lenses inside it."""
    d, c = lamp(v)
    d.lens = []
    for z0, z1, nm, kind, mat, glow in ((1.128, 1.183, "stop", "stop", "lens_red", eyes(2)), (.930, 1.125, "tail", "tail", "lens_red", guides([[(.866, .95), (.866, .05)], [(.934, .95), (.934, .05)], [(.866, .5), (.934, .5)]])),
                                        (.858, .927, "turn_rear", "indicator", "smoke", eyes(3)), (.806, .855, "reverse", "reversing", "lens_white", eyes(2)), (.757, .803, "rear_fog", "rear_fog", "lens_red", eyes(1))):
        chamber(d, c, z0, z1, nm, kind, mat, glow)
    shut(d, c)
    return d.done()


# --------------------------------------------------------------------------------------------- the number plate
def high(v):
    """Up on the left door under the window; the recess below is closed with a panel in the van's colour."""
    d = On(v, "plateholder", end=None)
    s = d.s
    o = rounded([(.092, .532), (.658, .532), (.658, .753), (.092, .753)], .026, 3)
    P, N = d.at(.375, .64, "back")
    d.out.append(plate("PLATE COVER", "body", o, FRONT, float(P[0]) - .002, float(P[0]) + .022, .004))
    z = 1.075
    P, N = d.at(.375, z, "back")
    d.out.append(rbox("PLATE HOLDER", "black", (.014, .560, .150), P + N * .006, .006, 2 if d.near else 1))
    d.out.extend(number_plate(P + N * .013, np.array([-1.0, 0, 0])))
    Q, _N = s.line([(y, z + .082) for y in np.linspace(.110, .640, 9 if d.near else 2)], "back")
    d.out.append(bar("PLATE VISOR", "black", Q, [(-.008, -.016), (.034, -.012), (.040, -.004), (.036, .012), (.010, .018), (-.008, .018)], np.array([-1.0, 0, 0])))
    for tag, y in (("L", .505), ("R", .245)):
        p, a = lamp_box("PLATE LAMP", f"plate.{tag}", "plate", (.014, .06, .006), d.at(y, z + .082, "back")[0] + [-.026, 0, -.016], (.36, 0, -.93), .002, "white_lamp")
        d.out.append(p), d.lamps.append(a)
    return d.done()


REAR = dict(slot="rearbumper", fits=FITS)
TAIL = dict(slot="taillamps", fits=FITS, forms=("large_van_rear",))
MODULES = (
    Part("rear_plain", "Grey, without a step", smooth(GREY, GREY), **REAR, weight=5),
    Part("rear_painted", "Painted, without a step", smooth("body", GREY), **REAR, weight=3),
    Part("rear_step", "With a deep step", deep, **REAR, weight=3, mass=.012, ahead=lambda v: .14, takes=("step",)),
    Part("rear_tow", "With a step and a tow bar", tow, **REAR, weight=2, mass=.035, ahead=lambda v: .09, takes=("step", "tow", "low"), couplings=lambda v: {"ball": BALL}),
    Part("tail_bulbs", "Bulbs, coloured lenses", bulbs, **TAIL, weight=5),
    Part("tail_led", "LED", led, **TAIL, weight=2),
    Part("plate_high", "High, on the door", high, slot="plateholder", fits=FITS, weight=2),
)
