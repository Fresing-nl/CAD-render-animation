"""The loose things in a workshop (task 0860d): their shapes, and the rules of the rows that say where they stand. Pure
Python, no Blender; ``blender/maker_workshop_things.py`` makes the objects. Hand-over note: ``tasks/0860/THINGS-API.md``.

**The rows** are ``ws.more["things"]`` (written by the generator, ``tasks/0860/GEN-API.md``): ``{"id", "kind", "x", "y", "turn",
"length", "depth", "height"}``, racking also ``levels`` and ``load``. (x, y) = the middle on the floor, ``turn`` in degrees, the
front (where a person stands) at −y of the thing's own frame. **An untouched row never gets another key**:
``workshop_gen.changed`` compares them. A thing the user moved, copied or added carries ``hand`` = True and may carry

========  ==============================================================================================================
``look``  which one of its kind it is (an untouched row's follows from its id, ``look_of``)
``up``    m above the room's floor (a box on a bench); ``z`` instead = its height in the world, outside every room
``tilt``  how it leans: a turn as a vector (radians) on top of ``turn``
``size``  [x, y, z] the user's own scale
``in``    it stood in a room when it was put there
========  ==============================================================================================================

**The shapes** are ``core/surroundings.py``'s (Box, Tube, Loft …), in metres, twice: near and far. Real sizes, our own
design, no brand. Everything that differs between two of a kind comes from ``look`` alone, so the same look is the same
shape on every PC. ``MATS`` = what they are made of.
"""

from __future__ import annotations

import functools
import hashlib
import math
import random
from dataclasses import dataclass, replace

from . import props_detail as P
from . import workshop as W
from . import surroundings as sur
from .surroundings import Beam, Box, Loft, Sphere, Tube

KEY = "things"
FRONT = 0.75                            # m a chair or an open door may reach out in front (the rows keep that floor free)
BAY = 2.8                               # m from upright to upright of the racking, as the generator counts it
LEVEL = 1.9                             # m from beam to beam
PALLET_H = 0.144
LOADS = 28                              # how many different goods stand in the racks
SHOWN_BY = 0.01                         # m: how exactly "it still stands there" is meant


@dataclass(frozen=True)
class Kind:
    words: str
    size: tuple                         # length, depth, height
    looks: int                          # how many different ones
    slack: tuple = (0.0, 0.0)           # an untouched one is turned (degrees) and shifted (m) at most this much
    over: float = 0.0                   # what stands on it may reach this much over its height


KINDS = {
    "workbench": Kind("Workbench", (2.0, 0.75, 0.9), 6, (0.7, 0.015), 1.05),
    "cabinet": Kind("Tool cabinet", (1.0, 0.5, 2.0), 5, (0.5, 0.01)),
    "bin": Kind("Waste bin", (1.2, 0.8, 0.8), 5, (4.0, 0.03), 0.35),
    "pallet": Kind("Pallet", (1.2, 0.8, 1.0), 12, (3.0, 0.02), 0.05),
    "shelf": Kind("Shelf", (1.5, 0.4, 1.8), 4, (0.5, 0.01)),
    "screen": Kind("Welding screen", (2.0, 0.5, 1.9), 4, (2.5, 0.02)),
    "steel_rack": Kind("Steel rack", (6.0, 1.4, 3.0), 4, (0.3, 0.02)),
    "racking": Kind("Pallet racking", (2.8, 2.3, 6.0), 1000),
    "desk": Kind("Desk", (1.6, 0.8, 0.75), 6, (0.6, 0.01), 0.55),
    # what the generator does not place yet (a later version of its rules, 0860e); ``maker_workshop_things.add`` does
    "drawers": Kind("Drawer unit", (0.75, 0.7, 1.0), 4, (0.6, 0.01), 0.3),
    "gas_rack": Kind("Gas bottle rack", (1.15, 0.6, 1.55), 1, (1.0, 0.01)),
    "trolley": Kind("Tool trolley", (0.85, 0.52, 1.0), 1, (12.0, 0.03)),
    "ibc": Kind("IBC tank", (1.2, 1.25, 1.2), 1, (3.0, 0.02)),
    "covered": Kind("Machine under a cover", (2.4, 1.6, 1.9), 3, (1.0, 0.02)),
    "weld_table": Kind("Welding table", (2.0, 1.0, 0.85), 3, (1.0, 0.02), 0.45),
    "trestles": Kind("Steel on trestles", (3.0, 1.2, 0.85), 3, (2.0, 0.03), 0.2),
    "pallet_truck": Kind("Pallet truck", (1.6, 0.6, 1.25), 1, (10.0, 0.03)),
    "drums": Kind("Drums on a tray", (1.25, 1.25, 1.1), 3, (3.0, 0.02), 0.1),
}

# what they are made of: (how, colour as RAL or sRGB, roughness, wear 0 … 1)
MATS = {
    "steel_grey": ("paint", "RAL 7016", 0.45, 0.35), "steel_light": ("paint", "RAL 7035", 0.42, 0.30),
    "steel_blue": ("paint", "RAL 5010", 0.42, 0.40), "steel_red": ("paint", "RAL 3020", 0.38, 0.30),
    "steel_green": ("paint", "RAL 6011", 0.45, 0.50), "steel_black": ("paint", "RAL 9005", 0.5, 0.30),
    "rack_post": ("paint", "RAL 5010", 0.42, 0.45), "rack_beam": ("paint", "RAL 2004", 0.42, 0.40),
    "guard": ("paint", "RAL 1003", 0.45, 0.70), "skip": ("paint", "RAL 5015", 0.5, 0.80),
    "skip_green": ("paint", "RAL 6011", 0.5, 0.80), "skip_grey": ("paint", "RAL 7031", 0.5, 0.80),
    "machine_green": ("paint", "RAL 6021", 0.45, 0.35),
    "bare_steel": ("metal", (0.56, 0.57, 0.58), 0.38, 0.25), "mill_steel": ("metal", (0.42, 0.42, 0.44), 0.5, 0.6),
    "zinc": ("metal", (0.68, 0.70, 0.71), 0.45, 0.2), "chrome": ("metal", (0.80, 0.80, 0.80), 0.16, 0.0),
    "brass": ("metal", (0.80, 0.62, 0.33), 0.3, 0.1), "copper": ("metal", (0.80, 0.47, 0.33), 0.35, 0.1),
    "swarf": ("chips", (0.60, 0.61, 0.62), 0.35, 0.0), "scrap": ("chips", (0.33, 0.31, 0.30), 0.55, 0.0),
    "bench_top": ("wood", (0.70, 0.52, 0.33), 0.55, 0.6), "wood": ("wood", (0.68, 0.53, 0.35), 0.8, 0.3),
    "wood_old": ("wood", (0.50, 0.41, 0.31), 0.85, 0.6), "ply": ("wood", (0.76, 0.62, 0.43), 0.65, 0.2),
    "desk_top": ("plain", (0.86, 0.85, 0.82), 0.4, 0.05), "desk_oak": ("wood", (0.72, 0.56, 0.38), 0.45, 0.1),
    "board": ("card", (0.66, 0.49, 0.32), 0.85, 0.3), "board_white": ("card", (0.86, 0.85, 0.82), 0.7, 0.1),
    "tape": ("plain", (0.62, 0.45, 0.24), 0.3, 0.0), "paper": ("plain", (0.92, 0.92, 0.90), 0.75, 0.0),
    "film": ("film", (0.80, 0.84, 0.86), 0.18, 0.0), "film_dark": ("film", (0.10, 0.10, 0.11), 0.22, 0.0),
    "box_blue": ("plain", "RAL 5015", 0.45, 0.15), "box_grey": ("plain", "RAL 7001", 0.5, 0.15),
    "box_red": ("plain", "RAL 3020", 0.45, 0.15), "box_yellow": ("plain", "RAL 1018", 0.45, 0.15),
    "box_green": ("plain", "RAL 6029", 0.45, 0.15), "plastic_black": ("plain", (0.05, 0.05, 0.055), 0.5, 0.0),
    "plastic_grey": ("plain", (0.35, 0.36, 0.37), 0.5, 0.0), "rubber": ("plain", (0.045, 0.045, 0.045), 0.8, 0.0),
    "handle_red": ("plain", (0.72, 0.08, 0.05), 0.4, 0.0), "handle_yellow": ("plain", (0.92, 0.68, 0.06), 0.4, 0.0),
    "drum_blue": ("paint", "RAL 5005", 0.35, 0.45), "drum_black": ("paint", "RAL 9005", 0.4, 0.35),
    "sack": ("cloth", (0.80, 0.77, 0.70), 0.85, 0.2), "sack_white": ("cloth", (0.88, 0.88, 0.87), 0.7, 0.1),
    "tarp_green": ("cloth", (0.24, 0.36, 0.27), 0.6, 0.25), "tarp_blue": ("cloth", (0.18, 0.34, 0.56), 0.5, 0.25),
    "tarp_grey": ("cloth", (0.50, 0.51, 0.51), 0.6, 0.25), "chair": ("cloth", (0.09, 0.10, 0.12), 0.9, 0.0),
    "curtain_red": ("curtain", (0.78, 0.20, 0.06), 0.25, 0.0), "curtain_green": ("curtain", (0.04, 0.22, 0.10), 0.25, 0.0),
    "curtain_bronze": ("curtain", (0.55, 0.26, 0.05), 0.25, 0.0),
    "monitor": ("glow", (0.33, 0.45, 0.56), 0.2, 0.0), "mark_red": ("plain", "RAL 3020", 0.5, 0.1),
    "mark_yellow": ("plain", "RAL 1018", 0.5, 0.1), "mark_blue": ("plain", "RAL 5012", 0.5, 0.1),
    "mark_white": ("plain", "RAL 9010", 0.5, 0.1), "grating": ("paint", "RAL 7031", 0.6, 0.5),
}


# How worn: six numbers, 0 (brand new) … 1, that every look of a thing reads (the rule: tasks/0921-how-worn-and-how-dirty.md).
# MATS' last number only says how easily a look shows it. ``blender/close_mesh.wear_group`` is the one place they are set.
WEAR_KEYS = ("paint", "rust", "faded", "dirt", "dust", "grease")
WEAR = {"NEW": (0.0,) * 6, "NEARLY": (0.12, 0.0, 0.0, 0.08, 0.12, 0.05), "USED": (0.45, 0.25, 0.08, 0.38, 0.38, 0.35),
        "WORN": (0.8, 0.8, 0.25, 0.8, 0.8, 0.8)}


def _seed(*a) -> int:
    return int.from_bytes(hashlib.sha256(repr(a).encode()).digest()[:6], "big")


# --------------------------------------------------------------------------------------------- the same thing, close up

@dataclass
class Detail:
    """One small thing as Close-up draws it (``core/workshop_things_close.py``): which function draws it near, with what,
    and the near shapes it made. So both stand at the same place, in the same size, with the same choices – by build."""
    name: str
    args: tuple
    near: tuple                         # its near shapes (and Details in them), in its own frame
    at: tuple = (0.0, 0.0, 0.0, 0.0)    # that frame: x, y, z, turn


_CLOSE = [False]                        # Close-up shapes are being collected


def place(shapes, dx: float = 0.0, dy: float = 0.0, dz: float = 0.0, rot: float = 0.0) -> list:
    """``surroundings.place``, Details too."""
    if not _CLOSE[0]:
        return sur.place(shapes, dx, dy, dz, rot)
    out = []
    for s in shapes:
        if isinstance(s, Detail):
            x, y, z, r = s.at
            x, y = sur._rot(x, y, rot)
            out.append(replace(s, at=(x + dx, y + dy, z + dz, r + rot)))
        else:
            out += sur.place([s], dx, dy, dz, rot)
    return out


def _detailed(one: bool = False):
    """Marks a function whose piece has a Close-up form of its own; it runs as it always does, so the same dice fall."""
    def wrap(fn):
        @functools.wraps(fn)
        def run(*a, **k):
            got = fn(*a, **k)
            if not _CLOSE[0]:
                return got
            d = Detail(fn.__name__.strip("_"), a + tuple(k.values()), (got,) if one else tuple(got))
            return d if one else [d]
        return run
    return wrap


def close_shapes(kind: str, look: int = 0, length: float | None = None, depth: float | None = None, height: float | None = None,
                 levels: int = 0) -> Detail:
    """What ``workshop_things_close.form`` draws a thing from: its near shapes with their Details."""
    ln, dp, hi = KINDS[kind].size
    L, D, H = length or ln, depth or dp, height or hi
    _CLOSE[0] = True
    try:
        near = tuple(shapes(kind, look, L, D, H, True, levels))
    finally:
        _CLOSE[0] = False
    return Detail("thing_" + kind, (look, L, D, H, levels), near)


def close_load_shapes(which: int) -> Detail:
    _CLOSE[0] = True
    try:
        return Detail("load", (which,), tuple(load_shapes(which, True)))
    finally:
        _CLOSE[0] = False


# ------------------------------------------------------------------------------------------------------ small pieces

@_detailed(True)
def _rbox(mat, x, y, z, sx, sy, sz, r, n, rot=0.0):
    """A box with broken edges; a single chamfer stays flat (shaded smooth, a sheet-metal door looks blown up)."""
    s = P.rbox(mat, x, y, z, sx, sy, sz, r, n, rot)
    return replace(s, smooth=False) if n <= 1 else s


@_detailed()
def _legs(mat, L, D, h, w=0.045, inset=0.03, foot=True) -> list:
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (L / 2 - inset - w / 2), sy * (D / 2 - inset - w / 2)
            out.append(Box(mat, x, y, 0.012 if foot else 0.0, w, w, h - (0.012 if foot else 0.0)))
            if foot:
                out.append(Tube("rubber", (x, y, 0.0), (x, y, 0.014), w * 0.62, 10))
    return out


@_detailed()
def _drawers(mat, face, x, y, z, w, d, h, rows, near, pull="chrome") -> list:
    """A cabinet body whose front (−y) is drawers with gaps and a pull bar."""
    out = [_rbox(mat, x, y, z, w, d, h, 0.006, 1) if near else Box(mat, x, y, z, w, d, h)]
    if not near:
        return out + [Box(face, x, y - d / 2 - 0.004, z + 0.02, w - 0.03, 0.01, h - 0.04)]
    total, at = sum(rows), z + h - 0.02
    pulled = pulled_drawer(x, w, d, h, rows)
    for i, r in enumerate(rows):
        dh = (h - 0.04) * r / total
        at -= dh
        o = PULLED if i == pulled else 0.0
        out.append(_rbox(face, x, y - d / 2 - 0.004 - o, at + 0.003, w - 0.03, 0.016, dh - 0.006, 0.003, 1))
        out.append(Box(pull, x, y - d / 2 - 0.02 - o, at + dh - 0.028, w * 0.62, 0.014, 0.012))
        out.append(Box("paper", x - w * 0.36, y - d / 2 - 0.0128 - o, at + dh - 0.030, 0.045, 0.002, 0.018))
        if o:                                                        # it stands open: its sides and its floor
            out += [Box("steel_light", x + s * (w / 2 - 0.03), y - d / 2 - o / 2 + 0.002, at + 0.012, 0.004, o, dh - 0.035) for s in (-1, 1)]
            out.append(Box("steel_light", x, y - d / 2 - o / 2 + 0.002, at + 0.012, w - 0.06, o, 0.004))
    return out


PULLED = 0.11                           # m a drawer somebody left open stands out


def pulled_drawer(x, w, d, h, rows) -> int:
    """Which drawer of a unit was left open, −1 = none (every second one has one)."""
    k = _seed("pulled", round(x, 3), round(w, 3), round(d, 3), round(h, 3), rows)
    return k // 7 % max(1, len(rows) - 1) if k % 2 else -1


@_detailed()
def _pallet(rng, near) -> list:
    """A euro pallet, its boards a few mm out of line and one of two colours."""
    m = "wood" if rng.random() < 0.6 else "wood_old"
    if not near:
        return [Box(m, 0.0, y, 0.0, 1.2, 0.1, 0.122) for y in (-0.35, 0.0, 0.35)] + [Box(m, 0.0, 0.0, 0.122, 1.2, 0.8, 0.022)]
    out = []
    for y in (-0.345, 0.0, 0.345):
        out.append(Box(m, 0.0, y, 0.0, 1.2, 0.1, 0.022))
        out.append(Box(m, 0.0, y, 0.1, 1.2, 0.1, 0.022))
        out += [Box(m, x, y, 0.022, 0.145, 0.1, 0.078) for x in (-0.5275, 0.0, 0.5275)]
    for x, w in ((-0.5275, 0.145), (-0.265, 0.1), (0.0, 0.145), (0.265, 0.1), (0.5275, 0.145)):
        out.append(Box(m, x + rng.uniform(-0.004, 0.004), rng.uniform(-0.004, 0.004), 0.122, w - 0.008, 0.79, 0.022))
    return out


GOODS = ("boxes", "wrap", "crate", "bins", "boxes", "drums", "sacks", "coil", "wrap", "tubes", "part", "empties")


@_detailed()
def _goods(rng, what, h, near) -> list:
    """What stands on a pallet, from z = 0 up to about ``h``, inside 1.2 x 0.8 m."""
    out: list = []
    if what == "empties":
        for k in range(max(1, min(8, int(h / PALLET_H)))):
            out += place(_pallet(rng, near), rng.uniform(-0.015, 0.015), rng.uniform(-0.01, 0.01), k * PALLET_H,
                         rng.uniform(-0.02, 0.02))
        return out
    if what in ("boxes", "wrap"):
        nx, ny = rng.choice(((2, 2), (3, 2), (3, 2), (4, 2), (2, 1)))
        rows = max(1, int(round(h / rng.choice((0.24, 0.3, 0.38)))))
        bh, mat = h / rows, ("board" if rng.random() < 0.8 else "board_white")
        gone = 0 if what == "wrap" else rng.choice((0, 0, 1, 2, 3))
        if what == "wrap" and not near:
            return [Box("film", 0.0, 0.0, 0.0, 1.16, 0.77, h)]
        for k in range(rows):
            cells = [(i, j) for i in range(nx) for j in range(ny)]
            if k == rows - 1 and rows > 1:                      # a top layer that was picked from
                rng.shuffle(cells)
                cells = cells[: max(1, len(cells) - gone)]
            if not near and len(cells) == nx * ny:
                out.append(Box(mat, 0.0, 0.0, k * bh, 1.15, 0.76, bh - 0.004))
                continue
            for i, j in cells:
                x, y = (i + 0.5) / nx * 1.16 - 0.58, (j + 0.5) / ny * 0.77 - 0.385
                x, y, t = x + rng.uniform(-0.004, 0.004), y + rng.uniform(-0.004, 0.004), rng.uniform(-0.012, 0.012)
                sx, sy = 1.16 / nx - 0.012, 0.77 / ny - 0.012
                if near:
                    out.append(_rbox(mat, x, y, k * bh, sx, sy, bh - 0.003, 0.005, 1, t))
                    if what == "boxes":
                        out.append(Box("tape", x, y, k * bh + bh - 0.0032, sx * 0.998, 0.05, 0.001, t))
                        out.append(Box("paper", x + sx * 0.2, y - sy / 2 - 0.0005, k * bh + bh * 0.45, 0.09, 0.0012, 0.06, t))
                else:
                    out.append(Box(mat, x, y, k * bh, sx, sy, bh - 0.004, t))
        if what == "wrap":                                      # stretch film: a skin round the stack, a little waisted
            rings = []
            for k in range(7):
                q = 1.0 - 0.012 * math.sin(math.pi * k / 6) + rng.uniform(-0.003, 0.003)
                rings.append(_oval(0.592 * q, 0.398 * q, h * k / 6 + (0.006 if k == 6 else 0.0), 7.0, 28))
            out.append(Loft("film", tuple(rings), True, True, True))
        return out
    if what == "crate":
        w, d = rng.uniform(0.95, 1.14), rng.uniform(0.62, 0.76)
        out.append(Box("ply", 0.0, 0.0, 0.0, w, d, h))
        for sy in (-1, 1):
            y = sy * (d / 2 + 0.009)
            out += [Box("wood", x, y, 0.0, 0.09, 0.018, h) for x in (-w / 2 + 0.045, 0.0, w / 2 - 0.045)]
            out += [Box("wood", 0.0, sy * (d / 2 + (0.0265 if near else 0.009)), z, w, 0.017, 0.08) for z in (0.0, h - 0.08)]
        for sx in (-1, 1):
            out += [Box("wood", sx * (w / 2 + 0.009), y, 0.0, 0.018, 0.09, h) for y in (-d / 2 + 0.045, d / 2 - 0.045)]
        if near:
            out += [Box("mark_red" if k else "plastic_black", -w / 4 + 0.05 * k, -d / 2 - 0.0195, h * 0.45, 0.02, 0.003, 0.12)
                    for k in range(3)]
        return out
    if what == "bins":
        rows, mats = max(1, min(5, int(h / 0.27))), ("box_blue", "box_grey", "box_red", "box_yellow", "box_green")
        main = rng.choice(mats)
        for i in (-0.3, 0.3):
            for j in (-0.2, 0.2):
                for k in range(rows - (1 if rows > 1 and rng.random() < 0.3 else 0)):
                    m = main if rng.random() < 0.85 else rng.choice(mats)
                    z = k * 0.252           # the next crate seats 10 mm inside the rim
                    if near:
                        out.append(_rbox(m, i, j, z, 0.55, 0.35, 0.25, 0.012, 1))
                        out.append(Box(m, i, j, z + 0.225, 0.592, 0.392, 0.03))
                        out.append(Box("plastic_black", i, j - 0.1765, z + 0.15, 0.12, 0.004, 0.03))
                    else:
                        out.append(Box(m, i, j, z, 0.58, 0.38, 0.252))
        return out
    if what == "drums":
        m, hd = rng.choice(("drum_blue", "drum_black", "steel_green")), min(0.88, h)
        for x in (-0.3, 0.3):
            out += place(_drum(m, hd, near), x, rng.uniform(-0.05, 0.05), 0.0, rng.uniform(0, 6))
        return out
    if what == "sacks":
        m, rows = rng.choice(("sack", "sack_white")), max(1, min(9, int(h / 0.13)))
        for k in range(rows):
            spots = ((-0.3, 0.0, 0), (0.29, 0.19, 1), (0.29, -0.19, 1)) if k % 2 else ((0.3, 0.0, 0), (-0.29, 0.19, 1), (-0.29, -0.19, 1))
            for x, y, t in spots:
                a = (math.pi / 2 if t == 0 else 0.0) + rng.uniform(-0.05, 0.05)
                out.append(place([_pillow(m, 0.72 if t == 0 else 0.56, 0.52 if t == 0 else 0.38, 0.14, 16 if near else 8,
                                          rng)], x, y, k * 0.13, a)[0])
        return out
    if what == "coil":
        r, w = min(0.38, max(0.22, h / 2)), rng.uniform(0.35, 0.6)
        out += [Box("wood", x, y, 0.0, 0.5, 0.09, 0.08) for x in (0.0,) for y in (-0.2, 0.2)]
        seg, z = (36 if near else 14), r + 0.045
        out.append(_ring("mill_steel" if rng.random() < 0.5 else "bare_steel", w, r, r * 0.55, z, seg))
        if near:
            out += [_ring("plastic_black", 0.03, r + 0.0015, r - 0.004, z, seg, x) for x in (-w / 3, w / 3)]
        return out
    if what == "tubes":
        r, m = rng.choice((0.03, 0.045, 0.06)), rng.choice(("bare_steel", "zinc", "copper", "plastic_grey"))
        out += [Box("wood", x, 0.0, 0.0, 0.07, 0.74, 0.05) for x in (-0.265, 0.265)]
        k, n = 0, int(0.66 / (2 * r))
        while k < 7 and 0.05 + r + k * r * math.sqrt(3) + r < min(h, 0.75) and n - k > 1:
            for i in range(n - k):
                y = (i - (n - k - 1) / 2) * 2 * r
                ln = rng.uniform(0.54, 0.6)
                out.append(Tube(m, (-ln, y, 0.05 + r + k * r * math.sqrt(3)), (0.6, y, 0.05 + r + k * r * math.sqrt(3)), r, 12 if near else 6))
            k += 1
        return out
    # a machined casting on its pallet: flanges, a housing, a motor
    m = rng.choice(("machine_green", "steel_blue", "steel_grey", "bare_steel"))
    top = max(0.35, min(h, 0.85))
    out += [Box("wood", 0.0, y, 0.0, 1.0, 0.09, 0.07) for y in (-0.22, 0.22)]
    seg = 28 if near else 10
    out.append(_rbox(m, -0.1, 0.0, 0.07, 0.55, 0.5, top * 0.62, 0.05, 3) if near else Box(m, -0.1, 0.0, 0.07, 0.55, 0.5, top * 0.62))
    zc = 0.07 + top * 0.36
    out += [Tube("bare_steel", (0.17, 0.0, zc), (0.21, 0.0, zc), top * 0.27, seg), Tube(m, (0.2, 0.0, zc), (0.5, 0.0, zc), top * 0.2, seg),
            Tube("chrome", (0.5, 0.0, zc), (0.58, 0.0, zc), 0.035, seg // 2),
            Tube(m, (-0.1, 0.0, 0.07 + top * 0.55), (-0.1, 0.0, top), 0.16, seg),
            Tube("bare_steel", (-0.1, 0.0, top), (-0.1, 0.0, top + 0.03), 0.2, seg)]
    if near:
        for i in range(8):
            a = math.pi / 4 * i + 0.2
            x, y = -0.1 + 0.17 * math.cos(a), 0.17 * math.sin(a)
            out.append(Tube("zinc", (x, y, top + 0.03), (x, y, top + 0.045), 0.014, 6))
        out += [Box(m, x, 0.0, zc - top * 0.21, 0.012, top * 0.44, top * 0.42) for x in (0.26, 0.31, 0.36, 0.41, 0.46)]
    return out


def _oval(rx, ry, z, power=2.0, n=24, cx=0.0, cy=0.0) -> tuple:
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        out.append((cx + rx * math.copysign(abs(c) ** (2 / power), c), cy + ry * math.copysign(abs(s) ** (2 / power), s), z))
    return tuple(out)


@_detailed(True)
def _pillow(mat, L, D, h, n, rng) -> Loft:
    """A filled sack lying flat."""
    f = [rng.uniform(0.94, 1.0) for _ in range(5)]
    prof = ((0.80, 0.0), (0.97, 0.22), (1.0, 0.5), (0.95, 0.80), (0.70, 1.0))
    return Loft(mat, tuple(_oval(L / 2 * q * f[k], D / 2 * q * f[k], h * z, 4.5, n) for k, (q, z) in enumerate(prof)),
                True, True, True)


@_detailed(True)
def _ring(mat, w, r, ri, z, seg, x=0.0) -> Loft:
    """A thick ring lying on its side, its axis along x."""
    rings = []
    for px, rr in ((-w / 2, r), (w / 2, r), (w / 2, ri), (-w / 2, ri), (-w / 2, r)):
        rings.append(tuple((x + px, rr * math.cos(2 * math.pi * i / seg), z + rr * math.sin(2 * math.pi * i / seg))
                           for i in range(seg)))
    return Loft(mat, tuple(rings), True, False, False)


@_detailed()
def _drum(mat, h, near) -> list:
    """A steel drum with its two hoops, rims and bungs."""
    if not near:
        return [Tube(mat, (0, 0, 0), (0, 0, h), 0.288, 12)]
    r, prof = 0.283, []
    for z, dr in ((0.0, 0.008), (0.02, 0.008), (0.022, 0.0), (h * 0.33 - 0.02, 0.0), (h * 0.33, 0.009), (h * 0.33 + 0.02, 0.0),
                  (h * 0.66 - 0.02, 0.0), (h * 0.66, 0.009), (h * 0.66 + 0.02, 0.0), (h - 0.022, 0.0), (h - 0.02, 0.008), (h, 0.008),
                  (h, -0.006), (h - 0.018, -0.008)):
        prof.append(_oval(r + dr, r + dr, z, 2.0, 28))
    return [Loft(mat, tuple(prof), True, True, True), Tube("zinc", (0.18, 0, h - 0.02), (0.18, 0, h - 0.002), 0.035, 12),
            Tube("zinc", (-0.2, 0.05, h - 0.02), (-0.2, 0.05, h - 0.004), 0.018, 10),
            Box("paper", 0.0, -r - 0.002, h * 0.42, 0.16, 0.004, 0.12)]


@_detailed()
def _vice(x, y, z) -> list:
    """A bench vice, its jaws to the front (−y)."""
    m = "steel_blue"
    return [Tube(m, (x, y, z), (x, y, z + 0.03), 0.085, 18), _rbox(m, x, y + 0.01, z + 0.03, 0.1, 0.16, 0.085, 0.02, 2),
            _rbox(m, x, y - 0.02, z + 0.085, 0.15, 0.05, 0.075, 0.012, 2), _rbox(m, x, y - 0.125, z + 0.085, 0.15, 0.05, 0.075, 0.012, 2),
            Box("bare_steel", x, y - 0.05, z + 0.135, 0.14, 0.012, 0.028), Box("bare_steel", x, y - 0.094, z + 0.135, 0.14, 0.012, 0.028),
            _rbox(m, x, y - 0.07, z + 0.045, 0.06, 0.2, 0.05, 0.008, 1), Tube("chrome", (x, y - 0.14, z + 0.07), (x, y - 0.235, z + 0.07), 0.013, 10),
            Tube("chrome", (x - 0.09, y - 0.225, z + 0.09), (x + 0.09, y - 0.225, z + 0.05), 0.006, 8),
            Sphere("chrome", (x - 0.09, y - 0.225, z + 0.09), 0.011, 8), Sphere("chrome", (x + 0.09, y - 0.225, z + 0.05), 0.011, 8)]


@_detailed()
def _spanner(x, y, z, ln, up=True) -> list:
    """A combination spanner hanging down a board (``up``), or lying along x."""
    if up:
        return [Box("chrome", x, y, z - ln, ln * 0.085, 0.006, ln), Box("chrome", x, y, z - ln * 0.10, ln * 0.21, 0.008, ln * 0.14),
                Tube("chrome", (x, y - 0.005, z - ln), (x, y + 0.004, z - ln), ln * 0.10, 12)]
    return [Box("chrome", x, y, z, ln, ln * 0.085, 0.006), Box("chrome", x - ln / 2, y, z, ln * 0.14, ln * 0.21, 0.008),
            Tube("chrome", (x + ln / 2, y, z), (x + ln / 2, y, z + 0.009), ln * 0.10, 12)]


@_detailed()
def _hammer(x, y, z, up=True) -> list:
    if up:
        return [Box("handle_yellow", x, y, z - 0.33, 0.028, 0.02, 0.18), Box("ply", x, y, z - 0.16, 0.022, 0.018, 0.17),
                Box("mill_steel", x, y, z - 0.04, 0.11, 0.028, 0.032)]
    return [Box("ply", x, y, z, 0.3, 0.024, 0.02), Box("mill_steel", x + 0.14, y, z, 0.03, 0.11, 0.03)]


@_detailed()
def _grinder(x, y, z, rot) -> list:
    s = [Tube("steel_blue", (-0.14, 0, 0.045), (0.09, 0, 0.045), 0.032, 14), Tube("plastic_black", (-0.2, 0, 0.045), (-0.14, 0, 0.045), 0.026, 12),
         _rbox("bare_steel", 0.12, 0, 0.018, 0.07, 0.06, 0.055, 0.012, 2), Tube("mill_steel", (0.12, 0, 0.006), (0.12, 0, 0.010), 0.062, 20),
         Tube("plastic_black", (0.11, 0.03, 0.05), (0.11, 0.13, 0.05), 0.013, 10)]
    return place(s, x, y, z, rot)


@_detailed()
def _cup(x, y, z) -> list:
    return [Tube("mark_white", (x, y, z), (x, y, z + 0.095), 0.04, 16), Tube("plastic_black", (x, y, z + 0.094), (x, y, z + 0.0955), 0.035, 14)]


@_detailed()
def _small_boxes(rng, x0, x1, y, z, d, hmax, near, both=False) -> list:
    """Boxes, cases and tins side by side from x0 to x1 on a shelf (``both``: their labels at the back too)."""
    out, x = [], x0
    while x < x1 - 0.1:
        w = min(rng.uniform(0.14, 0.42), x1 - x)
        if rng.random() < 0.16:
            x += w * 0.6
            continue
        h, dd = rng.uniform(0.45, 0.95) * hmax, d * rng.uniform(0.7, 0.95)
        what = rng.random()
        t = rng.uniform(-0.03, 0.03)
        if what < 0.45:
            m = rng.choice(("box_blue", "box_grey", "box_red", "box_yellow", "box_green"))
            h = min(h, 0.17)
            out.append(_rbox(m, x + w / 2, y, z, w - 0.02, dd, h, 0.008, 1, t) if near else Box(m, x + w / 2, y, z, w - 0.02, dd, h, t))
            if near:
                out += [Box("paper", x + w / 2, y + f * (dd / 2 + 0.002), z + h * 0.35, min(0.09, w * 0.5), 0.003, 0.03, t)
                        for f in ((-1, 1) if both else (-1,))]
        elif what < 0.75:
            m = "board" if rng.random() < 0.8 else "board_white"
            out.append(_rbox(m, x + w / 2, y, z, w - 0.02, dd, h, 0.004, 1, t) if near else Box(m, x + w / 2, y, z, w - 0.02, dd, h, t))
            if near:
                out.append(Box("tape", x + w / 2, y, z + h - 0.0002, w - 0.022, 0.04, 0.001, t))
        elif what < 0.9:
            r = min(0.085, w / 2 - 0.01, dd / 2)
            for k in range(max(1, int(w / (2 * r + 0.01)))):
                cx, th = x + r + 0.005 + k * (2 * r + 0.01), min(hmax * 0.9, r * 2.3)
                out.append(Tube(rng.choice(("zinc", "steel_light", "box_red", "steel_blue")), (cx, y, z), (cx, y, z + th), r, 18 if near else 8))
                if near:
                    out.append(Tube("chrome", (cx, y, z + th), (cx, y, z + th + 0.004), r * 0.93, 18))
        else:                                                   # a power tool's case
            h = min(h, 0.2)
            out.append(_rbox("steel_blue" if rng.random() < 0.5 else "plastic_black", x + w / 2, y, z, w - 0.02, dd * 0.8, h, 0.02, 2, t)
                       if near else Box("steel_blue", x + w / 2, y, z, w - 0.02, dd * 0.8, h, t))
            if near:
                out.append(Box("plastic_grey", x + w / 2, y - dd * 0.4 - 0.01, z + h * 0.55, 0.1, 0.02, 0.02, t))
        x += w + 0.01
    return out


# ------------------------------------------------------------------------------------------------------- the things

def _workbench(rng, L, D, H, near, board=False) -> list:
    leg = rng.choice(("steel_grey", "steel_light", "steel_blue", "steel_grey"))
    top = H - 0.045
    out = [_rbox("bench_top", 0, 0, top, L, D, 0.045, 0.006, 1) if near else Box("bench_top", 0, 0, top, L, D, 0.045)]
    out += _legs(leg, L, D, top, 0.05)
    out += [Beam(leg, (-L / 2 + 0.055, y, top - 0.03), (L / 2 - 0.055, y, top - 0.03), 0.03, 0.05) for y in (-D / 2 + 0.055, D / 2 - 0.055)]
    side = rng.choice((-1, 1))
    unit = min(0.56, L * 0.4)
    out += _drawers(leg, rng.choice(("steel_red", "steel_light", "steel_blue", "steel_grey")), side * (L / 2 - 0.1 - unit / 2), 0.0,
                    0.12 if L > 1.2 else 0.3, unit, D - 0.12, top - (0.17 if L > 1.2 else 0.35), rng.choice(((1, 1, 1.4, 2), (1, 1.4, 1.4), (1, 1, 1, 1.4, 1.8))), near)
    # Hangers under the top and two rails between the legs for the low shelf.
    for e in (-1, 1):
        out.append(Box(leg, side * (L / 2 - 0.1 - unit / 2) + e * (unit / 2 - 0.02), 0,
                       top - 0.05, 0.035, D - 0.16, 0.05))
        out.append(Box(leg, 0, 0.05 + e * (D / 2 - 0.16), 0.14, L - 0.09, 0.04, 0.03))
        out.append(Box(leg, e * (L / 2 - 0.055), 0, 0.14, 0.045, D - 0.09, 0.03))
    a, b = (-L / 2 + 0.09, L / 2 - 0.14 - unit) if side > 0 else (-L / 2 + 0.14 + unit, L / 2 - 0.09)
    out.append(Box(leg, (a + b) / 2, 0.05, 0.17, b - a, D - 0.24, 0.02))
    out += _small_boxes(rng, a + 0.03, b - 0.03, 0.05, 0.19, D - 0.3, 0.34, near)
    vx = -side * (L / 2 - 0.22)
    if near:
        out += _vice(vx, -D / 2 + 0.135, H)
    else:
        out += [Box("steel_blue", vx, -D / 2 + 0.07, H, 0.13, 0.2, 0.15)]
    clear = [(vx - 0.14, vx + 0.14)]                               # nothing lies where the vice is
    x = -L / 2 + 0.12
    while x + 0.26 < L / 2 - 0.08 and near:
        w, what = 0.26, rng.randrange(8)
        if any(x - 0.1 < q and p < x + w + 0.02 for p, q in clear):
            x += 0.1
            continue
        cx, y = x + w / 2, rng.uniform(-0.12, 0.05)
        if what == 0:
            out += _grinder(cx, y, H, rng.uniform(-0.6, 0.6))
        elif what == 1:
            for k in range(3):
                out += place(_spanner(0, 0, 0, 0.14 + 0.03 * k, False), cx, y - 0.06 + 0.055 * k, H, rng.uniform(-0.12, 0.12))
        elif what == 2:
            out += place(_hammer(0, 0, 0, False), cx, y, H, rng.uniform(-0.5, 0.5))
        elif what == 3:
            out += _cup(cx, 0.14, H)
        elif what == 4:
            out.append(_rbox("bare_steel", cx, y + 0.05, H, 0.16, 0.12, 0.06, 0.004, 1, rng.uniform(-0.4, 0.4)))
            out.append(Tube("bare_steel", (cx, y + 0.05, H + 0.06), (cx, y + 0.05, H + 0.10), 0.035, 18))
        elif what == 5:
            out += [Box("paper", cx, y, H + 0.0005, 0.21, 0.297, 0.001, rng.uniform(-0.3, 0.3)),
                    Tube("handle_yellow", (cx - 0.05, y - 0.03, H + 0.006), (cx + 0.09, y + 0.02, H + 0.006), 0.004, 6)]
        x += w + rng.uniform(0.05, 0.4)
    out += [Box("box_blue" if (k + side) % 3 else "box_yellow", L / 2 - 0.18 - 0.2 * k, D / 2 - 0.12, H, 0.17, 0.16, 0.1)
            for k in range(rng.randint(1, 3)) if abs(L / 2 - 0.18 - 0.2 * k - vx) > 0.0] if L > 1.2 else []
    if board:                                                      # a perforated board at the back, tools on it
        y, z0, z1 = D / 2 - 0.03, H + 0.10, H + 1.0
        out += [Box(leg, s * (L / 2 - 0.05), y, H - 0.1, 0.04, 0.04, z1 - H + 0.1) for s in (-1, 1)]
        out.append(Box("steel_light", 0, y - 0.022, z0, L - 0.06, 0.004, z1 - z0))
        out.append(Box("zinc", 0, y - 0.04, z0 + 0.105, L - 0.09, 0.04, 0.024))
        if near:
            for k in range(int((L - 0.2) / 0.1)):                   # its slots, as fine dark rows
                out.append(Box("steel_black", -L / 2 + 0.15 + 0.1 * k, y - 0.0245, z0 + 0.03, 0.006, 0.001, z1 - z0 - 0.06))
            x, yy = -L / 2 + 0.14, y - 0.034
            for k in range(rng.randint(6, 9)):
                out += _spanner(x, yy, z1 - 0.06, 0.13 + 0.016 * k)
                x += 0.055 + 0.004 * k
            x += 0.05
            for _ in range(rng.randint(3, 6)):
                if x > L / 2 - 0.15:
                    break
                m = rng.choice(("handle_red", "handle_yellow", "plastic_black"))
                out += [Tube(m, (x, yy - 0.005, z1 - 0.16), (x, yy - 0.005, z1 - 0.06), 0.014, 10), Tube("chrome", (x, yy - 0.005, z1 - 0.3), (x, yy - 0.005, z1 - 0.16), 0.0035, 6)]
                x += 0.06
            for _ in range(2):
                x += 0.08
                if x < L / 2 - 0.12:
                    out += _hammer(x, yy, z1 - 0.06)
                    x += 0.08
            x = -L / 2 + 0.2
            while x < L / 2 - 0.2:                                  # a row of small bins under them
                if rng.random() < 0.75:
                    out.append(_rbox(rng.choice(("box_blue", "box_red", "box_yellow")), x, yy - 0.055, z0 + 0.12, 0.1, 0.12, 0.075, 0.006, 1))
                x += 0.115
        else:
            out.append(Box("mill_steel", -L / 6, y - 0.03, z1 - 0.3, L * 0.5, 0.01, 0.2))
            out.append(Box("box_blue", 0, y - 0.09, z0 + 0.12, L * 0.6, 0.12, 0.075))
        out.append(Box(leg, 0, y, z1 - 0.01, L - 0.09, 0.035, 0.05))
        out += [Box("steel_light", 0, y - 0.2, z1 + 0.02, L * 0.7, 0.09, 0.035)] + \
               [Box(leg, s * L * 0.3, y - 0.1, z1 + 0.02, 0.03, 0.2, 0.02) for s in (-1, 1)]
    return out


CABINETS = (("steel_grey", "steel_grey", False), ("steel_light", "steel_blue", False), ("steel_light", "steel_red", True),
            ("steel_light", "steel_light", False), ("steel_blue", "steel_blue", False))      # body, doors, one open


def _cabinet(rng, L, D, H, near, look=0) -> list:
    body, door, ajar = CABINETS[look % len(CABINETS)]
    out = [Box("steel_black", 0, 0.01, 0, L - 0.04, D - 0.06, 0.07)]
    y = -D / 2 + 0.03
    if not ajar:
        out.append(_rbox(body, 0, 0.012, 0.07, L, D - 0.03, H - 0.07, 0.006, 1) if near else Box(body, 0, 0.012, 0.07, L, D - 0.03, H - 0.07))
    else:                                                           # the right door stands open: shelves with boxes
        d = D - 0.03
        out += [Box(body, s * (L / 2 - 0.006), 0.012, 0.07, 0.012, d, H - 0.07) for s in (-1, 1)]
        out += [Box(body, 0, D / 2 - 0.01, 0.07, L, 0.012, H - 0.07), Box(body, 0, 0.012, H - 0.014, L, d, 0.014)]
        for k in range(4):
            z = 0.08 + k * (H - 0.1) / 4
            out.append(Box("zinc", 0, 0.012, z, L - 0.03, d - 0.05, 0.015))
            out += _small_boxes(rng, 0.03 if near else 0.05, L / 2 - 0.03, 0.03, z + 0.015, d - 0.12, (H - 0.1) / 4 - 0.08, near)
    for s in (-1, 1):
        dw, dh = L / 2 - 0.008, H - 0.09
        if s > 0 and ajar:                                          # hinged at its outer edge, square open
            leaf = [Box(door, -dw / 2, 0, 0.08, dw, 0.018, dh)]
            out += place(leaf, L / 2 - 0.01, y - 0.01, 0.0, math.radians(88))
            continue
        x = s * L / 4
        out.append(_rbox(door, x, y - 0.012, 0.08, dw, 0.02, dh, 0.004, 1) if near else Box(door, x, y - 0.012, 0.08, dw, 0.02, dh))
        if near:
            out += [Box("steel_black", x, y - 0.0225, z, L * 0.26, 0.002, 0.006) for z in (0.2, 0.225, 0.25, H - 0.27, H - 0.245, H - 0.22)]
            out += [Tube("steel_black", (s * (L / 2 - 0.012), y - 0.022, z), (s * (L / 2 - 0.012), y - 0.022, z + 0.07), 0.007, 8) for z in (0.25, H - 0.35)]
    if near:
        out += [Box("chrome", -0.05, y - 0.024, H * 0.5, 0.035, 0.006, 0.15), Box("plastic_black", -0.05, y - 0.036, H * 0.5 + 0.04, 0.02, 0.02, 0.09),
                Box("mark_yellow", -L / 4, y - 0.0235, H * 0.74, 0.1, 0.002, 0.09)]
    return out


def _bin(rng, L, D, H, near) -> list:
    """A tipping skip: a sloped front, pockets for the forks, castors; what is in it differs."""
    m = rng.choice(("skip", "skip_green", "skip_grey", "skip"))
    z0, t = 0.2, 0.012
    b = D - 0.04
    # the trough, its long side along x: low and sloped at the −x end
    prof = ((-L / 2 + 0.02, H), (-L / 2 + 0.34, z0), (L / 2 - 0.06, z0), (L / 2 - 0.02, H))
    outer = [tuple((x, y, z) for x, z in prof) for y in (-b / 2, b / 2)]
    out = [Loft(m, tuple(outer), False, False, False)]
    for y in (-b / 2, b / 2):                                        # the two side sheets
        (x0, h0), (x1, _), (x2, _), (x3, h3) = prof
        out.append(Loft(m, (((x0, y, h0), (x3, y, h3)), ((x1, y, z0), (x2, y, z0))), False, False, False))
        out.append(Beam(m, (x0, y, H - 0.02), (x3, y, H - 0.02), 0.04, 0.04))
        if near:
            out += [Beam(m, (x, y * 1.01, z0 + 0.02), (x + 0.02, y * 1.01, H - 0.03), 0.02, 0.05) for x in (-0.12, 0.22)]
    out += [Beam(m, (x, -b / 2, H - 0.02), (x, b / 2, H - 0.02), 0.04, 0.04) for x in (prof[0][0], prof[3][0])]
    out += [Box(m, 0.06, y, 0.10, L * 0.72, 0.16, 0.085) for y in (-0.22, 0.22)]
    if near:
        out += [Box("steel_black", 0.06 + s * L * 0.36, y, 0.112, 0.004, 0.13, 0.06) for y in (-0.22, 0.22) for s in (-1, 1)]
    for x in (-L * 0.24, L * 0.36):
        for y in (-b / 2 + 0.07, b / 2 - 0.07):
            out.append(Tube("rubber", (x, y - 0.018, 0.05), (x, y + 0.018, 0.05), 0.05, 16 if near else 8))
    fill = rng.choice(("swarf", "swarf", "scrap", "card", "wood"))
    top = z0 + (H - z0) * rng.uniform(0.45, 0.95)
    s = (top - z0) / (H - z0)
    xa, xb = prof[1][0] + (prof[0][0] - prof[1][0]) * s + 0.01, prof[2][0] + (prof[3][0] - prof[2][0]) * s - 0.01
    n, q = (18, 10) if near else (7, 5)
    rows = []                                                       # a rough heap
    hump = [(rng.uniform(xa * 0.7, xb * 0.7), rng.uniform(-b * 0.3, b * 0.3), rng.uniform(0.05, 0.16)) for _ in range(4)]
    for j in range(q):
        y = -b / 2 + t + (b - 2 * t) * j / (q - 1)
        row = []
        for i in range(n):
            x = xa + (xb - xa) * i / (n - 1)
            edge = min(i, n - 1 - i, 2) / 2 * min(j, q - 1 - j, 2) / 2
            z = top - 0.05 + sum(hh * math.exp(-((x - hx) ** 2 + (y - hy) ** 2) / 0.03) for hx, hy, hh in hump) * edge + rng.uniform(-0.012, 0.012)
            row.append((x, y, z))
        rows.append(tuple(row))
    out.append(Loft({"card": "board", "wood": "wood_old"}.get(fill, fill), tuple(rows), False, False, fill in ("swarf", "scrap")))
    for _ in range((14 if near else 4) if fill in ("card", "wood", "scrap") else 0):      # pieces sticking out
        x, y, a, e = rng.uniform(xa * 0.75, xb * 0.75), rng.uniform(-b * 0.32, b * 0.32), rng.uniform(0, 6.28), rng.uniform(0.05, 0.5)
        ln = rng.uniform(0.1, 0.22)
        p = (x - ln * math.cos(a) * math.cos(e), max(-b / 2, min(b / 2, y - ln * math.sin(a) * math.cos(e))), top - 0.03)
        r = (x + ln * math.cos(a) * math.cos(e), max(-b / 2 + 0.03, min(b / 2 - 0.03, y + ln * math.sin(a) * math.cos(e))), top + 0.04 + ln * math.sin(e))
        if fill == "card":
            out.append(Beam(rng.choice(("board", "board", "board_white")), p, r, rng.uniform(0.12, 0.3), 0.006))
        elif fill == "wood":
            out.append(Beam("wood", p, r, rng.uniform(0.05, 0.1), 0.02))
        else:
            out.append(Beam("mill_steel", p, r, rng.uniform(0.02, 0.06), 0.006))
    return out


def _pallet_thing(rng, L, D, H, near) -> list:
    out = _pallet(rng, near)
    if H > 0.3:
        h = H - PALLET_H
        fit = [g for g in GOODS if g not in ("empties",) and not (g in ("coil", "tubes", "part") and h > 0.95)
               and not (g in ("coil", "part") and h < 0.6)
               and not (g == "drums" and h < 0.8)]
        out += place(_goods(rng, rng.choice(fit), h, near), 0.0, 0.0, PALLET_H, rng.uniform(-0.015, 0.015))
    return out


def _shelf(rng, L, D, H, near) -> list:
    """Open on both sides, the same from both: the rules (version 1) put some of them with their back to the room."""
    m = rng.choice(("steel_light", "steel_blue", "zinc", "steel_grey"))
    out = [Box(m, sx * (L / 2 - 0.02), sy * (D / 2 - 0.02), 0, 0.04, 0.04, H) for sx in (-1, 1) for sy in (-1, 1)]
    n = max(3, int(round(H / 0.42)))
    for k in range(n):
        z = 0.1 + k * (H - 0.14) / (n - 1)
        out.append(Box("zinc" if m != "zinc" else "ply", 0, 0, z, L - 0.01, D - 0.01, 0.028))
        free = (H - 0.14) / (n - 1) - 0.09
        out += _small_boxes(rng, -L / 2 + 0.05, L / 2 - 0.05, 0.0, z + 0.028, D - 0.05, min(0.3, free if k < n - 1 else 0.0), near, True) if k < n - 1 else []
    return out


def _screen(rng, L, D, H, near) -> list:
    m = rng.choice(("curtain_red", "curtain_red", "curtain_green", "curtain_bronze"))
    f, r = rng.choice(("steel_grey", "steel_black", "steel_blue")), 0.017
    x, seg = L / 2 - 0.05, 12 if near else 6
    out = [Tube(f, (s * x, 0, 0.1), (s * x, 0, H - r), r, seg) for s in (-1, 1)]
    out += [Tube(f, (-x, 0, H - r), (x, 0, H - r), r, seg), Tube(f, (-x, 0, 0.2), (x, 0, 0.2), r * 0.8, seg)]
    for s in (-1, 1):
        out.append(Beam(f, (s * x, -D / 2 + 0.03, 0.1), (s * x, D / 2 - 0.03, 0.1), 0.04, 0.03))
        out += [Tube("rubber", (s * x - 0.012, sy * (D / 2 - 0.05), 0.04), (s * x + 0.012, sy * (D / 2 - 0.05), 0.04), 0.04, 14 if near else 8) for sy in (-1, 1)]
    n = 84 if near else 22
    a, ph, q = rng.uniform(0.026, 0.04), rng.uniform(0, 6), rng.uniform(6.5, 9.0)
    z0, z1, w = 0.26, H - 0.06, x - 0.03
    rows = []
    for z, amp in ((z1, 0.6), ((z0 + z1) / 2, 0.95), (z0, 1.15)):
        rows.append(tuple((-w + 2 * w * i / n, a * amp * math.sin(q * 2 * math.pi * i / n + ph) + 0.006 * math.sin(17.0 * i / n), z)
                          for i in range(n + 1)))
    out.append(Loft(m, tuple(rows), False, False, True))
    if near:
        out += [Tube("chrome", (xx, 0, z1 - 0.01), (xx, 0, H - r), 0.004, 6) for xx in (-w + 2 * w * i / 9 for i in range(10))]
    return out


def _steel_rack(rng, L, D, H, near) -> list:
    """A cantilever rack, its arms to the front: tubes, bars and beams of several lengths, painted ends."""
    out, back = [], D / 2 - 0.1
    posts = [-L / 2 + 0.6, 0.0, L / 2 - 0.6]
    n = max(3, int(round((H - 0.4) / 0.52)))
    for x in posts:
        out += [Box("rack_post", x, back, 0, 0.12, 0.18, H), Box("rack_post", x, 0.0, 0, 0.12, D - 0.02, 0.13)]
        for k in range(1, n):
            z = 0.13 + k * (H - 0.35) / (n - 1)
            out.append(Beam("rack_beam", (x, back - 0.08, z), (x, -D / 2 + 0.12, z), 0.07, 0.08))
            out.append(Box("rack_beam", x, -D / 2 + 0.1, z + 0.02, 0.05, 0.025, 0.08))
    out += [Beam("rack_post", (posts[0], back + 0.05, z), (posts[2], back + 0.05, z), 0.03, 0.06) for z in (0.5, H - 0.4)]
    if near:
        out += [Beam("rack_post", (posts[i], back + 0.05, 0.55), (posts[i + 1], back + 0.05, H - 0.45), 0.02, 0.04) for i in (0, 1)]
    for k in range(n):
        z = 0.13 if k == 0 else 0.13 + k * (H - 0.35) / (n - 1) + 0.04
        if k and rng.random() < 0.08:
            continue
        y, room = back - 0.16, (H - 0.35) / (n - 1) - 0.13
        while y > -D / 2 + 0.24:
            what = rng.choice(("tube", "tube", "round", "box", "box", "angle", "beam", "flat", "gap"))
            ln, end = rng.choice((2.95, 2.95, 2.8, 2.2, 1.6)) * L / 6.0, rng.choice(("mark_red", "mark_yellow", "mark_blue", "mark_white"))
            x0 = -ln + (L / 2 - 0.03 - ln) * rng.uniform(-1, 1)
            m = rng.choice(("mill_steel", "mill_steel", "bare_steel", "zinc"))
            if what == "gap":
                y -= 0.12
                continue
            if what in ("tube", "round"):
                r = rng.choice((0.024, 0.03, 0.044, 0.057))
                for i in range(rng.randint(2, 4)):
                    for j in range(2 if r < 0.035 else 1):
                        if y - r < -D / 2 + 0.14:
                            break
                        dx = rng.uniform(-0.03, 0.03)
                        zc = z + r + j * 2 * r
                        out.append(Tube(m, (x0 + dx, y - r, zc), (x0 + 2 * ln + dx - 0.03, y - r, zc), r, 12 if near else 6))
                        out.append(Tube(end, (x0 + dx - 0.001, y - r, zc), (x0 + dx + 0.05, y - r, zc), r + 0.0008, 12 if near else 6))
                        if near and what == "tube":
                            out.append(Tube("steel_black", (x0 + dx - 0.002, y - r, zc), (x0 + dx, y - r, zc), r * 0.86, 12))
                    y -= 2 * r + 0.004
            elif what == "box":
                a = rng.choice((0.04, 0.06, 0.08, 0.1))
                for i in range(rng.randint(1, 3)):
                    for j in range(rng.randint(1, max(1, min(3, int(room / a))))):
                        if y - a < -D / 2 + 0.14:
                            break
                        dx = rng.uniform(-0.03, 0.03)
                        out.append(Box(m, x0 + ln + dx, y - a / 2, z + j * a, 2 * ln - 0.06, a * 0.98, a * 0.98))
                        out.append(Box(end, x0 + dx + 0.054, y - a / 2, z + j * a, 0.05, a * 0.99, a * 0.985))
                        if near:
                            out.append(Box("steel_black", x0 + dx + 0.028, y - a / 2, z + j * a + a * 0.08, 0.002, a * 0.82, a * 0.82))
                    y -= a + 0.004
            elif what == "angle":
                a = rng.choice((0.05, 0.07))
                for j in range(rng.randint(1, 3)):
                    out += [Box(m, x0 + ln, y - a / 2 - j * 0.012, z + j * 0.006, 2 * ln - 0.06, a, 0.006),
                            Box(m, x0 + ln, y - 0.003 - j * 0.012, z + j * 0.006, 2 * ln - 0.06, 0.006, a)]
                y -= a + 0.04
            elif what == "beam" and y - 0.16 > -D / 2 + 0.12:
                h, b = (min(0.16, room), 0.16)
                out += [Box(m, x0 + ln, y - b / 2, z, 2 * ln - 0.06, b, 0.01), Box(m, x0 + ln, y - b / 2, z + h - 0.01, 2 * ln - 0.06, b, 0.01),
                        Box(m, x0 + ln, y - b / 2, z + 0.01, 2 * ln - 0.06, 0.008, h - 0.02)]
                y -= b + 0.01
            else:
                w = rng.choice((0.06, 0.1))
                out += [Box(m, x0 + ln + rng.uniform(-0.02, 0.02), y - w / 2, z + j * 0.010, 2 * ln - 0.1, w, 0.01) for j in range(rng.randint(2, 6))]
                y -= w + 0.02
            y -= rng.choice((0.0, 0.02, 0.06))
    return out


def _desk(rng, L, D, H, near) -> list:
    top, leg = rng.choice(("desk_top", "desk_top", "desk_oak")), rng.choice(("steel_light", "steel_black", "zinc"))
    out = [_rbox(top, 0, 0, H - 0.026, L, D, 0.026, 0.004, 1) if near else Box(top, 0, 0, H - 0.026, L, D, 0.026)]
    for s in (-1, 1):
        x = s * (L / 2 - 0.08)
        out += [Box(leg, x, 0, 0.02, 0.05, 0.07, H - 0.046), Box(leg, x, 0, 0, 0.06, D - 0.1, 0.025), Box(leg, x, 0, H - 0.05, 0.05, D - 0.16, 0.024)]
    out.append(Box(leg, 0, 0.12, H - 0.07, L - 0.2, 0.04, 0.03))
    s = rng.choice((-1, 1))
    out.append(Box("steel_black", s * (L / 2 - 0.36), 0.08, 0, 0.36, 0.51, 0.05))
    out += _drawers("steel_light", "steel_light", s * (L / 2 - 0.36), 0.08, 0.05, 0.4, 0.55, 0.52, (1, 1, 1.8), near)
    c = -s * rng.uniform(0.02, 0.2)                                  # where the user sits
    for k in range(rng.choice((1, 2, 2))):
        two = rng.random() < 0.9
        x, a = c + (k * 0.6 - 0.3 if two else 0.0) * (1 if k else 1), (0.16 if k else -0.16)
        mon = [_rbox("plastic_black", 0, 0, 0.13, 0.56, 0.03, 0.34, 0.006, 1) if near else Box("plastic_black", 0, 0, 0.13, 0.56, 0.03, 0.34),
               Box("monitor", 0, -0.0165, 0.145, 0.53, 0.002, 0.305), Box("plastic_black", 0, 0.03, 0.0, 0.04, 0.03, 0.25),
               Box("plastic_black", 0, 0.03, 0.0, 0.22, 0.16, 0.01)]
        x = max(-L / 2 + 0.33, min(L / 2 - 0.33, x))
        out += place(mon, x, D / 2 - 0.2, H, -a)
    if near:
        out += [_rbox("plastic_black", c, -0.12, H, 0.43, 0.13, 0.018, 0.005, 1), Box("plastic_grey", c, -0.12, H + 0.0165, 0.40, 0.105, 0.004),
                _rbox("plastic_black", c + 0.3, -0.12, H, 0.06, 0.1, 0.03, 0.013, 2)]
        for _ in range(rng.randint(1, 3)):
            out.append(Box("paper", s * rng.uniform(0.35, L / 2 - 0.2), rng.uniform(-0.2, 0.05), H + 0.0004, 0.21, 0.297, rng.uniform(0.001, 0.02), rng.uniform(-0.4, 0.4)))
        if rng.random() < 0.7:
            out += _cup(s * (L / 2 - 0.5), 0.1, H)
        for k in range(rng.randint(0, 5)):                           # binders
            out.append(Box(rng.choice(("box_blue", "box_grey", "plastic_black", "box_red")), s * (L / 2 - 0.1 - 0.075 * k), D / 2 - 0.17, H, 0.07, 0.28, 0.31))
    out += place(_chair(near), c + rng.uniform(-0.12, 0.12), -D / 2 - rng.uniform(0.0, 0.32), 0.0, rng.uniform(-0.7, 0.7))
    return out


@_detailed()
def _chair(near) -> list:
    """An office chair, its back to −y."""
    seg = 12 if near else 6
    out = [Tube("plastic_black", (0, 0, 0.08), (0, 0, 0.43), 0.027, seg)]
    for i in range(5):
        a = 2 * math.pi * i / 5 + 0.3
        x, y = 0.27 * math.cos(a), 0.27 * math.sin(a)
        out.append(Beam("plastic_black", (0, 0, 0.1), (x, y, 0.075), 0.045, 0.03))
        out.append(Sphere("rubber", (x, y, 0.029), 0.029, 8 if near else 6))
    if near:
        out += [_rbox("chair", 0, 0, 0.43, 0.48, 0.46, 0.075, 0.032, 3), _rbox("chair", 0, -0.235, 0.6, 0.44, 0.06, 0.48, 0.028, 3),
                Beam("plastic_black", (0, -0.12, 0.43), (0, -0.27, 0.72), 0.07, 0.02)]
        for s in (-1, 1):
            out += [Box("plastic_black", s * 0.27, -0.02, 0.45, 0.035, 0.05, 0.2), _rbox("plastic_black", s * 0.27, -0.0, 0.64, 0.065, 0.25, 0.03, 0.012, 2)]
    else:
        out += [Box("chair", 0, 0, 0.43, 0.48, 0.46, 0.075), Box("chair", 0, -0.235, 0.6, 0.44, 0.06, 0.48)]
    return out


def _drawer_unit(rng, L, D, H, near) -> list:
    b = rng.choice(("steel_grey", "steel_light", "steel_blue"))
    out = [Box("steel_black", 0, 0.01, 0, L - 0.04, D - 0.06, 0.08)]
    out += _drawers(b, rng.choice(("steel_light", "steel_red", b)), 0, 0.01, 0.08, L, D - 0.04, H - 0.11, rng.choice(((1, 1, 1, 1.5, 1.5, 2), (1, 1, 1.5, 2, 2))), near)
    out.append(Box("rubber", 0, 0.01, H - 0.03, L - 0.01, D - 0.05, 0.03))
    return out + _small_boxes(rng, -L / 2 + 0.05, L / 2 - 0.05, 0.12, H, 0.3, 0.2, near)


def _covered(rng, L, D, H, near) -> list:
    """A machine nobody uses for now, a tarpaulin over it down to its feet."""
    m, n = rng.choice(("tarp_green", "tarp_blue", "tarp_grey")), (96 if near else 28)
    ph, q = [rng.uniform(0, 6.28) for _ in range(4)], rng.choice((9, 11, 13))
    out = [Box("steel_grey", sx * (L / 2 - 0.35), sy * (D / 2 - 0.3), 0, 0.18, 0.18, 0.2) for sx in (-1, 1) for sy in (-1, 1)]

    def skin(cx, rx, ry, z0, z1, drop):
        rings, k = [], (12 if near else 6)
        for j in range(k + 1):
            f = j / k                                                # 0 = the hem, 1 = the top's edge
            z, a = z0 + (z1 - z0) * f, (1 - f) ** 1.4 * drop
            ring = []
            for i, (x, y, _z) in enumerate(_oval(rx * (0.94 + 0.03 * (1 - f)), ry * (0.94 + 0.03 * (1 - f)), 0, 6.0, n)):
                t = 2 * math.pi * i / n
                g = 1.0 - a * (0.5 + 0.5 * math.sin(q * t + ph[0] + 0.5 * f)) - a * 0.5 * (0.5 + 0.5 * math.sin(2.7 * q * t + ph[1]))
                ring.append((cx + x * g, y * g, z + (0.03 * math.sin(5 * t + ph[2]) + 0.03 if j == 0 else 0.0)))
            rings.append(tuple(ring))
        for f in (0.975, 0.9, 0.6, 0.25):                            # over the edge and a little sunk in the middle
            rings.append(tuple((cx + (x - cx) * f, y * f, z1 + 0.03 * (1 if f > 0.7 else f) + 0.012 * math.sin(3 * x + ph[3]))
                               for x, y, _z in rings[k]))
        return Loft(m, tuple(rings), True, True, True)
    s = rng.choice((-1, 1))
    out.append(skin(0.0, L / 2, D / 2, 0.06, H * 0.62, 0.10))
    out.append(skin(s * L * 0.2, L * 0.27, D * 0.4, H * 0.55, H - 0.04, 0.05))
    if near:                                                         # a rope round it
        out.append(P.sweep("sack", [(x, y, H * 0.42 + 0.02 * math.sin(4 * i)) for i, (x, y, _z) in enumerate(_oval(L / 2 * 0.965, D / 2 * 0.965, 0, 6.0, 48))] +
                           [(L / 2 * 0.965, 0.0, H * 0.42)], 0.007, 6, False))
    return out


def _weld_table(rng, L, D, H, near) -> list:
    out = [_rbox("mill_steel", 0, 0, H - 0.1, L, D, 0.1, 0.006, 1) if near else Box("mill_steel", 0, 0, H - 0.1, L, D, 0.1)]
    out += _legs("steel_blue", L, D, H - 0.1, 0.09, 0.1)
    if near:                                                         # its rows of holes
        nx, ny = int(L / 0.1) - 1, int(D / 0.1) - 1
        out += [Tube("steel_black", (-L / 2 + 0.1 * (i + 1), -D / 2 + 0.1 * (j + 1), H - 0.0005), (-L / 2 + 0.1 * (i + 1), -D / 2 + 0.1 * (j + 1), H + 0.0006), 0.014, 8)
                for i in range(nx) for j in range(ny)]
    x, y = rng.uniform(-0.3, 0.1), rng.uniform(-0.1, 0.1)            # a frame being welded, clamps on it
    for a, b in (((-0.45, -0.25), (0.45, -0.25)), ((-0.45, 0.25), (0.45, 0.25)), ((-0.42, -0.22), (-0.42, 0.22)), ((0.42, -0.22), (0.42, 0.22))):
        out.append(Beam("bare_steel", (x + a[0], y + a[1], H + 0.03), (x + b[0], y + b[1], H + 0.03), 0.06, 0.06))
    for cx, cy in ((x - 0.42, y - 0.36), (x + 0.42, y + 0.36)):
        out += [Tube("zinc", (cx, cy, H), (cx, cy, H + 0.3), 0.012, 10), Beam("zinc", (cx, cy, H + 0.2), (cx, y + (cy - y) * 0.7, H + 0.2), 0.02, 0.03),
                Tube("zinc", (cx, y + (cy - y) * 0.7, H + 0.07), (cx, y + (cy - y) * 0.7, H + 0.28), 0.009, 8), Tube("handle_red", (cx, y + (cy - y) * 0.7, H + 0.24), (cx, y + (cy - y) * 0.7, H + 0.34), 0.016, 8)]
    return out


def _trestles(rng, L, D, H, near) -> list:
    out = []
    for x in (-L * 0.32, L * 0.32):
        out.append(Box("guard", x, 0, H - 0.1, 0.1, D - 0.1, 0.1))
        for sy in (-1, 1):
            for sx in (-1, 1):
                out.append(Beam("guard", (x + sx * 0.2, sy * (D / 2 - 0.12), 0.0), (x + sx * 0.03, sy * (D / 2 - 0.2), H - 0.1), 0.05, 0.05))
        out.append(Beam("guard", (x, -D / 2 + 0.17, 0.3), (x, D / 2 - 0.17, 0.3), 0.04, 0.04))
    if rng.random() < 0.5:
        for k in range(rng.randint(2, 5)):
            out.append(Box("mill_steel", rng.uniform(-0.05, 0.05), rng.uniform(-0.02, 0.02), H + k * 0.013, L - 0.12, D - 0.1, 0.012, rng.uniform(-0.01, 0.01)))
    else:
        out += [Box("mill_steel", 0, 0, H, L - 0.06, 0.16, 0.012), Box("mill_steel", 0, 0, H + 0.148, L - 0.06, 0.16, 0.012), Box("mill_steel", 0, 0, H + 0.012, L - 0.06, 0.009, 0.136)]
        out += [Tube("bare_steel", (-L / 2 + 0.05, y, H + 0.05), (L / 2 - 0.05, y, H + 0.05), 0.05, 20 if near else 8) for y in (-0.3, 0.32)]
    return out


# Parked hand truck, metres. A 115 mm stroke takes the forks from 85 to 200 mm.
FORK_TOP = 0.085


def truck_stations(length):
    """Fork tip, heel and steering axis, shared by all three forms."""
    tip = -length / 2 + 0.025
    return tip, tip + 1.15, tip + 1.34


def _pallet_truck(rng, L, D, H, near) -> list:
    """Its forks to −x, its handle at +x."""
    tip, heel, p = truck_stations(L)
    m, n = "guard", 20 if near else 10
    out = []
    for y in (-0.19, 0.19):
        out.append(Box(m, (tip + heel) / 2, y, FORK_TOP - 0.055, heel - tip, 0.16, 0.055))
        for xx in (tip + 0.122, tip + 0.222):
            out.append(Tube("rubber", (xx, y - 0.037, 0.04), (xx, y + 0.037, 0.04), 0.04, n))
        out.append(Box(m, heel - 0.014, y, 0.075, 0.083, 0.14, 0.224))
    out += [Box(m, heel, 0, 0.052, 0.065, 0.49, 0.25),
            Box(m, (heel + p) / 2, 0, 0.276, p - heel + 0.089, 0.096, 0.052),
            Tube("steel_black", (p, 0, 0.085), (p, 0, 0.246), 0.047, n),
            Tube("chrome", (p, 0, 0.24), (p, 0, 0.29), 0.02, n),
            Box("steel_black", p + 0.055, 0, 0.185, 0.105, 0.06, 0.052),
            Tube("rubber", (p, -0.09, 0.09), (p, -0.02, 0.09), 0.09, n),
            Tube("rubber", (p, 0.02, 0.09), (p, 0.09, 0.09), 0.09, n),
            Tube(m, (p + 0.086, 0, 0.21), (p + 0.17, 0, H - 0.17), 0.018, 10)]
    ring = [(p + 0.17, 0, H - 0.17), (p + 0.175, -0.11, H - 0.1), (p + 0.185, -0.11, H - 0.02),
            (p + 0.185, 0.11, H - 0.02), (p + 0.175, 0.11, H - 0.1), (p + 0.17, 0, H - 0.17)]
    out.append(P.sweep("plastic_black", P.rounded_path(ring, 0.03, 3 if near else 1), 0.013, 10 if near else 6, True))
    return out


def _drums(rng, L, D, H, near) -> list:
    out = [Box("grating", 0, s * (D / 2 - 0.02), 0, L, 0.04, 0.2) for s in (-1, 1)] + [Box("grating", s * (L / 2 - 0.02), 0, 0, 0.04, D - 0.08, 0.2) for s in (-1, 1)]
    out.append(Box("grating", 0, 0, 0.0, L - 0.08, D - 0.08, 0.02))
    out += [Box("zinc", -L / 2 + 0.05 + 0.1 * i, 0, 0.17, 0.012, D - 0.08, 0.028) for i in range(int(L / 0.1))] if near else [Box("zinc", 0, 0, 0.17, L - 0.08, D - 0.08, 0.028)]
    spots = [(-0.3, -0.3), (0.3, -0.3), (-0.3, 0.3), (0.3, 0.3)]
    rng.shuffle(spots)
    for x, y in spots[: rng.randint(2, 4)]:
        out += place(_drum(rng.choice(("drum_blue", "drum_black", "steel_green", "steel_red")), 0.88, near), x, y, 0.2, rng.uniform(0, 6))
    return out


_MAKE = {"workbench": _workbench, "cabinet": _cabinet, "bin": _bin, "pallet": _pallet_thing, "shelf": _shelf, "screen": _screen,
         "steel_rack": _steel_rack, "desk": _desk, "drawers": _drawer_unit, "covered": _covered, "weld_table": _weld_table,
         "trestles": _trestles, "pallet_truck": _pallet_truck, "drums": _drums}
_PROPS = {"gas_rack": (P.gas_rack_detailed, P.gas_rack_light), "trolley": (P.tool_trolley_detailed, P.tool_trolley_light),
          "ibc": (P.ibc_detailed, P.ibc_light)}
BOARD = 1000                            # added to a bench's look: a tool board at its back


def shapes(kind: str, look: int = 0, length: float | None = None, depth: float | None = None, height: float | None = None,
           near: bool = True, levels: int = 0) -> list:
    """A thing in its own frame: its middle at (0, 0), the floor at 0, its front at −y. Racking: only its steel
    (``rack_loads`` = where its goods stand)."""
    ln, dp, hi = KINDS[kind].size
    L, D, H = length or ln, depth or dp, height or hi
    if kind in _PROPS:
        return _PROPS[kind][0 if near else 1]()
    if kind == "racking":
        return _rack_steel(L, D, levels or 1, near)
    rng = random.Random(_seed(kind, look % BOARD))
    if kind == "workbench":
        return _workbench(rng, L, D, H, near, look >= BOARD)
    if kind == "cabinet":
        return _cabinet(rng, L, D, H, near, look)
    return _MAKE[kind](rng, L, D, H, near)


# --------------------------------------------------------------------------------------------------------- racking

def bays(length: float) -> int:
    return max(1, int(round(length / BAY)))


def _rack_steel(L, D, levels, near) -> list:
    """Two rows back to back: uprights with struts, a pair of beams per level (the first pallets stand on the floor),
    guards at the ends."""
    n, h = bays(L), levels * LEVEL + 0.3
    w, d = L / n, D / 2 - 0.1
    out = []
    for side in (-1, 1):
        yc = side * (D / 4 + 0.05)
        ys = (yc - d / 2 + 0.05, yc + d / 2 - 0.05)
        for i in range(n + 1):
            x = -L / 2 + 0.05 + (L - 0.1) * i / n
            for y in ys:
                out.append(Box("rack_post", x, y, 0, 0.09, 0.075, h))
                if near:
                    out.append(Box("zinc", x, y, 0, 0.14, 0.12, 0.008))
            steps = max(2, int(h / 1.1))
            for k in range(steps):
                z0, z1 = 0.2 + (h - 0.4) * k / steps, 0.2 + (h - 0.4) * (k + 1) / steps
                a, b = ys if k % 2 else ys[::-1]
                if near:
                    out.append(Beam("rack_post", (x, a, z0), (x, b, z1), 0.03, 0.03))
                if near or k % 2 == 0:
                    out.append(Beam("rack_post", (x, a, z0), (x, b, z0), 0.03, 0.03))
        for k in range(1, levels):
            for y in ys:
                for i in range(n) if near else (None,):
                    xm, ww = (-L / 2 + w * (i + 0.5), w - 0.1) if i is not None else (0.0, L - 0.1)
                    out.append(Box("rack_beam", xm, y, k * LEVEL - 0.12, ww, 0.05, 0.12))
        for s in (-1, 1):                                            # yellow guards before the end frames' posts
            x, y = s * (L / 2 - 0.035), side * (D / 2 - 0.07)
            out.append(Box("guard", x, y, 0, 0.07, 0.14, 0.4))
    return out


def rack_loads(length: float, depth: float, levels: int, load: float, look: int) -> list:
    """Where the goods of a rack stand: [(x, y, z, turn in radians, which of ``LOADS``)]. ``load`` 0 … 1 = how full."""
    rng = random.Random(_seed("rack", look, round(length, 2), levels))
    n, out = bays(length), []
    w, last = length / n, -1
    for side in (-1, 1):
        y = side * (depth / 4 + 0.05)
        for i in range(n):
            full = min(1.0, max(0.05, load + rng.uniform(-0.25, 0.2)))   # a busy bay, a nearly empty one
            for k in range(levels):
                for j in range(3):
                    if rng.random() >= full:
                        continue
                    which = rng.randrange(LOADS)
                    if which == last:
                        which = (which + 1) % LOADS
                    last = which
                    x = -length / 2 + w * i + 0.09 + (w - 0.18) * (j + 0.5) / 3
                    out.append((x + rng.uniform(-0.015, 0.015), y + rng.uniform(-0.03, 0.03), k * LEVEL,
                                math.pi / 2 * (1 if rng.random() < 0.5 else -1) + rng.uniform(-0.025, 0.025), which))
    return out


@functools.lru_cache(maxsize=None)
def _load_of(which: int) -> tuple:
    rng = random.Random(_seed("load", which))
    what = GOODS[which % len(GOODS)]
    h = {"drums": 0.88, "coil": 0.75, "tubes": 0.6, "part": 0.8}.get(what) or rng.uniform(0.45, 1.42)
    return what, h, rng.random()


def load_shapes(which: int, near: bool = True) -> list:
    """One pallet of goods of the racks (1.2 x 0.8 m, at most 1.6 m high)."""
    what, h, s = _load_of(which)
    rng = random.Random(_seed("goods", which, s))
    if what == "empties":
        return _goods(rng, what, h, near)
    return _pallet(rng, near) + place(_goods(rng, what, h, near), 0.0, 0.0, PALLET_H)


# --------------------------------------------------------------------------------------------------------- the rows

def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and abs(v) < 1e6


def rows(ws) -> list:
    """The rows that can be drawn (a damaged one, or a kind of a newer app, is left where it is and not drawn)."""
    got, out, ids = ws.more.get(KEY) if ws is not None and isinstance(ws.more, dict) else None, [], set()
    for q in got if isinstance(got, list) else ():
        if not isinstance(q, dict) or q.get("kind") not in KINDS or not isinstance(q.get("id"), str) or q["id"] in ids:
            continue
        if not all(_num(q.get(k)) for k in ("x", "y", "turn", "length", "depth", "height")):
            continue
        if not all(0.05 <= q[k] <= 100.0 for k in ("length", "depth", "height")):
            continue
        if q["kind"] == "racking" and not (_num(q.get("levels")) and 1 <= q["levels"] <= 20):
            continue
        ids.add(q["id"])
        out.append(q)
    return out


def number(ws) -> int:
    """The number of the things inside (0 = the workshop was not generated)."""
    g = ws.more.get("generated") if isinstance(ws.more, dict) else None
    n = (g.get("things", g.get("seed")) if isinstance(g, dict) else 0) or 0
    return n if isinstance(n, int) else 0


def look_of(q: dict, n: int = 0, wall_free: bool = False) -> int:
    """Which one of its kind a row is. Neighbours of a kind follow each other through the looks, so two side by side
    never are the same. ``wall_free`` = a bench with no window behind it gets a tool board."""
    if _num(q.get("look")):
        return int(q["look"])
    digits = "".join(c for c in q["id"] if c.isdigit())
    i, k = int(digits[-6:] or 0), KINDS[q["kind"]].looks
    look = (i + _seed(n, q["kind"]) % 997) % k
    return look + BOARD if q["kind"] == "workbench" and wall_free and _seed(n, q["id"], "board") % 4 else look


def slack(q: dict, n: int = 0) -> tuple:
    """(turn in degrees, dx, dy) an untouched thing stands off its row: nobody puts things down like a ruler. A thing
    the user put down stands exactly where he put it."""
    turn, off = KINDS[q["kind"]].slack
    if q.get("hand") or not (turn or off):
        return 0.0, 0.0, 0.0
    rng = random.Random(_seed(n, q["id"], q["kind"]))
    return rng.uniform(-turn, turn), rng.uniform(-off, off), rng.uniform(-off, off)


def outline(q: dict, grow: float = 0.0) -> list:
    """The four corners of the floor a thing stands on."""
    sx, sy = (q["size"][0], q["size"][1]) if isinstance(q.get("size"), list) and len(q["size"]) == 3 else (1.0, 1.0)
    a, b, t = q["length"] * abs(sx) / 2 + grow, q["depth"] * abs(sy) / 2 + grow, math.radians(q["turn"])
    c, s = math.cos(t), math.sin(t)
    return [(q["x"] + c * x - s * y, q["y"] + s * x + c * y) for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))]


def overlap(p: list, q: list, tol: float = 0.005) -> bool:
    """Do two outlines (convex, in order) lie over each other by more than ``tol`` metres?"""
    for poly in (p, q):
        for i in range(len(poly)):
            (ax, ay), (bx, by) = poly[i], poly[(i + 1) % len(poly)]
            nx, ny = by - ay, ax - bx
            ln = math.hypot(nx, ny)
            if ln < 1e-9:
                continue
            u = [(x * nx + y * ny) / ln for x, y in p]
            v = [(x * nx + y * ny) / ln for x, y in q]
            if min(max(u), max(v)) - max(min(u), min(v)) <= tol:
                return False
    return True


def free_id(ids: set) -> str:
    n = 1 + max((int(i[1:]) for i in ids if i[:1] == "t" and i[1:].isdigit()), default=0)
    ids.add(f"t{n}")
    return f"t{n}"


def carried(new: list, hand: list) -> list:
    """The rows of a workshop made again, ``new``, with the things the user had put down, ``hand``: they stay, and a new
    thing that would stand in one of them gives way."""
    here = {q["id"] for q in new if q.get("hand")}
    mine = [dict(q) for q in hand if q["id"] not in here]
    if not mine:
        return new
    spots = [outline(q) for q in mine if _num(q.get("up")) is False or q.get("up", 0.0) < 0.05]
    out = [q for q in new if q.get("hand") or not (q.get("kind") in KINDS and all(_num(q.get(k)) for k in ("x", "y", "turn", "length", "depth"))
                                                   and any(overlap(outline(q), s) for s in spots))]
    ids = {q["id"] for q in out if isinstance(q, dict) and isinstance(q.get("id"), str)}
    for q in mine:
        if q["id"] in ids:
            q["id"] = free_id(ids)
        ids.add(q["id"])
    return out + mine


# -- with the building ---------------------------------------------------------------------------------------------------

def move(q, go, turn: float) -> None:
    """A row that rides along: ``go(x, y)`` = the building's move, ``turn`` in degrees."""
    if isinstance(q, dict) and _num(q.get("x")) and _num(q.get("y")):
        q["x"], q["y"] = go(float(q["x"]), float(q["y"]))
        if _num(q.get("turn")):
            q["turn"] = (float(q["turn"]) + turn) % 360.0


# -- what is wrong with them ---------------------------------------------------------------------------------------------

def problems(ws) -> list:
    """What the page says about the things the user put down: one that stands in a wall or a column, before a door, or
    outside a building it stood in. (The generator's own are clear of all that.) They are never moved or taken away."""
    mine = [q for q in rows(ws) if q.get("hand") and q.get("up", 0.0) < 0.5]
    if not mine:
        return []
    from . import workshop_doors as D
    out = []
    boxes = []
    for w in ws.walls:
        if w.a in ws.nodes and w.b in ws.nodes:
            (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
            ln = math.hypot(bx - ax, by - ay)
            if ln < 1e-6:
                continue
            nx, ny = -(by - ay) / ln * w.thickness / 2, (bx - ax) / ln * w.thickness / 2
            ux, uy = (bx - ax) / ln, (by - ay) / ln
            cuts = sorted((max(0.0, o.at - o.width / 2), min(ln, o.at + o.width / 2)) for o in ws.openings
                          if o.wall == w.id and o.kind != "window")
            at = 0.0
            for a, b in [*cuts, (ln, ln)]:                           # the wall between its doors
                if a - at > 0.01:
                    boxes.append(("a wall", [(ax + ux * s + nx * k, ay + uy * s + ny * k) for s, k in ((at, 1), (at, -1), (a, -1), (a, 1))]))
                at = max(at, b)
    frames = W.room_frames(ws)
    for rf in frames.values():
        r = max(rf.section[0], rf.section[1]) / 2.0
        boxes += [("a column", [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]) for x, y, _t in rf.columns]
    for o in ws.openings:
        if o.kind not in D.KINDS:
            continue
        try:
            spec = W.opening_spec(ws, o.id)
            boxes += [("the way through a door", [tuple(p[:2]) for p in b[1]]) for b in D.taken_in(spec, D.door_of(o)) if b[0] in ("way", "leaf", "gate")]
        except (W.WorkshopError, KeyError, ValueError):
            continue
    for q in mine:
        o, name = outline(q, -0.01), KINDS[q["kind"]].words.lower()
        hit = next((what for what, b in boxes if overlap(o, b, 0.03)), "")
        gone = q.get("in") and not any(W._point_in(rf.outline, q["x"], q["y"]) for rf in frames.values())
        if hit or gone:
            out.append(W.Problem("thing", f"The {name} you put down now stands " + ("outside the building" if gone else f"in {hit}")
                                 + ": move it, or delete it.", ("workshop", ""), {}, False))
    return out


def board_fits(ws, q: dict) -> bool:
    """Is there a plain wall right behind a bench – no window or door above it? Then it may have a tool board."""
    t = math.radians(q["turn"])
    ux, uy, nx, ny = math.cos(t), math.sin(t), -math.sin(t), math.cos(t)          # along the bench, out of its back
    bx, by = q["x"] + nx * q["depth"] / 2, q["y"] + ny * q["depth"] / 2
    for w in ws.walls:
        if w.a not in ws.nodes or w.b not in ws.nodes:
            continue
        (ax, ay), (cx, cy) = ws.nodes[w.a], ws.nodes[w.b]
        ln = math.hypot(cx - ax, cy - ay)
        if ln < 1e-6:
            continue
        dx, dy = (cx - ax) / ln, (cy - ay) / ln
        if abs(dx * ux + dy * uy) < 0.98:
            continue
        s, off = (bx - ax) * dx + (by - ay) * dy, (bx - ax) * -dy + (by - ay) * dx
        ahead = (ax + dx * s - bx) * nx + (ay + dy * s - by) * ny
        if abs(off) > w.thickness / 2 + 0.45 or ahead < 0.0 or not 0.0 < s < ln:
            continue
        a, b = s - q["length"] / 2, s + q["length"] / 2
        return not any(o.wall == w.id and o.at - o.width / 2 < b and o.at + o.width / 2 > a for o in ws.openings)
    return False
