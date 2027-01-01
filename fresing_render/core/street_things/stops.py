"""Seats, passenger shelters, stop furniture and announcement cases."""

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


def bench(d, a):
    style = a["style"]
    back = style not in ("block", "sleeper")
    timber = "wood#b48150" if style != "slim" else "wood#876144"
    if style == "block":
        d.stand("concrete", (1.55, 0.46, 0.32))
        d.box("stone", (1.8, 0.57, 0.13), (0, 0, 0.385), r=0.018)
        return
    slats = {"slim": 10, "sleeper": 3, "cast": 6}.get(style, 5)
    thick = 0.085 if style == "sleeper" else 0.038
    for s in SIDES:
        x = s * 0.666
        if style in ("slab", "sleeper"):
            d.stand("concrete", (0.18, 0.49, 0.45 - thick), (x, -0.03, 0), r=0.012)
        else:
            for j in SIDES:
                foot(d, x, j * 0.19 - 0.032, 0.105)
                d.stick_square("paint", (x, j * 0.19 - 0.032, 0.01), (x, j * (0.07 if style == "cast" else 0.17) - 0.03, 0.39), 0.055)
            d.box("paint", (0.065, 0.51, 0.05), (x, -0.03, 0.39))
        if back:
            d.stick_square("paint", (x, 0.174, 0.36), (x, 0.264, 0.86), (0.044, 0.052))
        if style in ("cast", "arms"):
            d.tube("paint", [(x, -0.21, 0.4), (x, -0.23, 0.6), (x, -0.19, 0.665), (x, 0.22, 0.665)], 0.022, spline=3)
            if style == "cast":
                d.tube("paint", [(x, -0.17, 0.45), (x, 0.025, 0.57), (x, 0.055, 0.524), (x, 0.023, 0.51)], 0.014, spline=3)
    for i in range(slats):
        y = -0.28 + (i + 0.5) * 0.49 / slats
        d.box(timber, (1.8, 0.49 / slats - 0.009, thick), (0, y, 0.45 - thick / 2), r=0.005)
        for s in SIDES:
            d.bolt("steel", (s * 0.666, y, 0.45))
    if back:
        count = 6 if style in ("cast", "slim") else 3
        with d.at((0, 0.16, 0.465), rx=-10):
            for i in range(count):
                z = (i + 0.5) * 0.41 / count
                d.box(timber, (1.8, 0.035, 0.41 / count - 0.012), (0, 0, z))
                for s in SIDES:
                    d.bolt("steel", (s * 0.666, -0.018, z), out="-y")


def flag(d, style, country, tram):
    disc = style == "disc" or (style == "panel" and country in ("DE", "IE", "JP"))
    tall = style == "blade" or (country == "IT" and style == "panel")
    face = GOLD if country in ("DE", "DK") else RED if tram else BLUE
    h = 0.60 if tall else 0.31 if country == "US" and not disc else 0.4
    z = 2.7 - h / 2
    d.stick("zinc", (0, 0, 0), (0, 0, z + 0.10), 0.038)
    foot(d)
    if disc:
        button(d, face, 0, -0.024, z, 0.2, 0.042, d.n(64, 32, 10))
    else:
        d.box(face, (0.4, 0.046, h), (0, -0.054, z), r=0.014)
    letters(d, "H" if country == "DE" else "T7" if tram else "B4", 0, -0.067 if disc else -0.078, z, 0.17, DARK if face == GOLD else WHITE)
    if country in ("BE", "GB", "FR", "PT"):
        with d.at((0, -0.063, 1.52)):
            case(d, "times")
    if style == "blade":
        d.box(WHITE, (0.335, 0.003, 0.04), (0, -0.078, z - 0.206))
    if not d.far:
        for dz in (-0.11, 0.11):
            d.box("alu", (0.27, 0.034, 0.032), (0, -0.016, z + dz))
            d.bolt("steel", (0, 0.038, z + dz), out="y")


def case(d, style):
    d.box("paint", (0.42, 0.065, 0.6))
    if d.far:
        return
    d.box(WHITE, (0.369, 0.004, 0.54), (0, -0.034, 0))
    d.box(BLUE, (0.35, 0.003, 0.061), (0, -0.037, 0.226))
    letters(d, "ZUNVA", 0, -0.04, 0.225, 0.044)
    if style == "map":
        for i in range(3):
            x = -0.14 + i * 0.085
            d.tube(
                (RED, BLUE, GOLD)[i],
                [(x, -0.04, -0.23), (x, -0.04, 0.05 - i * 0.08), (x + 0.095, -0.04, 0.14 - i * 0.08), (x + 0.095, -0.04, 0.18)],
                0.005,
            )
            for z in (-0.19, -0.13):
                button(d, DARK, x, -0.045, z, 0.011, 0.002)
    else:
        for i in range(d.n(19, 10)):
            z = 0.15 - i * d.n(0.021, 0.04)
            for x in (-0.09, 0.09):
                d.box(BLUE if i % 6 == 0 else DARK, (0.14 - i % 3 * 0.009, 0.002, 0.005), (x, -0.038, z), r=0)
                if d.close:
                    for j in range(5):
                        d.box(WHITE, (0.006, 0.001, 0.006), (x - 0.047 + j * 0.021, -0.0395, z))
        if style == "hood":
            d.box("zinc", (0.45, 0.13, 0.02), (0, -0.03, 0.30), rx=6)
    d.box("glass", (0.372, 0.005, 0.55), (0, -0.052, 0))
    hinges(d, -0.205, -0.034, 0, 0.55, 0.007)
    button(d, "steel", 0.199, -0.034, 0, 0.009)


def litter(d, style):
    for x in (-0.12, 0.12):
        foot(d, x, 0, 0.1)
        d.stand("paint", (0.035, 0.045, 0.31), (x, 0, 0))
    if style == "square":
        d.stand("paint", (0.36, 0.32, 0.62), (0, 0, 0.15))
        d.box(DARK, (0.34, 0.30, 0.01), (0, 0, 0.77))
        d.box("paint", (0.4, 0.38, 0.04), (0, 0, 0.96))
    else:
        d.turned("paint", [(0, 0.14), (0.155, 0.14), (0.18, 0.73), (0.19, 0.75), (0.19, 0.77), (0.164, 0.77), (0.15, 0.55), (0, 0.55)])
        d.stick("rubber", (0, 0, 0.62), (0, 0, 0.71), 0.16)
        d.turned("paint", [(0, 0.92), (0.192, 0.92), (0.198, 0.94), (0.17, 0.966), (0, 0.98)])
        if style == "cage" and not d.far:
            for i in range(18):
                with d.at(rz=i * 20):
                    d.box("wood#936338", (0.046, 0.022, 0.58), (0, -0.179, 0.44), rx=2)
    for s in SIDES:
        d.stand("paint", (0.025, 0.056, 0.22), (s * 0.176, 0, 0.74))
        d.bolt("steel", (s * 0.176, -0.029, 0.85), out="-y")
    hinges(d, 0, 0.173, 0.64, 0.30)


def passenger(d, a):
    style, country = a["style"], a.ask.get("country")
    if a.id == "timetable":
        foot(d)
        d.stick("zinc", (0, 0, 0), (0, 0, 1.65), 0.035)
        with d.at((0, -0.066, 1.49)):
            case(d, style)
    elif a.id == "stop_bin":
        litter(d, style)
    elif a.id == "stop_flag":
        flag(d, style, country, a["line"] == "tram")
    else:
        tram = a["line"] == "tram"
        frame = "wood#987453" if country == "NO" else "paint"
        for x in (-1.68, -0.56, 0.56, 1.68):
            foot(d, x, 0.66)
            d.stand(frame, (0.06, 0.08, 2.32), (x, 0.66, 0))
            d.box(frame, (0.056, 1.51, 0.07), (x, 0, 2.29))
            d.stick_square(frame, (x, 0.66, 1.9), (x, 0.12, 2.29), 0.045)
        for x in (-1.12, 0, 1.12):
            d.box("milk" if country == "PL" else "glass", (1.07, 0.01, 2.08), (x, 0.66, 1.2))
            for z in (0.16, 1.27, 2.22):
                d.box(WHITE if z == 1.27 else frame, (1.08, 0.025, 0.034), (x, 0.66, z))
        if style != "open":
            foot(d, -1.68, -0.56)
            d.stand(frame, (0.06, 0.06, 2.32), (-1.68, -0.56, 0))
            d.box("glass", (0.01, 1.19, 2.06), (-1.68, 0.05, 1.21))
            for z in (0.17, 1.27, 2.24):
                d.box(frame, (0.033, 1.22, 0.04), (-1.68, 0.05, z))
        rise = 0.18 if style == "arch" else 0.01
        roof = [(y, 2.32 + rise * (1 - (y / 0.8) ** 2)) for y in [i * 0.1 for i in range(-8, 9)]]
        for x in (-1.77, 1.77):
            d.tube(frame, [(x, y, z) for y, z in roof], 0.032)
        d.grid(frame if country == "AU" or style == "open" else "milk", [[(x, y, z) for y, z in roof] for x in (-1.78, 1.78)], thick=0.024)
        for y in (-0.777, 0.777):
            d.box(frame, (3.6, 0.045, 0.105), (0, y, 2.31))
        if tram:
            d.box(RED, (3.56, 0.014, 0.067), (0, -0.8, 2.31))
        # Stand the entire flag and its fittings clear of the roof fascia.
        with d.at((1.57, -0.925, 0)):
            flag(d, "panel", country, tram)
        with d.at((-0.3, 0.29, 0)):
            bench(d, {"style": "slim" if tram else "slats"})
        with d.at((1.08, 0.584, 1.46)):
            case(d, "map" if tram else "times")
        with d.at((1.18, 0.18, 0)):
            litter(d, "round")


def display(d, a):
    board = a.id == "board"
    w, h = a.w, 1.08 if board else 1.76
    z = a.h - h / 2 - 0.055
    for x in [-w * 0.38, w * 0.38] if a["style"] != "pillar" else [0]:
        foot(d, x, 0)
        d.stand("paint", (0.11, 0.075, z), (x, 0, 0))
    d.box("paint", (w, 0.112, h), (0, 0, z))
    d.box("board" if board else BLUE, (w - 0.073, 0.008, h - 0.082), (0, -0.057, z))
    hinges(d, -w * 0.49, -0.06, z, h)
    if a["style"] == "roof":
        d.box("zinc", (w, 0.24, 0.036), (0, 0, a.h - 0.033), rx=8)
    if d.far:
        return
    if board:
        for i in range(8):
            with d.at(((i % 4 - 1.5) * 0.327, -0.064 - 0.002 * i, z + (0.193 if i < 4 else -0.19)), ry=(i * 17) % 13 - 6):
                d.box((WHITE, GOLD, RED)[i % 3], (0.245 + 0.017 * (i % 4), 0.002, 0.36 + 0.025 * (i % 3)))
                letters(d, ("ZIM", "VEE", "KOF")[i % 3], 0, -0.002, 0.104, 0.071, DARK)
                button(d, BLUE, 0, -0.004, 0.155, 0.009)
                for j in range(3 + i % 4):
                    d.box(DARK, (0.198 - 0.013 * ((j * i + 3) % 7), 0.002, 0.007), (0, -0.003, 0.018 - j * 0.026), r=0)
    else:
        button(d, GOLD, 0.085, -0.062, z + 0.10, 0.398, 0.005, d.n(64, 32))
        for i in range(5):
            d.box(RED, (0.88, 0.006, 0.051), (0.01, -0.072, z - 0.25 + i * 0.082), ry=-17)
        letters(d, "VONZI", 0, -0.071, z + 0.61, 0.197)
        letters(d, "7  08", 0, -0.071, z - 0.593, 0.106)
    # One optical surface avoids total internal reflection on the back of a thin pane.
    d.grid("glass", [[(s * (w / 2 - 0.031), -0.092, z + t * (h / 2 - 0.034)) for t in SIDES] for s in SIDES])
    for s in SIDES:
        d.box("alu", (0.029, 0.05, h), (s * (w / 2 - 0.015), -0.073, z))
        d.bolt("steel", (s * (w / 2 - 0.015), -0.098, z), out="-y")


REGION = {"country": tuple(COUNTRIES)}
LINE = {**REGION, "line": ("bus", "tram")}
THINGS = (
    street(
        "street_bench",
        bench,
        (1.8, 0.66, 0.89),
        "slats cast arms slim slab sleeper block",
        clearance=0.9,
        tall=lambda a: 0.45 if a["style"] in ("sleeper", "block") else 0.89,
    ),
    street("shelter", passenger, (3.6, 2.12, 2.7), "arch flat open", clearance=1.5, group="large", choices=LINE),
    street("stop_flag", passenger, (0.44, 0.26, 2.7), "panel disc blade", clearance=0.6, choices=LINE),
    street("timetable", passenger, (0.45, 0.34, 1.8), "times map hood", clearance=0.85),
    street("stop_bin", passenger, (0.4, 0.4, 0.98), "round square cage", clearance=0.6),
    street("poster", display, (1.2, 0.24, 2.2), "roof pillar twin", clearance=0.9),
    street("board", display, (1.5, 0.24, 2.06), "twin pillar roof", clearance=0.9),
)
