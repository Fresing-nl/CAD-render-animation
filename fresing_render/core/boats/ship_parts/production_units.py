"""0890e5 · repeated fabrication. All centres are above the local skid or grating except pipe fittings."""
import math

import manifold3d as m3
import numpy as np

from .. import dredge_gear as D, ship_lifeboat, steel_house as S
from ..production import Drawing, angles
from ..ship_frame import Number, Unit


def unit(key, label, draw, *fields, limits=(4500, 1000, 100)):
    def make(v):
        g = Drawing(v)
        draw(g, v)
        return g.model()
    return Unit(key, label, make, fields=fields, limits=limits)


def frame(g, v):
    x, y = v.span / 2, v.width / 2
    for i in (-x, 0, x):
        for j in (-y, y):
            g.parts.append(D.beam("STOOL", "ochre", (i, j, 0), (i, j, v.rise - 1), 1.5, 1.5, w1=.95, h1=.95))
            g.box("SHIM", "black", (i, j, v.rise - .96), (1.15, 1.15, .08))
            g.box("STANCHION", "signal", (i, j, v.rise + v.height / 2), (.32, .38, v.height))
            if v.close:
                for t in (-.175, .175):
                    g.box("I FLANGE", "yellow", (i + t, j, v.rise + v.height / 2), (.045, .51, v.height))
                g.box("SHOE", "steel", (i, j, .06), (1.7, 1.7, .12))
        g.box("CROSS GIRDER", "yellow", (i, 0, v.rise - .55), (.6, 2 * y + .55, 1))
    g.box("GRATING", "louvre", (0, 0, v.rise - .08), (2 * x + .5, 2 * y + .5, .16))
    for k in range(int(v.height / 6) + 1):
        z = v.rise + 6 * k
        for s in (-1, 1):
            g.box("EDGE BEAM", "signal", (0, s * y, z - .24), (2 * x + .48, .35, .48))
            g.box("TIE", "signal", (s * x, 0, z - .2), (.35, 2 * y, .4))
            if k:
                for i in (-1, 1):
                    a, b = (0, s * y, z - 6), (x * i, s * y, z)
                    g.rod("DIAGONAL", "white", a, b, .115, 8)
                    if v.close:
                        g.box("GUSSET", "yellow", b, (.8, .41, .85))
                g.box("SIDE WALK", "louvre", (0, s * (y + .57), z - .06), (2 * x + .45, 1.15, .12))
    if v.close:
        for i in np.arange(-x, x, 1.2):
            g.box("GRID ANGLE", "steel", (i, 0, v.rise + .012), (.045, 2 * y, .025))
        for i in (-.85 * x, .85 * x):
            g.box("BATTEN", "tube_light", (i, 0, v.rise + 5.73), (.12, 1.2, .14))


def drum(g, v):
    r, x = v.radius, v.span / 2
    z = r + .94
    g.rod("SEPARATOR", "silver", (-x, 0, z), (x, 0, z), r, 40)
    for s in (-1, 1):
        # Elliptical spun caps. Cradle and liner share the barrel's centre of curvature.
        a = np.linspace(0, math.pi / 2, v.pick(10, 4, 2))
        for u, w in zip(a, a[1:]):
            g.rod("DISHED END", "silver", (s * (x + .5 * r * math.sin(u)), 0, z),
                  (s * (x + .5 * r * math.sin(w)), 0, z), r * math.cos(u), 40, r2=max(.01, r * math.cos(w)))
        q = s * .69 * x
        for j, (h, mat) in enumerate(((0, "signal"), (.08, "worn"))):
            half = .33 if not j else .42
            seat = m3.CrossSection.square((2 * .88 * r, z - .53 * r)).translate((-.88 * r, 0))
            outer = m3.CrossSection.circle(r + .09, 64).translate((0, z))
            inner = m3.CrossSection.circle(r + .009, 64).translate((0, z))
            shape = seat - outer if not j else (seat ^ outer) - inner
            g.parts.append(D.swept("SADDLE" if not j else "LINER", mat, shape, q - half, q + half))
        g.box("SADDLE FOOT", "steel", (q, 0, .07), (.97, r * 2, .14))
        q += .53 * s
        g.rod("BAND", "white", (q - .065, 0, z), (q + .065, 0, z), r + .022, 40)
    if v.close:
        for s in (-1, 1):
            g.rod("MANWAY", "silver", (0, s * (r - .08), z), (0, s * (r + .3), z), .32, 24)
            g.rod("BLIND", "steel", (0, s * (r + .3), z), (0, s * (r + .39), z), .42, 24)
            for a in angles(12):
                x0 = .366 * math.cos(a)
                z0 = z + .366 * math.sin(a)
                g.rod("STUD", "bronze", (x0, s * (r + .39), z0), (x0, s * (r + .44), z0), .032, 6)
            g.run("LEVEL GLASS", [(1, s * r * .8, z + dz * .55 * r) if i in (0, 3) else
                                  (1, s * (r + .32), z + dz * .55 * r) for i, dz in enumerate((-1, -1, 1, 1))], .045, "steel")


def valve(g, v):
    for s in (-1, 1):
        for x in (.42, .51):
            g.rod("FLANGE", "steel", (s * x, 0, 0), (s * (x + .075), 0, 0), .34, 24)
        if v.close:
            for a in angles(10):
                y, z = .28 * math.cos(a), .28 * math.sin(a)
                g.rod("FLANGE STUD", "worn", (s * .38, y, z), (s * .62, y, z), .026, 6)
    g.rod("VALVE BODY", "steel_blue", (-.41, 0, 0), (.41, 0, 0), .285, 24)
    g.post("BONNET", "steel_blue", 0, 0, .1, .52, .18)
    g.post("STEM", "chrome", 0, 0, .52, .92, .045)
    g.ring("HANDWHEEL", "red", 0, 0, .92, .31, .035)
    for a in angles(5):
        g.rod("SPOKE", "red", (0, 0, .92), (.31 * math.cos(a), .31 * math.sin(a), .92), .018, 6)


def motor(g, v):
    g.box("SKID", "worn", (0, 0, .1), (3.4, 1.4, .2))
    g.box("MOTOR FEET", "steel_blue", (-.55, 0, .35), (1.4, .68, .3))
    for x, b, r, mat in ((-1.6, -.2, .42, "steel_blue"), (-.2, .48, .28, "yellow"), (.48, 1.2, .56, "box_blue"), (1.2, 1.65, .21, "steel")):
        g.rod("PUMP DRIVE", mat, (x, 0, .84), (b, 0, .84), r, 24)
    g.post("DELIVERY", "steel_blue", .84, 0, 1.1, 1.65, .16)
    if v.close:
        for a in angles(18):
            y, z = .42 * math.cos(a), .84 + .42 * math.sin(a)
            g.rod("FIN", "steel_blue", (-1.48, y, z), (-.33, y, z), .035, 6)
        g.box("JUNCTION BOX", "night_blue", (-.8, 0, 1.35), (.54, .38, .25), .025)


def boat(g, v):
    m = D.about((0, 1, 0), 35)
    for part in ship_lifeboat.boat(10.5):
        if part.name != "LIFEBOAT HANDLE":
            g.parts.append(part.moved(m, (0, 0, 0)))
    if v.close:
        shell = ship_lifeboat.Body(10.5)
        for t in (-.12, .34):
            a = shell.at(t * 10.5, 0)
            g.rod("SPRAY SOCKET", "steel", m @ (a - [0, 0, .05]), m @ (a + [0, 0, .084]), .047)
        for s in (-1, 1):
            for x in (.21, 2.4675):
                a = shell.at(x, 68) * (1, s, 1)
                for k in (-.14, .14):
                    g.rod("HANDLE END", "steel", m @ (a + [k, -.08 * s, 0]), m @ (a + [k, .16 * s, 0]), .02)
                g.rod("GRAB", "steel", m @ (a + [-.14, .16 * s, 0]), m @ (a + [.14, .16 * s, 0]), .02)
    for s in (-1, 1):
        def at(x, z):
            return m @ (x, s * .95, z)
        g.beam("LAUNCH RAIL", "yellow", at(-5.4, -1.84), at(5.5, -1.84), .24, .45)
        g.beam("RUNNER", "black", at(-5.4, -1.55), at(5.5, -1.55), .22, .13)
        g.beam("SKID", "worn", at(-2.2, -1.41), at(2.2, -1.41), .18, .16)
        g.beam("CORBEL", "upper", at(5, -1.99), (-6, s * .95, -9), .45)
        g.beam("UPRIGHT", "upper", (-6, s * .95, -9), at(-5, -1.99), .4)
        g.beam("TIE", "upper", (-6, s * .95, -9), at(-.5, -1.99), .25)


def cooler(g, v):
    g.box("BUNDLE", "louvre", (0, 0, .5), (9, 5, 1))
    for i in (-2.23, 2.23):
        g.post("FAN WELL", "black", i, 0, 1, 1.03, 2)
        g.ring("FAN RIM", "silver", i, 0, 1.23, 2, .12)
        g.post("BOSS", "steel", i, 0, 1, 1.38, .34)
        for a in angles(8):
            g.beam("BLADE", "alu", (i, 0, 1.2), (i + 1.85 * math.cos(a), 1.85 * math.sin(a), 1.2), .21, .11)
        if v.close:
            for t in np.arange(-1.9, 2, .16):
                w = math.sqrt(4 - t * t)
                g.rod("FAN GUARD", "steel", (i - w, t, 1.4), (i + w, t, 1.4), .016, 5)


def stairs(g, v):
    for x, y, z, s in ((-2.34, -.58, 0, 1), (2.34, .58, 3, -1)):
        g.parts += S.stairs(x, y, z, 3, way=s, run=4.68, w=1)
        g.box("LANDING", "louvre", (-x + .6 * s, 0, z + 2.92), (1.2, 2.32, .16))


def cleaning(g, v):
    """Two parallel filters with common inlet and outlet, fitted to the upper walk."""
    g.box("DRAIN TRAY", "louvre", (0, 0, -.09), (10.4, 4.65, .18))
    for s in (-1, 1):
        g.box("SKID", "signal", (0, 2.2 * s, -.32), (10.4, .18, .46))
        g.rod("FILTER", "white", (-3.5, 1.05 * s, 1.65), (3.5, 1.05 * s, 1.65), .77, 24)
        for t in (-1, 1):
            g.rod("HEAD RING", "steel_blue", (3.38 * t, 1.05 * s, 1.65), (3.62 * t, 1.05 * s, 1.65), .85, 24)
            g.box("SUPPORT", "yellow", (2.6 * t, 1.05 * s, .52), (.28, 1.32, 1.04))
            g.run("FILTER PIPE", [(3.62 * t, 1.05 * s, 1.65), (4.38 * t, 1.05 * s, 1.65), (4.38 * t, 0, 1.65)], .17)
            if v.close:
                for a in angles(10):
                    y, z = 1.05 * s + .79 * math.sin(a), 1.65 + .79 * math.cos(a)
                    g.rod("STUD", "bronze", (t * 3.62, y, z), (t * 3.7, y, z), .041, 6)
        g.post("VALVE", "steel_blue", 4.38 * s, 0, 1.65, 2.74, .18)
        g.post("ACTUATOR", "red", 4.38 * s, 0, 2.74, 3.12, .35)


MODULES = (
    unit("duplex_filters", "Twin filters", cleaning),
    unit("bay_frame", "Process frame", frame, Number("span", "Span", 10, 36, .01), Number("width", "Width", 3, 42, .01),
         Number("rise", "Rise", 2, 6, .01), Number("height", "Height", 6, 24, 6), limits=(4500, 1400, 180)),
    unit("separator", "Separator on saddles", drum, Number("span", "Straight length", 2, 22, .01), Number("radius", "Radius", .5, 3, .01)),
    unit("line_valve", "Isolation valve", valve),
    unit("oil_pump", "Pump and drive", motor),
    unit("rescue_slide", "Escape boat on slide", boat, limits=(28000, 3800, 350)),
    unit("air_cooler", "Air cooler", cooler),
    unit("switchback", "Stairs and landings", stairs, limits=(4200, 2100, 100)),
)
