"""Slatted lower berth and folding upper berth. The hinge is level with the top
of the pad so its rear edge clears the lining on the way up.
"""
import math

import numpy as np

from ..cab_room import repeats
from ..kit import SIDE, Door, Model, box_cage, circle, part, plate, rbox, rect, smooth, tris, tube
from .sleeper import finish, screw, sets


def pillow(x, y, z, cloth, compact):
    radius = .123 if compact else .162

    def cover(i, j, k):
        a, b = i / 6 - 1, j / 8 - 1
        crown = (1 - a*a) * (1 - b*b)
        crease = .008 * math.cos(22*b + 4*a) * abs(a)**3
        # A compressed underside lies flat across the ticking. Only the
        # turned seam and the upper cover lift at the edges.
        height = (-.010 + .008*(1-crown)**4, .029 + crease, .06 + .037*crown + crease)[k]
        return (radius*a + .006*math.sin(9*b), .24*b, height)
    V, F, _ = box_cage(13, 17, 3, cover)
    V, F = smooth(V, F, 1)
    return part("BUNK PILLOW", cloth, V + (x, y, z), tris(F), 70, "lift")


def suspension(out, ceiling, w):
    # Webbing lies beyond the mattress ends. The buckles remain with the roof
    # when the bunk swings away from its two supporting ledges.
    z = ceiling-.058
    out.append(tube("BERTH ROOF BAR", "alu", [(.58, y, z) for y in (-1.027, 1.027)], .012, 12))
    for s in (-1, 1):
        y = s*(w/2+.021)
        out.append(rbox("ROOF BAR CLIP", "grey", (.052, .042, .068), (.58, s*.92, ceiling-.035), .005, 1))
        out.append(rbox("BERTH WEBBING", "vinyl", (.041, .005, z-.066), (.58, y, (z+.066)/2), .002, 1))
        for x in (.563, .597):
            out.append(tube("WEBBING SEAM", "cloth", [(x, y-s*.0025, t) for t in (.066, z)], .0008, 5))
        out.append(rbox("BERTH BUCKLE", "steel", (.058, .017, .05), (.58, y, .056), .005, 1))
        out.append(rbox("BUCKLE TAB", "black", (.036, .005, .029), (.58, y-s*.01, .056), .002, 1))
        out.append(rbox("BERTH LEDGE", "grey", (.058, .011, .046), (.58, y, .016), .003, 1))
        out.append(rbox("LEDGE RETURN", "grey", (.058, .058, .012), (.58, y-s*.024, -.006), .003, 1))


def guard(out, front, w, top, edge):
    """Bound net stowed against the nose. Two sockets take a removable ladder."""
    end = w/2 - .25

    def cord(t, f):
        return front + .007 + .006*math.sin(math.pi*f), t*end, top - .015 - f*(.078 + .075*(1-t*t))
    for f in np.linspace(0, 1, 7):
        out.append(tube("NET BINDING" if f in (0, 1) else "NET CORD", "black",
                        [cord(t, f) for t in np.linspace(-1, 1, 19)], .006 if f in (0, 1) else .0018, 5, "lift"))
    for t in np.linspace(-1, 1, 71):
        out.append(tube("NET CORD", "black", [cord(t, f) for f in (0, .5, 1)], .0018, 5, "lift"))
    for s in (-1, 1):
        out.extend([rbox("NET STRAP", "vinyl", (.009, .042, .104), (front+.004, s*end, .065), .003, 1, "lift"),
                    rbox("NET BUCKLE", "steel", (.012, .055, .029), (front+.013, s*end, .072), .004, 1, "lift"),
                    rbox("LADDER SOCKET", edge, (.018, .055, .03), (front+.009, s*.16, .017), .004, 1, "lift"),
                    rbox("SOCKET MOUTH", "dark", (.002, .038, .016), (front+.018, s*.16, .017), .001, 1, "lift")])


def make(v, trim):
    high = v._module.slot == "in_bunk_high"
    cloth, shell, edge, pull = finish(v, trim)
    top = .122 if high else .148
    back, front = .046, v.deep - (.065 if high else .036)
    w = min(v.wide - .058, 2.00 if high else 2.08)
    x, d = (front + back)/2, front - back
    # Cap travel at the available overhead clearance, even on the first high roof.
    limit = min(80, math.degrees(math.asin(min(1., (v.clearance-top-.048)/(front+.04-back))))) if high else 45
    out = []
    for s in (-1, 1):
        y = s*(w/2 + .009)
        out.append(rbox("BERTH HINGE PLATE", "grey", (.061, .016, top), (.0435, y, top/2), .006, 1))
        # The outer edge of the bed can be wider than the flat part of
        # the lining. Turn each wall plate inwards to reach the rear bow.
        out.append(rbox("BERTH WALL FLANGE", "grey", (.009, .156, .044),
                        (.0175, y-s*.086, .071), .002, 1))
        out += screw(.022, y-s*.14, .071)
        out += screw(.074, y, .036)
        out.append(tube("BERTH HINGE PIN", "steel", [(.055, y-s*.034, top), (.055, y+s*.016, top)], .006, 10))
        # A spring plunger bears against the leaf. Its socket comes
        # under the nose exactly at the raised stop.
        rim = rect(.043, .006, .067, top+.006, .004, 3)
        face = sorted((s*w/2, s*(w/2-.012)))
        out.append(plate("BERTH HINGE LEAF", "steel", rim, SIDE, *face, node="lift",
                         holes=[circle(.055, top-.018, .0048, 12)]))
        a = math.radians(limit)
        px, pz = .055 + .018*math.sin(a), top - .018*math.cos(a)
        out.append(tube("BERTH DETENT", "zinc", [(px, s*(w/2+t), pz) for t in (0., .023)], .004, 12))
        out.append(tube("DETENT CAP", "black", [(px, s*(w/2+t), pz) for t in (.017, .024)], .007, 12))
        out.append(rbox("BUNK FRAME", shell, (.033, w, .038), (x+s*(d-.033)/2, 0, .019), .005, 1, "lift"))
        out.append(rbox("BUNK FRAME END", shell, (d-.066, .025, .038), (x, s*(w-.025)/2, .019), .004, 1, "lift"))
    n, gap = repeats(w-.05, .060, .032)
    for k in range(n):
        y = (k-(n-1)/2)*(.060+gap)
        out.append(rbox("BUNK SLAT", "wood", (d-.066, .060, .012), (x, y, .032), .002, 1, "lift"))
    if high:
        out.append(rbox("BERTH SOFFIT", "headliner", (d-.066, w-.05, .01), (x, 0, .006), .004, 1, "lift"))

    # Extra rings at the seam keep the ticking rounded while the centre sags.
    panels = round((w-.08)/.19)

    def cover(i, j, k):
        a, b = 2*i/16-1, 2*j/(panels*4)-1
        u = a*(d/2-.009)
        t = b*(w/2-.016)
        dish = .009*(1-a*a)*(1-b*b)
        channels = .005*(abs(math.cos(j*math.pi/4))**6 + abs(math.cos(i*math.pi/4))**6)
        creases = .0025*(a**6*math.cos(37*b+4*a) + b**6*math.sin(26*a-3*b))
        z = (.038, .054, top-.022, top-dish-channels-creases)[k]
        return x+u, t, z
    V, F, _ = box_cage(17, panels*4+1, 4, cover)
    V, F = smooth(V, F, 1)
    out.append(part("BUNK MATTRESS", cloth, V, tris(F), 70, "lift"))
    # Sew the transverse seams through the actual subdivided mesh.
    for j in range(1, panels):
        y = (2*j/panels-1)*(w/2-.016)
        line = V[(abs(V[:, 1]-y) < 1e-6) & (V[:, 2] > top-.019)]
        line = line[np.argsort(line[:, 0])]
        if len(line) > 2:
            out.append(tube("QUILT SEAM", "van_trim" if trim == "work" else "trim",
                            line[1:-1], .0009, 5, "lift"))
    for z in (.055, top-.018):
        ring = rect(back+.009, -w/2+.016, front-.009, w/2-.016, .034, 5)
        out.append(tube("MATTRESS PIPING", "rail_linen" if trim != "work" else "cloth",
                        [(a, b, z) for a, b in ring], .0024, 7, "lift", closed=True))
    out.append(rbox("BERTH NOSE", edge, (.007, w-.016, .020), (front+.0035, 0, .019), .003, 1, "lift"))
    if high:
        suspension(out, v.clearance, w)
        guard(out, front+.007, w, top, pull)
    else:
        compact = d < .4
        out.append(pillow(x + (.035 if compact else 0), v.hand*(w/2-.292), top,
                          "cloth" if trim == "work" else "rail_linen", compact))
        out.append(tube("BUNK LIFT LOOP", "vinyl", [(front+.005, y, z) for y, z in
                         ((-.05, .021), (-.044, .07), (0, .077), (.044, .07), (.05, .021))], .006, 8, "lift", spline=3))
    return Model(out, doors={"lift": Door((.055, 0, top), "y", limit)})


MODULES = (*sets("in_bunk_low", make, ("hand",)), *sets("in_bunk_high", make, ("clearance",)))
