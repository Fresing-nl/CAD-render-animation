"""1017b2 · Full cab seats. Each front seat is made at its own hip, facing +x.
The belt is parked, attached to the reclining frame. +hand is outboard on the
driver's seat only. The rear bench stands on two feet outside the tunnel.
"""
from __future__ import annotations

import math

import numpy as np

from .. import kit
from ..cab_room import Inner, loft
from ..kit import Door, Model, rbox, tube
from ..spec import Field, Option
from ._upholstery import panels, trim, waist


def _pin(name, mat, at, radius, length, node, axis=1, n=12):
    delta = np.eye(3)[axis] * (length / 2)
    return tube(name, mat, [at - delta, at + delta], radius, n, node)


def _skirt(name, node, half, profile):
    """Sweep a closed rubber profile round the opening. Leave room inside for the moving links."""
    rings = []
    for inset, z in profile:
        x, y = .161 - inset, half - inset
        ring = kit.rounded([(-x, -y), (x, -y), (x, y), (-x, y)], .013, 3)
        rings.append([(a + .135, b, z) for a, b in ring])
    V = np.array(rings)
    a = np.arange(V.size // 3).reshape(V.shape[:2])
    b, d = np.roll(a, -1, 1), np.roll(a, -1, 0)
    c = np.roll(d, -1, 1)
    T = np.stack((a, b, c, a, c, d), -1).reshape(-1, 3)
    return kit.part(name, "bellows", V.reshape(-1, 3), T, 55, node)


def _suspension(v, width, hand, out, doors, clearance):
    """Fixed rails, carriage and nested spring covers. At full lift the covers still overlap."""
    z = v.hip_high - .19                  # underside of cushion
    foot = min(.197, v.foot - .003)
    rail = foot - .021
    # Short-cab stops leave room for the head pad even with the back reclined.
    travel = min(.12 if v._module.slot == "in_driver_seat" else .10, (clearance - .16) * .32)
    doors["runner"] = Door((.14, 0, .027), "slide", (-travel, 0, 0))
    doors["lift"] = Door((.14, 0, .059), "slide", (0, 0, .045), "runner")
    for s, side in ((1, "LEFT"), (-1, "RIGHT")):
        y = s * rail
        out.append(rbox(side + " FLOOR RAIL", "chassis", (.49, .042, .021), (.126, y, .0105), .004, 1))
        out.append(_pin(side + " FRONT FLOOR BOLT", "steel", (.355, y, .024), .010, .007, "body", 2, 6))
        # Inboard lug keeps the rear hex head accessible with the slider fully back.
        out.append(rbox(side + " MOUNTING LUG", "chassis", (.046, .044, .011), (-.093, y - s * .033, .0055), .004, 1))
        out.append(_pin(side + " REAR FLOOR BOLT", "steel", (-.093, y - s * .038, .014), .010, .007, "body", 2, 6))
        out.append(rbox(side + " RUNNER", "steel", (.357, .031, .019), (.139, y, .030), .004, 1, "runner"))
        out.append(rbox(side + " RUNNER LIP", "black", (.405, .008, .016), (.125, y + s * .017, .024), .002, 1))
        for j in range(13):
            out.append(rbox(f"{side} RACK TOOTH {j+1}", "steel", (.009, .005, .006),
                            (.008 + j * .019, y + s * .020, .025), 0, 0))
    doors["release"] = Door((.284, 0, .038), "y", 13, "runner")
    out.append(tube("TRACK RELEASE", "black", [(.284, -rail, .038), (.375, -rail, .058), (.390, -rail + .025, .058),
                                               (.390, rail - .025, .058), (.375, rail, .058), (.284, rail, .038)], .006, 10, "release"))
    out.append(rbox("RELEASE GRIP", "bezel", (.026, min(.145, rail * 1.65), .022), (.39, 0, .058), .009, 2, "release"))
    out.append(rbox("CARRIAGE PLATE", "chassis", (.37, foot * 2, .018), (.135, 0, .048), .004, 1, "runner"))
    out.append(rbox("SEAT PAN", "chassis", (.465, width - .023, .030), (.147, 0, z - .015), .012, 2, "lift"))
    out.append(rbox("PAN RETURN", "grey", (.463, width - .008, .009), (.147, 0, z - .004), .004, 1, "lift"))
    # Air bag and a separate telescopic shock inside the gaiter.
    out += [_pin("SPRING LOWER CUP", "steel", (.13, 0, .068), .050, .022, "runner", 2),
            kit.revolve("AIR SPRING", "rubber", [(.041, .076), (.046, .076), (.048, .083), (.048, .15), (.046, .156), (.041, .156)],
                         24, "z", node="runner", closed=True).moved(t=(.13, 0, 0)),
            _pin("SPRING PISTON", "grey", (.13, 0, z - .085), .039, .112, "lift", 2, 20),
            _pin("DAMPER BARREL", "steel", (.032, 0, .097), .012, .080, "runner", 2),
            _pin("DAMPER ROD", "chrome", (.032, 0, z - .091), .006, .124, "lift", 2)]
    # Separate lower and upper folds telescope, with a guide joining the two throughout travel.
    half = foot - .005
    out.append(_skirt("SPRING GUIDE", "runner", half, [(.014, .057), (.014, .197), (.017, .197), (.017, .057)]))
    for name, node, bottom in (("LOWER GAITER", "runner", .057), ("UPPER GAITER", "lift", .135)):
        profile = [(.009, bottom)]
        for j in range(3):
            base = bottom + j * .025
            profile.extend(((.002, base + .007), (0, base + .013), (.002, base + .019), (.009, base + .025)))
        profile.extend(((.012, bottom + .075), (.012, bottom)))
        out.append(_skirt(name, node, half, profile))
    out.append(_skirt("GAITER BAND", "runner", half, [(.008, .132), (.008, .135), (.015, .135), (.015, .132)]))
    y = hand * (rail - .032)
    out.append(rbox("AIR VALVE", "grey", (.031, .034, .032), (.315, y, .073), .004, 1, "runner"))
    out.append(tube("AIR SPRING HOSE", "rubber", [(.315, y, .080), (.309, y, .118), (.33, y / 2, .128),
                                                 (.298, 0, .098), (.175, 0, .098)], .004, 9, "runner", spline=4))
    return travel


def _switches(width, z, hand, out, doors):
    y = hand * (width / 2 - .003)
    out.append(rbox("VALANCE", "black", (.431, .033, .066), (.159, y, z - .009), .015, 2, "lift"))
    out.append(rbox("VALVE BEZEL", "grey", (.311, .014, .053), (.202, y + hand * .016, z - .010), .006, 2, "lift"))
    for j, (name, x) in enumerate((("lumbar", .104), ("tilt", .152), ("height", .211), ("depth", .298))):
        pivot = (x, y + hand * .027, z - .010)
        doors[name] = Door(pivot, "y", 8 if j < 3 else -8, "lift")
        w = (.035, .035, .062, .082)[j]
        out.append(rbox(name.upper() + " ROCKER", "bezel", (w, .016, .034), pivot, .006, 2, name))
        for i in (-1, 0, 1):
            out.append(rbox(f"{name.upper()} RIDGE {i+2}", "trim" if not i else "grey", (.002, .002, .016),
                            (x + .006 * i, y + hand * .035, z - .010), .0008, 1, name))
    pivot = (.003, y + hand * .017, z - .006)
    doors["dial"] = Door(pivot, "y", 55 * hand, "lift")
    out.append(_pin("DIAL", "black", pivot, .030, .026, "dial", n=24))
    out.append(_pin("DIAL CAP", "grey", (.003, y + hand * .031, z - .006), .021, .004, "dial", n=20))
    for j in range(12):
        a = j * math.pi / 6
        out.append(_pin(f"DIAL FLUTE {j+1}", "bezel", (.003 + .030 * math.cos(a), pivot[1], pivot[2] + .030 * math.sin(a)),
                        .003, .021, "dial", n=6))


def _buckle(y, z, node, out, doors, name="", x=0.):
    at = (x + .044, y + .005, z + .018)
    out.append(tube(name + "BUCKLE STALK", "black", [(x + .005, y, z - .138), (x + .036, y, z - .045)], .012, 10, node))
    out.append(rbox(name + "BUCKLE", "black", (.058, .042, .080), (x + .044, y, z - .024), .009, 2, node))
    out.append(rbox(name + "BUCKLE SLOT", "dark", (.037, .006, .004), (x + .044, y - .010, z + .016), .001, 1, node))
    key = name.lower().replace(" ", "_") + "button"
    doors[key] = Door(at, "slide", (0, 0, -.006), "" if node == "body" else node)
    out.append(rbox(name + "BUCKLE BUTTON", "red_hose", (.038, .016, .012), at, .004, 2, key))


def _belt(v, width, z, hand, out):
    """A continuous 48 mm ribbon, wrapped over the shoulder and returned at its bottom eye."""
    y = hand * (width / 2 + .031)
    frame = np.array(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
    case = kit.plate("REEL CASE", "black", kit.rect(-.046, -.047, .040, .047, .014), frame,
                     -.036, .036, node="back", holes=(kit.circle(0, 0, .034, 24),))
    out.append(case.moved(t=(-.084, y, z + .098)))
    out.append(_pin("REEL AXLE", "chassis", (-.084, y - hand * .018, z + .098), .009, .129, "back"))
    out.append(_pin("INERTIA REEL", "grey", (-.084, y, z + .098), .033, .078, "back", n=20))
    out.append(rbox("SHOULDER BRACKET", "black", (.083, .122, .051), (-.09, y - .027 * hand, z + .553), .012, 2, "back"))
    out.append(_pin("BELT GUIDE", "grey", (-.068, y, z + .588), .013, .076, "back", n=18))
    out.append(_pin("LOWER ANCHOR", "chassis", (-.020, y, z + .007), .018, .080, "back"))
    out.append(_pin("ANCHOR BOLT", "alu", (-.020, y + hand * .044, z + .007), .012, .010, "back", n=6))
    path = [(-.112, .11), (-.112, .532), (-.112, .575), (-.099, .599), (-.077, .606),
            (-.065, .605), (-.053, .597), (-.049, .584), (-.032, .392), (-.010, .176),
            (.001, .009), (-.004, -.005), (-.018, -.013), (-.031, -.008), (-.040, .008), (-.023, .034), (-.004, .048), (-.006, .081)]
    # The two faces and the tightly folded edges share vertices.
    points = np.array(path)
    tangents = np.gradient(points, axis=0)
    normals = tangents[:, ::-1] * (1., -1.) / np.linalg.norm(tangents, axis=1)[:, None]
    rings = [[(x + a * u, y + b, z + h + a * w) for a, b in ((-.001, -.024), (.001, -.024), (.001, .024), (-.001, .024))]
             for (x, h), (u, w) in zip(points, normals)]
    web = loft("SEAT BELT", "belt_" + v.web, rings)
    web.node = "back"
    out.append(web)
    for i in range(3):
        out.append(rbox(f"BELT LOOP STITCH {i+1}", "grey", (.005, .044, .0015),
                        (-.004, y, z + .057 + .007 * i), .0005, 1, "back"))
    out.append(rbox("BELT SLIDER", "black", (.015, .062, .032), (-.016, y, z + .239), .006, 2, "back"))
    tongue = kit.rounded([(-.012, -.018), (.031, -.018), (.031, .018), (-.012, .018)], .004, 3)
    slot = kit.rounded([(.012, -.009), (.024, -.009), (.024, .009), (.012, .009)], .002, 2)
    out.append(kit.plate("BELT TONGUE", "steel", tongue, np.eye(3), -.002, .002,
                         node="back", holes=(slot,)).moved(t=(0, y, z + .234)))


def _arm(v, width, hand, z, out, doors):
    y = -hand * (width / 2 + .036)
    pivot = (-.075, y, z + .278)
    doors["arm"] = Door(pivot, "y", 93, "back")
    out.append(_pin("ARM PIVOT", "grey", (pivot[0], y + hand * .018, pivot[2]), .016, .123, "back", n=24))
    out.append(kit.revolve("ARM COLLAR", "grey", [(.0165, -.042), (.036, -.042), (.038, -.04),
                                                     (.038, .036), (.0165, .036)], 24, node="arm", closed=True).moved(t=pivot))
    out.append(_pin("RATCHET CAP", "bezel", (pivot[0], y - hand * .046, pivot[2]), .029, .008, "arm", n=24))
    out.append(_pin("ARM SCREW", "steel", (pivot[0], y - hand * .051, pivot[2]), .008, .004, "arm", n=6))
    out.append(rbox("ARM SHELL", "black", (.288, .063, .042), (.069, y, pivot[2]), .019, 3, "arm"))
    out.append(rbox("ARM PAD", trim(v)[1], (.315, .069, .042), (.055, y, pivot[2] + .031), .020, 4, "arm"))
    out.append(rbox("ARM WELT", trim(v)[2], (.298, .066, .004), (.055, y, pivot[2] + .020), .002, 2, "arm"))


def _head(v, z, out, crew=False):
    node = "body" if crew else "back"
    for sign, side in ((1, "LEFT"), (-1, "RIGHT")):
        y = sign * .081
        out.append(_pin(side + " HEAD SLEEVE", "black", (-.098, y, z), .014, .039, node, 2))
        out.append(_pin(side + " HEAD ROD", "steel", (-.098, y, z + .018), .007, .116, "head", 2))
    out.append(rbox("HEAD REST", trim(v)[1], (.119, .276 if crew else .318, .172), (-.087, 0, z + .105), .045, 2 if crew else 4, "head"))
    out.append(rbox("HEAD INSERT", trim(v)[1], (.041, .238 if crew else .264, .135), (-.041, 0, z + .10), .020, 2 if crew else 3, "head"))


def front(v, *, cushion_width=None):
    driver = v._module.slot == "in_driver_seat"
    hand = v.hand if driver else -v.hand
    width = cushion_width or (.448 if v._module.id.endswith("_narrow") else .515)
    z = v.hip_high - .19
    out, doors = [], {}
    # In short sleepers the box can stand closer than the mattress. Move the
    # carriage forward on its mounting holes before setting both rear stops.
    forward = min(.041, max(0., .167 - v.low_back))
    clearance = min(v.back, v.low_back + forward)
    travel = _suspension(v, width, hand, out, doors, clearance)
    _switches(width, z, hand, out, doors)
    # Reserve back clearance jointly for the carriage, recliner and extended head.
    pivot = (-.075, 0, z + .09)
    limit = min(25., math.degrees(math.asin((clearance - .156 - travel) / .86)))
    lean = min(8., .65 * limit)
    doors["back"] = Door(pivot, "y", limit - lean, "lift")
    doors["head"] = Door((-.098, 0, z + .69), "slide", (0, 0, .057), "back")
    for sign, side in ((1, "LEFT"), (-1, "RIGHT")):
        y = sign * (width / 2 - .025)
        out.append(rbox(side + " HINGE PLATE", "chassis", (.076, .024, .128), (-.073, y, z + .044), .009, 1, "lift"))
        out.append(_pin(side + " RECLINER", "black", (pivot[0], y, pivot[2]), .042, .058, "back", n=24))
    # Passenger squab tips against the back for access to the floor.
    if not driver:
        doors["squab"] = Door((.018, 0, z + .118), "y", 78, "lift")
        for sign, side in ((1, "LEFT"), (-1, "RIGHT")):
            y = sign * (width / 2 - .01)
            out.append(rbox(side + " TIP BRACKET", "black", (.033, .012, .142), (.018, y, z + .052), .006, 1, "lift"))
            out.append(_pin(side + " TIP PIN", "steel", (.018, y, z + .118), .013, .022, "squab"))
    out += panels(v, width, (-.044, 0, z), "lift" if driver else "squab")
    out.append(rbox("BACK SHELL", "interior", (.039, width - .019, .620), (-.129, 0, z + .377), .018, 3, "back",
                     taper=lambda p: p * np.column_stack((np.ones(len(p)), waist((p[:, 2] + .299) / .61), np.ones(len(p))))))
    # The overlap behind the squab keeps daylight out through the recliner gap.
    out.append(rbox("RECLINER SKIRT", "dark", (.015, width - .075, .109), (-.077, 0, z + .042), .006, 2, "lift"))
    # Shallow document pocket on the bunk side, with a returned lip and four screws.
    out.append(rbox("MAP POCKET", "belt_web", (.010, width - .138, .166), (-.150, 0, z + .268), .005, 2, "back"))
    out.append(rbox("POCKET BINDING", trim(v)[2], (.012, width - .138, .010), (-.150, 0, z + .350), .004, 2, "back"))
    for j, height in enumerate((.129, .607)):
        for sign, side in ((1, "LEFT"), (-1, "RIGHT")):
            out.append(_pin(f"{side} SHELL SCREW {j+1}", "grey", (-.149, sign * (width / 2 - .071), z + height),
                            .007, .005, "back", 0, 6))
    out += panels(v, width, (-.111, 0, z + .078), "back", back=True)
    _head(v, z + .684, out)
    _belt(v, width, z + .09, hand, out)
    buckle_y = -hand * (width / 2 + .025)
    out.append(_pin("BUCKLE ANCHOR", "chassis", (.006, buckle_y + hand * .023, z + .018), .021, .068, "lift"))
    _buckle(buckle_y, z + .151, "lift", out, doors)
    if v.armrest == "yes" or (v.armrest == "usual" and v._module.choice != "plain_seat"):
        _arm(v, width, hand, z, out, doors)
    # Set the driving rake once, including every child pivot. Only the remaining
    # angle is available to the animator. Pads start level on the ratchet.
    a = math.radians(lean)
    c, s = math.cos(a), math.sin(a)
    R = np.array(((c, 0, -s), (0, 1, 0), (s, 0, c)))
    t = pivot - R @ pivot
    arm_offset = np.zeros(3)
    for name in ("head", "arm"):
        if name in doors:
            d = doors[name]
            shift = R @ d.pivot + t - d.pivot
            d.pivot = tuple(d.pivot + shift)
            if name == "head":
                d.far = tuple(R @ d.far)
            else:
                arm_offset = shift
                d.far -= lean
    out = [p.moved(R, t) if p.node in ("back", "head") else
           p.moved(t=arm_offset) if p.node == "arm" else p for p in out]
    if forward:
        offset = (forward, 0, 0)
        out = [p.moved(t=offset) for p in out]
        for d in doors.values():
            d.pivot = tuple(np.add(d.pivot, offset))
    return Model(out, doors=doors)


def rear(v):
    """Four individual pads, head restraints and lap belts on a shared bridge."""
    out, doors = [], {}
    z = v.hip_high - .19
    pitch = .474
    for sign, side in ((1, "LEFT"), (-1, "RIGHT")):
        y = sign * (v.tunnel_half + .179)
        out.append(rbox(side + " BENCH FOOT", "chassis", (.441, .118, .022), (.327, y, .011), .008, 1))
        for x, end in ((.152, "REAR"), (.50, "FRONT")):
            out.append(rbox(side + " " + end + " LEG", "chassis", (.046, .066, z - .057), (x, y, z / 2 - .007), .006, 1))
            for i in (-1, 1):
                out.append(_pin(f"{side} {end} BOLT {i+2}", "steel", (x, y + i * .046, .024), .010, .013, "body", 2, 6))
    for x, end in ((.152, "REAR"), (.50, "FRONT")):
        out.append(rbox(end + " BENCH BEAM", "chassis", (.05, 4 * pitch - .038, .034), (x, 0, z - .028), .006, 1))
    out.append(rbox("BENCH PAN", "black", (.531, 4 * pitch, .014), (.303, 0, z - .006), .006, 2))
    for i in range(4):
        y = (i - 1.5) * pitch
        sign = 1 if y > 0 else -1
        name, key = f"PLACE {i+1} ", f"head_{i+1}"
        at = np.array([.193, y, 0])
        pads = panels(v, .378, (-.037, 0, z), "body", crew=True)
        pads += panels(v, .378, (-.111, 0, z + .078), "body", back=True, crew=True)
        pads.append(rbox("WAIST TRIM", "dark", (.039, .343, .105), (-.097, 0, z + .048), .009, 1))
        pads.append(rbox("BACK FRAME", "interior", (.039, .368, .64), (-.129, 0, z + .31), .015, 1))
        _head(v, z + .625, pads, crew=True)
        doors[key] = Door(tuple(at + (-.098, 0, z + .625)), "slide", (0, 0, .057))
        out.extend(p.moved(t=at, name=name + p.name, node=key if p.node == "head" else "body") for p in pads)
        # Each pair of adjacent places leaves 96 mm for the two stalks.
        inner, outer = y - sign * .212, y + sign * .212
        _buckle(inner, z + .132, "body", out, doors, name, at[0])
        out.append(rbox(name + "LAP REEL", "black", (.081, .023, .087), (.202, outer, z + .040), .009, 1))
        out.append(rbox(name + "LAP BELT", "belt_" + v.web, (.048, .003, .099), (.205, outer, z + .111), .001, 1))
        out.append(rbox(name + "LAP TONGUE", "steel", (.036, .005, .045), (.205, outer, z + .167), .002, 1))
    return Model(out, doors=doors)


COVER = Field("cover", "Upholstery", tuple(Option(k, label) for k, label in (
    ("usual", "As supplied"), ("graphite", "Graphite"), ("blue", "Ocean blue"), ("sand", "Sand"), ("claret", "Claret"))))
WEB = Field("web", "Belts", (Option("web", "Charcoal"), Option("red", "Red")))
ARM = Field("armrest", "Armrest", (Option("usual", "As supplied"), Option("yes", "With"), Option("no", "Without")))


def family(key, label, weight):
    # Keep the 1017a work-seat identifiers, including its compact size.
    for slot, suffix in (("in_driver_seat", ""), ("in_passenger_seat", "_passenger")):
        for size, w, d in (("", .85, .64), ("_narrow", .61, .59)):
            yield Inner(key + suffix + size, label, front, version=2, slot=slot, family=key, wide=(w, 9.),
                        deep=(d, 9.), high=(1.24, 9.), asks=("hip_high", "back", "low_back", "foot", "hand"),
                        fields=(COVER, WEB, ARM), weight=weight)
    yield Inner(key + "_crew", label, rear, slot="in_rear_seats", family=key, wide=(1.90, 9.), deep=(.62, 9.),
                high=(1.2, 9.), asks=("hip_high", "tunnel_half"), fields=(COVER, WEB), weight=weight)


MODULES = (*family("plain_seat", "Work truck", 4), *family("comfort_seat", "Comfort", 3), *family("show_seat", "Show truck", 1))
