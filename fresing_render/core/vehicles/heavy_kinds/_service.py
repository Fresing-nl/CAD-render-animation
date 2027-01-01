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
    # The long walk lies over the top girder. Both shafts pass on its inside.
    inner = 1.845 if s < 0 else 1.645
    walkway(b, -8.6, 1.55, min(s*inner, s*2.335), max(s*inner, s*2.335), z)
    railing(b, [(1.55, s*2.323, z), (-8.60, s*2.323, z)])
    if s > 0:
        for x in (1.55, -8.60):
            railing(b, [(x, 2.323, z), (x, -2.323, z)])
    else:
        for a, end in ((-8.6, -8.135), (-7.36, -.54), (.21, 1.55)):
            walkway(b, a, end, -1.845, -1.645, z)
        for a, end in ((-7.36, -6.99), (-.75, -.54)):
            walkway(b, a, end, -1.645, -1.18, z)
        for x in (-8.135, .21):
            railing(b, [(x, -1.845, z), (x, -1.18, z)], toe=False)
        walkway(b, 1.02, 1.55, -1.645, 1.645, z)


def portal(b, d, z):
    y, top = d.y, d.zt
    floor = top-2.75
    walkway(b, -.54, .25, -2.48, -1.24, floor+.01)
    b.block("THRESHOLD", "galv", (.23, .72, .045), (.136, -2.098, floor+.038))
    railing(b, [(-.51, -2.44, floor), (.092, -2.44, floor)])
    for x in (.30, 1.50):
        b.block("CAB HANGER", BED, (.09, .85, .61), (x, -1.96, top-.29))
        b.block("ROOF OUTRIGGER", BED, (.125, 4.65, .28), (x, 0, top+.155))
    walkway(b, -7.96, -7.18, -2.405, -1.18, 2.46)
    for x, direction, bottom in ((-.482, -1, floor+.02), (-7.42, 1, 2.48)):
        ladder(b, (x, -1.52, bottom), z, (direction, 0, 0), cage=x < -1, off=.14, cage_radius=.31)
        for side in (-1, 1):
            yy = -1.52 + side*.22
            b.add(tube("GRAB RETURN", "yellow_hose", [(x, yy, z+1.05), (x+direction*.22, yy, z+1.05),
                       (x+direction*.22, yy, z)], .025))
            b.block("LADDER SUPPORT", GREY, (.048, .052, z-bottom),
                    (x+direction*.14, yy, (z+bottom)/2))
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


def switchboard(b, z):
    """Three front-opening cells on the upper deck, facing forward."""
    from ..kit import Door, rbox
    b.block("SWITCH BACK", GREY, (.034, 1.94, 1.12), (-.80, .12, z+.59))
    for height in (.046, 1.146):
        b.block("SWITCH TRAY", "panel_grey", (.92, 1.94, .032), (-.35, .12, z+height))
    for k in range(4):
        b.block("SWITCH PARTITION", "panel_grey", (.89, .026, 1.08), (-.35, -.81+.62*k, z+.60))
    for k in range(3):
        y = -.50+.62*k
        name = f"switch{k}"
        b.block("BREAKERS", GREY, (.56, .51, .90), (-.455, y, z+.60))
        for h in (.36, .63, .90):
            b.block("BREAKER RAIL", "galv", (.045, .48, .05), (-.157, y, z+h))
            for i in range(-2, 3):
                u = y+.088*i
                b.block("BREAKER", "panel_grey", (.098, .075, .14), (-.092, u, z+h))
                b.block("TOGGLE", "black", (.033, .049, .045), (-.03, u, z+h))
                line(b, "BREAK FEED", "black", [(-.10, u, z+h-.054), (-.10, u, z+h-.102),
                                              (-.19, u, z+h-.11)], .007)
        hinge = (.183, y-.285, z+.60)
        b.doors[name] = Door(hinge, "z", -84.)
        b.add(rbox("SWITCH LEAF", "panel_grey", (.018, .56, 1.03), (.139, y, z+.60), .006, 2, name))
        b.add(rbox("SWITCH LINING", GREY, (.012, .532, .99), (.124, y, z+.60), .004, 2, name))
        for s in (-1, 1):
            b.add(rbox("SWITCH RETURN", "panel_grey", (.029, .012, 1.02), (.124, y+s*.273, z+.60), .003, 1, name))
            h = z+.60+s*.38
            b.add(tube("SWITCH PIN", STEEL, [(.183, y-.285, h+q) for q in (-.066, .066)], .009, 10))
            b.add(tube("SWITCH CHECK", GREY, [(.183, y-.285, h), (.142, y-.256, h)], .016, 12, name))
            b.block("SWITCH BRACKET", GREY, (.118, .022, .026), (.13, y-.307, h-.05), .004)
        b.add(rbox("SWITCH LATCH", "black", (.025, .027, .14), (.16, y+.219, z+.60), .006, 1, name))


def reeving(b, z):
    """Fixed drum leads above the variable length falls. Power pays out alongside them."""
    from ._steel import revolve
    for s in (-1, 1):
        cx, y = -3.85+s*.55, s*.38
        b.add(tube("DRUM BRAKE", STEEL, [(cx-offset, y, z+.52) for offset in (.72, .76)], .241, 32))
        b.block("CALIPER", GREY, (.14, .18, .16), (cx-.74, y, z+.312))
        line(b, "MOTOR CABLE", "black", [(-.80, s*.67, z+.36), (-1.35, s*1.14, z+.20),
             (cx+1.24, s*1.14, z+.20), (cx+1.24, y, z+.45)], .025)
        for end in (-1, 1):
            x = -3.85+1.75*end
            for offset in (-.19, .19):
                yy = s*(.62+offset)
                b.add(tube("DRUM LEAD", STEEL, [(cx+.46*end+offset*.44, y+s*.18, z+.69),
                    (x, yy, z+.44), (x, yy, z-.24)], .012, 10))
                b.add(tube("FAIRLEAD", GREY, [(x, yy+v, z+.43) for v in (-.051, .051)], .102, 20))
                b.block("FAIRLEAD FOOT", GREY, (.10, .06, .48), (x, yy+.073, z+.21))
    # Reel fixed below the deck, directly over the spreader's inlet.
    x = -4.85
    b.add(revolve("SUPPLY REEL", "black", [(0, -.17), (.22, -.17), (.22, -.15), (.195, -.15),
          (.195, .15), (.22, .15), (.22, .17), (0, .17)], 30).moved(t=(x, 0, z-.46)))
    for s in (-1, 1):
        b.block("REEL BRACKET", GREY, (.10, .04, .53), (x, s*.186, z-.235))
    line(b, "GENERATOR LINE", "black", [(-5.65, .71, z+.31), (-5.35, 1.18, z+.16),
         (-1.31, 1.18, z+.16), (-.80, .81, z+.28)], .028)
    line(b, "REEL FEED", "black", [(x, .158, z-.46), (x, .24, z-.43),
         (x, 1.18, z-.34), (x, 1.18, z+.16)], .019)
