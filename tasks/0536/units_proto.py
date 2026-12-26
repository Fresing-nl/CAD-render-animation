"""Task 0536: a prototype of ``core/units.py`` – show and read quantities per kind of measurement. No Blender.

Not app code: the build task writes the real module (with its own tests); this one proves the design and is measured
by ``tasks/0536/test_units_proto.py``.

Every value is stored in SI (metres, kilograms, newtons, seconds, radians) – except the settings that today store
another unit (``STORED``: mm, mm/min, rpm, t, knots …); the panel passes ``stored=`` for those, nothing is converted
in the project.

    show(12.5, "length")                    -> "12 500 mm"         (the user's unit for the kind)
    show(12.5, "distance")                  -> "12.50 m"
    show(0.6858, "length", unit="ft_in")    -> "2′ 3″"
    read("2 ft 3 in", "length")             -> 0.6858
    read("1,5", "distance")                 -> 1.5                 (a bare number is in the shown unit; comma = point)
    preset("imperial")                      -> {"length": "in", "distance": "ft", "mass": "lb", ...}
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

G = 9.80665


@dataclass(frozen=True)
class Unit:
    key: str          # stored in the settings file
    word: str         # shown after the number
    factor: float     # SI value of 1 of this unit
    decimals: int     # standard decimals
    title: str        # in the Settings list
    aliases: tuple = ()
    offset: float = 0.0  # temperature only


def _u(key, word, factor, decimals, title, *aliases, offset=0.0):
    return Unit(key, word, factor, decimals, title, tuple(aliases), offset)


IN, FT, LB = 0.0254, 0.3048, 0.45359237
LBF = LB * G
KINDS: dict[str, dict[str, Unit]] = {
    # part sizes, offsets, cable Ø, tool sizes – today's mm fields
    "length": {u.key: u for u in (
        _u("mm", "mm", 0.001, 1, "millimetres", "millimetre", "millimeters"),
        _u("cm", "cm", 0.01, 2, "centimetres"),
        _u("m", "m", 1.0, 3, "metres", "meter", "meters", "metre"),
        _u("in", "in", IN, 3, "inches", "inch", '"', "″"),
        _u("ft", "ft", FT, 3, "feet", "foot", "'", "′"),
        _u("ft_in", "ft+in", FT, 0, "feet + inches (2′ 3 1/4″)"),
    )},
    # site, sea and crane distances: water depth, layback, radius, boom, vessel
    "distance": {u.key: u for u in (
        _u("mm", "mm", 0.001, 0, "millimetres"),
        _u("m", "m", 1.0, 2, "metres"),
        _u("ft", "ft", FT, 1, "feet"),
        _u("ft_in", "ft+in", FT, 0, "feet + inches"),
    )},
    "mass": {u.key: u for u in (
        _u("kg", "kg", 1.0, 0, "kilograms"),
        _u("t", "t", 1000.0, 2, "tonnes (1 000 kg)", "tonne", "tonnes"),
        _u("lb", "lb", LB, 0, "pounds", "lbs"),
        _u("sh_tn", "sh tn", 2000 * LB, 2, "short tons (2 000 lb, US)", "short ton", "ton", "tons", "tn"),
    )},
    "force": {u.key: u for u in (
        _u("kN", "kN", 1000.0, 1, "kilonewtons"),
        _u("tf", "t", 1000.0 * G, 2, "tonnes-force (as on load charts)", "t"),
        _u("lbf", "lbf", LBF, 0, "pounds-force"),
        _u("kip", "kip", 1000 * LBF, 2, "kips (1 000 lbf)", "kips"),
    )},
    "moment": {u.key: u for u in (
        _u("kN_m", "kN·m", 1000.0, 1, "kilonewton-metres", "kNm", "kN m"),
        _u("t_m", "t·m", 1000.0 * G, 1, "tonne-metres (load moment)", "tm", "t m"),
        _u("lbf_ft", "lbf·ft", LBF * FT, 0, "pound-feet", "ft lbf", "ft·lbf", "lb ft"),
        _u("kip_ft", "kip·ft", 1000 * LBF * FT, 1, "kip-feet", "kip ft"),
    )},
    "pressure": {u.key: u for u in (     # ground bearing under mats and outriggers
        _u("kPa", "kPa", 1000.0, 0, "kilopascals (kN/m²)", "kN/m2", "kN/m²"),
        _u("t_m2", "t/m²", 1000.0 * G, 1, "tonnes per m²", "t/m2"),
        _u("bar", "bar", 1e5, 2, "bar"),
        _u("psi", "psi", LBF / IN ** 2, 1, "pounds per in²"),
        _u("ksf", "ksf", 1000 * LBF / FT ** 2, 2, "kips per ft²"),
    )},
    "speed": {u.key: u for u in (        # wind, current, vessel, hoist and cable speeds
        _u("m_s", "m/s", 1.0, 2, "metres per second", "m/s"),
        _u("m_min", "m/min", 1 / 60, 1, "metres per minute", "m/min"),
        _u("km_h", "km/h", 1 / 3.6, 1, "kilometres per hour", "km/h", "kph"),
        _u("kn", "kn", 1852 / 3600, 1, "knots", "knot", "knots", "kt"),
        _u("ft_s", "ft/s", FT, 2, "feet per second", "ft/s", "fps"),
        _u("ft_min", "ft/min", FT / 60, 0, "feet per minute", "ft/min", "fpm"),
        _u("mph", "mph", 1609.344 / 3600, 1, "miles per hour"),
    )},
    "sea_speed": {u.key: u for u in (    # current and vessel speed (pick 7 ★: knots in both systems)
        _u("kn", "kn", 1852 / 3600, 1, "knots", "knot", "knots", "kt"),
        _u("m_s", "m/s", 1.0, 2, "metres per second", "m/s"),
        _u("mph", "mph", 1609.344 / 3600, 1, "miles per hour"),
    )},
    "feed": {u.key: u for u in (         # CNC feed and rapid
        _u("mm_min", "mm/min", 0.001 / 60, 0, "mm per minute", "mm/min"),
        _u("m_min", "m/min", 1 / 60, 2, "metres per minute", "m/min"),
        _u("in_min", "in/min", IN / 60, 1, "inches per minute", "in/min", "ipm"),
    )},
    "turning": {u.key: u for u in (      # spindle, drum, motor speed – no metric / imperial difference
        _u("rpm", "rpm", 2 * math.pi / 60, 0, "turns per minute", "rpm", "1/min"),
        _u("deg_s", "°/s", math.pi / 180, 1, "degrees per second", "°/s", "deg/s"),
    )},
    "angle": {u.key: u for u in (
        _u("deg", "°", math.pi / 180, 1, "degrees", "deg", "degrees", "°"),
        _u("rad", "rad", 1.0, 3, "radians", "rad", "radians"),
    )},
    "temperature": {u.key: u for u in (   # not shown today; in the list for later (welds, coolant)
        _u("C", "°C", 1.0, 0, "degrees Celsius", "°C", "C", offset=273.15),
        _u("F", "°F", 5 / 9, 0, "degrees Fahrenheit", "°F", "F", offset=273.15 - 32 * 5 / 9),
    )},
}
TITLES = {"length": "Sizes", "distance": "Distances", "mass": "Mass", "force": "Force", "moment": "Moment",
          "pressure": "Ground pressure", "speed": "Speed", "sea_speed": "Sea speed", "feed": "Feed (CNC)", "turning": "Turning speed",
          "angle": "Angle", "temperature": "Temperature"}
EXAMPLES = {"length": "part sizes, offsets, hole and cable Ø, tool sizes",
            "distance": "water depth, layback, crane radius, boom, vessel, site",
            "mass": "loads, parts, gear", "force": "rope pull, sling force, outrigger load",
            "moment": "load moment", "pressure": "under mats and outriggers",
            "speed": "wind, hoist and cable", "sea_speed": "current, vessel", "feed": "feed and rapid",
            "turning": "spindle, drum, motor", "angle": "joints, boom, sling angles",
            "temperature": "(later)"}

PRESETS = {
    "metric": {"length": "mm", "distance": "m", "mass": "t", "force": "kN", "moment": "t_m", "pressure": "kPa",
               "speed": "m_s", "sea_speed": "kn", "feed": "mm_min", "turning": "rpm", "angle": "deg", "temperature": "C"},
    "imperial": {"length": "in", "distance": "ft", "mass": "lb", "force": "kip", "moment": "kip_ft",
                 "pressure": "psi", "speed": "mph", "sea_speed": "kn", "feed": "in_min", "turning": "rpm", "angle": "deg",
                 "temperature": "F"},
}
# a setting that stores another unit than SI says so (``show(v, kind, stored="mm")``)
STORED = {"mm": ("length", 0.001), "m": ("length", 1.0), "t": ("mass", 1000.0), "kg": ("mass", 1.0),
          "mm/min": ("feed", 0.001 / 60), "mm/s": ("speed", 0.001), "m/min": ("speed", 1 / 60),
          "knots": ("speed", 1852 / 3600), "rpm": ("turning", 2 * math.pi / 60), "deg": ("angle", math.pi / 180)}


class Choice:
    """The user's units: a preset or Custom, a unit per kind, decimals per kind (None = the unit's own)."""

    def __init__(self, system: str = "metric", units: dict | None = None, decimals: dict | None = None):
        self.units = dict(PRESETS["metric"])
        self.units.update(PRESETS.get(system, {}))
        self.units.update(units or {})
        self.decimals = dict(decimals or {})

    @property
    def system(self) -> str:
        """"metric" / "imperial" when every kind is that preset's, else "custom" (shown as Custom in the menu)."""
        for name, p in PRESETS.items():
            if all(self.units.get(k) == u for k, u in p.items()) and not self.decimals:
                return name
        return "custom"

    def unit(self, kind: str) -> Unit:
        return KINDS[kind][self.units[kind]]


CHOICE = Choice()          # the app's one choice (read from the settings file at start)


def _group(text: str) -> str:
    """Thousands with a thin space, as the app writes today ("12 500 mm")."""
    head, dot, tail = text.partition(".")
    neg = head.startswith("-")
    head = head.lstrip("-")
    if len(head) > 4:
        head = f"{int(head):,}".replace(",", " ")
    return ("−" if neg else "") + head + dot + tail


def _ft_in(metres: float, sixteenths: bool = True) -> str:
    inches = abs(metres) / IN
    step = 16 if sixteenths else 1
    n = round(inches * step)
    ft, rest = divmod(n, 12 * step)
    whole, frac = divmod(rest, step)
    f = ""
    if frac:
        g = math.gcd(frac, step)
        f = f" {frac // g}/{step // g}"
    inch = f"{whole}{f}" if whole or not f else f.strip()          # "9/16″", not "0 9/16″"
    s = (f"{ft}′ " if ft else "") + f"{inch}″"
    return ("−" if metres < 0 else "") + s


def show(value: float, kind: str, *, stored: str | None = None, unit: str | None = None,
         decimals: int | None = None, choice: Choice | None = None, word: bool = True) -> str:
    """The value as text in the user's unit for ``kind``: "12 500 mm", "41.0 ft", "2′ 3″"."""
    if value is None or not math.isfinite(value):
        return "–"
    ch = choice or CHOICE
    si = value * STORED[stored][1] if stored else value
    u = KINDS[kind][unit] if unit else ch.unit(kind)
    if u.key == "ft_in":
        return _ft_in(si)
    v = (si - u.offset) / u.factor
    d = decimals if decimals is not None else ch.decimals.get(kind, u.decimals)
    txt = _group(f"{v:.{d}f}")
    if not word:
        return txt
    return f"{txt}{u.word}" if u.word == "°" else f"{txt} {u.word}"


_NUM = r"[-−+]?(?:\d[\d   ]*(?:[.,]\d+)?|[.,]\d+)(?:\s*/\s*\d+)?"
_TOKEN = re.compile(rf"\s*({_NUM})\s*([^\d\s\-−+.,][^\d\-−+]*?)?\s*(?=$|[-−+]?\d|[.,]\d)")


def _number(text: str) -> float:
    t = text.replace("−", "-").replace(" ", "").replace(" ", "")
    if "/" in t:
        a, b = t.split("/")
        return float(a.replace(" ", "").replace(",", ".")) / float(b)
    t = t.strip()
    if re.fullmatch(r"-?\d{1,3}( \d{3})+(\.\d+)?", t):   # "1 500" = fifteen hundred
        t = t.replace(" ", "")
    if " " in t:
        raise ValueError(f"'{text}' is two numbers")
    if t.count(",") == 1 and "." not in t:               # "2,5" = 2.5 (Dutch, German) – never a list
        t = t.replace(",", ".")
    return float(t)


class ReadError(ValueError):
    pass


def _find(kind: str, word: str) -> Unit | None:
    w = word.strip().rstrip(".").replace("²", "2").lower()
    for u in KINDS[kind].values():
        names = {u.key.lower(), u.word.lower().replace("²", "2"), *(a.lower().replace("²", "2") for a in u.aliases)}
        if w in names:
            return u
    return None


def read(text: str, kind: str, *, stored: str | None = None, choice: Choice | None = None) -> float:
    """Typed text -> the stored value. A bare number is in the shown unit; units may be mixed and added
    ("2 ft 3 in", "1 m 20 cm", "3 1/2 in", "2′ 3″"); a comma is a decimal point. Raises ReadError with a plain
    reason."""
    ch = choice or CHOICE
    t = text.strip().replace("′", "'").replace("″", '"')
    if not t:
        raise ReadError("Type a number")
    # "3 1/2 in" -> "3+1/2 in"
    t = re.sub(r"(\d)\s+(\d+\s*/\s*\d+)", r"\1+\2", t)
    shown = ch.unit(kind)
    if shown.key == "ft_in":
        shown = KINDS[kind]["ft"]
    total, pieces, pos = 0.0, 0, 0
    parts = re.findall(r"([-−+]?\s*[\d.,   ]*\d(?:\s*/\s*\d+)?|[-−+]?\s*[.,]\d+)\s*([^\d\s+\-−][^\d+\-−]*)?",
                       t)
    if not parts:
        raise ReadError(f"'{text}' is not a number")
    joined = "".join(a + (b or "") for a, b in parts).replace(" ", "")
    if joined.replace("+", "") != t.replace(" ", "").replace("+", ""):
        raise ReadError(f"'{text}': cannot read it (type e.g. 12.5, 12.5 mm or 2 ft 3 in)")
    # "3 1/2 in": a whole number before a fraction takes the fraction's unit
    parts = [(n, w) if (w or i + 1 >= len(parts) or "/" not in parts[i + 1][0]) else (n, parts[i + 1][1])
             for i, (n, w) in enumerate(parts)]
    for num, word in parts:
        num = num.replace("+", "").strip()
        try:
            v = _number(num)
        except ValueError:
            raise ReadError(f"'{num}' is not a number (a decimal comma or point is fine: 2,5 or 2.5)") from None
        word = (word or "").strip()
        if word:
            u = _find(kind, word)
            if u is None and kind == "distance":          # "2′ 3″" in a distance: the inches of sizes
                u = _find("length", word)
            if u is None:
                known = ", ".join(x.word for x in KINDS[kind].values() if x.key != "ft_in")
                raise ReadError(f"'{word}' is not a unit of {TITLES[kind].lower()} (use {known})")
        else:
            # a bare number after "2 ft" is inches ("2 ft 3"), else the shown unit
            u = KINDS[kind]["in"] if (pieces and kind in ("length", "distance") and "in" in KINDS[kind]) else shown
            if pieces and kind == "distance":
                u = Unit("in", "in", IN, 3, "inches")
        total += v * u.factor + u.offset
        pieces += 1
    return total / STORED[stored][1] if stored else total


def preset(system: str) -> dict:
    return dict(PRESETS[system])
