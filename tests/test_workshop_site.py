"""Task 0630a: buildings of the ONE workshop on the terrain – levels in the core, aprons, yards, the building / yard
stamps (``core/workshop_site.py``). Pure Python, no Blender. The prototype's 10 checks (prep 0630) plus R1, R2, R4."""
import json
import math
import time

import numpy as np
import pytest

from fresing_render.core import terrain as T
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S
from workshop_0624_cases import saw, shop

CASES_0624 = {"saw": lambda: saw(steel="rafters"), "shop_0624": shop}      # saw-tooth, steel, mezzanine, markings


def _site(step=0.5):
    ws = W.rectangle(26.0, 20.0, 7.0, "pitched", 10.0, name="Hall")     # the machine's hall, level 0, at 0 … 26
    S.add_building(ws, "office", at=(50.0, 10.0), turn=0.0, level=0.0)
    S.add_building(ws, "store", at=(15.0, 50.0), turn=30.0, level=0.0)
    t = T.Terrain.new(140, 140, step, centre=(25, 20))
    t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=0.0, centre=(25, 20))
    return ws, t


def _named(ws, name):
    return next(b for b in S.buildings(ws) if b.name == name)


# ------------------------------------------------------------------------------------------- the prototype's checks

def test_buildings_are_the_wall_groups():
    ws, _t = _site()
    bs = S.buildings(ws)
    assert len(bs) == 3
    assert sorted(round(b.area) for b in bs) == [96, 160, 520]
    hall = max(bs, key=lambda b: b.area)
    assert sorted(d.kind for d in hall.doors) == ["door", "roller"]        # both on the outside wall
    for d in hall.doors:                               # pointing away from the room: the wall AB at y = 0 -> -y
        assert d.out[1] == pytest.approx(-1.0)
        assert d.centre[1] == pytest.approx(-hall.wall_half)              # on the wall's outer face


def test_an_inside_door_gets_no_apron():
    ws = W.example()
    bs = S.buildings(ws)
    assert len(bs) == 1
    ids = {d.id for d in bs[0].doors}
    assert "o15" not in ids                            # the double door between hall and shop
    assert ids == {"o1", "o2", "o3", "o4", "o10", "o14"}
    assert {n for n in W.part_names(ws) if n.startswith("apron ")} == {f"apron {i}" for i in ids}


def test_fit_level_balances_cut_and_fill_and_the_ground_follows():
    ws, t = _site()
    t0 = time.perf_counter()
    for b in S.buildings(ws):
        if b.area < 500:                               # the hall (machine) stays at 0
            f = S.fit_level(t, b)
            assert abs(f.cut - f.fill) < 0.05 * max(f.cut + f.fill, 1.0)
            assert "dug away" in f.words and "retaining" not in f.words
            S.set_level(ws, b, f.level)
    done = S.sync(t, ws)
    took = time.perf_counter() - t0
    assert len(done["added"]) == 3 and took < 3.0
    for b in S.buildings(ws):                          # R1: under and round the walls the ground under the floor
        X, Y = S._samples(b.polys, 0.25, b.wall_half + S.MARGIN - 0.3)
        H = t.height(X, Y)
        assert float(np.max(H)) <= b.level - S.APRON_TOP - 0.01 + 1e-4   # at most an apron's top, never the floor
        assert float(np.min(H)) >= b.level - S.STEP_DOWN - 0.02


def test_aprons_on_their_slope_and_the_ground_never_above_them():
    ws, t = _site()
    S.sync(t, ws)
    hall = max(S.buildings(ws), key=lambda b: b.area)
    for a in S.aprons(hall):
        c = a.corners()
        xs = np.linspace(0.05, 0.95, 9)
        P = [(c[0][0] + (c[2][0] - c[0][0]) * u, c[0][1] + (c[2][1] - c[0][1]) * v) for u in xs for v in xs]
        X = np.array([p[0] for p in P])
        Y = np.array([p[1] for p in P])
        s, _t = a.local(X, Y)
        top = a.z0 + (a.z1 - a.z0) * s / a.depth
        assert np.all(t.height(X, Y) <= top + 1e-6)
        assert np.all(t.height(X, Y) >= top - S.APRON_THICK)          # never under the slab's bottom (the grid blends the step at the wall)
    roller = next(a for a in S.aprons(hall) if a.depth == 6.0)
    assert roller.z1 < roller.z0 and roller.far[2] == roller.z1


def test_move_a_building_moves_only_its_stamp_and_leaves_no_mark():
    ws, t = _site()
    before = t.h.copy()
    S.sync(t, ws)
    store = _named(ws, "Store")
    S.move_building(ws, store, 8.0, -4.0, turn=15.0)
    done = S.sync(t, ws)
    assert done["moved"] == [store.stamp_id] and not done["added"] and not done["removed"]
    S.sync(t, W.Workshop())                            # every building away: the user's ground back bit for bit
    assert np.array_equal(t.h, before)


def test_a_yard_follows_the_ground_within_its_grade():
    ws, t = _site()
    poly = [(-2.0, -14.0), (28.0, -14.0), (28.0, -1.0), (-2.0, -1.0)]
    plane = S.fit_yard(t, poly, at=(13.0, -1.0, -0.02 - S.STEP_DOWN + 0.13))
    yid = S.add_yard(ws, poly, "asphalt", plane)
    assert math.sqrt(plane[1] ** 2 + plane[2] ** 2) <= S.YARD_GRADE + 1e-9
    S.sync(t, ws)
    p = W.parts(ws)[f"yard {yid}"]
    assert len(p.N) >= 2 + 4 and set(p.M) == {"asphalt"}
    X = np.array([5.0, 20.0])
    Y = np.array([-8.0, -5.0])
    c, gx, gy = plane
    assert np.allclose(t.height(X, Y), c + gx * X + gy * Y - 0.01, atol=0.02)


def test_mixed_levels_are_named_in_the_check():
    ws, _t = _site()
    assert not [p for p in W.check(ws) if p.code == "levels"]
    ex = W.example()
    ex.room("shop").level = 0.5
    probs = [p for p in W.check(ex) if p.code == "levels"]
    assert len(probs) == 1 and "different levels" in probs[0].sentence() and not probs[0].stops
    assert W.room_level(ex, "shop") == 0.0             # the biggest room's level counts (the hall's)


def test_the_store_survives_with_building_and_yard_stamps():
    ws, t = _site()
    S.add_yard(ws, [(-2, -14), (28, -14), (28, -1), (-2, -1)], "gravel", S.fit_yard(t, [(-2, -14), (28, -14),
                                                                                        (28, -1), (-2, -1)]))
    S.set_level(ws, _named(ws, "Office"), 1.2)
    S.sync(t, ws)
    t2 = T.from_store(T.store_text(t))
    assert np.array_equal(t2.h, t.h) and np.array_equal(t2.paint, t.paint)
    assert sorted(s.KIND for s in t2.stamps) == ["building", "building", "building", "yard"]
    assert S.sync(t2, ws) == {"added": [], "moved": [], "removed": []}     # read back: nothing to change


def test_every_part_has_its_level():
    ws, _t = _site()
    office = _named(ws, "Office")
    S.set_level(ws, office, 2.0)
    T_ = W._Topo(ws)
    assert T_.room_level[office.rooms[0]] == 2.0 and T_.wall_level[office.walls[0]] == 2.0
    assert W.room_level(ws, office.rooms[0]) == 2.0
    hall = _named(ws, "Hall")
    assert all(T_.wall_level[w] == 0.0 for w in hall.walls)
    parts = W.parts(ws)
    lo, _hi = parts[f"floor {office.rooms[0]}"].bounds()
    assert lo[2] == pytest.approx(2.0 - W.SLAB)


def test_a_second_fit_gives_the_same_level():
    ws, t = _site()
    office = _named(ws, "Office")
    f1 = S.fit_level(t, office)
    S.set_level(ws, office, f1.level)
    S.sync(t, ws)
    office = _named(ws, "Office")
    f2 = S.fit_level(t, office, own=office.stamp_id)
    assert f2.level == pytest.approx(f1.level, abs=1e-3)
    f3 = S.fit_level(t, office)                       # without leaving its own stamp out it reads its own ground
    assert f3.cut < 0.2 * f1.cut                       # (R4: it finds almost nothing left to dig)


# ----------------------------------------------------------------------------------------------- R2: levels in the core

def _lifted_equal(ws0, ws1, dz, detail="full"):
    p0, p1 = W.parts(ws0, detail), W.parts(ws1, detail)
    assert set(p0) == set(p1)
    for name in p0:
        if name.startswith(("apron ", "yard ")):
            continue
        a, b = p0[name], p1[name]
        assert a.N == b.N and a.K == b.K and a.M == b.M and a.UV == b.UV, name
        A = np.array(a.V, float).reshape(-1, 3)
        B = np.array(b.V, float).reshape(-1, 3)
        assert np.array_equal(A[:, :2], B[:, :2]), name
        assert np.allclose(A[:, 2] + dz, B[:, 2], atol=1e-9, rtol=0), name


@pytest.mark.parametrize("case", ["example", "hall", *sorted(CASES_0624)])
@pytest.mark.parametrize("detail", ["simple", "full"])
def test_every_part_at_level_L_is_the_part_at_0_lifted_by_L(case, detail):
    make = {"example": W.example, "hall": lambda: W.rectangle(30, 20, 8, "pitched", 8)}.get(case) or CASES_0624[case]
    ws0, ws1 = make(), make()
    for r in ws1.rooms:
        r.level = 3.25
    _lifted_equal(ws0, ws1, 3.25, detail)


def test_aprons_go_up_with_their_building_and_the_points_too():
    ws0, ws1 = W.example(), W.example()
    for r in ws1.rooms:
        r.level = 1.5
    a0, a1 = W.parts(ws0)["apron o1"], W.parts(ws1)["apron o1"]
    assert np.allclose(np.array(a0.V)[:, 2] + 1.5, np.array(a1.V)[:, 2])
    assert W.opening_spec(ws1, "o1")["level"] == 1.5 and W.opening_spec(ws0, "o1")["level"] == 0.0
    l0, l1 = W.lamp_points(ws0, "hall"), W.lamp_points(ws1, "hall")
    assert [p[2] + 1.5 for p in l0] == pytest.approx([p[2] for p in l1])
    c0, c1 = W.column_points(ws0, "hall"), W.column_points(ws1, "hall")
    assert [p[2] + 1.5 for p in c0] == pytest.approx([p[2] for p in c1])
    assert W.room_frames(ws1)["hall"].level == 1.5


def test_single_columns_take_the_level_of_the_room_they_stand_in():
    ws, _t = _site()
    office = _named(ws, "Office")
    S.set_level(ws, office, 2.0)
    ws.columns.append(W.Column("c1", 50.0, 10.0))           # in the office
    ws.columns.append(W.Column("c2", 13.0, 10.0))           # in the hall
    part = W.parts(ws, only=["columns"])["columns"]
    zs = np.array(part.V)[:, 2]
    xs = np.array(part.V)[:, 0]
    assert zs[xs > 40].min() == pytest.approx(2.0) and zs[xs < 30].min() == pytest.approx(0.0)


def test_rebuild_in_place_equals_a_fresh_build_after_a_level_change():
    ws, _t = _site()
    store = _named(ws, "Store")
    before = W.parts(ws)
    S.set_level(ws, store, 0.8)
    named = W.changes(ws, level=store.rooms[0])
    fresh = W.parts(ws)
    redone = dict(before)
    redone.update(W.parts(ws, only=named))
    for n in fresh:
        assert np.array_equal(np.array(fresh[n].V), np.array(redone[n].V)), n
    assert {f"apron {d.id}" for d in store.doors} <= named
    hall = _named(ws, "Hall")
    assert not any(n == f"wall {w}" for w in hall.walls for n in named)     # the other buildings stay


def test_a_moved_corner_names_its_doors_aprons():
    ws = W.example()
    ws.move_node("A", -1.0, 0.0)
    assert {"apron o1", "apron o14"} <= W.changes(ws, node="A")
    assert W.changes(ws, opening="o1") >= {"apron o1"} and "apron o1" not in W.changes(ws, opening="o2")
    ws, _t = _site()
    hall, store = _named(ws, "Hall"), _named(ws, "Store")
    node = ws.walls[0].a                               # a corner of the hall: the store's aprons stay
    named = W.changes(ws, node=node)
    assert {f"apron {d.id}" for d in hall.doors} <= named and not {f"apron {d.id}" for d in store.doors} & named


def test_a_yard_change_names_its_part():
    ws, t = _site()
    yid = S.add_yard(ws, [(-2, -14), (28, -14), (28, -1), (-2, -1)], "concrete")
    assert W.changes(ws, yard=yid) == {f"yard {yid}"}
    S.set_yard(ws, yid, surface="gravel")
    assert f"yard {yid}" not in W.part_names(ws)     # gravel: paint only
    with pytest.raises(S.SiteError):
        S.set_yard(ws, yid, surface="sand")
    assert S.yard(ws, yid)["surface"] == "gravel"


# ------------------------------------------------------------------------------------------------- the settings dict

def test_levels_and_yards_survive_the_dict_and_json():
    ws, t = _site()
    S.set_level(ws, _named(ws, "Office"), 1.25)
    S.add_yard(ws, [(0, -10), (10, -10), (10, -2)], "asphalt", (0.1, 0.01, -0.02))
    data = json.loads(json.dumps(W.to_data(ws)))
    assert data["format"] == 1
    back = W.from_data(data)
    assert W.to_data(back) == data
    assert back.yards[0]["surface"] == "asphalt" and back.yards[0]["plane"] == [0.1, 0.01, -0.02]
    assert {r.level for r in back.rooms} == {0.0, 1.25}
    plain = W.to_data(W.rectangle(10, 8))
    assert "yards" not in plain                        # a workshop without yards writes what it always wrote


@pytest.mark.parametrize("bad, words", [
    ("nope", "yards cannot be read"),
    ([{"points": [[0, 0], [1, 0], [0, 1]]}], "without an id"),
    ([{"id": "y1", "points": [[0, 0], [1, 0]]}], "at least 3"),
    ([{"id": "y1", "points": [[0, 0], [1, 0], ["a", 1]]}], "not a number"),
    ([{"id": "y1", "points": [[0, 0], [1, 0], [0, 1]], "surface": "sand"}], "surface is one of"),
    ([{"id": "y1", "points": [[0, 0], [1, 0], [0, 1]], "plane": [1, 2]}], "three numbers"),
    ([{"id": "y1", "points": [[0, 0], [1, 0], [0, 1]], "plane": [float("nan"), 0, 0]}], "not a number"),
    ([{"id": "y1", "points": [[0, 0], [1, 0], [0, 1]]}, {"id": "y1", "points": [[0, 0], [1, 0], [0, 1]]}], "Two yards"),
])
def test_a_yard_that_cannot_be_read_is_refused_in_words(bad, words):
    data = W.to_data(W.rectangle(10, 8))
    data["yards"] = bad
    with pytest.raises(W.WorkshopError, match=words):
        W.from_data(data)


def test_a_level_that_is_not_a_number_is_refused_and_built_at_0():
    data = W.to_data(W.rectangle(10, 8))
    data["rooms"][0]["level"] = "high"
    with pytest.raises(W.WorkshopError, match="level is not a number"):
        W.from_data(data)
    ws = W.rectangle(10, 8)
    ws.rooms[0].level = float("nan")                  # only code can do this
    assert W._Topo(ws).room_level["r1"] == 0.0
    assert any(p.code == "number" and "floor level" in p.sentence() for p in W.check(ws))
    with pytest.raises(S.SiteError):
        S.set_level(ws, S.buildings(ws)[0], float("inf"))
    with pytest.raises(S.SiteError):
        S.set_level(ws, S.buildings(ws)[0], "2")


# ---------------------------------------------------------------------------------------------------------- stamps

def test_a_removed_building_leaves_the_users_ground_bit_for_bit():
    ws, t = _site()
    t.dab("raise", 50, 10, 6, 0.8)                     # the user's own work under the office
    before_h, before_p = t.h.copy(), t.paint.copy()
    S.sync(t, ws)
    office = _named(ws, "Office")
    S.remove_building(ws, office)
    assert len(S.buildings(ws)) == 2 and not any(r.id in office.rooms for r in ws.rooms)
    S.sync(t, ws)
    S.sync(t, W.Workshop())
    assert np.array_equal(t.h, before_h) and np.array_equal(t.paint, before_p)


def test_a_yard_meeting_a_building_passes_through_its_apron():
    ws, t = _site()
    S.set_level(ws, _named(ws, "Hall"), 0.4)
    hall = _named(ws, "Hall")
    roller = next(a for a in S.aprons(hall) if a.depth == 6.0)
    fx, fy, fz = roller.far
    poly = [(fx - 10, fy - 15), (fx + 10, fy - 15), (fx + 10, fy), (fx - 10, fy)]
    plane = S.fit_yard(t, poly, ws=ws)
    c, gx, gy = plane
    assert c + gx * fx + gy * fy == pytest.approx(fz, abs=1e-9)
    assert S.meets(ws, [(200, 200), (210, 200), (210, 210)]) is None


def test_a_coarse_terrain_keeps_a_flat_margin_of_two_steps():
    ws, t = _site(step=2.0)
    for b in S.buildings(ws):
        if b.area < 500:
            S.set_level(ws, b, S.fit_level(t, b).level)
    S.sync(t, ws)
    st = t.stamp(_named(ws, "Office").stamp_id)
    assert st.reach == pytest.approx(_named(ws, "Office").wall_half + 4.0)
    for b in S.buildings(ws):
        X, Y = S._samples(b.polys, 0.5, b.wall_half + 0.5)
        H = t.height(X, Y)
        assert float(np.max(H)) <= b.level - S.APRON_TOP - 0.01 + 1e-4
        assert float(np.min(H)) >= b.level - S.STEP_DOWN - 0.02


def test_no_plants_on_a_building_its_aprons_or_a_yard():
    ws, t = _site()
    yid = S.add_yard(ws, [(-2, -14), (28, -14), (28, -8), (-2, -8)], "concrete")
    S.sync(t, ws)
    office = _named(ws, "Office")
    x, y = office.middle
    assert float(t.keep(np.array([x]), np.array([y]))[0]) == 0.0
    a = S.aprons(_named(ws, "Hall"))[0]
    fx, fy, _z = a.far
    assert float(t.keep(np.array([fx]), np.array([fy]))[0]) == 0.0
    assert float(t.keep(np.array([10.0]), np.array([-11.0]))[0]) == 0.0
    assert float(t.keep(np.array([-60.0]), np.array([60.0]))[0]) == 1.0
    assert yid == "y1"


def test_stamps_refuse_impossible_settings_in_words():
    with pytest.raises(T.TerrainError):
        S.BuildingStamp(polys=(((0, 0), (1, 0)),), id="bld x").check()
    with pytest.raises(T.TerrainError):
        T._checked(S.BuildingStamp(polys=(((0, 0), (1, 0), (0, 1)),), z=float("nan"), id="bld x"))
    with pytest.raises(T.TerrainError):
        T._checked(S.YardStamp(poly=((0, 0), (1, 0), (0, 1)), plane=("a", 0, 0), id="yard x"))
    with pytest.raises(T.TerrainError):
        T._checked(S.YardStamp(poly=((0, 0), (1, 0), (0, 1)), plane=(0, 0), id="yard x"))


def test_a_deep_cut_is_said_never_refused():
    ws = W.Workshop()
    S.add_building(ws, "office", at=(0.0, 0.0))
    t = T.Terrain.new(80, 80, 0.5)
    t.dab("raise", 8, 0, 14, 16.0, hardness=0.6)       # a steep hill half under it
    f = S.fit_level(t, S.buildings(ws)[0])
    assert f.deepest > S.DEEP and "retaining wall" in f.words


def test_recipes_make_a_building_each_with_no_lamps():
    ws = W.Workshop()
    for i, kind in enumerate(S.RECIPES):
        ids = S.add_building(ws, kind, at=(i * 50.0, 0.0), turn=20.0 * i, level=0.5 * i)
        assert ids and all(ws.room(r).lamps == "none" for r in ids)
    bs = S.buildings(ws)
    assert sorted(b.name for b in bs) == ["Hall", "Office", "Shed", "Store"]
    assert sorted(b.level for b in bs) == [0.0, 0.5, 1.0, 1.5]
    assert not [p for p in W.check(ws) if p.stops]
    with pytest.raises(S.SiteError):
        S.add_building(ws, "castle")
    with pytest.raises(S.SiteError):
        S.add_building(ws, "shed", at=(float("nan"), 0))


def test_stamp_shapes_are_deterministic():
    ws, t = _site()
    S.sync(t, ws)
    a = t.h.copy()
    t2 = T.Terrain.new(140, 140, 0.5, centre=(25, 20))
    t2.hills(amp=4.0, scale=45.0, seed=4, keep_flat=0.0, centre=(25, 20))
    S.sync(t2, ws)
    assert np.array_equal(a, t2.h)
