"""Random trucks start from what they are for (task 0883l). ``python tests/test_truck_uses.py --record`` writes the frozen numbers of a new version."""
from __future__ import annotations

import collections
import hashlib
import json
import os
import sys

import pytest

pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.core import vehicles as V                                           # noqa: E402
from fresing_render.core.vehicles import spec as SP, truck_frame as F, truck_uses as U   # noqa: E402

KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "truck_uses.json")
TYPES = tuple(d.id for d in V.designs_of("truck", offered=False) if d.frame is not None)
ALL = {"design": TYPES}                                              # (also those that wait for the owner's OK)


def trucks(n, hold=None, first=0):
    return [V.random_spec(i, {**ALL, **(hold or {})}) for i in range(first, first + n)]


def digest(version: int, n: int = 400) -> str:
    """What the table decides, not the paint (``paint.py`` has its own rules)."""
    h = hashlib.sha256()
    for sp in trucks(n, {"version": version}):
        h.update(json.dumps([sp[k] for k in ("use", "design", "axles", "body", "crane")] + [sp.get("body_length"), (sp.get("trailer") or {}).get("design")]).encode())
    return h.hexdigest()[:16]


# ---------------------------------------------------------------- the table
def test_every_name_in_the_table_is_there():
    f = {x.id: x for d in TYPES for x in V.fields(V.new("truck", design=d))}
    for u in U.USES:
        assert u.places and not set(u.places) - set(U.PLACES), u.id
        for w in u.ways:
            assert w.design and not set(w.design) - set(TYPES), u.id
            assert F.module("body", w.body), (u.id, w.body)
            assert all(F.module("axles", i) for i in w.axles) and all(V.design(i) for i in w.trailer), u.id
            for name, t in w.things.items():
                assert not {i.lstrip("-") for i in t} - set(f[name].ids()), (u.id, name)
            # Check shared field names (place, size) against each crane this way actually uses.
            cranes = w.choose.get("crane", {})
            models = [i for i in (cranes if isinstance(cranes, dict) else (cranes,)) if i != "none"]
            for model in models or [None]:
                own = f | {x.id: x for x in F._of_body(w.body)}
                if model:
                    own.update({x.id: x for x in F._of_crane(model)})
                for name, t in w.choose.items():
                    g = own[name]
                    if g.sort == "number":
                        assert g.lo <= t[0] <= t[1] <= g.hi, (u.id, name)
                    else:
                        assert not set(t if isinstance(t, dict) else (t,)) - set(g.ids()), (u.id, name)


def test_steel_truck_has_its_loader_behind_the_cab():
    sp, = trucks(1, {"use": "steel", "body": "long_goods", "crane": "loader"}, first=7)
    assert (sp["body"], sp["crane"], sp["crane_at"]) == ("long_goods", "loader", "behind_cab")
    assert not V.problems(sp)


def test_about_25_uses_and_every_place_has_some():
    assert len(U.USES) >= 25 and len({u.id for u in U.USES}) == len(U.USES)
    for p in U.PLACES:
        assert len(U.uses(p)) >= 4, p


def test_a_version_never_changes():
    kept = json.load(open(KEPT))
    assert str(U.VERSION) in kept, "a new version of the table: python tests/test_truck_uses.py --record"
    for v, want in kept.items():
        assert digest(int(v)) == want, f"version {v} of the table draws other trucks than it did: give what is new the number VERSION + 1 (tasks/0883/USES.md)"


def test_a_short_frame_only_from_version_five():
    # The 6.45 m suction excavator first fits the 8x4 on its short frame.
    for version, length in ((3, None), (4, None), (5, 6.45)):
        sp = trucks(1, {"version": version}, first=1869)[0]
        assert (sp["body"], sp["axles"], sp["body_length"]) == ("suction_dig", "8x4", length)
        assert not V.problems(sp)


def test_a_later_version_leaves_the_older_one_alone(monkeypatch):
    before = trucks(60, {"version": 1})
    more = U.Use("new", "New", {"town": 99}, (U.Way(1, {"truck_town": 1}, "box", {"4x2": 1}, since=U.VERSION + 1),), 99, since=U.VERSION + 1)
    monkeypatch.setattr(U, "USES", (*U.USES, more))
    monkeypatch.setattr(U, "VERSION", U.VERSION + 1)
    assert trucks(60, {"version": 1}) == before
    assert any(sp["use"] == "new" for sp in trucks(60))


# ---------------------------------------------------------------- the trucks
def test_two_thousand_trucks_are_sound():
    seen = collections.Counter()
    for i, sp in enumerate(trucks(2000)):
        assert V.problems(sp) == [] and SP.legal(sp) == [], (i, V.problems(sp))
        assert V.write(V.read(V.write(sp))) == V.write(sp), i
        seen[sp["use"]] += 1
        u = U.use(sp["use"])
        assert sp["design"] in {d for w in u.ways for d in w.design} and sp["body"] in {w.body for w in u.ways}, i
        t = sp.get("trailer")
        assert t is None or t["legs"] == "up" and t["design"] in {d for w in u.ways for d in w.trailer} and t["plate"] != sp["plate"], i
    assert set(seen) == {u.id for u in U.uses()}


def test_the_same_number_gives_the_same_truck():
    assert trucks(40) == trucks(40)


def test_nothing_is_drawn_that_is_not_on_offer():
    offered = {d.id for d in V.designs_of("truck") if d.frame is not None}
    if offered:
        assert {V.random_spec(i, {"kind": "truck"})["design"] for i in range(40)} <= offered
    else:
        with pytest.raises(ValueError):
            V.random_spec(1, {"use": "sand"})


@pytest.mark.parametrize("hold, holds", [
    ({"design": "truck_site"}, lambda sp: sp["design"] == "truck_site"),
    ({"crane": "any"}, lambda sp: sp["crane"] != "none"),
    ({"colours": ["RAL 5010", "RAL 9016"]}, lambda sp: {sp["paint"][k] for k in ("c1", "c2") if k in sp["paint"]} <= {"RAL 5010", "RAL 9016"}),
    ({"axle_count": 3}, lambda sp: F.FRAME.layout(sp).axles.count >= 3),
    ({"long": 9.0}, lambda sp: U.length(sp) <= 9.0),
    ({"long": (16.0, 17.0)}, lambda sp: 16.0 <= U.length(sp) <= 17.0),
    ({"place": "port"}, lambda sp: U.use(sp["use"]).places.get("port")),
    ({"use": ("sand", "cable")}, lambda sp: sp["use"] in ("sand", "cable")),
    ({"trailer": "none"}, lambda sp: "trailer" not in sp),
    ({"trailer": "semi_tank_fuel"}, lambda sp: sp["trailer"]["design"] == "semi_tank_fuel"),
    ({"body": "flat", "body_length": 7.0}, lambda sp: sp["body"] == "flat" and sp["body_length"] == 7.0),
    ({"dirt": .7, "scheme": "stripes"}, lambda sp: sp["dirt"] == .7 and sp["paint"]["scheme"] == "stripes"),
    ({"design": "truck_old_bonnet", "crane": "any"}, lambda sp: sp["design"] == "truck_old_bonnet" and sp["crane"] != "none"),
    ({"axles": "8x4", "body": "tipper"}, lambda sp: sp["axles"] == "8x4" and sp["body"] == "tipper"),
])
def test_what_is_held_stays(hold, holds):
    for sp in trucks(40, hold):
        assert holds(sp) and V.problems(sp) == [], V.write(sp)


def test_a_lock_on_each_choice_and_shuffle_on():
    """A page's locks: any choices of a truck held as they are, the rest thrown again."""
    for i, sp in enumerate(trucks(30)):
        lock = {n: sp[n] for n in ("design", "axles", "body", "crane")[i % 3:]} | {"paint": sp["paint"]}
        if sp.get("trailer"):
            lock["trailer"] = sp["trailer"]
        for k in range(3):
            got = V.random_spec(1000 + k, {**ALL, **lock})
            assert all(got[n] == v for n, v in lock.items()), (i, k)


def test_what_cannot_be_is_said():
    with pytest.raises(ValueError, match="No vehicle fits"):
        V.random_spec(1, {**ALL, "long": 2.0})


def test_neighbours_differ():
    for hold in ({}, {"place": "port"}, {"use": "sand"}):
        row = U.several(40, 3, {**ALL, **hold})
        keys = [(*U.set_up(sp), str(sp["paint"])) for sp in row]
        assert all(keys[k] not in keys[max(0, k - U.APART + 1):k] for k in range(len(keys))), hold


def test_a_fleet_has_one_paint_and_different_set_ups():
    row = U.several(5, 8, {**ALL, "use": "sand"}, fleet=True)
    assert len({json.dumps(sp["paint"], sort_keys=True) for sp in row}) == 1 and len({sp["design"] for sp in row}) == 1
    assert len({U.set_up(sp) for sp in row}) == 5


def test_a_port_and_a_site_look_like_it():
    share = lambda place, uses: sum(sp["use"] in uses for sp in trucks(300, {"place": place})) / 300    # noqa: E731
    assert share("port", ("container",)) > .35 and share("site", ("sand", "builder", "machines", "roadworks", "concrete", "watering", "suction_dig")) > .7
    assert share("town", ("container", "heavy", "wind_parts")) == 0


if __name__ == "__main__" and "--record" in sys.argv:
    have = json.load(open(KEPT)) if os.path.exists(KEPT) else {}
    if str(U.VERSION) in have and "--again" not in sys.argv:
        raise SystemExit(f"version {U.VERSION} is written already; once it is on main it does not change (--again: before that)")
    have[str(U.VERSION)] = digest(U.VERSION)
    json.dump(have, open(KEPT, "w"), indent=0)


def test_a_whole_cab_from_version_six():
    for earlier, now in zip(trucks(12, {"version": 5}), trucks(12, {"version": 6})):
        assert "cab_set" not in earlier
        assert now.pop("cab_set") in ("work", "comfort", "show")
        assert now == earlier
    assert trucks(1, {"cab_set": "comfort"})[0]["cab_set"] == "comfort"
