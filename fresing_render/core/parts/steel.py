"""Steel sections (task 0859a). ``Beam``: HEA, HEB, HEM, IPE and UPE, drawn along a line or on a face.

**Sizes** (mm: h height, b width, tw web, tf flange, r root radius), read 23 Dec 2026 from the PyPI package
``structuralcodes`` 0.8.0, ``geometry/profiles/_he.py``, ``_ipe.py``, ``_upe.py`` (Euronorm 53-62, 19-57; Apache-2.0,
numbers only); h, b, tw, tf compared with FreeCAD's ``Mod/BIM/Presets/profiles.csv`` (tests hold a few rows of it).
"""
from __future__ import annotations

import re

from . import Arrow, Field, Kind, Typed, between, nearest, num, numbers, say, unused
from .shapes import Plate, poly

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


KINDS = (Beam(),)
