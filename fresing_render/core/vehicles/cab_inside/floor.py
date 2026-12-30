"""Layered pressed pan. The insertion point of a seat remains the finished floor."""

import numpy as np

from ..cab_room import loft
from ..kit import Model, m3, manifold, rbox, rect, solid, tube
from ._trim import finishes, screw


def make(v, style):
    out = []
    profile = [(min(x, v.deep - 0.005), min(w, v.wide / 2) - 0.003) for x, w in v.profile]

    # The low deck also sits over the wheel crown and rear spring brackets.
    # Lead the outer footwell up over them, ending the slope before the seat rail.
    def lift(x):
        return 0.050 * np.clip((v.start - 0.49 - x) / 0.15, 0, 1) if v.rise > 0.14 else 0

    def box(x0, x1, y0, y1, low, high):
        return m3.Manifold.cube((x1 - x0, y1 - y0, high - low)).translate((x0, y0, low))

    # Thin insulation over the high hinge arm, with a continuous steel pan.
    bottom = -v.pan_depth
    for name, mat, low, high in (
        ("FOOT PAN", "chassis", bottom, bottom + 0.003),
        ("FLOOR INSULATION", "dark", bottom + 0.003, -0.006),
        ("FLOOR COVER", "rubber" if style == "work" else "seat", -0.006, 0),
    ):
        rings = []
        for x, w in profile:
            z0, z1 = lift(x) + low, lift(x) + high
            rings.append([(x, -w, z0), (x, w, z0), (x, w, z1), (x, -w, z1)])
        layer = loft(name, mat, rings)
        if v.rise:
            # Fold the pan up round the suspension. Leave the underside open to the chassis.
            # The tunnel is open below, including above the inverter on the low deck.
            edge = v.tunnel_half - 0.016
            shape = manifold(layer) - box(0, v.deep, -edge, edge, -0.05, 0.07)
            for sign in (-1, 1):
                y0, y1 = (0.379, 0.633) if sign > 0 else (-0.633, -0.379)
                end = v.deep - 0.075
                well = box(v.start, end, y0, y1, -0.040, v.rise)
                shape -= well
                if name == "FLOOR COVER":
                    # The tilt arm enters through the back of the well under the seat.
                    shape += well - box(v.start - 0.001, end - 0.006, y0 + 0.006, y1 - 0.006, -0.041, v.rise - 0.006)
                # Access under the seat foot for the damper eye and tilt bearing.
                shape -= box(v.start - 0.325, v.start + 0.002, y0 + 0.012, y1 - 0.012, -0.041, 0.001)
            layer = solid(name, mat, shape)
        out.append(layer)
    for side in (-1, 1):
        suffix = " LEFT" if side > 0 else " RIGHT"
        y = side * abs(v.driver_y)
        x = v.heel_x - 0.071
        # The narrow mat omits the outboard channel, the driver's heel stays in the same place.
        w = 0.17 if v.rise else min(0.43, 2 * (abs(y) - v.tunnel_half - 0.012))
        border = rect(x - 0.120, y - w / 2, x + 0.120, y + w / 2, 0.024, 5)
        out.append(rbox("CLIPPED MAT" + suffix, "rubber" if style == "work" else "seat", (0.24, w, 0.005), (x, y, 0.0025), 0.002, 1))
        out.append(tube("MAT BINDING" + suffix, v.accent, [(a, b, 0.005) for a, b in border], 0.0024, 6, closed=True))
        for k in (-1, 1):
            out += screw("MAT CLIP" + suffix, x - 0.091, y + k * (w / 2 - 0.025), 0.005)
        patch = min(w - 0.024, 0.22)
        out.append(rbox("HEEL PATCH" + suffix, "black", (0.144, patch, 0.003), (x + 0.025, y, 0.0065), 0.001, 1))
        for k in range(12):
            out.append(rbox("HEEL GRIP" + suffix, "rubber", (0.005, patch - 0.016, 0.002), (x - 0.034 + k * 0.0105, y, 0.009), 0.0008, 1))
        lip = [(a, side * (b - 0.005), lift(a) + 0.002) for a, b in profile]
        out.append(tube("PAN TURN UP" + suffix, "seal", lip, 0.005, 8))
        strip = 0.064 if v.rise else 0.082
        sill = min(v.wide / 2, np.interp(x - 0.16, *zip(*profile))) - strip / 2 - (0.012 if v.rise else 0.045)
        out.append(
            rbox("SCUFF PLATE" + suffix, "black" if style == "work" else "alu", (0.43, strip, 0.008), (x - 0.16, side * sill, 0.004), 0.003, 1)
        )
        for k in range(5):
            out.append(rbox("SILL GRIP" + suffix, "rubber", (0.36, 0.006, 0.003), (x - 0.16, side * sill + (k - 2) * 0.013, 0.0095), 0.001, 1))
        for dx in (-0.196, 0.196):
            out += screw("SILL SCREW" + suffix, x - 0.16 + dx, side * sill, 0.008)
        if style == "show":
            for k in range(25):
                out.append(
                    rbox(
                        "MAT STITCH" + suffix,
                        "headliner",
                        (0.005, 0.001, 0.0006),
                        (x - 0.096 + 0.008 * k, y + side * (w / 2 - 0.009), 0.0053),
                        0,
                    )
                )
    return Model(out)


MODULES = finishes(
    "floor",
    make,
    ("rubber mats", "bound carpet", "stitched carpet"),
    ("profile", "tunnel_half", "heel_x", "driver_y", "rise", "pan_depth", "start"),
)
