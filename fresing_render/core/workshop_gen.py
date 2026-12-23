"""The workshop generator (task 0860a): a kind, a size and a number -> an ordinary workshop of ``core/workshop.py``. Pure
Python, no Blender. Hand-over note for the parts that build on it: ``tasks/0860/GEN-API.md``.

    made = make("machine", "M", 217, fixed={"eaves": 6.0, "doors": 2, "front": "gable"})
    made.ws            the workshop: the same settings a hand-drawn one holds – every one can be changed afterwards
    made.left_out      what was wanted and does not fit, and why (``Left``: code, sentence)
    made.spot          the free floor for the user's machine

    again(ws)                    the next number, with everything the user fixed – where the old hall stood
    again(ws, "looks")           other looks on the workshop as it is now, changes by hand included
    again(ws, "things")          other loose things inside
    changed(ws)                  what was changed by hand since: {"shape", "looks", "things"} (empty = nothing)

**The same number gives the same workshop**, on every PC and in every later version:

* the numbers come from ``Rng`` (SplitMix64 seeded by FNV-1a: whole-number arithmetic, nothing of Python's ``random``),
  one stream per group, so a wish of the user (``fixed``) or a later rule in one group does not move the others;
* nothing here asks the core whether something fits: every rule below stands on its own arithmetic. ``workshop.check``,
  the cranes' and the doors' checks prove in the tests that it is right (``tests/test_workshop_gen.py``: thousands of
  numbers, no problem), but a check that becomes stricter one day cannot make another workshop of an old number;
* the version of the rules is kept with the workshop (``RULES``); a better rule is a new version beside the old one.

**What is kept** (choices only): ``ws.more["generated"]`` = ``{"rules", "kind", "size", "detail", "seed", "looks",
"things", "fixed"}`` – ``seed`` the workshop's number, ``looks`` / ``things`` their own numbers after an Again of only
those – and the loose things in ``ws.more["things"]``. What was changed by hand is worked out by making the number again.

The frame: x along the hall (the ridge), y across, the corner A at (0, 0); metres.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field

from . import workshop as W
from . import workshop_kinds as K
from . import workshop_sets as WS
from .workshop_kinds import RULES

KEY = "generated"
THINGS_KEY = "things"
DETAILS = ("simple", "full")
WHAT = ("everything", "looks", "things")
NUMBERS = (0, 999999)              # what a number may be


# ----------------------------------------------------------------------------------------------------------------------
# the random numbers
# ----------------------------------------------------------------------------------------------------------------------

M64 = (1 << 64) - 1


def fnv1a(text: str) -> int:
    h = 0xCBF29CE484222325
    for b in text.encode("utf-8"):
        h = ((h ^ b) * 0x100000001B3) & M64
    return h


class Rng:
    """SplitMix64 from the text "<number>/<stream>". Never change what a method returns: old numbers stand on it."""

    def __init__(self, number, stream: str = ""):
        self.s = fnv1a(f"{number}/{stream}")

    def bits(self) -> int:
        self.s = (self.s + 0x9E3779B97F4A7C15) & M64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def u(self) -> float:
        """0 <= u < 1, 53 bits: the same float everywhere."""
        return (self.bits() >> 11) / float(1 << 53)

    def below(self, n: int) -> int:
        return min(n - 1, int(self.u() * n)) if n > 0 else 0

    def between(self, a: float, b: float) -> float:
        return a + (b - a) * self.u()

    def stepped(self, a: float, b: float, step: float) -> float:
        n = max(0, int(math.floor((b - a) / step + 1e-6)))
        return round(a + step * self.below(n + 1), 6)

    def pick(self, items):
        items = tuple(items)
        return items[self.below(len(items))]

    def weighted(self, pairs):
        pairs = tuple(pairs)
        x = self.u() * sum(w for _i, w in pairs)
        for item, w in pairs:
            x -= w
            if x < 0:
                return item
        return pairs[-1][0]

    def chance(self, p: float) -> bool:
        return self.u() < p


def _list(v) -> list:
    return v if isinstance(v, list) else []


def r3(x: float) -> float:
    return round(float(x), 3) + 0.0


# ----------------------------------------------------------------------------------------------------------------------
# what the user can fix
# ----------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Wish:
    key: str
    words: str
    what: str                      # "distance", "angle", "count", "tick", "choice", "crane" (a tick or tonnes)
    lo: float = 0.0
    hi: float = 0.0
    choices: tuple = ()            # (id, words)
    tip: str = ""


WISHES = (
    Wish("length", "Length", "distance", tip="Between the middles of the end walls."),
    Wish("width", "Width", "distance", tip="Between the middles of the long walls."),
    Wish("eaves", "Eaves height", "distance", tip="From the floor to where the roof starts."),
    Wish("roof", "Roof", "choice", choices=(("flat", "Flat"), ("pitched", "Pitched"), ("mono", "One slope"),
                                            ("sawtooth", "Saw-tooth")), tip="The roof's shape."),
    Wish("pitch", "Roof angle", "angle", 2.0, 45.0, tip="How steep the roof is."),
    Wish("roof_lights", "Roof lights", "count", 0, 3, tip="Strips of roof light on each slope."),
    Wish("front", "Big doors in", "choice", choices=(("gable", "The end"), ("side", "The long side")),
         tip="Which wall the big doors are in."),
    Wish("doors", "Big doors", "count", tip="How many big doors."),
    Wish("door_width", "Door width", "distance", tip="How wide a big door is."),
    Wish("door_height", "Door height", "distance", tip="How high a big door is."),
    Wish("windows", "Windows", "choice", choices=(("none", "None"), ("low", "At eye height"), ("high", "Under the roof")),
         tip="Where the hall's windows are."),
    Wish("crane", "Overhead crane", "crane", 1.0, 50.0, tip="None, one, or how much it lifts."),
    Wish("mezzanine", "Mezzanine", "tick", tip="A deck with a stair at the back of the hall."),
    Wish("annex", "Offices", "tick", tip="A lower part with offices at the far end."),
    Wish("looks", "Looks", "choice", choices=tuple((s.id, s.words) for s in WS.SETS), tip="The set of looks."),
)
WISH = {w.key: w for w in WISHES}


@dataclass(frozen=True)
class Left:
    """Something that was wanted and is not (or not quite) there."""
    code: str                      # crane, crane_smaller, mezzanine, annex, door, door_size, eaves, length …
    text: str                      # a sentence; ``{name}`` = a value
    values: dict = field(default_factory=dict)        # name -> (value, "distance" | "angle" | "count" | "tonnes")
    asked: bool = False            # the user asked for it (``fixed``), not the dice

    def sentence(self, show=None) -> str:
        def put(v, what):
            if show is not None and what in ("distance", "angle"):
                return show(v, what)
            return {"distance": f"{v:.2f} m", "angle": f"{v:.0f}°", "tonnes": f"{v:g} t"}.get(what, f"{v:g}")
        return self.text.format(**{k: put(*v) for k, v in self.values.items()})


@dataclass
class Made:
    ws: W.Workshop
    left_out: list
    spot: dict                     # {"x", "y", "length", "width", "height"}: free floor for the user's machine


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and -1e12 < v < 1e12


def wishes(kind: str, fixed: dict | None, rules: int = RULES) -> tuple:
    """(what the user fixed with every value one this kind takes, [``Left``] what had to be changed for that). An unknown
    name or a value of the wrong sort is refused in words."""
    T = K.table(rules)[kind]
    out, said = {}, []
    if fixed is not None and not isinstance(fixed, dict):
        raise W.WorkshopError("What is fixed is a list of settings with their values.")
    for key in WISH:                                       # (in one order, whatever the dict's)
        v = (fixed or {}).get(key)
        if v is None:
            continue
        w = WISH[key]
        if w.what == "choice":
            if v not in [c for c, _t in w.choices]:
                raise W.WorkshopError(f"{w.words}: that is not one of its choices.")
        elif w.what == "tick" or (w.what == "crane" and isinstance(v, bool)):
            if not isinstance(v, bool):
                raise W.WorkshopError(f"{w.words}: yes or no.")
        elif not _is_num(v):
            raise W.WorkshopError(f"{w.words}: a number, please.")
        elif w.what == "count" and v != int(v):
            raise W.WorkshopError(f"{w.words}: a whole number, please.")
        else:
            lo, hi = T["limits"].get(key, (w.lo, w.hi))
            v = int(round(min(max(v, lo), hi))) if w.what == "count" else r3(min(max(float(v), lo), hi))
            if abs(v - fixed[key]) > 1e-3:
                what = {"count": "count", "crane": "tonnes"}.get(w.what, w.what)
                said.append(Left(key, f"{w.words}: a {T['words'].lower()} takes {{lo}} to {{hi}} – {{now}} is used.",
                                 {"lo": (lo, what), "hi": (hi, what), "now": (v, what)}, True))
        out[key] = v
    unknown = [k for k in (fixed or {}) if k not in WISH]
    if unknown:
        raise W.WorkshopError(f"\"{W._q(str(unknown[0]))}\" is nothing a workshop can be asked to keep.")
    return out, said


# ----------------------------------------------------------------------------------------------------------------------
# version 1 of the rules. Frozen since it is on main: see tasks/0860/GEN-API.md before changing a line down to "end of
# version 1"
# ----------------------------------------------------------------------------------------------------------------------

CLEAR = 0.6                        # wall between two openings, and from a wall's end to an opening (a shed: 0.25)
BESIDE = 0.30                      # from a column's flange to an opening: the frame, a leaf's gear
STRIP = 2.7                        # the hallway of a two-storey annex: the stair and the way to the doors
RAIL_MOST = 28.8                   # the highest rail that is asked for (the crane takes 30)
CRANE_SPAN = 35.0                  # the widest crane there is (rail to rail)


def _column(eaves: float) -> tuple:
    return next(row for row in K.COLUMNS if eaves <= row[0] + 1e-9)


def _gear(kind: str, h: float) -> float:
    """What a big door needs above its opening: the roll of a roller door, the bend of a sectional door's tracks."""
    if kind == "roller":
        return 0.20 + 2.0 * math.sqrt(0.0083 + 0.022 * (h + 0.15) / math.pi)
    if kind == "sectional":
        return 0.57 if h <= 5.0 else 0.69
    return 0.12


def _crane_up(cap: float, span: float, girders: int) -> float:
    """At least as much as a crane stands above its rail."""
    return 1.2 + 0.035 * span + 0.03 * cap if girders == 1 else 1.5 + 0.025 * span + 0.025 * cap


def _crane_down(cap: float, girders: int) -> float:
    """At least as much as a crane and its runway beams hang below the rail."""
    return 0.5 + 0.05 * cap if girders == 1 else 0.6 + 0.01 * cap


def _steel(roof: str, width: float, bay) -> str:
    if bay is None:
        return "none"
    if roof == "sawtooth" or width > 36.0:
        return "trusses"
    return "rafters"


def _steel_drop(roof: str, steel: str, width: float) -> float:
    """How far the roof's steel comes down under the eaves at the walls."""
    if steel == "none":
        return 0.02
    if steel == "rafters":
        return 0.22 + min(max(width / 45.0, 0.24), 0.90) / math.cos(math.radians(8.0))
    return 0.22 + min(max(width / (12.0 if roof in ("flat", "mono") else 24.0), 0.6), 3.0)


class _Side:
    """One wall's free length. ``at`` runs from the wall's corner ``a``."""

    def __init__(self, wid: str, length: float, end: float):
        self.wid, self.length = wid, length
        self.lo, self.hi = end, length - end
        self.taken: list = []                  # (s0, s1, z0, z1)
        self.columns: list = []                # nothing stands across these
        self.no_doors: list = []               # … and no door there (a mezzanine's posts and stair)

    def fits(self, at, w, z0, z1, door: bool, gap: float = CLEAR) -> bool:
        s0, s1 = at - w / 2, at + w / 2
        if s0 < self.lo - 1e-6 or s1 > self.hi + 1e-6:
            return False
        if any(s1 > a and s0 < b for a, b in self.columns):
            return False
        if door and any(s1 > a and s0 < b for a, b in self.no_doors):
            return False
        return not any(s1 + gap > a + 1e-6 and s0 - gap < b - 1e-6 and z1 + gap > c and z0 - gap < d
                       for a, b, c, d in self.taken)

    def near(self, target, w, h, door: bool = True, gap: float = CLEAR, far: float = 1e9):
        """The free place nearest to ``target`` (steps of 0.25 m), or None."""
        for k in range(int(self.length / 0.25) + 2):
            if 0.25 * k > far + 1e-9:
                return None
            for at in ((target,) if k == 0 else (target + 0.25 * k, target - 0.25 * k)):
                if self.fits(at, w, 0.0, h, door, gap):
                    return at
        return None

    def put(self, ws, at, w, h, sill, kind) -> None:
        self.taken.append((at - w / 2, at + w / 2, sill, sill + h))
        ws.openings.append(W.Opening(f"o{len(ws.openings) + 1}", self.wid, r3(at), r3(w), r3(h), r3(sill), kind))


def _draw_1(T: dict, size: str, n) -> dict:
    """Every throw of the dice of the shape, always all of them and always in this order: what the user fixes never
    moves another throw."""
    d = {}
    r = Rng(n, "size")
    a, b = T["size"][size]
    if T["bay"] is None:
        d["length"] = r.stepped(a * 0.9, a * 1.15, T["module"])
        d["width"] = r.stepped(b * 0.9, b * 1.1, T["module"])
    else:
        d["length"] = T["bay"] * max(2, a + r.pick((-1, 0, 0, 1, 1) if a > 3 else (0, 0, 1)))
        d["width"] = r.stepped(math.ceil(b * 0.92 / T["module"]) * T["module"], b * 1.08, T["module"])
    d["eaves"] = r.stepped(*T["eaves"][size], 0.1)
    r = Rng(n, "roof")
    roof, lo, hi = r.weighted(T["roofs"])
    d["roof"] = roof
    d["pitches"] = {k: r.stepped(p, q, 0.5) for k, p, q in
                    (("pitched", 5.0, 9.0) if T["bay"] else ("pitched", 18.0, 30.0), ("mono", 4.0, 8.0),
                     ("sawtooth", 20.0, 27.0))}
    own = r.stepped(lo, hi, 0.5) if hi > lo else 0.0
    if own:
        d["pitches"][roof] = own
    d["lights"] = r.chance(T["lights"])
    d["flip"] = r.chance(0.5)
    r = Rng(n, "annex")
    d["annex"], d["annex_u"], d["annex_two"] = r.chance(T["annex"]), r.u(), r.chance(0.7)
    d["annex_share"], d["annex_door"] = r.pick((1.0, 1.0, 0.4, 0.5, 0.6)), r.pick((0.25, 0.5, 0.7))
    d["annex_high"] = r.pick((3.2, 3.4, 3.6))
    r = Rng(n, "doors")
    d["front"] = r.weighted(T["front"])
    lo, hi = T["doors"]
    d["doors"] = lo + r.below(min(hi, 3) - lo + 1)
    d["share"], d["door_bays"] = r.u(), [r.u() for _ in range(6)]
    d["door_wide"], d["door_at"] = r.pick((-0.5, 0.0, 0.0, 0.5)), r.u()
    d["hand"], d["personnel"] = r.pick((-1.0, 1.0)), T["personnel"][0] + r.below(T["personnel"][1] - T["personnel"][0] + 1)
    r = Rng(n, "windows")
    d["win_style"], d["win_rows"] = r.weighted((("wide", 3), ("pair", 2), ("single", 2))), r.weighted(
        (("all", 5), ("second", 2), ("far", 1)))
    d["win_u"] = r.u()
    r = Rng(n, "mezz")
    d["mezz"], d["deck"] = r.chance(T["mezz"][size]), r.stepped(3.0, 4.0, 0.2)
    d["mezz_deep"], d["mezz_bays"] = r.stepped(4.0, 7.0, 0.5), r.pick((2, 2, 3))
    r = Rng(n, "crane")
    chance, caps, most = T["crane"][size]
    d["crane"], u = r.chance(chance), r.u()
    d["cap"] = caps[min(len(caps) - 1, int(u * len(caps)))] if caps else 0.0
    d["cranes"] = 1 + r.below(most) if most > 1 else 1
    r = Rng(n, "marks")
    d["walkway"], d["hatch"] = r.chance(0.75), r.chance(0.5)
    return d


def _shape_1(kind: str, size: str, n, fixed: dict, name: str = "") -> tuple:
    """The building of version 1: (the workshop without looks and things, what was left out)."""
    T = K.table(1)[kind]
    d = _draw_1(T, size, n)
    left: list = []
    shed = T["bay"] is None
    t = T["wall"]
    L, B = r3(fixed.get("length", d["length"])), r3(fixed.get("width", d["width"]))
    bays = 0 if shed else max(1, int(round(L / T["bay"])))
    bay = None if shed else L / bays
    roof = fixed.get("roof", d["roof"])
    if roof == "flat" and "roof" not in fixed and "pitch" in fixed and not (T.get("max_span") and B > T["max_span"] + 1e-6):
        roof = "pitched"                                  # who types a roof's angle wants a sloped roof
    if shed and roof == "sawtooth" and B < 4.0:
        roof = "pitched"
        left.append(Left("roof", "A shed {wide} wide is too narrow for a saw-tooth roof.", {"wide": (B, "distance")}, True))
    pitch = fixed.get("pitch", d["pitches"].get(roof, 0.0)) if roof != "flat" else 0.0
    if "pitch" in fixed and roof == "flat":
        left.append(Left("pitch", "A flat roof has no angle.", {}, True))
    if roof != "flat":
        lo, hi = {"pitched": (2.0, 45.0), "mono": (1.0, 30.0), "sawtooth": (10.0, 35.0)}[roof]
        if not lo <= pitch <= hi:
            pitch = min(max(pitch, lo), hi)
            left.append(Left("pitch", "Such a roof takes {lo} to {hi}: {now} is used.", {"lo": (lo, "angle"),
                             "hi": (hi, "angle"), "now": (pitch, "angle")}, True))
    rows = 0                                              # inner rows of columns: a very wide warehouse
    if T.get("max_span") and B > T["max_span"] + 1e-6:
        rows = int(math.ceil(B / T["max_span"])) - 1
        if roof != "flat":
            if "roof" in fixed:
                left.append(Left("roof", "A warehouse {wide} wide stands on inner columns under a flat roof.",
                                 {"wide": (B, "distance")}, True))
            roof, pitch = "flat", 0.0
    ridge_up = math.tan(math.radians(pitch)) * B / (2.0 if roof == "pitched" else 1.0) if roof in ("pitched", "mono") \
        else 0.0
    if ridge_up > 14.0:                                   # a steep roof on a wide hall: a mountain, not a roof
        pitch = r3(math.degrees(math.atan(14.0 * (2.0 if roof == "pitched" else 1.0) / B)))
        left.append(Left("pitch", "On a hall {wide} wide that roof would be a hill: {now} is used.",
                         {"wide": (B, "distance"), "now": (pitch, "angle")}, "pitch" in fixed))
    steel = _steel(roof, B if rows == 0 else B / (rows + 1), bay)
    drop = _steel_drop(roof, steel, B)
    tp = math.tan(math.radians(pitch)) if roof == "pitched" else 0.0

    # -- the big doors, as wanted ------------------------------------------------------------------------------------
    dk, dw, dh = T["door"][size]
    front = fixed.get("front", d["front"])
    if not shed and kind not in ("warehouse", "shipyard"):
        dw = dw + (min(d["door_wide"], 0.0) if kind == "small" else d["door_wide"])
    dw, dh = fixed.get("door_width", dw), fixed.get("door_height", dh)
    count = fixed.get("doors", d["doors"])
    if kind == "warehouse" and "doors" not in fixed:
        lo, hi = T["share"]
        count = max(2, int(round(bays * (lo + (hi - lo) * d["share"]))))
    if shed:
        dk = "door" if dw <= 1.25 else "double"
    elif dk == "sectional" and (dw > 8.0 or dh > 6.0):
        dk = "roller"
    asked = "doors" in fixed or "door_width" in fixed

    # -- the eaves: high enough for the doors' gear under the steel, and for the crane over them ----------------------
    eaves0 = fixed.get("eaves", d["eaves"])
    most = T["limits"]["eaves"][1] if "crane" in fixed or "door_height" in fixed else T["eaves"][size][1] + T["lift"]
    most = eaves0 if "eaves" in fixed else max(most, eaves0)
    want = fixed.get("crane", d["crane"])
    cap = float(want) if _is_num(want) and not isinstance(want, bool) else (d["cap"] or 5.0)
    if kind == "machine" and want and "door_height" not in fixed:
        dh = min(dh, 3.6)                                 # the crane runs over the door: a lower one, a lower hall
    girders = 1 if cap <= 8.0 and B <= 20.0 else 2
    asked_crane = "crane" in fixed
    span = B - t - 2.0 * _column(most)[2] - 1.1
    why = None
    if want is not False and want:
        if shed:
            why = Left("crane", "A shed has no frames to carry an overhead crane.", {}, asked_crane)
        elif rows:
            why = Left("crane", "The hall stands on inner columns: an overhead crane is added by hand there.", {}, asked_crane)
        elif span + 0.6 > CRANE_SPAN:
            why = Left("crane", "The hall is {wide} wide: an overhead crane spans at most {most}.",
                       {"wide": (B, "distance"), "most": (CRANE_SPAN, "distance")}, asked_crane)
        elif span < 5.2 or L < 9.0:
            why = Left("crane", "The hall is too small for an overhead crane.", {}, asked_crane)
        crane = why is None
    else:
        crane = False
    if why is not None:
        left.append(why)

    if crane and dk == "sectional":                       # open, it would lie under the roof, in the hook's way
        dk = "roller"

    def rise(at) -> float:                                # how much higher a pitched roof is over a door in the end wall
        return tp * max(0.0, min(at - dw / 2, B - at - dw / 2) - 0.3) if front == "gable" and steel != "trusses" else 0.0
    end = (0.25 if shed else CLEAR) + t / 2 + (0.0 if shed or front == "side" else _column(most)[2])
    if crane:                                             # the runway's brackets stand in the corners
        end += 0.35
    room_g = B - 2.0 * end                                # what the end wall gives
    if front == "gable" and not shed and rows == 0:
        fits = max(0, int(math.floor((room_g + 1.0) / (dw + 1.0) + 1e-6)))
        if count > fits and "doors" in fixed and "door_width" not in fixed:
            small = {"shipyard": 6.0}.get(kind, 2.4)      # the user counts the doors: narrower ones
            w2 = math.floor(((room_g + 1.0) / count - 1.0) * 10.0 + 1e-6) / 10.0
            if w2 >= small:
                left.append(Left("door_size", "{n} doors in the end wall: each {now} wide instead of {was}.",
                                 {"n": (count, "count"), "now": (w2, "distance"), "was": (dw, "distance")}))
                dw, fits = w2, count
        on_gable = min(count, fits, 40 if "front" in fixed or "doors" in fixed else (1 if kind in ("small", "shipyard")
                                                                                    else 2))
    else:
        on_gable = 0 if front == "side" else min(count, 1 if shed else 40)
    if front == "gable" and dw > room_g + 1e-6:           # a door wider than its wall
        was, dw = dw, math.floor(room_g * 10.0 + 1e-6) / 10.0
        on_gable = min(count, 1)
        left.append(Left("door_size", "The end wall takes a door of at most {now}, not {was}.",
                         {"now": (dw, "distance"), "was": (was, "distance")}, "door_width" in fixed))
    if on_gable == 1:
        at0 = B / 2
        if kind in ("shed", "small") and d["door_at"] < 0.6:
            free = max(0.0, B - 2.0 * end - dw)
            at0 = end + dw / 2 + math.floor(free * d["door_at"] / 0.6 / 0.1) * 0.1
        targets = [r3(at0)]
    else:
        targets = [r3(B * (2 * i + 1) / (2 * on_gable)) for i in range(on_gable)]
        if on_gable and targets[0] - dw / 2 < end:        # (evenly, from end to end)
            pier = (room_g - on_gable * dw) / max(on_gable - 1, 1)
            targets = [r3(end + dw / 2 + i * (dw + pier)) for i in range(on_gable)]
    gable_rise = min([rise(a) for a in targets], default=0.0) if rows == 0 else 0.0
    under = max(0.02, drop - gable_rise) if on_gable else 0.27     # what the roof takes above a door's gear
    if shed:
        under = 0.02

    def need_door(h):
        return h + _gear(dk, h) + under + (0.03 if not shed else -0.02)

    def need_crane(c, g):
        return dh + _gear(dk, dh) + 0.12 + _crane_down(c, g) + _crane_up(c, span, g) + 0.57 + drop
    eaves = eaves0
    if count:
        eaves = max(eaves, need_door(dh))
    if crane:
        over = max(need_crane(cap, girders) if count else 0.0,
                   3.0 + _crane_down(cap, girders) + _crane_up(cap, span, girders) + 0.57 + drop)
        if over > most + 1e-6 and not _is_num(want):      # a lighter one under the same roof
            for c in sorted((c for c in T["crane"][size][1] if c < cap), reverse=True):
                g = 1 if c <= 8.0 and B <= 20.0 else 2
                if need_crane(c, g) <= most + 1e-6:
                    left.append(Left("crane_smaller", "Under these eaves a crane of {now} fits, not {was}.",
                                     {"now": (c, "tonnes"), "was": (cap, "tonnes")}))
                    cap, girders, over = c, g, need_crane(c, g)
                    break
        if count and dh + _gear(dk, dh) + 0.12 + _crane_down(cap, girders) > RAIL_MOST:
            left.append(Left("crane", "A crane's rail lies at most {most} high: these doors are too high for one.",
                             {"most": (RAIL_MOST, "distance")}, asked_crane))
            crane = False
        elif over > most + 1e-6:
            left.append(Left("crane", "Eaves of {eaves} are too low for a crane over the doors: it needs {need}.",
                             {"eaves": (most, "distance"), "need": (math.ceil(over * 10.0) / 10.0, "distance")},
                             asked_crane))
            crane = False
        else:
            eaves = max(eaves, over)
    eaves = min(math.ceil(eaves * 10.0 - 1e-6) / 10.0 if eaves > eaves0 + 1e-9 else eaves, most)
    if count and need_door(dh) > eaves + 1e-6:            # the eaves are fixed: the door gives way
        h2 = dh
        while h2 > 1.0 and need_door(h2) > eaves + 1e-6:
            h2 = round(h2 - 0.05, 2)
        least = 1.75 if shed else 2.0
        if h2 < least:
            left.append(Left("door", "Under eaves of {eaves} no big door fits.", {"eaves": (eaves, "distance")}, True))
            count, on_gable, targets = 0, 0, []
        else:
            left.append(Left("door_size", "Under eaves of {eaves} the big doors are {now} high, not {was}.",
                             {"eaves": (eaves, "distance"), "now": (h2, "distance"), "was": (dh, "distance")},
                             "door_height" in fixed))
            dh = h2
    eaves = r3(eaves)
    if steel == "trusses" and eaves - drop < 2.7:         # nobody walks under trusses that low
        steel = "rafters"

    # -- the shell ----------------------------------------------------------------------------------------------------
    ws = W.Workshop(name=name or T["words"])
    ws.nodes = {"A": (0.0, 0.0), "B": (L, 0.0), "C": (L, B), "D": (0.0, B)}
    hall = W.Room("r1", ("A", "B", "C", "D"), "Shed" if shed else "Hall", eaves, roof, r3(pitch) if roof != "flat" else 6.0,
                  "long" if L >= B else "short")
    _x, section, ch, cb = _column(eaves)
    if not shed:
        hall.columns, hall.column_bay, hall.column_section = ("grid" if rows else "walls"), r3(bay), section
        if rows:
            hall.column_across = r3(B / (rows + 1))
    hall.steel = steel
    if roof in ("pitched", "mono"):
        lights = (2 if B > 22.0 else 1) if d["lights"] else 0
        hall.roof_lights = fixed.get("roof_lights", lights)
    elif fixed.get("roof_lights"):
        left.append(Left("roof_lights", "Strips of roof light lie in a sloped roof only.", {}, True))
    if roof == "sawtooth":
        hall.teeth, hall.saw_flip = max(1, int(round(B / 7.0))), d["flip"]
    hall.lamp_spacing = r3(3.0 if shed else min(12.0, max(4.0, round(eaves * 0.8 * 2.0) / 2.0)))
    hall.lamp_drop = 0.1 if shed else (0.05 if crane and pitch > 12.0 else 0.3)
    ws.rooms.append(hall)

    # -- the lower part with the offices, at the far end ---------------------------------------------------------------
    annex = fixed.get("annex", d["annex"])
    asked_annex = "annex" in fixed
    two = False
    if annex and shed:
        left.append(Left("annex", "A shed has no offices.", {}, asked_annex))
        annex = False
    y1 = B
    if annex:
        if d["annex_share"] < 1.0 and B >= 20.0:
            y1 = max(9.0, round(B * d["annex_share"] * 2.0) / 2.0)
        two = d["annex_two"] and eaves >= 8.4 and y1 >= 9.0
        high = r3(d["annex_high"] * 2.0) if two else r3(min(d["annex_high"], eaves - 0.9))
        if high < 2.4:
            left.append(Left("annex", "Under eaves of {eaves} there is no lower part beside the hall.",
                             {"eaves": (eaves, "distance")}, asked_annex))
            annex = two = False
            y1 = B
    if annex:
        deep = (7.5 + 1.5 * min(3, int(d["annex_u"] * 4))) if two else (5.0 + 1.0 * min(3, int(d["annex_u"] * 4)))
        X = r3(L + deep)
        ws.nodes["E"], ws.nodes["F"] = (X, 0.0), (X, y1)
        up = "C"
        if y1 < B - 1e-6:
            up = "G"
            ws.nodes["G"] = (L, y1)
            hall.nodes = ("A", "B", "G", "C", "D")
        ws.rooms.append(W.Room("r2", ("B", "E", "F", up), "Offices", high, "flat", 6.0, columns="none", steel="none",
                               lamp_spacing=3.0, lamp_drop=0.25))
        pairs = [("A", "B"), ("B", up)] + ([(up, "C")] if up != "C" else []) + [("C", "D"), ("D", "A"), ("B", "E"),
                                                                               ("E", "F"), ("F", up)]
    else:
        pairs = [("A", "B"), ("B", "C"), ("C", "D"), ("D", "A")]
    sides = {}
    for a, b in pairs:
        ws.walls.append(W.Wall(f"w{a}{b}", a, b, t, plinth=T["plinth"] if a + b not in ("BE", "EF", "FC", "FG") else
                               min(T["plinth"], 0.6)))
        (ax, ay), (bx, by) = ws.nodes[a], ws.nodes[b]
        sides[a + b] = _Side(f"w{a}{b}", math.hypot(bx - ax, by - ay), (0.25 if shed else CLEAR) + t / 2)
    ab, cd, da = sides["AB"], sides["CD"], sides["DA"]
    if crane:
        da.lo, da.hi = max(da.lo, end), min(da.hi, B - end)

    # -- where the columns stand (the core puts them so; tests hold the two together) ------------------------------------
    centres = []                                          # the middle of every bay, metres along the hall
    if not shed:
        iu, iv = t / 2 + cb / 2 + 0.02, t / 2 + ch / 2
        us = [iu + (L - 2 * iu) * k / bays for k in range(bays + 1)]
        vs = [iv + (B - 2 * iv) * k / (rows + 1) for k in range(rows + 2)]
        w2 = cb / 2 + BESIDE
        for u in us:
            ab.columns.append((u - w2, u + w2))
            cd.columns.append((L - u - w2, L - u + w2))
        for v in vs:
            v2 = ch / 2 + BESIDE
            da.columns.append((B - v - v2, B - v + v2))
            for k, (a, b) in {"BC": (0.0, B), "BG": (0.0, y1), "GC": (y1, B)}.items():
                if k in sides:
                    sides[k].columns.append((v - a - v2, v - a + v2))
        centres = [(us[k] + us[k + 1]) / 2 for k in range(bays)]
        clear = us[1] - us[0] - 2 * w2                    # the widest opening between two columns
    mez = None

    # -- a mezzanine in the far corner at the back ----------------------------------------------------------------------
    want_m = fixed.get("mezzanine", d["mezz"])
    if want_m:
        asked_m = "mezzanine" in fixed
        if shed:
            left.append(Left("mezzanine", "A shed is too low for a mezzanine.", {}, asked_m))
        else:
            room_up = eaves - drop - 2.40
            if crane:                                     # its rail stays under the hook at its highest
                rail = eaves - drop - 0.57 - _crane_up(cap, span, girders)
                room_up = min(room_up, rail - (0.85 + 0.075 * cap if girders == 1 else 0.65 + 0.01 * cap) - 2.1)
            deck = math.floor(min(d["deck"], room_up) * 10.0 + 1e-6) / 10.0
            deep_m = min(d["mezz_deep"], math.floor(B * 0.35 * 2.0) / 2.0)
            m_len = min(d["mezz_bays"], max(1, bays - 2)) * bay - 0.4
            run = _stair_run(deck)
            if deck < 2.7:
                left.append(Left("mezzanine", "The hall is too low for a mezzanine: people stand on it and walk under "
                                              "it.", {}, asked_m))
            elif rows or deep_m < 3.0 or m_len < run + 2.4 or L < m_len + 1.5 * bay:
                left.append(Left("mezzanine", "The hall leaves no corner for a mezzanine.", {}, asked_m))
            else:
                x1, y2 = L - t / 2, B - t / 2 - ch - 0.03
                m = {"id": "m1", "x": r3(x1 - m_len / 2), "y": r3(y2 - deep_m / 2), "length": r3(m_len),
                     "depth": r3(deep_m), "turn": 0.0, "deck": deck,
                     "stairs": [{"edge": "front", "at": r3(m_len / 2 - 1.6), "width": 1.0, "run": "left"}],
                     "rails": "free", "deck_material": "", "steel_material": ""}
                ws.mezzanines.append(m)
                mez = (x1 - m_len, y2 - deep_m - 1.2, x1, B)       # with its stair
                cd.no_doors.append((0.0, L - mez[0] + 0.4))
                for k, a in (("BC", 0.0), ("GC", y1), ("BG", 0.0)):
                    if k in sides:
                        sides[k].no_doors.append((mez[1] - a - 0.3, B - a))

    # -- the big doors ---------------------------------------------------------------------------------------------------
    main = None
    placed = 0
    for at in targets:
        at = B - at if d["hand"] > 0 and on_gable == 1 else at
        got = da.near(at, dw, dh, far=0.4 * B)
        if got is not None:
            da.put(ws, got, dw, dh, 0.0, dk)
            main = main or (da, got)
            placed += 1
    if placed < count and (front == "side" or "front" not in fixed) and not (shed and placed):
        if shed:
            w = min(dw, math.floor((ab.hi - ab.lo) * 10.0 + 1e-6) / 10.0)
            if w < dw - 1e-6:
                left.append(Left("door_size", "That wall takes a door of at most {now}, not {was}.",
                                 {"now": (w, "distance"), "was": (dw, "distance")}, "door_width" in fixed))
            at = L / 2 if d["door_at"] < 0.5 else ab.lo + w / 2 + (ab.hi - ab.lo - w) * (d["door_at"] - 0.5) * 2.0
            ab.put(ws, r3(at), w, dh, 0.0, dk)
            main, placed = (ab, r3(at)), 1
        else:
            w = r3(min(dw, math.floor(clear * 10.0 + 1e-6) / 10.0))
            pool = list(range(bays))
            if kind == "warehouse" and count < bays:
                k0 = int(d["door_bays"][0] * (bays - count + 1))
                order = list(range(k0, k0 + count))
            else:
                inner = pool[1:-1] if len(pool) > 2 and count <= len(pool) - 2 else pool
                order = []
                for i in range(len(inner)):
                    order.append(inner.pop(int(d["door_bays"][i % 6] * len(inner))))
                order += [p for p in pool if p not in order]
            before = placed
            if w >= 2.0:
                for k in order:
                    if placed >= count:
                        break
                    at = r3(centres[k])
                    if ab.fits(at, w, 0.0, dh, True):
                        ab.put(ws, at, w, dh, 0.0, dk)
                        main = main or (ab, at)
                        placed += 1
            if placed > before and w < dw - 1e-6 and ("door_width" in fixed or front == "side"):
                left.append(Left("door_size", "Between two columns a door is at most {now} wide, not {was}.",
                                 {"now": (w, "distance"), "was": (dw, "distance")}, "door_width" in fixed))
    if placed < count and (asked or placed == 0):
        left.append(Left("door", "Only {now} of {want} big doors fit" + (" in the end wall." if front == "gable" and
                         "front" in fixed else "."), {"now": (placed, "count"), "want": (count, "count")}, True))

    # -- the people's doors: one beside the big door, then so that nobody has far to walk ---------------------------------
    pw, ph = K.PERSONNEL
    ph = min(ph, r3(math.floor((eaves - 0.12) * 20.0) / 20.0))
    exits = []                                            # where along the hall one can get out
    if shed:
        if not placed:
            ab.put(ws, r3(L / 2), min(pw, 0.9), ph, 0.0, "door")
    else:
        if main is not None:
            side, at = main
            w = ws.openings[0].width
            first = side.near(at + d["hand"] * (w / 2 + CLEAR + pw / 2 + 0.2), pw, ph)
        else:
            side = ab if front == "side" else da
            first = side.near(side.length / 2, pw, ph)
        for s, gap in ((ab if side is da else da, CLEAR), (cd, CLEAR), (side, 0.3), (ab, 0.3), (da, 0.3), (cd, 0.3)):
            if first is None:
                side = s
                first = s.near(s.length * 0.15 if s is ab else s.length / 2, pw, ph, gap=gap)
        if first is None:                                 # not even there: a big door less
            o = ws.openings.pop()
            s, placed = da if o.wall == "wDA" else ab, placed - 1
            s.taken.pop()
            side, first = s, o.at
            left.append(Left("door", "Only {now} of {want} big doors fit: people need a door too.",
                             {"now": (placed, "count"), "want": (count, "count")}, True))
        if first is not None:
            side.put(ws, first, pw, ph, 0.0, "door")
            exits.append(first if side is ab else L - first if side is cd else 0.0)
        extra = max(d["personnel"], 2 if L > 20.0 else 1) - 1
        spots = [(cd, 0.35), (ab, 0.85), (cd, 0.7), (ab, 0.5)]
        for k in range(extra):
            s, share = spots[k % 4]
            if s is cd and mez is not None:
                share = min(share, max(0.1, (mez[0] - 3.0) / L))
            x = share * L
            got = s.near(x if s is ab else L - x, pw, ph)
            if got is not None:
                s.put(ws, got, pw, ph, 0.0, "door")
                exits.append(got if s is ab else L - got)
        if annex:
            exits.append(L)
        for _ in range(8):                                # nobody walks further than about 30 m along the hall
            xs = sorted(exits)
            gaps = [(2.0 * xs[0], 0.0, xs[0])] if xs else [(2.0 * L, 0.0, L)]
            gaps += [(b - a, a, b) for a, b in zip(xs[:-1], xs[1:])]
            gaps += [(2.0 * (L - xs[-1]), xs[-1], L)] if xs else []
            g, a, b = max(gaps)
            if g <= 60.0:
                break
            x = (a + b) / 2 if g < 2.0 * (b - a) - 1e-6 else (b - 6.0 if b >= L - 1e-6 else a + 6.0)
            s = cd if len(exits) % 2 else ab
            got = s.near(x if s is ab else L - x, pw, ph)
            if got is None:
                break
            s.put(ws, got, pw, ph, 0.0, "door")
            exits.append(got if s is ab else L - got)
    if annex:
        inner = sides["BG"] if "BG" in sides else sides["BC"]
        got = inner.near(y1 * d["annex_door"], 1.8, 2.3) or inner.near(y1 / 2, 1.8, 2.3)
        if got is not None:
            inner.put(ws, got, 1.8, 2.3, 0.0, "double")
        else:                                             # a narrower door always finds a place
            got = inner.near(y1 / 2, pw, 2.1)
            if got is not None:
                inner.put(ws, got, pw, 2.1, 0.0, "door")
        be = sides["BE"]
        deck = r3(d["annex_high"]) if two else None
        be.put(ws, r3(t / 2 + 1.35 if two else be.length / 2), 1.0, 2.1, 0.0, "door")
        if two:
            x0, x1 = L + t / 2 + STRIP, X - t / 2
            y0, y2 = t / 2, y1 - t / 2
            ws.mezzanines.append({"id": "m2", "x": r3((x0 + x1) / 2), "y": r3((y0 + y2) / 2), "length": r3(x1 - x0),
                                  "depth": r3(y2 - y0), "turn": 0.0, "deck": deck,
                                  "stairs": [{"edge": "left", "at": r3(-(y2 - y0) / 2 + 0.7), "width": 1.0,
                                              "run": "right"}],
                                  "rails": "free", "deck_material": "", "steel_material": ""})
        wh, sill = K.WINDOW_LOW
        for key in ("EF", "F" + up, "BE"):
            s = sides[key]
            k = max(1, int((s.length - 1.0) / 3.0))
            for i in range(k):
                for z in ((sill, deck + 0.95) if two else (sill,)):
                    at = s.length * (i + 0.5) / k
                    if s.fits(at, 1.6, z, z + wh, False):
                        s.put(ws, at, 1.6, wh, z, "window")

    # -- the hall's windows ------------------------------------------------------------------------------------------------
    where = fixed.get("windows", T["windows"])
    if where == "high" and eaves < 6.5:
        if "windows" in fixed:
            left.append(Left("windows", "Under eaves of {eaves} the windows are at eye height.",
                             {"eaves": (eaves, "distance")}, True))
        where = "low"
    if where != "none" and shed:
        ww, wh, sill = K.WINDOW_SHED
        order = [s for s in ((cd, sides["BC"], ab, da) if d["win_u"] < 0.5 else (sides["BC"], cd, ab, da)) if not s.taken]
        s = order[0] if order else cd
        w = r3(min(ww, s.length - 2.0 * (0.35 + t)))
        h = r3(min(wh, eaves - sill - 0.2))
        if w >= 0.4 and h >= 0.4 and s.fits(s.length / 2, w, sill, sill + h, False):
            s.put(ws, s.length / 2, w, h, sill, "window")
    elif where != "none" and not shed:
        if where == "low":
            (wh, sill), step = K.WINDOW_LOW, 0
            wh = min(wh, r3(eaves - 0.4 - sill)) if not crane else wh
        else:
            wh = 1.2 if eaves < 14.0 else (1.8 if eaves < 20.0 else 3.0)
            sill = r3(eaves - wh - max(0.5, 0.04 * eaves))
        style = d["win_style"] if where == "low" else "wide"
        for s in (cd, ab):
            for k in range(bays):
                if bays >= 5 and d["win_rows"] == "second" and where == "low" and k % 2:
                    continue
                if bays >= 5 and d["win_rows"] == "far" and k < bays // 3:
                    continue
                at = centres[k] if s is ab else L - centres[k]
                wide = math.floor(min(clear, 2.0 * (at - s.lo), 2.0 * (s.hi - at)) * 10.0 + 1e-6) / 10.0
                if wide < 0.8:
                    continue
                if style == "wide" or wide < 3.4:
                    parts = [(at, min(wide, 1.6) if style == "single" else (wide if where == "high" else min(wide, 4.0)))]
                elif style == "pair":
                    ww = r3(min(1.6, (wide - 0.7) / 2))
                    parts = [(at - ww / 2 - 0.35, ww), (at + ww / 2 + 0.35, ww)]
                else:
                    parts = [(at, 1.6)]
                if where == "low" and not all(s.fits(a, w, sill, sill + wh, False, 0.3) for a, w in parts):
                    parts = next(([(at + o, w)] for w in (1.6, 1.0) for o in (0.0, 0.5, -0.5, 1.0, -1.0, 1.3, -1.3)
                                  if s.fits(at + o, w, sill, sill + wh, False, 0.3)), parts)     # beside a door
                if all(s.fits(a, w, sill, sill + wh, False, 0.3) for a, w in parts):
                    for a, w in parts:
                        s.put(ws, a, w, wh, sill, "window")

        if where == "low" and eaves >= 7.5:               # a high hall with low windows: a second row under the roof
            z = r3(eaves - 1.2 - max(0.5, 0.04 * eaves))
            for s in (cd, ab):
                for k in range(bays):
                    at = centres[k] if s is ab else L - centres[k]
                    w = math.floor(min(clear, 2.0 * (at - s.lo), 2.0 * (s.hi - at)) * 10.0 + 1e-6) / 10.0
                    if w >= 0.8 and "windows" not in fixed and s.fits(at, w, z, z + 1.2, False, 0.3):
                        s.put(ws, at, w, 1.2, z, "window")
    if fixed.get("windows", "none") != "none" and not any(o.kind == "window" and o.wall in ("wAB", "wCD", "wBC", "wDA")
                                                          for o in ws.openings):
        left.append(Left("windows", "The walls have no room left for windows.", {}, True))

    # -- the crane, the marks on the floor ---------------------------------------------------------------------------------
    if crane:
        n_c = d["cranes"] if L >= 48.0 else 1
        up = eaves - drop - 0.57 - _crane_up(cap, span, girders)     # its rail is at least this high – 30 m at most
        row = {"capacity_t": cap, "girders": girders, "control": "PENDANT" if cap <= 10.0 and not annex and dh <= 6.0 and L >= 24.0 else "RADIO", "remote": False}
        ws.cranes.append({"id": "k1", "room": "r1", "on": "auto", "bay": 0, "rail_z": None if up < RAIL_MOST else RAIL_MOST,
                          "cranes": [dict(row) for _ in range(n_c)]})
    if not shed and kind != "small" and L * B > 200.0:
        if d["walkway"] and B >= 12.0:                    # the people's lane along the front wall, or behind the docks
            y = 8.5 if kind == "warehouse" else t / 2 + ch + 1.0
            if kind != "warehouse" and any(o.wall == "wAB" and o.kind == dk for o in ws.openings):
                y = B - y                                 # not where the lorries stop
            x0 = t / 2 + 1.2
            if any(o.wall == "wDA" and o.kind == dk and abs(B - o.at - y) < o.width / 2 + 0.7 for o in ws.openings):
                x0 = t / 2 + 3.3
            if (y < B - 6.0 if y < B / 2 else mez is None):
                ws.markings.append({"id": f"mk{len(ws.markings) + 1}", "kind": "walkway", "closed": False, "width": 1.2,
                                    "line": 0.1, "look": "marking_yellow",
                                    "points": [[r3(x0), r3(y)], [r3(L - t / 2 - 1.2), r3(y)]]})
        if d["hatch"] and kind != "warehouse":            # keep clear: inside the big doors in the end wall
            for o in [o for o in ws.openings if o.wall == "wDA" and o.kind == dk]:
                a, b = B - o.at - o.width / 2, B - o.at + o.width / 2
                x0 = t / 2 + 0.6
                ws.markings.append({"id": f"mk{len(ws.markings) + 1}", "kind": "hatch", "closed": True, "width": 1.2,
                                    "line": 0.1, "look": "marking_yellow",
                                    "points": [[r3(x0), r3(a)], [r3(x0 + 1.5), r3(a)], [r3(x0 + 1.5), r3(b)],
                                               [r3(x0), r3(b)]]})
    return ws, left


def _stair_run(deck: float) -> float:
    """How far a straight stair runs (0624's steps: at most 0.19 m up, 0.63 = twice up + forward)."""
    if deck <= 0.0:
        return 0.0
    n = max(2, int(math.ceil(deck / 0.19 - 1e-9)))
    return (n - 1) * min(max(0.63 - 2.0 * deck / n, 0.21), 0.31) + (1.0 if deck > 4.0 else 0.0)


def _dress_1(ws: W.Workshop, kind: str, n, fixed: dict) -> None:
    """The looks of version 1: one of 0820b's sets with one of its numbers – one whose roof lies on a roof of this
    slope (no tiles at 6 degrees)."""
    r = Rng(n, "looks")
    if not ws.rooms:
        return
    hall = ws.rooms[0]
    steep = hall.pitch if hall.roof != "flat" else 0.0
    pairs = K.table(1)[kind]["looks"]
    if steep >= 26.0:                                     # a steep roof: brick, boards and tiles more often
        pairs = tuple((s, w * (3 if s in ("brickworks", "farm", "timber") else 1)) for s, w in pairs)
    set_id, start = r.weighted(pairs), r.below(100)
    set_id = fixed.get("looks", set_id)
    number = start
    xs = [ws.nodes[k][1] for k in hall.nodes if k in ws.nodes] or [0.0]
    # (a small roof has no room for panels between its lights)
    solar = kind not in ("shed", "small") and hall.roof_lights * 12.0 <= max(xs) - min(xs)
    for k in range(100):
        roof = str(WS.variant(set_id, start + k)["roof_flat" if hall.roof == "flat" else "roof"]).split(" ")[0]
        least, highest = {"roof_tiles": (18.0, 60.0), "fibre_cement": (7.0, 60.0), "roof_green": (0.0, 25.0)}.get(
            roof, (0.0, 90.0))
        if (solar or roof != "roof_solar") and (hall.roof == "flat" or least <= steep <= highest):
            number = start + k
            break
    WS.apply(ws, set_id, number)


def _things_1(ws: W.Workshop, kind: str, n, edited: bool = False) -> list:
    """The loose things of version 1, in a workshop that lies in the generator's frame (``_level_out``). They keep clear
    of doors, columns, mezzanines, the people's lane, the user's machine and each other."""
    T = K.table(1)[kind]
    r = Rng(n, "things")
    hall = ws.rooms[0] if ws.rooms else None
    if hall is None or len([k for k in hall.nodes if k in ws.nodes]) < 3:
        return []
    out: list = []
    taken, panes = _in_the_way(ws, edited), _panes(ws)
    sp = _spot(ws, kind)
    if sp:
        taken.append((sp["x"] - sp["length"] / 2, sp["x"] + sp["length"] / 2, sp["y"] - sp["width"] / 2,
                      sp["y"] + sp["width"] / 2))

    def floor(room):
        poly = [ws.nodes[k] for k in room.nodes if k in ws.nodes]
        half = max([w.thickness for w in ws.walls if w.a in room.nodes and w.b in room.nodes], default=0.3) / 2
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        return poly, half, min(xs) + half, max(xs) - half, min(ys) + half, max(ys) - half

    def put(room_poly, half, what, x, y, turn=0, before=0.0, **kw) -> bool:
        ln, dp, hi = K.THINGS[what]
        ln, hi = kw.pop("length", ln), min(kw.pop("height", hi), low - 0.25)
        a, b = (dp, ln) if turn in (90, 270) else (ln, dp)
        fp = (x - a / 2, x + a / 2, y - b / 2, y + b / 2)
        if any(_near_wall(room_poly, px, py) < half + 0.03 or not W._point_in(room_poly, px, py)
               for px in (fp[0], fp[1]) for py in (fp[2], fp[3])):
            return False
        if any(fp[0] < q[1] + 0.05 and q[0] < fp[1] + 0.05 and fp[2] < q[3] + 0.05 and q[2] < fp[3] + 0.05 for q in taken):
            return False
        if any(hi > q[4] + 0.1 and fp[0] < q[1] and q[0] < fp[1] and fp[2] < q[3] and q[2] < fp[3] for q in panes):
            return False                                  # nothing tall before a window
        y0, y1 = fp[2] - (before if turn == 0 else 0.0), fp[3] + (before if turn == 180 else 0.0)
        taken.append((fp[0], fp[1], y0, y1))
        out.append({"id": f"t{len(out) + 1}", "kind": what, "x": r3(x), "y": r3(y), "turn": float(turn), "length": r3(ln),
                    "depth": dp, "height": r3(hi), **kw})
        return True

    low = hall.eaves - _steel_drop(hall.roof, hall.steel, max(q[1] for q in ws.nodes.values()))
    poly, half, x0, x1, y0, y1 = floor(hall)
    L, B = x1 - x0, y1 - y0
    wants, area = T["things"], L * B
    deep = _column(hall.eaves)[2] + 0.15 if hall.columns != "none" else 0.03     # things stand in line with the columns
    if "racking" in wants:                                # rows along the hall, aisles between, the docks' floor free
        top = hall.eaves - _steel_drop(hall.roof, hall.steel, B)
        levels = max(1, min(6, int((top - 1.2) / 1.9)))
        fill = r.between(0.5, 0.95)
        run_most = r.pick((8, 10, 12))
        lines = []                                        # the inner rows of columns: a rack stands against each
        if hall.columns == "grid" and hall.column_across:
            h = _column(hall.eaves)[2]
            q = max(1, int(round((B - h) / hall.column_across)))
            lines = [(y0 + h / 2 + (B - h) * j / q - h / 2 - 0.2, y0 + h / 2 + (B - h) * j / q + h / 2 + 0.2)
                     for j in range(1, q)]
        rows, y = [], y0 + 10.2
        while y + 2.3 < y1 - deep - 0.9:
            ahead = next((c for c in lines if c[1] > y - 1e-9), None)
            if ahead and y + 2.3 + 3.0 > ahead[0]:        # no room for this row and an aisle before the columns
                y = ahead[1]
                lines = [c for c in lines if c is not ahead]
                if y + 2.3 >= y1 - deep - 0.9:
                    break
            rows.append(y)
            y += 2.3 + 3.2
        for y in rows:
            x, run = x0 + 3.5, 0
            while x + 2.8 < x1 - 3.0:
                k = 0
                while k < run_most and x + 2.8 * (k + 1) < x1 - 3.0 and not any(
                        x + 2.8 * k < q[1] + 0.1 and q[0] < x + 2.8 * (k + 1) + 0.1 and y < q[3] + 0.1 and q[2] < y + 2.4
                        for q in taken):
                    k += 1
                if k >= 2:
                    put(poly, half, "racking", x + 1.4 * k, y + 1.15, length=2.8 * k, height=levels * 1.9 + 0.3,
                        levels=levels, load=r3(min(1.0, max(0.2, fill + r.between(-0.15, 0.15)))))
                    x += 2.8 * k + 3.5
                    run += 1
                else:
                    x += 0.7
    if "steel_rack" in wants:
        for _ in range(max(1, int(L / 30.0))):
            put(poly, half, "steel_rack", x0 + L * r.between(0.12, 0.88), y1 - deep - 0.75, before=1.2)
    if "workbench" in wants:
        k = max(1, min(8, int(area / (60.0 if kind in ("small", "machine") else 400.0))))
        for i in range(k):
            x = x0 + L * (i + 0.5) / k + (r.between(-1.0, 1.0) if kind != "shed" else 0.0)
            tool = r.chance(0.6)
            for y, turn, x in ((y, t, x + s) for s in (0.0, 1.3, -1.3) for y, t in ((y1 - deep - 0.4, 0),
                                                                                    (y0 + deep + 0.4, 180))):
                if put(poly, half, "workbench", x, y, turn, before=0.7, length=r3(min(2.0, L * 0.45))):
                    if "cabinet" in wants and tool:
                        put(poly, half, "cabinet", x + 1.65, y1 - deep - 0.27 if turn == 0 else y0 + deep + 0.27, turn,
                            before=0.7)
                    break
    if "shelf" in wants:
        for turn, x, y in ((90, x1 - 0.25, y0 + B / 2), (270, x0 + 0.25, y0 + B / 2), (0, x0 + 1.0, y1 - 0.25),
                           (0, x1 - 1.0, y1 - 0.25)):
            if put(poly, half, "shelf", x, y, turn, length=min(1.5, B - 0.8)):
                break
    if "screen" in wants:                                 # welding places: three screens in a row
        for _ in range(max(2, int(L / 14.0))):
            x, y = x0 + L * r.between(0.1, 0.85), y0 + B * r.pick((0.2, 0.8))
            for j in range(3):
                put(poly, half, "screen", x + j * 2.1, y)
    if "bin" in wants:
        for _ in range(max(1, min(6, int(area / 150.0)))):
            u, back = r.u(), r.chance(0.5)
            put(poly, half, "bin", x0 + 0.8 + max(0.0, L - 1.6) * u, y1 - deep - 0.45 if back else y0 + deep + 0.45)
    if "pallet" in wants:                                 # in twos and threes, the long side along the hall
        for _ in range(max(1, min(14, int(area / 90.0)))):
            u, v, k = r.u(), r.u(), r.pick((1, 2, 2, 3))
            hi = r.pick((0.15, 0.6, 1.0, 1.4))
            y = y0 + (4.6 + 2.4 * v if kind == "warehouse" else 1.0 + max(0.0, B - 2.0) * v)
            for j in range(k):
                put(poly, half, "pallet", x0 + 1.0 + max(0.0, L - 4.0) * u + 1.3 * j, y, height=hi)
    for room in ws.rooms[1:]:                             # the offices: desks in rows
        if room.id != "r2":
            continue
        if len([k for k in room.nodes if k in ws.nodes]) < 3:
            continue
        p2, h2, _a0, a1, b0, b1 = floor(room)
        for i in range(max(0, int((b1 - b0 - 1.6) / 2.4))):
            for x in (a1 - 1.3, a1 - 3.6):
                if r.chance(0.7):
                    put(p2, h2, "desk", x, b0 + 1.4 + 2.4 * i, before=0.7)
    return out


# end of version 1 -----------------------------------------------------------------------------------------------------


def _across(ws: W.Workshop, w) -> float:
    """How deep the hall is behind the wall ``w``."""
    (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
    pts = [ws.nodes[k] for k in ws.rooms[0].nodes if k in ws.nodes] or [(0.0, 0.0)]
    k = 0 if abs(bx - ax) < abs(by - ay) else 1
    return max(p[k] for p in pts) - min(p[k] for p in pts)


def _near_wall(poly, x, y) -> float:
    n = len(poly)
    return min(W._seg_dist(x, y, *poly[i], *poly[(i + 1) % n]) for i in range(n))


def _in_the_way(ws: W.Workshop, edited: bool = False) -> list:
    """What no loose thing may stand on, as boxes (x0, x1, y0, y1): the floor before every door on both sides, columns,
    mezzanines with their stairs, the people's lanes. (Part of version 1.)"""
    out = []
    walls = {w.id: w for w in ws.walls}
    for o in ws.openings:
        w = walls.get(o.wall)
        if o.kind == "window" or w is None or w.a not in ws.nodes or w.b not in ws.nodes:
            continue
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        ln = math.hypot(bx - ax, by - ay) or 1.0
        ux, uy = (bx - ax) / ln, (by - ay) / ln
        cx, cy = ax + ux * o.at, ay + uy * o.at
        deep = max(1.5, o.width) if o.width < 2.0 else max(o.width, min(6.0, 0.35 * _across(ws, w)))
        a, b = o.width / 2 + 0.25, w.thickness / 2 + min(deep, 9.0)
        out.append((cx - abs(ux) * a - abs(uy) * b, cx + abs(ux) * a + abs(uy) * b, cy - abs(uy) * a - abs(ux) * b,
                    cy + abs(uy) * a + abs(ux) * b))
    for room in ws.rooms:
        pts = [ws.nodes[k] for k in room.nodes if k in ws.nodes]
        if room.columns not in ("walls", "grid") or len(pts) < 3 or not room.column_bay:
            continue
        x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
        y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
        half = max([w.thickness for w in ws.walls if w.a in room.nodes and w.b in room.nodes], default=0.3) / 2
        _e, _s, h, b = _column(room.eaves)
        iu, iv = half + b / 2 + 0.02, half + h / 2
        k = max(1, int(round((x1 - x0 - 2 * iu) / room.column_bay)))
        q = max(1, int(round((y1 - y0 - 2 * iv) / room.column_across))) if room.columns == "grid" and room.column_across \
            else 1
        for i in range(k + 1):
            for j in range(q + 1):
                x, y = x0 + iu + (x1 - x0 - 2 * iu) * i / k, y0 + iv + (y1 - y0 - 2 * iv) * j / q
                out.append((x - b / 2 - 0.08, x + b / 2 + 0.08, y - h / 2 - 0.08, y + h / 2 + 0.08))
        if edited:                                        # another shape by hand: the columns as they really stand
            out += [(x - 0.25, x + 0.25, y - 0.25, y + 0.25) for x, y, _z in W.column_points(ws, room.id)]
    out += [(c.x - 0.25, c.x + 0.25, c.y - 0.25, c.y + 0.25) for c in ws.columns]
    for m in ws.mezzanines:
        try:
            turn = math.radians(float(m.get("turn") or 0.0))
            a, b = m["length"] / 2, m["depth"] / 2
            c, s = abs(math.cos(turn)), abs(math.sin(turn))
            if m.get("id") == "m2" and not edited:        # the offices' upper floor: desks may stand under it
                hall_side = m["x"] - a
                out.append((hall_side - STRIP, hall_side, m["y"] - b, m["y"] + b))
                n, q = max(1, math.ceil((2 * a - 0.25) / 4.5)), max(1, math.ceil((2 * b - 0.25) / 6.75))
                for i in range(n + 1):
                    for j in range(q + 1):
                        x, y = hall_side + 0.125 + (2 * a - 0.25) * i / n, m["y"] - b + 0.125 + (2 * b - 0.25) * j / q
                        out.append((x - 0.15, x + 0.15, y - 0.15, y + 0.15))
                continue
            stair, side = 1.5, 0.0
            if edited:                                    # a stair by hand may run out at any side
                runs = [str(st.get("run")) for st in m.get("stairs") or [] if isinstance(st, dict)]
                side = 0.0 if not runs else 1.5 + (_stair_run(float(m.get("deck") or 3.0)) if "out" in runs else 0.0)
                stair = max(stair, side)
            out.append((m["x"] - c * a - s * b - side, m["x"] + c * a + s * b + side, m["y"] - s * a - c * b - stair,
                        m["y"] + s * a + c * b + side))
        except (TypeError, KeyError, ValueError, AttributeError, OverflowError):
            continue                                      # (a damaged row: the maker says so)
    for mk in ws.markings:
        if isinstance(mk, dict) and mk.get("kind") in ("walkway", "hatch"):
            pts = [p for p in _list(mk.get("points")) if isinstance(p, (list, tuple)) and len(p) >= 2 and _is_num(p[0])
                   and _is_num(p[1])]
            if mk.get("kind") == "hatch" and pts:
                out.append((min(p[0] for p in pts), max(p[0] for p in pts), min(p[1] for p in pts), max(p[1] for p in pts)))
                continue
            half = (float(mk["width"]) if _is_num(mk.get("width")) else 1.2) / 2
            for (xa, ya), (xb, yb) in zip([p[:2] for p in pts[:-1]], [p[:2] for p in pts[1:]]):
                out.append((min(xa, xb) - half, max(xa, xb) + half, min(ya, yb) - half, max(ya, yb) + half))
    return out


def _panes(ws: W.Workshop) -> list:
    """The floor right behind every window: (x0, x1, y0, y1, sill). (Part of version 1.)"""
    out, walls = [], {w.id: w for w in ws.walls}
    for o in ws.openings:
        w = walls.get(o.wall)
        if o.kind != "window" or w is None or w.a not in ws.nodes or w.b not in ws.nodes:
            continue
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        ln = math.hypot(bx - ax, by - ay) or 1.0
        ux, uy = abs(bx - ax) / ln, abs(by - ay) / ln
        cx, cy = ax + (bx - ax) / ln * o.at, ay + (by - ay) / ln * o.at
        a, b = o.width / 2, w.thickness / 2 + 0.7
        out.append((cx - ux * a - uy * b, cx + ux * a + uy * b, cy - uy * a - ux * b, cy + uy * a + ux * b, o.sill))
    return out


def _spot(ws: W.Workshop, kind: str) -> dict:
    """The free floor in the middle of the hall for the user's machine (part of version 1: the loose things keep off)."""
    hall = ws.rooms[0]
    pts = [ws.nodes[k] for k in hall.nodes if k in ws.nodes]
    if len(pts) < 3:
        return {}
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    L, B = x1 - x0, y1 - y0
    high = hall.eaves - _steel_drop(hall.roof, hall.steel, B) - 0.5
    for e in ws.cranes:
        for c in e.get("cranes") or [] if isinstance(e, dict) and isinstance(e.get("cranes"), list) else []:
            cap, g = (c.get("capacity_t"), c.get("girders")) if isinstance(c, dict) else (None, 2)
            cap = float(cap) if _is_num(cap) else 5.0
            rail = min(high + 0.5 - 0.57 - _crane_up(cap, B, g), RAIL_MOST)
            high = min(high, rail - (1.05 + 0.075 * cap if g == 1 else 0.42 + 0.012 * cap))
    if kind == "warehouse":                               # the floor behind the loading doors
        box = [x0 + L * 0.35, x0 + L * 0.65, y0 + 2.3, y0 + 7.3]
    else:
        box = [x0 + L * 0.30, x0 + L * 0.70, y0 + B * 0.28, y0 + B * 0.72]
    for m in ws.mezzanines:                               # beside a mezzanine and its stair, never under it
        if not isinstance(m, dict) or not all(_is_num(m.get(k)) for k in ("x", "y", "length", "depth")):
            continue
        q = abs(math.cos(math.radians(m["turn"]))) < 0.7 if _is_num(m.get("turn")) else False
        a, b = (m["depth"] / 2, m["length"] / 2) if q else (m["length"] / 2, m["depth"] / 2)
        mb = (m["x"] - a - 1.4, m["x"] + a + 1.4, m["y"] - b - 1.4, m["y"] + b + 1.4)
        if mb[0] < box[1] and box[0] < mb[1] and mb[2] < box[3] and box[2] < mb[3]:
            cuts = [[box[0], mb[0], box[2], box[3]], [mb[1], box[1], box[2], box[3]], [box[0], box[1], box[2], mb[2]],
                    [box[0], box[1], mb[3], box[3]]]
            box = max(cuts, key=lambda c: max(0.0, c[1] - c[0]) * max(0.0, c[3] - c[2]))
    if box[1] - box[0] < 0.5 or box[3] - box[2] < 0.5:
        return {}
    return {"x": r3((box[0] + box[1]) / 2), "y": r3((box[2] + box[3]) / 2), "length": r3(box[1] - box[0]),
            "width": r3(box[3] - box[2]), "height": r3(max(high, 1.0))}


_VERSIONS = {1: (_shape_1, _dress_1, _things_1)}


# ----------------------------------------------------------------------------------------------------------------------
# what the window calls
# ----------------------------------------------------------------------------------------------------------------------

def _number(v, what="number") -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not NUMBERS[0] <= v <= NUMBERS[1]:
        raise W.WorkshopError(f"A workshop's {what} is a whole number from {NUMBERS[0]} to {NUMBERS[1]}.")
    return v


def make(kind: str = "machine", size: str = "M", number: int = 1, detail: str = "full", fixed: dict | None = None,
         looks: int | None = None, things: int | None = None, rules: int = RULES) -> Made:
    """A workshop of ``kind`` and ``size`` from its number. ``detail`` ("simple" / "full") is only how it is drawn
    (``workshop.parts``) and is kept with it; the settings are the same. ``fixed`` = what the user wants whatever the
    number (``WISHES``). ``looks`` / ``things``: numbers of their own for those two (None = the workshop's number)."""
    if not isinstance(rules, int) or isinstance(rules, bool) or rules not in _VERSIONS:
        raise W.WorkshopError("This workshop was generated by a newer version of Fresing Render: update the app to "
                              "generate it again.")
    if not isinstance(kind, str) or kind not in K.table(rules):
        raise W.WorkshopError("Pick a kind of workshop.")
    if size not in K.SIZES:
        raise W.WorkshopError("A workshop is small, medium or large.")
    if detail not in DETAILS:
        raise W.WorkshopError("A workshop is drawn simple or in full detail.")
    n = _number(number)
    looks = n if looks is None else _number(looks, "number of its looks")
    things = n if things is None else _number(things, "number of its things")
    keep, said = wishes(kind, fixed, rules)
    shape, dress, inside = _VERSIONS[rules]
    ws, left = shape(kind, size, n, keep)
    dress(ws, kind, looks, keep)
    ws.more[THINGS_KEY] = inside(ws, kind, things)
    ws.more[KEY] = {"rules": rules, "kind": kind, "size": size, "detail": detail, "seed": n, "looks": looks,
                    "things": things, "fixed": keep}
    return Made(ws, said + left, _spot(ws, kind))


def record(ws: W.Workshop) -> dict | None:
    """How ``ws`` was generated ({"rules", "kind", "size", "detail", "seed", "looks", "things", "fixed"}), or None: drawn
    by hand, or a record that cannot be read."""
    g = ws.more.get(KEY) if isinstance(ws.more, dict) else None
    if not isinstance(g, dict):
        return None
    try:
        if not isinstance(g.get("rules"), int) or isinstance(g["rules"], bool) or g["rules"] not in _VERSIONS:
            return None
        kind, size, detail = g["kind"], g.get("size", "M"), g.get("detail", "full")
        if kind not in K.table(g["rules"]) or size not in K.SIZES or detail not in DETAILS:
            return None
        n = _number(g["seed"])
        keep, _said = wishes(kind, g.get("fixed") or {}, g["rules"])
        return {"rules": g["rules"], "kind": kind, "size": size, "detail": detail, "seed": n,
                "looks": _number(g.get("looks", n)), "things": _number(g.get("things", n)), "fixed": keep}
    except (W.WorkshopError, KeyError, TypeError):
        return None


def number_text(rec: dict) -> str:
    """The number as it is shown and typed: "217"; "217-219-217" after an Again of only the looks (or the things); a later
    version of the rules puts its letter in front ("B217"), so a number always brings back its own workshop."""
    parts = [rec["seed"], rec["looks"], rec["things"]]
    text = str(parts[0]) if parts[0] == parts[1] == parts[2] else "-".join(str(p) for p in parts)
    return ("" if rec["rules"] == 1 else chr(ord("A") + rec["rules"] - 1)) + text


def read_number(text) -> dict:
    """What was typed as {"rules", "number", "looks", "things"} for ``make``; refused in words."""
    s = str(text).strip().upper().replace(" ", "")
    for dash in "\u2010\u2011\u2012\u2013\u2014\u2212":       # as a word processor writes it
        s = s.replace(dash, "-")
    rules = 1
    if s[:1].isalpha() and s[1:2].isdigit() and s[:1].isascii():
        rules, s = ord(s[0]) - ord("A") + 1, s[1:]
        if rules not in _VERSIONS:
            raise W.WorkshopError("That number is from a newer version of Fresing Render.")
    parts = s.split("-")
    if len(parts) not in (1, 3) or not all(p.isascii() and p.isdigit() and len(p) <= 6 for p in parts):
        raise W.WorkshopError(f"A workshop's number is a whole number from {NUMBERS[0]} to {NUMBERS[1]}.")
    nums = [_number(int(p)) for p in parts]
    return {"rules": rules, "number": nums[0], "looks": nums[-2] if len(nums) == 3 else nums[0], "things": nums[-1]}


# -- where it stands ----------------------------------------------------------------------------------------------------

def _corners(ws: W.Workshop) -> list:
    """The hall's corners A – D, whatever rooms were drawn into it; without them its first room's."""
    if all(k in ws.nodes for k in "ABCD"):
        return [ws.nodes[k] for k in "ABCD"]
    room = ws.rooms[0] if ws.rooms else None
    return [ws.nodes[k] for k in (room.nodes if room else ()) if k in ws.nodes] or list(ws.nodes.values()) or [(0.0, 0.0)]


def _frame_of(ws: W.Workshop) -> tuple:
    """(x, y of the hall's middle, its turn in degrees): where a generated workshop stands now. A and B are its front
    wall's corners; a workshop whose A or B is gone: its first room's first wall."""
    a, b = ws.nodes.get("A"), ws.nodes.get("B")
    pts = _corners(ws)
    if a is None or b is None or a == b:
        a, b = (pts[0], pts[1]) if len(pts) > 1 else ((0.0, 0.0), (1.0, 0.0))
    turn = math.atan2(b[1] - a[1], b[0] - a[0])
    c, s = math.cos(turn), math.sin(turn)
    us, vs = [x * c + y * s for x, y in pts], [-x * s + y * c for x, y in pts]
    u, v = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
    return u * c - v * s, u * s + v * c, math.degrees(turn)


def _moved(ws: W.Workshop, about: tuple, turn: float, to: tuple) -> W.Workshop:
    """A copy turned ``turn`` degrees about ``about``, which lands on ``to`` – everything in it, the loose things too."""
    out = copy.deepcopy(ws)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    if abs(turn) < 1e-9:
        c, s = 1.0, 0.0

    def go(x, y):
        dx, dy = x - about[0], y - about[1]
        return round(to[0] + c * dx - s * dy, 6) + 0.0, round(to[1] + s * dx + c * dy, 6) + 0.0
    out.nodes = {k: go(*p) for k, p in out.nodes.items()}
    for col in out.columns:
        col.x, col.y = go(col.x, col.y)
        col.turn = round((col.turn or 0.0) + turn, 6)
    for r in out.rooms:
        if _is_num(r.ridge):
            r.ridge = round((r.ridge + turn) % 180.0, 6)
    if not isinstance(out.more, dict):
        out.more = {}
    things = out.more.get(THINGS_KEY)
    for row in [m for m in out.mezzanines if isinstance(m, dict)] + \
            [q for q in (things if isinstance(things, list) else []) if isinstance(q, dict)]:
        if _is_num(row.get("x")) and _is_num(row.get("y")):
            row["x"], row["y"] = go(row["x"], row["y"])
            if _is_num(row.get("turn")):
                row["turn"] = round((row["turn"] + turn) % 360.0, 6) % 360.0
    for mk in out.markings:
        if isinstance(mk, dict) and isinstance(mk.get("points"), list):
            mk["points"] = [list(go(*p[:2])) if isinstance(p, (list, tuple)) and len(p) >= 2 and _is_num(p[0]) and
                            _is_num(p[1]) else p for p in mk["points"]]
    return out


def _level_out(ws: W.Workshop) -> tuple:
    """(a copy in the generator's own frame: the hall's box from (0, 0) along x, how to bring it back)."""
    x, y, turn = _frame_of(ws)
    if abs(turn) < 1e-7:
        turn = 0.0
    flat = _moved(ws, (x, y), -turn, (0.0, 0.0))
    pts = _corners(flat)
    dx, dy = min(p[0] for p in pts), min(p[1] for p in pts)
    flat = _moved(ws, (x, y), -turn, (-dx, -dy))
    return flat, ((-dx, -dy), turn, (x, y))


def spot(ws: W.Workshop) -> dict:
    """The free floor for the user's machine in ``ws`` as it stands: {"x", "y", "turn", "length", "width", "height"}."""
    if not ws.rooms:
        return {}
    flat, (mid, turn, at) = _level_out(ws)
    rec = record(ws)
    s = _spot(flat, rec["kind"] if rec else "")
    if not s:
        return {}
    c, k = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    dx, dy = s["x"] - mid[0], s["y"] - mid[1]
    return {**s, "x": r3(at[0] + c * dx - k * dy), "y": r3(at[1] + k * dx + c * dy), "turn": r3(turn)}


# -- again, and what was changed by hand --------------------------------------------------------------------------------

def again(ws: W.Workshop, what: str = "everything", number: int | None = None, fixed: dict | None = None) -> Made:
    """The Again button on a generated workshop; ``ws`` is not changed. ``number`` None = the next one. ``fixed`` None =
    what was fixed stays fixed; a dict = this from now on.

    "everything": a new workshop where the old one stands (its middle, its turn, its floor's level, the drawing under it
    and the yards round it stay). "looks": other looks on ``ws`` as it is now. "things": other loose things in ``ws`` as it
    is now. Ask ``changed`` first: what it names there would be replaced."""
    rec = record(ws)
    if rec is None:
        raise W.WorkshopError("This workshop was not generated: there is no number to go on from.")
    if what not in WHAT:
        raise W.WorkshopError("Again makes everything, only the looks or only the things inside.")
    keep, said = (rec["fixed"], []) if fixed is None else wishes(rec["kind"], fixed, rec["rules"])
    if what == "everything":
        n = (rec["seed"] + 1) % (NUMBERS[1] + 1) if number is None else number
        made = make(rec["kind"], rec["size"], n, rec["detail"], keep)
        x, y, turn = _frame_of(ws)
        mx, my, _t = _frame_of(made.ws)
        out = _moved(made.ws, (mx, my), turn if abs(turn) > 1e-7 else 0.0, (x, y))
        out.name, out.plan, out.yards = ws.name, copy.deepcopy(ws.plan), copy.deepcopy(ws.yards)
        level = ws.rooms[0].level if ws.rooms else 0.0
        for r in out.rooms:
            r.level = level
        for k, v in ws.more.items():
            if k not in out.more:
                out.more[k] = copy.deepcopy(v)
        return Made(out, said + made.left_out, spot(out))
    n = (rec[what] + 1) % (NUMBERS[1] + 1) if number is None else _number(number)
    _shape, dress, inside = _VERSIONS[rec["rules"]]
    out = copy.deepcopy(ws)
    if what == "looks":
        dress(out, rec["kind"], n, keep)
    else:
        edited = "shape" in changed(ws)
        flat, (mid, turn, at) = _level_out(ws)
        flat.more[THINGS_KEY] = inside(flat, rec["kind"], n, edited)
        out.more[THINGS_KEY] = _moved(flat, mid, turn, at).more[THINGS_KEY]
    out.more[KEY] = {**rec, what: n, "fixed": keep}
    return Made(out, said, spot(out))


_LOOKS = {"walls": ("material", "lining"), "rooms": ("roof_material", "floor", "lamps"), "openings": ("material",),
          "mezzanines": ("deck_material", "steel_material"), "markings": ("look",)}
_CRANE_LOOKS = ("colour", "colour_trolley", "colour_hook", "colour_runway")
_NOT_SHAPE = {"rooms": ("level", "name"), "openings": ("open",)}


def _groups(ws: W.Workshop) -> dict:
    """The settings in three groups, as plain data to compare."""
    from dataclasses import asdict, is_dataclass
    shape, looks = {"nodes": {k: list(p) for k, p in ws.nodes.items()}}, {"weather": ws.weather}
    for name in ("walls", "rooms", "openings", "columns", "mezzanines", "markings", "cranes"):
        rows = getattr(ws, name)
        shape[name], looks[name] = {}, {}
        for i, row in enumerate(rows if isinstance(rows, list) else []):
            d = asdict(row) if is_dataclass(row) else copy.deepcopy(row)
            if not isinstance(d, dict):
                shape[name][str(i)] = d
                continue
            key = str(d.get("id", i))
            look = {k: d.pop(k, "") for k in _LOOKS.get(name, ())}
            for k in _NOT_SHAPE.get(name, ()):
                d.pop(k, None)
            if name == "rooms" and isinstance(d.get("more"), dict):
                look["own"] = d["more"].pop(WS.OWN, None)
            if name == "cranes":
                look["cranes"] = [{k: c.pop(k, "") for k in _CRANE_LOOKS} for c in _list(d.get("cranes"))
                                  if isinstance(c, dict)]
            shape[name][key], looks[name][key] = d, look
    things = ws.more.get(THINGS_KEY)
    return {"shape": shape, "looks": looks, "things": things if isinstance(things, list) else []}


def _same(a, b) -> bool:
    if _is_num(a) and _is_num(b):
        return abs(a - b) <= 2e-3
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    return a == b


def changed(ws: W.Workshop) -> set:
    """What was changed by hand since the workshop was generated: any of "shape" (walls, roofs, doors, columns, cranes …),
    "looks", "things" – so Again can ask before it replaces it. The number is made again and compared; moving or turning
    the whole building, its floor's level, a yard and an open door are no change. A workshop drawn by hand: all three."""
    rec = record(ws)
    if rec is None:
        return {"shape", "looks", "things"}
    fresh = make(rec["kind"], rec["size"], rec["seed"], rec["detail"], rec["fixed"], rec["looks"], rec["things"],
                 rec["rules"]).ws
    now, was = _groups(_level_out(ws)[0]), _groups(fresh)
    for g in (now, was):                                  # a turn is a direction: 359.999 and 0 are the same
        for row in list(g["shape"]["mezzanines"].values()) + g["things"]:
            if isinstance(row, dict) and _is_num(row.get("turn")):
                t = row["turn"] % 360.0
                row["turn"] = 0.0 if t > 359.99 else t
    out = set() if _same(now["shape"], was["shape"]) else {"shape"}
    for name, rows in now["looks"].items():               # the looks of what both have: a new door is no other look
        old = was["looks"][name]
        if isinstance(rows, dict):
            if any(not _same(rows[k], old[k]) for k in rows if k in old):
                out.add("looks")
        elif not _same(rows, old):
            out.add("looks")
    a, b = now["things"], was["things"]
    if not _same(a, b) and not ("shape" in out and len(b) > 1 and _same(_from_first(a), _from_first(b))):
        out.add("things")
    return out


def _from_first(rows: list) -> list:
    """The things as they stand to the first one: the hall made longer moves the frame, not the things."""
    if not rows or not all(isinstance(q, dict) and _is_num(q.get("x")) and _is_num(q.get("y")) for q in rows):
        return []
    return [{**q, "x": q["x"] - rows[0]["x"], "y": q["y"] - rows[0]["y"]} for q in rows]
