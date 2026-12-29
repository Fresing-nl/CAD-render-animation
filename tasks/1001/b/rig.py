"""1001b | Invented crawler pile driver. Run with Python and cadquery==2.7.0.
All construction points in mm, X forward, Y left, Z up. STEP stores the
upright pose. See REPORT.md for joint axes and flexible connections.
"""
from math import cos, sin, pi
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
HEIGHT = 19500
WIDTH = 3490
SHOE = 740
MAST = 4380
PILE = MAST + 1110
SEAT = 10500  # pile top and hammer anvil
STROKE = 950
SIDES = ((1, "Left"), (-1, "Right"))

PAINT = "#147D81"
EDGE = "#105056"
WHITE = "#EDEAE0"
RED = "#EA542E"
DARK = "#233039"
TIRE = "#192128"
IRON = "#48535B"
STEEL = "#86959C"
CHROME = "#C4D0D5"
AMBER = "#FFAD26"
GLASS = "#39657688"
STONE = "#D3BE9F"
V = cq.Vector
group = cq.Assembly


def put(parent, label, colour, shape):
    if isinstance(shape, list):
        shape = cq.Compound.makeCompound(shape)
    parent.add(shape, name=label, color=cq.Color(colour))


def block(p, size, radius=0):
    part = cq.Workplane("XY").box(*size)
    if radius:
        part = part.edges("|Z").fillet(radius)
    return part.val().translate(p)


def plate(points, y, width):
    """Side elevation extruded about y."""
    return (cq.Workplane("XZ", origin=(0, y + width/2, 0))
            .polyline(points).close().extrude(width).val())


def shaft(a, b, r):
    d = V(b) - V(a)
    return cq.Solid.makeCylinder(r, d.Length, a, d.normalized())


def vertical(x, y, z0, z1, r):
    return shaft((x, y, z0), (x, y, z1), r)


def axle(x, y, z, width, r):
    return shaft((x, y-width/2, z), (x, y+width/2, z), r)


def hose(points, r):
    """Tangent circular bends keep long runs cylindrical in STEP."""
    pts = list(map(V, points))
    last, edges = pts[0], []
    for a, corner, c in zip(pts, pts[1:], pts[2:]):
        u, v = a-corner, c-corner
        setback = .46 * min(u.Length, v.Length)
        start = corner + u.normalized()*setback
        end = corner + v.normalized()*setback
        edges.append(cq.Edge.makeLine(last, start))
        edges.append(cq.Edge.makeTangentArc(start, (corner-a).normalized(), end))
        last = end
    edges.append(cq.Edge.makeLine(last, pts[-1]))
    path = cq.Wire.assembleEdges(edges)
    section = cq.Wire.makeCircle(r, pts[0], pts[1]-pts[0])
    return cq.Solid.sweep(section, [], path)


def bolts(x, y, z, pitch, n=8, r=18):
    return [axle(x+pitch*cos(i*2*pi/n), y, z+pitch*sin(i*2*pi/n), 20, r)
            for i in range(n)]


def crawler(sign, side):
    g = group(name=side + " track")
    y = sign*(WIDTH-SHOE)/2
    put(g, "Bogie", IRON, plate([(-2180, 326), (-1690, 771), (1610, 771),
                                 (2210, 326), (1840, 270), (-1790, 270)], y, 465))
    wheels, hubs, caps, studs = [], [], [], []
    for x, z, r in [(-2170, 510, 420), (2170, 510, 420)] + [
            (i*470, 267, 182) for i in range(-3, 4)] + [
            (i*1050, 830, 100) for i in range(-1, 2)]:
        wheels.append(axle(x, y, z, 510, r))
        hubs.append(axle(x, y+sign*272, z, 34, r*.73))
        caps.append(axle(x, y+sign*303, z, 28, r*.38))
        if r > 300:
            studs.extend(bolts(x, y+sign*299, z, 215, 12, 21))
    put(g, "Rollers drive and idler", DARK, wheels)
    put(g, "Hubs", STEEL, hubs)
    put(g, "Final drive covers", IRON, caps)
    put(g, "Wheel bolts", CHROME, studs)
    # Pitch of the straight runs matches the pitch around the end wheels.
    pad = plate([(-90, 0), (90, 0), (90, 48), (55, 48), (49, 80),
                 (30, 80), (26, 48), (-26, 48), (-30, 80), (-49, 80),
                 (-55, 48), (-90, 48)], y, SHOE)
    shoes, links = [], []
    for x, angle in ([(i*217, a) for i in range(-10, 11) for a in (0, 180)] +
                     [(s*2170, -s*j*180/7) for s in (-1, 1) for j in range(1, 7)]):
        centre = (x-430*sin(angle*pi/180), 0, 510+430*cos(angle*pi/180))
        shoes.append(pad.rotate((0, 0, 0), (0, 1, 0), angle).translate(centre))
        links.append(axle(x-425*sin(angle*pi/180), y, 510+425*cos(angle*pi/180), 565, 41))
    put(g, "Grouser shoes", IRON, shoes)
    put(g, "Pins", STEEL, links)
    return g


def carrier():
    g = group(name="Undercarriage")
    put(g, "Cross beams", DARK, [block((x, 0, 610), (700, 2410, 385))
                                  for x in (-1230, 1230)])
    put(g, "Centre frame", IRON, block((0, 0, 846), (3200, 1760, 305), 280))
    put(g, "Slew bearing", DARK, vertical(0, 0, 998, 1160, 980))
    put(g, "Ring gear", STEEL, vertical(0, 0, 1060, 1115, 996))
    for sign, side in SIDES:
        g.add(crawler(sign, side))
    return g


def cab():
    g = group(name="Cab")
    put(g, "Footwell", EDGE, block((1320, 1150, 1490), (1820, 1050, 180), 75))
    put(g, "Rear bulkhead", WHITE, block((475, 1150, 2390), (140, 1010, 1620), 55))
    put(g, "Roof", WHITE, block((1190, 1150, 3250), (1700, 1120, 102), 50))
    put(g, "Visor", DARK, block((1960, 1150, 3195), (345, 1130, 80), 30))
    put(g, "Windscreen", GLASS, plate([(2160, 1580), (2180, 1580),
                                        (1930, 3170), (1910, 3170)], 1150, 932))
    for y in (666, 1634):
        put(g, f"Front post {y}", DARK, plate([(2100, 1580), (2210, 1580),
                                                (1960, 3199), (1850, 3199)], y, 80))
    put(g, "Quarter light", GLASS, plate([(1660, 1600), (2100, 1600),
                                          (1850, 3180), (1660, 3180)], 1640, 18))
    put(g, "Inner window", GLASS, plate([(550, 1600), (2100, 1600),
                                         (1850, 3180), (550, 3180)], 666, 18))
    put(g, "Lower sill", WHITE, block((1830, 1635, 1690), (600, 80, 210)))
    put(g, "Wiper", TIRE, [shaft((2140, 820, 1850), (2040, 1390, 2480), 15),
                           shaft((2090, 1390, 2180), (1980, 1390, 2880), 18)])
    door = group(name="Cab door")
    rim = block((1100, 1640, 2390), (1110, 68, 1600), 26)
    rim = rim.cut(block((1100, 1640, 2560), (945, 120, 1100)))
    put(door, "Door frame", PAINT, rim)
    put(door, "Door glass", GLASS, block((1100, 1640, 2560), (945, 18, 1100)))
    put(door, "Latch", TIRE, block((1500, 1698, 1930), (170, 48, 62), 20))
    put(door, "Hinges", STEEL, [vertical(550, 1675, z, z+180, 34) for z in (1750, 2850)])
    g.add(door)
    put(g, "Suspension", TIRE, vertical(990, 1150, 1580, 1850, 179))
    put(g, "Seat", IRON, [block((1050, 1150, 1920), (550, 540, 140), 65),
                           block((800, 1150, 2270), (120, 530, 560), 48),
                           block((790, 1150, 2630), (120, 350, 160), 48)])
    for y in (810, 1490):
        put(g, f"Console {y}", DARK, block((1130, y, 2030), (600, 130, 180), 42))
        put(g, f"Stick {y}", TIRE, shaft((1330, y, 2120), (1380, y, 2330), 30))
        put(g, f"Headlight {y}", CHROME, block((2110, y, 3190), (95, 220, 110), 16))
    put(g, "Grab rail", DARK, hose([(1770, 1650, 1740), (1770, 1720, 1740),
                                  (1770, 1720, 2630), (1770, 1640, 2630)], 18))
    put(g, "Mirror stalk", IRON, hose([(1810, 1590, 3270), (2130, 1660, 3270),
                                      (2360, 1660, 3070), (2360, 1660, 2790)], 18))
    put(g, "Mirror", DARK, block((2360, 1660, 2850), (82, 162, 325), 27))
    put(g, "Glass backing", STEEL, block((2318, 1660, 2850), (9, 138, 295)))
    put(g, "Sun guard", DARK, [
        block((1290, 800+i*120, 3325), (1180, 32, 48)) for i in range(7)])
    put(g, "Guard frame", IRON, [
        block((x, 1160, 3325), (45, 870, 48)) for x in (677, 1903)])
    put(g, "Beacon", AMBER, vertical(580, 820, 3301, 3400, 68))
    return g


def power_pack():
    g = group(name="Power pack")
    put(g, "Ballast", PAINT, block((-3140, 0, 1950), (1010, 3200, 1100), 485))
    put(g, "Ballast skirt", EDGE, block((-3140, 0, 1510), (1050, 3220, 205), 485))
    put(g, "Rear recess", DARK, block((-3650, 0, 1960), (40, 2110, 230)))
    put(g, "Diesel enclosure", WHITE, block((-1790, 0, 2100), (1740, 3000, 1400), 120))
    put(g, "Bonnet", PAINT, block((-1790, 0, 2830), (1780, 3040, 90), 125))
    put(g, "Pump bay", PAINT, block((-240, -1150, 1980), (1330, 800, 1160), 90))
    put(g, "Fuel cell", EDGE, block((-255, 1190, 1910), (1260, 680, 1020), 80))
    put(g, "Filler", STEEL, vertical(0, 1250, 2420, 2520, 110))
    put(g, "Cooler", DARK, vertical(-1690, 0, 2875, 2905, 570))
    put(g, "Fan guard", STEEL, [
        cq.Solid.makeTorus(i*83, 11, (-1690, 0, 2921)) for i in range(1, 7)])
    put(g, "Fan stays", IRON, [block((-1690, 0, 2942), (1120, 42, 25)),
                               block((-1690, 0, 2942), (42, 1120, 25))])
    put(g, "Exhaust", DARK, [vertical(-2260, -980, 2875, 3280, 98),
                            shaft((-2260, -980, 3270), (-2440, -980, 3340), 60)])
    for s, label in SIDES:
        put(g, label+" grille", TIRE, block((-1930, 1505*s, 2180), (1050, 20, 900)))
        put(g, label+" vents", IRON, [
            block((-1930, 1530*s, 1760+i*85), (1040, 40, 32)) for i in range(11)])
        put(g, label+" service door", PAINT, block((-1140, 1510*s, 2120), (420, 40, 1210), 15))
        put(g, label+" handle", DARK, block((-1230, 1545*s, 2180), (55, 37, 166), 15))
        put(g, label+" lamp", RED, block((-3676, 875*s, 1960), (28, 235, 113)))
        put(g, label+" rail", DARK, [
            vertical(x, 1370*s, 2875, 3375, 22) for x in (-2500, -1800, -1100)] +
            [shaft((-2500, 1370*s, z), (-1100, 1370*s, z), 22) for z in (3120, 3375)])
        put(g, label+" ladder", STEEL, [
            vertical(x, s*1620, 1040, 1620, 27) for x in (-600, 110)] + [
            block((-245, s*1610, z), (750, 222, 42)) for z in (1070, 1280, 1490)])
    return g


def winch():
    g = group(name="Winch drum")
    put(g, "Core", EDGE, axle(0, 0, 2100, 900, 380))
    put(g, "Flanges", PAINT, [axle(0, s*465, 2100, 50, 507) for s, _ in SIDES])
    put(g, "Spindle", STEEL, axle(0, 0, 2100, 1400, 120))
    put(g, "Windings", IRON, [cq.Solid.makeTorus(395, 16, (0, i*34, 2100), (0, 1, 0))
                              for i in range(-12, 13)])
    return g


def ram(name, a, b, r, fraction):
    """Pin centres a, b. Separate piston and barrel groups for tracking."""
    g = group(name=name)
    base = group(name="Barrel")
    rod = group(name="Rod")
    d = V(b) - V(a)

    def at(f):
        return V(a) + d*f

    put(base, "Tube", EDGE, shaft(at(.012), at(fraction-.025), r))
    put(base, "Gland", STEEL, shaft(at(fraction-.025), at(fraction), r*1.14))
    put(base, "Bands", IRON, [
        shaft(at(t), at(t+.009), r*1.065) for t in (.055, fraction-.072)])
    put(base, "Foot", PAINT, axle(*a, 2.1*r, r*1.35))
    put(base, "Base pin", CHROME, axle(*a, 3.5*r, r*.58))
    put(rod, "Piston", CHROME, shaft(at(fraction), at(1), r*.62))
    put(rod, "Eye", IRON, axle(*b, 1.65*r, r*1.07))
    put(rod, "Head pin", STEEL, axle(*b, 3*r, r*.53))
    g.add(base)
    g.add(rod)
    return g


def suspension(upper):
    arm = group(name="Raise yoke")
    for s, side in SIDES:
        put(arm, side+" boom", PAINT, plate([(840, 1780), (1000, 1500),
            (2880, 2280), (4030, 3090), (3920, 3460), (2760, 2990),
            (1070, 2050)], 380*s, 250))
        put(upper, side+" pedestal", IRON, plate([(540, 1400), (730, 1960),
            (1180, 1960), (1410, 1400)], 170*s, 145))
        put(upper, side+" backstay mount", IRON, plate([(-880, 1400), (-850, 2740),
            (-390, 2890), (-120, 2630), (-200, 1400)], 630*s, 130))
        upper.add(ram(side+" raise", (1750, 160*s, 1520), (3420, 160*s, 2870), 120, .61))
        upper.add(ram(side+" lean", (-440, 660*s, 2680), (3950, 480*s, 9500), 161, .63))
        put(arm, side+" boom web", EDGE, plate([(1410, 1820), (2860, 2420),
            (3600, 3030), (2750, 2860), (1410, 2110)], 514*s, 20))
        put(upper, side+" drum bearing", STEEL, axle(0, 562*s, 2100, 120, 208))
        put(upper, side+" winch stand", IRON, plate([(-312, 1400), (-190, 2130),
            (125, 2210), (325, 1400)], 542*s, 83))
    put(arm, "Raise trunnion", STEEL, axle(1000, 0, 1770, 1170, 155))
    put(arm, "Cylinder cross pin", IRON, axle(3420, 0, 2870, 1070, 82))
    pivot = group(name="Tilt cradle")
    put(pivot, "Pitch pin", CHROME, axle(3890, 0, 3250, 1200, 123))
    put(pivot, "Universal block", DARK, block((3890, 0, 3250), (340, 480, 450), 70))
    put(pivot, "Roll spindle", STEEL, shaft((3800, 0, 3250), (4210, 0, 3250), 140))
    pivot.add(leader())
    arm.add(pivot)
    upper.add(arm)


def sheave(parent, name, x, y, z, r):
    g = group(name=name)
    put(g, "Groove", IRON, axle(x, y, z, 60, r-35))
    put(g, "Rims", EDGE, [axle(x, y+s*43, z, 26, r) for s, _ in SIDES])
    put(g, "Webs", PAINT, [axle(x, y+s*60, z, 12, r*.79) for s, _ in SIDES])
    put(g, "Pin", CHROME, axle(x, y, z, 346, r*.24))
    put(g, "Retainers", STEEL, bolts(x, y+76, z, r*.55, 6, 15) +
        bolts(x, y-76, z, r*.55, 6, 15))
    parent.add(g)


def head():
    g = group(name="Crown")
    h = HEIGHT
    for s, side in SIDES:
        put(g, side+" jib", PAINT, plate([(3800, h-1310), (4050, h-1550),
            (6670, h-301), (6600, h-134), (3890, h-1110)], s*116, 86))
        put(g, side+" cheek", EDGE, plate([(4000, h-1840), (4780, h-1840),
            (5430, h-900), (5270, h-935), (4550, h-1380), (4090, h-1360)], s*210, 80))
        put(g, side+" tie", STEEL, shaft((4660, s*213, h-1550),
                                         (6290, s*141, h-435), 44))
    sheave(g, "Return wheel", 3920, 0, h-1250, 350)
    sheave(g, "Main wheel", 5260, 0, h-720, 318)
    sheave(g, "Whip wheel", 6600, 0, h-220, 220)
    # Centreline of wire sits in the groove, 17 mm below the flange.
    put(g, "Main fall", IRON, vertical(5561, 0, SEAT+5290, h-720, 18))
    put(g, "Bridge rope", IRON, shaft((3791, 0, h-943), (5143, 0, h-443), 18))
    put(g, "Whip lead", DARK, shaft((5550, 0, h-480), (6514, 0, h-36), 15))
    put(g, "Whip anchor", STEEL, axle(5550, 0, h-480, 340, 70))
    for label, a, mid, b, r in (
        ("Return wrap", (3597, -1170), (3670, -1030), (3791, -943), 18),
        ("Hoist wrap", (5143, -443), (5460, -495), (5561, -720), 18),
        ("Whip wrap", (6514, -36), (6720, -56), (6803, -220), 15),
    ):
        curve = cq.Edge.makeThreePointArc(*[V(x, 0, h+z) for x, z in (a, mid, b)])
        wire = cq.Wire.makeCircle(r, curve.startPoint(), curve.tangentAt(0))
        put(g, label, IRON, cq.Solid.sweep(wire, [], curve))
    put(g, "Whip line", DARK, vertical(6803, 0, h-8260, h-220, 15))
    put(g, "Overhaul ball", STEEL, vertical(6803, 0, h-8460, h-8140, 79))
    put(g, "Shackle", RED, cq.Solid.makeTorus(100, 26, (6803, 0, h-8540), (0, 1, 0)))
    return g


def hammer():
    g = group(name="Sliding hammer")
    x, z = PILE, SEAT
    # Open frame around a 6 t steel ram. Four long posts leave the
    # impact weight visible, with a window also in the upper casing.
    put(g, "Anvil", IRON, vertical(x, 0, z, z+190, 424))
    put(g, "Helmet", DARK, vertical(x, 0, z-250, z, 436).cut(
        block((x, 0, z-125), (510, 510, 300))))
    put(g, "Foot casting", RED, block((x, 0, z+300), (940, 940, 220), 65))
    put(g, "Collar ribs", RED, [
        block((x+dx, dy, z+170), (85, 86, 540), 12)
        for dx in (-360, -121, 121, 360) for dy in (-454, 454)])
    put(g, "Keeper plates", IRON, [
        block((x, s*452, z-105), (884, 88, 85)) for s, _ in SIDES])
    put(g, "Apron bolts", CHROME, [axle(x+dx, s*508, z+245, 24, 31)
                                    for s, _ in SIDES for dx in (-360, -121, 121, 360)])
    put(g, "Corner columns", RED, [block((x+a, b, z+2680), (138, 138, 4540), 18)
                                   for a in (-340, 340) for b in (-340, 340)])
    for s, side in SIDES:
        put(g, side+" shield", RED, [block((x, 383*s, z+t), (555, 49, l))
                                     for t, l in ((1510, 2200), (3600, 412), (4490, 154))])
        put(g, side+" rub strip", WHITE, block((x, 411*s, z+2140), (552, 10, 112)))
        put(g, side+" bolts", STEEL, [
            axle(x+dx, 421*s, z+t, 24, 21) for dx in (-340, 340)
            for t in range(530, 4900, 390)])
    put(g, "Upper crossbars", RED, [block((x+385, 0, z+t), (48, 545, 150))
                                     for t in (3560, 4280)])
    put(g, "Front apron", RED, block((x+385, 0, z+1870), (48, 545, 2270)))
    put(g, "Cap", RED, block((x, 0, z+5060), (883, 883, 220), 40))
    put(g, "Lift eye", DARK, axle(x+71, 0, z+5220, 140, 140).cut(
        axle(x+71, 0, z+5220, 180, 62)))
    put(g, "Socket", STEEL, vertical(x+71, 0, z+5350, z+5530, 54))
    put(g, "Cylinder", IRON, vertical(x, 0, z+3980, z+4950, 210))
    weight = group(name="Drop weight")
    put(weight, "Ram", STEEL, vertical(x, 0, z+410, z+2942, 310))
    put(weight, "Lifting rod", CHROME, vertical(x, 0, z+2942, z+3980, 110))
    g.add(weight)
    assert 2942+STROKE < 3980
    put(g, "Slide backbone", DARK, block((x-470, 0, z+2680), (120, 650, 4540)))
    for t in (680, 2650, 4650):
        slider = block((MAST+492, 0, z+t), (176, 820, 335), 28)
        for s, _ in SIDES:
            slider = slider.cut(vertical(MAST+438, 285*s, z+t-180, z+t+180, 71))
        put(g, f"Slotted shoe {t}", IRON, slider)
    return g


def leader():
    g = group(name="Leader")
    x, top = MAST, HEIGHT-1590
    put(g, "Box spine", IRON, block((x, 0, (top+920)/2), (600, 660, top-920), 54))
    put(g, "Splice plates", DARK, [block((x, 0, z), (688, 740, 152), 36)
                                   for z in range(4260, top, 4250)])
    put(g, "Foot collar", EDGE, block((x, 0, 960), (804, 840, 620), 74))
    put(g, "Toe", STEEL, block((x, 0, 605), (852, 880, 90), 40))
    put(g, "Stay ears", PAINT, axle(3950, 0, 9500, 960, 237))
    for s, side in SIDES:
        put(g, side+" flange", DARK, block((x-243, 339*s, (top+1200)/2),
                                            (96, 40, top-1200)))
        pitch = range(1610, top-200, 620)
        put(g, side+" guide web", EDGE, [plate([(x+90, t-125), (x+380, t-46),
            (x+380, t+46), (x+90, t+125)], 343*s, 39) for t in pitch])
        put(g, side+" fasteners", STEEL, [axle(x+184, 374*s, t, 24, 33) for t in pitch])
        put(g, side+" rail", STEEL, vertical(x+438, 285*s, 1000, top, 62))
        put(g, side+" brackets", DARK, [block((x+353, 285*s, z), (148, 120, 110))
                                         for z in pitch])
        put(g, side+" guide arm", PAINT, block((x+665, 420*s, 1090), (1110, 141, 266)))
        put(g, side+" jaw", IRON, block((PILE, 324*s, 1090), (610, 142, 325)))
        put(g, side+" roller", STEEL, shaft((PILE-242, 325*s, 1315),
                                            (PILE+242, 325*s, 1315), 78))
    put(g, "Foot clamp", PAINT, block((x, 0, 710), (840, 890, 125), 42))
    put(g, "Rear stiffeners", DARK, [
        block((x-317, y, (top+1250)/2), (50, 72, top-1250)) for y in (-235, 235)])
    put(g, "Service rungs", STEEL, [axle(x-359, 0, t, 520, 20)
                                    for t in range(10100, top-300, 410)])
    g.add(head())
    g.add(hammer())
    return g


def lines():
    g = group(name="Rigging upright")
    put(g, "Hoist rope", IRON, shaft((-385, 0, 2202), (3597, 0, HEIGHT-1170), 18))
    put(g, "Pump couplings", STEEL, [
        vertical(230, -910-i*70, 2560, 2640, 33) for i in range(6)])
    put(g, "Feed block", PAINT, block((4280, -485, 7580), (550, 310, 350), 40))
    put(g, "House hoses", TIRE, [hose([
        (230, -910-i*70, 2640), (430, -910-i*70, 3050), (930, -910-i*70, 3140),
        (2890, -900-i*70, 1910+i*65), (3560, -827-i*60, 2110+i*69),
        (4010+i*60, -660-i*52, 3400), (4090+i*65, -550, 6000),
        (4090+i*65, -550, 7420)], 28) for i in range(6)])
    put(g, "Riser pipes", STEEL, [vertical(4180+i*90, -415, 7750, HEIGHT-2880, 29)
                                   for i in range(4)])
    put(g, "Return header", EDGE, block((4350, -435, HEIGHT-2810), (540, 240, 150)))
    put(g, "Hammer manifold", DARK, block((PILE, -490, SEAT+1760), (528, 179, 340)))
    put(g, "Hanging returns", TIRE, [hose([
        (4180+i*90, -470, HEIGHT-2760), (4310+i*75, -710, HEIGHT-2460),
        (4570+i*72, -760, HEIGHT-3070), (4570+i*72, -770, 9700),
        (4690+i*45, -770, 7740+i*100), (5250, -770, 7380+i*108),
        (5840-i*65, -770, 7950+i*98), (5820-i*60, -770, SEAT+350),
        (5650-i*94, -555, SEAT+1620)], 30) for i in range(4)])
    return g


def build():
    assert 8600 < SEAT < HEIGHT-6400
    rig = group(name="Crawler pile driver")
    rig.add(carrier())
    upper = group(name="Upper carriage")
    put(upper, "Rotating deck", DARK, block((-500, 0, 1280), (5600, 3130, 240), 205))
    upper.add(power_pack())
    upper.add(cab())
    upper.add(winch())
    suspension(upper)
    upper.add(lines())
    rig.add(upper)
    put(rig, "Concrete pile", STONE, block((PILE, 0, SEAT/2), (465, 465, SEAT), 23))
    return rig


def verify(path):
    rig = cq.Assembly.importStep(str(path))
    rows = list(rig)
    count = 0
    for part, name, loc, colour in rows:
        solids = part.Solids()
        assert solids and part.isValid(), name
        assert all(s.Volume() > 0 and all(sh.Closed() for sh in s.Shells())
                   for s in solids), name
        assert len(part.Faces()) == sum(len(s.Faces()) for s in solids), name
        # On read-back, multi-solid parts can carry a style on each solid.
        if colour is None:
            node = rig[name.split("/", 1)[1]]
            assert all(s in node._subshape_colors for s in solids), name
        count += len(solids)
    names = {node.name for _, node in rig.traverse()}
    assert {"Left track", "Right track", "Upper carriage", "Raise yoke",
            "Tilt cradle", "Leader", "Sliding hammer", "Drop weight",
            "Winch drum", "Cab door", "Rod", "Barrel"} <= names, names
    bounds = rig.toCompound().BoundingBox()
    road = cq.Compound.makeCompound([
        rig["Undercarriage"].toCompound(),
        *(rig["Upper carriage/"+label].toCompound()
          for label in ("Rotating deck", "Cab", "Power pack", "Winch drum"))
    ]).BoundingBox()
    print("Carrier width and height mm", road.ylen, road.zlen)
    assert abs(road.ylen-WIDTH) < .1 and abs(road.zlen-3400) < .1
    print(len(rows), "parts,", count, "solids,", path.stat().st_size, "bytes")
    print("Envelope mm", bounds.xlen, bounds.ylen, bounds.zmin, bounds.zmax)
    assert abs(bounds.zmin) < .1 and abs(bounds.zmax-HEIGHT) < .1
    assert abs(bounds.ylen-WIDTH) < .1
    assert path.stat().st_size <= 50_000_000
    return rig


if __name__ == "__main__":
    target = HERE / "rig.step"
    build().export(str(target))
    verify(target)
