"""Changes to a real place that lie as a layer over it (task 1021a): what an AI or the user makes better, one row per change, on
names that last (``world_names``). Pure Python + NumPy, no Blender, no network. Hand-over note: ``tasks/1021/WORLD-API.md``.

The place is always made fresh from the map; the layer is laid over it again (``lay``), in one fixed order. The user's own row
always wins over an AI's; the later AI row over an earlier one, which shows again when the later is taken back. A row whose piece
is gone, or that the map now knows better, is kept aside with a sentence. ``.frworld`` = the rows as a plain text file, read as if
from a stranger.
"""

from __future__ import annotations

import json
import math
import os
import re
import zlib
from dataclasses import dataclass, field

import numpy as np

from . import world_looks as WLK, world_plots
from .words import plural
from .world_names import (COMPASS, KIND_WORDS, KINDS, NAME, SLOT_KINDS, Book, NameError_, Piece, catalogue, compass, say)  # noqa: F401
from .world_rules import (FENCE_POINTS, FENCE_STYLES, LETTERS, SMALL, THINGS, Rules, add_thing, front_doors, pitch_range, walls_words)  # noqa: F401

SOURCES = {"photo": "seen on a photo", "above": "seen from above", "usual": "usual here", "asked": "asked for", "hand": "your own"}
SURE = ("sure", "likely", "guess")
CALL_MOST = 200            # rows of one call
FILE_ROWS = 5000           # rows of one file
FILE_MOST = 2_000_000      # bytes of one file
LAYER_MOST = 20_000        # rows a project keeps
WHY_MOST = 300
STOREYS_MOST = 40
ALONG_MOST = 6_000         # places tried along streets, in all
HAND_ONLY = ("eaves", "dormers", "gable_end")     # fields no AI's row can have
ALONG_LEAST = 2.0          # m between two things along a street
MARKINGS = ("none", "centre", "edges", "edges_centre")
SURFACES = ("asphalt", "concrete", "gravel", "sand", "mud", "grass")
PLANTS = ("broadleaf", "conifer", "bush")
FORMAT = 1
KNOWN = ("map", "floors", "lanes", "heights")

_BAD = re.compile("[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2060-\u2069\xad\u061c\u180e\ufff9-\ufffb\U000e0000-\U000e007f\ufeff\ud800-\udfff]")
_RUN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}")


class EditError(ValueError):
    """A change that cannot be: one plain sentence."""


class WorldFileError(ValueError):
    """A file that cannot be used: one plain sentence."""


# --------------------------------------------------------------------------------------------------- what can be changed

@dataclass(frozen=True)
class Field:
    words: str
    kinds: tuple
    clean: object                          # (value) -> the value as it is kept; EditError
    wall: bool = False                     # it belongs to one wall


def _one_of(what: str, these):
    def f(v):
        got = these() if callable(these) else these
        if not isinstance(v, str) or v not in got:
            raise EditError(f"There is no {what} '{str(v)[:40]}': {', '.join(got) or 'none is there yet'}")
        return v
    return f


def _num(what: str, lo: float, hi: float, unit: str = "", whole: bool = False):
    def f(v):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not -1e12 < v < 1e12:
            raise EditError(f"{what} is a number")
        if whole and float(v) != int(v):
            raise EditError(f"{what} is a whole number")
        if not lo <= v <= hi:
            raise EditError(f"{what} is {lo:g} … {hi:g}{unit}, not {v:g}")
        return int(v) if whole else round(float(v), 2) + 0.0
    return f


def _look(field_: str):
    def f(v):
        bad = WLK.problem(field_, v)
        if bad:
            raise EditError(bad)
        return " ".join(v.split())
    return f


def _yes(v):
    if not isinstance(v, bool):
        raise EditError("This is yes or no")
    return v


def _rows(v):
    if not isinstance(v, (list, tuple)) or not 1 <= len(v) <= STOREYS_MOST:
        raise EditError("The windows of a wall are rows of letters, one row per storey, the ground floor first")
    for r in v:
        if not isinstance(r, str) or not 1 <= len(r) <= 80:
            raise EditError("A row of windows is 1 … 80 letters, one per window or door")
        bad = [c for c in r if c not in LETTERS]
        if bad:
            raise EditError(f"'{bad[0]}' is no window or door: " + ", ".join(f"{k} = {w}" for k, w in LETTERS.items()))
    return list(v)


def _place(v, what: str = "A place") -> list:
    if not isinstance(v, (list, tuple)) or len(v) != 2 or any(isinstance(c, bool) or not isinstance(c, (int, float)) or not abs(c) < 1e6 for c in v):
        raise EditError(f"{what} is two numbers: metres east and north of the middle")
    return [round(float(c), 2) + 0.0 for c in v]


def _only(v, need: tuple, may: tuple = ()) -> None:
    if not isinstance(v, dict):
        raise EditError(f"This needs {', '.join(need)}")
    for k in need:
        if k not in v:
            raise EditError(f"'{k}' is missing")
    for k in v:
        if k not in need and k not in may:
            raise EditError(f"There is no '{str(k)[:40]}' here")


_TURN = _num("A turn", -360, 360, "°")
_EVERY = _num("The distance along the street", 1, 500, " m")


def _put(v):
    if isinstance(v, dict) and "points" in v:
        return _fence(v)
    _only(v, ("what", "x", "y"), ("turn",))
    x, y = _place([v["x"], v["y"]])
    return {"what": _one_of("thing", tuple(THINGS))(v["what"]), "x": x, "y": y, "turn": _TURN(v.get("turn", 0.0))}


def _fence(v):
    _only(v, ("style", "points"), ("height", "gates"))
    p = v["points"]
    if not isinstance(p, (list, tuple)) or not 2 <= len(p) <= FENCE_POINTS:
        raise EditError(f"A fence is a line of 2 … {FENCE_POINTS} places")
    g = v.get("gates", [])
    if not isinstance(g, (list, tuple)) or len(g) > 40:
        raise EditError("Gates are a list of at most 40: [metres along the fence, width]")
    gates = []
    for q in g:
        s, w = _place(q, "A gate")
        if s < 0 or not 0.6 <= w <= 30.0:
            raise EditError("A gate is [metres along the fence, its width of 0.6 … 30 m]")
        gates.append([s, w])
    gates.sort()
    if any(a[0] + a[1] / 2 > b[0] - b[1] / 2 for a, b in zip(gates, gates[1:])):
        raise EditError("Two gates of the fence lie in each other")
    style = _one_of("fence", FENCE_STYLES)(v["style"])
    return {"style": style, "height": _num("A fence's height", 0.3, 10, " m")(v.get("height", {"hedge": 1.4, "low wall": 0.6}.get(style, 1.8))),
            "points": [_place(q) for q in p], "gates": gates}


def _along(v):
    _only(v, ("thing", "every"), ("side",))
    thing = _one_of("thing", tuple(THINGS))(v["thing"])
    every = _EVERY(v["every"]) if v["every"] != 0 else 0.0
    least = max(ALONG_LEAST, round(THINGS[thing].w + 0.3, 1))
    if every and every < least:
        raise EditError(f"A {THINGS[thing].words} every {every:g} m is too close: every {least:g} m or more (0 = none)")
    return {"thing": thing, "every": every, "side": _one_of("side", ("both", "left", "right"))(v.get("side", "both"))}


_AREA = ("trees", "yard", "ground")
_NUMBER = _num("A number", 0, 999_999, whole=True)
FIELDS = {   # in the order they are laid
    "number": Field("made again with another number", ("building", *_AREA), _NUMBER),
    "gone": Field("taken away", ("building", "tree", "trees", "fence", "thing"), _yes),
    "kind": Field("kind", ("building",), _one_of("kind of building", WLK.kinds)),
    "style": Field("style", ("building",), _one_of("style", WLK.styles)),
    "storeys": Field("storeys", ("building",), _num("The number of storeys", 1, STOREYS_MOST, whole=True)),
    "eaves": Field("height up to the roof", ("building",), _num("The height up to the roof", 1.8, 60, " m")),
    "roof": Field("roof", ("building",), _one_of("roof", WLK.ROOF_SHAPES)),
    "pitch": Field("roof pitch", ("building",), _num("A roof's pitch", 1, 60, "°")),
    "walls": Field("walls", ("building",), _look("walls")),
    "roof_look": Field("roof covering", ("building",), _look("roof_look")),
    "windows": Field("windows and doors", ("building",), _rows, wall=True),
    "gable_end": Field("gable facing the street", ("building",), _yes, wall=True),
    "dormers": Field("dormers", ("building",), _num("Dormers", 0, 4, whole=True), wall=True),
    "shop": Field("shop front", ("building",), _yes, wall=True),
    "year": Field("year", ("building",), _num("The year", 1000, 2100, whole=True)),
    "care": Field("care", ("building",), _one_of("care", WLK.care_words)),
    "ground": Field("ground", _AREA, _one_of("ground", SLOT_KINDS)),
    "wear": Field("wear", ("yard", "ground", "street"), _num("Wear", 0, 1)),
    "surface": Field("surface", ("street",), _one_of("street surface", SURFACES)),
    "markings": Field("markings", ("street",), _one_of("kind of markings", MARKINGS)),
    "along": Field("things along it", ("street",), _along),
    "plants": Field("plants", (*_AREA, "tree"), _one_of("kind of plant", PLANTS)),
    "density": Field("plants, how many:", _AREA, _num("How many plants (0 = none, 1 = full)", 0, 1)),
    "height": Field("height", ("trees", "ground", "tree", "fence"), _num("The height", 0.3, 40, " m")),
    "fence": Field("fence", ("fence",), _one_of("fence", FENCE_STYLES)),
    "put": Field("put here", ("thing", "fence"), _put),
    "at": Field("moved", ("thing",), _place),
    "turn": Field("turned", ("thing",), _TURN),
    "setback": Field("setback", ("building",), _num("Setback", -5, 5, " m")),
    "parked": Field("parked cars", ("building",), _num("The car count", 0, 6, whole=True)),
    **{k: Field(k, ("building",), _one_of(k, choices)) for k, choices in world_plots.OPTIONS.items()},
}
FIELD_ORDER = tuple(FIELDS)
_NO = {f: k for k, f in enumerate(FIELD_ORDER)}


def clean(kind, field_: str, to):
    """The value as it is kept, or ``EditError``. ``kind``: of the piece, or several it may be."""
    kinds = (kind,) if isinstance(kind, str) else tuple(kind)
    f = FIELDS.get(field_) if isinstance(field_, str) else None
    if f is None:
        raise EditError(f"There is no '{text(field_, 40)}' to change: {', '.join(FIELDS)}")
    if not set(kinds) & set(f.kinds):
        can = [k for k, q in FIELDS.items() if kinds[0] in q.kinds and k != "put" and k not in HAND_ONLY]
        raise EditError(f"A {KIND_WORDS.get(kinds[0], kinds[0])} has no '{f.words}' to change" + (f": it has {', '.join(can)}" if can else
                        " (its way and the heights of the ground come later)"))
    return f.clean(to)


def choices(field_: str, piece: Piece | None = None, rules: Rules | None = None, country: str = "") -> list:
    """[(value, words)] of what a field can be, for a piece only what fits it; [] for a number."""
    v = piece.values if piece is not None else {}
    if field_ == "style":
        return [(s, s.replace("_", " ")) for s in WLK.fitting(v.get("kind", ""), country, v.get("year", 0)) or WLK.styles()]
    if field_ == "kind":
        return [(k, WLK.KIND_WORDS.get(k, k)) for k in WLK.kinds()]
    if field_ == "roof":
        shapes = rules.roofs_of(piece) if piece is not None and rules is not None else WLK.ROOF_SHAPES
        return [(r, WLK.ROOF_WORDS[r]) for r in shapes]
    if field_ == "walls":
        return [(k, WLK.words(k)) for k in WLK.families("walls")]
    if field_ == "roof_look":
        flat = v.get("roof") == "flat" if piece is not None else None
        out = [k for k in WLK.families("roof_look") if flat is None or k not in (WLK.SLOPED_ONLY if flat else WLK.FLAT_ONLY)]
        return [(k, WLK.words(k)) for k in out]
    if field_ == "windows":
        return list(LETTERS.items())
    if field_ in ("put", "along"):
        return [(k, w.words) for k, w in THINGS.items()]
    these = {**world_plots.OPTIONS, "care": WLK.care_words(), "ground": SLOT_KINDS, "surface": SURFACES, "markings": MARKINGS, "plants": PLANTS,
             "fence": FENCE_STYLES}.get(field_, ())
    return [(k, k.replace("_", " and ")) for k in these]


def value_words(field_: str, to) -> str:
    """A value as a card says it; one that is none (an old list, a stranger's) as plain text."""
    try:
        return _value_words(field_, to)
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError):
        return text(to, 80)


def _value_words(field_: str, to) -> str:
    if field_ in ("walls", "roof_look"):
        return WLK.words(to)
    if field_ == "kind":
        return WLK.KIND_WORDS.get(to, str(to))
    if field_ == "roof":
        return f"{WLK.ROOF_WORDS.get(to, to)} roof"
    if field_ == "storeys":
        return plural(int(to), "storey", "storeys")
    if field_ == "pitch":
        return f"{to:g}°"
    if field_ == "parked":
        return plural(to, "parked car")
    if field_ == "setback":
        return f"{abs(to):g} m " + ("back" if to > 0 else "forward" if to else "from the map position")
    if field_ in ("height", "eaves"):
        return f"{to:g} m"
    if field_ == "gone":
        return "taken away" if to else "left standing"
    if field_ == "shop":
        return "a shop front" if to else "no shop front"
    if field_ == "windows":
        return " / ".join(to) if to else "none known"
    if field_ == "along":
        t = THINGS[to["thing"]].words
        return f"no {t} along it" if not to["every"] else f"a {t} every {to['every']:g} m, " + {"both": "both sides"}.get(to["side"], f"{to['side']} side")
    if field_ == "put":
        if "points" in to:
            return f"a {to['style']}, {to['height']:g} m high, with {plural(len(to['gates']), 'gate')}"
        return f"a {THINGS[to['what']].words} at ({to['x']:g}, {to['y']:g})"
    if field_ == "at":
        return f"({to[0]:g}, {to[1]:g})"
    if field_ == "turn":
        return f"{to:g}°"
    if field_ in ("density", "wear"):
        return f"{100 * to:.0f} %"
    return str(to).replace("_", " ") if to not in (None, "") else "not known"


# ------------------------------------------------------------------------------------------------------------- the rows

@dataclass
class Row:
    """One change: ``field`` of ``piece`` goes ``was`` -> ``to``. ``at`` = where the piece lay (x, y, its size in m² – for a
    wall also where its middle lay from there and its length), ``base`` = what
    the place showed by itself then and where that came from – to notice later that the map knows better now."""
    no: int
    run: str
    piece: str
    field: str
    to: object
    was: object = None
    why: str = ""
    source: str = "usual"
    sure: str = "guess"
    by: str = "ai"
    wall: str = ""
    at: tuple = ()
    base: tuple = ()
    off: bool = False

    @property
    def key(self) -> tuple:
        """What two rows fight for."""
        sub = self.wall if FIELDS[self.field].wall else self.to["thing"] if self.field == "along" else ""
        return self.piece, self.field, sub

    @property
    def order(self) -> tuple:
        return _NO[self.field], self.no

    def to_data(self) -> dict:
        d = {"no": self.no, "run": self.run, "piece": self.piece, "field": self.field, "to": self.to}
        for k, usual in (("was", None), ("why", ""), ("source", "usual"), ("sure", "guess"), ("by", "ai"), ("wall", ""), ("off", False)):
            v = getattr(self, k)
            if v != usual:
                d[k] = v
        for k in ("at", "base"):
            if getattr(self, k):
                d[k] = list(getattr(self, k))
        return d


def source_words(r: Row) -> str:
    """"seen on a photo, likely" – never a measurement."""
    return SOURCES[r.source] if r.by == "hand" else f"{SOURCES[r.source]}, {r.sure if r.sure != 'guess' else 'a guess'}"


def title(r: Row, piece: Piece | None = None) -> str:
    """"House 2 (building/w21): walls red brick"."""
    who = f"{piece.words} ({r.piece})" if piece is not None else r.piece
    side = f", the wall that looks {compass(float(re.match(r'[0-9]+', r.wall)[0]))}" if r.wall else ""
    f, what = FIELDS[r.field], value_words(r.field, r.to)
    if r.field in ("gone", "shop", "number", "put"):
        body = {"number": f"made again with number {r.to}"}.get(r.field, what)
        return f"{who}{side}: {body}"
    if r.field in ("storeys", "roof", "at", "parked"):
        return f"{who}: {'moved to ' if r.field == 'at' else ''}{what}"
    return f"{who}{side}: {f.words} {what}"


def text(v, most: int = WHY_MOST) -> str:
    """A text from outside in one clean line."""
    return " ".join(_BAD.sub(" ", str(v)).split())[:most]


def _plain(v, depth: int = 0):
    """Only plain JSON, no deeper than the values need."""
    if depth > 4:
        raise EditError("This value is nested too deep")
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, str):
        if len(v) > 400 or _BAD.search(v):
            raise EditError("A text is too long or holds signs that cannot be shown")
        return v
    if isinstance(v, (int, float)):
        if not -1e12 < v < 1e12:
            raise EditError("A number is far too big, or none")
        return v
    if isinstance(v, (list, tuple)):
        if len(v) > FENCE_POINTS:
            raise EditError("A list is too long")
        return [_plain(q, depth + 1) for q in v]
    if isinstance(v, dict):
        if len(v) > 12 or not all(isinstance(k, str) for k in v):
            raise EditError("This is no value for a change")
        return {_plain(k): _plain(q, depth + 1) for k, q in v.items()}
    raise EditError("This is no value for a change")


_ROW_KEYS = {"no", "run", "piece", "field", "to", "was", "why", "source", "sure", "by", "wall", "at", "base", "off"}


def read_row(d, stranger: bool = False) -> Row:
    """A row from plain data, every part checked. ``stranger``: it came from a file or an AI – never the user's own hand."""
    if not isinstance(d, dict):
        raise EditError("A change is a row of named values")
    for k in d:
        if k not in _ROW_KEYS:
            raise EditError(f"There is no '{text(k, 40)}' in a change")
    for k in ("piece", "field", "to"):
        if k not in d:
            raise EditError(f"'{k}' is missing in a change")
    piece, field_ = d["piece"], d["field"]
    m = NAME.fullmatch(piece) if isinstance(piece, str) else None
    if m is None:
        raise EditError(f"'{text(piece, 60)}' is no name of a piece (such as building/w12)")
    # (a wood that became a field keeps its name: its kind is looked up when it is laid)
    to = clean(_AREA if m[1] in _AREA else m[1], field_, _plain(d["to"]))
    if field_ == "put" and ("points" in to) != (m[1] == "fence"):
        raise EditError("What is put does not go with its name")
    wall = d.get("wall", "")
    if not isinstance(wall, str) or not re.fullmatch(r"([0-9]{1,3}[a-z]?)?", wall) or bool(wall) != FIELDS[field_].wall \
            or wall and int(wall.rstrip("abcdefghijklmnopqrstuvwxyz")) > 360:
        raise EditError("Windows, shop fronts, gables and dormers need the name of a wall (such as 174)")
    source, sure, by = d.get("source", "usual"), d.get("sure", "guess"), d.get("by", "ai")
    if not isinstance(source, str) or source not in SOURCES or not isinstance(sure, str) or sure not in SURE or by not in ("ai", "hand"):
        raise EditError(f"A change says where it comes from ({', '.join(SOURCES)}) and how sure it is ({', '.join(SURE)})")
    if stranger and (by == "hand" or source == "hand"):
        raise EditError("Only the user makes changes of their own hand: a list from outside cannot")
    if (by == "hand") != (source == "hand"):
        raise EditError("A change of the user's own hand says so in both places")
    if field_ in HAND_ONLY and by != "hand":
        if field_ in ("dormers", "gable_end"):
            raise EditError("Only the user can set dormers and gable direction in Check this street")
        raise EditError("The height up to the roof is the user's own to set: change the storeys instead")
    run = d.get("run", "run")
    if not isinstance(run, str) or not _RUN.fullmatch(run) or by == "ai" and run == "hand":
        raise EditError("A run's name is letters, digits, - and _ (at most 40), and not 'hand'")
    no = d.get("no", 0)
    if isinstance(no, bool) or not isinstance(no, int) or not 0 <= no < 2 ** 31:
        raise EditError("A row's number is a whole number")
    if not isinstance(d.get("why", ""), str) or not isinstance(d.get("off", False), bool):
        raise EditError("A row's reason is a text")
    at, base = d.get("at", ()), d.get("base", ())
    if not isinstance(at, (list, tuple)) or len(at) not in (0, 3, 6) or any(isinstance(q, bool) or not isinstance(q, (int, float)) or not abs(q) < 1e12 for q in at):
        raise EditError("Where a piece lay is three numbers")
    if not isinstance(base, (list, tuple)) or len(base) not in (0, 2) or base and not isinstance(base[1], str):
        raise EditError("What the place showed is a value and where it came from")
    return Row(no, run, piece, field_, to, _plain(d.get("was")), text(d.get("why", "")), source, sure, by, wall,
               tuple(float(q) for q in at), tuple(_plain(list(base))), bool(d.get("off", False)))


# ------------------------------------------------------------------------------------------------------------ the layer

class Layer:
    """All changes of a place. ``runs`` = {run: {"ask", "helper", "level", "when"}} of the AI's runs; the user's own are run "hand"."""

    def __init__(self, rows=(), runs: dict | None = None):
        self.rows: list = list(rows)
        self.runs: dict = dict(runs or {})
        self.notes: list = []

    def __len__(self):
        return len(self.rows)

    @property
    def next(self) -> int:
        return max((r.no for r in self.rows), default=0) + 1

    def row(self, no: int) -> Row | None:
        return next((r for r in self.rows if r.no == no), None)

    def add(self, rows, run: str = "", about: dict | None = None) -> list:
        """Takes rows in, each with a number of its own; what is put gets its name here (``thing/<run>.<number>``), and rows
        that speak of it follow. Returns the rows as they stand in the layer."""
        rows = list(rows)
        if run and not _RUN.fullmatch(str(run)):
            raise EditError("A run's name is letters, digits, - and _ (at most 40)")
        if len(self.rows) + len(rows) > LAYER_MOST:
            raise EditError(f"A place keeps at most {LAYER_MOST:,} changes: take back what is no longer needed first")
        n, names, out = self.next, {}, []
        taken = {r.piece for r in self.rows if r.field == "put"}
        for r in rows:
            q = Row(n, run or r.run, r.piece, r.field, r.to, r.was, r.why, r.source, r.sure, r.by, r.wall, r.at, r.base, r.off)
            if r.field == "put":
                kind, _s, own = r.piece.partition("/")
                if not own.startswith(f"{r.run}.") or not own[len(r.run) + 1:].isdigit() or r.piece in taken:
                    k = n                                  # (a name a card gave it stays: other cards speak of it)
                    while f"{kind}/{q.run}.{k}" in taken:
                        k += 1
                    q.piece = names[r.piece] = f"{kind}/{q.run}.{k}"
                taken.add(q.piece)
            out.append(q)
            n += 1
        for q in out:
            q.piece = names.get(q.piece, q.piece)
        self.rows += out
        if about and out:
            self.runs[out[0].run] = {str(k): text(v) for k, v in about.items()}
        return out

    def hand(self, book: Book, piece: str, field_: str, to, wall: str = "") -> Row:
        """The user's own change; ``EditError`` when the piece cannot be that at all (a roof steeper than the app makes one)."""
        p = book.piece(piece)
        if p is not None and p.kind == "building" and field_ in ("roof", "pitch", "roof_look", "windows", "shop"):
            v = clean(p.kind, field_, to)
            now = _follow(p, {**lay(book, self).changed.get(piece, {}), field_: {wall: v} if FIELDS[field_].wall else v})
            now = {k: q for k, q in now.items() if q is not None}
            bad = next((q for q in Rules(book)._faults(p, now) if q[0] == field_), None)
            if bad is not None:
                raise EditError(bad[2])
        return self.add([make_row(book, None, piece, field_, to, "", "hand", "sure", "hand", wall)], "hand")[0]

    def _some(self, run, kind, piece, nos, field_, by=None) -> list:
        if run is None and kind is None and piece is None and nos is None and field_ is None:
            return []                                      # never everything by accident
        nos = None if nos is None else set(nos)
        return [r for r in self.rows if (run is None or r.run == run) and (kind is None or r.piece.partition("/")[0] == kind)
                and (piece is None or r.piece == piece) and (nos is None or r.no in nos) and (field_ is None or r.field == field_)
                and (by is None or r.by == by)]

    def take_back(self, run=None, kind=None, piece=None, nos=None, field=None, by=None) -> list:
        """Takes changes back – a whole run, everything of a kind of piece, one piece, single rows, one field (all that is named must
        hold). They stay in the layer, switched off. ``by`` = "ai": never the user's own. Returns the rows taken back now."""
        out = [r for r in self._some(run, kind, piece, nos, field, by) if not r.off]
        for r in out:
            r.off = True
        return out

    def put_back(self, nos) -> list:
        out = [r for r in self._some(None, None, None, nos, None) if r.off]
        for r in out:
            r.off = False
        return out

    def to_data(self) -> dict:
        return {"v": FORMAT, "runs": self.runs, "rows": [r.to_data() for r in self.rows]}

    @classmethod
    def from_data(cls, d) -> "Layer":
        """The layer of a project. A row it cannot read is left out and said in ``notes``; a newer app's layer is refused."""
        if not isinstance(d, dict) or not isinstance(d.get("rows", []), list) or not isinstance(d.get("runs", {}), dict):
            raise EditError("The list of changes in this project is damaged")
        if isinstance(d.get("v"), (int, float)) and d["v"] > FORMAT:
            raise EditError("The changes in this project were made with a newer version of the app")
        out = cls(runs={text(k, 40): v for k, v in d.get("runs", {}).items() if isinstance(v, dict)})
        seen, puts = set(), set()
        for q in d.get("rows", []):
            try:
                r = read_row(q)
            except EditError as e:
                out.notes.append(f"A change could not be read and is left out: {e}")
                continue
            if r.no in seen or r.no == 0:
                r.no = max(seen, default=0) + 1
            if r.field == "put" and r.piece in puts:
                out.notes.append(f"{r.piece} was put twice: the second is left out")
                continue
            if r.field == "put":
                puts.add(r.piece)
            seen.add(r.no)
            out.rows.append(r)
        return out


def make_row(book: Book, laid, piece: str, field_: str, to, why: str = "", source: str = "usual", sure: str = "guess", by: str = "ai",
             wall: str = "", run: str = "run") -> Row:
    """One row, checked, with what the piece shows now (``laid`` = the ``Laid`` it was seen in, None = without changes)."""
    d = {"piece": piece, "field": field_, "to": to, "why": why if isinstance(why, str) else "", "source": source, "sure": sure, "by": by,
         "wall": wall, "run": run}
    r = read_row(d)
    if field_ == "put":
        return r
    p = laid.piece(piece) if laid is not None else book.piece(piece)
    if p is None:
        raise EditError(f"There is no {piece} here")
    if FIELDS[field_].wall and wall not in [w[0] for w in p.walls]:
        raise EditError(f"{p.words} ({piece}) has no wall {wall}: {walls_words(p)}")
    clean(p.kind, field_, to)
    now = laid.values(piece) if laid is not None else p.values
    r.was = _now(now, r)
    r.at = (*p.at, round(p.area, 1))
    if wall:
        w = next(q for q in p.walls if q[0] == wall)
        r.at += _wall_at(p, w)
    own = "style" if field_ == "fence" else field_
    if own in p.values and own not in ("windows", "along"):
        r.base = (p.values[own], p.sources.get(own, "guess"))
    return r


def _wall_at(p: Piece, w) -> tuple:
    return round((w[2][0] + w[3][0]) / 2 - p.at[0], 2), round((w[2][1] + w[3][1]) / 2 - p.at[1], 2), round(math.dist(w[2], w[3]), 2)


def _now(values: dict, r: Row):
    v = values.get(r.field if r.field != "fence" else "style")
    if FIELDS[r.field].wall:
        return (v or {}).get(r.wall)
    if r.field == "along":
        return (v or {}).get(r.to["thing"])
    return v


# -------------------------------------------------------------------------------------------------------------- laying

@dataclass(frozen=True)
class State:
    state: str                             # "laid" | "covered" | "aside" | "off"
    words: str = ""


@dataclass
class Put:
    """A thing or fence the layer puts there."""
    name: str
    what: str
    x: float = 0.0
    y: float = 0.0
    turn: float = 0.0
    row: int = 0
    fence: dict | None = None


class Laid:
    """The layer over a place: ``values(name)``, ``states`` {row number: ``State``}, ``things`` / ``fences`` (``Put``), ``gone``, ``changed`` =
    {piece: {field: value}} of what differs from the place itself."""

    def __init__(self, book: Book):
        self.book = book
        self.states: dict = {}
        self.changed: dict = {}
        self.things: list = []
        self.fences: list = []
        self.gone: set = set()
        self.rows: dict = {}
        self.rules: Rules | None = None
        self.plots: dict = {}
        self._put: dict = {}

    def piece(self, name: str) -> Piece | None:
        """A piece of the place, or a thing / fence the layer put there."""
        p = self.book.piece(name)
        if p is None and name in self._put:
            q = self._put[name]
            if q.fence is not None:
                s = np.array(q.fence["points"], float)
                return Piece(name, "fence", q.fence["style"], at=tuple(s[len(s) // 2]), shape=[s], values={k: q.fence[k] for k in ("style", "height")},
                             refs={"wide": 0.3})
            t = THINGS[q.what]
            return Piece(name, "thing", t.words, at=(q.x, q.y), size=(t.w, t.d), area=t.w * t.d,
                         values={"what": q.what, "at": [q.x, q.y], "turn": q.turn})
        return p

    def values(self, name: str) -> dict:
        p = self.piece(name)
        v = {**(p.values if p is not None else {}), **self.changed.get(name, {})}
        return {k: q for k, q in v.items() if q is not None}

    @property
    def aside(self) -> list:
        """[(row, sentence)] of what is kept but not laid."""
        return [(self.rows[n], s.words) for n, s in self.states.items() if s.state == "aside"]

    def count(self) -> dict:
        out = {"laid": 0, "covered": 0, "aside": 0, "off": 0}
        for s in self.states.values():
            out[s.state] += 1
        return out


def _elsewhere(r: Row, p: Piece) -> str:
    """Why a row no longer fits the piece of its name; "" = it does."""
    if p.kind not in FIELDS[r.field].kinds:
        return f"{p.words} ({p.name}) is a {KIND_WORDS[p.kind]} now: it has no '{FIELDS[r.field].words}'"
    if p.kind != "thing" and r.at:
        far = math.dist(r.at[:2], p.at)
        if far > max(10.0, 0.6 * max(p.size or (0.0,))):
            return f"{p.words} ({p.name}) stands {far:.0f} m from where it stood when this was changed"
        if p.kind == "building" and r.at[2] > 0 and not 0.5 < p.area / r.at[2] < 2.0:
            return f"{p.words} ({p.name}) is {'much bigger' if p.area > r.at[2] else 'much smaller'} than when this was changed"
    own = "style" if r.field == "fence" else r.field
    if r.by == "ai" and r.base and own in p.values:
        now, src = p.values[own], p.sources.get(own, "guess")
        if src in KNOWN and (now != r.base[0] or r.base[1] not in KNOWN):
            f = FIELDS[r.field].words
            return f"the map now says it itself: {f} {value_words(r.field, now)}" + ("" if now == r.to else f" (this change said {value_words(r.field, r.to)})")
    return ""


def _wall_now(r: Row, p: Piece) -> str:
    """The wall a row means: the one that looks the same way and lies where it lay; "" = there is none, or it cannot be told."""
    f = int(r.wall.rstrip("abcdefghijklmnopqrstuvwxyz"))
    near = [w for w in p.walls if abs((w[1] - f + 180) % 360 - 180) <= 20]
    if len(r.at) == 6:
        x, y, L = r.at[3:]
        got = sorted((math.dist((x, y), (q := _wall_at(p, w))[:2]) + 0.5 * abs(L - q[2]), w[0]) for w in near)
        if len(got) == 1 and got[0][0] < max(3.0, 0.6 * L) or got and got[0][0] < max(1.5, 0.25 * L) and (len(got) == 1 or got[1][0] - got[0][0] > 0.5):
            return got[0][1]
        return ""
    if r.wall in [w[0] for w in p.walls]:
        return r.wall
    return near[0][0] if len(near) == 1 else ""


def lay(book: Book, layer: Layer, extra=(), *, unresolved=()) -> Laid:
    """The layer over the place, nothing written. ``extra`` = rows on trial, after all others, with numbers of their own."""
    if unresolved:
        raise EditError(f"{unresolved[0][1]}. Ask before replacing this place")
    out = Laid(book)
    rows = [*layer.rows, *extra]
    out.rows = {r.no: r for r in rows}
    states = out.states
    pieces: dict = {}
    keys: dict = {}
    hands: set = set()
    put: dict = {}
    for r in rows:
        if r.field == "put" and not r.off:
            put.setdefault(r.piece, r)
    for r in rows:
        if r.off:
            states[r.no] = State("off", "taken back")
            continue
        if r.field == "put":
            if put[r.piece] is not r:
                states[r.no] = State("aside", f"{r.piece} is put already")
            continue
        key = r.key
        if r.piece not in pieces:
            pieces[r.piece] = book.piece(r.piece)
        p = pieces[r.piece]
        if p is not None:
            no = _elsewhere(r, p)
            if not no and r.wall:
                wall = _wall_now(r, p)
                key = (r.piece, r.field, wall)
                no = "" if wall else (f"the wall of {p.words} ({p.name}) that looked {compass(int(r.wall.rstrip('abcdefghijklmnopqrstuvwxyz')))} "
                                      f"is no longer there, or cannot be told from another")
            if no:
                states[r.no] = State("aside", no)
                continue
        elif r.piece not in put:
            old = book.gone.get(r.piece)
            states[r.no] = State("aside", f"{old.words} ({r.piece}) is no longer there" if old is not None else f"there is no {r.piece} here")
            continue
        elif r.by != "hand" and put[r.piece].by == "hand":
            states[r.no] = State("covered", "you put it there yourself: it stays as you made it")
            continue
        keys.setdefault(key, []).append(r)
        if r.by == "hand":
            hands.add(r.piece)
    for q in keys.values():
        q.sort(key=lambda r: (r.by == "hand", r.no))
    win = {k: q[-1] for k, q in keys.items()}

    def lose(key, why: str) -> None:
        """The winner cannot be: the one under it, if there is one."""
        states[win[key].no] = State("aside", why)
        keys[key].pop()
        if keys[key]:
            win[key] = keys[key][-1]
        else:
            del win[key]

    # ---- a number for a whole area: every building in it that has none of its own
    areas = [(k[0], win[k].to) for k in win if k[1] == "number" and k[0].partition("/")[0] in _AREA]
    # ---- taken away
    for key in [k for k in win if k[1] == "gone"]:
        while key in win and win[key].by == "ai" and win[key].to and key[0] in hands:
            states[win[key].no] = State("covered", "you changed it yourself: it stays")
            keys[key].pop()
            if keys[key]:
                win[key] = keys[key][-1]
            else:
                del win[key]
        if key in win and win[key].to:
            out.gone.add(key[0])
    # ---- the height up to the roof is only ever the user's: an AI's storeys give way to it, the user's own later ones replace it
    for key in [k for k in win if k[1] == "eaves"]:
        other = (key[0], "storeys", "")
        while other in win and win[other].by == "ai":
            no = win[other].no
            lose(other, "")
            states[no] = State("covered", "you set the height of this building yourself: it stays")
        if other in win and win[other].no > win[key].no:
            no = win[key].no
            lose(key, "")
            states[no] = State("covered", "you changed the storeys after it")
    changed = out.changed
    by_piece: dict = {}
    for key in win:
        by_piece.setdefault(key[0], []).append(key)
    out.rules = rules = Rules(book, out.gone, out.values)
    # ---- the pieces of the place
    reserved = []
    for name, mine in sorted(by_piece.items(), key=lambda item: item[0] not in hands):
        p = pieces.get(name)
        if p is None:
            continue
        own: set = set()                                   # what the user, or the place itself, made against a rule: as it is
        while True:
            v: dict = {}
            for key in sorted((k for k in mine if k in win), key=lambda k: win[k].order):
                r = win[key]
                if FIELDS[r.field].wall:
                    v.setdefault(r.field, {})[key[2]] = r.to
                elif r.field == "along":
                    v.setdefault("along", {})[r.to["thing"]] = r.to
                else:
                    v["style" if r.field == "fence" else r.field] = r.to
            if p.kind != "building" or name in out.gone:
                break
            now = _follow(p, v)
            bad = rules.building_fault(p, now, own)
            if bad is None:
                if any(k in v for k in world_plots.FIELDS):
                    parts, obstacle = world_plots.plan(out, p, v, reserved)
                    if obstacle:
                        field, why, *clashes = obstacle
                        # Preserve hand rows and earlier choices when two parts need the same space.
                        if not clashes:
                            clashes.append(("setback", ""))
                        if field in ("drive", "path") and v.get("parked"):
                            clashes.append(("parked", ""))
                        choices = [(name, field, ""), *((name, f, wall) for f, wall in clashes)]
                        key = max((k for k in choices if k in win), key=lambda k: (win[k].by != "hand", win[k].no))
                        lose(key, f"The {FIELDS[field].words} of {name} {why}")
                        continue
                    out.plots[name] = parts
                v = _differs(p, now, v)
                break
            key = _guilty(win, name, p, bad, v)
            if key is None:
                own.add(bad[:2])
                continue
            lose(key, bad[2])
        changed[name] = v
    for name, n in areas:
        a = book.pieces.get(name)
        if a is None:
            continue
        for p in book.in_box(*a.bounds(), ("building",)):
            if p.name not in out.gone and "number" not in changed.get(p.name, {}) and _covers(a, p.at):
                changed.setdefault(p.name, {})["number"] = zlib.crc32(f"{n} {p.name}".encode()) % 1_000_000
    # ---- what is put and what stands along the streets, the user's first
    along = [win[k] for k in win if k[1] == "along" and win[k].to["every"] and pieces.get(k[0]) is not None]
    left = ALONG_MOST
    for r in sorted([*put.values(), *along], key=lambda r: (r.by != "hand", r.field == "along", r.field == "put" and "points" not in r.to, r.no)):
        if r.field == "along":
            n, skipped, left = _set_along(out, rules, pieces[r.piece], r, left)
            states[r.no] = State("laid", plural(n, "place") + (f", {skipped} left out at doors, crossings and other things" if skipped else "")
                                 + ("" if left > 0 else f"; the rest is left out: at most {ALONG_MOST:,} places along all streets are looked at"))
            continue
        n = r.piece
        here = {k[1]: win[k] for k in by_piece.get(n, ()) if k in win}
        if n in out.gone:
            states[r.no] = State("covered", "taken away again")
            continue
        if "points" in r.to:
            f = dict(r.to)
            for k, w in (("height", "height"), ("fence", "style")):
                if k in here:
                    f[w] = here[k].to
            why = rules.why_not_fence(f["points"], f["gates"]) if r.by != "hand" else ""
            if why:
                states[r.no] = State("aside", why)
                continue
            q = Put(n, f["style"], fence=f, row=r.no)
            rules.add_fence(n, f["points"], f["gates"])
            out.fences.append(q)
        else:
            got = None
            x, y, turn = r.to["x"], r.to["y"], r.to["turn"]
            for _k in range(1 + len(keys.get((n, "at", ""), ())) + len(keys.get((n, "turn", ""), ()))):
                at, tn = win.get((n, "at", "")), win.get((n, "turn", ""))
                x, y = at.to if at is not None else (r.to["x"], r.to["y"])
                turn = tn.to if tn is not None else r.to["turn"]
                last = max((q for q in (at, tn) if q is not None), key=lambda q: q.no, default=r)
                why = rules.why_not_thing(r.to["what"], x, y, turn) if last.by != "hand" else ""
                if not why:
                    got = (x, y, turn)
                    break
                if last is r:
                    states[r.no] = State("aside", why)
                    break
                lose(last.key, why)
            if got is None:
                states.setdefault(r.no, State("aside", "it does not fit there"))
                continue
            q = Put(n, r.to["what"], *got, row=r.no)
            rules.add_thing(n, q.what, *got)
            out.things.append(q)
        out._put[n] = q
        states[r.no] = State("laid")
    # ---- what became of every row
    for key, q in keys.items():
        name = key[0]
        for r in q:
            if r.no in states:
                continue
            w = win.get(key)
            if name not in pieces or pieces[name] is None:
                if name not in out._put and name not in out.gone:
                    states[r.no] = State("aside", f"{name} is not laid")
                    continue
            if name in out.gone and r.field != "gone":
                states[r.no] = State("covered", "the piece is taken away")
            elif w is r:
                states[r.no] = State("laid")
            else:
                states[r.no] = State("covered", "you changed it yourself" if w is not None and w.by == "hand" else "a later change lies over it")
    return out


def _covers(a: Piece, at) -> bool:
    from . import real_shapes as P
    k = np.zeros(1, bool)
    for s in a.shape:
        k ^= P.inside(s, np.array([at[0]]), np.array([at[1]]))
    return bool(k[0])


def _follow(p: Piece, v: dict) -> dict:
    """What goes along with a change: another roof brings a covering and a pitch that go with it, storeys the height."""
    now = {**p.values, **v}
    if now.get("roof") == "flat":
        if "pitch" not in v:
            now.pop("pitch", None)
        if "roof_look" not in v and (now.get("roof_look") or "").split()[:1] and now["roof_look"].split()[0] in WLK.SLOPED_ONLY:
            now["roof_look"] = "bitumen black"
    elif "roof" in v:
        lo, hi = pitch_range(now["roof"])
        if "pitch" not in v and not lo <= now.get("pitch", 0.0) <= hi or "pitch" not in now:
            now["pitch"] = min(max({"mono": 8.0, "barrel": 25.0}.get(now["roof"], 38.0 if min(p.size) <= 16.0 else 15.0), lo), hi)
        if "roof_look" not in v and p.values.get("roof") == "flat" and now["pitch"] >= 20.0:
            now["roof_look"] = "tiles_pan red"
    if "storeys" in v and "eaves" not in v:
        now["eaves"] = round(v["storeys"] * float(p.refs.get("floor", 2.9)) + 0.3, 2)
        if p.values.get("storeys") == v["storeys"]:
            now["eaves"] = p.values.get("eaves", now["eaves"])
    return now


def _differs(p: Piece, now: dict, v: dict) -> dict:
    """What of ``now`` is not the place's own; None = it has none any more (a flat roof no pitch)."""
    return {**{k: q for k, q in now.items() if k not in p.values or p.values[k] != q or k in v}, **{k: None for k in p.values if k not in now}}


def _guilty(win: dict, name: str, p: Piece, bad: tuple, v: dict):
    """The row to drop for a fault: the one that says it, else the roof or storeys it hangs on; never the user's own."""
    field_, wall, _why = bad
    tries = [(name, field_, wall)]
    if field_ in ("pitch", "roof_look"):
        tries.append((name, "roof", ""))
    if field_ in ("windows", "shop"):
        tries.append((name, "storeys", ""))
    for k in tries:
        if k in win and win[k].by == "ai":
            return k
    return None


def _set_along(out: Laid, rules: Rules, p: Piece, r: Row, left: int) -> tuple:
    """Things every so many metres along a street, beside it; where a rule says no, one is left out. ``left`` = places it may still try."""
    t = THINGS[r.to["thing"]]
    q = p.shape[0]
    d = np.hypot(*np.diff(q, axis=0).T)
    s = np.concatenate([[0.0], np.cumsum(d)])
    walk = p.refs.get("outer", p.refs["wide"]) - p.refs["wide"] > 1.0
    off = 0.5 * p.refs["wide"] + 0.35 + t.d / 2 if walk and min(t.w, t.d) <= SMALL else 0.5 * p.refs.get("outer", p.refs["wide"]) + 0.3 + t.d / 2
    n = skipped = 0
    every = max(r.to["every"], ALONG_LEAST)
    at = every / 2
    while at < s[-1]:
        i = min(int(np.searchsorted(s, at, side="right")) - 1, len(d) - 1)
        dx, dy = (q[i + 1] - q[i]) / max(d[i], 1e-9)
        x, y = q[i] + (q[i + 1] - q[i]) * (at - s[i]) / max(d[i], 1e-9)
        for side in (1, -1):
            if r.to["side"] == ("right" if side > 0 else "left"):
                continue
            if left <= 0:
                return n, skipped, 0
            left -= 1
            a, b = round(float(x - side * dy * off), 2), round(float(y + side * dx * off), 2)
            turn = round(math.degrees(math.atan2(dy, dx)) + (0.0 if side > 0 else 180.0), 1)
            if rules.why_not_thing(r.to["thing"], a, b, turn):
                skipped += 1
                continue
            name = f"{p.name}/{r.to['thing']}.{round(at):d}{'l' if side > 0 else 'r'}"
            rules.add_thing(name, r.to["thing"], a, b, turn)
            out.things.append(Put(name, r.to["thing"], a, b, turn, r.no))
            n += 1
        at += every
    return n, skipped, left


# ------------------------------------------------------------------------------------------------- the user's own changes

def hand_changes(before: Book, now: Book) -> list:
    """What the user changed in the tabs, as rows of their own hand: ``before`` = the book of the place as it was made (with the
    layer written), ``now`` = the book of what stands in the project. ``layer.add(rows, "hand")`` keeps them."""
    out = []
    for name, p in before.pieces.items():
        q = now.pieces.get(name)
        if q is None:
            if "gone" in FIELDS and p.kind in FIELDS["gone"].kinds:
                out.append(make_row(before, None, name, "gone", True, "", "hand", "sure", "hand"))
            continue
        for f, v in q.values.items():
            g = "fence" if f == "style" and p.kind == "fence" else f
            if g in FIELDS and p.kind in FIELDS[g].kinds and p.values.get(f) != v and not FIELDS[g].wall:
                try:
                    out.append(make_row(before, None, name, g, v, "", "hand", "sure", "hand"))
                except EditError:
                    continue                               # (what the tab can do and this list has no word for stays the tab's)
    return out


def _same_outline(a, b):
    """Compare every edge, including courtyards, allowing for the book's centimetre rounding."""
    remaining = list(b)
    for ring in a:
        for i, other in enumerate(remaining):
            if ring.shape != other.shape:
                continue
            if any(np.allclose(ring, np.roll(order, -k, axis=0), atol=.01, rtol=0)
                   for order in (other, other[::-1])
                   for k in np.flatnonzero(np.max(np.abs(order - ring[0]), axis=1) <= .01)):
                remaining.pop(i)
                break
        else:
            return False
    return not remaining


def hand_notes(before: Book, now: Book, question=()) -> list:
    """[(piece, sentence)] of what the user changed in the tabs that has no row here: windows and doors, the outline, a new house. Whoever
    makes the place again must ask first. Include any extra changes from the app's replacement question, e.g. face colours."""
    out = []
    for n, q in now.pieces.items():
        if q.kind != "building":
            continue
        p = before.pieces.get(n)
        if p is None:
            out.append((n, f"{q.words} ({n}) is new"))
        elif not _same_outline(p.shape, q.shape):
            out.append((n, f"{q.words} ({n}) has another outline"))
        elif p.refs.get("open") != q.refs.get("open"):
            out.append((n, f"{q.words} ({n}) has other windows or doors"))
    changed = [key for key, value in before.question.items() if value != now.question.get(key)]
    if not before.question and now.question:
        changed.append("Earlier ground colours, paint and gardens could not be compared")
    out.extend(("", str(words)) for words in dict.fromkeys([*changed, *question]) if words)
    return [(name, f"{words} – kept only by the question") for name, words in out]


# ------------------------------------------------------------------------------------------------------- the list as a file

@dataclass
class FileRead:
    """What a file holds: ``rows`` for the cards, ``aside`` = [(what, why)] of rows that cannot be used, ``run`` = its head."""
    rows: list = field(default_factory=list)
    aside: list = field(default_factory=list)
    run: dict = field(default_factory=dict)


def file_text(book: Book, rows, run: dict | None = None) -> str:
    """Rows as the text of a ``.frworld`` file; the user's own hand is never written into one."""
    rows = [r for r in rows if r.by != "hand" and not r.off]
    head = {"fresing": "changes to a place", "format": FORMAT, "place": {"lat": round(book.lat, 7), "lon": round(book.lon, 7)},
            "run": {k: text(v) for k, v in (run or {}).items() if k in ("ask", "helper", "when", "id")}}
    d = json.dumps(head, ensure_ascii=False)
    body = ",\n".join(json.dumps(r.to_data(), ensure_ascii=False) for r in rows)
    return d[:-1] + ', "rows": [\n' + body + ("\n" if rows else "") + "]}\n"


def write_file(path, book: Book, rows, run: dict | None = None) -> None:
    raw = file_text(book, rows, run).encode()
    if len(raw) > FILE_MOST or sum(1 for r in rows if r.by != "hand" and not r.off) > FILE_ROWS:
        raise WorldFileError(f"A list holds at most {FILE_ROWS:,} changes and {FILE_MOST // 1_000_000} MB: write one run at a time")
    tmp = f"{os.fspath(path)}.part"
    with open(tmp, "wb") as f:
        f.write(raw)
    os.replace(tmp, path)


def _refuse(v):
    raise ValueError(v)


def _pairs(p):
    d = dict(p)
    if len(d) != len(p):
        raise ValueError("a name twice")
    return d


def read_file(source, book: Book) -> FileRead:
    """A ``.frworld`` file (a path, or its bytes) for this place. Nothing in it is trusted: what does not read as a list of changes
    is refused, a single bad row or one about a piece that is not here is set aside with its reason."""
    if isinstance(source, (bytes, bytearray)):
        raw = bytes(source)
    else:
        try:
            with open(source, "rb") as f:
                raw = f.read(FILE_MOST + 1)
        except (OSError, ValueError, TypeError) as e:
            raise WorldFileError("The list cannot be opened") from e
    if len(raw) > FILE_MOST:
        raise WorldFileError(f"This list is bigger than {FILE_MOST // 1_000_000} MB: no list of changes is")
    try:
        d = json.loads(raw.decode("utf-8-sig"), parse_constant=_refuse, object_pairs_hook=_pairs)
    except (ValueError, RecursionError) as e:
        raise WorldFileError("This is no list of changes to a place, or it is damaged") from e
    if not isinstance(d, dict) or d.get("fresing") != "changes to a place" or not isinstance(d.get("rows"), list):
        raise WorldFileError("This is no list of changes to a place")
    if isinstance(d.get("format"), bool) or not isinstance(d.get("format"), int) or d["format"] < 1:
        raise WorldFileError("This list does not say its format")
    if d["format"] > FORMAT:
        raise WorldFileError("This list was made by a newer version of the app: update the app first")
    extra = [k for k in d if k not in ("fresing", "format", "place", "run", "rows")]
    if extra:
        raise WorldFileError(f"There is no '{text(extra[0], 40)}' in a list of changes")
    p = d.get("place")
    if not isinstance(p, dict) or any(isinstance(p.get(k), bool) or not isinstance(p.get(k), (int, float)) or not abs(p[k]) <= 180 for k in ("lat", "lon")):
        raise WorldFileError("This list does not say which place it is for")
    if math.hypot((p["lat"] - book.lat) * 111_195, (p["lon"] - book.lon) * 111_195 * math.cos(math.radians(book.lat))) > 1.0:
        raise WorldFileError(f"This list is for another place ({p['lat']:.4f}, {p['lon']:.4f})")
    if len(d["rows"]) > FILE_ROWS:
        raise WorldFileError(f"This list holds {len(d['rows']):,} changes: at most {FILE_ROWS:,} are taken")
    run = d.get("run", {})
    out = FileRead(run={k: text(v) for k, v in run.items() if k in ("ask", "helper", "when", "id") and isinstance(v, str)} if isinstance(run, dict) else {})
    puts = set()
    for k, q in enumerate(d["rows"]):
        try:
            r = read_row(q, stranger=True)
        except EditError as e:
            out.aside.append((f"row {k + 1}", str(e)))
            continue
        r.off = False
        if r.field == "put":
            if r.piece in puts:
                out.aside.append((f"row {k + 1}", f"{r.piece} is put twice"))
                continue
            puts.add(r.piece)
        elif r.piece not in puts:
            p_ = book.piece(r.piece)
            if p_ is None:
                out.aside.append((f"row {k + 1}", f"there is no {r.piece} here"))
                continue
            wall = _wall_now(r, p_) if r.wall else ""
            if r.wall and not wall:
                out.aside.append((f"row {k + 1}", f"{p_.words} ({r.piece}) has no wall {r.wall}: {walls_words(p_)}"))
                continue
            try:                                           # what stands there now the place says, not the list
                q_ = make_row(book, None, r.piece, r.field, r.to, wall=wall)
            except EditError as e:
                out.aside.append((f"row {k + 1}", str(e)))
                continue
            r.at, r.base, r.was = r.at or q_.at, r.base or q_.base, q_.was
        else:
            r.was = None
        if r.field == "put":
            r.was = None
        out.rows.append(r)
    return out


from .world_draw import Written, write  # noqa: E402,F401  (it reads the fields above)
