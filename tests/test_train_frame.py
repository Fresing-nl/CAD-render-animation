"""Trains you put together, the frame (task 0905a): every sort of rail vehicle at its real size and weight, what does not fit said in a sentence,
whole trains, and what they do on a track. Numbers of real vehicles: ``tasks/0905/REF-trains.md``."""
from __future__ import annotations

import json
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                       # noqa: E402
from fresing_render.core.vehicles import consist as C, modular, train_frame as F     # noqa: E402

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


@pytest.mark.parametrize("i", STARTS)
def test_a_sort_is_drawn_inside_its_size_and_its_limits(i):
    q, total = lay(new(i)), [0, 0, 0]
    wide, high = q.outline()
    for p in q.pieces():
        counts = []
        for level in ("close", "near", "light"):
            m = modular.model_of(p, level, False, F.BUDGET)
            counts.append(sum(len(x.T) for x in m.parts))
            if level == "near" and m.parts:
                P = np.concatenate([x.V for x in m.parts]) * [*p.turn, 1] + p.at
        assert all(c <= b for c, b in zip(counts, F.BUDGET[p.kind])), (p.module.id, counts)
        total = [a + b for a, b in zip(total, counts)]
        if not (p.module.role in ("gear", "shape") and "shared" in {q.mod[e].support for e in ("front", "rear")}) and p.module.id != "hung":
            assert np.abs(P[:, 0]).max() < q.length / 2 + .12, p.module.id
        assert P[:, 2].min() > -.04 and P[:, 2].max() < high + (1.7 if p.kind == "thing" else .12), p.module.id
        assert p.kind == "thing" or np.abs(P[:, 1]).max() < max(wide / 2, .7) + .12, p.module.id
    assert total[0] <= 300000 and total[1] <= 60000 and total[2] <= 6000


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
    assert C.fits(row, C.Track(gauge=1.435, radius=300, axle=22.5, platform=700, outline=(3.15, 4.65), grade=3, wire=True)) == []
    said = {n: [s.text for s in C.fits(row, C.Track(**{n: v}))] for n, v in dict(gauge=1.0, radius=80, axle=18, edge=.3, outline=(2.6, 4.0), grade=25, wire=False).items()}
    for n, word in dict(gauge="1435 mm track, this one is 1000 mm", radius="takes a bend of 150 m, this one is 80 m", axle="this track carries 18 t", edge="above the platform", outline="wide, this track has room", grade="Too heavy for this climb",
                        wire="needs a wire").items():
        assert any(word in t for t in said[n]), (n, said[n])
    long = C.Row(C.new(("unit", "double_deck")))
    assert any("not every door" in s.text for s in C.fits(long, C.Track(platform=120))) and not C.fits(long, C.Track(platform=170))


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


# --------------------------------------------------------------------------------------------- the train's text
def test_equal_wagons_are_written_once():
    t = C.new("diesel_hood", ("container_60", 40))
    assert len(C.write(t)) < 600 and C.read(C.write(t)) == t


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
def test_vehicles_stand_in_blender():
    import fresing_render
    from fresing_render.blender import vehicles as BV
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    try:
        for i in ("electric", "container_60", "regional_mid", "tram_mid", "well_twelve"):
            root = BV.add(bpy.context.scene, new(i))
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
        fresing_render.unregister()


def test_a_street_never_gets_a_train_by_chance():
    assert all(V.get(k).weight == 0 for k, _t, _n in F.KINDS_OF_RAIL)
