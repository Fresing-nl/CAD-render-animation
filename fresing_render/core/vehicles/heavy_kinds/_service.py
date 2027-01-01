"""Access steelwork, power connections and lamp fittings shared by the two Full carriers."""
import numpy as np

from ._diesel import line
from ._steel import BED, GREY, STEEL, ladder, railing, tube, walkway


def lamps(b):
    for p in list(b.out):
        if not p.lamp or p.name == "BEACON":
            continue
        lamp = next(q for q in b.lamps if p.lamp.startswith(q.name+":"))
        s = 1 if lamp.aim[0] > 0 else -1
        size = np.ptp(p.V, axis=0)
        x, y, z = (p.V.max(0)+p.V.min(0))/2
        # The tagged optical face stays at the same place.
        x += s*(size[0]/2-.006)
        p.V[:, 0] = x + (p.V[:, 0]-p.V[:, 0].mean())*.012/size[0]
        b.block("LAMP HOUSING", GREY, (.106, size[1]+.028, size[2]+.03), (x-s*.063, y, z), .017)
        b.block("REFLECTOR", "chrome", (.012, size[1]-.008, size[2]-.01), (x-s*.014, y, z), .004)
        for k in (-1, 0, 1):
            b.add(tube("LAMP DIODE", "white_lamp", [(x-s*u, y+k*size[1]*.27, z) for u in (.015, .006)], .014, 12))


def tractor_access(b, z, y, x0, x1, y0, y1, r):
    # Tread outside the wheel housing. Grab rails return onto the rear platform.
    walkway(b, -1.30, .047, .74, y+.35, z+.004)
    ladder(b, (-.44, y+.36, .34), z, (0, -1, 0), wide=.49, cage=False, off=.092)
    for p in b.out:
        if p.name == "LADDER":
            p.name = "LADDER SIDE"
    for x in (-.685, -.195):
        b.add(tube("GRAB RETURN", "yellow_hose", [(x, y+.36, z+1.05), (x, y+.07, z+1.05), (x, y+.07, z)], .025))
        b.block("TREAD BRACKET", GREY, (.058, .40, .074), (x, y+.15, z-.087))
    for yy in (y0+.14, y1-.14):
        b.block("SKID MOUNT", GREY, (x1-x0, .15, .16), (0, yy, z-.132))
    b.block("POWER TAKEOFF", "castiron", (.52, .48, .55), (-.88, -.42, z-.32), .06)
    b.add(tube("DRIVE SHAFT", STEEL, [(-.87, -.37, z-.54), (-.08, 0, r*1.14)], .09, 18))
    b.block("DISTRIBUTOR", "steel", (.18, 1.24, .24), (-1.30, 0, z-.33))
    for s in (-1, 1):
        line(b, "PRESSURE HOSE", "black", [(-.99, -.46, z-.42), (-1.11, s*.24, z-.53), (-1.28, s*.50, z-.42)], .023)
        line(b, "LIGHT CABLE", "black", [(1.07, s*.44, z-.07), (1.51, s*.67, z-.25),
                                         (1.56, s*1.94, r*1.22), (1.69, s*1.96, r*1.22)], .014)


def deck(b, s, y, z):
    # Keep a way through the grating over each flight.
    for a, end in (((-8.6, 1.55),) if s > 0 else ((-8.6, -8.13), (-7.36, -.51), (.21, 1.55))):
        walkway(b, a, end, s*1.99-.345, s*1.99+.345, z)
    railing(b, [(1.55, s*2.323, z), (-8.60, s*2.323, z)])
    if s > 0:
        for x in (1.55, -8.60):
            railing(b, [(x, 2.323, z), (x, -2.323, z)])
    else:
        for x in (-8.13, -7.36, -.51, .21):
            railing(b, [(x, -2.32, z), (x, -1.64, z)], toe=False)
        walkway(b, 1.02, 1.55, -1.645, 1.645, z)


def portal(b, d, z):
    y, top = d.y, d.zt
    floor = top-2.75
    walkway(b, -.53, .25, -2.48, -1.36, floor+.01)
    b.block("THRESHOLD", "galv", (.23, .72, .045), (.136, -2.098, floor+.038))
    railing(b, [(-.51, -2.44, floor), (.092, -2.44, floor)])
    for x in (.30, 1.50):
        b.block("CAB HANGER", BED, (.09, .85, .61), (x, -1.96, top-.29))
        b.block("ROOF OUTRIGGER", BED, (.125, 4.65, .28), (x, 0, top+.155))
    ladder(b, (-.482, -1.915, floor+.02), z, (-1, 0, 0), cage=False, off=.06)
    for x in (-.482, -7.42):
        for s in (-1, 1):
            yy = (-1.915 if x > -1 else -y)+s*.22
            b.add(tube("GRAB RETURN", "yellow_hose", [(x, yy, z+1.05), (x+.26, yy, z+1.05), (x+.26, yy, z)], .025))
    for x, yy in ((.92, y), (-8.5, -y)):
        b.block("BEACON BASE", GREY, (.082, .082, 1.16), (x, yy, z+.58))
    for s in (-1, 1):
        for x0, x1 in ((-1., -6.70), (-6.70, -1.)):
            yy = s*(y+.17 if x0 == -1 else y-.17)
            b.add(tube("PORTAL BRACE", BED, [(x0, yy, 2.55), (x1, yy, top-.29)], .062, 14))
        # Pass outside the top flange, then down a tray on the leg.
        b.block("LOWER JUNCTION", GREY, (.32, .16, .28), (-6.14, s*2.305, 2.45))
        line(b, "DRIVE CABLE", "black", [(-7., s*1.14, z+.36), (-6.31, s*1.46, z+.36),
             (-6.10, s*2.39, z+.34), (-6.10, s*2.39, top-.44), (-6.10, s*2.39, 2.58)], .029)
        for h in np.arange(2.84, top-.5, .76):
            b.block("CABLE BRACKET", GREY, (.35, .092, .04), (-6.236, s*2.334, h))
        b.block("BUS DUCT", GREY, (7.95, .064, .10), (-3.85, s*2.397, 2.28))
        for x in (0., -2., -5.7, -7.7):
            b.block("AXLE CONNECTOR", "castiron", (.13, .165, .11), (x, s*2.36, 1.89))
            line(b, "AXLE CABLE", "black", [(x, s*2.422, 2.235), (x, s*2.445, 2.04),
                 (x, s*2.445, 1.941)], .015)
        for x in (1.435, -8.665):
            side = 1 if x > 0 else -1
            b.block("BUFFER", GREY, (.22, .58, .48), (x, s*y, 2.20), .044)
            b.block("BUFFER ARM", BED, (.74, .41, .32), (x-side*.46, s*y, 2.20))
            for k in range(5):
                b.block("BUFFER STRIPE", "yellow_hose" if k%2 == 0 else "black", (.01, .10, .39),
                        (x+side*.11, s*y+(k-2)*.10, 2.20), .003)
