"""Bicycle parking, street bikes and kick scooters."""

from contextlib import nullcontext

from .. import garden_things as G
from .fittings import DARK, SIDES, foot, street


def stands(d, a):
    style = a["style"]
    if a.id == "cycle_stand":
        for s in SIDES:
            foot(d, s * 0.382, 0, 0.126)
        if style == "hoop":
            d.tube(
                "paint",
                [
                    (-0.382, 0, 0),
                    (-0.382, 0, 0.574),
                    (-0.264, 0, 0.764),
                    (0, 0, 0.833),
                    (0.264, 0, 0.764),
                    (0.382, 0, 0.574),
                    (0.382, 0, 0),
                ],
                0.024,
                spline=4,
            )
        else:
            d.tube(
                "paint",
                [
                    (-0.382, 0, 0),
                    (-0.382, 0, 0.736),
                    (-0.364, 0, 0.803),
                    (-0.294, 0, 0.831),
                    (0.294, 0, 0.831),
                    (0.364, 0, 0.803),
                    (0.382, 0, 0.736),
                    (0.382, 0, 0),
                ],
                0.024,
            )
            if style == "bar":
                d.stick("paint", (-0.382, 0, 0.364), (0.382, 0, 0.364), 0.019)
        return
    for s in SIDES:
        d.stand("zinc", (1.97, 0.055, 0.05), (0, s * 0.199, 0))
        for x in (-0.94, 0.94):
            foot(d, x, s * 0.199, 0.103)
    for i in range(4):
        h = 0.60 if style == "high_low" and i % 2 else 0.374
        for s in SIDES:
            x = (i - 1.5) * 0.46 + s * 0.045
            d.tube(
                "zinc",
                [(x, -0.199, 0.035), (x, -0.18, 0.167), (x, 0.023, h - 0.02), (x, 0.146, h), (x, 0.199, h - 0.085), (x, 0.199, 0.038)],
                0.013,
                spline=2,
            )
            d.bolt("steel", (x, -0.173, 0.05), 0.007)
    if style == "rail":
        for s in SIDES:
            d.stand("paint", (0.043, 0.043, 0.791), (s * 0.922, 0.199, 0.025))
        d.stick("paint", (-0.976, 0.199, 0.812), (0.976, 0.199, 0.812), 0.022)


def bicycle(d, a):
    # Reuse 1015c's wheel, frame and ground-contact solver including its steer angle.
    bike = G.things()["bike"]
    data = G.ask("bike", kind=a["style"], pose=a["pose"], number=a.form)
    bike.draw(d, G.base.Asked(bike, data))


def cycle_size(a):
    data = G.ask("bike", kind=a["style"], pose=a["pose"])
    w = data["size"][0]
    # Include the turned bars and the cargo box, which props up the fallen bike.
    lying = {"town": (1.42, 0.61), "electric": (1.4, 0.56), "sport": (1.08, 0.51), "cargo": (1.33, 0.84), "old": (1.46, 0.61)}
    depth, height = lying[a["style"]] if a["pose"] == "lie" else (0.92, G.info(data).height)
    return {**a, "size": (w + 0.1, depth, height)}


def scooter(d, a):
    lie = a["pose"] == "lie"
    style = a["style"]
    with d.laid(84, (0, 0.54, 0)) if lie else nullcontext():
        for s in SIDES:
            d.wheel(0.112, (s * 0.458, 0, 0.112), w=0.062, hub="paint")
            for j in SIDES:
                d.stick_square("paint", (s * 0.31, 0.044 * j, 0.126), (s * 0.458, 0.044 * j, 0.112), 0.031)
                d.bolt("zinc", (s * 0.458, 0.061 * j, 0.112), 0.012, out="y" if j > 0 else "-y")
        d.box("paint", (0.709, 0.16, 0.069), (0, 0, 0.121), r=0.012)
        d.box("rubber", (0.633, 0.148, 0.014), (0, 0, 0.159))
        if not lie:
            d.stick("steel", (-0.21, -0.064, 0.112), (-0.269, -0.136, 0.008), 0.009)
        d.stick("paint", (0.458, 0, 0.112), (0.292, 0, 1.128), 0.029)
        d.stick("steel", (0.421, 0, 0.32), (0.413, 0, 0.376), 0.039)
        d.stick("paint", (0.294, -0.26, 1.123), (0.294, 0.26, 1.123), 0.015)
        for s in SIDES:
            d.stick("rubber", (0.294, 0.147 * s, 1.123), (0.294, 0.264 * s, 1.123), 0.022)
            d.stick("zinc", (0.294, 0.142 * s, 1.12), (0.253, 0.212 * s, 1.073), 0.008)
        d.tube("rubber", [(0.25, -0.211, 1.072), (0.22, -0.085, 0.942), (0.34, 0, 0.814), (0.415, 0, 0.369)], 0.005, spline=3)
        if style == "electric":
            d.box(DARK, (0.132, 0.065, 0.037), (0.272, 0, 1.141), ry=12)
            d.box("glass", (0.071, 0.058, 0.006), (0.252, 0, 1.164), ry=12)
            d.stick("milk", (0.334, 0, 1.106), (0.35, 0, 1.106), 0.023)
        elif style == "seat":
            d.stick("steel", (-0.241, 0, 0.154), (-0.264, 0, 0.711), 0.022)
            d.soft("leather#272523", (0.233, 0.165, 0.074), (-0.256, 0, 0.734), r=0.034)
        if not d.far:
            d.tube("plastic", [(-0.576, 0, 0.127), (-0.537, 0, 0.209), (-0.456, 0, 0.246), (-0.34, 0, 0.175)], 0.042, flat=0.21, spline=3)
            for i in range(14):
                d.box(DARK, (0.009, 0.105, 0.004), ((i - 6) * 0.037, 0, 0.168))


POSE = {"pose": ("stand", "lie")}
THINGS = (
    street("cycle_stand", stands, (0.9, 0.14, 0.855), "bar hoop plain", clearance=1.86),
    street(
        "cycle_rack",
        stands,
        (2, 0.52, 0.84),
        "rail high_low hoops",
        clearance=1.82,
        tall=lambda a: {"rail": 0.84, "high_low": 0.622, "hoops": 0.399}[a["style"]],
    ),
    street("bicycle", bicycle, (1.95, 0.82, 1.11), "town electric sport old cargo", choices=POSE, fits=cycle_size, forms=3, clearance=0.8),
    street(
        "street_scooter",
        scooter,
        (1.17, 0.54, 1.17),
        "electric seat kick",
        choices=POSE,
        clearance=0.62,
        fits=lambda a: {**a, "size": (1.2, 1.35, 0.54) if a["pose"] == "lie" else (1.17, 0.54, 1.17)},
    ),
)
