"""A colour in words (task 0340): "RAL 2000 Yellow orange" when a RAL Classic colour is close, else plain words such as
"Dark blue" or "Light grey". Used for the colour rows of the import settings and the names of the paint groups an
import makes (no hex codes in names – 0441 row 16); the hex code goes in tooltips.

Pure Python, no Blender.

    >>> words("#DD7100")
    'RAL 2000 Yellow orange'
    >>> words("#3A6EA5")
    'Blue'
    >>> plain("#C00000"), plain("#1A1A1A"), plain("#DFE0DB")
    ('Red', 'Black', 'Light grey')

The hue bands were set on the RAL Classic table itself (its 1xxx … 9xxx families by their CIE Lab hue angle): red
12–49°, orange 38–71°, yellow 66–103°, green 105–202°, blue 205–300°, violet 297–360°; brown is a dark, dull red,
orange or yellow. ``plain`` names about four in five RAL colours by their own family; the rest sit between two
families (a "daffodil yellow" that looks orange) – and close RAL colours are named by ``ral_name`` anyway.
"""

from __future__ import annotations

import math
import re

from . import ral

# A RAL Classic colour this close (CIE76 ΔE*ab) names the colour. The app's RAL values are the commonly published
# screen values; CAD programs and RAL's own digital values differ from them by a few units (the owner's Inventor
# "RAL 2000" is 4.4 from the table's RAL 2000), so 5 is close enough to be the same paint and far from the neighbours.
RAL_DE = 5.0
GREY_CHROMA = 12.0          # below this chroma a colour is a grey (white … black)


def to_lab(hexv: str) -> tuple[float, float, float]:
    """CIE L*a*b* (D65) of an sRGB hex colour."""
    r, g, b = (ral.srgb_to_linear(c) for c in ral.hex_to_rgb(hexv))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else 7.787 * t + 16.0 / 116.0

    fx, fy, fz = f(x), f(y), f(z)
    return 116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)


def delta_e(hex_a: str, hex_b: str) -> float:
    """CIE76 colour difference of two hex colours (about 2.3 is just noticeable side by side)."""
    a, b = to_lab(hex_a), to_lab(hex_b)
    return math.sqrt(sum((p - q) ** 2 for p, q in zip(a, b)))


_RAL_LAB = [(code, name, to_lab(hexv)) for code, name, hexv in ral.RAL_CLASSIC]


def nearest_ral(hexv: str) -> tuple[str, str, float]:
    """(code, name, ΔE) of the nearest RAL Classic colour."""
    lab = to_lab(hexv)
    best = min(_RAL_LAB, key=lambda e: sum((p - q) ** 2 for p, q in zip(lab, e[2])))
    return best[0], best[1], math.sqrt(sum((p - q) ** 2 for p, q in zip(lab, best[2])))


def ral_name(hexv: str, max_de: float = RAL_DE) -> str:
    """"RAL 2000 Yellow orange" when a RAL Classic colour is within ``max_de``, else ""."""
    code, name, de = nearest_ral(hexv)
    return f"RAL {code} {name}" if de <= max_de else ""


def plain(hexv: str) -> str:
    """The colour in plain words, without RAL: "Orange", "Dark blue", "Light grey", "Brown", "White"."""
    lum, a, b = to_lab(hexv)
    chroma = math.hypot(a, b)
    if chroma < GREY_CHROMA:
        if lum >= 93.0:
            return "White"
        if lum >= 75.0:
            return "Light grey"
        if lum >= 45.0:
            return "Grey"
        if lum >= 20.0:
            return "Dark grey"
        return "Black"
    hue = math.degrees(math.atan2(b, a)) % 360.0
    if hue < 42.0 or hue >= 340.0:              # pure red (#FF0000) sits at 40°
        if lum < 45.0 and chroma < 35.0:
            word = "Brown"                      # red brown, chestnut
        else:
            word = "Pink" if lum > 65.0 and chroma < 60.0 else "Red"
    elif hue < 70.0:
        word = "Brown" if lum < 50.0 and chroma < 50.0 else "Orange"
    elif hue < 105.0:
        word = "Brown" if lum < 50.0 and chroma < 45.0 else "Yellow"
    elif hue < 200.0:
        word = "Green"
    elif hue < 300.0:
        word = "Blue"
    else:
        word = "Violet"
    if word in ("Brown", "Pink"):
        return word
    if lum < 35.0:
        return "Dark " + word.lower()
    if lum > 75.0:
        return "Light " + word.lower()
    return word


def words(hexv: str) -> str:
    """The colour in words: the RAL name when one is close (``ral_name``), else ``plain``."""
    return ral_name(hexv) or plain(hexv)


_GROUP_HEX = re.compile(r"#[0-9A-Fa-f]{6}(?![0-9A-Fa-f])")


def group_label(name: str) -> str:
    """A group's name with its CAD colour in words after it (task 0287, hunt 0328 row 18): "Colour #333333" ->
    "Colour #333333 (RAL 7021 Black grey)". The name itself keeps its hex code (the owner's answer 7 in task 0340: the
    groups keep "Colour #RRGGBB"); a name without one comes back as it is.

    >>> group_label("Colour #DD7100"), group_label("Steel")
    ('Colour #DD7100 (RAL 2000 Yellow orange)', 'Steel')
    """
    m = _GROUP_HEX.search(name or "")
    return f"{name} ({words(m.group(0))})" if m else name
