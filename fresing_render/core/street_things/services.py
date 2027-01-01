"""Equipment at the kerb. Controls and access doors face the clear strip."""

import math

from .fittings import (
    BLUE,
    DARK,
    GOLD,
    RED,
    SIDES,
    WHITE,
    button,
    foot,
    hinges,
    letters,
    street,
)


def keypad(d, y, z):
    if d.far:
        return
    d.box(DARK, (0.194, 0.024, 0.153), (0, y, z))
    d.box("glass", (0.174, 0.008, 0.115), (0, y - 0.016, z + 0.006))
    letters(d, "2 40", 0, y - 0.014, z, 0.041, "plastic#abe4b4")
    d.box("plastic#abe4b4", (0.01, 0.003, 0.01), (-0.019, y - 0.016, z - 0.015))
    for j in range(3):
        for i in range(-1, 2):
            d.box("alu" if i != 1 else "plastic#548456", (0.029, 0.012, 0.021), (i * 0.038, y, z - 0.11 - j * 0.03))
    d.box("rubber", (0.113, 0.012, 0.013), (0, y, z - 0.223))


def meter(d, a):
    style = a["style"]
    short = a.id == "parking_meter"
    z = a.h - 0.26 if short else 1.31
    foot(d, w=0.2 if short else 0.34)
    if short:
        d.stick("zinc", (0, 0, 0), (0, 0, z), 0.038)
        d.box("paint", (0.272, 0.174, 0.385), (0, 0, z - 0.071), r=0.032)
        if style == "dial":
            button(d, "paint", 0, 0.088, z + 0.118, 0.142, 0.178, 32)
            button(d, DARK, 0, -0.091, z + 0.118, 0.116, 0.012, 32)
            for i in range(-6, 7):
                t = i * 0.22
                d.box(WHITE, (0.006, 0.002, 0.022), (0.096 * math.sin(t), -0.105, z + 0.118 + 0.096 * math.cos(t)), ry=math.degrees(t))
            d.stick_square(RED, (0, -0.109, z + 0.118), (0.04, -0.109, z + 0.179), 0.006)
            button(d, "glass", 0, -0.11, z + 0.118, 0.115, 0.004, 32)
            d.box("rubber", (0.085, 0.01, 0.012), (0, -0.09, z - 0.042))
        else:
            d.box("paint", (0.27, 0.18, 0.16), (0, 0, z + 0.174), rx=6 if style == "tilt" else 0)
            keypad(d, -0.092, z + 0.123)
        button(d, "steel", 0, -0.089, z - 0.18, 0.065, 0.016)
        button(d, "rubber", 0, -0.106, z - 0.18, 0.011)
        hinges(d, -0.13, -0.084, z - 0.095, 0.22, 0.006)
        return
    d.stand("paint", (0.402, 0.312, 1.64), r=0.022)
    d.stand("steel", (0.421, 0.33, 0.111))
    d.box(BLUE, (0.41, 0.331, 0.24), (0, 0, 1.535))
    letters(d, "P", 0, -0.168, 1.524, 0.18)
    d.box("alu", (0.327, 0.015, 0.59), (0, -0.16, 1.102))
    keypad(d, -0.17, z - 0.037)
    d.box(DARK, (0.235, 0.036, 0.078), (0, -0.176, 0.929))
    d.box("alu", (0.243, 0.079, 0.014), (0, -0.196, 0.884))
    hinges(d, -0.191, -0.16, 0.437, 0.6)
    d.box("paint", (0.366, 0.016, 0.602), (0, -0.161, 0.443))
    button(d, "chrome", 0.132, -0.173, 0.467, 0.018)
    if style == "solar":
        d.box(DARK, (0.446, 0.444, 0.045), (0, 0, 1.7), rx=9)
        for i in range(8):
            d.box("alu", (0.004, 0.431, 0.004), (0.05 * i - 0.18, -0.004, 1.723), rx=9)
        d.stand("zinc", (0.16, 0.15, 0.07), (0, 0, 1.64))
    elif style == "hood":
        d.box("paint", (0.443, 0.414, 0.048), (0, -0.025, 1.67), rx=6)
    else:
        d.box("milk", (0.412, 0.33, 0.042), (0, 0, 1.674))


def cabinet(d, a):
    w, dep, h = a.w, a.d, a.h
    y = -dep / 2 + 0.033
    d.stand("concrete", (w - 0.05, dep - 0.046, 0.117))
    d.stand("paint", (w - 0.037, dep - 0.078, h - 0.163), (0, 0, 0.112))
    if a["style"] == "ridge":
        for s in SIDES:
            d.box("paint", (w, dep * 0.51, 0.029), (0, s * dep * 0.25, h - 0.052), rx=-s * 17)
    else:
        d.box("paint", (w, dep, 0.045), (0, 0, h - 0.024))
    count = {"single": 1, "double": 2, "ridge": 3}[a["style"]]
    pitch = (w - 0.074) / count
    for i in range(count):
        x = (i - (count - 1) * 0.5) * pitch
        d.box("paint", (pitch - 0.009, 0.024, h - 0.216), (x, y, h / 2 + 0.034))
        hinges(d, x - pitch * 0.5 + 0.013, y - 0.009, h / 2, h - 0.2, 0.009)
        if d.far:
            continue
        button(d, "steel", x + pitch * 0.5 - 0.046, y - 0.012, 0.58, 0.019)
        d.box(DARK, (0.005, 0.004, 0.015), (x + pitch * 0.5 - 0.046, y - 0.023, 0.58))
        for j in range(6):
            d.box(DARK, (pitch * 0.65, 0.006, 0.009), (x, y - 0.012, 0.211 + j * 0.023))
            d.box("paint", (pitch * 0.68, 0.017, 0.007), (x, y - 0.019, 0.22 + j * 0.023), rx=16)
        if a.id == "electric_cabinet":
            d.plate(GOLD, [(-0.064, -0.041), (0.064, -0.041), (0, 0.065)], 0.003, (x, y - 0.014, 0.803), "front")
            d.plate(
                DARK,
                [(-0.001, 0.031), (-0.019, -0.008), (0, -0.008), (-0.008, -0.034), (0.019, 0.007), (0.003, 0.007), (0.013, 0.031)],
                0.002,
                (x, y - 0.017, 0.803),
                "front",
            )
        else:
            d.box(WHITE, (0.13, 0.003, 0.055), (x, y - 0.014, 0.76))
            letters(d, "7F", x, y - 0.017, 0.76, 0.038, DARK)


def postbox(d, a):
    pillar = a["style"] == "pillar"
    if pillar:
        d.turned(
            "paint",
            [(0, 0), (0.264, 0), (0.264, 0.12), (0.219, 0.145), (0.219, 1.15), (0.27, 1.163), (0.27, 1.2), (0.18, 1.25), (0, 1.255)],
        )
        y = -0.223
    else:
        y = -0.218
        for x in (-0.185, 0.185):
            foot(d, x, 0, 0.12)
            d.stand("paint", (0.061, 0.32, 0.5), (x, 0, 0))
        d.box("paint", (0.51, 0.43, 0.78), (0, 0, 0.776), r=0.02)
        if a["style"] == "arch":
            button(d, "paint", 0, 0.215, 1.014, 0.253, 0.43, 40)
        else:
            d.box("paint", (0.536, 0.458, 0.087), (0, 0, 1.194), rx=5)
    d.box("paint", (0.353, 0.066, 0.148), (0, y + 0.016, 1.035))
    d.box("rubber", (0.307, 0.013, 0.067), (0, y - 0.021, 1.031))
    d.box("paint", (0.353, 0.116, 0.024), (0, y - 0.044, 1.103), rx=13)
    d.box("paint", (0.302, 0.091, 0.408), (0, y + 0.021, 0.698))
    hinges(d, -0.14, y - 0.023, 0.698, 0.408)
    button(d, "zinc", 0.111, y - 0.026, 0.67, 0.018)
    d.box(WHITE, (0.182, 0.005, 0.129), (0, y - 0.028, 0.785))
    letters(d, "17 00", 0, y - 0.032, 0.79, 0.036, DARK)


def hydrant(d, a):
    tall = a["style"] == "fluted"
    d.turned(
        "paint",
        [
            (0, 0),
            (0.146, 0),
            (0.146, 0.041),
            (0.093, 0.056),
            (0.093, 0.427),
            (0.121, 0.452),
            (0.121, 0.475),
            (0.105, 0.483),
            (0.105, 0.78),
            (0.136, 0.791),
            (0.136, 0.823),
            (0.108, 0.873),
            (0.039, 0.893),
            (0, 0.893),
        ],
    )
    d.stick("steel", (0, 0, 0.88), (0, 0, 0.949), 0.042, n=5)
    for i in range(10):
        with d.at(rz=36 * i):
            d.bolt("steel", (0.119, 0, 0.042), 0.012)
            d.bolt("zinc", (0.12, 0, 0.827), 0.009)
            if tall:
                d.stick("paint", (0.092, 0, 0.071), (0.092, 0, 0.437), 0.009)
    for angle in (-90, 0, 90) if a["style"] == "triple" else (-90, 90):
        with d.at(rz=angle):
            button(d, "paint", 0, -0.05, 0.633, 0.067, 0.135)
            button(d, "alu", 0, -0.18, 0.633, 0.083, 0.045)
            button(d, "paint", 0, -0.225, 0.633, 0.068, 0.018, 12)
            button(d, "steel", 0, -0.24, 0.633, 0.027, 0.029, 5)
            if not d.far:
                # Continuous retaining wire between the outlet and its cap.
                d.tube("steel", [(0, -0.107 - 0.134 * i / 24, 0.577 - 0.178 * math.sin(math.pi * i / 24)) for i in range(25)], 0.003)
                for y in (-0.107, -0.241):
                    d.stick("zinc", (0, y, 0.567), (0, y, 0.59), 0.007)


def charger(d, a):
    twin = a["style"] == "twin"
    foot(d, w=0.31)
    d.stand("paint", (0.325, 0.245, 1.406), r=0.039)
    d.box("milk", (0.33, 0.249, 0.048), (0, 0, 1.424))
    d.box(DARK, (0.29, 0.032, 0.537), (0, -0.126, 1.103), r=0.012)
    keypad(d, -0.148, 1.254)
    if a["style"] == "visor":
        d.box("paint", (0.39, 0.363, 0.042), (0, -0.04, 1.43))
    for side in SIDES if twin else [1]:
        with d.at(rz=side * 90):
            button(d, "rubber", 0, -0.154, 1.24, 0.064, 0.05)
            d.stick("plastic#31363b", (0, -0.19, 1.24), (0, -0.304, 1.119), 0.035)
            d.stick("rubber", (0, -0.295, 1.136), (0, -0.298, 1.041), 0.022)
            d.tube(
                "rubber",
                [
                    (0, -0.298, 1.052),
                    (0.039, -0.319, 0.77),
                    (0.05, -0.319, 0.308),
                    (0.01, -0.297, 0.14),
                    (-0.079, -0.235, 0.173),
                    (-0.083, -0.22, 0.545),
                    (-0.08, -0.216, 0.792),
                    (-0.08, -0.16, 0.858),
                ],
                0.013,
                spline=4,
            )
            button(d, "steel", -0.08, -0.16, 0.858, 0.022, 0.033)


THINGS = (
    street("parking_meter", meter, (0.29, 0.23, 1.47), "dial card tilt", clearance=0.72),
    street(
        "pay_post", meter, (0.46, 0.51, 1.7), "hood solar beacon", clearance=1.1, tall=lambda a: 1.76 if a["style"] == "solar" else 1.72
    ),
    street("electric_cabinet", cabinet, (1.05, 0.36, 1.22), "double ridge single", "light_grey sage grey", 1.1),
    street("phone_cabinet", cabinet, (0.78, 0.32, 1.04), "single double ridge", "sage grey", 0.84),
    street("letter_box", postbox, (0.55, 0.65, 1.26), "arch pillar cap", "red yellow navy", 0.87),
    street("hydrant", hydrant, (0.55, 0.55, 0.95), "triple fluted double", "red yellow dark_green", 1.1),
    street("charge_post", charger, (0.7, 0.45, 1.45), "single twin visor", "white teal navy", 1.2),
)
