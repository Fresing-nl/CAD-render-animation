"""Interior fittings. Full reuses the adjustable cab modules in their driving positions."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np

from . import kit, parts, modular
from .cab_inside import instruments, pedals, plain_seat, plain_wheel, screen, seats


def cabin(v):
    truck, hand = v.pickup, v.hand
    h = 0.497 if truck else 0.273
    rise = 0.289 if truck else 0
    rear = -2.556 if truck else -2.414
    wheel = (-1.038, hand * 0.402, 0.864 + rise)
    m = kit.Model([])
    out = m.parts

    def box(name, mat, at, size, r=0.01):
        out.append(kit.rbox(name, mat, size, at, r, 2))

    # From the toe board to the rear seat crossmember.
    box("FLOOR", "interior", ((rear - 0.435) / 2, 0, h - 0.021), (-rear - 0.435, 1.637, 0.042))
    box("BULKHEAD", "dark", (-0.439, 0, h + 0.278), (0.053, 1.582, 0.564))
    box("FASCIA", "interior", (-0.628, 0, 0.732 + rise), (0.365, 1.574, 0.268), 0.069)
    box("DASH TOP", "black", (-0.65, 0, 0.852 + rise), (0.385, 1.569, 0.077), 0.033)
    box("BRIGHT STRIP", "rim", (-0.814, 0, 0.763 + rise), (0.009, 1.436, 0.012), 0.004)
    box("CONSOLE", "black", (-1.186, 0, h + 0.167), (0.784, 0.215, 0.334), 0.043)
    box("ARMREST", "seat", (-1.413, 0, h + 0.37), (0.337, 0.212, 0.077), 0.034)
    box("GEAR SELECTOR", "grey", (-1.045, 0, h + 0.387), (0.088, 0.063, 0.12), 0.026)
    for sign in (-1, 1):
        box("SILL", "chassis", (-1.47, sign * 0.755, h - 0.038), (1.99, 0.08, 0.063), 0.021)
        box("MAT", "dark", (-0.849, sign * 0.40, h + 0.006), (0.72, 0.486, 0.012), 0.005)
        box("VENT BEZEL", "black", (-0.812, sign * 0.66, 0.797 + rise), (0.023, 0.126, 0.055))
        if v.close:
            for dz in (-0.014, 0, 0.014):
                box("VENT SLAT", "grey", (-0.825, sign * 0.66, 0.797 + rise + dz), (0.008, 0.11, 0.004), 0.001)
    if not truck:
        box("LOAD DECK", "interior", (-3.157, 0, 0.587), (1.424, 0.818, 0.076))
        for sign in (-1, 1):
            box("WHEEL BOX", "interior", (-2.885, sign * 0.392, 0.639), (0.957, 0.054, 0.275), 0.011)
            box("DECK RETURN", "interior", (-3.548, sign * 0.553, 0.635), (0.433, 0.383, 0.254), 0.017)
            box("BOOT TRIM", "seat", (-3.116, sign * 0.573, 0.812), (1.312, 0.425, 0.142), 0.049)
        box("REAR CROSS MEMBER", "black", (-3.796, 0, 0.561), (0.124, 1.314, 0.087))
    else:
        box("BACK WALL", "interior", (-2.586, 0, 0.885), (0.063, 1.62, 0.766))

    def fit(model, at, steering=False):
        for p in model.parts:
            node = "steer" if steering and p.node not in ("body",) else "body"
            # A higher bow clears the low carriage. The pedal spring has
            # tangential tails to avoid a fold at the start of the first turn.
            if p.name in ("TRACK RELEASE", "RELEASE GRIP"):
                p = p.moved(t=(0, 0, 0.025))
            if p.name.endswith("RETURN SPRING"):
                y = 0.037 if p.name.startswith("BRAKE") else -0.047
                coil = [
                    (0.074 + 0.008 * np.cos(t), y + 0.003 + 0.007 * t / (6 * np.pi), 0.032 + 0.008 * np.sin(t))
                    for t in np.linspace(0, 6 * np.pi, 73)
                ]
                p = kit.tube(
                    p.name, p.mat, [(0.082, y + 0.003, 0.007), *coil, (0.082, y + 0.01, 0.048)], 0.00075, 6
                )
            out.append(p.moved(t=at, node=node))
        m.lamps.extend(replace(l, at=tuple(np.add(l.at, at))) for l in model.lamps)

    if v.full:
        # The narrow runner assembly fits between sill and tunnel. The three
        # centre pads of a crew bench stand on a shorter two-foot bridge.
        for passenger in (False, True):
            key = "comfort_seat" + ("_passenger" if passenger else "") + "_narrow"
            mod = next(x for x in seats.MODULES if x.id == key)
            values = modular.Values(
                mod,
                dict(
                    hand=hand,
                    hip_high=0.372 if truck else 0.333,
                    back=0.407,
                    low_back=0.39,
                    foot=0.206,
                    armrest="no",
                    web="web",
                    cover="sand",
                ),
                "full",
            )
            fit(mod.make(values), (-1.429, hand * (-0.402 if passenger else 0.402), h))
        bench = next(x for x in seats.MODULES if x.id == "plain_seat_crew")
        values = modular.Values(bench, dict(hip_high=0.352, tunnel_half=0.123, web="web", cover="graphite"), "full")
        for p in bench.make(values).parts:
            if p.name.startswith("PLACE "):
                idx = int(p.name.split()[1])
                if idx < 4:
                    out.append(p.moved(t=(rear, 0.237, h), node="body"))
            else:
                q = p.moved(t=(rear, 0, h))
                if np.ptp(q.V[:, 1]) > 1.5:
                    q.V[:, 1] -= np.sign(q.V[:, 1]) * 0.237
                out.append(q)
        controls = SimpleNamespace(
            lean=-18, hand=hand, dash=(0.233, 0.024, 0), wide=0.228, power="on", finish="grey", accent="grey"
        )
        steer = plain_wheel.make(controls, "comfort")
        fit(steer, wheel, True)
        m.steer = wheel, steer.steer[1]
        fit(screen.make(controls, "comfort"), (-0.812, 0, 0.881 + rise))
        fit(instruments.make(controls, "comfort"), (-0.818, wheel[1], 0.916 + rise))
        fit(pedals.make(controls, "comfort"), (-0.681, wheel[1], h + 0.012))
    else:
        for x, ys in ((-1.339, (-0.402, 0.402)), (rear + 0.26, (-0.474, 0, 0.474))):
            for y in ys:
                for size, base, lean in [
                    ((0.482, 0.437, 0.149), (x + 0.034, y, h + 0.217), -0.1),
                    ((0.135, 0.423, 0.614), (x - 0.162, y, h + 0.541), -0.18),
                    ((0.117, 0.232, 0.157), (x - 0.213, y, h + 0.913), -0.13),
                ]:
                    out.append(plain_seat.pad("SEAT", size, base, lean, level=int(v.close)))
        fit(kit.Model(parts.steering(0.185, v.close)), wheel, True)
        m.steer = wheel, (-1.0, 0.0, 0.0)
        box("MEDIA SCREEN", "gloss", (-0.831, 0, 0.877 + rise), (0.038, 0.286, 0.147))
    m.made = v.full
    return m
