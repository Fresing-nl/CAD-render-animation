"""Trains at random and ready ones, by what they are for (task 0905g; no Blender).

A **use** (``Use``) builds a whole train out of ready sorts of vehicles: what pulls it, which wagons, how many of each behind one another, as such trains are seen; then
``dress`` gives every vehicle its paint, dirt, number and containers. ``random_train(seed, use)`` = one spec for the page (``train_row``), the same for the same number.
Only what is on offer (``train_row.on_offer``) is drawn: for a use without its vehicles
``why_not`` has a sentence; it works by itself once they are drawn.

``READY`` = the ready trains of the vehicle page; one whose vehicles are not all drawn yet is left out. ``cut`` = standing wagons, for a yard.
How many of each and how often: estimates from what one sees on Dutch and German main lines, no counts; the lengths stay under 740 m, the longest goods train in Europe
as a rule (``tasks/0905/REF-trains.md``).
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

from . import consist as T, paint, spec as SP, train_row as R
from .spec import draw, pick

LONGEST = 740.0                             # metres
TRIES = 12
BOX = {"blue": 5, "rust": 5, "grey": 4, "green": 2, "orange": 3, "white": 3, "sand": 1, "navy": 2, "brown": 2}      # a container's colour, how often
WORN = {"RAL 8012": 5, "RAL 7016": 3, "RAL 7030": 2, "RAL 3009": 2, "RAL 5010": 1.5, "RAL 6005": 1}                # wagons beside their own colour
GOODS = {"electric": 8, "electric_nose": 3, "electric_second": 2, "electric_six": 1, "diesel_six": 2, "dual_four": 1.5, "dual_six": 1}
DIESEL = {"diesel_six": 4, "diesel_dutch": 3, "diesel_hood": 3, "diesel_middle": 2, "diesel_two_cabs": 1, "dual_four": 1}
SHUNT = {"diesel_dutch": 3, "diesel_hood": 3, "shunter_four": 2, "shunter_new": 2, "diesel_middle": 1}
FAST = {"electric": 6, "electric_nose": 3, "electric_second": 1}
CONTAINERS = {"unit:container_90": 6, "unit:container_80": 3, "container_60": 5, "container_40": 1, "container_80": 1, "unit:pocket": 2}
BULK = {"hopper": 4, "tank": 5, "tank_gas": 2, "hopper_grain": 3, "silo": 2, "open_large": 2}
MIXED = {"sliding_four": 5, "sliding_two": 3, "box_four": 2, "box_two": 1.5, "open": 3, "tank": 3, "flat_stakes": 3, "timber": 2, "coils": 3, "container_60": 2, "silo": 1.5, "flat_six": 1,
         "tank_gas": 1, "hopper_grain": 1}
WORK = {"hopper_ballast": 6, "tipping": 3, "flat_stakes": 3, "open": 2, "container_60": 1}
YARD = {**MIXED, "hopper": 2, "container_40": 2, "container_80": 1, "unit:container_90": 2, "unit:container_80": 1, "hopper_ballast": 1}
COACHES = {"unit:intercity": 3, "unit:double_deck": 4, "unit:regional": 4, "coach": 2, "unit:light": 1}


@dataclass(frozen=True)
class Use:
    id: str
    label: str
    about: str
    needs: tuple                            # tables: one of each has to be on offer; (table, n): so many sorts of it
    make: Callable                          # (seed) -> [(pick, how many, turned)]
    weight: float = 1.0


# --------------------------------------------------------------------------------------------- which vehicles
def has(what: str) -> bool:
    got = R.on_offer()
    return what[5:] in got["units"] if what.startswith("unit:") else what in got["starts"]


def table(t: dict) -> dict:
    """What of it is on offer."""
    return {k: w for k, w in t.items() if has(k)}


def one(seed, what: str, t: dict) -> str:
    return pick(seed, what, list(table(t).items()))


def number(seed, what: str, lo: int, hi: int) -> int:
    return lo + int(draw(seed, what) * (hi - lo + 1))


def _heads(seed, t: dict, two: float) -> list:
    """What pulls it: one locomotive, or (this often) two of a kind."""
    return [(one(seed, "head", t), 2 if draw(seed, "two heads") < two else 1, False)]


def _blocks(seed, t: dict, total: int, sorts: int, lo: int, hi: int) -> list:
    """Wagons in blocks, as the customers had them put together."""
    left, chosen = dict(table(t)), []
    while left and len(chosen) < sorts:
        chosen.append(pick(seed, f"sort {len(chosen)}", list(left.items())))
        left.pop(chosen[-1])
    out, n, k = [], 0, 0
    while n < total and k < 60:
        w = chosen[k] if k < len(chosen) else pick(seed, f"block {k}", [(c, t[c]) for c in chosen if len(chosen) == 1 or not out or c != out[-1][0]])
        m = min(number(seed, f"long {k}", lo, hi), total - n)
        out.append((w, m, False))
        n, k = n + m * (2 if w.startswith("unit:") else 1), k + 1
    return out


def _container(seed) -> list:
    return [*_heads(seed, GOODS, .15), *_blocks(seed, CONTAINERS, number(seed, "wagons", 12, 26), number(seed, "sorts", 1, 3), 2, 6)]


def _bulk(seed) -> list:
    return [*_heads(seed, GOODS, .3), *_blocks(seed, BULK, number(seed, "wagons", 12, 26), 1, 30, 30)]


def _mixed(seed) -> list:
    return [*_heads(seed, GOODS, .1), *_blocks(seed, MIXED, number(seed, "wagons", 10, 22), number(seed, "sorts", 4, 7), 1, 5)]


def _work(seed) -> list:
    return [*_heads(seed, DIESEL, .2), *_blocks(seed, WORK, number(seed, "wagons", 5, 12), number(seed, "sorts", 2, 3), 2, 6)]


def _sets(t: dict, two: float) -> Callable:
    """A ready row, now and then two of them coupled."""
    return lambda seed: [(one(seed, "set", t), 2 if draw(seed, "two sets") < two else 1, False)]


def _intercity(seed) -> list:
    w = one(seed, "what", {"unit:intercity": 4, "unit:double_deck": 5, "coach": 3})
    if w != "coach" or not table(FAST):
        return [(w, 2 if w == "unit:intercity" and draw(seed, "two sets") < .5 else 1, False)] if w != "coach" else [("coach", 1, False)]
    tail = [("coach_cab", 1, True)] if has("coach_cab") and draw(seed, "cab") < .6 else []
    return [*_heads(seed, FAST, 0.0), ("coach", number(seed, "coaches", 5, 9), False), *tail]


def _night(seed) -> list:
    return [*_heads(seed, FAST, 0.0), ("sleeper", number(seed, "sleepers", 3, 7), False), ("coach", number(seed, "coaches", 1, 4), False)]


USES = (
    Use("container", "Container train", "one or two locomotives, up to 26 wagons with containers, each another colour", (GOODS, CONTAINERS), _container, 5),
    Use("bulk", "Bulk train", "all wagons alike: ore, grain, oil, gas or cement", (GOODS, BULK), _bulk, 4),
    Use("mixed", "Mixed goods train", "blocks of sliding walls, tanks, coils, timber and more, each with its own customer", (GOODS, (MIXED, 4)), _mixed, 4),
    Use("regional", "Regional train", "one or two short trains that stop everywhere", ({"unit:regional": 6, "unit:light": 2, "diesel_car": 1.5},), _sets({"unit:regional": 6, "unit:light": 2, "diesel_car": 1.5}, .45), 4),
    Use("intercity", "Intercity train", "a train in one piece, or a locomotive with coaches", ({"unit:intercity": 4, "unit:double_deck": 5, "coach": 3},), _intercity, 4),
    Use("work", "Work train", "a diesel with ballast hoppers, tipping wagons and flat wagons", (DIESEL, (WORK, 2)), _work, 2),
    Use("fast", "High speed train", "200 m, now and then two coupled", ({"unit:fast": 3, "unit:fast_shared": 2},), _sets({"unit:fast": 3, "unit:fast_shared": 2}, .2), 1.5),
    Use("night", "Night train", "a locomotive, sleeping coaches and seats behind them", (FAST, {"sleeper": 1}, {"coach": 1}), _night, 1),
    Use("metro", "Metro", "a train of three or six cars", ({"unit:metro": 1},), _sets({"unit:metro": 1}, 0.0), 1),
    Use("tram", "Tram", "a low-floor tram of three to seven bodies, or an old one", ({"unit:tram": 6, "tram_old": 1},), _sets({"unit:tram": 6, "tram_old": 1}, .1), 1.5),
)


def use(i: str) -> Use | None:
    return next((u for u in USES if u.id == i), None)


def why_not(u: Use) -> str:
    """Why this version cannot make it yet; "" = it can."""
    return "" if all(len(table(t[0])) >= t[1] if isinstance(t, tuple) else table(t) for t in u.needs) else "Its vehicles are not drawn yet: they come with a later update"


def uses() -> list:
    return [u for u in USES if not why_not(u)]


# --------------------------------------------------------------------------------------------- how they look
def _paint(seed, sp: dict) -> dict:
    """The paint of a locomotive or a train in one piece."""
    return paint.random_paint(seed, sp, held=[s for s in paint.USES["rail"] if s not in ("works", "white")])


def _boxes(seed, sp: dict) -> dict:
    """Other containers on it: colour, height, which goes first. Their size and weight stay, so what fits before fits now."""
    f = SP.field_of(sp, "loads")
    if f is None:
        return sp
    have = [SP.entry(e) for e in SP.value(sp, "loads") or ()]
    if not have or any(e is None for e in have):
        return sp
    out = []
    for k, (i, own) in enumerate(have):
        o = f.option(i)
        kinds = {g.id: g for g in o.fields} if o is not None else {}
        if "colour" in kinds:
            own = {**own, "colour": pick(seed, f"box {k}", [(c, w) for c, w in BOX.items() if c in kinds["colour"].ids()])}
            if "tall" in kinds:
                own["tall"] = kinds["tall"].ids()[draw(seed, f"tall {k}") < .5]
        out.append([i, own])
    if draw(seed, "which first") < .5:
        out.reverse()
    new = {**sp, "loads": out}
    return new if not SP.problems(new) else sp


def dress(those: list, seed, colours: dict | None = None) -> list:
    """Paint, dirt, number and containers of its own for each; a unit wears one paint. ``colours``: {design: a paint} that is fixed."""
    out, known, sets = [], dict(colours or {}), {}
    for k, c in enumerate(those):
        sp, d = c["v"], SP.design_of(c["v"])
        own = {"seed": int(draw(seed, "seed", k) * 2 ** 31)}
        if c["set"] and sp["kind"] != "rail_wagon":
            sort = next(q["v"]["design"] for q in those if q["set"] == c["set"])
            if sort not in sets:                                          # (two of a kind coupled look alike)
                sets[sort] = known.get(sort) or _paint(f"{seed} set {sort}", sp), round(.05 + .25 * draw(seed, "dirt", sort), 2)
            own["paint"], own["dirt"] = dict(sets[sort][0]), sets[sort][1]
        elif sp["kind"] == "rail_wagon":
            if d.id not in known:                                         # a block of one owner's colour, and some of others among them
                known[d.id] = {"scheme": "one", "c1": d.colour if draw(seed, "own colour", d.id) < .55 else pick(seed, f"colour {d.id}", list(WORN.items()))}
            pt = known[d.id]
            if d.id not in (colours or {}) and draw(seed, "stranger", k) < .14:
                pt = {"scheme": "one", "c1": pick(seed, f"stranger {k}", list(WORN.items()))}
            if c["set"] and k and those[k - 1]["set"] == c["set"]:
                pt = out[-1]["v"]["paint"]
            own["paint"], own["dirt"] = dict(pt), round(.2 + .6 * draw(seed, "dirt", k), 2)
        else:
            if d.id not in known:
                known[d.id] = _paint(f"{seed} {d.id}", sp)
            own["paint"], own["dirt"] = dict(known[d.id]), round(.08 + .3 * draw(seed, "dirt", k), 2)
        out.append({**c, "v": _boxes(own["seed"], {**sp, **own})})
    return out


def built(items) -> list:
    """The vehicles of [(pick, how many, turned)]."""
    t = {"fmt": T.FORMAT, "cars": []}
    for what, n, way in items:
        t = T.add(t, (T.unit(what[5:]) if what.startswith("unit:") else what, n), None, way)
    return t["cars"]


def _length_drawn(seed, those: list) -> list:
    """Units with another length now and then: "Regional train, 4 cars"."""
    whole = R.made(those)
    for a, _b in reversed(R.groups(whole)):
        got = R.lengths(whole, a)
        if got and those[a]["v"]["kind"] != "rail_wagon":
            whole = R.count(whole, a, got[int(draw(seed, "cars", those[a]["v"]["design"]) * len(got))])
    return R.cars(whole)


def random_train(seed: int, what: str = "", place=None) -> dict:
    """A train of this use, "" = of any. ``ValueError``, a sentence, when its vehicles are not there yet."""
    u = use(what) if what else use(pick(seed, "use", [(u.id, u.weight) for u in uses()]) or "")
    if u is None:
        raise ValueError("There are no trains to choose yet")
    if why_not(u):
        raise ValueError(f"{u.label}: {why_not(u)[:1].lower() + why_not(u)[1:]}")
    if place and u.id in ("metro", "tram"):
        from . import city_fleet
        return city_fleet.for_line(*place, u.id).train(seed)
    why = ""
    for k in range(TRIES):
        s = seed if not k else f"{seed} {k}"
        those = _length_drawn(s, built(u.make(s)))
        while len(those) > 3 and (len(those) > R.MOST or R.row_of(R.made(those)).length > LONGEST or R.pulls(R.made(those))):
            a, _b = T.together({"cars": those}, len(those) - 1)          # shorter from the rear: too long, or too heavy for what pulls it
            if a < 2:
                break
            those = those[:a]
        got = R.made(dress(those, s))
        bad = SP.problems(got)
        if not bad:
            return {**got, "seed": got["seed"]}
        why = why or bad[0]
    raise ValueError(why)


# --------------------------------------------------------------------------------------------- standing wagons
CUTS = {"goods": ("Goods wagons", YARD), "container": ("Container wagons", CONTAINERS), "coaches": ("Coaches and trains", COACHES)}


def cut(seed, room: float, what: str = "goods") -> dict | None:
    """Wagons that stand coupled on ``room`` metres of a siding, None = not one fits."""
    those, k = [], 0
    while k < 24:
        w = one(seed, f"cut {k}", CUTS[what][1]) if draw(seed, "again", k) > .55 or not k else w                                  # noqa: F821 - set in the first round
        more = built([(w, 1, w[:5] != "unit:" and draw(seed, "way", k) < .5)])
        k += 1
        t = R.made([*those, *({**c, "set": c["set"] and c["set"] + k * 10} for c in more)])
        if SP.problems(t) or R.row_of(t).length > room:
            if those:
                break
            continue
        those = R.cars(t)
    return R.made(dress(those, seed)) if those else None


# --------------------------------------------------------------------------------------------- the ready ones
def _r(i, name, use_, items, seed, colours=None) -> tuple:
    return i, name, use_, items, seed, colours or {}


def _two(c1: str, c2: str, c3: str = "", scheme: str = "line") -> dict:
    return {"scheme": scheme, "c1": c1, "c2": c2, **({"c3": c3} if c3 else {})}


def _plain(c1: str) -> dict:
    return {"scheme": "one", "c1": c1}


READY = (
    _r("container_long", "Container train, 90 ft and 60 ft", "container", (("electric", 1, False), ("unit:container_90", 5, False), ("container_60", 7, False), ("unit:container_80", 4, False)), 11,
       {"rail_electric": _two("RAL 5010", "RAL 9010", "RAL 1021", "swoosh")}),
    _r("container_port", "Container shuttle from the port", "container", (("diesel_six", 1, False), ("container_60", 14, False)), 12, {"rail_diesel_six": _two("RAL 1021", "RAL 7016")}),
    _r("tanks", "Tank train", "bulk", (("electric", 1, False), ("tank", 18, False)), 13, {"rail_electric": _plain("RAL 3020"), "rail_tank": _plain("RAL 7035")}),
    _r("ore", "Ore train with two locomotives", "bulk", (("electric_nose", 2, False), ("hopper", 20, False)), 14, {"rail_electric_nose": _two("RAL 6005", "RAL 1021", scheme="cab")}),
    _r("mixed", "Mixed goods train", "mixed", (("electric_nose", 1, False), ("sliding_four", 3, False), ("coils", 3, False), ("tank", 2, False), ("timber", 3, False), ("open", 2, False),
                                               ("sliding_two", 2, False), ("container_60", 2, False)), 15, {"rail_electric_nose": _two("RAL 3020", "RAL 9010", "RAL 7016")}),
    _r("steel", "Steel train", "mixed", (("electric", 1, False), ("coils", 8, False), ("flat_six", 3, False), ("flat_stakes", 4, False)), 16, {"rail_electric": _two("RAL 7016", "RAL 2004", "RAL 9006", "diagonal")}),
    _r("ballast", "Work train with ballast", "work", (("diesel_dutch", 1, False), ("hopper_ballast", 8, False), ("flat_stakes", 2, False)), 17,
       {"rail_diesel_dutch": _plain("RAL 1021"), "rail_hopper_ballast": _plain("RAL 1007")}),
    _r("regional", "Regional train, two coupled", "regional", (("unit:regional", 2, False),), 18, {"rail_regional_end": _two("RAL 9010", "RAL 5010", "RAL 1021", "swoosh")}),
    _r("double", "Double deck intercity", "intercity", (("unit:double_deck", 1, False),), 19, {"rail_double_end": _two("RAL 1021", "RAL 5002")}),
    _r("coaches", "Intercity behind a locomotive", "intercity", (("electric", 1, False), ("coach", 7, False), ("coach_cab", 1, True)), 20,
       {"rail_electric": _two("RAL 3003", "RAL 7016"), "rail_coach": _two("RAL 3003", "RAL 7016"), "rail_coach_cab": _two("RAL 3003", "RAL 7016")}),
    _r("night", "Night train", "night", (("electric", 1, False), ("sleeper", 5, False), ("coach", 2, False)), 21,
       {"rail_electric": _plain("RAL 5004"), "rail_sleeper": _two("RAL 5004", "RAL 1015"), "rail_coach": _two("RAL 5004", "RAL 1015")}),
    _r("fast", "High speed train", "fast", (("unit:fast", 1, False),), 22, {"rail_fast_end": _two("RAL 9006", "RAL 3020", "RAL 7016", "broad")}),
)


@lru_cache(1)
def _ready(_n) -> tuple:
    from .city_fleet import FLEETS
    base = tuple((i, name, R.made(dress(built(items), seed, colours))) for i, name, _use, items, seed, colours in READY if all(has(w) for w, _n, _way in items))
    return base + tuple(("city_" + key, f"{f.use.title()} · {f.name}", f.train(1045)) for key, f in FLEETS.items()
                        if has("unit:" + f.use))


def ready() -> list:
    """[(id, name, train)] of those this version can make."""
    return [(i, n, dict(sp)) for i, n, sp in _ready(tuple(sorted(R.on_offer()["drawn"]))) if not SP.problems(sp)]
