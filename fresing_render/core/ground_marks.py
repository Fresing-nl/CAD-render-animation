"""How the marks in a cut through the ground look (task 0869b, round 2), no Blender: the ready-made styles, the file of a style
the user saved, and where the names of the layers stand.

- A **style** is a dict of the settings in ``LOOK`` (size, colours, lines, plate). A ready-made one changes the look only; which marks
  are shown and on which side they stand (``SHOWN``) stays as the user has it. A **saved** style holds both.
- ``text`` / ``read``: the file (``.frmarks``, a small JSON). An unknown or broken value is left out and said, never a crash.
- ``rows``: the names of thin layers would lie on each other; they are pushed apart, each with a line to its layer."""

from __future__ import annotations

import json
import math

EXT = ".frmarks"
FORMAT = "fresing-ground-marks"
PLATES = ("PLATE", "OUTLINE", "NONE")
STAFFS = ("BLOCKS", "LINE")
SIDES = ("LEFT", "RIGHT")

# setting -> what it may be: (lowest, highest), a tuple of words, "colour" or "tick"
LOOK = {"mark_size": (20.0, 500.0), "text_colour": "colour", "line_colour": "colour", "plate_colour": "colour",
        "line_thick": (20.0, 500.0), "plate": PLATES, "bold": "tick", "brand": "tick", "staff_look": STAFFS}
SHOWN = {"names": "tick", "thicks": "tick", "staff": "tick", "mark": "tick", "water_mark": "tick", "mark_side": SIDES}
ALL = {**LOOK, **SHOWN}

WHITE, INK, NIGHT = (0.94, 0.94, 0.92), (0.012, 0.014, 0.018), (0.0075, 0.0144, 0.0273)
STYLES = {
    "TECH": ("Technical", "Technical drawing: thin black lines and small text on white plates",
             {"mark_size": 90.0, "text_colour": INK, "line_colour": INK, "plate_colour": WHITE, "line_thick": 60.0, "plate": "PLATE",
              "bold": False, "brand": False, "staff_look": "LINE"}),
    "CLEAN": ("Clean", "White text and lines with a dark edge, no plates: as little as possible over the picture",
              {"mark_size": 100.0, "text_colour": WHITE, "line_colour": WHITE, "plate_colour": INK, "line_thick": 70.0,
               "plate": "OUTLINE", "bold": False, "brand": False, "staff_look": "LINE"}),
    "BOLD": ("Bold for film", "Large yellow text on black plates and thick lines: also read on a phone",
             {"mark_size": 122.0, "text_colour": (1.0, 0.62, 0.03), "line_colour": (1.0, 0.62, 0.03), "plate_colour": INK,
              "line_thick": 170.0, "plate": "PLATE", "bold": True, "brand": False, "staff_look": "BLOCKS"}),
    "BRAND": ("My brand kit", "The colours and the font of your brand kit (6 Animation > Finishing > Brand kit). Another kit changes "
                              "the marks too",
              {"mark_size": 100.0, "text_colour": WHITE, "line_colour": WHITE, "plate_colour": NIGHT, "line_thick": 100.0,
               "plate": "PLATE", "bold": False, "brand": True, "staff_look": "BLOCKS"}),
}


class StyleError(ValueError):
    """The file cannot be used; the message is for the user."""


def good(key: str, value):
    """The value as the setting takes it, or None when it is no such value."""
    kind = ALL.get(key)
    if kind == "tick":
        return value if isinstance(value, bool) else None
    if kind == "colour":
        if not isinstance(value, (list, tuple)) or len(value) != 3:
            return None
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in value):
            return None
        return tuple(min(max(float(v), 0.0), 1.0) for v in value)
    if kind is None:
        return None
    if isinstance(kind[0], str):
        return value if isinstance(value, str) and value in kind else None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return min(max(float(value), kind[0]), kind[1])


def same(values: dict, style: str) -> bool:
    """Is that how it looks now? (Colours of a brand kit do not count: the kit gives them.)"""
    want = STYLES[style][2]
    for k, v in want.items():
        if want["brand"] and ALL[k] == "colour":
            continue
        have = values[k]
        if ALL[k] == "colour":
            if any(abs(a - b) > 2e-3 for a, b in zip(have, v)):
                return False
        elif isinstance(v, float):
            if abs(have - v) > 0.05:
                return False
        elif have != v:
            return False
    return True


def text(name: str, values: dict) -> str:
    out = {k: ([round(float(x), 5) for x in values[k]] if ALL[k] == "colour" else values[k]) for k in ALL}
    return json.dumps({"format": FORMAT, "version": 1, "name": name, "marks": out}, indent=1, ensure_ascii=False) + "\n"


def read(words: str) -> tuple:
    """({setting: value}, [what was left out, in words]). StyleError when it is no such file."""
    try:
        d = json.loads(words)
    except (ValueError, RecursionError) as exc:
        raise StyleError("This is no style of marks: the file cannot be read") from exc
    if not isinstance(d, dict) or d.get("format") != FORMAT or not isinstance(d.get("marks"), dict):
        raise StyleError("This is no style of marks")
    out, left = {}, []
    for k, v in d["marks"].items():
        g = good(k, v)
        if g is None:
            left.append(str(k)[:40])
        else:
            out[k] = g
    if not out:
        raise StyleError("There is nothing in this style that the app knows")
    return out, [f"left out: {', '.join(left)} (from a newer version, or changed by hand)"] if left else []


def rows(thick, deep: float, high: float) -> list:
    """[(layer, how deep its middle lies, how deep its name stands)] of the layers that are seen down to ``deep``. ``high``: how
    much room one name takes. Names push each other apart, and stay inside the opening as long as there is room."""
    out, d = [], 0.0
    n = len(thick)
    for k, t in enumerate(thick):
        low = deep if k == n - 1 else min(d + max(float(t), 0.0), deep)
        if low - d > 0.12 * high:
            out.append([k, 0.5 * (d + low), 0.5 * (d + low)])
        d += max(float(t), 0.0)
        if d >= deep:
            break
    at = [r[2] for r in out]
    lo, hi = 0.55 * high, deep - 0.55 * high
    if at and hi > lo:
        room = min(high, (hi - lo) / max(len(at) - 1, 1)) if len(at) > 1 else high
        at = [min(max(a, lo), hi) for a in at]
        for i in range(1, len(at)):                                   # down …
            at[i] = max(at[i], at[i - 1] + room)
        at[-1] = min(at[-1], hi)
        for i in range(len(at) - 2, -1, -1):                          # … and up again
            at[i] = min(at[i], at[i + 1] - room)
    return [(k, mid, a) for (k, mid, _), a in zip(out, at)]


def number(v: float) -> str:
    """0.9, 1.25, 2.0 – one or two decimals."""
    s = f"{v:.2f}"
    return s[:-1] if s.endswith("0") else s
