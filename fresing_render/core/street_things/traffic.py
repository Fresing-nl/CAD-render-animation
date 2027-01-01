"""Posted road information, signal heads and regional lighting."""

import math

from .fittings import (
    BLUE,
    COUNTRIES,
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

REGION = {"country": tuple(COUNTRIES)}
# 1020d profile words. The arm is on +X to match place_street.
ARMS = {
    "NL": "short",
    "BE": "curved",
    "DE": "twin",
    "FR": "bracket",
    "GB": "swept",
    "IE": "swept",
    "DK": "pendant",
    "NO": "pole",
    "SE": "long",
    "ES": "wall",
    "IT": "wall",
    "PT": "pole",
    "PL": "curved",
    "JP": "pole",
    "AU": "outreach",
    "US": "cobra",
    "default": "straight",
}
REACH = {"long": 1.8, "outreach": 1.6, "swept": 1.4, "cobra": 1.6, "pole": 0.66, "short": 0.78}


def sign(d, a):
    country, style = a["country"], a["style"]
    speed, parking = a.id == "speed", a.id == "parking"
    disc = speed and country != "US"
    w = a.w
    h = w if disc or parking else 0.76 if speed else 0.32 if a.id == "direction" else 0.25
    z = a.h - h / 2
    for x in [-w * 0.31, w * 0.31] if style == "twin" else [0]:
        foot(d, x, 0)
        d.stick("zinc", (x, 0, 0), (x, 0, z + h * 0.38), 0.038)
        for dz in (-h * 0.29, h * 0.29):
            if not d.far:
                d.box("alu", (w * (0.36 if style == "twin" else 0.68), 0.028, 0.034), (x, -0.042, z + dz))
                d.box("zinc", (0.104, 0.025, 0.038), (x, 0.041, z + dz))
                for s in SIDES:
                    d.bolt("steel", (x + s * 0.042, 0.054, z + dz), out="y")
    if disc:
        for i, (look, r) in enumerate([("alu", 0.325), (RED, 0.32), (GOLD if country == "SE" else WHITE, 0.26)]):
            button(d, look, 0, -0.055 - i * 0.009, z, r, 0.01, d.n(64, 32, 12))
        ink = BLUE if country == "JP" else DARK
        letters(d, a["limit"], 0, -0.084, z, 0.266, ink)
    else:
        pale = speed or country in ("GB", "IE", "AU", "US") and a.id == "name" or country in ("US", "AU") and parking
        bg = WHITE if pale else GOLD if country in ("DE", "NO", "SE") and a.id == "direction" else BLUE
        if a.id == "direction" and country in ("US", "IE", "AU", "GB", "IT", "JP"):
            bg = "paint#126142"
        ink = DARK if bg in (WHITE, GOLD) else WHITE
        for i, look in enumerate(("alu", bg, ink, bg)):
            k = (0, 0.008, 0.032, 0.048)[i]
            d.box(look, (w - k, 0.009, h - k), (0, -0.06 - 0.008 * i, z), r=0.003)
        if parking:
            letters(d, "P", 0, -0.09, z, 0.399, "paint#126142" if pale else WHITE)
        elif speed:
            letters(d, "SPEED", 0, -0.09, z + 0.237, 0.098, DARK)
            letters(d, "LIMIT", 0, -0.09, z + 0.113, 0.098, DARK)
            letters(d, a["limit"], 0, -0.09, z - 0.141, 0.27, DARK)
        elif a.id == "name":
            letters(d, "ZUNVIA" if country in ("US", "GB", "IE") else "VONZEL", 0, -0.09, z, 0.155, ink)
        else:
            letters(d, "VELNU", -0.13, -0.09, z, 0.161, ink)
            d.plate(
                ink,
                [(-0.13, -0.025), (0.013, -0.025), (0.013, -0.092), (0.13, 0), (0.013, 0.092), (0.013, 0.025), (-0.13, 0.025)],
                0.002,
                (0.4, -0.091, z),
                frame="front",
            )
    if style == "panel":
        d.box(WHITE, (min(w, 0.53), 0.035, 0.16), (0, -0.052, z - h * 0.5 - 0.126))
        letters(d, "08  18", 0, -0.072, z - h * 0.5 - 0.126, 0.076, DARK)
    elif style == "band":
        for i in range(3):
            d.stick(WHITE if i % 2 else RED, (0, 0, 0.33 + 0.17 * i), (0, 0, 0.5 + 0.17 * i), 0.041)


def signals(d, a):
    horizontal = a["style"] == "across" or a["country"] == "JP"
    height = 0.36 if horizontal else 0.96
    width = 1.01 if horizontal else 0.36
    z = a.h - height / 2
    foot(d, w=0.23)
    d.stick("paint", (0, 0, 0), (0, 0, z + 0.11), 0.063)
    d.box(DARK, (width, 0.22, height), (0, -0.15, z), r=0.025)
    if a["style"] == "border":
        d.box(WHITE, (width + 0.1, 0.027, height + 0.1), (0, -0.05, z))
    lenses = (
        ("red", "plastic#fe2116", "plastic#4d1210"),
        ("amber", "plastic#ffb108", "plastic#422c0d"),
        ("green", "plastic#10de68", "plastic#0c3924"),
    )
    for j, (c, active, inactive) in enumerate(lenses):
        x = (1 - j) * 0.315 if horizontal else 0
        h = z if horizontal else z + (1 - j) * 0.306
        lit = a["signal"] == c
        button(d, "rubber", x, -0.255, h, 0.132, 0.026)
        button(d, active if lit else inactive, x, -0.281, h, 0.103, 0.015, d.n(48, 20, 7))
        if not d.far:
            d.grid(
                DARK,
                [[(x + 0.119 * math.cos(t * 0.1), y, h + 0.119 * math.sin(t * 0.1)) for t in range(-3, 36)] for y in (-0.267, -0.448)],
                thick=0.005,
            )
            if d.close:
                for k in range(-8, 9):
                    for l in range(-8, 9):
                        if k * k + l * l < 80:
                            button(d, "glow" if lit else "milk", x + k * 0.011, -0.296, h + l * 0.011, 0.0042 if lit else 0.003, 0.001, 6)
            elif lit:
                for k in range(-3, 4):
                    for l in range(-3, 4):
                        if k * k + l * l < 13:
                            button(d, "glow", x + k * 0.026, -0.296, h + l * 0.026, 0.005, 0.002, 5)
    d.box(GOLD, (0.164, 0.164, 0.25), (0, -0.091, 1.14))
    button(d, DARK, 0, -0.173, 1.16, 0.045, 0.02)
    d.stand("paint", (0.36, 0.26, 0.7), (0.345, 0, 0))
    d.box("zinc", (0.33, 0.016, 0.62), (0.345, -0.133, 0.35))
    hinges(d, 0.18, -0.147, 0.35, 0.6)
    button(d, DARK, 0.46, -0.145, 0.35, 0.016)
    d.tube("rubber", [(0.17, 0, 0.19), (0.114, 0, 0.157), (0.05, 0, 0.21)], 0.024, spline=2)


HEIGHT = {"town": 5.3, "road": 8.0, "old": 3.92, "path": 2.65}


def lamp(d, a):
    arm, kind = ARMS[a["country"]], a["style"]
    h = a.h
    lantern = kind in ("old", "path")
    top = h - (0.68 if lantern else 0.37)
    foot(d, w=0.314)
    d.turned("paint", [(0, 0), (0.14, 0), (0.14, 0.075), (0.113, 0.097), (0.096, 0.72), (0.081, 0.81), (0.044, top), (0, top)])
    d.box("paint", (0.087, 0.012, 0.422), (0, -0.104, 0.411), r=0.005)
    hinges(d, -0.04, -0.11, 0.411, 0.42, 0.005)
    d.bolt("steel", (0.025, -0.111, 0.46), out="-y")
    if lantern:
        n = 6 if kind == "old" else 10
        with d.at((0, 0, top)):
            d.turned("paint", [(0, 0), (0.095, 0), (0.174, 0.081), (0.168, 0.104), (0, 0.105)], n=n)
            d.stick("milk", (0, 0, 0.1), (0, 0, 0.49), 0.143, 0.211, n=n)
            for i in range(n):
                with d.at(rz=360 * i / n):
                    d.stick("paint", (0.147, 0, 0.09), (0.218, 0, 0.496), 0.011)
            d.turned("paint", [(0, 0.49), (0.26, 0.49), (0.255, 0.516), (0.035, 0.618), (0.024, 0.68), (0, 0.68)], n=n)
            d.stick("rubber", (0, 0, -0.07), (0.09, 0, 0.092), 0.012)
        return
    length = REACH.get(arm, 1.04)
    for s in SIDES if arm == "twin" else [1]:
        curve = arm in ("curved", "swept", "cobra")
        pendant = arm == "pendant"
        z = h - (0.05 if pendant else 0.22)
        pts = [(0, 0, top - 0.31), (0.26 * s * length, 0, z - 0.1), (0.62 * s * length, 0, z), (s * length, 0, z)]
        if not curve:
            pts = [(0, 0, top - 0.085), (s * length, 0, z)]
        d.tube("paint", pts, 0.038, spline=4 if curve else 0)
        if arm == "wall":
            d.box("paint", (0.155, 0.146, 0.65), (0, 0, top - 0.312))
            for dz in (0.03, 0.58):
                d.bolt("steel", (0.08, 0, top - dz), 0.014, out="x")
        if arm in ("bracket", "wall", "outreach"):
            d.stick("paint", (0, 0, top - 0.57), (s * length * 0.72, 0, z - 0.072), 0.022)
        x = s * length
        d.tube(
            "rubber",
            [
                (0, -0.044, top - 0.20),
                (s * 0.14, -0.055, top - 0.27),
                (s * 0.26 * length, 0, z - 0.1) if curve else (s * length * 0.25, 0, (top - 0.085) * 0.75 + z * 0.25),
            ],
            0.01,
            spline=3,
        )
        if pendant:
            d.stick("paint", (x, 0, z), (x, 0, z - 0.3), 0.02)
            d.turned("paint", [(0, z - 0.37), (0.29, z - 0.37), (0.28, z - 0.34), (0.046, z - 0.26), (0, z - 0.26)], (x, 0, 0))
            d.ball("milk", 0.14, (x, 0, z - 0.381), squash=0.59)
        elif arm == "cobra":
            d.soft("paint", (0.68, 0.365, 0.216), (x + 0.153, 0, z), r=0.103)
            d.ball("milk", 0.167, (x + 0.264, 0, z - 0.096), squash=0.5)
        else:
            with d.at((x + s * 0.185, 0, z)):
                d.soft("paint", (0.63, 0.286, 0.145), r=0.06)
                d.box("milk", (0.398, 0.21, 0.045), (0.073 * s, 0, -0.073), r=0.018)
                for j in SIDES:
                    d.bolt("steel", (0.23 * s, j * 0.089, 0.071))
                if d.close:
                    for j in range(9):
                        d.box("alu", (0.012, 0.183, 0.026), ((j * 0.023 - 0.22) * s, 0, 0.071))


def light_size(a):
    arm = ARMS[a["country"]]
    reach = REACH.get(arm, 1.04)
    h = HEIGHT[a["style"]]
    return {**a, "size": (0.55 if h < 4 else 2 * (reach + 0.5), 0.58 if arm == "pendant" and h >= 4 else 0.55, h)}


THINGS = (
    street("name", sign, (1.2, 0.19, 2.6), "post twin panel", choices=REGION),
    street("speed", sign, (0.65, 0.19, 2.8), "post twin band", choices={**REGION, "limit": ("30", "50", "80")}),
    street("parking", sign, (0.6, 0.19, 2.6), "post panel twin", choices=REGION),
    street("direction", sign, (1.25, 0.19, 2.6), "post twin panel", choices=REGION),
    street(
        "traffic_light",
        signals,
        (1.13, 0.9, 3.15),
        "border plain across",
        choices={**REGION, "signal": ("red", "amber", "green")},
        tall=lambda a: a.h + (0.05 if a["style"] == "border" else 0),
    ),
    street(
        "lamp",
        lamp,
        (2.56, 0.55, 5.3),
        "town road old path",
        choices=REGION,
        fits=light_size,
        tall=lambda a: a.h if a["style"] in ("path", "old") else a.h - {"pendant": 0.012, "cobra": 0.112}.get(ARMS[a["country"]], 0.136),
    ),
)
