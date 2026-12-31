"""Short-throw automatic selector and parking brake on a shared tunnel pedestal."""

import math

from ..kit import TOP, Door, Model, manifold, plate, rbox, revolve, solid, tube
from ._trim import finishes, screw


def make(v, style):
    mat = {"work": "interior", "comfort": "seat", "show": "vinyl"}[style]
    out = [
        rbox("LEVER FLANGE", "rubber", (0.253, 0.145, 0.012), (0, 0, 0.006), 0.005, 2),
        rbox("SELECTOR CONSOLE", mat, (0.214, 0.117, 0.154), (0, 0, 0.089), 0.021, 3, taper=lambda p: p * (1 - p[:, 2:] * [0.62, 0.64, 0])),
        rbox("CONSOLE WELT", v.accent, (0.206, 0.112, 0.006), (0, 0, 0.165), 0.002, 1),
        rbox("SHIFT GATE", "bezel", (0.201, 0.108, 0.012), (0, 0, 0.174), 0.005, 2),
    ]
    for sign in (-1, 1):
        for side in (-1, 1):
            out += screw("CONSOLE SCREW", sign * 0.116, side * 0.059, 0.012)
    doors = {}
    for park in (False, True):
        x = -0.051 if park else 0.048
        name = "PARK" if park else "SELECTOR"
        node = name.lower()
        pivot = (x, 0, 0.198)
        doors[node] = Door(pivot, "y", 13 if park else -14)
        out.append(tube(name + " SPINDLE", "steel", [(x, -0.043, 0.198), (x, 0.043, 0.198)], 0.006, 12))
        for side in (-1, 1):
            out.append(rbox(name + " JOURNAL", "black", (0.031, 0.009, 0.031), (x, side * 0.042, 0.1955), 0.005, 2))
        # Both gaiters stay with the gate. The open throat clears the stem at its stops.
        rings = [
            (0.036, 0.18),
            (0.038, 0.186),
            (0.028, 0.193),
            (0.033, 0.20),
            (0.024, 0.207),
            (0.026, 0.213),
            (0.021, 0.22),
            (0.018, 0.22),
            (0.017, 0.18),
        ]
        out.append(revolve(name + " BOOT", "rubber", rings, 24, "z", closed=True).moved(t=(x, 0, 0)))
        # A bush under the gaiter limits the throw. Allow for the tilted stem's section at the lip.
        limit = math.radians(abs(doors[node].far))
        bore = 0.015 * math.tan(limit) + 0.009 / math.cos(limit) + 0.0001
        bush = [(bore, 0.206), (0.018, 0.206), (0.018, 0.213), (bore, 0.213)]
        out.append(revolve(name + " STOP", "black", bush, 24, "z", closed=True).moved(t=(x, 0, 0)))
        z = 0.327 if park else 0.365
        out.append(tube(name + " STEM", "steel", [pivot, (x, 0, z)], 0.009, 14, node))
        out.append(
            revolve(
                name + " COLLAR",
                v.accent,
                [(0, z - 0.045), (0.014, z - 0.045), (0.016, z - 0.04), (0.016, z - 0.032), (0, z - 0.032)],
                20,
                "z",
                node=node,
            ).moved(t=(x, 0, 0))
        )
        if park:
            grip = rbox("PARK GRIP", "black", (0.044, 0.102, 0.056), (x, 0, z - 0.006), 0.019, 3)
            pocket = rbox("RELEASE POCKET", "black", (0.027, 0.045, 0.014), (x, 0, z + 0.023), 0.001, 1)
            out.append(solid(grip.name, grip.mat, manifold(grip) - manifold(pocket), node=node))
            out.append(rbox("PARK RELEASE", "case_red", (0.026, 0.044, 0.008), (x, 0, z + 0.025), 0.003, 2, "release"))
            doors["release"] = Door((x, 0, z + 0.022), "slide", (0, 0, -0.005), "park")
            for side in (-1, 1):
                out.append(tube("PARK BAND", v.accent, [(x, side * 0.037, z - 0.006), (x, side * 0.041, z - 0.006)], 0.023, 18, node))
        else:
            profile = [(0, -0.04), (0.014, -0.04), (0.019, -0.027), (0.027, -0.014), (0.029, 0.006), (0.026, 0.017), (0.021, 0.022), (0, 0.022)]
            out.append(revolve("SELECTOR GRIP", mat, profile, 24, "z", node=node).moved(t=(x, 0, z)))
            out.append(tube("SELECTOR CAP", "gloss", [(x, 0, z + 0.022), (x, 0, z + 0.024)], 0.018, 24, node))
            # Readable from either seat. Forward is up on the cap.
            letters = (
                (
                    [(0, 0), (7, 0), (7, 4), (6, 5), (4, 5), (3, 4), (3, 3), (0, 5), (0, 3.8), (3, 1.8), (3, 1), (0, 1)],
                    [(4, 1), (6, 1), (6, 4), (4, 4)],
                ),
                ([(0, 0), (7, 0), (7, 1), (2, 4), (7, 4), (7, 5), (0, 5), (0, 4), (5, 1), (0, 1)], []),
                ([(0, 0), (7, 0), (7, 3), (5, 5), (2, 5), (0, 3)], [(1, 1), (6, 1), (6, 2.6), (4.6, 4), (2.4, 4), (1, 2.6)]),
            )
            for k, (glyph, hole) in enumerate(letters):

                def path(points, x=x, k=k):
                    return [(x + (a - 3.5) * 0.001, (1 - k) * 0.009 + (0.0025 - b * 0.001)) for a, b in points]

                out.append(
                    plate("GEAR " + "RND"[k], "white", path(glyph), TOP, z + 0.024, z + 0.0245, node=node, holes=[path(hole)] if hole else [])
                )
    return Model(out, doors=doors)


MODULES = finishes(
    "levers",
    make,
    ("moulded grips", "soft grips", "wrapped grips"),
    colours=("grey", "wood", "brass"),
    moving={"selector": "Drive selector", "park": "Parking brake", "release": "Release button"},
)
