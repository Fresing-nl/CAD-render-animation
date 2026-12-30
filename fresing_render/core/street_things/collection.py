"""Recycling banks, carts put out for collection and open road skips."""

from .. import garden_things as G
from ..garden_things.base import oblong
from ..garden_things.mess import BINS
from .fittings import COUNTRIES, DARK, SIDES, WHITE, button, hinges, letters, street


def bank(d, a):
    style, waste = a["style"], a["waste"]
    sunken = a.id == "underground_bin"
    w, depth = (0.77, 0.78) if sunken else (1.45, 1.14)
    base = 0.054 if sunken else 0.079
    z = a.h - 0.24
    if sunken:
        d.stand("zinc", (1.5, 1.5, base), r=0.007)
        for i in SIDES:
            for j in SIDES:
                d.bolt("steel", (0.662 * i, 0.662 * j, base), 0.014)
        d.turned("steel", [(0.055, -0.015), (0.079, -0.015), (0.079, 0.015), (0.055, 0.015)], (0, 0, z + 0.171), axis="y", closed=True)
        d.stand("steel", (0.09, 0.053, 0.137), (0, 0, z))
    else:
        for i in SIDES:
            d.stand("steel", (w - 0.09, 0.093, 0.092), (0, 0.414 * i, 0))
    y = -depth / 2
    d.stand("paint", (w, depth, z - 0.36 - base), (0, 0, base), r=0.022)
    if style == "round":
        d.soft("paint", (w, depth, 0.58), (0, 0, z - 0.209), r=0.22)
    elif style == "slope":
        d.plate("paint", [(y, z - 0.368), (-y, z - 0.368), (-y, z + 0.048), (y + 0.251, z + 0.048)], w, frame="side", bevel=0.012)
    else:
        d.box("paint", (w, depth, 0.431), (0, 0, z - 0.155))
        d.box("zinc", (w + 0.03, depth + 0.045, 0.036), (0, 0, z + 0.069))
    d.box("paint", (w * 0.81, 0.027, z - 0.51), (0, y - 0.012, z * 0.5 - 0.109))
    hinges(d, -w * 0.407, y - 0.025, z * 0.5 - 0.109, z - 0.51)
    button(d, "chrome", w * 0.33, y - 0.028, 0.42, 0.019)
    if not sunken:
        for x in (-0.193, 0.193):
            d.stick("zinc", (x, 0, z + 0.033), (x, 0, z + 0.214), 0.022)
        d.stick("zinc", (-0.21, 0, z + 0.214), (0.21, 0, z + 0.214), 0.023)
    with d.at((0, y + 0.101 if style == "slope" else y, z - 0.167), rx=-31 if style == "slope" else 0):
        d.box("paint", (w * 0.865, 0.08, 0.374), (0, 0.016, 0))
        if waste == "glass":
            for s in SIDES:
                x = s * w * 0.207
                button(d, "rubber", x, -0.024, 0, 0.126, 0.023)
                button(d, "plastic#13181b", x, -0.048, 0, 0.09, 0.003)
                if d.close:
                    for i in range(12):
                        with d.at((x, -0.053, 0), ry=i * 30):
                            d.box("rubber", (0.018, 0.004, 0.046), (0, 0, 0.091))
        elif waste == "paper":
            d.box("rubber", (w * 0.69, 0.019, 0.113), (0, -0.033, 0))
            d.box("alu", (w * 0.72, 0.124, 0.019), (0, -0.064, 0.07), rx=11)
        else:
            d.box(DARK, (w * 0.73, 0.019, 0.304), (0, -0.03, 0))
            d.box("paint", (w * 0.7, 0.044, 0.23), (0, -0.081, -0.046), rx=24)
            for side in SIDES:
                d.stick("zinc", (side * w * 0.274, -0.142, 0.022), (side * w * 0.274, -0.088, 0.022), 0.013)
            d.stick("steel", (-w * 0.36, -0.055, -0.126), (w * 0.36, -0.055, -0.126), 0.014)
            d.stick("zinc", (-w * 0.283, -0.142, 0.022), (w * 0.283, -0.142, 0.022), 0.017)
            for s in SIDES:
                d.bolt("steel", (w * 0.332 * s, -0.057, -0.122), 0.013, out="-y")
    d.box(WHITE, (0.488, 0.006, 0.136), (0, y - 0.03, z - 0.556))
    letters(d, waste.upper(), 0, y - 0.035, z - 0.556, 0.066, DARK)


def cart_type(a):
    if a["style"] != "local":
        return a["style"]
    return {"JP": "cage", "PT": "communal", "IT": "communal", "ES": "communal", "US": "cart"}.get(a["country"], "wheelie")


def cart_size(a):
    return {
        **a,
        "size": {
            "cage": (1.52, 0.83, 1.19),
            "communal": (1.49, 1.09, 1.38),
            "cart": (0.67, 0.87, 1.15),
            "wheelie": (0.60, 0.84, 1.08),
            "small": (0.49, 0.69, 1.08),
        }[cart_type(a)],
    }


def cart_country(a):
    code = "uk" if a["country"] == "GB" else a["country"].lower()
    return code if code in BINS else "nl"


def cart(d, a):
    kind = cart_type(a)
    if kind == "cage":
        d.stand("zinc", (1.49, 0.806, 0.065))
        for s in SIDES:
            for t in SIDES:
                d.stand("zinc", (0.036, 0.036, 1.15), (0.72 * s, 0.39 * t, 0))
            d.net("net", (-0.72, 0.39 * s, 0.045), (1.44, 0, 0), (0, 0, 1.09))
            d.net("net", (0.72 * s, -0.39, 0.045), (0, 0.78, 0), (0, 0, 1.09))
        d.box("zinc", (1.5, 0.82, 0.055), (0, 0, 1.144))
        d.box("paint", (0.482, 0.04, 0.32), (0, -0.39, 0.914))
        d.box("rubber", (0.396, 0.02, 0.168), (0, -0.41, 0.92))
        if not d.far:
            for i in range(11):
                d.soft("plastic#929ca2", (0.39, 0.33, 0.31), ((i % 3 - 1) * 0.39, (i % 2 - 0.5) * 0.316, 0.206 + i // 5 * 0.184), r=0.118)
        return
    data = G.ask("wheelie_bin", kind={"communal": "four", "small": "small"}.get(kind, "big"), country=cart_country(a), waste=a["waste"])
    thing = G.things()["wheelie_bin"]
    thing.draw(d, G.base.Asked(thing, data))
    if kind == "cart":
        d.stick("zinc", (-0.281, -0.343, 0.497), (0.281, -0.343, 0.497), 0.016)
        for s in SIDES:
            d.stand("plastic", (0.046, 0.088, 0.683), (s * 0.232, -0.319, 0.268))
        d.box("plastic", (0.552, 0.614, 0.065), (0, -0.016, 1.076), r=0.016)


def skip(d, a):
    h, w, depth = a.h, a.w, 1.75
    ramp = a["style"] == "drop"
    top = 0.74 if ramp else h
    x = w / 2
    profile = [(-x + 0.61, 0.113), (x - 0.67, 0.113), (x, top), (x - 0.551, h), (-x, h)]
    if not ramp:
        profile.pop(3)
    for s in SIDES:
        y = depth / 2 * s
        d.plate("paint", profile, 0.012, (0, y, 0), "front", bevel=0.003)
        for p, q in zip(profile, profile[1:] + profile[:1]):
            d.stick_square("paint", (p[0], y, p[1]), (q[0], y, q[1]), 0.072)
        d.stand("paint", (w - 1.28, 0.151, 0.117), (0, s * 0.61, 0))
        for i in range(-2, 3):
            d.stand("paint", (0.064, 0.062, 0.76 * h), (i * (x - 0.96) / 2, y + s * 0.031, 0.172))
        for t in SIDES:
            xx = t * (x - 0.714)
            d.box("paint", (0.19, 0.035, 0.194), (xx, y + s * 0.018, h * 0.682))
            d.stick("steel", (xx, y, h * 0.682), (xx, y + s * 0.136, h * 0.682), 0.039)
            d.stick("steel", (xx, y + s * 0.125, h * 0.682), (xx, y + s * 0.151, h * 0.682), 0.066)
            if not d.far:
                for i in range(4):
                    d.box(
                        WHITE if i % 2 else "paint#c82b22",
                        (0.067, 0.008, 0.23),
                        (t * (x - 0.659 - i * 0.065), y + s * 0.01, h - 0.208),
                        ry=14,
                    )
    d.box("paint", (w - 1.28, depth, 0.012), (-0.03, 0, 0.115))
    for p, q in ((profile[1], profile[2]), (profile[-1], profile[0])):
        d.grid("paint", [[(xx, yy, zz) for xx, zz in (p, q)] for yy in (-0.875, 0.875)], thick=0.009)
        xx, zz = p if p[1] > q[1] else q
        d.box("paint", (0.079, depth, 0.072), (xx, 0, zz))
    if ramp:
        d.stick("steel", (x - 0.66, -0.943, 0.155), (x - 0.66, 0.943, 0.155), 0.046)
    if a["load"] == "rubble":
        d.heap("stone", w - 0.96, 1.67, 0.43, (0, 0, 0.415), rough=0.3)
        d.box("soil", (w - 1.24, 1.71, 0.343), (0, 0, 0.289))
        if not d.far:
            for i in range(18):
                d.box(
                    "brick",
                    (0.26, 0.119, 0.084),
                    (a.rnd.uniform(-0.72, 0.72), a.rnd.uniform(-0.489, 0.489), 0.696),
                    rz=a.rnd.uniform(-77, 77),
                    ry=a.rnd.uniform(-31, 31),
                )


WASTE = {"waste": ("glass", "paper", "clothes")}
THINGS = (
    street("recycling", bank, (1.5, 1.47, 1.81), "cap round slope", "green blue yellow", 1.24, choices=WASTE),
    street("underground_bin", bank, (1.5, 1.5, 1.34), "slope cap round", "anthracite grey", 0.93, choices=WASTE),
    street(
        "collection_bin",
        cart,
        (0.6, 0.84, 1.08),
        "local small communal cage cart",
        clearance=1.44,
        fits=cart_size,
        choices={"country": tuple(COUNTRIES), "waste": ("rest", "paper", "green", "plastic")},
        colours=lambda a: (BINS[cart_country(a)][a["waste"]][1],),
    ),
    street(
        "street_skip",
        skip,
        (3.5, 2.06, 1.5),
        "open drop mini",
        "yellow orange blue",
        # The end channels project 40 mm beyond each side plate.
        outline=lambda a: oblong(a.w + 0.08, a.d),
        tall=lambda a: a.h + 0.036,
        free=lambda a: [oblong(2.5, a.d, a.w / 2 + 0.04 + 1.25, 0)],
        group="large",
        choices={"load": ("rubble", "empty")},
        fits=lambda a: {**a, "size": (2.7, 2.06, 1.01) if a["style"] == "mini" else (3.5, 2.06, 1.5)},
    ),
)
