"""Recessed dials, driver information and warning lights. All readings are illustrative."""
import math

import numpy as np

from .. import kit
from .driver_controls import SHELF_DEPTH, backlight, box, cluster, disc, families, legend, mm, rod, tilt


def dial(ps, lit, y, revs, style, on):
    label = "TACHOMETER" if revs else "SPEEDOMETER"
    edge = {"work": "grey", "comfort": "rim", "show": "chrome"}[style]
    ps.append(disc(label+" BEZEL", edge, (-3, y, 0), 57, 6, n=56))
    ps.append(disc(label+" FACE", "dark", (-6, y, 0), 54, 2, n=56))

    def point(a, r, x=-7):
        return x, y+r*math.cos(a), r*math.sin(a)

    # Seven major divisions. The zero is on the lower left of either scale.
    for i, a in enumerate(np.linspace(-.22*math.pi, 1.22*math.pi, 31)):
        major = i % 5 == 0
        if not on and style != "work":
            continue
        colour = "red_hose" if revs and i >= 25 else "plate_white"
        tick = rod(label+" TICK", colour, [point(a, 42 if major else 47), point(a, 51)], 1.2 if major else .63, 6)
        (lit if colour == "plate_white" and on else ps).append(tick)
        if major:
            (lit if on else ps).append(legend(label+" SCALE", point(a, 34), str(i if revs else 4*i), 7))
    if style == "work" or on:
        (lit if on else ps).append(legend(label+" UNIT", (-7, y, -21), "x100" if revs else "km/h", 6))
        a = math.pi*(-.22+1.44*((.40 if revs else 80/120) if on else 0))
        ps.append(rod(label+" NEEDLE", "lens_red", [point(a, -10, -10), point(a, 46, -10)], [2.4, 1], 8))
        ps.append(disc(label+" HUB", "grey", (-10, y, 0), 6, 8))
    if on and style != "work":
        lit.append(rod(label+" ARC", "plate_white", [point(a, 52) for a in np.linspace(-.22*math.pi, a, 36)], 1, 6))


def make(v, style):
    x, z = cluster(v.dash)
    base = min(-66, z-86)
    start, end = x+2, min(SHELF_DEPTH, max(0, x)+62)
    ps = [box("CLUSTER PLINTH", "black", ((start+end)/2, 0, (base+z)/2), (end-start, 314, z-base), 8, 2)]
    # The hood projects past the face. The glass sits on the return inside it.
    face = [box("INSTRUMENT CASE", "interior", (24, 0, 0), (46, 393, 141), 18, 3),
            box("MASK SURROUND", v.finish, (3, 0, 0), (12, 382, 135), 5, 2),
            box("DIAL MASK", "gloss", (-3, 0, 0), (3, 373, 125), 1),
            box("CLUSTER HOOD", "black", (1, 0, 70), (84, 398, 11), 5, 3),
            box("CLUSTER LENS", "clear", (-16, 0, 0), (1.8, 374, 124), .8)]
    for s in (-1, 1):
        face.append(box("HOOD RETURN", "black", (3, s*193, 3), (64, 10, 130), 4, 2))
    lit = []
    on = v.power == "on"
    for s in (-1, 1):
        dial(face, lit, s*122, s < 0, style, on)
    if on:
        lit.extend([legend("ROAD SPEED", (-5, 0, 18), "80", 35),
                    legend("SPEED UNIT", (-5, 0, -8), "km/h", 9),
                    legend("GEAR", (-5, -44, 16), "D12", 10),
                    legend("BRAKE AIR", (-5, 0, -25), "AIR  9.2 bar", 8),
                    legend("FUEL", (-5, 36, -38), "FUEL", 8),
                    legend("CLOCK", (-5, 0, 49), "14:36", 9)])
        for k in range(10):
            face.append(box("FUEL BAR", "sign_green" if k < 7 else "grey", (-5, 10-k*7, -38), (1, 5, 8)))
        for s in (-1, 1):
            face.append(legend("TELLTALE", (-5, s*48, 48), "A" if s > 0 else "E", 9, "sign_green"))
        if style == "show":
            for s in (-1, 1):
                face.append(rod("ICE BLUE TRIM", "sign_blue", [(-7, s*68, k) for k in (-54, 54)], 1.8))
    lamps = [backlight(lit, "instruments", (x, 0, z), 370, 120)] if on else []
    ps.extend(p.moved(tilt(22), mm((x, 0, z))) for p in face+lit)
    return kit.Model(ps, lamps=lamps)


MODULES = tuple(families("instruments", make, ("dash",), display=True))
