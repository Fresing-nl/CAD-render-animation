"""A modular transporter put together (task 0889a; no Blender): its choices, what fits, and which shape stands where.

``FRAME.layout(sp)`` -> ``Layout``: ``lines`` (every pair with its number, place and angle), ``grid()`` (where a load may stand), ``eyes()`` (where chains go),
``pieces()`` (the shapes), ``pose()`` (for one in parts). How to use it: ``tasks/0889/SPMT-API.md``; the sizes: ``spmt.py``; the shapes: ``heavy_parts/``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from . import kit, spmt
from .modular import Clash, Frame, Module, Shelf, Turned, first, joined, plain_number, values
from .spec import Design, Field, Number, Option, Several, Size, entry
from .spmt import MODULES, SAID, TYPES

# triangles: close, near, light. A line = its share of the bed + two wheel pairs: 25,000 / 4,000 / 300
BUDGET = {**{f"bed{n}": (2400 + 6700 * n, 500 + 1100 * n, 130) for n in MODULES}, **{f"half{n}": (3000 + 3000 * n, 400 + 500 * n, 44 + 20 * n) for n in MODULES},
          "pair": (8950, 1350, 138), "pair4": (11500, 1850, 138), "spacer": (16000, 2400, 160), "pack": (30000, 7000, 800), "mark": (3000, 320, 160)}
FAR = {**{f"bed{n}": 24 for n in MODULES}, **{f"half{n}": 12 for n in MODULES}, "pair": 12, "pair4": 12, "spacer": 24, "pack": 12, "mark": 0, "most": 20000}
PACKS = {"big": ("Large, for 25 lines", 4.73, 25, 7.9), "small": ("Small, for 12 lines", 3.23, 12, 4.6)}      # label, length, lines it drives, tonnes
GROUPS = ("Lines", "Side by side", "Power", "How it stands", "Look")
PACK_HIGH, ON_BED, PLATES = 1.10, .05, .17
PAIR_OF_HALF = .15                      # the half module's pairs stand this far outside its middle (3 m modules, one and a half wide: 4.9 m)
USUAL = {"normal": 6, "light": 3, "heavy": 2, "wide": 3, "wide_single": 2}      # the modules in the user's list, and how often a random one has them
PAIR_TURN = 135.0                       # degrees a wheel pair turns to either side


@dataclass(frozen=True)
class Bed(Module):
    role = "bed"


@dataclass(frozen=True)
class Pair(Module):
    role = "pair"


@dataclass(frozen=True)
class Pack(Module):
    role = "pack"


@dataclass(frozen=True)
class Mark(Module):
    role = "mark"


FACTS = {"type": "which row of spmt.TYPES", "lines": "how many lines the module has", "long": "a spacer's metres", "wear": "new, used, worn", "height": "the bed's top above the ground",
         "driven": "do these wheels drive", "arms": "dark, or same as the bed", "size": "power pack: big or small", "stands": "power pack: at an end, or on the bed", "lit": "power pack: do its lamps work (yes), or are they only drawn (a shape has at most 72)", "n": "a figure 0 … 9", "off": "how far beside the arm's middle it stands", "wide": "metres between two trains"}
SHELF = Shelf(("heavy_parts",), FACTS)


# --------------------------------------------------------------------------------------------- the choices
def _one(i, label, group, *options, shape=True):
    return Field(i, label, tuple(Option(*o) for o in options), shape, group)


_MODULES = Several("modules", "Modules", (*(Option(str(n), f"{n} lines") for n in MODULES), Option("spacer", "Spacer without wheels", 0, (Number("length", "Length", 3.0, 9.0, .5, "m"),))), True, "Lines", most=60)
_HEAD = (_one("type", "Kind of module", "Lines", *((i, TYPES[i].label, w) for i, w in USUAL.items())),
         Number("lines", "Lines in a row", 2, 100, 1, "lines", True, "Lines"), _MODULES)
_BESIDE = _one("trains", "Trains side by side", "Side by side", ("one", "One", 8), ("two", "Two", 4), ("one_half", "One and a half wide", 1), ("three", "Three", 1), ("four", "Four", .5))
_COUPLED = _one("beside", "Coupled or apart", "Side by side", ("coupled", "Coupled", 3), ("apart", "Apart, not coupled", 2))
_GAP = Number("gap", "Between them", .2, 12.0, .1, "m", True, "Side by side")
_POWER = (_one("pack_size", "Size of a power pack", "Power", ("big", PACKS["big"][0], 4), ("small", PACKS["small"][0], 1)), Number("packs", "Power packs for each train", 1, 6, 1, "", True, "Power"),
          _one("pack_at", "Where", "Power", ("rear", "At the rear end", 5), ("front", "At the front end", 2), ("ends", "At both ends", 2), ("bed", "On the bed", 1)))
_WHEELS = _one("wheels", "Wheels", "How it stands", ("straight", "Straight ahead", 6), ("left", "A bend to the left", 1), ("right", "A bend to the right", 1), ("crab", "Slanting, it goes sideways and ahead", 1),
               ("cross", "Crosswise", 1), ("spot", "Turning on the spot", 1))
_RADIUS = Number("radius", "Round a point beside its middle", 3.0, 200.0, .5, "m", True, "How it stands")
_CRAB = Number("crab", "Slant", -85.0, 85.0, 5.0, "degrees", True, "How it stands")
_LOOK = (Several("marks", "Flags, boards and lamps", (Option("numbers", "Numbers on the lines"), Option("flags", "Red flags"), Option("boards", "Marker boards"), Option("beacons", "Beacons"), Option("night", "Lamps along the bed")),
                 True, "Look", most=5),
         _one("arms", "Arms and girder", "Look", ("dark", "Dark grey", 4), ("same", "As the bed", 2)),
         _one("wear", "Bed", "Look", ("new", "As new", 2), ("used", "Used", 5), ("worn", "Worn, bare steel in places", 2)))


@lru_cache(None)
def _height(kind: str) -> Number:
    t = TYPES[kind]
    return Number("height", "Bed height", t.low, t.high, .025, "m", True, "How it stands")


def type_of(sp) -> spmt.Type:
    k = sp.get("type")
    return TYPES.get(k if isinstance(k, str) else "", TYPES["normal"])


def fields(sp: dict) -> tuple:
    many, wheels = sp.get("trains") in ("two", "three", "four"), sp.get("wheels")
    return (*_HEAD, _BESIDE, *((_COUPLED,) if many else ()), *((_GAP,) if many and sp.get("beside") == "apart" else ()), *_POWER, _height(type_of(sp).id), _WHEELS,
            *((_RADIUS,) if wheels in ("left", "right") else (_CRAB,) if wheels == "crab" else ()), *_LOOK)


def split_up(lines: int) -> list:
    """The modules a row of so many lines is usually made of: sixes and fours, the longest first."""
    best = {0: []}
    for n in range(1, lines + 1):
        got = [(len(best[n - m]) + (0 if m in (4, 6) else .6 if m == 5 else .9 if m == 8 else 1.2), [*best[n - m], m]) for m in MODULES if n - m in best]
        if got:
            best[n] = min(got, key=lambda g: (sum(1 if m in (4, 6) else 1.6 if m == 5 else 1.9 if m == 8 else 2.2 for m in g[1]), g[1]))[1]
    return sorted(best[lines], reverse=True)


# --------------------------------------------------------------------------------------------- worked out
@dataclass
class Line:
    """One wheel pair: ``number`` = its line from the front, ``train`` from the left (0, 1 …), ``side`` 1 = left. ``turn`` = degrees to the left."""
    number: int
    train: int
    side: int
    x: float
    y: float
    turn: float
    driven: bool
    half: bool = False

    @property
    def node(self) -> str:
        return f"pair_{self.train + 1}_{self.number}{'h' if self.half else ''}{'L' if self.side > 0 else 'R'}"


def pack_high(kind: str, stands: str = "end") -> float:
    """How high a power pack is: one that hangs at a bed's end stays off the ground when that bed is down."""
    return PACK_HIGH if stands == "bed" else min(PACK_HIGH, round(TYPES[kind].low - .12, 2))


class Layout:
    """One transporter worked out. x = 0 the first line, y = 0 its middle, the ground z = 0."""
    def __init__(self, sp):
        self.sp, self.clashes = sp, []
        for f in fields(sp):
            if not f.takes(sp.get(f.id)) and not (f.sort == "one" and sp.get(f.id) is None):
                from .modular import strange
                self.clash(f"{f.label}: from {f.lo:g} to {f.hi:g} {f.unit}".strip() if f.sort == "number" else f"{f.label}: '{strange(f, sp.get(f.id))}' is not known", f.id)
        said = lambda i, f: (sp.get(i) if f.takes(sp.get(i)) else None) if f.sort != "one" else sp.get(i) if f.takes(sp.get(i)) else first(f)      # noqa: E731
        got = {f.id: said(f.id, f) for f in fields(sp)}
        t = self.t = type_of(sp)
        self.wheels, self.trains_id, self.wear, self.arms = got["wheels"], got["trains"], got["wear"], got["arms"]
        self._rows(got, t), self._beside(got, t)
        self.height = got["height"] if got.get("height") is not None else t.mid
        self._packs(got), self._stand(got, t)
        self.marks = [entry(e)[0] for e in got["marks"]] if got["marks"] is not None else ["numbers"]
        self.empty = round(self.count * t.own + len(self.packs) * PACKS[self.pack_size][3] + sum(r[1] * 1.1 for r in self.row if r[0] == "spacer") * self.many, 1)
        self.most = math.floor(self.count * t.tonnes - self.empty)

    def clash(self, text, *fields_):
        self.clashes.append(Clash(text, fields_))

    # ---- the row of modules, front to back
    def _rows(self, got, t):
        mods, want = got["modules"], got["lines"]
        want = round(want) if want is not None else None
        if mods:
            row = [("spacer", e[1].get("length") or 6.0) if e[0] == "spacer" else ("module", int(e[0])) for e in map(entry, mods)]
            n = sum(q for k, q in row if k == "module")
            if want is not None and n != want:
                self.clash(f"The modules chosen have {n} lines together, not {want}", "lines", "modules")
            if not 2 <= n <= 100:
                self.clash(f"A row has 2 to 100 lines; these modules have {n}", "modules")
            if any(k == "spacer" and (i in (0, len(row) - 1) or row[i + 1][0] == "spacer") for i, (k, _q) in enumerate(row)):
                self.clash("A spacer stands between two modules", "modules")
        else:
            row = [("module", m) for m in split_up(want or 4)]
        x, self.row, self.xs = t.spacing / 2, [], []                                     # (what, lines or metres, x of its front end)
        for k, q in row:
            self.row.append((k, q, round(x, 4)))
            if k == "module":
                self.xs += [(round(x - (i + .5) * t.spacing, 4), i, q) for i in range(q)]
                x -= q * t.spacing
            else:
                x -= q
        self.x1, self.x0, self.lines_long = t.spacing / 2, round(x, 4), len(self.xs)

    def _beside(self, got, t):
        self.apart = got.get("beside") == "apart"
        n = {"two": 2, "three": 3, "four": 4}.get(self.trains_id, 1)
        self.has_half = self.trains_id == "one_half"
        if self.has_half and not t.half:
            self.clash("One and a half wide is made with 3 m wide modules only", "trains", "type")
        gap = (got["gap"] if got.get("gap") is not None else 3.0) if self.apart else t.beside
        self.gap, self.many = round(gap, 3), n
        if self.has_half:                                                                 # the full bed left of the middle, the half one right
            self.ys, self.half_y, self.half_wide = [round((t.width / 2 + .40) / 2, 4)], round(-(t.width / 2 + .40 / 2), 4), t.width / 2
            self.wide = t.width * 1.5 + .40
            self.ys = [round(self.wide / 2 - t.width / 2, 4)]
            self.half_y = round(-self.wide / 2 + t.width / 4, 4)
        else:
            step = t.width + gap
            self.ys = [round(((n - 1) / 2 - k) * step, 4) for k in range(n)]
            self.wide = n * t.width + (n - 1) * gap
        self.count = self.lines_long * (1.5 if self.has_half else n)

    def _packs(self, got):
        self.pack_size = got["pack_size"]
        label, long, drives, _tonnes = PACKS[self.pack_size]
        each = self.lines_long * (1.5 if self.has_half else 1)
        need = math.ceil(each / drives - 1e-6)
        n = got["packs"] if got["packs"] is not None else max(need, 2 if got["pack_at"] == "ends" else 1)
        n = round(n)
        self.packs_each = n
        if n < need:
            self.clash(f"{n} power pack{'s' if n > 1 else ''} of this size drive{'s' if n == 1 else ''} {n * drives} lines; {each:g} lines need {need}", "packs", "lines", "pack_size", "modules")
        if got["pack_at"] == "ends" and n < 2:
            self.clash("Power packs at both ends: that takes at least two for each train", "pack_at", "packs")
        where = {"rear": ["rear"], "front": ["front"], "ends": ["rear", "front"], "bed": []}[got["pack_at"]]
        if n > len(where) and where and got["pack_at"] != "ends":
            where = [*where, "front" if where == ["rear"] else "rear"]
        where, on = where[:n], max(0, n - len(where))
        room = self.x1 - self.x0
        if on * (long + .3) > room + 1e-6:
            self.clash(f"{f'Of the {n} power packs {len(where)} can hang at the ends; ' if where else ''}{on} power pack{'s' if on > 1 else ''} on the bed need{'s' if on == 1 else ''} {on * (long + .3):.1f} m; the bed is {room:.1f} m long", "packs", "pack_at", "pack_size", "lines", "modules")
            on = int(room / (long + .3))
        self.packs = []                                                                   # (where, x of its coupled end, train)
        for k in range(self.many):
            self.packs += [(w, self.x0 if w == "rear" else self.x1, k) for w in where] + [("bed", round(self.x0 + (long + .3) * (i + 1) - .15, 4), k) for i in range(on)]
        self.on_bed, self.pack_long = on * (long + .3), long

    # ---- where the wheels point
    def _stand(self, got, t):
        self.lines, spots = [], []
        for k, y in enumerate(self.ys):
            for i, (x, a, q) in enumerate(self.xs):
                for s in (1, -1):
                    spots.append((x, y + s * t.pair, s))
                    self.lines.append(Line(i + 1, k, s, x, round(y + s * t.pair, 4), 0.0, q <= 3 and a == 0 or a in ((q - 1) // 2, q // 2) or q == 8 and a in (1, 6)))
        if self.has_half:
            for i, (x, a, q) in enumerate(self.xs):
                y = round(self.half_y - PAIR_OF_HALF, 4)
                spots.append((x, y, -1))
                self.lines.append(Line(i + 1, 0, -1, x, y, 0.0, False, True))
        mid = (round((self.xs[0][0] + self.xs[-1][0]) / 2, 4), 0.0) if self.xs else (0.0, 0.0)
        self.radius = got.get("radius") if got.get("radius") is not None else round(max(self.wide / 2 + 4.0, .9 * (self.x1 - self.x0)), 1)
        self.crab = got.get("crab") if got.get("crab") is not None else 30.0
        self.middle = mid
        for line, d in zip(self.lines, spmt.angles(spots, self.wheels, self.radius, self.crab, mid, self.many > 1 and self.gap < 1.2)):
            line.turn = round(d, 3)
        if self.wheels != "straight":
            self._room_to_turn(t)

    def _room_to_turn(self, t):
        near = {}
        for q in self.lines:
            near.setdefault(round(q.x / 2.4), []).append(q)
        for q in self.lines:
            for c in (0, 1):
                for r in near.get(round(q.x / 2.4) + c, ()):
                    if (r.x, r.y) != (q.x, q.y) and spmt.touch(t, self.height, (q.x, q.y, q.turn), (r.x, r.y, r.turn)):
                        a, b = sorted((q.number, r.number))
                        who = f"lines {a} and {b}" if a != b else f"line {a}"
                        if self.wheels == "spot":
                            self.clash(f"Turning on the spot the wheels of {who} touch at this bed height", "height", "wheels", "trains", "gap", "beside", "lines")
                        elif self.wheels == "crab":
                            self.clash(f"Slanting by {abs(self.crab):g} degrees the wheels of {who} touch at this bed height", "crab", "height", "beside", "gap", "wheels", "trains")
                        elif self.wheels == "cross":
                            self.clash(f"Crosswise the wheels of {who} touch at this bed height", "height", "beside", "gap", "wheels", "trains")
                        else:
                            self.clash(f"In a bend of {self.radius:g} m the wheels of {who} touch: make it wider", "radius", "height", "wheels")
                        return

    # ---- what others ask
    def value(self, name):
        got = {"type": self.t.id, "lines": self.lines_long, "modules": [str(q) if k == "module" else ["spacer", {"length": q}] for k, q, _x in self.row], "trains": self.trains_id,
               "beside": "apart" if self.apart else "coupled", "gap": self.gap, "packs": self.packs_each, "height": self.height, "radius": self.radius, "crab": self.crab, "marks": self.marks}
        return got[name] if name in got else self.sp.get(name)

    def listed(self, name):
        v = self.sp.get(name)
        return list(v) if isinstance(v, (list, tuple)) else self.value(name) if name in ("modules", "marks") else []

    def size(self) -> Size:
        long = [self.pack_long if any(w == e for w, _x, _k in self.packs) else 0.0 for e in ("rear", "front")]
        long = [a or PLATES for a in long]                                       # (the coupling plates stand out)
        roof, tall = ON_BED + PACK_HIGH if self.on_bed else 0.0, .96 if {"flags", "boards"} & set(self.marks) else .35 if self.packs or "beacons" in self.marks else 0.0
        high = self.height + (roof + max(.35, tall) if roof else tall)
        back, half = spmt.swing(self.t, self.height)[1], self.wide / 2 + .13
        for q in self.lines:                                                    # wheels turned across stand out beside the bed
            c, s = math.cos(math.radians(q.turn)), math.sin(math.radians(q.turn))
            half = max(half, abs(q.y + back * s) + self.t.r * abs(s) + self.t.over / 2 * abs(c), abs(q.y + self.t.ahead * s) + .14 * abs(s))
        return Size(self.x0 - long[0], self.x1 + long[1], round(2 * half, 3), high, special=True)

    def waist(self) -> float:
        return -9.0

    def coupling(self) -> dict:
        return {}

    def per_line(self, load: float) -> tuple:
        """(tonnes on each line with this load spread evenly, a sentence that says what that is worth)."""
        got = (self.empty + load) / self.count
        if got <= self.t.tonnes + 1e-6:
            return round(got, 1), f"About {got:.0f} t on each line. {SAID}"
        _l, _m, drives, heavy = PACKS[self.pack_size]
        n = math.ceil(load / (self.t.tonnes - self.t.own))
        while n * (self.t.tonnes - self.t.own) - math.ceil(n / drives) * heavy < load:
            n += 1
        return round(got, 1), f"About {got:.1f} t on each line; more than the {self.t.tonnes:g} t of one line: {n} lines carry it. {SAID}"

    def grid(self) -> list:
        """Where a load may stand: one square per turntable and one per cross beam, {line, train, side, x, y, z, half size, strong}. ``strong`` = right over
        the middle girder's cross beams or a turntable; between them the deck is thin and has openings."""
        t, out = self.t, []
        for q in self.lines:
            out.append({"line": q.number, "train": q.train, "side": q.side, "x": q.x, "y": q.y, "z": self.height, "half": .34, "strong": True, "over": "turntable"})
        for k, y in enumerate(self.ys):
            for kind, n, x in self.row:
                for i in range(1, n) if kind == "module" else ():
                    for s in (1, -1):
                        out.append({"line": self._line_at(x - i * t.spacing), "train": k, "side": s, "x": round(x - i * t.spacing, 4), "y": round(y + s * .7, 4), "z": self.height, "half": .06, "strong": True, "over": "cross beam"})
        if self.has_half:
            for kind, n, x in self.row:
                for i in range(1, n) if kind == "module" else ():
                    out.append({"line": self._line_at(x - i * t.spacing), "train": 0, "side": -1, "x": round(x - i * t.spacing, 4), "y": self.half_y, "z": self.height, "half": .06, "strong": True, "over": "cross beam"})
        return [s for s in out if s["x"] - s["half"] >= self.x0 + self.on_bed - 1e-6]

    def _line_at(self, x):
        return 1 + sum(1 for a, _i, _q in self.xs if a > x + 1e-6)

    def eyes(self) -> list:
        """The eyes for chains in the side blocks: (x, y, z, side, train); a chain leaves it outwards and up. One and a half wide: the full bed's on
        the left, the half one's on the right; none beside a power pack on the bed."""
        t, out = self.t, []
        z = round(self.height - t.edge / 2 - .006, 4)
        for k, y in enumerate(self.ys):
            for kind, n, x in self.row:
                if kind == "module":
                    for i in range(n + 1):
                        at = x - .077 if i == 0 else x - n * t.spacing + .077 if i == n else x - i * t.spacing
                        out += [(round(at, 4), round(y + s * t.width / 2 if not (self.has_half and s < 0) else -self.wide / 2, 4), z, s, k) for s in (1, -1)]
        return [e for e in out if e[0] >= self.x0 + self.on_bed - 1e-6]

    def free(self) -> tuple:
        """The part of the bed that is free for a load: (x from, x to, half its width, its height)."""
        return round(self.x0 + self.on_bed, 4), self.x1, self.wide / 2, self.height

    def axle_list(self) -> list:
        """The wheels of the first train as axles: each line has two, its outer wheels and its inner ones."""
        t, out, seen = self.t, [], {}
        wide = 2 * t.tw + .035 if t.twin else t.tw
        for q in self.lines:
            if q.train == 0 and not q.half:
                seen.setdefault(q.number, {})[q.side] = q
        back = spmt.swing(t, self.height)[1]
        for n in sorted(seen):
            le, ri = seen[n][1], seen[n][-1]
            for s, a, b in ((1, "wheel_l", "wheel_r"), (-1, "wheel_r", "wheel_l")):
                out.append(kit.Axle(le.x + back, (le.y - ri.y) / 2 + s * (t.over - wide) / 2, t.r, wide, {"L": f"{le.node}.{a}", "R": f"{ri.node}.{b}"}, True, le.driven, t.twin))
        return out

    # ---- the shapes
    def facts(self, **more):
        return {"type": self.t.id, "wear": self.wear, "height": self.height, "arms": self.arms, **more}

    def pieces(self) -> list:
        t, out, H = self.t, [], self.height

        def put(role, i, kind, at, turn=(1, 1), node="body", spin=0.0, **more):
            m = SHELF.get(role, i)
            out.append(Turned(m, values(m, {}, {k: plain_number(v) for k, v in self.facts(**more).items()}), tuple(float(c) for c in at), turn, node, kind, spin=math.radians(spin)))
        for y in self.ys:
            for kind, q, x in self.row:
                if kind == "module":
                    put("bed", "module", f"bed{q}", (x, y, H), lines=q)
                else:
                    put("bed", "spacer", "spacer", (x, y, H), long=q)
        if self.has_half:
            for kind, q, x in self.row:
                if kind == "module":
                    put("bed", "half", f"half{q}", (x, self.half_y, H), (1, -1), lines=q)
        twin = "pair4" if t.twin else "pair"           # (four tyres on a pair: a limit of its own)
        for q in self.lines:
            put("pair", "pair", twin, (q.x, q.y, H), (1, q.side), q.node, q.turn, driven=q.driven)
        lit = (72 - (26 if {"night", "beacons"} & set(self.marks) else 0)) // 7                           # (a shape has at most 72 lamps, a pack 7)
        for i, (where, x, k) in enumerate(self.packs):
            at = (x, self.ys[k], H + (ON_BED + PACK_HIGH if where == "bed" else 0))
            put("pack", "pack", "pack", at, (-1, -1) if where == "front" else (1, 1), size=self.pack_size, stands="bed" if where == "bed" else "end", lit="yes" if i < lit else "no")
        for y in self.ys:
            for a, c in zip(self.row, self.row[1:]):
                if a[0] == c[0] == "module":
                    put("mark", "joint", "mark", (c[2], y, H))
        self._bars(put), self._marks(put)
        return out

    def _bars(self, put):
        t, between = self.t, []
        if self.has_half:
            between = [((self.ys[0] - t.width / 2 + self.half_y + t.width / 4) / 2, self.ys[0] - t.width / 2 - self.half_y - t.width / 4)]
        elif not self.apart:
            between = [((a + b) / 2, a - b - t.width) for a, b in zip(self.ys, self.ys[1:])]
        for y, wide in between:
            for kind, n, x in self.row:
                for i in range(n + 1) if kind == "module" else ():
                    at = x - .16 if i == 0 else x - n * t.spacing + .16 if i == n else x - i * t.spacing
                    if 0 < i < n and i % 2:
                        continue
                    put("mark", "bars", "mark", (at, y, self.height), wide=wide)

    def _marks(self, put):
        t, H = self.t, self.height
        ends = [(self.x1 - .25, 1), (self.x0 + .25, -1)]
        out_l, out_r = max(self.ys) + t.width / 2, -self.wide / 2
        corners = [(x, y, a, s) for x, a in ends for y, s in ((out_l, 1), (out_r, -1))]
        def on(x, y, s, more=0.0):                                        # where a power pack stands on the bed, on its roof
            pack = self.on_bed and x < self.x0 + self.on_bed and not (self.has_half and s < 0)
            return (x + more, min(abs(y), max(abs(c) for c in self.ys) + 1.17) * s, H + ON_BED + PACK_HIGH) if pack else (x, y, H)
        if "flags" in self.marks:
            for x, y, a, s in corners:
                put("mark", "flags", "mark", on(x, y, s, .45), (1, s))
        if "boards" in self.marks:
            for x, y, a, s in corners:
                put("mark", "boards", "mark", (x + a * .22, y, H), (a, s))
        if "beacons" in self.marks:
            for x, y, a, s in corners:
                if a * s > 0:
                    put("mark", "beacons", "mark", on(x - a * .55, y, s, .25), (1, s))
        if "night" in self.marks:                                                          # (a shape has at most 72 lamps: every so many modules)
            mods = [(x, n) for kind, n, x in self.row if kind == "module"]
            step = max(1, math.ceil(len(mods) / 12))
            for x, n in mods[::step]:
                for y, s in ((out_l, 1), (out_r, -1)):
                    put("mark", "night", "mark", (x - n * t.spacing / 2 + .32, y, H), (1, s))
        if "numbers" in self.marks:
            self._numbers(put)

    def _numbers(self, put):
        """On the knee arm of every pair, turning with it – a piece per figure, so that no arm is a shape of its own."""
        for q in self.lines:
            text = str(q.number)
            step = min(.115, (self.t.gap - .08) / len(text))
            for k, n in enumerate(text):
                put("mark", "digit", "mark", (q.x, q.y, self.height), (1, 1), q.node, q.turn, n=int(n), off=round((k - (len(text) - 1) / 2) * step, 4))

    def pose(self) -> dict:
        """In parts: how far each wheel pair is turned, as a share of its hinge's reach."""
        return {q.node: q.turn / PAIR_TURN for q in self.lines}


def make(sp: dict, level: str = "near", split: bool = False) -> kit.Model:
    """The whole transporter as one model."""
    lay = FRAME.layout(sp)
    return joined(lay.pieces(), lay.axle_list(), level, split, BUDGET)


class SpmtFrame(Frame):
    shelf = SHELF
    limits = (BUDGET, FAR)
    order = ("wear", "arms", "marks", "crab", "radius", "height", "packs", "pack_at", "pack_size", "gap", "beside", "wheels", "trains", "lines", "modules", "type")
    lead = ("type", "trains", "wheels")
    size_fields = ()

    def fields(self, sp) -> tuple:
        return fields(sp)

    WHEN = {"gap": "How far the trains stand apart is chosen when they are not coupled: choose two or more trains, apart", "beside": "Coupled or apart is chosen with two or more trains side by side",
            "radius": "The point the wheels turn round is chosen with a bend to the left or to the right", "crab": "How far the wheels slant is chosen with the wheels that go sideways and ahead"}

    def change(self, sp, choices) -> tuple:
        """As every vehicle's; what is refused says when a choice exists and what a row of modules may hold."""
        t = {**sp, **choices}
        there = {f.id for f in fields(t)}
        for n in choices:
            if n in self.WHEN and n not in there:
                raise ValueError(self.WHEN[n])
        for e in choices.get("modules") or () if isinstance(choices.get("modules"), (list, tuple)) else ():
            if _MODULES.takes([e]):
                continue
            i, own = entry(e) if entry(e) else (e, {})
            if i == "spacer":
                raise ValueError(f"A spacer is 3 to 9 m long, in steps of 0.5 m, not {own.get('length')}")
            raise ValueError(f"There is no module of {str(i)[:20]} lines: a module has 2, 3, 4, 5, 6 or 8, or it is a spacer")
        if isinstance(choices.get("modules"), (list, tuple)) and len(choices["modules"]) > _MODULES.most:
            raise ValueError(f"At most {_MODULES.most} modules in a row, not {len(choices['modules'])}")
        for n, what in (("lines", "lines"), ("packs", "power packs")):
            if isinstance(choices.get(n), float) and choices[n] % 1:
                raise ValueError(f"A whole number of {what}, not {choices[n]:g}")
        try:
            return super().change(sp, choices)
        except ValueError as e:
            raise ValueError(str(e).strip()) from None

    def _ways(self, sp, name, why, keep, fresh) -> list:
        from .modular import small
        out = super()._ways(sp, name, why, keep, fresh)
        f = self.field(sp, name)
        if f is None or f.sort != "number":
            return out
        if name == "height":
            why = small(why).replace("bed height: from", "this kind stands from")
            return [(None, f"The bed went to the middle of its height, {type_of(sp).mid:g} m: {why}") for _v, _s in out]
        return [(None if v is None else v, s.replace("follows the rest again", "is the usual one again")) for v, s in out]

    def work_out(self, sp):
        return Layout(sp)

    def title(self, sp) -> str:
        lay = self.layout(sp)
        many = {"one": "", "one_half": ", one and a half wide", "two": ", two side by side", "three": ", three side by side", "four": ", four side by side"}[lay.trains_id]
        return f"Modular transporter, {lay.lines_long} lines{many}"

    def random(self, sp, seed: int, held) -> dict:
        from .spec import draw, pick
        t = super().random(sp, seed, held)
        if held("lines") is None and held("modules") is None and t.get("lines") is None and not t.get("modules"):
            t = {**t, "lines": pick(seed, "lines", [(n, w) for n, w in ((4, 3), (6, 4), (8, 4), (10, 3), (12, 4), (16, 2), (20, 2), (24, 1), (32, .5))])}
        if held("height") is None and t.get("height") is None:
            f = _height(type_of(t).id)
            t = {**t, "height": f.on_step(f.lo + (f.hi - f.lo) * (.3 + .4 * draw(seed, "height")))}
        if held("marks") is None:
            t = {**t, "marks": [i for i, share in (("numbers", .8), ("flags", .3), ("boards", .3), ("beacons", .35), ("night", .3)) if draw(seed, "marks", i) < share]}
        return self.give_way(t, {n for n in ("type", "trains", "lines", "modules", "height") if held(n) is not None})[0]


FRAME = SpmtFrame()
SHELF.changed.append(FRAME.forget)


def designs() -> list:
    return [Design("spmt", "Modular transporter", "spmt", lambda sp: FRAME.layout(sp).size(), make, weight=0.0, offered=False, colour="RAL 2004",
                   about="Self-propelled modules of 2 to 8 lines, coupled to any length and width", zones=lambda sp: False, fields=(), frame=FRAME)]
