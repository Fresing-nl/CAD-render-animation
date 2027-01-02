"""Full, air-operated discs. Wheel coordinates for the encoder, truck
coordinates for the two pads, adjuster, carrier, cylinder and ABS pickup.
"""

import numpy as np

from ..kit import revolve, tube
from . import _steel as S
from ._steel import rbox
from .springs import pin_y


def rotor(v):
    # The single wheel has a dished centre. Set the disc farther into
    # that dish, leaving the kingpin and both arms behind its encoder.
    # The smaller barrel needs room above the caliper spring too.
    return min(v.rim_r * 0.74, v.rim_r - 0.079), v.tyre_w * 0.41 - 0.268 if v.twin else -0.056


def rotating(out, k, d):
    # The pot rotates under the fixed sensor. Leave a dark slot between
    # teeth rather than a solid contrasting stripe.
    from .wheel import turns

    r = 0.132 * k
    out.extend(
        [
            revolve(
                "PULSE RING",
                "steel",
                [(r - 0.009, d - 0.044), (r, d - 0.044), (r, d - 0.050), (r - 0.009, d - 0.050)],
                48,
                closed=True,
            ),
            turns(rbox("ENCODER TOOTH", "zinc", (0.005, 0.007, 0.006), (r - 0.002, d - 0.053, 0), 0, 0), 48),
        ]
    )


def caliper(b, v, s, node, R, m, lever):
    k = v.rim_r / 0.2858
    radius, d = rotor(v)
    face = v.track + d
    z = v.axle_z

    def at(r, y, t):
        return np.array([0, s * face, z]) + R @ np.array([r, s * y, t])

    def block(name, mat, size, r, y, t, bevel=0.004):
        b.add(rbox(name, mat, size, (0, 0, 0), bevel, 2, node).moved(R, at(r, y, t)))

    # Fit the pad between the encoder and the outside edge of the disc.
    inside = 0.132 * k + 0.005
    width = min(0.048, radius - inside - 0.009)
    centre_r = radius - 0.009 - width / 2
    for sign, y in ((-1, -0.045), (1, 0.0)):
        block("BRAKE PAD", "dark", (width, 0.011, 0.115 * k), centre_r, y + sign * 0.007, 0)
        block("PAD BACK", "steel", (width + 0.006, 0.006, 0.14 * k), centre_r, y + sign * 0.0155, 0, 0.002)
        block(
            "BRAKE CALIPER",
            "castiron",
            (radius + 0.008 - inside, 0.030, 0.175 * k),
            (radius + 0.008 + inside) / 2,
            y + sign * 0.034,
            0,
            0.007,
        )
    # Open inspection window over the retainer. Nothing crosses the swept disc.
    for q in (-0.058 * k, 0.058 * k):
        block("CALIPER BRIDGE", "castiron", (0.016, 0.129, 0.039), radius + 0.011, -0.023, q, 0.009)
        block("PAD SPRING", "zinc", (0.005, 0.10, 0.011), radius + 0.020, -0.023, q, 0.001)
        a = at(centre_r, -0.118, q)
        b.add(
            S.turned("SLIDE PIN", "zinc", [(0, 0), (0.011, 0), (0.011, 0.059), (0, 0.059)], a, a + [0, s, 0], 10, node=node)
        )
        block("CALIPER CARRIER", "castiron", (0.048, 0.043, 0.045), centre_r - 0.018, -0.092, q)
    block("PAD RETAINER", "steel", (0.007, 0.027, 0.145 * k), radius + 0.024, -0.023, 0, 0.002)
    centre = at(centre_r, -0.093, 0)
    b.add(
        tube("INTERNAL SLACK ADJUSTER", "steel", [lever, centre], 0.026, 12, node),
        rbox("ADJUSTER CASE", "castiron", (0.082, 0.051, 0.092), centre - [0, s * 0.011, 0], 0.012, 2, node),
        *S.brake_cylinder(lever, (0, -s, 0), not v.lead, node, True, 18, 0.92),
    )
    # A two millimetre sensing gap to the face of the toothed ring.
    head = np.array([0.130 * k, s * (face - 0.0585), z])
    end = head - [0, s * 0.035, 0]
    pickup = (0.090, s * (pin_y(v) + 0.01 if v.steered else m[1] * s - 0.08), z + 0.015)
    b.add(
        tube("ABS PICKUP", "black", [head, end], 0.009, 10, node),
        tube("PICKUP TAIL", "rubber", [end, pickup], 0.005, 8, node),
        rbox("SENSOR CLIP", "steel", (0.050, 0.012, 0.030), end - [0.016, 0, 0], 0.003, 1, node),
        S.bolts("SENSOR SCREW", "zinc", [end - [0.031, 0, 0]], (0, -s, 0), 0.011, 0.008, node),
    )
