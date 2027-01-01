"""Tyres, rack and restraints. Body coordinates in metres, d positive towards the rear."""

from math import cos, sin, tau

import numpy as np

from . import kit

BEAD = 0.2286  # 18 inch seat
GROOVE = 0.006
PITCHES = 32


def shoulder(b, d, y, z, r, h, axis, node):
    """Segmented lands. The gaps between adjacent trapezoids open onto the lower carcass."""
    angles = np.arange(PITCHES) * tau / PITCHES
    blocks = []
    for side in (-1, 1):
        for radius, offset, lead in ((r - 0.006, 0.048, 0.0), (r, 0.048, 0.0), (r, h - 0.025, 0.045), (r - 0.006, h - 0.017, 0.045)):
            for a in (angles + lead, angles + lead + 0.17):
                blocks.append(np.stack([radius * np.cos(a), np.full_like(a, side * offset), radius * np.sin(a)], 1))
    vertices = np.stack(blocks, 1).reshape(-1, 3)
    faces = []
    for i in range(0, 8, 2):
        j = (i + 2) % 8
        faces.extend([(i, j, j + 1), (i, j + 1, i + 1)])
    faces.extend([(0, 4, 2), (0, 6, 4), (1, 3, 5), (1, 5, 7)])
    # Give both shoulders outward normals, including after changing the axle.
    faces = np.array(faces)
    for k in (0, 8):
        v = vertices[faces + k]
        if (np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]) * v[:, 0]).sum() < 0:
            faces = faces[:, ::-1]
        t = (faces[None, :, :] + np.arange(PITCHES)[:, None, None] * 16 + k).reshape(-1, 3)
        if k == 0:
            triangles = t
        else:
            triangles = np.concatenate((triangles, t))
    if axis == "x":
        vertices = vertices[:, [1, 0, 2]] * [1, -1, 1]
    b.put(kit.part("TREAD BLOCK", "rubber", vertices + [-d, y, z], triangles, 35, node))


def wheel(b, name, d, y, z, r=0.33, w=0.24, rim="rim", axis="y", node="body", face=1):
    """Turn a hollow tyre, channel rim and hub. The visible spoke face points outwards."""
    if not b.v.close:

        def ends(o):
            return [(d, y - o, z), (d, y + o, z)] if axis == "y" else [(d - o, y, z), (d + o, y, z)]

        b.rod(name, "rubber", ends(w / 2), r, 9, node=node)
        if b.near:
            b.rod(name + " RIM", rim, ends(w / 2 + 0.006), r * 0.66, 4, node=node)
        return

    # Along the axle, then two directions in its plane. Every fitting follows the moving deck.
    def point(a, u, v):
        return (d + u, y + face * a, z + v) if axis == "y" else (d + face * a, y + u, z + v)

    def spin(label, mat, profile, n):
        p = kit.revolve(label, mat, [(rad, a * face * (-1 if axis == "x" else 1)) for rad, a in profile], n, axis, node=node, closed=True)
        b.put(p.moved(t=(-d, y, z)))

    h = w * 0.5
    # Crown with two drainage channels, rolled shoulders, bulged sidewalls and bead seats.
    side = [(BEAD, h - 0.016), (0.264, h), (r - 0.020, h - 0.006), (r - GROOVE, h - 0.016), (r - GROOVE, 0.033), (r, 0.029)]
    spin(name, "rubber", side + [(u, -a) for u, a in reversed(side)] + [(r - 0.025, -0.064), (r - 0.025, 0.064)], 32)
    shoulder(b, d, y, z, r, h, axis, node)
    spin("BEAD RIB", "rubber", [(0.255, h - 0.004), (0.259, h + 0.001), (0.263, h - 0.001)], 24)
    spin(name + " RIM", rim, [(0.219, -h + 0.014), (0.219, h - 0.012), (0.235, h - 0.012), (BEAD, h - 0.023), (BEAD, -h + 0.014)], 32)
    spin("WHEEL CENTRE", "steel", [(0.033, 0.018), (0.077, 0.018), (0.077, 0.054), (0.033, 0.054)], 16)
    for k in range(5):
        a = tau * k / 5 + d * 1.8
        c, s = cos(a), sin(a)
        # Tapered, dished spokes split towards the outer lip.
        for sign in (-1, 1):
            b.rod(
                "RIM SPOKE",
                rim,
                [point(0.039, 0.065 * c, 0.065 * s), point(h - 0.032, 0.216 * c - sign * 0.045 * s, 0.216 * s + sign * 0.045 * c)],
                (0.024, 0.015),
                5,
                node=node,
            )
        b.rod("LUG SEAT", "dark", [point(l, 0.055 * c, 0.055 * s) for l in (0.053, 0.059)], 0.016, 8, node=node)
        b.rod("WHEEL NUT", "chrome", [point(l, 0.055 * c, 0.055 * s) for l in (0.052, 0.070)], 0.011, 6, node=node)
    b.rod("VALVE STEM", "black", [point(h - 0.029, 0.221, 0), point(h - 0.001, 0.206, 0)], 0.006, 6, node=node)
    b.rod("BALANCE WEIGHT", "galv", [point(h - 0.018, -0.219, u) for u in (-0.023, 0.023)], 0.008, 5, node=node)


def ratchet(b, d, y, z, node="body", wall=False):
    """A pair of stamped cheeks, winding barrel, pawl and handle. Belt runs along d."""
    if not b.v.close:
        return
    kw = dict(node=node, both=wall)

    def pos(x, across, up):
        return (d + x, y - up, z + across) if wall else (d + x, y + across, z + up)

    def block(label, mat, a, e):
        b.box(label, mat, *zip(pos(*a), pos(*e)), 0, seg=0, **kw)

    for s in (-1, 1):
        block("STRAP RATCHET", "galv", (-0.060, s * 0.027, -0.004), (0.052, s * 0.031, 0.024))
        b.rod("RATCHET LEVER", "steel", [pos(-0.022, s * 0.034, 0.012), pos(0.069, s * 0.034, 0.042)], 0.006, 5, **kw)
    for x, h, r, mat in ((-0.022, 0.012, 0.015, "galv"), (0.042, 0.010, 0.006, "chrome"), (0.066, 0.041, 0.009, "black")):
        b.rod("RATCHET PIN", mat, [pos(x, u, h) for u in (-0.041, 0.041)], r, 8, **kw)
    block("RATCHET PAWL", "steel", (-0.009, -0.026, 0.014), (0.018, 0.026, 0.020))


def rack(b, a, e, y, z, floor, r):
    """Two rails take the weight, the web holds the wheels against the rear stops."""
    if not b.v.close:
        return
    for d, s in ((a, 1), (e, -1)):
        for w in (y - 0.02, y - 2 * r + 0.02):
            b.box("RACK FOOT", "galv", (d - 0.034, d + 0.034), (w - 0.02, w + 0.02), (floor, floor + 0.009), 0, both=True)
            b.rod("RACK BOLT", "steel", [(d + s * 0.026, w, floor + 0.008), (d + s * 0.026, w, floor + 0.018)], 0.007, 6, both=True)
        b.run("RACK GUSSET", "galv", [(y - 0.042, z + 0.09), (y - 0.042, z + 0.23), (y - 0.18, z + 0.09)], d - 0.004, d + 0.004, both=True)
        b.box("RACK TIE", "alu", (d - 0.012, d + 0.012), (y - 2 * r + 0.02, y - 0.02), (z + 0.715, z + 0.74), 0, both=True)
        b.rod("RACK BRACE", "alu", [(d, y - 0.02, z + 0.43), (d, y - 0.305, z + 0.72)], 0.011, 6, both=True)
    ratchet(b, e - 0.145, y - 2 * r - 0.005, z + r + 0.0375, wall=True)


def preserve_tread(parts, limit):
    """Thin the rest first. The ordinary simplifier fills the 6 mm drainage grooves."""
    if kit.triangles(parts) <= limit:
        return parts
    protected = {"RACK TYRE", "CAR WHEEL", "TREAD BLOCK", "CAR WHEEL RIM", "RACK TYRE RIM"}
    wheels = [p for p in parts if p.name in protected]
    if not wheels:
        return parts
    rest = [p for p in parts if p.name not in protected]
    simplified = iter(kit.within(rest, limit - kit.triangles(wheels)))
    return [p if p.name in protected else next(simplified) for p in parts]


def anchor(b, x, w, z, side, node):
    """Web anchor on a pin through a punched anchor plate."""
    b.put(
        kit.plate(
            "STRAP FOOT",
            "steel",
            kit.rect(-x - 0.039, w - 0.031, -x + 0.039, w + 0.031, 0),
            kit.TOP,
            z - 0.005,
            z + 0.014,
            holes=[kit.rect(-x - 0.022, w - 0.018, -x + 0.022, w + 0.018, 0)],
            node=node,
        )
    )
    b.rod(
        "STRAP CLEVIS",
        "galv",
        [(x + side * u, w, z + h) for u, h in ((0.009, -0.005), (0.009, 0.027), (-0.012, 0.03), (-0.027, 0.013))],
        0.006,
        6,
        node=node,
    )
