"""0890e5 · twin process banks. Pipe routes are listed from terminal to terminal in routes()."""
import math

import numpy as np

from .. import dredge_gear as D, ship_kit as K, steel_house as S
from ..production import block, station
from ..ship_frame import Field, Option
from ..ship_form import One
from .production_hull import lines, outfit
from .production_rig import balcony, crane, turret


def _frame(g, p, x, s, height):
    y = s * p.bank
    width = p.edge - p.rack - 1.6
    g.unit("bay_frame", x, y, 0, span=p.pitch - 2, width=width, rise=p.rise, height=height)
    if not g.v.near:
        return
    for z in np.arange(p.rise, p.rise + height + 1, 6):
        w = p.edge + (.72 if z > p.rise else -.2)
        g.many += K.guard([(x - p.pitch / 2 + 3, s * w, z), (x + p.pitch / 2 - 1, s * w, z)])
    # Upper skids leave a maintenance aisle on each side and a gap for the vessel nozzles.
    if p.n > 4 and x == p.xs[-4]:
        z = p.rise + (12 if height >= 12 else 6)
        side = y + s * 3.1
        g.unit("duplex_filters", x, side, z)
        for i in (-1, 1):
            g.box("FILTER GIRDER", "yellow", (x + 4 * i, y, z - .65), (.42, width, .4))
            g.run("FILTER FEED PIPE", [(x + i * 4.38, side, z + 1.7), (x + i * 6.1, side, z + 1.7),
                                        (x + i * 6.1, side, p.rise + 2.5), (x + i * 6.1, y, p.rise + 2.5),
                                        (x + i * 3.5, y, p.rise + 2.5)], .155)
    # Stair tower outside the diagonals. Leave a path round both ends of each stringer.
    u = x - p.pitch / 2 + 5.2
    if x == p.first + p.pitch / 2:
        g.parts += S.stairs(p.first - 3, s * (p.edge + 2.05), 0, p.rise, run=4.6, w=1)
    g.box("ENTRY", "louvre", (u - 3, s * (p.edge + 2.05), p.rise - .08), (1.2, 2.32, .16))
    for z in np.arange(p.rise, p.rise + height, 6):
        g.unit("switchback", u, s * (p.edge + 2.05), z)
    g.box("CATWALK", "louvre", (x, s * (p.edge + .6), p.rise - .1), (p.pitch, 1.34, .2))
    g.parts += S.cabinet((x, s * p.edge, p.rise + 1), (.6, .35, 1.21))
    if g.v.close:
        g.post("SENSOR", "yellow", x + .62, s * p.edge, p.rise, p.rise + 1.28, .045)
        g.post("BEACON", "lit_red", x + .62, s * p.edge, p.rise + 1.28, p.rise + 1.45, .08)
        for t in (0, 6):
            g.box("WORK LIGHT", "tube_light", (x, s * (p.edge + .3), p.rise + 5.7 + t), (1.3, .19, .17))
    if height > 6 and s > 0:
        g.light((x, s * (p.edge + .42), p.rise + 11.6), (0, .3, -1))


def _rack(g, p):
    h = p.rise
    g.box("SERVICE WALK", "grating", (p.middle, 0, h - .1), (p.last - p.first, 2 * p.rack, .2))
    if not g.v.near:
        return
    for x in np.linspace(p.first, p.last, 4 * p.n + 1):
        for s in (-1, 1):
            g.box("PORTAL", "yellow", (x, s * (p.rack - .22), (h + 11) / 2), (.36, .36, h + 11))
        for z in (h, h + 3.5, h + 7, h + 11):
            g.box("CROSS TIE", "signal", (x, 0, z - .48), (.32, 2 * p.rack, .44))
    for s in (-1, 1):
        y = s * (p.rack - .62)
        g.many += K.guard([(p.first, y, h), (p.last, y, h)])
        g.box("CABLE TRAY", "steel", (p.middle, y, h + 2.4), (p.last - p.first, .58, .12))
        if g.v.close:
            g.rod("LOOM", "black", (p.first, y, h + 2.52), (p.last, y, h + 2.52), .095)
            for x in p.xs:
                g.run("LOOM", [(x, y, h + 2.52), (x + .7, y, h + 2.52), (x + .7, s * (p.rack + .82), h + 2.52),
                               (x + .7, s * (p.rack + .82), h + 1)], .08, "black")
                g.box("GLAND BOX", "steel_blue", (x + .7, s * (p.rack + .82), h + .72), (.6, .45, .64))
    for s in (-1, 1):
        # Paired fire mains with two pump take-offs, one deluge station per bay.
        y = s * (p.edge - 1.36)
        g.run("FIRE MAIN PIPE", [(p.first + 1, y, 0), (p.first + 1, y, h - 1.48),
                                 (p.last - 1, y, h - 1.48), (p.last - 1, y, 0)], .15, "red")
        for u in p.xs:
            g.run("DELUGE PIPE", [(u + 2, y, h - 1.48), (u + 2, s * (p.edge + .18), h - 1.48),
                                   (u + 2, s * (p.edge + .18), h + 1), (u, s * (p.edge + .18), h + 1)], .08, "red")
    g.parts += S.stairs(p.first - 5, 0, 0, h, run=5, w=1.5)


def vessels(p):
    """Oil train in process order, opposite gas and water treatment. Small hull stacks the test drum."""
    x = p.xs
    if p.n == 4:
        return {"inlet": (x[3], 1, 1.7), "second": (x[2], 1, 1.65), "final": (x[2], -1, 1.52),
                "water": (x[1], 1, 1.45), "knockout": (x[3], -1, 1.62)}
    return {"inlet": (x[-2], 1, 2.2), "second": (x[-3], 1, 2.), "final": (x[-4], -1, 1.7),
            "water": (x[-4], 1, 1.6), "knockout": (x[-1], -1, 2.)}


def _machines(g, p):
    h, b = p.rise, p.bank
    for name, (x, s, r) in vessels(p).items():
        span = min(p.pitch - 4.6 - r, {"inlet": 13.8, "second": 12, "final": 10.3, "knockout": 10, "water": 8.4}[name])
        g.unit("separator", x, s * b, h, span=span, radius=r)
    x = p.xs[0]
    for s in (-1, 1):
        w = min(9, p.edge - p.rack - 3)
        g.box("SWITCH ROOM" if s > 0 else "TURBINE HOUSE", "upper", (x, b * s, h + 2.35), (14, w, 4.7))
        if g.v.near:
            for t in (-1, 1):
                g.box("INTAKE", "louvre", (x + t * 4, s * (b + w / 2), h + 2.55), (3.4, .18, 2.6))
                if g.v.close:
                    for k in range(10):
                        g.box("SLAT", "silver", (x + t * 4, s * (b + w / 2 + .12), h + 1.45 + .24 * k), (3.4, .14, .07))
            g.many += K.door((x, s * (b + w / 2), h), s * math.pi / 2)
        y = -b + s * 1.65
        g.box("UPTAKE", "steel", (x - 3, y, h + 6.7), (2.65, 2.65, 4))
        g.post("EXHAUST", "worn", x - 3, y, h + 8.7, 31, 1.14, 32)
        g.post("EXHAUST LIP", "black", x - 3, y, 29.6, 31.12, 1.19, 32)
        if g.v.near:
            for z in (17, 22, 27):
                g.post("STACK COLLAR", "silver", x - 3, y, z, z + .34, 1.24)
                g.beam("STACK BRACE", "steel", (x - 3, y, z), (x - 3, -b - s * 1.65, z - 5), .21)
    if not g.v.near:
        return
    for j in range(1, max(2, p.n - 4)):
        x = p.xs[j]
        g.unit("air_cooler", x, -b, h + 12)
        for s in (-1, 1):
            g.beam("BUNDLE SUPPORT", "yellow", (x, -b + s * 2, h + 12), (x, -b + s * (p.edge - b - .28), h + 6), .4)
            if p.n > 4:
                g.unit("separator", x, b + s * 2.7, h, span=7, radius=.95)
            for i in range(2):
                a, y = x + (i * 2 - 1) * 3, -b + s * 2
                g.unit("oil_pump", a, y, h)
                g.run("COOLANT PIPE", [(a + .84, y, h + 1.65), (a + .84, y, h + 12.2)], .14)
                g.run("COOLANT RETURN PIPE", [(a + 1.62, y, h + .84), (a + 2.1, y, h + .84),
                                               (a + 2.1, y, h + 10), (a + 1.32, y, h + 10),
                                               (a + 1.32, y, h + 12.2)], .14)
        # A compact bank shares this bay with the water drum. Leave room beyond its dished head.
        u = x + (6.9 if p.n == 4 else 5.3)
        g.post("DEOXYGENATOR", "silver", u, b, h, h + 18, 1.45, 28)
        g.post("SEA LIFT", "steel", x - 6, p.cell + 1.6, -p.depth + .5, h + 1.25, .6)
        g.post("LIFT HEAD", "steel_blue", x - 6, p.cell + 1.6, h + 1.25, h + 2.45, .56)
        g.run("SEAWATER PIPE", [(x - 6, p.cell + 1.6, h + 2.4), (x - 6, p.cell + 1.6, h + 6.8),
                                (x - 6, b, h + 6.8), (u - .9, b, h + 6.8)], .18)
        if j > 1:
            g.run("TREATED WATER PIPE", [(u, b, h + 17.96), (u, b, h + 19),
                                          (p.xs[1] + 5.3, b, h + 19), (p.xs[1] + 5.3, b, h + 17.96)], .175)
        for z in (h + 8, h + 16):
            g.post("SERVICE RING", "yellow", u, b, z, z + .2, 1.98)
            g.ring("HANDRAIL", "rail", u, b, z + 1.25, 1.88, .04)
            for k in (-1, 1):
                g.post("SUPPORT", "rail", u, b + k * 1.88, z, z + 1.25, .055)
    if p.n > 4:
        x = p.xs[-3]
        g.post("CONTACTOR", "silver", x, -b, h, h + 22, 1.3, 32)
        g.post("SKIRT", "steel", x, -b, h, h + 3, 1.55)
        g.post("REBOILER", "white", x + 4, -b, h, h + 6, .74)
        for z in range(4, 22, 4):
            g.post("LANDING", "yellow", x, -b, h + z, h + z + .26, 1.87)
            g.unit("hoop", x + 1.78, -b, h + z - 3)
        g.run("LEAN PIPE", [(x + 4, -b, h + 6), (x + 4, -b, h + 19), (x + 1.2, -b, h + 19)], .14)
        g.run("RICH PIPE", [(x + 1.2, -b, h + 2), (x + 3.5, -b, h + 2)], .14)
        g.unit("separator", x, b + 4.1, h, span=6, radius=.8)
        x = p.xs[-2]
        g.unit("separator", x, b + 4.1, h, span=6, radius=1.05)
        for s in (-1, 1):
            y = -b + s * 2.86
            g.unit("air_cooler", x, y, h + 12)
            g.box("COMPRESSOR BED", "steel", (x, y, h + .38), (13.5, 4.9, .76))
            g.rod("COMPRESSOR", "steel_blue", (x - 5, y, h + 2.1), (x + 2, y, h + 2.1), 1.34, 24)
            g.post("SCRUBBER", "silver", x + 4, y, h + .76, h + 8, 1.1)
            g.run("SUCTION PIPE", [(x + 4, y, h + 7), (x + 2.5, y, h + 7), (x + 2.5, y, h + 2.1), (x + 2, y, h + 2.1)], .24)
            g.beam("BUNDLE SUPPORT", "yellow", (x, -b, h + 12), (x, -b + s * (p.edge - b - .3), h + 6), .4)
        x = p.xs[-1]
        for k in range(3):
            g.box("CHEMICAL TOTE", "white", (x + (k - 1) * 2.4, b + 3.85, h + 1.1), (2, 2, 2.2), .09)
        for i in (-1, 1):
            g.rod("INLET HEADER", "silver", (x - 6, b + i * 1.6, h + 2), (x + 6, b + i * 1.6, h + 2), .32)
        for u in np.linspace(x - 5, x + 5, 6):
            g.rod("BRANCH PIPE", "white", (u, b - 1.6, h + 2), (u, b + 1.6, h + 2), .18)
            g.unit("line_valve", u, b, h + 2, math.pi / 2)
            g.post("SUPPORT", "steel", u, b + 1.6, h, h + 1.8, .14)
        g.run("TEST PIPE", [(x - 6, b + 1.6, h + 2), (x - 8, b + 1.6, h + 2), (x - 8, b + 4.1, h + 2),
                             (p.xs[-2] + 3, b + 4.1, h + 2)], .18)
    if p.n > 4:
        for name, (x, s, r) in vessels(p).items():
            # A recirculating pair. Take suction from the low side and return above liquid level.
            y = s * (b - 3.93)
            for i in (-1, 1):
                u = x + i * 2.3
                g.unit("oil_pump", u, y, h)
                g.run("DRAW PIPE", [(u + 1.62, y, h + .84), (u + 2, y, h + .84),
                                    (u + 2, s * (b - .35), h + .84), (u + 2, s * (b - .35), h + 1.35)], .13)
                g.run("RETURN PIPE", [(u + .84, y, h + 1.65), (u + .84, y, h + r + 1.35),
                                      (u + .84, s * (b - r + .13), h + r + 1.35)], .14)
    for x in p.xs:
        for s in (-1, 1):
            y = s * p.cell / 2
            g.post("COAMING", "steel", x + 2, y, 0, .38, .44)
            g.post("COVER", "rusty", x + 2, y, .38, .45, .5)


def routes(p):
    """Named terminals, lane, radius and centreline. Each crossover rises clear of the lower tier."""
    h, b, end = p.rise, p.bank, p.last
    d = vessels(p)
    def port(name, dx=0):
        x, s, r = d[name]
        return x + dx, s * b, h + .94 + 1.94 * r
    def cross(a, b, lane, tier):
        x, y, _ = a
        u, v, _ = b
        z = h + tier
        return [a, (x, y, z), (x, lane, z), (u, lane, z), (u, v, z), b]

    a, b1 = port("inlet", 3), port("second", 3)
    if p.n > 4:
        x = p.xs[-1]
        yield "Feed", .25, [(end, 0, h + 11), (x + 6, 0, h + 11), (x + 6, b - 1.6, h + 11), (x + 6, b - 1.6, h + 2)]
        yield "High pressure", .23, [(x - 6, b - 1.6, h + 2), (x - 7, b - 1.6, h + 2),
                                     (x - 7, b - 1.6, h + 7), (a[0], b - 1.6, h + 7), (a[0], b, h + 7), a]
    else:
        yield "Feed", .25, [(end, 0, h + 11), (a[0], 0, h + 11), (a[0], b, h + 11), a]
    yield "Letdown", .2, cross(port("inlet", -3), b1, 1.8, 7.8)
    yield "Crude", .2, cross(port("second", -2), port("final", 3), .92, 8.7)
    yield "Produced water", .18, cross(port("final", -3), port("water", -2), -.85, 9.7)
    yield "Relief", .31, cross(port("inlet"), port("knockout", -2.6), -1.6, 12.9)
    if p.n > 4:
        # Wet gas from the inlet vessel to both suction scrubbers. Take the cooled gas to the dryer.
        x, u = p.xs[-2], p.xs[-3]
        yield "Wet gas", .19, [port("inlet", -1.5), (x - 1.5, b, h + 11.8), (x - 1.5, -b, h + 11.8),
                                (x + 4, -b, h + 11.8), (x + 4, -b, h + 9.2)]
        for s in (-1, 1):
            y = -b + s * 2.86
            yield f"Scrubber {s}", .16, [(x + 4, -b, h + 9.2), (x + 4, y, h + 9.2), (x + 4, y, h + 7.95)]
            yield f"Hot gas {s}", .16, [(x - 5, y, h + 2.1), (x - 6, y, h + 2.1),
                                        (x - 6, y, h + 12.5), (x - 4, y, h + 12.5)]
            yield f"Cooled gas {s}", .16, [(x - 3, y, h + 12.1), (x - 3, y, h + 10.8),
                                           (u, y, h + 10.8), (u, y, h + 6), (u, -b + s * 1.22, h + 6)]
    drying = (p.xs[-3], -b, h + 21.9) if p.n > 4 else port("final", -1.5)
    yield "Dry gas", .17, [(end, -1.65, h + 11), (end - 1.5, -1.65, h + 11), (end - 1.5, -1.65, h + 15),
                           (drying[0], -1.65, h + 15), (drying[0], -b, h + 15), drying]
    x = p.xs[1] + (6.9 if p.n == 4 else 5.3)
    yield "Injection", .21, [(end, 1.65, h + 11), (end - 2, 1.65, h + 11), (end - 2, 1.65, h + 14),
                             (x, 1.65, h + 14), (x, b, h + 14), (x, b, h + 17.96)]
    x = d["final"][0]
    yield "To storage", .18, [port("final", 1.5), (x + 1.5, -b, h + 7), (x + 1.5, -1.25, h + 7),
                              (x + 1.5, -1.25, h + 1.2), p.oil_inlet]
    a = port("knockout", 2.6)
    y = -p.radius - 6
    yield "To flare", .45, [a, (a[0], -b, 14), (a[0], y, 14.5), (p.forecastle - 6, y, 16.7),
                            (p.forecastle - 6, 0, 16.9), (p.forecastle, 0, 17)]


def _walk_rails(g, p):
    """The hull guards clear deck. Here the plant guards its own edge, leaving the chain shelves and balcony open."""
    f = One(lines(p, min(p.draft, .8 * p.depth)))
    for s in (-1, 1):
        a = p.first - 5
        end = p.forecastle - .12
        gaps = []
        if p.spread:
            gaps = [(p.first + 2, p.first + 18), (p.last - 18, p.last - 2)]
            if s > 0:
                gaps.append((p.middle - 27, p.middle + 27))
        for lo, hi in sorted(gaps) + [(end, end)]:
            if lo > a + 1:
                xs = np.linspace(a, lo, math.ceil((lo - a) / 7) + 1)
                g.many += K.guard([(x, s * (f.edge(x) - .22), 0) for x in xs])
            a = max(a, hi)


def _plant(g, p):
    if g.v.near:
        _walk_rails(g, p)
    for i, x in enumerate(p.xs):
        for s in (-1, 1):
            _frame(g, p, x, s, 12 if i == 1 or i == p.n - 2 else 6 if i in (0, p.n - 1) else 18)
    _rack(g, p)
    _machines(g, p)
    if p.spread:
        balcony(g, p)
    else:
        turret(g, p)
    for s in (-1, 1):
        crane(g, p, s, s == 1 and g.v.lift == "work")
    for label, r, points in routes(p):
        if not g.v.near and label != "To flare":
            continue
        g.run(label.upper() + " PIPE", points, r, "white" if r < .2 else "silver")
        if g.v.near and r <= .25:
            for a, b in zip(points, points[1:]):
                if abs(a[0] - b[0]) > 5 and a[1:] == b[1:]:
                    g.unit("line_valve", (a[0] + b[0]) / 2, *a[1:])
                    break
    if g.v.near:
        for x in np.linspace(p.last, p.forecastle - 7, 8):
            y = -p.radius - 6
            z = 14.5 + 2.2 * (x - p.xs[-1] - 2.6) / (p.forecastle - 6 - p.xs[-1] - 2.6)
            g.post("RELIEF SUPPORT", "yellow", x, y, 0, z - .45, .25)
            g.box("RELIEF SHOE", "steel", (x, y, z - .5), (1, 1.1, .2))


def _rooms(p):
    b = p.beam / 2
    yield (p.first - 5, p.forecastle, -b - 2, b + 2, 0, 42)
    if p.working:
        x = p.first + .31 * (p.last - p.first)
        yield (x - 3, x + 3, b, b + 24, 23, 56)
    for x in p.xs[1:max(2, p.n - 4)]:
        yield (x - 6.7, x - 5.3, p.cell + .9, p.cell + 2.3, -p.depth, 0)
    if p.spread:
        for s in (-1, 1):
            for end in (-1, 1):
                x = p.first + 10 if end < 0 else p.last - 10
                yield (x - 8, x + 8, s * (b + 2) - 3.6, s * (b + 2) + 3.6, -4.5, 6)
        yield (p.middle - 27, p.last + 6, b - 1.4, b + 5, -p.depth, 6)
    else:
        yield (p.turret - p.radius - .25, p.turret + p.radius + .25, -p.radius - .25, p.radius + .25, -p.depth - 5, 0)


def _far(p):
    return [block("silver", (p.middle, 0, 10), (p.last - p.first, 2 * p.edge, 14)),
            block("yellow", (p.turret if not p.spread else p.xs[-3], 0, 17), (13, 14, 34)),
            block("worn", (p.xs[0], -p.bank, 19), (4, 6, 24))]


def _centre(p):
    # The symmetric banks balance at mid-plant. The turret and its gantry stand farther forward.
    return p.middle if p.spread else p.middle + (p.turret - p.middle) * 2900 / outfit(p)


MODULE = station("process", "Production plant and cranes", _plant, _centre, _rooms, outfit,
                 lambda p: p.rise + 6, (184000, 36400, 4650), _far,
                 fields=(Field("lift", "Port crane", (Option("park", "On its rest"), Option("work", "Lifted over the side")), True, "On deck"),))
