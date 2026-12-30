"""Rigging gear (task 0232, Lifting lane L5): sling sets, shackles, spreader beams and frames – plain Python.

The built-in samples are invented, in size classes, with values in the range of public catalogues; they are made
here as files of the lifting library format (``core/lifting_library.py``, ``"sample": true``) and never written to
disk. The user's own gear is a file like a crane's, in the library folder "Lifting equipment": ``kind`` "sling",
"shackle", "spreader_beam" or "lifting_frame", ``wll`` (per leg for a sling set; per way of use allowed), ``mass``
(t, the item's own mass without its legs' length) and a table ``rigging``:

* sling set: ``material`` ("chain" grade 8 | "wire" | "round"), ``legs`` (1, 2, 3 or 4), ``length`` (m, each leg),
  ``mass_per_m`` (kg/m of one leg), ``diameter`` (mm, the chain's or rope's), ``modes`` (straight 1.0, choke 0.8,
  basket 2.0 – the factors on the leg WLL), ``colour`` (a round sling's colour by EN 1492-2), ``master_link`` (kg).
* shackle: ``pin`` (mm, its diameter), ``inside_width``, ``inside_length``, ``bow`` (mm, the bow's own bar diameter);
  the mass in ``mass`` (t).
* spreader beam / lifting frame: ``top`` and ``bottom``: its padeyes [x, y, z] (m) in its own frame (z up, the
  middle of the beam at 0), ``height`` (m, the beam's depth), ``cog`` [x, y, z] (m).

``gear_of(item)`` reads any of them into a :class:`Gear` (SI: kg, m). Units: the file's mass unit for ``wll`` and
``mass``; the lengths above are fixed (m, mm as named).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import lifting
from . import lifting_library as LL

KINDS = ("sling", "shackle", "spreader_beam", "lifting_frame")
MATERIALS = {"chain": "Chain sling, grade 8", "wire": "Wire rope sling", "round": "Round sling"}
# EN 1492-2: the colour of a round sling says its WLL straight (t)
ROUND_COLOURS = ((1.0, "violet"), (2.0, "green"), (3.0, "yellow"), (4.0, "grey"), (5.0, "red"), (6.0, "brown"),
                 (8.0, "blue"), (10.0, "orange"))
MODES_CHAIN = {"straight": 1.0, "choke": 0.8}
MODES_WIRE = {"straight": 1.0, "choke": 0.8, "basket": 2.0}
MODES_ROUND = {"straight": 1.0, "choke": 0.8, "basket": 2.0}
# grade 8 chain: diameter (mm) -> WLL of one leg (t) and mass (kg/m), the usual EN 818-4 table's size steps
CHAIN = ((7, 1.5, 1.1), (8, 2.0, 1.4), (10, 3.15, 2.2), (13, 5.3, 3.8), (16, 8.0, 5.7), (20, 12.5, 9.0),
         (22, 15.0, 10.9), (26, 21.2, 15.2), (32, 31.5, 22.9))
# wire rope legs (invented steps): diameter (mm), WLL (t), kg/m
WIRE = ((12, 1.5, 0.6), (16, 2.7, 1.0), (20, 4.2, 1.6), (26, 7.1, 2.7), (32, 10.8, 4.1), (40, 16.8, 6.4),
        (52, 28.4, 10.8))
# shackles (bow, safety pin): WLL (t) – dimensions scaled from the WLL (invented, the shape of public tables)
SHACKLES = (2.0, 3.25, 4.75, 6.5, 8.5, 9.5, 12.0, 13.5, 17.0, 25.0, 35.0, 55.0, 85.0, 120.0, 150.0)
DEFAULT_LENGTH = 3.0          # m: a sling set's legs when nothing else is said


def _sample(kind: str, cls: str, name: str, wll, mass_t: float, rigging: dict) -> dict:
    d = LL.new_item(kind, cls, name, "t", "m", wll=wll, mass=round(mass_t, 5), rigging=rigging,
                    source="invented sample – Fresing Render (task 0232)")
    d.pop("charts", None)
    d["sample"] = True
    return d


def _round_colour(wll: float) -> str:
    """The EN 1492 colour name of a WLL (t): the step at or below it, 10 t and above orange (task 0657a, F1: it was
    "" between two steps – a light grey sling in the 3D view while its picture was green). ``sling_standard.en_colour``."""
    from . import sling_standard as SS
    return SS.en_colour(wll)


def builtin_data() -> list[dict]:
    """Every built-in sample as a library file's data."""
    out = []
    for legs in (1, 2, 4):
        word = {1: "1-leg", 2: "2-leg", 4: "4-leg"}[legs]
        for d, wll, kgm in CHAIN:
            if d < 10:
                continue
            out.append(_sample("sling", f"CH8-{legs}L-{d}", f"Chain grade 8, {word}, {wll:g} t per leg ({d} mm)",
                               wll, 0.0, {"material": "chain", "legs": legs, "length": DEFAULT_LENGTH,
                                          "mass_per_m": kgm, "diameter": d, "modes": MODES_CHAIN,
                                          "master_link": round(0.9 * wll * (1 + legs / 4), 2)}))
        for d, wll, kgm in WIRE:
            out.append(_sample("sling", f"WR-{legs}L-{d}", f"Wire rope sling, {word}, {wll:g} t per leg ({d} mm)",
                               wll, 0.0, {"material": "wire", "legs": legs, "length": DEFAULT_LENGTH,
                                          "mass_per_m": kgm, "diameter": d, "modes": MODES_WIRE,
                                          "master_link": round(0.6 * wll * (1 + legs / 4), 2)}))
        for wll, colour in ROUND_COLOURS:
            out.append(_sample("sling", f"RS-{legs}L-{wll:g}", f"Round sling, {word}, {wll:g} t ({colour})",
                               wll, 0.0, {"material": "round", "legs": legs, "length": DEFAULT_LENGTH,
                                          "mass_per_m": round(0.12 + 0.14 * wll, 3),
                                          "diameter": round(28 + 6 * wll, 1), "modes": MODES_ROUND,
                                          "colour": colour, "master_link": round(0.5 * wll * (legs > 1), 2)}))
    for wll in SHACKLES:
        pin = 9.8 * math.sqrt(wll)
        out.append(_sample("shackle", f"SH-{wll:g}", f"Bow shackle {wll:g} t", wll, 0.00012 * wll ** 1.55,
                           {"pin": round(pin, 1), "inside_width": round(1.6 * pin, 1),
                            "inside_length": round(3.9 * pin, 1), "bow": round(0.85 * pin, 1)}))
    for cls, span, wll, mass in (("SB-10", 4.0, 10.0, 0.35), ("SB-25", 6.0, 25.0, 1.1), ("SB-50", 8.0, 50.0, 2.6)):
        h = 0.06 * span + 0.12
        out.append(_sample("spreader_beam", cls, f"Spreader beam {cls}: {span:g} m, {wll:g} t", wll, mass,
                           {"top": [[-0.15 * span, 0.0, h / 2 + 0.08], [0.15 * span, 0.0, h / 2 + 0.08]],
                            "bottom": [[-span / 2, 0.0, -h / 2 - 0.08], [span / 2, 0.0, -h / 2 - 0.08]],
                            "height": round(h, 3), "cog": [0.0, 0.0, 0.0], "span": span}))
    # a 4-point frame for a 20 ft container (the bottom padeyes over its top corner castings, 5.853 x 2.259 m)
    out.append(_sample("lifting_frame", "LF-20", "Lifting frame LF-20 (20 ft container): 5.85 x 2.26 m, 30 t", 30.0,
                       1.4, {"top": [[-1.2, 0.0, 0.25], [1.2, 0.0, 0.25]],
                             "bottom": [[2.9265, 1.1295, -0.17], [-2.9265, 1.1295, -0.17],
                                        [-2.9265, -1.1295, -0.17], [2.9265, -1.1295, -0.17]],
                             "height": 0.3, "cog": [0.0, 0.0, 0.0], "span": 5.853}))
    return out


_BUILTIN: list = []


def builtins() -> list:
    """The built-in samples as library items (``path`` = "builtin:<class>")."""
    if not _BUILTIN:
        for d in builtin_data():
            it = LL.from_data(d, builtin=True)
            it.path = "builtin:" + d["class"]
            _BUILTIN.append(it)
    return list(_BUILTIN)


def is_rigging(item) -> bool:
    """Rigging gear for 3 Lifting > Rigging: a sling set, shackle, spreader beam or lifting frame – and (task 0607) a
    lifting tool made with Make lifting gear that says what tool it is (a yoke, a special tool: ``is_own_tool``)."""
    return item.kind in KINDS or is_own_tool(getattr(item, "data", None))


SPREADER_KINDS = ("spreader_beam", "lifting_frame", "lifting_tool")   # task 0607: what the Spreader row offers


def list_gear(user_items=()) -> list:
    """The user's own gear (from the library listing) first, then the built-ins."""
    return [it for it in user_items if is_rigging(it)] + builtins()


def find(path: str, user_items=()):
    """The item of a path ("builtin:<class>" or a file / folder of the user's library), or None."""
    for it in list_gear(user_items):
        if path and path in (it.path, it.folder):
            return it
    return None


@dataclass
class Gear:
    """One piece of rigging gear, SI."""
    name: str
    kind: str
    cls: str = ""
    wll: float | None = None          # kg (a sling: per leg)
    mass: float = 0.0                 # kg, own (fittings; a sling's legs come from their length)
    material: str = ""
    legs: int = 1
    length: float = DEFAULT_LENGTH    # m, each leg
    mass_per_m: float = 0.0           # kg/m of one leg
    diameter: float = 0.0             # m
    modes: dict = field(default_factory=dict)
    colour: str = ""
    master_link: float = 0.0          # kg
    pin: float = 0.0                  # m (shackle)
    inside_width: float = 0.0
    inside_length: float = 0.0
    bow: float = 0.0
    top: list = field(default_factory=list)       # m, spreader frame
    bottom: list = field(default_factory=list)
    height: float = 0.0
    cog: tuple = (0.0, 0.0, 0.0)
    sample: bool = False
    problems: list = field(default_factory=list)
    # task 0605 – own gear (format 1.1; all empty for a 1.0 item): see ``_read_own``
    tool: str = ""                                # a lifting tool's kind: "yoke" | "special"
    top_spare: list = field(default_factory=list)     # m: top holes not in use
    top_wll: list = field(default_factory=list)       # kg per top point, None = the item's own
    bottom_wll: list = field(default_factory=list)    # kg per bottom point, None = the item's own
    top_bore: list = field(default_factory=list)      # m per top point: the hole's Ø, None = not known
    bottom_bore: list = field(default_factory=list)
    top_plate: list = field(default_factory=list)     # m per top point: the plate at the hole, None = not known
    bottom_plate: list = field(default_factory=list)
    positions: list = field(default_factory=list)     # [OwnPosition]: which bottom points are used together
    position: int = 0                             # the one in use (``bottom`` is its points)
    top_sling_angle_max: float | None = None      # degrees to the plumb, the item's; a position may have its own

    def sling_mass(self, lengths=None) -> float:
        """A sling set's mass (kg): its legs' lengths x mass per metre + the master link."""
        ls = list(lengths) if lengths is not None else [self.length] * self.legs
        return sum(ls) * self.mass_per_m + self.master_link


def _vecs(v) -> list:
    if not isinstance(v, list) or not all(isinstance(p, list) and len(p) == 3 and all(LL._num(x) for x in p)
                                          for p in v):
        raise LL.LibraryError("padeyes must be a list of [x, y, z] in metres")
    return [tuple(float(x) for x in p) for p in v]


def gear_of(item) -> Gear:
    """Read an item (library ``Item``) into a Gear; its problems (plain words) in ``Gear.problems``."""
    d = item.data if hasattr(item, "data") else item
    g = Gear(name=str(d.get("name", "")), kind=str(d.get("kind", "")), cls=str(d.get("class", "")))
    if getattr(item, "problems", None):
        g.problems = list(item.problems)
        return g
    if g.kind not in KINDS and not is_own_tool(d):          # task 0605: a lifting tool made from an own model
        g.problems.append(f"'{g.name}' is not rigging gear (kind '{g.kind}').")
        return g
    try:
        fm = lifting.MASS_UNITS[LL.units_of(d)[0]]
    except LL.LibraryError as exc:
        g.problems.append(str(exc))
        return g
    g.sample = LL.is_sample(d)
    try:
        g.wll = LL.wll_of(item)
    except LL.LibraryError as e:
        g.problems.append(str(e))
    m = d.get("mass", 0.0)
    g.mass = float(m if not isinstance(m, dict) else sum(m.values())) * fm
    r = d.get("rigging") or {}
    if not isinstance(r, dict):
        g.problems.append("'rigging' must be a table.")
        return g
    try:
        if g.kind == "sling":
            g.material = str(r.get("material", "chain"))
            if g.material not in MATERIALS:
                g.problems.append(f"Unknown sling material '{g.material}': chain, wire or round.")
            g.legs = int(r.get("legs", 1))
            if g.legs not in (1, 2, 3, 4):
                g.problems.append("A sling set has 1, 2, 3 or 4 legs.")
            g.length = float(r.get("length", DEFAULT_LENGTH))
            if not g.length > 0:
                g.problems.append("The legs' length must be above 0.")
            g.mass_per_m = float(r.get("mass_per_m", 0.0))
            g.diameter = float(r.get("diameter", 16.0)) / 1000.0
            g.modes = dict(r.get("modes") or {"straight": 1.0})
            g.colour = str(r.get("colour", ""))
            g.master_link = float(r.get("master_link", 0.0))
        elif g.kind == "shackle":
            g.pin = float(r.get("pin", 20.0)) / 1000.0
            g.inside_width = float(r.get("inside_width", 1.6 * g.pin * 1000)) / 1000.0
            g.inside_length = float(r.get("inside_length", 3.9 * g.pin * 1000)) / 1000.0
            g.bow = float(r.get("bow", 0.85 * g.pin * 1000)) / 1000.0
        else:
            g.top = _vecs(r.get("top"))
            g.bottom = _vecs(r.get("bottom"))
            if not g.top or not g.bottom:
                g.problems.append("A spreader needs its top and bottom padeyes.")
            g.height = float(r.get("height", 0.3))
            g.cog = tuple(float(x) for x in r.get("cog", (0.0, 0.0, 0.0)))
            _read_own(g, d, r)                              # task 0605: positions, spare holes, the sling angle limit
    except (TypeError, ValueError, LL.LibraryError) as e:
        g.problems.append(f"'{g.name}': {e}")
    return g


def label(g: Gear) -> str:
    """A short name for a button: 'Chain 4-leg 8 t', 'Shackle 4.75 t', 'LF-20'."""
    t = f"{g.wll / 1000.0:g} t" if g.wll else ""
    if g.kind == "sling":
        word = {"chain": "Chain", "wire": "Wire rope", "round": "Round sling"}.get(g.material, "Sling")
        return f"{word} {g.legs}-leg {t}".strip()
    if g.kind == "shackle":
        return f"Shackle {t}".strip()
    return g.cls or g.name


def shackle_for(force_kg: float, user_items=()) -> object | None:
    """The smallest built-in shackle whose WLL covers a leg force (kg as a mass), or None."""
    best = None
    for it in builtins():
        if it.kind != "shackle":
            continue
        w = LL.wll_of(it)
        if w >= force_kg and (best is None or w < LL.wll_of(best)):
            best = it
    return best


def sling_for(force_kg: float, legs: int, material: str = "chain"):
    """The smallest built-in sling set of a material and leg count whose leg WLL covers a leg force, or None."""
    best = None
    for it in builtins():
        if it.kind != "sling":
            continue
        r = it.data["rigging"]
        if r["legs"] != legs or r["material"] != material:
            continue
        w = LL.wll_of(it)
        if w >= force_kg and (best is None or w < LL.wll_of(best)):
            best = it
    return best


# ---------------------------------------------------------------------------------------------------------------------
# Task 0479 (Lifting G1, study 0458 pick 1): the first set of gear for the Lifting gear window – library format 1.1.
# Kept apart from ``builtins()`` (which today's Rigging panel lists) so nothing visible changes until G2 wires it:
# ``catalogue()`` = today's built-ins + these. Every number is an invented SAMPLE in public catalogue ranges (no make's
# catalogue copied); the eye bolts' vertical WLLs follow the familiar DIN 580 steps.

KINDS_1_1 = ("rigging_set", "chain_hoist", "lever_hoist", "beam_clamp", "eye_bolt", "swivel_point", "hook",
             "master_link", "quad_set", "heave_unit")
CATALOGUE_KINDS = KINDS + KINDS_1_1
# grade 10 chain: ≈ 1.25 × grade 8 at the same size (makers: "EN 818-4 WLL + 25 %"); same kg/m (2 % heavier links)
# task 0479: every EN 818-4 grade 8 size 7–32 mm for a leg in a set (CHAIN keeps task 0232's built-in sling sets)
CHAIN_LEGS = tuple(sorted(CHAIN + ((18, 10.0, 7.1),)))
CHAIN10 = tuple((d, round(w * 1.25, 2), round(kgm * 1.02, 2)) for d, w, kgm in CHAIN_LEGS)
# the first set's shackles, bow and D, safety or screw pin, 0.5–55 t
SHACKLES_1_1 = (0.5, 0.75, 1.0, 1.5, 2.0, 3.25, 4.75, 6.5, 8.5, 9.5, 12.0, 13.5, 17.0, 25.0, 35.0, 55.0)
# eye bolts (DIN 580-like) and swivel lift points: thread M -> WLL straight up (t)
EYE_BOLTS = ((8, 0.14), (10, 0.23), (12, 0.34), (16, 0.7), (20, 1.2), (24, 1.8), (30, 3.2), (36, 4.6), (42, 6.3),
             (48, 8.6))
SWIVEL_POINTS = ((8, 0.3), (10, 0.4), (12, 0.75), (16, 1.5), (20, 2.0), (24, 3.0), (30, 4.5), (36, 7.0), (42, 8.0),
                 (48, 10.0))
# chain sizes the fittings are made for (master links, quad sets, end hooks)
FITTING_SIZES = (7, 8, 10, 13, 16, 20, 22)
# beam clamps: (class, WLL t, flange from, flange to (mm), mass kg)
BEAM_CLAMPS = (("BC-1", 1.0, 75, 230, 3.0), ("BC-2", 2.0, 75, 230, 4.5), ("BC-3", 3.0, 80, 320, 7.5),
               ("BC-5", 5.0, 90, 320, 11.0), ("BC-10", 10.0, 90, 320, 22.0))


def shackle_numbers(wll: float, style: str = "bow") -> dict:
    """A shackle's sizes (mm) from its WLL (t): the 0232 rule (pin 9.8 √WLL, jaw 1.6 pin, inside length 3.9 pin, bar
    0.85 pin); a D shackle is 15 % shorter inside."""
    pin = 9.8 * math.sqrt(wll)
    return {"style": style, "pin": round(pin, 1), "inside_width": round(1.6 * pin, 1),
            "inside_length": round((3.9 if style == "bow" else 3.3) * pin, 1), "bow": round(0.85 * pin, 1)}


def _sample11(kind: str, cls: str, name: str, wll, mass_t: float, rigging: dict) -> dict:
    d = _sample(kind, cls, name, wll, mass_t, rigging)
    d["source"] = "invented sample – Fresing Render (task 0479)"
    d["format_version"] = "1.1"
    return d


def catalogue_data() -> list[dict]:
    """The first set of task 0479 as library files' data (format 1.1)."""
    from . import lifting_hoist as LH
    out = []
    for wll in SHACKLES_1_1:
        for style, word in (("bow", "Bow"), ("d", "D")):
            for pin, pword in (("safety", "safety pin"), ("screw", "screw pin")):
                cls = f"SH{style[0].upper()}{'S' if pin == 'safety' else 'W'}-{wll:g}"
                r = shackle_numbers(wll, style)
                r["pin_kind"] = pin
                out.append(_sample11("shackle", cls, f"{word} shackle {wll:g} t, {pword}", wll,
                                     0.00012 * wll ** 1.55 * (1.0 if style == "bow" else 0.92), r))
    for grade, table in ((8, CHAIN), (10, CHAIN10)):
        for d, w, _ in table:
            if d not in FITTING_SIZES:
                continue
            out.append(_sample11("master_link", f"ML{grade}-{d}", f"Master link grade {grade} for {d} mm chain, "
                                 f"1–2 legs ({1.4 * w:.3g} t)", round(1.4 * w, 2), round(0.00055 * w ** 0.9 * 1.0, 4),
                                 {"chain": d, "grade": grade, "legs": 2, "bar": round(1.6 * d, 1),
                                  "inside_length": round(10.0 * d, 1), "inside_width": round(5.6 * d, 1)}))
            out.append(_sample11("quad_set", f"QS{grade}-{d}", f"Quad set grade {grade} for {d} mm chain, 3–4 legs "
                                 f"({2.1 * w:.3g} t)", round(2.1 * w, 2), round(0.0011 * w ** 0.9, 4),
                                 {"chain": d, "grade": grade, "legs": 4, "bar": round(1.9 * d, 1),
                                  "inside_length": round(10.0 * d, 1), "inside_width": round(5.6 * d, 1),
                                  "link_bar": round(1.4 * d, 1), "link_length": round(6.0 * d, 1),
                                  "link_width": round(3.2 * d, 1)}))
            for style, word in (("clevis_self_locking", "Self-locking clevis hook"), ("eye_latch", "Eye hook with "
                                                                                                    "latch")):
                cls = f"HK{grade}{'S' if style.startswith('clevis') else 'E'}-{d}"
                out.append(_sample11("hook", cls, f"{word}, grade {grade}, {d} mm ({w:g} t)", w,
                                     round(0.00045 * w ** 0.95, 4), {"chain": d, "grade": grade, "style": style,
                                                                     "throat": round(3.0 * d, 1)}))
    for m, w in EYE_BOLTS:
        out.append(_sample11("eye_bolt", f"EB-M{m}", f"Eye bolt M{m} ({w:g} t straight up)", w,
                             round(0.000004 * m ** 2.6, 5), {"thread": m, "eye_inside": round(1.75 * m, 1),
                                                              "bar": round(0.64 * m, 1)}))
    for m, w in SWIVEL_POINTS:
        out.append(_sample11("swivel_point", f"SP-M{m}", f"Swivel lift point M{m} ({w:g} t any way)", w,
                             round(0.000009 * m ** 2.6, 5), {"thread": m, "base": round(3.0 * m, 1),
                                                              "bar": round(0.6 * m, 1)}))
    for cls, (kind, wll, falls, headroom, lift, kg, chain, pull) in LH.HOISTS.items():
        word = {"chain_hoist": "Manual chain hoist", "lever_hoist": "Lever hoist"}[kind]
        out.append(_sample11(kind, cls, f"{word} {cls}: {wll:g} t, {falls} {'fall' if falls == 1 else 'falls'}",
                             wll, kg / 1000.0, {"falls": falls, "headroom": headroom, "lift": lift, "chain": chain,
                                                "pull": pull}))
    for cls, wll, f0, f1, kg in BEAM_CLAMPS:
        out.append(_sample11("beam_clamp", cls, f"Beam clamp {cls}: {wll:g} t, flanges {f0}–{f1} mm", wll,
                             kg / 1000.0, {"flange_min": f0, "flange_max": f1}))
    from . import gear_swell as SW                  # task 0858g: the passive heave unit's three invented sizes
    for row in SW.SIZES:
        cls, hi, lo, kg = row[:4]
        d = _sample11("heave_unit", cls, f"Passive heave unit {cls}: {lo:g}–{hi:g} t", hi, kg / 1000.0, SW.rigging(row))
        d["source"] = "invented sample – Fresing Render (task 0858g)"
        out.append(d)
    return out


_CATALOGUE: list = []


def catalogue() -> list:
    """Today's built-ins and the first set of task 0479 as library items (``path`` = "builtin:<class>")."""
    if not _CATALOGUE:
        for d in catalogue_data():
            it = LL.from_data(d, builtin=True)
            it.path = "builtin:" + d["class"]
            _CATALOGUE.append(it)
    return builtins() + list(_CATALOGUE)


def is_gear(item) -> bool:
    """Gear the Lifting gear window lists (today's rigging and the kinds of format 1.1)."""
    return item.kind in CATALOGUE_KINDS


def list_catalogue(user_items=()) -> list:
    """The user's own gear and sets first, then the catalogue."""
    return [it for it in user_items if is_gear(it)] + catalogue()


def find_in_catalogue(path: str, user_items=()):
    for it in list_catalogue(user_items):
        if path and path in (it.path, it.folder):
            return it
    return None


def chain_wll(diameter_mm: float, grade: int = 8) -> float | None:
    """One chain leg's WLL (t) by size and grade, None for a size not in the table."""
    table = CHAIN10 if int(grade) == 10 else CHAIN_LEGS
    return next((w for d, w, _ in table if abs(d - diameter_mm) < 1e-6), None)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0602 (slings round a part W1, study 0504): web slings (EN 1492-1) and the sizes a sling has where it bears on a
# part. Kept apart from ``builtins()`` / ``catalogue()`` like 0479's first set was: the Lifting gear window lists web
# slings from task 0604 on (its node, picture and card). Every number is an invented SAMPLE in public catalogue ranges
# (no maker's table copied); where each range was read is in task 0602's report.

MATERIALS_WRAP = {"web": "Web sling"}            # a sling file's ``material`` 0604 adds to the window's list
# EN 1492-1 duplex flat web sling: WLL straight (t) -> the band's width (mm) and its colour (the same code as EN 1492-2).
# Width: makers' rule "every 30 mm of band width is 1 t" (Certex, Mennens product pages – read through search, 10 Dec).
WEB_SLINGS = ((1.0, 30.0, "violet"), (2.0, 60.0, "green"), (3.0, 90.0, "yellow"), (4.0, 120.0, "grey"),
              (5.0, 150.0, "red"), (6.0, 180.0, "brown"), (8.0, 240.0, "blue"), (10.0, 300.0, "orange"))
WEB_THICKNESS = 6.0          # mm: duplex webbing (makers' 2 t duplex sheets: 6 mm overall – Arco, Dolezych)
WEB_EYE = 4.0                # a sewn eye's length as a multiple of the band's width (makers: 250 mm on a 60 mm band)
WEB_EYE_MIN = 0.25           # m: the shortest sewn eye (the same sheets)
MODES_WEB = {"straight": 1.0, "choke": 0.8, "basket": 2.0}   # EN 1492-1 mode factors (LEEA COPSULE 18.5.6)
# EN 1492-2 round sling, ONE strand of the endless loop where it bears: WLL straight (t) -> its contact width (mm) and
# its thickness under load (mm). Ranges as makers print "contact width / thickness under load" (SpanSet Round Sling
# Eco: 1 t 45 x 6, 2 t 48 x 7, 3 t 60 x 8, 5 t 75 x 10; heavy duty 10 t 99 x 15; other sheets 4 t 65, 6 t 80, 10 t 95
# mm wide) – invented rows in those ranges; 4, 6 and 8 t thickness between their neighbours (planning numbers). Round
# a part the sling lies as TWO such strands side by side (the endless loop doubled – the owner's note, 10 Dec).
ROUND_LAY = ((1.0, 45.0, 6.0), (2.0, 50.0, 7.0), (3.0, 60.0, 8.0), (4.0, 66.0, 9.0), (5.0, 75.0, 10.0),
             (6.0, 80.0, 11.0), (8.0, 90.0, 13.0), (10.0, 98.0, 15.0))


def _between(table, wll: float, col: int) -> float:
    """A table's column at a WLL (t): the row's value, straight lines between rows, the end rows beyond them."""
    rows = sorted(table, key=lambda r: r[0])
    if wll <= rows[0][0]:
        return float(rows[0][col])
    for a, b in zip(rows, rows[1:]):
        if wll <= b[0]:
            t = (wll - a[0]) / (b[0] - a[0])
            return float(a[col] + t * (b[col] - a[col]))
    return float(rows[-1][col])


def web_sling_sizes(wll_t: float) -> dict:
    """A web sling's sizes (m) by its WLL straight (t): ``width``, ``thickness``, ``eye`` (a sewn eye's length) and its
    EN 1492-1 ``colour`` (between two steps the one at or below it – task 0657a)."""
    w = _between(WEB_SLINGS, float(wll_t), 1) / 1000.0
    return {"width": w, "thickness": WEB_THICKNESS / 1000.0, "eye": max(WEB_EYE_MIN, WEB_EYE * w),
            "colour": _round_colour(float(wll_t))}


def round_sling_lay(wll_t: float) -> dict:
    """A round sling's sizes where it bears (m) by its WLL straight (t): one strand's flat ``strand_width``, both
    strands' ``lay_width`` (the endless loop doubled), one strand's loaded ``thickness`` and its round ``diameter`` in
    free air (a flattened tube's width is half its round circumference: d = 2 w / π)."""
    w = _between(ROUND_LAY, float(wll_t), 1) / 1000.0
    t = _between(ROUND_LAY, float(wll_t), 2) / 1000.0
    return {"strand_width": w, "lay_width": 2.0 * w, "thickness": t, "diameter": 2.0 * w / math.pi,
            "colour": _round_colour(float(wll_t))}


def web_catalogue_data() -> list[dict]:
    """The web slings as library files' data (format 1.1, 1-leg sets of 2 m): what 0604 adds to the window's list."""
    out = []
    for wll, width, colour in WEB_SLINGS:
        s = web_sling_sizes(wll)
        out.append(_sample11("sling", f"WS-{wll:g}", f"Web sling {wll:g} t ({colour}, {width:g} mm)", wll, 0.0,
                             {"material": "web", "legs": 1, "length": 2.0, "mass_per_m": round(0.35 * wll, 3),
                              "width": width, "thickness": WEB_THICKNESS, "eye": round(s["eye"] * 1000.0, 1),
                              "modes": MODES_WEB, "colour": colour, "master_link": 0.0}))
    for d in out:
        d["source"] = "invented sample – Fresing Render (task 0602)"
    return out

# ---------------------------------------------------------------------------------------------------------------------
# Task 0605 – own lifting gear (format 1.1 additions, ``core/lifting_own.py`` makes the items)

@dataclass
class OwnPosition:
    """One position of an own spreader / frame / tool: the bottom points used together, SI."""
    name: str
    bottom: list                                  # m
    wll: float | None = None                      # kg, None = the item's
    top_sling_angle_max: float | None = None      # degrees to the plumb, None = the item's
    bottom_wll: list = field(default_factory=list)
    bottom_bore: list = field(default_factory=list)
    bottom_plate: list = field(default_factory=list)


def is_own_tool(data) -> bool:
    """A library item of kind ``lifting_tool`` that says what tool it is (``rigging.tool``: a yoke, a special tool) and
    so has top and bottom points like a spreader. A lifting tool without it is not rigging gear, as before."""
    r = data.get("rigging") if isinstance(data, dict) else None
    return (isinstance(data, dict) and data.get("kind") == "lifting_tool" and isinstance(r, dict)
            and isinstance(r.get("tool"), str) and bool(r["tool"].strip()))


def _beside(v, n: int, factor: float) -> list:
    """A list beside a list of points as SI numbers (None where not known); [] when the file has none."""
    if not isinstance(v, list) or len(v) != n:
        return []
    return [float(x) * factor if LL._own_num(x) else None for x in v]


def _read_own(g: Gear, d: dict, r: dict) -> None:
    """Format 1.1's additions of a spreader, frame or lifting tool into its Gear; a 1.0 item leaves them empty."""
    fm = lifting.MASS_UNITS[LL.units_of(d)[0]]
    g.tool = str(r.get("tool", "") or "")
    if r.get("top_spare") is not None:
        g.top_spare = _vecs(r.get("top_spare"))
    for base, pts in (("top", g.top), ("bottom", g.bottom)):
        setattr(g, f"{base}_wll", _beside(r.get(f"{base}_wll"), len(pts), fm))
        setattr(g, f"{base}_bore", _beside(r.get(f"{base}_bore"), len(pts), 0.001))
        setattr(g, f"{base}_plate", _beside(r.get(f"{base}_plate"), len(pts), 0.001))
    a = r.get("top_sling_angle_max")
    g.top_sling_angle_max = float(a) if LL._own_num(a) else None
    rows = r.get("positions")
    if rows is not None and (not isinstance(rows, list) or not rows or not all(isinstance(x, dict) for x in rows)):
        raise LL.LibraryError("'positions' must be a list of positions, each with its bottom points")
    for row in rows or []:
        pts = _vecs(row.get("bottom"))
        w, lim = row.get("wll"), row.get("top_sling_angle_max")
        g.positions.append(OwnPosition(
            str(row.get("name", "")), pts, float(w) * fm if LL._own_num(w) else None,
            float(lim) if LL._own_num(lim) else None, _beside(row.get("bottom_wll"), len(pts), fm),
            _beside(row.get("bottom_bore"), len(pts), 0.001), _beside(row.get("bottom_plate"), len(pts), 0.001)))
    at = r.get("position", 0)
    ok = isinstance(at, int) and not isinstance(at, bool) and 0 <= at < max(len(g.positions), 1)
    g.position = int(at) if ok else 0


def own_limits(g: Gear, position: int | None = None) -> tuple:
    """(WLL kg or None, largest top sling angle to the plumb in degrees or None) of a spreader / frame / tool in a
    position (default: the one in use). An item without positions: its own WLL and limit. A position the item does
    not have: (None, None)."""
    if g.positions:
        at = g.position if position is None else position
        if not (isinstance(at, int) and not isinstance(at, bool) and 0 <= at < len(g.positions)):
            return None, None
        p = g.positions[at]
        return (p.wll if p.wll is not None else g.wll,
                p.top_sling_angle_max if p.top_sling_angle_max is not None else g.top_sling_angle_max)
    return g.wll, g.top_sling_angle_max
