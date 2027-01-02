"""1042d · Reach truck battery exchange, service access and moving services."""
from __future__ import annotations

import math

import numpy as np

from ..kit import Model, join, rbox, tube
from ..port_kit import written
from ..machine_arm import Line, Move, Node, Put, Ram, turn
from ..machine_frame import Shape
from ._service import panel

MOVES = (Move("battery", "Battery out (Full)", 0, 100, "%"), Move("service", "Rear cover (Full)", 0, 100, "%"))


def fit(r, v, base, q):
    a, b, x, y = q["battery"], q["front"], q["rear"], q["y"]
    for line in r.lines:
        if line.shape == "chain":
            line.full_shape = "reach_leaf"
    r.moves.extend(MOVES)
    r.groups.append(("battery", "service"))
    for n in (Node("gate", "Battery gate", base, (a + .008, y, v.floor), "z", lambda p, at: min(p["battery"] * 4.5, 90)),
              Node("runner", "Middle runners", base, (a, 0, v.floor), "slide", lambda p, at: max(0, p["battery"] - 20) * (2*y - .03) / 160, (0, 1, 0)),
              Node("tray", "Cell tray", base, (a, 0, v.floor), "slide", lambda p, at: max(0, p["battery"] - 20) * (2*y - .03) / 80, (0, 1, 0)),
              Node("cover", "Motor access", base, (x, .10-y, v.deck), "z", lambda p, at: p["service"] * .98),
              Node("reel", "Spring return drum", base, (b - .117, 0, .205), "y", lambda p, at: -math.degrees(p["reach"] / .087))):
        r.nodes[n.id] = n
    u, _, z = r.nodes["nod"].at
    # Leave at least 3 mm between the 49 mm tilt foot and the nearer cheek.
    clear = next(p.v["bend"] for p in r.puts if p.shape == "lm_carriage") / 2 - .040
    tilt_y = min(.145, clear - .028)
    for node in ("gate", "tray", "runner", "cover", "reel", base, "reach", "nod", "carriage", "side"):
        r.puts.append(Put("reach_service", {"part": node, "sizes": (a, b, x, y, v.floor, v.deck, q["tower"], u, z, r.nodes["mast"].at[0], tilt_y)}, node, kind="body", full_only=True))
    for i, yy in enumerate((-.0225, .0225)):
        def feed(at, p, y=yy):
            return [(b-.117, y, .292), at("reach", (r.nodes["mast"].at[0]-.069, y, .292), base)]
        r.lines.append(Line(f"drum_{i}", "Reach pressure" if i else "Reach return", base, feed, "hose", {"r": .007}, False, full_only=True))
    r.rams += [Ram("shift", "Side shift", ("nod", (u, -.16, z+.135)), ("side", (u, .074, z+.135)), .016, (1, 0, 0), full_only=True),
               Ram("fork_tilt", "Carriage tilt", ("carriage", (u - .079, tilt_y, z + .045)), ("nod", (u, tilt_y, z + .201)), .014, full_only=True)]


def leaf(v):
    """Two interlaced pairs of plates, joined at their pin centres along the pitch line."""
    path = np.asarray(v.points)
    d = np.r_[0., np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    n = max(2, round(d[-1] / .0381))
    stations = np.linspace(0, d[-1], n+1)
    pins = np.column_stack([np.interp(stations, d, axis) for axis in path.T])
    step = v.wide / 4
    out = []
    for i, (a, b) in enumerate(zip(pins, pins[1:])):
        dx, _, dz = b - a
        R = turn((0, 1, 0), math.degrees(math.atan2(-dz, dx)))
        plate = rbox("LEAF PLATE", "grease", (math.dist(a, b)+.007, step-.0006, v.thick), r=0, seg=0)
        for side in (-1, 1):
            y = side * step * (.5 if i % 2 else 1.5)
            out.append(plate.moved(R, (a+b)/2 + [0, y, 0]))
    pin = tube("CHAIN PIN", "steel", [(0, -.54*v.wide, 0), (0, .54*v.wide, 0)], v.thick*.31, 8)
    return Model([join(out), join([pin.moved(t=a) for a in pins])])


def service(v):
    a, b, x, y, f, d, tower, u, pivot, mast, tilt_y = v.sizes
    z, mid = (f + d) / 2, (a + b) / 2
    w, h = b - a, d - f
    out = []

    def box(name, mat, at, size, r=.003):
        out.append(rbox(name, mat, size, at, r, 2))

    def pipe(name, mat, r, *points):
        out.append(tube(name, mat, points, r, 16))

    if v.part == "runner":
        for s in (-1, 1):
            box("RUNNER WEB", "worn", (mid+s*.092, 0, f+.08), (.006, 2*y-.096, .039))
            for z0 in (.062, .098):
                box("RUNNER FLANGE", "zinc", (mid+s*.087, 0, f+z0), (.014, 2*y-.096, .003), .001)
    elif v.part == "tray":
        # Captive rails telescope into the two channels under the cell tray.
        for s in (-1, 1):
            box("TRAY RUNNER", "worn", (mid+s*.082, 0, f+.08), (.012, 2*y-.112, .03))
        span = y - .086
        box("BATTERY TRAY", "greypaint", (mid, 0, f + .073), (.174, 2*span, .032))
        for s in (-1, 1):
            box("TRAY WALL", "greypaint", (mid + s*.084, 0, z-.019), (.006, 2*span, h-.19))
            box("TRAY END", "blackpaint", (mid, s*span, z), (.174, .007, h-.164))
            pipe("LIFT EYE", "zinc", .006, (mid-.046, s*span, d-.09), (mid-.046, s*span, d-.058), (mid+.046, s*span, d-.058), (mid+.046, s*span, d-.09))
        pitch = 2 * (span-.006) / 12
        for i in range(24):
            row, col = divmod(i, 12)
            cx = mid + (.039 if row else -.039)
            cy = (col - 5.5) * pitch * (1 if row else -1)
            box("2 V CELL", "plastic", (cx, cy, z-.019), (.075, pitch-.003, h-.22), .006)
            box("CELL LID", "blackpaint", (cx, cy, d-.128), (.073, pitch-.005, .012))
            pipe("FILL CAP", "body", .013, (cx, cy, d-.122), (cx, cy, d-.104))
            for s in (-1, 1):
                pipe("POST", "zinc", .007, (cx, cy+s*.028, d-.122), (cx, cy+s*.028, d-.099))
            if i:
                pipe("CELL LINK", "rubber", .006, end, (cx, cy + (-.028 if row else .028), d-.101))
            end = (cx, cy + (.028 if row else -.028), d-.101)
        box("DISCONNECT", "gasred", (mid, -span+.024, d-.081), (.11, .047, .035))
    elif v.part == "gate":
        out.extend(panel(mid, y, z, w-.016, h-.054, 1))
        out.extend(written("FR 16", .036, (mid, y+.003, z+.092), (0, 1, 0), mat="white"))
        for j in range(3):
            box("WARNING BAND", "ink", (mid+.056*(j-1), y+.003, z-.124), (.047, .002, .012), 0)
        pipe("GATE PIN", "zinc", .008, (a+.008, y, f+.08), (a+.008, y, d-.08))
    elif v.part == "cover":
        out.extend(p.moved(turn((0, 0, 1), 90), (x, 0, z)) for p in panel(0, 0, 0, 2*y-.20, h-.049, 1, vent=True))
        out.extend(written("FRESING", .045, (x-.003, 0, z+.23), (-1, 0, 0), mat="white"))
        pipe("HINGE PIN", "zinc", .009, (x, .10-y, f+.055), (x, .10-y, d-.055))
    elif v.part == "reel":
        rx = b - .117
        for s in (-1, 1):
            pipe("SPOOL FLANGE", "blackpaint", .101, (rx, s*.049, .205), (rx, s*.055, .205))
        pipe("HOSE DRUM", "zinc", .080, (rx, -.05, .205), (rx, .05, .205))
        for k in range(6):
            def point(i):
                t = 2*math.pi*i/32
                return rx+.087*math.sin(t), (k-2.5)*.015, .205+.087*math.cos(t)
            out.append(tube("WOUND HOSE", "rubber", [point(i) for i in range(32)], .007, 8, closed=True))
    elif v.part == "reach":
        box("REACH MANIFOLD", "zinc", (mast-.069, 0, .292), (.05, .104, .04))
    elif v.part in ("nod", "carriage", "side"):
        if v.part == "carriage":
            for s in (-1, 1):
                pipe("TILT PIN", "zinc", .014, (u, s*.13, pivot), (u, s*.20, pivot))
                box("PIN EAR", "blackpaint", (u-.031, s*.18, pivot), (.094, .014, .043))
            box("TILT FOOT", "blackpaint", (u-.079, tilt_y, pivot+.045), (.044, .049, .042))
        elif v.part == "nod":
            box("TILT CROSSHEAD", "blackpaint", (u, 0, pivot+.201), (.026, .382, .030))
            for s in (-1, 1):
                box("TILT ARM", "blackpaint", (u, s*.16, pivot+.1), (.023, .012, .231))
            box("SHIFT FOOT", "blackpaint", (u, -.16, pivot+.135), (.039, .035, .066))
        else:
            # Hang the moving lug off the lower bar. Even at +50 mm the
            # outside edge stays 13 mm short of the right-hand tilt arm.
            box("SHIFT EAR", "greypaint", (u, .074, pivot+.101), (.021, .034, .11))
    else:
        box("CONTROL DECK", "plastic", (mid, 0, d), (w, 2*y-.01, .032), .011)
        box("STEERING DECK", "plastic", ((x+tower)/2, 0, d), (tower-x, 2*y-.012, .036), .016)
        for s in (-1, 1):
            box("GUARD FOOT", "blackpaint", (x+.16, s*(y-.035), z), (.051, .05, h+.04))
            # The post sits on a cap carried by the outside of the battery pocket.
            box("GUARD FOOT", "blackpaint", (b-.011, s*(y-.035), z), (.022, .05, h))
            box("POST CAP", "blackpaint", (b-.038, s*(y-.035), d+.008), (.076, .05, .024))
            box("BATTERY GUIDE", "greypaint", (mid+s*.103, 0, f+.062), (.014, 2*y-.04, .08))
            box("BATTERY WALL", "body", (mid+s*(w/2-.006), 0, z), (.012, 2*y-.04, h-.038))
            box("REAR CORNER", "body", (x+.102, s*(y-.052), z), (.202, .10, h-.045), .038)
            box("HINGE BLOCK", "blackpaint", (x+.018, .10-y, z+s*.20), (.048, .032, .046))
            box("GATE STOP", "blackpaint", (a+.008, y-.014, z+s*.20), (.022, .041, .03))
            box("DRUM SUPPORT", "greypaint", (b-.117, s*.067, .28), (.04, .014, .20))
        out.extend(panel(mid, -y, z, w-.016, h-.054, -1))
        for j in range(11):
            yy = (j-5)*(y-.04)/5
            pipe("TRAY ROLLER", "greased", .017, (mid-.093, yy, f+.040), (mid+.093, yy, f+.040))
        pipe("SPOOL AXLE", "zinc", .015, (b-.117, -.077, .205), (b-.117, .077, .205))
        box("BULKHEAD", "greypaint", (tower-.005, 0, z), (.01, 2*y-.055, h-.025))
        box("INVERTER", "castiron", (x+.119, .21, z), (.108, .32, .404), .013)
        for j in range(15):
            box("COOLING FIN", "zinc", (x+.057, .065+j*.02, z), (.025, .006, .31), .002)
        pipe("PUMP", "castiron", .065, (x+.115, -.18, f+.067), (x+.115, -.18, d-.112))
        box("OIL TANK", "blackpaint", (x+.11, -.37, z), (.15, .20, .414), .018)
        pipe("FILLER", "body", .031, (x+.11, -.37, z+.205), (x+.11, -.37, z+.242))
        box("CONTACTOR", "plastic", (x+.11, .429, z), (.12, .095, .25))
        # Bolted feet, gland fittings and the two looms out of the controller.
        for cy in (.212, -.18, -.377, .43):
            box("EQUIPMENT FOOT", "chassis", (x+.126, cy, f+.042), (.168, .083, .064))
            box("MOUNTING STRAP", "chassis", (x+.177, cy, z), (.065, .039, h-.084))
        for zz in (.49, .85):
            pipe("PUMP BAND", "zinc", .069, (x+.115, -.18, zz), (x+.115, -.18, zz+.013))
        for k in range(3):
            yy = .092+k*.045
            pipe("MOTOR LEAD", "rubber", .009, (x+.079, yy, z+.191), (x+.079, yy, d-.063),
                 (x+.048, yy-.03, d-.042), (x+.049, -.017+k*.017, d-.042), (x+.069, -.017+k*.017, .741))
            pipe("GLAND", "zinc", .016, (x+.079, yy, z+.201), (x+.079, yy, z+.225))
        for cy in (.09, .307):
            for zz in (.516, .855):
                pipe("BOLT", "zinc", .009, (x+.039, cy, zz), (x+.069, cy, zz))
        box("FUSE COVER", "gasred", (x+.043, .431, z+.035), (.018, .079, .092))
        for s in (-1, 1):
            zz = z + s*.067
            pipe("SUCTION" if s < 0 else "RETURN", "rubber", .012, (x+.09, -.34, zz), (x+.044, -.262, zz), (x+.089, -.18, zz))
            pipe("POWER LEAD", "gasred" if s > 0 else "rubber", .009, (x+.11, .425, zz), (x+.043, .392, zz), (x+.078, .35, zz))
            for yy in (-.26, .392):
                box("CLIP", "zinc", (x+.048, yy, zz), (.036, .015, .032))
    return Model(out)


MODULES = (Shape("reach_leaf", "Leaf chain", leaf, asks=("points", "wide", "thick"), full=True),
           Shape("reach_service", "Reach truck service parts", service, asks=("part", "sizes"), full=True),)
