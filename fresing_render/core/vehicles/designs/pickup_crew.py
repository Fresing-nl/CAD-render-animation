"""Kade · crew pickup. Separate front body and bed mounted to common frame rails."""

from .. import car_skin as skin, car_finish, kit, parts
from ..car_frame import Dimensions, design
from ..spec import Size

D = Dimensions(Size(-4.485, 0.865, 1.910, 1.886), 3.27, (1.62, 1.62), 0.394, 0.262, 0.476, True)
CAB = [
    (-2.690, 1.604, 1.276, 0.925, 0.753),
    (-2.620, 1.808, 1.258, 0.946, 0.756),
    (-2.430, 1.866, 1.248, 0.943, 0.760),
    (-1.85, 1.893, 1.213, 0.937, 0.762),
    (-1.24, 1.861, 1.185, 0.940, 0.766),
    (-1.02, 1.745, 1.166, 0.948, 0.783),
    (-0.548, 1.348, 1.149, 0.957, 0.822),
    (-0.406, 1.243, 1.157, 0.960, 0.855),
    (-0.283, 1.224, 1.147, 0.961, 0.857),
    (0.186, 1.198, 1.123, 0.962, 0.851),
    (0.644, 1.145, 1.071, 0.960, 0.837),
    (0.824, 1.106, 1.042, 0.939, 0.829),
    (0.869, 1.053, 0.998, 0.907, 0.811),
]
BOX = [
    (-4.394, 1.410, 1.345, 0.916, 0.833),
    (-4.352, 1.410, 1.345, 0.956, 0.851),
    (-4.037, 1.410, 1.345, 0.956, 0.860),
    (-3.270, 1.410, 1.345, 0.957, 0.860),
    (-2.818, 1.410, 1.345, 0.954, 0.860),
    (-2.724, 1.410, 1.345, 0.921, 0.847),
]
OPENINGS = [
    (
        [(-0.548, 0.481), (-0.548, 1.210), (-1.123, 1.731), (-1.323, 1.795), (-1.61, 1.788), (-1.559, 0.481)],
        [(-0.682, 1.211), (-1.156, 1.677), (-1.318, 1.738), (-1.532, 1.727), (-1.487, 1.229)],
        -0.556,
        (-1.404, 1.093),
    ),
    (
        [(-1.555, 0.481), (-1.602, 1.787), (-2.397, 1.766), (-2.549, 1.201), (-2.549, 0.481)],
        [(-1.657, 1.239), (-1.692, 1.729), (-2.331, 1.712), (-2.426, 1.282)],
        -1.566,
        (-2.357, 1.102),
    ),
]


def bed(m, v):
    s = skin.loft(v, D, BOX)
    box = kit.Model([], skin=s)
    skin.arches(box, v, D, (-D.wheelbase,))
    s.cut(
        "OPEN BED", kit.cutter(kit.rect(-4.313, -0.786, -2.760, 0.786, 0.024), kit.TOP, 1.33, 1.6), "", keep=False
    )
    skin.lamps(box, v, -1, [(0.712, 0.845), (0.892, 0.846), (0.894, 1.311), (0.711, 1.292)], (0.812, 1.108))
    # Vertical blades are mounted to the box, independent of the gate.
    for sign in (-1, 1):
        yz = [(sign * 0.816, z) for z in (0.892, 1.040, 1.223, 1.263)]
        box.parts.append(parts.light_bar(s, "VERTICAL BLADE", yz, 0.026, 0.023, "lens_red", -1))
    car_finish.bed_rails(box, v)
    s.cut(
        "TAILGATE",
        kit.cutter(kit.rect(-0.698, 0.862, 0.698, 1.55, 0.028), kit.FRONT, -4.55, -4.290),
        "body",
        node="gate",
        depth=0.029,
    )
    s.rest("BOX SKIN", "body")
    m.doors["gate"] = kit.Door((-4.393, 0, 0.877), "y", 90.0)
    m.parts.extend(s.parts + box.parts)
    m.lamps.extend(box.lamps)
    m.boxes.append(((1.65, 1.88, 0.97), (-3.553, 0, 0.884)))
    out = m.parts
    # The tubs replace the floor over the tyre crowns at full compression.
    edge = [(-4.308, 0.802), (-3.653, 0.802), (-3.653, 0.620), (-2.887, 0.620), (-2.887, 0.802), (-2.762, 0.802)]
    deck = edge + [(x, -y) for x, y in reversed(edge)]
    out.append(kit.plate("LOAD FLOOR", "black", deck, kit.TOP, 0.832, 0.876, 0.004))
    out.append(kit.rbox("HEADBOARD", "black", (0.044, 1.604, 0.525), (-2.757, 0, 1.125), 0.012))
    out.append(kit.rbox("GATE LINER", "black", (0.044, 1.375, 0.466), (-4.338, 0, 1.161), 0.012, node="gate"))
    out.append(kit.rbox("TAILGATE RELEASE", "black", (0.041, 0.372, 0.099), (-4.393, 0, 1.269), 0.016, node="gate"))
    out.append(kit.rbox("STEP BUMPER", "black", (0.250, 1.856, 0.185), (-4.36, 0, 0.656), 0.051, 3))
    if v.near:
        out.append(kit.rbox("REAR APRON", "black", (0.204, 1.565, 0.186), (-4.307, 0, 0.520), 0.038, 3))
        out.append(kit.rbox("STEP PAD", "gloss", (0.161, 1.693, 0.024), (-4.410, 0, 0.749), 0.01))
        for sign in (-1, 1):
            out.append(
                kit.rbox("BUMPER END", "grey", (0.261, 0.416, 0.198), (-4.37, sign * 0.690, 0.646), 0.052, 3)
            )
            out.append(
                kit.rbox("REFLECTOR", "lens_red", (0.017, 0.178, 0.028), (-4.502, sign * 0.691, 0.635), 0.008, 2)
            )
    out.extend(parts.number_plate((-4.486, 0, 0.653), (-1, 0, 0)))
    for sign in (-1, 1):
        out.append(kit.rbox("BED WALL", "black", (1.54, 0.038, 0.49), (-3.538, sign * 0.803, 1.125), 0.009))
        out.append(kit.rbox("BED CAP", "black", (1.592, 0.120, 0.036), (-3.553, sign * 0.837, 1.40), 0.016))
        out.append(kit.rbox("TUB", "black", (0.852, 0.19, 0.124), (-3.27, sign * 0.707, 0.925), 0.060, 4))
        if v.near:
            for x in (-2.88, -4.17):
                out.append(
                    kit.tube(
                        "LASHING EYE",
                        "steel",
                        [
                            (x - 0.042, sign * 0.785, 0.982),
                            (x - 0.03, sign * 0.739, 0.967),
                            (x + 0.03, sign * 0.739, 0.967),
                            (x + 0.042, sign * 0.785, 0.982),
                        ],
                        0.008,
                    )
                )
            for z in (0.959, 1.064, 1.169, 1.274):
                out.append(kit.rbox("LINER RIB", "dark", (1.480, 0.022, 0.037), (-3.528, sign * 0.784, z), 0.01))
    if v.near:
        for i in range(-8, 9):
            out.append(kit.rbox("BED RIB", "chassis", (1.514, 0.039, 0.014), (-3.53, i * 0.073, 0.882), 0.006))
            out.append(
                kit.rbox("GATE RIB", "chassis", (0.014, 0.039, 0.4), (-4.314, i * 0.073, 1.147), 0.006, node="gate")
            )


def make(v):
    s = skin.loft(v, D, CAB)
    m = kit.Model([], skin=s)
    skin.arches(m, v, D, (0.0,))
    skin.glass(
        s,
        "WINDSCREEN",
        kit.rounded(
            [(-0.418, 0), (-0.523, 0.806), (-1.079, 0.686), (-1.148, 0), (-1.079, -0.686), (-0.523, -0.806)], 0.091
        ),
        kit.TOP,
        (1.18, 2),
    )
    skin.glass(s, "BACK WINDOW", kit.rect(-0.706, 1.308, 0.706, 1.765, 0.075), kit.FRONT, (-2.86, -2.38))
    skin.doors(m, v, D, OPENINGS)
    skin.lamps(
        m,
        v,
        1,
        [
            (0.513, 0.754),
            (0.747, 0.754),
            (0.818, 0.831),
            (0.857, 1.036),
            (0.704, 1.094),
            (0.462, 1.076),
            (0.466, 0.938),
            (0.526, 0.920),
        ],
        (0.586, 0.974),
    )
    skin.nose(
        m,
        v,
        D,
        [(-0.367, 0.636), (0.367, 0.636), (0.488, 0.748), (0.425, 1.059), (-0.425, 1.059), (-0.488, 0.748)],
        [(-0.317, 0.441), (0.317, 0.441), (0.422, 0.551), (-0.422, 0.551)],
        [(-0.397, -0.776), (0.59, -0.701), (0.810, -0.350), (0.810, 0.350), (0.59, 0.701), (-0.397, 0.776)],
        (-0.293, 0, 1.160),
    )
    s.cut("FRONT BUMPER", kit.cutter(kit.rect(0.35, 0, 1.2, 0.614), kit.SIDE, -1.2, 1.2), "black")
    s.rest("CAB SKIN", "body")
    m.parts += s.parts
    bed(m, v)
    for sign in (-1, 1):
        m.parts.append(
            kit.rbox("RUNNING BOARD", "black", (2.088, 0.18, 0.071), (-1.599, sign * 0.938, 0.353), 0.033, 3)
        )
        for x in (-0.81, -2.30):
            m.parts.append(
                kit.rbox("STEP BRACKET", "chassis", (0.084, 0.476, 0.066), (x, sign * 0.702, 0.316), 0.012)
            )
    skin.fittings(m, v, D)
    return m


DESIGN = design("pickup_crew", "Kade · Crew pickup", D, make, "#AC4E29")
