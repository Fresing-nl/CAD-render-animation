"""Trains you put together, the frame (task 0905a): every sort of rail vehicle at its real size and weight, what does not fit said in a sentence,
whole trains, and what they do on a track. Numbers of real vehicles: ``tasks/0905/REF-trains.md``."""
from __future__ import annotations

import json
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                       # noqa: E402
from fresing_render.core.vehicles import assembly, consist as C, far, modular, train_frame as F     # noqa: E402
import train_sorts                                                                   # noqa: E402

STARTS = sorted(s.id for s in F.modules("start"))
UNITS = sorted(u.id for u in F.modules("unit"))
ALONE = ("own", "carries", "shared")


def new(i, **own):
    return V.new(F.module("start", i).kind, design="rail_" + i, **own)


def lay(sp):
    return F.FRAME.layout(sp)


# --------------------------------------------------------------------------------------------- the sorts
@pytest.mark.parametrize("i", STARTS)
def test_a_sort_is_whole_as_it_is(i):
    s, sp = F.module("start", i), new(i)
    q = lay(sp)
    assert V.problems(sp) == [] and q.clashes == []
    for n, v in s.usual.items():                                       # everything it says is a choice it has
        f = q.f[n]
        assert f.takes(v if f.sort != "several" else list(v)), (n, v)
        assert f.sort != "one" or f.options[0].id == v, n
    assert q.length == pytest.approx(s.usual["length"])
    assert s.tare == 0 or q.tare == pytest.approx(s.tare, abs=.05)
    assert .55 < (F._RAW.get("rail_" + i, 1.0) or 1.0) < 3.1, "the plain body and its real weight are far apart"
    assert s.offered is False
    assert sp.get("under") == (s.usual.get("under") or F.body_of(sp).usual.get("under") or "one"), "it was given other bogies to carry its weight"


def drawn_inside(i):
    """A sort drawn at every level stays inside its size and its limits. Task 1027: 4 - 80 s each, so the sorts are dealt out over
    ``test_train_frame_sorts_<k>.py`` by the seconds they take (``train_sorts.py``)."""
    q, total = lay(new(i)), [0, 0, 0]
    wide, high = q.outline()
    heights = {level: [] for level in ("close", "near", "light")}
    placed, lamps = [], []
    for p in q.pieces():
        counts = []
        for level in ("close", "near", "light"):
            m = modular.model_of(p, level, False, F.BUDGET)
            counts.append(sum(len(x.T) for x in m.parts))
            for part in m.parts:
                z = part.V[:, 2] + p.at[2]
                heights[level].extend((z.min(), z.max()))
            if level == "near":
                lamps.extend(modular.placed_lamps(m.lamps, p))
                # Use the same shells and whole-train triangle limit as the scene, without painting textures.
                if F.FAR[p.kind] and (m.skin is not None or m.boxes or m.far):
                    points, normals = far.shell(m, F.FAR[p.kind])
                    v = points.reshape(-1, 3)
                    data = {"V": v, "N": normals.reshape(-1, 3), "uv": np.zeros((len(v), 2))}
                    placed.append((p, assembly.Shape(p.key, p.kind, p.module.label, {"far": data})))
            if level == "near" and m.parts:
                P = np.concatenate([x.V for x in m.parts]) * [*p.turn, 1] + p.at
        assert all(c <= b for c, b in zip(counts, F.BUDGET[p.kind])), (p.module.id, counts)
        total = [a + b for a, b in zip(total, counts)]
        if not (p.module.role in ("gear", "shape") and "shared" in {q.mod[e].support for e in ("front", "rear")}) and p.module.id != "hung":
            assert np.abs(P[:, 0]).max() < q.length / 2 + .12, p.module.id
        assert P[:, 2].min() > -.04 and P[:, 2].max() < high + (1.7 if p.kind == "thing" else .12), p.module.id
        assert p.kind == "thing" or np.abs(P[:, 1]).max() < max(wide / 2, .7) + .12, p.module.id
    mesh = assembly._far(placed, q.axle_list(), lamps)
    heights["far"] = mesh["V"][:, 2]
    assert len(mesh["V"]) // 3 + len(mesh["lamp_T"]) <= 300
    for level, z in heights.items():
        assert min(z) == pytest.approx(min(heights["near"]), abs=.030), level
        assert max(z) == pytest.approx(max(heights["near"]), abs=.030), level
        assert np.ptp(z) == pytest.approx(np.ptp(heights["near"]), abs=.030), level
    assert total[0] <= 300000 and total[1] <= 60000 and total[2] <= 6000


def test_every_sort_is_drawn_in_one_file():
    """Task 1027: what the files really try, read from their own test: every sort there is, each once."""
    import glob
    import importlib
    import os
    files = sorted(os.path.basename(f)[:-3] for f in glob.glob(os.path.join(os.path.dirname(__file__), "test_train_frame_sorts_*.py")))
    assert files == [f"test_train_frame_sorts_{k}" for k in range(1, train_sorts.FILES + 1)]
    tried = []
    for name in files:
        m = importlib.import_module(name)
        assert m.SPLIT_FROM == "test_train_frame"
        mark, = m.test_a_sort_is_drawn_inside_its_size_and_its_limits.pytestmark
        assert mark.name == "parametrize" and mark.args[0] == "i" and mark.args[1]
        tried += mark.args[1]
    assert sorted(tried) == STARTS


def test_a_new_sort_gets_a_file_by_itself():
    more = [*STARTS, "zz_new", "aa_new", "mm_new"]
    parts = [train_sorts.part(k, more) for k in range(1, train_sorts.FILES + 1)]
    assert sorted(i for p in parts for i in p) == sorted(more)
    load = [sum(train_sorts.SECS.get(i, train_sorts.NEW) for i in p) for p in parts]
    assert max(load) - min(load) <= train_sorts.NEW, load                    # evenly dealt, the new ones too
    assert set(train_sorts.SECS) <= set(STARTS), "a sort that is gone still has its seconds in train_sorts.py"


# length over the couplings, empty tonnes of whole trains [REF-trains.md 3]
@pytest.mark.parametrize("unit, own, length, tare", [("double_deck", {"cars": "6"}, 162, 352), ("double_deck", {"cars": "4"}, 108.6, 237), ("fast", {}, 200.8, 409), ("fast_shared", {}, 200, 380), ("regional", {}, 59.56, 110),
                                                     ("regional", {"cars": "4"}, 75.76, 138), ("metro", {}, 116.2, 190), ("metro", {"cars": "3"}, 59.6, 95), ("container_80", {}, 26.39, 28), ("container_90", {}, 29.59, 31),
                                                     ("pocket", {}, 34.2, 35), ("cars", {}, 31, 32.5), ("steam", {}, 22.975, 110), ("light", {}, 39, 58), ("tram", {}, 30, 37)])
def test_a_ready_row_is_as_long_and_heavy_as_the_real_one(unit, own, length, tare):
    row = C.Row(C.new(("unit", unit, own)))
    assert row.length == pytest.approx(length, abs=1.0)
    assert row.tare == pytest.approx(tare, rel=.13)


@pytest.mark.parametrize("u", UNITS)
def test_every_choice_of_a_ready_row_goes_together(u):
    m = F.module("unit", u)
    for o in (m.fields[0].options if m.fields else (None,)):
        for turned in (False, True):
            t = C.add(C.new(), ("unit", u, {m.fields[0].id: o.id} if o else {}), turned=turned)
            row = C.Row(t)
            assert [s.text for s in row.faults()] == []
            assert sum(sum(c.axles.values()) for c in row.cars) == pytest.approx(row.mass, abs=1e-6)          # what stands on the rail is what it weighs
            assert C.read(C.write(t)) == t


# --------------------------------------------------------------------------------------------- what fits
def test_shared_bogies_are_made_once():
    row = C.Row(C.new(("unit", "fast_shared")))
    assert len([r for r in row.runs() if r.kind == "bogie"]) == 2 * 2 + 9                          # two power cars, nine under eight cars
    at = [a for r in row.runs() for a in r.axles]
    assert len(at) == 26 and min(abs(a - b) for k, a in enumerate(sorted(at)) for b in sorted(at)[k + 1:]) > 1.0
    assert sum(r.shared is not None for r in row.runs()) == 7


def test_places_run_from_front_to_back():
    row = C.Row(C.new("diesel_hood", ("open", 3), ("unit", "container_90")))
    assert [round(c.front, 2) for c in row.cars] == [round(x, 2) for x in np.cumsum([0, *[c.lay.length for c in row.cars[:-1]]])]
    turned = C.Row(C.reverse(row.t))
    assert turned.length == pytest.approx(row.length) and turned.mass == pytest.approx(row.mass)
    assert [r.at for r in turned.runs()] == pytest.approx(sorted(row.length - r.at for r in row.runs()), abs=1e-3)


@pytest.mark.parametrize("a, b, word", [("electric", "intercity_mid", "do not couple"), ("us_six", "open", "do not couple"), ("open", "field_tub", "600 mm"), ("regional_end", "open", ""), ("open", "regional_mid", "made to carry"),
                                        ("light_end", "light_end", "not made to carry it"), ("fast_shared_end", "regional_mid", "both ends carry")])
def test_what_does_not_couple_is_said(a, b, word):
    said = [s.text for s in C.Row(C.new(a, b)).faults()]
    assert any(word in s and s.startswith("Between 1, ") for s in said), said


def test_two_that_both_rest_are_said():
    a = C.add(C.new("light_end"), "light_end", turned=True)
    assert any("nothing carries them" in s.text for s in C.Row(a).faults())


def test_an_end_that_rests_on_nothing_is_said():
    assert any("made for a neighbour" in s.text for s in C.Row(C.new("regional_mid")).faults())
    assert C.Row(C.new()).faults()[0].text == "There is no vehicle in this train"


def test_the_track():
    row = C.Row(C.new("electric", ("open", 30), "coach"))
    assert row.faults() == []
    assert C.fits(row, C.Track(gauge=1.435, radius=300, axle=22.5, platform=700, outline=(3.15, 4.65), wider=.05, grade=3, wire=True)) == []
    said = {n: [s.text for s in C.fits(row, C.Track(**{n: v}))] for n, v in dict(gauge=1.0, radius=80, axle=18, edge=.3, outline=(2.6, 4.0), grade=25, wire=False).items()}
    for n, word in dict(gauge="1435 mm track, this one is 1000 mm", radius="takes a bend of 150 m, this one is 80 m", axle="this track carries 18 t", edge="above the platform", outline="wide, this track has room", grade="Too heavy for this climb",
                        wire="needs a wire").items():
        assert any(word in t for t in said[n]), (n, said[n])
    long = C.Row(C.new(("unit", "double_deck")))
    assert any("not every door" in s.text for s in C.fits(long, C.Track(platform=120))) and not C.fits(long, C.Track(platform=170))


def test_how_far_a_car_swings_out_counts_in_a_bend():
    """[tasks/0976/e]: a coach of 2.83 m with 25 mm on each side was let into a bend of 150 m, where its middle goes 306 mm inwards."""
    def said(i, **k):
        return [s.text for s in C.fits(C.Row(C.new(i)), C.Track(**k))]
    text, = said("coach", radius=150, outline=(2.88, 6))
    assert "2.83 m wide" in text and "bend of 150 m" in text and "needs 3.44 m" in text and "room for 2.88 m" in text
    assert said("coach", outline=(2.88, 6)) == said("coach", radius=3000, outline=(2.88, 6)) == said("coach", radius=150, outline=(3.45, 6)) == said("coach", radius=150, outline=(2.88, 6), wider=.29) == []
    assert len(said("coach", radius=150, outline=(2.7, 6))) == 1, "too wide is said once"
    # the ends count too, without the coupling: the locomotive's nose swings out further than its middle goes in
    q = lay(new("electric"))
    inside, _out = q.swing(150)
    assert q.outline(False)[0] + 2 * inside < q.required_width(150) < q.outline(False)[0] + 2 * q.swing(150)[1]


def test_room_in_a_bend_is_the_known_one():
    """[REF-trains.md 5]: middle in, ends out, millimetres in a bend of 150 m."""
    for i, inside, outside in (("container_60", 171, 154), ("container_80", 313, 248), ("open", 70, 94), ("electric", 83, 217), ("coach", 306, 275)):
        a, b = lay(new(i)).swing(150)
        assert a * 1000 == pytest.approx(inside, abs=6) and b * 1000 == pytest.approx(outside, abs=9), (i, a, b)


def test_buffers_lock_only_between_very_unlike_neighbours():
    row = C.Row(C.new("shunter_new", "coach", "coach"))
    assert row.locks(0) > row.locks(1) and row.locks(1) == 0
    assert row.locks(0) < 250


# --------------------------------------------------------------------------------------------- choices
def test_a_heavy_load_is_refused_or_gives_way():
    sp = new("container_60", loads=(["c20", {"tonnes": 30}], ["c40", {"tonnes": 30}]))
    assert V.problems(sp) == []
    assert V.why_not(sp, "loads", (["c40", {"tonnes": 30}], ["c40", {"tonnes": 30}])), "two of 40 ft do not stand on 60 ft"


def test_a_wagon_takes_vehicles_and_models():
    car = V.new("van")
    sp = V.change(new("flat_stakes"), loads=())
    sp = V.change(sp, carries=[{"vehicle": car}, {"vehicle": car, "turned": True}, {"model": "Pump", "size": [6, 2.5, 2.4], "tonnes": 18}])
    q = lay(sp)
    assert len(q.stands) == 3 and q.clashes == []
    rooms = sorted((s.mid - s.length / 2, s.mid + s.length / 2) for s in q.stands)
    assert all(a[1] <= b[0] + 1e-6 for a, b in zip(rooms, rooms[1:]))
    assert q.load > 18 and V.write(V.read(V.write(sp))) == V.write(sp)
    for wrong in ([{"vehicle": new("open")}], [{"model": "x"}], [{"model": "Pump", "size": [6, 2.5, 2.4], "tonnes": 900}], "abc", [3]):
        with pytest.raises(ValueError):
            V.change(sp, carries=wrong)


def test_the_loads_axle_weights_add_up():
    q = lay(new("container_60", loads=(["c20", {"tonnes": 30}], "c40")))
    assert sum(q.axle_t.values()) == pytest.approx(q.gross) and max(q.axle_t.values()) > min(q.axle_t.values())


def test_four_bogies_at_one_end_carry_what_stands_on_that_end():
    """Task 0905d1: the last of them stood nearer to the shared bogie at the other end and was given that one's share."""
    q = lay(V.change(new("container_80_half"), gear="narrow_goods", gauge="1000", under="four", rear="shared"))
    axles, push = q.forces(more={})
    assert sum(axles.values()) + sum(push.values()) == pytest.approx(q.gross, abs=1e-6)


def test_any_number_or_choice_gives_a_whole_vehicle_or_a_sentence():
    rnd = random.Random(905)
    for _k in range(500):
        sp = new(rnd.choice(STARTS))
        for _n in range(4):
            f = rnd.choice(V.fields(sp))
            if f.sort == "one":
                v = rnd.choice(f.ids())
            elif f.sort == "number":
                v = rnd.choice([None, round(rnd.uniform(f.lo, f.hi), 2)])
            elif f.sort == "several":
                v = [rnd.choice(f.ids()) for _ in range(rnd.randint(0, 3))] if f.ids() else []
            else:
                continue
            try:
                sp = V.change(sp, **{f.id: v})
            except ValueError as e:
                assert str(e) and "Traceback" not in str(e)
                continue
            assert V.problems(sp) == [], (sp, f.id, v)
        q = lay(sp)
        assert sum(q.forces(more={})[0].values()) + sum(q.forces(more={})[1].values()) == pytest.approx(q.gross, abs=1e-6)
        assert V.read(V.write(sp)) == sp


def test_every_pair_of_body_and_running_gear_is_drawn():
    for b in F.modules("body"):
        for g in (g for g in F.modules("gear") if set(g.kinds) & set(b.kinds)):
            kind = next(k for k in b.kinds if k in g.kinds)
            s = next(s for s in F.modules("start") if s.kind == kind)
            try:
                sp = V.change(new(s.id), body=b.id, gear=g.id)
            except ValueError as e:
                assert str(e)
                continue
            assert sum(len(p.T) for p in F.make(sp, "light").parts) > 0


# --------------------------------------------------------------------------------------------- found by the independent tester
def crate(long, high=2, **more):
    return {"model": "Crate", "size": [long, 2, high], "tonnes": 5, **more}


def said(sp, name, value):
    return V.why_not(sp, name, value)


def test_another_body_takes_what_stood_on_it_away_and_says_so():
    sp = V.change(new("flat_stakes"), loads=(), carries=[crate(3)])
    got, words = V.change_said(sp, body="hopper")
    assert got["body"] == "hopper" and any("What stood on it went" in w for w in words) and V.problems(got) == []


def rooms(q):
    """(from, to, height it stands on) of everything on it."""
    out = [(s.mid - s.length / 2, s.mid + s.length / 2, s.at[2]) for s in q.stands]
    for p in q.puts:
        if p.field == "loads":
            long = p.module.size(p.v)[0]
            out.append((p.x - long / 2, p.x + long / 2, p.z))
    return sorted(out, key=lambda r: (r[2], r[0]))


@pytest.mark.parametrize("loads, carries", [((), [crate(4), crate(4, at=0)]), (("machine",), [crate(4, at=0)]), ((["c20", {"tonnes": 10}],), [crate(3, at=0)]), ((), [crate(3, at=-5), crate(4)]), ((), [crate(3, at=5), crate(3, at=-5), crate(3), crate(3)])])
def test_nothing_stands_in_another_thing(loads, carries):
    q = lay(V.change(new("flat_stakes"), loads=loads, carries=carries))
    got = rooms(q)
    assert q.clashes == [] and len(got) == len(loads) + len(carries)
    assert all(a[1] <= b[0] + 1e-6 for a, b in zip(got, got[1:]) if a[2] == b[2]), got


def test_two_things_at_one_place_are_refused():
    sp = V.change(new("flat_stakes"), loads=())
    assert "something else stands there" in said(sp, "carries", [crate(4, at=0), crate(4, at=1)])


@pytest.mark.parametrize("kind", ["semi_curtain", "semi_tipper", "semi_container", "semi_box"])
def test_a_trailer_s_king_pin_is_on_its_stand(kind):
    from fresing_render.core.vehicles import spec
    trailer = V.new(kind)
    q = lay(V.change(new("pocket"), carries=[{"vehicle": trailer}]))
    s = q.stands[0]
    pin = spec.trait(trailer, "hitch")[1]
    stand = [p for p in q.pieces() if p.kind == "stand"]
    assert len(stand) == 1 and stand[0].at[0] == pytest.approx(s.at[0] + pin[0], abs=.002)
    assert stand[0].at[2] + stand[0].v.stand_z == pytest.approx(s.at[2] + pin[2], abs=.002)
    assert "turn the wagon" in said(new("pocket"), "carries", [{"vehicle": trailer, "turned": True}])


def test_no_wagon_balances_on_one_axle():
    assert "tip over" in said(new("box_short"), "under", "middle")
    with pytest.raises(ValueError):
        V.change(new("box_short"), shift=3.59)


@pytest.mark.parametrize("start, own", [("tank", {"body_top": 2.8}), ("silo", {"body_top": 2.8}), ("tank", {"body_tank": 3.4, "body_top": 3.5}), ("us_tank", {"body_top": 3.7}), ("coach", {"body_top": 2.6})])
def test_no_body_goes_through_its_wheels_or_is_too_low_for_a_door(start, own):
    with pytest.raises(ValueError):
        V.change(new(start), **own)


def test_the_outline_counts_everything_that_is_drawn():
    assert lay(new("timber", loads=(), body_stake_high=3.0)).outline()[1] > 4.2
    assert lay(new("container_60", loads=(), body_top=.7)).outline()[1] >= 1.155


def test_a_raised_pantograph_is_under_its_wire():
    row = C.Row(C.new(new("electric", roof=[["pantograph", {"up": "yes"}]])))
    assert C.fits(row, C.Track(outline=(3.15, 4.65), wire=True)) == []
    assert row.cars[0].lay.outline()[1] > 5


def test_no_truck_on_the_lower_deck_and_no_trailer_behind_it():
    truck = V.new("truck")
    sp = V.change(new("cars_half"), carries=[{"vehicle": truck}])
    assert lay(sp).stands[0].at[2] > 3, "it goes on the upper deck"
    assert "above the deck" in said(new("cars_half"), "carries", [{"vehicle": truck}, {"vehicle": truck}, crate(6)]) or said(new("cars_half"), "carries", [{"vehicle": truck}] * 3)
    pulls = {**truck, "trailer": V.new("semi_curtain")}
    with pytest.raises(ValueError, match="Take its trailer off"):
        V.change(new("flat_stakes", loads=()), carries=[{"vehicle": pulls}])


def test_nothing_wider_than_between_the_stakes():
    assert "wide" in said(new("timber"), "loads", [["machine", {"across": 4.5}]])


def test_an_unknown_vehicle_does_not_couple_its_neighbours():
    t = C.new("electric", "open", "us_six")
    t["cars"][1]["v"]["design"] = "rail_from_later"
    row = C.Row(t)
    assert [s.cars for s in row.faults()] == [(1,)] and len(row.lamps()) == 3 and row.lamps()[2] and row.joints() == []


def test_the_step_down_to_the_platform_counts_too():
    row = C.Row(C.new("double_mid"))
    assert any("below the platform" in s.text for s in C.fits(row, C.Track(edge=.9))) and C.fits(row, C.Track(edge=.7)) == []


def test_a_wrong_place_is_a_sentence():
    t = C.new("open", "tank")
    for wrong in (lambda: C.add(t, "open", at="x"), lambda: C.turn(t, None), lambda: C.split(t, None), lambda: C.add(t, 5)):
        with pytest.raises(ValueError):
            wrong()
    assert len(C.new(["open", "tank"])["cars"]) == 2
    assert C.read('{"cars":[{"v":{"kind":"rail_wagon","design":"rail_open"},"turned":"yes"}]}') is None


def test_a_length_or_a_bogie_never_makes_another_vehicle():
    for start, own in (("tank_gas", {"length": 10}), ("electric", {"gear": "us_four"}), ("container_60", {"length": 13})):
        try:
            assert V.change(new(start), **own)["body"] == new(start)["body"]
        except ValueError as e:
            assert str(e)


# --------------------------------------------------------------------------------------------- the train's text
def test_equal_wagons_are_written_once():
    t = C.new("diesel_hood", ("container_60", 40))
    assert len(C.write(t)) < 700 and C.read(C.write(t)) == t


@pytest.mark.parametrize("text", ["", "[]", "{}", "null", '{"cars":[1]}', '{"cars":[{"v":{}}]}', '{"cars":[{"v":{"kind":"rail_wagon","design":"rail_open"},"n":100000000}]}', '{"cars":[{"v":{"kind":5}}]}', "[" * 5000])
def test_a_broken_text_is_no_train(text):
    assert C.read(text) is None


def test_a_vehicle_from_a_newer_app_stays_and_is_named():
    t = C.new("electric", "open")
    d = json.loads(C.write(t))
    d["cars"][1]["v"]["design"], d["later"] = "rail_from_later", 7
    got = C.read(json.dumps(d))
    assert got is not None and any(s.text.startswith("Vehicle 2: ") for s in C.Row(got).faults())
    again = json.loads(C.write(got))
    assert again["later"] == 7 and again["cars"][1]["v"]["design"] == "rail_from_later"


def test_a_unit_stays_whole():
    t = C.new("diesel_hood", ("unit", "container_90"), "tank")
    assert len(C.remove(t, 2)["cars"]) == 2
    back = C.turn(t, 1)
    assert [c["turned"] for c in back["cars"]] == [False, False, True, False] and C.Row(back).faults() == []
    for wrong in (lambda: C.split(t, 2), lambda: C.add(t, "tank", at=2), lambda: C.new("nothing"), lambda: C.new(("open", 0)), lambda: C.new(V.new("van")), lambda: C.unit("fast", cars="99"), lambda: C.unit("fast", x=1), lambda: C.remove(t, 9)):
        with pytest.raises(ValueError):
            wrong()
    front, rear = C.split(t, 1)
    assert C.join(front, rear)["cars"] == t["cars"]
    assert len(C.remove(C.apart(t, 1), 1)["cars"]) == 3
    two = C.new((("unit", "container_90"), 2))
    assert [c["set"] for c in two["cars"]] == [1, 1, 2, 2]


def test_white_at_the_front_red_at_the_rear():
    row = C.Row(C.new(("unit", "regional")))
    there, back = row.lamps(), row.lamps(forward=False)
    assert there == [{F.LAMPS["front", "white"]: 1.0}, {}, {F.LAMPS["front", "red"]: 1.0}]            # the last car stands the other way round
    assert back == [{F.LAMPS["front", "red"]: 1.0}, {}, {F.LAMPS["front", "white"]: 1.0}]


def test_a_long_train_is_worked_out_at_once():
    import steady
    t = C.new("electric", ("container_60", 20), (("unit", "container_90"), 10), ("tank", 10))
    C.Row(t)
    assert steady.scaled(*steady.best(lambda: C.Row(t))) < .3


# --------------------------------------------------------------------------------------------- in the scene
def test_vehicles_stand_in_blender(tmp_path):
    import fresing_render
    from fresing_render.blender import vehicles as BV
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    old, BV.FOLDER[0] = BV.FOLDER[0], str(tmp_path)
    try:
        for i in ("coach", "electric", "container_60", "regional_mid", "tram_mid", "well_twelve"):
            root = BV.add(bpy.context.scene, new(i))
            if i == "coach":
                BV.set_level(root, "FAR")
                for bogie in lay(new(i)).bogies():
                    for side in (-1, 1):
                        assert any(abs(v.co.x - bogie.x) < 1.8 and side * v.co.y > .85 and v.co.z < .8 for v in root.data.vertices)
            assert BV.is_vehicle(root) and V.write(BV.spec(root)) == V.write(new(i))
        meshes = len(bpy.data.meshes)
        BV.add(bpy.context.scene, new("container_60"))
        assert len(bpy.data.meshes) == meshes, "a second wagon makes no shape again"
        root = BV.add(bpy.context.scene, new("well_twelve"), parts=True)
        bpy.context.view_layer.update()
        at = {o.get(BV.PART): o.matrix_world.translation.copy() for o in BV._own_objects(root)}
        q = lay(new("well_twelve"))
        assert set(at) == {"body", *(s.name for s in q.supports), *(n for s in q.supports for n in s.sets)}
        for s in q.supports:
            assert at[s.name].x == pytest.approx(s.x, abs=1e-3)
            for x, n in zip(s.axles, s.sets):
                assert at[n].x == pytest.approx(s.x + x, abs=1e-3) and at[n].z == pytest.approx(q.wheel_r, abs=1e-3)
    finally:
        BV.FOLDER[0] = old
        fresing_render.unregister()


def test_a_street_never_gets_a_train_by_chance():
    assert all(V.get(k).weight == 0 for k, _t, _n in F.KINDS_OF_RAIL)
