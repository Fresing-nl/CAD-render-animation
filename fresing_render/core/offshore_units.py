"""Offshore numbers in the user's units (task 0531; task 0536d: a thin caller of ``core/units.py``). No Blender.

The sea cable's box (4 Motion > Cables and paths > Into the sea) and the sea's rows (5 Scene & Render > Background &
surroundings) ask here how an offshore number is written: water depth, layback, lengths on the seabed, bend radii and
wave heights are **Distances** (stored in metres), tensions **Force** (stored in kN); a wave period stays in seconds
and a weight in water in kg/m (no kind of their own yet). Stored values stay as they are – only what is shown and
typed follows the user's units (``units.current()``). In Metric the texts keep the decimals they had (0531's table,
``units_text.like``); in Imperial the unit's own.

The settings themselves (water depth, layback …) are shown fields of ``blender/units_fields.py``.
"""

from __future__ import annotations

import math

from . import units

# kind: (units kind or None, stored unit, decimals in Metric, fixed word when no kind)
KINDS = {
    "depth": ("distance", "m", 1, None),         # water depth
    "layback": ("distance", "m", 1, None),       # flat distance hang-off -> touch-down
    "length": ("distance", "m", 1, None),        # cable hanging / lying on the seabed
    "bend": ("distance", "m", 2, None),          # bend radius, MBR
    "hs": ("distance", "m", 1, None),            # significant wave height
    "tp": (None, "s", 0, "s"),                   # peak wave period
    "tension": ("force", "kN", 1, None),
    "weight": (None, "kg/m", 1, "kg/m"),         # weight in water
}


def _field(kind: str):
    k, stored, _dec, word = KINDS[kind]
    if k is None:
        return 1.0, word, False
    return units.field_unit(k, stored)


def unit(kind: str) -> str:
    return _field(kind)[1]


def shown(kind: str, value: float) -> float:
    """The number shown / typed for a stored value."""
    return float(value) * _field(kind)[0]


def stored(kind: str, value: float) -> float:
    """The stored value of a number typed in the shown unit."""
    return float(value) / _field(kind)[0]


def number(value: float, decimals: int) -> str:
    """'2.5', '4', '1.25': no trailing zeros (a range reads as the table it comes from)."""
    text = f"{float(value):.{max(int(decimals), 0)}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _decimals(kind: str) -> int:
    k, _stored, dec, _word = KINDS[kind]
    if k is None:
        return dec
    ch = units.current()
    if ch.unit(k).key == units.METRIC_UNITS[k] and k not in ch.preset.decimals:
        return dec
    u = ch.unit(k)
    return ch.preset.decimals.get(k, u.decimals if u.key != "ft_in" else units.KINDS[k]["ft"].decimals)


def show(kind: str, value: float, decimals: int | None = None) -> str:
    """'12.5 m', '41 ft', '8 s': a stored value in its shown unit, trailing zeros dropped."""
    f, word, _imp = _field(kind)
    v = float(value) * f
    if not math.isfinite(v):
        return f"– {word}"
    return f"{number(v, _decimals(kind) if decimals is None else decimals)} {word}"


def span(kind: str, lo: float, hi: float, decimals: int = 2) -> str:
    """'2.5–4 m': a range of stored values in the shown unit."""
    return f"{number(shown(kind, lo), decimals)}–{number(shown(kind, hi), decimals)} {unit(kind)}"


def label(words: str, kind: str) -> str:
    """'Water depth (m)': a field's label with its unit."""
    return f"{words} ({unit(kind)})"


__all__ = ["KINDS", "unit", "shown", "stored", "number", "show", "span", "label"]
