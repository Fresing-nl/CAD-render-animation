"""Ship and quay (task 0859h). No Blender. mm. No maker's name or mark is drawn.

**Sizes** (mm), numbers only, read 24 Dec 2026 at www.jinbomarine.com/pdf/<name> (a maker's datasheets; the standard named
on each is what that sheet says) unless another maker is named:

- Double bollard: ``JIS-F2001-1990-Marine-Ship-Double-Bollard`` (A height, B post centres, C base width, D base length,
  post Ø). Single cruciform bollard: ``JIS-F-2804-Single-Cruciform-Bollard`` (H, h, B, D, D1, D2, D3).
- Closed chock: ``JIS-F2005-1975-Deck-Mounted-Marine-Mooring-Closed-Chock`` (L, L1, B, H, H1). Panama chock:
  ``DIN81915-1998-C-Type-Deck-Mounted-Chock`` (L, W, H, H1, A, B; the sheet: C2 – C8 single chocks by the Panama rules).
  Neither sheet names its letters: read here as opening / outside length and height and the depth.
- Roller: ``JIS-F2014-1987-Fairlead-Roller`` (nominal Ø at the waist, D1 base Ø, H). The base plate, pins and the row of
  2 – 4 rollers are ours.
- Hatch cover: ``Steel-Hatch-Cover-Type-A`` (CB/T 3728-1995: opening, cover; 4 mm plate). Door:
  ``Marine-Steel-Weathertight-Door-Round-Corner`` (CB/T 3477-1996: doorway, leaf = + 55, wall opening = + 100, corner 80,
  leaf 6 mm). It is a **weathertight** door; no table of a watertight one was read.
- Manhole: ``Marine-Sunk-Manhole-Cover-Type-D`` (CB/T 19-2001: L, L1 bolt line, L2 outside, B, B1, B2, M20 count).
  Mushroom ventilator: ``Marine-Mushroom-Ventilator-Type-B`` (CB/T 295-2000: DN, cap Ø D1, cap height H).
- Fenders: cylindrical ``Cylindrical-Rubber-Fender`` (OD, ID), cone ``Cone-Type-Rubber-Fenders`` (H, B, C, D, E, bolts),
  D: The Rubber Company (therubbercompany.com), ``Extruded-Profile-D-Fender-Brochure-2020.pdf`` (DD type: base, height,
  bore).
- Container corner fitting: the drawing on ``Corner-Casting`` (ISO 1161: 178 x 162 x 118, top opening 63.5 x Ø 124.5, side
  holes 51 wide, face 28.5, walls 9). Its side holes' height and the twist lock are ours: the twist lock sheet
  (``Semi-Automatic-Marine-Twistlock``) gives loads and weight only; it is drawn to fit that opening.

**No table found, so the sizes and proportions are ours:** cleat, sea-fastening plate, stopper, padeye, hull rungs (their
least width 400 mm is what ``core/workshop_mezz.py`` reads for EN ISO 14122-4). **Nothing here is rated:** no safe load,
no check (rated lifting gear is 0825a's).
"""
from __future__ import annotations

import math
import re

from . import Arrow, Field, Joint, Kind, Typed, between, nearest, num, numbers, say, unused
from .fasteners import nut_on
from .shapes import Copies, Plate, R, T, Turn, arc, bar, circle, line, poly, ring


def _upright(segs, t, y=0.0, holes=(), inner=()):
    """A plate standing in x (along) and z (up), ``t`` thick about ``y``: the outline is drawn as (x, z)."""
    return Plate(segs, -t / 2, t / 2, holes=list(holes), inner=list(inner), m=T(0, y, 0) @ R("x", 90))


def _slot(w, h, cx=0.0, cy=0.0):
    """An outline with round ends, ``w`` along x and ``h`` along y."""
    r = min(w, h) / 2
    a, b = w / 2 - r, h / 2 - r
    if a < 1e-6 and b < 1e-6:
        return circle(r, (cx, cy))
    if a >= b:
        return [line((cx - a, cy - r), (cx + a, cy - r)), arc((cx + a, cy), r, -90, 90), line((cx + a, cy + r), (cx - a, cy + r)),
                arc((cx - a, cy), r, 90, 270)]
    return [line((cx + r, cy - b), (cx + r, cy + b)), arc((cx, cy + b), r, 0, 180), line((cx - r, cy + b), (cx - r, cy - b)),
            arc((cx, cy - b), r, 180, 360)]


def _rect(x0, y0, x1, y1, c=0.0):
    return poly((x0, y0, c), (x1, y0, c), (x1, y1, c), (x0, y1, c))


def _rod(r, z0, z1, m=None):
    p = poly((0, z0), (r, z0), (r, z1), (0, z1))
    return Turn(p) if m is None else Turn(p, m=m)


def _tube(r0, r1, z0, z1, m=None):
    p = poly((r0, z0), (r1, z0), (r1, z1), (r0, z1))
    return Turn(p) if m is None else Turn(p, m=m)


class _Sized(Kind):
    """A part with one number that picks a row of a maker's table."""
    rows: dict = {}
    prefix = "Size"

    def table(self, key, s):
        return tuple(sorted(self.rows_of(s))) if key == "size" else super().table(key, s)

    def rows_of(self, s) -> dict:
        return self.rows

    def row(self, s):
        return between(self.rows_of(s), s["size"])

    def called(self, key, v, s):
        return f"{self.prefix} {num(v)}" if key == "size" else super().called(key, v, s)


class _Listed(Kind):
    """A part whose sizes are pairs of a maker's table: the choice ``opening`` = "600x800"."""
    order = (0, 1)

    def read(self, text, s):
        ns = numbers(text)
        if len(ns) < 2:
            return super().read(text, s)
        a, b = ns[0].mm, ns[1].mm
        have = [c[0] for c in self.field("opening").choices]
        pairs = {k: tuple(map(float, k.split("x"))) for k in have}
        k = min(have, key=lambda k: math.dist(pairs[k], (a, b)))
        note = "" if pairs[k] == (a, b) else f"{num(a)} x {num(b)} is not in the table: {k} is the nearest"
        rest = [f for f in self.fields if f.lo is not None]
        t = self.with_({**s, "opening": k}, **{f.key: n.mm for f, n in zip(rest, ns[2:])})
        return Typed(t.s, say(note, t.note, unused(ns, 2 + len(rest))), t.anyway)

    def text(self, s):
        return " x ".join([s["opening"].replace("x", " x ")] + [num(s[f.key]) for f in self.fields if f.lo is not None])


def _pairs(keys, what):
    return tuple((k, f"{k.replace('x', ' x ')} mm {what}") for k in keys)


# ---- mooring ----------------------------------------------------------------------------------------------------------

# nominal: (height, post centres, base width, base length, post Ø)
DOUBLE = {200: (378, 500, 290, 860, 216.3), 250: (470, 630, 360, 1065, 267.4), 315: (597, 800, 430, 1300, 318.5),
          355: (663, 890, 480, 1475, 355.6), 400: (749, 1000, 550, 1630, 406.4), 450: (841, 1130, 620, 1840, 457.2),
          500: (928, 1250, 690, 2040, 508), 560: (1025, 1380, 750, 2240, 558.8), 630: (1152, 1570, 820, 2510, 609.6)}
# nominal: (H, h crossbar, B over the crossbar, D post, D1 bar, D2 cap, D3 bar cap)
SINGLE = {150: (480, 280, 460, 165, 114, 206, 158), 200: (560, 320, 520, 216, 165, 256, 206),
          250: (640, 360, 610, 267, 216, 308, 256), 300: (680, 380, 660, 318, 267, 360, 308),
          350: (720, 420, 720, 355, 267, 400, 312)}


class Bollard(_Sized):
    id, label, set = "bollard", "Bollard", "Ship and quay"
    words = ("mooring", "bitt", "bitts", "bolder", "meerpaal", "Poller", "cruciform")
    start = {"size": 250, "style": "double"}
    fields = (Field("size", "Size", 150, 630, unit="", whole=True),
              Field("style", "Kind", unit="", choices=(("double", "Two posts"), ("single", "One post with a crossbar"))))
    places = ("face",)
    tries = ("250", "400")

    def rows_of(self, s):
        return SINGLE if s["style"] == "single" else DOUBLE

    def read(self, text, s):
        low = str(text).lower()
        style = "single" if "single" in low or "cruci" in low else "double" if "double" in low else s["style"]
        return super().read(text, self.settle({**s, "style": style}).s)

    def fix(self, s):
        rows = self.rows_of(s)
        lo, hi = min(rows), max(rows)
        if not lo <= s["size"] <= hi:
            n = min(max(s["size"], lo), hi)
            return Typed({**s, "size": n}, f"Size {num(n)} is the {'least' if n > s['size'] else 'most'} there is")
        return Typed(s)

    def parts(self, s):
        if s["style"] == "single":
            H, h, B, D, D1, D2, D3 = self.row(s)
            t = max(10.0, 0.08 * D)
            base = Plate(_rect(-D2 * 0.75, -D2 * 0.75, D2 * 0.75, D2 * 0.75, 0.15 * D2), 0, t)
            post = _rod(D / 2, t - 1, H - t)
            cap = _rod(D2 / 2, H - t - 0.5, H)
            arm = _rod(D1 / 2, -B / 2 + t, B / 2 - t, T(0, 0, h) @ R("y", 90))
            ends = [_rod(D3 / 2, x, x + t, T(0, 0, h) @ R("y", 90)) for x in (-B / 2, B / 2 - t)]
            return {"": {"Base plate": ("steel", [base]), "Post": ("steel", [post, cap]), "Crossbar": ("steel", [arm, *ends])}}
        A, B, C, D, dia = self.row(s)
        t = max(10.0, 0.05 * C)
        base = Plate(_rect(-D / 2, -C / 2, D / 2, C / 2, 0.12 * C), 0, t)
        deck = Plate(_rect(-D / 2 + t, -C / 2 + t, D / 2 - t, C / 2 - t, 0.1 * C), t - 0.5, 2.2 * t)
        posts, caps = [], []
        for x in (-B / 2, B / 2):
            posts.append(_rod(dia / 2, 2 * t, A - t, T(x, 0, 0)))
            caps.append(_rod(0.56 * dia, A - t - 0.5, A, T(x, 0, 0)))
        return {"": {"Base plate": ("steel", [base, deck]), "Posts": ("steel", posts), "Caps": ("steel", caps)}}

    def arrows(self, s):
        A = self.row(s)[0]
        return [Arrow("size", (0, 0, A), (0, 0, 1), s["size"], 0.5, "Size")]


class Cleat(Kind):
    """A horn cleat: two horns along x on two legs, a foot with two holes."""
    id, label, set = "cleat", "Mooring cleat", "Ship and quay"
    words = ("horn cleat", "kikker", "klamp", "Klampe")
    start = {"length": 300}
    fields = (Field("length", "Length", 100, 1200, step=10),)
    places = ("face",)
    tries = ("300", "500")

    def notes(self, s):
        return "No maker's table: drawn to our proportions"

    def parts(self, s):
        L = s["length"]
        r = 0.055 * L
        h = 0.22 * L
        foot = Plate(_slot(0.6 * L, 0.2 * L), 0, 0.05 * L, holes=[(x * 0.24 * L, 0, 0.035 * L) for x in (-1, 1)])
        legs = [bar([(x * 0.13 * L, 0, 0.04 * L), (x * 0.13 * L, 0, h)], 0.9 * r) for x in (-1, 1)]
        horns = bar([(-L / 2, 0, h + 0.07 * L), (-0.28 * L, 0, h), (0.28 * L, 0, h), (L / 2, 0, h + 0.07 * L)], r, bend=0.3 * L)
        return {"": {"Foot": ("cast", [foot]), "Horns": ("cast", [*legs[0], *legs[1], *horns])}}

    def arrows(self, s):
        return [Arrow("length", (s["length"] / 2, 0, 0.29 * s["length"]), (1, 0, 0), s["length"], 2.0, "Length")]


# nominal opening: (L1 outside length, B depth, H opening height, H1 outside height)
CLOSED = {100: (170, 60, 76, 141), 150: (250, 90, 110, 205), 200: (340, 120, 150, 280), 250: (434, 160, 200, 372),
          300: (528, 200, 250, 464), 350: (600, 220, 250, 485), 400: (672, 240, 250, 506), 450: (746, 260, 250, 528),
          500: (820, 280, 250, 550)}
# nominal opening A: (L outside length, W depth, B opening height, H outside height)
PANAMA = {125: (285, 160, 90, 250), 160: (360, 200, 115, 316), 200: (450, 250, 140, 390), 250: (550, 300, 180, 480),
          320: (680, 360, 225, 586), 400: (840, 440, 270, 710), 500: (1020, 520, 320, 840), 600: (1300, 700, 400, 1100)}


class Chock(_Sized):
    """A cast frame a mooring line runs through, the opening along y."""
    id, label, set = "chock", "Chock", "Ship and quay"
    words = ("panama chock", "closed chock", "fairlead", "kluis", "verhaalkluis", "Klüse", "Lippklampe")
    start = {"size": 250, "style": "closed"}
    fields = (Field("size", "Opening", 100, 600, unit="", whole=True),
              Field("style", "Kind", unit="", choices=(("closed", "Closed chock"), ("panama", "Panama chock"))))
    places = ("face",)
    tries = ("250", "400")
    prefix = "Opening"

    def rows_of(self, s):
        return PANAMA if s["style"] == "panama" else CLOSED

    def read(self, text, s):
        low = str(text).lower()
        style = "panama" if "panama" in low else "closed" if "closed" in low else s["style"]
        return super().read(text, self.settle({**s, "style": style}).s)

    def fix(self, s):
        rows = self.rows_of(s)
        lo, hi = min(rows), max(rows)
        if not lo <= s["size"] <= hi:
            n = min(max(s["size"], lo), hi)
            return Typed({**s, "size": n}, f"Opening {num(n)} is the {'least' if n > s['size'] else 'most'} there is")
        return Typed(s)

    def parts(self, s):
        A, (L1, B, H, H1) = s["size"], self.row(s)
        t = max(6.0, 0.08 * B)
        top = [line((-L1 / 2, 0), (L1 / 2, 0)), line((L1 / 2, 0), (L1 / 2, H1 - 0.35 * H1)),
               arc((L1 / 2 - 0.35 * H1, H1 - 0.35 * H1), 0.35 * H1, 0, 90), line((L1 / 2 - 0.35 * H1, H1), (-L1 / 2 + 0.35 * H1, H1)),
               arc((-L1 / 2 + 0.35 * H1, H1 - 0.35 * H1), 0.35 * H1, 90, 180), line((-L1 / 2, H1 - 0.35 * H1), (-L1 / 2, 0))]
        body = _upright(top, B, inner=[_slot(A, H, 0, H1 / 2)])
        foot = Plate(_rect(-L1 / 2 - t, -0.62 * B, L1 / 2 + t, 0.62 * B, t), 0, t)
        return {"": {"Chock": ("cast", [body]), "Foot plate": ("steel", [foot])}}

    def arrows(self, s):
        H1 = self.row(s)[3]
        return [Arrow("size", (s["size"] / 2, 0, H1 / 2), (1, 0, 0), s["size"], 2.0, "Opening")]


# nominal Ø at the waist: (D1 base Ø, H)
ROLLERS = {100: (160, 128), 150: (240, 211), 200: (310, 251), 250: (380, 298), 300: (440, 321), 350: (500, 346),
           400: (560, 371), 450: (620, 394)}


class RollerFairlead(_Sized):
    """A row of rollers along x on one base: each turns about its own upright pin."""
    id, label, set = "roller_fairlead", "Roller fairlead", "Ship and quay"
    words = ("fairlead", "warping roller", "rol", "verhaalrol", "Rollenklüse")
    start = {"size": 200, "count": 2}
    fields = (Field("size", "Roller", 100, 450, unit="", whole=True), Field("count", "Rollers", 2, 4, unit="", whole=True))
    places = ("face",)
    tries = ("200", "300 x 3")
    rows = ROLLERS
    prefix = "Roller"

    def _places(self, s):
        D1 = self.row(s)[0]
        step = 1.08 * D1
        n = int(s["count"])
        return [(i - (n - 1) / 2) * step for i in range(n)]

    def joints(self, s):
        return [Joint(f"roller {i + 1}", f"Roller {i + 1}", (x, 0, 0), (0, 0, 1)) for i, x in enumerate(self._places(s))]

    def parts(self, s):
        dia, (D1, H) = s["size"], self.row(s)
        xs = self._places(s)
        t = max(10.0, 0.07 * D1)
        half = xs[-1] + 0.6 * D1
        base = Plate(_rect(-half, -0.6 * D1, half, 0.6 * D1, 0.1 * D1), 0, t)
        pin = 0.16 * dia
        out = {"": {"Base plate": ("steel", [base]),
                    "Pins": ("machined", [p for x in xs for p in (_rod(pin, t - 1, t + H + 0.04 * H, T(x, 0, 0)),
                                                                   _rod(1.6 * pin, t + 1.02 * H, t + 1.1 * H, T(x, 0, 0)))])}}
        for i, x in enumerate(xs):
            w, f, b = dia / 2, D1 / 2, pin + 1
            prof = poly((b, 0), (f, 0), (f, 0.12 * H), (w, 0.35 * H, 0.2 * H), (w, 0.65 * H, 0.2 * H), (0.82 * f, 0.88 * H),
                        (0.82 * f, H), (b, H))
            out[f"Roller {i + 1}"] = {f"Roller {i + 1}": ("machined", [Turn(prof, m=T(x, 0, t + 1))])}
        return out

    def arrows(self, s):
        return [Arrow("size", (self._places(s)[-1] + s["size"] / 2, 0, self.row(s)[1] / 2), (1, 0, 0), s["size"], 2.0, "Roller")]


# ---- openings ---------------------------------------------------------------------------------------------------------

# opening: (cover length, cover width)  (the sheet's 4 mm plate)
HATCH = {"420x600": (508, 688), "500x500": (588, 588), "600x600": (688, 688), "600x800": (688, 888),
         "800x800": (888, 888), "800x1200": (888, 1288), "1000x1000": (1092, 1092), "1300x1300": (1396, 1396)}


class Hatch(_Listed):
    """A small steel hatch on its coaming: the lid hinged on the side at -y, four clips."""
    id, label, set = "hatch_cover", "Hatch cover", "Ship and quay"
    words = ("hatch", "luik", "luikhoofd", "Luke", "Lukendeckel")
    start = {"opening": "600x600", "coaming": 300}
    fields = (Field("opening", "Opening", choices=_pairs(HATCH, "opening"), unit=""),
              Field("coaming", "Coaming height", 150, 800, step=10))
    places = ("face",)
    tries = ("600 x 600", "800 x 1200")

    def joints(self, s):
        w = float(s["opening"].split("x")[1])
        return [Joint("open", "Lid", (0, -HATCH[s["opening"]][1] / 2 - 4, s["coaming"] + 8), (1, 0, 0), low=0.0, high=110.0)]

    def parts(self, s):
        a, b = (float(v) / 2 for v in s["opening"].split("x"))
        L2, B2 = HATCH[s["opening"]]
        h = s["coaming"]
        coaming = Plate(_rect(-a - 8, -b - 8, a + 8, b + 8, 108), 0, h, inner=[_rect(-a, -b, a, b, 100)])
        lid = Plate(_rect(-L2 / 2, -B2 / 2, L2 / 2, B2 / 2, 140), h + 6, h + 10)
        rim = Plate(_rect(-L2 / 2 + 4, -B2 / 2 + 4, L2 / 2 - 4, B2 / 2 - 4, 136), h - 25, h + 6.5,
                    inner=[_rect(-a - 16, -b - 16, a + 16, b + 16, 112)])
        ribs = [bar([(-0.7 * a, -0.7 * b, h + 16), (0.7 * a, 0.7 * b, h + 16)], 8),
                bar([(-0.7 * a, 0.7 * b, h + 17), (0.7 * a, -0.7 * b, h + 17)], 8)]
        hinges = [_rod(14, -35, 35, T(x, -B2 / 2 - 4, h + 8) @ R("y", 90)) for x in (-0.55 * a, 0.55 * a)]
        clips = [Plate(_slot(26, 70), h - 45, h + 24, m=T(x, y, 0)) for x, y in
                 ((-0.5 * a, B2 / 2 + 16), (0.5 * a, B2 / 2 + 16))] + [
                 Plate(_slot(70, 26), h - 45, h + 24, m=T(x, 0, 0)) for x in (-L2 / 2 - 16, L2 / 2 + 16)]
        return {"": {"Coaming": ("steel", [coaming]), "Clips": ("galvanised", clips)},
                "Lid": {"Lid": ("steel", [lid, rim, *ribs[0], *ribs[1]]), "Hinges": ("machined", hinges)}}

    def arrows(self, s):
        return [Arrow("coaming", (0, float(s["opening"].split("x")[1]) / 2, s["coaming"]), (0, 0, 1), s["coaming"], 1.0, "Coaming")]


DOORS = ("1000x500", "1200x600", "1400x600", "1400x750", "1400x900", "1600x600", "1600x750", "1600x900")


class Door(_Listed):
    """A weathertight steel door in a bulkhead: x across, y up, z out of the bulkhead; y = 0 is the bottom of the wall
    opening. The leaf swings out about the hinge at -x."""
    id, label, set = "weathertight_door", "Weathertight door", "Ship and quay"
    words = ("door", "watertight door", "deur", "waterdichte deur", "Tür", "Schott")
    start = {"opening": "1400x750"}
    fields = (Field("opening", "Doorway", choices=_pairs(DOORS, "doorway (height x width)"), unit=""),)
    places = ("face",)
    tries = ("1400 x 750", "1600 x 900")

    def _size(self, s):
        H, W = (float(v) for v in s["opening"].split("x"))
        return H, W

    def notes(self, s):
        return "Weathertight (not watertight)"

    def joints(self, s):
        H, W = self._size(s)
        return [Joint("open", "Leaf", (-(W + 55) / 2 - 22, (H + 100) / 2, 52), (0, -1, 0), low=0.0, high=120.0)]

    def parts(self, s):
        H, W = self._size(s)
        mid = (H + 100) / 2
        outer = _rect(-(W + 100) / 2 - 63, mid - (H + 100) / 2 - 63, (W + 100) / 2 + 63, mid + (H + 100) / 2 + 63, 143)
        frame = Plate(outer, 0, 10, inner=[_rect(-W / 2, mid - H / 2, W / 2, mid + H / 2, 80)])
        sill = Plate(_rect(-W / 2 - 40, mid - H / 2 - 40, W / 2 + 40, mid + H / 2 + 40, 120), 8, 40,
                     inner=[_rect(-W / 2, mid - H / 2, W / 2, mid + H / 2, 80)])
        lw, lh = (W + 55) / 2, (H + 55) / 2
        leaf = Plate(_rect(-lw, mid - lh, lw, mid + lh, 108), 41, 47)
        stiff = [Plate(_rect(-lw + 90, mid + y - 18, lw - 90, mid + y + 18, 8), 46, 71) for y in (-lh / 3, lh / 3)]
        n = 2 if H <= 1200 else 3
        ys = [mid - lh + (2 * lh) * (k + 1) / (n + 1) for k in range(n)]
        dogs = []
        for y in ys:
            dogs += [_rod(14, 30, 72, T(lw - 35, y, 0)), Plate(_slot(150, 26, lw - 80, y), 71, 83)]
        hinges = [_rod(18, -60, 60, T(-lw - 22, y, 52) @ R("x", 90)) for y in (mid - lh * 0.65, mid + lh * 0.65)]
        straps = [Plate(_rect(-lw - 22, y - 30, -lw + 70, y + 30, 6), 46, 56) for y in (mid - lh * 0.65, mid + lh * 0.65)]
        return {"": {"Frame": ("steel", [frame, sill])},
                "Leaf": {"Leaf": ("steel", [leaf, *stiff]), "Handles": ("galvanised", dogs), "Hinges": ("machined", hinges + straps)}}


# nominal opening: (L1 bolt line, L2 outside, B1 bolt line, B2 outside, bolts M20)
MANHOLES = {"450x350": (570, 620, 470, 520, 16), "600x400": (720, 770, 520, 570, 20), "800x400": (930, 980, 530, 580, 24),
            "800x600": (930, 970, 720, 770, 26)}


class Manhole(_Listed):
    """A sunk manhole cover: the deck is z = 0, the coaming and the cover below it, x the long way."""
    id, label, set = "manhole", "Manhole cover", "Ship and quay"
    words = ("manhole", "tank cover", "mangat", "Mannloch")
    start = {"opening": "600x400"}
    fields = (Field("opening", "Opening", choices=_pairs(MANHOLES, "opening"), unit=""),)
    places = ("face",)
    tries = ("600 x 400", "800 x 600")

    def parts(self, s):
        L, B = (float(v) for v in s["opening"].split("x"))
        L1, L2, B1, B2, n = MANHOLES[s["opening"]]
        ring_ = Plate(_slot(L2, B2), 0, 14, inner=[_slot(L + 14, B + 14)])
        cover = Plate(_slot(L2 - 8, B2 - 8), 13, 27)
        grips = [bar([(x, -45, 26), (x, -45, 55), (x, 45, 55), (x, 45, 26)], 8, bend=14) for x in (-0.22 * L, 0.22 * L)]
        # the bolt line: round ends, the bolts spread evenly along it
        a, r = (L1 - B1) / 2, B1 / 2
        total = 4 * a + 2 * math.pi * r
        pts = []
        for i in range(n):
            u = total * (i + 0.5) / n
            if u < 2 * a:
                pts.append((-a + u, -r))
            elif u < 2 * a + math.pi * r:
                q = (u - 2 * a) / r - math.pi / 2
                pts.append((a + r * math.cos(q), r * math.sin(q)))
            elif u < 4 * a + math.pi * r:
                pts.append((a - (u - 2 * a - math.pi * r), r))
            else:
                q = (u - 4 * a - math.pi * r) / r + math.pi / 2
                pts.append((-a + r * math.cos(q), r * math.sin(q)))
        bolts = Copies(nut_on(20, 27, under=20), [T(x, y, 0) for x, y in pts])
        return {"": {"Coaming ring": ("steel", [ring_]), "Cover": ("steel", [cover, *grips[0], *grips[1]]),
                     "Bolts": ("bolts", [bolts])}}


# DN: (cap Ø, cap height)
VENTS = {250: (440, 220), 300: (530, 265), 350: (620, 310), 400: (710, 345), 450: (800, 375), 500: (890, 405),
         550: (980, 435), 600: (1050, 470), 650: (1160, 500), 700: (1240, 520), 750: (1320, 540), 800: (1410, 560),
         850: (1500, 580), 900: (1580, 600), 950: (1670, 620), 1000: (1760, 640), 1100: (1930, 680), 1200: (2100, 720),
         1300: (2270, 760), 1400: (2440, 800)}


class Ventilator(_Sized):
    """A mushroom ventilator: a coaming pipe, the cap over it; "Make it turn" lifts the cap open."""
    id, label, set = "mushroom_vent", "Mushroom ventilator", "Ship and quay"
    words = ("ventilator", "vent", "air pipe head", "luchtkoker", "paddenstoel", "Lüfter", "Pilzlüfter")
    start = {"size": 400, "coaming": 900}
    fields = (Field("size", "DN", 250, 1400, unit="", whole=True, table=tuple(VENTS)),
              Field("coaming", "Coaming height", 300, 2000, step=10))
    places = ("face",)
    tries = ("DN 400", "DN 600 x 900")
    rows = VENTS
    prefix = "DN"

    def joints(self, s):
        return [Joint("open", "Cap", (0, 0, s["coaming"]), (0, 0, 1), type="SLIDE", low=0.0, high=round(0.2 * s["size"], 1))]

    def parts(self, s):
        dn, (D1, H), h = s["size"], self.row(s), s["coaming"]
        r, t = dn / 2, max(5.0, 0.012 * dn)
        pipe = _tube(r - t, r, 0, h)
        flange = _tube(r - 1, r + 6 * t, 0, 2 * t)
        R1, z0 = D1 / 2, h - 0.35 * H
        rim = poly((R1 - t, z0), (R1, z0), (R1, z0 + 0.75 * H), (R1 - t, z0 + 0.75 * H))
        roof = poly((0, z0 + 0.72 * H), (R1, z0 + 0.72 * H), (R1, z0 + 0.75 * H), (0.2 * R1, z0 + H), (0, z0 + H))
        stem = _rod(0.035 * dn, 0.45 * h, z0 + 0.74 * H)
        wheel = [_tube(0.2 * dn, 0.2 * dn + 2.5 * t, 0.45 * h - 2 * t, 0.45 * h)]
        spokes = [Plate(_slot(0.4 * dn + 2 * t, 2 * t), 0.45 * h - 1.6 * t, 0.45 * h - 0.4 * t, m=R("z", a)) for a in (0, 90)]
        guide = Plate(_slot(2 * r - t, 0.08 * dn), h - 4 * t, h - 2 * t, holes=[(0, 0, 0.037 * dn)])
        return {"": {"Coaming": ("steel", [pipe, flange]), "Guide": ("steel", [guide])},
                "Cap": {"Cap": ("steel", [Turn(rim), Turn(roof)]), "Stem": ("machined", [stem, *wheel, *spokes])}}

    def arrows(self, s):
        dn, H, h = s["size"], self.row(s)[1], s["coaming"]
        return [Arrow("size", (dn / 2, 0, h / 2), (1, 0, 0), dn, 2.0, "DN"), Arrow("coaming", (0, 0, h + 0.65 * H), (0, 0, 1), h, 1.0,
                                                                              "Coaming")]


# ---- fenders ----------------------------------------------------------------------------------------------------------

# outside Ø: inside Ø
ROUND = {150: (75,), 200: (100,), 250: (125,), 300: (150,), 400: (200,), 500: (250,), 600: (300,), 700: (350,), 800: (400,),
         900: (450,), 1000: (500,), 1100: (550,), 1200: (600,), 1400: (700,), 1600: (800,)}


def _length_arrow(s, z):
    return Arrow("length", (s["length"] / 2, 0, z), (1, 0, 0), s["length"], 2.0, "Length")


class CylinderFender(_Sized):
    id, label, set = "fender_cylinder", "Cylinder fender", "Ship and quay"
    words = ("fender", "rubber fender", "stootwil", "wrijfhout", "Fender", "Y type")
    start = {"size": 300, "length": 1500}
    fields = (Field("size", "Outside Ø", 150, 1600, unit="", whole=True, table=tuple(ROUND)),
              Field("length", "Length", 550, 5500, step=50))
    places = ("face",)
    tries = ("300 x 1500", "600 x 2000")
    rows = ROUND
    prefix = "Ø"

    def parts(self, s):
        od, (idia,), L = s["size"], self.row(s), s["length"]
        body = _tube(idia / 2, od / 2, -L / 2, L / 2, T(0, 0, od / 2) @ R("y", 90))
        chain = _rod(0.06 * idia, -L / 2 - 60, L / 2 + 60, T(0, 0, od / 2 - idia / 2 + 0.06 * idia + 1) @ R("y", 90))
        return {"": {"Fender": ("rubber", [body]), "Chain bar": ("galvanised", [chain])}}

    def arrows(self, s):
        return [_length_arrow(s, s["size"] / 2), Arrow("size", (0, 0, s["size"]), (0, 0, 1), s["size"], 1.0, "Outside Ø")]


# nominal (base B, +0.1 for the flat form of a width that has two heights): (B, H, bore b, bore h)
DSHAPES = {"100x100": (50, 50), "150x150": (75, 75), "200x150": (100, 80), "200x200": (100, 100), "250x200": (125, 100),
           "250x250": (125, 125), "300x300": (150, 150), "350x350": (175, 175), "380x380": (190, 190), "400x300": (175, 150),
           "400x400": (200, 200), "500x500": (250, 250)}


def _d(w, h):
    """A D outline on y = 0: straight sides, a half round top (flattened when the height is less than half the width)."""
    r = min(w / 2, h)
    if r < h - 1e-6 or w / 2 <= h:
        z = h - w / 2
        if z > 1e-6:
            return [line((-w / 2, 0), (w / 2, 0)), line((w / 2, 0), (w / 2, z)), arc((0, z), w / 2, 0, 180), line((-w / 2, z), (-w / 2, 0))]
        return [line((-w / 2, 0), (w / 2, 0)), arc((0, 0), w / 2, 0, 180)]
    return poly((-w / 2, 0), (w / 2, 0), (w / 2, h, r), (-w / 2, h, r))


class DFender(_Listed):
    id, label, set = "fender_d", "D fender", "Ship and quay"
    words = ("fender", "D type", "rubber profile", "D profiel", "wrijfrubber", "Fenderprofil")
    start = {"opening": "200x200", "length": 2000}
    fields = (Field("opening", "Section", choices=_pairs(DSHAPES, "(base x height)"), unit=""),
              Field("length", "Length", 200, 12000, step=50))
    places = ("face",)
    tries = ("200 x 200 x 2000", "300 x 300")

    def parts(self, s):
        B, H = (float(v) for v in s["opening"].split("x"))
        bw, bh = DSHAPES[s["opening"]]
        L = s["length"]
        along = R("z", 90) @ R("x", 90)
        wall = (H - bh) * 0.5
        bore = [line((-bw / 2, wall), (bw / 2, wall))]
        z = bh - bw / 2
        if z > 1e-6:
            bore += [line((bw / 2, wall), (bw / 2, wall + z)), arc((0, wall + z), bw / 2, 0, 180), line((-bw / 2, wall + z), (-bw / 2, wall))]
        else:
            r = min(bh, bw / 2) * 0.999
            bore = poly((-bw / 2, wall), (bw / 2, wall), (bw / 2, wall + bh, r), (-bw / 2, wall + bh, r))
        body = Plate(_d(B, H), -L / 2, L / 2, inner=[bore], m=along)
        return {"": {"Fender": ("rubber", [body])}}

    def arrows(self, s):
        return [_length_arrow(s, float(s["opening"].split("x")[1]) / 2)]


# H: (B base Ø, C bolt circle, D top Ø, E top bolt circle, bolts, bolt size)
CONES = {600: (900, 810, 510, 390, 6, 24), 700: (1050, 945, 595, 455, 6, 30), 800: (1200, 1080, 680, 520, 6, 36),
         900: (1350, 1215, 765, 585, 6, 36), 1000: (1500, 1350, 850, 650, 6, 42), 1100: (1650, 1485, 935, 715, 6, 42),
         1150: (1725, 1550, 998, 750, 6, 42), 1200: (1800, 1620, 1020, 780, 8, 42), 1300: (1950, 1755, 1105, 845, 8, 48),
         1400: (2100, 1890, 1190, 930, 8, 48), 1600: (2400, 2158, 1360, 1040, 8, 48), 1800: (2700, 2428, 1580, 1170, 10, 56)}


class ConeFender(_Sized):
    """A cone fender on a quay wall: z out of the wall, a steel plate is not part of it."""
    id, label, set = "fender_cone", "Cone fender", "Ship and quay"
    words = ("fender", "cell fender", "super cone", "kegelfender", "Kegelfender")
    start = {"size": 900}
    fields = (Field("size", "Height", 600, 1800, unit="", whole=True, table=tuple(CONES)),)
    places = ("face",)
    tries = ("900", "1200")
    rows = CONES
    prefix = "Height"

    def parts(self, s):
        H = s["size"]
        B, C, D, E, n, m = self.row(s)
        n, m = int(round(n)), min(int(round(m)), 56)
        ft = 0.07 * H
        bore = 0.55 * E / 2
        body = Turn(poly((bore, 0), (0.46 * C - m, 0), (0.46 * C - m, ft), (D / 2, H), (bore, H)))
        flange = Turn(poly((0.4 * C - m, 0), (B / 2, 0), (B / 2, ft), (0.4 * C - m, ft)))
        bolts = Copies(nut_on(m, ft, under=m), ring(n, C / 2, 0))
        return {"": {"Fender": ("rubber", [body, flange]), "Bolts": ("bolts", [bolts])}}

    def arrows(self, s):
        return [Arrow("size", (0, 0, s["size"]), (0, 0, 1), s["size"], 1.0, "Height")]


# ---- containers -------------------------------------------------------------------------------------------------------

def _opening():
    """The top opening of a corner fitting: 63.5 across, its ends on a circle of Ø 124.5, the long way along x."""
    r, h = 62.25, 31.75
    a = math.degrees(math.asin(h / r))
    x = r * math.cos(math.radians(a))
    return [line((-x, -h), (x, -h)), arc((0, 0), r, -a, a), line((x, h), (-x, h)), arc((0, 0), r, 180 - a, 180 + a)]


class CornerCasting(Kind):
    """A container corner fitting (a top one): x the 178 side, y the 162 side, the opening in its top face at +z; the
    side holes in the faces at -x and -y."""
    id, label, set = "corner_casting", "Container corner fitting", "Ship and quay"
    words = ("corner casting", "ISO 1161", "hoekstuk", "Eckbeschlag", "container")
    start = {"bottom": False}
    fields = (Field("bottom", "Upside down (a bottom fitting)", unit=""),)
    places = ("face",)
    tries = ("top", "bottom")

    def read(self, text, s):
        low = str(text).lower()
        b = True if "bottom" in low else False if "top" in low else None
        return Typed(s, self.hint()) if b is None else Typed(self.settle({**s, "bottom": b}).s)

    def text(self, s):
        return "bottom" if s["bottom"] else "top"

    def parts(self, s):
        m = T(0, 0, 118) @ R("x", 180) if s["bottom"] else T()
        x, y = 89.0, 81.0
        face = Plate(_rect(-x, -y, x, y, 8), 89.5, 118, inner=[_opening()], m=m)
        floor = Plate(_rect(-x, -y, x, y, 8), 0, 9, m=m)
        side = Plate(_rect(-y, 8, y, 90), -x, -x + 9, inner=[_slot(51, 70, 0, 49)], m=m @ R("z", 90) @ R("x", 90))
        front = Plate(_rect(-x + 8, 8, x - 8, 90), y - 9, y, inner=[_slot(51, 70, 0, 49)], m=m @ R("x", 90))
        back = Plate(_rect(-x + 8, 8, x - 8, 90), -y, -y + 9, m=m @ R("x", 90))
        other = Plate(_rect(-y + 8, 8, y - 8, 90), x - 9, x, m=m @ R("z", 90) @ R("x", 90))
        return {"": {"Fitting": ("cast", [face, floor, side, front, back, other])}}


class TwistLock(Kind):
    """A twist lock between two corner fittings: a cone below, the body, a head that turns a quarter to lock."""
    id, label, set = "twist_lock", "Twist lock", "Ship and quay"
    words = ("twistlock", "container lock", "draaislot", "Twistlock", "Drehverschluss")
    start = {"handle": "right"}
    fields = (Field("handle", "Handle", unit="", choices=(("right", "On the +x side"), ("left", "On the -x side"))),)
    places = ("face",)
    tries = ("right", "left")

    def read(self, text, s):
        low = str(text).lower()
        h = "left" if "left" in low else "right" if "right" in low else None
        return Typed(s, self.hint()) if h is None else Typed({**s, "handle": h})

    def text(self, s):
        return s["handle"]

    def notes(self, s):
        return "Drawn to fit the corner fitting; no load is worked out"

    def joints(self, s):
        return [Joint("lock", "Head", (0, 0, 60), (0, 0, 1), low=0.0, high=90.0)]

    def parts(self, s):
        cone = Turn(poly((0, 0), (20, 0), (30, 24), (30, 26), (0, 26)))
        lower = Plate(_slot(100, 56), 4, 28)
        body = Plate(_slot(190, 100), 27, 60, holes=[(0, 0, 17)])
        side = 1 if s["handle"] == "right" else -1
        grip = bar([(side * 80, 0, 43), (side * 140, 0, 43)], 8)
        knob = _rod(16, side * 138, side * 160, T(0, 0, 43) @ R("y", 90))
        spindle = _rod(16.5, 28, 90)
        head = [Plate(_slot(110, 56), 90, 104), Turn(poly((0, 103), (27, 103), (10, 124), (0, 124)))]
        return {"": {"Lower cone": ("galvanised", [cone, lower]), "Body": ("galvanised", [body]),
                     "Handle": ("cast", [*grip, knob])},
                "Head": {"Head": ("machined", [spindle, *head])}}


class SeaPlate(Kind):
    """A doubler plate welded on the deck, holes for the welds in it: its underside on the deck."""
    id, label, set = "sea_plate", "Sea-fastening plate", "Ship and quay"
    words = ("doubler", "doubler plate", "weld plate", "deck plate", "zeevast", "lasplaat", "Laschplatte", "Dopplung")
    start = {"length": 500, "width": 300, "thick": 20}
    fields = (Field("length", "Length", 80, 3000, step=10), Field("width", "Width", 80, 2000, step=10),
              Field("thick", "Thickness", 5, 80, step=1))
    places = ("face",)
    tries = ("500 x 300 x 20", "800 x 400 x 30")

    def parts(self, s):
        a, b, t = s["length"] / 2, s["width"] / 2, s["thick"]
        e = min(a, b)
        c = 0.15 * e
        outline = poly((-a, -b, c), (a, -b, c), (a, b, c), (-a, b, c))
        hole = min(25.0, 0.18 * e)
        xs, ys = a - 3 * hole, b - 3 * hole
        holes = [(x * xs, y * ys, hole) for x in (-1, 1) for y in (-1, 1)] if min(xs, ys) > 1.5 * hole else []
        return {"": {"Plate": ("steel", [Plate(outline, 0, t, holes=holes)])}}

    def arrows(self, s):
        return [Arrow("length", (s["length"] / 2, 0, s["thick"]), (1, 0, 0), s["length"], 2.0, "Length"),
                Arrow("width", (0, s["width"] / 2, s["thick"]), (0, 1, 0), s["width"], 2.0, "Width"),
                Arrow("thick", (0, 0, s["thick"]), (0, 0, 1), s["thick"], 1.0, "Thickness")]


class Stopper(Kind):
    """A block that keeps cargo from sliding: a face plate across +x, two brackets behind it, on a base plate."""
    id, label, set = "stopper", "Sea-fastening stopper", "Ship and quay"
    words = ("stopper", "cargo stopper", "end stopper", "stootblok", "aanslag", "Stopper", "Anschlag")
    start = {"width": 250, "height": 200, "depth": 250, "thick": 20}
    fields = (Field("width", "Width", 80, 1500, step=10), Field("height", "Height", 60, 1000, step=10),
              Field("depth", "Depth", 80, 1500, step=10), Field("thick", "Plate", 6, 60, step=1))
    places = ("face",)
    tries = ("250 x 200 x 250 x 20", "400 x 300")

    def fix(self, s):
        o, notes = dict(s), []
        most = int(min(o["width"] / 6, o["height"] / 4, o["depth"] / 4))
        if o["thick"] > max(6, most):
            o["thick"] = max(6, most)
            notes.append(f"Plate: held at {num(o['thick'])} mm, the most in a stopper this small")
        return Typed(o, say(*notes))

    def parts(self, s):
        w, h, d, t = s["width"], s["height"], s["depth"], s["thick"]
        base = Plate(poly((-d / 2, -w / 2), (d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2)), 0, t)
        face = Plate(poly((d / 2 - 2 * t, -w / 2), (d / 2 - t, -w / 2), (d / 2 - t, w / 2), (d / 2 - 2 * t, w / 2)), t, t + h)
        x0, x1 = -d / 2 + t, d / 2 - 2 * t
        gusset = poly((x0, t), (x1, t), (x1, t + 0.9 * h), (x1 - 0.15 * (x1 - x0), t + 0.9 * h), (x0, t + 0.15 * h))
        sides = [_upright(gusset, t, y) for y in (-w / 2 + 1.5 * t, w / 2 - 1.5 * t)]
        return {"": {"Base plate": ("steel", [base]), "Face plate": ("steel", [face]), "Brackets": ("steel", sides)}}

    def arrows(self, s):
        return [Arrow("width", (0, s["width"] / 2, s["thick"]), (0, 1, 0), s["width"], 2.0, "Width"),
                Arrow("height", (s["depth"] / 2 - 1.5 * s["thick"], 0, s["thick"] + s["height"]), (0, 0, 1), s["height"], 1.0,
                      "Height"),
                Arrow("depth", (s["depth"] / 2, 0, s["thick"] / 2), (1, 0, 0), s["depth"], 2.0, "Depth")]


class DeckPadeye(Kind):
    """A lug welded on a deck: an eye plate with a round top, the hole along y, a cheek plate on each side."""
    id, label, set = "deck_padeye", "Deck padeye", "Ship and quay"
    words = ("padeye", "pad eye", "lashing eye", "lug", "hijsoog", "sjoroog", "Augplatte", "Anschlagauge")
    start = {"hole": 45, "height": 150, "thick": 25, "base": 220}
    fields = (Field("hole", "Hole", 12, 250, step=1), Field("height", "Hole height", 30, 800, step=5,
                                                           tip="From the deck to the middle of the hole"),
              Field("thick", "Plate", 6, 120, step=1), Field("base", "Foot length", 40, 1200, step=10))
    places = ("face",)
    tries = ("45 x 150 x 25", "65 x 200 x 35 x 300")
    looks = {}

    def fix(self, s):
        o, notes = dict(s), []
        least = round(1.1 * o["hole"], 1)
        if o["height"] < least:
            o["height"] = least
            notes.append(f"Hole height: held at {num(o['height'])} mm, so the hole clears the deck")
        least = round(2.2 * o["hole"], 1)
        if o["base"] < least:
            o["base"] = least
            notes.append(f"Foot length: held at {num(o['base'])} mm, so there is steel round the hole")
        return Typed(o, say(*notes))

    def notes(self, s):
        return "Steel only: no safe load is worked out"

    def parts(self, s):
        hole, h, t, b = s["hole"], s["height"], s["thick"], s["base"] / 2
        r = 1.05 * hole                                                  # the eye's radius round its hole
        top = [line((-b, 0), (b, 0)), line((b, 0), (r, h)), arc((0, h), r, 0, 180), line((-r, h), (-b, 0))]
        eye = _upright(top, t, holes=[(0, h, hole / 2)])
        cheeks = [_upright(circle(0.92 * r, (0, h)), 0.3 * t, y * 0.65 * t, holes=[(0, h, hole / 2)]) for y in (-1, 1)]
        return {"": {"Eye plate": ("steel", [eye]), "Cheek plates": ("steel", cheeks)}}

    def arrows(self, s):
        return [Arrow("height", (0, 0, s["height"]), (0, 0, 1), s["height"], 1.0, "Hole height"),
                Arrow("base", (s["base"] / 2, 0, 0), (1, 0, 0), s["base"], 2.0, "Foot length")]


class HullRungs(Kind):
    """Rungs welded to a hull: each a bent round bar standing off the plate. The plate is z = 0, z comes out of it and
    y goes up the ladder; the first rung is at y = 0."""
    id, label, set = "hull_rungs", "Ladder rungs for a hull", "Ship and quay"
    words = ("rungs", "step irons", "ladder", "climbing", "sporten", "klimbeugels", "Steigeisen", "Sprossen")
    start = {"count": 8, "width": 450, "spacing": 300, "standoff": 150, "bar": 25}
    fields = (Field("count", "Rungs", 1, 60, unit="", whole=True), Field("width", "Width", 400, 800, step=10),
              Field("spacing", "Spacing", 200, 350, step=5), Field("standoff", "From the plate", 100, 300, step=5),
              Field("bar", "Bar", 16, 40, step=1))
    places = ("face",)
    tries = ("8 x 450 x 300", "12 x 500")

    def parts(self, s):
        w, out, d = s["width"] / 2, s["standoff"], s["bar"]
        one = bar([(-w, 0, -2), (-w, 0, out), (w, 0, out), (w, 0, -2)], d / 2, bend=1.6 * d, sides=16)
        many = Copies(one, [T(0, k * s["spacing"], 0) for k in range(int(s["count"]))])
        return {"": {"Rungs": ("galvanised", [many])}}

    def arrows(self, s):
        top = (s["count"] - 1) * s["spacing"]
        return [Arrow("width", (s["width"] / 2, 0, s["standoff"]), (1, 0, 0), s["width"], 2.0, "Width"),
                Arrow("standoff", (0, 0, s["standoff"]), (0, 0, 1), s["standoff"], 1.0, "From the plate"),
                Arrow("spacing", (0, s["spacing"], s["standoff"]), (0, 1, 0), s["spacing"], 1.0, "Spacing")]


KINDS = (Bollard(), Cleat(), Chock(), RollerFairlead(), Hatch(), Door(), Manhole(), Ventilator(), HullRungs(), CylinderFender(),
         DFender(), ConeFender(), CornerCasting(), TwistLock(), SeaPlate(), Stopper(), DeckPadeye())
