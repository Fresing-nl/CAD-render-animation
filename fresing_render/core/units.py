"""The app's own units (task 0536a, study 0536 route B) – no Blender.

One place every panel, message, sheet and the 3D page asks how a quantity is written and read. Nothing here is
visible yet: the choice (Fresing menu > Units, Settings > Units, ``fresing_units.json``) comes with task 0536b; until
then only the private ``_mm()`` formatters call ``show`` – with ``PLAIN``, so their text stays exactly as it was.

**Stored values never change.** A project keeps SI (metres, kilograms, newtons, seconds, radians), except the settings
that store another unit today (``STORED``: mm, mm/min, rpm, t, knots …) – they pass ``stored=`` and nothing is
converted in the project.

**Kinds** (``KINDS``, 13): Sizes, Distances, Mass, Force, Moment, Ground pressure, Speed, Sea speed, Feed, Turning
speed, Angle, Volume, Acceleration – a unit and decimals per kind. **Presets** (``Preset``): Metric and Imperial built
in; a user's own and a company's / department's are the same thing at another ``level``. A **choice** (``Choice``) is
the active preset + the user's own decimal sign and knot symbol.

**The decimal sign** (``resolve_decimal``): the user's own > the preset's > the organisation's standard > the PC's
Windows decimal sign (``csv_out._windows_decimal``) > a point. Digits are grouped by a no-break space in both systems
("27 558 lb", "12 000 rpm"; a number of four digits stays whole: "5000 mm/min"); never "," or "." as a thousands mark.
Files programs read (G-code, DXF, JSON, STEP, glTF, the 3D page's data) take ``machine()``: always a point.

    show(12.5, "size")                        -> "12 500.0 mm"
    show(0.0135, "size", unit="in")           -> "0.531 in"
    show(0.6921, "size", unit="ft_in")        -> "2′ 3 1/4″"
    show(12.5, "mass", stored="t", choice=IMPERIAL_CHOICE)  -> "27 558 lb"
    read("2 ft 3 1/4 in", "size")             -> 0.6921
    show_fixed(2300, "power", stored="kW")    -> "2300 kW" (``FIXED``: the same in every system, task 0839c)
    read("1,500", "size")                     -> ReadError "1,500 – did you mean 1500 or 1.5? Type 1500 or 1.5"
    machine(12.5, 3)                          -> "12.500"
"""

from __future__ import annotations

import math
import re
import sys

G = 9.80665                                  # standard gravity: tonnes-force, pounds-force
IN, FT, LB = 0.0254, 0.3048, 0.45359237
LBF = LB * G
NBSP = " "                              # groups digits: one character, a number never wraps
MINUS = "−"
FORMAT = 1                                   # of a preset's dict (``Preset.to_dict``)
LEVELS = ("builtin", "company", "department", "mine")
KNOTS = ("kn", "kt")                         # ISO 80000-3 / ICAO (aviation, weather)
FRACTIONS = (16, 32, 64)                     # feet + inches: 1/16″ … 1/64″
SIGNS = (",", ".")


class Unit:
    """One unit of a kind: ``key`` (stored in settings files), ``word`` (shown after the number), ``factor`` (SI
    value of 1 of it), ``decimals`` (standard), ``title`` (in Settings > Units), ``aliases`` (read as this unit)."""

    __slots__ = ("key", "word", "factor", "scale", "decimals", "title", "aliases", "glued")

    def __init__(self, key, word, factor, decimals, title, aliases=()):
        self.key, self.word, self.factor, self.decimals, self.title = key, word, float(factor), decimals, title
        self.aliases = tuple(aliases)
        s = 1.0 / self.factor                # SI -> this unit by a multiplication: mm = metres * 1000.0 exactly
        self.scale = float(round(s)) if abs(s - round(s)) <= 1e-9 * s else s
        self.glued = word in ("°", "′", "″")   # "45°", not "45 °"

    def __repr__(self):
        return f"Unit({self.key!r})"


def _kind(*units: Unit) -> dict:
    return {u.key: u for u in units}


KINDS: dict[str, dict[str, Unit]] = {
    # part sizes, offsets, hole and cable Ø, tool sizes
    "size": _kind(
        Unit("mm", "mm", 0.001, 1, "millimetres", ("millimetre", "millimeter", "millimeters", "millimetres")),
        Unit("cm", "cm", 0.01, 2, "centimetres", ("centimetre", "centimetres")),
        Unit("m", "m", 1.0, 3, "metres", ("metre", "metres", "meter", "meters")),
        Unit("um", "µm", 1e-6, 0, "micrometres", ("μm", "micron", "microns")),
        Unit("in", "in", IN, 3, "inches", ("inch", "inches", '"', "''")),
        Unit("ft", "ft", FT, 3, "feet", ("foot", "feet", "'")),
        Unit("ft_in", "ft+in", FT, 0, "feet + inches (2′ 3 1/4″)"),
    ),
    # site, sea and crane distances: water depth, layback, radius, boom, vessel, cable lengths
    "distance": _kind(
        Unit("mm", "mm", 0.001, 0, "millimetres", ("millimetre", "millimetres")),
        Unit("m", "m", 1.0, 2, "metres", ("metre", "metres", "meter", "meters")),
        Unit("km", "km", 1000.0, 3, "kilometres", ("kilometre", "kilometres")),
        Unit("ft", "ft", FT, 1, "feet", ("foot", "feet", "'")),
        Unit("ft_in", "ft+in", FT, 0, "feet + inches (5′ 3 5/16″)"),
        Unit("in", "in", IN, 1, "inches", ("inch", "inches", '"', "''")),     # task 0705 (0663 pick 4): a US drawing
    ),
    "mass": _kind(
        Unit("kg", "kg", 1.0, 0, "kilograms", ("kilogram", "kilograms", "kgs")),
        Unit("t", "t", 1000.0, 2, "tonnes (1 000 kg)", ("tonne", "tonnes")),
        Unit("lb", "lb", LB, 0, "pounds", ("lbs", "pound", "pounds")),
        Unit("sh_tn", "sh tn", 2000 * LB, 2, "short tons (2 000 lb, US)", ("short ton", "short tons")),
    ),
    "force": _kind(
        Unit("kN", "kN", 1000.0, 1, "kilonewtons", ("kilonewton", "kilonewtons")),
        Unit("tf", "t", 1000.0 * G, 2, "tonnes-force (as on load charts)", ("tf", "tonnes", "tonne")),
        Unit("lbf", "lbf", LBF, 0, "pounds-force"),
        Unit("kip", "kip", 1000 * LBF, 2, "kips (1 000 lbf)", ("kips",)),
    ),
    "moment": _kind(
        Unit("kN_m", "kN·m", 1000.0, 1, "kilonewton-metres", ("kNm", "kN m", "kN.m", "kN*m")),
        Unit("t_m", "t·m", 1000.0 * G, 1, "tonne-metres (load moment)", ("tm", "t m", "t.m", "t*m")),
        Unit("lbf_ft", "lbf·ft", LBF * FT, 0, "pound-feet", ("ft lbf", "ft·lbf", "lb ft", "lbf ft", "lb·ft")),
        Unit("kip_ft", "kip·ft", 1000 * LBF * FT, 1, "kip-feet", ("kip ft", "ft kip", "ft·kip")),
    ),
    "pressure": _kind(                       # ground bearing under mats and outriggers
        Unit("kPa", "kPa", 1000.0, 0, "kilopascals (kN/m²)", ("kN/m2", "kN/m²")),
        Unit("t_m2", "t/m²", 1000.0 * G, 1, "tonnes per m²", ("t/m2",)),
        Unit("bar", "bar", 1e5, 2, "bar"),
        Unit("psi", "psi", LBF / IN ** 2, 1, "pounds per in²", ("lbf/in2", "lbf/in²")),
        Unit("ksf", "ksf", 1000 * LBF / FT ** 2, 2, "kips per ft²"),
    ),
    "speed": _kind(                          # wind, hoist, cable and slide speeds
        Unit("m_s", "m/s", 1.0, 2, "metres per second"),
        Unit("m_min", "m/min", 1 / 60, 1, "metres per minute"),
        Unit("mm_s", "mm/s", 0.001, 0, "millimetres per second"),
        Unit("km_h", "km/h", 1 / 3.6, 1, "kilometres per hour", ("kph",)),
        Unit("kn", "kn", 1852 / 3600, 1, "knots", ("kt", "knot", "knots")),
        Unit("ft_s", "ft/s", FT, 2, "feet per second", ("fps",)),
        Unit("ft_min", "ft/min", FT / 60, 0, "feet per minute", ("fpm",)),
        Unit("mph", "mph", 1609.344 / 3600, 1, "miles per hour"),
    ),
    "sea_speed": _kind(                      # current and vessel speed (pick 7: knots in both systems)
        Unit("kn", "kn", 1852 / 3600, 1, "knots", ("kt", "knot", "knots")),
        Unit("m_s", "m/s", 1.0, 2, "metres per second"),
        Unit("km_h", "km/h", 1 / 3.6, 1, "kilometres per hour", ("kph",)),
        Unit("mph", "mph", 1609.344 / 3600, 1, "miles per hour"),
    ),
    "feed": _kind(                           # CNC feed and rapid
        Unit("mm_min", "mm/min", 0.001 / 60, 0, "mm per minute"),
        Unit("m_min", "m/min", 1 / 60, 2, "metres per minute"),
        Unit("in_min", "in/min", IN / 60, 1, "inches per minute", ("ipm",)),
    ),
    "turning": _kind(                        # spindle, drum, motor – the same in both systems
        Unit("rpm", "rpm", 2 * math.pi / 60, 0, "turns per minute", ("1/min", "rev/min", "RPM")),
        Unit("deg_s", "°/s", math.pi / 180, 1, "degrees per second", ("deg/s",)),
    ),
    "angle": _kind(
        Unit("deg", "°", math.pi / 180, 1, "degrees", ("deg", "degree", "degrees")),
        Unit("rad", "rad", 1.0, 3, "radians", ("radian", "radians")),
    ),
    "volume": _kind(                         # coolant, tanks, welds (owner 5 Dec 23:03: own row)
        Unit("l", "l", 0.001, 2, "litres", ("L", "litre", "litres", "liter", "liters")),
        Unit("cm3", "cm³", 1e-6, 1, "cubic centimetres", ("cm3", "ccm", "cc")),
        Unit("mm3", "mm³", 1e-9, 0, "cubic millimetres", ("mm3",)),
        Unit("m3", "m³", 1.0, 3, "cubic metres", ("m3",)),
        Unit("us_gal", "US gal", 3.785411784e-3, 2, "US gallons", ("gal", "gallon", "gallons", "us gallon", "us gallons")),
        Unit("in3", "in³", IN ** 3, 1, "cubic inches", ("in3", "cu in")),
        Unit("ft3", "ft³", FT ** 3, 2, "cubic feet", ("ft3", "cu ft")),
    ),
    "acceleration": _kind(                   # axis acceleration (owner 5 Dec 23:03: own row)
        Unit("mm_s2", "mm/s²", 0.001, 0, "millimetres per second²", ("mm/s2",)),
        Unit("m_s2", "m/s²", 1.0, 2, "metres per second²", ("m/s2",)),
        Unit("in_s2", "in/s²", IN, 1, "inches per second²", ("in/s2",)),
        Unit("ft_s2", "ft/s²", FT, 2, "feet per second²", ("ft/s2",)),
    ),
}
TITLES = {"size": "Sizes", "distance": "Distances", "mass": "Mass", "force": "Force", "moment": "Moment",
          "pressure": "Ground pressure", "speed": "Speed", "sea_speed": "Sea speed", "feed": "Feed (CNC)",
          "turning": "Turning speed", "angle": "Angle", "volume": "Volume", "acceleration": "Acceleration"}
EXAMPLES = {"size": "part sizes, offsets, hole and cable Ø, tool sizes",
            "distance": "water depth, layback, crane radius, boom, vessel, site",
            "mass": "loads, parts, gear", "force": "rope pull, sling force, outrigger load",
            "moment": "load moment", "pressure": "under mats and outriggers",
            "speed": "wind, hoist and cable", "sea_speed": "current, vessel", "feed": "feed and rapid",
            "turning": "spindle, drum, motor", "angle": "joints, boom, sling angles",
            "volume": "coolant, tanks", "acceleration": "axes, slides"}
IMPERIAL_KEYS = frozenset(("in", "ft", "ft_in", "lb", "sh_tn", "lbf", "kip", "lbf_ft", "kip_ft", "psi", "ksf", "in_min",
                           "ft_s", "ft_min", "mph", "us_gal", "in3", "ft3", "in_s2", "ft_s2"))
# which kinds measure the same thing (a stored unit fits each of its kinds; Distances read inches of Sizes)
_DIMENSION = {"size": "L", "distance": "L", "mass": "M", "force": "F", "moment": "FL", "pressure": "P",
              "speed": "V", "sea_speed": "V", "feed": "V", "turning": "W", "angle": "A", "volume": "L3",
              "acceleration": "LA"}

METRIC_UNITS = {"size": "mm", "distance": "m", "mass": "t", "force": "kN", "moment": "t_m", "pressure": "kPa",
                "speed": "m_s", "sea_speed": "kn", "feed": "mm_min", "turning": "rpm", "angle": "deg", "volume": "l",
                "acceleration": "mm_s2"}
IMPERIAL_UNITS = {"size": "in", "distance": "ft_in", "mass": "lb", "force": "kip", "moment": "kip_ft", "pressure": "psi",
                  "speed": "mph", "sea_speed": "kn", "feed": "in_min", "turning": "rpm", "angle": "deg",
                  "volume": "us_gal", "acceleration": "in_s2"}

# the stored unit of a setting that is not SI today (``show(v, kind, stored="mm")``): name -> (dimension, factor)
STORED = {
    "mm": ("L", 0.001), "cm": ("L", 0.01), "m": ("L", 1.0), "km": ("L", 1000.0),
    "kg": ("M", 1.0), "t": ("M", 1000.0),
    "kN": ("F", 1000.0), "N": ("F", 1.0),
    "m/s": ("V", 1.0), "mm/s": ("V", 0.001), "m/min": ("V", 1 / 60), "mm/min": ("V", 0.001 / 60),
    "knots": ("V", 1852 / 3600), "kn": ("V", 1852 / 3600),
    "rpm": ("W", 2 * math.pi / 60), "°/s": ("W", math.pi / 180),
    "deg": ("A", math.pi / 180), "°": ("A", math.pi / 180), "rad": ("A", 1.0),
    "l": ("L3", 0.001), "cm³": ("L3", 1e-6), "m³": ("L3", 1.0),
    "mm/s²": ("LA", 0.001), "m/s²": ("LA", 1.0),
}


# task 0705: the kinds where a small value written as 0 says something wrong ("0.0 mph" for a moving cable); lengths and
# angles keep their decimals (a position 0.00001 mm off is 0)
SMALL_KINDS = frozenset(("mass", "force", "moment", "pressure", "speed", "sea_speed", "feed", "turning", "volume",
                         "acceleration"))


# task 0839c: a vessel's numbers that are written the same way everywhere – no row in Settings > Units, no choice of
# unit (``show_fixed`` / ``read_fixed``; the decimal sign is the user's). SI: watts, seconds, radians a second; ship
# lengths are a number. The first unit of a kind is the one shown.
FIXED: dict[str, dict[str, Unit]] = {
    "power": _kind(
        Unit("kW", "kW", 1000.0, 0, "kilowatts", ("kilowatt", "kilowatts")),
        Unit("MW", "MW", 1e6, 2, "megawatts", ("megawatt", "megawatts")),
        Unit("hp", "hp", 745.6998715822702, 0, "horsepower", ("bhp", "horsepower")),
        Unit("pk", "PS", 735.49875, 0, "metric horsepower", ("pk", "cv")),
    ),
    "period": _kind(
        Unit("s", "s", 1.0, 1, "seconds", ("sec", "second", "seconds")),
        Unit("min", "min", 60.0, 1, "minutes", ("minute", "minutes")),
    ),
    "turn_rate": _kind(
        Unit("deg_min", "°/min", math.pi / 180 / 60, 0, "degrees a minute", ("deg/min", "°/minute")),
        Unit("deg_s", "°/s", math.pi / 180, 1, "degrees a second", ("deg/s",)),
    ),
    "ship_lengths": _kind(
        Unit("L", "ship lengths", 1.0, 1, "ship lengths", ("ship length", "lengths", "length")),
    ),
}
FIXED_TITLES = {"power": "power", "period": "time", "turn_rate": "turning on the spot", "ship_lengths": "ship lengths"}


class ReadError(ValueError):
    """Typed text that cannot be read; the message says why in plain words."""


# task 0705 (review 0668 A 1): "ton" is a tonne to some and a US short ton to others – 9 % apart on a capacity
AMBIGUOUS = {"ton": "'ton' could be a tonne (1 000 kg) or a US short ton (2 000 lb) – type t or sh tn",
             "tons": "'tons' could be tonnes (1 000 kg) or US short tons (2 000 lb) – type t or sh tn",
             "tn": "'tn' could be a tonne (1 000 kg) or a US short ton (2 000 lb) – type t or sh tn"}


# ---------------------------------------------------------------------------
# presets
# ---------------------------------------------------------------------------

class Preset:
    """A named set of units: one unit and (optionally) decimals per kind, a decimal sign (None = follow: the
    organisation, then the PC), a knot symbol and the fraction precision of feet + inches. ``level``: builtin /
    company / department / mine."""

    __slots__ = ("name", "level", "units", "decimals", "decimal", "knot", "fraction")

    def __init__(self, name: str, level: str = "mine", units: dict | None = None, decimals: dict | None = None,
                 decimal: str | None = None, knot: str = "kn", fraction: int = 16):
        self.name, self.level = name, level
        self.units = dict(METRIC_UNITS)
        self.units.update(units or {})
        self.decimals = dict(decimals or {})
        self.decimal, self.knot, self.fraction = decimal, knot, fraction

    def unit(self, kind: str) -> Unit:
        return KINDS[kind][self.units[kind]]

    def copy(self, **changes) -> "Preset":
        p = Preset(self.name, self.level, self.units, self.decimals, self.decimal, self.knot, self.fraction)
        for k, v in changes.items():
            setattr(p, k, v)
        return p

    def to_dict(self) -> dict:
        return {"format": FORMAT, "name": self.name, "level": self.level, "units": dict(self.units),
                "decimals": dict(self.decimals), "decimal": self.decimal, "knot": self.knot,
                "fraction": self.fraction}

    def __eq__(self, other):
        return isinstance(other, Preset) and self.to_dict() == other.to_dict()

    def __repr__(self):
        return f"Preset({self.name!r}, {self.level!r}, {system_of(self)})"


METRIC = Preset("Metric", "builtin", METRIC_UNITS)
IMPERIAL = Preset("Imperial", "builtin", IMPERIAL_UNITS)
BUILTIN = (METRIC, IMPERIAL)


def from_dict(data) -> tuple[Preset, list[str]]:
    """A preset read back from ``Preset.to_dict`` (a settings file, a set-up file, a project) and plain-word notes
    on what could not be taken. Never raises: an unknown kind or unit is left out (that kind keeps Metric's unit),
    a newer format is read as far as this version knows it."""
    notes: list[str] = []
    if not isinstance(data, dict):
        return METRIC.copy(name="Metric", level="mine"), ["Not a unit preset – Metric used"]
    name = data.get("name") if isinstance(data.get("name"), str) and data.get("name").strip() else "Unnamed"
    fmt = data.get("format", FORMAT)
    if isinstance(fmt, (int, float)) and not isinstance(fmt, bool) and fmt > FORMAT:
        notes.append(f"'{name}' was saved by a newer Fresing Render (format {fmt:g}) – read as far as this version "
                     f"knows it")
    level = data.get("level")
    if level not in LEVELS:
        if level is not None:
            notes.append(f"'{name}': unknown level '{level}' – read as your own")
        level = "mine"
    units = {}
    got = data.get("units") if isinstance(data.get("units"), dict) else {}
    for kind, key in got.items():
        if kind not in KINDS:
            notes.append(f"'{name}': '{kind}' is not a kind of measurement this version knows – left out")
        elif not isinstance(key, str) or key not in KINDS[kind]:
            notes.append(f"'{name}': '{key}' is not a unit of {TITLES[kind].lower()} this version knows – "
                         f"{KINDS[kind][METRIC_UNITS[kind]].word} used")
        else:
            units[kind] = key
    for kind in KINDS:
        if kind not in units and kind not in got:
            notes.append(f"'{name}': no unit for {TITLES[kind].lower()} – {KINDS[kind][METRIC_UNITS[kind]].word} used")
    decimals = {}
    got = data.get("decimals") if isinstance(data.get("decimals"), dict) else {}
    for kind, d in got.items():
        if kind in KINDS and isinstance(d, int) and not isinstance(d, bool) and 0 <= d <= 6:
            decimals[kind] = d
        elif kind in KINDS:
            notes.append(f"'{name}': decimals '{d}' for {TITLES[kind].lower()} left out (0 to 6)")
    decimal = data.get("decimal")
    if decimal not in (None, ",", "."):
        notes.append(f"'{name}': decimal sign '{decimal}' left out (a comma or a point)")
        decimal = None
    knot = data.get("knot", "kn")
    if knot not in KNOTS:
        notes.append(f"'{name}': knot symbol '{knot}' left out – kn used")
        knot = "kn"
    fraction = data.get("fraction", 16)
    if fraction not in FRACTIONS or isinstance(fraction, bool):
        notes.append(f"'{name}': fraction 1/{fraction} left out – 1/16 used")
        fraction = 16
    return Preset(name, level, units, decimals, decimal, knot, int(fraction)), notes


def system_of(preset: Preset) -> str:
    """"metric" / "imperial" when every kind is that preset's and no decimals were changed, else "custom" (what the
    Fresing menu will show)."""
    if not preset.decimals:
        if preset.units == METRIC_UNITS:
            return "metric"
        if preset.units == IMPERIAL_UNITS:
            return "imperial"
    return "custom"


# ---------------------------------------------------------------------------
# the choice and the decimal sign
# ---------------------------------------------------------------------------

_PC: dict = {}


def pc_decimal(platform: str | None = None, read=None) -> str | None:
    """The PC's decimal sign: Windows' ``LOCALE_SDECIMAL`` (read once, the same call as the CSV files – task 0522);
    None elsewhere, or when it cannot be read or is neither a comma nor a point. ``platform`` / ``read`` for tests."""
    platform = sys.platform if platform is None else platform
    if not platform.startswith("win"):
        return None
    if read is None:
        if "dec" not in _PC:
            try:
                from .csv_out import _windows_decimal
                _PC["dec"] = _windows_decimal()
            except Exception:  # noqa: BLE001 - a number is still written, with a point
                _PC["dec"] = ""
        got = _PC["dec"]
    else:
        try:
            got = read()
        except Exception:  # noqa: BLE001
            got = ""
    return got if got in SIGNS else None


def resolve_decimal(user: str | None, organisation: str | None, pc: str | None) -> str:
    """The decimal sign to write with: the user's own > the organisation's standard > the PC's > a point."""
    for sign in (user, organisation, pc):
        if sign in SIGNS:
            return sign
    return "."


class Choice:
    """The units a text is written in: the active ``preset`` + the user's own ``decimal`` sign and ``knot`` symbol
    (None = the preset's), the ``organisation``'s standard decimal sign (0536c) and the ``pc``'s. ``sign`` is the
    decimal sign that comes out (``resolve_decimal``; the preset's own sign stands between the user's and the
    organisation's). ``plain``: Python's own number text – a point, "-", no grouping (the old ``_mm()`` texts)."""

    __slots__ = ("preset", "decimal", "knot", "organisation", "pc", "plain", "sign", "knot_word", "_units")

    def __init__(self, preset: Preset | None = None, decimal: str | None = None, knot: str | None = None,
                 organisation: str | None = None, pc: str | None = None, plain: bool = False):
        self.preset = preset or METRIC
        self.decimal, self.knot, self.organisation, self.pc, self.plain = decimal, knot, organisation, pc, plain
        self.sign = "." if plain else resolve_decimal(decimal if decimal in SIGNS else self.preset.decimal,
                                                      organisation, pc)
        self.knot_word = knot if knot in KNOTS else self.preset.knot if self.preset.knot in KNOTS else "kn"
        self._units = {k: KINDS[k][self.preset.units[k]] for k in KINDS}

    def unit(self, kind: str) -> Unit:
        return self._units[kind]

    @property
    def system(self) -> str:
        return system_of(self.preset)

    def as_units(self) -> dict:
        """What a project's "Units for outputs" stores: every kind's unit and decimals, the decimal sign as it comes
        out here and the knot symbol – the preset's name only as a label. A project opened on a PC without that
        preset keeps its outputs."""
        d = self.preset.to_dict()
        d["decimal"], d["knot"] = self.sign, self.knot_word
        return d

    def replace(self, **changes) -> "Choice":
        args = {k: getattr(self, k) for k in ("preset", "decimal", "knot", "organisation", "pc", "plain")}
        args.update(changes)
        return Choice(**args)


PLAIN = Choice(METRIC, plain=True)           # the old private ``_mm()`` texts, byte for byte
METRIC_CHOICE = Choice(METRIC, decimal=".")
IMPERIAL_CHOICE = Choice(IMPERIAL, decimal=".")
_CURRENT: list = []


def current() -> Choice:
    """The user's choice for the screen (0536b reads it from ``fresing_units.json``; until then Metric with the
    PC's decimal sign). ``show`` and ``read`` take it when no ``choice=`` is given."""
    if not _CURRENT:
        _CURRENT.append(Choice(METRIC, pc=pc_decimal()))
    return _CURRENT[0]


def set_current(new: Choice) -> None:
    """0536b: the choice read from the settings file, or a new one after a switch."""
    _CURRENT[:] = [new]


class using:
    """``with units.using(choice):`` – every ``show`` (and ``units_text`` helper) without its own ``choice=`` writes in
    ``choice`` until the block ends (task 0536k: a plan sheet written in the project's Units for outputs while the
    screen keeps the user's own). The user's choice is put back however the block ends."""

    def __init__(self, choice: Choice):
        self.choice = choice
        self.was: list = []

    def __enter__(self) -> Choice:
        self.was = [current()]
        _CURRENT[:] = [self.choice]
        return self.choice

    def __exit__(self, *_exc) -> bool:
        _CURRENT[:] = self.was
        return False


def same(a: Choice, b: Choice) -> bool:
    """The two choices write every value alike (units, decimals, decimal sign, knot, fraction): names aside."""
    if a is b:
        return True
    da, db = a.as_units(), b.as_units()
    for d in (da, db):
        d.pop("name", None)
        d.pop("level", None)
    return da == db and a.plain == b.plain


def output_choice(project_units, user_choice: Choice | None = None) -> Choice:
    """The units of a project's outputs (plan sheet, drawings, 3D page, video labels): the project's stored "Units
    for outputs" (``Choice.as_units``) win – their own decimal sign, else the organisation's, else the PC's;
    none stored ("As my units") = the user's choice."""
    user = user_choice or current()
    if not isinstance(project_units, dict) or not project_units:
        return user
    preset, _notes = from_dict(project_units)
    return Choice(preset, organisation=user.organisation, pc=user.pc)


# ---------------------------------------------------------------------------
# show
# ---------------------------------------------------------------------------

def _stored_factor(kind: str, stored: str) -> float:
    try:
        dim, factor = STORED[stored]
    except KeyError:
        raise ValueError(f"unknown stored unit {stored!r}") from None
    if dim != _DIMENSION[kind]:
        raise ValueError(f"a value stored in {stored} is not a {TITLES[kind].lower()} value")
    return factor


def _group(head: str, sep: str) -> str:
    n = len(head)
    if n <= 4:
        return head
    first = n % 3 or 3
    return head[:first] + "".join(sep + head[i:i + 3] for i in range(first, n, 3))


def _number(v: float, d: int, ch: Choice, trim: bool) -> str:
    txt = f"{v:.{d}f}"
    if trim and "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    if ch.plain:
        return txt
    neg = txt[0] == "-"
    if neg:
        txt = txt[1:]
    head, dot, tail = txt.partition(".")
    if head.isdigit():
        head = _group(head, NBSP)
    elif not math.isfinite(v):
        return "–"
    if neg and (head.strip("0" + NBSP) or tail.strip("0")):     # never "−0.0"
        head = MINUS + head
    return head + (ch.sign + tail if dot else "")


def _ft_in(metres: float, step: int, ch: Choice) -> str:
    if not math.isfinite(metres):
        return "–" if not ch.plain else f"{metres}"
    n = round(abs(metres) / IN * step)
    ft, rest = divmod(n, 12 * step)
    whole, frac = divmod(rest, step)
    f = ""
    if frac:
        g = math.gcd(frac, step)
        f = f"{frac // g}/{step // g}"
    inch = (f"{whole} {f}" if whole and f else f or f"{whole}")    # "9/16″", not "0 9/16″"
    s = (f"{_group(str(ft), NBSP if not ch.plain else '')}′ " if ft else "") + f"{inch}″"
    return ((MINUS if not ch.plain else "-") + s) if (metres < 0 and n) else s


def _sig_decimals(v: float, sig: int) -> int:
    if v == 0 or not math.isfinite(v):
        return 0
    return max(0, sig - 1 - math.floor(math.log10(abs(v))))


def show(value: float, kind: str, *, stored: str | None = None, unit: str | None = None,
         choice: Choice | None = None, decimals: int | None = None, word: bool = True, trim: bool = False,
         sig: int | None = None, mdec: int | None = None) -> str:
    """``value`` as text in the choice's unit for ``kind`` (or ``unit``, a key of that kind): "12 500.0 mm",
    "406.8 ft", "2′ 3 1/4″", "10.0 kt". ``stored``: the unit the value is stored in when it is not SI (``STORED``).
    ``decimals``: instead of the preset's / the unit's; ``sig``: that many significant digits instead (trailing
    zeros dropped); ``trim``: drop trailing zeros; ``word``: the unit after the number. ``mdec`` (task 0536g): the decimals a
    text had in a metric unit (mm, m, °, rpm …) – used there; an imperial unit takes the preset's own (0.4 in is not
    10 mm). Not a number: "–"."""
    if value is None:
        return "–"
    ch = choice if choice is not None else (_CURRENT[0] if _CURRENT else current())
    u = KINDS[kind][unit] if unit else ch._units[kind]
    if stored is None:
        v = value * u.scale
        si = value
    else:
        si = value * _stored_factor(kind, stored)   # task 0705 (0668 A 2): a wrong kind raises in every choice
        v = value if ((stored == u.word or stored == u.key) and u.key != "ft_in") else si * u.scale
    if u.key == "ft_in":
        return _ft_in(si, ch.preset.fraction, ch)
    if sig is not None:
        d, trim = _sig_decimals(v, sig), True
    elif decimals is not None:
        d = decimals
    elif mdec is not None and u.key not in IMPERIAL_KEYS:
        d = mdec
    else:
        d = ch.preset.decimals.get(kind, u.decimals)
        if kind in SMALL_KINDS and math.isfinite(v) and 10.0 ** -(d + 3) <= abs(v) < 0.5 * 10.0 ** -d:
            d = _sig_decimals(v, 2)          # task 0705 (0668 A 3, 10): 3 kg is "0.0030 t", 1 m/min "0.037 mph", never 0
    txt = _number(v, d, ch, trim)
    if not word or txt == "–":
        return txt
    w = ch.knot_word if u.key == "kn" else u.word
    return txt + w if u.glued else f"{txt} {w}"


def machine(value: float, digits: int, *, trim: bool = False) -> str:
    """A number for a file a program reads (G-code, DXF, JSON, STEP, glTF, the 3D page's data): always a point,
    never grouping, "-" for minus, no "-0". Not a number raises ValueError (a file never gets "nan")."""
    v = float(value)
    if not math.isfinite(v):
        raise ValueError(f"{value!r} is not a number a file can hold")
    txt = f"{v:.{digits}f}"
    if trim and "." in txt:
        txt = txt.rstrip("0").rstrip(".")
    if txt[0] == "-" and not txt.strip("-0."):
        txt = txt[1:]
    return txt


# ---------------------------------------------------------------------------
# read
# ---------------------------------------------------------------------------

_SPACES = str.maketrans({NBSP: " ", " ": " ", " ": " ", " ": " ", "\t": " ",
                         MINUS: "-", "–": "-", "′": "'", "″": '"', "’": "'", "”": '"'})
_MIXED = re.compile(r"(\d+) +(\d+) */ *(\d+)")
_FRACTION = re.compile(r"(\d+) */ *(\d+)")
_PLAIN_NUM = re.compile(r"(\d{1,3}(?: \d{3})+(?![\d/])|\d+)?([.,]\d+)?")
_ALIASES: dict = {}


def _aliases(kind: str) -> list:
    """(lower-case word, unit) of a kind, longest first."""
    got = _ALIASES.get(kind)
    if got is None:
        seen = {}
        for u in KINDS[kind].values():
            if u.key == "ft_in":
                continue
            for w in (u.key, u.word, *u.aliases):
                seen.setdefault(w.lower().replace("²", "2").replace("³", "3"), u)
        got = _ALIASES[kind] = sorted(seen.items(), key=lambda x: -len(x[0]))
    return got


def _word_at(t: str, low: str, pos: int, kind: str):
    """(unit or None, the word, end) of the unit word at ``pos`` (``low``: ``t`` lower-case, ² and ³ as 2 and 3)."""
    kinds = [kind] + (["size"] if kind == "distance" else [])
    for k in kinds + [k for k in KINDS if k not in kinds]:
        for w, u in _aliases(k):
            end = pos + len(w)
            if low.startswith(w, pos) and (end == len(t) or not (low[end].isalpha() or low[end] == "/")):
                return (u if k in kinds else None), t[pos:end], end
    m = re.compile(r"[^0-9+\-]+").match(t, pos)
    return None, m.group(0).strip(), m.end()


def _known(kind: str) -> str:
    return ", ".join(u.word for u in KINDS[kind].values() if u.key != "ft_in")


def read(text: str, kind: str, *, stored: str | None = None, choice: Choice | None = None) -> float:
    """Typed text -> the stored value (SI, or ``stored``). A bare number is in the shown unit (feet + inches shown:
    inches for sizes, feet for distances); units may be mixed and added ("2 ft 3 1/4 in", "1 m 20 cm", "2′ 3″",
    "3 1/2 in"); a comma and a point both read as the decimal mark, thousands grouped by spaces only ("1 500").
    A number like "1,500" whose one separator is not the user's decimal sign is refused – it could be either.
    Raises ReadError with a plain reason."""
    ch = choice if choice is not None else current()
    t = " ".join(str(text).translate(_SPACES).split())
    if not t:
        raise ReadError("Type a number")
    low = t.lower().replace("²", "2").replace("³", "3")
    shown = ch._units[kind]
    if shown.key == "ft_in":
        shown = KINDS["size"]["in"] if kind == "size" else KINDS[kind]["ft"]
    total, pos, n, sign, last = 0.0, 0, len(t), 1.0, None
    if t[0] in "+-":
        sign, pos = (-1.0 if t[0] == "-" else 1.0), 1
    while pos < n:
        while pos < n and t[pos] == " ":
            pos += 1
        if pos >= n:
            break
        start = pos
        m = _MIXED.match(t, pos)
        if m:
            v, pos = int(m.group(1)) + int(m.group(2)) / _divisor(m.group(3), text), m.end()
        else:
            m = _FRACTION.match(t, pos)
            if m:
                v, pos = int(m.group(1)) / _divisor(m.group(2), text), m.end()
            else:
                m = _PLAIN_NUM.match(t, pos)
                if not m or not m.group(0):
                    raise ReadError(f"'{text.strip()}' is not a number (type e.g. 12.5, 12.5 mm or 2 ft 3 in)")
                pos = m.end()
                if pos < n and t[pos] in ".," and pos + 1 < n and t[pos + 1].isdigit():
                    raise ReadError(_not_one_number(text))
                v = _plain(m, ch, text)
        num = t[start:pos]
        while pos < n and t[pos] == " ":
            pos += 1
        u = None
        if pos < n and t[pos] not in "0123456789+-.,":
            u, w, pos = _word_at(t, low, pos, kind)
            if u is None and w.lower() in AMBIGUOUS:
                raise ReadError(AMBIGUOUS[w.lower()])
            if u is None:
                raise ReadError(f"'{w}' is not a unit of {TITLES[kind].lower()} (use {_known(kind)})")
        elif last is None:
            u = shown
        elif last.key == "ft" and kind in ("size", "distance"):          # "2 ft 3" = 2 ft 3 in
            u = KINDS["size"]["in"]
        else:
            raise ReadError(f"'{num}': say its unit ({_known(kind)})")
        total += v * u.factor
        last = u
        while pos < n and t[pos] == " ":
            pos += 1
        if pos < n and t[pos] in "+-":
            if t[pos] == "-":
                raise ReadError(f"'{text.strip()}': type one amount (a minus only at the start)")
            pos += 1
    if last is None:
        raise ReadError(f"'{text.strip()}' is not a number")
    total *= sign
    return total / _stored_factor(kind, stored) if stored else total


def show_fixed(value: float, kind: str, *, stored: str | None = None, choice: Choice | None = None,
               decimals: int | None = None, trim: bool = False) -> str:
    """``value`` of a ``FIXED`` kind as text: "2300 kW", "6.7 s", "720 °/min", "2.5 ship lengths". ``stored``: the
    key of the unit it is stored in when that is not SI ("kW", "deg_min"). Not a number: "–"."""
    if value is None:
        return "–"
    ch = choice if choice is not None else current()
    u = next(iter(FIXED[kind].values()))
    v = value if stored == u.key else value * (FIXED[kind][stored].factor if stored else 1.0) * u.scale
    txt = _number(v, u.decimals if decimals is None else decimals, ch, trim)
    word = "ship length" if u.key == "L" and txt == "1" else u.word
    return txt if txt == "–" else f"{txt} {word}"


def read_fixed(text: str, kind: str, *, stored: str | None = None, choice: Choice | None = None) -> float:
    """Typed text of a ``FIXED`` kind -> SI (or ``stored``): one number, with or without its unit ("3000 hp"). Raises
    ReadError with a plain reason."""
    ch = choice if choice is not None else current()
    t = " ".join(str(text).translate(_SPACES).split())
    if not t:
        raise ReadError("Type a number")
    sign, pos = (-1.0 if t[0] == "-" else 1.0), 1 if t[0] in "+-" else 0
    m = _PLAIN_NUM.match(t, pos)
    if not m or not m.group(0):
        raise ReadError(f"'{str(text).strip()}' is not a number")
    word = t[m.end():].strip()
    if word[:1] in tuple(".,0123456789+-") and word:
        raise ReadError(_not_one_number(str(text)))
    units = FIXED[kind]
    u = next(iter(units.values()))
    if word:
        low = word.lower()
        u = next((x for x in units.values() if low in {w.lower() for w in (x.key, x.word, *x.aliases)}), None)
        if u is None:
            raise ReadError(f"'{word}' is not a unit of {FIXED_TITLES[kind]} "
                            f"(use {', '.join(x.word for x in units.values())})")
    v = sign * _plain(m, ch, str(text))
    return v if stored == u.key else v * u.factor / (units[stored].factor if stored else 1.0)


def _divisor(digits: str, text: str) -> int:
    d = int(digits)
    if not d:
        raise ReadError(f"'{text.strip()}': a fraction cannot be over 0")
    return d


def _not_one_number(text: str) -> str:
    return (f"'{text.strip()}' is not one number – a comma or a point is the decimal sign (2,5 or 2.5); group "
            f"thousands with a space (1 234.5)")


def _plain(m, ch: Choice, text: str) -> float:
    whole, frac = m.group(1) or "", m.group(2) or ""
    if frac and len(frac) == 4 and whole and whole.replace(" ", "").lstrip("0") and frac[0] != ch.sign:
        a = whole.replace(" ", "") + frac[1:]
        b = whole.replace(" ", "") + ch.sign + frac[1:].rstrip("0")
        raise ReadError(f"{whole}{frac} – did you mean {a} or {b.rstrip(ch.sign)}? Type {a} or {b.rstrip(ch.sign)}")
    return float(whole.replace(" ", "") + ("." + frac[1:] if frac else "") or "0")


# ---------------------------------------------------------------------------
# number fields (task 0536d): a setting shown in the user's units
# ---------------------------------------------------------------------------

def field_unit(kind: str, stored: str | None = None, choice: Choice | None = None) -> tuple[float, str, bool]:
    """(factor, word, imperial) of a number field that shows a stored value: the number shown = stored value x
    factor, ``word`` for its label, ``imperial`` = an imperial unit. The user's unit of ``kind`` – except while that
    is the Metric standard of the kind: then a field that stores a metric unit keeps it (a slide speed stays in mm/s,
    a cable speed in m/min, as ``units_text.like`` keeps an old text's decimals). Feet + inches: decimal feet for a
    distance, inches for a size (a number field holds one number). ``stored`` None = SI."""
    ch = choice if choice is not None else current()
    u = ch.unit(kind)
    if u.key == "ft_in":
        u = KINDS["size"]["in"] if kind == "size" else KINDS[kind]["ft"]
    si = _stored_factor(kind, stored) if stored else 1.0
    f, word, imp = si * u.scale, u.word, u.key in IMPERIAL_KEYS
    if stored and u.key == METRIC_UNITS[kind] and stored not in ("knots", "kn"):
        f, word = 1.0, stored
    elif abs(f - 1.0) < 1e-12:
        f = 1.0
    if u.key == "kn":
        word = ch.knot_word
    return f, word, imp
