"""Random buses start from what they are for (task 0888g). ``python tests/test_bus_uses.py --record`` writes the frozen numbers of a new version."""
from __future__ import annotations

SECS = 94      # until a run has recorded it (task 1022)

import collections
import hashlib
import json
import os
import sys

import pytest

pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.core import vehicles as V                                           # noqa: E402
from fresing_render.core.vehicles import bus_uses as U, lettering, many as M, own, page as PG, paint, spec as SP, train_uses, truck_uses   # noqa: E402

KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "bus_uses.json")
TYPES = tuple(d.id for d in V.designs_of("bus", offered=False))
WAIT = ("bus_regional", "bus_articulated")                                              # 0888c


def buses(n, hold=None, first=0):
    return [V.random_spec(i, {"group": "bus", **(hold or {})}) for i in range(first, first + n)]


def digest(version: int, n: int = 400) -> str:
    """What the table decides, not the paint (``paint.py`` has its own rules)."""
    h = hashlib.sha256()
    for i in range(n):
        sp = U.random_bus(i, {"version": version}, TYPES)
        h.update(json.dumps([sp.get(k) for k in ("use", "design", "length", "floor", "doors", "power", "panes", "mirror", "sign")]).encode())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------- the table
def test_every_name_in_the_table_is_there():
    for u in U.USES:
        assert u.places and not set(u.places) - set(U.PLACES), u.id
        assert not set(u.schemes) - set(paint.BUS), u.id
        assert all(paint.ral.parse_colour(c) for c in u.colours), u.id
        for w in u.ways:
            for d in w.design:
                assert d in TYPES, (u.id, d)
                own: dict = collections.defaultdict(set)
                for floor in SP.field_of(V.new("bus", design=d), "floor").ids():
                    try:
                        sp = V.change(V.new("bus", design=d), floor=floor)
                    except ValueError:
                        continue
                    for f in V.fields(sp):
                        own[f.id] |= set(f.ids()) if f.sort in ("one", "several") else {f.sort}
                for name, t in w.choose.items():
                    assert not set(t if isinstance(t, dict) else (t,)) - own[name], (u.id, d, name)
                for name, t in w.things.items():
                    assert not {i.lstrip("-") for i in t} - own[name], (u.id, d, name)


def test_no_other_table_has_a_name_of_ours():
    """A project keeps the work's name alone: it must say which table it is from."""
    names = [u.id for u in U.USES]
    assert len(names) == len(set(names)) and not set(names) & {u.id for t in (truck_uses, train_uses) for u in t.USES}


def test_every_place_has_some_and_only_what_is_built_is_drawn():
    for p in U.PLACES:
        assert len(U.uses(p)) >= 1 and {sp["use"] for sp in buses(20, {"place": p})} <= {u.id for u in U.uses(p)}, p
    for t in TYPES:
        assert U.draws(t, U.NEXT) and U.draws(t) == V.design(t).offered, f"{t}: put on offer = set VERSION to NEXT (tasks/0883/USES.md)"
    assert tuple(t for t in TYPES if not V.design(t).offered) in ((), tuple(t for t in TYPES if t in WAIT))


def test_a_version_never_changes():
    kept = json.load(open(KEPT))
    assert str(U.VERSION) in kept, "a new version of the table: python tests/test_bus_uses.py --record"
    for v, want in kept.items():
        assert digest(int(v)) == want, f"version {v} of the table draws other buses than it did: give what is new the number VERSION + 1 (tasks/0883/USES.md)"


# ---------------------------------------------------------------- the buses
def test_six_hundred_buses_are_sound():
    """(5,000 of them were tried by hand for the report.)"""
    seen, plain = collections.Counter(), 0
    for i, sp in enumerate(buses(600)):
        assert V.problems(sp) == [] and SP.legal(sp) == [], (i, V.problems(sp))
        assert V.write(V.read(V.write(sp))) == V.write(sp) and sp["design"] not in WAIT or U.VERSION > 1, i
        assert V.fields(sp) and sp["paint"]["scheme"] in paint.schemes(sp), i
        seen[sp["use"]] += 1
        plain += sp["paint"]["scheme"] in ("one", "white", "line")
    assert set(seen) == {u.id for u in U.uses()} and plain > 200


def test_version_two_has_all_eight_types_and_they_are_sound():
    got = [U.random_bus(i, {"version": U.NEXT}, TYPES) for i in range(250)]
    assert {sp["design"] for sp in got} == set(TYPES)
    assert not [sp for sp in got if V.problems(sp) or SP.legal(sp)]


def test_the_same_number_gives_the_same_bus():
    assert buses(30) == buses(30) and buses(5, {"use": "holiday"}) == buses(5, {"use": "holiday"})


@pytest.mark.parametrize("hold, holds", [
    ({"design": "bus_old_city"}, lambda sp: sp["design"] == "bus_old_city"),
    ({"use": "holiday"}, lambda sp: sp["use"] == "holiday" and "coach" in sp["design"]),
    ({"use": ("crew", "camper")}, lambda sp: sp["use"] in ("crew", "camper")),
    ({"place": "wind"}, lambda sp: sp["use"] == "crew"),
    ({"doors": "three"}, lambda sp: sp["doors"] == "three"),
    ({"sign": "42 Zoo", "sign_colour": "white"}, lambda sp: sp["sign"] == "42 Zoo" and sp["sign_colour"] == "white"),
    ({"colours": ["RAL 5010", "RAL 9016"]}, lambda sp: {sp["paint"][k] for k in ("c1", "c2") if k in sp["paint"]} <= {"RAL 5010", "RAL 9016"}),
    ({"dirt": .7, "scheme": "swoosh"}, lambda sp: sp["dirt"] == .7 and sp["paint"]["scheme"] == "swoosh"),
    ({"kit": ("Mine", "RAL 5010", "RAL 9016"), "scheme": "company"}, lambda sp: sp["paint"]["kit"] == "Mine"),
    ({"power": "hydrogen"}, lambda sp: sp["power"] == "hydrogen"),
])
def test_what_is_held_stays(hold, holds):
    for sp in buses(25, hold):
        assert holds(sp) and V.problems(sp) == [], V.write(sp)


def test_locks_on_the_page_stay():
    for i, sp in enumerate(buses(12)):
        for lock in (("group",), ("design", "paint"), ("design", "length", "doors", "sign"), ("group", "dirt", "power")):
            got = PG.another(sp, 1000 + i, lock)
            assert SP.get(got["kind"]).group == "bus" and V.problems(got) == [], (i, lock)
            assert all(got.get(n) == sp.get(n) for n in lock if n != "group"), (i, lock)


def test_what_cannot_be_is_said():
    with pytest.raises(ValueError, match="No vehicle fits"):
        V.random_spec(1, {"design": "bus_coach", "use": "camper", "group": "truck"})


def test_the_page_makes_buses_for_a_work_and_a_place():
    p = PG.Page(PG.first("bus"))
    assert PG.has_uses("bus") and PG.table_of("bus") is U and PG.table_of("truck") is truck_uses
    p.use, p.place = "holiday", "hotel"
    for seed in range(6):
        assert PG.another(p.sp, seed, (), p.use, p.place)["use"] == "holiday"
        assert PG.another(p.sp, seed, (), "", "airport")["use"] in {u.id for u in U.uses("airport")}
    assert SP.get(PG.another(PG.first("truck"), 3, ("group",), "", "town")["kind"]).group == "truck"


def test_twelve_ready_buses():
    got = own.ready("bus")
    assert len(got) == 12 == len({V.write(sp) for _i, _n, sp in got}) and {sp["design"] for _i, _n, sp in got} == set(TYPES) - set(WAIT)
    for i, name, sp in got:
        assert V.problems(sp) == [] and SP.legal(sp) == [] and U.use(sp["use"]) and name, i


def test_neighbours_differ_and_a_fleet_has_one_paint():
    for hold in ({}, {"place": "station"}, {"use": "holiday"}):
        row = U.several(30, 3, hold)
        keys = [(*U.set_up(sp), str(sp["paint"])) for sp in row]
        assert all(keys[k] not in keys[max(0, k - U.APART + 1):k] for k in range(len(keys))), hold
    row = U.several(5, 8, {"use": "city"}, fleet=True)
    assert len({json.dumps(sp["paint"], sort_keys=True) for sp in row}) == 1 and len({sp["design"] for sp in row}) == 1


def test_many_buses_share_a_few_builds():
    hold = {"group": ("bus",)}
    got = [M.one_of(i, hold) for i in range(150)]
    assert 12 < len({U.set_up(sp) + (sp["sign"],) for sp in got}) <= M.FEW_BUSES
    assert len({str(sp["paint"]) for sp in got}) > 60 and len({sp["plate"] for sp in got}) > 140
    assert "bus" in M.groups() and "bus" in M.HEAVY


def test_a_place_looks_like_it():
    share = lambda place, uses: sum(sp["use"] in uses for sp in buses(200, {"place": place})) / 200    # noqa: E731
    assert share("town", ("city", "region")) > .5 and share("motorway", ("holiday", "express")) > .7
    assert share("motorway", ("city", "sights")) == 0 and share("site", ("crew",)) == 1


# ---------------------------------------------------------------- signs and paint
def test_signs_are_invented_lines_that_fit():
    said = {sp["sign"] for sp in buses(400)}
    assert len(said) > 120 and "" in said
    towns = set(U.ENDS) | set(U.STOPS)
    for kind in U.LINES:
        for i in range(60):
            no, _, end = U.line(i, kind).partition(" ")
            assert end in towns and no.lstrip("N").isdigit()


@pytest.mark.parametrize("design", ("bus_city", "bus_coach", "bus_old_city"))
def test_a_bus_wears_its_stripes_below_the_glass(design):
    """On the first line-up the broad stripe of a city bus was not to be seen: it lay behind the windows."""
    sp = V.new("bus", design=design)
    waist = SP.trait(sp, "waist")
    for scheme in ("broad", "fine"):
        n = paint.numbers({**sp, "paint": {"scheme": scheme, "c1": "RAL 9016", "c2": "RAL 5010", "c3": "RAL 3020"}})
        z0, pitch, count = n["n"]
        assert z0 + pitch * (count - 1) < waist - .03 and n["s"][0] + n["w"][0] / 2 < waist and z0 > waist - .6


def test_bus_names_stand_only_on_buses():
    mine = {c[0] for c in lettering.COMPANIES if set(c[4]) & {"coach", "city bus"}}
    got = {sp["paint"].get("name") for sp in buses(300)} - {None}
    assert got and got <= mine and "number" not in {k for sp in buses(100) for k in sp["paint"]}
    trucks = {V.random_spec(i, {"group": ("truck", "van")})["paint"].get("name") for i in range(150)}
    assert not trucks & mine


if __name__ == "__main__" and "--record" in sys.argv:
    have = json.load(open(KEPT)) if os.path.exists(KEPT) else {}
    if str(U.VERSION) in have and "--again" not in sys.argv:
        raise SystemExit(f"version {U.VERSION} is written already; once it is on main it does not change (--again: before that)")
    have[str(U.VERSION)] = digest(U.VERSION)
    json.dump(have, open(KEPT, "w"), indent=0)
