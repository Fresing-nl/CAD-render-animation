"""Floor-hinged electronic brake and accelerator. The throttle is always on the right."""

import math

import numpy as np

from ..kit import Door, Model, rbox, tube
from ._trim import finishes, screw


def make(v, style):
    out, doors = [], {}
    compact = v.wide < 0.25
    for brake in (True, False):
        name = "BRAKE" if brake else "ACCELERATOR"
        node = name.lower()
        y = (0.037 if brake else -0.047) if compact else (0.038 if brake else -0.102)
        width = (0.072 if brake else 0.052) if compact else (0.095 if brake else 0.060)
        length = 0.077 if brake else 0.153
        x = 0.074
        pivot = (x, y, 0.032)
        angle = math.radians(24 if brake else 28)
        a, b = math.cos(angle), math.sin(angle)
        tilt = np.array([[a, 0, b], [0, 1, 0], [-b, 0, a]])
        doors[node] = Door(pivot, "y", -15 if brake else -12)
        # Base ends ahead of the mat. The shaft also drives the sealed rotary sender.
        out.append(rbox(name + " MOUNT", "chassis", (0.114, width, 0.006), (0.111, y, 0.003), 0.002, 1))
        out.append(tube(name + " PIN", "steel", [(x, y - width / 2, 0.032), (x, y + width / 2, 0.032)], 0.006, 12))
        for sign in (-1, 1):
            yy = y + sign * (width / 2 - 0.009)
            out.append(rbox(name + " CLEVIS", "castiron", (0.03, 0.012, 0.038), (x, yy, 0.025), 0.005, 1))
            out += screw(name + " BOLT", 0.149, yy, 0.006)
        out.append(tube(name + " SENDER", "black", [(x, y - width / 2 - 0.004, 0.032), (x, y - width / 2 + 0.006, 0.032)], 0.013, 16))
        # Coil on the pin, with one tail against the clevis, the other at the arm.
        turns = np.linspace(0, 6 * math.pi, 43)
        coil = [(x + 0.008 * math.cos(t), y + 0.003 + 0.006 * t / turns[-1], 0.032 + 0.008 * math.sin(t)) for t in turns]
        out.append(tube(name + " RETURN SPRING", "steel", [(x + 0.004, y + 0.003, 0.038), *coil, (x + 0.011, y + 0.012, 0.009)], 0.00085, 6))
        yy = y - width / 2
        out.append(
            tube(
                name + " SENSOR LEAD", "black", [(x + 0.011, yy, 0.032), (x + 0.021, yy, 0.025), (0.122, yy + 0.005, 0.012)], 0.002, 8, spline=2
            )
        )
        out.append(tube(name + " GROMMET", "rubber", [(0.122, yy + 0.005, 0.005), (0.122, yy + 0.005, 0.013)], 0.006, 10))
        # The back of the arm meets the rubber buffer at the end of travel.
        stop = angle + math.radians(-doors[node].far)
        sx = x + 0.040 * math.sin(stop) + 0.0065 * math.cos(stop)
        sz = 0.032 + 0.040 * math.cos(stop) - 0.0065 * math.sin(stop)
        out.append(rbox(name + " STOP", "rubber", (0.014, 0.016, sz - 0.006), (sx + 0.007, y, (sz + 0.006) / 2), 0))
        hub = 0.135 if brake else 0.108
        moving = [
            tube(name + " ARM", "steel", [(0, 0, 0), (0, 0, hub)], 0.0065, 10),
            rbox(name + " SHOE", "alu" if style == "show" else "steel", (0.007, width, length), (-0.007, 0, hub), 0.003, 2),
            rbox(name + " PAD", "rubber", (0.009, width - 0.008, length - 0.007), (-0.015, 0, hub), 0.004, 2),
        ]
        for k in range(6 if brake else 13):
            z = hub - length / 2 + 0.012 + 0.0105 * k
            moving.append(rbox(name + " TREAD", "black" if style != "show" else "alu", (0.003, width - 0.018, 0.0045), (-0.021, 0, z), 0.001, 1))
        for sign in (-1, 1):
            moving.append(rbox(name + " EDGE", v.accent, (0.002, 0.003, length - 0.02), (-0.018, sign * (width / 2 - 0.005), hub), 0.0008, 1))
        out.extend(p.moved(tilt, pivot, node=node) for p in moving)
    return Model(out, doors=doors)


MODULES = finishes(
    "pedals",
    make,
    ("rubber treads", "satin edges", "alloy treads"),
    colours=("grey", "alu", "brass"),
    moving={"brake": "Brake", "accelerator": "Accelerator"},
)
