"""Nine kinds of vessel, as numbers (task 0839c, study 0597): size, weight, stability, speed, turning, stopping,
thrusters. No Blender. ``tasks/0839/KINDS-API.md`` is the note for those who use it, with every number's source.

    k = BY_KEY["TUG"]                    # Kind: metres, tonnes, knots, seconds, kW
    k.roll_period, k.roll_setting        # s – worked out from her stability; the app's Roll period setting for it
    ship(k)                              # core/vessel_track.Ship: what she can do along a line
    from_model(points, triangles, weight=7000.0)   # Guess: the nearest kinds, a Kind filled with what was read
    save(folder, k), load(path)          # an own kind as a .frvessel file (Locations > Vessels)

Every kind is a **typical** vessel of her class, no real one: her size, weight and power lie inside what published
ships of the class have; how she turns, stops, moves sideways and rolls is worked out from those (no yard publishes it).

**Three rules** the study's table broke (its report, point 8; ``tests/test_vessel_kinds.py`` holds them):

* Her weight is the water she pushes away: ``lwl x bwl x draught x block x 1.025``, within ``WEIGHT_TOLERANCE``.
* Her roll stability ``gm`` is stored, the roll period follows from it (the other way round gave a barge that turns over).
* ``draught`` is her hull body's. What hangs below it – a yacht's keel, a tug's thrusters – is ``below``.
"""

from __future__ import annotations

import json
import math
import os
from dataclasses import asdict, dataclass, fields, replace

import numpy as np

from . import units_text as ut
from .hull_read import RHO, Hull, HullError
from .vessel_track import KNOT, Ship

EXT = ".frvessel"
FORMAT = "fresing-vessel-kind"
FORMAT_VERSION = 1
OWN = "OWN"                      # ``Kind.key`` of a kind the user made; ``base`` says from which

WEIGHT_TOLERANCE = 0.03
REFERENCE_BEAM = 28.0            # m: vessel_motion's Roll period setting is that of a vessel this wide or wider
SOFT_STOP = 0.5                  # she slows down for a stop at this share of a crash stop's
CRUISE_SHARE = 0.9               # ``accel_s`` = from still to this share of her cruise speed
THRUSTERS = ("AZIMUTH", "TUNNEL", "SHAFT", "JET", "OUTBOARD")
HULLS = {"mono": "one hull", "cat": "two hulls", "box": "a box"}
G = 9.81
HARDEST_TURN = {"planing": 0.7}  # of gravity, sideways, in her tightest turn at cruise speed; others 0.35
HARDEST_STOP = {"planing": 0.5}  # the same for a crash stop; others 0.15


class KindError(ValueError):
    """A vessel's numbers or file that cannot be used; the message is a sentence for the user."""


@dataclass(frozen=True)
class Thruster:
    """``ahead``: share of half her length from the middle to the bow; ``port``: share of half her beam to port."""
    kind: str
    ahead: float
    port: float
    kw: float


@dataclass(frozen=True)
class Kind:
    key: str
    name: str
    what: str
    hull: str                    # HULLS
    length: float                # m over all
    beam: float                  # m over all
    depth: float                 # m from the body's bottom to the deck
    lwl: float                   # m on the waterline
    bwl: float
    demi: float                  # m, one hull of two on the waterline (0: one hull)
    draught: float               # m, the hull body
    below: float                 # m that a keel, a skeg or thrusters reach further down
    block: float                 # share of lwl x bwl x draught that the body fills
    weight: float                # t, loaded as in the draught
    gm: float                    # m, roll stability (metacentre above the centre of gravity)
    roll_damping: float          # share of critical
    cruise: float                # kn
    top: float                   # kn
    accel_s: float               # s from still to 90 % of cruise (0 = under tow)
    stop_lengths: float          # crash stop from cruise, ship lengths (0 = under tow)
    turn_lengths: float          # turning circle's diameter at full helm, ship lengths (0 = under tow)
    spin: float                  # degrees a minute on the spot (0 = cannot)
    side: float                  # kn sideways with thrusters (0 = cannot)
    propulsion: str              # in words
    thrusters: tuple = ()
    dp: str = "none"             # none / DP1 / DP2: holds her place with thrusters
    wake: str = "displacement"   # displacement / planing / twin-hull / tow
    towed_by: str = ""           # the kind that tows her
    base: str = ""               # an own kind: the one it was made from

    @property
    def water(self) -> float:
        """t of sea water her hull pushes away."""
        return RHO * self.lwl * (2.0 * self.demi if self.demi else self.bwl) * self.draught * self.block

    @property
    def deepest(self) -> float:
        return self.draught + self.below

    @property
    def roll_period(self) -> float:
        """s: ``2 C B / sqrt(GM)``, C = 0.373 + 0.023 B/d - 0.043 L/100 (IMO 2008 IS Code, part A 2.3)."""
        if not self.gm > 0.0:
            raise KindError(f"{self.name}: with this roll stability she turns over.")
        c = 0.373 + 0.023 * self.bwl / self.draught - 0.043 * self.lwl / 100.0
        return 2.0 * c * self.bwl / math.sqrt(self.gm)

    @property
    def roll_setting(self) -> float:
        """The Vessel motion panel's Roll period that makes her roll at ``roll_period`` (``vessel_motion.
        natural_periods`` makes it shorter for a hull narrower than 28 m)."""
        return self.roll_period / min(1.0, math.sqrt(self.beam / REFERENCE_BEAM))

    @property
    def kw(self) -> float:
        return sum(t.kw for t in self.thrusters)


def _pair(kind, ahead, port, kw):
    return Thruster(kind, ahead, port, kw), Thruster(kind, ahead, -port, kw)


KINDS = (
    Kind("RIB", "RIB", "a small fast boat for crew, rescue or scale", "mono",
         length=9.0, beam=3.0, depth=1.4, lwl=7.6, bwl=2.3, demi=0.0, draught=0.5, below=0.35, block=0.37, weight=3.3,
         gm=0.6, roll_damping=0.10, cruise=28.0, top=38.0, accel_s=10.0, stop_lengths=4.0, turn_lengths=8.0,
         spin=360.0, side=0.0, propulsion="2 outboards", thrusters=_pair("OUTBOARD", -1.0, 0.3, 170.0),
         wake="planing"),
    Kind("CTV", "Crew transfer vessel", "a fast catamaran that brings technicians to wind turbines", "cat",
         length=26.0, beam=10.0, depth=3.6, lwl=24.5, bwl=9.8, demi=2.6, draught=1.4, below=0.0, block=0.58,
         weight=106.0, gm=11.5, roll_damping=0.12, cruise=22.0, top=26.0, accel_s=30.0, stop_lengths=4.5,
         turn_lengths=5.0, spin=240.0, side=1.0, propulsion="2 waterjets",
         thrusters=_pair("JET", -1.0, 0.7, 1050.0), wake="twin-hull"),
    Kind("TUG", "Harbour tug", "short and powerful, two thrusters under her stern: turns on the spot", "mono",
         length=32.0, beam=12.5, depth=5.6, lwl=30.5, bwl=12.2, demi=0.0, draught=4.4, below=1.2, block=0.53,
         weight=890.0, gm=2.4, roll_damping=0.06, cruise=10.0, top=13.5, accel_s=45.0, stop_lengths=2.0,
         turn_lengths=2.0, spin=720.0, side=2.5, propulsion="2 azimuth thrusters",
         thrusters=_pair("AZIMUTH", -0.85, 0.5, 2300.0)),
    Kind("MULTICAT", "Multicat", "a flat workboat with a crane and an open deck", "mono",
         length=27.0, beam=12.0, depth=3.7, lwl=26.0, bwl=11.8, demi=0.0, draught=2.4, below=0.6, block=0.72,
         weight=545.0, gm=3.5, roll_damping=0.07, cruise=8.0, top=10.0, accel_s=50.0, stop_lengths=2.5,
         turn_lengths=2.5, spin=300.0, side=1.5, propulsion="2 propellers, 1 bow thruster",
         thrusters=_pair("SHAFT", -0.9, 0.4, 900.0) + (Thruster("TUNNEL", 0.8, 0.0, 185.0),)),
    Kind("PSV", "Platform supply vessel", "brings cargo to platforms and holds her place beside them", "mono",
         length=85.0, beam=19.0, depth=8.0, lwl=82.0, bwl=19.0, demi=0.0, draught=6.2, below=0.0, block=0.72,
         weight=7100.0, gm=2.0, roll_damping=0.05, cruise=12.0, top=14.0, accel_s=150.0, stop_lengths=3.5,
         turn_lengths=3.5, spin=120.0, side=2.0, propulsion="2 azimuth thrusters, 2 bow thrusters",
         thrusters=_pair("AZIMUTH", -0.9, 0.5, 2200.0) + (Thruster("TUNNEL", 0.8, 0.0, 880.0),
                                                         Thruster("TUNNEL", 0.7, 0.0, 880.0)), dp="DP2"),
    Kind("CLV", "Cable-layer", "a big ship that works slowly and holds her place", "mono",
         length=130.0, beam=28.0, depth=11.0, lwl=126.0, bwl=28.0, demi=0.0, draught=7.0, below=0.0, block=0.75,
         weight=19000.0, gm=3.5, roll_damping=0.04, cruise=10.0, top=13.0, accel_s=200.0, stop_lengths=4.0,
         turn_lengths=3.5, spin=90.0, side=2.2, propulsion="3 azimuth thrusters, 2 bow thrusters",
         thrusters=_pair("AZIMUTH", -0.9, 0.5, 3000.0) + (Thruster("AZIMUTH", 0.55, 0.0, 2000.0),
                                                         Thruster("TUNNEL", 0.8, 0.0, 1500.0),
                                                         Thruster("TUNNEL", 0.7, 0.0, 1500.0)), dp="DP2"),
    Kind("BARGE", "Barge under tow", "a flat deck with cargo, towed on a wire by a tug", "box",
         length=91.0, beam=27.4, depth=6.0, lwl=89.0, bwl=27.4, demi=0.0, draught=3.2, below=0.0, block=0.90,
         weight=7200.0, gm=15.0, roll_damping=0.08, cruise=6.0, top=8.0, accel_s=0.0, stop_lengths=0.0,
         turn_lengths=0.0, spin=0.0, side=0.0, propulsion="none: towed", wake="tow", towed_by="TUG"),
    Kind("JACKUP", "Jack-up", "an installation vessel under way with her legs up", "box",
         length=134.0, beam=45.0, depth=10.0, lwl=131.0, bwl=45.0, demi=0.0, draught=5.8, below=0.0, block=0.85,
         weight=29800.0, gm=12.0, roll_damping=0.05, cruise=8.0, top=10.0, accel_s=300.0, stop_lengths=4.0,
         turn_lengths=4.0, spin=90.0, side=2.2, propulsion="3 azimuth thrusters, 3 bow thrusters",
         thrusters=_pair("AZIMUTH", -0.9, 0.6, 2800.0) + (Thruster("AZIMUTH", -0.9, 0.0, 2800.0),
                                                         Thruster("TUNNEL", 0.85, 0.0, 2000.0),
                                                         Thruster("TUNNEL", 0.75, 0.0, 2000.0),
                                                         Thruster("TUNNEL", 0.65, 0.0, 2000.0)), dp="DP2"),
    Kind("YACHT", "Yacht", "a 12 m sailing yacht: shows how big the rest is", "mono",
         length=12.0, beam=4.0, depth=1.9, lwl=10.9, bwl=3.3, demi=0.0, draught=0.62, below=1.38, block=0.41,
         weight=9.4, gm=1.1, roll_damping=0.10, cruise=6.0, top=8.0, accel_s=20.0, stop_lengths=2.5, turn_lengths=3.0,
         spin=0.0, side=0.0, propulsion="1 propeller", thrusters=(Thruster("SHAFT", -0.7, 0.0, 40.0),)),
)
BY_KEY = {k.key: k for k in KINDS}


# ---- what she can do --------------------------------------------------------------------------------------------

def ship(kind: Kind) -> Ship:
    """What she can do along a line (``vessel_track``). Under tow: nothing of her own, usual values."""
    v = kind.cruise * KNOT
    stop = v * v / (2.0 * kind.stop_lengths * kind.length) * SOFT_STOP if kind.stop_lengths else 0.0
    return Ship(kind.length, turn_radius=kind.turn_lengths * kind.length / 2.0, top_speed=kind.top * KNOT,
                spin=math.radians(kind.spin) / 60.0, accel=CRUISE_SHARE * v / kind.accel_s if kind.accel_s else 0.0,
                decel=stop)


def problems(kind: Kind) -> list:
    """What cannot be right about these numbers, in plain sentences; none: []."""
    out = []
    if not kind.gm > 0.0:
        out.append("With this roll stability she turns over: it must be more than 0.")
    if kind.length < kind.lwl or kind.beam < kind.bwl:
        out.append("She is longer or wider on the water than over all.")
    if 2.0 * kind.demi > kind.bwl:
        out.append("Her two hulls together are wider than she is on the water.")
    if kind.draught >= kind.depth:
        out.append("Her deck is under water: her depth must be more than her draught.")
    off = kind.weight / kind.water - 1.0
    if abs(off) > WEIGHT_TOLERANCE:
        out.append(f"At this draught she pushes away {_t(kind.water)} of water, but she weighs {_t(kind.weight)}.")
    if kind.cruise > kind.top:
        out.append("Her usual speed is more than her top speed.")
    v = kind.cruise * KNOT
    if kind.turn_lengths and v * v / (kind.turn_lengths * kind.length / 2.0) > HARDEST_TURN.get(kind.wake, 0.35) * G:
        out.append("Her turning circle is too small for her usual speed.")
    if kind.stop_lengths and v * v / (2.0 * kind.stop_lengths * kind.length) > HARDEST_STOP.get(kind.wake, 0.15) * G:
        out.append("She stops too hard for her usual speed: give her more ship lengths.")
    return out


def _t(tonnes: float) -> str:
    return ut.units.show(tonnes, "mass", stored="t", sig=3)


def fit_weight(kind: Kind) -> Kind:
    """The same vessel with the weight that belongs to her draught."""
    return replace(kind, weight=float(f"{kind.water:.3g}"))


def scaled(kind: Kind, length: float) -> Kind:
    """A bigger or smaller vessel of the same kind. Speeds and everything in ship lengths stay; power grows with the
    square of her size, so she needs longer to get going and turns more slowly on the spot."""
    if not (math.isfinite(length) and length > 0.0):
        raise KindError("Her length must be more than nothing.")
    s = length / kind.length
    size = {n: getattr(kind, n) * s for n in ("length", "beam", "depth", "lwl", "bwl", "demi", "draught", "below", "gm")}
    return replace(kind, **size, weight=kind.weight * s ** 3, accel_s=kind.accel_s * s, spin=kind.spin / s,
                   thrusters=tuple(replace(t, kw=t.kw * s * s) for t in kind.thrusters))


# ---- from the model ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Guess:
    """What a model says about her. ``kind``: the nearest kind with everything read put in; ``read``: the names of the
    fields that were read (not a weight that was typed), all others are typical; ``order``: every kind's key, nearest
    first; the user confirms."""
    kind: Kind
    read: tuple
    order: tuple
    z: float                     # the waterline in the model's own heights
    turned: bool                 # she lies along y in the model
    notes: tuple


def nearest(length: float, beam: float, draught: float = 0.0, hulls: int = 1) -> tuple:
    """The kinds' keys, nearest first, by size and shape (0 = not known)."""
    def far(k: Kind) -> float:
        d = abs(math.log(length / k.lwl)) + 1.5 * abs(math.log(length / beam * k.bwl / k.lwl))
        if draught > 0.0:
            d += 0.7 * abs(math.log(draught / beam * k.bwl / k.draught))
        return d + (2.0 if (hulls == 2) != (k.hull == "cat") else 0.0)
    return tuple(k.key for k in sorted(KINDS, key=far))


def from_model(points, triangles, weight: float | None = None, z: float | None = None,
               key: str | None = None) -> Guess:
    """Reads the hull (metres, z up). ``weight`` (t) gives her waterline, else ``z`` – where the water stands in the
    model – her weight; with neither she floats as deep for her breadth as the nearest kind. ``key``: the kind the user
    picked instead of the nearest."""
    v = np.asarray(points, float).reshape(-1, 3)
    if not len(v):
        raise HullError("There is no hull to read: no faces.")
    turned = bool(np.ptp(v[:, 1]) > np.ptp(v[:, 0]))
    if turned:
        v = np.column_stack([v[:, 1], -v[:, 0], v[:, 2]])
    hull = Hull(v, triangles)
    notes = []
    if weight is not None:
        w = hull.at_weight(weight)
    elif z is not None:
        w = hull.at(z)
    else:
        size = hull.hi - hull.lo
        first = BY_KEY[key or nearest(size[0], size[1])[0]]
        w = _float_like(hull, first)
        again = BY_KEY[key or nearest(w.length, w.beam, 0.0, w.hulls)[0]]
        if again is not first:
            w = _float_like(hull, again)
        notes.append("How deep she lies is not known: she floats as deep as this kind usually does. "
                     "Type her weight to have it read.")
    known = weight is not None or z is not None      # else her draught, and so her weight, are only typical
    order = nearest(w.length, w.beam, w.draught if known else 0.0, w.hulls)
    base = BY_KEY[key or order[0]]
    if w.hollow:
        notes.append("Her hull is hollow in the model: it was read as if filled up to the water.")
    size = hull.hi - hull.lo
    length = _over_all(float(size[0]), w.length, base.length / base.lwl)
    like = scaled(base, length)
    beam = _over_all(float(size[1]), w.beam, base.beam / base.bwl)
    got = dict(length=length, beam=beam, lwl=w.length, bwl=w.beam, demi=w.demi, draught=w.draught, below=w.below,
               block=w.block, weight=float(weight) if weight is not None else w.weight)
    hull_kind = "cat" if w.demi else "mono" if base.hull == "cat" else base.hull
    kind = replace(like, **got, hull=hull_kind, key=OWN, base=base.key, depth=w.draught + like.depth - like.draught,
                   gm=base.gm * w.beam / base.bwl)
    read_off = tuple(n for n in got if known and not (n == "weight" and weight is not None)
                     or n in ("length", "beam", "lwl", "bwl", "demi", "below"))
    return Guess(kind, read_off, order, w.z, turned, tuple(notes))


def _over_all(span: float, wet: float, usual: float) -> float:
    """The model's own length or breadth – unless a boom or a frame sticks far out of the hull."""
    return max(wet, span if span <= 1.4 * wet else wet * usual)


def _float_like(hull: Hull, k: Kind):
    """The water at the draught this kind has for her breadth."""
    wide = min(float(hull.hi[1] - hull.lo[1]), float(hull.hi[0] - hull.lo[0]) * k.beam / k.length)
    high = float(hull.hi[2] - hull.lo[2])
    return hull.at_draught(min(k.draught * wide / k.beam, 0.8 * high))


# ---- the panel's rows and own kinds -------------------------------------------------------------------------------

@dataclass(frozen=True)
class Control:
    """A row of the panel (0839e). ``unit``: a kind of ``core/units`` with ``stored``, or one of its ``FIXED``."""
    key: str
    label: str
    where: str                   # "Simple" / "More"
    unit: str
    stored: str
    low: float
    high: float
    tip: str


CONTROLS = (
    Control("length", "Length", "Simple", "distance", "m", 2.0, 500.0, "Her length over all"),
    Control("beam", "Beam", "Simple", "distance", "m", 0.8, 100.0, "Her breadth over all"),
    Control("draught", "Draught", "Simple", "distance", "m", 0.1, 30.0,
            "How deep her hull lies in the water. A keel or thrusters below it come on top of this"),
    Control("weight", "Weight", "Simple", "mass", "t", 0.1, 1e6,
            "What she weighs as loaded. It must be the weight of the water her hull pushes away at this draught"),
    Control("cruise", "Speed", "Simple", "sea_speed", "kn", 0.1, 60.0, "Her usual speed under way"),
    Control("top", "Top speed", "More", "sea_speed", "kn", 0.1, 70.0, "The fastest she goes"),
    Control("turn_lengths", "Turning circle", "More", "ship_lengths", "", 0.0, 50.0,
            "The width of the tightest circle she sails at full helm, in ship lengths"),
    Control("stop_lengths", "Stopping way", "More", "ship_lengths", "", 0.0, 50.0,
            "How far she still goes in a crash stop from her usual speed, in ship lengths. Normally she takes twice this"),
    Control("accel_s", "Time to get going", "More", "period", "", 0.0, 3600.0,
            "Seconds from lying still to nine tenths of her usual speed"),
    Control("spin", "Turns on the spot", "More", "turn_rate", "", 0.0, 3600.0,
            "Degrees a minute she turns with her thrusters while she lies still. 0 = she cannot"),
    Control("side", "Sideways", "More", "sea_speed", "kn", 0.0, 10.0,
            "How fast her thrusters move her sideways. 0 = they cannot"),
    Control("gm", "Roll stability (GM)", "More", "distance", "m", 0.01, 60.0,
            "The naval architect's GM: more = she rolls quickly and stiffly, less = slowly. Her roll period follows from "
            "it"),
    Control("roll_damping", "Roll damping", "More", "share", "", 0.0, 1.0,
            "How quickly her rolling dies out: 0.05 for a round hull, 0.1 with a keel or two hulls"),
    Control("below", "Keel or thrusters below the hull", "More", "distance", "m", 0.0, 20.0,
            "How much further down a keel, a skeg or thrusters reach than the hull itself"),
    Control("depth", "Depth", "More", "distance", "m", 0.2, 60.0, "From the bottom of her hull up to the deck"),
    Control("lwl", "Length on the water", "More", "distance", "m", 1.0, 500.0, "The length of her waterline"),
    Control("bwl", "Beam on the water", "More", "distance", "m", 0.5, 100.0, "The breadth of her waterline"),
    Control("demi", "Beam of one hull", "More", "distance", "m", 0.0, 50.0,
            "A catamaran: how wide one of her two hulls is on the water. 0 = one hull"),
    Control("block", "Fullness", "More", "share", "", 0.1, 1.0,
            "How much of a box of her length, beam and draught her hull fills: 0.4 for a yacht, 0.9 for a barge"),
)
RANGE = {c.key: (c.low, c.high) for c in CONTROLS}
CHOICES = {"hull": tuple(HULLS), "dp": ("none", "DP1", "DP2", "DP3"),
           "wake": ("displacement", "planing", "twin-hull", "tow"), "base": ("", *BY_KEY), "towed_by": ("", *BY_KEY)}
WORDS = ("name", "what", "propulsion")
MOST_THRUSTERS, STRONGEST = 12, 50_000.0


def text(kind: Kind) -> str:
    """An own kind as a file's text."""
    data = asdict(kind)
    del data["key"]
    data["base"] = kind.base or (kind.key if kind.key in BY_KEY else "")
    return json.dumps({"format": FORMAT, "version": FORMAT_VERSION, "vessel": data}, indent=1, ensure_ascii=False) + "\n"


def read(txt: str) -> tuple:
    """(Kind, notes) of a file's text. A number that is missing or cannot be used is taken from the kind she was made
    from, with a note; a file that is no vessel raises :class:`KindError`."""
    try:
        data = json.loads(txt)
    except (ValueError, RecursionError):
        raise KindError("This is not a vessel (it cannot be read).") from None
    raw = data.get("vessel") if isinstance(data, dict) else None
    if not isinstance(raw, dict) or data.get("format") != FORMAT:
        raise KindError("This is not a vessel.")
    version = data.get("version")
    if isinstance(version, bool) or not isinstance(version, int):
        raise KindError("This is not a vessel (it does not say its version).")
    if version > FORMAT_VERSION:
        raise KindError("This vessel was made by a newer Fresing Render: update the app to use it.")
    key = raw.get("base")
    base = BY_KEY[key] if isinstance(key, str) and key in BY_KEY else BY_KEY["PSV"]
    labels = {c.key: c.label for c in CONTROLS}
    got, notes = {}, []
    known = {f.name for f in fields(Kind)} - {"key"}
    notes += [f"'{str(k)[:40]}' is not known here: left out." for k in raw if k not in known]
    for f in sorted(known):
        v = raw.get(f)
        if f == "thrusters":
            ok = _thrusters(v)
        elif f in RANGE:
            low, high = RANGE[f]
            ok = float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and low <= v <= high else None
        elif f in CHOICES:
            ok = v if isinstance(v, str) and v in CHOICES[f] else None
        else:
            ok = " ".join(v.split())[:200] if isinstance(v, str) and v.strip() else None
        if ok is None:
            what = labels.get(f, f.replace("_", " ").capitalize())
            notes.append(f"{what}: {'missing' if f not in raw else 'cannot be used'}, taken from "
                         f"“{base.name}”.")
        else:
            got[f] = ok
    return replace(base, **{**got, "key": OWN, "base": base.key}), notes


def _thrusters(raw):
    if not isinstance(raw, list) or len(raw) > MOST_THRUSTERS:
        return None
    out = []
    for t in raw:
        if not isinstance(t, dict) or t.get("kind") not in THRUSTERS:
            return None
        n = [t.get(k) for k in ("ahead", "port", "kw")]
        if any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in n):
            return None
        if not (abs(n[0]) <= 1.0 and abs(n[1]) <= 1.0 and 0.0 <= n[2] <= STRONGEST):
            return None
        out.append(Thruster(t["kind"], *map(float, n)))
    return tuple(out)


def save(folder: str, kind: Kind) -> str:
    """Writes an own kind as ``<name>.frvessel`` into ``folder``; the path."""
    from .locations import _bad_name
    name = (kind.name or "").strip()
    bad = "Give the vessel a name" if not name else "A name cannot hold / or \\" if "/" in name or "\\" in name else \
        _bad_name(name)
    if bad:
        raise KindError(bad)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name + EXT)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text(kind))
    os.replace(tmp, path)
    return path


def load(path: str) -> tuple:
    """(Kind, notes) of a ``.frvessel`` file."""
    try:
        with open(path, encoding="utf-8") as f:
            return read(f.read())
    except UnicodeDecodeError:
        raise KindError("This is not a vessel (it cannot be read).") from None
