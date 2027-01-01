"""Pack on a skid. Local x is from the alternator or transmission towards the radiator."""
import math

import numpy as np

from ..kit import Door, rect
from ._steel import BED, GREY, STEEL, TOP, Bench, rbox, revolve, slab, tube


def line(b, name, mat, points, radius):
    """Hose with ferrules and a clip on the straight part of each long run."""
    p = np.array(points, float)
    b.add(tube(name, mat, p, radius, 10))
    for a, end in ((p[0], p[1]), (p[-1], p[-2])):
        v = (end-a) / np.linalg.norm(end-a)
        b.add(tube("FERRULE", "steel", [a, a+v*radius*2.7], radius*1.35, 8))
    for a, end in zip(p, p[1:]):
        n = math.ceil(np.linalg.norm(end-a)/.76)
        for k in range(1, n):
            mid = a+(end-a)*k/n
            b.add(tube("SADDLE CLIP", "galv", [mid-.015*(end-a), mid+.015*(end-a)], radius+.006, 10))


def package(b, at, length, width, height, port=False):
    """Cooler at the grille, tank at the far side, filter bank under the lid."""
    q = Bench(b.v)
    x, y, h = length/2, width/2, height
    q.block("SKID", GREY, (length, width, .06), (0, 0, .03))
    for s in (-1, 1):
        for end in (-1, 1):
            q.block("PLANT POST", BED, (.062, .062, h-.06), (end*(x-.031), s*(y-.031), h/2+.03))
        q.block("UPPER SILL", BED, (length-.124, .055, .065), (0, s*(y-.031), h-.033))
        q.block("ENGINE BEARER", GREY, (length-.25, .085, .12), (0, s*.246, .12))
        for end in (-1, 1):
            q.block("ISOLATOR", "rubber", (.20, .14, .06), (end*.34, s*.246, .21))
        q.block("SUMP COVER", BED, (length-.13, .026, .18), (0, s*(y-.022), .155), .006)
        for i in range(4):
            w = (length-.13)/4
            xx = (i-1.5)*w
            q.block("SIDE SKIN", BED, (w-.005, .012, h-.32), (xx, s*(y-.006), (h+.18)/2), .005)
            q.block("INNER SHEET", GREY, (w-.012, .008, h-.34), (xx, s*(y-.027), (h+.18)/2), .003)
            for e in (-1, 1):
                q.block("FOLDED EDGE", BED, (.012, .012, h-.33), (xx+e*(w/2-.009), s*(y-.017), (h+.18)/2), .002)
            for j in range(5):
                q.block("PRESSED FLUTE", BED, (.026, .018, h-.45), (xx+(j-2)*w*.16, s*y, (h+.18)/2), .008)
    # Opposite end vents, continuous air gap across the top of the engine.
    for side in (-1, 1):
        for z in np.arange(.09, h-.035, .044):
            q.add(rbox("LOUVRE", "panel_grey", (.046, width-.124, .009), (0, 0, 0), .003, 1)
                  .moved([[.866, 0, -.5], [0, 1, 0], [.5, 0, .866]], (side*(x-.026), 0, z)))
        for dy in (-.58, 0, .58):
            q.block("GRILLE STILE", GREY, (.022, .025, h-.06), (side*(x-.058), dy, (h+.06)/2))
    q.block("CRANKCASE", "castiron", (1.0, .60, .40), (-.034, 0, .44), .048)
    for i in range(6):
        xx = -.42+i*.153
        q.block("CYLINDER HEAD", "steel", (.143, .55, .136), (xx, 0, .70), .017)
        q.block("VALVE COVER", "castiron", (.135, .39, .062), (xx, 0, .798))
        q.add(tube("INJECTOR PIPE", "steel", [(xx, -.31, .60), (xx, -.31, .75), (xx, -.19, .78)], .009))
    q.add(tube("FUEL RAIL", GREY, [(-.45, -.31, .60), (.39, -.31, .60)], .019))
    for name, a, end, r, mat in (
            ("BELL HOUSING", -.53, -.64, .29, STEEL),
            ("GENERATOR" if port else "GEARBOX", -.64, -x+.14, .26, "castiron"),
            ("FAN MOTOR", x-.49, x-.352, .104, STEEL)):
        q.add(tube(name, mat, [(a, 0, .47), (end, 0, .47)], r, 32))
    for xx in np.arange(-x+.17, -.66, .05):
        q.add(tube("COOLING FIN", GREY, [(xx, 0, .47), (xx+.015, 0, .47)], .271, 24))
    q.block("RADIATOR", "black", (.105, 1.14, .86), (x-.145, 0, .50))
    for j in range(-23, 24):
        q.block("COOLER FIN", "alu", (.009, .004, .79), (x-.089, j*.023, .50), .001, 1)
    q.add(tube("FAN HUB", GREY, [(x-.352, 0, .47), (x-.281, 0, .47)], .11, 32))
    for i in range(9):
        a = i*math.tau/9
        c, s = math.cos(a), math.sin(a)
        q.add(rbox("FAN BLADE", "panel_grey", (.037, .276, .088), (0, .242, 0), .018, 2)
              .moved([[1, 0, 0], [0, c, -s], [0, s, c]], (x-.31, 0, .47)))
    q.block("HYDRAULIC TANK", GREY, (.82, .35, .76), (-.51, .625, .44), .035)
    q.block("FUEL TANK", "panel_grey", (.68, .33, .72), (-.60, -.62, .42), .04)
    for s in (-1, 1):
        q.add(tube("FILLER", "black", [(-.66, s*.60, .76), (-.66, s*.60, .88)], .07, 16))
    q.add(tube("PUMP", "castiron", [(-.82, -.16, .40), (-.82, -.44, .40)], .098, 20))
    for i in range(3):
        xx = -.085+i*.171
        q.add(tube("FILTER", "plate_white", [(xx, -.48, .33), (xx, -.48, .704)], .071, 20))
    q.block("FILTER HEAD", GREY, (.51, .17, .082), (.09, -.48, .73))
    line(q, "FUEL HOSE", "black", [(-.29, -.62, .58), (-.14, -.62, .69), (-.09, -.56, .73)], .017)
    line(q, "FEED HOSE", "black", [(.27, -.40, .73), (.36, -.38, .68), (.36, -.31, .60)], .013)
    line(q, "COOLANT HOSE", "black", [(.45, .21, .576), (.57, .39, .73), (.65, .465, .82), (x-.195, .465, .82)], .037)
    line(q, "RETURN HOSE", "black", [(.45, -.20, .35), (.585, -.34, .27), (.64, -.46, .22), (x-.195, -.46, .22)], .032)
    q.block("PUMP BLOCK", STEEL, (.23, .29, .45), (-.88, -.34, .54), .024)
    line(q, "SUCTION HOSE", "black", [(-.84, .46, .68), (-.89, .32, .82), (-.89, -.21, .82), (-.89, -.28, .74)], .03)
    # Lid hinges clear of the return. The rotary stay shares the hinge axis.
    hinge = (0, y+.044, h+.036)
    q.doors["service"] = Door(hinge, "x", -78.)
    for name, mat, inset, d, z in (("SERVICE LID", BED, .005, .012, h+.033),
                                    ("LID LINING", "panel_grey", .04, .006, h+.009)):
        q.add(slab(name, mat, rect(-x+inset, -y+inset, x-inset, y-inset, .042, 5), TOP, z-d/2, z+d/2, .002, node="service"))
    for s in (-1, 1):
        q.add(rbox("LID RETURN", BED, (length-.07, .018, .022), (0, s*(y-.043), h+.02), .003, 1, "service"))
        q.add(rbox("END RETURN", BED, (.018, width-.10, .022), (s*(x-.045), 0, h+.02), .003, 1, "service"))
        xx = s*x*.68
        q.add(tube("STAY PIN", STEEL, [(xx+a, *hinge[1:]) for a in (-.16, .16)], .014, 12))
        q.add(tube("FRICTION STAY", GREY, [(xx+a, *hinge[1:]) for a in (-.10, .10)], .031, 18, "service"))
        q.block("HINGE BRACKET", GREY, (.052, .052, .114), (xx+.135, y+.044, h))
        q.block("STAY FOOT", GREY, (.052, .092, .04), (xx+.135, y+.025, h-.05))
        q.add(rbox("STAY LEAF", GREY, (.115, .12, .012), (xx, y-.008, h+.04), .003, 1, "service"))
        q.add(rbox("QUARTER TURN LOCK", "black", (.087, .055, .02), (xx, -y+.088, h+.047), .008, 1, "service"))
        q.add(tube("LIFT HANDLE", "steel", [(xx+u, -y+.19, h+dh) for u, dh in
                   ((-.11, .036), (-.11, .112), (.11, .112), (.11, .036))], .012, 10, "service"))
    b.add(*(p.moved(t=at) for p in q.out))
    b.doors["service"] = Door(tuple(np.array(hinge)+at), "x", -78.)
