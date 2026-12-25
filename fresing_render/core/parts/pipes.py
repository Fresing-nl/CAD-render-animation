"""Pipes (tasks 0859a, 0859e). ``Pipe``: a steel pipe, straight or with a bend, with welding-neck flanges PN 16 and their bolts.
``PipeLine``: the same along a drawn line with any number of bends. The tables here serve ``fittings.py`` and ``valves.py`` too.

**Sizes** (mm). Flanges and bends read 24 Dec 2026 from ``xhwang070-lang/stainless-flange-fitting-standards-cad`` (CC BY 4.0,
commit 1e38285: Huabo Pipe's tables of EN 1092-1:2018 and EN 10253-4:2025), held against ``oddtopus/dodo`` (LGPL, commit
91b6ee4; read 23 Dec):
- flanges EN 1092-1 type 11, PN 16 (table 13 + A.1): outside, thickness, height of the whole, neck, raised face, bolt circle,
  hole. The first table (dodo) had raised faces 1 - 5 mm too big and DN 450 - 600 too thick: put right (0859a's tester saw it).
  Neither the number of holes nor the pipe's wall is in it: those from dodo, ``Flange_PN16-WN.csv`` (DN 65: 8 holes; 4 is also in use).
- bends, type 3D (radius about 1.5 x the size in inches): table A.1; dodo's ``Elbow_DIN_1626_90.csv`` says the same up to DN 300.
"""
from __future__ import annotations

import math
import re
from typing import NamedTuple

import numpy as np

from . import Arrow, Field, Kind, Typed, between, nearest, num, numbers, say, unused
from .fasteners import for_hole, nut_on
from .shapes import EYE, Bend, Copies, Plate, T, Turn, along, circle, poly, ring, sides_for

# DN: (pipe Ø, wall, flange Ø, thickness, neck Ø, raised face Ø, bolt circle, hole, number of holes, height of the whole)
PN16 = {
    15: (21.3, 2, 95, 16, 32, 45, 65, 14, 4, 38), 20: (26.9, 2.3, 105, 18, 40, 58, 75, 14, 4, 40),
    25: (33.7, 2.6, 115, 18, 46, 68, 85, 14, 4, 40), 32: (42.4, 2.6, 140, 18, 56, 78, 100, 18, 4, 42),
    40: (48.3, 2.6, 150, 18, 64, 88, 110, 18, 4, 45), 50: (60.3, 2.9, 165, 18, 74, 102, 125, 18, 4, 45),
    65: (76.1, 2.9, 185, 18, 92, 122, 145, 18, 8, 45), 80: (88.9, 3.2, 200, 20, 105, 138, 160, 18, 8, 50),
    100: (114.3, 3.6, 220, 20, 131, 158, 180, 18, 8, 52), 125: (139.7, 4, 250, 22, 156, 188, 210, 18, 8, 55),
    150: (168.3, 4.5, 285, 22, 184, 212, 240, 22, 8, 55), 200: (219.1, 6.3, 340, 24, 235, 268, 295, 22, 12, 62),
    250: (273, 6.3, 405, 26, 292, 320, 355, 26, 12, 70), 300: (323.9, 7.1, 460, 28, 344, 378, 410, 26, 12, 78),
    350: (355.6, 8, 520, 30, 390, 438, 470, 26, 16, 82), 400: (406.4, 8, 580, 32, 445, 490, 525, 30, 16, 85),
    450: (457, 8, 640, 34, 490, 550, 585, 30, 20, 83), 500: (508, 8, 715, 36, 548, 610, 650, 33, 20, 84),
    600: (610, 8.8, 840, 40, 670, 725, 770, 36, 20, 88)}
BEND = {15: (28,), 20: (29,), 25: (38,), 32: (48,), 40: (57,), 50: (76,), 65: (95,), 80: (114,), 100: (152,), 125: (190,), 150: (229,),
        200: (305,), 250: (381,), 300: (457,), 350: (533,), 400: (610,), 450: (686,), 500: (762,), 600: (914,)}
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


def flange_bolts(p: Row, sides=None) -> list:
    """The half of its bolts a flange carries: nuts on its back, the thread through to the sealing face."""
    d = for_hole(p.hole)
    one = nut_on(d, p.thick, 0.35 * d, p.thick)
    for q in one if sides else ():
        if isinstance(q, Turn):
            q.sides = sides
    return [Copies(one, ring(p.holes, p.circle / 2, 0, 180.0 / p.holes))]


def weld(p: Row, z, sides=None) -> Turn:
    """The seam round the pipe at ``z``."""
    w, r = p.wall, p.ro
    k = w if sides is None else 0.0                                      # (rounded only where there are few of them)
    return Turn(poly((r - 0.4 * w, z - 0.7 * w), (r, z - 0.7 * w), (r + 0.35 * w, z - 0.3 * w, k), (r + 0.35 * w, z + 0.3 * w, k),
                     (r, z + 0.7 * w), (r - 0.4 * w, z + 0.7 * w)), sides=sides)


class Pipe(Kind):
    """The first flange's sealing face is z = 0, the pipe runs up +z and – with a bend – on towards +x."""
    id, label, set = "pipe", "Pipe with flanges", "Pipes"
    version = 2                                                          # (0859e: raised faces, DN 450 - 600)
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


# ---- what every pipe part shares --------------------------------------------------------------------------------------

class End(NamedTuple):
    """Where the next part of a pipe goes on: the middle of the sealing face or of the pipe's cut end, and the way out."""
    name: str
    at: tuple
    along: tuple
    dn: int
    flange: bool


def meet(end: End, other: End, turn=0.0):
    """The frame (4 x 4, in the first part's own mm) that puts the second part with its ``other`` on the first one's ``end``,
    turned by ``turn`` degrees round the pipe."""
    from .shapes import R
    a = along(end.at, end.along) @ R("z", turn)
    b = along(other.at, [-v for v in other.along])
    return a @ np.linalg.inv(b)


def as_dn(n, up) -> tuple:
    """(the DN a typed number means, what to say about it): "200", "219.1", 8 inch, "Ø 219"."""
    ods = {row[0]: k for k, row in PN16.items()}
    if n.unit and UNIT_INCH.fullmatch(n.unit):
        dn = INCH.get(n.raw) or n.mm
        return dn, f"{num(n.raw)} inch is DN {num(dn)}" if n.raw in INCH else ""
    if n.raw in ods or ("DN" not in up and re.search(r"Ø|\bOD\b", up)):
        od = nearest(n.mm, ods)
        return ods[od], f"Ø {num(n.mm)} mm outside is DN {ods[od]}" + ("" if od == n.mm else f" (Ø {num(od)})")
    return n.raw, ""


class DnKind(Kind):
    """A kind whose sizes are pipe sizes: ``dn`` first, then its other number fields; another DN is ``dn2`` (no bigger)."""
    set = "Pipes"
    places = ("face", "round")

    def called(self, key, v, s):
        return f"DN {num(v)}" if key in ("dn", "dn2") else super().called(key, v, s)

    def read(self, text, s):
        ns, up, note, typed = numbers(text), str(text).upper(), "", {}
        if not ns:
            return Typed(s, self.hint())
        order = [f for f in self.fields if f.lo is not None]
        for f, n in zip(order, ns):
            if f.key in ("dn", "dn2"):
                typed[f.key], said = as_dn(n, up)
                note = say(note, said)
            else:
                typed[f.key] = n.mm if f.unit == "mm" else n.raw
        t = self.with_(s, **typed)
        return Typed(t.s, say(note, t.note, unused(ns, len(order))), t.anyway)

    def text(self, s):
        return " x ".join(("DN " if f.key == "dn" else "") + num(s[f.key]) for f in self.fields if f.lo is not None)

    def with_(self, s, **typed):
        if "dn" in typed and "dn2" in s and "dn2" not in typed:          # the other end goes along to a size there is
            dn = typed["dn"]
            t = self.table("dn2", {**s, "dn": nearest(dn, PN16)}) if dn == dn else ()
            if t and s["dn2"] not in t:
                typed["dn2"] = nearest(s["dn2"], t)
        t, d = super().with_(s, **typed), typed.get("dn2")
        if d in PN16:                                                    # (the size exists, only not from this one)
            t = t._replace(note=t.note.replace(f"DN {num(d)} does not exist:", f"There is none to DN {num(d)}:"))
        return t

    def notes(self, s):
        out = "" if s["dn"] in self.table("dn", s) else (f"DN {num(s['dn'])} does not exist (there is {self.near('dn', s['dn'], self.table('dn', s), s)}): "
                                                         "its sizes are worked out in between")
        if "dn2" in s and s["dn2"] not in self.table("dn2", s):
            out = say(out, f"There is none from DN {num(s['dn'])} to DN {num(s['dn2'])}: worked out")
        return out

    def rim(self, s):
        """The outside Ø its size arrow stands on, by DN."""
        return lambda dn: Row(dn).flange

    def pull(self, s, key, value):
        if key == "dn" and math.isfinite(value):
            value = min(self.table("dn", s), key=lambda k: abs(self.rim(s)(k) - value))
        return super().pull(s, key, value)

    def fit(self, s, dia):
        if not math.isfinite(dia):
            return Typed(s)
        return self.with_(s, dn=min(self.table("dn", s), key=lambda k: min(abs(PN16[k][0] - dia), abs(PN16[k][0] - 2 * PN16[k][1] - dia))))


DN = Field("dn", "Size DN", 15, 600, "", whole=True, table=tuple(PN16), tip="DN 200 = a pipe of 219.1 mm outside")


# ---- a pipe along a line ----------------------------------------------------------------------------------------------

MOST_POINTS = 40
LONGEST = 100000                                                         # mm, of one leg
GAP = 5.0                                                                # the least straight pipe between two welds


class PipeLine(DnKind):
    """The first end is the origin, the first leg runs up +z, the second one turns towards +x. ``points`` = the corners (mm,
    the first at 0, 0, 0), ``length`` = the last leg, which its arrow pulls; ``length`` 0 = as the points say. Give both
    with ``with_points``."""
    id, label = "pipe_line", "Pipe along a line"
    words = ("tube", "bends", "elbow", "route", "piping", "spool", "DN", "leiding", "leidingwerk", "buis", "bocht", "Rohrleitung",
             "Rohr", "Bogen", "PN 16")
    start = {"dn": 100, "length": 800, "points": [[0, 0, 0], [0, 0, 1000], [1200, 0, 1000], [1200, 800, 1000]], "ends": "both", "bolts": True}
    fields = (DN,
              Field("length", "Last length", 0, LONGEST, step=10, tip="From the last corner to the end"),
              Field("points", "Line", tip="The corners of the pipe's middle line"),
              Field("ends", "Flanges", unit="", choices=(("both", "At both ends"), ("first", "At the first end"),
                                                         ("last", "At the last end"), ("none", "None"))),
              Field("bolts", "Bolts", unit="", tip="The flanges carry their nuts and thread"))
    places = ("line", "face")
    tries = ("DN 100 x 1000 x 1500 x 600", "DN 80", '6"', "DN 110 x 2 m")

    # -- its line
    @staticmethod
    def legs(s) -> tuple:
        """(points, length of each leg, its direction, the turn at each corner in degrees)"""
        P = np.asarray(s["points"], float)
        d = np.diff(P, axis=0)
        ln = np.linalg.norm(d, axis=1)
        u = d / ln[:, None]
        c = np.degrees([2 * math.atan2(float(np.linalg.norm(b - a)), float(np.linalg.norm(b + a))) for a, b in zip(u, u[1:])])
        return P, ln, u, c

    @staticmethod
    def _tidy(points) -> tuple:
        """(points that make a line, what was left out). Rubbish, points on top of each other, points on a straight run and
        corners that turn back on themselves go."""
        P, notes = [], []
        for p in points if isinstance(points, (list, tuple)) else []:
            try:
                q = np.array([float(v) for v in p])
            except (TypeError, ValueError, OverflowError):
                continue
            if q.shape == (3,) and np.isfinite(q).all() and np.abs(q).max() < 1e8 and not (P and np.linalg.norm(q - P[-1]) < 1.0):
                P.append(q)
        if len(P) > MOST_POINTS:
            P = P[:MOST_POINTS]
            notes.append(f"Only the first {MOST_POINTS} points")
        i = 1
        while i < len(P) - 1:
            a, b = P[i] - P[i - 1], P[i + 1] - P[i]
            la, lb = np.linalg.norm(a), np.linalg.norm(b)
            turn = 180.0 if lb < 1.0 else math.degrees(2 * math.atan2(np.linalg.norm(b / lb - a / la), np.linalg.norm(b / lb + a / la)))
            if 0.2 < turn <= 175:
                i += 1
                continue
            if turn > 175:
                notes.append(f"Corner {i} turns back on itself: left out")
            P.pop(i)
            i = max(1, i - 1)
            if np.linalg.norm(P[i] - P[i - 1]) < 1.0:
                P.pop(i)
                i = max(1, i - 1)
        return P, notes

    @staticmethod
    def _frame(P):
        u = P[1] - P[0]
        return along(P[0], u, P[2] - P[1] if len(P) > 2 else None)

    def _least(self, dn, turns, ends) -> list:
        """The least each leg must be, with its bends as tight as a bend can be drawn."""
        p = Row(dn)
        t = [0.0, *(1.05 * p.ro * math.tan(math.radians(a) / 2) for a in turns), 0.0]
        out = [t[i] + t[i + 1] + GAP for i in range(len(t) - 1)]
        out[0] += p.height * (ends in ("both", "first"))
        out[-1] += p.height * (ends in ("both", "last"))
        return out

    def fix(self, s):
        o = dict(s)
        P, notes = self._tidy(o["points"])
        if len(P) < 2:
            P, notes = [np.array(q, float) for q in self.start["points"]], ["No line: two points at least"]
            o["length"] = 0
        if np.any(P[0]) or np.any(P[1][:2]) or P[1][2] <= 0:             # not in its own frame yet
            M = np.linalg.inv(self._frame(P))
            P = [np.round(M[:3, :3] @ q + M[:3, 3], 3) for q in P]
            P[0], P[1] = np.zeros(3), np.array((0, 0, P[1][2]))
        _P, ln, u, turns = self.legs({"points": P})
        want = list(ln)
        if o["length"] > 0:
            want[-1] = o["length"]
        for i, least in enumerate(self._least(o["dn"], turns, o["ends"])):
            least = math.ceil(least)
            if want[i] < least - 2e-3:
                want[i] = least
                notes.append(f"{self._leg(i, len(ln))}: held at {least} mm, the least there is room for")
            elif want[i] > LONGEST:
                want[i] = LONGEST
                notes.append(f"{self._leg(i, len(ln))}: held at {LONGEST // 1000} m")
        if any(abs(a - b) > 2e-3 for a, b in zip(want, ln)):
            P = [np.zeros(3)]
            for w, d in zip(want, u):
                P.append(np.round(P[-1] + w * d, 3))
        o["points"] = [[float(v) + 0.0 for v in q] for q in P]
        o["length"] = min(round(float(np.linalg.norm(P[-1] - P[-2])), 3), LONGEST)
        return Typed(o, say(*notes))

    @staticmethod
    def _leg(i, n) -> str:
        return "The pipe" if n == 1 else "The first leg" if i == 0 else "The last leg" if i == n - 1 else f"Between corner {i} and {i + 1}"

    def with_points(self, s, points) -> Typed:
        """The settings with another line (mm, in any frame: ``drawn`` tells where it stands)."""
        return self.settle({**s, "points": [[float(v) for v in p] for p in points], "length": 0})

    def drawn(self, s, points):
        P, _notes = self._tidy(points)
        if len(P) < 2:
            return Typed(s, "The points lie on top of each other"), T(*map(float, points[0]))
        return self.with_points(s, points), self._frame(P)

    def bends(self, s) -> list:
        """Per corner (turn in degrees, radius as drawn, radius of a real bend). Where two bends do not fit between their
        corners both are drawn tighter; ``notes`` says it."""
        p, (_P, ln, _u, turns) = Row(s["dn"]), self.legs(s)
        full = [p.bend * math.tan(math.radians(a) / 2) for a in turns]
        part = [1.0] * len(turns)
        for i, room in enumerate(self._room(s, ln)):
            on = [j for j in (i - 1, i) if 0 <= j < len(turns)]
            need = sum(full[j] for j in on)
            for j in on if need > room + 1e-6 else ():
                part[j] = min(part[j], room / need)
        return [(float(a), max(f * p.bend, 1.03 * p.ro), p.bend) for a, f in zip(turns, part)]

    def _room(self, s, ln) -> list:
        """What each leg has for its bends."""
        p, room = Row(s["dn"]), [v - GAP for v in ln]
        room[0] -= p.height * (s["ends"] in ("both", "first"))
        room[-1] -= p.height * (s["ends"] in ("both", "last"))
        return room

    def cuts(self, s) -> list:
        """The straight pipes to saw, in their order (mm; no weld gap taken off)."""
        ln = self.legs(s)[1]
        t = [0.0, *(r * math.tan(math.radians(a) / 2) for a, r, _full in self.bends(s)), 0.0]
        return [float(room + GAP - t[i] - t[i + 1]) for i, room in enumerate(self._room(s, ln))]

    def short(self, s) -> list:
        """[(which leg, how many mm it is too short for its bends)]"""
        p, (_P, ln, _u, turns) = Row(s["dn"]), self.legs(s)
        t = [0.0, *(p.bend * math.tan(math.radians(a) / 2) for a in turns), 0.0]
        return [(i, t[i] + t[i + 1] - room) for i, room in enumerate(self._room(s, ln)) if t[i] + t[i + 1] > room + 0.5]

    def notes(self, s):
        n = len(s["points"]) - 1
        out = [super().notes(s)]
        for i, mm in self.short(s)[:3]:
            two = "two bends do" if 0 < i < n - 1 else "its bend does"
            out.append(f"{self._leg(i, n)}: {two} not fit, {math.ceil(mm)} mm too short (drawn tighter than a real one)")
        c = [num(round(v, 1)) for v in self.cuts(s)]
        return say(*out, "Pipe to cut: " + ", ".join(c[:8]) + (" …" if len(c) > 8 else "") + " mm")

    # -- typed, pulled
    def read(self, text, s):
        ns, up = numbers(text), str(text).upper()
        if not ns:
            return Typed(s, self.hint())
        dn, note = as_dn(ns[0], up)
        P, ln, u, _c = self.legs(s)
        want, bad = list(ln), []
        for i, n in enumerate(ns[1:len(ln) + 1]):
            if num(ln[i]) == num(n.mm):
                continue
            if 0 < n.mm <= LONGEST:
                want[i] = n.mm
            else:
                bad.append(f"{num(n.raw)} is no length for a leg")
        o = s
        if want != list(ln):
            Q = [P[0]]
            for w, d in zip(want, u):
                Q.append(Q[-1] + w * d)
            o = {**s, "points": [[round(float(v), 3) + 0.0 for v in q] for q in Q], "length": 0}
        held = self.settle(o)
        t = self.with_(held.s, dn=dn)
        return Typed(t.s, say(note, *bad, held.note, t.note, unused(ns, len(ln) + 1)), t.anyway)

    def text(self, s):
        ln = self.legs(s)[1]
        return f"DN {s['dn']} x " + " x ".join(num(v) for v in ln[:10]) + (" …" if len(ln) > 10 else "")

    def arrows(self, s):
        P, _ln, u, _c = self.legs(s)
        big = Row(s["dn"]).flange
        return [Arrow("length", tuple(map(float, P[-1])), tuple(map(float, u[-1])), s["length"], label="Last length"),
                Arrow("dn", (0, big / 2, 0), (0, 1, 0), big, 2.0, "Size")]

    def ends(self, s):
        P, _ln, u, _c = self.legs(s)
        f = lambda v: tuple(map(float, v))
        return [End("first", f(P[0]), f(-u[0]), s["dn"], s["ends"] in ("both", "first")),
                End("last", f(P[-1]), f(u[-1]), s["dn"], s["ends"] in ("both", "last"))]

    # -- the shape
    def parts(self, s):
        p, (P, ln, u, _t) = Row(s["dn"]), self.legs(s)
        bends = self.bends(s)
        sides = min(sides_for(p.ro), 96 if len(bends) < 8 else 48 if len(bends) < 16 else 24)
        h0, h1 = (p.height if s["ends"] in ("both", w) else 0.0 for w in ("first", "last"))
        t = [h0, *(r * math.tan(math.radians(a) / 2) for a, r, _full in bends), h1]
        tube = []
        for i, d in enumerate(u):
            m = along(P[i], d, u[i + 1] if i < len(bends) else None)
            z0, z1 = t[i], float(ln[i]) - t[i + 1]
            tube.append(Turn(poly((p.ri, z0), (p.ro, z0), (p.ro, z1), (p.ri, z1)), sides=sides, m=m))
            if i < len(bends):
                tube.append(Bend(p.ro, bends[i][1], bends[i][0], p.ri, sides=sides, m=m @ T(0, 0, z1)))
            seams = [z for z, there in ((z0, i > 0), (z1, i < len(bends))) if there]
            if seams:
                tube.append(Copies([weld(p, z, sides) for z in seams], [m]))
        at = ([EYE] if h0 else []) + ([along(P[-1], -u[-1], u[-2] if len(u) > 1 else None)] if h1 else [])
        if at:
            tube.append(Copies([*flange(p), weld(p, p.height, sides)], at))
        out = {"Pipe": ("pipe", tube)}
        if at and s["bolts"]:
            out["Bolts"] = ("bolts", [Copies(flange_bolts(p, 12), at)])
        return {"": out}


KINDS = (Pipe(), PipeLine())
