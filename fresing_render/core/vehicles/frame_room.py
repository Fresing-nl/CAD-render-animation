"""Full truck installation. All stations in metres, relative to the rail tops.

Boxes are service envelopes (including access to the fixing), not meshes.
The channel behind each web is reserved for fixed lines. A bracket or a tie
uses the top of the channel. The bundle passes underneath on the lower lip.
"""

import itertools
from math import ceil

from .chassis.rails import members
from .drivelines.shafts import spans

LOW, HIGH = -0.243, -0.076


def path(boxes, side, rear, front):
    """Merge overlapping exclusions, leaving room for two 30 mm bends
    before lifting the loom back up. Keep straight lands at both ends.
    """
    # The feet of the engine, motor tray and transmission stand on
    # the bottom flange ahead of the first tie. Cross above them.
    cuts = []
    for _, lo, hi in boxes:
        if lo[1] > side * 0.38 + 0.03 or hi[1] < side * 0.38 - 0.03 or lo[2] > HIGH + 0.02 or hi[2] < HIGH - 0.02:
            continue
        a, b = max(rear, lo[0] - 0.055), min(-1.465, hi[0] + 0.055)
        if b > a:
            cuts.append((a, b))
    spans = []
    for a, b in sorted(cuts):
        if spans and a - spans[-1][1] < 0.43:
            spans[-1] = spans[-1][0], max(b, spans[-1][1])
        else:
            spans.append((a, b))
    # Start and finish at the two low connector blocks.
    route = [(rear, LOW)]
    x = rear
    for a, b in [*spans, (-1.47, -1.47)]:
        if a - x > 0.48 and x < -1.48:
            route.extend(((x + 0.055, LOW), (x + 0.18, HIGH), (a - 0.18, HIGH), (a - 0.055, LOW)))
        x = b
    return tuple(route + [(-1.47, LOW), (-1.285, HIGH), (front, HIGH)])


def at(run, x):
    for (a, h), (b, k) in itertools.pairwise(run):
        if a <= x <= b:
            return h + (k - h) * (x - a) / (b - a)
    return LOW


def clips(run):
    """Separate supports on each long straight, never on a bend."""
    for (a, h), (b, k) in itertools.pairwise(run):
        if k == h and b - a > 0.10:
            count = ceil((b - a) / 0.45)
            for i in range(count):
                yield a + (i + 0.5) * (b - a) / count, h


def installation(lay, pieces):
    boxes, taps, axles = [], [], []

    def add(name, a, b, y0, y1, low, high):
        boxes.append((name, (min(a, b), y0, low), (max(a, b), y1, high)))

    def bracket(name, x, side, half):
        a, b = sorted((side * 0.35, side * 0.43))
        add(name, x - half, x + half, a, b, -0.217, 0.0)

    rail = next(p.v for p in pieces if p.kind == "rails")
    for x, kind in members(rail):
        add(kind, x - 0.10, x + 0.10, -0.417, 0.417, -0.230, -0.025)
    for p in pieces:
        x = p.at[0]
        if p.kind == "body":
            n = p.v._got.get("length") or lay.bed
            a, b = (x - 0.52, x + 0.52) if lay.tractor else (x - n, x)
            add(p.module.id, a, b, -1.25, 1.25, 0.0, lay.size().height - lay.frame_z)
        elif p.kind == "axle":
            axles.append((x, p.v.steered, p.v.springs, p.v.final))
            add(p.prefix[:-1], x - 0.29, x + 0.29, -1.25, 1.25, -lay.frame_z, -0.28)
            for side in (-1, 1):
                bracket("modulator", x - 0.125, side, 0.06)
                bracket("sensor", x + 0.135, side, 0.055)
        elif p.kind == "shafts":
            for name, a, b, held, r, *_ in spans(p.v):
                add(name, a[0], b[0], min(a[1], b[1]) - r, max(a[1], b[1]) + r, min(a[2], b[2]) - r, max(a[2], b[2]) + r)
                if held:
                    add("bearing", b[0] + 0.105, b[0] + 0.17, -0.417, 0.417, -0.19, -0.153)
        elif p.kind == "crane":
            end = x - lay.crane.room(p.v)
            add(p.module.id, end, x, -1.25, 1.25, 0.0, lay.crane.high(p.v))
            for a, b in [(0.0, end - x), *lay.crane.hangs(p.v)]:
                for s in (-1, 1):
                    y0, y1 = sorted((s * 0.43, s * 1.25))
                    add("leg", x + b, x + a, y0, y1, -0.76, 0.25)
                    bracket("leg foot", x + (a + b) / 2, s, abs(a - b) / 2)
    for p in lay.puts:
        x, s, n, name = p.at[0], p.side, p.length, p.thing.id
        if p.field in ("left", "right"):
            a, b = sorted((s * 0.425, s * 1.25))
            add(name, x - n, x, a, b, -0.74, 0.0)
            for station in (x - 0.085, x - n + 0.085):
                bracket(name + " foot", station, s, 0.045)
            taps.append((name, x, s, n))
        elif p.field == "rear":
            add(name, x, x + (0.74 if name == "tail_lift" else 0.04), -1.22, 1.22, -0.65, -0.04)
            taps.append((name, x, 0, 0.0))
        elif p.field == "behind":
            add(name, x - n, x, -1.2, 1.2, 0.0, 1.5)
            taps.append((name, x, 0, n))
    drive, motor = lay.drive, lay.drive.engine
    add(motor.id, drive.joint(), drive.joint() + motor.long, -motor.half, motor.half, -motor.deep, motor.top)
    add(drive.gearbox.id, drive.flange()[0], drive.joint(), -0.29, 0.29, -0.48, 0.10)
    if not lay.tractor:
        for a, b in lay.body.beside(dict(lay.own("body", lay.body), length=lay.bed)):
            add("body fitting", lay.body_front - b, lay.body_front - a, -1.25, 1.25, -0.21, 0.0)
    from .truck_drive import leaned, ports

    def port(at):
        _, x, y, z = leaned((("end", *at),))[0] if not motor.unit else ("end", *at)
        return round(x + drive.joint(), 4), y, round(z + drive.height(motor), 4)

    outlet = next((port(p[1:]) for p in ports(motor) if p[0] == "exhaust"), None)
    if motor.unit:
        feed = port((0.80, 0.13, 0.225) if motor.sort == "fuel_cell" else (0.214, -0.283, 0.344))
    elif motor.id == "v8_16":
        feed = port((0.030, 0.296, 0.010))
    else:
        from .drivelines.inline import KINDS, wall

        feed = port((0.04, wall(KINDS[motor.id], 0.1) + 0.135, 0.12))
    # Register directed ports already built into side equipment. The
    # through fitting can move along the inner face to miss a tie.
    from .lines import side_pack

    ports_out = []
    for p in pieces:
        if p.kind != "thing" or p.module.id not in {"tank", "battery", "adblue", "traction"}:
            continue
        sub = side_pack(p.v, p.module.id)
        for key, line in sub.lines.items():
            x, y, z = sub.ports[line.end].at
            ports_out.append((p.module.id, key, line.kind, p.at[0] + x, p.turn[1], z, y))
    return {
        "boxes": boxes,
        "outlets": ports_out,
        "compressor": feed,
        "outlet": outlet if not drive.run() else None,
        "taps": taps,
        "axles": axles,
        "hand": lay.room.hand,
        "pump": bool(drive.pump),
        "engine": motor.id,
        "joint": drive.joint(),
        "height": drive.height(motor),
        "runs": tuple(path(boxes, s, -rail.length + 0.16, 0.28) for s in (1, -1)),
    }


def reservoirs(v):
    """Two air bottles together. Leave the second steering beam, pusher
    and shaft bearing free. A short frame takes shorter bottles.
    """
    info = v._got.get("installation")
    if info is None:
        return min(-1.75, v.axles_x[0] + 1.62), 0.72, 0.178
    stations = [(-1.93 if info["pump"] else -1.60, -v.length + 0.32)]
    for name, lo, hi in info["boxes"]:
        if not (name.startswith("axle") or name in ("bearing", "tail_lift")):
            continue
        margin = 0.18 if name == "bearing" else 0.28
        stations = [
            (a, b) for u, w in stations for a, b in ((u, max(w, hi[0] + margin)), (min(u, lo[0] - margin), w)) if a > b
        ]
    if stations:
        a, b = max(stations, key=lambda pair: min(0.97, pair[0] - pair[1]))
        if a - b >= 0.48:
            return a - 0.02, min(0.72, a - b - 0.20), 0.224
    # Short tractors have lift bellows in the bay ahead of the pusher.
    # Nest the short pair inboard of the bags behind the last drive.
    return info["axles"][-1][0] - 0.30, 0.29, 0.130
