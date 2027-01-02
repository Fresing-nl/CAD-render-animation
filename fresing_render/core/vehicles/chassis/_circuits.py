"""Frame-mounted services at Full. Keep the two moving tails on each
wheel end in axle_services. Everything here ends at a fixed socket.
"""

import itertools

from .. import frame_room as room
from .. import lines
from ..kit import tube
from . import _steel as S
from ._steel import rbox


def dryer_y(offset):
    # The valve moves in with the bottle, clear of the stabiliser link.
    return offset + 0.098


def feed_side(info):
    return -1 if info["compressor"][1] < 0 else 1


def station(info, x):
    # Stay off the webs of ties and their bolted end plates.
    for step in range(32):
        for u in (x + step * 0.01, x - step * 0.01):
            if all(
                not (lo[0] - 0.026 < u < hi[0] + 0.026)
                for name, lo, hi in info["boxes"]
                if name in ("deep", "open", "tube", "bearing")
            ):
                return u
    raise ValueError("No free web for a service fitting.")


def network(v):
    info, net = v.installation, lines.Network()
    rear = -v.length + 0.16
    for s, side, run in zip((1, -1), ("left", "right"), info["runs"]):

        def tap(x, y, s=s, run=run):
            return x, s * y, room.at(run, x)

        packs = [(name, key, kind, x, z, socket) for name, key, kind, x, sign, z, socket in info["outlets"] if sign == s]
        for name, x, sign, n in info["taps"]:
            if sign == s and name == "gas":
                packs.append(("gas", "regulator", "gas", x - 0.145, -0.143, 0.437))
        lanes = {}
        for _, key, kind, _, _, _ in packs:
            if kind == "24 V":
                continue
            group = (kind, key.split()[-1] in ("off", "hot", "purge"))
            lanes.setdefault(group, 0.309 - 0.021 * len(lanes))
        # Only take the supply and return to the last installed sender.
        # The forward connectors sit just behind the engine's timing case.
        for (kind, back), y in lanes.items():
            first = min(station(info, x) for _, _, m, x, _, _ in packs if m == kind) - 0.045
            first = max(rear, min(first, -1.56))
            for (a, h), (b, k) in itertools.pairwise(run):
                if a < first <= b and (h != k or b - first < 0.05):
                    first = max(rear, a - 0.05)
                    break
            route = [(first, s * y, room.at(run, first))]
            route.extend((x, s * y, z) for x, z in run if x > first + 0.001 and x < -0.74)
            route.append((-0.74, s * y, room.HIGH))
            label = side + " " + kind + (" return" if back else " supply")
            net.connect(
                label,
                kind,
                0.016,
                0.025,
                "end plug",
                "engine distribution",
                route,
                "POWER FEED",
                {"high voltage": "orange_plate", "gas": "steel"}.get(kind, "black"),
            )
        for k, (name, key, kind, x, z, socket) in enumerate(packs):
            u = station(info, x)
            y = lanes.get((kind, key.split()[-1] in ("off", "hot", "purge")), 0.378)
            # Union on the inner end of the sender fitting. A short
            # offset along the web clears a neighbouring crossmember.
            label = f"{side} pack {k} {key}"
            net.connect(
                label,
                kind,
                0.011,
                0.012,
                side + " " + kind,
                name + " union",
                [tap(u, y), (u, s * 0.406, z)],
                "PACK BRANCH",
                "orange_plate" if kind == "high voltage" else "black",
            )
            if abs(u - x) > 0.001:
                net.connect(
                    label + " offset",
                    kind,
                    0.011,
                    0.012,
                    name + " union",
                    name + " sender fitting",
                    [(u, s * socket, z), (x, s * socket, z)],
                    "PACK OFFSET",
                )
        for circuit, kind, y, d, material in (
            ("supply", "brake air", 0.357, 0.014, "rubber"),
            ("loom", "24 V", 0.378, 0.016, "black"),
            ("charge", "brake air", 0.397, 0.012, "steel"),
        ):
            net.connect(
                side + " " + circuit,
                kind,
                d,
                0.030,
                "rear manifold",
                "front valve block",
                [(x, s * y, z) for x, z in run],
                "FRAME LOOM" if kind == "24 V" else "AIR MAIN",
                material,
            )
        for i, (x, steer, spring, final) in enumerate(info["axles"], 1):
            for dx, name, kind, y, diameter, end in (
                (-0.125, "branch", "brake air", 0.357, 0.012, "brake valve"),
                (0.135, "pickup", "sensor", 0.378, 0.008, "ABS socket"),
            ):
                # The last 8 mm is the through-web union, part of the valve.
                u = x + dx
                net.connect(
                    f"axle{i}.{side} {name}",
                    kind,
                    diameter,
                    0.012,
                    side + " " + ("supply" if dx < 0 else "loom"),
                    end,
                    [tap(u, y), (u, s * 0.406, -0.126 if i == 1 else -0.20)],
                    "RELAY FEED" if dx < 0 else "PICKUP LEAD",
                )
            if steer and i > 1 and spring != "independent":
                net.connect(
                    f"axle{i}.{side} servo",
                    "24 V",
                    0.010,
                    0.015,
                    side + " loom",
                    "steering control",
                    [tap(x, 0.378), (x, s * 0.406, -0.156)],
                    "SERVO LEAD",
                )
        prefix = side + " "
        for j, (name, x, sign, n) in enumerate(info["taps"]):
            if sign and s != sign:
                continue
            lead = f"{prefix}{name} {j}"
            if name in ("lamps", "lamps_round"):
                net.connect(
                    lead,
                    "24 V",
                    0.014,
                    0.022,
                    "rear manifold",
                    "rear harness",
                    [
                        (rear, s * 0.378, room.LOW),
                        (x + 0.065, s * 0.38, -0.20),
                        (x + 0.065, s * 0.38, -0.12),
                        (x + 0.065, s * 0.406, -0.12),
                    ],
                    "TAIL LOOM",
                )
            if name == "tail_lift" and s == 1:
                u = x + 0.90
                net.connect(
                    lead,
                    "24 V",
                    0.018,
                    0.020,
                    "left loom",
                    "tail lift isolator",
                    [tap(u, 0.378), (u, 0.406, -0.175)],
                    "LIFT FEED",
                )
                net.connect(
                    lead + " motor",
                    "24 V",
                    0.018,
                    0.022,
                    "tail lift isolator",
                    "lift pump",
                    [(u, 0.449, -0.175), (u, 0.50, -0.175), (u, 0.54, -0.26)],
                    "LIFT FEED",
                )
            if name.startswith("drawbar"):
                z = -0.12 if name == "drawbar_low" else -0.135
                for k, y in enumerate((0.24, 0.34)):
                    kind = "24 V" if s == 1 else "brake air"
                    net.connect(
                        lead + str(k),
                        kind,
                        0.012,
                        0.018,
                        "rear manifold",
                        "trailer outlet",
                        [(rear, s * (0.36 + 0.031 * k), room.LOW), (x + 0.10, s * y, z), (x + 0.014, s * y, z)],
                        "TRAILER FEED",
                    )
            if name == "gas":
                net.connect(
                    lead,
                    "gas",
                    0.012,
                    0.020,
                    "gas valve box",
                    "pressure regulator",
                    [
                        (x + 0.010, s * 0.84, -0.3425),
                        (x + 0.027, s * 0.76, -0.3425),
                        (x + 0.027, s * 0.51, -0.3425),
                        (x - 0.035, s * 0.45, -0.18),
                    ],
                    "GAS SUPPLY",
                    "steel",
                )
            if name == "air_tanks":
                u = station(info, x - min(0.18, n * 0.45))
                medium = "brake air"
                net.connect(
                    lead + " junction",
                    medium,
                    0.014,
                    0.012,
                    "channel manifold",
                    name + " connection",
                    [tap(u, 0.357), (u, s * 0.406, -0.145)],
                    "PACK BRANCH",
                )
        if v.panel_x is not None:
            # Follow the upright on the back of the coupling panel.
            y = 0.24 if s == 1 else -0.32
            x = v.panel_x
            for k, dest in enumerate((0.01, 0.17) if s == 1 else (-0.30, -0.15)):
                u = x + 0.067 + 0.026 * k
                kind = "24 V" if s == 1 else "brake air"
                net.connect(
                    prefix + "trailer " + str(k),
                    kind,
                    0.013,
                    0.021,
                    "channel manifold",
                    "trailer panel",
                    [
                        tap(u, 0.378 if s == 1 else 0.357),
                        (u, y, -0.024),
                        (u, y, 0.61),
                        (u, dest, 0.72),
                        (x - 0.014, dest, 0.72),
                    ],
                    "TRAILER FEED",
                )
        a, length, y = room.reservoirs(v)
        end = a - length
        valve = dryer_y(y)
        net.connect(
            prefix + "air tank",
            "brake air",
            0.015,
            0.027,
            "reservoir",
            "protection valve",
            [
                (end, s * y, -0.385),
                (end - 0.10, s * y, -0.385),
                (end - 0.10, s * y, -0.30),
                (end - 0.10, s * (valve - 0.059), -0.30),
            ],
            "AIR PIPE",
        )
        for key, lane, dx in (("protected", 0.357, -0.12), ("fill", 0.397, -0.08)):
            net.connect(
                prefix + key,
                "brake air",
                0.012,
                0.013,
                "protection valve",
                prefix + key + " manifold",
                [(end + dx, s * (valve - 0.037), -0.274), (end + dx, s * (valve - 0.037), -0.243), tap(end + dx, lane)],
                "VALVE FEED",
            )
    # Both cooling legs feed from the tee ahead of the bottles.
    # Bridge the shaft above the slip joint in the gap between ties.
    bridge = station(info, end - 0.20)
    net.connect(
        "charging bridge",
        "brake air",
        0.012,
        0.020,
        "left charge",
        "right charge",
        [
            (bridge, 0.397, room.at(info["runs"][0], bridge)),
            (bridge, 0.397, -0.037),
            (bridge, -0.397, -0.037),
            (bridge, -0.397, room.at(info["runs"][1], bridge)),
        ],
        "CHARGE BRIDGE",
    )
    s = feed_side(info)
    a = info["compressor"]
    x = a[0] + (0.136 if s < 0 else -0.135)
    net.connect(
        "compressor discharge",
        "brake air",
        0.016,
        0.020,
        "compressor",
        "cooling run",
        [a, (x, s * 0.309, a[2]), (x, s * 0.309, room.HIGH), (x, s * 0.397, room.HIGH)]
        if a[2] > 0.01
        else [a, (x, s * 0.332, a[2]), (x, s * 0.397, room.HIGH)],
        "COMPRESSOR DELIVERY",
        "stainless",
    )
    if info["outlet"]:
        x, y, z = info["outlet"]
        net.connect(
            "exhaust",
            "exhaust",
            0.104,
            0.052,
            "flexible downpipe",
            "compact silencer",
            [(x, y, z), (x, y, z - 0.085), (min(x - 0.18, -0.56), -0.633, z - 0.085)],
            "EXHAUST PIPE",
            "hot",
        )
    return net


def ports(net, side):
    """The hole, collar and installed pipe all come from the same datum."""
    for line in net.lines.values():
        x, y, z = net.ports[line.end].at
        if abs(y - side * 0.406) < 1e-6:
            yield x, z, line.diameter * 0.5 + 0.005


def fit(b, net):
    info = b.v.installation
    b.add(*(line.draw(8) for line in net.lines.values()))
    for s, run in zip((1, -1), info["runs"]):
        for line in net.lines.values():
            if line.shape == "POWER FEED" and line.points[0][1] * s > 0:
                x, y, z = line.points[0]
                b.add(tube("MANIFOLD CAP", "black", [(x - 0.008, y, z), (x + 0.012, y, z)], 0.011, 10))
        for x, z in room.clips(run):
            b.add(
                rbox("SERVICE COMB", "rubber", (0.022, 0.11, 0.022), (x, s * 0.295, z), 0.004, 1),
                rbox("COMB BACK", "zinc", (0.014, 0.126, 0.003), (x, s * 0.29, z - 0.012), 0, 0),
            )
            b.add(
                rbox("LOOM SADDLE", "rubber", (0.022, 0.058, 0.022), (x, s * 0.377, z), 0.004, 1),
                rbox("LOOM CLIP", "zinc", (0.014, 0.069, 0.003), (x, s * 0.383, z - 0.012), 0, 0),
                rbox("CLIP FOOT", "zinc", (0.014, 0.004, 0.042), (x, s * 0.415, z + 0.008), 0, 0),
                S.bolts("CLIP STUD", "steel", [(x, s * 0.413, z + 0.020)], (0, -s, 0), 0.010, 0.006),
            )
        # Bring the outer collar up to the actual connector face. The
        # traction pack's coolant couplings stand farther out than fuel.
        reach = {(station(info, x), z): y for _, _, _, x, sign, z, y in info["outlets"] if sign == s}
        for x, z, r in ports(net, s):
            end = reach.get((x, z), 0.444) - 0.403
            if abs(abs(x) - 0.13) < 0.01 and -0.14 < z < -0.10:
                b.add(rbox("VALVE RISER", "alu", (0.036, 0.024, 0.062), (x, s * 0.437, -0.148), 0.004, 1))
            b.add(
                S.turned(
                    "BULKHEAD UNION",
                    "zinc",
                    [(0, 0), (r, 0), (r, 0.014), (0.8 * r, 0.014), (0.8 * r, 0.022), (r, 0.022), (r, end), (0, end)],
                    (x, s * 0.403, z),
                    (x, s, z),
                    8,
                )
            )
        for x in (run[0][0], run[-1][0]):
            if x > 0:
                b.add(rbox("DISTRIBUTION BLOCK", "black", (0.044, 0.110, 0.038), (-0.74, s * 0.286, room.HIGH), 0.004, 1))
            b.add(rbox("SERVICE MANIFOLD", "castiron", (0.043, 0.081, 0.032), (x, s * 0.375, room.at(run, x)), 0.005, 1))
        for name, x, sign, n in info["taps"]:
            if sign == s and name in ("gas", "air_tanks"):
                u = station(info, x - min(0.18, n * 0.45))
                b.add(
                    rbox("SERVICE JUNCTION", "black", (0.095, 0.03, 0.105), (u, s * 0.44, -0.145), 0.006, 1),
                    S.bolts(
                        "JUNCTION SCREW",
                        "zinc",
                        [(u + q, s * 0.455, -0.108) for q in (-0.033, 0.033)],
                        (0, s, 0),
                        0.009,
                        0.005,
                    ),
                )
                if name == "gas":
                    b.add(rbox("PRESSURE REGULATOR", "alu", (0.164, 0.036, 0.088), (x - 0.107, s * 0.443, -0.162), 0.01, 2))
            if name == "tail_lift" and s == 1:
                b.add(rbox("LIFT ISOLATOR", "black", (0.11, 0.024, 0.094), (x + 0.90, 0.437, -0.175), 0.006, 1))
    if info["outlet"]:
        silencer(b, info["outlet"])


def dryer(b, x, s, offset):
    """Twin circuits. The replaceable cartridge comes down clear of the rail."""
    y = s * dryer_y(offset)
    reach = 0.417 - (abs(y) - 0.059)
    b.add(
        rbox("PROTECTION VALVE", "alu", (0.118, 0.118, 0.052), (x, y, -0.300), 0.009, 2),
        rbox("VALVE CARRIER", "chassis", (0.104, reach, 0.008), (x, s * (0.417 - reach / 2), -0.274), 0.002, 1),
        rbox("PURGE SOLENOID", "black", (0.044, 0.045, 0.071), (x - 0.038, y + s * 0.067, -0.325), 0.007, 1),
        S.turned(
            "AIR DRYER",
            "plate_white",
            [
                (0, 0),
                (0.049, 0),
                (0.054, 0.005),
                (0.054, 0.012),
                (0.051, 0.016),
                (0.051, 0.126),
                (0.048, 0.137),
                (0.041, 0.142),
                (0, 0.142),
            ],
            (x, y, -0.326),
            (x, y, -1),
            20,
        ),
        S.turned(
            "PURGE PORT",
            "black",
            [(0, 0), (0.018, 0), (0.018, 0.021), (0.014, 0.03), (0, 0.03)],
            (x - 0.057, y, -0.30),
            (x - 1, y, -0.30),
            10,
        ),
    )
    for h in (0.332, 0.344, 0.436):
        b.add(tube("DRYER BAND", "steel" if h == 0.332 else "black", [(x, y, -h), (x, y, -h - 0.004)], 0.0545, 18))


def silencer(b, outlet):
    x, y, z = outlet
    x, y = min(x - 0.18, -0.56), -0.633
    top = z - 0.085
    b.add(
        rbox("SILENCER CARRIER", "chassis", (0.104, 0.012, 0.212), (x, -0.431, -0.16), 0.006, 1),
        S.bolts(
            "SILENCER BOLT",
            "steel",
            [(x + dx, -0.437, h) for dx in (-0.033, 0.033) for h in (-0.10, -0.225)],
            (0, -1, 0),
            0.018,
            0.012,
        ),
        rbox("SILENCER HANGER", "chassis", (0.09, 0.11, 0.027), (x, -0.49, -0.18), 0.006, 1),
        rbox("SILENCER SUPPORT", "chassis", (0.085, 0.018, 0.39), (x, -0.536, -0.36), 0.006, 1),
    )
    b.add(
        S.turned(
            "COMPACT SILENCER",
            "stainless",
            [(0, 0), (0.066, 0), (0.093, 0.016), (0.104, 0.034), (0.104, 0.170), (0.093, 0.188), (0.060, 0.199), (0, 0.199)],
            (x, y, top),
            (x, y, -2),
            24,
        ),
        rbox("HOT SIDE SHIELD", "alu", (0.238, 0.005, 0.258), (x, y + 0.112, top - 0.13), 0.002, 1),
    )
    for h in (0.04, 0.143):
        b.add(
            tube("EXHAUST STRAP", "steel", [(x, y, top - h), (x, y, top - h - 0.018)], 0.108, 24),
            rbox("EXHAUST WEB STAY", "chassis", (0.03, 0.065, 0.022), (x, y + 0.089, top - h - 0.009), 0.003, 1),
        )
    tip = top - 0.199
    b.add(
        tube(
            "TAILPIPE",
            "stainless",
            [(x, y, tip), (x, y, tip - 0.04), (x - 0.024, y, tip - 0.070), (x - 0.112, y, tip - 0.089)],
            0.044,
            16,
        ),
        tube("TAILPIPE BORE", "dark", [(x - 0.111, y, tip - 0.089), (x - 0.114, y, tip - 0.090)], 0.040, 16),
    )
