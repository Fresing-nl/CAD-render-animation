"""On the walls, the floor and the ceiling of the load space (task 0887f). x from the front axle's middle, z = 0 the load floor."""
from __future__ import annotations

import numpy as np

from ..parts import tagged
from ..kit import rbox
from ..van_frame import Field, Option, Thing
from ._fit import Fit, laid
from ...lamps import Lamp

ROOM = ("bulkhead", "tail", "half", "half_top", "inside_high", "side_door", "door_from", "door_to")
THICK = {"ply": .012, "plastic": .012, "cooled": .055}


def wall(v, z):
    """From the middle to the wall at this height."""
    return v.half + (v.half_top - v.half) * z / v.inside_high


def stretches(v, s):
    """The wall of one side without its door's opening: [(from x, to x)]."""
    a, e = v.bulkhead - .012, v.tail + .02
    if s < 0 and v.side_door in ("right", "both") or s > 0 and v.side_door == "both":
        return [q for q in ((a, min(a, v.door_from + .03)), (max(e, v.door_to - .03), e)) if q[0] - q[1] > .12]
    return [(a, e)]


def sheet(b, name, mat, s, x0, x1, z0, z1, t, off=0.0, lod=1):
    """A board on a wall that leans in."""
    v = b.v
    if not b.shows(lod):
        return
    y0, y1 = wall(v, z0) - off, wall(v, z1) - off
    p = rbox(name, mat, (x0 - x1, t, z1 - z0), ((x0 + x1) / 2, 0, (z0 + z1) / 2), 0, 0)
    V = p.V.copy()
    V[:, 1] += y0 + (y1 - y0) * (V[:, 2] - z0) / (z1 - z0) - t / 2
    p = laid(p, V, 20)
    b.add(p if s > 0 else p.mirrored())


def lining(v):
    b, k = Fit(v), v.kind
    t, h = THICK[k], v.inside_high
    mat = {"ply": "wood", "plastic": "alu_paint", "cooled": "white_panel"}[k]
    a, e = v.bulkhead - .012, v.tail + .02
    for s in (1, -1):
        for x0, x1 in stretches(v, s):
            if k == "cooled":
                sheet(b, "LINING", mat, s, x0, x1, .0, h - .01, t)
                sheet(b, "LINING FOOT", "alu", s, x0, x1, .0, .16, .008, t, lod=1)
                continue
            for z0, z1 in ((.05, .58), (.62, 1.16), (1.20, h - .10)):
                if z1 - z0 < .15:
                    continue
                n = max(1, round((x0 - x1) / 1.25)) if b.close else 1
                for q in range(n):
                    d = (x0 - x1) / n
                    sheet(b, "LINING", mat, s, x0 - q * d - .004, x0 - (q + 1) * d + .004, z0, z1, t, .004)
                    if b.close:
                        for x in np.arange(x0 - q * d - .06, x0 - (q + 1) * d + .05, -.30):
                            for z in (z0 + .035, z1 - .035):
                                b.box("SCREW", "steel" if k == "ply" else "grey", (.012, .003, .012), (float(x), s * (wall(v, z) - t - .005), z), 0)
                if k == "plastic" and b.close:                      # pressed ribs
                    for z in np.linspace(z0 + .10, z1 - .10, 4):
                        sheet(b, "LINING RIB", mat, s, x0 - .06, x1 + .06, z - .012, z + .012, .006, .004 + t, lod=2)
    w = v.half - t
    b.box("LOAD FLOOR", "grey" if k == "cooled" else "plywood", (a - e, 2 * w - .02, .008), ((a + e) / 2, 0, .0035), 0, lod=0)
    if k == "cooled":
        b.box("LINING", mat, (a - e, 2 * (v.half_top - t) + .03, t), ((a + e) / 2, 0, h - t / 2 - .005), 0)
        for s in (1, -1) if b.close else ():
            b.box("COOL AIR DUCT", mat, (.03, .02, .02), (a - .03, s * .3, h - t - .02), 0)
        b.box("COOLER", "alu_paint", (.20, 1.00, .15), (a - .12, 0, h - t - .08), .02, 3)
        for y in (-.28, .28):
            b.can("COOLER FAN", "dark", .062, .006, (a - .226, y, h - t - .085), 20, "x")
            b.can("COOLER FAN", "black", .020, .010, (a - .230, y, h - t - .085), 12, "x", lod=2)
        for q in np.linspace(-w + .06, w - .06, 14) if b.close else ():
            b.box("FLOOR GROOVE", "black", (a - e - .02, .006, .0095), ((a + e) / 2, float(q), .0035), 0)
    b.box("FLOOR EDGE", "alu", (.045, 2 * w - .10, .012), (e + .020, 0, .005), 0)
    for s in (1, -1):
        if s < 0 and v.side_door in ("right", "both") or s > 0 and v.side_door == "both":
            p, q = min(v.door_from - .03, a), v.door_to + .03
            b.box("FLOOR EDGE", "alu", (p - q, .045, .012), ((p + q) / 2, s * (v.half - .025), .005), 0)
    return b.done()


def rails(v):
    """Rails with holes to lash a load to: two on each wall, two in the floor, straps on one of them."""
    b = Fit(v)
    for s in (1, -1):
        for x0, x1 in stretches(v, s):
            for z in (.42, 1.17):
                sheet(b, "LASHING RAIL", "alu", s, x0 - .04, x1 + .04, z - .022, z + .022, .014, .014)
                for x in np.arange(x0 - .09, x1 + .05, -.10) if b.close else ():
                    b.box("LASHING RAIL", "dark", (.026, .003, .026), (float(x), s * (wall(v, z) - .0285), z), 0)
    a, e = v.bulkhead - .05, v.tail + .10
    for y in (.52, -.52):
        b.box("FLOOR RAIL", "alu", (a - e, .045, .008), ((a + e) / 2, y, .009), 0, lod=0)
        for x in np.arange(a - .06, e + .04, -.10) if b.close else ():
            b.box("FLOOR RAIL", "dark", (.026, .024, .0015), (float(x), y, .0135), 0)
    y, x = wall(v, 1.17) - .035, e + .55                              # a strap hangs ready
    b.box("STRAP", "steel", (.050, .020, .045), (x, y, 1.17), .003)
    b.pipe("STRAP", "orange_plate", [(x, y - .02, 1.15), (x + .03, y - .035, .90), (x + .10, y - .035, .72), (x + .18, y - .035, .90), (x + .21, y - .02, 1.15)], .009, 6, 4)
    b.box("STRAP", "steel", (.050, .020, .045), (x + .21, y, 1.17), .003)
    return b.done()


def light(v):
    """Two lines of light under the ceiling, a switch by the door."""
    b, h = Fit(v), v.inside_high
    a, e = v.bulkhead - .25, v.tail + .25
    n = 2 if a - e > 2.6 else 1
    L = (a - e) / n - .12
    for s, q in ((1, "L"), (-1, "R")):
        y = s * .42
        for k in range(n):
            x = a - (k + .5) * (a - e) / n
            b.box("LOAD LIGHT", "alu", (L + .03, .050, .014), (x, y, h - .075), .003)
            name = f"load_{k + 1}.{q}"
            b.add(tagged(rbox("LOAD LIGHT", "white_lamp", (L, .036, .008), (x, y, h - .086), 0, 0), name, "face"))
            b.lamps.append(Lamp(name, "work", (x, y, h - .092), (0.0, 0.0, -1.0), L, .036, function="work", power=.35))
    b.box("SWITCH", "white_panel", (.006, .06, .09), (v.bulkhead - .020, -.55, 1.25), .003)
    return b.done()


MODULES = (
    Thing("lining", "Lining of the walls", lining, weight=3, where="inside", slots=("lining",), thick=lambda v: THICK[v.kind], asks=ROOM, mass=lambda v: .09 if v.kind == "cooled" else .045,
          fields=(Field("kind", "Lining", (Option("ply", "Wood", 4), Option("plastic", "Plastic", 3), Option("cooled", "Cooled, white panels", 1))),)),
    Thing("lashing_rails", "Lashing rails", rails, weight=2, where="inside", slots=("rails",), asks=ROOM, mass=.015),
    Thing("load_light", "Light in the load space", light, weight=2, where="inside", slots=("light",), asks=("bulkhead", "tail", "inside_high"), mass=.002),
)
