"""Truck service connections in metres. A fitting points OUT of its owner at either end.

The local schedules below are used both by the shape makers and by truck().
Keep the installation schedule apart from the fitted lines, so that a missing
hose or a swap between two identical fittings is detectable.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from math import atan2, cos, dist, isfinite, sin, sqrt

import numpy as np


def unit(a, b):
    length = dist(a, b)
    if length < 1e-9:
        raise ValueError("A pipe leg has no length.")
    return tuple((y-x)/length for x, y in zip(a, b))


def plus(a, b, scale=1.):
    return tuple(x + scale*y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def elbows(way, radius, preferred=0.):
    """Circular fillets with straight lands at both ends. Reject a tight
    corner rather than silently making a smaller die fit the available space.
    """
    yield way[0]
    last = 0.
    for i, (a, b, c) in enumerate(zip(way, way[1:], way[2:])):
        u, v = unit(a, b), unit(b, c)
        co = min(1., max(-1., dot(u, v)))
        if co > .9999999:
            continue
        if co < -.999999:
            raise ValueError("A return bend needs room between its legs.")
        si = sqrt(1 - co*co)
        angle = atan2(si, co)
        # A long run can take a larger die. Reserve the next bend's
        # minimum straight length before taking up any of its room.
        r = radius
        if preferred > radius:
            room = dist(b, c)
            if i+3 < len(way):
                cosine = dot(v, unit(c, way[i+3]))
                room -= radius * sqrt(max(0., 1-cosine)/max(1e-10, 1+cosine))
            r = max(r, min(preferred, .93*min(dist(a,b)-last, room)*(1+co)/si))
        cut = r * si / (1 + co)
        if cut + last >= dist(a, b) or cut >= dist(b, c):
            raise ValueError(f"No room for a {radius*1000:g} mm elbow at {b}.")
        last = cut
        start = plus(b, u, -cut)
        normal = tuple((y - co*x)/si for x, y in zip(u, v))
        n = max(3, round(angle*3))
        for i in range(n+1):
            t = angle*i/n
            yield plus(plus(start, u, r*sin(t)), normal, r*(1 - cos(t)))
    yield way[-1]


@dataclass(frozen=True)
class Port:
    name: str
    part: str
    node: str
    kind: str
    at: tuple
    direction: tuple
    diameter: float

    def moved(self, matrix):
        return replace(self, at=tuple(matrix[:3, :3] @ self.at + matrix[:3, 3]),
                       direction=tuple(matrix[:3, :3] @ self.direction))


@dataclass(frozen=True)
class Line:
    start: str
    end: str
    kind: str
    diameter: float
    bend: float
    points: tuple
    shape: str
    material: str
    length: float
    loop: tuple = ()

    def draw(self, sides=7, node="body"):
        from .kit import tube
        return tube(self.shape, self.material, self.points, self.diameter/2, sides, node, bisect=True)


def length(pts):
    return sum(map(dist, pts, pts[1:]))


def flex(a, b, size, bow):
    """Lay the spare length into a service loop. Keep both straight tails
    tangent to the sockets. Solve amplitude, never scale the hose with travel.
    """
    x, y = np.array(a.at), np.array(b.at)
    lead = min(.045, size*.075)
    p, q = x + lead*np.array(a.direction), y + lead*np.array(b.direction)
    if size < 2*lead + dist(p, q):
        raise ValueError(f"The hose from {a.name} to {b.name} pulls tight.")
    t = np.linspace(0, 1, 21)[:, None]
    # Ease the straight run through the crown of the loop. A narrow
    # sine bow alone can kink at the crown as the wheel rises.
    u = t - .055*np.sin(2*np.pi*t) if a.kind in ("brake air", "sensor") else t
    mid = (1-u)*p + u*q
    offset = np.sin(np.pi*t)*bow
    low, high = 0., size
    for _ in range(18):
        h = (low+high)*.5
        pts = mid + offset*h
        if np.linalg.norm(np.diff(pts, axis=0), axis=1).sum() < size-2*lead:
            low = h
        else:
            high = h
    return (a.at, *map(tuple, pts), b.at)


def through(a, b, lower, upper, r):
    """Segment versus a reserved rectangular space expanded by the hose wall."""
    lo, hi = 0., 1.
    for x, y, l, h in zip(a, b, lower, upper):
        if abs(x-y) < 1e-12:
            if x < l-r or x > h+r:
                return False
        else:
            i, j = (l-r-x)/(y-x), (h+r-x)/(y-x)
            lo, hi = max(lo, min(i, j)), min(hi, max(i, j))
            if lo > hi:
                return False
    return True


@dataclass
class Network:
    ports: dict = field(default_factory=dict)
    lines: dict = field(default_factory=dict)
    required: dict = field(default_factory=dict)
    obstacles: list = field(default_factory=list)

    def connect(self, name, kind, diameter, bend, start, end, way, shape, mat="black",
                *, nodes=("body", "body"), loop=(), spare=0.):
        """Install unions at the two component datums and form a pipe between them."""
        pts = tuple(map(tuple, way))
        a = Port(name+" feed", start, nodes[0], kind, pts[0], unit(pts[0], pts[1]), diameter)
        b = Port(name+" socket", end, nodes[1], kind, pts[-1], unit(pts[-1], pts[-2]), diameter)
        if name in self.required:
            raise ValueError(f"Two lines are called {name}.")
        self.required[name] = (a, b)
        self.ports.update({a.name: a, b.name: b})
        if loop:
            size = dist(a.at, b.at) + spare
            pts = flex(a, b, size, loop)
        else:
            pts = tuple(elbows(pts, bend, diameter*.68 if kind in ("charge air", "coolant") else 0.))
            size = length(pts)
        self.lines[name] = Line(a.name, b.name, kind, diameter, bend, pts, shape, mat, size, loop)

    def install(self, other, at, prefix="", node_prefix="", side=1):
        def direction(p):
            return p[0], side*p[1], p[2]

        def place(port):
            node = node_prefix+port.node if port.node != "body" else "body"
            return replace(port, name=prefix+port.name, at=plus(direction(port.at), at), node=node,
                           direction=direction(port.direction))
        for key, ends in other.required.items():
            self.required[prefix+key] = tuple(map(place, ends))
        for key, port in other.ports.items():
            self.ports[prefix+key] = place(port)
        for key, line in other.lines.items():
            self.lines[prefix+key] = replace(line, start=prefix+line.start, end=prefix+line.end,
                                               points=tuple(plus(direction(p), at) for p in line.points))
        self.obstacles.extend((name, plus(lo, at), plus(hi, at)) for name, lo, hi in other.obstacles)

    def posed(self, matrices):
        # Do not let the length solver reattach an already loose hose or
        # reconstruct the list of required services from surviving parts.
        if self.check():
            return self
        result = Network(obstacles=self.obstacles)
        for key, port in self.ports.items():
            result.ports[key] = port.moved(matrices[port.node]) if port.node in matrices else port
        for key, line in self.lines.items():
            a, b = result.ports[line.start], result.ports[line.end]
            result.required[key] = tuple(p.moved(matrices[p.node]) if p.node in matrices else p
                                         for p in self.required[key])
            if line.loop:
                line = replace(line, points=flex(a, b, line.length, line.loop))
            elif a.node == b.node and a.node in matrices:
                m = matrices[a.node]
                line = replace(line, points=tuple(map(tuple, np.array(line.points) @ m[:3, :3].T + m[:3, 3])))
            result.lines[key] = line
        return result

    def check(self):
        issues = []
        for key, ends in self.required.items():
            if key not in self.lines:
                issues.append(f"{ends[0].part} needs {key} to {ends[1].part}.")
        for key, line in self.lines.items():
            if key not in self.required:
                issues.append(f"{key} has no place on this truck.")
                continue
            if not line.shape or not line.material:
                issues.append(f"{key} needs a shape and a material.")
            if not all(isfinite(x) and x > 0 for x in (line.length, line.diameter, line.bend)):
                issues.append(f"{key} needs a positive length, diameter and bend radius.")
                continue
            pts = line.points
            if len(pts) < 2 or not all(isfinite(x) for p in pts for x in p) or any(
                    dist(a, b) < 1e-8 for a, b in zip(pts, pts[1:])):
                issues.append(f"{key} has a missing or collapsed leg.")
                continue
            for name, expected, p, q in zip((line.start, line.end), self.required[key],
                                             (pts[0], pts[-1]), (pts[1], pts[-2])):
                port = self.ports.get(name)
                if (port != expected or port.kind != line.kind or port.diameter != line.diameter
                        or not port.part or not port.node or dist(port.at, p) > .002
                        or dist(unit(p, q), port.direction) > .001):
                    issues.append(f"{key} must enter {expected.part} at {expected.name} along its axis.")
            if abs(length(pts)-line.length) > .0001:
                issues.append(f"{key} has changed length.")
            for a, b, c in zip(pts, pts[1:], pts[2:]):
                co = dot(unit(a, b), unit(b, c))
                # Circumradius of three successive ring centres.
                if co < -.999999 or dist(a, c)**2 + 1e-12 < 4*line.bend**2*(1-co*co):
                    issues.append(f"{key} bends too sharply.")
                    break
            bounds = [(min(axis), max(axis)) for axis in zip(*pts)]
            r = line.diameter/2
            for part, lo, hi in self.obstacles:
                if any(b < x-r or a > y+r for (a, b), x, y in zip(bounds, lo, hi)):
                    continue
                if any(through(a, b, lo, hi, line.diameter/2) for a, b in zip(pts, pts[1:])):
                    issues.append(f"{key} goes through {part}.")
        return issues


def axle_services(v):
    """Both ends are on the outside of the web. The two branches share a
    bolted modulator, never a hole drilled through the channel flange.
    """
    from .chassis.springs import pin_y
    net = Network()
    z, h = v.axle_z, v.frame_z
    disc = v.track - (.16 if v.twin else .155)
    deep = v.rim_r*.83 - .105
    for side, s in (("left", 1), ("right", -1)):
        node = ("knuckle." + side[0].upper()) if v.steered else "beam"
        lever = (-sqrt(.75)*deep, s*(disc-.095), z+.5*deep)
        can = plus(lever, (0, -s*.05888, .07912))
        target = (-.125, s*.462, h-.20)
        net.connect(side+" brake", "brake air", .015, .018, "brake cylinder", "brake valve",
                    [can, plus(can, (0, -s*.05, 0) if v.twin else (0, 0, .05)), plus(target, (0, s*.05, 0)), target],
                    "BRAKE HOSE", nodes=(node, "body"), loop=(.8, -s*.6, 0.) if v.twin else (-1., 0., 0.), spare=.196)
        pickup = (.090, s*(pin_y(v)+.01 if v.steered else disc-.08), z+.015)
        target = (.135, s*.462, h-.20)
        net.connect(side+" speed", "sensor", .009, .011, "hub carrier", "ABS socket",
                    [pickup, plus(pickup, (0, -s*.05, 0) if v.twin else (.025, -s*.05, 0) if v.steered else (.06, 0, 0)), plus(target, (-.04, s*.014, 0) if v.twin else (0, s*.04, 0)), target],
                    "SENSOR CABLE", nodes=(node, "body"), loop=(-.81, -s*.56, -.18) if v.twin else (.76, -s*.62, -.20) if v.driven else (.94, -s*.26, -.28) if v._got.get("plumbed") else (.965, -s*.26, 0.), spare=.205 if v.twin else .24)
    if v._got.get("plumbed") and v.steered and not v.first and v.springs != "independent":
        from .chassis.springs import tie_height
        a, b = (-.268, .070, tie_height(v)-.045), (0,.295,h-.320)
        net.connect("steer motor", "24 V", .014, .014, "servo motor", "steering control",
                    [a,plus(a,(0,.06,0)),plus(b,(0,0,-.055)),b],"SERVO LOOM",
                    nodes=("beam","body"),loop=(-1.,0.,0.),spare=.205)
    if v.lead and v.first and v.springs != "independent":
        for i, label in enumerate(("pressure", "return")):
            y = (.477 + .044*i)*v._got.get("plumbed",1)
            net.connect("steering "+label, "steering oil", .020, .034, "steering gear", "steering manifold",
                        [(.37, y, h-.14), (.295, y, h-.14), (.205, y, h-.075), (.115, y, h-.075)],
                        "STEERING HOSE")
    if v.lock and v.driven and v.final != "electric":
        f, small = (-1 if v.lead else 1), v.final == "hub"
        off = -.20 if v.lead else 0
        pins = [(.070, off + .165, (.165 if small else .235)*.5)]
        if v.through:
            pins.append((.210 if small else .235, off + (.074 if small else .1025), .15))
        for k, (x, y, dz) in enumerate(pins):
            a = (f*(x+.063), y, z+dz+.044)
            b = (f*(.272+.046*k), .336, h-.20)
            net.connect("through lock" if k else "axle lock", "brake air", .012, .012,
                        "lock cylinder", "lock solenoid", [a, plus(a, (0, 0, .05)), plus(b, (0, -.05, 0)), b],
                        "LOCK HOSE", nodes=("beam", "body"), loop=(-f, 0., 0.), spare=.161)
    if v.final == "electric":
        for s, end in ((1, "front"), (-1, "rear")):
            for k, phase in enumerate("UVW"):
                a = (s*(.211+.034*k), -.095, z+.175)
                b = (s*(.258+.036*k), -.33, h-.193)
                net.connect(end+" "+phase, "high voltage", .024, .023, "motor terminal", "axle inverter",
                            [a, plus(a, (0, -.06, 0)), plus(b, (0, .06, 0)), b], "HIGH-VOLTAGE CABLE",
                            "orange_plate", nodes=("beam", "body"), loop=(-s*.72, 0., .694), spare=.14)
    return net


def lamps(h):
    net = Network()
    for name, s in (("left", 1), ("right", -1)):
        z = .70-h
        net.connect(name+" lights", "24 V", .014, .022, "lamp grommet", "rear harness",
                    [(.005, s*.83, z), (.065, s*.83, z), (.065, s*.58, z+.022),
                     (.065, s*.525, -.12), (.065, s*.440, -.12)], "LAMP CABLE")
    return net


def cooler_centres(v, fan_x):
    """Radiator and charge core along the engine axis, including the short two-core pack."""
    if v._got.get("compact"):
        return v.cooler_x, v.cooler_x + .050
    xr = max(fan_x + .185, v.cooler_x)
    return xr, xr + .085


def cooling(v):
    """The upper and lower moulded elbows turn behind the blade plane.
    In front of it keep their centres outside the shroud until the side tank.
    """
    n = Network()
    p = {q[0]: q[1:] for q in v.ports}
    x, _, z = p["fan"]
    xr, xc = cooler_centres(v, x)
    compact = v._got.get("compact", False)
    low, top = v.cooler_z
    side = v.cooler_w*.5
    electric = "charge_in" not in p
    y = -max(side+.040, v.fan_r+.067)
    for hot, label in ((True, "coolant feed"), (False, "coolant return")):
        a = p["water_out" if hot else "water_in"]
        e = (xr-(.023 if compact else .0375), .030-side, top-.12 if hot else low+.13)
        if hot:
            # 1017j's turn around the right side, with a branch on the water neck.
            way = [a, plus(a, (.020, 0, .050)), (x-.075, -.295, z+.15),
                   (x-.045, y, z+.105), (xr-.092, y, e[2]), e]
        else:
            # Approach the lower tank from below, inside the rail flange.
            # A side entry here trapped the return between the fan and web.
            e = (xr, -.305, low+.025)
            way = [a, (x-.104, -.25, low+.105), (x-.104, -.25, low-.051),
                   (xr, -.305, low-.051), e]
        if electric and hot:
            e = (xr-.0375, -.31, top-.075)
            way = [a, (x-.083, -.287, a[2]+.037), (x-.083, -.314, top-.054),
                   (xr-.106, -.356, top-.058), e]
        n.connect(label, "coolant", .048 if hot or electric else .060, .026,
                  "pump manifold" if electric else "thermostat" if hot else "water pump",
                  "radiator tank", way, "WATER HOSE", "rubber")
    a = (xr-.02, -.27, top+.020)
    vent = [(xr-.12, -.28, top+.084), (x-.085, -.272, top+.06), (x-.12, -.255, .18)] if electric else [
        (xr-.08, -.365, top+.015), (x-.045, y-.030, z+.21), (x-.11, -.35, z+.21)]
    n.connect("vent", "coolant", .024, .020, "header tank", "hot water tee",
              [a, *vent, p["water_out"]], "WATER HOSE", "rubber")
    if not electric:
        for s, name in ((1, "charge in"), (-1, "charge out")):
            a = p[name.replace(" ", "_")]
            y1 = s*max(side+.050, v.fan_r+.080)
            # On the short bonnet bring the cast elbow back to the rear
            # face of the tank so its full diameter clears the grille.
            e = (xc-(.022 if compact else .012), y1, low+.8*(top-low))
            n.connect(name, "charge air", .088 if v.fan_r < .37 else .096, .033,
                      "inlet manifold" if s > 0 else "turbo", "charge cooler",
                      [a, plus(a, (.055, 0, 0)), (a[0]+.106, y1, a[2]-(.04 if s > 0 else 0)),
                       (xr-.06, y1, e[2]), e], "CHARGE AIR PIPE", "cast_alu")
    return n


def truck(lay):
    result = Network()
    # The bonnet grille sets the installed depth of the cooler.
    pieces = lay.full_pieces() if lay.cab.bonnets or lay.sp.get("quality") == "full" else lay.pieces(full=True)
    for i, piece in enumerate(pieces):
        if piece.kind == "axle":
            result.install(axle_services(piece.v), piece.at, piece.prefix, piece.prefix)
        elif piece.kind == "rails":
            result.install(backbone(piece.v), piece.at)
            if "installation" in piece.v._got:
                from .chassis._circuits import network
                result.install(network(piece.v), piece.at)
        elif piece.kind == "gearbox" and piece.v._got.get("pump"):
            result.install(take_off(piece.module.length, 1 if piece.v.transfer else -1, piece.v.tilt), piece.at)
        elif piece.kind == "exhaust":
            result.install(exhaust(piece.v.run), piece.at)
        elif piece.kind == "cooling":
            result.install(cooling(piece.v), piece.at)
        elif piece.kind == "thing" and piece.module.id in ("lamps", "lamps_round"):
            result.install(lamps(piece.v.frame_z), piece.at)
        elif piece.kind == "thing" and piece.module.id in ("tank", "battery", "adblue", "traction"):
            result.install(side_pack(piece.v, piece.module.id), piece.at,
                           f"{piece.module.id} {i}.", side=piece.turn[1])
    if lay.drive.engine.fan_r:
        for key in ("coolant feed", "coolant return"):
            if key not in result.required:
                raise ValueError(f"The engine needs its {key} at the radiator.")
    for i in range(len(lay.xs)):
        for side in ("left", "right"):
            if f"axle{i+1}.{side} brake" not in result.required:
                raise ValueError(f"Axle {i+1} needs a {side} brake hose.")
    return result


# Behind the retarder cooler, rear gearbox and electric motor feet.
BUNDLE_START = -1.545


def backbone(v):
    """Follow the lower flange on rubber-lined clips, below the deep tie bars.
    """
    net = Network()
    from .chassis.rails import members
    for s in (-1, 1):
        net.obstacles.append(("rail web", (-v.length, s*.421-.004, -.27), (v.front, s*.421+.004, 0)))
    for x, kind in members(v):
        w, low = {"deep": (.05, -.23), "open": (.0375, -.185), "tube": (.057, -.192)}[kind]
        net.obstacles.append(("crossmember", (x-w, -.405, low), (x+w, .405, -.030)))
    if "installation" in v._got:
        return net
    source = v._got.get("power_source", "diesel")
    feeds = (("return", "fuel", .014, "black"), ("supply", "fuel", .018, "black"),
             ("auxiliary", "24 V", .018, "black"), ("dosing", "urea", .012, "black"))
    if source in ("electric", "fuel_cell"):
        feeds = (("thermal return", "coolant", .018, "black"), ("thermal feed", "coolant", .018, "black"),
                 ("DC supply", "high voltage", .018, "orange_plate"),
                 ("cell feed", "hydrogen", .012, "steel") if source == "fuel_cell" else
                 ("DC return", "high voltage", .018, "orange_plate"))
    elif source == "gas":
        feeds = (("tank pressure", "sensor", .012, "black"), ("supply", "gas", .018, "steel"), *feeds[2:])
    for s, circuits in ((1, (("service", "brake air", .013, "yellow_hose"),
                             ("park", "brake air", .013, "red_hose"),
                             ("control", "sensor", .012, "black"), ("lighting", "24 V", .018, "black"))),
                        (-1, feeds)):
        for i, (name, kind, diameter, mat) in enumerate(circuits):
            y = s*(.271 + .020*i)
            net.connect(name, kind, diameter, .045, "front distribution block", "rear distribution block",
                        [(BUNDLE_START, y, -.248), (-v.length+.16, y, -.248)], "PIPE", mat)
    x = min(-1.75, v.axles_x[0]+1.62)-.72
    for s, label in ((1,"service"), (-1,"parking")):
        net.connect(label+" reservoir", "brake air", .016, .035, "air tank", "dryer valve",
                    [(x,s*.178,-.385), (x-.10,s*.178,-.385),
                     (x-.19,s*.282,-.365), (x-.19,s*.315,-.331)], "AIR PIPE")
    return net


def side_pack(v, module):
    """From sender, plug or battery to sealed connections on the outside
    of the web. A right-hand installation mirrors the entire pack.
    """
    net = Network()
    if module == "tank":
        from .chassis.on_frame import tank_room
        x = -.55*tank_room(v)
        z = -.38 + (.3225 if v.style == "drum" else .31)
        for i, key in enumerate(("pickup", "leak off")):
            net.connect(key, "fuel", .014 if i else .018, .035, "tank sender", "fuel manifold",
                        [(x+.012-.024*i,.76,z+.012), (x+.05-.10*i,.64,z+.052),
                         (x+.03-.09*i,.51,-.034), (x-.10-.06*i,.45,-.10-.02*i)], "FUEL HOSE")
    elif module == "battery":
        for i, key in enumerate(("positive", "earth")):
            net.connect(key, "24 V", .024, .040, "battery box", "isolator" if not i else "earth stud",
                        [(-.14-.06*i,.56,-.34), (-.14-.07*i,.50,-.26+.02*i),
                         (-.20-.08*i,.45,-.16-.02*i)], "BATTERY CABLE", "black" if i else "red_hose")
    elif module == "adblue":
        x = -v.length
        for i, key in enumerate(("delivery", "purge")):
            net.connect(key, "urea", .018, .035, "urea sender", "dosing manifold",
                        [(x+.12-.03*i,.73,-.01), (x+.10-.04*i,.52,.01-.015*i),
                         (x+.04-.02*i,.45,-.08-.02*i)], "ADBLUE HOSE")
    elif module == "traction":
        count = max(1, round(v.length/.62))
        for i in range(count):
            x = -v.length/count*(i+.5)
            net.connect(f"pack {i+1}", "high voltage", .030, .047, "pack outlet", "HV junction",
                        [(x+.06,.59,-.03), (x+.02,.51,-.02), (x-.06,.46,-.06),
                         (x-.20,.45,-.09)], "HIGH-VOLTAGE CABLE", "orange_plate")
            for j, key in enumerate(("cold", "hot")):
                net.connect(f"pack {i+1} {key}", "coolant", .026, .035, "pack cold plate", "thermal manifold",
                            [(x-.10-.05*j,.61,-.084), (x-.12-.05*j,.53,-.03-.02*j),
                             (x-.155-.05*j,.470,-.13-.04*j)], "COOLANT HOSE")
    return net


def cab_looms(cab, tilt=0.):
    """Five frame-to-cab connections at the near hinge. A rear crossing
    would need over two metres of spare cable on a sleeper. Put the fixed
    socket bank under the pivot and the moving one on its return arm.
    """
    from .cab_kit import _ry
    if not 0 <= tilt <= 1:
        raise ValueError("The tilt is outside the cab stops.")
    x, _, z = cab.pivot
    net = Network()
    sockets = (("ignition", "24 V"), ("instruments", "sensor"), ("signals", "24 V"),
               ("parking control", "brake air"), ("service control", "brake air"))
    links = [k for k in cab.links if k.kind == "hose"]
    for i, (k, (name, kind)) in enumerate(zip(links, sockets)):
        y = .477+i*.039
        a, b = (x-.046,y,z-.076), (x-.199,y,z+.05)
        net.connect(name, kind, 2*k.r, k.r, "hinge bracket", "cab hinge arm",
                    [a, plus(a, (-.04,0,0)), plus(b, (0,0,-.04)), b],
                    "CAB LOOM", k.mat, nodes=("body", "cab"), loop=(-.766,0,-.643), spare=.18)
    m = np.eye(4)
    m[:3,:3] = _ry(np.radians(tilt*cab.tilt))
    m[:3,3] = cab.pivot - m[:3,:3] @ cab.pivot
    return net.posed({"cab":m})


def take_off(size, side, tilt=0.):
    """The pair of ports on the P.T.O. pump. The frame-side half of the
    disconnect is on a bridge from the inside face of the frame rail.
    """
    from .drivelines._draw import lean
    net = Network()
    x = -size+.175
    for i, label in enumerate(("suction", "pressure")):
        route = [(x-.10, .235, -.155), (x-.10, .28, -.155),
                 (x-.15, .315, -.135), (x-.30, .340, -.095), (x-.46, .345, -.085)]
        if i:
            route = [(x-.155, .185, -.155), (x-.20, .187, -.155),
                     (x-.26, .225, -.125), (x-.36, .285, -.080), (x-.46, .290, -.075)]
        net.connect("pump "+label, "oil", .026 if i else .046, .044,
                    "hydraulic pump", "body oil coupling", [lean(tilt) @ (u,side*v,w) for u,v,w in route],
                    "HYDRAULIC HOSE", "rubber")
    return net


def exhaust(run):
    """The upright has a transverse inlet. Approach the side can lengthwise.
    Both receiver caps use the joint in Drive.run, including the 3 degree lean.
    """
    a, e = run[:3], run[3:]
    upright = e[1] > -.60
    net = Network()
    if upright:
        path = [a, plus(a, (0,0,-.121)), ((a[0]+e[0])/2,-.54,a[2]-.121),
                plus(e, (.075,.033,0)), e]
    else:
        path = [a, plus(a, (0,0,-.125)), plus(e, (.15,0,0)), e]
    net.connect("exhaust", "exhaust", .112, .055, "flexible downpipe",
                "vertical silencer" if upright else "frame silencer", path, "EXHAUST PIPE", "hot")
    return net
