"""Removable instrument cassettes on the standard bracket. Markings always face the driver."""
from functools import partial
import math
from .. import kit
from ._front import finish, fitting
from .driver_controls import backlight, box, cluster, disc, legend, mm, rod, tilt
from .instruments import MODULES as ORIGINAL


def gauges(key, label, face, hood=44):
    return fitting("instruments", key, label, partial(make, face=face, hood=hood),
                   (finish("metal plastic lacquer", "brushed", "surround", "Surround"), ORIGINAL[0].fields[1]), ("dash",))


def dial(ps, y, z, diameter, title, mat, on):
    r = diameter/2
    ps.extend([disc(title+" RING", mat, (-6, y, z), r, 14, n=48),
               disc(title+" SCALE", "dark", (-13, y, z), r-3, 2, n=48)])
    for i in range(25):
        a = math.pi*(1.22-1.44*i/24)
        def point(d):
            return (-14.6, y-d*math.cos(a), z+d*math.sin(a))
        ps.append(rod(title+" TICK", "plate_white" if i < 21 else "red_hose",
                      [point(r*.69 if i%4 == 0 else r*.78), point(r*.86)], .7, 6))
        if i%4 == 0 and r > 30:
            ps.append(legend(title+" DIGIT", point(.56*r), str(i*5 if title == "SPEED" else i//4), 6))
    ps.append(rod(title+" POINTER", "lens_red", [(-16, y, z), (-16, y-(.49 if on else -.55)*r, z+(.64 if on else -.48)*r)], 1.4))
    ps.append(disc(title+" BUTTON", "black", (-17, y, z), 4, 4))


def make(v, face, hood):
    v = v.at(v.level, v.split)
    v.finish = v.surround
    x, z = cluster(v.dash)
    x = max(x, -46)
    z = min(z, 142)  # Keep the deepest tilted hood below the windscreen.
    base = min(-66, z-86)
    end = min(145, max(0, x)+62)
    ps = [box("CLUSTER PLINTH", "black", ((x+end)/2, 0, (base+z)/2), (end-x, 314, z-base), 8, 2)]
    group = [box("GAUGE CASE", v.finish, (19, 0, 0), (38, 394, 148), 14, 3),
             box("GAUGE MASK", "black", (0, 0, 0), (6, 386, 141), 3),
             box("GAUGE HOOD", "black", (19-hood/2, 0, 74), (38+hood, 397, 9), 4, 3)]
    lit = []
    face(group, lit, v)
    group.append(box("GAUGE GLASS", "clear", (-21, 0, 0), (2, 384, 140), 1))
    marks = [p for p in group if p.name.endswith((" TICK", " DIGIT", " POINTER"))] if v.power == "on" else []
    lamps = [backlight(lit+marks, "instruments", (x, 0, z), 360, 140)] if lit or marks else []
    ps.extend(p.moved(tilt(22), mm((x, 0, z))) for p in group+lit)
    return kit.Model(ps, lamps=lamps)
