"""Offshore numbers in offshore units (task 0531). No Blender.

The ONE place the sea cable's box (4 Motion > Cables and paths > Into the sea) and the sea's rows (5 Scene & Render >
Background & surroundings) take the unit of an offshore number from: water depth, layback and lengths on the seabed in
metres, bend radii in metres, wave height (Hs) in metres, wave period (Tp) in seconds. Stored values stay SI (m, s, kN,
kg/m) – only what is shown and typed goes through here.

The units study 0536 (route B) plans one helper ``core/units.py`` for the whole app; its build U3 swaps this table for
``units.show`` / the user's Distances unit. Nothing else needs to change: the "shown" fields (``props.FRCable``'s
``*_m`` fields, ``FRSettings.sea_depth_m``) read and write through :func:`shown` / :func:`stored`, labels through
:func:`label`, texts through :func:`show`.
"""

from __future__ import annotations

import math

# kind: (unit word, shown value per stored value, decimals shown)
KINDS = {
    "depth": ("m", 1.0, 1),          # water depth (stored in m)
    "layback": ("m", 1.0, 1),        # flat distance hang-off -> touch-down (m)
    "length": ("m", 1.0, 1),         # cable hanging / lying on the seabed (m)
    "bend": ("m", 1.0, 2),           # bend radius, MBR (m)
    "hs": ("m", 1.0, 1),             # significant wave height (m)
    "tp": ("s", 1.0, 0),             # peak wave period (s)
    "tension": ("kN", 1.0, 1),       # (kN)
    "weight": ("kg/m", 1.0, 1),      # weight in water (kg/m)
}


def unit(kind: str) -> str:
    return KINDS[kind][0]


def shown(kind: str, value: float) -> float:
    """The number shown / typed for a stored value."""
    return float(value) * KINDS[kind][1]


def stored(kind: str, value: float) -> float:
    """The stored value of a number typed in the shown unit."""
    return float(value) / KINDS[kind][1]


def number(value: float, decimals: int) -> str:
    """'2.5', '4', '1.25': no trailing zeros (a range reads as the table it comes from)."""
    text = f"{float(value):.{max(int(decimals), 0)}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def show(kind: str, value: float, decimals: int | None = None) -> str:
    """'12.5 m', '8 s': a stored value in its shown unit."""
    word, _f, dec = KINDS[kind]
    v = shown(kind, value)
    if not math.isfinite(v):
        return f"– {word}"
    return f"{number(v, dec if decimals is None else decimals)} {word}"


def span(kind: str, lo: float, hi: float, decimals: int = 2) -> str:
    """'2.5–4 m': a range of stored values in the shown unit."""
    return f"{number(shown(kind, lo), decimals)}–{number(shown(kind, hi), decimals)} {unit(kind)}"


def label(words: str, kind: str) -> str:
    """'Water depth (m)': a field's label with its unit."""
    return f"{words} ({unit(kind)})"
