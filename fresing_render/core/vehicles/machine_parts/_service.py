"""Full detail for 1042e. Dimensions in metres, fittings sized independently of the bay."""
import math

import numpy as np

from .. import earth_kit as X
from ..kit import Door, FRONT, SIDE, rbox, revolve, rounded, tube
from ..spec import Number

COVERS = (Number("covers", "Engine covers open (Full)", 0., 100., 1., "%"),
          Number("opposite", "Right engine cover override (Full)", 0., 100., 1., "%"),
          Number("fan", "Cooling fan swung out (Full)", 0., 100., 1., "%"))


def turn(axis, degrees):
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    return np.roll(np.array([[1., 0, 0], [0, c, -s], [0, s, c]]), "xyz".index(axis), axis=(0, 1))


def hinged(b, parts, name, at, axis, far, percent):
    """Move the trim with its skin. The remaining travel belongs to the Parts hinge."""
    fraction = (percent or 0.) / 100
    R = turn(axis, far * fraction)
    t = np.array(at) - R @ at
    b.add(*(p.moved(R, t, node=name) for p in parts))
    b.doors[name] = Door(at, axis, (-far if axis == "y" else far) * (1 - fraction))
    return lambda point: R @ point + t


def stay(b, fixed, end, barrel):
    """The ball studs stay on their brackets. Only the exposed rod changes length."""
    d = np.subtract(end, fixed)
    u = d / np.linalg.norm(d)
    gland = fixed + barrel * u
    b.add(tube("GAS SPRING", "blackpaint", [fixed, gland], .015, 16),
          tube("ROD SEAL", "rubber", [gland - .018*u, gland], .017, 16),
          tube("STAY ROD", "chrome", [gland, end], .007, 14))
    for p in (fixed, end):
        b.block("BALL SOCKET", "zinc", (.037, .034, .034), p, .014, 3)


def cover(b, outline, y, vent, top, percent, side, node=None):
    """A pressed cover and an inset bank of angled blades, hinged along the top edge."""
    s = side
    if node is None and side < 0 and b.v.opposite is not None:
        percent = b.v.opposite
    x0, x1, z0, z1 = vent
    shape = X.K.grown(outline, -.004)
    hole = rounded([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], .023, 5)

    def skin(name, mat, path, a, d, cut):
        return X.slab(name, mat, path, SIDE, *sorted((s*(y+a), s*(y+d))), 0, holes=[cut])

    parts = [skin("LOCKER PANEL" if node else "ENGINE COVER", "body", shape, 0, .003, hole),
             skin("FOLDED EDGE", "body", shape, -.021, 0, X.K.grown(shape, -.003)),
             skin("INNER PANEL", "greypaint", X.K.grown(shape, -.004), -.020, -.018, X.K.grown(shape, -.042)),
             skin("VENT SURROUND", "blackpaint", X.K.grown(hole, .014), -.018, .006, X.K.grown(hole, -.006))]
    parts[0].panel = True
    b.add(skin("COVER SEAL", "seal", X.K.grown(outline, .011), -.028, -.021, X.K.grown(outline, -.018)))
    for z in np.arange(z0+.026, z1-.015, .041):
        lip = [(s*(y+a), z+d) for a, d in ((-.019, .015), (.012, -.006), (.012, -.015), (.009, -.015), (.009, -.008), (-.019, .011))]
        parts.append(X.slab("LOUVRE", "blackpaint", X.K._ccw(lip), FRONT, x0+.004, x1-.004, 0))
    left, right = outline[:, 0].min(), outline[:, 0].max()
    low = outline[:, 1].min()
    latch = x0 - .055
    parts += [rbox("COVER LATCH", "blackpaint", (.065, .023, .105), (latch, s*(y+.011), z0+.05), .01, 3),
              rbox("PADDLE", "zinc", (.040, .013, .046), (latch, s*(y+.025), z0+.065), .005, 2),
              tube("LOCK", "chrome", [(latch, s*y, z0+.025), (latch, s*(y+.03), z0+.025)], .009, 18)]
    b.block("STRIKER", "steel", (.06, .043, .071), (latch, s*(y-.047), low+.027), .005)
    pivot = ((left+right)/2, s*(y+.013), top)
    for x in (left+.083, right-.083):
        for a, d, moving in ((-.050, -.023, False), (-.022, .022, True), (.023, .050, False)):
            pin = tube("COVER HINGE", "steel", [(x+a, pivot[1], top), (x+d, pivot[1], top)], .014, 16)
            (parts if moving else b.out).append(pin)
        parts.append(rbox("HINGE LEAF", "blackpaint", (.042, .012, .055), (x, s*(y+.008), top-.024), .003, 1))
        b.block("HINGE FOOT", "body", (.105, .04, .034), (x, s*(y-.010), top+.015), .004)
    x = left+.031
    height = top-low
    # Offsets from the hinge. Pin spacing stays between 0.61 and 1.01 times the height.
    fixed = (x, s*(y-.078), top-.90*height)
    mount = (x, s*(y-.036), top-.275*height)
    parts.append(rbox("STAY EAR", "steel", (.024, .04, .034), mount, .004, 1))
    b.block("STAY FOOT", "steel", (.082, .070, .034), fixed, .003)
    position = hinged(b, parts, node or ("service_l" if s > 0 else "service_r"), pivot, "x", s*94., percent)
    stay(b, fixed, position(mount), .56*height)


def cooler(b, x, z, width, height, guard, pivot, axis, angle, percent):
    """Two side-by-side cores, fixed pipes and a reversible fan on the lifting frame."""
    r = min(width, height)*.45
    for side in (-1, 1):
        cy = side*width/4
        b.block("COOLER CORE", "dark", (.076, width/2-.022, height), (x, cy, z))
        for y in np.arange(cy-width/4+.018, cy+width/4-.012, .014):
            b.block("COOLING FIN", "greypaint", (.008, .003, height-.04), (x-.040, y, z), 0)
        for h in (-1, 1):
            b.block("HEADER TANK", "blackpaint", (.105, width/2-.004, .044), (x, cy, z+h*height/2))
        b.block("COOLER FOOT", "steel", (.16, .075, .115), (x, cy, z-height/2-.055))
    x -= .112
    guard += [revolve("FAN SHROUD", "blackpaint", [(r+.012, -.04), (r+.018, -.04), (r+.018, .04), (r+.012, .04)], 64, "x", closed=True).moved(t=(x, 0, z)),
              revolve("FAN MOTOR", "castiron", [(0, -.046), (.063, -.046), (.071, -.035), (.071, .032),
                       (.058, .046), (0, .046)], 32, "x").moved(t=(x, 0, z))]
    blade = rounded([(.063, -.025), (r-.018, -.052), (r-.008, .005), (.067, .029)], .011, 4)
    for i in range(9):
        R = turn("x", 40*i) @ turn("y", 23)
        guard.append(X.slab("FAN BLADE", "alu", blade, FRONT, -.004, .004, 0).moved(R, (x, 0, z)))
    for h in (-1, 1):
        guard.append(tube("FAN BRACE", "blackpaint", [(x-.044, h*r*.75, z-r*.72), (x-.044, 0, z), (x-.044, -h*r*.75, z+r*.72)], .012, 10))
    # The loom runs down a brace, with a service loop at the hinge.
    shoulder = (x-.046, r*.75, z+r*.72)
    end = (pivot[0]+.018, pivot[1] if axis == "z" else r*.75, pivot[2] if axis == "y" else shoulder[2])
    guard.extend(X.pipe([(x-.04, .041, z+.036), shoulder, end], .009, .029, "rubber", "FAN LOOM"))
    pos = hinged(b, guard, "fan_guard", pivot, axis, angle, percent)
    fixed = (pivot[0]+.063, end[1], end[2]+.025)
    b.block("FAN SOCKET", "blackpaint", (.064, .061, .061), fixed)
    b.add(*X.pipe([fixed, np.add(fixed, (.01, .066, 0)), np.add(end, (-.038, .066, 0)), pos(end)], .008, .025, "rubber", "FAN LEAD"))
    guard_lock = (x-.109, 0, z-r-.025) if axis == "y" else (x-.16, -.475, z)
    b.block("GRILLE STRIKER", "steel", (.046, .032, .069), guard_lock)
    for s in (-1, 1):
        a = np.eye(3)["xyz".index(axis)]
        p = pivot + s * (height if axis == "z" else width) * .35 * a
        b.add(tube("FAN HINGE", "steel", [p-.05*a, p+.05*a], .018, 14))
        if axis == "y":
            stay(b, (p[0]+.13, p[1], p[2]-.55), pos((p[0]+.05, p[1], p[2]-.17)), .35)


def diesel(b, x, z, cooler_x, cooler_z, exhaust, tank, battery, wide):
    """Inline six on two transverse saddles. x,z locate the crankshaft centre."""
    for side in (-1, 1):
        xx = x+side*.33
        b.block("ENGINE SADDLE", "chassis", (.094, 2*wide, .072), (xx, 0, z-.183))
        for s in (-1, 1):
            b.add(tube("ISOLATOR", "rubber", [(xx, s*.22, z-.150), (xx, s*.22, z-.078)], .048, 18))
            b.block("MOUNT LUG", "castiron", (.135, .105, .047), (xx, s*.218, z-.067))
            b.add(*X.screw((xx, s*.232, z-.044), (0, 0, 1), .018))
    b.block("ENGINE BLOCK", "castiron", (.84, .392, .416), (x, 0, z+.102), .038, 3)
    b.block("SUMP", "blackpaint", (.54, .31, .112), (x, 0, z-.158), .026, 3)
    b.block("CYLINDER HEAD", "greypaint", (.88, .41, .109), (x, 0, z+.354), .016)
    b.block("VALVE COVER", "blackpaint", (.85, .367, .082), (x, 0, z+.444), .031, 4)
    for dx in np.linspace(-.344, .344, 6):
        for s in (-1, 1):
            b.add(*X.screw((x+dx, s*.139, z+.484), (0, 0, 1)))
            b.add(*X.pipe([(x+dx, s*.185, z+.356), (x+dx, s*.25, z+.356), (x+dx, s*.27, z+.284)], .031, .03, "castiron", "MANIFOLD BRANCH", False))
            b.block("BLOCK RIB", "castiron", (.025, .403, .247), (x+dx, 0, z+.10))
    for s in (-1, 1):
        b.add(tube("MANIFOLD", "steel", [(x-.38, s*.27, z+.283), (x+.38, s*.27, z+.283)], .043, 20))
        remote = x - cooler_x > 2
        run = 1.18 if remote else z+.20+s*.12
        if remote:
            for clip in (-2.67, -2.03, -1.34):
                b.block("PIPE CLAMP", "steel", (.024, .081, .082), (clip, s*.33, run), .014)
        b.add(*X.pipe([(cooler_x, .21*s, cooler_z+s*.28), (cooler_x+.11, .29*s, cooler_z+s*.28),
                       (cooler_x+.21, .33*s, run), (x-.46, .33*s, run),
                       (x-.425, .33*s, z+.20+s*.12), (x-.39, .16*s, z+.20+s*.12)], .026, .053, "rubber", "COOLANT HOSE"))
    b.add(*X.pipe([(x, -.27, z+.283), (x, -.29, z+.416), (exhaust[0], exhaust[1], z+.46), exhaust[:3]], .047, .062, "steel", "EXHAUST ELBOW"))
    b.add(tube("AIR CLEANER", "blackpaint", [(x+.11, .298, z+.463), (x+.39, .298, z+.463)], .094, 32))
    for dx in (.15, .35):
        b.add(tube("FILTER BAND", "zinc", [(x+dx, .298, z+.463), (x+dx+.02, .298, z+.463)], .098, 24))
        b.block("FILTER FOOT", "steel", (.020, .127, .072), (x+dx, .246, z+.368), .003)
    b.add(*X.pipe([(x+.11, .298, z+.463), (x-.023, .298, z+.463), (x-.023, .270, z+.283)], .048, .060, "rubber", "INTAKE"))
    # Put both bowls in the clear part of the opening, behind the loader wheel arch.
    fx = x - (.407 if remote else .547)
    fy = .284 if remote else .477
    top = z + (.174 if remote else .231)
    b.block("FILTER HEAD", "alu", (.315, .146, .060), (fx, fy, top), .008)
    for side in (-1, 1):
        xx = fx + side*.076
        b.block("FILTER HANGER", "steel", (.031, fy-.116, .044), (xx, (fy+.116)/2, top), .005)
        if side < 0:
            b.block("FILTER BRACKET", "steel", (x-fx-.227, .053, .085), ((fx+x-.417)/2, .141, top), .005)
        b.add(*X.screw((xx, fy+.073, top), (0, 1, 0), .015))
        name, mat = ("FUEL FILTER", "greypaint") if side < 0 else ("OIL FILTER", "blackpaint")
        b.add(revolve(name, mat, [(0, -.213), (.046, -.213), (.061, -.199), (.063, -.187),
                               (.063, -.044), (.058, -.030), (0, -.030)], 32, "z").moved(t=(xx, fy, top)))
        for dz in (-.175, -.067, -.047):
            b.add(tube("FILTER RIM", "zinc", [(xx, fy, top+dz), (xx, fy, top+dz+.007)], .065, 32))
        b.add(tube("DRAIN", "zinc", [(xx, fy, top-.229), (xx, fy, top-.208)], .014, 6))
        b.add(*X.pipe([(xx, fy, top+.023), (xx, fy, top+.074), (xx, .116, top+.074),
                       (x-.346, .116, top+.074)], .012, .025, "steel", "FILTER PIPE"))
    b.add(*X.pipe([(x+.03, .17, z), (x+.03, .346, z), (x+.03, .35, z+.244)], .007, .03, "steel", "DIPSTICK", False))
    b.add(tube("DIPSTICK LOOP", "body", [(x+.03+.024*math.sin(a), .35, z+.264+.024*math.cos(a)) for a in np.arange(20)*math.pi/10], .005, 8, closed=True))
    b.block("TANK TRAY", "steel", (.50, .335, .021), (tank[0], tank[1], tank[2]-.20))
    b.block("FUEL TANK", "blackpaint", (.45, .32, .38), tank, .042, 3)
    a, c, h = tank
    for d in (-.14, .14):
        b.block("TANK STRAP", "zinc", (.036, .328, .383), (a+d, c, h), .012)
    b.add(tube("FILLER", "steel", [(a, c, h+.18), (a, c, h+.224)], .037, 20),
          tube("FUEL CAP", "blackpaint", [(a, c, h+.22), (a, c, h+.249)], .052, 16))
    b.add(*X.pipe([(a+.074, c, h+.17), (a+.074, c, h+.204), (a+.074, c+.19, h+.204),
                   (a+.074, c+.19, 1.173), (a+.074, .41, 1.173), (fx-.186, fy, 1.173),
                   (fx-.186, fy, top), (fx-.144, fy, top)], .009, .031, "rubber", "FUEL FEED"))
    a, c, h = battery
    b.block("BATTERY TRAY", "steel", (.338, .251, .022), (a, c, h-.117))
    b.block("BATTERY", "black", (.30, .206, .209), battery)
    b.block("HOLD DOWN", "greypaint", (.035, .23, .012), (a, c, h+.111), .003)
    for side in (-1, 1):
        b.add(tube("HOLD DOWN STUD", "zinc", [(a, c+side*.11, h-.118), (a, c+side*.11, h+.13)], .005, 8))
        xx = a+side*.102
        b.add(tube("TERMINAL", "zinc", [(xx, c, h+.10), (xx, c, h+.13)], .013, 12))
        target = (x+.33, side*.22, z-.10) if side < 0 else (x+.31, .195, z+.04)
        b.add(*X.pipe([(xx, c, h+.12), (xx, c, h+.17), (xx, c-.13, h+.17), (xx, side*.287, z-.016), target], .009, .025,
                      "red_hose" if side > 0 else "rubber", "BATTERY CABLE"))


def loader_skin(b, f, shell, half, zg, rear):
    """Hollow out the traced skin, then cut through both sides and the end face."""
    from ..kit import cross, prism
    # Inset about the middle of the casting. The bonnet retains its curved shoulders.
    centre = np.array([f.x(-4.), 0, f.z(1.77)])
    inner = shell.translate(-centre).scale((.979, .954, .96)).translate(centre)
    aperture = rounded(f.P([(-4.963, 1.54), (-4.67, 1.54), (-4.58, 1.345), (-4.34, 1.345),
                            (-4.21, 1.76), (-4.025, 2.07), (-4.963, 2.07)]), .034, 5)
    y = .765*f.W
    for s in (-1, 1):
        b.add(X.slab("BONNET RETURN", "body", X.K.grown(aperture, .025), SIDE,
                     *sorted((s*(y-.132), s*(y-.002))), .003, holes=[aperture]))
        cover(b, aperture, y, (float(f.x(-4.80)), float(f.x(-4.365)), float(f.z(1.606)), float(f.z(1.976))),
              float(f.z(2.07)), b.v.covers, s)
    mouth = rounded([(-half, zg[0]), (half, zg[0]), (half, zg[1]), (-half, zg[1])], .065, 6)
    return shell - inner - prism(cross(aperture), SIDE, -2, 2) - prism(cross(mouth), FRONT, rear-1, f.x(-4.70))


def loader_frame(b, v, front, half, centre):
    # Clear the rear axle, its trunnions and the two pairs of articulation lugs.
    b.out[:] = [p for p in b.out if p.name not in ("ENGINE", "GEARBOX", "AXLE PIVOT", "REAR FRAME", "BATTERY BOX")]
    axle = -v.wheelbase
    z = v.rear_r*.985
    x = axle-.51
    lo = z+.35
    for s in (-1, 1):
        b.block("REAR FRAME", "chassis", (front-v.rear-.43, .068, .142),
                ((front+v.rear+.43)/2, s*half, lo), .010)
        b.block("HINGE WEB", "chassis", (.20, .052, .44), (front-.064, s*.27, lo-.184))
        b.block("CRADLE", "castiron", (.105, half*2, .104), (axle+s*.314, 0, lo))
        b.block("TRUNNION SUPPORT", "castiron", (.069, .197, .306), (axle+s*.311, 0, z+.184))
        b.add(tube("AXLE TRUNNION", "steel", [(axle+s*.2, 0, z), (axle+s*.35, 0, z)], .072, 24))
    b.block("GEARBOX", "castiron", (.42, .39, .45), (v.waist-.97, 0, z+.103), .049, 3)
    b.add(tube("INPUT SHAFT", "steel", [(x+.415, 0, 1.47), (v.waist-1.10, 0, 1.05)], .057, 18))
    b.add(tube("REAR PROPELLER SHAFT", "steel", [(axle+.314, 0, z), (v.waist-1.16, 0, z)], .054, 18))
    b.add(tube("OUTPUT SHAFT", "steel", [(v.waist-.82, 0, z+.07), (v.waist, 0, centre)], .031, 18))
    b.add(*X.pipe([(x+.39, .298, 1.933), (x+.46, .298, 1.933), (x+.46, .188, 2.104),
                   (x+.46, .188, 2.498)], .059, .063, "rubber", "AIR DUCT"))
    diesel(b, x, 1.47, v.rear+.366, 1.62, v.exhaust,
           (x+.45, -.427, 1.454), (x+.44, .416, 1.51), half)
    for dx in (-.33, .33):
        for s in (-1, 1):
            b.block("SADDLE FOOT", "steel", (.116, .095, 1.26-lo), (x+dx, s*(half-.030), (1.26+lo)/2))
    b.block("BATTERY BOX", "blackpaint", (.37, .26, .154), (x+.44, .416, 1.317))
    b.block("STEP SUPPORT", "chassis", (.42, .46, .54), (v.waist-.48, .715, 1.088))


def side_box(b, outline, half, y, side):
    from ..kit import cross, prism
    from .site_shell import shell
    outer = abs(y)+half
    door = rounded([(-2.61, 1.10), (-1.85, 1.10), (-1.85, 1.421), (-2.61, 1.421)], .022, 5)
    inside = prism(cross(X.K.grown(rounded(outline, .037, 5), -.014)), SIDE, y-half+.016, y+half-.016)
    slot = prism(cross(door), SIDE, *sorted((side*(outer-.15), side*(outer+.1))))
    b.add(*shell("SIDE BOX", "body", outline, [.03, .06, .05, .04, .04], half, .030, y=y, cuts=(inside, slot)))
    cover(b, door, outer, (-2.43, -1.96, 1.15, 1.367), 1.421, b.v.boxes, side, "battery_lid" if side > 0 else "tank_lid")
    for x in (-2.46, -2.16):
        b.block("TRAY SUPPORT", "chassis", (.048, .37, .056 if side > 0 else .025),
                (x, side*.94, 1.081 if side > 0 else 1.064))
    for x in (-1.71, -1.37):
        b.block("STEP BRACKET", "chassis", (.045, .15, .163), (x, side*(outer+.04), 1.185))
        b.add(*X.screw((x, side*(outer+.116), 1.21), (0, side, 0), .018))
    b.block("STEP", "blackpaint", (.419, .161, .026), (-1.54, side*(outer+.093), 1.101))
    for x in np.linspace(-1.725, -1.355, 11):
        b.block("STEP GRIP", "steel", (.01, .13, .012), (x, side*(outer+.093), 1.119), .002)


def dozer_front(b, profile, radii, half, floor, back, nose):
    from ..kit import cross, prism
    from .site_shell import shell
    # Keep a fixed tower under each trunnion. Access is aft of this load path.
    door = rounded([(back+.035, 1.14), (-.715, 1.14), (-.715, 2.025), (back+.035, 2.025)], .027, 5)
    inside = prism(cross(X.K.grown(rounded(profile, radii, 8), -.033)), SIDE, -half+.025, half-.025)
    b.add(*shell("HOOD", "body", profile, radii, half, .06, front=(half*.75, 1.09, 1.50, 9), cuts=(inside, prism(cross(door), SIDE, -1, 1))))
    for s in (-1, 1):
        cover(b, door, half, (back+.143, -.77, 1.26, 1.902), 2.025, b.v.covers, s)
        b.block("LIFT TOWER", "body", (.18, .095, .671), (-.586, s*.492, 1.35), .015)
        b.block("TOWER FOOT", "chassis", (.235, .212, .090), (-.59, s*.426, 1.044))
        b.add(*X.screw((-.59, s*.542, 1.26), (0, s, 0), .026))
        b.add(*X.screw((-.59, s*.542, 1.53), (0, s, 0), .026))
        b.block("SUMP RAIL", "chassis", (1.11, .056, .076), (-.458, s*.366, 1.10))
    for dx in (-.11, .11):
        b.add(tube("PUMP CASE", "greypaint", [(-.877, dx, 1.29), (-1.102, dx, 1.29)], .084, 24))
    diesel(b, -.46, 1.30, b.v.rear+.315, 1.851, b.v.exhaust, (-2.31, -.955, 1.257), (-2.31, .955, 1.239), .39)
    for side in (-1, 1):
        for j in (-1, 1):
            # Two independent hydrostatic loops, stepped inboard at the track beams.
            z = .63+j*.061
            port = -b.v.wheelbase+j*.065
            b.add(*X.pipe([(-1.035, side*.11+j*.036, 1.235), (-1.035, side*.11+j*.036, z),
                           (-1.24, side*.26, z), (port, side*.26, z), (port, side*.56, z),
                           (port, side*.635, .478+j*.034), (port, side*.69, .478+j*.034)],
                          .018, .059, "rubber", "TRACK DRIVE HOSE"))
            for clip in (-1.39, -2.23, -2.92):
                b.block("HOSE CLAMP", "zinc", (.031, .058, .056), (clip, side*.26, z), .009)
        b.block("RIPPER UNION", "steel", (.067, .10, .116), (b.v.rear+.009, side*.442, 1.304))
        b.block("BLADE UNION", "steel", (.056, .067, .095), (.278, side*.353, 1.20))
    for x in (-.86, -1.62, -2.36):
        b.block("BELLY GUARD", "chassis", (.723, .75, .023), (x, 0, b.v.under+.0235), .009)
        for s in (-1, 1):
            for d in (-.30, .30):
                b.add(*X.screw((x+d, s*.33, b.v.under+.012), (0, 0, -1), .019))


def dozer_rear(b, outline, half, low, top):
    from ..kit import cross, prism
    from .site_shell import shell
    v = b.v
    rear = v.rear
    # The lower crossmember stays with the ripper. Only the upper grille lifts.
    slot = rounded([(-.45, 1.53), (.45, 1.53), (.45, 2.166), (-.45, 2.166)], .045, 6)
    cut = prism(cross(slot), FRONT, rear-.2, rear+.42)
    inner = prism(cross(X.K.grown(rounded(outline, .05, 6), -.04)), SIDE, -half+.034, half-.034)
    b.add(*shell("REAR HOOD", "body", outline, [.02, .05, .30, .10, .06], half, .07, cuts=(cut, inner)))
    guard = [X.slab("FAN FRAME", "blackpaint", slot, FRONT, rear-.025, rear+.055, 0, holes=[X.K.grown(slot, -.032)])]
    guard += [rbox("GRILLE", "blackpaint", (.026, .85, .009), (rear, 0, y), .002, 1) for y in np.linspace(1.569, 2.125, 24)]
    cooler(b, rear+.315, 1.851, .82, .525, guard, (rear-.024, 0, 2.164), "y", 82., v.fan)
