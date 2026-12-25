"""Steel sections (task 0859a). ``Beam``: HEA, HEB, HEM, IPE and UPE, drawn along a line or on a face.

**Sizes** (mm: h height, b width, tw web, tf flange, r root radius), read 23 Dec 2026 from the PyPI package
``structuralcodes`` 0.8.0, ``geometry/profiles/_he.py``, ``_ipe.py``, ``_upe.py`` (Euronorm 53-62, 19-57; Apache-2.0,
numbers only); h, b, tw, tf compared with FreeCAD's ``Mod/BIM/Presets/profiles.csv`` (tests hold a few rows of it).

Task 0859d adds ``Angle``, ``Channel`` (UPN), ``FlatBar``, ``Tube`` (square, rectangular), ``RoundTube``, each cut square or at
an angle, ``Column`` (a beam with a foot plate and an end plate) and ``HolePlate``. **Sizes**, read 24 Dec 2026:

- angles with equal legs, UPN: ``structuralcodes`` 0.8.0, ``_l.py``, ``_upn.py``. The flanges of a UPN: 8 % slope up to 300 mm, 5 % above
  (that file; steel makers' lists say the same); their thickness is measured half way along the flange;
- tubes: PyPI ``eurocodepy`` 2027.1.0 (MIT), ``data/shs_``, ``rhs_``, ``chs_profiles_euro.json``; outer corners 1.5 x the wall (its ``r``),
  inner ones 1 x; its weights are held against the drawn sections by a test;
- flat bars: thicknesses of EN 10058:2018 table 1 and the widths named in dealers' lists (Syrostahl, Klöckner), read **as search
  results, not opened**. Widths 40, 70, 80 and 90: no source seen. Any width between is made when asked;
- plates, their bolts and hole distances: **our own choice** (the biggest bolt that fits beside web and flange), no standard joint.

**What a cut end cannot be:** the library's pieces have no slanted face on a round shape. So a section with a cut end is drawn from
flat walls (its small corner radii sharp, a UPN's flanges level), and a round tube can only be cut square.
"""
from __future__ import annotations

import math
import re

import numpy as np

from . import Arrow, Field, Kind, Typed, between, nearest, num, numbers, say, unused
from .fasteners import HOLE, nut_on
from .shapes import Copies, Plate, T, arc, circle, poly

SECTIONS = {
    "HEA": {100: (96, 100, 5, 8, 12), 120: (114, 120, 5, 8, 12), 140: (133, 140, 5.5, 8.5, 12), 160: (152, 160, 6, 9, 15),
            180: (171, 180, 6, 9.5, 15), 200: (190, 200, 6.5, 10, 18), 220: (210, 220, 7, 11, 18), 240: (230, 240, 7.5, 12, 21),
            260: (250, 260, 7.5, 12.5, 24), 280: (270, 280, 8, 13, 24), 300: (290, 300, 8.5, 14, 27), 320: (310, 300, 9, 15.5, 27),
            340: (330, 300, 9.5, 16.5, 27), 360: (350, 300, 10, 17.5, 27), 400: (390, 300, 11, 19, 27), 450: (440, 300, 11.5, 21, 27),
            500: (490, 300, 12, 23, 27), 550: (540, 300, 12.5, 24, 27), 600: (590, 300, 13, 25, 27), 650: (640, 300, 13.5, 26, 27),
            700: (690, 300, 14.5, 27, 27), 800: (790, 300, 15, 28, 30), 900: (890, 300, 16, 30, 30), 1000: (990, 300, 16.5, 31, 30)},
    "HEB": {100: (100, 100, 6, 10, 12), 120: (120, 120, 6.5, 11, 12), 140: (140, 140, 7, 12, 12), 160: (160, 160, 8, 13, 15),
            180: (180, 180, 8.5, 14, 15), 200: (200, 200, 9, 15, 18), 220: (220, 220, 9.5, 16, 18), 240: (240, 240, 10, 17, 21),
            260: (260, 260, 10, 17.5, 24), 280: (280, 280, 10.5, 18, 24), 300: (300, 300, 11, 19, 27), 320: (320, 300, 11.5, 20.5, 27),
            340: (340, 300, 12, 21.5, 27), 360: (360, 300, 12.5, 22.5, 27), 400: (400, 300, 13.5, 24, 27), 450: (450, 300, 14, 26, 27),
            500: (500, 300, 14.5, 28, 27), 550: (550, 300, 15, 29, 27), 600: (600, 300, 15.5, 30, 27), 650: (650, 300, 16, 31, 27),
            700: (700, 300, 17, 32, 27), 800: (800, 300, 17.5, 33, 30), 900: (900, 300, 18.5, 35, 30), 1000: (1000, 300, 19, 36, 30)},
    "HEM": {100: (120, 106, 12, 20, 12), 120: (140, 126, 12.5, 21, 12), 140: (160, 146, 13, 22, 12), 160: (180, 166, 14, 23, 15),
            180: (200, 186, 14.5, 24, 15), 200: (220, 206, 15, 25, 18), 220: (240, 226, 15.5, 26, 18), 240: (270, 248, 18, 32, 21),
            260: (290, 268, 18, 32.5, 24), 280: (310, 288, 18.5, 33, 24), 300: (340, 310, 21, 39, 27), 320: (359, 309, 21, 40, 27),
            340: (377, 309, 21, 40, 27), 360: (395, 308, 21, 40, 27), 400: (432, 307, 21, 40, 27), 450: (478, 307, 21, 40, 27),
            500: (524, 306, 21, 40, 27), 550: (572, 306, 21, 40, 27), 600: (620, 305, 21, 40, 27), 650: (668, 305, 21, 40, 27),
            700: (716, 304, 21, 40, 27), 800: (814, 303, 21, 40, 30), 900: (910, 302, 21, 40, 30), 1000: (1008, 302, 21, 40, 30)},
    "IPE": {80: (80, 46, 3.8, 5.2, 5), 100: (100, 55, 4.1, 5.7, 7), 120: (120, 64, 4.4, 6.3, 7), 140: (140, 73, 4.7, 6.9, 7),
            160: (160, 82, 5, 7.4, 9), 180: (180, 91, 5.3, 8, 9), 200: (200, 100, 5.6, 8.5, 12), 220: (220, 110, 5.9, 9.2, 12),
            240: (240, 120, 6.2, 9.8, 15), 270: (270, 135, 6.6, 10.2, 15), 300: (300, 150, 7.1, 10.7, 15), 330: (330, 160, 7.5, 11.5, 18),
            360: (360, 170, 8, 12.7, 18), 400: (400, 180, 8.6, 13.5, 21), 450: (450, 190, 9.4, 14.6, 21), 500: (500, 200, 10.2, 16, 21),
            550: (550, 210, 11.1, 17.2, 24), 600: (600, 220, 12, 19, 24)},
    "UPE": {80: (80, 50, 4, 7, 10), 100: (100, 55, 4.5, 7.5, 10), 120: (120, 60, 5, 8, 12), 140: (140, 65, 5, 9, 12),
            160: (160, 70, 5.5, 9.5, 12), 180: (180, 75, 5.5, 10.5, 12), 200: (200, 80, 6, 11, 13), 220: (220, 85, 6.5, 12, 13),
            240: (240, 90, 7, 12.5, 15), 270: (270, 95, 7.5, 13.5, 15), 300: (300, 100, 9.5, 15, 15), 330: (330, 105, 11, 16, 18),
            360: (360, 110, 12, 17, 18), 400: (400, 115, 13.5, 18, 18)},
}


def section(family, h, b, tw, tf, r):
    """The outline: x = the width, y = the height, the middle of its height and width at the origin."""
    x, y, w = b / 2, h / 2, tw / 2
    if family == "UPE":                                                  # the web on the left, the flanges to the right
        return poly((-x, -y), (x, -y), (x, -y + tf), (-x + tw, -y + tf, r), (-x + tw, y - tf, r), (x, y - tf), (x, y), (-x, y))
    return poly((-x, -y), (x, -y), (x, -y + tf), (w, -y + tf, r), (w, y - tf, r), (x, y - tf), (x, y), (-x, y), (-x, y - tf),
                (-w, y - tf, r), (-w, -y + tf, r), (-x, -y + tf))


class Beam(Kind):
    id, label, set = "beam", "Beam", "Steel"
    words = ("steel section", "profile", "girder", "column", "I-beam", "H-beam", "channel", "balk", "profiel", "Träger")
    start = {"family": "HEB", "size": 200, "length": 3000}
    fields = (Field("family", "Section", choices=tuple((k, k) for k in SECTIONS), unit=""),
              Field("size", "Size", 80, 1000, "", whole=True, table=tuple(sorted({k for t in SECTIONS.values() for k in t})),
                    tip="The number in the section's name: HEB 200"),
              Field("length", "Length", 10, 30000, step=10))
    places = ("face", "line")
    tries = ("HEB 200 x 3000", "IPE 240 x 2,5 m", "HEB 210")

    def table(self, key, s):
        return tuple(SECTIONS[s["family"]]) if key == "size" else super().table(key, s)

    def called(self, key, v, s):
        return f"{s['family']} {num(v)}" if key == "size" else super().called(key, v, s)

    def read(self, text, s):
        up = str(text).upper()
        m = re.search(r"\b(HEA|HEB|HEM|IPE|UPE)(?![A-Z])", up) or re.search(r"\bHE\s*\d+\s*([ABM])\b", up)
        family = {"A": "HEA", "B": "HEB", "M": "HEM"}.get(m[1], m[1]) if m else s["family"]
        other = re.search(r"\b(?!HE)([A-Z]{2,4})\s*\d", up) if not m else None
        if other and other[1] not in ("MM", "CM"):
            return Typed(s, f"{other[1]} is not one of these sections: there is {', '.join(SECTIONS)}")
        ns = numbers(text)
        if not ns and not m:
            return Typed(s, self.hint())
        typed = {"family": family, "size": ns[0].raw if ns else s["size"]}
        if len(ns) > 1:
            typed["length"] = ns[1].mm
        t = self.with_(s, **typed)
        return Typed(t.s, say(t.note, unused(ns, 2)), t.anyway)

    def text(self, s):
        return f"{s['family']} {s['size']} x {num(s['length'])}"

    def notes(self, s):
        t = SECTIONS[s["family"]]
        return "" if s["size"] in t else (f"{s['family']} {s['size']} does not exist (there is {self.near('size', s['size'], t, s)}): "
                                          "its height, width and thicknesses are worked out in between")

    def arrows(self, s):
        h, b = between(SECTIONS[s["family"]], s["size"])[:2]
        return [Arrow("length", (0, 0, s["length"]), (0, 0, 1), s["length"], label="Length"),
                Arrow("size", (0, h / 2, s["length"] / 2), (0, 1, 0), h, 2.0, "Height")]

    def pull(self, s, key, value):
        if key == "size":                                                # pulled at its height: the section nearest to it
            t = SECTIONS[s["family"]]
            hs = {row[0]: k for k, row in t.items()}
            value = hs[nearest(value, hs)] if value == value else s["size"]
        return super().pull(s, key, value)

    def parts(self, s):
        row = between(SECTIONS[s["family"]], s["size"])
        return {"": {"Beam": ("steel", [Plate(section(s["family"], *row), 0, s["length"])])}}


# ---- bars of other sections, cut square or at an angle (task 0859d) -----------------------------------------------------

ANGLES = {20: (3,), 25: (3, 4), 30: (3, 4), 35: (4,), 40: (4, 5), 45: (4.5,), 50: (4, 5, 6), 60: (5, 6, 8), 65: (7,), 70: (6, 7), 75: (6, 8),
          80: (8, 10), 90: (7, 8, 9, 10), 100: (8, 10, 12), 110: (10, 12), 120: (10, 11, 12, 13, 15), 130: (12,), 150: (10, 12, 14, 15, 18),
          160: (14, 15, 16, 17), 180: (13, 14, 15, 16, 17, 18, 19, 20), 200: tuple(range(15, 27)), 250: (*range(20, 29), 35)}
ANGLE_ROOT = {20: (3.5,), 25: (3.5,), 30: (5,), 35: (5,), 40: (6,), 45: (7,), 50: (7,), 60: (8,), 65: (9,), 70: (9,), 75: (10,), 80: (10,),
              90: (11,), 100: (12,), 110: (13,), 120: (13,), 130: (14,), 150: (16,), 160: (17,), 180: (18,), 200: (18,), 250: (18,)}
# size: (width, web, flange, root radius, toe radius)
UPN = {50: (38, 5, 7, 7, 4), 65: (42, 5.5, 7.5, 8, 4), 80: (45, 6, 8, 8, 4), 100: (50, 6, 8.5, 9, 5), 120: (55, 7, 9, 9, 5), 140: (60, 7, 10, 10, 5),
       160: (65, 7.5, 10.5, 11, 6), 180: (70, 8, 11, 11, 6), 200: (75, 8.5, 11.5, 12, 6), 220: (80, 9, 12.5, 13, 7), 240: (85, 9.5, 13, 13, 7),
       260: (90, 10, 14, 14, 7), 280: (95, 10, 15, 15, 8), 300: (100, 10, 16, 16, 8), 320: (100, 14, 17.5, 18, 9), 350: (100, 14, 16, 16, 8),
       380: (102, 13.5, 16, 16, 8), 400: (110, 14, 18, 18, 9)}
FLAT_W = (10, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100, 120, 130, 140, 150, 160, 170, 180, 200)
FLAT_T = (4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 35, 40, 50, 60, 80)
_W = (3, 3.2, 3.6, 4, 5, 6, 6.3, 8, 10, 12, 12.5, 16, 20)
_walls = lambda lo, hi: tuple(t for t in _W if lo <= t <= hi)
# (height, width): its walls
TUBES = {(40, 40): (2.5, *_walls(3, 5)), (50, 50): (2.5, *_walls(3, 6.3)), (60, 60): _walls(3, 8), (70, 70): _walls(3, 8), (80, 80): _walls(3.2, 8),
         (90, 90): _walls(3.6, 8), (100, 100): _walls(3.6, 10), (120, 120): _walls(4, 12.5), (140, 140): _walls(5, 12.5),
         **{(a, a): _walls(5, 16) for a in (150, 160, 180, 200, 250)}, (300, 300): _walls(6, 16), (350, 350): _walls(8, 16), (400, 400): _walls(8, 20),
         (50, 30): (2.5, *_walls(3, 5)), (60, 40): (2.5, *_walls(3, 6.3)), (80, 40): _walls(3, 8), (90, 50): _walls(3, 8), (100, 50): _walls(3, 8),
         (100, 60): _walls(3, 8), (120, 60): _walls(3.6, 8), (120, 80): _walls(3.6, 10), (150, 100): _walls(4, 12.5), (160, 80): _walls(4, 12.5),
         (200, 100): _walls(5, 16), (250, 150): _walls(5, 16), (300, 200): _walls(5, 16), (400, 200): _walls(6, 16), (450, 250): _walls(8, 16),
         (500, 300): _walls(8, 20)}
_R = (2.5, 3, 3.2, 3.6, 4, 5, 6, 6.3, 8, 10, 12, 12.5, 16, 20, 25, 32, 40, 50)
_round = lambda lo, hi: tuple(t for t in _R if lo <= t <= hi)
ROUND = {26.9: (3.2,), 33.7: _round(3, 4), 42.4: _round(3, 4), 48.3: _round(2.5, 5), 60.3: _round(2.5, 5), 76.1: _round(2.5, 6.3),
         88.9: _round(2.5, 6.3), 114.3: _round(3, 6.3), 139.7: _round(3.2, 10), 168.3: _round(3.2, 12.5), 193.7: _round(5, 16),
         219.1: _round(5, 20), 244.5: _round(5, 25), 273: _round(5, 25), 323.9: _round(5, 25), 355.6: _round(6.3, 25), 406.4: _round(6.3, 32),
         457: _round(6.3, 40), 508: _round(6.3, 50), 559: _round(20, 50), 610: _round(20, 50), 660: _round(20, 50)}

UP_Y = np.array(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)), float)       # an outline in (y, z), its thickness along +x
UP_X = np.array(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)), float)      # an outline in (x, z), its thickness along −y


def box(x0, x1, y0, y1, z0, z1, **kw):
    return Plate(poly((x0, y0), (x1, y0), (x1, y1), (x0, y1)), z0, z1, **kw)


def tube_outline(h, b, t):
    """(outer, inner) outline of a square or rectangular tube, ``b`` along x."""
    x, y, r = b / 2, h / 2, min(1.5 * t, 0.49 * min(b, h))
    ring_ = lambda x, y, r: poly((-x, -y, r), (x, -y, r), (x, y, r), (-x, y, r))
    return ring_(x, y, r), ring_(x - t, y - t, r / 1.5)


def upn(size, row=None):
    """The outline of a UPN, the web on the left, the middle of its height and width at the origin."""
    b, tw, tf, r1, r2 = row or between(UPN, size)
    k, u = (0.08, b / 2) if size <= 300 else (0.05, (b - tw) / 2)
    x, y = b / 2, size / 2
    toe, root = tf - k * u, tf + k * (b - u - tw)
    return poly((-x, -y), (x, -y), (x, -y + toe, r2), (-x + tw, -y + root, r1), (-x + tw, y - root, r1), (x, y - toe, r2), (x, y), (-x, y))


class Bar(Kind):
    """A length of a rolled section: z = 0 … length along it, its height along y, its width along x. A cut end leans over the height;
    the length is the one of the lower (−y) side, a plus angle makes the upper side shorter."""
    set = "Steel"
    places = ("face", "line")
    size: tuple = ()                                                     # the keys of its section, in the order they are typed
    prefix = ""                                                          # "L" in "L 100 x 10"
    CUTS = (Field("cut1", "Cut at the start", -60, 60, "deg", step=5, tip="0 = square, 45 = a frame's corner; plus makes the upper side shorter"),
            Field("cut2", "Cut at the end", -60, 60, "deg", step=5, tip="0 = square, 45 = a frame's corner; plus makes the upper side shorter"))
    LENGTH = Field("length", "Length", 10, 30000, step=10, tip="Along the lower side when an end is cut at an angle")

    def outline(self, s):
        """(outer outline, [inner outlines]) with its real radii."""
        raise NotImplementedError

    def walls(self, s) -> list:
        """The same as flat walls (x0, x1, y0, y1), side by side: for cut ends."""
        raise NotImplementedError

    def height(self, s) -> float:
        raise NotImplementedError

    def fix(self, s):
        if "cut1" not in s:
            return Typed(s)
        lean = (math.tan(math.radians(s["cut1"])) + math.tan(math.radians(s["cut2"]))) * self.height(s)
        least = math.ceil(max(0.0, lean) + 10)
        if s["length"] >= least:
            return Typed(s)
        return Typed({**s, "length": least}, f"Length: held at {least} mm, the least with these cuts")

    def with_(self, s, **typed):
        """A size typed without the others: those that do not exist with it become the nearest that do."""
        t = super().with_(s, **typed)
        o = dict(t.s)
        for key in self.size:
            now = self.table(key, o)
            if key not in typed and now and o[key] not in now and s[key] in self.table(key, s):
                o[key] = nearest(o[key], now)
        return Typed(self.settle(o).s, t.note, t.anyway)

    def read(self, text, s):
        text, typed = str(text)[:200], {}
        other = re.match(r"\s*([A-Za-z]{1,4})\b\.?\s*\d", text)
        if other and other[1].upper() not in (*self.names, "MM", "CM"):
            return Typed(s, f"{other[1].upper()} is not this part: type {self.tries[0]}")
        if "cut1" in s:
            cuts = [float(c.replace(",", ".")) for c in re.findall(r"(-?\d+(?:[.,]\d+)?)\s*°", text)][:2]
            if cuts:
                typed["cut1"], typed["cut2"] = cuts[0], cuts[-1]
                text = re.sub(r"-?\d+(?:[.,]\d+)?\s*°", " ", text)
        ns = numbers(text)
        if not ns and not typed:
            return Typed(s, self.hint())
        mm = [n.mm for n in ns]
        if 1 < len(mm) <= len(self.size) + 1 and mm[-1] > min(max(self.field(k).hi for k in self.size),
                                                              self.field((*self.size, "length")[len(mm) - 1]).hi):
            typed["length"] = mm.pop()                                   # "50 x 50 x 1500": no wall is that thick, it is how long it is
            ns = ns[:-1]
        mm, note = self.sort(mm)
        typed = {**dict(zip((*self.size, "length"), mm)), **typed}
        t = self.with_(s, **typed)
        return Typed(t.s, say(note, t.note, unused(ns, len(self.size) + 1 + len(ns) - len(mm))), t.anyway)

    names: tuple = ()                                                    # letters that may stand in front

    def sort(self, mm):
        """The typed numbers as (its sizes in order …, length), and a note."""
        return mm, ""

    def text(self, s):
        out = f"{self.prefix} {' x '.join(num(s[k]) for k in self.size)} x {num(s['length'])}".strip()
        if s.get("cut1") or s.get("cut2"):
            out += f", cut {s['cut1']:g}° / {s['cut2']:g}°"
        return out

    def arrows(self, s):
        x = self.width(s) / 2
        y = self.height(s) / 2
        return [Arrow("length", (0, -y, s["length"]), (0, 0, 1), s["length"], label="Length"),
                Arrow(self.size[0], (0, y, s["length"] / 2), (0, 1, 0), s[self.size[0]], 2.0, self.field(self.size[0]).label)] if x else []

    def width(self, s):
        return self.height(s)

    def bar(self, s) -> list:
        L, a, b = s["length"], s.get("cut1", 0), s.get("cut2", 0)
        if not a and not b:
            out, inner = self.outline(s)
            return [Plate(out, 0, L, inner=inner)]
        k0, k1, h = math.tan(math.radians(a)), math.tan(math.radians(b)), self.height(s) / 2
        return [Plate(poly((y0, k0 * (y0 + h)), (y1, k0 * (y1 + h)), (y1, L - k1 * (y1 + h)), (y0, L - k1 * (y0 + h))), x0, x1, m=UP_Y)
                for x0, x1, y0, y1 in self.walls(s)]

    def parts(self, s):
        return {"": {self.label: ("steel", self.bar(s))}}


class Angle(Bar):
    id, label, prefix, names = "angle", "Angle", "L", ("L",)
    words = ("L-profile", "angle iron", "equal angle", "hoeklijn", "hoekprofiel", "Winkel", "Winkelstahl", "EN 10056")
    start = {"a": 80, "t": 8, "length": 1000, "cut1": 0, "cut2": 0}
    size = ("a", "t")
    fields = (Field("a", "Leg", 20, 250, table=tuple(ANGLES)), Field("t", "Thickness", 3, 35, step=1), Bar.LENGTH, *Bar.CUTS)
    tries = ("L 100 x 10 x 2000", "60 x 60 x 6", "L 60 x 6 x 800, cut 45°")

    def table(self, key, s):
        return ANGLES[nearest(s["a"], ANGLES)] if key == "t" else super().table(key, s)

    def fix(self, s):
        most = math.floor(0.3 * s["a"])
        note = ""
        if s["t"] > most:
            s, note = {**s, "t": most}, f"Thickness: held at {most} mm for a leg of {num(s['a'])} mm"
        t = super().fix(s)
        return Typed(t.s, say(note, t.note))

    def sort(self, mm):
        if len(mm) > 2 and mm[0] == mm[1]:                               # 80 x 80 x 8
            return [mm[0], *mm[2:]], ""
        if len(mm) > 2 and mm[1] > 0.3 * mm[0] and mm[2] < mm[1]:
            return [mm[0], *mm[2:]], "Its two legs are equal: other angles are not in the table"
        return mm, ""

    def height(self, s):
        return s["a"]

    def outline(self, s):
        a, t = s["a"] / 2, s["t"]
        r = between(ANGLE_ROOT, s["a"])[0]
        toe = min(r / 2, 0.8 * t)
        return poly((-a, -a), (a, -a), (a, -a + t, toe), (-a + t, -a + t, r), (-a + t, a, toe), (-a, a)), []

    def walls(self, s):
        a, t = s["a"] / 2, s["t"]
        return [(-a, a, -a, -a + t), (-a, -a + t, -a + t, a)]


class Channel(Bar):
    id, label, prefix, names = "channel", "Channel UPN", "UPN", ("UPN", "UNP", "U")
    words = ("U-profile", "channel", "UNP", "U-profiel", "U-Stahl", "DIN 1026", "EN 10365")
    start = {"size": 160, "length": 2000, "cut1": 0, "cut2": 0}
    size = ("size",)
    fields = (Field("size", "Size", 50, 400, "", whole=True, table=tuple(UPN), tip="The number in its name: UPN 160 is 160 mm high"),
              Bar.LENGTH, *Bar.CUTS)
    tries = ("UPN 200 x 3000", "UPN 100 x 1,5 m", "UPN 160 x 1000, cut 45° / 0°")

    def called(self, key, v, s):
        return f"UPN {num(v)}" if key == "size" else super().called(key, v, s)

    def height(self, s):
        return s["size"]

    def outline(self, s):
        return upn(s["size"]), []

    def walls(self, s):
        b, tw, tf, *_r = between(UPN, s["size"])
        x, y = b / 2, s["size"] / 2
        return [(-x, x, -y, -y + tf), (-x, -x + tw, -y + tf, y - tf), (-x, x, y - tf, y)]


class FlatBar(Bar):
    id, label, prefix, names = "flat", "Flat bar", "FL", ("FL", "FLAT")
    words = ("strip", "flat steel", "strip staal", "platstaal", "Flachstahl", "EN 10058")
    start = {"b": 100, "t": 10, "length": 1000, "cut1": 0, "cut2": 0}
    size = ("b", "t")
    fields = (Field("b", "Width", 10, 200, table=FLAT_W), Field("t", "Thickness", 4, 80, table=FLAT_T), Bar.LENGTH, *Bar.CUTS)
    tries = ("FL 100 x 10 x 2000", "50 x 8", "FL 60 x 10 x 400, cut 30° / -30°")

    def height(self, s):
        return s["b"]

    def outline(self, s):
        x, y = s["t"] / 2, s["b"] / 2
        return poly((-x, -y), (x, -y), (x, y), (-x, y)), []

    def walls(self, s):
        return [(-s["t"] / 2, s["t"] / 2, -s["b"] / 2, s["b"] / 2)]


class Tube(Bar):
    id, label, prefix, names = "tube", "Square tube", "", ("SHS", "RHS", "K", "KOKER")
    words = ("rectangular tube", "hollow section", "box section", "SHS", "RHS", "koker", "kokerprofiel", "Quadratrohr", "Rechteckrohr",
             "Hohlprofil", "EN 10210", "EN 10219")
    start = {"h": 100, "b": 100, "t": 5, "length": 2000, "cut1": 0, "cut2": 0}
    size = ("h", "b", "t")
    fields = (Field("h", "Height", 40, 500, table=tuple(sorted({h for h, _b in TUBES}))), Field("b", "Width", 30, 400),
              Field("t", "Wall", 2, 20, step=1), Bar.LENGTH, *Bar.CUTS)
    tries = ("100 x 100 x 5 x 2000", "RHS 200 x 100 x 8", "SHS 80 x 4", "60 x 60 x 4 x 900, cut 45°")

    def table(self, key, s):
        if key == "h":
            return super().table(key, s)
        if key == "b":
            h = nearest(s["h"], self.field("h").table)
            return tuple(sorted(b for a, b in TUBES if a == h)) if key == "b" else ()
        return TUBES.get((s["h"], s["b"])) or TUBES[min(TUBES, key=lambda k: abs(k[0] - s["h"]) + abs(k[1] - s["b"]))] if key == "t" else super().table(key, s)

    def fix(self, s):
        most, note = math.floor(0.2 * min(s["h"], s["b"])), ""
        if s["t"] > most:
            s, note = {**s, "t": most}, f"Wall: held at {most} mm for this tube"
        t = super().fix(s)
        return Typed(t.s, say(note, t.note))

    def sort(self, mm):
        if len(mm) == 1 or mm and mm[1] < 0.25 * mm[0]:                   # 80 x 4: a square one
            return [mm[0], *mm], ""
        return mm, ""

    def height(self, s):
        return s["h"]

    def width(self, s):
        return s["b"]

    def outline(self, s):
        a, b = tube_outline(s["h"], s["b"], s["t"])
        return a, [b]

    def walls(self, s):
        x, y, t = s["b"] / 2, s["h"] / 2, s["t"]
        return [(-x, x, -y, -y + t), (-x, x, y - t, y), (-x, -x + t, -y + t, y - t), (x - t, x, -y + t, y - t)]


class RoundTube(Bar):
    id, label, prefix, names = "round_tube", "Round tube", "Ø", ("CHS", "OD")
    words = ("pipe", "tube", "CHS", "circular hollow section", "buis", "ronde buis", "Rohr", "Rundrohr", "EN 10210", "EN 10219")
    start = {"d": 60.3, "t": 4, "length": 2000}
    size = ("d", "t")
    fields = (Field("d", "Diameter", 20, 660, table=tuple(ROUND)), Field("t", "Wall", 2, 50, step=1), Bar.LENGTH)
    tries = ("Ø 60.3 x 4 x 2000", "CHS 168.3 x 6.3", "Ø 100 x 5")

    def table(self, key, s):
        return ROUND[nearest(s["d"], ROUND)] if key == "t" else super().table(key, s)

    def fix(self, s):
        most = math.floor(0.4 * s["d"])
        return Typed({**s, "t": most}, f"Wall: held at {most} mm for this tube") if s["t"] > most else Typed(s)

    def height(self, s):
        return s["d"]

    def outline(self, s):
        return circle(s["d"] / 2), [circle(s["d"] / 2 - s["t"])]


# ---- plates -------------------------------------------------------------------------------------------------------------

BOLTS = (30, 24, 20, 16, 12, 10, 8)


def end_holes(row) -> tuple:
    """(thread, [(x, y)]) of an end plate's holes: beside the web, under both flanges, the biggest thread that fits."""
    h, b, tw, tf, r = row
    for d in BOLTS:
        x0, x1 = tw / 2 + d + 1, b / 2 - 1.2 * HOLE[d]                   # (the washer clear of the web; the hole clear of the edge)
        y = h / 2 - tf - 1.5 * d - 0.3 * r
        if x0 <= x1 and y >= d:
            x = min(max(x0 + 0.3 * r, b / 4), x1)
            return d, [(sx * x, sy * y) for sx in (-1, 1) for sy in ((-1, 1) if y > 1.5 * d else (0,))]
    return 0, []


class Column(Beam):
    """A beam that stands up: z = 0 is the underside of its foot plate."""
    id, label, set = "column", "Column with plates", "Steel"
    words = ("base plate", "foot plate", "end plate", "head plate", "post", "kolom", "voetplaat", "kopplaat", "Stütze", "Fußplatte", "Kopfplatte")
    start = {"family": "HEA", "size": 200, "length": 3000, "foot": "base", "head": "end", "t": 20, "anchors": True}
    fields = (Field("family", "Section", choices=tuple((k, k) for k in SECTIONS if k != "UPE"), unit=""),
              Field("size", "Size", 80, 1000, "", whole=True, table=Beam.fields[1].table, tip="The number in the section's name: HEA 200"),
              Field("length", "Length", 100, 30000, step=10, tip="Over all, its plates counted"),
              Field("t", "Plates", 5, 80, table=(8, 10, 12, 15, 20, 25, 30, 35, 40, 50, 60), tip="The thickness of the plates"),
              Field("foot", "At the foot", unit="", choices=(("base", "Foot plate with anchors"), ("end", "End plate"), ("none", "Nothing"))),
              Field("head", "At the top", unit="", choices=(("end", "End plate"), ("base", "Foot plate"), ("none", "Nothing"))),
              Field("anchors", "Anchors", unit="", tip="The nuts and thread on the foot plate"))
    places = ("face", "line")
    tries = ("HEA 200 x 3000", "HEB 300 x 4 m x 25", "IPE 240 x 2500")

    def fix(self, s):
        least = math.ceil(2 * s["t"] + 50)
        return Typed({**s, "length": least}, f"Length: held at {least} mm, the least with its plates") if s["length"] < least else Typed(s)

    def read(self, text, s):
        if re.search(r"\bUPE", str(text), re.I):
            return Typed(s, "A column is an HEA, HEB, HEM or IPE here")
        ns = numbers(text)
        t = super().read(text, s)
        if len(ns) < 3 or t.s == s and t.note:
            return t
        u = self.with_(t.s, t=ns[2].mm)
        a = u.anyway or ({**t.anyway, "t": u.s["t"]} if t.anyway else None)
        if t.anyway and u.anyway:
            a = {**t.anyway, "t": u.anyway["t"]}
        return Typed(u.s, say(t.note.replace(unused(ns, 2), "").strip(" ·"), u.note, unused(ns, 3)), a and self.settle(a).s)

    def text(self, s):
        return f"{super().text(s)} x {num(s['t'])}"

    def plate(self, row, what, t):
        """(its outline's half sizes, thread, holes)"""
        if what == "end":
            d, at = end_holes(row)
            return row[1] / 2, row[0] / 2 + 5, d, at
        d = 16 if row[0] < 160 else 20 if row[0] < 260 else 24 if row[0] < 400 else 30
        o = 4 * d
        return row[1] / 2 + 1.5 * d, row[0] / 2 + o, d, [(sx * max(row[1] / 4, 1.5 * d), sy * (row[0] / 2 + o / 2)) for sx in (-1, 1) for sy in (-1, 1)]

    def parts(self, s):
        row, t, L = between(SECTIONS[s["family"]], s["size"]), s["t"], s["length"]
        z0, z1 = t if s["foot"] != "none" else 0, L - (t if s["head"] != "none" else 0)
        out = {"Column": ("steel", [Plate(section(s["family"], *row), z0, z1)])}
        for name, what, a in (("Foot plate", s["foot"], 0), ("Top plate", s["head"], L - t)):
            if what != "none":
                x, y, d, at = self.plate(row, what, t)
                out[name] = ("steel", [Plate(poly((-x, -y), (x, -y), (x, y), (-x, y)), a, a + t, holes=[(*p, HOLE[d] / 2) for p in at])])
                if what == "base" and name == "Foot plate" and s["anchors"]:
                    out["Anchors"] = ("bolts", [Copies(nut_on(d, t, 0.8 * d, t), [T(*p) for p in at])])
        return {"": out}


class HolePlate(Kind):
    """A flat plate on z = 0, its middle at the origin, with rows of round holes."""
    id, label, set = "plate", "Plate with holes", "Steel"
    words = ("flange plate", "gusset", "mounting plate", "plaat", "montageplaat", "gatenplaat", "Platte", "Lochplatte", "Blech")
    start = {"l": 300, "w": 200, "t": 15, "nx": 2, "ny": 2, "hole": 17.5, "edge": 40, "round": 0}
    fields = (Field("l", "Length", 20, 6000), Field("w", "Width", 20, 3000), Field("t", "Thickness", 1, 200),
              Field("nx", "Holes along", 0, 40, "", whole=True), Field("ny", "Holes across", 0, 40, "", whole=True),
              Field("hole", "Hole", 1, 500, table=tuple(HOLE.values()), tip="A clearance hole: 17.5 mm for M16"),
              Field("edge", "Hole to edge", 1, 1500, tip="From the middle of a hole to the plate's edge"),
              Field("round", "Corners", 0, 1500, tip="The radius of its corners"))
    tries = ("300 x 200 x 15", "400 x 400 x 20, 4 x 2 x M20", "120 x 80 x 10, no holes")

    def fix(self, s):
        o, notes = dict(s), []
        small, down = min(o["l"], o["w"]), lambda v: math.floor(v * 100) / 100
        o["round"] = min(o["round"], down(0.45 * small))
        if not o["nx"] or not o["ny"]:
            return Typed({**o, "nx": 0, "ny": 0, "edge": min(o["edge"], down(small / 2))})
        if o["hole"] > 0.5 * small:
            o["hole"] = down(0.5 * small)
            notes.append(f"Hole: held at {num(o['hole'])} mm for this plate")
        lo, hi = down(0.5 * o["hole"] + 0.1 * small), down(small / 2)
        if not lo <= o["edge"] <= hi:
            o["edge"] = min(max(o["edge"], lo), hi)
            notes.append(f"Hole to edge: held at {num(o['edge'])} mm")
        for n, dim, what in (("nx", o["l"], "along"), ("ny", o["w"], "across")):
            most = int((dim - 2 * o["edge"]) / (1.25 * o["hole"]) + 1e-6) + 1
            if o[n] > most:
                o[n] = most
                notes.append(f"No more than {most} holes fit {what}")
        most = down(2 * o["edge"])                                       # (a hole at the corner stays inside a round one)
        o["round"] = min(o["round"], most)
        return Typed(o, say(*notes))

    def read(self, text, s):
        text = str(text)[:200]
        size, _c, holes = text.partition(",") if re.search(r",\s", text) else (text, "", "")
        ns = numbers(size)
        if not ns:
            return Typed(s, self.hint())
        typed = {k: n.mm for k, n in zip(("l", "w", "t"), ns)}
        more = numbers(re.sub(r"[MØ]", " ", holes, flags=re.I))
        if re.search(r"\b(no|without)\b", holes, re.I):
            typed["nx"] = typed["ny"] = 0
        elif len(more) >= 3:
            typed["nx"], typed["ny"], d = (n.mm for n in more[:3])
            typed["hole"] = HOLE.get(d, d) if re.search(r"M\s*\d", holes, re.I) else d
            if len(more) > 3:
                typed["edge"] = more[3].mm
        t = self.with_(s, **typed)
        return Typed(t.s, say(t.note, unused(ns, 3)), t.anyway)

    def text(self, s):
        size = f"{s['l']:g} x {s['w']:g} x {s['t']:g}, "
        return size + (f"{s['nx']} x {s['ny']} x Ø {s['hole']:g} edge {s['edge']:g}" if s["nx"] else "no holes")

    def arrows(self, s):
        return [Arrow("l", (s["l"] / 2, 0, s["t"]), (1, 0, 0), s["l"], 2.0, "Length"), Arrow("w", (0, s["w"] / 2, s["t"]), (0, 1, 0), s["w"], 2.0, "Width"),
                Arrow("t", (0, 0, s["t"]), (0, 0, 1), s["t"], label="Thickness")]

    def parts(self, s):
        x, y, r, e = s["l"] / 2, s["w"] / 2, s["round"], s["edge"]
        row = lambda n, half: [0.0] if n == 1 else [-half + 2 * half * i / (n - 1) for i in range(n)]
        at = [(a, b) for a in row(s["nx"], x - e) for b in row(s["ny"], y - e)] if s["nx"] else []
        holes = [[arc(p, s["hole"] / 2, 3 + 5 * (i % 4), 363 + 5 * (i % 4))] for i, p in enumerate(at)]      # (their facets turned: points of a
        #                                                                  whole row on one line leave the triangles of the face with a slit)
        return {"": {"Plate": ("steel", [Plate(poly((-x, -y, r), (x, -y, r), (x, y, r), (-x, y, r)), 0, s["t"], inner=holes)])}}


KINDS = (Beam(), Angle(), Channel(), FlatBar(), Tube(), RoundTube(), Column(), HolePlate())
