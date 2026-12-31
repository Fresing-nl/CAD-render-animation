"""Fixture schedules in millimetres. See BUILD.md for assembly order."""

from math import sqrt

import make as shop
from make import (
    V,
    X,
    Y,
    Z,
    angles,
    block,
    cos,
    grid,
    loop,
    mark,
    move,
    n,
    np,
    parts,
    pi,
    rod,
    screw,
    sin,
    tau,
    tube,
    turn,
)

RADIO = (124, 190, 38)
MIC = (104, -8, 104)
AXLES = (-565.5, 565.5)
R = 350
RIM = 670
LID_RADIUS = 285
FEET = [(-243, 150, 81), (243, 150, 81), (0, -267, 0)]
SLATS = (390, 280, 450)
SEAT = (0, 125, 449)
HINGE = (0, 0, 260)
SUPPORT = (0, -112, 409)
BOARDS = [(680, 56), (760, 60)]


def radio():
    w, d, h = RADIO
    block("Case", (0, d / 2, 104), (w, d, h), "iron", 1.8)
    block("Fascia", (0, 4, 104), (124, 9, 38), "ink", 2.2)
    block("Inset", (0, -0.7, 104), (120, 1, 34), "key", 0.48)
    block("Display bezel", (18, -1.7, 109), (49, 2, 17), "ink", 0.85)
    block("Glass", (18, -2.8, 109), (46, 0.48, 14), "lens", 0.22)
    mark((29, -3.1, 109), "19", 15, "led")
    mark((8, -3.1, 111), "FM    RX", 3, "led")
    if shop.level < 2:
        for i in range(13):
            block(
                "Signal", (-1 + i * 1.52, -3.1, 106), (1, 0.15, 1 + i * 0.13), "led" if i < 9 else "key"
            )
    for x, r, txt in [(-29, 7, "VOL"), (-14, 6, "SQL"), (51, 9, "CH")]:
        c = V((x, -1, 105))
        turn(
            "Knob",
            c,
            -Y,
            [(0, r + 1), (2, r + 1), (2.3, r), (12, r - 0.6), (13, r - 1.6), (13.1, 0.1)],
            "ink",
        )
        loop(c - Y * 2.4, Y, r - 0.1, 0.36, "steel")
        if not shop.level:
            for a in angles(24):
                b = c + V((sin(a), 0, cos(a))) * (r - 0.48)
                rod(b - Y * 3, b - Y * 11, 0.38, "key", "Flute", 5)
            for a in np.linspace(-2.2, 2.2, 15):
                v = V((sin(a), 0, cos(a)))
                rod(c + v * (r + 1.6) - Y * 0.3, c + v * (r + 2.6) - Y * 0.3, 0.14, "milk", "Scale", 4)
        block("Pointer", (x, -14.05, 105 + r * 0.45), (1, 0.22, r * 0.65), "milk", 0.1)
        mark((x, -1.31, 92), txt, 2.45)
    for i, t in enumerate(("AM/FM", "SCAN", "DW", "9/19", "LOCK")):
        x = -2 + 9.1 * i
        block("Key", (x, -2.5, 95), (8.2, 4, 6), "red" if i == 3 else "ink", 0.9)
        mark((x, -4.55, 95), t, 2)
    for x in (-57, 57):
        for z in (90, 118):
            screw((x, -1.45, z), -Y, 1.35)
        s = x / 57
        for y in (17, 166):
            screw((62.5 * s, y, 106), X * s, 2)
        block("Fold", (s * 61.8, 98, 93), (0.55, 179, 0.55), "coal")
        block("Strap", (s * 64, 63, 93), (3, 24, 28), "ink", 1)
        rod((65 * s, 63, 102), (70 * s, 63, 102), 6, "key")
    block("Saddle", (0, 63, 79), (130, 24, 3), "ink", 1)
    if shop.level < 2:
        for i in range(15):
            for j in (-1, 1):
                block("Louvre", (j * 32, 57 + i * 6, 123), (32, 2, 0.48), "coal", 0.22)
    # Socket and overmould
    c = V((-48, -1, 103))
    turn("Connector", c, -Y, [(0, 8), (3, 8), (4, 7), (5, 7.6), (13, 7.6), (14, 6), (15, 6)], "bright")
    if not shop.level:
        for a in angles(40):
            v = c + 7.6 * V((cos(a), 0, sin(a)))
            rod(v - Y * 5, v - Y * 13, 0.16, "steel", "Knurl", 4)
    turn("Boot", c, -Y, [(15, 5.8), (20, 5.8), (28, 3.8)], "rubber")
    for i in range(5):
        loop(c - Y * (20 + i * 1.7), Y, 5.4 - i * 0.38, 0.53, "ink", 20)
    for x in (-53, 53):
        screw((x, 191, 104), Y)
    turn("Coax", (0, 190, 104), Y, [(0, 10), (4, 10), (5, 8), (16, 8), (16, 5.7), (6, 5.7)], "steel")
    rod((0, 195, 104), (0, 206, 104), 2, "brass")
    for i in range(6):
        loop((0, 196 + i * 1.55, 104), Y, 8, 0.35, "bright", 24)
    for x in (41, 44):
        tube(
            [(x, 190, 104), (x, 209, 104), (x - 12, 226, 86)],
            1.5,
            "red" if x == 41 else "ink",
            bezier=True,
        )
    # Bent clip supporting a mushroom stud
    block("Clip mount", (91, 15, 112), (63, 3, 22), "iron", 1)
    for s in (-1, 1):
        block("Ear", (104 + 9 * s, 8, 121), (10, 1.6, 18), "steel", 0.72)
        screw((104 + 12 * s, 12.6, 109), -Y, 1.8)
    block("Seat", (104, 11, 111), (28, 8, 2), "steel", 0.7)
    rod((104, 3, 115), (104, 11, 115), 3, "bright", "Neck")
    rod((104, 9, 115), (104, 13, 115), 7, "steel", "Stud")

    def shell(name, y, mat):
        rings = []
        for z, w, b in [
            (-42, 14, 3),
            (-40, 19, 6),
            (-33, 21, 6),
            (-8, 24, 7),
            (17, 28, 8),
            (36, 27, 6),
            (42, 22, 3),
            (43, 17, 2),
        ]:

            def power(x):
                return math_sign(x, 0.59)

            rings.append(
                [
                    (104 + w * power(cos(t)), y + b * power(sin(t)), 104 + z)
                    for t in angles(n(20, 14, 10))
                ]
            )
        grid(name, rings, mat, sub=n(1, 1, 0))

    shell("Mic back", -2, "key")
    shell("Mic face", -13, "ink")
    block("PTT", (77, -7, 109), (7, 12, 32), "rubber", 3)
    block("Grille", (104, -20, 119), (42, 3, 37), "coal", 1.45)
    for i in range(8):
        block("Rib", (104, -21.6, 103 + 4.4 * i), (43 - abs(i - 4) * 0.85, 3, 2.6), "key", 1.25)
    for i in range(4):
        block("Grip", (104, -19 + i * 0.29, 94 - i * 5), (31 - i, 3, 1.45), "key", 0.71)
    turn("Flex", (104, -9, 65), -Z, [(0, 6), (4, 6), (16, 3)], "rubber")
    for i in range(5):
        loop((104, -9, 61 - i * 2.3), Z, 5.4 - i * 0.47, 0.65, "ink", 16)
    # Winding opens across the free span and bunches near each tail
    a = np.linspace(0, pi, 600)
    path = np.stack(
        (
            18 - 74 * np.cos(a) + 8 * np.cos(2 * a),
            -38 + 13 * np.sin(2 * a) - 9 * np.sin(3 * a),
            51 - 39 * np.sin(a) + 4 * np.sin(4 * a),
        ),
        1,
    )
    arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    phi = np.linspace(0, tau * 34, n(673, 337, 169))
    centre = np.array(
        [
            np.interp(
                (phi / phi[-1] + -0.044 * np.sin(phi / 34) + 0.009 * np.sin(phi / 11.3333)) * arc[-1],
                arc,
                row,
            )
            for row in path.T
        ]
    ).T
    side = np.cross(np.gradient(centre, axis=0), [0, 1, 0])
    side /= np.linalg.norm(side, axis=1)[:, None]
    coil = centre + np.minimum(1, np.minimum(phi, phi[-1] - phi)[:, None] / 9) * 6.6 * (
        np.cos(phi)[:, None] * side + np.sin(phi)[:, None] * [0, 1, 0]
    )
    tube(coil, 1.98, "rubber", "Cord")
    tube([(-48, -29, 103), (-48, -42, 98), (-48, -40, 70), coil[0]], 2, "rubber", bezier=True)
    tube(
        [coil[-1], (101, -34, 53), (103, -24, 42), (104, -12, 43), (104, -9, 50)],
        2,
        "rubber",
        bezier=True,
    )


def math_sign(x, p):
    return np.sign(x) * abs(x) ** p


def strap(x, a, b, width=24, thick=5, m="iron", label="Leaf"):
    y, z = a
    dy, dz = b[0] - y, b[1] - z
    return block(
        label,
        (x, y + dy / 2, z + dz / 2),
        (thick, width, sqrt(dy * dy + dz * dz)),
        m,
        1.3,
        (-np.arctan2(dy, dz), 0, 0),
    )


def seat_angle(fold):
    return -min(1, max(0, (fold - 1 / 15) / (0.5 - 1 / 15))) * 1.32


def rear_angle(fold):
    return -min(1, max(0, fold * 2 - 1)) * 1.12


def catch_angle(fold):
    return -min(1, fold * 15) * 1.46


def chair(fold=0):
    # The seat lifts first. The rear frame swings only once the seat clears.
    w, depth, h = SLATS
    leg = len(parts)
    for s in (-1, 1):
        x = 185 * s
        strap(x, (-184, 10), (125, 430))
        rod((x - 2.5, 125, 430), (x + 2.5, 125, 430), 12, "iron", "Heel", 24)
        strap(x, (125, 430), (188, 775))
        block("Shoe", (x, -183, 11), (13, 34, 22), "rubber", 4)
        for y, z in ((0, 260), (125, 449)):
            rod((164 * s, y, z), (191 * s, y, z), 4, "steel", "Hinge")
            rod((187 * s, y, z), (190 * s, y, z), 9, "steel", "Washer")
            screw((192 * s, y, z), X * s, 6)
        rod((x, 125, 449), (s * 189, 125, 449), 12, "iron", "Cheek")
    rod((-185, -119, 98), (185, -119, 98), 5, "iron", "Front tie")
    for z, width in BOARDS:
        y = 125 + (z - 430) * 63 / 345 - 18.7
        block("Back", (0, y, z), (w, 14, width), "wood", 3, (-0.18, 0, 0))
        for s in (-1, 1):
            for j in (-1, 1):
                screw((185 * s, y - 7.5 + j * 2.55, z + j * 14), V((0, -0.984, 0.18)), 3.3)
    rear = len(parts)
    for s in (-1, 1):
        x = s * 175
        strap(x, (187.9, 10), (-112, 409))
        block("Foot", (x, 187, 11), (12, 26, 22), "rubber", 3)
        rod((171 * s, -112, 409), (178 * s, -112, 409), 10, "iron", "Bearing")
    rod((-175, 94, 135), (175, 94, 135), 4.6, "iron", "Rear tie")
    rod((-178, -112, 409), (178, -112, 409), 7.5, "steel", "Stop")
    move(rear, (0, 0, 0), "X", rear_angle(fold), HINGE)
    seat = len(parts)
    for s in (-1, 1):
        x = s * 164
        block("Rail", (x, -30, 426.75), (6, 316, 20.5), "iron", 1.8)
        block("Hinge lug", (x, 125, 439), (6, 24, 35), "iron", 2)
        for j in range(5):
            y = 85 - depth + 25 + j * (depth - 50) / 4
            screw((x, y, h + 0.18), Z, 3.8)
            rod((x, y, 435), (x, y, 437.4), 5, "iron", "Boss")
        start = len(parts)
        strap(x, (-123, 417), (-123, 400), 4, 7, "steel", "Latch")
        strap(x, (-123, 400), (-108, 399), 4, 7, "steel", "Latch")
        move(start, (0, 0, 0), "X", catch_angle(fold), (x, -123, 417))
    for j in range(5):
        y = 85 - depth + 25 + j * (depth - 50) / 4
        block("Board", (0, y, h - 6.5), (w, 50, 13), "wood", 3.3)
    move(seat, (0, 0, 0), "X", seat_angle(fold), SEAT)
    return leg, rear, seat, len(parts)


def grill():
    z = RIM
    r = LID_RADIUS
    # Rolled edge and short locating return, independent spun shells
    lower = [
        (391, 2),
        (394, 56),
        (404, 99),
        (428, 148),
        (465, 195),
        (510, 235),
        (560, 262),
        (614, 277),
        (649, 280),
        (659, 280),
        (663, 283),
        (667, 283),
        (669, 280),
        (668, 277),
        (659, 276),
    ]
    upper = [
        (659, 273),
        (668, 273),
        (669, 282),
        (671, r),
        (677, r),
        (679, 281),
        (682, 278),
        (716, 274),
        (750, 264),
        (784, 247),
        (811, 224),
        (837, 192),
        (856, 157),
        (870, 112),
        (879, 67),
        (881, 2),
    ]

    def profile(p, name):
        shell = turn(name, (0, 0, 0), Z, p, "enamel", n(144, 60, 32), False)
        for v in shell.data.vertices:
            x, y, z = v.co
            if abs(z - RIM) > 18:
                v.co.z += 0.51 * sin(0.057 * x + 0.03 * y) * cos(y * 0.034) + 0.27 * sin(
                    0.081 * y - 0.04 * x
                )
        shell.data.update()

    profile(lower, "Bowl")
    profile(upper, "Lid")
    loop((0, 0, z), Z, 282, 2, "steel", n(108, 60, 32))
    # shield and insulating handle
    block("Shield", (0, 0, 917), (200, 72, 3), "steel", 1.4)
    for s in (-1, 1):
        x = 65 * s
        block("Bridge", (x, 0, 928), (13, 28, 104), "steel", 4)
        block("Pad", (x, 0, 883), (29, 36, 6), "iron", 2)
        screw((x, 0, 921), Z, 4)
        screw((x, -21, 978), -Y, 4.2)
    block("Insulator", (0, 0, 980), (178, 45, 40), "rubber", 17)
    for x in range(-48, 49, 12):
        block("Grip", (x, 0, 961), (4, 24, 4), "key", 1.8)
    for s in (-1, 1):
        for y in (-61, 61):
            rod((254 * s, y, 605), (304 * s, y, 605), 7, "steel", "Ear")
            screw((317 * s, y, 605), s * X, 4)
        block("Side grip", (s * 301, 0, 605), (33, 166, 35), "rubber", 13)
    # Tilt a punched disc onto the tangent of the dome
    first = len(parts)
    disc = rod((0, 0, -2), (0, 0, 3), 54, "steel", "Damper", n(72, 36, 18))
    for a in angles(4):
        x, y = 34 * cos(a), 34 * sin(a)
        if not shop.level:
            cutter = rod((x, y, -6), (x, y, 9), 12, "coal", "Punch", 40)
            cutter.hide_render = True
            hole = disc.modifiers.new("Punch", "BOOLEAN")
            hole.operation = "DIFFERENCE"
            hole.object = cutter
            rod((x, y, -2.1), (x, y, 0.2), 12, "coal", "Flue", 32)
        else:
            rod((x, y, 2.95), (x, y, 3.28), 12, "coal", "Flue", n(32, 16, 8))
        loop((x, y, 3.3), Z, 12, 0.68, "bright", n(32, 16, 8))
    screw((0, 0, 6), Z, 6)
    block("Vent tab", (33, -33, 15), (30, 4, 26), "steel", 1.9, (0, 0, pi / 4))
    block("Touch", (33, -33, 25), (33, 9, 13), "rubber", 4, (0, 0, pi / 4))
    move(first, (120, -90, 861), V((0.6, 0.8, 0)), 0.36)
    # Ash pan, clips, control and pressed sockets
    turn(
        "Pan",
        (0, 0, 0),
        Z,
        [
            (262, 2),
            (263, 106),
            (268, 131),
            (286, 160),
            (290, 163),
            (293, 162),
            (290, 158),
            (269, 130),
            (266, 2),
        ],
        "steel",
        n(72, 40, 20),
    )
    rod((0, 0, 383), (0, 0, 402), 17, "steel")
    tube(
        [(0, 0, 385), (-116, -140, 385), (-158, -185, 385), (-164, -168, 385), (-127, -139, 385)],
        3,
        "bright",
        bezier=True,
    )
    toes = []
    for index, foot in enumerate(FEET):
        f = V(foot)
        vec = V((f.x, f.y, 0)).normalized()
        top = vec * 147 + Z * 431
        v = (top - f).normalized()
        rod(f + v * 9, top, 13, "steel", "Leg", n(28, 14, 8))
        rod(top - v * 61, top + v * 13, 18, "iron", "Socket")
        rod(top - v * 64, top - v * 53, 18.3, "bright")
        screw(top - v * 37 + vec * 18, vec, 4)
        c = f + v * ((146 - f.z) / v.z)
        toes.append(c)
        d = f + v * ((281 - f.z) / v.z)
        tube([d, vec * 154 + Z * 272, vec * 142 + Z * 268], 3.2, "bright")
        if index == 2:
            rod(f, f + Z * 25, 16, "rubber", "Shoe")
    for i in range(3):
        rod(toes[i], toes[(i + 1) % 3], 3, "steel")
    for i in range(1, 11):
        a, b = [toes[2].lerp(p, i / 11) for p in toes[:2]]
        rod(a + Z * 4, b + Z * 4, 1.8, "steel", "Shelf", 6)
    rod((-288, 150, 81), (288, 150, 81), 6, "steel", "Axle")
    for s in (-1, 1):
        c = V((s * 266, 150, 81))
        turn(
            "Wheel",
            c,
            X,
            [
                (-18, 1),
                (-18, 57),
                (-20, 63),
                (-20, 76),
                (-15, 81),
                (15, 81),
                (20, 77),
                (20, 63),
                (18, 58),
                (18, 1),
            ],
            "rubber",
            n(56, 28, 14),
        )
        if not shop.level:
            for a in angles(54):
                p = c + V((0, cos(a), sin(a))) * 80.3
                rod(p - X * 13, p + X * 13, 1.1, "key", "Tread", 5)
        loop(c + s * X * 19, X, 55, 3.5, "milk")
        for a in angles(10):
            v = V((0, sin(a), cos(a)))
            rod(c + s * X * 18 + v * 12, c + s * X * 18 + v * 50, 3, "key", "Rib", 6)
        rod(c + X * s * 18, c + X * s * 25, 17, "steel")
        screw(c + X * s * 27, s * X, 9)


def bike():
    front, rear = AXLES
    crank = V((112, 0, 278))
    seat = V((273, 0, 835))

    def frame(path, r=14, m="coat"):
        tube(path, r, m, "Drawn tube", bezier=True)

    for x in AXLES:
        c = V((x, 0, R))
        count = n(96, 60, 32)
        turn(
            "Tyre",
            c,
            Y,
            [(21 * cos(a), 329 - 21 * sin(a)) for a in np.linspace(0, tau, n(17, 11, 7))],
            "rubber",
            count,
            False,
        )
        turn(
            "Rim",
            c,
            Y,
            [(-14, 316), (-14, 303), (-9, 297), (9, 297), (14, 303), (14, 316)],
            "steel",
            count,
            False,
        )
        rod(c - 54 * Y, c + 54 * Y, 22, "steel", "Barrel")
        for s in (-1, 1):
            loop(c + s * 20 * Y, Y, 322, 2, "milk", count, "Wall stripe")
            if shop.level == 0:
                loop(c + s * 13 * Y, Y, 304, 1, "bright", count)
            rod(c + s * 32 * Y, c + s * 37 * Y, 35, "steel", "Flange")
            rod(c + s * 85 * Y, c + s * 94 * Y, 6.6, "iron", "Axle end", 12)
            loop(c + s * Y * 76, Y, 14.4, 2.4, "ink", 20)
            rod(c + s * 50 * Y, c + s * 57 * Y, 23, "iron", "Race")
            rod(c + s * 62 * Y, c + s * 88 * Y, 13, "bright", "Nut", 6)
            for i, a in enumerate(angles(n(18, 18, 9))):
                a += s * pi / 36
                b = a + (-1) ** i * 0.51
                p = c + V((cos(a) * 298, 0, sin(a) * 298))
                q = c + V((cos(b) * 30, s * 36, sin(b) * 30))
                rod(q, p, 1.08, "bright", "Spoke", n(6, 4, 3))
                if not shop.level:
                    rod(p.lerp(q, 0.05), p, 2, "steel", "Nipple", 6)
            for a in (0.22, 2.52) if x == front else (0.1, 2.4):
                rod(c + Y * s * 60, c + V((cos(a) * 363, s * 26, sin(a) * 363)), 2.6, "steel", "Stay", 7)
            rod(c + s * Y * 59, c + s * Y * 65, 19, "coat", "Dropout")
        a, b = (-0.42, 3.26) if x == rear else (-0.81, 3.33)
        mud = [
            [
                c + V(((354 + 16 * cos(t)) * cos(h), 28 * sin(t), (354 + 16 * cos(t)) * sin(h)))
                for t in np.linspace(-1.41, 1.41, n(10, 6, 4))
            ]
            for h in np.linspace(a, b, n(66, 34, 18))
        ]
        grid("Guard", mud, "coat", False, False)
        for edge in (0, -1):
            tube([row[edge] for row in mud], 2, "steel", "Hem")
        if not shop.level:
            for j in (-1, 1):
                for h in np.linspace(0, tau, 62, endpoint=False):
                    a = c + V((350 * cos(h), 0, 350 * sin(h)))
                    b = c + V((343 * cos(h + 0.034), j * 15, 343 * sin(h + 0.034)))
                    rod(a, b, 0.84, "ink", "Tread", 4)
    # Short brazed lug sockets and rolled shoulders
    for p, q, r in [
        ((-433, 0, 759), (-253, 0, 635), 17),
        ((-404, 0, 851), (-292, 0, 722), 14),
        ((170, 0, 481), (34, 0, 517), 14),
        ((267, 0, 811), (392, 56, 588), 9),
        ((267, 0, 811), (392, -56, 588), 9),
    ]:
        direction = (V(q) - V(p)).normalized()
        turn(
            "Lug",
            p,
            direction,
            [(0, r + 4), (20, r + 3), (35, r + 2), (37, r + 3), (40, r + 3), (42, r)],
            "coat",
            16,
        )
        loop(V(p) + direction * 39, direction, r + 3, 0.83, "brass", 20)
    rod(crank, seat, 15, "coat", "Seat tube")
    rod(seat, seat + V((28, 0, 93)), 12, "bright", "Post")
    rod(seat - Z * 8, seat + Z * 6, 19, "steel", "Clamp")
    screw(seat - Y * 20, -Y, 5)
    rod((-438, 0, 748), (-392, 0, 897), 20, "coat", "Head")
    for a in (748, 760, 888, 897):
        p = V((-438 + (a - 748) * 0.32, 0, a))
        rod(p, p + V((3, 0, 10)), 24, "bright", "Race")
    frame([(-433, 0, 759), (-253, 0, 635), (-121, 0, 458), crank], 17)
    frame([(-404, 0, 851), (-292, 0, 722), (-135, 0, 590), (34, 0, 517), (170, 0, 481)], 14)
    rod((-201, 0, 562), (-176, 0, 620), 10, "coat")
    for s in (-1, 1):
        axle = V((rear, 59 * s, R))
        frame([axle, (392, s * 56, 588), (267, 0, 811)], 9)
        frame([axle, (310, 49 * s, 303), (195, 45 * s, 287), crank], 10)
        frame(
            [
                (front, 59 * s, R),
                (-521, 57 * s, 396),
                (-472, 51 * s, 622),
                (-451, 47 * s, 710),
                (-442, 34 * s, 740),
                (-438, 0, 750),
            ],
            13,
        )
        rod((rear, 61 * s, R), (654, 70 * s, 750), 6, "iron", "Rack stay")
        rod((rear, 61 * s, R), (471, 70 * s, 750), 6, "iron", "Rack stay")
        rod((303, 48 * s, 750), (251, 16 * s, 757), 5, "iron", "Carrier lug")
    tube(
        [
            (308, -72, 750),
            (725, -72, 750),
            (747, -52, 750),
            (747, 52, 750),
            (725, 72, 750),
            (308, 72, 750),
            (297, 55, 750),
            (297, -55, 750),
        ],
        7,
        "iron",
        "Carrier",
        True,
    )
    for x in range(330, 742, 82):
        rod((x, -69, 750), (x, 69, 750), 4, "iron")
    block("Tail", (751, 0, 727), (28, 64, 38), "rubber", 9)
    block("Reflector", (767, 0, 728), (12, 57, 31), "red", 5)
    # Stamped enclosed chain guard with rolled edge
    outline = [(112 + 107 * cos(a), 278 + 107 * sin(a)) for a in np.linspace(pi / 2, 1.5 * pi, 24)] + [
        (rear + 54 * cos(a), 350 + 54 * sin(a)) for a in np.linspace(-pi / 2, pi / 2, 18)
    ]
    grid("Chaincase", [[(x, y, z) for x, z in outline] for y in (57, 93)], "iron")
    tube([(x, 93, z) for x, z in outline], 3, "steel", "Roll", True)
    tube([(119, 94, 347), (311, 94, 359), (560, 94, 375)], 2, "milk")
    rod((rear, -45, 350), (rear, -64, 350), 34, "steel", "Coaster")
    rod((rear, -63, 350), (410, -59, 319), 7, "steel", "Reaction")
    for s in (-1, 1):
        end = crank + V((136 * s, 109 * s, 102 * s))
        rod(crank, crank + Y * 116 * s, 21, "steel", "Spindle")
        rod(crank + Y * 109 * s, end, 12, "bright", "Crank")
        rod(end, end + Y * 98 * s, 7, "steel", "Axle")
        block("Pedal", end + Y * 54 * s, (72, 84, 21), "rubber", 5)
        for h in (-1, 1):
            block("Amber", end + Y * 54 * s + X * 36 * h, (3, 63, 12), "brass", 1)
        frame([(174, 0, 296), (171, 62 * s, 201), (135, s * 156, 10)], 9, "iron")
        rod((135, s * 156, 0), (135, s * 156, 38), 13, "rubber", "Stand toe")
    rod((174, -60, 295), (174, 60, 295), 19, "iron", "Stand hinge")
    # Saddle with cantle, twin rails and springs
    for s in (-1, 1):
        frame([(301, 0, 906), (237, s * 22, 913), (178, s * 18, 932)], 5, "steel")
        frame([(300, 0, 905), (358, s * 51, 889)], 5, "steel")
        tube(
            [
                (355 + 19 * cos(a), s * 51 + 19 * sin(a), 888 + a * 1.52)
                for a in np.linspace(0, 8 * pi, n(72, 40, 18))
            ],
            3.7,
            "bright",
            "Spring",
        )
    seatrows = []
    for x, w, z, h in [
        (155, 14, 939, 7),
        (168, 27, 937, 14),
        (238, 31, 935, 15),
        (300, 70, 939, 26),
        (357, 100, 946, 29),
        (403, 87, 954, 26),
        (415, 49, 953, 20),
    ]:
        seatrows.append([(x, w * cos(a), z + h * sin(a)) for a in angles(n(18, 12, 8))])
    seat_surface = grid("Saddle", seatrows, "leather", sub=n(1, 1, 0))
    graph = shop.bpy.context.evaluated_depsgraph_get()
    seat_surface = seat_surface.evaluated_get(graph)

    # Locate trim on the finished upholstery. The control cage lies outside
    # the smoothed cantle and would leave the ends of the piping in midair.
    def contact(x, z, sign):
        ok, hit, _, _ = seat_surface.ray_cast(V((x, sign * 160, z)), -sign * Y)
        if not ok:
            raise ValueError(f"No seat under fitting at {x}, {z}")
        return hit

    for s in (-1, 1):
        path = []
        for x in np.linspace(163, 407, n(36, 20, 12)):
            z = np.interp(x, [163, 237, 300, 357, 407], [936, 931, 934, 939, 947])
            path.append(contact(x, z, s))
        tube(path, 1.7, "thread", "Piping")
        for x in (340, 354, 368):
            screw(contact(x, 950, s) + Y * s * 0.61, Y * s, 4)
    # Swept cockpit, bell and handbrake
    frame([(-391, 0, 899), (-366, 0, 983), (-406, 0, 1022)], 13, "bright")
    rod((-405, -28, 1022), (-405, 28, 1022), 18, "iron", "Bar clamp")
    for s in (-1, 1):
        frame(
            [(-405, 0, 1022), (-409, s * 122, 1022), (-380, s * 213, 1060), (-300, s * 274, 1068)],
            11,
            "bright",
        )
        a = V((-353, s * 236, 1063))
        v = V((0.86, s * 0.5, 0.04))
        rod(a, a + v * 126, 17, "leather", "Grip")
        for t in (0, 115):
            rod(a + v * t, a + v * (t + 9), 18, "steel", "Ferrule")
        if not shop.level:
            for t in range(11, 114, 8):
                loop(a + v * t, v, 17, 0.62, "worn", 12)
    c = V((-382, -201, 1060))
    rod(c, c + Z * 23, 8, "steel", "Bell post")
    turn("Bell", c + Z * 19, Z, [(0, 28), (6, 28), (15, 24), (21, 15), (23, 3)], "bright")
    screw(c + Z * 45, Z, 4)
    rod(c, c + V((38, 8, 7)), 4, "ink")
    frame([(-367, -223, 1060), (-390, -235, 1054), (-347, -313, 1044), (-318, -325, 1046)], 5, "steel")
    frame(
        [(-395, -234, 1058), (-498, -180, 1046), (-575, -94, 865), (-516, -71, 594), (-537, -67, 406)],
        3.8,
        "rubber",
    )
    rod((front, -66, R), (-537, -67, 406), 6, "bright", "Brake arm")
    rod((front, -56, R), (front, -70, R), 42, "steel", "Drum")
    rod((front, -69, R), (-498, -57, 485), 5, "steel", "Anchor")
    frame([(-448, 0, 733), (-512, 0, 739), (-531, 0, 767)], 5, "steel")
    turn("Lamp", (-484, 0, 777), -X, [(0, 8), (20, 31), (49, 38), (58, 38), (63, 33)], "steel")
    rod((-546, 0, 777), (-553, 0, 777), 32, "milk", "Lens")
    loop((-549, 0, 777), X, 34, 3, "bright")
