"""1017l · Stable swatches for the cab. The vehicle shelf picks up the plain
versions. cab_surface draws the grain and contact wear for a chosen piece.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from ...ral import srgb_to_linear


def linear(hex_colour):
    return tuple(srgb_to_linear(int(hex_colour[i:i+2], 16) / 255) for i in (1, 3, 5))


@dataclass(frozen=True)
class Finish:
    family: str
    kind: str
    colours: tuple
    grain: float            # repeat or characteristic scale, mm
    depth: float            # relief, mm
    rough: float
    rubbed: float           # roughness under a hand after long use
    coat: float
    metal: float
    nap: float
    dirt: float


BOOK = {}


def _add(key, family, pair, grain, depth, rough, rubbed, *, coat=0., metal=0., nap=0., dirt=.6, kind=None):
    colours = tuple("#" + c for c in pair.split()) + ("#ECD6AC",)
    BOOK["cab_" + key] = Finish(family, kind or key, colours, grain, depth, rough, rubbed, coat, metal, nap, dirt)


_add("smooth", "leather", "733B24 422316", .65, .042, .37, .22, coat=.13)
_add("grained", "leather", "884637 402722", 1.65, .17, .45, .26)
_add("perforated", "leather", "A56A42 29170F", 4., .32, .42, .25)
_add("old", "leather", "76462D 341B12", 3.6, .23, .53, .28, dirt=.82)
_add("vinyl", "imitation", "622331 411220", 1.25, .085, .32, .21, coat=.16)
_add("embossed", "imitation", "435053 202629", 2.3, .15, .41, .26)
_add("velour", "velour", "512B46 361831", .52, .12, .68, .39, nap=.65)
_add("plush", "velour", "32496E 1B243D", 1.9, .39, .82, .5, nap=.85, dirt=.85)
_add("suede", "suede", "AD784F 643E2B", .72, .11, .77, .44, nap=.46)
_add("microfibre", "suede", "40464C 25292F", .34, .065, .69, .37, nap=.34)
for _key, _pitch, _pair in (
    ("plain", 1.6, "595E63 282F33"), ("twill", 3.2, "445769 1D2839"),
    ("herringbone", 3.6, "A89C89 4C3E30"), ("basket", 4.4, "675852 362D26"),
    ("check", 19., "51444A 8A3933"), ("pinstripe", 8., "344854 91A3A6"),
):
    _add(_key, "cloth", _pair, _pitch, .14, .74, .49, nap=.19, dirt=.78)

_add("grip", "rubber", "292D30 151719", 1.4, .21, .68, .31)
_add("ribbed", "rubber", "343535 121313", 5., .65, .62, .29, dirt=.8)
_add("sprayed", "skin", "4D4945 322E2C", .95, .09, .59, .32)
_add("fine", "plastic", "514E4C 363331", .38, .036, .51, .32)
_add("pebble", "plastic", "363D41 1D2023", 1.8, .14, .56, .28)
_add("stipple", "plastic", "918473 64584B", .86, .115, .61, .38)
_add("lined", "plastic", "43484A 262A2B", 1.2, .08, .45, .29)
_add("felt", "felt", "86817C 45403A", .82, .22, .89, .64, nap=.32, dirt=.9)
_add("loop", "carpet", "4E4947 241E1D", 3., .63, .91, .66, nap=.41, dirt=1.)
_add("cut_pile", "carpet", "5E3230 271214", 1.45, .49, .85, .55, nap=.63, dirt=.95)

for _key, _pitch, _pair in (
    ("oak", 4.8, "BC8755 683C20"), ("ash", 6.2, "D5B989 916639"),
    ("walnut", 3.8, "79462D 34180F"), ("maple", 2.2, "E1C597 B78A5D"),
    ("cherry", 3.1, "A35430 5B2117"), ("ebony", 2.5, "473630 150F11"),
):
    _add(_key, "wood", _pair, _pitch, .073, .49, .28)
    _add(_key + "_lacquered", "wood", _pair, _pitch, .012, .29, .41, coat=.94, kind=_key)

_add("carbon", "carbon", "44474B 181B20", 5., .03, .31, .46, coat=.87, metal=.31)
_add("brushed", "metal", "BEC0BF 838787", .32, .018, .32, .22, metal=1.)
_add("polished", "metal", "E4E6E7 979896", .15, .002, .089, .29, metal=1., dirt=.46)
_add("painted", "metal", "8E2024 66161C", 1.1, .02, .32, .45, coat=.48)
_add("piano", "lacquer", "151519 07070A", .28, .003, .13, .33, coat=1.)
_add("clear", "clear", "F2F9FC CDDADC", .21, .001, .048, .36, dirt=.48)


@dataclass(frozen=True)
class Board:
    length: float     # exposed vessel opening along the cut, mm
    width: float      # tangential vessel diameter, mm
    diffuse: float    # latewood / earlywood pore contrast
    taper: float      # slope along the board
    band: float       # half-width of earlywood in one growth increment
    contrast: float   # strength of the growth boundary
    streak: float     # longitudinal variation


# See tasks/1017/full/REF-t.md. A clear coat keeps the underlying cut.
WOOD = {
    "oak":    Board(2.8, .26, .17, .097, .21, .40, .51),
    "ash":    Board(3.8, .21, .08, .068, .29, .30, .30),
    "walnut": Board(2.1, .14, .46, .060, .34, .41, .81),
    "maple":  Board(.80, .065, 1., .053, .14, .21, .45),
    "cherry": Board(1.15, .055, .65, .088, .17, .32, .55),
    "ebony":  Board(1.6, .10, .65, .048, .11, .045, .48),
}

# Visible length and width of a fibre bundle in mm, then clump relief.
FIBRES = {
    "velour": (.52, .083, .26), "plush": (1.0, .095, .52),
    "suede": (.33, .075, .16), "microfibre": (.23, .052, .28),
    "felt": (1.82, .079, 0.), "cut_pile": (.45, .12, .36),
}


LOOKS = {k: (linear(m.colours[0]), m.rough, m.metal, m.coat, m.dirt)
         for k, m in BOOK.items() if m.family != "clear"}
GRAIN = {k: (1000 / m.grain, .42, m.depth / 1000, 3.) for k, m in BOOK.items() if k in LOOKS}
GLASS = {"cab_clear": linear(BOOK["cab_clear"].colours[0])}
FAMILIES = tuple(dict.fromkeys(m.family for m in BOOK.values()))
SEWN = ("seam", "double", "piping", "diamonds", "pipes", "buttons")
SOFT = ("leather", "imitation", "velour", "cloth", "suede", "felt")


@dataclass(frozen=True)
class Choice:
    material: str
    pattern: str = "plain"
    colours: tuple = ()      # ground, second yarn / welt, thread
    stitch: float = 5.       # mm, centre to centre

    def palette(self):
        return tuple(map(linear, self.colours + BOOK[self.material].colours[len(self.colours):]))


@dataclass(frozen=True)
class Piece:
    families: tuple
    standard: str

    def __post_init__(self):
        if any(f not in FAMILIES for f in self.families) or self.standard not in self.options():
            raise ValueError("Check the families and the standard finish.")

    def options(self):
        return tuple(k for k, m in BOOK.items() if m.family in self.families)

    def read(self, saved):
        """Missing overrides inherit the standard. Reject broken or future choices as a unit."""
        default = Choice(self.standard)
        if isinstance(saved, dict) and saved.keys() <= {"m", "p", "c", "s"}:
            key, pattern = saved.get("m", self.standard), saved.get("p", "plain")
            colours, pitch = saved.get("c", []), saved.get("s", 5.)
            if (isinstance(key, str) and key in self.options()
                    and (pattern == "plain" or (pattern in SEWN and BOOK[key].family in SOFT))
                    and isinstance(colours, list) and len(colours) <= 3
                    and all(isinstance(c, str) and re.fullmatch("#[0-9a-fA-F]{6}", c) for c in colours)
                    and type(pitch) in (float, int) and 2 <= pitch <= 12):
                return Choice(key, pattern, tuple(colours), pitch), ""
        return default, "This trim does not fit here. Showing the standard finish."

    def write(self, choice):
        data = {"m": choice.material, "p": choice.pattern, "c": list(choice.colours), "s": choice.stitch}
        _, error = self.read(data)
        if error:
            raise ValueError(error)
        defaults = {"p": "plain", "c": [], "s": 5.}
        return {} if choice == Choice(self.standard) else {k: v for k, v in data.items() if v != defaults.get(k)}
