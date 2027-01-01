"""1017c2. The wet side of a door, seen with the outer panel lifted away."""
import numpy as np

from ..cab_kit import span
from ..kit import SIDE, Door, Model, cross, plate, rbox, rect, tube
from .fittings import families, fastener, fitted, materials, middle


def make(v):
    style, metal, bright = materials(v)
    pane = next(o for name, o in v.openings if name == "DOOR GLASS")
    belt = min(z for x, z in pane)
    # The runners end above the wheel cut-out, even on a door with a very long skirt.
    left, right = span(v.outline, belt - .08)
    a, b = left + .064, right - .064
    x = (a + b) / 2
    low = next(z for z in np.arange(.085, belt - .14, .01)
               if (s := span(v.outline, z)) and s[0] <= a - .022 and s[1] >= b + .022)
    top = belt - .036
    h = top - low
    lower, upper = low + .084, top - .052
    rear, front = a + .152, b - .152
    parts = []

    def box(name, mat, at, size, node="body", radius=.003):
        parts.append(rbox(name, mat, size, at, radius, 1, node))

    def wheel(name, mat, cx, z, y, deep, rad, node="body"):
        parts.append(tube(name, mat, [(cx, y, z), (cx, y + deep, z)], rad, 24, node))

    # Inner pressing, with a returned edge, drain slots and radiused access holes.
    outline = max((cross(v.outline).offset(-.053) ^ cross(rect(left, low - .012, right, top, 0))).simplify(.003).to_polygons(), key=len)
    ports = [rect(l, low + .065, r, top - .089, .035, 5)
             for l, r in ((a + .045, rear - .025), (rear + .026, x - .060),
                          (x + .060, front - .026), (front + .025, b - .045))]
    ports += [rect(cx - .018, low + .012, cx + .018, low + .022, .004, 3) for cx in (rear, front)]
    parts.append(plate("DOOR SERVICE PRESSING", metal, outline, SIDE, -.053, -.051, holes=ports))
    parts.append(tube("DOOR FOLDED HEM", metal, [(u, -.049, z) for u, z in outline], .003, 8, closed=True))
    for n, o in enumerate(ports[:4]):
        parts.append(tube(f"ACCESS BEAD {n+1}", bright, [(u, -.050, z) for u, z in o], .0022, 8, closed=True))
    box("GLASS SCRAPER", "seal", (x, -.043, top), (b - a, .016, .012))
    box("DOOR CRASH BEAM", metal, (x, -.030, low + .044), (b - a, .008, .041))
    for dz in (.031, .057):
        box("BEAM RETURN", bright, (x, -.035, low + dz), (b - a, .003, .005))
    for cx in (a + .033, b - .033):
        box("BEAM ANCHOR", "steel", (cx, -.042, low + .044), (.055, .018, .043))
        fastener(parts, "BEAM", (cx, -.033, low + .044), (0, 1, 0))
    if style != "work":
        for cx in (a + .082, b - .082):
            box("DOOR DAMPING PAD", "rubber", (cx, -.048, low + .39 * h), (.080, .006, .078))
    # Two pressed runners. The shoes travel together between the end stops.
    for cx in (rear, front):
        box("WINDOW LIFT RAIL", bright, (cx, -.048, (lower + upper) / 2), (.033, .006, upper - lower + .051))
        for dx in (-.014, .014):
            box("GUIDE RETURN", "steel", (cx + dx, -.043, (lower + upper) / 2), (.005, .006, upper - lower))
        for z in (lower, upper):
            wheel("REGULATOR PULLEY", "black", cx, z, -.045, .008, .013)
            fastener(parts, "PULLEY", (cx, -.037, z), (0, 1, 0))
        box("LIFT SLIDE", "plastic", (cx, -.039, upper - .035), (.022, .011, .033), "lift")
        box("GLASS CLAMP", bright, (cx, -.031, upper - .035), (.046, .005, .029), "lift")
        box("SASH FOOT", "rubber", (cx, -.031, top - .046), (.031, .007, .071), "lift")
    # Continuous return loop around the four pulleys, crimped into both shoes.
    loop = rect(rear - .013, lower - .013, front + .013, upper + .013, .013, 6)
    parts.append(tube("LIFT STRAND", "steel", [(u, -.040, z) for u, z in loop], .0016, 8, closed=True))
    drive = low + h * .44
    wheel("LIFT GEARCASE", metal, x, drive, -.051, .012, .052)
    wheel("LIFT DRUM", "black", x, drive, -.039, .008, .038)
    wheel("LIFT HUB", bright, x, drive, -.031, .005, .018)
    for angle in (.2, 2.3, 4.4):
        fastener(parts, "GEARCASE", (x + .044 * np.cos(angle), -.039, drive + .044 * np.sin(angle)), (0, 1, 0))
    for dx, dz in ((-.034, .012), (.034, -.012)):
        u, z = (rear, upper) if dx < 0 else (front, lower)
        parts.append(tube("DRUM DRIVE CABLE", "hose", [(u, -.041, z), ((u + x) / 2, -.040, (z + drive) / 2),
                                                       (x + dx, -.035, drive + dz)], .003, 9))
    box("WINDOW MOTOR", bright, (x + .084, -.042, drive), (.084, .017, .045))
    box("MOTOR PLUG", "case_black", (x + .124, -.041, drive), (.018, .019, .032))
    # Hinge leaves, a pin between the ears and the mirror doubler.
    for z in (low + .12, top - .065):
        box("HINGE LEAF", "steel", (b - .008, -.045, z), (.066, .013, .076))
        parts.append(tube("HINGE PIN", bright, [(b + .024, -.036, z - .047), (b + .024, -.036, z + .047)], .006, 14))
        for dz in (-.022, .022):
            parts.append(tube("HINGE KNUCKLE", metal, [(b + .024, -.036, z + dz - .014),
                                                       (b + .024, -.036, z + dz + .014)], .010, 16))
            fastener(parts, "HINGE", (b - .017, -.0385, z + dz), (0, 1, 0))
    box("MIRROR DOUBLER", metal, (b - .085, -.046, top - .04), (.078, .010, .064))
    for dx in (.062, .108):
        fastener(parts, "MIRROR", (b - dx, -.041, top - .04), (0, 1, 0))
    latch = top - .112
    box("LOCK CASE", "black", (a + .018, -.043, latch), (.068, .016, .10))
    wheel("LOCK SPINDLE", "zinc", a + .030, latch, -.043, .017, .007)
    for dz in (-.043, .043):
        fastener(parts, "LOCK", (a + .020, -.035, latch + dz), (0, 1, 0))
    jaw = [(0, -.024), (.029, -.009), (.025, .017), (.008, .026), (-.015, .020),
           (-.017, .010), (.007, .010), (.008, -.006), (-.017, -.009), (-.014, -.019)]
    parts.append(plate("LATCH FORK", bright, [(a + .014 + u, latch + z) for u, z in jaw], SIDE, -.034, -.028, node="latch"))
    box("RELEASE SOCKET", "plastic", (x - .066, -.043, top - .030), (.036, .016, .042))
    parts.append(tube("RELEASE CABLE", "hose", [(a + .04, -.033, latch), (a + .11, -.029, latch + .028),
                                                (x - .115, -.029, top - .057), (x - .066, -.037, top - .030)], .003, 9, spline=4))
    z = low + h * .52
    box("DOOR CONNECTOR", "black", (b - .015, -.043, z), (.045, .016, .055))
    box("BOOT SLEEVE", "black", (b + .021, -.043, z), (.037, .017, .026))
    for i in range(6):
        box("BOOT RIB", "rubber", (b + .006 + i * .006, -.043, z), (.004, .021, .034))
    parts.append(tube("MOTOR WIRE", "black", [(b - .015, -.039, z), (b - .086, -.030, z - .02),
                                              (front, -.030, drive - .046), (x + .144, -.035, drive - .045),
                                              (x + .124, -.041, drive)], .004, 10, spline=4))
    box("LOOM CLIP", "case_yellow", (front, -.036, drive - .046), (.014, .019, .016))
    # Two positive stops on the sliding check and a clevis at the front return.
    check = low + h * .30
    box("CHECK HOUSING", "black", (b - .079, -.045, check), (.074, .013, .040))
    box("DOOR CHECK STRAP", bright, (b - .057, -.036, check), (.112, .005, .020), "check")
    for dx in (-.105, -.075):
        box("CHECK DETENT", "steel", (b + dx, -.032, check), (.008, .004, .019), "check")
    box("CHECK CLEVIS", metal, (b - .008, -.035, check), (.016, .011, .026), "check")
    parts.append(tube("CHECK PIN", "zinc", [(b - .008, -.036, check - .016), (b - .008, -.036, check + .016)], .004, 10, "check"))
    for cx in (a, b):
        for z in np.linspace(low + .064, top - .031, 7):
            wheel("SPOT WELD", "steel", cx, z, -.051, .0008, .004)
    # A ribbed cover on the reduction gear and strain relief at the plug.
    for i in range(5):
        box("MOTOR COOLING FIN", "steel", (x + .057 + .011 * i, -.033, drive), (.004, .005, .039))
    for dz in (-.008, .008):
        box("PLUG RETAINER", "case_yellow", (x + .124, -.031, drive + dz), (.014, .004, .004))
    if style == "show":
        for dx in (-.017, 0, .017):
            box("MOTOR BRIGHT BAND", "chrome", (x + .088 + dx, -.032, drive), (.006, .003, .039))
    parts = fitted(parts, v.door_skin, 1)
    return Model(parts, doors={"check": Door(middle(parts, "CHECK PIN"), "slide", (.040, 0., 0.)),
                               "latch": Door(middle(parts, "LOCK SPINDLE"), "y", 38),
                               "lift": Door(middle(parts, "LIFT SLIDE"), "slide", (0., 0., -min(.52, upper - lower - .07)))})


MODULES = families("behind_door", make, ("outline", "openings", "door_skin"), {"check": "Check strap", "latch": "Latch fork", "lift": "Window lift"})
