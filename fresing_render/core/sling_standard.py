"""A company's own sling colours and sizes (task 0657a; designed in ``tasks/0657_prep/DESIGN.md``) – plain Python, no
Blender.

A **sling table** says, per kind of textile sling (round sling EN 1492-2, web sling EN 1492-1), which WLLs a company
keeps and, per WLL, the colour, the width, the loaded thickness (and a web sling's sewn eye, its tracer stripes) and the
lengths it keeps. The built-in table (``builtin()``) is today's EN 1492 colour code with 0602's planning sizes – the
app looks exactly as before when no company table is there.

**Where it lives:** a lifting equipment library item of kind ``sling_standard`` (format 1.1 – only an addition), one
folder ``<name>/<name>.json`` in a "Lifting equipment" folder of Locations (task 0272) – so a company's set-up file
(``.frsetup``, content ``Lifting equipment/…``) brings it with no new set-up code, and a department or a user may have
their own. ``choose`` picks the one in use.

**What a project keeps:** when a sling is picked (strip, card, the Size row) its row is **stamped into the node**
(``stamp``: ``colour``, ``width``, ``thickness``, ``eye``, ``stripes`` + ``std`` = the table's id, name and version).
Every reader takes the node's own values first (``look``), so a project keeps its look on a PC without the company
folder, and a newer table changes nothing by itself (``newer`` says so; the user takes it with one button).

The file::

    {"format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard",
     "name": "Example Lifting Ltd slings", "id": "8b1c…", "version": 3, "source": "…",
     "units": {"mass": "t", "length": "m"}, "saved_by": "anna", "saved_on": "2026-12-22T14:05",
     "slings": {
       "round_sling": {"rows": [{"wll": 1, "colour": "violet", "width": 45, "thickness": 6},
                                {"wll": 3.2, "colour": "#1E88E5", "width": 62, "thickness": 8, "default": true}, …],
                       "lengths": [1, 1.5, 2, 3, 4, 6]},
       "web_sling":   {"rows": [{"wll": 2, "colour": "#2E7D32", "width": 50, "thickness": 7, "eye": 300,
                                  "stripes": 2}, …],
                       "lengths": [1, 2, 3, 4]}}}

WLL straight in the file's mass unit (t, kg or lb), lengths in its length unit (m, mm or ft) – ``read`` turns them into
t and m; a table that does not say its units, or whose WLL cannot be right for the sling's own size (500 "t" on a strap
of 40 x 6 mm), is refused (task 0833c). Widths / thickness / eye are always mm. The app writes t and m. A colour is an EN 1492 name (``NAMES``) or
"#RRGGBB" (screen values, as the material library's colour texts). ``default`` (owner's Q4, at most one row per kind):
the size a new sling from the strip gets; without one, 2 t or the row nearest it (``default_row``). ``id`` stays the
same through a table's versions; ``version`` is raised at every save. A table saved under another name is another table
with an ``id`` of its own; two names on one ``id`` (files made before task 0833c, or a copied item) are told apart by the
name (``same_table``, ``key_of``).

**One kind per block** (``slings`` = kind -> block): today ``round_sling`` and ``web_sling``. The owner wants chains and
wire ropes too (Q7, task 0657e): they will be two more kinds of block (``chain``, ``wire_rope``) with their own columns
(grade, WLL per size and legs, tag colour) – until then the file refuses them in words.

**One shade per EN colour** (owner's Q5): ``NAMES`` is the only table of the EN colour code's shades – the 3D view
(``lifting_shapes.SLING_COLOURS``) and the node pictures (``lifting_pictures.SLING_RGB``) are made from it.
"""

from __future__ import annotations

import math
import re
import uuid
from dataclasses import dataclass, field

KIND = "sling_standard"
DEFAULT_WLL = 2.0                # t: a new sling's size when the table marks none (today's strip pieces)
TEXTILE = ("round_sling", "web_sling")
TITLES = {"round_sling": "Round sling", "web_sling": "Web sling"}
BUILTIN_ID = "builtin:EN1492"
BUILTIN_NAME = "EN 1492 colour code (built-in)"
LEVEL_ORDER = ("company", "department", "mine")
#: EN 1492-1 / -2 colour names (``lifting_gear.ROUND_COLOURS``) -> screen colour "#RRGGBB" of the same look
NAMES = {"violet": "#7A3D9E", "green": "#2F8A3A", "yellow": "#E3B314", "grey": "#8A8C8E", "red": "#C0302A",
         "brown": "#6E4424", "blue": "#2F5FBF", "orange": "#E3731A"}
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
MAX_ROWS = 40
MAX_LENGTHS = 40
MAX_STRIPES = 20
LATER = ("chain", "wire_rope")   # task 0657e
#: MPa on a textile sling's loaded section at its WLL (EN 1492's are 18 – 55): above, no fibre there is could carry it at a
#: sling's safety factor 7 (the strongest, 3500 MPa / 7 = 500, with room for a size half typed); below, the WLL is next to
#: nothing for the sling. A WLL in the wrong one of t / kg is a factor 1000 off and falls outside
STRESS = (0.5, 1000.0)
_MASS_TEXT = re.compile(r"(?:\bwll\b\s*:?\s*)?(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(tonnes|tonne|tons|ton|t|kg|lbs|lb)\b", re.I)


class StandardError(ValueError):
    """A refusal, in plain words."""


@dataclass
class Row:
    wll: float                    # t, straight
    colour: str                   # an EN name or "#RRGGBB"
    width: float                  # mm: a round sling's ONE strand flattened, a web sling's band
    thickness: float              # mm, loaded
    eye: float = 0.0              # mm, a web sling's sewn eye (0 = the table's rule)
    stripes: int | None = None    # a web sling's tracer stripes (None = one per tonne)
    label: str = ""
    default: bool = False         # the size a new sling of this kind gets (owner's Q4)

    def to_data(self) -> dict:
        d = {"wll": self.wll, "colour": self.colour, "width": self.width, "thickness": self.thickness}
        if self.eye:
            d["eye"] = self.eye
        if self.stripes is not None:
            d["stripes"] = self.stripes
        if self.label:
            d["label"] = self.label
        if self.default:
            d["default"] = True
        return d


@dataclass
class Standard:
    id: str
    name: str
    version: int = 1
    rows: dict = field(default_factory=dict)       # kind -> [Row] (sorted by WLL)
    lengths: dict = field(default_factory=dict)    # kind -> [m]
    source: str = ""
    level: str = ""                                # company / department / mine ("" = built-in)
    path: str = ""
    warnings: list = field(default_factory=list)
    saved_by: str = ""                             # who saved the file and when, if it says so (task 0833c)
    saved_on: str = ""

    @property
    def builtin(self) -> bool:
        return self.id == BUILTIN_ID

    def row(self, kind: str, wll_t: float) -> Row | None:
        """The row of a WLL. A WLL written with six figures ("9.61616" for 21,200 lb = 9.616158 t) or kept in 32 bits finds
        its row too: the nearest within that rounding."""
        w = float(wll_t)
        near = [r for r in self.rows.get(kind, ()) if abs(r.wll - w) <= max(1e-6, 6e-6 * abs(w))]
        return min(near, key=lambda r: abs(r.wll - w), default=None)

    def default_row(self, kind: str) -> Row | None:
        """The row a new sling of this kind gets (owner's Q4): the one marked ``default``, else 2 t, else the row
        nearest 2 t (the lighter of two as near); None when the table has no such kind."""
        rows = self.rows.get(kind) or []
        if not rows:
            return None
        marked = [r for r in rows if r.default]
        if marked:
            return marked[0]
        return min(rows, key=lambda r: (abs(r.wll - DEFAULT_WLL), r.wll))

    def to_data(self) -> dict:
        return {"format": "fresing-lifting-equipment", "format_version": "1.1", "kind": KIND, "class": "",
                "name": self.name, "id": self.id, "version": int(self.version), "units": {"mass": "t", "length": "m"},
                "source": self.source,
                "slings": {k: {"rows": [r.to_data() for r in self.rows.get(k, ())],
                               "lengths": list(self.lengths.get(k, ()))} for k in TEXTILE if self.rows.get(k)}}


# ---------------------------------------------------------------------------------------------------------------------
# colours

def _lin(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def whole(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def is_colour(c) -> bool:
    return isinstance(c, str) and (c.lower() in NAMES or bool(HEX.match(c)))


def screen_hex(colour) -> str:
    """"#RRGGBB" of a colour text (an EN name or a hex); "" for anything else."""
    if not isinstance(colour, str):
        return ""
    c = colour.strip()
    if c.lower() in NAMES:
        return NAMES[c.lower()]
    return c.upper() if HEX.match(c) else ""


def linear(colour, dim: float = 1.0) -> tuple | None:
    """Linear RGB 0 … 1 of a colour text (what the shapes and the looks draw), or None."""
    h = screen_hex(colour)
    if not h:
        return None
    return tuple(_lin(int(h[i:i + 2], 16) / 255.0) * dim for i in (1, 3, 5))


def screen(colour) -> tuple | None:
    """Screen RGB 0 … 1 (what the node pictures draw), or None."""
    h = screen_hex(colour)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)) if h else None


def _dist(a: str, b: str) -> float:
    pa, pb = screen(a), screen(b)
    return math.dist(pa, pb) if pa and pb else 9.0


# ---------------------------------------------------------------------------------------------------------------------
# the built-in table: today's numbers (lifting_gear), nothing new

def builtin() -> Standard:
    from . import lifting_gear as LG
    rnd = [Row(w, c, *LG.ROUND_LAY[i][1:3]) for i, (w, c) in enumerate(LG.ROUND_COLOURS)]
    web = [Row(w, c, width, LG.WEB_THICKNESS) for w, width, c in LG.WEB_SLINGS]
    return Standard(BUILTIN_ID, BUILTIN_NAME, 1, {"round_sling": rnd, "web_sling": web},
                    {"round_sling": [1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0],
                     "web_sling": [1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0]},
                    source="EN 1492-1 / -2 colour code; sizes are planning numbers (task 0602)")


_BUILTIN: list = []


def the_builtin() -> Standard:
    if not _BUILTIN:
        _BUILTIN.append(builtin())
    return _BUILTIN[0]


def en_colour(wll_t) -> str:
    """The EN 1492 colour NAME of a WLL (t): the step at or below it, 10 t and above orange (``lifting_pictures``'s
    rule; ``lifting_gear._round_colour`` gave "" between steps – finding F1 of the prep: one rule for both)."""
    from . import lifting_gear as LG
    try:
        w = float(wll_t)
    except (TypeError, ValueError):
        w = 2.0
    name = LG.ROUND_COLOURS[0][1]
    for step, n in LG.ROUND_COLOURS:
        if w + 1e-9 >= step:
            name = n
    return name


# ---------------------------------------------------------------------------------------------------------------------
# reading a file

def _num(x) -> bool:
    try:
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    except OverflowError:                            # a whole number of 400 figures
        return False


NO_UNITS = ("The table does not say its units: it needs \"units\": {\"mass\": \"t\", \"length\": \"m\"} "
            "(t, kg or lb; m, mm or ft).")


def units(data: dict) -> tuple:
    """(mass unit, length unit) the table's WLLs and lengths are in. Never guessed: ``StandardError`` when the file does
    not say them, or names one the app does not know."""
    from . import lifting
    from . import lifting_library as LL
    u = data.get("units")
    if isinstance(u, dict):
        said = u.get("mass") is not None and u.get("length") is not None
    elif isinstance(u, (list, tuple, str)):
        parts = [p for p in (re.split(r"[\s,;/]+", u) if isinstance(u, str) else u) if isinstance(p, str)]
        said = any(p in lifting.MASS_UNITS for p in parts) and any(p in lifting.LENGTH_UNITS for p in parts)
    else:
        said = False
    if not said:
        raise StandardError(NO_UNITS)
    try:
        return LL.units_of(data)
    except LL.LibraryError as exc:
        raise StandardError(str(exc)) from None
    except TypeError:
        raise StandardError(NO_UNITS) from None


def _tonnes(x, unit: str) -> float:
    from . import lifting
    return float(x) if unit == "t" else round(float(x) * lifting.MASS_UNITS[unit] / 1000.0, 6)


def _metres(x, unit: str) -> float:
    from . import lifting
    return float(x) if unit == "m" else round(float(x) * lifting.LENGTH_UNITS[unit], 6)


def _wrong_size(kind: str, wll, unit: str, width, thickness) -> str:
    """'' or why a WLL cannot be right for a sling of that size (``STRESS``): most often the wrong unit."""
    strands = 2 if kind == "round_sling" else 1          # a round sling carries on both strands
    mpa = _tonnes(wll, unit) * 9806.65 / (strands * float(width) * float(thickness))
    if STRESS[0] <= mpa <= STRESS[1]:
        return ""
    big = mpa > STRESS[1]
    if unit == "t":
        ask = " – is it in kg?" if big else ""
    else:
        ask = "" if big else " – is it in t?"
    return (f"{wll:g} {unit} cannot be right for a sling of {width:g} × {thickness:g} mm{ask} Check the WLL, its unit and "
            "the size.").replace("mm Check", "mm. Check")


def problems(data) -> list:
    """Plain-word refusals of a table's data (what ``lifting_library.validate`` adds for kind ``sling_standard``)."""
    p: list = []
    if not isinstance(data, dict):
        return ["A sling table must be a JSON object."]
    s = data.get("slings")
    if not isinstance(s, dict) or not s:
        return ["A sling table needs 'slings': a list per kind (round_sling, web_sling)."]
    try:
        mass, length = units(data)
    except StandardError as exc:
        return [str(exc)]
    if "version" in data and not (whole(data["version"]) and data["version"] >= 1):
        p.append("'version' must be a whole number of 1 or more.")
    if "id" in data and not (isinstance(data["id"], str) and 0 < len(data["id"].strip()) <= 100):
        p.append("'id' must be a short text (it stays the same through the table's versions).")
    for k, block in s.items():
        if k in LATER:
            p.append(f"'{k}': a table of chains and wire ropes comes in a later version of Fresing Render – for now "
                     "round_sling and web_sling.")
            continue
        if k not in TEXTILE:
            p.append(f"'{k}' is not a sling the table can hold: round_sling or web_sling.")
            continue
        title = TITLES[k] + "s"
        if not isinstance(block, dict) or not isinstance(block.get("rows"), list) or not block["rows"]:
            p.append(f"{title}: 'rows' must be a list with at least one WLL.")
            continue
        rows = block["rows"]
        if len(rows) > MAX_ROWS:
            p.append(f"{title}: at most {MAX_ROWS} rows.")
        seen = set()
        defaults = 0
        for i, r in enumerate(rows, 1):
            where = f"{title}, row {i}"
            if not isinstance(r, dict):
                p.append(f"{where}: not a row.")
                continue
            w = r.get("wll")
            good = _num(w) and 0 < _tonnes(w, mass) <= 1000
            if not good:
                p.append(f"{where}: 'wll' must be a number above 0 ({mass}, straight), at most 1000 t.")
            elif round(_tonnes(w, mass), 6) in seen:
                p.append(f"{where}: {w:g} {mass} is in the table twice.")
            else:
                seen.add(round(_tonnes(w, mass), 6))
            if not is_colour(r.get("colour")):
                p.append(f"{where}: 'colour' must be an EN 1492 name (violet, green …) or #RRGGBB.")
            for key, lo, hi in (("width", 5, 1000), ("thickness", 1, 100)):
                if not (_num(r.get(key)) and lo <= r[key] <= hi):
                    p.append(f"{where}: '{key}' must be a number from {lo} to {hi} mm.")
                    good = False
            wrong = _wrong_size(k, w, mass, r["width"], r["thickness"]) if good else ""
            if wrong:
                p.append(f"{where}: {wrong}")
            if "eye" in r and not (_num(r["eye"]) and 0 <= r["eye"] <= 5000):
                p.append(f"{where}: 'eye' must be a number from 0 to 5000 mm.")
            if "stripes" in r and not (whole(r["stripes"]) and 0 <= r["stripes"] <= MAX_STRIPES):
                p.append(f"{where}: 'stripes' must be a whole number from 0 to {MAX_STRIPES}.")
            if "label" in r and not (isinstance(r["label"], str) and len(r["label"]) <= 40):
                p.append(f"{where}: 'label' must be a text of at most 40 characters.")
            if "default" in r and not isinstance(r["default"], bool):
                p.append(f"{where}: 'default' must be true or false.")
            elif r.get("default") is True:
                defaults += 1
        if defaults > 1:
            p.append(f"{title}: only one row can be the default (the size a new sling gets).")
        L = block.get("lengths", [])
        if not isinstance(L, list) or len(L) > MAX_LENGTHS or \
                not all(_num(x) and 0.2 <= _metres(x, length) <= 100 for x in L):
            p.append(f"{title}: 'lengths' must be a list of lengths from 0.2 to 100 m"
                     + (f" (the file's are in {length})." if length != "m" else "."))
    return p


def warnings_of(std: Standard) -> list:
    """What is allowed but worth a second look, in plain words (shown on the table, never a refusal)."""
    w = []
    for k, rows in std.rows.items():
        for r in rows:
            en = en_colour(r.wll)
            exact = any(abs(r.wll - x) < 1e-6 for x, _c in _en_steps())
            if exact and _dist(r.colour, en) > 0.25:
                w.append(f"{TITLES[k]} {r.wll:g} t is {r.colour}: under EN 1492 it would be {en} – make sure "
                         "everyone on site knows your code.")
            said = _label_wll(r.label)
            if said is not None and abs(said - r.wll) > 0.02 * r.wll:
                w.append(f"{TITLES[k]} {r.wll:g} t is labelled '{r.label}': the Size list shows its own WLL, "
                         f"{r.wll:g} t.")
        for a, b in zip(rows, rows[1:]):
            if _dist(a.colour, b.colour) < 0.08:
                w.append(f"{TITLES[k]}s {a.wll:g} t and {b.wll:g} t look the same colour.")
    return w


def _en_steps():
    from . import lifting_gear as LG
    return LG.ROUND_COLOURS


def read(data, level: str = "", path: str = "") -> Standard:
    """A table's data as a ``Standard`` (refused with ``StandardError`` in plain words)."""
    p = problems(data)
    if p:
        raise StandardError(p[0])
    mass, length = units(data)
    rows, lengths = {}, {}
    for k, block in data["slings"].items():
        rows[k] = sorted((Row(_tonnes(r["wll"], mass), r["colour"].strip(), float(r["width"]), float(r["thickness"]),
                              float(r.get("eye", 0.0)), r.get("stripes"), str(r.get("label", "")),
                              r.get("default") is True)
                          for r in block["rows"]), key=lambda r: r.wll)
        lengths[k] = sorted(_metres(x, length) for x in block.get("lengths", []))
    sid = str(data.get("id") or "") or "name:" + str(data.get("name", ""))
    std = Standard(sid, str(data.get("name", "")), int(data.get("version", 1)), rows, lengths,
                   str(data.get("source", "")), level, path)
    std.saved_by, std.saved_on = (data[k].strip()[:60] if isinstance(data.get(k), str) else ""
                                  for k in ("saved_by", "saved_on"))
    std.warnings = warnings_of(std)
    return std


def new(name: str, from_std: Standard | None = None) -> Standard:
    """A new table (a fresh id), started from another (the built-in by default)."""
    base = from_std or the_builtin()
    return Standard(uuid.uuid4().hex, name, 1, {k: [Row(**r.__dict__) for r in v] for k, v in base.rows.items()},
                    {k: list(v) for k, v in base.lengths.items()})


# ---------------------------------------------------------------------------------------------------------------------
# which table is in use

def _same_name(a: str, b: str) -> bool:
    return str(a).strip().casefold() == str(b).strip().casefold()


def same_table(std: Standard, sid: str, name: str = "") -> bool:
    """Is this the table with that id – and that name, when one is given: a table saved under another name before task
    0833c kept the old one's id, and is another table all the same."""
    return std.id == sid and (not name or _same_name(std.name, name))


def key_of(std: Standard, standards) -> str:
    """What says which table is meant (the setting, a menu line): its id; "id|name" when another name has that id too."""
    twice = any(isinstance(s, Standard) and s.id == std.id and not _same_name(s.name, std.name) for s in standards)
    return f"{std.id}|{std.name}" if twice else std.id


def find(standards, key: str) -> Standard | None:
    """The newest version of the table ``key_of`` names, or None. An id two tables share: the first in the list."""
    good = [s for s in standards if isinstance(s, Standard)]
    hit = [s for s in good if s.id == key] or [s for s in good if _same_name(f"{s.id}|{s.name}", key)]
    return _newest(hit[0], good) if hit else None


def _newest(std: Standard, standards) -> Standard:
    return max((s for s in standards if same_table(s, std.id, std.name)), key=lambda s: s.version)


def choose(standards, chosen: str = "") -> Standard:
    """The table in use: the one the user chose (Settings, by ``key_of``), else the first Company one in the list's order,
    then Department, then Mine; else the built-in. How often a table was saved never decides between two tables, only
    between two versions of one. Tables that cannot be read are never here (the library leaves them out with their
    reason)."""
    good = [s for s in standards if isinstance(s, Standard)]
    if chosen == BUILTIN_ID:
        return the_builtin()
    if chosen:
        hit = find(good, chosen)
        if hit is not None:
            return hit
    for lv in LEVEL_ORDER:
        hit = [s for s in good if s.level == lv]
        if hit:
            return _newest(hit[0], hit)
    return _newest(good[0], good) if good else the_builtin()


# ---------------------------------------------------------------------------------------------------------------------
# a node's look

def look(kind: str, node: dict, std: Standard | None = None) -> dict:
    """{colour, width, thickness, eye, stripes, from} of a sling node: the node's own stamped values first, then the
    table's row of its WLL, then the built-in row, then EN's colour step and sizes between rows (today's rule)."""
    from . import lifting_gear as LG
    n = node or {}
    try:
        w = float(n.get("wll", 2.0))
    except (TypeError, ValueError):
        w = 2.0
    row = (std.row(kind, w) if std is not None else None) or the_builtin().row(kind, w)
    if row is not None:
        out = {"colour": row.colour, "width": row.width, "thickness": row.thickness, "eye": row.eye,
               "stripes": row.stripes, "from": (std.name if std is not None and std.row(kind, w) else BUILTIN_NAME)}
    else:
        if kind == "web_sling":
            s = LG.web_sling_sizes(w)
            out = {"width": s["width"] * 1000, "thickness": s["thickness"] * 1000}
        else:
            s = LG.round_sling_lay(w)
            out = {"width": s["strand_width"] * 1000, "thickness": s["thickness"] * 1000}
        out.update(colour=en_colour(w), eye=0.0, stripes=None, **{"from": BUILTIN_NAME})
    for k in ("colour", "width", "thickness", "eye", "stripes"):
        if k in n and n[k] is not None and (is_colour(n[k]) if k == "colour" else _num(n[k])):
            out[k] = n[k]
    if isinstance(n.get("std"), dict) and n["std"].get("name"):
        out["from"] = str(n["std"]["name"])
    return out


STAMPED = ("colour", "width", "thickness", "eye", "stripes", "std")


def stamp(node: dict, kind: str, wll_t: float, std: Standard, length: float | None = None) -> dict:
    """The node with the table's row of ``wll_t`` written into it (a new dict). Refused when the table has no such
    WLL (the Size row only offers the table's rows)."""
    row = std.row(kind, wll_t)
    if row is None:
        raise StandardError(f"{std.name} has no {TITLES.get(kind, kind).lower()} of {wll_t:g} t.")
    out = {k: v for k, v in (node or {}).items() if k not in STAMPED}
    out.update(wll=row.wll, colour=row.colour, width=row.width, thickness=row.thickness)
    if row.eye:
        out["eye"] = row.eye
    if row.stripes is not None:
        out["stripes"] = row.stripes
    if length is not None:
        out["length"] = float(length)
    if not std.builtin:
        out["std"] = {"id": std.id, "name": std.name, "version": std.version}
    return out


def newer(node: dict, standards) -> Standard | None:
    """A newer version of the table the node was stamped from, whose row for its WLL differs – or None."""
    s = (node or {}).get("std")
    if not isinstance(s, dict) or not s.get("id"):
        return None
    hit = [x for x in standards if isinstance(x, Standard) and same_table(x, s["id"], s.get("name") or "")
           and x.version > int(s.get("version", 0))]
    if not hit:
        return None
    best = max(hit, key=lambda x: x.version)
    k = node.get("kind", "round_sling")
    row = best.row(k, float(node.get("wll", 0)))
    if row is None:
        return best                                          # the WLL left the table: say so too
    return None if stamp(node, k, row.wll, best) == {**node, "std": {"id": best.id, "name": best.name,
                                                                       "version": best.version}} else best


def _label_wll(label: str) -> float | None:
    """The WLL a row's label names, in t ('5 t blue' -> 5.0), or None."""
    m = _MASS_TEXT.search(label or "")
    if m is None:
        return None
    u = m.group(2).lower()
    return _tonnes(m.group(1).replace(",", "."), "kg" if u == "kg" else "lb" if u.startswith("lb") else "t")


def row_words(r: Row) -> str:
    """'2 t · green': a row's own WLL, then its label (or colour) with any WLL in it left out – a row is never shown
    with another WLL than its own."""
    label = re.sub(r"\s+", " ", _MASS_TEXT.sub(" ", r.label)).strip(" ·,;:-–/()")
    return f"{r.wll:g} t · {label or r.colour}"


def size_choices(kind: str, std: Standard) -> list:
    """[(wll, "2 t · green · 50 mm")] for the Size row."""
    return [(r.wll, f"{row_words(r)} · {r.width:g} mm") for r in std.rows.get(kind, ())]
