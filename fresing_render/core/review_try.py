"""A try – a value that drives the model while nothing counts yet (task 0777, review RV1; study 0749 DESIGN section 4
and its v2 / v3 changes). No Blender.

A try writes a new value with the app's own function for it (a limit, an axis, a step's target …), so the model moves
exactly as it will; the old value is kept and comes back unless Apply is pressed. While it is open its ``Try`` is
stamped on the scene (``STAMP``, JSON), so it travels with every copy of the file in memory, and Blender's undo takes
the try back together with its value (the stamp lives in the scene, so undo and the try can never disagree – the lesson
of task 0565). The stamp names every value by an **address** – kind, lasting id (task 0776), name, field as separate
items, a step or row also the thing it is in – never by a place in a list or a joined text (the independent tester of
0749 broke the name-and-index stamp with a rename, a moved step and a joint called "Boom|left").

This module holds what needs no Blender: which values a try may write (``FIELDS``), the stamp read back with its checks
(``read``), the words (``line`` / ``blocked_line`` / ``waits`` / ``put_back_line``), ``finite``, the remarks on a far
value and ``on`` – "is a try open on this value / this thing?" (the question every writer asks first: one writer at a
time on a value, and a try locks its thing, not only its value). ``blender/review_try.py`` does the rest.
"""

from __future__ import annotations

import json
import math

STAMP = "fr_try"                     # on the scene while a try is open: the Try as JSON
FORMAT = 1                           # the stamp's own number (``v``): a newer one is read as "cannot be read"
FAR_TURN = 2.0 * math.pi             # a tried angle beyond a full turn gets a remark
FAR_SLIDE = 100.0                    # … a tried distance beyond 100 m too (m)
SORTS = ("setting", "pose")          # a setting is the project's work; a pose only where the model stands
KINDS = ("joint", "mechanism", "cylinder", "lead", "lead_row", "step")
KIND_WORDS = {"joint": "joint", "mechanism": "mechanism", "cylinder": "cylinder", "lead": "lead motion",
              "lead_row": "lead motion row", "step": "animation step", "animation": "animation"}


class Field:
    """One value a try may write: its words, its unit (``deg`` / ``mm`` / ``s`` / ``%`` / ``""``; ``"by joint"`` =
    deg or mm after the joint's kind), its sort and the stored field it is written through (``via``; ``"frame"`` =
    the joint's arrow, ``"to"`` = the step's target field)."""
    __slots__ = ("words", "unit", "sort", "via")

    def __init__(self, words: str, unit: str = "", sort: str = "setting", via: str = ""):
        self.words, self.unit, self.sort, self.via = words, unit, sort, via


J = "by joint"
FIELDS: dict = {
    "joint": {
        "value": Field("test value", J, "pose"),
        "use_limits": Field("limits on / off"),
        "rot_min": Field("lowest angle", "deg"), "rot_max": Field("highest angle", "deg"),
        "slide_min": Field("shortest position", "mm"), "slide_max": Field("furthest position", "mm"),
        "couple_ratio": Field("ratio"),
        "couple_offset_angle": Field("offset", "deg"), "couple_offset_dist": Field("offset", "mm"),
        "flip": Field("the other way round", via="frame"),
        "axis": Field("axis and pivot", "m", via="frame"),
    },
    "mechanism": {                    # written on its driving joint (the mechanism's own pins are the Set-up window's)
        "value": Field("driving joint's test value", J, "pose"),
        "use_limits": Field("driving joint's limits on / off"),
        "rot_min": Field("driving joint's lowest angle", "deg"), "rot_max": Field("driving joint's highest angle", "deg"),
        "slide_min": Field("driving joint's shortest position", "mm"),
        "slide_max": Field("driving joint's furthest position", "mm"),
    },
    "cylinder": {"full_stroke": Field("full stroke", "mm"), "closed_length": Field("closed length", "mm")},
    "lead": {"seconds": Field("seconds", "s")},
    "lead_row": {"v0": Field("value at 0 %", J), "v1": Field("value at 100 %", J),
                 "start": Field("starts at", "%"), "end": Field("ends at", "%"), "easing": Field("motion")},
    "step": {"to": Field("target", J, via="to"), "start": Field("start", "s"), "duration": Field("seconds", "s"),
             "easing": Field("motion"), "enabled": Field("on / off")},
}

# What a try never writes, and why (a new thing, not a value with a "before") – said when it is asked for.
NOT_HERE = {
    "joint": {"members": "which parts a joint moves is picking parts in the model (2 Structure), not a value",
              "kind": "turn or slide makes another joint (every coupling's ratio starts again)",
              "follows": "the joint it follows changes who drives: 4 Motion"},
    "mechanism": {"pins": "the pins and links are the Set-up window's: the mechanism is built again"},
    "cylinder": {"mode": "follows / drives rewrites the arm joint's limits (4 Motion > Cylinders)",
                 "pins": "the two pins are a click on the model: the cylinder is built again"},
    "lead_row": {"joint": "which joint a row moves is the lead motion's own editor"},
    "step": {"kind": "another kind of step is another step", "joint": "which joint a step moves is 6 Animation's"},
}


def field(kind: str, name: str) -> Field | None:
    return FIELDS.get(kind, {}).get(name)


def unit_of(f: Field, joint_kind: str = "") -> str:
    if f.unit == J:
        return "deg" if joint_kind == "ROTATE" else "mm"
    return f.unit


# ------------------------------------------------------------------------------------------------ numbers in words

def show(unit: str, v, digits: int = 1) -> str:
    """One value as a person reads it: rad -> '80°', m -> '120 mm', s, %, on / off, an enum in small letters."""
    if isinstance(v, bool):
        return "on" if v else "off"
    if isinstance(v, str):
        return v.lower().replace("_", " ")
    if isinstance(v, (dict, list, tuple)):
        return "moved"
    if v is None:
        return "–"
    v = float(v)
    if unit == "deg":
        return f"{round(math.degrees(v), digits):g}°"
    if unit == "mm":
        return f"{round(v * 1000.0, digits):g} mm"
    if unit == "s":
        return f"{round(v, max(digits, 2)):g} s"
    if unit == "%":
        return f"{round(v, digits):g} %"
    return f"{round(v, max(digits, 3)):g}"


def pair(unit: str, a, b) -> tuple:
    """Two values in words – two numbers that differ are never printed the same (0749's B9: '34.96°', '35°')."""
    x, y = show(unit, a), show(unit, b)
    if all(isinstance(z, (int, float)) and not isinstance(z, bool) for z in (a, b)) and a != b:
        for digits in range(1, 7):
            x, y = show(unit, a, digits), show(unit, b, digits)
            if x != y:
                break
    return x, y


def finite(v) -> bool:
    """A value a try may hold: plain, every number finite (NaN and infinity are refused before anything moves)."""
    if v is None or isinstance(v, (bool, str)):
        return True
    if isinstance(v, (int, float)):
        return math.isfinite(v)
    if isinstance(v, dict):
        return all(isinstance(k, str) and finite(x) for k, x in v.items())
    if isinstance(v, (list, tuple)):
        return all(finite(x) for x in v)
    return False


def same(a, b, tol: float = 1e-7) -> bool:
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(same(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k], tol) for k in a)
    if isinstance(a, (bool, str)) or isinstance(b, (bool, str)) or a is None or b is None:
        return a == b
    try:
        x, y = float(a), float(b)
    except (TypeError, ValueError):
        return False
    if math.isnan(x) or math.isnan(y):
        return math.isnan(x) and math.isnan(y)          # a NaN somewhere in a project is not a change a try made
    return abs(x - y) <= tol


def remarks(unit: str, words: str, value, written) -> list:
    """What is said about a tried value far outside what its field is for (the try still opens), and when the app
    holds another value than the one asked (a clamp)."""
    out = []
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return out
    if unit == "deg" and abs(value) > FAR_TURN + 1e-9:
        out.append(f"{show('deg', value)} is more than a full turn – check the number")
    if unit == "mm" and abs(value) > FAR_SLIDE:
        out.append(f"{show('mm', value)} is more than 100 m – check the number")
    if isinstance(written, (int, float)) and not isinstance(written, bool) \
            and abs(written - value) > 1e-5 * max(1.0, abs(value)):
        a, b = pair(unit, written, value)
        out.append(f"The app holds '{words}' at {a} (asked: {b})")
    return out


# ------------------------------------------------------------------------------------------------ the stamp

def address(kind: str, id: str, name: str, field: str, inside: dict | None = None) -> dict:
    """One value of one thing as separate items (never a list place, never a joined text)."""
    out = {"kind": str(kind), "id": str(id or ""), "name": str(name), "field": str(field)}
    if inside:
        out["in"] = {"kind": str(inside.get("kind", "")), "id": str(inside.get("id", "") or ""),
                     "name": str(inside.get("name", ""))}
    return out


# The stored fields a try may write back, per kind – a stamp naming any other (a name, who a joint follows …) is read
# as broken: a file must never rename or couple a thing when it opens (the independent tester of 0777).
STORED = {
    "joint": {"value", "frame", "use_limits", "rot_min", "rot_max", "slide_min", "slide_max", "couple_ratio",
              "couple_offset_angle", "couple_offset_dist"},
    "cylinder": {"closed_length", "full_stroke"},
    "lead": {"seconds", "position"},
    "lead_row": {"v0", "v1", "start", "end", "easing"},
    "step": {"enabled", "start", "duration", "easing", "use_from", "from_angle", "to_angle", "from_dist", "to_dist",
             "from_height", "to_height"},
}


def _is_address(at) -> bool:
    if not isinstance(at, dict):
        return False
    if not all(isinstance(at.get(k), str) for k in ("kind", "id", "name", "field")):
        return False
    if at["field"] not in STORED.get(at["kind"], ()):
        return False
    ins = at.get("in")
    if ins is not None and not (isinstance(ins, dict) and all(isinstance(ins.get(k), str) for k in ("kind", "id",
                                                                                                     "name"))):
        return False
    return True


def make(at: dict, field_name: str, words: str, field_words: str, unit: str, sort: str, before, value, written,
         also: list, opened: str, remarks_: list) -> dict:
    return {"v": FORMAT, "at": at, "field": field_name, "words": words, "field_words": field_words, "unit": unit,
            "sort": sort, "before": before, "value": value, "written": written, "also": also, "opened": opened,
            "remarks": list(remarks_)}


def dumps(t: dict) -> str:
    return json.dumps(t, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def read(raw) -> dict | None:
    """The stamp read back, or None when there is none. A stamp that is there but cannot be read (half a text, a newer
    format, a value that is not plain) is ``{"broken": True}`` – it is taken off with a line, never guessed at."""
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        return {"broken": True}
    try:
        t = json.loads(raw)
    except ValueError:
        return {"broken": True}
    if not isinstance(t, dict) or t.get("v") != FORMAT or not _is_address(t.get("at")):
        return {"broken": True}
    for k in ("field", "words", "field_words", "unit", "sort", "opened"):
        if not isinstance(t.get(k), str):
            return {"broken": True}
    if not any(t["field"] in FIELDS.get(k, {}) for k in KINDS):
        return {"broken": True}
    if t["sort"] not in SORTS or not finite(t.get("before")) or not finite(t.get("value")) \
            or not finite(t.get("written")):
        return {"broken": True}
    also = t.get("also")
    if not isinstance(also, list):
        return {"broken": True}
    for a in also:
        if not (isinstance(a, dict) and _is_address(a.get("at")) and a.get("sort") in SORTS and finite(a.get("before"))
                and isinstance(a.get("preview", False), bool)):
            return {"broken": True}
    if not isinstance(t.get("remarks", []), list):
        return {"broken": True}
    return t


# ------------------------------------------------------------------------------------------------ words

def line(t: dict, name: str | None = None, value=None) -> str:
    """'Boom highest angle 80°' – the one line a try is called by (``name``: the thing's name now; ``value``: another
    value than the tried one, e.g. the one put back)."""
    name = t["at"]["name"] if name is None else name
    if t["at"]["kind"] in ("step", "lead_row"):
        name = f"'{name}'"
    if t["field"] == "flip":
        return f"{name} {t['field_words']}"
    if t["field"] == "axis":
        return f"{name} {t['field_words']}" + ("" if value is None else " as it was")
    return f"{name} {t['field_words']} {show(t['unit'], t['value'] if value is None else value)}".strip()


def blocked_line(t: dict, name: str | None = None) -> str:
    return f"A try is open: {line(t, name)} – Apply or Reset"


def waits(what: str, t: dict, name: str | None = None) -> str:
    """What a refused button says: 'Build & play waits. A try is open: Boom highest angle 80° – Apply or Reset'."""
    return f"{what} waits. {blocked_line(t, name)}"


def being_tried(t: dict, name: str | None = None, side: bool = False) -> str:
    """'Boom highest angle is being tried (80°)' – what the change list and every other writer is told."""
    name = t["at"]["name"] if name is None else name
    if t["field"] in ("flip", "axis"):
        s = f"{name} {t['field_words']} is being tried"
    else:
        s = f"{name} {t['field_words']} is being tried ({show(t['unit'], t['value'])})"
    return s + (" – this value changed with it" if side else "")


def gone_line(t: dict, what: str = "put back") -> str:
    return f"The {KIND_WORDS.get(t['at']['kind'], t['at']['kind'])} is gone – there is nothing to {what}"


def hand_words(t: dict, now) -> str:
    """'' when the tried value still stands, else what was done to it by hand under the open try."""
    if same(now, t["written"], 1e-6):
        return ""
    if t["field"] in ("flip", "axis") or isinstance(now, (list, dict)):
        return "the axis was changed by hand while the try was open"
    return f"the value was changed by hand to {pair(t['unit'], now, t['written'])[0]} while the try was open"


def saved_with_try_line(t: dict, name: str | None = None, gone: bool = False) -> str:
    """What opening a file that carries a try says, once."""
    head = f"This file was saved while a try was open ({t.get('words', '')})"
    if gone:
        return f"{head}: {gone_line(t)}"
    return f"{head}: the old value was put back – {line(t, name, t['before'])}"


# ------------------------------------------------------------------------------------------------ "is a try open here?"

def _same_field(asked: str, f: str) -> bool:
    if not asked or asked == f:
        return True
    if f in ("frame", "flip", "axis"):
        return asked in ("frame", "flip", "axis", "origin", "direction", "pivot")
    targets = {"to", "to_angle", "to_dist", "to_height"}
    if asked in targets and f in targets:
        return True
    return False


def _same_thing(at: dict, kind: str, id: str, name: str, name_now: str = "") -> bool:
    kind = {"coupling": "joint", "lead_motion": "lead"}.get(kind, kind)
    if at["kind"] != kind:
        return False
    if id and at["id"]:
        return id == at["id"]
    return bool(name) and name in (at["name"], name_now)


def on(t: dict | None, kind: str, id: str = "", name: str = "", field: str = "", name_now: str = "") -> str:
    """A short text when the try ``t`` is open on that value – ``field`` "" = on ANY value of the thing (a try locks
    its thing, not only its value: nothing that makes, removes, copies or replaces the thing may run under it) – else
    "". The thing is matched by its lasting id; by its name only when the asker or the try has no id for it.
    ``name_now`` = the tried thing's name at this moment (a rename under the try)."""
    if not t or t.get("broken"):
        return ""
    at = t["at"]
    if _same_thing(at, kind, id, name, name_now) and (not field or _same_field(field, t["field"])
                                                      or _same_field(field, at["field"])):
        return being_tried(t, name_now or None)
    if at.get("in") and _same_thing(at["in"], kind, id, name) and not field:
        return being_tried(t, name_now or None)             # the animation / lead motion the tried step / row is in
    for a in t.get("also", []):
        if a.get("sort") != "setting":
            continue
        if _same_thing(a["at"], kind, id, name) and (not field or _same_field(field, a["at"]["field"])):
            return being_tried(t, name_now or None, side=True)
    return ""
