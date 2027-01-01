"""Lamps that work (task 0836a): one thing for vehicles, ships and machines – glass, reflector, glow and real light.

No Blender here. ``blender/lamps.py`` draws what this file says; ``tasks/0836/LAMPS-API.md`` is the note for whoever
makes a model.

* A :class:`Kind` knows its colour, where it may be seen from (its arc), its beam and when it is on; ``source`` names
  the rule it follows, read at :data:`R48` and :data:`COLREG` on 22 Dec 2026. Road lamps: UN Regulation No. 48 as the
  EU's Official Journal has it; lights at sea: COLREG 1972 as deposited at the United Nations (rules 20 – 30, annex I;
  later amendments of annex I were not read).
* A :class:`Lamp` is one lamp of a model: a kind, a place, a direction, a size. Its **function** is what switches it
  (``low``, ``left``, ``stop`` …); a kind has a usual one.
* A **state** (``STATES``, ``SEA_STATES``) is a level per function: 0 off, 1 on, :data:`DUSK` on from dusk (the same
  curve as the floodlights), :data:`DAY` on by day (daytime running lamps). The levels are plain custom properties of
  the vehicle's objects, so they can be keyed and work with scripts off.
* Blinking is a formula of the time (:func:`blink`): the material and the lamp's driver both work it out from the frame.

Coordinates: a lamp's place and direction are in the model's own coordinates, metres, z up. A lamp's own frame is
x = the way it shines, y = left, z = up.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

# ---------------------------------------------------------------------------
# levels, functions, states
# ---------------------------------------------------------------------------

OFF, ON, DUSK, DAY = 0.0, 1.0, -1.0, -2.0

# function: what it is. The object's custom property is PREFIX + the name; its number is a level
FUNCTIONS = {
    "low": "Dipped beam", "high": "Main beam", "drl": "Daytime running lamps", "pos": "Position lamps and markers",
    "left": "Indicators left", "right": "Indicators right", "stop": "Stop lamps", "fogf": "Front fog lamps",
    "fogr": "Rear fog lamp", "reverse": "Reversing lamps", "work": "Work lights", "beacon": "Beacons",
    "cab": "Cab light",
    "mast": "Masthead lights", "side": "Side lights", "stern": "Stern light", "tow": "Towing lights",
    "anchor": "Anchor lights", "ram": "Unable to give way (red, white, red)", "nuc": "Not under command (red, red)",
    "deck": "Deck floodlights", "search": "Search light", "window": "Lit windows",
    "blue": "Blue lights", "inside": "Lights for passengers",
}
PREFIX = "fr_lamp_"
SEED = PREFIX + "seed"          # 0 … 1: when a vehicle's indicators and beacons flash (all its objects the same)
HAND_ON = PREFIX + "hand_on"    # three numbers of 24 bits: lamps set on by hand …
HAND_OFF = PREFIX + "hand_off"  # … and off
BITS = 24                       # a shader's number is 32-bit: whole numbers are exact up to 2^24
MAX_LAMPS = 3 * BITS


def prop(function: str) -> str:
    return PREFIX + function


_LIT = {"low": DUSK, "pos": DUSK}
_DRIVE = {**_LIT, "drl": DAY, "inside": DUSK}
# id: (label, tooltip, levels). What is not named is off
STATES = {
    "OFF": ("Off", "Every lamp is off", {}),
    "AUTO": ("Auto", "The headlamps and position lamps come on at dusk and go off at dawn, as the floodlights do",
             dict(_LIT)),
    "PARKED": ("Parked", "Only the small lamps from dusk: front position, tail and side markers", {"pos": DUSK}),
    "DRIVING": ("Driving", "Daytime running lamps by day, dipped beam and all the small lamps from dusk",
                dict(_DRIVE)),
    "BRAKING": ("Braking", "Driving, with the stop lamps on", {**_DRIVE, "stop": ON}),
    "TURN_LEFT": ("Turning left", "Driving, with the left indicators flashing", {**_DRIVE, "left": ON}),
    "TURN_RIGHT": ("Turning right", "Driving, with the right indicators flashing", {**_DRIVE, "right": ON}),
    "HAZARD": ("Hazard", "All indicators flash; the small lamps from dusk", {"pos": DUSK, "left": ON, "right": ON}),
    "WORKING": ("Working", "The beacon turns; work lights, dipped beam and the small lamps from dusk",
                {**_LIT, "work": DUSK, "beacon": ON}),
    "REVERSING": ("Reversing", "Driving, with the reversing lamps on", {**_DRIVE, "reverse": ON}),
}
_SHIP = {"window": DUSK}
SEA_STATES = {
    "OFF": ("Off", "Every light is off", {}),
    "UNDER_WAY": ("Under way", "Masthead, side and stern lights from dusk",
                  {**_SHIP, "mast": DUSK, "side": DUSK, "stern": DUSK}),
    "TOWING": ("Towing", "Under way, with the towing light over the stern light",
               {**_SHIP, "mast": DUSK, "side": DUSK, "stern": DUSK, "tow": DUSK}),
    "RESTRICTED": ("Working, unable to give way", "Red, white, red one above the other, with the lights of a ship "
                   "under way and the deck lit", {**_SHIP, "mast": DUSK, "side": DUSK, "stern": DUSK, "ram": DUSK,
                                                  "deck": DUSK}),
    "NOT_COMMAND": ("Not under command", "Two red lights one above the other",
                    {**_SHIP, "nuc": DUSK, "side": DUSK, "stern": DUSK}),
    "ANCHOR": ("At anchor", "All-round white lights and the deck lit", {**_SHIP, "anchor": DUSK, "deck": DUSK}),
    "QUAY": ("At the quay", "Deck lights and windows; no navigation lights", {**_SHIP, "deck": DUSK}),
}


def state_levels(state: str, sea: bool = False) -> dict:
    """{function: level} for every function of a state (0 for what it does not name)."""
    table = SEA_STATES if sea else STATES
    if state not in table:
        raise ValueError(f"no lamp state '{state}': one of {', '.join(table)}")
    named = table[state][2]
    return {f: float(named.get(f, OFF)) for f in FUNCTIONS}


def smoothstep(a: float, b: float, x: float) -> float:
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


DUSK_EL = (-2.0, 6.0)           # the sun's height (degrees) between which lamps come on: the floodlights' own numbers


def dusk(sun_el: float | None) -> float:
    """0 by day … 1 from dusk; None (no weather in the scene): day."""
    return 0.0 if sun_el is None else 1.0 - smoothstep(DUSK_EL[0], DUSK_EL[1], sun_el)


def level_now(level: float, sun_el: float | None) -> float:
    """How much a function at ``level`` is on with the sun at ``sun_el``."""
    if level >= 0.0:
        return min(level, 1.0)
    d = dusk(sun_el)
    return d if level > -1.5 else 1.0 - d


# ---------------------------------------------------------------------------
# blinking and turning
# ---------------------------------------------------------------------------

# name: (lowest, highest times a second – a vehicle's seed picks one between, share of the time it is on)
BLINK = {"INDICATOR": (1.25, 1.75, 0.5), "BEACON": (2.0, 2.4, 1.0)}
BLINK_EDGE = 0.07               # share of a period a lamp takes to come on and to go out
PHASE = 7.0                     # x the seed: where in its period a vehicle starts


def rate(kind_blink: str, seed: float) -> float:
    lo, hi, _on = BLINK[kind_blink]
    return lo + (hi - lo) * min(max(seed, 0.0), 1.0)


def phase(kind_blink: str, seconds: float, seed: float) -> float:
    """Where in its period (0 … 1) a flashing lamp is, or how far round (0 … 1, clockwise from above) a turning one."""
    return math.fmod(max(seconds, 0.0) * rate(kind_blink, seed) + PHASE * seed, 1.0)


def blink(kind_blink: str, seconds: float, seed: float) -> float:
    """0 … 1 for an indicator at a time; 1 for a lamp that turns or stays on."""
    if kind_blink != "INDICATOR":
        return 1.0
    u, on, e = phase(kind_blink, seconds, seed), BLINK[kind_blink][2], BLINK_EDGE
    return smoothstep(0.0, e, u) * (1.0 - smoothstep(on, on + e, u))


# ---------------------------------------------------------------------------
# kinds
# ---------------------------------------------------------------------------

WHITE = (1.0, 0.95, 0.88)
WARM = (1.0, 0.82, 0.58)
# the rules' amber and red are more saturated than a screen can show: the same hue, as strong as a screen has it
AMBER = (1.0, 0.23, 0.004)
RED = (1.0, 0.010, 0.006)
GREEN = (0.02, 1.0, 0.30)
BLUE = (0.008, 0.075, 1.0)       # blue lights: the rule's blue (dominant wave length 460 – 470 nm)
YELLOW = (1.0, 0.66, 0.06)      # yellow contour tape. The "yellow" of a towing light is the rule's amber
SEA_RED = (1.0, 0.006, 0.030)

R48 = "https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:42019X0057"
COLREG = "https://treaties.un.org/doc/Publication/UNTS/Volume%201050/volume-1050-I-15824-English.pdf"
R65 = "https://treaties.un.org/doc/Publication/UNTS/Volume%201428/volume-1428-I-4789-English.pdf"      # the text of 1986
# the corners (x, y) of the colours in the rules: R48 2.29, COLREG annex I 7
R48_COLOURS = {
    "white": ((0.310, 0.348), (0.453, 0.440), (0.500, 0.440), (0.500, 0.382), (0.443, 0.382), (0.310, 0.283)),
    "amber": ((0.545, 0.425), (0.560, 0.440), (0.609, 0.390), (0.597, 0.390)),
    "red": ((0.645, 0.335), (0.665, 0.335), (0.735, 0.265), (0.721, 0.259)),
}
COLREG_COLOURS = {
    "white": ((0.525, 0.382), (0.525, 0.440), (0.452, 0.440), (0.310, 0.348), (0.310, 0.283), (0.443, 0.382)),
    "green": ((0.028, 0.385), (0.009, 0.723), (0.300, 0.511), (0.203, 0.356)),
    "red": ((0.680, 0.320), (0.660, 0.320), (0.735, 0.265), (0.721, 0.259)),
    "yellow": ((0.612, 0.382), (0.618, 0.382), (0.575, 0.425), (0.575, 0.406)),
}


@dataclass(frozen=True)
class Beam:
    """The real light of a lamp. Angles in degrees: half its width and height, how far its middle points up."""
    candela: float
    half_w: float = 60.0
    half_h: float = 60.0
    tilt: float = 0.0
    edge: float = 0.35              # soft edge, share of the cone
    size: float = 0.05              # m, the lamp's radius for soft shadows
    near: tuple | None = None       # a second, weak part: (share of the candela, half_w, half_h, tilt) – the road
    #                                 close to a headlamp (Normal and All)


@dataclass(frozen=True)
class Kind:
    id: str
    label: str
    function: str
    colour: tuple
    source: str                     # which rule says so
    group: str = "road"             # road | sea | work
    arc: tuple | None = None        # degrees (from, to), 0 = straight along the lamp, + to its right; None = in front
    blink: str = ""                 # "" | INDICATOR | BEACON
    beam: Beam | None = None
    rank: int = 3                   # real light: 1 also with Few, 2 with Normal, 3 only with All
    glow: float = 0.35              # m: the largest radius of the glow round it
    bright: float = 1.0             # how bright the lit lamp itself looks (1 = a tail lamp)
    lens: tuple | None = None       # colour of its glass; None = clear
    facing: float = 2.0             # how fast it gets weaker beside its direction (power of the cosine)
    retro: bool = False             # shines only when a light hits it


_K = (
    # -- road: UN Regulation 48; the paragraph of each kind
    # (a dipped beam is a bright flat core + a weak, higher part for the road just in front, both about as wide: Cycles'
    #  light tree puts the two in one group with the light of the first and the width of the widest – a second part 50
    #  degrees wide drew nearly all samples beside the vehicle, and the indicators' light there came out as grain)
    Kind("dipped", "Dipped beam", "low", WHITE, "R48 6.2", rank=1, glow=0.9, bright=5.0, facing=5.0,
         beam=Beam(45000, 22.0, 2.7, -2.45, 1.0, 0.03, (0.013, 25.0, 14.0, -8.0))),      # its edge: CUT_OFF below
    Kind("main", "Main beam", "high", WHITE, "R48 6.1", rank=1, glow=1.1, bright=7.0, facing=9.0,
         beam=Beam(75000, 12.0, 5.0, -0.8, 0.7, 0.045)),
    Kind("front_fog", "Front fog lamp", "fogf", WHITE, "R48 6.3", rank=2, glow=0.5, bright=3.5, facing=4.0,
         beam=Beam(3500, 50.0, 5.0, -6.0, 0.25, 0.04)),
    Kind("daytime", "Daytime running lamp", "drl", (0.97, 0.985, 1.0), "R48 6.19", glow=0.45, bright=4.5, facing=1.5),
    Kind("front_position", "Front position lamp", "pos", WHITE, "R48 6.9", glow=0.25, bright=1.8, facing=1.0),
    Kind("indicator", "Direction indicator", "left", AMBER, "R48 6.5 (hazard 6.6)", blink="INDICATOR", rank=2,
         glow=0.45, bright=2.2, lens=(0.95, 0.36, 0.03), facing=0.8,
         beam=Beam(250, 80.0, 80.0, 0.0, 0.9, 0.06)),
    Kind("stop", "Stop lamp", "stop", RED, "R48 6.7", rank=2, glow=0.5, bright=2.6, lens=(0.55, 0.010, 0.008),
         facing=1.0, beam=Beam(80, 80.0, 80.0, 0.0, 0.9, 0.06)),
    Kind("tail", "Rear position lamp", "pos", RED, "R48 6.10", glow=0.28, bright=1.0, lens=(0.55, 0.010, 0.008),
         facing=0.8, beam=Beam(30, 80.0, 80.0, 0.0, 0.9, 0.06)),
    Kind("rear_fog", "Rear fog lamp", "fogr", RED, "R48 6.11", rank=2, glow=0.6, bright=3.0,
         lens=(0.55, 0.010, 0.008), facing=1.5, beam=Beam(250, 70.0, 70.0, 0.0, 0.9, 0.06)),
    Kind("reversing", "Reversing lamp", "reverse", WHITE, "R48 6.4", rank=2, glow=0.45, bright=2.5, facing=1.5,
         beam=Beam(900, 60.0, 30.0, -12.0, 0.8, 0.05)),
    Kind("plate", "Number plate lamp", "pos", WHITE, "R48 6.8", glow=0.0, bright=1.6, facing=1.0,
         beam=Beam(12, 60.0, 60.0, 0.0, 0.6, 0.01)),
    Kind("side_marker", "Side marker lamp", "pos", AMBER, "R48 6.18", glow=0.2, bright=1.1,
         lens=(0.95, 0.36, 0.03), facing=0.8),
    Kind("outline_front", "End-outline marker, front", "pos", WHITE, "R48 6.13", glow=0.2, bright=1.4, facing=0.7),
    Kind("outline_rear", "End-outline marker, rear", "pos", RED, "R48 6.13", glow=0.2, bright=1.0,
         lens=(0.55, 0.010, 0.008), facing=0.7),
    Kind("reflector_white", "Front reflector", "pos", WHITE, "R48 6.16", retro=True, glow=0.0),
    Kind("reflector_amber", "Side reflector", "pos", AMBER, "R48 6.17", retro=True, glow=0.0),
    Kind("reflector_red", "Rear reflector", "pos", RED, "R48 6.14, 6.15", retro=True, glow=0.0),
    Kind("tape_white", "Contour tape, white", "pos", (0.9, 0.9, 0.88), "R48 6.21", retro=True, glow=0.0),
    Kind("tape_yellow", "Contour tape, yellow", "pos", YELLOW, "R48 6.21", retro=True, glow=0.0),
    Kind("tape_red", "Contour tape, red", "pos", RED, "R48 6.21", retro=True, glow=0.0),
    # -- work
    Kind("work", "Work light", "work", (0.97, 0.98, 1.0), "app: no rule on its colour used", "work", rank=1, glow=0.7,
         bright=5.0, facing=2.0, beam=Beam(5000, 50.0, 42.0, -22.0, 0.6, 0.06)),
    Kind("beacon", "Beacon", "beacon", AMBER, "R65 5.4, annexes 3 and 5", "work", blink="BEACON", rank=1, glow=0.8, bright=3.0,
         lens=(0.95, 0.36, 0.03), arc=(-180.0, 180.0), beam=Beam(1800, 16.0, 12.0, -4.0, 0.9, 0.04)),
    Kind("beacon_blue", "Blue light", "beacon", BLUE, "R65 5.4, annex 5; only on emergency vehicles", "work", blink="BEACON", rank=1, glow=1.0, bright=5.0,
         lens=(0.02, 0.12, 0.85), arc=(-180.0, 180.0), beam=Beam(1800, 16.0, 12.0, -4.0, 0.9, 0.04)),
    Kind("cab", "Cab light", "cab", WARM, "app", "work", rank=2, glow=0.0, bright=1.5, facing=0.5,
         beam=Beam(25, 80.0, 80.0, 0.0, 0.9, 0.08)),
    Kind("sign", "Destination sign", "pos", AMBER, "app: letters of light on a bus (0888b)", glow=0.1, bright=1.6, lens=(0.80, 0.30, 0.02), facing=0.5),
    Kind("sign_white", "Destination sign, white", "pos", WHITE, "app: letters of light on a bus (0888b)", glow=0.1, bright=1.6, facing=0.5),
    Kind("sign_green", "Destination sign, green", "pos", (0.25, 1.0, 0.10), "app: letters of light on a bus (0888b)", glow=0.1, bright=1.4, lens=(0.25, 0.75, 0.12), facing=0.5),
    Kind("saloon", "Passengers' light", "inside", WARM, "app", "work", rank=2, glow=0.0, bright=4.0, facing=0.5,
         beam=Beam(1000, 80.0, 80.0, 0.0, 0.9, 0.12)),
    # -- sea: COLREG
    Kind("masthead", "Masthead light", "mast", WHITE, "COLREG 21(a), 23(a)", "sea", (-112.5, 112.5), glow=1.4,
         bright=3.5),
    Kind("side_red", "Side light, port", "side", SEA_RED, "COLREG 21(b)", "sea", (-112.5, 0.0), glow=1.2, bright=2.2,
         lens=(0.55, 0.010, 0.008)),
    Kind("side_green", "Side light, starboard", "side", GREEN, "COLREG 21(b)", "sea", (0.0, 112.5), glow=1.2,
         bright=2.2, lens=(0.01, 0.42, 0.13)),
    Kind("stern", "Stern light", "stern", WHITE, "COLREG 21(c), 23(a)", "sea", (-67.5, 67.5), glow=1.2, bright=3.0),
    Kind("towing", "Towing light", "tow", AMBER, "COLREG 21(d), 24(a)", "sea", (-67.5, 67.5), glow=1.2, bright=2.5,
         lens=(0.95, 0.36, 0.03)),
    Kind("round_red", "All-round light, red", "ram", SEA_RED, "COLREG 21(e), 27", "sea", (-180.0, 180.0), glow=1.2,
         bright=2.2, lens=(0.55, 0.010, 0.008)),
    Kind("round_white", "All-round light, white", "anchor", WHITE, "COLREG 21(e), 30", "sea", (-180.0, 180.0),
         glow=1.2, bright=3.0),
    Kind("round_green", "All-round light, green", "ram", GREEN, "COLREG 21(e), 26", "sea", (-180.0, 180.0), glow=1.2,
         bright=2.2, lens=(0.01, 0.42, 0.13)),
    Kind("deck_flood", "Deck floodlight", "deck", (1.0, 0.92, 0.80), "app", "sea", rank=1, glow=1.0, bright=5.0,
         facing=2.0, beam=Beam(12000, 55.0, 45.0, -35.0, 0.6, 0.15)),
    Kind("search", "Search light", "search", WHITE, "app", "sea", rank=1, glow=1.6, bright=7.0, facing=12.0,
         beam=Beam(250000, 2.6, 2.6, 0.0, 0.35, 0.12)),
    Kind("window", "Lit window", "window", WARM, "app", "sea", glow=0.0, bright=0.8, facing=0.3),
    # -- inside a car people ride in (task 0905d1): bright enough to light the room under it by itself, no light of its own to count
    Kind("inside", "Light inside", "pos", (1.0, 0.86, 0.68), "app", glow=0.0, bright=9.0, facing=0.3),
    Kind("train_sign", "Lit letters on a train", "pos", (1.0, 0.36, 0.04), "app", glow=0.0, bright=1.6, facing=1.0),
)
# Same blue optic, independent switch on the ambulance.
_K = (*_K, replace(next(k for k in _K if k.id == "beacon_blue"), id="ambulance_blue", function="blue"))
KINDS = {k.id: k for k in _K}
ALL_DAY = ("inside", "train_sign")          # a train's: by day too as long as its state asks for the small lamps, not from dusk (task 0905d2)
CUT_OFF = (-0.010, -0.015)      # R48 6.2.6.1.2: how far a dipped beam's edge falls per metre (headlamps below 0.8 m)

# R48: where a kind may sit on a road vehicle (mm): (lowest edge, highest edge above the ground, the outer edge at most
# this far from the vehicle's side, the two at least this far apart); None = the rule asks nothing. The higher limits
# the rule allows where the bodywork leaves no other place are not here: ``places`` then only says so.
PLACE = {
    "dipped": (500, 1200, 400, 600), "front_fog": (250, 1200, 400, None), "reversing": (250, 1200, None, None),
    "indicator": (350, 1500, 400, 600), "stop": (350, 1500, None, 600), "front_position": (250, 1500, 400, 600),
    "tail": (350, 1500, 400, 600), "rear_fog": (250, 1000, None, None), "outline_front": (None, None, 400, None),
    "outline_rear": (None, None, 400, None), "reflector_red": (250, 900, 400, 600),
    "reflector_white": (250, 900, 400, 600), "reflector_amber": (250, 900, None, None),
    "side_marker": (250, 1500, None, None), "daytime": (250, 1500, None, 600),
}


@dataclass(frozen=True)
class Lamp:
    """One lamp of a model. ``at`` / ``aim`` in the model's coordinates (metres, z up); ``w`` x ``h`` its glass."""
    name: str                       # its own name in the model: "dipped.L"
    kind: str
    at: tuple
    aim: tuple = (1.0, 0.0, 0.0)
    w: float = 0.12
    h: float = 0.12
    function: str = ""              # "" = the kind's
    colour: tuple | None = None     # None = the kind's
    round: bool = True
    power: float = 1.0              # x the kind's beam
    ahead: float = 0.0              # m its real light stands before the glass at least: two headlamps shine as one light
    #                                 between them, which must not stand inside a curved nose (task 0836b)

    @property
    def spec(self) -> Kind:
        return KINDS[self.kind]

    @property
    def fn(self) -> str:
        return self.function or self.spec.function

    @property
    def tint(self) -> tuple:
        return tuple(self.colour or self.spec.colour)

    @property
    def radius(self) -> float:
        """Half its smaller size: a strip is as bright all along."""
        return 0.5 * min(self.w, self.h)

    @property
    def strip(self) -> float:
        """How far a strip's middle line reaches each way (m): + to its sides, − up and down."""
        return 0.5 * (self.w - self.h)

    @property
    def depth(self) -> float:
        """How deep ``shape`` makes the bowl behind the glass."""
        return 0.55 * min(self.w, self.h)


def check(lamps) -> list[str]:
    """What is wrong with a model's lamps, in plain words ([] = nothing)."""
    out, seen = [], set()
    if len(lamps) > MAX_LAMPS:
        out.append(f"{len(lamps)} lamps in one mesh: at most {MAX_LAMPS}")
    for p in lamps:
        if p.name in seen:
            out.append(f"two lamps are called '{p.name}'")
        seen.add(p.name)
        if ":" in p.name:
            out.append(f"lamp '{p.name}': no ':' in a name")
        if p.kind not in KINDS:
            out.append(f"lamp '{p.name}': no kind '{p.kind}'")
            continue
        k = p.spec
        if p.fn not in FUNCTIONS:
            out.append(f"lamp '{p.name}': no function '{p.fn}'")
        if math.hypot(*p.aim) < 1e-6:
            out.append(f"lamp '{p.name}' shines nowhere (aim 0, 0, 0)")
        elif k.arc is not None and math.hypot(p.aim[0], p.aim[1]) < 1e-3:
            out.append(f"lamp '{p.name}' has an arc: its aim is the ship's own direction, not straight up or down")
        if min(p.w, p.h) <= 0.0:
            out.append(f"lamp '{p.name}' has no size")
    return out


def places(lamps, half_width: float) -> list[str]:
    """Where a road vehicle's lamps sit outside :data:`PLACE`, in plain words ([] = all as R48 asks). ``at`` with z = 0
    on the road and y = 0 in the middle; ``half_width`` of the vehicle (m). A hint for whoever draws it, no approval."""
    out = []
    for p in lamps:
        if p.kind not in PLACE:
            continue
        lo, hi, side, apart = PLACE[p.kind]
        across = abs(frame(p.aim)[1][1]) * 0.5 * p.w              # half its width across the vehicle
        z0, z1 = 1000.0 * (p.at[2] - 0.5 * p.h), 1000.0 * (p.at[2] + 0.5 * p.h)
        if lo is not None and z0 < lo - 0.5:
            out.append(f"{p.name}: {z0:.0f} mm above the road, at least {lo}")
        if hi is not None and z1 > hi + 0.5:
            out.append(f"{p.name}: up to {z1:.0f} mm above the road, at most {hi}")
        if abs(p.aim[1]) > 0.7 * math.hypot(*p.aim) or abs(p.at[1]) < 0.02:
            continue                                                # at the side, or one in the middle
        gap, inner = 1000.0 * (half_width - abs(p.at[1]) - across), 2000.0 * (abs(p.at[1]) - across)
        if side is not None and gap > side + 0.5:
            out.append(f"{p.name}: {gap:.0f} mm from the vehicle's side, at most {side}")
        if apart is not None and inner < apart - 0.5:
            out.append(f"{p.name}: {inner:.0f} mm from the one on the other side, at least {apart}")
    return out


def on_surface(p: Lamp) -> Lamp:
    """The lamp standing on a flat face at ``p.at`` instead of sunk into it (a model without a hole for the bowl)."""
    if p.spec.arc is not None:
        return replace(p, at=(p.at[0], p.at[1], p.at[2] + 0.5 * p.h))
    if p.spec.retro or p.spec.id == "window":
        return p
    x = frame(p.aim)[0]
    return replace(p, at=tuple(p.at[a] + x[a] * (p.depth + 0.004) for a in range(3)))


def mirrored(p: Lamp) -> Lamp:
    """The lamp on the other side (y → −y): 'dipped.L' → 'dipped.R', left indicators → right, red side light → green."""
    swap = {"left": "right", "right": "left"}
    name = p.name[:-2] + {".L": ".R", ".R": ".L"}[p.name[-2:]] if p.name[-2:] in (".L", ".R") else p.name + ".R"
    kind = {"side_red": "side_green", "side_green": "side_red"}.get(p.kind, p.kind)
    fn = swap.get(p.fn, p.function)
    return replace(p, name=name, kind=kind, function=fn, at=(p.at[0], -p.at[1], p.at[2]),
                   aim=(p.aim[0], -p.aim[1], p.aim[2]))


# ---------------------------------------------------------------------------
# where a lamp is seen from
# ---------------------------------------------------------------------------

ARC_EDGE = 2.5                  # degrees over which a light at sea fades at the end of its arc


def frame(aim) -> tuple[tuple, tuple, tuple]:
    """(along, left, up) of a lamp that shines along ``aim``."""
    n = math.sqrt(sum(c * c for c in aim))
    x = tuple(c / n for c in aim)
    flat = math.hypot(x[0], x[1])
    y = (-x[1] / flat, x[0] / flat, 0.0) if flat > 1e-6 else (0.0, 1.0, 0.0)
    z = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
    return x, y, z


def bearing(aim, to) -> float:
    """Degrees from the lamp's direction to the direction ``to`` (towards the viewer), + to the right, seen from
    above."""
    r = math.degrees(math.atan2(aim[1], aim[0]) - math.atan2(to[1], to[0]))
    return (r + 180.0) % 360.0 - 180.0


def seen(kind: str, aim, to) -> float:
    """0 … 1: how much of a lit lamp is seen from the direction ``to`` (from the lamp to the viewer)."""
    k = KINDS[kind]
    n = math.sqrt(sum(c * c for c in to))
    if k.arc is None:
        x = frame(aim)[0]
        c = max(sum(a * b for a, b in zip(x, to)) / n, 0.0)
        return c ** k.facing
    if k.arc[1] - k.arc[0] >= 360.0:
        return 1.0
    b, mid, half = bearing(aim, to), (k.arc[0] + k.arc[1]) / 2.0, (k.arc[1] - k.arc[0]) / 2.0
    return 1.0 - smoothstep(half, half + ARC_EDGE, abs(b - mid))


# ---------------------------------------------------------------------------
# real light: which lamps get it
# ---------------------------------------------------------------------------

# setting: (highest rank, distance from the camera (m) within which a lamp really lights, a pair of headlamps is one)
REAL = {"FEW": (1, 60.0, True), "NORMAL": (2, 150.0, True), "ALL": (3, 1.0e6, False)}
REAL_ORDER = ("FEW", "NORMAL", "ALL")
REAL_NUMBER = {"FEW": 1, "NORMAL": 2, "ALL": 3}
RANK_REACH = {1: 1.0, 2: 0.35, 3: 0.35}     # x that distance: small lamps light nothing worth it from afar


@dataclass
class Real:
    """One real light: the lamps it stands for (indices), its place, direction, beam and reach."""
    lamps: list
    at: tuple
    aim: tuple
    beam: Beam
    colour: tuple
    function: str
    blink: str
    reach: float
    kind: str
    power: float = 1.0
    cone: bool = True               # it may show as a beam in fog, mist and rain


def real_lights(lamps, setting: str = "NORMAL") -> list[Real]:
    """The real lights for a model's lamps at a setting. Lamps of one kind and function that shine the same way
    become one light (Few and Normal): two headlamps 1.5 m apart light the road as one from a few metres on."""
    top, reach, pair = REAL[setting]
    out: list[Real] = []
    groups: dict = {}
    for i, p in enumerate(lamps):
        k = p.spec
        if k.beam is None or k.retro or k.rank > top:
            continue
        x = frame(p.aim)[0]
        key = (p.kind, p.fn, p.tint, tuple(round(c, 1) for c in x)) if pair and k.blink != "BEACON" \
            and k.id not in ("work", "deck_flood", "search", "saloon") else (i,)
        groups.setdefault(key, []).append(i)
    for idx in groups.values():
        ps = [lamps[i] for i in idx]
        k, n = ps[0].spec, len(ps)
        out.append(Real(list(idx), tuple(sum(p.at[a] for p in ps) / n for a in range(3)),
                        tuple(sum(frame(p.aim)[0][a] for p in ps) / n for a in range(3)), k.beam, ps[0].tint,
                        ps[0].fn, k.blink, reach * (1.0 if setting == "ALL" else RANK_REACH[k.rank]), k.id,
                        sum(p.power for p in ps)))
        if k.beam.near and setting != "FEW":
            share, w, h, tilt = k.beam.near
            out.append(replace(out[-1], beam=replace(k.beam, candela=k.beam.candela * share, half_w=w, half_h=h, tilt=tilt,
                                                     edge=1.0, near=None), reach=out[-1].reach * RANK_REACH[2]
                               if setting != "ALL" else reach, cone=False))
    return out


# ---------------------------------------------------------------------------
# shapes: a whole lamp for a model that has none of its own
# ---------------------------------------------------------------------------

ROLES = ("housing", "reflector", "source", "lens", "face")
LEVELS = ("near", "light", "far")


def key(lamp: str, role: str) -> str:
    """The name of a lamp's faces: 'dipped.L:source'."""
    if role not in ROLES:
        raise ValueError(f"no lamp role '{role}': one of {', '.join(ROLES)}")
    return f"{lamp}:{role}"


def _outline(w: float, h: float, round_: bool, n: int) -> list:
    """The rim of a lamp's glass (y, z), anticlockwise seen from the front: an ellipse or a rounded rectangle."""
    if round_:
        return [(0.5 * w * math.cos(2 * math.pi * i / n), 0.5 * h * math.sin(2 * math.pi * i / n)) for i in range(n)]
    r, q, out = 0.22 * min(w, h), max(n // 4, 1), []
    for cy, cz, a0 in ((1, 1, 0.0), (-1, 1, 90.0), (-1, -1, 180.0), (1, -1, 270.0)):
        for i in range(q):
            a = math.radians(a0 + (90.0 * i / (q - 1) if q > 1 else 45.0))
            out.append((cy * (0.5 * w - r) + r * math.cos(a), cz * (0.5 * h - r) + r * math.sin(a)))
    return out


def shape(p: Lamp, level: str = "near") -> tuple[list, list, list]:
    """(points, faces, keys) of a complete lamp in the model's coordinates: housing, reflector, source and lens
    (near), housing and one face (light), one face of two triangles (far). A lamp seen all round is a small drum."""
    k = p.spec
    X, Y, Z = frame(p.aim)
    pts, faces, keys = [], [], []

    def add(ring_or_pts) -> int:
        n0 = len(pts)
        for x, y, z in ring_or_pts:
            pts.append(tuple(p.at[a] + X[a] * x + Y[a] * y + Z[a] * z for a in range(3)))
        return n0

    def face(ids, role):
        faces.append(tuple(ids))
        keys.append(key(p.name, role))

    def band(a, b, n, role):
        for i in range(n):
            j = (i + 1) % n
            face((a + i, a + j, b + j, b + i), role)

    if k.arc is not None:                            # a drum (beacon, navigation light): dome over a foot
        n = {"near": 20, "light": 8, "far": 4}[level]
        r, h = 0.5 * p.w, p.h

        def ring(rad, z):
            return add([(rad * math.cos(2 * math.pi * i / n), rad * math.sin(2 * math.pi * i / n), z)
                        for i in range(n)])
        lens = "lens" if level == "near" else "face"
        foot, a = ring(1.08 * r, -0.5 * h), ring(1.08 * r, -0.28 * h)
        band(foot, a, n, "housing")
        face(range(foot + n - 1, foot - 1, -1), "housing")
        b = ring(r, -0.28 * h)
        band(a, b, n, "housing")
        c, d = ring(0.95 * r, 0.32 * h), ring(0.62 * r, 0.5 * h)
        top = "housing" if k.group == "sea" else lens
        band(b, c, n, lens)
        band(c, d, n, top)
        face(range(d, d + n), top)
        if level == "near":
            s0, s1 = ring(0.22 * r, -0.26 * h), ring(0.22 * r, 0.22 * h)
            band(s0, s1, n, "source")
            face(range(s1, s1 + n), "source")
        return pts, faces, keys

    n = {"near": 24, "light": 12, "far": 4}[level]
    rim = _outline(p.w, p.h, p.round and level != "far", n)
    n = len(rim)
    if level == "far" or k.retro or k.id == "window":
        a = add([(0.004, y, z) for y, z in rim])
        face(range(a, a + n), "face")
        return pts, faces, keys
    depth = p.depth
    if level == "light":
        a, b = add([(-1.02 * depth, 1.06 * y, 1.06 * z) for y, z in rim]), add([(0.006, y, z) for y, z in rim])
        band(a, b, n, "housing")
        face(range(b, b + n), "face")
        return pts, faces, keys
    # near: a rim, a bowl behind the glass, the light source in it, a glass that bulges a little
    out, front = add([(-1.02 * depth, 1.10 * y, 1.10 * z) for y, z in rim]), \
        add([(0.010, 1.07 * y, 1.07 * z) for y, z in rim])
    band(out, front, n, "housing")
    edge = add([(0.008, y, z) for y, z in rim])
    band(front, edge, n, "housing")
    prev = edge
    for f in (0.86, 0.62, 0.34, 0.14):
        cur = add([(-depth * (1.0 - f * f), f * y, f * z) for y, z in rim])
        band(prev, cur, n, "reflector")
        prev = cur
    face(range(prev, prev + n), "reflector")
    lo, sh = (0.86, 0.34) if max(p.w, p.h) > 2.5 * min(p.w, p.h) else (0.17, 0.17)     # a light guide, or a bulb
    fy, fz = (lo, sh) if p.w > p.h else (sh, lo)
    s = add([(-0.80 * depth, fy * y, fz * z) for y, z in rim])
    s2 = add([(-0.42 * depth, 0.92 * fy * y, 0.92 * fz * z) for y, z in rim])
    band(s, s2, n, "source")
    face(range(s2, s2 + n), "source")
    prev = edge
    bulge = 0.10 * min(p.w, p.h)
    for f in (0.7, 0.35):
        cur = add([(0.008 + bulge * (1.0 - f * f), f * y, f * z) for y, z in rim])
        band(prev, cur, n, "lens")
        prev = cur
    face(range(prev, prev + n), "lens")
    return pts, faces, keys


def glow_shape(p: Lamp) -> tuple[list, list]:
    """(points, triangles) of the thin tent (4 triangles) or, for a lamp seen all round, the ball (8) on which the
    glow is drawn. Where a point of it lies does not matter: the material works out how far the line of sight passes
    from the lamp."""
    r = p.spec.glow
    if r <= 0.0 or p.spec.retro:
        return [], []
    X, Y, Z = frame(p.aim)
    if p.spec.arc is not None:
        loc = [(r * 1.5, 0, 0), (0, r * 1.5, 0), (-r * 1.5, 0, 0), (0, -r * 1.5, 0), (0, 0, r * 1.5), (0, 0, -r * 1.5)]
        tri = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4), (1, 0, 5), (2, 1, 5), (3, 2, 5), (0, 3, 5)]
    else:
        q = r * 1.42
        loc = [(0.03, q, 0), (0.03, 0, q), (0.03, -q, 0), (0.03, 0, -q), (0.03 + 0.35 * r, 0, 0)]
        tri = [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)]
    return [tuple(p.at[a] + X[a] * x + Y[a] * y + Z[a] * z for a in range(3)) for x, y, z in loc], tri


# ---------------------------------------------------------------------------
# lamps set by hand
# ---------------------------------------------------------------------------

def masks(numbers) -> list[float]:
    """Lamp numbers (0 …) as three whole numbers of 24 bits, as an object keeps them."""
    out = [0, 0, 0]
    for n in numbers:
        if not 0 <= n < MAX_LAMPS:
            raise ValueError(f"lamp {n}: 0 to {MAX_LAMPS - 1}")
        out[n // BITS] |= 1 << (n % BITS)
    return [float(v) for v in out]


def unmask(values) -> set:
    return {i * BITS + b for i, v in enumerate(values) for b in range(BITS) if (int(v) >> b) & 1}
