"""The parts library: parts you can resize (task 0859a, study 0827). No Blender. **Millimetres and degrees everywhere.**

A **kind** (a beam, a pipe, a gear pair …) is a class derived from ``Kind`` in a file of its own in this folder, found by
name: every ``core/parts/*.py`` whose text has a line ``KINDS =`` (a tuple of kinds, one instance each). **A new kind is
one new file and nothing else** – no list to edit. ``tasks/0859/PARTS-API.md`` is the note for whoever writes one;
``check.problems(kind)`` says what is wrong with it, ``tests/test_parts_kinds.py`` runs that over every kind there is.

A project stores a part's **choices** (its settings, a small dict) and the ``version`` of the kind that drew it; the
shape is worked out from them (``shapes.py``) and put in the scene by ``blender/parts.py``.
"""
from __future__ import annotations

import copy
import importlib
import math
import os
import re
from dataclasses import dataclass
from typing import NamedTuple, Optional


# ---- what a kind is described with ------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Field:
    """One setting. A number has ``lo`` … ``hi`` (always given); ``table`` = the sizes that exist (a typed one that is not
    there becomes the nearest, said, with "Make it anyway"); ``step`` = what pulling its arrow rounds to; ``whole`` = no
    decimals (a count). ``choices`` = ((value, "Words"), …) for a setting that is one of a few; ``lo`` None and no
    choices = a plain value (a tick, a text, points): kept as it is when it has the type of the start value."""
    key: str
    label: str
    lo: Optional[float] = None
    hi: Optional[float] = None
    unit: str = "mm"
    table: tuple = ()
    step: float = 1.0
    whole: bool = False
    choices: tuple = ()
    tip: str = ""


class Typed(NamedTuple):
    """What came of a typed text, a pull or a clicked hole: the settings, one line to say ("" = nothing), and – when a
    size was moved to one that exists – the settings that keep the size as it was asked ("Make it anyway"), else None."""
    s: dict
    note: str = ""
    anyway: Optional[dict] = None


class Arrow(NamedTuple):
    """A green arrow to pull: which setting, where it stands and which way it points (part's own frame), the value it
    shows now, and how much the value grows per mm pulled (2.0 for a diameter pulled at its rim)."""
    key: str
    at: tuple
    along: tuple
    value: float
    per: float = 1.0
    label: str = ""


class Joint(NamedTuple):
    """How the part moves ("Make it turn"): the sub-assembly ``moves``, about / along a line; ``follows`` another of these
    joints by its name with ``ratio``; ``on`` = the joint it rides on (a wheel in a fork that swivels: the wheel's joint is
    on the fork's); ``low`` / ``high`` its limits (degrees or mm), None = free. Lines as the part is drawn."""
    name: str
    moves: str
    at: tuple
    along: tuple
    type: str = "ROTATE"                                                 # or "SLIDE"
    follows: str = ""
    ratio: float = 1.0
    low: Optional[float] = None
    high: Optional[float] = None
    on: str = ""


class Look(NamedTuple):
    """A look a part starts with: the group it goes in, a material of the app's library, a RAL colour, wear 0 … 1."""
    group: str
    material: str
    colour: str = ""
    wear: float = 0.0


LOOKS = {
    "steel": Look("Steelwork", "paint_satin", "RAL 7016", 0.05),
    "galvanised": Look("Galvanised steel", "galvanized"),
    "machined": Look("Machined steel", "steel_machined", "", 0.05),
    "bolts": Look("Zinc-plated bolts", "zinc_plated"),
    "pipe": Look("Pipework", "paint_satin", "RAL 7035", 0.05),
    "cast": Look("Cast parts", "paint_satin", "RAL 5010", 0.05),
    "rubber": Look("Rubber", "rubber_black"),
    "rail": Look("Handrails", "paint_satin", "RAL 1003", 0.05),
}


# ---- reading what is typed --------------------------------------------------------------------------------------------

class Num(NamedTuple):
    """A number as typed: ``mm`` (with its unit worked in), the bare ``raw`` number, and the ``unit`` typed behind it."""
    mm: float
    raw: float
    unit: str = ""


UNITS = {"mm": 1.0, "cm": 10.0, "dm": 100.0, "m": 1000.0, "in": 25.4, "inch": 25.4, "inches": 25.4, '"': 25.4, "”": 25.4,
         "″": 25.4, "''": 25.4, "ft": 304.8, "feet": 304.8, "foot": 304.8, "'": 304.8, "′": 304.8}
_UNIT = r"(?:\s*(?P<unit>mm|cm|dm|m|inches|inch|in|feet|foot|ft|''|\"|”|″|'|′)(?![A-Za-z0-9]))?"
_NUM = re.compile(r"(?P<minus>(?<![A-Za-z0-9.,\"'”″′)])[-−–]\s*)?"
                  r"(?:(?:(?P<whole>\d+)[ -])?(?P<top>\d+)\s*/\s*(?P<bottom>\d+)(?=\s*(?:in\b|inch|''|\"|”|″))"
                  r"|(?:(?P<whole2>\d+)[ -])?(?P<top2>[1-9]|[1-5]\d|6[0-3])/(?P<bottom2>2|4|8|16|32|64)(?![\d.,/:]|\s*(?:R|mm|cm|dm|m)\b)"
                  r"|(?P<thousand>[1-9]\d{0,2})[ .,]000(?![\d.,]|\s*(?:m|cm|dm|in|inch|ft|\"|')(?![a-z]))"
                  r"|(?P<num>\d+(?:[.,]\d+)?(?:[eE][+-]?\d+)?|[.,]\d+))" + _UNIT, re.I)


_NORM = re.compile(r"\b(?:DIN|ISO|EN|NEN|ASME|ANSI|PN)(?:[\s-]*(?:EN|ISO))*[\s-]*[A-Z]?\d+(?:[-:.]\d+)*\b", re.I)


def numbers(text) -> list:
    """Every number in a text, in order: "400 x 100", "2,5 m", '1 1/2"', "HEB 200 x 3000". A comma is a decimal point –
    but 6.000, 6,000 and 6 000 are six thousand –; a bare number is mm, a bare 5/8 inches. "DN-200" and "M12-40" are no
    negative numbers, "-5" and "x -5" are. The number of a standard ("ISO 4017", "PN 16") is no size: left out."""
    out = []
    for m in _NUM.finditer(_NORM.sub(" ", str(text)[:200])):
        unit = (m["unit"] or "").lower()
        if m["num"]:
            v = float(m["num"].replace(",", "."))
        elif m["thousand"]:
            v = 1000.0 * float(m["thousand"])
        elif m["top2"]:
            v, unit = float(m["whole2"] or 0) + float(m["top2"]) / float(m["bottom2"]), unit or "in"
        else:
            v = float(m["whole"] or 0) + float(m["top"]) / (float(m["bottom"]) or math.inf)
        v = -v if m["minus"] else v
        out.append(Num(v * UNITS.get(unit, 1.0), v, unit))
    return out


def unused(ns, count) -> str:
    """What to say when more numbers were typed than a kind reads: ``ns`` from ``numbers``, the first ``count`` were used."""
    more = [num(n.raw) + (n.unit if n.unit != "in" else '"') for n in ns[count:]]
    return f"Not used: {', '.join(more)}" if more else ""


def say(*notes) -> str:
    """Several notes as one line."""
    return " · ".join(dict.fromkeys(n for n in notes if n))


def num(v) -> str:
    """A number as it is shown: 2400, 2.5, 48.3."""
    return f"{v:.2f}".rstrip("0").rstrip(".") if abs(v) < 1e15 else f"{v:g}"


def nearest(v, table):
    return min(table, key=lambda x: (abs(x - v), x))


def between(table: dict, v):
    """The row of ``table`` ({size: (numbers …)}) for a size. One that is not in it is worked out: in between its two
    neighbours, or – beyond the ends – the end row scaled."""
    if v in table:
        return tuple(table[v])
    keys = sorted(table)
    for a, b in ((keys[0], None), (keys[-1], None)):
        if (a == keys[0] and v < a) or (a == keys[-1] and v > a):
            return tuple(x * v / a for x in table[a])
    a = max(k for k in keys if k < v)
    b = min(k for k in keys if k > v)
    f = (v - a) / (b - a)
    return tuple(x + (y - x) * f for x, y in zip(table[a], table[b]))


# ---- a kind -----------------------------------------------------------------------------------------------------------

class Kind:
    """Derive, fill in the class values, write ``parts``; override what the plain behaviour does not do.

    Every function gets settings that went through ``settle`` (all keys there, numbers inside ``lo`` … ``hi``, ``fix``
    done) and returns new dicts, never changes the one it got."""

    id = ""                                                              # saved in projects: never rename
    label = ""                                                           # "Beam": its name in 2 Structure
    set = ""                                                             # the set it shows under: "Steel"
    words = ()                                                           # what else someone may search for
    version = 1                                                          # raise it when the same settings draw another shape
    start: dict = {}                                                     # the settings of a new one (plain JSON values)
    fields: tuple = ()                                                   # a ``Field`` per setting, in the order they are typed
    looks: dict = {}                                                     # own looks by name, on top of ``LOOKS``
    places = ("face",)                                                   # how it is put down: "face" (origin on the clicked face,
    #                                                                      z out of it), "round" (on a clicked shaft or hole, z along
    #                                                                      its axis, ``fit`` gets its size), "line" (drawn: ``drawn``)
    tries = ()                                                           # texts a user may type; the first one is the hint in the box

    # -- the shape
    def parts(self, s) -> dict:
        """{sub-assembly: {part: (look, pieces)}}; the sub-assembly "" = straight under the part. Names are the key a part
        is found by again: keep them the same whatever the size (a changed size then keeps looks, joints and stickers)."""
        raise NotImplementedError

    # -- settings
    def field(self, key) -> Field:
        return next(f for f in self.fields if f.key == key)

    def table(self, key, s) -> tuple:
        """The sizes of a setting that exist (they may depend on the others: a tube's walls)."""
        return self.field(key).table

    def fix(self, s) -> Typed:
        """What ``lo`` … ``hi`` cannot say: a bore smaller than its wheel. The same settings again must give no change."""
        return Typed(s)

    def upgrade(self, s, version) -> dict:
        """Settings saved by an older ``version`` as this one wants them (new keys are filled in without this)."""
        return s

    def settle(self, s) -> Typed:
        """Settings made whole and possible, whatever came in."""
        s, notes, out = s if isinstance(s, dict) else {}, [], copy.deepcopy(self.start)
        for f in self.fields:
            v, was = s.get(f.key, self.start[f.key]), self.start[f.key]
            if f.choices:
                out[f.key] = v if v in [c[0] for c in f.choices] else was
            elif f.lo is None:
                out[f.key] = copy.deepcopy(v) if type(v) is type(was) else was
            else:
                try:
                    v = float(v)
                except (TypeError, ValueError, OverflowError):
                    v = float(was)
                if math.isnan(v):
                    v = float(was)
                w = min(max(v, f.lo), f.hi)
                if w != v:
                    notes.append(f"{self.called(f.key, w, out)} is the {'least' if w > v else 'most'} there is")
                out[f.key] = int(round(w)) if f.whole or (w == int(w) and isinstance(was, int)) else round(w, 4)
        t = self.fix(out)
        return Typed(t.s, say(*notes, t.note))

    @staticmethod
    def _unit(f) -> str:
        return {"": "", "deg": "°"}.get(f.unit, " " + f.unit)

    def called(self, key, v, s) -> str:
        """A size by its name, as the notes say it: "Length 47 mm"; a kind with names of its own says "M12", "DN 200"."""
        f = self.field(key)
        return f"{f.label} {num(v)}{self._unit(f)}"

    def near(self, key, v, table, s, count=3) -> str:
        """"DN 150, DN 200, DN 250" – the sizes that exist beside one that does not."""
        return ", ".join(self.called(key, x, s) if self.field(key).unit == "" else num(x)
                         for x in sorted(sorted(table, key=lambda x: abs(x - v))[:count]))

    def with_(self, s, **typed) -> Typed:
        """Settings with some numbers as someone asked for them: moved to a size that exists (said, with the way back),
        kept inside the limits. What ``read``, ``pull`` and ``fit`` end in."""
        o, asked, notes, moved = dict(s), dict(s), [], False
        for key, v in typed.items():
            f = self.field(key)
            if f.lo is not None:
                v = float(v)
                if math.isnan(v) or (v < 0 <= f.lo) or (v == 0 and f.lo > 0):
                    notes.append(f"{num(v)} is no size: it stays {self.called(key, o[key], o)}")
                    continue
                v = min(max(v, f.lo), f.hi) if math.isinf(v) else round(v, 4)
            asked[key] = o[key] = v
            table = self.table(key, o) if f.lo is not None else ()
            if table and v not in table:
                n = nearest(v, table)
                if f.lo <= v <= f.hi:
                    notes.append(f"{self.called(key, v, o)} does not exist: {self.called(key, n, o)} is the nearest "
                                 f"(there is {self.near(key, v, table, o)})")
                    moved = True
                else:
                    notes.append(f"{self.called(key, n, o)} is the {'least' if n > v else 'most'} there is")
                o[key] = n
        t = self.settle(o)
        return Typed(t.s, say(*notes, t.note), self.settle(asked).s if moved else None)

    # -- what the user does
    def read(self, text, s) -> Typed:
        """The settings for a typed text. As it stands: the numbers go to the number fields in their order."""
        ns = numbers(text)
        order = [f for f in self.fields if f.lo is not None]
        if not ns:
            return Typed(s, self.hint())
        t = self.with_(s, **{f.key: (n.mm if f.unit == "mm" else n.raw) for f, n in zip(order, ns)})
        return Typed(t.s, say(t.note, unused(ns, len(order))), t.anyway)

    def hint(self) -> str:
        """What to type, when what was typed says nothing."""
        return "Type a size: " + ", or ".join(self.tries[:2])

    def text(self, s) -> str:
        """The size as the box shows it; ``read(text(s), s)`` must give ``s`` back."""
        return " x ".join(num(s[f.key]) for f in self.fields if f.lo is not None)

    def notes(self, s) -> str:
        """What there is to say about these settings as they stand ("worked out, no size from the table")."""
        out = []
        for f in self.fields:
            t = self.table(f.key, s) if f.lo is not None else ()
            if t and s[f.key] not in t:
                out.append(f"{self.called(f.key, s[f.key], s)} is not a size that exists")
        return say(*out)

    def arrows(self, s) -> list:
        """The green arrows, a list of ``Arrow``."""
        return []

    def pull(self, s, key, value) -> Typed:
        """An arrow was pulled until its value is ``value``: rounded to the field's step, a size from a table stays one."""
        f = self.field(key)
        if not math.isfinite(value):
            return Typed(s)
        table = self.table(key, s)
        v = nearest(value, table) if table else max(f.lo, round(round(value / f.step) * f.step, 4))
        t = self.with_(s, **{key: v})
        return Typed(t.s, t.note)

    def fit(self, s, dia) -> Typed:
        """Put on a shaft or into a hole of ``dia`` mm (``places`` has "round")."""
        return Typed(s)

    def drawn(self, s, points) -> tuple:
        """(``Typed``, frame) for a line drawn through points (mm; ``places`` has "line"). As it stands: the first field
        called "length" takes the distance between the first and the last point, the frame's z runs along it."""
        from . import shapes
        a, b = points[0], points[-1]
        ln = math.dist(a, b)
        if ln < 1e-6:
            return Typed(s, "The two points lie on top of each other"), shapes.T(*a)
        t = self.with_(s, length=ln)
        return t, shapes.along(a, [q - p for p, q in zip(a, b)])

    def joints(self, s) -> list:
        """"Make it turn": a list of ``Joint``, a leader before what follows it; [] = nothing on it moves."""
        return []

    def look(self, name) -> Look:
        return self.looks.get(name) or LOOKS[name]


# ---- the kinds there are ----------------------------------------------------------------------------------------------

_KINDS: dict = {}
_KIND_LINE = re.compile(r"^KINDS\s*[:=]", re.M)


def add(kind: Kind, where: str = "") -> Kind:
    """A kind joins the library (the finder calls this; a test may)."""
    if not kind.id or (kind.id in _KINDS and type(_KINDS[kind.id]).__module__ != type(kind).__module__):
        raise ValueError(f"parts library: the id {kind.id!r} in {where or type(kind).__module__} is empty or taken")
    _KINDS[kind.id] = kind
    return kind


def files() -> list:
    """The kind files, by name."""
    here = os.path.dirname(os.path.abspath(__file__))
    out = []
    for f in sorted(os.listdir(here)):
        if f.endswith(".py") and not f.startswith("_"):
            with open(os.path.join(here, f), encoding="utf-8") as fh:
                if _KIND_LINE.search(fh.read()):
                    out.append(f[:-3])
    return out


def kinds() -> dict:
    """{id: kind} of every kind there is, in the order of set and label."""
    if not _KINDS:
        for name in files():
            for k in importlib.import_module(f"{__name__}.{name}").KINDS:
                add(k, name + ".py")
    return dict(sorted(_KINDS.items(), key=lambda x: (x[1].set, x[1].label)))


def get(kind_id: str) -> Kind:
    """A kind by its id; KeyError with plain words when this app does not have it (a project from a newer one)."""
    k = kinds().get(kind_id)
    if k is None:
        raise KeyError(f"This version of the app has no part of the kind {kind_id!r}")
    return k
