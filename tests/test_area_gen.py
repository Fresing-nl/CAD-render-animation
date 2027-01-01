"""Task 0860h: yards, quays and fields worked out from a number (core/area_gen.py, no Blender) – the same number gives the same
area for ever, a thousand numbers a kind are never wrong, the machine's place stays free and level, a road to a workshop
that is there.

    ~/venv/bin/python -m pytest -q tests/test_area_gen.py
"""

SECS = 171      # until a run has recorded it (task 1022)

import hashlib
import json
import math

import numpy as np
import pytest

pytest.importorskip("bpy")                                 # (the things' shapes and the vehicles' use its vectors)

from fresing_render.core import area_gen as G
from fresing_render.core import area_pieces as A
from fresing_render.core import roads as R
from fresing_render.core import terrain as T
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S
from fresing_render.core import yard_goods as Y

SIZES = ("S", "M", "L")


def plan(kind, size, n, **fixed):
    return G.make(kind, size, n, fixed=fixed)


def crc(p) -> str:
    return hashlib.sha256(json.dumps(p.data, sort_keys=True).encode()).hexdigest()[:12]


GOLDEN = {
    "yard": {"S 1": "a38ac096deae", "S 2": "82383c7e7cb0", "S 77": "737942a05385", "S 4711": "8140a75b7fe9",
              "M 1": "b2432e207e6d", "M 2": "fa1b78d53d49", "M 77": "44558f58c578", "M 4711": "d9ebbd2d71bd",
              "L 1": "a2cfb964bb59", "L 2": "c72477d6804b", "L 77": "bb413ff0f5c9", "L 4711": "2139cf57f58a"},
    "quay": {"S 1": "15d2f2666f51", "S 2": "08aa534c765c", "S 77": "80c306aac06b", "S 4711": "a873e3d4215e",
              "M 1": "0c43d4669070", "M 2": "eaf70c414cc3", "M 77": "6775362b8db6", "M 4711": "7429eff08940",
              "L 1": "9435932c769f", "L 2": "52139230c601", "L 77": "cc8b00e2aad2", "L 4711": "61fd2b4900d7"},
    "field": {"S 1": "4aeab5ee38ea", "S 2": "40efff97c3be", "S 77": "e3a83cce20b8", "S 4711": "a42a37e3ce82",
              "M 1": "a584a74fafbf", "M 2": "16899131a25b", "M 77": "bd87cc7a31ef", "M 4711": "5df97a2ab7b2",
              "L 1": "ac8fbed4f69c", "L 2": "d989d55ee5a0", "L 77": "c1d1107e5b1b", "L 4711": "faf06208780a"},
}


@pytest.mark.parametrize("kind", G.KINDS)
def test_golden_the_same_number_is_the_same_area_for_ever(kind):
    """A changed hash = every project's number gives another area: a new ``RULES`` number, never a new hash."""
    assert {f"{s} {n}": crc(G.make(kind, s, n, rules=1)) for s in SIZES for n in (1, 2, 77, 4711)} == GOLDEN[kind]


def a_thousand(kind, part):
    """tests/test_area_many_<kind>.py: a file a kind, so that none takes long."""
    lost = 0
    for n in range(1 + part, 1001, 4):
        size = SIZES[(n // 4) % 3]
        p = plan(kind, size, n)
        assert G.faults(p.data) == [], (kind, size, n)
        lost += bool(p.left_out)
        assert all(q.sentence() for q in p.left_out)
    assert lost < 45, f"{lost} of 250 areas lack something"


def _sq(t):
    L, B = Y.GOODS[t["good"]].size[:2] if "good" in t else (0.62, 0.62)
    a = math.radians(t["turn"])
    c, s = math.cos(a), math.sin(a)
    return [(t["x"] + c * u * L / 2 - s * v * B / 2, t["y"] + s * u * L / 2 + c * v * B / 2) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def _inside(poly, x, y):
    hit = False
    for (ax, ay), (bx, by) in zip(poly, poly[1:] + poly[:1]):
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            hit = not hit
    return hit


@pytest.mark.parametrize("kind", G.KINDS)
def test_looked_at_another_way_nothing_stands_where_it_must_not(kind):
    """Independent of ``faults``: points of every thing against the machine's place, the doors' ways, the halls, the water."""
    for n in range(2001, 2121):
        d = plan(kind, SIZES[n % 3], n).data
        lx, ly = d["spot"]
        for t in d["things"] + [g for g in d["goods"] if g["good"] not in Y.FEET and Y.GOODS[g["good"]].family != "ground"]:
            for x, y in _sq(t):
                assert not (abs(x) < lx / 2 and abs(y) < ly / 2), (n, t)
                assert not any(_inside([tuple(q) for q in w], x, y) for h in d["halls"] for w in h["ways"]), (n, t)
                assert not any(_inside([tuple(q) for q in h["box"]], x, y) for h in d["halls"]), (n, t)
                if d["shore"]:
                    assert (y - d["shore"]["y"]) * (1 if d["shore"]["y"] < 0 else -1) > 0, (n, t)


BOXES = ("c20", "c40", "reefer", "tank20")


def test_what_is_held_comes_whatever_the_number():
    for n in range(1, 40):
        d = plan("yard", "M", n, hall="warehouse", store=False, fence=False, parking=False, containers=0, trees="none").data
        assert d["halls"][0]["kind"] == "warehouse" and len(d["halls"]) == 1 and d["parking"] is None
        assert not any(s["kind"] == "fence" for s in d["pieces"]) and not any(t["good"] in BOXES for t in d["goods"])
        assert not d["plants"].get("trees")
        assert plan("field", "S", n, pond=False).data["pond"] is None
    for kind in G.KINDS:
        for use in G.uses_for(kind):
            assert plan(kind, "M", 5, **{"use_" + kind: use}).data["use"] == use
    assert plan("quay", "M", 5, ship=False).data["ship"] is None and plan("quay", "M", 5, ship=True).data["ship"]
    for bad in ({"containers": 99}, {"busy": 101}, {"busy": True}, {"use_yard": "farm"}):
        with pytest.raises(G.AreaGenError):
            plan("yard", "M", 1, **bad)
    with pytest.raises(G.AreaGenError):
        G.make("yard", "M", 1, rules=G.RULES + 1)
    with pytest.raises(G.AreaGenError):
        G.spot_for("M", (500.0, 10.0))


def test_a_big_machine_gets_a_big_place():
    assert G.spot_for("S", (40.0, 25.0)) == (46.0, 31.0)
    for kind in G.KINDS:
        for n in range(1, 25):
            p = G.make(kind, "M", n, G.spot_for("M", (60.0, 30.0)))
            assert G.faults(p.data) == []


@pytest.mark.parametrize("kind", G.KINDS)
@pytest.mark.parametrize("size,n", (("S", 3), ("M", 8)))
def test_built_on_its_ground(kind, size, n):
    p = plan(kind, size, n).data
    at = (12.5, -7.25, 3.4)
    b = G.build(p, at)
    t = b.t
    lx, ly = p["spot"]
    X, Y = np.meshgrid(at[0] + np.linspace(-lx / 2, lx / 2, 21), at[1] + np.linspace(-ly / 2, ly / 2, 21))
    z = t.height(X, Y) - at[2]
    assert z.max() <= 1e-4 and z.min() > -0.03, "the machine's place is level, at its feet"
    assert not b.said, b.said
    trees = sum(b.plants.get(k, 0) for k in ("trees", "conifers", "bushes", "rocks"))
    keep = t.keep(*t.grid(t.whole()))
    assert np.asarray(trees)[keep < 0.05].max(initial=0.0) < 0.25, "nothing grows on a slab or a road"
    for rd in R.roads(t):
        assert not R.problems(t, rd), rd.id
    for s in A.pieces(t):
        assert not [q for q in A.problems(t, s.id) if "outside" in str(q)], s.id
    assert len(S.buildings(b.ws)) == len(p["halls"]) and not [q for q in W.check(b.ws) if q.stops]
    for q in b.things:
        if q["kind"] == "LAMP_MAST":
            assert abs(q["z"] - float(t.height(q["x"], q["y"]))) < 0.05


def test_the_quay_stands_in_the_water_and_the_coast_goes_on():
    p = plan("quay", "M", 5).data
    b = G.build(p, (0.0, 0.0, 0.0))
    t, y = b.t, p["shore"]["y"]
    x = np.linspace(-20, 20, 9)
    assert (t.height(x, np.full(9, y + 5.0)) < b.shore.world() - 2.0).all(), "deep in front of the wall"
    assert (t.height(x, np.full(9, y - 5.0)) > b.shore.world() + 1.0).all(), "dry behind it"
    far = np.array([t.rect[0] + 0.5, t.rect[2] - 0.5])
    assert np.allclose(t.height(far, np.full(2, y + 40.0)), b.shore.height(far, np.full(2, y + 40.0)), atol=0.3)


# ---- "Put this workshop on my terrain"

def _hall_on(t, turn=0.0, at=(0.0, 0.0)):
    ws = G.G.make("machine", "S", 3).ws
    ws = G.G._moved(ws, G.G.P.main_room_middle(ws) if hasattr(G.G, "P") else (0.0, 0.0), turn, at)
    b = S.buildings(ws)[0]
    S.set_level(ws, b, S.fit_level(t, b).level)
    return ws, S.buildings(ws)[0]


@pytest.mark.parametrize("turn", (0.0, 90.0, 180.0, 230.0))
@pytest.mark.parametrize("road", (True, False))
def test_a_road_to_the_door_of_a_workshop_that_is_there(turn, road):
    t = T.Terrain.new(260.0, 260.0, 1.0)
    X, Y = t.grid(t.whole())
    t.base[...] = 4.0 * T.fbm(X, Y, 80.0, 3, 5)
    t.refresh_all()
    if road:
        R.add(t, R.new("road", [(-125, -95), (0, -90), (125, -95)], id="main"))
    _ws, b = _hall_on(t, turn)
    way = G.way_to_door(t, b)
    A.add(t, A.pad_under(t, b, pid="pad"))
    got = R.add(t, R.new(way["kind"], way["points"], id="way", joins=way["joins"], pins=way["pins"], follow=False))
    a = G.main_door(b)
    end = way["points"][-1]
    assert way["joins"][0] == ("main" if road else "")
    assert abs(float(t.height(*end)) - a.z1) < 0.06, "it meets the apron at its height"
    P = np.array([q[:2] for q in G._curve([q[:2] for q in got.points], 1.0)])
    inside = [any(_inside([tuple(q) for q in poly], x, y) for poly in b.polys) for x, y in P]
    assert not any(inside), "the road goes round the building"


def test_the_road_to_the_door_goes_round_a_car_park():
    """Task 0860h, seen in the real app: the road ran straight across the user's car park."""
    t = T.Terrain.new(260.0, 260.0, 1.0)
    R.add(t, R.new("road", [(-125, -95), (0, -90), (125, -95)], id="main"))
    _ws, b = _hall_on(t, 0.0)
    a = G.main_door(b)
    x, y = a.origin[0] + a.out[0] * (a.depth + 32.0), a.origin[1] + a.out[1] * (a.depth + 32.0)
    park = [(x - 12, y - 9), (x + 12, y - 9), (x + 12, y + 9), (x - 12, y + 9)]

    def across(way):
        P = G._curve([q[:2] for q in way["points"]], 1.0)
        return any(_inside(park, q[0], q[1]) for q in P)
    assert across(G.way_to_door(t, b)), "it stands in the way"
    assert not across(G.way_to_door(t, b, keep_off=[park]))
    x, y = a.origin[0] + a.out[0] * (a.depth + 8.0), a.origin[1] + a.out[1] * (a.depth + 8.0)
    with pytest.raises(G.AreaGenError, match="no room for a road before the door"):
        G.way_to_door(t, b, keep_off=[[(x - 5, y - 5), (x + 5, y - 5), (x + 5, y + 5), (x - 5, y + 5)]])


def test_no_door_is_said_in_words():
    t = T.Terrain.new(120.0, 120.0, 1.0)
    _ws, b = _hall_on(t)
    b.doors = []
    b.docks = []
    with pytest.raises(G.AreaGenError, match="door"):
        G.way_to_door(t, b)


@pytest.mark.parametrize("kind", ("yard", "quay"))
def test_the_slab_covers_its_outline_and_nothing_else(kind):
    """The owner's pictures: a slab ran over the ground beside the gate's mouth (corners on one line)."""
    from fresing_render.core import area_shapes as AS
    for n in range(1, 41):
        d = plan(kind, SIZES[n % 3], n).data
        ol = [tuple(q) for q in next(s for s in d["pieces"] if s["id"] == G.SLAB)["outline"]]

        def area(P):
            return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2
        tris = [list(q) for q in AS._ears(ol)]
        assert abs(sum(area(q) for q in tris) - abs(area(ol))) < 0.01, n
        assert all(area(q) > 0 and _inside(ol, sum(p[0] for p in q) / 3, sum(p[1] for p in q) / 3) for q in tris), n


def test_work_choices_and_their_goods():
    assert [len(G.uses_for(kind)) for kind in G.KINDS] == [40, 25, 30]
    from fresing_render.core import area_gen_uses as U
    assert set(U.BELONGS) == set(Y.GOODS)
    for (kind, use), rule in U.RULES.items():
        assert U.from_map({"name": rule.label}, kind) == (kind, use)
        assert all((kind, use) in U.BELONGS[g] for g in rule.stock)


def work_numbers(kind, use):
    """1037f. Exercise the final plan, including direct placements outside the stock pools."""
    from fresing_render.core import area_gen_uses as U
    rule = U.RULES[kind, use]
    seen = set()
    for n in range(1, 201):
        p = plan(kind, SIZES[n % 3], n, **{"use_" + kind: use, "busy": (0, 50, 100)[(n // 3) % 3]}).data
        assert p["use"] == use
        goods = {t["good"] for t in p["goods"]}
        seen.update(goods)
        for g in goods:
            assert (kind, use) in U.BELONGS[g], (kind, use, n, g)
        vehicles = {v["what"] for v in p["vehicles"]}
        allowed = set(rule.traffic)
        if "machines" in rule.zones:
            allowed.update(("loader", "telehandler", "digger"))
        assert vehicles <= allowed, (kind, use, n, vehicles - allowed)
        if use != "farm":
            assert not goods.intersection(("harrow", "bale_round", "bales_stack"))
        if use != "containers":
            assert not goods.intersection(BOXES)
        if kind != "quay":
            assert not goods.intersection(("portal_crane", "lifebuoy", "arm", "fish_boxes"))
        if use in ("sports", "passenger", "festival", "ferry", "dealer", "garden"):
            assert not goods.intersection(("scrap", "offcuts", "tank_diesel", "heap_rubble", "gas_cage", "pipes_big"))
        if use in ("tanker", "tanks"):
            assert not goods.intersection(("welder", "gas_cage", "wood_scrap"))
    assert seen.intersection(rule.stock), (kind, use, seen)
    for zone in rule.zones:
        if zone in Y.GOODS:
            assert zone in seen


def test_real_place_handoff():
    from fresing_render.core import area_gen_uses as U
    assert json.loads(json.dumps(U.MAP_RULES))[0]["terms"]
    assert U.from_map({"industrial": "scrap", "name": "Steel Works"}) == ("yard", "scrap")
    assert U.from_map({"harbour": "yes", "industrial": "container"}) == ("quay", "containers")
    assert U.from_map({"industrial": "shipyard"}) == ("quay", "shipyard")
    assert U.from_map({"industrial": "port", "name": "North Container Terminal"}) == ("quay", "containers")
    assert U.from_map({"harbour": "no", "name": "Container"}) is None
    assert U.from_map({"landuse": "farmyard"}) == ("field", "farm")
    assert U.from_map({"harbour": "fishing"}) == ("quay", "fishing")
    assert U.from_map({"landuse": "industrial", "name": "West Machine Hire"}) == ("yard", "hire")
    assert U.from_map({"name": "Park RO-RO", "harbour": "yes"}) == ("quay", "ferry")
    assert U.from_map({"use": "solar_park"}) == ("field", "solar")
    assert U.from_map({"name": "Steelton"}) is None
    assert U.from_map({"landuse": "industrial"}) is None
    assert U.from_map({}) is None


def test_spacing_after_picture_checks():
    solar = plan("field", "M", 5, use_field="solar").data
    assert len(solar["ways"]) == 1
    assert len({x for x, y in solar["ways"][0]}) == 1
    tables = [t for t in solar["goods"] if t["good"] == "panels"]
    assert len(tables) >= 35 and all(t["turn"] == 0 for t in tables)
    tanks = plan("yard", "M", 5, use_yard="tanks").data
    assert len({t["seed"] for t in tanks["goods"] if t["good"] == "bank"}) >= 2
    quay = plan("quay", "M", 5, use_quay="ferry").data
    edge = next(p["points"] for p in quay["pieces"] if p["kind"] == "quay")
    stops = [m[2] for m in quay["marks"] if m[:2] == ["strip", "white"] and m[3] == .35]
    assert len(stops) >= 2
    a, b = np.array(edge)
    normal = np.array([a[1] - b[1], b[0] - a[0]]) / math.dist(a, b)
    assert all(abs((p - a) @ normal) >= 9 for line in stops for p in line)


@pytest.mark.parametrize("kind", G.KINDS)
def test_six_approaches_and_replay(kind):
    from fresing_render.core import area_gen_uses as U
    use = {"yard": "precast", "quay": "grain", "field": "hay"}[kind]
    fixed = {"use_" + kind: use}
    forms = set()
    for n in range(5, 11):
        data = G.make(kind, "L", n, fixed=fixed).data
        assert data["rules"] == 3 and not G.faults(data)
        assert data == G.make(kind, "L", n, fixed=fixed).data
        forms.add(data["access"])
        for x, y, angle in data["stands"]:
            assert min(math.dist((x, y), point) for lane in data["ways"] for point in lane) < .26
        assert all((kind, use) in U.BELONGS[g["good"]] for g in data["goods"])
    assert forms == set(U.ROUTES)
    with pytest.raises(G.AreaGenError):
        G.make(kind, "M", 5, fixed=fixed, rules=2)
    old = G.make(kind, "M", 5, rules=2).data
    assert old["use"] in dict(U.choices(kind, 2)) and "access" not in old


def test_return_lane_and_patch_edges():
    from fresing_render.blender.maker_area_use import _strip
    p = plan("yard", "L", 5, use_yard="lumber").data
    assert p["access"] == "ring"
    left, right, _ = _strip(p["ways"][0], 7.4)
    for i in (0, -1):
        assert math.dist(left[i], right[i]) == pytest.approx(7.4)
    assert any(m[1].startswith("mend_") for m in p["marks"])
    assert all(m[0] == "strip" for m in p["marks"] if m[1] == "bitumen")


def test_track_softens_at_the_ends_and_sides():
    from fresing_render.blender.maker_area_use import _faces
    line = [(0, 0), (1, 0), (3, 0), (4, 0)]
    faces = _faces([["strip", "gravel", line, 3.2], ["strip", "white", line, .12]])
    assert faces[0][2] == [(0, 0), (.5, 0), (.5, 1), (0, 1)]
    assert faces[2][2] == [(.5, 0), (1, 0), (1, 1), (.5, 1)]
    assert all(u == .5 for _, _, uv in faces[3:] for u, v in uv)


@pytest.mark.parametrize("kind,use,good", [("field", "camp", "camp_tent"), ("field", "hay", "bale_round"),
                                           ("quay", "grain", "grain_bin")])
def test_unlabelled_examples_have_their_stock(kind, use, good):
    p = plan(kind, "M", 5, **{"use_"+kind: use, "busy": 0}).data
    assert sum(t["good"] == good for t in p["goods"]) >= 4
