"""A train on the vehicle page (task 0905g; no Blender). How the page, the files and the pictures ask for it: ``combination.py`` comes here for every rail vehicle.

A train is one spec like any other: its first vehicle's, with the whole train as ``consist.write`` puts it under ``"train"``. One vehicle by itself has no such word.
``cars(whole)`` = its vehicles as ``consist`` has them, ``made(cars)`` the way back; ``row_of(whole)`` = worked out. ``like`` = the vehicles one change goes to: all of the
same sort, a paint to the whole unit. What an app without this word opens is the first vehicle.

``on_offer()`` = what one can pick: a sort is on offer as soon as all of it but its couplings is drawn (its modules stand in ``trains``, not in ``trains_plain``), so
who draws a new one adds nothing here. A sort that only stands coupled, or comes in a ready row, is picked as that row.
"""
from __future__ import annotations

import re
from functools import lru_cache

from . import consist as T, spec as SP, train_frame as F, words

KEY = "train"
MOST = 60                                   # vehicles of one train on the page: an 800 m goods train
PAINTS = ("paint", "dirt")                  # what goes to a whole unit


def is_rail(sp) -> bool:
    return str(sp.get("kind", "")).startswith("rail_")


# --------------------------------------------------------------------------------------------- the text and its vehicles
@lru_cache(256)
def _read(text: str):
    return T.read(text)


@lru_cache(256)
def _row(text: str):
    return T.Row(_read(text))


def cars(whole: dict) -> list:
    """[{"v", "turned", "set"}] front to back; nobody changes them in place."""
    t = _read(whole[KEY]) if isinstance(whole.get(KEY), str) else None
    return list(t["cars"]) if t is not None and t["cars"] else [{"v": bare(whole), "turned": False, "set": 0}]


def bare(sp: dict) -> dict:
    return {k: v for k, v in sp.items() if k not in (KEY, "trailer")}


def text(those: list) -> str:
    return T.write({"fmt": T.FORMAT, "cars": those})


def made(those: list) -> dict:
    """One spec of them all."""
    one = {**those[0], "v": bare(those[0]["v"])}
    if len(those) == 1 and not one["turned"]:
        return one["v"]
    return {**one["v"], KEY: text([{**c, "v": bare(c["v"])} for c in those])}


def of(train: dict) -> dict:
    """A ``consist`` train as the page has it."""
    return made(train["cars"])


def row_of(whole: dict) -> T.Row:
    return _row(whole[KEY] if isinstance(whole.get(KEY), str) and _read(whole[KEY]) is not None else text(cars(whole)))


def mapped(whole: dict, do) -> dict:
    """Every vehicle's text through ``do``."""
    return made([{**c, "v": do(c["v"])} for c in cars(whole)])


def faults(whole: dict) -> list:
    """What is wrong with it, sentences."""
    if KEY not in whole:
        return []
    if not isinstance(whole[KEY], str) or _read(whole[KEY]) is None:
        return ["The other vehicles of this train cannot be read"]
    return [q.text for q in row_of(whole).faults()]


def placed(whole: dict) -> list:
    """[(each one's text, x of its own 0, is it turned)] along the train, 0 = the middle of the first one, forward = +."""
    row = row_of(whole)
    return [(c.sp, round(row.cars[0].at - c.at, 4), c.turned) for c in row.cars] if row.cars else []


def window(whole: dict, at: int, n: int = 3) -> dict:
    """The vehicle ``at`` and its neighbours, for a picture: a long train would be a line."""
    those = cars(whole)
    a = min(max(0, at - n // 2), max(0, len(those) - n))
    return made(those[a:a + n]) if len(those) > n else whole


# --------------------------------------------------------------------------------------------- what is on offer
def drawn(start) -> bool:
    """Is all of it drawn but its couplings (those are there from 0905b on)?"""
    lay = F.FRAME.layout(SP.new(start.kind, design="rail_" + start.id))
    return not any(p.module.role != "end" and ".trains_plain." in f"{getattr(p.module.make, '__module__', '')}." for p in lay.pieces())


_OFFER: dict = {}


def on_offer() -> dict:
    """{"starts": [ids that stand alone, of no ready row], "units": [ids], "drawn": {every start that is drawn}}."""
    n = len(F.modules("start")), len(F.modules("unit"))
    if _OFFER.get("of") != n:
        ok = {s.id for s in F.modules("start") if drawn(s)}
        rows = {u.id: [i for i, _own, _back in u.cars(T.values(u, {}, {}))] for u in F.modules("unit")}
        inside = {i for r in rows.values() for i in r}
        single = [s for s in F.modules("start") if s.id in ok and s.id not in inside and not faults({**made(T.cars_of(s.id)), KEY: text(T.cars_of(s.id))})]
        _OFFER.update(of=n, starts=[s.id for s in sorted(single, key=lambda s: -s.weight)], units=[u for u, r in rows.items() if set(r) <= ok], drawn=ok)
    return _OFFER


def coloured(those: list) -> list:
    """As they come, in the colour that suits each."""
    return [{**c, "v": {**c["v"], "paint": {"scheme": "one", "c1": SP.design_of(c["v"]).colour}}} for c in those]


def picks(kind: str = "") -> list:
    """[(what ``item`` takes, its name, its line)] – locomotives, trains, wagons: what the page shows as Designs."""
    got = on_offer()
    out = [(F.KINDS_OF_RAIL.index(next(k for k in F.KINDS_OF_RAIL if k[0] == m.kind)), -m.weight, key + m.id, m.label, m.about)
           for key, role, ids in (("rail_", "start", got["starts"]), ("unit:", "unit", got["units"])) for m in (F.module(role, i) for i in ids) if kind in ("", m.kind)]
    return [q[2:] for q in sorted(out)]


def item(what: str) -> list:
    """The vehicles of one pick, coloured."""
    return coloured(T.unit(what[5:]) if what.startswith("unit:") else T.cars_of(what[len("rail_"):] if what.startswith("rail_") else what))


def is_pick(what: str) -> bool:
    return what.startswith("unit:") and F.module("unit", what[5:]) is not None or what.startswith("rail_") and F.module("start", what[5:]) is not None


# --------------------------------------------------------------------------------------------- one change
def groups(whole: dict) -> list:
    """[(first, behind the last)] of what stands in one line of the page's list: a train in one piece, or wagons of one sort behind one another (one in two halves too)."""
    those, out, i = cars(whole), [], 0

    def end(i):
        j = i + 1
        while those[i]["set"] and j < len(those) and those[j]["set"] == those[i]["set"]:
            j += 1
        return j

    def sort(i, j):
        return [(c["v"]["design"], c["turned"]) for c in those[i:j]]
    while i < len(those):
        j = end(i)
        first, alone = sort(i, j), those[i]["set"] and those[i]["v"]["kind"] != "rail_wagon"
        while not alone and j < len(those) and sort(j, end(j)) == first and bool(those[j]["set"]) == bool(those[i]["set"]):
            j = end(j)
        out.append((i, j))
        i = j
    return out


def many(whole: dict, a: int, b: int) -> int:
    """How many of a sort stand in this line: two halves are one."""
    those = cars(whole)[a:b]
    return len({c["set"] for c in those}) if those[0]["set"] else b - a


def _sort(those: list, i: int) -> tuple:
    """What a unit is: its designs; a vehicle of none: its own."""
    s = those[i]["set"]
    return tuple(sorted(c["v"]["design"] for c in those if c["set"] == s)) if s else (those[i]["v"]["design"],)


def like(whole: dict, at: int, names=()) -> list:
    """The vehicles a change of ``names`` at ``at`` goes to: all of the same design; a paint: every vehicle of its unit and of the units like it."""
    those = cars(whole)
    if names and set(names) <= set(PAINTS) and those[at]["set"]:
        want = _sort(those, at)
        return [i for i in range(len(those)) if _sort(those, i) == want]
    return [i for i, c in enumerate(those) if c["v"]["design"] == those[at]["v"]["design"]]


def put_in(whole: dict, at: int, new: dict, alike: bool = False) -> tuple:
    """(the whole with ``new`` at that place, what there is to say). ``alike``: what differs from before goes to every one like it. ``ValueError``, a sentence: the train would
    not hold together any more – what was wrong before does not count."""
    those, new = cars(whole), bare(new)
    old = those[at]["v"]
    names = {k for k in {*old, *new} if old.get(k) != new.get(k)} - {"made"}
    other = [i for i in like(whole, at, names - {"seed"}) if i != at] if alike else []
    those[at] = {**those[at], "v": new}
    left = 0
    for k, i in enumerate(other, 1):
        sp = {**those[i]["v"], **{n: new[n] for n in names if n in new and n not in ("seed", "number")}}
        for n in names - set(new):
            sp.pop(n, None)
        if "number" in names and new.get("number"):
            sp["number"] = words.counted(new["number"], k)
        if new["design"] != sp["design"] or not SP.problems(sp):
            those[i] = {**those[i], "v": sp}
        else:
            left += 1
    got = made(those)
    bad = _new_faults(got, whole)
    if bad:
        raise ValueError(bad[0])
    return got, [f"{left} of them stay as they were: this does not go on them"] if left else []


def _all_faults(whole: dict) -> list:
    return faults(whole) if KEY in whole else SP.problems(whole)


def _plain(t: str) -> str:
    """A fault without the numbers of its vehicles: they move up when one comes in front."""
    return re.sub(r"\d+, ", "", t)


def _new_faults(new: dict, whole: dict) -> list:
    was = {_plain(t) for t in _all_faults(whole)}
    return [t for t in _all_faults(new) if _plain(t) not in was]


def add(whole: dict, what: str, at: int = -1, n: int = 1) -> tuple:
    """(the whole with ``n`` of this pick behind the line of ``at`` – -1: at the rear –, the place of the first new one). ``ValueError``: it does not couple there."""
    those = cars(whole)
    go = len(those) if at < 0 else next(b for a, b in groups(whole) if a <= at < b)
    return _set_in(whole, those, go, what, n), go


def swap(whole: dict, at: int, what: str) -> tuple:
    """(the whole with this pick in the place of the line of ``at``: as many wagons as there were, else one; its place)."""
    those, new = cars(whole), item(what)
    a, b = next(g for g in groups(whole) if g[0] <= at < g[1])
    n = many(whole, a, b) if those[a]["v"]["kind"] == new[0]["v"]["kind"] == "rail_wagon" else 1
    return _set_in(whole, those[:a] + those[b:], a, what, n), a


def _set_in(whole: dict, those: list, at: int, what: str, n: int) -> dict:
    if len(those) + n * len(item(what)) > MOST:
        raise ValueError(f"At most {MOST} vehicles in one train")
    more, have, top = [], {c["v"].get("seed") for c in those}, max((c["set"] for c in those), default=0)
    for k in range(n):
        for c in item(what):                                             # (each its own number: another wear, and it is known by it in the scene)
            sp, j = c["v"], len(more)
            while sp.get("seed") in have:
                sp, j = {**sp, "seed": _seed(c["v"], j)}, j + 1
            have.add(sp["seed"])
            more.append({**c, "v": sp, "set": c["set"] and top + 1 + k})
    new = [made(T.add({"fmt": T.FORMAT, "cars": those}, more, at, way)["cars"]) for way in (False, True)]      # (perhaps it couples the other way round)
    bad = [_new_faults(q, whole) for q in new]
    if all(bad):
        raise ValueError(bad[0][0])
    return new[1 if bad[0] else 0]


def take(whole: dict, at: int, line: bool = False) -> dict:
    """Without the vehicle ``at`` – a unit goes whole –, or without its whole ``line``."""
    those = cars(whole)
    a, b = next(g for g in groups(whole) if g[0] <= at < g[1]) if line else T.together({"cars": those}, at)
    left = those[:a] + those[b:]
    return made(left) if left else whole


def turn(whole: dict, at: int) -> dict:
    """The vehicle or unit the other way round."""
    return made(T.turn({"fmt": T.FORMAT, "cars": cars(whole)}, at)["cars"])


def count(whole: dict, at: int, n: int) -> dict:
    """The line of ``at`` with ``n`` of the same sort: more like its last one, or fewer. A train in one piece: with so many cars, where there is such a one."""
    those = cars(whole)
    a, b = next(g for g in groups(whole) if g[0] <= at < g[1])
    if those[a]["set"] and those[a]["v"]["kind"] != "rail_wagon":
        u = _unit_of(those[a:b])
        own = next((own for i, own, designs in _units() if i == u and len(designs) == n), None)
        if own is None:
            return whole
        pt = {k: those[a]["v"][k] for k in PAINTS if k in those[a]["v"]}
        return made(those[:a] + [{**c, "set": those[a]["set"], "v": {**c["v"], **pt}} for c in T.unit(u, those[a]["turned"], **own)] + those[b:])
    now = many(whole, a, b)
    each = (b - a) // now
    n = min(max(1, n), (MOST - len(those) + b - a) // each)
    last, top, more = those[b - each:b], max(c["set"] for c in those), []
    for k in range(1, n - now + 1):
        for c in last:
            sp = {**c["v"], "seed": _seed(c["v"], k)}
            if sp.get("number"):
                sp["number"] = words.counted(sp["number"], k)
            more.append({**c, "v": sp, "set": top + k if c["set"] else 0})
    return made(those[:min(b, a + n * each)] + more + those[b:])


def _seed(sp: dict, k: int) -> int:
    return int(SP.draw(sp.get("seed", 0), "like it", k) * 2 ** 31)


def _unit_of(those: list) -> str:
    """The ready row these vehicles are, "" = none of them."""
    has = [c["v"]["design"] for c in (T.backwards(those) if those[0]["turned"] else those)]
    return next((u for u, _own, designs in _units() if designs == has), "")


@lru_cache(1)
def _units() -> list:
    """[(unit, its choices, the designs front to back)] of every length a unit has."""
    out = []
    for u in F.modules("unit"):
        f = u.fields[0] if u.fields else None
        for o in f.options if f is not None else (None,):
            own = {f.id: o.id} if o is not None else {}
            out.append((u.id, own, [c["v"]["design"] for c in T.unit(u.id, **own)]))
    return out


def lengths(whole: dict, at: int) -> list:
    """How many cars the unit at ``at`` can have; [] = it is none, or it has one length."""
    a, b = next(g for g in groups(whole) if g[0] <= at < g[1])
    those = cars(whole)[a:b]
    if not those[0]["set"] or those[0]["v"]["kind"] == "rail_wagon":
        return []
    u = _unit_of(those)
    got = sorted({len(designs) for i, _own, designs in _units() if i == u})
    return got if len(got) > 1 else []


# --------------------------------------------------------------------------------------------- in words
def name_of(whole: dict, a: int, b: int) -> str:
    """One line of the list: "12 x Container wagon, 60 ft", "Regional train, 4 cars"."""
    those, n = cars(whole)[a:b], many(whole, a, b)
    d = SP.design_of(those[0]["v"])
    t = d.title if d is not None else SP.title(those[0]["v"])
    u = _unit_of(those[:(b - a) // n]) if those[0]["set"] else ""
    if u:
        m = F.module("unit", u)
        t = f"{m.label}, {b - a} cars" if m.fields else m.label
    return f"{n} x {t}" if n > 1 else t


def size(whole: dict) -> tuple:
    row = row_of(whole)
    at = [c.lay.outline() for c in row.cars]
    return row.length, max(w for w, _h in at), max(h for _w, h in at)


def said(whole: dict) -> str:
    """"389 m long, 1094 t, 5600 kW, at most 120 km/h, bends from 150 m"."""
    row = row_of(whole)
    out = [f"{row.length:.0f} m long", f"{row.mass:.0f} t with its load"]
    out += [f"{row.power:.0f} kW"] if row.power else ["nothing pulls it: put a locomotive in front"]
    return ", ".join([*out, f"at most {row.speed:.0f} km/h", f"bends from {row.bend:.0f} m"])


def pulls(whole: dict, grade: float = 0.0) -> str:
    """Can it get going? A sentence, "" = it can (or nothing pulls: ``said`` says so)."""
    row = row_of(whole)
    return f"Too heavy for what pulls it: it needs {row.needed(grade):.0f} kN to get going and has {row.pull:.0f} kN" if row.power and row.pull and row.needed(grade) > row.pull else ""
