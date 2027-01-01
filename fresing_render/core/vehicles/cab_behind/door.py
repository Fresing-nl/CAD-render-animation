"""1017c2. The wet side of a door, seen with the outer panel lifted away."""
import numpy as np

from ..cab_kit import span
from ..kit import SIDE, Door, Model, TOP, bar, cross, plate, rbox, rect, revolve, tube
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
        parts.append(tube(name, mat, [(cx, y, z), (cx, y + deep, z)], rad, 8 if rad <= .004 else 16, node))

    # Inner pressing, with a returned edge, drain slots and radiused access holes.
    outline = max((cross(v.outline).offset(-.053) ^ cross(rect(left, low - .012, right, top, 0))).simplify(.003).to_polygons(), key=len)
    ports = [rect(l, low + .065, r, top - .089, .035, 5)
             for l, r in ((a + .045, rear - .025), (rear + .026, x - .060),
                          (x + .060, front - .026), (front + .025, b - .045))]
    parts.append(plate("DOOR SERVICE PRESSING", metal, outline, SIDE, -.053, -.051, holes=ports))
    # A returned lap follows the skin perimeter. The low flange drains
    # downwards, through two slots in the horizontal face.
    # Stop on the side of the folded front corner, before the sheet
    # rolls onto the nose below the aperture.
    xs, zs, skin = map(np.asarray, v.door_skin)
    lip = []
    for z in (-.1, .010, .025, .055, .10, .18, .28, .4):
        row = skin[:, np.argmin(abs(zs-z))]
        side = xs[row > -.018]
        lip.append((float(side[-1])-.010 if len(side) else right-.15, z))
    cut = [(left-.15, -.1), *lip, (right+.15, .55), (right+.15, v.high+.1), (left-.15, v.high+.1)]
    cheek = cross(rect(left+.042, -.1, min(right-.050, -.055), belt-.040, .02))
    surround = cross(rect(left-.10, belt-.09, right+.10, v.high+.1, .02))
    outer = (cross(v.outline).offset(-.009) ^ cross(cut) ^ (cheek + surround)).simplify(.002)
    # Keep the lap on the high side of the wheel flare. Only the return
    # follows the arch, the drain stays at the bottom of the skirt.
    arch = cross(v.outline).offset(-.074)
    outer = outer ^ (arch + surround + cross(rect(left+.685*(right-left), -.1, right+.10, v.high+.1, .05)))
    edge = max(outer.to_polygons(), key=len)
    inside = max(outer.offset(-.010).to_polygons(), key=len)
    parts.append(plate("DOOR FOLDED HEM", metal, edge, SIDE, -.010, -.008, holes=[inside]))
    bottom = min(z for x, z in edge)
    l, u = span(edge, bottom+.008)
    length = u-l
    slot = min(.018, length/12)
    drains = [rect(t-slot, -.025, t+slot, -.014, .004, 3) for t in (l+length*.2, l+length*.8)]
    parts.append(plate("BOTTOM RETURN", metal, rect(l, -.030, u, -.009, .003), TOP,
                       bottom+.006, bottom+.008, holes=drains))
    for n, o in enumerate(ports[:4]):
        parts.append(tube(f"ACCESS BEAD {n+1}", bright, [(u, -.050, z) for u, z in o], .0022, 6, closed=True))
    box("GLASS SCRAPER", "seal", (x, -.043, top), (b - a, .016, .012))
    # Clear the wheel-arch lip as the rear corner starts to swing out.
    foot = low + .046
    box("DOOR CRASH BEAM", metal, (x, -.030, foot + .044), (b-a, .008, .041))
    end = top - .098
    for cx in (a+.012, b-.012):
        box("DOOR EDGE CHANNEL", metal, (cx, -.041, (end+foot)/2), (.033, .006, end-foot))
        box("JAMB RETURN", bright, (cx, -.038, (end+foot)/2), (.024, .003, end-foot))
    for dz in (.031, .057):
        box("BEAM RETURN", bright, (x, -.035, foot + dz), (b - a, .003, .005))
    for cx in (a + .033, b - .033):
        box("BEAM ANCHOR", "steel", (cx, -.042, foot + .044), (.055, .018, .043))
        fastener(parts, "BEAM", (cx, -.033, foot + .044), (0, 1, 0))
    if style != "work":
        for cx in (a + .082, b - .082):
            box("DOOR DAMPING PAD", "rubber", (cx, -.048, low + .39 * h), (.080, .006, .078))
    # Two pressed runners. The shoes travel together between the end stops.
    glass = max(cross(pane).offset(-v.glass_band).to_polygons(), key=len)
    for cx in (rear, front):
        box("WINDOW LIFT RAIL", bright, (cx, -.048, (lower + upper) / 2), (.033, .006, upper - lower + .051))
        for dx in (-.014, .014):
            box("GUIDE RETURN", "steel", (cx + dx, -.043, (lower + upper) / 2), (.005, .006, upper - lower))
        for z in (lower, upper):
            wheel("REGULATOR PULLEY", "black", cx, z, -.051, .006, .013)
            fastener(parts, "PULLEY", (cx, -.045, z), (0, 1, 0))
        box("LIFT SLIDE", "plastic", (cx, -.039, upper - .035), (.022, .011, .033), "lift")
        box("GLASS CLAMP", bright, (cx, -.031, upper - .035), (.046, .005, .029), "lift")
        # Where the shoe meets the clear pane, including a raked bottom edge.
        x0, x1 = min(glass[:, 0])+.024, max(glass[:, 0])-.024
        toe = np.clip(cx, x0, x1)
        high = span(glass[:, ::-1], toe)[0]+.006
        parts.append(tube("SASH FOOT", "rubber", [(cx, -.031, upper-.035), (toe, -.018, high-.014),
                                                   (toe, -.013, high)], .007, 10, "lift"))
        box("SASH CHANNEL", bright, (toe, -.020, high-.012), (.049, .008, .021), "lift")
    # Continuous return loop around the four pulleys, crimped into both shoes.
    loop = rect(rear - .013, lower - .013, front + .013, upper + .013, .013, 6)
    parts.append(tube("LIFT STRAND", "steel", [(u, -.040, z) for u, z in loop], .0016, 8, closed=True))
    drive = low + h * .44
    wheel("LIFT GEARCASE", metal, x, drive, -.051, .012, .052)
    wheel("LIFT DRUM", "black", x, drive, -.039, .008, .038)
    wheel("LIFT HUB", bright, x, drive, -.031, .005, .018)
    for angle in (.2, 2.3, 4.4):
        fastener(parts, "GEARCASE", (x + .044 * np.cos(angle), -.039, drive + .044 * np.sin(angle)), (0, 1, 0))
    # Feed the drum from the two top pulleys, above the impact beam.
    for u, dx in ((rear, -.034), (front, .034)):
        parts.append(tube("DRUM DRIVE CABLE", "hose", [(u, -.041, upper), ((u+x)/2, -.040, (upper+drive)/2),
                                                       (x+dx, -.035, drive+.012)], .003, 9))
    box("WINDOW MOTOR", bright, (x + .084, -.042, drive), (.084, .017, .045))
    box("MOTOR PLUG", "case_black", (x + .124, -.041, drive), (.018, .019, .032))
    # Door leaf backings are pressed into the wet side. The pin and
    # journals themselves are turned parts and fitted after forming.
    levels = (low+.154, top-.145)
    for z in levels:
        box("HINGE LEAF", "steel", (b-.018, -.043, z), (.044, .013, .076))
        for dz in (-.022, .022):
            fastener(parts, "HINGE", (b-.017, -.0385, z+dz), (0, 1, 0))
    latch = top-.142
    lock = a-.025
    box("LOCK CASE", "black", (a-.007, -.049, latch), (.060, .016, .088))
    wheel("LOCK SPINDLE", "zinc", lock, latch, -.051, .022, .007)
    for dz in (-.032, .032):
        fastener(parts, "LOCK", (a+.006, -.041, latch+dz), (0, 1, 0))
    box("RELEASE SOCKET", "plastic", (x - .066, -.051, top - .030), (.036, .012, .042))
    parts.append(tube("RELEASE CABLE", "hose", [(a+.020, -.045, latch), (a+.11, -.057, latch+.028),
                                                (x - .115, -.058, top - .057), (x - .066, -.050, top - .030)], .003, 9, spline=4))
    z = low + h * .71
    box("DOOR CONNECTOR", "black", (b - .015, -.043, z), (.045, .016, .055))
    box("BOOT SLEEVE", "black", (b + .021, -.043, z), (.037, .017, .026))
    for i in range(6):
        box("BOOT RIB", "rubber", (b + .006 + i * .006, -.043, z), (.004, .021, .034))
    parts.append(tube("MOTOR WIRE", "black", [(b - .015, -.039, z), (b-.086, -.049, z-.02),
                                              (front, -.049, drive-.046), (x+.144, -.048, drive-.045),
                                              (x + .124, -.041, drive)], .004, 10, spline=4))
    box("LOOM CLIP", "case_yellow", (front, -.036, drive - .046), (.014, .019, .016))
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
    hx, hy = v.hinge
    for z, leaf in zip(levels, [p for p in parts if p.name == "HINGE LEAF"]):
        def sleeve(name, at, height, node):
            profile = [(.0063, -height), (.011, -height), (.011, height), (.0063, height)]
            parts.append(revolve(name, metal, profile, 16, "z", node=node, closed=True).moved(t=(hx, hy, at)))
        sleeve("HINGE KNUCKLE", z, .019, "body")
        parts.append(tube("HINGE PIN", bright, [(hx, hy, z-.047), (hx, hy, z+.047)], .006, 16, "pillar"))
        block = (leaf.V.min(0) + leaf.V.max(0))/2
        # Join the journal radially so the end of the neck cannot enter the bore.
        # Keep the upper neck ahead of the front corner of the lowered pane.
        if z > min(glass[:, 1])-v.window_stop-.010:
            block[0] = min(block[0]+.017, max(block[0], max(glass[:, 0])+.011))
        axis = np.array((hx, hy, z))
        end = axis + .009 * (block-axis)/np.linalg.norm(block-axis)
        parts.append(tube("HINGE NECK", metal, [block, end], .009, 12))
        for dz in (-.033, .033):
            sleeve("PILLAR EAR", z+dz, .012, "pillar")
            parts.append(tube("PILLAR LEAF", "steel", [(hx+.009, hy, z+dz), (hx+.059, hy-.042, z+dz)], .009, 12, "pillar"))
        box("PILLAR BACKING", "steel", (hx+.059, hy-.046, z), (.034, .012, .108), "pillar")
    # Concentric curved check: the door pulls the sector through a fixed
    # guide. Its two detents are at half and full opening, on the same arc.
    z = levels[1]-.108
    radius = .034
    def arc(degrees):
        angle = np.radians(122+degrees)
        return hx+radius*np.cos(angle), hy+radius*np.sin(angle), z
    guide = (hx+.009, hy+.016, z)
    parts.append(bar("DOOR CHECK STRAP", bright, [arc(a) for a in np.linspace(-7, v.swing+9, 25)],
                     rect(-.009, -.0025, .009, .0025, .001, 2), (0., 0., 1.)))
    for f in (.5, 1.):
        box("CHECK DETENT", metal, arc(v.swing*f), (.009, .009, .022))
    for dz in (-.017,.017):
        parts.append(tube("CHECK CLEVIS", metal, [np.add(guide, (0,0,dz)), (hx+.043, hy+.012, z+dz),
                                                   (hx+.055, hy-.044, z+dz)], .005, 10, "pillar"))
        parts.append(tube("GUIDE BRIDGE", metal, [np.add(guide, (0,0,dz)), np.add(arc(0), (0,0,dz))], .004, 10, "pillar"))
        box("CHECK GUIDE", "black", np.add(arc(0), (0,0,dz)), (.019,.020,.008), "pillar")
    edge = [p for p in parts if p.name == "JAMB RETURN"][-1]
    anchor = (edge.V.max(0)+edge.V.min(0))/2
    parts.append(tube("CHECK ANCHOR", "steel", [arc(-7), (min(anchor[0]+.010, max(anchor[0], max(glass[:, 0])+.006)), anchor[1], z)], .005, 10))
    parts.append(tube("CHECK PIN", "zinc", [np.add(guide, (0, 0, t)) for t in (-.019,.019)], .004, 12, "pillar"))
    box("CHECK HOUSING", "black", guide, (.015,.015,.021), "check")
    # A U striker through the open jaw. Its return and mounting plate
    # stay with the rear post on both handed and crew doors.
    x, y, z = middle(parts, "LOCK SPINDLE")
    jaw = [(-.030,-.016), (.012,-.016), (.012,.016), (-.030,.016),
           (-.030,.008), (-.009,.008), (-.009,-.008), (-.030,-.008)]
    parts.append(plate("LATCH FORK", bright, [(x+u, z+h) for u, h in jaw], SIDE, y+.005, y+.011, node="latch"))
    px = x-.018
    foot = left-.055
    box("KEEPER PLATE", "steel", ((foot+px)/2, y-.031, z), (px-foot+.022, .007, .094), "pillar")
    # Weld the bent striker to the face, leaving its jaw clear of the seal.
    parts.append(tube("LOCK KEEPER", "zinc", [(px, y-.0275, z), (px, y+.019, z),
                                              (foot, y+.019, z), (foot, y-.0275, z)], .006, 12, "pillar"))
    # A shallow front door uses a slightly inclined guide at the belt.
    stop = min(v.window_stop, upper-lower-.07)
    travel = (0., -.002 if stop < .25 < v.window_stop else 0., -stop)
    return Model(parts, doors={"check": Door(guide, "z", 24, "pillar"),
                               "latch": Door((x, y, z), "slide", (.032, 0., 0.)),
                               "lift": Door(middle(parts, "LIFT SLIDE"), "slide", travel)})


MODULES = families("behind_door", make, ("outline", "openings", "door_skin", "hinge", "swing", "glass_band", "window_stop"),
                   {"check": "Check strap", "latch": "Latch fork", "lift": "Window lift"})
