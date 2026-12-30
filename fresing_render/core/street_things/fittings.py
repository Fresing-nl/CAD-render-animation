"""Common mounting hardware, clearances and small painted letters."""

import math
from itertools import pairwise

from ..garden_things.base import Thing, oblong

DARK = "paint#273039"
WHITE = "paint#f5f2e7"
BLUE = "paint#1751a0"
RED = "paint#cc3024"
GOLD = "paint#f3b526"
SIDES = (-1, 1)

# Values of place_region.profile, including the plain fallback. Keep usable before 1020d lands.
COUNTRIES = ["NL", "BE", "DE", "FR", "GB", "IE", "DK", "NO", "SE", "ES", "IT", "PT", "PL", "JP", "AU", "US", "default"]


def street(name, draw, size, styles, colours="anthracite grey dark_green", clearance=0, group="middle", choices=None, **kw):
    def front(a):
        return [oblong(max(0.8, a.w), clearance, y=-(a.d + clearance) / 2)]

    return Thing(
        name,
        name.replace("_", " ").capitalize(),
        draw,
        size,
        choices={"style": tuple(styles.split()), **(choices or {})},
        colours=colours if callable(colours) else tuple(colours.split()),
        on="hard",
        group=group,
        free=front if clearance else kw.pop("free", None),
        **kw,
    )


def foot(d, x=0, y=0, w=0.16, depth=None):
    if d.far:
        return
    depth = depth or w
    d.stand("zinc", (w, depth, 0.016), (x, y, 0))
    for i in SIDES:
        for j in SIDES:
            d.bolt("steel", (x + i * w * 0.36, y + j * depth * 0.36, 0.016), 0.009)


def hinges(d, x, y, z, height, r=0.012):
    if d.far:
        return
    for s in SIDES:
        h = z + s * height * 0.34
        d.stick("zinc", (x, y, h - 3 * r), (x, y, h + 3 * r), r)
        if d.close:
            d.stick("steel", (x, y, h - r), (x, y, h + r), r * 1.12)
            d.bolt("steel", (x, y, h + 3 * r), r * 0.68)


def button(d, look, x, y, z, r, depth=0.01, n=None):
    d.stick(look, (x, y, z), (x, y - depth, z), r, n=n or d.n(32, 12, 6))


# Five by seven drafting grid, continuous strokes joined at their ends.
GLYPHS = {
    "0": "103041453616050110",
    "1": "022026 0646",
    "2": "0110304142230646",
    "3": "01103041423313 334445361605",
    "4": "3630 300343",
    "5": "4000033344453606",
    "6": "401001053645443303",
    "7": "004016",
    "8": "103041423303020110 0333444536160503",
    "9": "4333130201103041453606",
    "A": "062046 1333",
    "B": "06003041423303 3344453606",
    "C": "4130100105163645",
    "D": "06002041452606",
    "E": "40000646 0333",
    "F": "060040 0333",
    "G": "41301001051636454323",
    "H": "0006 4046 0343",
    "I": "0040 2026 0646",
    "J": "104045361605",
    "K": "0006 400446",
    "L": "000646",
    "M": "0600234046",
    "N": "06004640",
    "O": "103041453616050110",
    "P": "06003041423303",
    "Q": "103041453616050110 2446",
    "R": "06003041423303 2346",
    "S": "41301001023344453606",
    "T": "0040 2026",
    "U": "000516364540",
    "V": "002640",
    "W": "0016233640",
    "X": "0046 4006",
    "Y": "002340 2326",
    "Z": "00400646",
}


def letters(d, word, x, y, z, height, look=WHITE):
    """Raised ink facing -Y. Keep even a long caption cheap at normal distance."""
    if d.far:
        return
    unit = height / 7
    width = unit * 1.05
    for i, ch in enumerate(word):
        cx = x + (i - (len(word) - 1) / 2) * unit * 6.4
        depth = 0.001
        for line in GLYPHS.get(ch, "").split():
            pts = [(cx + (int(u) - 2) * unit, y, z + (3 - int(v)) * unit) for u, v in zip(line[::2], line[1::2])]
            for p, q in pairwise(pts):
                # Overlapping ink at stroke joins needs distinct face planes in the viewport.
                depth += 0.00024
                dx, dz = q[0] - p[0], q[2] - p[2]
                d.box(
                    look,
                    (math.hypot(dx, dz) + width * 0.65, depth, width),
                    ((p[0] + q[0]) * 0.5, y, (p[2] + q[2]) * 0.5),
                    ry=-math.degrees(math.atan2(dz, dx)),
                    r=0,
                )
