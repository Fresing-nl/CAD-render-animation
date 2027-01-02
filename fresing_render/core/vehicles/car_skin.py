"""1042g · Shared station loft, pressings, glazing and wheel tooling."""

import math

import numpy as np

from . import cab_kit, car_finish, kit, parts, wheels


def road_wheel(v):
    r, w, b = v.tyre_r, v.tyre_w, v.tyre_w / 2
    n = v.pick(64, 32, 16)
    rim = 0.2286
    if not v.near:
        return kit.Model(
            [
                kit.revolve(
                    "TYRE",
                    "rubber",
                    [(rim, b), (r - 0.025, b), (r, b - 0.025), (r, 0.025 - b), (r - 0.025, -b), (rim, -b)],
                    n,
                ),
                kit.revolve("ALLOY", "rim", [(0, b), (rim, b), (rim, -b), (0, -b)], n),
            ]
        )
    out = [
        wheels.tyre(r, w, rim, n, v.close),
        kit.revolve(
            "ALLOY RIM",
            "gloss",
            [(0.201, -b + 0.02), (0.205, b - 0.009), (0.215, b + 0.001), (rim, b), (rim, -b + 0.02)],
            n,
        ),
        kit.revolve("BRAKE DISC", "disc", [(0, 0.029), (0.167, 0.029), (0.167, 0.003), (0, 0.003)], n),
        kit.revolve("HUB", "gloss", [(0, b - 0.014), (0.067, b - 0.014), (0.081, 0.046), (0, 0.027)], n),
    ]
    # Forked spokes, machined outer edges and recessed root.
    for sign in (-1, 1):
        outline = [
            (x, s * sign)
            for x, s in (
                (0.05, -0.018),
                (0.12, -0.004),
                (0.215, 0.035),
                (0.215, 0.064),
                (0.11, 0.024),
                (0.05, 0.02),
            )
        ]
        if r > 0.37:
            outline = [
                (x, z * sign)
                for x, z in (
                    (0.046, -0.016),
                    (0.148, -0.006),
                    (0.207, 0.008),
                    (0.218, 0.063),
                    (0.142, 0.039),
                    (0.047, 0.024),
                )
            ]
        p = kit.plate("SPOKE", "gloss", outline, kit.SIDE, b - 0.051, b - 0.011, 0.003 if v.close else 0)
        out.append(wheels.ring_of(p, 6 if r > 0.37 else 5, 0))
        if v.close:
            face = [
                (x, sign * z)
                for x, z in (
                    (0.058, -0.009),
                    (0.12, 0.001),
                    (0.214, 0.041),
                    (0.214, 0.054),
                    (0.114, 0.018),
                    (0.058, 0.012),
                )
            ]
            if r > 0.37:
                face = [
                    (x, z * sign)
                    for x, z in (
                        (0.073, 0.003),
                        (0.145, 0.013),
                        (0.206, 0.025),
                        (0.214, 0.056),
                        (0.139, 0.031),
                        (0.064, 0.017),
                    )
                ]
            blade = kit.plate("MACHINED FACE", "rim", face, kit.SIDE, b - 0.012, b - 0.007, 0.0015)
            out.append(wheels.ring_of(blade, 6 if r > 0.37 else 5, 0))
    if v.close:
        out.append(
            kit.revolve(
                "DIAMOND CUT LIP",
                "rim",
                [(0.212, b - 0.009), (0.217, b + 0.001), (0.226, b + 0.002), (0.227, b - 0.005)],
                n,
            )
        )
        out.append(wheels.ring_of(wheels.nut(0.019, 0.011).moved(t=(0, b - 0.015, 0)), 6 if r > 0.37 else 5, 0.046))
        out.append(kit.revolve("CENTRE CAP", "gloss", [(0, b - 0.010), (0.029, b - 0.010), (0.03, b - 0.015)], 24))
    return kit.Model(out)


class Press(kit.Skin):
    """Keep the original outer normals through every cut and fold."""

    def finish(self, name, M, mat, r=0.002, depth=0.012, node="body", lift=0.0, lip=True):
        p = super().finish(name, M, mat, r, depth, node, lift, False)
        if lip and self.lips:
            front = p.V, p.T, p.N
            kit.add_lips(p, r, depth)
            if self.full:
                cab_kit.double(p, *front, r, depth, 2)
                p.panel = True
        return p


def loft(v, d, stations):
    """Each station gives x, crown, belt, half beam and roof half-width.
    At either end pull the corners in plan and tuck the valance under."""
    bottom = 0.365 if d.pickup else 0.177
    bed = stations[-1][0] < 0

    def press(P):
        # The arches swell out of a narrower waist. The bonnet has a pair of
        # converging folds between the cowl and the inside ends of the lamps.
        x, y, z = P.T
        y = np.abs(y)
        side = np.clip((y - 0.67) / 0.17, 0, 1)
        radius = np.hypot(np.minimum(abs(x), abs(x + d.wheelbase)), z - d.radius)
        lip = np.exp(-(((radius - d.arch - 0.039) / 0.079) ** 2))
        raised = (0.015 if d.pickup else 0.009) * side * lip
        if not bed:
            bonnet = np.clip((z - (1.031 if d.pickup else 0.697)) / 0.117, 0, 1) * np.clip((x + 0.48) / 0.16, 0, 1)
            crease = y - (0.567 if d.pickup else 0.503) + x * 0.184
            raised += bonnet * (
                0.017 * np.exp(-(((crease - 0.032) / 0.088) ** 2))
                - 0.009 * np.exp(-(((crease + 0.02) / 0.039) ** 2))
            )
        return raised

    def point(i, j, k):
        x, h, z, w, top = stations[i]
        t = (0, 0.54, 0.87, 0.975, 1.0)[abs(j - 4)]
        u = h - z
        # A concave lower door pressing below a sharp shoulder. Preserve a
        # narrow highlight on the sill, rising gently towards the rear wheel.
        sweep = max(0.0, min(1.0, -x / d.wheelbase)) * (0.052 if d.pickup else 0.079)
        sill = bottom + 0.116 + sweep
        row = [
            (w - 0.120, bottom),
            (w - 0.057, bottom + 0.027),
            (w - 0.027, sill - 0.022),
            (w - 0.022, sill),
            (w - 0.037, sill + 0.039),
            (w - 0.016, max(sill + 0.054, z - 0.245)),
            (w - 0.011, z - 0.120),
            (w + 0.001, z - 0.102),
            (w - 0.002, z - 0.082),
            (w - 0.022, z - 0.025),
            (w - 0.067, z + 0.03 * u),
            (top + 0.042, min(z + 0.73 * u, h - 0.060)),
            (top, h - 0.028),
            (top - 0.066, h),
        ]
        y, height = row[k]
        if bed and k < 3:
            height += (0.170, 0.141, 0.032)[k] * np.clip((-x - 3.68) / 0.44, 0, 1)
        tip = min(1.0, max(0.0, 1 - (stations[-1][0] - x) / 0.53))
        tail = min(1.0, max(0.0, 1 - (x - stations[0][0]) / 0.40))
        if d.pickup and stations[-1][0] < 0:
            x += (tail * 0.046 - tip * 0.034) * t**3
        else:
            x += (tail * (0.060 if d.pickup else 0.172) - tip * (0.214 if d.pickup else 0.277)) * t**3
        if k < 4:
            x += (tail - tip) * (0.085, 0.06, 0.012, 0)[k]
        if k == len(row) - 1:
            height -= 0.027 * t * t
        return x, (1 if j >= 4 else -1) * t * y, height

    V, F, _ = kit.box_cage(len(stations), 9, 14, point)
    s = Press(
        V, F, solid=v.pick(3, 2, 2), master=3, tol=v.pick(0.00035, 0.0011, 0.0032), height=press, lips=v.close
    )
    s.full = v.full
    # The loft closes for subdivision. Remove its construction floor so the
    # stamped floor, rails and engine cradle can occupy the opening.
    s.taken.append(
        kit.cutter(
            kit.rect(stations[0][0] + 0.127, -0.751, stations[-1][0] - 0.135, 0.751, 0.05),
            kit.TOP,
            -0.1,
            bottom + (0.214 if bed else 0.026),
        )()
    )
    if d.pickup:
        # Keep a continuous opening through the cab and box for the prop shaft.
        s.taken.append(kit.cutter(kit.rect(-3.52, -0.126, -1.92, 0.126, 0.024), kit.TOP, 0, 0.512)())
    return s


def glass(s, name, outline, frame, span, node="body"):
    cut = kit.cutter(outline, frame, *span)
    s.cut(name, cut, "pane", gap=0, lip=False, lift=-0.001, node=node)
    s.cut(name + " SEAL", lambda off: cut(off + 0.018), "frit", gap=0, lip=False, node=node)


def arches(m, v, d, centres=None):
    s = m.skin
    for x in centres or (0.0, -d.wheelbase):
        a = np.linspace(0, math.pi, v.pick(41, 28, 17))
        arc = [(x + d.arch * math.cos(t), d.radius + d.arch * math.sin(t)) for t in a]
        outline = [(x + d.arch + 0.021, 0), *arc, (x - d.arch - 0.021, 0)]
        cut = kit.both(outline, kit.SIDE, 0.42, 1.4)
        s.cut("ARCH", cut, "", keep=False, gap=0, lip=False)
        s.cut(
            "ARCH RETURN",
            lambda off: cut(off + (0.055 if d.pickup else 0.022)),
            "black" if d.pickup else "body",
            gap=0,
            r=0.0016,
            lift=0.011 if d.pickup else 0.001,
        )
        if v.near:
            # Leave access for the axle and arms, with a higher recess for
            # the spring and its top mounting.
            low = 0.320 if d.pickup else 0.188
            notch = [
                (x - d.arch, low),
                (x - 0.290, low),
                (x - 0.290, d.radius + 0.091),
                (x - 0.012, d.radius + 0.091),
                (x - 0.012, d.radius + d.arch - 0.036),
                (x + 0.182, d.radius + d.arch - 0.056),
                (x + 0.182, low),
            ]
            for p in (
                wheels.fender_liner(x, d.radius, d.arch + 0.004, 0.429, 0.864, 0, 180),
                kit.plate(
                    "WHEELHOUSE WALL",
                    "dark",
                    [(x + d.arch, low), *arc, *notch],
                    kit.SIDE,
                    0.420,
                    0.430,
                ),
            ):
                m.parts.extend([p, p.mirrored()])


def doors(m, v, d, openings):
    for sign, side in ((1, "l"), (-1, "r")):
        span = (0.60, 1.35) if sign > 0 else (-1.35, -0.60)
        for key, (perimeter, window, hinge, grip) in zip("fr", openings):
            node = "door_" + key + side
            m.doors[node] = kit.Door(
                (
                    hinge - (0.111 if key == "f" else 0.114),
                    sign * (d.size.width / 2 - (0.044 if key == "f" else 0.055)),
                    d.radius + 0.15,
                ),
                "z",
                -sign * 65.0,
            )
            glass(m.skin, "SIDE GLASS", kit.rounded(window, 0.044, 5), kit.SIDE, span, node)
            if v.near:
                # The outer sash bridges the rubber and the door edge.
                h0 = min(p[1] for p in window) - 0.026
                h1 = max(p[1] for p in window) + 0.034
                edge = kit.cutter(kit.rect(-3.0, h0, 0.0, h1, 0.008), kit.SIDE, *span)
                outer = kit.cutter(kit.rounded(perimeter, 0.036, 5), kit.SIDE, *span)
                m.skin.cut(
                    "SASH", lambda off: edge(off) ^ outer(off), "gloss", gap=0.003, node=node, r=0.001, depth=0.005
                )
            m.skin.cut(
                "DOOR",
                kit.cutter(kit.rounded(perimeter, 0.036, 5), kit.SIDE, *span),
                "body",
                node=node,
                depth=0.007,
            )
            if v.near:
                car_finish.belt(m, v, d, sign, node, key, window)
                p, n = m.skin.on((grip[0], sign * 2, grip[1]), (0, -sign, 0))
                m.parts.append(
                    kit.rbox("DOOR HANDLE", "body", (0.175, 0.039, 0.037), p + n * 0.018, 0.016, 3, node)
                )
                m.parts.append(kit.rbox("HANDLE POCKET", "black", (0.145, 0.014, 0.049), p, 0.006, 2, node))
                if key == "f":
                    z = 1.245 if d.pickup else 0.942
                    x = hinge - 0.225
                    p, _ = m.skin.on((x, sign * 2, z), (0, -sign, 0))
                    m.parts.append(
                        kit.tube("MIRROR FOOT", "black", [p, (x, sign * 0.958, z + 0.062)], 0.026, 10, node)
                    )
                    for q in parts.mirror(0.168 if d.pickup else 0.111, 0.186, 0.175, "body", v.close):
                        # Taper the outer corners and split the colour cap from the black base.
                        q.V[:, 0] -= 0.032 * (q.V[:, 1] / 0.186) ** 2
                        q.V[:, 2] *= 1 - 0.48 * (q.V[:, 1] / 0.186 - 0.40) ** 2
                        q.V[:, 2] += 0.018 * (q.V[:, 1] / 0.186)
                        m.parts.append(q.moved(np.diag([1, sign, 1]), (x, sign * 0.918, z + 0.096), node=node))
                    m.parts.append(
                        kit.tube(
                            "MIRROR REPEATER",
                            "reflector",
                            [
                                (x + 0.099, sign * 0.969, z + 0.096),
                                (x + 0.089, sign * 1.038, z + 0.102),
                                (x + 0.070, sign * 1.084, z + 0.105),
                            ],
                            0.006,
                            8,
                            node,
                        )
                    )


def lamps(m, v, look, outline, centre):
    s = m.skin
    span = (0.19, 1.4) if look > 0 else (-5.0, -3.48)
    name = "HEADLAMP" if look > 0 else "TAIL LAMP"
    for sign, side in ((1, "L"), (-1, "R")):
        shape = kit.rounded([(sign * y, z) for y, z in outline], 0.021, 5)
        s.cut(
            name + " LENS",
            kit.cutter(shape, kit.FRONT, *span),
            "clear" if v.near else "white_lamp" if look > 0 else "lens_red",
            r=0.001,
            depth=0.005,
            gap=0.004,
        )
        if v.near:
            m.parts.append(parts.lamp_well(s, name + " HOUSING", shape, look, 0.091, inset=0.003))

        def emit(kind, ps):
            tag = kind + name[:1] + "." + side
            m.parts.extend(parts.tagged(ps, tag, "face"))
            m.lamps.append(
                parts.lamp_over(
                    tag,
                    kind,
                    ps,
                    (look, 0, 0),
                    function=("left" if sign > 0 else "right") if kind == "indicator" else "",
                )
            )

        def strip(kind, coords, mat, radius):
            path = [(sign * y, z) for y, z in coords]
            emit(
                kind,
                [
                    parts.light_bar(
                        s, name + " " + kind.upper(), path, radius, 0.015 if v.near else -0.004, mat, look
                    )
                ],
            )

        y, z = centre
        if look > 0:
            c, _ = s.on((2.0, sign * y, z), (-1, 0, 0))
            tag = "low." + side
            m.parts.extend(parts.bowl("PROJECTOR", tag, c - [0.045 if v.near else -0.006, 0, 0], 0.036, 0.035))
            m.lamps.append(parts.round_lamp(tag, "dipped", c, 0.039))
            if z < 0.8:
                path = [
                    (0.442, 0.664),
                    (0.573, 0.689),
                    (0.714, 0.713),
                    (0.793, 0.726),
                    (0.739, 0.639),
                    (0.691, 0.632),
                ]
            else:
                path = [
                    (0.487, 1.046),
                    (0.710, 1.046),
                    (0.759, 1.019),
                    (0.725, 0.831),
                    (0.671, 0.796),
                    (0.535, 0.795),
                ]
            strip("front_position", parts.resample(path, 25 if v.close else 12, False), "white_lamp", 0.012)
            if v.close:
                cy, cz = (0.692, 0.661) if z < 0.8 else (0.633, 0.906)
                p, _ = s.on((2.0, sign * cy, cz), (-1, 0, 0))
                m.parts.extend(parts.bowl("INNER PROJECTOR", tag, p - [0.060, 0, 0], 0.033, 0.023))
                for i in range(3):
                    a = 0.468 + 0.023 * i
                    m.parts.append(
                        parts.light_bar(
                            s,
                            "LED CELL",
                            [(sign * a, z - 0.014), (sign * (a + 0.01), z + 0.009)],
                            0.006,
                            0.017,
                            "reflector",
                        )
                    )

        elif y > 0.75:
            strip("tail", [(y - 0.042, z - 0.153), (y - 0.042, z + 0.13), (y + 0.029, z + 0.13)], "lens_red", 0.012)
            strip("stop", [(y + 0.013, z - 0.149), (y + 0.013, z + 0.083)], "lens_red", 0.014)
        else:
            strip(
                "tail", [(y - 0.115, z + 0.025), (y + 0.086, z + 0.016), (y + 0.113, z - 0.023)], "lens_red", 0.012
            )
            strip("stop", [(y - 0.115, z - 0.009), (y + 0.056, z - 0.016)], "lens_red", 0.010)
        strip("indicator", [(y + 0.077, z - 0.015), (y + 0.077, z + 0.024)], "lens_amber", 0.009)


def nose(m, v, d, grille, inlet, bonnet, pivot):
    s = m.skin
    m.doors["bonnet"] = kit.Door(pivot, "y", 62.0)
    s.cut(
        "BONNET",
        kit.cutter(kit.rounded(bonnet, 0.048), kit.TOP, pivot[2] - 0.26, 2.0),
        "body",
        node="bonnet",
        depth=0.018,
    )
    car_finish.face(m, v, d, grille, inlet)
    for look, z in ((1, 0.566 if d.pickup else 0.412), (-1, 0.554 if d.pickup else 0.745)):
        p, n = s.on((2 if look > 0 else -5, 0, z), (-look, 0, 0))
        if v.near and (look > 0 or not d.pickup):
            m.parts.extend(
                parts.number_plate(p, n) if look > 0 else [q.moved(node="gate") for q in parts.number_plate(p, n)]
            )
    p, n = s.on((2, 0, 0.887 if d.pickup else 0.604), (-1, 0, 0))
    if v.near:
        if d.pickup:
            # The maker tile sits proud of the two grille bridges.
            m.parts.append(kit.rbox("BADGE PLINTH", "gloss", (0.042, 0.153, 0.126), p + n * 0.021, 0.018, 3))
            p = p + n * 0.041
        m.parts.extend(parts.fr_badge(p, n, 0.107 if d.pickup else 0.090, v.close))


def fittings(m, v, d):
    """Fixed pillars, door linings, stationary pins and spring-assisted hinges."""
    if not v.near:
        return
    s, out, truck = m.skin, m.parts, d.pickup
    z = 1.262 if truck else 0.968
    low = 0.507 if truck else 0.318
    centre = -1.566 if truck else -1.62
    for hand, side in ((1, "l"), (-1, "r")):
        path = [
            (centre, hand * 0.727, low - 0.04),
            (centre, hand * 0.751, z - 0.11),
            (centre - 0.064, hand * (0.689 if truck else 0.653), z + (0.556 if truck else 0.428)),
        ]
        out.append(
            kit.bar("CENTRE POST", "interior", path, kit.rect(-0.041, -0.028, 0.041, 0.028, 0.012), up=(1, 0, 0))
        )
        if not truck:
            car_finish.quarter(m, v, hand)
            xz = [
                (-3.391, 1.439),
                (-3.22, 1.453),
                (-2.885, 1.465),
                (-2.121, 1.478),
                (-1.688, 1.465),
                (-1.437, 1.442),
            ]
            rail = [(x, hand * 0.556, h - 0.012) for x, h in xz]
            out.append(kit.bar("ROOF RAIL", "rim", rail, kit.rect(-0.02, -0.016, 0.02, 0.016, 0.011), up=(0, 0, 1)))
            out.append(kit.tube("ROOF RAIL BASE", "black", [(x, y, h - 0.018) for x, y, h in rail], 0.017, 8))
            out.append(
                kit.rbox("SILL FINISHER", "black", (1.994, 0.055, 0.064), (-1.416, hand * 0.866, 0.226), 0.022, 2)
            )
        if v.close:
            y = hand * 0.31
            out.extend(
                parts.wiper(
                    s, (y - 0.18, z + 0.014), (y, z + 0.111), ((y - 0.276, z + 0.085), (y + 0.269, z + 0.129))
                )
            )
        for key in ("f", "r"):
            name = "door_" + key + side
            pivot = m.doors[name].pivot
            lead = pivot[0] - 0.029
            end = centre + 0.085 if key == "f" else -2.467 if truck else -2.321
            mid = (lead + end) / 2
            y = hand * (0.855 if truck else 0.826)
            h = z - low - 0.083
            out.append(
                kit.rbox("DOOR CARD", "interior", (lead - end, 0.048, h), (mid, y, low + h * 0.5), 0.020, 3, name)
            )
            out.append(
                kit.rbox(
                    "ARM REST",
                    "black",
                    ((lead - end) * 0.65, 0.083, 0.061),
                    (mid - 0.067, y - hand * 0.044, low + h * 0.51),
                    0.019,
                    2,
                    name,
                )
            )
            if not v.full:
                continue
            out.append(
                kit.rbox(
                    "DOOR RELEASE",
                    "rim",
                    (0.117, 0.018, 0.024),
                    (mid + 0.163, y - hand * 0.035, low + h * 0.807),
                    0.008,
                    2,
                    name,
                )
            )
            out.append(
                kit.rbox(
                    "POCKET", "black", (0.421, 0.065, 0.114), (mid, y - hand * 0.043, low + 0.088), 0.018, 2, name
                )
            )
            out.append(
                kit.rbox("LATCH", "chassis", (0.039, 0.039, 0.079), (end + 0.012, y, low + 0.296), 0.006, 1, name)
            )
            for u in (-0.029, 0, 0.029):
                out.append(
                    kit.rbox(
                        "WINDOW KEY",
                        "grey",
                        (0.021, 0.028, 0.009),
                        (mid + 0.060 + u, y - hand * 0.049, low + h * 0.51 + 0.034),
                        0.003,
                        1,
                        name,
                    )
                )
            # The hinge knuckles straddle the moving leaf. Both are concentric
            # with the stationary pin. The leaf turns between two fixed ears.
            for height in (low + 0.286, low + h - 0.095):
                x, b, _ = pivot
                a = np.array([x, b, height])
                out.append(kit.tube("HINGE PIN", "steel", [a - [0, 0, 0.039], a + [0, 0, 0.039]], 0.004))
                out.append(
                    kit.revolve(
                        "HINGE BUSH",
                        "chassis",
                        [(0.0045, -0.02), (0.008, -0.02), (0.008, 0.02), (0.0045, 0.02)],
                        16,
                        "z",
                        node=name,
                        closed=True,
                    ).moved(t=a)
                )
                for dz in (-0.030, 0.030):
                    out.append(
                        kit.tube("HINGE EAR", "chassis", [a + [0, 0, dz], [x + 0.013, y, height + dz]], 0.005)
                    )
                out.append(
                    kit.tube(
                        "HINGE LEAF", "chassis", [a + [-0.008, 0, 0], [lead - 0.015, y, height]], 0.004, 8, name
                    )
                )
    if not truck:
        out.append(kit.rbox("HATCH RELEASE", "black", (0.027, 0.255, 0.045), (-3.956, 0, 0.851), 0.012, 2, "gate"))
        out.append(kit.rbox("ROOF SPOILER", "body", (0.183, 1.271, 0.039), (-3.626, 0, 1.421), 0.017, 3, "gate"))
        out.append(kit.rbox("HIGH STOP", "lens_red", (0.018, 0.402, 0.017), (-3.718, 0, 1.415), 0.006, 2, "gate"))
        if v.close:
            p, n = parts.back_line(s, [(y, 1.131 + 0.055 * y) for y in np.linspace(-0.19, 0.443, 11)])
            out.append(kit.tube("HATCH WIPER", "black", p + n * 0.013, 0.009, 8, "gate"))
    if not v.full:
        return
    for name in ("gate", "bonnet"):
        x, _, z0 = m.doors[name].pivot
        for sign in (-1, 1):
            y = sign * (0.623 if name == "gate" else 0.461)
            out.append(kit.tube("HINGE PIN", "steel", [(x, y - 0.068, z0), (x, y + 0.068, z0)], 0.008))
            spring = [
                (x + 0.013 * math.cos(t), y + 0.001 * t - 0.034, z0 + 0.013 * math.sin(t))
                for t in np.linspace(0, 22 * math.pi, 145)
            ]
            out.append(kit.tube("TORSION SPRING", "steel", spring, 0.0022, 6))
            for end in (spring[0], spring[-1]):
                out.append(kit.tube("SPRING ANCHOR", "steel", [(x, end[1], z0), end], 0.0022, 6))
            for dy in (-0.054, 0.054):
                out.append(
                    kit.revolve(
                        "HINGE SLEEVE",
                        "chassis",
                        [(0.0085, -0.011), (0.016, -0.011), (0.016, 0.011), (0.0085, 0.011)],
                        12,
                        "y",
                        node=name,
                        closed=True,
                    ).moved(t=(x, y + dy, z0))
                )
        lock = (
            ((0.724, 0, 1.034) if truck else (0.762, 0, 0.710))
            if name == "bonnet"
            else ((-4.362, 0, 1.237) if truck else (-3.908, 0, 0.642))
        )
        out.append(kit.rbox("LOCK", "chassis", (0.063, 0.091, 0.051), lock, 0.009, 2, name))
