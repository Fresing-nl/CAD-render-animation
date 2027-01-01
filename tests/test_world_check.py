"""1020a – pairs of small invented places, one change between good and bad."""

import math
from dataclasses import replace

import pytest

from fresing_render.core import world_check as C

P = C.Piece
box = ((-3, -3), (3, -3), (3, 3), (-3, 3))
house = P("home", "building", (0, 0, 0), height=6, outline=box)
road = P("lane", "road", line=((-30, 0, 0), (30, 0, 0)), width=6)
tree = P("oak", "tree", (0, 0, 0), height=10)
wall = P("wall", "wall", (0, 0, 0), outline=((-1, -3), (1, -3), (1, 3), (-1, 3)), height=3)
door = P("door", "door", (-1.6, 0, 0))
gate = P("gate", "gate", (-2, 0, 0))
sheet = P("slab", "surface", outline=box)
pole = P("pole", "pole", (0, 0, 0), radius=0.15)
wire = P("line", "wire", line=((-100, 0, 4), (100, 0, 4)))


def pair(code, fixed, bad, good, relaxed):
    found = C.check(pieces=[*fixed, bad])
    hit = next(f for f in found if f.code == code)
    assert hit.piece and hit.mend and hit.what and hit.severity
    assert math.dist(hit.eye, hit.point) > 0
    assert math.isclose(math.hypot(*hit.direction), 1)
    assert not any(f.code == code for f in C.check(pieces=[*fixed, good]))
    assert not any(f.code == code for f in C.check(pieces=[*fixed, bad], limits={code: relaxed}))


@pytest.mark.parametrize("code,fixed,bad,good,relaxed", [
    ("street", [road], pole, replace(pole, at=(0, 3.5, 0)), 4),
    ("water", [replace(sheet, kind="water")], replace(pole, at=(0, 0, -1)), pole, 1.1),
    ("overlap", [house], pole, replace(pole, at=(4, 0, 0)), 5),
    ("floating", [], replace(pole, at=(0, 0, 1)), pole, 1.1),
    ("buried", [], replace(pole, at=(0, 0, -1)), pole, 1.1),
    ("door", [wall], door, replace(door, turn=math.pi), 0.4),
    ("gate", [wall], gate, replace(gate, turn=math.pi), 0.5),
    ("dead_end", [wall], replace(road, line=((-9, 0, 0), (-1, 0, 0))), road, 0),
    ("step", [], replace(road, line=((-1, 0, 0), (0, 0, 1))), road, 1.1),
    ("roof", [house], tree, replace(tree, at=(4, 0, 0)), 5),
    ("wire", [house], wire, replace(wire, line=((-100, 0, 7), (100, 0, 7))), 4),
    ("coplanar", [sheet], replace(sheet, name="overlay", at=(0, 0, .0002)),
     replace(sheet, name="overlay", at=(0, 0, .01)), .0001),
])
def test_wrong(code, fixed, bad, good, relaxed):
    pair(code, fixed, bad, good, relaxed)


def test_maker_data_and_names_survive_reload():
    from fresing_render.core import real_place, roads, scatter, terrain, water, workshop

    t = terrain.Terrain.new(100, 100)
    t.add_stamp(roads.Road(points=((-30., -10.), (30., -10.))))
    t.add_stamp(water.Pond(outline=((-20, 10), (-5, 10), (-5, 20), (-20, 20))))
    ws = workshop.rectangle(10, 10, eaves=3)
    pl = real_place.Place(0, 0, t, scatter.Scatter(), ws)
    before = pl.to_data()
    keep = getattr(t.stamps[-1], "_keep", None)
    extras = [replace(tree, at=(5, 5, 0)), replace(pole, at=(5, -1, 0)),
              P("bin", "bin", (2, -10, 0)), P("box", "box", (-12, 15, -1))]
    a = C.check(pl, pieces=extras)
    assert {"roof", "door", "street", "water"} <= {f.code for f in a}
    assert getattr(t.stamps[-1], "_keep", None) is keep
    assert pl.to_data() == before
    pl.terrain = terrain.from_store(before["terrain"])
    pl.workshop = workshop.from_data(before["workshop"])
    pl.workshop.rooms[0].id = "r427"
    assert C.check(pl, pieces=extras[::-1]) == a


def test_touching_edges_courtyard_and_join():
    other = replace(sheet, name="next", at=(6, 0, 0), outline=tuple((x+6, y) for x, y in box))
    court = replace(house, holes=(((-1, -1), (1, -1), (1, 1), (-1, 1)),))
    assert not C.check(pieces=[sheet, other, court, tree])
    second = replace(road, name="other", line=((30, 0, .3), (40, 0, .3)))
    assert any(f.code == "step" for f in C.check(pieces=[road, second]))


def row(n=6):
    return [P(str(i), "building", at=(i*12, 0, 0), colour="red", roof="tile") for i in range(n)]


def test_repetition_needs_line_of_sight_same_pose_and_no_exemption():
    a = P("a", "car", (-8, 0, 0), model="estate")
    b = replace(a, name="b", at=(8, 0, 0))
    pair("pose", [a], b, replace(b, turn=.2), 15)
    assert not C.check(pieces=[a, wall, b])
    assert not C.check(pieces=[a, replace(b, allow=("pose",))])


def test_style_and_spacing():
    *first, last = row()
    pair("colour", first, last, replace(last, colour="blue"), 7)
    pair("roof_row", first, last, replace(last, roof="slate"), 7)
    pair("spacing", first, last, replace(last, at=(62, 0, 0)), 7)
    assert not C.check(pieces=[replace(p, allow=("colour", "roof_row", "spacing")) for p in row()])
    *first, last = row(10)
    pair("square", first, last, replace(last, turn=.15), 11)


def test_empty_edges_paving_and_woods():
    pair("edge", [], road, replace(road, line=((0, 0, 0), (40, 0, 0))), 60)
    surface = replace(sheet, outline=((-15, -11), (15, -11), (15, 11), (-15, 11)))
    pair("bare", [], surface, sheet, 660)
    assert not C.check(pieces=[surface, pole])
    wood = P("grove", "wood", outline=((-22, -22), (22, -22), (22, 22), (-22, 22)))
    trees = [replace(tree, name=str(i), at=(i % 5 * 9 - 18, i // 5 * 9 - 18, 0)) for i in range(25)]
    pair("wood", trees, wood, replace(wood, outline=box), 26)
    fringe = [P(str(i)+"b", "bush", (i*9, 21, 0)) for i in range(-2, 3)]
    assert not C.check(pieces=[wood, *trees, *fringe])


def test_street_sample_guess_counts_and_occlusion():
    short = replace(road, line=((-1, 0, 0), (1, 0, 0)))
    left = P("a", "bin", (-5, 0, 0))
    right = P("b", "lamp", (15, 0, 0))
    far = P("c", "sign", (170, 0, 0))
    scene = [short, left, right, far, P("gone", "tree", (210, 0, 0))]
    report = C.inspect(pieces=scene, seed=16)
    assert len(report.samples) == 100
    assert report == C.inspect(pieces=scene[::-1], seed=16)
    assert report.samples != C.inspect(pieces=scene, seed=17).samples
    view = report.samples[0]
    assert view.source.endswith("guess")
    assert view.seen == ({"bin": 1}, {"bin": 1, "lamp": 1}, {"bin": 1, "lamp": 1, "sign": 1})
    hide = replace(wall, at=(8, 0, 0), outline=tuple((x+8, y) for x, y in wall.outline))
    sight = C.inspect(pieces=[*scene, hide]).samples[0]
    assert sight.seen[-1] == {"bin": 1, "wall": 1}
    assert not C.inspect().samples
    assert not any(f.code == "empty" for f in C.check(pieces=[replace(road, model="farm")]))
    pair("empty", [short], P("shed", "building", (0, 7, 0)), left, 0)


def test_empty_guess_can_be_replaced():
    report = C.inspect(pieces=[road], rates={"street": 4})
    assert all(v.source == "supplied" and v.expected == (.8, 4., 16.) for v in report.samples)
    assert [f.code for f in report.findings].count("empty") == 1


def test_free_wall_gate_opens_the_road_and_needs_space_beyond():
    from fresing_render.core import real_place, scatter, terrain, workshop

    ws = workshop.Workshop(nodes={"a": (-5, 0), "b": (5, 0)}, walls=[workshop.Wall("w", "a", "b")])
    pl = real_place.Place(0, 0, terrain.Terrain.new(100, 100), scatter.Scatter(), ws)
    lane = replace(road, line=((0, -20, 0), (0, -.5, 0)), width=3)
    assert "dead_end" in {f.code for f in C.check(pl, pieces=[lane])}
    ws.add_opening("w", 5, "gate", width=4)
    assert not {f.code for f in C.check(pl, pieces=[lane])} & {"gate", "dead_end"}
    assert "gate" in {f.code for f in C.check(pl, pieces=[lane, replace(pole, at=(0, 1, 0))])}


def test_plans_keep_ids_and_cut_out_gate():
    rows = [dict(id="lamp/4", kind="lamp", size=[.2, .2, 6], place=[0, 0, 0], turn=.1),
            dict(id="paint/5", kind="paint"),
            dict(id="a", kind="fence", size=[10, .1, 1], place=[0, -1], turn=0, gates=[[.5, 3.6, "swing", 0]])]
    items = C.planned(rows)
    hits = C.check(pieces=[road, *items])
    assert any(f.code == "street" and f.piece == "lamp/4" for f in hits)
    assert any(f.code == "gate" and f.other == "lamp/4" for f in hits)
    assert not C.check(pieces=C.planned(rows[1:]))


def test_bad_limit_and_empty_place():
    with pytest.raises(ValueError):
        C.check(limits={"typo": 12})
    with pytest.raises(ValueError):
        C.check(limits={"street": float("nan")})
    assert not C.check()


def test_slope_and_vertical_faces_need_shared_area_and_plane():
    def surface(name, outline):
        return P(name, "surface", outline=outline)

    slope = surface("ramp", ((0, 0, 0), (6, 0, 3), (6, 6, 3), (0, 6, 0)))
    cover = surface("ramp top", ((1, 0, .5), (7, 0, 3.5), (7, 3, 3.5), (1, 3, .5)))
    panel = surface("panel", ((1, 1, 1), (1, 8, 1), (1, 8, 9), (1, 1, 9)))
    other = surface("other", ((1, 2, 2), (1, 4, 2), (1, 4, 4), (1, 2, 4)))
    hits = C.check(pieces=[slope, cover, panel, other])
    assert len(hits) == 2 and all(f.code == "coplanar" for f in hits)
    for f in hits:
        x, y, z = f.point
        assert (z == .5*x if f.piece == "ramp" else x == 1 and 2 <= z <= 4)


def test_step_at_side_road_uses_actual_carriageway_not_pavement():
    from fresing_render.core import real_place, roads, scatter, terrain, workshop

    t = terrain.Terrain.new(100, 100)
    main = roads.add(t, roads.new("street", [(-50, 0), (50, 0)], id="main"))
    roads.add(t, roads.new("street", [(0, 4), (0, 50)], id="side"))
    roads.join(t, "side", 0, "main")
    pl = real_place.Place(0, 0, t, scatter.Scatter(), workshop.Workshop())
    assert "step" not in {f.code for f in C.check(pl)}
    main.levels = tuple(z + .4 for z in main.levels)
    assert "step" in {f.code for f in C.check(pl)}


def test_crossing_sign_plates_and_lamp_arms_count_only_once_per_post():
    from fresing_render.core import real_place, road_junctions, roads, scatter, terrain, workshop

    t = terrain.Terrain.new(192, 192)
    roads.add(t, roads.new("street", [(-75, 0), (0, 0), (75, 0)], id="a"), cross=True)
    roads.add(t, roads.new("street", [(0, -75), (0, 0), (0, 75)], id="b"), cross=True)
    road_junctions.dress(t, "NL")
    pl = real_place.Place(0, 0, t, scatter.Scatter(), workshop.Workshop())
    items = [p for p in C.pieces_of(pl) if p.kind in ("post", "lamp", "sign")]
    assert len(items) >= 4
    assert min(math.dist(a.at, b.at) for a in items for b in items if a is not b) > .1
    assert any(v.street[1] >= 4 for v in C.inspect(pl).samples)
