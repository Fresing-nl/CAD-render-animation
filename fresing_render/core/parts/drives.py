"""Drives (task 0859f): an electric motor, a worm gearbox, an in-line gearbox, a coupling, a shaft with its keys, a rack with
its gear. All turn: a motor put on a gearbox, a coupling, a sprocket (``chains.py``) hands its turning on by itself – every
kind that has a shaft end or a bore says so with ``ports`` (below), ``blender/parts_drives.py`` puts them together.

**Sizes** (mm), read 23 Dec 2026 from ``12sqawdwq/ForgeSpec-Studio`` (commit 594cfc3, MIT), a transcription of the "Machinery
Design Handbook", 6th edition; the table numbers are the book's:
- motors: 18-1-79 (outline), 18-1-94 (flanges), 18-1-102 (frames 63 … 90, JB/T 1009); the feet, shaft ends and flanges are
  IEC 60072-1's. Powers at 4 poles: 18-1-51 (80 … 132), 18-1-36 (JB/T 10391, 132 … 315), 18-1-97 (63, 71);
- worm gearbox: 17-2-56 and the ratios 17-2-57. Our reading of its letters (the book's drawing was not seen): B feet, C holes,
  H1 floor to worm, a worm to wheel, L1 / L4 the ends of the two shafts;
- in-line gearbox: 18-1-71 (YCJ on feet, JB/T 6447-2010); LJ is read as "shoulder to the motor's flange";
- jaw couplings LM: GB/T 5272-2002; keys: GB/T 1095, the same as DIN 6885-1.
**Ours, no standard:** the shapes of castings, covers, fins, fans, boxes and jaws; hole sizes of the worm gearbox's feet; the
second shaft of an in-line gearbox. Keys are drawn with square ends (form B) in the shaft's slot.
"""
from __future__ import annotations

import math
import re
from typing import NamedTuple

import numpy as np

from . import Arrow, Field, Joint, Kind, Look, Typed, between, nearest, num, numbers, say, unused
from .rolling import ANGLE, FOOT, MODULES, PLAY, GearPair, Mesh2, keyed_bore, tooth
from .shapes import Copies, Plate, R, T, Turn, along, arc, circle, hexagon, line, poly, ring


# ---- shaft ends and bores ---------------------------------------------------------------------------------------------

class Port(NamedTuple):
    """Where another part goes on: a shaft's end (``gives``) or a bore. ``at`` = the shaft's shoulder / the bore's mouth,
    ``along`` = the way out of the machine / into the bore: a shaft in a bore = the two frames in one place. ``up`` = where
    the key is, ``length`` = how long the shaft's end is / how deep the bore goes, ``joint`` = which joint turns it ("" =
    it stands still)."""
    name: str
    joint: str
    at: tuple
    along: tuple
    dia: float
    up: tuple
    gives: bool
    length: float


def other_bore(s, port, dia) -> dict:
    """The setting that gives a bore this diameter: {} when it has none of its own."""
    k = "bore" + "".join(c for c in port.name if c in "12")
    return {k: dia} if k in s else {"bore1": dia} if "bore1" in s and k == "bore" else {}


# ---- pieces several of them use ---------------------------------------------------------------------------------------

# shaft up to: (key width, key height, how deep it lies in the shaft, how deep in the hub)
KEYS = {8: (2, 2, 1.2, 1), 10: (3, 3, 1.8, 1.4), 12: (4, 4, 2.5, 1.8), 17: (5, 5, 3, 2.3), 22: (6, 6, 3.5, 2.8), 30: (8, 7, 4, 3.3),
        38: (10, 8, 5, 3.3), 44: (12, 8, 5, 3.3), 50: (14, 9, 5.5, 3.8), 58: (16, 10, 6, 4.3), 65: (18, 11, 7, 4.4), 75: (20, 12, 7.5, 4.9),
        85: (22, 14, 9, 5.4), 95: (25, 14, 9, 5.4), 110: (28, 16, 10, 6.4), 130: (32, 18, 11, 7.4), 150: (36, 20, 12, 8.4),
        170: (40, 22, 13, 9.4), 200: (45, 25, 15, 10.4), 230: (50, 28, 17, 11.4), 260: (56, 32, 20, 12.4), 290: (63, 32, 20, 12.4),
        330: (70, 36, 22, 14.4), 380: (80, 40, 25, 15.4), 440: (90, 45, 28, 17.4), 500: (100, 50, 31, 19.4)}
# IEC shaft ends: diameter -> length
ENDS = {9: 20, 11: 23, 14: 30, 19: 40, 24: 50, 28: 60, 32: 80, 38: 80, 42: 110, 48: 110, 55: 110, 60: 140, 65: 140, 75: 140, 80: 170,
        90: 170, 100: 210, 120: 210}
SIDE = np.array(((1.0, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # an outline (x, up), its thickness across


def key_size(d) -> tuple:
    """(width, height, depth in the shaft, depth in the hub) of the key of a shaft; under 6 mm there is none."""
    if d < 6:
        return 0.0, 0.0, 0.0, 0.0
    up = [k for k in KEYS if d <= k]
    return KEYS[min(up)] if up else tuple(x * d / 500 for x in KEYS[500])


def shaft_end(d, e, back=0.0, m=None) -> list:
    """The end of a shaft along +z: from ``-back`` to ``e``, its corner taken off, its key in it on +x."""
    c = min(0.06 * d, 2.5, 0.2 * e)
    out = [Turn(poly((0, -back), (d / 2, -back), (d / 2, e - c), (d / 2 - c, e), (0, e)))]
    b, h, t1, _t2 = key_size(d)
    if b and e > 1.6 * b:
        out.append(key(d, b, h, t1, 0.1 * e, 0.9 * e))
    return [Copies(out, [m])] if m is not None else out


def key(d, b, h, t1, z0, z1):
    """A key with square ends, on +x of a shaft along z."""
    x = d / 2 - t1
    return Plate(poly((x + 0.05, -b / 2), (x + h, -b / 2), (x + h, b / 2), (x + 0.05, b / 2)), z0, z1)


def heads(n, r, z, d, start=0.0, m=None):
    """``n`` bolt heads for a thread ``d`` on a circle, standing on ``z``."""
    at = ring(n, r, 0, start)
    return Copies([Plate(hexagon(1.55 * d), z, z + 0.65 * d)], at if m is None else [m @ a for a in at])


def sector(r0, r1, a0, a1):
    """The outline of a slot between two radii and two angles."""
    p = lambda r, a: (r * math.cos(math.radians(a)), r * math.sin(math.radians(a)))
    return [arc((0, 0), r1, a0, a1), line(p(r1, a1), p(r0, a1)), arc((0, 0), r0, a1, a0), line(p(r0, a0), p(r1, a0))]


def eye(x, y, z, size):
    """A lifting eye standing on (x, y, z), x up."""
    r = 0.34 * size
    return [Turn(circle(0.09 * size, (r, 0)), sides=24, m=T(x + 0.18 * size + r, y, z) @ R("x", 90)),
            Turn(poly((0, 0), (0.22 * size, 0), (0.22 * size, 0.2 * size), (0, 0.2 * size)), m=T(x - 0.02 * size, y, z) @ R("y", 90))]


def feet(h, a, b, c, ab, aa, bb, ha, k, r):
    """Cast feet under a body of radius ``r`` on z, x up, the floor at -h: holes ``a`` apart across, ``b`` along, the first
    one at z = c."""
    out, mid = [], c + b / 2
    for s in (-1, 1):
        y0, y1 = sorted((s * (ab / 2 - aa), s * ab / 2))
        out.append(Plate(poly((y0, mid - bb / 2, aa / 6), (y1, mid - bb / 2, aa / 6), (y1, mid + bb / 2, aa / 6), (y0, mid + bb / 2, aa / 6)),
                         -h, -h + ha, holes=[(s * a / 2, c, k / 2), (s * a / 2, c + b, k / 2)], m=UP))
        low = -h + 0.6 * ha
        q = [(low, s * (ab / 2 - 0.14 * aa)), (-0.42 * r, s * 0.90 * r), (-0.84 * r, s * 0.45 * r), (low, s * (ab / 2 - 0.94 * aa))]
        gap = max(0.16 * b, 1.5 * k)
        out.append(Plate(poly(*q[::s]), c + gap, c + b - gap))
    return out


UP = np.array(((0, 0, 1.0, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))         # an outline (y, z), its thickness along x


# ---- a motor ----------------------------------------------------------------------------------------------------------

# (frame, core): A, B, C, D, E, K, AB, AC, HD, L, AA, BB, HA, flange, kW at 4 poles
MOTORS = {
    (63, "M"): (100, 80, 40, 11, 23, 7, 130, 130, 165, 230, 30, 105, 7, 115, (0.12, 0.18)),
    (71, "M"): (112, 90, 45, 14, 30, 7, 145, 145, 180, 255, 32, 115, 8, 130, (0.25, 0.37)),
    (80, "M"): (125, 100, 50, 19, 40, 10, 160, 165, 200, 295, 34, 128, 9, 165, (0.55, 0.75)),
    (90, "S"): (140, 100, 56, 24, 50, 10, 180, 175, 190, 400, 36, 130, 12, 165, (1.1,)),
    (90, "L"): (140, 125, 56, 24, 50, 10, 180, 175, 190, 430, 36, 155, 12, 165, (1.5,)),
    (100, "L"): (160, 140, 63, 28, 60, 12, 205, 205, 245, 465, 40, 176, 14, 215, (2.2, 3)),
    (112, "M"): (190, 140, 70, 28, 60, 12, 245, 230, 265, 490, 50, 180, 15, 215, (4,)),
    (132, "S"): (216, 140, 89, 38, 80, 12, 280, 270, 315, 525, 60, 200, 18, 265, (5.5,)),
    (132, "M"): (216, 178, 89, 38, 80, 12, 280, 270, 315, 575, 60, 238, 18, 265, (7.5,)),
    (160, "M"): (254, 210, 108, 42, 110, 15, 330, 325, 385, 645, 70, 270, 20, 300, (11,)),
    (160, "L"): (254, 254, 108, 42, 110, 15, 330, 325, 385, 690, 70, 314, 20, 300, (15,)),
    (180, "M"): (279, 241, 121, 48, 110, 15, 355, 360, 430, 810, 70, 311, 22, 300, (18.5,)),
    (180, "L"): (279, 279, 121, 48, 110, 15, 355, 360, 430, 850, 70, 349, 22, 300, (22,)),
    (200, "L"): (318, 305, 133, 55, 110, 19, 395, 400, 475, 890, 70, 379, 25, 350, (30,)),
    (225, "S"): (356, 286, 149, 60, 140, 19, 435, 450, 530, 930, 75, 368, 28, 400, (37,)),
    (225, "M"): (356, 311, 149, 60, 140, 19, 435, 450, 530, 970, 75, 393, 28, 400, (45,)),
    (250, "M"): (406, 349, 168, 65, 140, 24, 490, 495, 575, 1050, 80, 455, 30, 500, (55,)),
    (280, "S"): (457, 368, 190, 75, 140, 24, 550, 555, 640, 1100, 85, 530, 35, 500, (75,)),
    (280, "M"): (457, 419, 190, 75, 140, 24, 550, 555, 640, 1180, 85, 581, 35, 500, (90,)),
    (315, "S"): (508, 406, 216, 80, 170, 28, 628, 645, 760, 1300, 120, 610, 45, 600, (110,)),
    (315, "M"): (508, 457, 216, 80, 170, 28, 628, 645, 760, 1350, 120, 660, 45, 600, (132,)),
    (315, "L"): (508, 508, 216, 80, 170, 28, 628, 645, 760, 1450, 120, 750, 45, 600, (160, 200)),
}
# flange: spigot N, outside P, holes, hole, spigot height T (the number itself = the bolt circle)
FLANGES = {115: (95, 140, 4, 10, 3), 130: (110, 160, 4, 10, 3.5), 165: (130, 200, 4, 12, 3.5), 215: (180, 250, 4, 15, 4), 265: (230, 300, 4, 15, 4),
           300: (250, 350, 4, 19, 5), 350: (300, 400, 4, 19, 5), 400: (350, 450, 8, 19, 5), 500: (450, 550, 8, 19, 5), 600: (550, 660, 8, 24, 6)}
FRAMES = tuple(sorted({f for f, _c in MOTORS}))
CORES = {f: [c for g, c in MOTORS if g == f] for f in FRAMES}


def motor_flange(frame) -> int:
    return MOTORS[frame, CORES[frame][0]][13]


def motor_shaft(frame) -> tuple:
    """(diameter, length) of the shaft end of a frame."""
    return MOTORS[frame, CORES[frame][0]][3:5]


class Motor(Kind):
    """On feet: the middle of its four foot holes at the origin, the shaft towards +x. On a flange: the flange's face at the
    origin, the shaft down (-z, into the machine it is put on)."""
    id, label, set = "motor", "Electric motor", "Drives"
    words = ("electric motor", "motor", "drive", "IEC", "elektromotor", "Elektromotor", "kW", "aandrijving", "Antrieb")
    start = {"h": 112, "core": "M", "mount": "foot"}
    fields = (Field("h", "Frame", 63, 315, "", table=FRAMES, whole=True, tip="The height of the shaft above the feet (IEC 60072)"),
              Field("core", "Length", unit="", choices=(("S", "Short"), ("M", "Medium"), ("L", "Long"))),
              Field("mount", "Mounted on", unit="", choices=(("foot", "Feet"), ("flange", "Flange"), ("both", "Feet and flange"))))
    looks = {"motor": Look("Motors", "paint_satin", "RAL 5010", 0.05), "shaft": Look("Shafts", "steel_turned", "", 0.03),
             "fan": Look("Plastic parts", "plastic_matte", "RAL 9005"), "plate": Look("Nameplates", "aluminium_anodized")}
    tries = ("4 kW", "132M flange", "160L foot")

    def fix(self, s):
        o = dict(s, h=nearest(s["h"], FRAMES))
        note = ""
        if o["core"] not in CORES[o["h"]]:
            had, o["core"] = o["core"], CORES[o["h"]][-1]
            note = f"There is no {o['h']}{had}: {o['h']}{o['core']}" if s["h"] == o["h"] else ""
        return Typed(o, note)

    def with_(self, s, **typed):
        """Frames in between do not exist, also not "anyway"."""
        t = super().with_(s, **typed)
        return Typed(t.s, t.note)

    def called(self, key, v, s):
        return f"Frame {num(v)}" if key == "h" else super().called(key, v, s)

    def pull(self, s, key, value):
        """Pulled to another frame: the length that goes with it, nothing to say."""
        if not math.isfinite(value):
            return Typed(s)
        h = nearest(value, FRAMES)
        return Typed(self.settle(dict(s, h=h, core=s["core"] if s["core"] in CORES[h] else CORES[h][-1])).s)

    def read(self, text, s):
        low = str(text).lower()
        o, notes = dict(s), []
        if re.search(r"b\s?35\b|both|foot.*flange|flange.*f[oe]+t", low):
            o["mount"] = "both"
        elif re.search(r"flange|b\s?5\b|v\s?1\b|flens|flansch", low):
            o["mount"] = "flange"
        elif re.search(r"f[oe]+t|b\s?3\b|voet|fuß|fuss", low):
            o["mount"] = "foot"
        kw = re.search(r"(\d+(?:[.,]\d+)?)\s*(kw|hp|pk|ps)\b", low)
        size = re.search(r"(?<![\d.,])(\d{2,4})\s*(s|m|l)?\d?(?![\da-z]|[.,]\d)", re.sub(r"\bb\s?\d+\b", " ", low))
        if kw:
            p = float(kw[1].replace(",", ".")) * (1.0 if kw[2] == "kw" else 0.7457 if kw[2] == "hp" else 0.7355)
            if not 0 < p < math.inf:
                return Typed(s, "A motor needs some power: 4 kW")
            fits = [(max(x[14]), k) for k, x in MOTORS.items() if max(x[14]) >= 0.98 * p]
            if not fits:
                fits, notes = [(200, (315, "L"))], ["200 kW at 4 poles is the most there is"]
            o["h"], o["core"] = min(fits)[1]
        elif size:
            h = float(size[1])
            o["h"] = nearest(h, FRAMES)
            o["core"] = size[2].upper() if size[2] else o["core"] if o["core"] in CORES[o["h"]] else CORES[o["h"]][-1]
            if o["h"] != h:
                notes.append(f"Frame {num(h)} does not exist: Frame {o['h']} is the nearest (there is {self.near('h', h, FRAMES, s)})")
        elif o == s:
            return Typed(s, self.hint())
        t = self.settle(o)
        return Typed(t.s, say(*notes, t.note))

    def hint(self):
        return "Type the power or the frame: 4 kW, 132M flange"

    def text(self, s):
        return f"{s['h']}{s['core']} {'foot and flange' if s['mount'] == 'both' else s['mount']}"

    def notes(self, s):
        x = MOTORS[s["h"], s["core"]]
        return f"{' or '.join(num(p) for p in x[14])} kW at about 1450 turns a minute · shaft Ø {x[3]} x {x[4]}"

    def frame(self, s):
        """Of the drawing (z from the shaft's shoulder to the fan, x up) in the part."""
        if s["mount"] == "flange":
            return np.eye(4)
        x = MOTORS[s["h"], s["core"]]
        return along((x[1] / 2 + x[2], 0, s["h"]), (-1, 0, 0), (0, 0, 1))

    def mate(self, s, port, kind, other, moves) -> dict:
        """Put on an in-line gearbox it needs a flange; one that stays where it is keeps its feet too."""
        return {"mount": "flange" if moves else "both"} if kind == "gearbox_line" and port.gives and other["motor"] and s["mount"] == "foot" else {}

    def ports(self, s):
        m, x = self.frame(s), MOTORS[s["h"], s["core"]]
        return [Port("shaft", "shaft", tuple(m[:3, 3]), tuple(-m[:3, 2]), x[3], tuple(m[:3, 0]), True, x[4])]

    def joints(self, s):
        p = self.ports(s)[0]
        return [Joint("shaft", "Shaft", p.at, p.along)]

    def arrows(self, s):
        x, m = MOTORS[s["h"], s["core"]], self.frame(s)
        top = x[8] - s["h"]
        at = m @ (top, 0, 0.35 * (x[9] - x[4]), 1)
        return [Arrow("h", tuple(at[:3]), tuple(m[:3, 0]), s["h"], s["h"] / (top + (s["h"] if s["mount"] != "flange" else 0)), "Frame")]

    def parts(self, s):
        h = s["h"]
        a, b, c, d, e, k, ab, ac, hd, ln, aa, bb, ha, ff, _kw = MOTORS[h, s["core"]]
        L = ln - e
        r = min(ac / 2, 0.97 * h)                                        # outside the fins; clear of the floor
        r0, zf, zr = 0.87 * r, 0.11 * L, 0.79 * L                        # the barrel, where the fins start and end
        cast = []
        n = 4 * round(min(64, 2 * math.pi * r / max(9.0, 0.09 * r)) / 4)
        w0, w1, p = 0.22 * 360 / n, 0.13 * 360 / n, lambda q, x: (q * math.cos(math.radians(x)), q * math.sin(math.radians(x)))
        cor = [p(r0, -w0), p(r, -w1), p(r, w1), p(r0, w0), p(r0, 360 / n - w0)]
        cast.append(Plate([line(q, u) for q, u in zip(cor, cor[1:])], zf, zr, turns=n))
        flanged = s["mount"] != "foot"
        z0 = 0.4 * (0.05 * FLANGES[ff][1] + 5) if flanged else 0.02 * L
        front = [(0, z0), (0.94 * r, z0), (0.94 * r, zf + 3), (0, zf + 3)] if flanged else [
            (0, z0), (0.30 * r, z0, 0.02 * r), (0.36 * r, z0 + 0.02 * L, 0.03 * r), (0.78 * r, z0 + 0.035 * L, 0.05 * r), (0.95 * r, 0.8 * zf, 0.05 * r),
            (0.95 * r, zf + 3), (0, zf + 3)]
        cast.append(Turn(poly(*front)))
        cast.append(Turn(poly((0, zr - 3), (0.95 * r, zr - 3), (0.95 * r, zr + 0.03 * L), (0.5 * r, zr + 0.05 * L), (0, zr + 0.05 * L))))
        if flanged:
            N, P, holes, hole, t = FLANGES[ff]
            cast.append(Plate(circle(P / 2), 0, 0.05 * P + 5, holes=[(ff / 2 * math.cos(q), ff / 2 * math.sin(q), hole / 2) for q in
                                                                     (np.arange(holes) + 0.5) * 2 * math.pi / holes]))
            cast.append(Plate(circle(N / 2), -t, 1))
        if s["mount"] != "flange":
            cast += feet(h, a, b, c, ab, aa, bb, ha, k, r0)
        screws = [heads(4, 0.62 * r if flanged else 0.84 * r, z0 + 0.03 * L, max(4, 0.045 * r), 45)] if not flanged else []
        rc, t, z1, z2 = 0.985 * r, max(1.5, 0.014 * r), zr + 0.012 * L, L                      # the fan's cowl
        cowl = [Turn(poly((rc, z1), (rc, z2, 0.10 * r), (0.72 * rc, z2), (0.72 * rc, z2 - t), (rc - t, z2 - t, 0.08 * r), (rc - t, z1))),
                Plate(circle(0.74 * rc), z2 - 0.85 * t, z2 - 0.15 * t, inner=[sector(q * rc, (q + 0.085) * rc, 360 / g * i + 6, 360 / g * (i + 1) - 6)
                                                                             for q, g in ((0.18, 3), (0.31, 4), (0.44, 6), (0.57, 6)) for i in range(g)])]
        zf0, zf1 = zr + 0.30 * (L - zr), zr + 0.78 * (L - zr)
        fan = [Turn(poly((0, zf0), (0.80 * r, zf0), (0.80 * r, zf0 + 0.02 * r), (0.26 * r, zf0 + 0.05 * r), (0.26 * r, zf1), (0, zf1))),
               Copies([Plate(poly((0.2 * r, zf0 + 0.01 * r), (0.78 * r, zf0 + 0.01 * r), (0.78 * r, zf1 - 0.05 * r), (0.2 * r, zf1)), -0.012 * r, 0.012 * r,
                             m=R("x", 90))], [R("z", 360 / 7 * i) for i in range(7)])]
        yt, zb, wb = hd - h, zf + 0.36 * (zr - zf), 0.40 * r               # the terminal box, on top
        lid = 0.2 * (yt - r0)
        rect = lambda q: poly((-q, zb - 1.15 * q, 0.12 * q), (q, zb - 1.15 * q, 0.12 * q), (q, zb + 1.15 * q, 0.12 * q), (-q, zb + 1.15 * q, 0.12 * q))
        box = [Plate(rect(wb), 0.8 * r0, yt - 0.8 * lid, m=UP), Plate(rect(1.05 * wb), yt - lid, yt, m=UP)]
        screws.append(Copies([Plate(hexagon(0.13 * wb), 0, 0.05 * wb)], [T(yt, i * 0.86 * wb, zb + j * 1.0 * wb) @ R("y", 90) for i in (-1, 1) for j in (-1, 1)]))
        g, up = min(0.24 * wb, 0.32 * (yt - r0)), 0.5 * (yt - lid + r0)
        gland = Copies([Plate(hexagon(2 * g), 0, 0.7 * g), Turn(poly((0, 0.6 * g), (0.85 * g, 0.6 * g), (0.85 * g, 1.5 * g, 0.2 * g), (0.6 * g, 1.9 * g), (0, 1.9 * g)))],
                       [T(up, wb - 0.02 * wb, zb) @ R("x", -90)])
        if h >= 100:
            cast += eye(0.96 * r, 0, zr - 0.07 * L, 0.36 * r)
        tag = Plate(poly((-0.17 * r, zb - 0.28 * r), (0.17 * r, zb - 0.28 * r), (0.17 * r, zb + 0.28 * r), (-0.17 * r, zb + 0.28 * r)),
                    0.9 * r, 1.012 * r, m=np.array(((1.0, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
        shaft = [*shaft_end(d, e, 0, R("y", 180) @ R("z", 180)), Turn(poly((0, -0.5), (0.58 * d, -0.5), (0.58 * d, z0 + 2), (0, z0 + 2))),
                 Turn(poly((0, zr), (0.4 * d, zr), (0.4 * d, zf1 - 1), (0, zf1 - 1)))]
        m = self.frame(s)
        at = lambda pieces: [Copies(pieces, [m])]
        return {"": {"Housing": ("motor", at(cast)), "Fan cowl": ("motor", at(cowl)), "Terminal box": ("motor", at(box)), "Cable gland": ("fan", at([gland])),
                     "Nameplate": ("plate", at([tag])), "Screws": ("bolts", at(screws))},
                "Shaft": {"Shaft": ("shaft", at(shaft)), "Fan": ("fan", at(fan))}}


# ---- a worm gearbox ---------------------------------------------------------------------------------------------------

# centre distance: B1, B2, C1, C2, H1, H, L1, L2, L3, L4, h, d1, l1, d2, l2
WORM = {63: (145, 125, 95, 100, 65, 228, 120, 120, 62, 130, 16, 19, 28, 32, 58), 80: (170, 160, 120, 130, 80, 280, 142, 140, 80, 150, 20, 24, 36, 38, 58),
        100: (215, 190, 170, 155, 100, 340, 178, 170, 95, 190, 28, 28, 42, 48, 82), 125: (260, 220, 200, 180, 112, 412, 215, 195, 110, 205, 32, 32, 58, 55, 82),
        140: (280, 240, 220, 195, 125, 455, 225, 215, 120, 238, 35, 38, 58, 60, 105), 160: (330, 270, 275, 230, 140, 500, 280, 243, 140, 258, 38, 42, 82, 65, 105),
        180: (360, 305, 280, 255, 160, 570, 295, 265, 150, 270, 40, 42, 82, 75, 105), 200: (420, 340, 335, 285, 180, 620, 320, 295, 170, 320, 45, 48, 82, 80, 130),
        225: (460, 360, 370, 300, 200, 700, 350, 320, 180, 325, 50, 48, 82, 90, 130), 250: (515, 390, 425, 325, 200, 740, 380, 350, 195, 375, 55, 55, 82, 100, 165),
        280: (560, 430, 450, 360, 225, 840, 425, 390, 215, 395, 60, 60, 105, 110, 165), 315: (620, 470, 500, 395, 250, 940, 460, 430, 235, 415, 65, 65, 105, 120, 165),
        355: (700, 520, 560, 440, 280, 1050, 498, 490, 260, 475, 70, 70, 105, 130, 200), 400: (780, 570, 630, 490, 300, 1160, 545, 525, 295, 510, 75, 75, 105, 150, 200)}
WORM_RATIOS = (5, 6.3, 8, 10, 12.5, 16, 20, 25, 31.5, 40, 50, 63)
RATIO = re.compile(r"(\d+(?:[.,]\d+)?)\s*:\s*1(?!\d|[.,]\d)|(?<![\d.,])1\s*:\s*(\d+(?:[.,]\d+)?)|\bi\s*=?\s*(\d+(?:[.,]\d+)?)|(?:ratio|overbrenging|übersetzung)\D{0,3}(\d+(?:[.,]\d+)?)")


def ratio_in(text):
    """(the ratio typed: "20:1", "1:20", "i=20", "ratio 20", or None, the text without it)"""
    m = RATIO.search(text)
    if not m:
        return None, text
    return float(next(g for g in m.groups() if g).replace(",", ".")), text[:m.start()] + " " + text[m.end():]


class Gearbox(Kind):
    """What the two gearboxes share: the size and the ratio typed, one shaft that turns the other."""
    looks = {"box": Look("Gearboxes", "paint_satin", "RAL 7031", 0.05), "shaft": Look("Shafts", "steel_turned", "", 0.03),
             "oil": Look("Oil glasses", "brass")}
    set = "Drives"

    def called(self, key, v, s):
        return f"Size {num(v)}" if key == "a" else f"Ratio {num(v)} : 1" if key == "i" else super().called(key, v, s)

    def read(self, text, s):
        low = str(text)[:200].lower()
        i, low = ratio_in(low)
        typed = {} if i is None else {"i": i}
        low, more = self._more(low, typed)
        ns = numbers(low)
        if ns:
            typed = {"a": ns[0].mm, **typed}                             # the size first: what else there is depends on it
        if not typed:
            return Typed(s, more or self.hint())
        t = self.with_(s, **typed)
        return Typed(t.s, say(more, t.note, unused(ns, 1)))

    def _more(self, low, typed):
        return low, ""

    def fix(self, s):
        """A size in between is not cast: also "anyway" it is one that exists."""
        o = dict(s, a=nearest(s["a"], self.field("a").table))
        return Typed(o)

    def with_(self, s, **typed):
        t = super().with_(s, **typed)
        return t if t.anyway and t.anyway != t.s else Typed(t.s, t.note)

    def joints(self, s):
        a, b = self.ports(s)
        return [Joint("input", "Input shaft", a.at, a.along), Joint("output", "Output shaft", b.at, b.along, follows="input", ratio=self.turns(s))]

    def notes(self, s):
        a, b = self.ports(s)
        return say(super().notes(s), f"1450 turns a minute in, {num(round(1450 / s['i'], 1))} out · shafts Ø {num(a.dia)} and Ø {num(b.dia)}")


class WormGearbox(Gearbox):
    """On the floor, the wheel's middle above the origin; the worm's shaft comes out towards +x, below; the slow shaft
    towards +y."""
    id, label = "gearbox_worm", "Worm gearbox"
    words = ("gearbox", "worm", "reducer", "gear reducer", "tandwielkast", "wormkast", "Getriebe", "Schneckengetriebe", "reductor")
    start = {"a": 100, "i": 20}
    fields = (Field("a", "Size", 63, 400, "", table=tuple(WORM), whole=True, tip="Distance between the worm and the wheel's shaft"),
              Field("i", "Ratio", 5, 63, "", table=WORM_RATIOS, tip="How often the fast shaft turns for one turn of the slow one"))
    tries = ("125, 31.5:1", "80, 1:10", "200")

    def text(self, s):
        return f"{s['a']}, {num(s['i'])}:1"

    @staticmethod
    def turns(s):
        return 1.0 / s["i"]

    def ports(self, s):
        x = WORM[s["a"]]
        return [Port("input", "input", (x[6] - x[12], 0, x[4]), (1, 0, 0), x[11], (0, 0, 1), True, x[12]),
                Port("output", "output", (0, x[9] - x[14], x[4] + s["a"]), (0, 1, 0), x[13], (0, 0, 1), True, x[14])]

    def arrows(self, s):
        h = WORM[s["a"]][5]
        return [Arrow("a", (0, 0, h), (0, 0, 1), s["a"], s["a"] / h, "Size")]

    def parts(self, s):
        a = s["a"]
        b1, b2, c1, c2, h1, h, l1, l2, l3, l4, t, d1, e1, d2, e2 = WORM[a]
        zc, dh = h1 + a, between({63: (11,), 100: (15,), 160: (19,), 250: (24,), 400: (33,)}, a)[0]
        r = 0.86 * (h - zc)                                              # the wheel's house
        face = min(l3, l4 - e2)                                          # where its covers end
        yw = min(0.74 * face, c2 / 2 - 1.05 * dh)
        xl, rw = 0.40 * b1, 0.74 * h1
        rc = min(0.80 * r, 0.62 * a + d2 * 0.4)                          # the covers on the wheel's shaft
        cast = [Plate(poly((-b1 / 2, -b2 / 2, dh), (b1 / 2, -b2 / 2, dh), (b1 / 2, b2 / 2, dh), (-b1 / 2, b2 / 2, dh)), 0, t,
                      holes=[(x * c1 / 2, y * c2 / 2, dh / 2) for x in (-1, 1) for y in (-1, 1)]),
                Plate([arc((0, zc), r, 0, 180), line((-r, zc), (-xl, h1 + 0.4 * rw)), line((-xl, h1 + 0.4 * rw), (-xl, 0.5 * t)),
                       line((-xl, 0.5 * t), (xl, 0.5 * t)), line((xl, 0.5 * t), (xl, h1 + 0.4 * rw)), line((xl, h1 + 0.4 * rw), (r, zc))], -yw, yw, m=SIDE)]
        xb = l1 - e1                                                     # the worm's bearings: a tube along x, a cover at each end
        tube = along((0, 0, h1), (1, 0, 0), (0, 0, 1))
        cast.append(Turn(poly((0, -l2 + 0.10 * h1), (rw, -l2 + 0.10 * h1), (rw, xb - 0.14 * h1), (0, xb - 0.14 * h1)), m=tube))
        n = 8 if a > 150 else 6
        for z0, z1, rr in ((-l2, -l2 + 0.13 * h1, 0.88 * h1), (xb - 0.17 * h1, xb - 0.04 * h1, 0.88 * h1)):
            cast.append(Turn(poly((0, z0), (rr, z0, 0.02 * h1), (rr, z1, 0.02 * h1), (0, z1)), m=tube))
        cast.append(Turn(poly((0, xb - 0.06 * h1), (0.8 * d1 + 0.12 * h1, xb - 0.06 * h1), (0.8 * d1 + 0.10 * h1, xb - 1), (0, xb - 1)), m=tube))
        side = along((0, 0, zc), (0, 1, 0), (0, 0, 1))
        k = 0.06 * a
        cast.append(Turn(poly((0, -l3), (0.5 * rc, -l3, 0.1 * k), (0.62 * rc, -yw - 1.2 * k, k), (rc, -yw - k, 0.1 * k), (rc, yw + k, 0.1 * k),
                              (0.62 * rc, yw + 1.2 * k, k), (max(0.5 * rc, 0.78 * d2), l4 - e2 - 1, 0.1 * k), (0, l4 - e2 - 1)), m=side))
        for j in (-1, 1):                                                # ribs from the feet to the wheel's house
            cast.append(Plate(poly((0.93 * xl * j, 0.6 * t), (0.46 * b1 * j, 0.6 * t), (0.90 * r * j if r > xl else 1.02 * xl * j, zc - 0.25 * r))[::1]
                              if j > 0 else poly((-0.90 * r if r > xl else -1.02 * xl, zc - 0.25 * r), (-0.46 * b1, 0.6 * t), (-0.93 * xl, 0.6 * t)),
                              -0.05 * a, 0.05 * a, m=SIDE))
        cast.append(Plate(poly((-1.05 * r, -yw - 0.5 * k), (1.05 * r, -yw - 0.5 * k), (1.05 * r, yw + 0.5 * k), (-1.05 * r, yw + 0.5 * k)),
                          zc - 0.05 * a, zc + 0.05 * a, sides=24))       # the seam between the two halves
        bolt = max(4, 0.055 * a)
        screws = [heads(n, 0.84 * rc, yw + 0.98 * k, bolt, 30, side), heads(n, 0.84 * rc, yw + 0.98 * k, bolt, 30, along((0, 0, zc), (0, -1, 0), (0, 0, 1))),
                  heads(6, 0.72 * h1, xb - 0.05 * h1, 0.9 * bolt, 0, tube), heads(6, 0.72 * h1, l2 - 0.01 * h1, 0.9 * bolt, 0, along((0, 0, h1), (-1, 0, 0), (0, 0, 1))),
                  Copies([Plate(hexagon(1.55 * bolt), 0, 0.65 * bolt)], [T(x * 0.95 * r, y * 0.72 * yw, zc + 0.05 * a) for x in (-1, 1) for y in (-1, 1)])]
        cap = 0.055 * a
        cast.append(Turn(poly((0, zc + r - 0.03 * a), (cap, zc + r - 0.03 * a), (cap, h - 0.8 * cap), (1.4 * cap, h - 0.8 * cap), (1.4 * cap, h, 0.3 * cap), (0, h))))
        glass = [Turn(poly((0, 0), (0.07 * a, 0), (0.07 * a, 0.035 * a), (0, 0.035 * a)), m=along((0.52 * xl, yw - 1, h1 + 0.3 * a), (0, 1, 0)))]
        out = along((0, l4 - e2, zc), (0, 1, 0), (0, 0, 1))
        return {"": {"Housing": ("box", cast), "Screws": ("bolts", screws), "Oil glass": ("oil", glass)},
                "Input shaft": {"Shaft": ("shaft", shaft_end(d1, e1, 0.5 * h1, along((xb, 0, h1), (1, 0, 0), (0, 0, 1))))},
                "Output shaft": {"Shaft": ("shaft", shaft_end(d2, e2, 0.5 * yw, out))}}


# ---- an in-line gearbox -----------------------------------------------------------------------------------------------

# shaft height: A, B, C, D, E, K, AA, AB, BB, HA, HD, LJ
INLINE = {71: (180, 150, 36.5, 28, 60, 15, 45, 225, 192, 22, 235, 240), 80: (205, 170, 39.5, 32, 80, 19, 52, 255, 218, 28, 305, 275),
          100: (270, 205, 44.5, 42, 110, 24, 60, 330, 255, 35, 355, 345), 112: (300, 215, 44.5, 48, 110, 24, 60, 360, 265, 40, 420, 355),
          132: (215, 150, 37, 32, 80, 15, 40, 260, 192, 25, 265, 295), 160: (260, 160, 43.5, 42, 110, 19, 55, 320, 208, 30, 310, 355),
          180: (300, 190, 31, 48, 110, 24, 65, 370, 248, 35, 350, 370), 200: (330, 220, 31, 55, 110, 24, 70, 400, 278, 40, 380, 400),
          225: (360, 240, 31, 70, 140, 24, 70, 430, 298, 45, 430, 450), 250: (420, 260, 31, 75, 140, 24, 75, 490, 318, 50, 470, 465),
          280: (450, 280, 32, 85, 170, 24, 80, 520, 340, 55, 525, 520)}


def motors_for(a) -> tuple:
    """The motor frames whose flange stays above the floor behind an in-line gearbox of this height."""
    return tuple(f for f in FRAMES if FLANGES[motor_flange(f)][1] / 2 <= a)


class InlineGearbox(Gearbox):
    """On the floor, the middle of its four foot holes at the origin; the slow shaft towards +x, behind it a flange for a
    motor – or a shaft of its own, on the same line."""
    id, label = "gearbox_line", "In-line gearbox"
    words = ("gearbox", "helical", "inline", "gear reducer", "geared motor", "tandwielkast", "Getriebe", "Stirnradgetriebe", "reductor")
    start = {"a": 100, "i": 10, "motor": 90}
    fields = (Field("a", "Size", 71, 280, "", table=tuple(INLINE), whole=True, tip="The height of the shaft above the feet"),
              Field("i", "Ratio", 1.5, 100, "", step=0.5, tip="How often the fast shaft turns for one turn of the slow one"),
              Field("motor", "Motor flange", 0, 315, "", whole=True, tip="The frame of the motor that goes on it; 0 = a shaft of its own"))
    tries = ("132, 25:1, motor 100", "100, 10:1, shaft", "225, 1:40")

    def table(self, key, s):
        return (0, *motors_for(nearest(s["a"], INLINE))) if key == "motor" else tuple(INLINE) if key == "a" else ()

    def called(self, key, v, s):
        return ("a shaft of its own" if not v else f"Motor {num(v)}") if key == "motor" else super().called(key, v, s)

    def fix(self, s):
        o = super().fix(s).s
        note, there = "", self.table("motor", o)
        if o["motor"] not in there:
            m = nearest(o["motor"], there[1:])
            if o["motor"] > there[-1]:
                note = f"Motor {num(m)} is the biggest whose flange stays above the floor behind size {o['a']}"
            o["motor"] = m
        return Typed(o, note)

    def _more(self, low, typed):
        m = re.search(r"mot[oe]r\D{0,8}(\d{2,3})", low)
        if m:
            typed["motor"] = float(m[1])
            return low[:m.start()] + " " + low[m.end():], ""
        if re.search(r"\bshaft|\bas\b|welle", low):
            typed["motor"] = 0
        return low, ""

    def text(self, s):
        return f"{s['a']}, {num(s['i'])}:1, {'motor ' + str(s['motor']) if s['motor'] else 'shaft'}"

    @staticmethod
    def turns(s):
        """The two shafts point opposite ways out of the box; they turn the same way in space."""
        return -1.0 / s["i"] if not s["motor"] else 1.0 / s["i"]

    @staticmethod
    def second(s) -> tuple:
        """The fast shaft when it is its own: a preferred size of about 0.6 x the slow one."""
        d = nearest(0.6 * INLINE[s["a"]][3], tuple(ENDS))
        return d, ENDS[d]

    def mate(self, s, port, kind, other, moves) -> dict:
        """Its flange is the motor's that goes on it; a new one comes in a size that takes that motor."""
        if kind != "motor" or port.name != "input" or s["motor"] == other["h"]:
            return {}
        a = next((a for a in INLINE if a >= s["a"] and other["h"] in motors_for(a)), s["a"]) if moves else s["a"]
        return {"a": a, "motor": other["h"]}

    def frame(self, s):
        x = INLINE[s["a"]]
        return along((x[1] / 2 + x[2], 0, s["a"]), (-1, 0, 0), (0, 0, 1))

    def ports(self, s):
        x, m = INLINE[s["a"]], self.frame(s)
        back = tuple((m @ (0, 0, x[11], 1))[:3])
        if s["motor"]:
            d, e = motor_shaft(s["motor"])
            one = Port("input", "input", back, (1, 0, 0), d, (0, 0, 1), False, e + 8)
        else:
            d, e = self.second(s)
            one = Port("input", "input", back, (-1, 0, 0), d, (0, 0, 1), True, e)
        return [one, Port("output", "output", tuple(m[:3, 3]), (1, 0, 0), x[3], (0, 0, 1), True, x[4])]

    def arrows(self, s):
        x, m = INLINE[s["a"]], self.frame(s)
        at = m @ (x[10] - s["a"], 0, 0.45 * x[11], 1)
        return [Arrow("a", tuple(at[:3]), (0, 0, 1), s["a"], s["a"] / x[10], "Size")]

    def parts(self, s):
        h = s["a"]
        a, b, c, d, e, k, aa, ab, bb, ha, hd, lj = INLINE[h]
        w, up, low = min(0.45 * a, 0.92 * h), 0.80 * (hd - h), -0.88 * h   # half the house's width, its top, its bottom
        if s["motor"]:
            dm, em = motor_shaft(s["motor"])
            N, P, holes, hole, t = FLANGES[motor_flange(s["motor"])]
            zr = lj - em - 12                                            # the end of the house; behind it the motor's lantern
        else:
            dm, em = self.second(s)
            zr = 0.93 * lj
        z0 = 0.05 * lj
        house = lambda g, y0, y1: Plate(poly((low * g, -w * g, 0.35 * w), (up * g, -w * g, 0.7 * w), (up * g, w * g, 0.7 * w), (low * g, w * g, 0.35 * w)), y0, y1)
        zs = z0 + 0.62 * (zr - z0)
        cast = [house(1, z0, zr), house(1.07, zs - 0.03 * lj, zs + 0.03 * lj), *feet(h, a, b, c, ab, aa, bb, ha, k, w)]
        rc = 0.80 * min(w, up)
        cast.append(Turn(poly((0, 1), (0.80 * d, 1, 1), (0.95 * d, 0.02 * lj, 1), (rc, 0.03 * lj, 0.02 * rc), (rc, z0 + 2), (0, z0 + 2))))
        cast += eye(up, 0, z0 + 0.25 * (zr - z0), hd - h - up)
        bolt = max(5, 0.06 * h)
        screws = [heads(6, 0.84 * rc, -0.03 * lj, bolt, 30, R("x", 180))]
        corner = (0.97 * up - bolt, w - 0.35 * bolt)
        screws.append(Copies([Plate(hexagon(1.3 * bolt), 0, 0.5 * bolt)], [T(x, y, zs + 0.03 * lj) for x in (0.2 * up, low * 0.55) for y in (-corner[1], corner[1])]))
        if s["motor"]:
            ri, tf = N / 2 + 0.3, 0.035 * P + 5
            z1 = zr - 0.02 * lj
            lan = min(0.92 * w, 0.42 * P, 0.94 * h)
            cast.append(Turn(poly((0, z1), (lan, z1), (max(lan, 0.80 * ri) if lan > 0.80 * ri else lan, lj - tf - 0.10 * P, 0.05 * P), (P / 2, lj - tf, 0.01 * P), (P / 2, lj),
                                  (ri, lj), (ri, lj - t - 2), (0.62 * dm + 4, lj - t - 2), (0.62 * dm + 4, zr + 2), (0, zr + 2))))
            m = motor_flange(s["motor"])
            screws.append(heads(holes, m / 2, tf - 0.5 - lj, 0.8 * hole, 180 / holes, R("x", 180)))
            fast = [Plate(circle(0.62 * dm + 2), zr + 4, lj - t - 4, inner=[keyed_bore(dm + 0.1)]), Turn(poly((0, zr - 10), (0.4 * dm, zr - 10), (0.4 * dm, zr + 5), (0, zr + 5)))]
        else:
            cast.append(Turn(poly((0, zr - 2), (0.72 * rc, zr - 2), (0.72 * rc, 0.965 * lj, 0.02 * rc), (0.8 * dm + 4, 0.975 * lj, 2), (0.75 * dm + 2, lj - 1), (0, lj - 1))))
            screws.append(heads(6, 0.60 * rc, 0.96 * lj, 0.8 * bolt, 0))
            fast = shaft_end(dm, em, 0.05 * lj + 8, T(0, 0, lj))
        glass = [Turn(poly((0, 0), (0.05 * h + 4, 0), (0.05 * h + 4, 0.03 * h + 3), (0, 0.03 * h + 3)), m=along((-0.30 * h, w - 1, z0 + 0.3 * (zr - z0)), (0, 1, 0)))]
        f = self.frame(s)
        at = lambda pieces: [Copies(pieces, [f])]
        return {"": {"Housing": ("box", at(cast)), "Screws": ("bolts", at(screws)), "Oil glass": ("oil", at(glass))},
                "Input shaft": {"Shaft": ("shaft", at(fast))},
                "Output shaft": {"Shaft": ("shaft", at(shaft_end(d, e, z0, R("x", 180))))}}


# ---- a coupling -------------------------------------------------------------------------------------------------------

# size: outside, a hub's length, length over all, smallest and biggest bore
JAW = {1: (50, 35, 86, 12, 25), 2: (60, 38, 95, 16, 30), 3: (70, 40, 103, 20, 32), 4: (85, 45, 114, 22, 40), 5: (105, 50, 127, 25, 45), 6: (125, 55, 143, 30, 48),
       7: (145, 60, 159, 35, 55), 8: (170, 70, 181, 45, 65), 9: (200, 80, 208, 50, 80), 10: (230, 90, 230, 60, 100), 11: (260, 100, 260, 70, 120),
       12: (300, 115, 297, 80, 130), 13: (360, 125, 323, 90, 150), 14: (400, 135, 333, 100, 160)}


class Coupling(Kind):
    """Its middle at the origin, along z: bore 1 is open towards -z, bore 2 towards +z."""
    id, label, set = "coupling", "Jaw coupling", "Drives"
    words = ("coupling", "shaft coupling", "spider", "flexible coupling", "koppeling", "askoppeling", "Kupplung", "Klauenkupplung")
    start = {"size": 5, "bore1": 28, "bore2": 28}
    fields = (Field("size", "Size", 1, 14, "", table=tuple(JAW), whole=True), Field("bore1", "Bore", 6, 160, step=1), Field("bore2", "Second bore", 6, 160, step=1))
    looks = {"hub": Look("Couplings", "cast_iron", "", 0.05), "spider": Look("Coupling spiders", "plastic_matte", "RAL 3000")}
    places = ("round", "face")
    tries = ("28 x 38", "LM7 42 x 48", "LM3")

    def called(self, key, v, s):
        return f"LM{num(v)}" if key == "size" else super().called(key, v, s)

    def fix(self, s):
        o, notes = dict(s), []
        o["size"] = int(nearest(s["size"], JAW))
        for k in ("bore1", "bore2"):
            _d, _l, _o, lo, hi = JAW[o["size"]]
            v = min(max(o[k], 0.4 * lo), hi)
            if v != o[k]:
                o[k] = v
                notes.append(f"{self.field(k).label}: held at {num(v)} mm, the {'most' if v == hi else 'least'} in LM{o['size']}")
        return Typed(o, say(*notes))

    @staticmethod
    def size_for(*bores):
        """The smallest that takes these shafts."""
        return next((k for k, x in JAW.items() if max(bores) <= x[4]), 14)

    def read(self, text, s):
        low = str(text)[:200].lower()
        m = re.search(r"\blm\s*(\d+)", low)
        ns = numbers(low[:m.start()] + " " + low[m.end():] if m else low)
        if not m and not ns:
            return Typed(s, self.hint())
        typed = {}
        if ns:
            typed["bore1"], typed["bore2"] = ns[0].mm, ns[min(1, len(ns) - 1)].mm
        if m:
            typed["size"] = float(m[1])
            if not ns:                                                   # only a size: bores that go with it
                x = JAW[nearest(min(typed["size"], 99), JAW)]
                typed["bore1"], typed["bore2"] = (min(max(s[k], x[3]), x[4]) for k in ("bore1", "bore2"))
        else:
            typed["size"] = self.size_for(typed["bore1"], typed["bore2"])
        t = self.with_(s, **typed)
        return Typed(t.s, say(t.note, unused(ns, 2)))

    def text(self, s):
        return f"LM{s['size']} {num(s['bore1'])} x {num(s['bore2'])}"

    def hint(self):
        return "Type the two shafts: 28 x 38"

    def fit(self, s, dia):
        if not dia > 0:
            return Typed(s)
        return self.with_(s, bore1=dia, size=self.size_for(dia, s["bore2"]))

    def bored(self, s, i, dia):
        """Bore ``i`` for a shaft of this diameter: a bigger coupling when this one has no room for it."""
        o = dict(s, **{f"bore{i + 1}": dia})
        size = s["size"] if max(o["bore1"], o["bore2"]) <= JAW[s["size"]][4] else self.size_for(o["bore1"], o["bore2"])
        t = self.settle(dict(o, size=size))
        return Typed(t.s, say(f"LM{size}: smaller has no room for a shaft of {num(dia)} mm" if size != s["size"] else "", t.note))

    def arrows(self, s):
        return [Arrow("size", (JAW[s["size"]][0] / 2, 0, 0), (1, 0, 0), s["size"], 0.12, "Size")]

    def joints(self, s):
        return [Joint("turn", "Coupling", (0, 0, 0), (0, 0, 1))]

    def ports(self, s):
        _d, ln, over, _lo, _hi = JAW[s["size"]]
        return [Port("bore 1", "turn", (0, 0, -over / 2), (0, 0, 1), s["bore1"], (1, 0, 0), False, over / 2 - 1),
                Port("bore 2", "turn", (0, 0, over / 2), (0, 0, -1), s["bore2"], (1, 0, 0), False, over / 2 - 1)]

    def parts(self, s):
        D, ln, over, _lo, hi = JAW[s["size"]]
        r, gap = D / 2, over / 2 - ln                                    # half the room between the hubs
        n = 3 if D < 150 else 4
        half, slack = 90 / n, 0.03 * 360 / n                             # a jaw and a pad share 180 / n degrees; two sets of jaws
        wide = 0.62 * 2 * half
        inside = 0.52 * r
        out = {}
        for i, (key_, bore) in enumerate((("Hub 1", s["bore1"]), ("Hub 2", s["bore2"]))):
            back = ln * 0.55
            hub = min(max(0.78 * r, bore / 2 + 0.10 * hi + 3), 0.96 * r)
            c = 0.03 * D
            hole = keyed_bore(bore)
            wall = [Plate(circle(hub), gap + 0.2 * ln, gap + ln, inner=[hole]), Plate(circle(r), gap, gap + ln - back, inner=[hole])]
            jaws = Copies([Plate(sector(inside, 0.985 * r, -wide / 2, wide / 2), -0.75 * gap, gap + 0.1 * ln)],
                          [R("z", 360 / n * j + (0 if i else 180 / n)) for j in range(n)])
            m = np.eye(4) if i else R("x", 180)
            screw = Turn(poly((0, 0), (0.045 * D, 0), (0.045 * D, 0.02 * D), (0, 0.02 * D)), m=T(-hub + 0.005 * D, 0, gap + 0.8 * ln) @ R("y", -90))
            out[key_] = ("hub", [Copies([*wall, jaws, screw], [m])])
        pads = []
        for j in range(2 * n):                                           # between two jaws, a pad on each side of every one
            a0, a1 = 180 / n * j + wide / 2 + slack * 0.1, 180 / n * (j + 1) - wide / 2 - slack * 0.1
            pads.append(Plate(sector(inside * 0.9, 0.93 * r, a0, a1), -0.7 * gap, 0.7 * gap))
        out["Spider"] = ("spider", [Plate(circle(0.98 * inside), -0.6 * gap, 0.6 * gap, inner=[circle(0.55 * inside)]), *pads])
        return {"Coupling": out}


# ---- a shaft ----------------------------------------------------------------------------------------------------------

class Shaft(Kind):
    """From the origin along z; its keys on +x."""
    id, label, set = "shaft", "Shaft with keys", "Drives"
    words = ("shaft", "axle", "key", "keyway", "spindle", "as", "spie", "Welle", "Passfeder", "Achse")
    start = {"d": 50, "length": 600, "keys": "both"}
    fields = (Field("d", "Diameter", 6, 500, step=1), Field("length", "Length", 20, 12000, step=5),
              Field("keys", "Keys", unit="", choices=(("both", "Both ends"), ("one", "One end"), ("none", "None"))))
    looks = {"shaft": Look("Shafts", "steel_turned", "", 0.03), "key": Look("Shafts", "steel_ground")}
    places = ("line", "round", "face")
    tries = ("50 x 600", "80 x 1500 one key", "30 x 400 no keys")

    def fix(self, s):
        """Never so short that its keys have no room: a pulled one keeps them."""
        least = round(max(0.5 * s["d"], (1.4 * key_size(s["d"])[0] + 1.1) / 0.36 if s["keys"] != "none" else 0), 1)
        return Typed(dict(s, length=least), f"Length: held at {num(least)} mm, the least for this diameter") if s["length"] < least else Typed(s)

    def read(self, text, s):
        low = str(text)[:200].lower()
        keys = "none" if re.search(r"(no|without|zonder|geen|ohne)\s+(key|spie|pass)", low) else "one" if re.search(r"(\bone|(?<![\d.,])1)\s+(key|end)", low) else \
            "both" if re.search(r"(\btwo|(?<![\d.,])2|\bboth)\b.*(key|end)|\bkeys\b", low) else s["keys"]
        ns = numbers(re.sub(r"(?<![\d.,])[12]\s+(key|end)\w*", " ", low))
        if not ns:
            return Typed(self.settle(dict(s, keys=keys)).s, "" if keys != s["keys"] else self.hint())
        t = self.with_(dict(s, keys=keys), d=ns[0].mm, **({"length": ns[1].mm} if len(ns) > 1 else {}))
        return Typed(t.s, say(t.note, unused(ns, 2)))

    def text(self, s):
        return f"{num(s['d'])} x {num(s['length'])} {dict(both='keys', one='one key', none='no keys')[s['keys']]}"

    def notes(self, s):
        b, h, _t1, _t2 = key_size(s["d"])
        return f"Key {num(round(b, 1))} x {num(round(h, 1))}, {num(round(self.ends(s)[2]))} long" if s["keys"] != "none" and self.ends(s)[2] else ""

    @staticmethod
    def ends(s):
        """(how long an end is, where its key starts from the tip, the key's length; 0 = no room for one)."""
        d, ln = s["d"], s["length"]
        e = min(float(np.interp(d, (6, *ENDS, 500), (14, *ENDS.values(), 700))), 0.45 * ln)
        b = key_size(d)[0]
        gap = 0.1 * e + 1
        return (e, gap, 0.8 * e - 1) if 0.8 * e - 1 > 1.4 * b else (e, gap, 0.0)

    def fit(self, s, dia):
        return self.with_(s, d=dia)

    def arrows(self, s):
        return [Arrow("length", (0, 0, s["length"]), (0, 0, 1), s["length"], label="Length"),
                Arrow("d", (s["d"] / 2, 0, s["length"] / 2), (1, 0, 0), s["d"], 2.0, "Diameter")]

    def joints(self, s):
        return [Joint("turn", "Shaft", (0, 0, 0), (0, 0, 1))]

    def ports(self, s):
        e = self.ends(s)[0]
        return [Port("start", "turn", (0, 0, e), (0, 0, -1), s["d"], (1, 0, 0), True, e),
                Port("end", "turn", (0, 0, s["length"] - e), (0, 0, 1), s["d"], (1, 0, 0), True, e)]

    def parts(self, s):
        d, ln = s["d"], s["length"]
        r, (_e, gap, kl) = d / 2, self.ends(s)
        b, h, t1, _t2 = key_size(d)
        c = min(0.06 * d, 2.5, 0.05 * ln)
        slots = [] if s["keys"] == "none" or not kl else [(gap, gap + kl)] if s["keys"] == "one" else [(gap, gap + kl), (ln - gap - kl, ln - gap)]
        out, z = [], 0.0
        for i, (z0, z1) in enumerate([*slots, (ln, ln)]):                # round up to the slot, then the slot
            p = [(0, z), (r, z)] if i else [(0, 0), (r - c, 0), (r, c)]
            p += [(r, z0), (0, z0)] if z0 < ln else [(r, ln - c), (r - c, ln), (0, ln)]
            out.append(Turn(poly(*p)))
            if z0 < ln:
                a = math.degrees(math.asin(b / d))
                q = lambda x: (r * math.cos(math.radians(x)), r * math.sin(math.radians(x)))
                n = sides_even(r)
                step = 360 / n                                           # the same facets as the round parts beside it
                k0 = math.ceil(a / step + 0.2)
                out.append(Plate([line(q(a), q(k0 * step)), arc((0, 0), r, k0 * step, 360 - k0 * step), line(q(-k0 * step), q(-a)),
                                  line(q(-a), (r - t1, -b / 2)), line((r - t1, -b / 2), (r - t1, b / 2)), line((r - t1, b / 2), q(a))], z0, z1))
            z = z1
        made = {"Shaft": ("shaft", out)}
        if slots:
            made["Keys"] = ("key", [Plate(poly((r - t1 + 0.02, -b / 2 + 0.02), (r - t1 + h, -b / 2 + 0.02), (r - t1 + h, b / 2 - 0.02), (r - t1 + 0.02, b / 2 - 0.02)),
                                          z0 + 0.02, z1 - 0.02) for z0, z1 in slots])
        return {"Shaft": made}


def sides_even(r):
    from .shapes import sides_for
    return sides_for(r)


# ---- a rack and its gear ----------------------------------------------------------------------------------------------

class Rack(Kind):
    """The gear's middle at the origin, its shaft along z; the rack under it, along x."""
    id, label, set = "rack", "Rack and gear", "Drives"
    words = ("rack", "rack and pinion", "gear rack", "linear drive", "tandheugel", "heugel", "Zahnstange")
    start = {"m": 4, "z": 24, "length": 1005.31, "w": 40, "bore": 30}
    fields = (Field("m", "Module", 0.5, 60, "", table=MODULES, tip="A tooth's size: the teeth are 3.14 x module apart"), Field("z", "Teeth", 8, 300, "", whole=True),
              Field("length", "Length", 20, 12000, step=10), Field("w", "Width", 1, 1500, step=1), Field("bore", "Bore", 1, 5000, step=1))
    looks = {"gear": Look("Gears", "steel_machined", "", 0.05)}
    places = ("round", "face")
    tries = ("m4 24 x 1000", "m6 20 x 2000", "m2 x 500")
    LONGEST = 400                                                        # teeth

    def fix(self, s):
        o, notes, p = dict(s), [], math.pi * s["m"]
        f = self.field("length")
        least, most = max(4, 2 * math.ceil(f.lo / p / 2)), min(self.LONGEST, 2 * math.floor(f.hi / p / 2))
        n = min(max(2 * round(o["length"] / p / 2), least), most)        # even: a gap in its middle, for the gear's tooth
        ln = round(n * p, 2)
        if abs(ln - o["length"]) > 1.01 * p:
            notes.append(f"Length: held at {num(ln)} mm, {n} teeth")
        o["length"] = ln
        big = math.floor(100 * GearPair.biggest_bore(o["m"], o["z"], self.mesh(o), 0)) / 100
        if o["bore"] > big:
            o["bore"] = big
            notes.append(f"Bore: held at {num(big)} mm, the most in {o['z']} teeth of module {num(o['m'])}")
        return Typed(o, say(*notes))

    @staticmethod
    def mesh(s):
        x = max(0.0, 1 - s["z"] * math.sin(ANGLE) ** 2 / 2)
        return Mesh2(s["z"], 10000, (x, 0.0))

    @staticmethod
    def teeth(s):
        return round(s["length"] / (math.pi * s["m"]))

    def read(self, text, s):
        t = re.sub(r"(\d),(\d)", r"\1.\2", str(text)[:200].lower())
        g = re.search(r"\bm(?:odule?)?\s*(\d+(?:\.\d+)?)", t)
        rest = t[g.end():] if g else t
        z = re.match(r"\s*,?\s*(\d+)(?![\d.])(?!\s*(?:mm|cm|m|in|ft)\b)", rest)
        if z:
            rest = rest[z.end():]
        ns = numbers(rest)
        if not g and not z and not ns:
            return Typed(s, self.hint())
        typed = {}
        if g:
            typed["m"] = float(g[1])
            if len(ns) < 2 and typed["m"] != s["m"]:
                typed["w"] = 10 * nearest(typed["m"], MODULES)
        if z:
            typed["z"] = float(z[1])
        typed.update(zip(("length", "w", "bore"), (n.mm for n in ns)))
        t = self.with_(s, **typed)
        return Typed(t.s, say(t.note, unused(ns, 3)), t.anyway)

    def text(self, s):
        return f"m{num(s['m'])} {s['z']} x {num(s['length'])} x {num(s['w'])}"

    def notes(self, s):
        out = [] if s["m"] in MODULES else [f"Module {num(s['m'])} is not a usual one (there is {self.near('m', s['m'], MODULES, s)})"]
        return say(*out, f"{self.teeth(s)} teeth · {num(round(self.per_turn(s), 1))} mm for a turn of the gear")

    @staticmethod
    def per_turn(s):
        return math.pi * s["m"] * s["z"]

    def low(self, s):
        """How far under the gear's middle the rack's pitch line runs."""
        return s["m"] * (s["z"] / 2 + self.mesh(s).x[0])

    def arrows(self, s):
        y = -self.low(s) - 1.5 * s["m"]
        return [Arrow("length", (s["length"] / 2, y, s["w"] / 2), (1, 0, 0), s["length"], 2.0, "Length"),
                Arrow("z", (0, s["m"] * (s["z"] / 2 + 1), s["w"]), (0, 1, 0), s["z"], 2 / s["m"], "Teeth"), Arrow("w", (0, 0, s["w"]), (0, 0, 1), s["w"], label="Width")]

    def fit(self, s, dia):
        return self.with_(s, bore=dia)

    def joints(self, s):
        room = max(0.0, s["length"] / 2 - 2 * math.pi * s["m"])
        return [Joint("gear", "Gear", (0, 0, 0), (0, 0, 1)),
                Joint("rack", "Rack", (0, -self.low(s), s["w"] / 2), (1, 0, 0), "SLIDE", follows="gear", ratio=self.per_turn(s), low=-room, high=room)]

    def ports(self, s):
        return [Port("bore", "gear", (0, 0, 0), (0, 0, 1), s["bore"], (1, 0, 0), False, s["w"]),
                Port("bore back", "gear", (0, 0, s["w"]), (0, 0, -1), s["bore"], (1, 0, 0), False, s["w"])]

    def parts(self, s):
        m, z, w, mesh = s["m"], s["z"], s["w"], self.mesh(s)
        x = mesh.x[0]
        gear = GearPair.one(m, z, x, min(mesh.tip(0), z / 2 + 1 + x), w, s["bore"])
        n, p, y = self.teeth(s), math.pi * m, -self.low(s)
        t, half = math.tan(ANGLE), math.pi / 4 - PLAY / 2                # half a tooth on the pitch line, x module
        top, foot = 1.0, -FOOT
        pts = []
        left = -n * p / 2
        for i in range(n):                                               # tooth after tooth, a gap in the middle of the rack
            c = left + p * (i + 0.5)
            pts += [(c + m * (-half + foot * t), y + m * foot), (c + m * (-half + top * t), y + m * top),
                    (c + m * (half - top * t), y + m * top), (c + m * (half - foot * t), y + m * foot)]
        deep = y - m * (FOOT + 2.5) - 0.25 * w
        out = [(left, deep), (-left, deep), (-left, y + m * foot), *pts[::-1], (left, y + m * foot)]
        k = max(2, round(n * p / max(60, 8 * m)) // 2)
        hole = min(0.16 * w, 0.28 * (y + m * foot - deep))
        holes = Copies([Turn(poly((0, 0), (2.0 * hole, 0), (2.0 * hole, 0.3 * hole), (0, 0.3 * hole)))],
                       [T(left + n * p * (i + 0.5) / k, (deep + y + m * foot) / 2, w - 0.05 * hole) for i in range(k)])
        return {"Gear": {"Gear": ("gear", [Copies(gear, [R("z", -90)])])},
                "Rack": {"Rack": ("gear", [Plate(poly(*out), 0, w)]), "Screws": ("bolts", [holes])}}


KINDS = (Motor(), WormGearbox(), InlineGearbox(), Coupling(), Shaft(), Rack())
