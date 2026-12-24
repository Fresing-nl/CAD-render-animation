"""Bearings (task 0859f): a deep groove ball bearing, and a bearing in its housing (a pillow block, a square or an oval flange).

**Sizes** (mm), read 23 Dec 2026 from ``12sqawdwq/ForgeSpec-Studio`` (commit 594cfc3, MIT): bearings ``gb-t-276.json`` (GB/T
276, the sizes of ISO 15): bore, outside, width, corner, shoulders of the two rings, ball size, number of balls – checked
against ``PraveenKum11/FreeCAD_BearingsWB`` ``iso15_60 / 62 / 63.csv`` (bore, outside, width). Housed bearings: GB/T
7810-1995 in the "Machinery Design Handbook", 6th edition, p. 1260 – 1284 (UCP, UCFU, UCFLU).
**Ours, no standard:** the cage, the shapes of the castings, the seals, the oval flange's outline between its given sizes.
"""
from __future__ import annotations

import math
import re

from . import Arrow, Field, Joint, Kind, Look, Typed, nearest, num, numbers, say, unused
from .drives import UP, Port
from .shapes import Copies, Plate, R, T, Turn, along, arc, line, poly, ring

# series -> bore: outside, width, corner, the inner ring's shoulder, the outer ring's, ball, balls
BALL = {
    "60": {10: (26, 8, 0.3, 14.9, 21.3, 4.762, 7), 12: (28, 8, 0.3, 17.4, 23.8, 4.762, 8), 15: (32, 9, 0.3, 20.4, 26.6, 4.762, 9),
           17: (35, 10, 0.3, 22.9, 29.1, 4.762, 10), 20: (42, 12, 0.6, 26.9, 35.1, 6.35, 9), 25: (47, 12, 0.6, 31.9, 40.1, 6.35, 10),
           30: (55, 13, 1, 38.4, 47.7, 7.144, 11), 35: (62, 14, 1, 43.3, 53.7, 8, 11), 40: (68, 15, 1, 48.8, 59.2, 8, 12), 45: (75, 16, 1, 54.2, 65.9, 9, 12),
           50: (80, 16, 1, 59.2, 70.9, 9, 13), 55: (90, 18, 1.1, 65.4, 79.7, 11, 12), 60: (95, 18, 1.1, 71.4, 85.7, 11, 13),
           65: (100, 18, 1.1, 75.3, 89.7, 11.112, 13), 70: (110, 20, 1.1, 82, 98, 12.303, 13), 75: (115, 20, 1.1, 88, 104, 12.303, 14),
           80: (125, 22, 1.1, 95.2, 112.8, 13.494, 14), 85: (130, 22, 1.1, 99.4, 117.6, 14, 14), 90: (140, 24, 1.5, 107.2, 126.8, 15.081, 14),
           95: (145, 24, 1.5, 110.2, 129.8, 15.081, 14), 100: (150, 24, 1.5, 114.6, 135.4, 16, 14), 110: (170, 28, 2, 129.1, 152.9, 18.256, 14),
           120: (180, 28, 2, 137.7, 162.4, 19, 14), 130: (200, 33, 2, 151.4, 178.7, 21, 14), 140: (210, 33, 2, 160.6, 189.5, 22.225, 14),
           150: (225, 35, 2.1, 172, 203, 23.812, 14), 160: (240, 38, 2.1, 183.8, 216.3, 25, 14), 170: (260, 42, 2.1, 196.8, 233.2, 28, 14),
           180: (280, 46, 2.1, 212.4, 251.6, 30.162, 14), 190: (290, 46, 2.1, 220.4, 259.7, 30.162, 14), 200: (310, 51, 2.1, 234.2, 275.8, 32, 14)},
    "62": {10: (30, 9, 0.6, 17.4, 23.8, 4.762, 8), 12: (32, 10, 0.6, 18.3, 26.1, 5.953, 7), 15: (35, 11, 0.6, 21.6, 29.4, 5.953, 8),
           17: (40, 12, 0.6, 24.6, 33.4, 6.747, 8), 20: (47, 14, 1, 29.3, 39.7, 7.938, 8), 25: (52, 15, 1, 33.8, 44.2, 7.938, 9),
           30: (62, 16, 1, 40.8, 52.2, 9.525, 9), 35: (72, 17, 1.1, 46.8, 60.2, 11.112, 9), 40: (80, 18, 1.1, 52.8, 67.2, 12, 9),
           45: (85, 19, 1.1, 58.8, 73.2, 12, 10), 50: (90, 20, 1.1, 62.4, 77.6, 12.7, 10), 55: (100, 21, 1.5, 68.9, 86.1, 14.288, 10),
           60: (110, 22, 1.5, 76, 94.1, 15.081, 10), 65: (120, 23, 1.5, 82.5, 102.5, 16.669, 10), 70: (125, 24, 1.5, 89, 109, 16.669, 11),
           75: (130, 25, 1.5, 94, 115, 17.462, 11), 80: (140, 26, 2, 100, 122, 18.256, 11), 85: (150, 28, 2, 107.1, 130.9, 19.844, 11),
           90: (160, 30, 2, 111.7, 138.4, 22.225, 10), 95: (170, 32, 2.1, 118.1, 146.9, 24, 10), 100: (180, 34, 2.1, 124.8, 155.3, 25.4, 10),
           110: (200, 38, 2.1, 138.9, 173.2, 28.575, 10), 120: (215, 40, 2.1, 149.4, 185.6, 30.162, 10), 130: (230, 40, 3, 162.9, 199.1, 30.162, 11),
           140: (250, 42, 3, 175.8, 214.2, 32, 11), 150: (270, 45, 3, 189, 231, 35, 11), 160: (290, 48, 3, 203.1, 246.9, 36.512, 11),
           170: (310, 52, 4, 216, 264, 40, 11), 180: (320, 52, 4, 227.5, 277.9, 42, 11), 190: (340, 55, 4, 241.2, 294.6, 44.45, 11),
           200: (360, 58, 4, 253, 307, 45, 11)},
    "63": {10: (35, 11, 0.6, 19.4, 27.6, 6.35, 7), 12: (37, 12, 1, 19.3, 29.7, 7.938, 6), 15: (42, 13, 1, 24.3, 34.7, 7.938, 7),
           17: (47, 14, 1, 26.8, 38.2, 8.731, 7), 20: (52, 15, 1.1, 29.8, 42.2, 9.525, 7), 25: (62, 17, 1.1, 36, 51, 11.5, 7),
           30: (72, 19, 1.1, 44.8, 59.2, 12, 8), 35: (80, 21, 1.5, 50.4, 66.6, 13.494, 8), 40: (90, 23, 1.5, 56.5, 74.6, 15.081, 8),
           45: (100, 25, 1.5, 63, 84, 17.462, 8), 50: (110, 27, 2, 69.1, 91.9, 19.05, 8), 55: (120, 29, 2, 76.1, 100.9, 20.638, 8),
           60: (130, 31, 2.1, 81.7, 108.4, 22.225, 8), 65: (140, 33, 2.1, 88.1, 116.9, 24, 8), 70: (150, 35, 2.1, 94.8, 125.3, 25.4, 8),
           75: (160, 37, 2.1, 101.3, 133.7, 26.988, 8), 80: (170, 39, 2.1, 107.9, 142.2, 28.575, 8), 85: (180, 41, 3, 114.4, 150.6, 30.162, 8),
           90: (190, 43, 3, 120.8, 159.2, 32, 8), 95: (200, 45, 3, 127.1, 167.9, 34, 8), 100: (215, 47, 3, 135.6, 179.4, 36.512, 8),
           110: (240, 50, 3, 150.2, 199.8, 41.275, 8), 120: (260, 55, 3, 163.3, 216.7, 44.45, 8), 130: (280, 58, 4, 176.2, 233.8, 48, 8),
           140: (300, 62, 4, 189.5, 250.5, 50.8, 8), 150: (320, 65, 4, 203.6, 266.5, 52.388, 8), 160: (340, 68, 4, 221.6, 284.5, 52.388, 9),
           170: (360, 72, 4, 237, 303, 55, 9)}}
CODE = {0: 10, 1: 12, 2: 15, 3: 17}                                      # the last two figures of its number; else 5 x them
PLAY = 0.02                                                              # mm between a ball and its grooves


def ring_outline(bore, out, b, c, mid, r, inside):
    """A bearing ring as an outline (r, z), its raceway cut with radius ``r`` about ``mid``: outside on the inner ring
    (``inside``), inside on the outer one."""
    edge = out if inside else bore
    z = math.sqrt(r * r - (edge - mid) ** 2)
    a = math.degrees(math.atan2(z, abs(edge - mid)))
    race = arc((mid, 0), r, 180 + a, 180 - a) if inside else arc((mid, 0), r, a, -a)
    p = poly((bore, -b, c), (out, -b, 0.5 * c), (out, -z), (out, z), (out, b, 0.5 * c), (bore, b, c)) if inside else \
        poly((bore, -b, 0.5 * c), (out, -b, c), (out, b, c), (bore, b, 0.5 * c), (bore, z), (bore, -z))
    cut = lambda q: q[0] == "line" and abs(abs(q[1][1]) - z) + abs(abs(q[2][1]) - z) + abs(q[1][0] - edge) + abs(q[2][0] - edge) < 1e-6
    return [race if cut(q) else q for q in p]


def ball(r):
    """A ball about the origin."""
    n = 6 if r < 4 else 1                                                # a small one in more pieces: rounder than its size asks for
    return Turn([*(arc((0, 0), r, -90 + 180 / n * i, -90 + 180 / n * (i + 1)) for i in range(n)), line((0, r), (0, -r))], sides=24)


class Bearing(Kind):
    """Its middle at the origin, its axis along z. The inner ring turns, the outer one stands still, the balls run between."""
    id, label, set = "bearing", "Ball bearing", "Drives"
    words = ("bearing", "ball bearing", "deep groove", "kogellager", "lager", "Kugellager", "Rillenkugellager", "Wälzlager")
    start = {"series": "62", "d": 25}
    fields = (Field("d", "Bore", 10, 200, table=tuple(BALL["62"]), whole=True, tip="The shaft it goes on"),
              Field("series", "Series", unit="", choices=(("60", "60 light"), ("62", "62 usual"), ("63", "63 heavy"))))
    looks = {"ring": Look("Bearings", "steel_ground"), "ball": Look("Bearings", "chrome"), "cage": Look("Bearing cages", "brass")}
    places = ("round", "face")
    tries = ("6205", "6310", "30 light", "60 x 95")

    def table(self, key, s):
        return tuple(BALL[s["series"]]) if key == "d" else ()

    def fix(self, s):
        t = BALL[s["series"]]
        d = int(nearest(s["d"], t))
        return Typed(dict(s, d=d), "" if d == s["d"] else f"Bore {num(s['d'])} is not made in {s['series']}: {d}")

    def with_(self, s, **typed):
        t = super().with_(s, **typed)
        return Typed(t.s, t.note)                                        # no size in between, also not "anyway"

    @staticmethod
    def number(s):
        d = s["d"]
        return s["series"] + next((f"{k:02d}" for k, v in CODE.items() if v == d), f"{d // 5:02d}")

    def read(self, text, s):
        low = str(text)[:200].lower()
        m = re.search(r"(?<!\d)(6[023])(\d\d)(?!\d)", low)
        o = dict(s)
        if m:
            k = int(m[2])
            return self.with_(dict(s, series=m[1]), d=CODE.get(k, 5 * k))
        for word, se in (("light", "60"), ("licht", "60"), ("leicht", "60"), ("heavy", "63"), ("zwaar", "63"), ("schwer", "63"), ("usual", "62"), ("medium", "62")):
            if word in low:
                o["series"] = se
        ns = numbers(low)
        if not ns:
            return self.with_(o, d=o["d"]) if o != s else Typed(s, self.hint())
        used = 1
        if len(ns) > 1:                                                  # bore x outside: the series that comes nearest
            d = nearest(ns[0].mm, BALL["62"])
            o["series"], used = min(BALL, key=lambda k: abs(BALL[k].get(d, (1e9,))[0] - ns[1].mm)), 2
        t = self.with_(o, d=ns[0].mm)
        return Typed(t.s, say(t.note, unused(ns, used)))

    def hint(self):
        return "Type its number or the shaft: 6205, 25"

    def text(self, s):
        return self.number(s)

    def notes(self, s):
        D, b, _c, _d2, _D2, dw, z = BALL[s["series"]][s["d"]]
        return f"{s['d']} x {num(D)} x {num(b)}, {z} balls Ø {num(round(dw, 1))}"

    def fit(self, s, dia):
        return self.with_(s, d=dia) if dia > 0 else Typed(s)

    def arrows(self, s):
        D = BALL[s["series"]][s["d"]][0]
        return [Arrow("d", (D / 2, 0, 0), (1, 0, 0), s["d"], 1.1, "Bore")]

    @staticmethod
    def cage_ratio(s):
        """The balls go round slower than the ring that turns: half of (1 - ball / pitch circle), the outer ring still."""
        _D, _b, _c, d2, D2, dw, _z = BALL[s["series"]][s["d"]]
        return 0.5 * (1 - dw / ((d2 + D2) / 2))

    def joints(self, s):
        return [Joint("inner ring", "Inner ring", (0, 0, 0), (0, 0, 1)), Joint("balls", "Balls", (0, 0, 0), (0, 0, 1), follows="inner ring", ratio=self.cage_ratio(s))]

    def ports(self, s):
        b = BALL[s["series"]][s["d"]][1]
        return [Port("bore", "inner ring", (0, 0, -b / 2), (0, 0, 1), s["d"], (1, 0, 0), False, 1e6),
                Port("bore back", "inner ring", (0, 0, b / 2), (0, 0, -1), s["d"], (1, 0, 0), False, 1e6)]

    def parts(self, s):
        D, b, c, d2, D2, dw, z = BALL[s["series"]][s["d"]]
        mid, h, r = (d2 + D2) / 4, b / 2, 0.52 * dw                      # the balls' circle; a groove a little rounder than a ball
        shift = r - dw / 2 - PLAY
        inner = Turn(ring_outline(s["d"] / 2, d2 / 2, h, c, mid + shift, r, True))
        outer = Turn(ring_outline(D2 / 2, D / 2, h, c, mid - shift, r, False))
        t, w = min(0.16 * dw, 0.125 * (D2 - d2)), 0.30 * dw
        cage = Turn(poly((mid - t, -w), (mid + t, -w), (mid + t, w), (mid - t, w)))
        return {"": {"Outer ring": ("ring", [outer])}, "Inner ring": {"Ring": ("ring", [inner])},
                "Balls": {"Balls": ("ball", [Copies([ball(dw / 2)], ring(z, mid))]), "Cage": ("cage", [cage])}}


# ---- a bearing in its housing -----------------------------------------------------------------------------------------

# bore: the insert: outside, inner ring's width, middle to its short side, outer ring's width; the pillow block: base width, shaft
# height, foot, slot, slot's length, holes apart, base length
PILLOW = {12: (40, 27.4, 11.5, 14, 39, 30.2, 17, 10.5, 16, 96, 129), 15: (40, 27.4, 11.5, 14, 39, 30.2, 17, 10.5, 16, 96, 129),
          17: (40, 27.4, 11.5, 14, 39, 30.2, 17, 10.5, 16, 96, 129), 20: (47, 31, 12.7, 17, 39, 33.3, 17, 10.5, 16, 96, 134),
          25: (52, 34.1, 14.3, 17, 39, 36.5, 17, 10.5, 16, 105, 142), 30: (62, 38.1, 15.9, 19, 48, 42.9, 20, 13, 19, 121, 167),
          35: (72, 42.9, 17.5, 20, 48, 47.6, 20, 13, 19, 126, 172), 40: (80, 49.2, 19, 21, 55, 49.2, 20, 13, 19, 136, 186),
          45: (85, 49.2, 19, 22, 55, 54, 22, 13, 19, 146, 192), 50: (90, 51.6, 19, 24, 61, 57.2, 23, 17, 20.5, 159, 208),
          55: (100, 55.6, 22.2, 25, 61, 63.5, 25, 17, 20.5, 172, 233), 60: (110, 65.1, 25.4, 27, 71, 69.9, 27, 17, 22, 186, 243),
          65: (120, 65.1, 25.4, 28, 73, 76.2, 34, 21, 24, 203, 268), 70: (125, 74.6, 30.2, 29, 74, 79.4, 34, 21, 24, 210, 274),
          75: (130, 77.8, 33.3, 30, 83, 82.6, 35, 21, 24, 217, 300), 80: (140, 82.6, 33.3, 33, 84, 88.9, 38, 21, 24, 232, 305),
          85: (150, 85.7, 34.1, 35, 95, 95.2, 41, 21, 24, 247, 330), 90: (160, 96, 39.7, 37, 100, 101.6, 44, 25, 34, 262, 356),
          100: (180, 108, 42, 51, 111, 115, 46, 25, 34, 308, 390)}
# bore: flange thickness, its foot to the bearing's middle, whole depth of the casting's face, hole; square: holes apart, side; oval: holes apart, width, length
FLANGED = {12: (13, 17, 32, 10.5, 54, 78, 76.5, 61, 99), 15: (13, 17, 32, 10.5, 54, 78, 76.5, 61, 99), 17: (13, 17, 32, 10.5, 54, 78, 76.5, 61, 99),
           20: (15, 19, 34, 10.5, 63.5, 88, 90, 62, 113), 25: (15, 19, 35, 11.5, 70, 97, 99, 70, 125), 30: (16, 20, 38, 11.5, 82.5, 110, 116.5, 83, 142),
           35: (17, 21, 38, 13, 92, 119, 130, 96, 156), 40: (17, 24, 43, 13, 101.5, 132, 143.5, 105, 172), 45: (18, 24, 45, 13, 105, 139, 148.5, 112, 180),
           50: (20, 28, 48, 17, 111, 145, 157, 117, 190), 55: (21, 31, 51, 17, 130, 164, 184, 134, 222), 60: (21, 34, 60, 17, 143, 177, 202, 142, 238),
           65: (24, 35, 52, 17, 150, 188), 70: (24, 35, 54, 17, 152, 193), 75: (24, 38, 58, 17, 152, 198), 80: (24, 34, 65, 21, 166, 213),
           85: (26, 36, 75, 21, 172, 220), 90: (27, 42, 75, 21, 187, 240), 100: (29, 44, 80, 25, 210, 270)}
OVAL = tuple(d for d, x in FLANGED.items() if len(x) > 6)


class HousedBearing(Kind):
    """A pillow block stands on its foot, the origin in the middle under it, the shaft along x; a flange lies with its back on
    the origin, the shaft along z."""
    id, label, set = "bearing_housed", "Bearing in a housing", "Drives"
    words = ("pillow block", "plummer block", "flange bearing", "UCP", "UCF", "UCFL", "bearing", "lagerblok", "flenslager", "Stehlager", "Flanschlager")
    start = {"d": 30, "form": "pillow"}
    fields = (Field("d", "Bore", 12, 100, table=tuple(PILLOW), whole=True, tip="The shaft it goes on"),
              Field("form", "Housing", unit="", choices=(("pillow", "Pillow block"), ("square", "Square flange"), ("oval", "Oval flange"))))
    looks = {"house": Look("Cast parts", "paint_satin", "RAL 5010", 0.05), "ring": Look("Bearings", "steel_ground"), "nipple": Look("Grease nipples", "brass")}
    tries = ("UCP 206", "40 square flange", "UCFL 204", "25")

    def table(self, key, s):
        return () if key != "d" else OVAL if s["form"] == "oval" else tuple(PILLOW)

    def fix(self, s):
        d = int(nearest(s["d"], self.table("d", s)))
        return Typed(dict(s, d=d), "" if d == s["d"] else f"Bore {num(s['d'])} is not made with {'an oval flange' if s['form'] == 'oval' else 'this housing'}: {d}")

    def with_(self, s, **typed):
        t = super().with_(s, **typed)
        return Typed(t.s, t.note)

    def fit(self, s, dia):
        return self.with_(s, d=dia) if dia > 0 else Typed(s)

    def read(self, text, s):
        low = str(text)[:200].lower()
        o = dict(s)
        o["form"] = "oval" if re.search(r"ucfl|oval|rhomb|ruit|raute", low) else "square" if re.search(r"ucf|square|vierkant|flan|flens", low) else \
            "pillow" if re.search(r"ucp|pillow|plummer|block|blok|steh", low) else s["form"]
        m = re.search(r"\buc\s*[a-z]*\s*[23](\d\d)(?!\d)", low)
        if m:
            k = int(m[1])
            return self.with_(o, d={1: 12, 2: 15, 3: 17}.get(k, 5 * k))
        ns = numbers(low)
        if not ns:
            return self.with_(o, d=o["d"]) if o != s else Typed(s, self.hint())
        t = self.with_(o, d=ns[0].mm)
        return Typed(t.s, say(t.note, unused(ns, 1)))

    def hint(self):
        return "Type the shaft or its number: 30, UCP 206"

    def text(self, s):
        d = s["d"]
        return f"{dict(pillow='UCP', square='UCF', oval='UCFL')[s['form']]} 2{ {12: '01', 15: '02', 17: '03'}.get(d) or f'{d // 5:02d}'}"

    def notes(self, s):
        return f"Shaft Ø {s['d']}" + (f", {num(PILLOW[s['d']][5])} above its foot" if s["form"] == "pillow" else "")

    def frame(self, s):
        """Of the insert (z along the shaft, its middle at 0) in the part."""
        if s["form"] == "pillow":
            return along((0, 0, PILLOW[s["d"]][5]), (1, 0, 0), (0, 0, 1))
        return T(0, 0, FLANGED[s["d"]][1])

    def arrows(self, s):
        x, m = PILLOW[s["d"]], self.frame(s)
        at = m @ (0.7 * x[0], 0, 0, 1)
        return [Arrow("d", tuple(at[:3]), tuple(m[:3, 0]), s["d"], 0.8, "Bore")]

    def joints(self, s):
        m = self.frame(s)
        return [Joint("inner ring", "Inner ring", tuple(m[:3, 3]), tuple(m[:3, 2]))]

    def ports(self, s):
        m, x = self.frame(s), PILLOW[s["d"]]
        at = lambda z: tuple((m @ (0, 0, z, 1))[:3])
        up = tuple(m[:3, 0])
        return [Port("bore", "inner ring", at(-x[2]), tuple(m[:3, 2]), s["d"], up, False, 1e6),
                Port("bore back", "inner ring", at(x[1] - x[2]), tuple(-m[:3, 2]), s["d"], up, False, 1e6)]

    def insert(self, s):
        """(outer ring + seals, inner ring, its set screws), z along the shaft."""
        D, b, back, c = PILLOW[s["d"]][:4]
        d = s["d"]
        di = d + 0.40 * (D - d)                                          # the inner ring's shoulder
        a = math.degrees(math.asin(c / D))
        outer = Turn([line((0.5 * (0.5 * di + 0.5 * D) + 0.05 * (D - d), -c / 2), (D / 2 * math.cos(math.radians(a)), -c / 2)), arc((0, 0), D / 2, -a, a),
                      line((D / 2 * math.cos(math.radians(a)), c / 2), (0.25 * (di + D) + 0.05 * (D - d), c / 2)),
                      line((0.25 * (di + D) + 0.05 * (D - d), c / 2), (0.25 * (di + D) + 0.05 * (D - d), -c / 2))])
        e = 0.02 * d + 0.3
        inner = Turn(poly((d / 2, -back, e), (di / 2, -back, e), (di / 2, b - back, e), (d / 2, b - back, e)))
        ro = 0.25 * (di + D) + 0.05 * (D - d)
        seals = Turn(poly((di / 2 + 0.15, -0.44 * c), (ro + 0.02 * D, -0.44 * c), (ro + 0.02 * D, 0.44 * c), (di / 2 + 0.15, 0.44 * c)))
        q = 0.05 * d + 1
        z = b - back - max(0.32 * (b - back - c / 2), 1.2 * q)
        screws = Copies([Turn(poly((0, 0), (q, 0), (q, 0.3), (0, 0.3)), m=R("y", 90))], [R("z", x) @ T(di / 2 - 0.05, 0, z) for x in (0, 120)])
        return outer, seals, inner, screws

    def parts(self, s):
        d, form, m = s["d"], s["form"], self.frame(s)
        D, b, back, c, A, h, h1, n, n1, j, ln = PILLOW[d]
        rb = 0.5 * D * math.cos(math.asin(0.62 * c / D)) - 0.3           # the housing's bore: the ball of the ring shows in it
        ro = 0.5 * D + 0.10 * D + 2
        if form == "pillow":
            slot = lambda x: [arc((x * j / 2 + (n1 - n) / 2, 0), n / 2, -90, 90), line((x * j / 2 + (n1 - n) / 2, n / 2), (x * j / 2 - (n1 - n) / 2, n / 2)),
                              arc((x * j / 2 - (n1 - n) / 2, 0), n / 2, 90, 270), line((x * j / 2 - (n1 - n) / 2, -n / 2), (x * j / 2 + (n1 - n) / 2, -n / 2))]
            q = 0.46 * A                                                 # along the shaft: y of the foot's outline is x of the part
            sole = min(0.96 * h1, max(0.3 * h1, h - rb - 0.05 * D))      # under the bearing the foot is thinner
            x0 = math.sqrt(max(0.0, rb * rb - (h - h1) ** 2)) + 0.02 * D
            foot = [Plate(poly((x0, -A / 2), (ln / 2, -A / 2, q), (ln / 2, A / 2, q), (x0, A / 2)), 0, h1, inner=[slot(1)], m=R("z", z)) for z in (90, 270)]
            foot.append(Plate(poly((-x0 - 2, -0.47 * A), (x0 + 2, -0.47 * A), (x0 + 2, 0.47 * A), (-x0 - 2, 0.47 * A)), 0.02 * h1, sole, m=R("z", 90)))
            w = 0.62 * c + 0.05 * D
            side = j / 2 - n1 / 2 - 0.30 * n                             # the foot's free length beside the slots
            top = h + ro
            t0 = math.degrees(math.acos(min(1.0, ro / math.hypot(side, h - h1)))) + math.degrees(math.atan2(h1 - h, side))
            tx, tz = ro * math.cos(math.radians(max(t0, -20))), h + ro * math.sin(math.radians(max(t0, -20)))
            t1 = max(t0, -20)
            body = Plate([arc((0, h), ro, t1, 180 - t1), line((-tx, tz), (-side, 0.75 * h1)), line((-side, 0.75 * h1), (-side, 0.4 * sole)),
                          line((-side, 0.4 * sole), (side, 0.4 * sole)), line((side, 0.4 * sole), (side, 0.75 * h1)), line((side, 0.75 * h1), (tx, tz))],
                         -w, w, holes=[(0, h, rb)], m=UP)
            rim = Turn(poly((rb + 0.02 * D, -w - 0.04 * D), (ro * 0.97, -w - 0.04 * D, 0.02 * D), (ro * 0.97, w + 0.04 * D, 0.02 * D), (rb + 0.02 * D, w + 0.04 * D)), m=m)
            cast = [*foot, body, rim]
            nip = T(0, 0, top - 1)
        else:
            t, mid, deep, hole, js, side = FLANGED[d][:6]
            if form == "square":
                q = 0.5 * js
                plate = Plate(poly(*[(x * side / 2, y * side / 2, 0.16 * side) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]), 0, t,
                              holes=[(x * q, y * q, hole / 2) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(0, 0, rb * 0.9)])
            else:
                j2, wide, long_ = FLANGED[d][6:]
                re_ = (long_ - j2) / 2                                   # a round end about each hole, straight to the round middle
                b_ = math.degrees(math.acos((wide / 2 - re_) / (j2 / 2)))
                p = lambda cx, r, x: (cx + r * math.cos(math.radians(x)), r * math.sin(math.radians(x)))
                plate = Plate([arc((j2 / 2, 0), re_, -b_, b_), line(p(j2 / 2, re_, b_), p(0, wide / 2, b_)), arc((0, 0), wide / 2, b_, 180 - b_),
                               line(p(0, wide / 2, 180 - b_), p(-j2 / 2, re_, 180 - b_)), arc((-j2 / 2, 0), re_, 180 - b_, 180 + b_),
                               line(p(-j2 / 2, re_, 180 + b_), p(0, wide / 2, 180 + b_)), arc((0, 0), wide / 2, 180 + b_, 360 - b_),
                               line(p(0, wide / 2, 360 - b_), p(j2 / 2, re_, 360 - b_))], 0, t, holes=[(x * j2 / 2, 0, hole / 2) for x in (-1, 1)] + [(0, 0, rb * 0.9)])
                ro = min(ro, 0.49 * wide)
            front = max(deep, mid + 0.55 * c + 1)
            front = min(front, mid + 0.75 * c + 0.05 * D)
            cast = [plate, Turn(poly((rb, 0.3 * t), (ro, 0.3 * t), (ro, t + 0.02 * D), (0.97 * ro, front, 0.03 * D), (rb, front)))]
            nip = along((0.70 * ro, 0.70 * ro, 0.5 * (t + front)), (1, 1, 0.35), (0, 0, 1))
        k = 0.02 * D + 1.6
        nipple = Turn(poly((0, 0), (k, 0), (k, 1.2 * k), (0.6 * k, 1.4 * k), (0.6 * k, 2.2 * k), (0.8 * k, 2.6 * k), (0.45 * k, 3.4 * k), (0, 3.4 * k)), m=nip @ T(0, 0, -0.3 * k))
        outer, seals, inner, screws = self.insert(s)
        at = lambda *ps: [Copies(list(ps), [m])]
        return {"": {"Housing": ("house", cast), "Outer ring": ("ring", at(outer)), "Seals": ("rubber", at(seals)), "Grease nipple": ("nipple", [nipple])},
                "Inner ring": {"Ring": ("ring", at(inner)), "Set screws": ("bolts", at(screws))}}


KINDS = (Bearing(), HousedBearing())
