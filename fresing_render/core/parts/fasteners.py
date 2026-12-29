"""Bolts, nuts and washers. Task 0859a: ``Bolt``, a hexagon bolt with a nut and washers when wanted; ``nut_on`` and ``stud`` are
for other kinds (a pipe's flange, a wheel's hub). Task 0859c, below them: screws as they are sold (hexagon, socket head,
countersunk), nuts, washers, studs, and **the bolts of a whole hole pattern** (``for_holes`` = the one function a button needs).

**Sizes** (mm), read 23 Dec 2026 from the FreeCAD Fasteners workbench (``shaise/FreeCAD_FastenersWB``, ``FsData``; LGPL:
numbers only): heads and pitch ``iso4017head.csv`` (ISO 4017, the same as ISO 4014), nuts ``iso4032def.csv`` (ISO 4032: the
nut's own height), washers ``iso7089def.csv`` (ISO 7089). Lengths: ``nominal_screw_lengths.csv`` of the PyPI package
``bd_warehouse`` 0.4.0 (ISO 4014 and 4017). Clearance holes: ISO 273 as in FreeCAD's ``PartDesign/App/FeatureHole.cpp``.
Threads are drawn as plain cylinders.

**Task 0859c**, read 24 Dec 2026: the same workbench's ``iso4762def.csv``, ``iso10642def.csv``, ``iso7040def.csv`` and
``bd_warehouse`` 0.4.0 (Apache-2.0), ``bd_warehouse/data/*.csv``: ``hex_head``, ``hex_nut``, ``socket_head_cap``, ``countersunk_head``,
``plain_washer``, ``chamfered_washer`` (``…_parameters.csv``). What the two said differently, and which one was taken:
``tasks/0859/c/SOURCES.md``. Studs DIN 939 and eye bolts DIN 444: ``Stud-1.25d-M.pdf``, ``ScrewBolt-Swing-M.pdf`` of
www.westfieldfasteners.co.uk; levelling feet: Elesa's sheet LMP (GN 40), ``LMP..pdf`` of www.elesa.com (5/2021). **M14 is 21 mm across flats** (ISO; 22 is the old DIN size): ``ISO_HEX``.
"""
from __future__ import annotations

import math
import re

import numpy as np

from . import Arrow, Field, Kind, Look, Typed, between, nearest, num, numbers, say, unused
from .shapes import Copies, Plate, R, T, Turn, along, arc, circle, hexagon, line, poly, ring

# thread: (pitch, across flats, head height, nut height)
HEX = {5: (0.8, 8, 3.5, 4.7), 6: (1, 10, 4, 5.2), 8: (1.25, 13, 5.3, 6.8), 10: (1.5, 16, 6.4, 8.4), 12: (1.75, 18, 7.5, 10.8),
       14: (2, 22, 8.8, 12.8), 16: (2, 24, 10, 14.8), 18: (2.5, 27, 11.5, 15.8), 20: (2.5, 30, 12.5, 18), 22: (2.5, 34, 14, 19.4),
       24: (3, 36, 15, 21.5), 27: (3, 41, 17, 23.8), 30: (3.5, 46, 18.7, 25.6), 33: (3.5, 50, 21, 28.7), 36: (4, 55, 22.5, 31),
       39: (4, 60, 25, 33.4), 42: (4.5, 65, 26, 34), 45: (4.5, 70, 28, 36), 48: (5, 75, 30, 38), 52: (5, 80, 33, 42),
       56: (5.5, 85, 35, 45), 60: (5.5, 90, 38, 48), 64: (6, 95, 40, 51)}
# the same as ISO has it (``HEX`` keeps the source's M14, other kinds' parts are drawn with it), and M3, M4
ISO_HEX = {3: (0.5, 5.5, 2, 2.4), 4: (0.7, 7, 2.8, 3.2), **HEX, 14: (2, 21, 8.8, 12.8)}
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


def hexes(d, z0, z1, rows=HEX):
    """A hexagon of thread ``d``'s size from ``z0`` to ``z1`` (a head or a nut)."""
    return Plate(hexagon(between(rows, d)[1]), z0, z1)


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
    version = 2                                                          # M14: 21 mm across flats (task 0859c)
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
        P, _s, _k, m = between(ISO_HEX, s["d"])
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
        _p, af, k, _m = between(ISO_HEX, s["d"])
        return [Arrow("length", (0, 0, w - s["length"]), (0, 0, -1), s["length"], label="Length"),
                Arrow("d", (af / 2, 0, w + k / 2), (1, 0, 0), s["d"], 2 * s["d"] / af, "Thread")]

    def fit(self, s, dia):
        return self.with_(s, d=for_hole(dia))

    def parts(self, s):
        d, L = s["d"], s["length"]
        k = between(ISO_HEX, d)[2]
        w = between(WASHER, d)[2] if s["nut"] == "washers" else 0.0
        g = self.grip(s) if s["nut"] != "none" else 0.0
        out = [hexes(d, w, w + k, ISO_HEX), stud(d, -L + w, w + 0.4 * k)]
        if w:
            out.append(washer(d, 0))
        if g:
            if w:
                out.append(washer(d, -g - w))
            out.append(hexes(d, -g - w - between(ISO_HEX, d)[3], -g - w, ISO_HEX))
        return {"": {"Bolt": ("bolts", out)}}


# ---- task 0859c: screws, nuts, washers and studs as they are sold -----------------------------------------------------

# thread: (longest and shortest as sold: ISO 4017, ISO 4014)
HEX_LONG = {3: (5, 30, 20, 30), 4: (6, 40, 25, 40), 5: (8, 50, 25, 50), 6: (12, 60, 30, 60), 8: (16, 80, 40, 80), 10: (20, 100, 45, 100),
            12: (25, 120, 50, 120), 14: (25, 140, 60, 140), 16: (30, 150, 65, 160), 18: (35, 200, 70, 180), 20: (40, 200, 80, 200),
            22: (45, 200, 90, 220), 24: (50, 200, 90, 240), 27: (50, 200, 100, 260), 30: (60, 200, 110, 300), 33: (65, 200, 130, 320),
            36: (70, 200, 140, 360), 39: (80, 200, 150, 380), 42: (80, 200, 160, 440), 45: (90, 200, 180, 440), 48: (100, 200, 180, 480),
            52: (100, 200, 200, 480), 56: (110, 200, 220, 500), 60: (120, 200, 240, 500), 64: (120, 200, 260, 500)}
# thread: (head's outside, head's height, key, depth of the key's hole, its corner size, shortest, longest) – ISO 4762
SOCKET = {3: (5.5, 3, 2.5, 1.3, 2.87, 5, 30), 4: (7, 4, 3, 2, 3.44, 6, 40), 5: (8.5, 5, 4, 2.5, 4.58, 8, 50), 6: (10, 6, 5, 3, 5.72, 8, 60),
          8: (13, 8, 6, 4, 6.86, 10, 80), 10: (16, 10, 8, 5, 9.15, 16, 100), 12: (18, 12, 10, 6, 11.43, 20, 120),
          14: (21, 14, 12, 7, 13.72, 25, 140), 16: (24, 16, 14, 8, 16, 25, 160), 20: (30, 20, 17, 10, 19.44, 30, 200),
          24: (36, 24, 19, 12, 21.73, 40, 200), 30: (45, 30, 22, 15.5, 25.15, 45, 200), 36: (54, 36, 27, 19, 30.85, 55, 200),
          42: (63, 42, 32, 24, 36.57, 60, 300), 48: (72, 48, 36, 28, 41.13, 100, 300), 56: (84, 56, 41, 34, 46.83, 110, 300),
          64: (96, 64, 46, 38, 52.53, 120, 300)}
# thread: (head's outside, the same if its cone ran on to a sharp edge, key, depth of its hole, shortest, longest) – ISO 10642
SUNK = {3: (6, 6.72, 2, 1.1, 8, 30), 4: (8, 8.96, 2.5, 1.5, 8, 40), 5: (10, 11.2, 3, 1.9, 8, 50), 6: (12, 13.44, 4, 2.2, 8, 60),
        8: (16, 17.92, 5, 3, 10, 80), 10: (20, 22.4, 6, 3.6, 12, 100), 12: (24, 26.88, 8, 4.3, 20, 100), 14: (27, 30.8, 10, 4.5, 25, 100),
        16: (30, 33.6, 10, 4.8, 30, 100), 20: (36, 40.32, 12, 5.6, 35, 100)}
SOLD = (5, 6, *LENGTHS)
# thread: (height of its hexagon, whole height) – ISO 7040, the nut with a plastic ring
LOCK = {3: (2.15, 4.5), 4: (2.9, 6), 5: (4.4, 6.8), 6: (4.9, 8), 8: (6.44, 9.5), 10: (8.04, 11.9), 12: (10.37, 14.9), 14: (12.1, 17),
        16: (14.1, 19.1), 20: (16.9, 22.8), 24: (20.2, 27.1), 30: (24.3, 32.6), 36: (29.4, 38.9)}
# thread: (hole, outside, thickness): ISO 7089 / 7090, and the large ones of ISO 7093
PLAIN = {3: (3.2, 7, 0.5), 4: (4.3, 9, 0.8), 5: (5.3, 10, 1), 6: (6.4, 12, 1.6), 8: (8.4, 16, 1.6), 10: (10.5, 20, 2), 12: (13, 24, 2.5),
         14: (15, 28, 2.5), 16: (17, 30, 3), 18: (19, 34, 3), 20: (21, 37, 3), 22: (23, 39, 3), 24: (25, 44, 4), 27: (28, 50, 4),
         30: (31, 56, 4), 33: (34, 60, 5), 36: (37, 66, 5), 39: (40, 72, 6), 42: (45, 78, 8), 45: (46, 85, 8), 48: (52, 92, 8),
         52: (54, 98, 9), 56: (62, 105, 10), 60: (62, 110, 10), 64: (70, 115, 10)}
LARGE = {3: (3.2, 9, 0.8), 4: (4.3, 12, 1), 5: (5.3, 15, 1.2), 6: (6.4, 18, 1.6), 8: (8.4, 24, 2), 10: (10.5, 30, 2.5), 12: (13, 37, 3),
         14: (15, 44, 3), 16: (17, 50, 3), 18: (20, 56, 4), 20: (22, 60, 4), 24: (26, 72, 5), 30: (33, 92, 6), 36: (39, 110, 8)}

# thread: how far the end that is screwed in goes (DIN 939: 1.25 d, rounded; M3 and above M52 not in it: 1.25 d)
STUD_IN = {k: (v,) for k, v in {4: 5, 5: 6.5, 6: 7.5, 8: 10, 10: 12, 12: 15, 14: 18, 16: 20, 18: 22, 20: 25, 22: 28, 24: 30, 27: 35, 30: 38, 33: 42, 36: 45,
           39: 50, 42: 52, 45: 58, 48: 60, 52: 65}.items()}
# thread: (the eye's hole, its outside, its width) – DIN 444 form B; from M27 the standard has a second, wider hole
EYE = {5: (5, 12, 6), 6: (6, 14, 7), 8: (8, 18, 9), 10: (10, 20, 12), 12: (12, 25, 14), 16: (16, 32, 17), 20: (18, 40, 22), 24: (22, 45, 25),
       27: (24, 50, 27), 30: (27, 55, 30), 33: (30, 60, 34), 36: (33, 65, 38), 39: (36, 70, 41)}
# levelling feet – plate: (its thickness, how much higher the stem starts on it); thread: (floor to the stem's thread, across flats,
# key of the hole in its top, lengths)
FOOT = {40: (2, 0), 50: (2.5, 0), 60: (2.5, 0), 80: (3, 1)}
STEM = {8: (11, 17, 0), 10: (11, 17, 0), 12: (11, 17, 0), 16: (17, 12, 8), 20: (18, 15, 10), 24: (21, 19, 12)}
STEM_LONG = {8: (40, 50, 63), 10: (50, 60, 80, 100), 12: (60, 80, 100, 125), 16: (75, 100, 125, 150, 200), 20: (75, 100, 125, 150, 200),
             24: (100, 125, 150, 200)}

HOLES = {3: 3.4, 4: 4.5, **HOLE}                                       # (M3, M4: clearance_hole_sizes.csv, normal)

# What a part is called says its finish, so that "Sort parts into groups" leaves it in the group it starts in
LOOK = {"zinc": Look("Fasteners zinc", "zinc_plated"), "foot": Look("Levelling feet", "zinc_plated"), "black": Look("Fasteners black", "black_oxide")}
HEX_BOLT, HEX_NUT, LOCK_NUT, WASH, WASH_NUT, STUD, STUD_NUT, STUD_WASH = (n + ", zinc plated" for n in (
    "Hex bolt", "Hex nut", "Lock nut", "Washer", "Washer under nut", "Stud bolt", "Hex nut on top", "Washer on top"))
SOCKET_SCREW, SUNK_SCREW = "Socket head cap screw", "Countersunk socket screw"
EYE_BOLT, FOOT_PLATE, FOOT_STEM = "Eye bolt, zinc plated", "Levelling foot", "Levelling foot stem"


def past(d):
    """How far a thread comes out of its nut at least: two turns of it."""
    return 2 * between(ISO_HEX, d)[0]


def shank(d, z0, z1, thread=0.0):
    """The round of a screw from its end ``z0`` up to ``z1``, its end chamfered. ``thread``: only so much of it is thread – a
    groove shows where it stops."""
    P, r = between(ISO_HEX, d)[0], d / 2
    c = min(0.6 * P, (z1 - z0) / 3)
    pts = [(0, z0), (r - c, z0), (r, z0 + c)]
    if thread and z0 + thread + P < z1:
        g = 0.3 * P
        pts += [(r, z0 + thread - g), (r - g, z0 + thread), (r, z0 + thread + g)]
    return Turn(poly(*pts, (r, z1), (0, z1)))


def hex_head(d, z) -> list:
    """The head of a hexagon bolt standing on height ``z``, its top edge taken off."""
    _p, af, k, _m = between(ISO_HEX, d)
    c = 0.06 * af
    return [Plate(hexagon(af), z, z + k - c), Turn(poly((0, z + k - c), (af / 2, z + k - c), (0.465 * af, z + k), (0, z + k)))]


def nut(d, z, lock=False, under=False) -> list:
    """A nut standing on height ``z`` (``under``: hanging below it), with its hole; ``lock`` = with a collar for the plastic ring."""
    if under:
        out = nut(d, 0.0, lock)
        for p in out:
            p.m = T(0, 0, z) @ R("x", 180)
        return out
    P, af, _k, m = between(ISO_HEX, d)
    c, r = 0.06 * af, d / 2 + 0.03 * P
    if not lock:
        return [Plate(hexagon(af), z, z + m - c, [(0, 0, r)]), Turn(poly((r, z + m - c), (af / 2, z + m - c), (0.465 * af, z + m), (r, z + m)))]
    m, top = between(LOCK, d)
    return [Plate(hexagon(af), z, z + m, [(0, 0, r)]),
            Turn(poly((r, z + m), (0.46 * af, z + m), (0.46 * af, z + top - 2 * c), (0.42 * af, z + top), (r, z + top)))]


def nut_height(d, lock=False):
    return between(LOCK, d)[1] if lock else between(ISO_HEX, d)[3]


def flat_washer(d, z, large=False):
    """A washer lying on height ``z``."""
    hole, out, h = between(LARGE if large else PLAIN, d)
    return Turn(poly((hole / 2, z), (out / 2, z), (out / 2, z + h), (hole / 2, z + h)))


def _keyed(key, depth, top, rim) -> list:
    """The top ``depth`` of a head with a hexagon hole in it: ``rim(rc)`` = the outline of the ring outside radius ``rc``."""
    rc = 1.06 * key / math.sqrt(3)
    return [Plate(circle(rc), top - depth, top, inner=[hexagon(key)]), Turn(rim(rc))]


def socket_head(d, z) -> list:
    """The round head of a socket head cap screw standing on height ``z``."""
    out, k, key, t, *_ = between(SOCKET, d)
    r, c, top = out / 2, 0.1 * d, z + k
    return [Turn(poly((0, z), (r, z), (r, top - t), (0, top - t))),
            *_keyed(key, t, top, lambda rc: poly((rc, top - t), (r, top - t), (r, top - c), (r - c, top), (rc, top)))]


def sunk_screw(d, length, thread=0.0) -> list:
    """A countersunk screw: its flat top lies in z = 0, its end at −``length``."""
    out, sharp, key, t, *_ = between(SUNK, d)
    r, land, at = out / 2, (sharp - out) / 2, lambda z: sharp / 2 + z                   # (a cone of 90°)
    deep = min(-(sharp - d) / 2 - 0.05 * d, -t - 0.05 * d)
    return [Turn(poly((0, -t), (at(-t), -t), (d / 2, -(sharp - d) / 2), (d / 2, 1.2 * deep), (0, 1.2 * deep))), shank(d, -length, deep),
            *_keyed(key, t, 0.0, lambda rc: poly((rc, -t), (at(-t), -t), (r, -land), (r, 0), (rc, 0)))]


def lengths(head, d) -> tuple:
    """The lengths a screw of thread ``d`` is sold in: "full" (ISO 4017), "part" (ISO 4014), "hex" (either), "socket", "sunk", "stud"."""
    if head == "stud":
        return tuple(x for x in SOLD if x >= 2 * d)
    if head == "socket":
        lo, hi = between(SOCKET, d)[5:]
    elif head == "sunk":
        lo, hi = between(SUNK, d)[4:]
    else:
        a, b, e, f = between(HEX_LONG, d)
        lo, hi = {"full": (a, b), "part": (e, f), "hex": (a, max(b, f))}[head]
    return tuple(x for x in SOLD if lo - 1e-6 <= x <= hi + 1e-6) or (nearest(lo, SOLD),)


def _typed(text) -> tuple:
    """What a typed size of a screw says: ({"d", "length"}, a note, the numbers not used)."""
    ns, note = numbers(text), ""
    if len(ns) > 1 and re.search(r"\bM\s*\d", str(text), re.I) and 0 < ns[1].mm <= 0.25 * ns[0].mm:          # M16 x 1.5 x 60
        note = f"{num(ns[1].mm)} is the thread's pitch: threads are drawn as plain cylinders"
        ns = [ns[0], *ns[2:]]
    return dict(zip(("d", "length"), (n.mm for n in ns))), note, ns


class _Sold(Kind):
    """What the kinds below share: a thread "M12", and a length that exists for that thread."""
    set, looks, places = "Fasteners", LOOK, ("round", "face")

    def called(self, key, v, s):
        return f"M{num(v)}" if key == "d" else super().called(key, v, s)

    def with_(self, s, **typed):
        """Another thread, a length (or plate) that is not sold in it: the nearest that is, said."""
        t = super().with_(s, **typed)
        o, notes = dict(t.s), []
        for key in ("length", "plate"):
            if key not in s or key in typed or s[key] not in self.table(key, s):
                continue
            has = self.table(key, o)
            if has and s[key] not in has:
                o[key] = nearest(s[key], has)
                notes.append(f"{self.called('d', o['d'], o)} has no {self.field(key).label.lower()} {num(s[key])}: {num(o[key])} mm")
        if not notes:
            return t
        last = self.settle(o)
        return Typed(last.s, say(t.note, *notes, last.note), t.anyway)

    def more(self, text) -> dict:
        """Other settings the text names."""
        return {}

    def read(self, text, s):
        typed, note, ns = _typed(text)
        typed = {k: v for k, v in typed.items() if k in s}
        more = self.more(str(text))
        if not typed and not more:
            return Typed(s, self.hint())
        t = self.with_(s, **more, **typed)
        return Typed(t.s, say(note, t.note, unused(ns, 2 if "length" in s else 1)), t.anyway)

    def text(self, s):
        return f"M{num(s['d'])}" + (f" x {num(s['length'])}" if "length" in s else "")

    def fit(self, s, dia):
        fits = [d for d in self.field("d").table if HOLES[d] <= dia + 1e-6]
        return self.with_(s, d=max(fits) if fits else min(self.field("d").table))


def _thread(rows, tip="M12 = a thread of 12 mm"):
    return Field("d", "Thread", min(rows), max(rows), "", whole=True, table=tuple(sorted(rows)), tip=tip)


_LENGTH = dict(lo=5, hi=500, tip="Under the head, to the end")


class HexScrew(_Sold):
    """The head stands on the face, the shank goes down into it (−z)."""
    id, label = "hex_screw", "Hexagon screw"
    words = ("bolt", "ISO 4014", "ISO 4017", "DIN 931", "DIN 933", "tapbout", "zeskantbout", "Sechskantschraube")
    start = {"d": 12, "length": 40, "std": "full", "washer": "one"}
    fields = (_thread(HEX_LONG), Field("length", "Length", **_LENGTH),
              Field("std", "Thread goes", unit="", choices=(("full", "Up to the head (ISO 4017)"), ("part", "Part of the way (ISO 4014)"))),
              Field("washer", "Washer", unit="", choices=(("one", "Under the head"), ("none", "None"))))
    tries = ("M12 x 40", "M20", "ISO 4014 M16 x 100", "M12 x 47")

    def table(self, key, s):
        return lengths(s["std"], s["d"]) if key == "length" else super().table(key, s)

    def more(self, text):
        m = re.search(r"\b(?:4014|931)\b|\b(?:4017|933)\b", text)
        return {"std": "part" if m[0] in ("4014", "931") else "full"} if m else {}

    def text(self, s):
        return f"{'ISO 4014' if s['std'] == 'part' else 'ISO 4017'} {super().text(s)}"

    def arrows(self, s):
        _p, af, k, _m = between(ISO_HEX, s["d"])
        w = between(PLAIN, s["d"])[2] if s["washer"] == "one" else 0.0
        return [Arrow("length", (0, 0, w - s["length"]), (0, 0, -1), s["length"], label="Length"),
                Arrow("d", (af / 2, 0, w + k / 2), (1, 0, 0), s["d"], 2 * s["d"] / af, "Thread")]

    def parts(self, s):
        d, w = s["d"], between(PLAIN, s["d"])[2] if s["washer"] == "one" else 0.0
        out = {HEX_BOLT: ("zinc", _hex_bolt(d, s["length"], w, s["std"] == "part"))}
        if w:
            out[WASH] = ("zinc", [flat_washer(d, 0)])
        return {"": out}


def _hex_bolt(d, length, z, part=False) -> list:
    """A hexagon bolt whose head stands on height ``z``. ``part``: thread on 2 d + 6 mm of it (12 more from 125, 25 from 200)."""
    b = 2 * d + (6 if length <= 125 else 12 if length <= 200 else 25)
    return [*hex_head(d, z), shank(d, z - length, z + 0.3 * between(ISO_HEX, d)[2], b if part else 0.0)]


def _socket_screw(d, length, z) -> list:
    b = 2 * d + 12
    return [*socket_head(d, z), shank(d, z - length, z + 0.2 * d, b if length > b + d else 0.0)]


class SocketScrew(_Sold):
    """The head stands on the face, the shank goes down into it (−z)."""
    id, label = "socket_screw", "Socket head cap screw"
    words = ("Allen", "ISO 4762", "DIN 912", "inbusbout", "binnenzeskant", "Innensechskant", "Zylinderschraube")
    start = {"d": 8, "length": 30}
    fields = (_thread(SOCKET), Field("length", "Length", **_LENGTH))
    tries = ("M8 x 30", "M16", "M8 x 33")

    def table(self, key, s):
        return lengths("socket", s["d"]) if key == "length" else super().table(key, s)

    def arrows(self, s):
        out, k, *_ = between(SOCKET, s["d"])
        return [Arrow("length", (0, 0, -s["length"]), (0, 0, -1), s["length"], label="Length"),
                Arrow("d", (out / 2, 0, k / 2), (1, 0, 0), s["d"], 2 * s["d"] / out, "Thread")]

    def parts(self, s):
        return {"": {SOCKET_SCREW: ("black", _socket_screw(s["d"], s["length"], 0.0))}}


class SunkScrew(_Sold):
    """Its flat top lies in the face, the rest goes down into it (−z)."""
    id, label = "sunk_screw", "Countersunk screw"
    words = ("flat head", "ISO 10642", "DIN 7991", "verzonken", "Senkschraube")
    start = {"d": 8, "length": 25}
    fields = (_thread(SUNK), Field("length", "Length", 8, 500, tip="The whole screw, head and all"))
    tries = ("M8 x 25", "M12", "M8 x 33")

    def table(self, key, s):
        return lengths("sunk", s["d"]) if key == "length" else super().table(key, s)

    def fix(self, s):
        sharp = between(SUNK, s["d"])[1]
        least = math.ceil((sharp - s["d"]) / 2 + 0.5 * s["d"])
        if s["length"] < least:
            return Typed({**s, "length": least}, f"Length {least} mm: shorter there is only head")
        return Typed(s)

    def arrows(self, s):
        out = between(SUNK, s["d"])[0]
        return [Arrow("length", (0, 0, -s["length"]), (0, 0, -1), s["length"], label="Length"),
                Arrow("d", (out / 2, 0, 0), (1, 0, 0), s["d"], 2 * s["d"] / out, "Thread")]

    def parts(self, s):
        return {"": {SUNK_SCREW: ("black", sunk_screw(s["d"], s["length"]))}}


class Nut(_Sold):
    """It stands on the face, on its washer when it has one; a thread through it runs along z."""
    id, label = "nut", "Nut"
    words = ("ISO 4032", "ISO 7040", "DIN 934", "DIN 985", "nyloc", "lock nut", "moer", "borgmoer", "Mutter", "Stopmutter")
    start = {"d": 12, "type": "hex", "washer": "one"}
    fields = (_thread(ISO_HEX), Field("type", "Kind", unit="", choices=(("hex", "Hexagon nut (ISO 4032)"), ("lock", "Lock nut (ISO 7040)"))),
              Field("washer", "Washer", unit="", choices=(("one", "Under it"), ("none", "None"))))
    tries = ("M12", "M20", "lock nut M16", "M13")

    def table(self, key, s):
        return tuple(sorted(LOCK)) if key == "d" and s["type"] == "lock" else super().table(key, s)

    def more(self, text):
        if re.search(r"\block|nyloc|\b(?:7040|985)\b|borg|stop", text, re.I):
            return {"type": "lock"}
        return {"type": "hex"} if re.search(r"\bhex|\b(?:4032|934)\b", text, re.I) else {}

    def text(self, s):
        return f"{'Lock' if s['type'] == 'lock' else 'Hexagon'} nut M{num(s['d'])}"

    def fit(self, s, dia):
        """On a thread of ``dia``."""
        return self.with_(s, d=nearest(dia, self.table("d", s)) if dia > 0 else min(ISO_HEX))

    def arrows(self, s):
        af = between(ISO_HEX, s["d"])[1]
        return [Arrow("d", (af / 2, 0, nut_height(s["d"]) / 2), (1, 0, 0), s["d"], 2 * s["d"] / af, "Thread")]

    def parts(self, s):
        d, w, lock = s["d"], between(PLAIN, s["d"])[2] if s["washer"] == "one" else 0.0, s["type"] == "lock"
        out = {LOCK_NUT if lock else HEX_NUT: ("zinc", nut(d, w, lock))}
        if w:
            out[WASH] = ("zinc", [flat_washer(d, 0)])
        return {"": out}


class Washer(_Sold):
    """It lies on the face."""
    id, label = "washer", "Washer"
    words = ("ISO 7089", "ISO 7093", "DIN 125", "DIN 9021", "ring", "sluitring", "carrosseriering", "Unterlegscheibe", "Scheibe")
    start = {"d": 12, "type": "plain"}
    fields = (_thread(PLAIN, "For a thread of 12 mm: M12"),
              Field("type", "Kind", unit="", choices=(("plain", "Plain (ISO 7089)"), ("large", "Large (ISO 7093)"))))
    tries = ("M12", "M20", "large M16", "M13")

    def table(self, key, s):
        return tuple(sorted(LARGE)) if key == "d" and s["type"] == "large" else super().table(key, s)

    def more(self, text):
        if re.search(r"\blarge|\b(?:7093|9021)\b|carros|\bgro", text, re.I):
            return {"type": "large"}
        return {"type": "plain"} if re.search(r"\bplain|\b(?:7089|7090|125)\b", text, re.I) else {}

    def text(self, s):
        return f"{'Large' if s['type'] == 'large' else 'Plain'} washer M{num(s['d'])}"

    def fit(self, s, dia):
        return self.with_(s, d=nearest(dia, self.table("d", s)) if dia > 0 else min(PLAIN))

    def arrows(self, s):
        _h, out, h = between(LARGE if s["type"] == "large" else PLAIN, s["d"])
        return [Arrow("d", (out / 2, 0, h / 2), (1, 0, 0), s["d"], 2 * s["d"] / out, "Thread")]

    def parts(self, s):
        return {"": {WASH: ("zinc", [flat_washer(s["d"], 0, s["type"] == "large")])}}


class Stud(_Sold):
    """"both": a nut stands on the face, the stud goes down through (−z) to a second nut. "in": screwed into the face (DIN 939),
    its nut at the other end. "rod": a bare threaded rod standing on the face, of any length."""
    id, label = "stud", "Stud"
    words = ("threaded rod", "stud bolt", "DIN 939", "DIN 976", "draadeind", "tapeind", "Gewindestange", "Stiftschraube")
    start = {"d": 16, "length": 100, "ends": "both"}
    fields = (_thread(ISO_HEX), Field("length", "Length", 10, 3000),
              Field("ends", "With", unit="", choices=(("both", "A nut at both ends"), ("in", "Screwed in, a nut on top"), ("rod", "Nothing: a threaded rod"))))
    tries = ("M16 x 100", "M20", "threaded rod M12 x 1000", "M16 x 97")

    def table(self, key, s):
        if key == "length":
            return () if s["ends"] == "rod" else lengths("stud", s["d"])
        return super().table(key, s)

    def more(self, text):
        for k, words in (("rod", r"\brod\b|draadeind|gewindestange|\b97[56]\b"), ("in", r"screwed in|tapeind|\b93[89]\b"), ("both", r"both|stud bolt")):
            if re.search(words, text, re.I):
                return {"ends": k}
        return {}

    def text(self, s):
        return {"both": "Stud bolt", "in": "Screwed in", "rod": "Threaded rod"}[s["ends"]] + " " + super().text(s)

    def least(self, s):
        """The shortest that leaves room between its nuts."""
        d = s["d"]
        one = past(d) + nut_height(d) + between(PLAIN, d)[2]
        return math.ceil({"both": 2 * one, "in": one, "rod": 0.0}[s["ends"]] + 0.25 * d)

    def fix(self, s):
        n = self.least(s)
        if s["length"] >= n:
            return Typed(s)
        n = min([x for x in LENGTHS if x >= n] or [n])
        return Typed({**s, "length": n}, f"Length {n} mm: shorter leaves no room for its {'nuts' if s['ends'] == 'both' else 'nut'}")

    def grip(self, s):
        """What it clamps (mm)."""
        one = past(s["d"]) + nut_height(s["d"]) + between(PLAIN, s["d"])[2]
        return s["length"] - (2 if s["ends"] == "both" else 1) * one

    def notes(self, s):
        return say(super().notes(s), "" if s["ends"] == "rod" else f"Clamps {num(round(self.grip(s), 1))} mm")

    def arrows(self, s):
        d, L = s["d"], s["length"]
        up = {"both": past(d) + nut_height(d) + between(PLAIN, d)[2], "in": L, "rod": L}[s["ends"]]
        ends = [Arrow("length", (0, 0, up - L), (0, 0, -1), L, label="Length") if s["ends"] == "both" else
                Arrow("length", (0, 0, L), (0, 0, 1), L, label="Length")]
        return ends + [Arrow("d", (d / 2, 0, up / 2), (1, 0, 0), d, 2.0, "Thread")]

    def parts(self, s):
        d, L = s["d"], s["length"]
        if s["ends"] == "rod":
            return {"": {STUD: ("zinc", [shank_both(d, 0, L)])}}
        if s["ends"] == "in":
            g = self.grip(s)
            return {"": {STUD: ("zinc", [shank_both(d, -screwed_in(d), L)]), STUD_WASH: ("zinc", [flat_washer(d, g)]),
                         STUD_NUT: ("zinc", nut(d, g + between(PLAIN, d)[2]))}}
        return {"": _stud_set(d, L, self.grip(s))}


def screwed_in(d):
    """How deep a stud goes into the part it is screwed in."""
    return between(STUD_IN, d)[0] if 4 <= d <= 52 else 1.25 * d


def shank_both(d, z0, z1):
    """A threaded rod, both ends chamfered."""
    r, c = d / 2, min(0.6 * between(ISO_HEX, d)[0], (z1 - z0) / 3)
    return Turn(poly((0, z0), (r - c, z0), (r, z0 + c), (r, z1 - c), (r - c, z1), (0, z1)))


def _stud_set(d, length, grip) -> dict:
    """A stud with a washer and a nut at both ends, its top nut on z = 0, ``grip`` mm clamped below that."""
    w, m = between(PLAIN, d)[2], nut_height(d)
    out = (length - grip - 2 * (w + m)) / 2
    return {STUD: ("zinc", [shank_both(d, -grip - w - m - out, w + m + out)]), STUD_WASH: ("zinc", [flat_washer(d, 0)]),
            STUD_NUT: ("zinc", nut(d, w)), WASH_NUT: ("zinc", [flat_washer(d, -grip - w)]), HEX_NUT: ("zinc", nut(d, -grip - w, under=True))}


class EyeBolt(_Sold):
    """The flat eye stands on the face, its hole along y; the shank goes down into it (−z). A pin's bolt that swings (DIN 444 form B),
    no lifting eye."""
    id, label = "eye_bolt", "Eye bolt (swing bolt)"
    words = ("eyebolt", "swing bolt", "DIN 444", "oogbout", "knevelbout", "Augenschraube")
    start = {"d": 12, "length": 75}
    fields = (_thread(EYE), Field("length", "Length", 20, 300, tip="From the middle of the eye to the end"))
    tries = ("M12 x 75", "M20", "M12 x 77")

    def least(self, d):
        return math.ceil(between(EYE, d)[1] / 2 + 1.5 * d)

    def table(self, key, s):
        if key == "length":
            return tuple(x for x in sorted((75, *LENGTHS)) if max(20, self.least(s["d"])) <= x <= 300)
        return super().table(key, s)

    def fix(self, s):
        n = self.least(s["d"])
        return Typed(s) if s["length"] >= n else Typed({**s, "length": n}, f"Length {n} mm: shorter there is hardly a thread")

    def read(self, text, s):
        t = super().read(text, s)
        lifting = re.search(r"\b(?:580|582|3266)\b|lift", str(text), re.I)
        return Typed(t.s, say(t.note, "This is a swing bolt (DIN 444), not a lifting eye" if lifting else ""), t.anyway)

    def arrows(self, s):
        _h, out, w = between(EYE, s["d"])
        return [Arrow("length", (0, 0, out / 2 - s["length"]), (0, 0, -1), s["length"], label="Length"),
                Arrow("d", (out / 2, 0, out / 2), (1, 0, 0), s["d"], 2 * s["d"] / out, "Thread")]

    def parts(self, s):
        d, L = s["d"], s["length"]
        hole, out, w = (x / 2 for x in between(EYE, d))
        flat, a = math.sqrt(out ** 2 - w ** 2), math.degrees(math.asin(w / out))
        eye = Turn([line((hole, -w), (flat, -w)), arc((0, 0), out, -a, a), line((flat, w), (hole, w)), line((hole, w), (hole, -w))],
                   m=T(0, 0, out) @ R("x", 90))                          # a ball with two flat sides and a hole through them
        top = out - (hole + math.sqrt(out ** 2 - (d / 2) ** 2)) / 2      # inside the ring, short of its hole
        b = 2 * d + (6 if L <= 125 else 12 if L <= 200 else 25)
        return {"": {EYE_BOLT: ("zinc", [eye, shank(d, out - L, top, b)])}}


class LevellingFoot(_Sold):
    """It stands on the floor (z = 0), its stem up into the machine; the nut under the machine locks it."""
    id, label, places = "levelling_foot", "Levelling foot", ("face",)
    words = ("machine foot", "leveling foot", "adjustable foot", "stelvoet", "machinevoet", "Stellfuß", "GN 40")
    start = {"d": 16, "length": 100, "plate": 60, "height": 60}
    fields = (_thread(STEM), Field("length", "Length", 40, 200, tip="The stem's thread"),
              Field("plate", "Plate", 40, 80, table=tuple(FOOT), tip="The diameter of the plate on the floor"),
              Field("height", "Floor to machine", 20, 240, tip="Where the machine rests: the top of the nut"))
    tries = ("M16 x 100", "M12 x 80 plate 50", "machine at 75", "M16 x 97")

    def table(self, key, s):
        if key == "length":
            return STEM_LONG[nearest(s["d"], STEM_LONG)]
        if key == "plate" and s["d"] > 18:
            return (80,)
        return super().table(key, s)

    def up(self, s):
        """Where the stem's thread starts."""
        return between(STEM, s["d"])[0] + between(FOOT, s["plate"])[1]

    def fix(self, s):
        d, o, notes = s["d"], dict(s), []
        n = math.ceil(nut_height(d) + d + 3)
        if o["length"] < n:
            o["length"] = n
            notes.append(f"Length {n} mm: shorter leaves no room for its nut")
        lo, hi = math.ceil(self.up(o) + nut_height(d) + 1), math.floor(self.up(o) + o["length"] - d)
        h = min(max(o["height"], lo), hi)
        if h != o["height"]:
            o["height"] = h
            notes.append(f"Floor to machine {h} mm: this foot goes from {lo} to {hi}")
        return Typed(o, say(*notes))

    def read(self, text, s):
        t, typed = str(text)[:200], {}
        for key, rx in (("height", r"machine(?:\s+at)?|height|high"), ("plate", r"plate|\bon|ø")):
            m = re.search(rf"(?:{rx})\s*(\d[\d .,]*(?:mm|cm|m|in|\")?)", t, re.I)
            if m and numbers(m[1]):
                typed[key], t = numbers(m[1])[0].mm, t[:m.start()] + " " + t[m.end():]
        more, note, ns = _typed(t)
        if not typed and not more:
            return Typed(s, self.hint())
        r = self.with_(s, **more, **typed)
        return Typed(r.s, say(note, r.note, unused(ns, 2)), r.anyway)

    def text(self, s):
        return f"{super().text(s)}, plate {num(s['plate'])}, machine at {num(s['height'])}"

    def arrows(self, s):
        d, top = s["d"], self.up(s) + s["length"]
        af = between(ISO_HEX, d)[1]
        return [Arrow("length", (0, 0, top), (0, 0, 1), s["length"], label="Length"), Arrow("plate", (s["plate"] / 2, 0, 1), (1, 0, 0), s["plate"], 2.0, "Plate"),
                Arrow("height", (af / 2, 0, s["height"]), (0, 0, 1), s["height"], label="Floor to machine"),
                Arrow("d", (d / 2, 0, top - d / 2), (1, 0, 0), d, 2.0, "Thread")]

    def parts(self, s):
        d, r, D = s["d"], s["d"] / 2, s["plate"] / 2
        up, top, thick = self.up(s), self.up(s) + s["length"], between(FOOT, s["plate"])[0]
        _up, flats, key = between(STEM, d)
        neck, c = 0.45 * up, 0.6 * between(ISO_HEX, d)[0]
        plate = Turn(poly((0, 0), (D, 0), (D, thick), (1.35 * r, thick), (0.75 * r, neck), (0, neck)))
        if d < 16:                                                       # a hexagon to hold it by, a plain top
            stem = [Plate(hexagon(flats), neck, up), shank(d, up - 0.2 * (up - neck), top - c), Turn(poly((0, top - c), (r, top - c), (r - c, top), (0, top)))]
        else:                                                            # two flats, and a key's hole in its top
            a = math.degrees(math.acos(flats / d))
            two = Plate([arc((0, 0), r, a, 180 - a), line(_on(r, 180 - a), _on(r, 180 + a)), arc((0, 0), r, 180 + a, 360 - a), line(_on(r, -a), _on(r, a))],
                        0.6 * up, up)
            deep = 1.2 * key
            stem = [Turn(poly((0, neck), (r, neck), (r, 0.6 * up), (0, 0.6 * up))), two, Turn(poly((0, up), (r, up), (r, top - deep), (0, top - deep))),
                    *_keyed(key, deep, top, lambda rc: poly((rc, top - deep), (r, top - deep), (r, top - c), (r - c, top), (rc, top)))]
        return {"": {FOOT_PLATE: ("foot", [plate]), FOOT_STEM: ("foot", stem), HEX_NUT: ("zinc", nut(d, s["height"], under=True))}}


def _on(r, deg):
    return r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg))


# ---- every hole of a pattern ------------------------------------------------------------------------------------------

MOST_HOLES = 64


def length_for(d, clamp, head="hex", nuts="washers") -> tuple:
    """(length, whether it is sold, how far it comes past what holds it) of the bolt of thread ``d`` that clamps ``clamp`` mm: what
    lies between plus washers, nut and two turns of thread, rounded **up** to a length that exists. ``nuts``: "washers", "nut",
    or "tapped" = no nut, the thread goes one thickness of the bolt into the part behind (a stud 1.25: not in its length)."""
    w = between(PLAIN, d)[2] if nuts != "nut" else 0.0
    m = nut_height(d) + past(d)
    if head == "stud":
        need = clamp + (m + w) * (1 if nuts == "tapped" else 2)
    else:
        need = clamp + w + (d if nuts == "tapped" else m + (w if nuts == "washers" else 0.0))
    sold = [x for x in lengths(head, d) if x >= need - 1e-6]
    n = min(sold) if sold else math.ceil(need / 10 - 1e-6) * 10
    more = n - need
    return n, bool(sold), (more / 2 + past(d) if head == "stud" and nuts != "tapped" else d + more if nuts == "tapped" and head != "stud" else past(d) + more)


class _Once(Copies):
    """Pieces that sit in many holes: their mesh is worked out once."""

    def __init__(self, pieces):
        super().__init__(pieces, [T()])
        self.made = None

    def geo(self):
        self.made = self.made or super().geo()
        return self.made


class BoltSet(_Sold):
    """The heads stand on z = 0, what they clamp lies below it. On a circle (the first one on +x), or at ``points``."""
    id, label = "bolt_set", "Bolts for a hole pattern"
    words = ("flange bolts", "bolt circle", "every hole", "flensbouten", "steekcirkel", "Lochkreis", "Flanschschrauben")
    places = ("face",)
    start = {"n": 4, "d": 16, "circle": 145, "clamp": 40, "head": "hex", "nuts": "washers", "points": []}
    kept = ("points",)
    fields = (Field("n", "Holes", 2, MOST_HOLES, "", whole=True), _thread([d for d in ISO_HEX if d >= 5]),
              Field("circle", "Hole circle", 10, 8000, tip="The diameter of the circle the holes lie on"),
              Field("clamp", "Clamps", 1, 450, tip="How thick all that lies between is together: the bolt's length follows from it"),
              Field("head", "Bolts", unit="", choices=(("hex", "Hexagon bolts"), ("socket", "Socket head screws"), ("stud", "Studs"))),
              Field("nuts", "Held by", unit="", choices=(("washers", "Nuts and washers"), ("nut", "Nuts"), ("tapped", "Thread in the part"))))
    tries = ("8 x M16 on 240, clamps 40", "12 x M20 on 295", "M12", "clamps 44")

    def table(self, key, s):
        return tuple(d for d in sorted(SOCKET) if d >= 5) if key == "d" and s["head"] == "socket" else super().table(key, s)

    def fix(self, s):
        wide = max(between(PLAIN, s["d"])[1], 1.155 * between(ISO_HEX, s["d"])[1])
        least = math.ceil(1.02 * wide / math.sin(math.pi / s["n"]))
        if s["circle"] >= least:
            return Typed(s)
        return Typed({**s, "circle": least}, f"{s['n']} x M{num(s['d'])} need a circle of {least} mm: closer they touch")

    def settle(self, s):
        """``points`` (the holes that lie on no circle) is no setting anyone types, so no ``Field``: it is kept here."""
        s, at = s if isinstance(s, dict) else {}, []
        for p in s["points"] if isinstance(s.get("points"), (list, tuple)) else []:
            try:
                x, y = (round(float(v), 4) for v in p)
            except (TypeError, ValueError, OverflowError):
                continue
            if abs(x) <= 1e5 and abs(y) <= 1e5 and all(math.hypot(x - a, y - b) > 0.5 for a, b in at):         # (nan: False)
                at.append([x, y])
        at = at[:MOST_HOLES]
        if len(at) < 2:
            return super().settle(s)
        f = self.field("circle")
        t = super().settle({**s, "circle": f.hi})
        far = min(max(round(2 * max(math.hypot(*p) for p in at), 3), f.lo), f.hi)
        note = "" if t.s["n"] == len(at) else f"{len(at)} bolts: their holes were picked in the model"
        return Typed({**t.s, "n": len(at), "circle": far, "points": at}, say(t.note, note))

    def read(self, text, s, *, chosen=None):
        t, typed, more = str(text)[:200], {}, {}
        num_ = r"(\d[\d .,]*(?:mm|cm|m|in|\")?)"
        for key, rx in (("clamp", r"clamp\w*\s*" + num_), ("circle", r"(?:\bon|circle|pcd|ø)\s*(?:of\s*)?" + num_)):
            m = re.search(rx, t, re.I)
            if m and numbers(m[1]):
                typed[key], t = numbers(m[1])[0].mm, t[:m.start()] + " " + t[m.end():]
        m = re.search(r"\bM\s*(\d+(?:[.,]\d+)?)", t, re.I)
        if m:
            typed["d"], t = numbers(m[1])[0].mm, t[:m.start()] + " " + t[m.end():]
        ns = numbers(t)
        if ns:
            typed["n"] = ns[0].raw
        for key, words in (("head", (("stud", r"\bstud"), ("socket", r"socket|allen|inbus"), ("hex", r"\bhex"))),
                           ("nuts", (("tapped", r"tapped|thread in"), ("washers", r"washer"), ("nut", r"\bnuts?\b")))):
            for v, rx in words:
                if re.search(rx, str(text), re.I):
                    more[key] = v
                    break
        if not typed and not more:
            return Typed(s, self.hint())
        r = self.with_(s, **{**more, **typed})
        if chosen is not None:                         # even a typed M16 or "washers" overrides the automatic choice
            chosen.update(more)
            chosen.update(typed)
        return Typed(r.s, say(r.note, unused(ns, 1)), r.anyway)

    def text(self, s):
        return f"{s['n']} x M{num(s['d'])}" + ("" if s["points"] else f" on {num(s['circle'])}") + f", clamps {num(s['clamp'])}"

    def notes(self, s):
        n, sold, out = length_for(s["d"], s["clamp"], s["head"], s["nuts"])
        std = {"socket": "ISO 4762 ", "stud": "studs "}.get(s["head"]) or ("ISO 4014 " if n >= between(HEX_LONG, s["d"])[2] else "ISO 4017 ")
        tail = "" if s["nuts"] == "tapped" and s["head"] == "stud" else f", {num(round(out, 1))} mm " + ("into the part" if s["nuts"] == "tapped" else "past the nut")
        return say(super().notes(s), f"{s['n']} x {std}M{num(s['d'])} x {num(n)}{tail}",
                   "" if sold else f"No M{num(s['d'])} is sold that long (the longest is {num(max(lengths(s['head'], s['d'])))} mm)")

    def arrows(self, s):
        d, c = s["d"], s["clamp"]
        x, y = self.at(s)[0]
        af = between(ISO_HEX, d)[1]
        out = [Arrow("clamp", (x, y, -c), (0, 0, -1), c, label="Clamps"), Arrow("d", (x, y + af / 2, 0.3 * d), (0, 1, 0), d, 2 * d / af, "Thread")]
        return out if s["points"] else [Arrow("circle", (x, 0, 0), (1, 0, 0), s["circle"], 2.0, "Hole circle"), *out]

    def at(self, s) -> list:
        """The middle of every hole."""
        if s["points"]:
            return s["points"]
        return [tuple(m[:2, 3]) for m in ring(s["n"], s["circle"] / 2)]

    def one(self, s) -> dict:
        """What sits in one hole."""
        d, c, head, nuts = s["d"], s["clamp"], s["head"], s["nuts"]
        n, _sold, _out = length_for(d, c, head, nuts)
        w, m = between(PLAIN, d)[2], nut_height(d)
        if head == "stud":
            if nuts == "tapped":
                return {STUD: ("zinc", [shank_both(d, -c - screwed_in(d), n - c)]), STUD_WASH: ("zinc", [flat_washer(d, 0)]), STUD_NUT: ("zinc", nut(d, w))}
            if nuts == "washers":
                return _stud_set(d, n, c)
            out = (n - c - 2 * m) / 2
            return {STUD: ("zinc", [shank_both(d, -c - m - out, m + out)]), STUD_NUT: ("zinc", nut(d, 0)), HEX_NUT: ("zinc", nut(d, -c, under=True))}
        z = w if nuts != "nut" else 0.0
        out = {SOCKET_SCREW: ("black", _socket_screw(d, n, z))} if head == "socket" else {
            HEX_BOLT: ("zinc", _hex_bolt(d, n, z, n >= between(HEX_LONG, d)[2]))}
        if z:
            out[WASH] = ("zinc", [flat_washer(d, 0)])
        if nuts == "washers":
            out[WASH_NUT] = ("zinc", [flat_washer(d, -c - w)])
        if nuts != "tapped":
            out[HEX_NUT] = ("zinc", nut(d, -c - (w if nuts == "washers" else 0.0), under=True))
        return out

    def parts(self, s):
        """A sub-assembly per hole: in an exploded view every bolt then turns out about its own middle."""
        one = self.one(s)
        for _look, pieces in one.values():
            for p in pieces:
                p.sides = 20 if s["n"] > 8 and isinstance(p, Turn) else p.sides
        one = {name: (look, _Once(pieces)) for name, (look, pieces) in one.items()}
        return {f"Bolt {i + 1}": {name: (look, [Copies([pieces], [T(x, y, 0)])]) for name, (look, pieces) in one.items()}
                for i, (x, y) in enumerate(self.at(s))}


def same_holes(rows, clicked) -> list:
    """The holes that belong to the one that was clicked: which of ``rows`` (origin, direction, radius of a part's round faces: 7
    numbers each, any unit) are as wide, run the same way and – when it lies on an even circle round another round face of the part
    (a flange's bore) – lie on that circle. Their numbers, the clicked one first."""
    a = np.asarray(rows, float).reshape(-1, 7)
    o, r = a[:, :3], a[:, 6]
    d = a[:, 3:6] / np.linalg.norm(a[:, 3:6], axis=1)[:, None]
    z = d[clicked]
    same_way = np.abs(d @ z) > 0.9999
    p = (o - o[clicked]) @ along((0, 0, 0), z)[:3, :2]                   # seen along the hole
    like = np.nonzero(same_way & (np.abs(r - r[clicked]) < 0.02 * r[clicked]))[0]
    like = [clicked] + [i for i in like if i != clicked and np.linalg.norm(p[i] - p[clicked]) > 0.5 * r[clicked]]
    keep = []
    for i in like:                                                       # (two faces of one hole count once)
        if all(np.linalg.norm(p[i] - p[k]) > 0.5 * r[clicked] for k in keep):
            keep.append(int(i))
    best = []
    for c in np.nonzero(same_way)[0]:
        far = np.linalg.norm(p[keep] - p[c], axis=1)
        if far[0] < 1.5 * r[clicked]:
            continue
        on = [k for k, f in zip(keep, far) if abs(f - far[0]) < 0.02 * far[0]]
        if len(on) > max(2, len(best)) and _even(p[on] - p[c]):
            best = on
    return best or keep


def _even(p) -> bool:
    """Points round the origin, spread evenly?"""
    a = np.sort(np.arctan2(p[:, 1], p[:, 0]))
    gaps = np.diff(np.append(a, a[0] + 2 * math.pi))
    return len(p) > 2 and float(np.abs(gaps - 2 * math.pi / len(p)).max()) < 0.02


def hole_warning(d, dia) -> str:
    """Check the same clearance as automatic sizing, also for a thread chosen by hand."""
    need = HOLE.get(d, d)
    if need <= dia + 0.05:
        return ""
    return f"The {num(dia)} mm hole is too small for the {num(d)} mm bolt (M{num(d)} needs {num(need)} mm)"


def for_holes(at, normal, holes, clamp, **settings) -> tuple:
    """**A bolt in every hole**: (``Typed``, frame) of a ``bolt_set``. ``holes`` = [(x, y, z, diameter)], any point on each hole's middle
    line; ``at`` = a point of the face the heads stand on, ``normal`` out of that face; ``clamp`` = how thick what lies between is.
    ``settings``: other settings as they are (``d``, ``head``, ``nuts``). mm, all in one frame – the frame that comes back too. The
    thread is the biggest that goes through the smallest hole (with ``nuts="tapped"`` that hole is the clamped part's, too).
    ValueError with a sentence when there is nothing to put bolts in."""
    h = np.asarray(holes, float).reshape(-1, 4)
    n = np.asarray(normal, float)
    size = float(np.linalg.norm(n))
    if not len(h) or not np.isfinite(h).all() or not np.isfinite(n).all() or size < 1e-9:
        raise ValueError("There is no hole to put a bolt in")
    if len(h) < 2:
        raise ValueError("One hole: put a single bolt in it")
    if len(h) > MOST_HOLES:
        raise ValueError(f"{len(h)} holes: at most {MOST_HOLES} at once")
    n = n / size
    p = h[:, :3] - ((h[:, :3] - np.asarray(at, float)) @ n)[:, None] * n                # every hole's middle, in the face
    flat = along((0, 0, 0), n)
    q = p @ flat[:3, :2]
    c, r, on_circle = _circle(q)
    mid = flat[:3, :2] @ c + n * float(np.asarray(at, float) @ n)
    m = along(mid, n, p[0] - mid if np.linalg.norm(p[0] - mid) > 1e-6 else None)
    k = BoltSet()
    s = {**k.start, **{key: v for key, v in settings.items() if key in k.start}, "n": len(h), "points": []}
    if on_circle:
        s["circle"] = round(2 * r, 3)
    else:
        s["points"] = [[round(float(v), 4) for v in (x - mid) @ m[:3, :2]] for x in p]
    dia = h[:, 3]
    fits = [d for d in k.table("d", s) if HOLE[d] <= dia.min() + 0.05]
    note = "" if dia.max() - dia.min() < 0.1 else f"The holes are {num(dia.min())} to {num(dia.max())} mm wide: the smallest decides"
    d = settings.get("d") or (max(fits) if fits else 5)
    t = k.with_(k.settle(s).s, d=d, clamp=clamp)
    return Typed(t.s, say(note, hole_warning(t.s["d"], dia.min()), t.note), t.anyway), m


def _circle(q) -> tuple:
    """(middle, radius, whether the points lie evenly on that circle) of points in a plane."""
    mid = q.mean(0)
    if len(q) < 3:
        return mid, 0.0, False
    r = np.linalg.norm(q - mid, axis=1)
    R = float(r.mean())
    return mid, R, bool(R > 1e-6 and np.abs(r - R).max() < max(0.02, 1e-3 * R) and _even(q - mid))


KINDS = (Bolt(), HexScrew(), SocketScrew(), SunkScrew(), Nut(), Washer(), Stud(), EyeBolt(), LevellingFoot(), BoltSet())
