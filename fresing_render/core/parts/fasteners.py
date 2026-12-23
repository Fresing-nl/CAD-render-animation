"""Bolts, nuts and washers (task 0859a). ``Bolt``: a hexagon bolt, with a nut and washers when wanted. ``nut_on`` and
``stud`` are for other kinds (a pipe's flange, a wheel's hub).

**Sizes** (mm), read 23 Dec 2026 from the FreeCAD Fasteners workbench (``shaise/FreeCAD_FastenersWB``, ``FsData``; LGPL:
numbers only): heads and pitch ``iso4017head.csv`` (ISO 4017, the same as ISO 4014), nuts ``iso4032def.csv`` (ISO 4032: the
nut's own height), washers ``iso7089def.csv`` (ISO 7089). Lengths: ``nominal_screw_lengths.csv`` of the PyPI package
``bd_warehouse`` 0.4.0 (ISO 4014 and 4017). Clearance holes: ISO 273 as in FreeCAD's ``PartDesign/App/FeatureHole.cpp``.
Threads are drawn as plain cylinders.
"""
from __future__ import annotations

import re

from . import Arrow, Field, Kind, Typed, between, nearest, num, numbers, say, unused
from .shapes import Copies, Plate, T, Turn, hexagon, poly

# thread: (pitch, across flats, head height, nut height)
HEX = {5: (0.8, 8, 3.5, 4.7), 6: (1, 10, 4, 5.2), 8: (1.25, 13, 5.3, 6.8), 10: (1.5, 16, 6.4, 8.4), 12: (1.75, 18, 7.5, 10.8),
       14: (2, 22, 8.8, 12.8), 16: (2, 24, 10, 14.8), 18: (2.5, 27, 11.5, 15.8), 20: (2.5, 30, 12.5, 18), 22: (2.5, 34, 14, 19.4),
       24: (3, 36, 15, 21.5), 27: (3, 41, 17, 23.8), 30: (3.5, 46, 18.7, 25.6), 33: (3.5, 50, 21, 28.7), 36: (4, 55, 22.5, 31),
       39: (4, 60, 25, 33.4), 42: (4.5, 65, 26, 34), 45: (4.5, 70, 28, 36), 48: (5, 75, 30, 38), 52: (5, 80, 33, 42),
       56: (5.5, 85, 35, 45), 60: (5.5, 90, 38, 48), 64: (6, 95, 40, 51)}
# thread: (hole, outside, thickness); the sizes ISO 7089 puts in brackets are not in the source: worked out in between
WASHER = {5: (5.3, 10, 1), 6: (6.4, 12, 1.6), 8: (8.4, 16, 1.6), 10: (10.5, 20, 2), 12: (13, 24, 2.5), 16: (17, 30, 3),
          20: (21, 37, 3), 24: (25, 44, 4), 30: (31, 56, 4), 36: (37, 66, 5), 42: (45, 78, 8), 48: (52, 92, 8),
          56: (62, 105, 10), 64: (70, 115, 10)}
# thread: the hole it goes through (ISO 273, medium)
HOLE = {5: 5.5, 6: 6.6, 8: 9, 10: 11, 12: 13.5, 14: 15.5, 16: 17.5, 18: 20, 20: 22, 22: 24, 24: 26, 27: 30, 30: 33, 33: 36,
        36: 39, 39: 42, 42: 45, 45: 48, 48: 52, 52: 56, 56: 62, 60: 66, 64: 70}
LENGTHS = (8, 10, 12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 90, 100, 110, 120, 130, 140, 150, 160, 180, 200, 220,
           240, 260, 280, 300, 320, 340, 360, 380, 400, 420, 440, 460, 480, 500)


def for_hole(dia) -> int:
    """The biggest thread that goes through a hole of ``dia`` mm with its usual play (ISO 273 medium)."""
    fits = [d for d, h in HOLE.items() if h <= dia + 1e-6]
    return max(fits) if fits else min(HOLE)


def hexes(d, z0, z1):
    """A hexagon of thread ``d``'s size from ``z0`` to ``z1`` (a head or a nut)."""
    return Plate(hexagon(between(HEX, d)[1]), z0, z1)


def washer(d, z):
    hole, out, h = between(WASHER, d)
    return Turn(poly((hole / 2, z), (out / 2, z), (out / 2, z + h), (hole / 2, z + h)))


def stud(d, z0, z1):
    """A round length of thread, both ends chamfered by about its pitch."""
    r, c = d / 2, min(0.6 * between(HEX, d)[0], (z1 - z0) / 3)
    return Turn(poly((0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0, z1)))


def nut_on(d, z, out=0.0, under=0.0, plain=True) -> list:
    """Washer and nut standing on height ``z``, the thread running ``under`` mm below it and ``out`` mm past the nut."""
    w = between(WASHER, d)[2] if plain else 0.0
    top = z + w + between(HEX, d)[3]
    return ([washer(d, z)] if plain else []) + [hexes(d, z + w, top), stud(d, z - under, top + max(out, 0.05 * d))]


class Bolt(Kind):
    """The head sits on the face (z = 0 … up), the shank goes down into it (−z)."""
    id, label, set = "bolt", "Hexagon bolt", "Fasteners"
    words = ("screw", "nut", "washer", "thread", "bout", "moer", "schroef", "Schraube", "Mutter", "ISO 4014", "ISO 4017", "DIN 933")
    start = {"d": 12, "length": 50, "nut": "washers"}
    fields = (Field("d", "Thread", 5, 64, "", whole=True, table=tuple(HEX), tip="M12 = a thread of 12 mm"),
              Field("length", "Length", 8, 500, table=LENGTHS, tip="From under the head to the end"),
              Field("nut", "With", unit="", choices=(("none", "No nut"), ("nut", "Nut"), ("washers", "Nut and washers"))))
    places = ("round", "face")
    tries = ("M12 x 50", "M20", "M13 x 47")

    def called(self, key, v, s):
        return f"M{num(v)}" if key == "d" else super().called(key, v, s)

    def read(self, text, s):
        ns, note = numbers(text), ""
        if not ns:
            return Typed(s, self.hint())
        if re.search(r"\bM\s*\d", str(text), re.I) and len(ns) > 1 and ns[1].mm <= 6:      # M16 x 1.5 x 60
            note = f"{num(ns[1].mm)} is the thread's pitch: threads are drawn as plain cylinders"
            ns = [ns[0], *ns[2:]]
        typed = {"d": ns[0].mm}
        if len(ns) > 1:
            typed["length"] = ns[1].mm
        low = str(text).lower()
        if re.search(r"\b(no|without) nut", low):
            typed["nut"] = "none"
        elif "washer" in low:
            typed["nut"] = "washers"
        elif "nut" in low:
            typed["nut"] = "nut"
        t = self.with_(s, **typed)
        return Typed(t.s, say(note, t.note, unused(ns, 2)), t.anyway)

    def text(self, s):
        return f"M{s['d']} x {num(s['length'])}"

    def grip(self, s):
        """What there is between head and nut (mm): the nut stands two pitches from the end; 0 = the bolt is too short."""
        P, _s, _k, m = between(HEX, s["d"])
        w = 2 * between(WASHER, s["d"])[2] if s["nut"] == "washers" else 0.0
        return max(0.0, s["length"] - 2 * P - m - w)

    def notes(self, s):
        out = super().notes(s)
        if s["nut"] != "none":
            g = self.grip(s)
            out = " · ".join(x for x in (out, f"Clamps {num(round(g, 1))} mm" if g else "Too short for its nut: left out") if x)
        return out

    def arrows(self, s):
        w = between(WASHER, s["d"])[2] if s["nut"] == "washers" else 0.0
        _p, af, k, _m = between(HEX, s["d"])
        return [Arrow("length", (0, 0, w - s["length"]), (0, 0, -1), s["length"], label="Length"),
                Arrow("d", (af / 2, 0, w + k / 2), (1, 0, 0), s["d"], 2 * s["d"] / af, "Thread")]

    def fit(self, s, dia):
        return self.with_(s, d=for_hole(dia))

    def parts(self, s):
        d, L = s["d"], s["length"]
        k = between(HEX, d)[2]
        w = between(WASHER, d)[2] if s["nut"] == "washers" else 0.0
        g = self.grip(s) if s["nut"] != "none" else 0.0
        out = [hexes(d, w, w + k), stud(d, -L + w, w + 0.4 * k)]
        if w:
            out.append(washer(d, 0))
        if g:
            if w:
                out.append(washer(d, -g - w))
            out.append(hexes(d, -g - w - between(HEX, d)[3], -g - w))
        return {"": {"Bolt": ("bolts", out)}}


KINDS = (Bolt(),)
