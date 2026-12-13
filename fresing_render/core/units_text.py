"""Units in message texts (task 0536h) – no Blender.

``like(metres, "size", 0)`` is ``units.show`` with the decimals an older text had *while the user's unit is the Metric
standard for that kind and he has not set decimals of his own*: a message that said "12 mm" still says "12 mm" in Metric,
and says "0.5 in" (the unit's own decimals) in Imperial. Values are SI (metres, radians) unless ``stored=`` says another
unit; ``deg`` takes degrees.
"""

from __future__ import annotations

import math
import re as _re

from . import units


def like(value, kind: str, decimals: int | None = None, *, choice=None, **kw) -> str:
    ch = choice if choice is not None else units.current()
    if decimals is not None and "unit" not in kw and kind not in ch.preset.decimals \
            and ch.unit(kind).key == units.METRIC_UNITS[kind]:
        kw["decimals"] = decimals
    return units.show(value, kind, choice=ch, **kw)


def mm(metres, decimals: int = 0, **kw) -> str:
    """A length that was written "… mm" (a size, offset or gap)."""
    return like(metres, "size", decimals, **kw)


def m(metres, decimals: int = 1, **kw) -> str:
    """A length that was written "… m" (a distance, a person's height, a path)."""
    return like(metres, "distance", decimals, **kw)


def deg(degrees, decimals: int = 0, **kw) -> str:
    """An angle that was written "…°"."""
    return like(math.radians(degrees), "angle", decimals, **kw)


# ---------------------------------------------------------------------------------------------------------------------
# task 0536e (lifting): the kinds 0536h did not need. Each takes the value in the unit the old text was written in, so a
# call reads like the text it replaces: ``t(gross_t, 2)`` for "{gross_t:.2f} t". ``decimals="g"`` = the old ``:g``
# (trailing zeros dropped) on the Metric standard. ``metric=`` = the unit the old text used when it is not the Metric
# standard's own (a hoist's own mass "25 kg": Mass is t in Metric) – used only while the user is on that standard.

G = units.G


def _like(value, kind, decimals, metric=None, **kw) -> str:
    ch = kw.pop("choice", None)
    ch = ch if ch is not None else units.current()
    if "unit" not in kw and ch.unit(kind).key == units.METRIC_UNITS[kind]:
        if metric:
            kw["unit"] = metric
        if kind not in ch.preset.decimals:
            if decimals == "g":
                kw.update(decimals=6, trim=True)
            elif decimals is not None:
                kw["decimals"] = decimals
    return units.show(value, kind, choice=ch, **kw)


def t(tonnes, decimals="g", **kw) -> str:
    """A mass written "… t" (a load, a WLL, a counterweight). Imperial: lb (the Mass kind's unit – one unit for every
    mass, so a check row's value and limit always read in the same unit)."""
    return _like(tonnes * 1000.0, "mass", decimals, **kw)


def kg(kilograms, decimals=0, **kw) -> str:
    """A mass written "… kg" (a hoist's own mass): kg while the user is on Metric, else his Mass unit."""
    return _like(kilograms, "mass", decimals, metric="kg", **kw)


def kn(kilonewtons, decimals=1, **kw) -> str:
    """A force written "… kN" (a rope pull, an outrigger load). Imperial: kip."""
    return _like(kilonewtons * 1000.0, "force", decimals, **kw)


def tm(tonne_metres, decimals=1, **kw) -> str:
    """A moment written "… t·m" (a load moment). Imperial: kip·ft."""
    return _like(tonne_metres * 1000.0 * G, "moment", decimals, **kw)


def kpa(kilopascals, decimals=0, **kw) -> str:
    """A ground pressure written "… kPa". Imperial: psi."""
    return _like(kilopascals * 1000.0, "pressure", decimals, **kw)


def speed(metres_per_second, decimals=1, **kw) -> str:
    """A speed written "… m/s" (wind, hoist). Imperial: mph."""
    return _like(metres_per_second, "speed", decimals, **kw)


def size(metres, decimals=0, **kw) -> str:
    """``mm`` with ``decimals="g"`` allowed (a size written "{x:g} mm")."""
    return _like(metres, "size", decimals, **kw)


def dist(metres, decimals="g", **kw) -> str:
    """``m`` with ``decimals="g"`` allowed (a distance written "{x:g} m")."""
    return _like(metres, "distance", decimals, **kw)


def cm(metres, decimals=0, **kw) -> str:
    """A length written "… cm": cm on the Metric standard, else the Sizes unit."""
    return _like(metres, "size", decimals, metric="cm", **kw)


def angle(degrees, decimals="g", **kw) -> str:
    """``deg`` with ``decimals="g"`` allowed ("{a:g}°")."""
    return _like(math.radians(degrees), "angle", decimals, **kw)


def number(value, kind, decimals="g", **kw) -> str:
    """The number alone, no unit word (a range "4–8 m" written as ``number(4) + "–" + dist(8)``)."""
    return _like(value, kind, decimals, word=False, **kw)


def old(value, kind: str, unit: str, decimals: int | None = None, *, choice=None, **kw) -> str:
    """A value whose text was written in ``unit`` (a key of ``kind`` that is not its Metric standard – a cable's line
    speed in m/min; task 0536f): in that unit with the old decimals while the user is on the Metric
    standard for the kind and has set no decimals of his own, in his own unit otherwise. ``value`` SI."""
    ch = choice if choice is not None else units.current()
    if kind not in ch.preset.decimals and ch.unit(kind).key == units.METRIC_UNITS[kind]:
        return units.show(value, kind, unit=unit, decimals=decimals, choice=ch, **kw)
    return units.show(value, kind, choice=ch, **kw)


# ---------------------------------------------------------------------------------------------------------------------
# task 0536k: a text written earlier in one choice, shown in another (a plan sheet's check rows were written in the
# screen units when the path was checked; the sheet speaks the project's Units for outputs)

RETEXT_KINDS = ("distance", "size", "mass", "force", "moment", "pressure", "speed")
_EXTRA = {"kg": ("mass", "kg"), "cm": ("size", "cm"), "mm": ("size", "mm"), "m": ("distance", "m")}


def _words(src) -> dict:
    out = {}
    for kind in RETEXT_KINDS:
        u = src.unit(kind)
        if u.key != "ft_in":
            out.setdefault(u.word, (kind, u.key))
    for w, (kind, key) in _EXTRA.items():
        out.setdefault(w, (kind, key))
    return out


def retext(text: str, src, dst) -> str:
    """Every "<number> <unit word>" of ``text`` (written in ``src``) written again in ``dst``: "27.9 t" -> "61 509 lb",
    "121 kPa" -> "17.5 psi". The words that are not a number with a unit stay as they are; the same choice changes
    nothing (a Metric sheet stays byte for byte)."""
    if not text or src is None or dst is None or units.same(src, dst):
        return text
    words = _words(src)
    alt = "|".join(_re.escape(w) for w in sorted(words, key=len, reverse=True))
    sign = _re.escape(src.sign)
    pat = _re.compile(r"(?<![\w.,])([−-]?\d{1,3}(?:[  ]\d{3})+(?:" + sign + r"\d+)?|[−-]?\d+(?:" + sign
                      + r"\d+)?) ?(" + alt + r")(?![\w²³/·])")

    def one(m):
        num, word = m.group(1), m.group(2)
        kind, key = words[word]
        try:
            v = float(num.replace(" ", "").replace(" ", "").replace("−", "-").replace(src.sign, "."))
        except ValueError:
            return m.group(0)
        return units.show(v * units.KINDS[kind][key].factor, kind, choice=dst)

    return pat.sub(one, str(text))
