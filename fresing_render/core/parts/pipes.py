"""Pipes (task 0859a). ``Pipe``: a steel pipe, straight or with a bend, with welding-neck flanges PN 16 and their bolts.

**Sizes** (mm), read 23 Dec 2026 from ``oddtopus/dodo`` (LGPL: numbers only; commit 91b6ee4), folder ``tablez``:
- flanges EN 1092-1 type 11, PN 16: ``Flange_PN16-WN.csv`` – outside Ø, thickness, neck, pipe Ø, bolt circle, holes; the
  wall is half of pipe Ø less its inside Ø there. Its DN 350 row says 335.6 for the pipe, a slip of the pen for 355.6
  (engineeringtoolbox.com, "Nominal Pipe Size": 14 in = 355.6), put right here. Raised face Ø: ``Flange_PN16-RF.csv``.
  DN 65 has 8 holes there (4 is also in use).
- bends, radius 1.5 x the size in inches: ``Elbow_DIN_1626_90.csv`` up to DN 300; above that the same rule, worked out.
"""
from __future__ import annotations

import math
import re

from . import Arrow, Field, Kind, Typed, between, nearest, num, numbers, say, unused
from .fasteners import for_hole, nut_on
from .shapes import EYE, Bend, Copies, Plate, T, Turn, along, circle, poly, ring

# DN: (pipe Ø, wall, flange Ø, thickness, neck Ø, raised face Ø, bolt circle, hole, number of holes, height of the whole)
PN16 = {
    15: (21.3, 2, 95, 16, 32, 47, 65, 14, 4, 38), 20: (26.9, 2.3, 105, 18, 40, 57, 75, 14, 4, 40),
    25: (33.7, 2.6, 115, 18, 46, 67, 85, 14, 4, 40), 32: (42.4, 2.6, 140, 18, 56, 78, 100, 18, 4, 42),
    40: (48.3, 2.6, 150, 18, 64, 88, 110, 18, 4, 45), 50: (60.3, 2.9, 165, 18, 74, 103, 125, 18, 4, 45),
    65: (76.1, 2.9, 185, 18, 92, 123, 145, 18, 8, 45), 80: (88.9, 3.2, 200, 20, 105, 138, 160, 18, 8, 50),
    100: (114.3, 3.6, 220, 20, 131, 158, 180, 18, 8, 52), 125: (139.7, 4, 250, 22, 156, 188, 210, 18, 8, 55),
    150: (168.3, 4.5, 285, 22, 184, 214, 240, 22, 8, 55), 200: (219.1, 6.3, 340, 24, 235, 269, 295, 22, 12, 62),
    250: (273, 6.3, 405, 26, 292, 325, 355, 26, 12, 70), 300: (323.9, 7.1, 460, 28, 344, 380, 410, 26, 12, 78),
    350: (355.6, 8, 520, 30, 390, 440, 470, 26, 16, 82), 400: (406.4, 8, 580, 32, 445, 491, 525, 30, 16, 85),
    450: (457, 8, 640, 40, 490, 551, 585, 30, 20, 87), 500: (508, 8, 715, 44, 548, 613, 650, 33, 20, 90),
    600: (610, 8.8, 840, 54, 652, 730, 770, 36, 20, 95)}
BEND = {20: (29,), 25: (38,), 32: (48,), 40: (57,), 50: (76,), 65: (95,), 80: (114,), 100: (152,), 125: (190,), 150: (229,), 200: (305,), 250: (381,), 300: (457,),
        350: (533.4,), 400: (609.6,), 450: (685.8,), 500: (762,), 600: (914.4,)}
INCH = {0.5: 15, 0.75: 20, 1: 25, 1.25: 32, 1.5: 40, 2: 50, 2.5: 65, 3: 80, 4: 100, 5: 125, 6: 150, 8: 200, 10: 250, 12: 300,
        14: 350, 16: 400, 18: 450, 20: 500, 24: 600}
FACE = 2.0                                                               # the raised face's height (that table's "trf")


class Row:
    """The sizes of one DN; a DN that does not exist is worked out in between (its holes stay a multiple of four)."""

    def __init__(self, dn):
        (self.od, self.wall, self.flange, self.thick, self.neck, self.face, self.circle, self.hole, n, self.height) = \
            between(PN16, dn)
        self.holes = max(4, 4 * round(n / 4))
        self.bend = between(BEND, dn)[0]
        self.ro, self.ri = self.od / 2, self.od / 2 - self.wall


def flange(p: Row) -> list:
    """The flange with its neck: sealing face on z = 0, the pipe welded on at ``p.height``."""
    n = p.neck / 2
    up = p.height - p.thick
    return [Plate(circle(p.flange / 2), FACE, p.thick, inner=[circle(p.ri)],
                  holes=[(p.circle / 2 * math.cos(a), p.circle / 2 * math.sin(a), p.hole / 2)
                         for a in (2 * math.pi * (k + 0.5) / p.holes for k in range(p.holes))]),
            Turn(poly((p.ri, 0), (p.face / 2, 0), (p.face / 2, FACE + 0.1), (p.ri, FACE + 0.1))),
            Turn(poly((p.ri, p.thick - 0.1), (n, p.thick - 0.1), (n, p.thick + 0.1 * up), (p.ro, p.thick + 0.8 * up, 0.4 * up),
                      (p.ro, p.height), (p.ri, p.height)))]


def flange_bolts(p: Row) -> list:
    """The half of its bolts a flange carries: nuts on its back, the thread through to the sealing face."""
    d = for_hole(p.hole)
    return [Copies(nut_on(d, p.thick, 0.35 * d, p.thick), ring(p.holes, p.circle / 2, 0, 180.0 / p.holes))]


def weld(p: Row, z) -> Turn:
    """The seam round the pipe at ``z``."""
    w, r = p.wall, p.ro
    return Turn(poly((r - 0.4 * w, z - 0.7 * w), (r, z - 0.7 * w), (r + 0.35 * w, z - 0.3 * w, w), (r + 0.35 * w, z + 0.3 * w, w),
                     (r, z + 0.7 * w), (r - 0.4 * w, z + 0.7 * w)))


class Pipe(Kind):
    """The first flange's sealing face is z = 0, the pipe runs up +z and – with a bend – on towards +x."""
    id, label, set = "pipe", "Pipe with flanges", "Pipes"
    words = ("tube", "bend", "elbow", "flange", "DN", "leiding", "buis", "flens", "bocht", "Rohr", "Bogen", "Flansch", "PN 16")
    start = {"dn": 200, "run": "bend", "a": 800, "b": 800, "deg": 90, "ends": "both", "bolts": True}
    fields = (Field("dn", "Size DN", 15, 600, "", whole=True, table=tuple(PN16), tip="DN 200 = a pipe of 219.1 mm outside"),
              Field("a", "Length", 50, 30000, step=10, tip="From the first end to the bend's corner, or to the other end"),
              Field("b", "Second length", 50, 30000, step=10, tip="From the bend's corner to the other end"),
              Field("deg", "Bend", 5, 175, "deg", step=5),
              Field("run", "Pipe", unit="", choices=(("straight", "Straight"), ("bend", "With a bend"))),
              Field("ends", "Flanges", unit="", choices=(("both", "At both ends"), ("first", "At the first end"), ("none", "None"))),
              Field("bolts", "Bolts", unit="", tip="The flanges carry their nuts and thread"))
    places = ("face", "round", "line")
    tries = ("DN 200 x 800 x 600", "DN 100 x 3 m", '4"', "Ø 219.1", "DN 210")

    # -- settings
    def called(self, key, v, s):
        return f"DN {num(v)}" if key == "dn" else super().called(key, v, s)

    def least(self, s):
        """(of the first length, of the second): the flange, 10 mm of pipe, and half of the bend."""
        p = Row(s["dn"])
        cut = p.bend * math.tan(math.radians(s["deg"]) / 2) if s["run"] == "bend" else 0.0
        a = (p.height if s["ends"] != "none" else 0) + 10 + cut
        b = (p.height if s["ends"] == "both" else 0) + 10 + cut
        if s["run"] == "straight" and s["ends"] == "both":
            a += p.height
        return math.ceil(a), math.ceil(b)

    def fix(self, s):
        o, notes = dict(s), []
        a, b = self.least(s)
        if o["a"] < a:
            o["a"] = a
            notes.append(f"Length: held at {a} mm, the least with its {'bend and ' if s['run'] == 'bend' else ''}flanges")
        if s["run"] == "bend" and o["b"] < b:
            o["b"] = b
            notes.append(f"Second length: held at {b} mm, the least with its bend and flanges")
        return Typed(o, " · ".join(notes))

    def read(self, text, s):
        up, ns = str(text).upper(), numbers(text)
        if not ns:
            return Typed(s, self.hint())
        first, note, typed = ns[0], "", {}
        deg = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:°|DEG)", up)
        if deg:
            typed["deg"] = float(deg[1].replace(",", "."))
            ns = [n for n in ns if n.raw != typed["deg"]] or ns
            first = ns[0]
        ods = {row[0]: k for k, row in PN16.items()}
        if first.unit and UNIT_INCH.fullmatch(first.unit) or (first.raw in INCH and first.raw < 15 and "DN" not in up and len(ns) == 1):
            typed["dn"] = INCH.get(first.raw) or first.raw * 25
            note = f"{num(first.raw)} inch is DN {num(typed['dn'])}"
        elif "DN" not in up and (re.search(r"Ø|\bOD\b|\d\s*MM", re.split("[X×]", up)[0]) or first.raw in ods):
            od = nearest(first.mm, ods)
            typed["dn"] = ods[od]
            note = f"Ø {num(first.mm)} mm outside is DN {ods[od]}" + ("" if od == first.mm else f" (Ø {num(od)})")
        elif deg and len(ns) == 1 and "DN" not in up and first.raw == typed["deg"]:
            pass                                                         # only an angle was typed
        else:
            typed["dn"] = first.raw
        if "DN" not in up and first.raw in ods and len(ns) > 1 and ns[1].mm < 0.2 * first.mm:        # 114.3 x 3.6 x 2000
            note = say(note, f"its wall is {num(Row(typed['dn']).wall)} mm")
            ns = [first, *ns[2:]]
        pn = re.search(r"\bPN\s*-?\s*(\d+)", up)
        if pn and pn[1] != "16":
            note = say(note, f"Its flanges are PN 16, there is no PN {pn[1]}")
        if len(ns) > 1:
            typed["a"], typed["run"] = ns[1].mm, "straight"
        if len(ns) > 2:
            typed["b"], typed["run"] = ns[2].mm, "bend"
        if deg:
            typed["run"] = "bend"
        t = self.with_(s, **typed)
        return Typed(t.s, say(note, t.note, unused(ns, 3)), t.anyway)

    def text(self, s):
        out = f"DN {s['dn']} x {num(s['a'])}"
        if s["run"] == "bend":
            out += f" x {num(s['b'])}" + ("" if s["deg"] == 90 else f" x {num(s['deg'])}°")
        return out

    def notes(self, s):
        return "" if s["dn"] in PN16 else (f"DN {s['dn']} does not exist (there is {self.near('dn', s['dn'], PN16, s)}): "
                                           "its pipe and flange are worked out in between")

    # -- arrows
    def _end(self, s):
        """(the far end's point, which way it goes on)"""
        if s["run"] == "straight":
            return (0.0, 0.0, s["a"]), (0.0, 0.0, 1.0)
        a = math.radians(s["deg"])
        d = (math.sin(a), 0.0, math.cos(a))
        return (s["b"] * d[0], 0.0, s["a"] + s["b"] * d[2]), d

    def arrows(self, s):
        p, (end, d) = Row(s["dn"]), self._end(s)
        big = p.flange if s["ends"] != "none" else p.od
        if s["run"] == "straight":
            out = [Arrow("a", end, d, s["a"], label="Length")]
        else:
            out = [Arrow("a", (0, 0, s["a"]), (0, 0, 1), s["a"], label="Length"), Arrow("b", end, d, s["b"], label="Second length")]
        return out + [Arrow("dn", (0, big / 2, 0), (0, 1, 0), big, 2.0, "Size")]

    def pull(self, s, key, value):
        if key == "dn" and value == value:                               # the arrow stands on the flange's (or pipe's) rim
            i = 2 if s["ends"] != "none" else 0
            value = min(PN16, key=lambda k: abs(PN16[k][i] - value))
        return super().pull(s, key, value)

    def fit(self, s, dia):
        dn = min(PN16, key=lambda k: min(abs(PN16[k][0] - dia), abs(PN16[k][0] - 2 * PN16[k][1] - dia)))
        return self.with_(s, dn=dn)

    def drawn(self, s, points):
        """Two points: a straight pipe. Three: its bend stands at the middle one."""
        a, b, *more = [tuple(map(float, p)) for p in points]
        la = math.dist(a, b)
        if la < 1e-6:
            return Typed(s, "The two points lie on top of each other"), T(*a)
        u = [(q - p) / la for p, q in zip(a, b)]
        if not more or math.dist(b, more[0]) < 1e-6:
            return self.with_(s, run="straight", a=la), along(a, u)
        lb = math.dist(b, more[0])
        w = [(q - p) / lb for p, q in zip(b, more[0])]
        deg = math.degrees(math.acos(max(-1.0, min(1.0, sum(x * y for x, y in zip(u, w))))))
        if deg < 5:
            return self.with_(s, run="straight", a=la + lb), along(a, u)
        return self.with_(s, run="bend", a=la, b=lb, deg=deg), along(a, u, w)

    # -- the shape
    def parts(self, s):
        p, (end, d) = Row(s["dn"]), self._end(s)
        far = along(end, (-d[0], -d[1], -d[2]), (0, 1, 0))               # the other end, seen from outside in
        h0, h1 = (p.height if s["ends"] != "none" else 0.0), (p.height if s["ends"] == "both" else 0.0)
        leg = lambda z0, z1, m=EYE: Turn(poly((p.ri, z0), (p.ro, z0), (p.ro, z1), (p.ri, z1)), m=m)
        if s["run"] == "straight":
            tube = [leg(h0, s["a"] - h1)]
        else:
            cut = p.bend * math.tan(math.radians(s["deg"]) / 2)
            tube = [leg(h0, s["a"] - cut), Bend(p.ro, p.bend, s["deg"], p.ri, m=T(0, 0, s["a"] - cut)), leg(h1, s["b"] - cut, far),
                    weld(p, s["a"] - cut), Copies([weld(p, s["b"] - cut)], [far])]
        at = ([EYE] if s["ends"] != "none" else []) + ([far] if s["ends"] == "both" else [])
        if at:
            tube.append(Copies([*flange(p), weld(p, p.height)], at))
        out = {"Pipe": ("pipe", tube)}
        if at and s["bolts"]:
            out["Bolts"] = ("bolts", [Copies(flange_bolts(p), at)])
        return {"": out}


UNIT_INCH = re.compile(r"in|inch|inches|\"|”|″|''")
KINDS = (Pipe(),)
