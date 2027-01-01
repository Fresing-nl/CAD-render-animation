"""Styles of buildings as data (task 1018a): every ``<id>.json`` in this folder is one, found by itself. How to write one:
``tasks/1018/BUILDING-API.md``, section "A style". A style is never code: what it may say is the tables below, and
``problems`` says in plain sentences what is wrong with a file.

    get("nl_thirties")          the style, with everything it does not say taken from ``plain``
    fitting(kind="row", place="NL", year=1934)       [(id, how well)]
    piece(b, "W")               how the drawing makes a letter of a building
    details(b)                  eaves, verge, bands, plinth … of a building
"""

from __future__ import annotations

import copy
import json
import os
import re

FOLDER = os.path.dirname(os.path.abspath(__file__))
BASE = "plain"
PLACE = re.compile(r"(\*|[A-Z]{2}(-[A-Z0-9]{1,3})?)")

# ----------------------------------------------------------------------------------------------------------------------
# the looks a style may name: "<family> <colour> <more>", e.g. "brick red flemish", "render_smooth #d9a441"
# ----------------------------------------------------------------------------------------------------------------------

WALL_LOOKS = ("brick", "render_smooth", "render_rough", "limewash", "stone_ashlar", "stone_rubble", "half_timber",
              "boards_upright", "boards_lying", "shingles", "wall_tiles", "curtain_wall", "concrete", "concrete_panel",
              "block", "sheet", "sandwich")
ROOF_LOOKS = ("tiles_pan", "tiles_barrel", "tiles_flat", "tiles_interlock", "tiles_concrete", "slate", "reed", "sheet_seam",
              "sheet", "fibre_cement", "shingles", "bitumen", "gravel", "green_roof", "glass", "sandwich")
PART_LOOKS = ("timber", "plastic", "steel", "aluminium", "iron", "zinc", "copper", "stone", "paint")
FAMILIES = {**dict.fromkeys(("wall", "ground", "base", "gable", "chimney"), WALL_LOOKS), "roof": ROOF_LOOKS, "flat": ROOF_LOOKS,
            "trim": WALL_LOOKS + PART_LOOKS,
            **dict.fromkeys(("frame", "door", "shutter", "gutter", "rail"), PART_LOOKS)}

# ----------------------------------------------------------------------------------------------------------------------
# the words of an opening and of a front: name -> the choices (a tuple), a range (lo, hi), or named values (a dict)
# ----------------------------------------------------------------------------------------------------------------------

OPENING_WORDS = {
    "leaves": (1, 12),                                                      # side by side
    "bars": (0, 8), "bars_across": (0, 8),                                  # glazing bars in a leaf: upright, lying
    "top": (0.0, 0.6),                                                      # share of the height that is an upper light
    "glass": ("clear", "leaded", "frosted", "mirror", "stained"),
    "opens": ("fixed", "casement", "sash", "tilt", "slide", "pivot", "fold", "roll", "leaf"),
    "head": ("flat", "segment", "round", "pointed"),
    "depth": (0.0, 0.8), "frame": (0.02, 0.3),                              # m: how deep it lies, the frame's width
    "lintel": ("none", "soldier", "stone", "concrete", "timber", "arch", "keystone", "porch_arch"),
    "ledge": ("none", "stone", "tile", "brick", "concrete", "timber", "metal"),
    "surround": ("none", "band", "moulded", "quoins", "timber"), "surround_w": (0.04, 0.5),
    "shutters": ("none", "louvred", "panel", "board", "roller"),
    "rail": ("none", "bars", "ornate", "glass", "parapet"),
    "over": ("none", "fanlight", "canopy", "porch", "pediment", "cornice", "awning", "hood", "gabled_hood"), "over_d": (0.1, 4.0),
    "recess": (0.0, 2.0),                                                   # m: a door this deep behind an arch or a frame
    "beside": ("none", "light", "lights"),                                  # a narrow window beside a door: one, two
    "panel": ("none", "flush", "panelled", "glazed", "half_glazed", "boarded", "sheet", "grille", "sunburst"),    # a door's leaf
    "balcony": {"d": (0.2, 3.0), "form": ("slab", "brackets", "posts", "loggia", "gallery"),
                "rail": ("bars", "ornate", "glass", "parapet"), "over": (0.0, 2.0)},      # over = m past the opening
    "box": {"d": (0.2, 2.0), "form": ("square", "slant", "round", "cant", "bow"), "roof": ("flat", "pitched", "balcony", "goes on", "gable"),
            "look": ("wall", "ground", "gable", "trim", "base", "frame")},      # of its wall under the windows
    "apron": ("none", "hung_tiles", "timbered"),                            # a cant or a bow bay: what it wears between two storeys
}
DETAIL_WORDS = {
    "eaves": ("none", "gutter", "box_gutter", "cornice", "brackets", "rafters"),
    "verge": ("flush", "overhang", "bargeboard", "stepped", "neck", "bell", "spout", "raised"),
    "ridge": ("tile", "cap", "none"),
    "coping": ("none", "metal", "stone", "tile", "balustrade"),
    "bands": ("none", "floor", "sill", "lintel", "stripes"), "band_h": (0.05, 0.8),
    "cornice_h": (0.1, 1.5),
    "corners": ("none", "quoins", "pilasters", "timber", "boards"),
    "plinth_h": (0.0, 2.0), "plinth": ("flush", "proud"),
    "ground": ("plain", "rusticated", "tiled", "arcade", "columns"),
    "form": ("masonry", "panels", "frame", "curtain", "ribbon"),            # how the wall is built up
    "downpipes": ("none", "round", "square"),
    "chimney_top": ("plain", "band", "pots", "hood", "tall_pots"),
}
FENCES = ("none", "hedge", "low wall", "wall", "iron", "timber", "mesh", "kerb", "garden wall")
SETTINGS = ("city", "town", "suburb", "village", "country", "port", "industrial", "mountain", "coast")

SIZES = ("w", "d", "h", "ground_h", "plinth", "knee", "wing", "bay", "ground_bay", "side_bay", "pitch", "pitch2", "cut",
         "overhang", "verge", "parapet", "setback", "gap", "wx", "dx", "gap_to", "step", "taper")
WHOLE = ("storeys", "group", "count", "more")
SHARES = ("roofs", "plan", "ridge", "fence")
ONE = ("chance", "light", "party", "margin", "wall", "roof_most", "doors_every")
WORDS = ("use", "stair", "fronts", "body", "shape", "side", "spot", "id", "like", "name", "at", "only")
TRUE = ("alike", "mirror")
DEEP = ("openings", "details", "dormers", "chimneys", "life")       # taken over key by key; everything else as a whole
ADDED = ("rows", "parts")                                           # put behind what is there
SMALLEST = {"w": 0.5, "d": 0.5, "h": 1.8, "ground_h": 1.8, "wing": 1.0, "bay": 0.8, "ground_bay": 0.8, "side_bay": 0.8, "step": 0.5, "wx": 0.02,
            "dx": 0.02, "taper": 0.05}
SPEC = (*SIZES, *WHOLE, *SHARES, *ONE, *WORDS, *TRUE, *DEEP, *ADDED, "without", "colours", "own", "looks", "layout")
ROOF_WORDS = ("flat", "gable", "hip", "halfhip", "mansard", "gambrel", "mono", "spire", "barrel")
RULE = ("on", "part", "rows", "put", "at", "over", "chance", "each", "storeys", "min", "step")
AT = ("every", "first", "last", "end", "ends", "middle", "one", "odd", "even", "door", "beside door", "near front", "near back")
ON = ("main", "front", "side", "back", "yard", "joint")
ROWS = ("all", "ground", "upper", "top", "gable")
HEAD = ("id", "version", "name", "about", "places", "years", "settings", "fits", "beside", "never_beside", "sources",
        "openings", "details", "colours", "own", "life", "all", "uses", "kinds", "rows")

_raw: dict = {}
_got: dict = {}


def _files() -> dict:
    """{(id, version): raw}. A better version of a style that is out is a new file ``<id>.<n>.json`` beside the old one."""
    if not _raw:
        for n in sorted(os.listdir(FOLDER)):
            if n.endswith(".json"):
                with open(os.path.join(FOLDER, n), encoding="utf-8") as fh:
                    d = json.load(fh)
                _raw[d["id"], int(d.get("version", 1))] = d
    return _raw


def ids() -> list:
    """Every style but the plain one everything stands on."""
    return sorted({i for i, _v in _files()} - {BASE})


def newest(id_: str) -> int:
    return max((v for i, v in _files() if i == id_), default=0)


def raw(id_: str, version: int = 0) -> dict | None:
    return _files().get((id_, version or newest(id_)))


def merge(under: dict, over: dict) -> dict:
    """``over`` laid on ``under``: openings, details … key by key, rules and extra parts added, the rest replaced."""
    out = dict(under)
    for k, v in over.items():
        if k == "openings":
            out[k] = {**out.get(k, {}), **{a: {**out.get(k, {}).get(a, {}), **x} for a, x in v.items()}}
        elif k in DEEP:
            out[k] = {**out.get(k, {}), **v}
        elif k in ADDED:
            out[k] = list(out.get(k, [])) + list(v)
        elif k == "without":
            out["parts"] = [p for p in out.get("parts", []) if p.get("id") not in v]
        else:
            out[k] = v
    return out


def get(id_: str, version: int = 0) -> dict:
    """The style, on top of ``plain``. KeyError for one that is not there."""
    key = (id_, version or newest(id_))
    if key not in _got:
        d = _files()[key]
        if id_ != BASE:
            base = get(BASE)
            d = {**{k: base[k] for k in ("life", "own") if k in base}, **d,
                 "openings": merge(base, {"openings": d.get("openings", {})})["openings"],
                 "details": {**base["details"], **d.get("details", {})},
                 "life": {**base.get("life", {}), **d.get("life", {})}}
        _got[key] = d
    return _got[key]


def layers(id_: str, kind: str, use: str, version: int = 0) -> list:
    """What a style says about a kind, from the most general to the most exact."""
    d = get(id_, version)
    own = d.get("kinds", {}).get(kind, {})
    if not knows(id_, kind, version):
        return [x for x in ({k: d[k] for k in ("colours", "own", "life") if k in d}, own) if x]
    return [x for x in ({k: d[k] for k in ("rows", "colours", "own", "life") if k in d}, d.get("all"),
                        d.get("uses", {}).get(use), own) if x]


def knows(id_: str, kind: str, version: int = 0) -> bool:
    """The style says something about this kind. A kind it does not know keeps its own shape and takes only the style's
    pieces and colours (no thirties roof on a petrol station)."""
    d = raw(id_, version) or {}
    return id_ == BASE or kind in d.get("fits", {}) or kind in d.get("kinds", {})


def fitting(kind: str = "", place: str = "", year: int = 0, setting: str = "") -> list:
    """[(id, share)] of the styles for a kind at a place ("NL", "IT-52"), in a year, in a setting – the best first. What
    is not asked does not count. Nothing fits: []."""
    out = []
    for i in ids():
        d = get(i)
        if kind and kind not in d["fits"]:
            continue
        if place and not any(p == "*" or place == p or place.startswith(p + "-") for p in d["places"]):
            continue
        if year and not d["years"][0] <= year <= d["years"][1]:
            continue
        if setting and setting not in d["settings"]:
            continue
        out.append((i, float(d["fits"].get(kind, 1.0)) if kind else 1.0))
    return sorted(out, key=lambda r: (-r[1], r[0]))


def stand_together(a: str, b: str) -> bool:
    """May the two styles stand side by side?"""
    x, y = raw(a) or {}, raw(b) or {}
    return a == b or not (b in x.get("never_beside", ()) or a in y.get("never_beside", ()))


def _style_of(b) -> tuple:
    v = b.made.get("style_version", 0)
    return (b.style, v) if raw(b.style, v if isinstance(v, int) else 0) else (b.style, 0) if raw(b.style) else (BASE, 0)


def piece(b, letter: str) -> dict:
    """Every word of an opening of building ``b``: the style's, and what this building has of its own. The sizes stand
    in ``b.openings[letter]``."""
    from .. import building_kinds
    spec = building_kinds.spec(b.kind, *_style_of(b))
    o = b.openings.get(letter)
    p = {k: v for k, v in spec["openings"].get(letter, {}).items() if k in OPENING_WORDS and not _is_draw(k, v)}
    return {**p, **(o.words if o else {})}


def details(b) -> dict:
    from .. import building_kinds
    spec = building_kinds.spec(b.kind, *_style_of(b))
    return {**{k: v for k, v in spec["details"].items() if not _is_draw(k, v)}, **b.details}


def _is_draw(name: str, v) -> bool:
    """A choice by shares ({"flat": 3, "round": 1}) and not the named values of a balcony or a box."""
    return isinstance(v, dict) and name not in ("balcony", "box") or isinstance(v, list)


# ----------------------------------------------------------------------------------------------------------------------
# what is wrong with a style, in plain sentences
# ----------------------------------------------------------------------------------------------------------------------

def _isnum(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e12


def _q(v) -> str:
    """A wrong value as it stands in the file, short."""
    try:
        x = repr(v)
    except (RecursionError, ValueError):
        return "something that cannot be written"
    return x if len(x) <= 90 else x[:70] + " …"


def _pair(v, what, out, lo=-1e9, hi=1e9):
    if _isnum(v):
        v = [v, v]
    if not (isinstance(v, list) and len(v) == 2 and all(map(_isnum, v)) and v[0] <= v[1]):
        out.append(f"{what} is {_q(v)} – a number, or two: the least and the most.")
    elif v[0] < lo or v[1] > hi:
        out.append(f"{what} goes from {v[0]:g} to {v[1]:g} – allowed is {lo:g} to {hi:g}.")


def _shares(v, what, out, choices=None, test=None):
    if not isinstance(v, dict) or not v or not all(_isnum(x) and x >= 0 for x in v.values()) or sum(v.values()) <= 0:
        out.append(f"{what} is {_q(v)} – choices with their shares are needed, such as {{\"a\": 3, \"b\": 1}}.")
        return
    for k in v:
        if choices is not None and k not in choices:
            out.append(f"{what}: {_q(k)} is unknown (there are {', '.join(map(str, choices))}).")
        if test:
            test(k)


def _word(name, v, table, what, out):
    allowed = table[name]
    if isinstance(allowed, dict):
        if not isinstance(v, dict):
            out.append(f"{what}, {name} is {_q(v)} – named values are needed ({', '.join(allowed)}).")
            return
        for k, x in v.items():
            if k not in allowed:
                out.append(f"{what}, {name}: {_q(k)} is unknown (there are {', '.join(allowed)}).")
            else:
                _word(k, x, allowed, f"{what}, {name}", out)
    elif isinstance(allowed[0], str):
        if isinstance(v, dict):
            _shares(v, f"{what}, {name}", out, allowed)
        elif v not in allowed:
            out.append(f"{what}, {name}: {_q(v)} is unknown (there are {', '.join(allowed)}).")
    else:
        _pair(v, f"{what}, {name}", out, *allowed)


def look_problem(slot: str, look) -> str:
    """"" or what is wrong with a look for a slot."""
    fam = FAMILIES.get(slot)
    if fam is None:
        return f"There is no surface {_q(slot)} (there are {', '.join(FAMILIES)})."
    if not isinstance(look, str) or not look.split():
        return f"The look of {slot} is {_q(look)} – a family and a colour are needed, such as \"brick red\"."
    head, *rest = look.split()
    if head not in fam:
        return f"The look of {slot}: {_q(head)} is unknown (there are {', '.join(fam)})."
    if not rest:
        return f"The look of {slot} ({_q(look)}) has no colour."
    if rest[0].startswith("#") and not re.fullmatch(r"#[0-9a-f]{6}", rest[0]):
        return f"The look of {slot}: {_q(rest[0])} is no colour (# and six of 0-9 a-f)."
    return ""


def _openings(v, what, out):
    if not isinstance(v, dict):
        out.append(f"{what} is {_q(v)} – letters with their pieces are needed.")
        return
    from .. import building
    for letter, p in v.items():
        w = f"{what} {_q(letter)}"
        if not isinstance(letter, str) or len(letter) != 1 or not letter.isascii() or not letter.isalpha():
            out.append(f"{w}: one letter is needed.")
        if not isinstance(p, dict):
            out.append(f"{w} is {_q(p)} – named values are needed.")
            continue
        for k, x in p.items():
            if k == "kind":
                if x not in building.OPENINGS:
                    out.append(f"{w}: the kind {_q(x)} is unknown (there are {', '.join(building.OPENINGS)}).")
            elif k == "w" and isinstance(x, dict):
                if set(x) != {"share", "least"} or not _isnum(x["share"]) or not 0.1 <= x["share"] <= 0.98 \
                        or not _isnum(x["least"]) or x["least"] < 0.3:
                    out.append(f"{w}: the width is {_q(x)} – a share of the bay (0.1 to 0.98) and the least in metres.")
            elif k in ("w", "h", "sill"):
                _pair(x, f"{w}, {k}", out, 0.0 if k == "sill" else 0.3, 12.0)
            elif k == "else":
                if not isinstance(x, str) or len(x) != 1:
                    out.append(f"{w}, else is {_q(x)} – the letter that is taken where this one does not fit.")
            elif k in OPENING_WORDS:
                _word(k, x, OPENING_WORDS, w, out)
            else:
                out.append(f"{w}: {_q(k)} is unknown (there are kind, w, h, sill, else, {', '.join(OPENING_WORDS)}).")
        if letter.islower() and not {"kind", "w", "h", "sill"} <= set(p) and what == "The opening":
            out.append(f"{w} is the style's own letter: it needs kind, w, h and sill.")


def _rules(v, what, out, letters):
    if not isinstance(v, list):
        out.append(f"{what} is {_q(v)} – a list of rules is needed.")
        return
    for i, r in enumerate(v):
        w = f"{what}, rule {i + 1}"
        if not isinstance(r, dict) or "put" not in r:
            out.append(f"{w} is {_q(r)} – it needs at least \"put\": the letter.")
            continue
        for k in set(r) - set(RULE):
            out.append(f"{w}: {_q(k)} is unknown (there are {', '.join(RULE)}).")
        put = r["put"]
        for x in (put if isinstance(put, dict) else [put]):
            if not isinstance(x, str) or not x or any(c not in letters for c in x):
                out.append(f"{w} puts {_q(x)} – letters that the style or the core knows are needed.")
        if isinstance(put, dict):
            _shares(put, f"{w}, put", out)
        at = r.get("at", "every")
        _shares(at if isinstance(at, dict) else {str(at): 1}, f"{w}, at", out, AT)
        for x in (r["on"] if isinstance(r.get("on"), list) else [r.get("on", "front")]):
            if x not in ON:
                out.append(f"{w}, on: {_q(x)} is unknown (there are {', '.join(ON)}).")
        rows = r.get("rows", "all")
        if not (rows in ROWS if isinstance(rows, str) else isinstance(rows, int) and not isinstance(rows, bool) and
                rows >= 0 or isinstance(rows, list) and len(rows) == 2 and all(isinstance(n, int) for n in rows)):
            out.append(f"{w}, rows is {_q(rows)} – {', '.join(ROWS)}, a storey's number or two of them.")
        if not isinstance(r.get("over", "W"), str):
            out.append(f"{w}, over is {_q(r['over'])} – the letters it may replace.")
        if not _isnum(r.get("chance", 1)) or not 0 <= r.get("chance", 1) <= 1:
            out.append(f"{w}, chance is {_q(r['chance'])} – 0 to 1.")
        if r.get("each", "wall") not in ("wall", "bay"):
            out.append(f"{w}, each is {_q(r['each'])} – wall or bay.")
        if "storeys" in r:
            _pair(r["storeys"], f"{w}, storeys", out, 1, 99)
        for k in ("min", "step"):
            if k in r and (not _isnum(r[k]) or r[k] <= 0):
                out.append(f"{w}, {k} is {_q(r[k])} – a number above 0.")


def _colours(v, what, out):
    if not isinstance(v, list) or not v:
        out.append(f"{what} is {_q(v)} – a list of colour sets is needed, each with its share.")
        return
    for i, s in enumerate(v):
        w = f"{what}, set {i + 1}"
        if not isinstance(s, dict) or not _isnum(s.get("share")) or s["share"] <= 0:
            out.append(f"{w} needs a share above 0.")
            continue
        for slot, look in s.items():
            if slot == "share":
                continue
            for x in (look if isinstance(look, dict) else [look]):
                bad = look_problem(slot, x)
                if bad:
                    out.append(f"{w}: {bad}")
            if isinstance(look, dict):
                _shares(look, f"{w}, {slot}", out)


def _things(v, what, out, name) -> None:
    """The dormers or the chimneys of a kind."""
    allowed = {"dormers": {"chance": (0, 1), "count": (0, 60), "w": (0.4, 12), "h": (0.4, 6), "form": ("flat", "gable", "hip", "round"), "face": ("front", "back"), "bay": (0, 199), "letter": None},
               "chimneys": {"chance": (0, 1), "count": (0, 20), "at": ("ridge", "party", "gable", "shared"), "size": (0.2, 6), "w": (0.2, 6), "d": (0.2, 6), "above": (0, 30)}}[name]
    if not isinstance(v, dict):
        out.append(f"{what} is {_q(v)} – named values are needed ({', '.join(allowed)}).")
        return
    for k, x in v.items():
        w = f"{what}, {k}"
        if k not in allowed:
            out.append(f"{w} is unknown (there are {', '.join(allowed)}).")
        elif k == "bay":
            if type(x) is not int or not 0 <= x < 200:
                out.append(f"{w} needs a bay number from 0 to 199.")
        elif k == "letter":
            if not isinstance(x, str) or len(x) != 1:
                out.append(f"{w} is {_q(x)} – one letter is needed.")
        elif isinstance(allowed[k][0], str):
            if x not in allowed[k]:
                out.append(f"{w}: {_q(x)} is unknown (there are {', '.join(allowed[k])}).")
        elif k == "chance":
            if not _isnum(x) or not 0 <= x <= 1:
                out.append(f"{w} is {_q(x)} – 0 to 1.")
        else:
            _pair(x, w, out, *allowed[k])


def _life(v, what, out) -> None:
    from .. import building_life
    if not isinstance(v, dict):
        out.append(f"{what} is {_q(v)} – things with how many times as often as usual are needed.")
        return
    for k, x in v.items():
        if k not in building_life.WHAT:
            out.append(f"{what}: {_q(k)} is unknown (there are {', '.join(building_life.WHAT)}).")
        elif not _isnum(x) or not 0 <= x <= 50:
            out.append(f"{what}, {k} is {_q(x)} – how many times as often as usual (0 to 50).")


def spec_problems(v, what, letters, colours_needed=False) -> list:
    """What is wrong with the values of a kind, or of a style for some kinds."""
    from .. import building
    out: list = []
    if not isinstance(v, dict):
        return [f"{what} is {_q(v)} – named values are needed."]
    for k, x in v.items():
        w = f"{what}, {k}"
        if k not in SPEC:
            out.append(f"{w} is unknown (there are {', '.join(SPEC)}).")
        elif k in SIZES:
            _pair(x, w, out, SMALLEST.get(k, 0.0), 400.0)
        elif k in WHOLE:
            _pair(x, w, out, 0 if k == "more" else 1, 60)
            if any(_isnum(n) and n != int(n) for n in (x if isinstance(x, list) else [x])):
                out.append(f"{w} is {_q(x)} – whole numbers are needed.")
        elif k in SHARES:
            _shares(x, w, out, {"roofs": ROOF_WORDS, "plan": ("rect", "L", "T", "U", "ring"), "ridge": ("along", "across"),
                                "fence": FENCES}[k])
        elif k in ONE:
            if not _isnum(x) or not 0 <= x <= 200:
                out.append(f"{w} is {_q(x)} – a number is needed.")
        elif k in TRUE:
            if not isinstance(x, bool):
                out.append(f"{w} is {_q(x)} – true or false.")
        elif k == "openings":
            _openings(x, f"{what}, opening", out)
        elif k == "details":
            if not isinstance(x, dict):
                out.append(f"{w} is {_q(x)} – named values are needed.")
            for a, y in x.items() if isinstance(x, dict) else ():
                if a not in DETAIL_WORDS:
                    out.append(f"{w}: {_q(a)} is unknown (there are {', '.join(DETAIL_WORDS)}).")
                else:
                    _word(a, y, DETAIL_WORDS, w, out)
        elif k == "layout":
            from . import layout
            out += layout.problems(x, letters | (set(v["openings"]) if isinstance(v.get("openings"), dict) else set()), w)
        elif k in ("dormers", "chimneys"):
            _things(x, w, out, k)
            if k == "dormers" and isinstance(x, dict) and isinstance(x.get("letter"), str) and (
                    "face" in x or "bay" in x) and x["letter"] not in letters and (
                    not isinstance(v.get("openings"), dict) or x["letter"] not in v["openings"]):
                out.append(f"{w} needs a known dormer letter.")
        elif k == "life":
            _life(x, w, out)
        elif k == "rows":
            _rules(x, w, out, letters | set((v.get("openings") or {}) if isinstance(v.get("openings"), dict) else ()))
        elif k == "parts":
            if not isinstance(x, list):
                out.append(f"{w} is {_q(x)} – a list of parts is needed.")
            for p in x if isinstance(x, list) else ():
                if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not p["id"].isidentifier():
                    out.append(f"{w}: every part needs an id (one word).")
                    continue
                out += spec_problems({a: b for a, b in p.items() if a != "given"}, f"{w} {p['id']}", letters)
                for a, ok in (("side", ("front", "back", "left", "right", "both", "top")), ("shape", ("rect", "round", "octagon")),
                              ("spot", ("middle", "front", "corner", "corners", "ridge")), ("body", building.BODIES)):
                    if a in p and p[a] not in ok:
                        out.append(f"{w} {p['id']}, {a}: {_q(p[a])} is unknown (there are {', '.join(ok)}).")
        elif k == "colours":
            _colours(x, w, out)
        elif k == "looks":
            _colours([{"share": 1, **x}] if isinstance(x, dict) else x, w, out)
        elif k in ("without", "own"):
            if not isinstance(x, list) or not all(isinstance(n, str) for n in x):
                out.append(f"{w} is {_q(x)} – a list of names is needed.")
    return out


def problems(d) -> list:
    """What is wrong with a style file, one plain sentence each; [] = it can be used."""
    from .. import building, building_kinds
    if not isinstance(d, dict):
        return ["A style is a JSON file with named values."]
    out = [f"{_q(k)} is unknown at the top (there are {', '.join(HEAD)})." for k in d if k not in HEAD]
    need = ("id", "name", "places", "years", "settings", "fits", "openings", "details", "colours", "sources")
    out += [f"{_q(k)} is missing." for k in need if k not in d and not (d.get("id") == BASE and k == "fits")]
    if out:
        return out
    if not isinstance(d["id"], str) or not re.fullmatch(r"[a-z][a-z0-9_]*", d["id"]):
        out.append(f"The id is {_q(d['id'])} – small letters, digits and _.")
    if not isinstance(d["places"], list) or not d["places"] or not all(isinstance(p, str) and PLACE.fullmatch(p)
                                                                     for p in d["places"]):
        out.append(f"places is {_q(d['places'])} – country codes such as \"NL\" or \"IT-52\", or \"*\".")
    _pair(d["years"], "years", out, 1000, 2100)
    for k in ("openings", "fits", "uses", "kinds"):
        if not isinstance(d.get(k, {}), dict):
            return [*out, f"{k} is {_q(d[k])} – named values are needed."]
    if not isinstance(d["settings"], list):
        out.append(f"settings is {_q(d['settings'])} – a list is needed ({', '.join(SETTINGS)}).")
    for s in d["settings"] if isinstance(d["settings"], list) else ():
        if s not in SETTINGS:
            out.append(f"settings: {_q(s)} is unknown (there are {', '.join(SETTINGS)}).")
    letters = set(building.LETTERS) | set(d["openings"])
    kinds = d.get("kinds", {})
    for k in d.get("fits", {}):
        if k not in building_kinds.KINDS and k not in kinds:
            out.append(f"fits: there is no kind {_q(k)}.")
        if not _isnum(d["fits"][k]) or not 0 <= d["fits"][k] <= 1:
            out.append(f"fits, {k} is {_q(d['fits'][k])} – 0 to 1.")
    _openings(d["openings"], "The opening", out)
    out += spec_problems({"details": d["details"], "colours": d["colours"], "rows": d.get("rows", []),
                          "own": d.get("own", [])}, "The style", letters)
    if "all" in d:
        out += spec_problems(d["all"], "all", letters)
    for u, v in d.get("uses", {}).items():
        if u not in building_kinds.USES:
            out.append(f"uses: {_q(u)} is unknown (there are {', '.join(building_kinds.USES)}).")
        out += spec_problems(v, f"uses {u}", letters)
    for k, v in kinds.items():
        if k not in building_kinds.KINDS and not (isinstance(v, dict) and v.get("like") in building_kinds.KINDS):
            out.append(f"kinds: there is no kind {_q(k)} – a new one says which one it is \"like\".")
        out += spec_problems(v, f"kinds {k}", letters)
    if "life" in d:
        _life(d["life"], "life", out)
    return out


def copy_of(id_: str) -> dict:
    return copy.deepcopy(get(id_))
