"""What a bus is for (task 0888g; no Blender): buses and coaches at random start here, as the trucks do in ``truck_uses``.

A **use** (``truck_uses.Use``) is a row: how often it is seen, at which places, its paint and dirt, and the **ways** (``Way``) to build it: types, lengths, doors, drive,
seats, things on it, and what its destination sign says (``signs``). Only what the table names is drawn, with the table's own weights; the rest stays as the type has it.

    random_bus(seed, hold)      one bus; ``spec.random_spec`` comes here for the kind "bus"
    uses(place), PLACES         for the page

**Same number, same bus, later too:** ``VERSION``, ``since=`` and ``(weight, since)`` as in ``truck_uses`` (``tests/test_bus_uses.py`` holds the old versions).
``NEXT`` = what waits for its type: the regional and the articulated bus (0888c). **Who puts those on offer sets ``VERSION`` to ``NEXT``** and records it.
How often each is seen: estimates from ``tasks/0888/REF-buses.md`` part 5, no counts. All lines and places on the signs are invented.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from . import spec as SP
from .spec import draw, entry, pick
from .truck_uses import GOES, Use, table

VERSION = 1
NEXT = 2
PLACES = {"town": "Town", "station": "Station", "country": "Country road", "motorway": "Motorway", "hotel": "Hotel", "airport": "Airport", "port": "Port and ferry", "industry": "Industrial estate",
          "site": "Building site", "wind": "Wind farm road"}
TRIES = 60
_OTHER = ("use", "place", "kind", "group", "version", "design")            # held, but no choice of a bus


@dataclass(frozen=True)
class Way:
    """One way to build it. ``choose``: {choice: a table, a pair (from, to) for a number, or one value}; ``things``: {"on_roof": {"hatch": chance}}, beside the usual ones;
    "-aircon" = a usual one that stays away with this chance. ``signs``: what is written on it ("" = a line and an end of its own, ``line``)."""
    weight: float
    design: dict
    choose: dict = field(default_factory=dict)
    things: dict = field(default_factory=dict)
    signs: tuple = ()
    since: int = 1


# --------------------------------------------------------------------------------------------- what the signs say: nowhere is there a town with these names
ENDS = ("Oudermare", "Zonnewold", "Brevholm", "Lommerkade", "Harkenwoude", "Westerlede", "Nieuw Ostrivel", "Molenbrink", "Vaarderpoort", "Tamsloot", "Elzenhage", "Kruiswater", "Duinrode", "Hogevenne")
STOPS = ("Station", "Centrum", "Hospital", "University", "Harbour", "Stadium", "Market", "Park and Ride", "Airport", "Zoo")
FAR = ("Zilverkust", "Berghem Tal", "Costa Lumera", "Port Averel", "Monte Vigna", "Lake Orvelle")
SCHOOL = ("School bus", "School bus", "School")
RAIL = ("Rail replacement", "Train service", "Station")
CREW = ("Site shuttle", "Crew", "Gate 3", "Quay 7", "")


def line(seed, kind: str = "town") -> str:
    """An invented line: "12 Station", "300 Oudermare", "N4 Harbour"."""
    end = pick(seed, "sign end", [(s, 1) for s in (STOPS if draw(seed, "sign which") < (.6 if kind == "town" else .2) else ENDS)])
    u, n = draw(seed, "sign sort"), draw(seed, "sign number")
    if kind == "town":
        return f"N{1 + int(n * 9)} {end}" if u < .06 else f"{1 + int(n * 98)} {end}"
    return f"{100 + int(n * 300)} {end}" if kind == "country" else f"{300 + 10 * int(n * 40)} {end}"


# --------------------------------------------------------------------------------------------- choices that come back
AMBER = {"amber": 7, "white": 3}
NEW = {"battery": 7, "diesel": 2, "hybrid": 1, "gas": 1, "hydrogen": .3}
CITY = {"power": NEW, "energy_at": {"roof": 7, "rear": 3}, "floor": {"low": 6, "entry": 3}, "doors": {"front_middle": 7, "three": 4, "front_rear": 1}, "door_1": {"double": 7, "single": 3},
        "door": {"swing_in": 5, "swing_out": 3, "plug": 3}, "window": {"fixed": 5, "flap": 4, "slider": 1}, "mirror": {"cameras": 3, "mirrors": 5, "one_each": 2, "pillar": 1},
        "rim": {"steel": 5, "cover": 4}, "bumper": {"parts": 5, "dark": 2, "body": 2}, "seat": "city", "sign_colour": AMBER}
CITY_ON = {"at_side": {"advert": .2}, "on_roof": {"hatch": .4}}
OUT = {**CITY, "power": {"battery": 4, "diesel": 6, "gas": 1}, "floor": {"entry": 1}, "doors": {"front_middle": 1}, "seat": {"city": 3, "travel": 2}, "mirror": {"mirrors": 6, "cameras": 2, "one_each": 2}}
TOUR = {"power": "diesel", "mirror": {"ears": 7, "cameras": 2, "mirrors": 1}, "rim": {"alloy": 6, "cover": 2, "steel": 1}, "seat": "travel", "bumper": {"body": 6, "parts": 2}, "mirror_shell": {"body": 5, "black": 4}}
TOUR_ON = {"on_roof": {"antenna": .3}, "inside": {"toilet": .5, "kitchen": .3, "luggage": .3}, "at_rear": {"ski_box": .12, "bike_rack": .08, "tow_bar": .15}}
DECKS = {"power": "diesel", "length": {"l1": 3, "l2": 6}, "mirror": {"mirrors": 6, "cameras": 3}, "rim": {"alloy": 6, "cover": 2}}
OLD_CITY = {"length": {"l1": 1}, "doors": {"front_middle": 6, "three": 2}, "door": {"folding": 6, "swing_out": 1}, "sign_colour": {"white": 1}, "rim": {"old": 5, "steel": 2}}
OLD_TOUR = {"length": {"l1": 3, "l2": 5}, "rim": {"old": 4, "steel": 3, "cover": 2}, "seat": "travel"}
HIGH = {"floor": "high", "power": "diesel", "doors": {"front_middle": 1}, "seat": "travel"}

# How the paint of each work is spread (schemes of ``paint.BUS``)
REGION = {"one": 30, "line": 16, "broad": 16, "swoosh": 22, "halves": 10, "fade": 6}
PLAIN = {"white": 40, "one": 50, "line": 10}
HOLIDAY = {"letters": 26, "swoosh": 26, "one": 16, "white": 8, "broad": 10, "diagonal": 8, "fine": 4, "fade": 6}
TIME = {"one": 40, "line": 60}
PALE = ("RAL 9016", "RAL 9010", "RAL 9001", "RAL 1015", "RAL 7035", "RAL 9002")
BRIGHT = ("RAL 5015", "RAL 6018", "RAL 3020", "RAL 1021", "RAL 2004", "RAL 5010", "RAL 4006")

USES = (
    Use("city", "City line", {"town": 10, "station": 8, "airport": 1.5}, weight=10, schemes=REGION, dirt=(.03, .35), ways=(
        Way(9, {"bus_city": 1}, {**CITY, "length": {"l1": 1, "l2": 3, "l3": 7}}, CITY_ON),
        Way(1, {"bus_double_city": 1}, {"power": {"battery": 5, "hybrid": 3, "diesel": 2}, "doors": {"front_middle": 5, "three": 1}, "length": {"l1": 5, "l2": 3}, "mirror": {"mirrors": 5, "cameras": 3}, "seat": "city", "sign_colour": AMBER}, {"at_side": {"advert": .2}}),
        Way(4, {"bus_articulated": 1}, {**{n: t for n, t in CITY.items() if n not in ("floor", "doors")}, "doors": {"half": 6, "four": 3, "three": 2}, "length": {"l1": 6, "l2": 3}}, CITY_ON, since=NEXT))),
    Use("region", "Regional line", {"country": 10, "town": 4, "station": 7, "motorway": 2}, weight=8, schemes=REGION, dirt=(.05, .5), ways=(
        Way(5, {"bus_city": 1}, {**OUT, "length": {"l3": 6, "l4": 4}}, {"on_roof": {"hatch": .4}}, ("country",)),
        Way(8, {"bus_regional": 1}, {"length": {"l1": 1, "l2": 6, "l3": 3, "l4": 2, "l5": 1.5}, "floor": {"entry": 6, "high": 3}, "power": {"battery": 3, "diesel": 6, "gas": 1}}, {"on_roof": {"antenna": .3}}, ("country",), since=NEXT))),
    Use("express", "Express line", {"motorway": 5, "station": 4, "airport": 3, "country": 2}, weight=4, schemes={"one": 34, "swoosh": 26, "broad": 16, "halves": 14, "diagonal": 10}, colours=BRIGHT, dirt=(.05, .4), ways=(
        Way(4, {"bus_double_coach": 1}, DECKS, {"on_roof": {"antenna": .3}, "inside": {"toilet": .4}}, ("express",)),
        Way(4, {"bus_coach": 1}, {**TOUR, "length": {"l2": 4, "l3": 4, "l5": 2}}, {"on_roof": {"antenna": .4}}, ("express",)),
        Way(5, {"bus_regional": 1}, {**HIGH, "length": {"l3": 4, "l4": 4, "l5": 3}}, {}, ("express",), since=NEXT))),
    Use("school_run", "School", {"town": 3, "country": 5}, weight=3, schemes={"one": 60, "white": 25, "line": 15}, colours=(*PALE, "RAL 1021"), dirt=(.1, .5), ways=(
        Way(4, {"bus_old_coach": 1}, {**OLD_TOUR, "length": {"l2": 1}}, {}, SCHOOL),
        Way(3, {"bus_coach": 1}, {**TOUR, "length": {"l1": 3, "l2": 5}, "floor": "high", "rim": {"steel": 5, "cover": 3}, "mirror_shell": "black"}, {"inside": {"-toilet": 1.0}}, SCHOOL),
        Way(2, {"bus_old_city": 1}, OLD_CITY, {}, SCHOOL),
        Way(6, {"bus_regional": 1}, {**HIGH, "length": {"l2": 5, "l3": 4}}, {}, SCHOOL, since=NEXT))),
    Use("holiday", "Holiday coach", {"motorway": 10, "hotel": 10, "port": 6, "airport": 4, "town": 1.5}, weight=8, schemes=HOLIDAY, dirt=(.02, .4), ways=(
        Way(8, {"bus_coach": 1}, {**TOUR, "length": {"l1": .7, "l2": 4, "l3": 5, "l4": 3, "l5": 4, "l6": 1}, "floor": {"high": 6, "extra": 4}}, TOUR_ON, ("", "", *FAR)),
        Way(2.5, {"bus_double_coach": 1}, DECKS, {"inside": {"toilet": .6, "kitchen": .3}, "on_roof": {"antenna": .3}, "at_rear": {"ski_box": .06}}, ("", "", *FAR)),
        Way(1, {"bus_old_coach": 1}, OLD_TOUR, {"at_rear": {"bike_rack": .1}}, ("", *FAR)))),
    Use("shuttle", "Airport and hotel shuttle", {"airport": 10, "hotel": 5, "station": 1}, weight=2, schemes=REGION, colours=BRIGHT, dirt=(.02, .25), ways=(
        Way(5, {"bus_city": 1}, {**CITY, "floor": "low", "length": {"l2": 4, "l3": 5}}, {"inside": {"luggage": .9}}, ("Terminal 1", "Terminal 2", "Airport shuttle", "P3 Long stay", "Airport hotels")),
        Way(2, {"bus_coach": 1}, {**TOUR, "length": {"l1": 4, "l2": 5}}, {}, ("Airport shuttle", "Airport hotels", "City - Airport")))),
    Use("crew", "Crew bus", {"site": 10, "wind": 10, "industry": 5, "port": 5}, weight=2.5, schemes=PLAIN, colours=PALE, dirt=(.35, .9), ways=(
        Way(5, {"bus_coach": 1}, {**TOUR, "length": {"l1": 6, "l2": 4}, "floor": "high", "rim": {"steel": 6, "cover": 2}, "mirror": {"mirrors": 5, "ears": 4}, "mirror_shell": "black", "bumper": {"dark": 5, "parts": 3}}, {"inside": {"-toilet": .8}, "at_rear": {"tow_bar": .3}}, CREW),
        Way(4, {"bus_old_coach": 1}, {**OLD_TOUR, "length": {"l1": 6, "l2": 3}}, {"at_rear": {"tow_bar": .3}}, CREW),
        Way(2, {"bus_city": 1}, {**OUT, "length": {"l1": 5, "l2": 4}, "power": "diesel", "mirror": "mirrors", "bumper": "dark", "rim": "steel"}, {}, CREW),
        Way(5, {"bus_regional": 1}, {**HIGH, "length": {"l1": 5, "l2": 4}, "rim": "steel"}, {}, CREW, since=NEXT))),
    Use("rail", "In place of trains", {"station": 6}, weight=2, schemes={"one": 34, "white": 22, "swoosh": 14, "letters": 16, "line": 14}, dirt=(.05, .5), ways=(
        Way(4, {"bus_coach": 1}, {**TOUR, "length": {"l2": 5, "l3": 5, "l5": 2}}, {}, RAIL),
        Way(3, {"bus_city": 1}, {**CITY, "length": {"l3": 1}}, {}, RAIL),
        Way(1.5, {"bus_double_coach": 1}, DECKS, {}, RAIL),
        Way(1.5, {"bus_old_coach": 1}, {**OLD_TOUR, "length": {"l2": 1}}, {}, RAIL),
        Way(1, {"bus_old_city": 1}, OLD_CITY, {}, RAIL),
        Way(3, {"bus_regional": 1}, {"length": {"l2": 5, "l3": 4}, "floor": {"entry": 4, "high": 5}, "power": "diesel"}, {}, RAIL, since=NEXT))),
    Use("driving", "Driving school", {"town": 1.5, "industry": 1.5}, weight=.7, schemes=PLAIN, colours=("RAL 9016", "RAL 1021", "RAL 9010", "RAL 5015"), dirt=(.05, .35), ways=(
        Way(4, {"bus_old_city": 1}, OLD_CITY, {}, ("Driving school",)),
        Way(3, {"bus_city": 1}, {**OUT, "power": "diesel", "length": {"l3": 1}, "mirror": "mirrors"}, {}, ("Driving school",)),
        Way(3, {"bus_coach": 1}, {**TOUR, "length": {"l2": 5, "l3": 2}, "mirror": "mirrors"}, {}, ("Driving school",)))),
    Use("sights", "Sightseeing", {"town": 1.5, "port": 1.5, "hotel": 1}, weight=1, schemes={"halves": 6, "swoosh": 6, "diagonal": 4, "one": 4, "fade": 2}, colours=("RAL 3020", "RAL 1021", "RAL 5015", "RAL 4006"), dirt=(.02, .3), ways=(
        Way(6, {"bus_double_city": 1}, {"length": "l1", "power": {"battery": 5, "diesel": 4}, "window": {"flap": 6, "fixed": 2}, "mirror": "mirrors", "seat": "city"}, {}, ("City tour", "Sightseeing", "Harbour tour")),
        Way(1.5, {"bus_old_city": 1}, OLD_CITY, {}, ("City tour", "Harbour tour")))),
    Use("library", "Mobile library or shop", {"country": 1, "town": .8}, weight=.5, schemes={"swoosh": 6, "halves": 4, "diagonal": 4, "one": 3}, dirt=(.05, .35), ways=(
        Way(5, {"bus_city": 1}, {**OUT, "length": {"l2": 5, "l3": 4}, "doors": "front_middle", "panes": "closed", "seat": "none", "power": {"diesel": 5, "battery": 3}, "mirror": "mirrors"}, {"on_roof": {"hatch": 1.0}, "inside": {"-wheelchair": 1.0}, "at_side": {"-advert": 1.0}},
            ("Library", "Mobile library", "Village shop")),
        Way(3, {"bus_old_city": 1}, {**OLD_CITY, "doors": "front_middle", "panes": "closed", "seat": "none"}, {}, ("Library", "Village shop")))),
    Use("camper", "Camper made of a bus", {"country": 1, "hotel": .2, "port": .5}, weight=.5, schemes={"line": 5, "halves": 4, "fade": 3, "one": 4}, colours=("RAL 6021", "RAL 5024", "RAL 1002", "RAL 8023", "RAL 6011", "RAL 3012", "RAL 1015"), dirt=(.15, .6), ways=(
        Way(6, {"bus_old_coach": 1}, {**OLD_TOUR, "panes": "rear_closed", "seat": "none"}, {"at_rear": {"bike_rack": .7}, "on_roof": {"hatch": 1.0}}, ("", "", "Anywhere", "Home")),
        Way(2, {"bus_old_city": 1}, {**OLD_CITY, "panes": "rear_closed", "seat": "none"}, {"at_rear": {"bike_rack": .6}}, ("", "Anywhere", "Home")))),
    Use("museum", "A restored old one", {"town": .7, "country": 1, "station": .3}, weight=.7, schemes=TIME, dirt=(0.0, .08), ways=(
        Way(5, {"bus_old_city": 1}, OLD_CITY, {}, ("town",)),
        Way(4, {"bus_old_coach": 1}, OLD_TOUR, {}, ("Day trip", "", "Excursion")))),
)
LINES = ("town", "country", "express")                                      # words of ``Way.signs`` that stand for a line of its own


# --------------------------------------------------------------------------------------------- asking the table
def use(i: str) -> Optional[Use]:
    return next((u for u in USES if u.id == i), None)


def uses(place: str = "", version: int = 0) -> list:
    """The uses that can be drawn, at a place or anywhere, the most common first."""
    v = version or VERSION
    got = [(u.places.get(place, 0) if place else u.weight, u) for u in USES if u.since <= v and any(w.since <= v for w in u.ways)]
    return [u for w, u in sorted(got, key=lambda e: (-e[0], e[1].id)) if w > 0]


def meant(hold: dict) -> bool:
    """Is it a bus that is asked for, by its type, its group or its work?"""
    ids = lambda n: set(v) if isinstance(v := hold.get(n) or (), (dict, list, tuple, set)) else {v}      # noqa: E731
    return "bus" in ids("group") | ids("kind") or any(use(i) for i in ids("use")) or any((d := SP.design(i)) is not None and d.kind == "bus" for i in ids("design"))


def draws(design: str, version: int = 0) -> bool:
    """Is this type in the table?"""
    return any(design in table(w.design, version or VERSION) for u in USES for w in u.ways if w.since <= (version or VERSION))


# --------------------------------------------------------------------------------------------- one bus
class _Hold:
    """What is held: any choice of a bus by its id (one value, several, how often each) beside what ``spec.random_spec`` knows."""

    def __init__(self, hold):
        self.h = {n: v for n, v in (hold or {}).items() if v is not None}
        self.version = int(self.h.get("version") or VERSION)

    def of(self, name: str) -> Optional[dict]:
        v = self.h.get(name)
        return None if v is None else {i: w for i, w in v.items() if w > 0} if isinstance(v, dict) else {i: 1 for i in (v if isinstance(v, (list, tuple, set)) else (v,))}

    def among(self, name: str, t: dict) -> dict:
        """The table as far as it is held; held and not in the table: that all the same."""
        h = self.of(name)
        if h is None:
            return t
        return {i: h[i] if isinstance(self.h[name], dict) else t[i] for i in h if i in t} or h

    def misses(self, w: Way) -> int:
        """How many held choices this way does not have."""
        return sum(not set(h) & set(t if isinstance(t, dict) else (t,)) for n, t in w.choose.items() if (isinstance(t, (dict, str)) and (h := self.of(n)) is not None))


def random_bus(seed: int, hold: Optional[dict] = None, designs: Optional[tuple] = None) -> dict:
    """The bus of this number. ``designs``: the only types there are (``random_spec`` says which are on offer)."""
    H = _Hold(hold)
    held = H.of("design")
    ok = set(designs if designs is not None else (d.id for d in SP.designs_of("bus", offered=held is None)))
    ok = {i for i in ok if held is None or i in held}
    if not set(H.of("kind") or ("bus",)) & {"bus"} or not set(H.of("group") or ("bus",)) & {"bus"}:
        ok = set()
    ways = _ways(H, ok)
    if not ways:
        raise ValueError("No vehicle fits what is held")
    wish, place = H.h.get("use"), H.h.get("place")
    often = {u.id: wish[u.id] if isinstance(wish, dict) else (u.places.get(place, 0) if place else u.weight) or 1e-6 for u in USES if any(i == u.id for i, _n in ways)}
    for k in range(TRIES):
        s = seed if k == 0 else f"{seed}~{k}"
        u = use(pick(s, "use", list(often.items())))
        n = pick(s, "way", [(n, sum(table(w.design, H.version).get(i, 0) > 0 for i in ok) and w.weight or 1e-6) for n, w in enumerate(u.ways) if (u.id, n) in ways])
        got = _throw(s, u, u.ways[n], H, ok)
        if got is not None:
            return _dress(seed, got, u, H)
    raise ValueError("No vehicle fits what is held")


def _ways(H: _Hold, ok: set) -> set:
    """{(use, number of its way)} that come nearest to what is held."""
    here, place, best = {}, H.h.get("place"), H.of("use")
    for u in USES:
        if u.since > H.version or best is not None and u.id not in best or place and best is None and not u.places.get(place):
            continue
        for n, w in enumerate(u.ways):
            if w.since <= H.version and set(table(w.design, H.version)) & ok:
                here[u.id, n] = H.misses(w)
    least = min(here.values(), default=0)
    return {k for k, m in here.items() if m == least}


def _throw(s, u: Use, w: Way, H: _Hold, ok: set) -> Optional[dict]:
    """One bus for this use and way, or None when something had to give way that is held."""
    v = H.version
    did = pick(s, "design", [(i, x) for i, x in H.among("design", table(w.design, v)).items() if i in ok])
    if did is None:
        return None
    frame = SP.design(did).frame
    t = {**SP.new("bus", design=did), "use": u.id}
    asked = {n: x for n, x in H.h.items() if n not in _OTHER and n not in SP._COMMON and n not in ("scheme", "colours", "kit")}
    lead = [n for n in frame.lead if n in w.choose or n in asked]
    names = [*lead, *(n for n in dict.fromkeys([*w.choose, *asked]) if n not in lead)]
    keep = {"design"}
    for name in names:
        f, held = frame.field(t, name), asked.get(name)
        if f is None:
            if held is not None:
                return None
            continue
        if f.sort == "one":
            want = w.choose.get(name, {})
            want = H.among(name, table(want, v) if isinstance(want, dict) else {want: 1})
            left = [(i, x) for i, x in want.items() if i in f.ids()]
            got = pick(s, name, left)
            while got is not None and got != t.get(name) and frame.why_not(t, name, got) and held is None:
                left = [q for q in left if q[0] != got]
                got = pick(s, name, left)
            if got is None:
                if held is not None:
                    return None
                continue
            t = frame._with(t, name, got)
        elif held is not None:
            t = {**t, name: list(held) if f.sort == "several" else held[0] if isinstance(held, (list, tuple)) else held}
            if not f.takes(t[name]):
                raise ValueError("No vehicle fits what is held")
        elif f.sort == "number":
            lo, hi = w.choose[name]
            t = {**t, name: f.on_step(lo + (hi - lo) * draw(s, name))}
        if held is not None:
            keep.add(name)
    if w.signs and "sign" not in asked and frame.field(t, "sign") is not None:
        t["sign"] = sign(s, w.signs)
    elif not w.signs and "sign" not in asked:
        t["sign"] = line(s)
    if "number" not in asked and "bus_old" not in did and u.id in ("city", "region", "express", "shuttle") and draw(s, "number") < .7:
        t["number"] = str(1000 + int(draw(s, "which number") * 8999))
    try:
        t = frame.give_way(t, keep)[0]
    except ValueError:
        return None
    if any(t.get(n) not in H.of(n) for n in asked if (f := frame.field(t, n)) is not None and f.sort == "one"):
        return None
    t = _things(s, t, frame, w, asked, v)
    return t if not SP.problems(t) and not SP.legal(t) else None


def sign(s, signs: tuple) -> str:
    got = signs[int(draw(s, "sign") * len(signs))]
    return line(s, got) if got in LINES else got


def _things(s, t: dict, frame, w: Way, asked: dict, version: int) -> dict:
    """What is on it beside the usual things: each by its own chance, and only where it fits."""
    for name, chances in w.things.items():
        f = frame.field(t, name)
        if f is None or name in asked:
            continue
        chances = table(chances, version)
        usual = [e for e in SP.value(t, name) or ()]
        have = [e for e in usual if draw(s, name, "-" + entry(e)[0]) >= chances.get("-" + entry(e)[0], 0)]
        for i, chance in chances.items():
            if f.option(i) is not None and i not in [entry(e)[0] for e in usual] and draw(s, name, i) < chance and not frame.why_not({**t, name: list(have)}, name, i):
                have.append(i)
        if have != usual:
            t = {**t, name: have}
    return t


def dress_again(seed: int, sp: dict, hold: Optional[dict] = None) -> dict:
    """The same bus, painted, dirty and with a plate as number ``seed`` of its use has them (one shape among many)."""
    return _dress(seed, sp, use(sp["use"]), _Hold(hold))


def _dress(seed, t: dict, u: Use, H: _Hold) -> dict:
    """Paint, dirt, lamps and plate."""
    from . import paint
    h = H.h
    if isinstance(h.get("paint"), dict):
        look = dict(h["paint"])
    else:
        fit = [s for s in paint.schemes(t) if "double" not in t["design"] or H.of("scheme") is not None or s not in ("broad", "fine", "line")]        # (a low stripe hides behind the windows of a lower deck)
        scheme = pick(seed, "use scheme", [(i, x) for i, x in H.among("scheme", table(u.schemes, H.version)).items() if i in fit]) or ("one" if "one" in fit else fit[0])
        mine = tuple(H.of("colours") or ())
        if mine and H.of("scheme") is None and scheme not in ("one", "line"):
            scheme = "one"
        if h.get("kit") and H.of("scheme") is None:
            scheme = "company"
        look = paint.random_paint(seed, t, (scheme,), mine or None, tuple(h["kit"]) if h.get("kit") else None)
        if u.colours and not mine and scheme not in ("white", "company"):       # (the work's own colours, and others that go with each)
            c1 = look["c1"] = pick(seed, "use colour", [(c, 1) for c in u.colours])
            if scheme not in ("one", "letters"):
                ok = [c for c in GOES.get("RAL 900" if c1 == "RAL 9005" else "RAL 90" if c1.startswith("RAL 90") else c1[:5], ("RAL 9010", "RAL 7016", "RAL 9006")) if c != c1]
                look["c2"] = pick(seed, "goes", [(c, 1) for c in ok])
                look["c3"] = pick(seed, "goes too", [(c, 1) for c in (*ok, "RAL 9010") if c not in (c1, look["c2"])])
    if u.id == "museum" and "paint" not in h:
        look.pop("wear", None)
    lo, hi = u.dirt
    return {**t, "paint": look, "dirt": float(h["dirt"]) if "dirt" in h else round(lo + (hi - lo) * draw(seed, "dirt") ** 1.5, 2),
            "state": h.get("state") or u.lamps, "seed": seed, "plate": paint.plate_text(seed)}


# --------------------------------------------------------------------------------------------- a row of them
def set_up(sp: dict) -> tuple:
    """What a bus is built like, without paint and sign: equal = the same bus."""
    return tuple(str(sp.get(n)) for n in ("design", "length", "floor", "doors", "power", "window", "panes", "mirror", "rim", "on_roof", "at_rear", "at_side"))


APART = 10                          # none is the same as one of the nine before it


def several(n: int, seed: int, hold: Optional[dict] = None, fleet: bool = False) -> list:
    """``n`` buses side by side, no two alike as far as what is held leaves enough different ones. ``fleet``: all of one owner – one type and one paint."""
    out, seen, hold = [], [], {"group": "bus", **(hold or {})}
    for k in range(n):
        best = None
        for q in range(TRIES):
            sp = random_bus(int(draw(seed, "row", k, q) * 2 ** 31), hold)
            key = set_up(sp) + (() if fleet else (sp["paint"].get("scheme"), sp["paint"].get("c1")))
            last = max((i for i, e in enumerate(seen) if e == key), default=-1)
            if best is None or last < best[0]:
                best = (last, sp, key)
            if last < 0 or not fleet and last <= k - APART:
                break
        if fleet and k == 0:
            hold = {**hold, "paint": best[1]["paint"], "design": best[1]["design"]}
        out.append(best[1])
        seen.append(best[2])
    return out
