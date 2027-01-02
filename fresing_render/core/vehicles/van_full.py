"""Full detail on the two reference vans. Dimensions in road coordinates, after the cab has settled on its springs."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from . import kit, modular
from .kit import Door, rbox, tube
from .parts import opened, split_doors
from .spec import Number


def travel(key, label):
    return Number(key, label + " · Full", 0, 100, 1, "%", fine=True)


CAB = (travel("swing_l", "Left cab door"), travel("swing_r", "Right cab door"))
LARGE = (*CAB, travel("hood", "Bonnet"))
CLASSIC = (*CAB, travel("cargo_front", "Forward cargo door"), travel("cargo_rear", "Aft cargo door"),
           travel("hatch", "Luggage hatch"), travel("engine_lid", "Engine lid"), travel("filler", "Fuel flap"))


def motion(v):
    return {f.id: (v._got.get(f.id) or 0.) / 100 for f in (*CLASSIC, LARGE[-1])}


def hinges(classic):
    x, y, z = (.675, .704, .56) if classic else (-.265, .997, .78)
    doors = {key: Door((x, side * y, z), "z", -side * 68.) for key, side in (("swing_l", 1), ("swing_r", -1))}
    if classic:
        doors.update(cargo_front=Door((-.425, -.776, .63), "z", 92.), cargo_rear=Door((-1.697, -.776, .63), "z", -92.),
                     hatch=Door((-3.012, 0., 1.682), "y", -95.), engine_lid=Door((-3.126, 0., .866), "y", -89.),
                     filler=Door((-2.292, -.856, .993), "z", 102.))
    else:
        doors["hood"] = Door((.070, 0., 1.453), "y", 57.)
    return doors


def separate(m, classic):
    """Use the pressed leaves themselves. Split pairs across the centreline only, never across the return at the B-post."""
    names = ("FRONT DOOR", "QUARTER GLASS", "DOOR GLASS", "DOOR WINDOW", "WINDOW GUIDE", "BELT SEAL", "HANDLE BOWL",
             "DOOR LOCK", "DOOR HANDLE", "DOOR GUARD", "MIRROR")
    cuts = {n: (names, sign, (-.401 if classic else -1.47, 1.)) for n, sign in (("swing_l", 1), ("swing_r", -1))}
    doors = hinges(classic)
    if classic:
        cuts.update(hatch=(("TAILGATE", "REAR GLASS"), 0, (-4., -2.)),
                    engine_lid=(("ENGINE LID", "NUMBER PLATE", "PLATE HOOD", "PLATE LAMP"), 0, (-4., -2.)),
                    filler=(("FUEL FLAP",), -1, (-3., -2.)))
        if any(p.name == "SIDE DOOR" and p.V[:, 1].min() < 0 for p in m.parts):
            for key, a, b in (("cargo_front", -1.03, -.401), ("cargo_rear", -1.7, -1.03)):
                cuts[key] = (("SIDE DOOR", "DOOR HANDLE", "SIDE GLASS"), -1, (a, b))
        else:
            del doors["cargo_front"], doors["cargo_rear"]
        for p in m.parts:
            if p.name == "LID LOCK":
                p.node = "hatch" if p.V[:, 2].mean() > .9 else "engine_lid"
    else:
        cuts["hood"] = (("BONNET",), 0, (-.1, 1.))
    m.doors.update(doors)
    m.parts = split_doors([p for p in m.parts if p.name not in ("DOOR HINGE", "LID HINGE")], cuts)


class Fixtures:
    def __init__(self, m):
        self.m = m

    def box(self, name, mat, at, size, r=.003, node="body"):
        self.m.parts.append(rbox(name, mat, size, at, r, 1 if r else 0, node))

    def pipe(self, name, mat, points, radius, node="body", n=10):
        self.m.parts.append(tube(name, mat, points, radius, n, node))

    def disc(self, name, mat, centre, radius, length, axis=0, node="body", n=18):
        d = np.eye(3)[axis] * length / 2
        self.pipe(name, mat, [centre - d, centre + d], radius, node, n)

    def wire(self, name, path, r=.007, mat="rubber"):
        """Use the tangent to the line for each end fitting and each clamp."""
        self.pipe(name, mat, path, r)
        for k in range(len(path)):
            pt = np.array(path[k])
            t = np.subtract(path[min(k + 1, len(path) - 1)], path[max(k - 1, 0)])
            u = t / np.linalg.norm(t)
            end = k in (0, len(path) - 1)
            d = u * (.014 if end else .005)
            self.pipe(name + (" UNION" if end else " CLIP"), "steel", [pt - d, pt + d], r + .002, n=6 if end else 10)

    def swing(self, key, classic):
        x, y, z = self.m.doors[key].pivot
        sign = np.sign(y)
        cab = key.startswith("swing")
        dx = 1 if key == "cargo_rear" else -1
        tail = (-.385 if classic else -1.445) if cab else -1.03
        inner = sign * (.79 if classic else .913)
        for h in (z, z + (.54 if cab else .50)):
            self.disc("HINGE PIN", "steel", (x, y, h), .009, .108, 2)
            for a in (-.037, .037):
                self.disc("FIXED KNUCKLE", "body", (x, y, h + a), .015, .032, 2)
            self.disc("MOVING KNUCKLE", "body", (x, y, h), .015, .039, 2, key)
            self.box("HINGE STRAP", "steel", (x + .026 * dx, y - .012 * sign, h), (.064, .028, .030), .004, key)
            self.box("HINGE PAD", "body", (x - .018 * dx, y - sign * .029, h), (.042, .046, .088))
        low, top = ((.85, 1.146) if classic and cab else (.52, 1.15)) if classic else (.78, 1.335)
        a = x + dx * (.38 if classic and cab else .295 if not classic else .064)
        b = tail - .045 * dx
        c, length = (a + b) / 2, abs(a - b)
        self.box("DOOR CARD", "van_trim" if not classic else "van_linen", (c, inner, (low + top) / 2), (length, .023, top - low), .010, key)
        self.box("PULL CUP", "dark", (c, inner - sign * .017, top - .095), (.195, .015, .046), .007, key)
        self.pipe("PULL HANDLE", "chrome" if classic else "black", [(c + q, inner - sign * d, top - .10) for q, d in
                  ((-.086, .02), (-.069, .056), (.069, .056), (.086, .02))], .012, key)
        self.box("INSIDE RELEASE", "alu", (b - dx * .09, inner - sign * .024, top - .047), (.104, .019, .025), .007, key)
        for h in (low + .022, top - .022):
            for q in (a + .022 * dx, b - .022 * dx):
                self.disc("CARD SCREW", "steel", (q, inner - sign * .013, h), .006, .004, 1, key, 6)
        self.box("ROTARY LATCH", "galv", (tail - dx * (.016 if cab else .031), inner + sign * .02, top - .14), (.027, .036, .081), .004, key)
        if cab:
            self.pipe("LOCK STRIKER", "steel", [(tail + dx * q, inner + sign * .02, top - h) for q, h in
                      ((.024, .158), (-.004, .158), (-.004, .133), (.024, .133))], .006)
            if not classic:
                self.box("DOOR POCKET", "dark", (c, inner - sign * .028, low + .073), (.47, .052, .125), .017, key)
                self.disc("SPEAKER", "black", (a - .09, inner - sign * .017, low + .128), .078, .015, 1, key, 30)
            # Above the front wheel on the split bus, the step is ahead of the tyre.
            step_x, step_y, step_z, width = (.506, .668, .455, .162) if classic else (-.993, .865, .503, .781)
            self.box("STEP TREAD", "rubber", (step_x, sign * step_y, step_z), (width, .167, .031), .006)
        self.box("CHECK STRAP", "steel", (x + dx * .042, y - sign * .048, z + .14), (.116, .017, .014), .003, key)

    def lid(self, key, width, latch):
        x, _, z = self.m.doors[key].pivot
        for sign in (-1, 1):
            y = sign * width
            self.disc("COVER PIN", "steel", (x, y, z), .008, .112, 1)
            self.disc("COVER HINGE", "galv", (x, y, z), .016, .082, 1, key)
            self.box("HINGE FOOT", "body", (x, y, z - .023), (.032, .072, .057), .004, key)
        self.box("LATCH TONGUE", "steel", latch, (.037, .055, .029), .003, key)
        self.box("LOCK PLATE", "galv", np.add(latch, (0, 0, -.024)), (.054, .095, .014))


def fit(m, v, classic):
    separate(m, classic)
    detail = Fixtures(m)
    for key in m.doors:
        if key.startswith(("swing", "cargo_")):
            detail.swing(key, classic)
    if classic:
        from .van_motors import boxer, saloon
        detail.lid("engine_lid", .33, (-3.087, 0., .469))
        detail.lid("hatch", .42, (-3.079, 0., .962))
        saloon(detail)
        boxer(detail)
    else:
        from .van_motors import diesel
        detail.lid("hood", .52, (.803, 0., 1.137))
        cockpit(detail)
        diesel(detail)
    shares = motion(v)
    m.parts = opened(m.parts, m.doors, shares)
    stays(m, shares)
    return m


def stays(m, shares):
    """The rod eye follows the struck point on the moving cover. The socket on the frame stays put."""
    seats = {"hood": ((.435, .633, 1.016), (.366, .633, 1.372)),
             "engine_lid": ((-2.962, .386, .536), (-3.094, .386, .760)),
             "hatch": ((-2.86, .546, 1.056), (-2.981, .546, 1.492))}
    d = Fixtures(m)
    for key in sorted(seats.keys() & m.doors.keys()):
        door = m.doors[key]
        a, b = map(np.array, seats[key])
        t = math.radians(door.far * shares.get(key, 0))
        c, s = math.cos(t), math.sin(t)
        x, y, z = b - door.pivot
        b = door.pivot + np.array([x * c - z * s, y, x * s + z * c])
        u = (b - a) / np.linalg.norm(b - a)
        for hand in (1, -1):
            f = np.array([1., hand, 1.])
            length = {"hood": .342, "hatch": .416, "engine_lid": .234}[key]
            d.pipe("GAS STRUT", "black", [a * f, (a + u * length) * f], .011)
            d.pipe("STAY ROD", "steel", [(b - u * (length - .02)) * f, b * f], .005)
            for p in (a, b):
                d.disc("STAY BALL", "steel", p * f, .014, .04, 1)


def mount(m, model, at, prefix):
    """Keep local seat and pedal joints independent when several copies share a cab."""
    for p in model.parts:
        if p.name == "TRACK RELEASE":
            y = abs(p.V[:, 1]).max() - .006
            p = tube(p.name, p.mat, [(.284, -y, .030), (.345, -y, .030), (.37, -y, .055),
                      (.39, .025 - y, .058), (.39, y - .025, .058), (.37, y, .055), (.345, y, .030),
                      (.284, y, .030)], .005, 10, p.node)
        if p.name.endswith("RETURN SPRING"):
            # Wind the leg off the tangent instead of folding it over the first turn.
            x, y, z = (p.V.max(0) + p.V.min(0)) / 2
            t = np.linspace(0, 6 * math.pi, 61)
            coil = [(x + .008 * math.cos(a), y + .00055 * a, .032 + .008 * math.sin(a)) for a in t]
            p = tube(p.name, p.mat, [(x + .008, y, .019), *coil, (x + .008, y + .011, .046)], .00085, 6)
        m.parts.append(p.moved(t=at, node="body" if p.node == "body" else prefix + p.node))
    for k, door in model.doors.items():
        pivot = (.284, 0., .030) if k == "release" else door.pivot
        m.doors[prefix + k] = replace(door, pivot=tuple(np.add(pivot, at)), on=prefix + door.on if door.on else "")


def pedals_at(m, at):
    from .cab_inside import pedals
    v = modular.values(pedals.MODULES[0], {}, {}).at("full", True)
    mount(m, pedals.make(modular.Values(v._module, {**v._got, "wide": .22}, "full", True), "work"), at, "foot_")


def dial(d, x, y, z, r):
    d.disc("DIAL BEZEL", "chrome", (x, y, z), r, .014, n=36)
    d.disc("DIAL FACE", "black", (x - .008, y, z), r * .93, .005, n=36)
    for k, a in enumerate(np.linspace(-.75 * math.pi, .75 * math.pi, 31)):
        d.pipe("SCALE MARK", "cream", [(x - .012, y + q * r * math.sin(a), z + q * r * math.cos(a))
                                      for q in (.68 if k % 5 == 0 else .78, .87)], .00135, n=5)
    d.pipe("NEEDLE", "red_hose", [(x - .015, y, z), (x - .015, y + .55 * r, z - .48 * r)], .002)
    d.disc("NEEDLE BOSS", "steel", (x - .016, y, z), .005, .006)


def cockpit(d):
    from .cab_inside import seats
    m = d.m
    m.parts = [p for p in m.parts if not p.name.startswith("SEAT")]
    facts = dict(hip_high=.448, back=.53, low_back=.52, foot=.21, hand=1)
    for i, y in enumerate((.5, -.178, -.65)):
        choice = seats.MODULES[0 if not i else 3]
        seat = seats.front(modular.values(choice, {"armrest": "no"}, facts).at("full", True))
        mount(m, seat, (-.978, y, .69), f"seat{i}_")
    pedals_at(m, (-.225, .452, .691))
    d.box("HEATER CASE", "van_trim", (-.319, 0, 1.10), (.245, .31, .48), .03)
    for y in (.415, .585):
        dial(d, -.456, y, 1.455, .068)
    d.box("INSTRUMENT HOOD", "black", (-.402, .50, 1.534), (.211, .422, .023), .010)
    d.box("DISPLAY", "gloss", (-.43, 0., 1.380), (.013, .245, .132), .005)
    for i, width in enumerate((.154, .08, .11, .13)):
        d.box("SCREEN LINE", "white_lamp", (-.437, .09 - width / 2, 1.419 - i * .023), (.002, width, .004), 0)
    for y in (-.807, -.4, .20, .803):
        d.box("VENT SOCKET", "black", (-.46, y, 1.38), (.055, .121, .084), .009)
        for z in np.linspace(1.35, 1.41, 5):
            d.box("VENT VANE", "grey", (-.49, y, z), (.013, .109, .004), .001)
    for y in (-.082, 0., .082):
        d.disc("HEATER KNOB", "rubber", (-.458, y, 1.237), .032, .041)
        d.box("INDEX", "white_lamp", (-.479, y, 1.258), (.002, .003, .014), 0)
    d.pipe("SELECTOR", "steel", [(-.421, .071, 1.052), (-.54, .071, 1.1), (-.56, .071, 1.158)], .011)
    d.box("SELECTOR GRIP", "black", (-.56, .071, 1.166), (.07, .065, .085), .026)
    for y in (.50, -.53):
        d.box("MAT", "rubber", (-.544, y, .695), (.44, .491, .009), .004)
        for q in np.linspace(y - .219, y + .219, 21):
            d.box("MAT RIB", "dark", (-.544, q, .701), (.404, .009, .004), 0)
