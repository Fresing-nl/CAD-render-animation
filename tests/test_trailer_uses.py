"""Random trailers start from what they are for (task 0884l). ``--record`` writes the frozen numbers of a new version, ``--prove 10000`` throws so many
combinations on all cores and says how often each came."""
from __future__ import annotations

SECS = 115      # until a run has recorded it (task 1022)

import collections
import hashlib
import json
import os
import sys

import pytest

pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fresing_render.core import vehicles as V                                                              # noqa: E402
from fresing_render.core.vehicles import spec as SP, trailer_uses as U, truck_uses as TU                   # noqa: E402

KEPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "trailer_uses.json")
TYPES = tuple(d.id for d in V.designs_of("truck", offered=False) if d.frame is not None)
STARTS = tuple(sorted(U.designs()))
ANY = {"truck": {"design": TYPES}, "design": STARTS}                 # (also those that wait for the owner's OK)


def alone(n, hold=None, first=0):
    return [U.random_trailer(i, {"design": STARTS, **(hold or {})}) for i in range(first, first + n)]


def sets(n, hold=None, first=0):
    return [U.random_combination(i, {**ANY, **(hold or {})}) for i in range(first, first + n)]


def frame(sp):
    return V.design_of(sp).frame


def digest(version: int, n: int = 250) -> str:
    """What the table decides, not the paint."""
    h = hashlib.sha256()
    for sp in alone(n, {"version": version}) + [c["trailer"] for c in sets(n, {"version": version})]:
        h.update(json.dumps([sp.get(k) for k in ("use", "design", "body", "load", "length", "axles")]).encode())
    return h.hexdigest()[:16]


def wrong(sp) -> list:
    """What is not right with a truck and its trailers: 0884a's checks, and what the brief asks of a combination."""
    tr = sp["trailer"]
    out = [*V.problems(sp), *SP.legal(sp), *(p for v, _x in SP.train(sp) for p in V.problems(v))]
    if V.write(V.read(V.write(sp))) != V.write(sp):
        out.append("its text does not come back the same")
    if tr.get("legs") == "down":
        out.append("its legs are down")
    ax = frame(sp).layout(sp).axles.count
    if frame(tr).layout(tr).size().special and (ax < 3 or sp["design"] in ("truck_town", "truck_electric")):
        out.append("a heavy trailer behind a small truck")
    lay = frame(tr).layout(tr)
    if lay.load_at and lay.semi and -lay.load_at[0] > frame(sp).layout(sp).gap:
        out.append("its load stands in the cab")
    if tr["use"] != sp["use"]:
        out.append("two uses in one")
    if U.length(sp) > (99 if frame(tr).layout(tr).size().special else 25.25 if tr.get("trailer") else 18.75) + 1e-6:
        out.append(f"too long: {U.length(sp):.2f}")
    return out


# ---------------------------------------------------------------- the table
def test_every_name_in_the_table_is_there():
    for u in U.USES:
        assert u.places and not set(u.places) - set(U.PLACES), u.id
        assert u.dirt[0] <= u.dirt[1] and not set(u.colours) - {c for c in u.colours if c.startswith("RAL ")}, u.id
        for w in [q for w in u.ways for q in (w, w.second) if q]:
            for d in w.design:
                t, fr = SP.new(V.design(d).kind, design=d), V.design(d).frame
                for name, want in [*w.choose.items(), *((n, {i.lstrip("-"): 1 for i in x}) for n, x in w.things.items())]:
                    f = fr.field(t, name)
                    if callable(want):
                        continue
                    if f is None:                                    # (only there once another choice was made: the load's size, a body's own)
                        assert name in w.choose and name.partition("_")[0] in ("load", "body", "frame"), (u.id, d, name)
                    elif f.sort == "number":
                        for x in want if isinstance(want, (dict, tuple)) else (want,):
                            assert f.lo <= x <= f.hi, (u.id, d, name, x)
                    else:
                        assert not set(want if isinstance(want, dict) else (want,)) - set(f.ids()), (u.id, d, name)
                    if name in ("load", "body", "frame", "permit") and f is not None:
                        t = {**t, name: next(iter(want)) if isinstance(want, dict) else want}


def test_about_25_uses_and_every_place_has_some():
    assert len(U.USES) >= 25 and len({u.id for u in U.USES}) == len(U.USES)
    assert len([u for u in U.USES if u.ways]) >= 20
    for p in U.PLACES:
        assert len(U.uses(p)) >= 4 and (p == "marina" or len(U.uses(p, behind=True)) >= 4), p


def test_a_version_never_changes():
    kept = json.load(open(KEPT))
    assert str(U.VERSION) in kept, "a new version of the table: python tests/test_trailer_uses.py --record"
    for v, want in kept.items():
        assert digest(int(v)) == want, f"version {v} of the table draws other trailers than it did: give what is new the number VERSION + 1 (tasks/0884/USES.md)"


def test_a_later_version_leaves_the_older_one_alone(monkeypatch):
    before = alone(40, {"version": 1})
    more = U.Use("new", "New", {"town": 99}, (U.Way(1, {"semi_box_long": 1}, since=U.VERSION + 1),), 99, since=U.VERSION + 1)
    monkeypatch.setattr(U, "USES", (*U.USES, more))
    monkeypatch.setattr(U, "VERSION", U.VERSION + 1)
    assert alone(40, {"version": 1}) == before
    assert any(sp["use"] == "new" for sp in alone(40))


# ---------------------------------------------------------------- the trailers
def test_a_thousand_alone_are_sound():
    seen = collections.Counter()
    for i, sp in enumerate(alone(1000)):
        assert V.problems(sp) == [] and SP.legal(sp) == [] and V.write(V.read(V.write(sp))) == V.write(sp), i
        assert sp["state"] == "OFF" and sp.get("legs", "down") == "down" and "trailer" not in sp, i
        seen[sp["use"]] += 1
    assert set(seen) == {u.id for u in U.uses()}


def test_eight_hundred_behind_a_truck_are_sound():
    seen = collections.Counter()
    for i, sp in enumerate(sets(800)):
        assert wrong(sp) == [], (i, wrong(sp))
        seen[sp["use"]] += 1
    assert not set(seen) - {u.id for u in U.uses(behind=True)} and len(seen) >= 18


@pytest.mark.parametrize("u", [u.id for u in U.uses(behind=True, long_sets=True)])
def test_every_use_finds_a_truck(u):
    for sp in sets(8, {"use": u}):
        assert wrong(sp) == [] and sp["use"] == u


def test_the_same_number_gives_the_same():
    assert alone(20) == alone(20) and sets(20) == sets(20)


def test_long_sets_only_where_they_are_allowed():
    assert all("trailer" not in sp["trailer"] for sp in sets(150))
    got = sets(6, {"use": "long_sets"})
    assert all(len(SP.train(sp)) == 3 and 18.75 < U.length(sp) <= 25.25 for sp in got)
    assert any("trailer" in sp["trailer"] for sp in sets(60, {"long_sets": True, "use": {"curtain": 1, "long_sets": 1}}))


def test_nothing_is_drawn_that_is_not_on_offer():
    offered = {d.id for i in STARTS for d in V.designs_of(V.design(i).kind)}
    assert {U.random_trailer(i)["design"] for i in range(80)} <= offered and {V.random_spec(i, {"group": "trailer"})["design"] for i in range(80)} <= offered


def test_random_spec_comes_here_for_a_trailer():
    assert V.random_spec(5, {"group": "trailer"})["use"] in {u.id for u in U.uses()}
    assert V.random_spec(5, {"group": "trailer", "use": "bales"})["use"] == "bales"
    kinds = {d.kind for d in map(V.design, U.designs())}
    for k in kinds:
        if V.designs_of(k):
            assert V.random_spec(5, {"kind": k})["kind"] == k
    out = [d.id for k in kinds for d in V.designs_of(k, offered=False) if d.frame is not None and d.id not in U.designs()]
    for d in out:                                                    # (a start the table does not name is still drawn when it is asked for)
        assert V.random_spec(5, {"design": d})["design"] == d


@pytest.mark.parametrize("hold, holds", [
    ({"design": "semi_flat_long"}, lambda t: t["design"] == "semi_flat_long"),
    ({"kind": V.design("trailer_centre_box").kind}, lambda t: t["kind"] == V.design("trailer_centre_box").kind),
    ({"use": ("sand", "cable")}, lambda t: t["use"] in ("sand", "cable")),
    ({"place": "port"}, lambda t: U.use(t["use"]).places.get("port")),
    ({"axle_count": (2, 2)}, lambda t: U._axles(t, frame(t)) == 2),
    ({"load": "none"}, lambda t: t.get("load", "none") == "none"),
    ({"body": "curtain"}, lambda t: t["body"] == "curtain"),
])
def test_what_is_held_stays(hold, holds):
    for t in alone(20, hold):
        assert holds(t) and V.problems(t) == [], V.write(t)
    for sp in sets(8, hold):
        assert holds(sp["trailer"]) and wrong(sp) == [], V.write(sp)


def test_paint_and_dirt_are_held():
    assert all(sp["paint"]["scheme"] == "one" and sp["dirt"] == .7 for sp in alone(12, {"dirt": .7, "scheme": "one"}) + sets(8, {"dirt": .7, "scheme": "one"}))


def test_the_length_is_held():
    assert all(U.length(t) <= 9.0 for t in alone(20, {"long": 9.0}))
    assert all(16.0 <= U.length(sp) <= 17.0 for sp in sets(20, {"long": (16.0, 17.0)}))


def test_the_truck_is_held_and_so_is_the_trailer():
    for sp in sets(12, {"truck": {"design": "truck_site"}}):
        assert sp["design"] == "truck_site" and wrong(sp) == []
    for i, sp in enumerate(sets(20)):
        t = sp["trailer"]
        got = U.truck_for(900 + i, t, ANY["truck"])
        assert got["trailer"] == t and wrong(got) == [], i
        again = U.trailer_for(900 + i, sp, {"design": STARTS})
        assert {k: v for k, v in again.items() if k != "trailer"} == {k: v for k, v in sp.items() if k != "trailer"} and V.problems(again) == [] and SP.legal(again) == [], i


def test_what_cannot_be_is_said():
    with pytest.raises(ValueError, match="No trailer fits"):
        U.random_trailer(1, {"design": STARTS, "long": 1.0})
    with pytest.raises(ValueError, match="No truck"):
        U.random_combination(1, {**ANY, "long": 4.0})


def test_neighbours_differ():
    for hold, behind in (({"design": STARTS}, False), ({"design": STARTS, "place": "port"}, False), (ANY, True)):
        row = U.several(25, 3, hold, behind=behind)
        keys = [(*U.set_up(sp), str(sp["paint"].get("scheme")), str(sp["paint"].get("c1"))) for sp in row]
        assert all(keys[k] not in keys[max(0, k - U.APART + 1):k] for k in range(len(keys))), hold


def test_a_fleet_has_one_paint():
    row = U.several(5, 8, {"use": "curtain"}, fleet=True)
    assert len({json.dumps(sp["paint"], sort_keys=True) for sp in row}) == 1 and len({sp["design"] for sp in row}) == 1


def test_a_blade_goes_with_its_escort():
    assert any(U.escorts(sp)["rear"] for sp in sets(8, {"use": "wind_parts"})) and all(sum(U.escorts(sp).values()) for sp in sets(12, {"use": "wind_parts"}) if U.length(sp) > 27)
    assert all(U.escorts(sp) == {"front": 0, "rear": 0} for sp in sets(8, {"use": "curtain"}))


def test_a_port_a_town_and_a_wind_farm_look_like_it():
    share = lambda place, uses: sum(t["use"] in uses for t in alone(250, {"place": place})) / 250          # noqa: E731
    assert share("port", ("container",)) > .3 and share("wind", ("wind_parts", "cable", "machines", "heavy", "sand", "long_goods")) > .8
    assert share("town", ("container", "heavy", "wind_parts", "machines")) == 0


# ---------------------------------------------------------------- by hand
def _part(job):
    first, n, step, long_sets = job
    seen, bad = collections.Counter(), []
    for i in range(first, n, step):
        sp = U.random_combination(i, {**ANY, "long_sets": long_sets})
        t = sp["trailer"]
        seen[sp["use"], t["design"], sp["design"]] += 1
        bad += [(i, w) for w in wrong(sp)]
    return seen, bad


if __name__ == "__main__" and "--prove" in sys.argv:
    from multiprocessing import get_context
    n = int(sys.argv[sys.argv.index("--prove") + 1])
    with get_context("fork").Pool(4) as pool:
        parts = pool.map(_part, [(k, n, 4, True) for k in range(4)])
    seen, bad = sum((p[0] for p in parts), collections.Counter()), [b for p in parts for b in p[1]]
    print(f"{sum(seen.values())} combinations, {len(bad)} with a fault", bad[:10])
    for k, name in enumerate(("use", "trailer", "truck")):
        c = collections.Counter()
        for key, x in seen.items():
            c[key[k]] += x
        print(name, " · ".join(f"{i} {x}" for i, x in c.most_common()))
    raise SystemExit(bool(bad))

if __name__ == "__main__" and "--record" in sys.argv:
    have = json.load(open(KEPT)) if os.path.exists(KEPT) else {}
    if str(U.VERSION) in have and "--again" not in sys.argv:
        raise SystemExit(f"version {U.VERSION} is written already; once it is on main it does not change (--again: before that)")
    have[str(U.VERSION)] = digest(U.VERSION)
    json.dump(have, open(KEPT, "w"), indent=0)
