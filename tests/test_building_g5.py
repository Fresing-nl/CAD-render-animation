"""The port styles must survive the generator's kind defaults, trimming and entrance rules."""

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_gen as G
from fresing_render.core import building_shape as S
from fresing_render.core import building_styles as ST


def test_bank_and_staff_doors():
    b = G.make("industry", 17, "sheet_depot")
    hall, office = b.parts
    assert hall.walls[0].rows == ["D-GGGGgX"]
    assert not hall.walls[1].rows and not hall.walls[3].rows
    assert office.walls[0].rows == ["WWD", "WWW"]
    gates = [g for g in B.openings(b, hall, 0) if g.kind == "gate"]
    road = gates.pop()
    assert (road.u1-road.u0, road.z0, road.z1) == pytest.approx((3.8, 0, 4.2))
    assert office.base == 0
    assert len(gates) == 4
    for g in gates:
        assert (g.u1-g.u0, g.z0, g.z1) == pytest.approx((2.7, 1.25, 4.25))


def test_road_and_water():
    b = G.make("office", 17, "quay_office")
    p, = b.parts
    assert p.heights == [3.6, 3.3]
    assert p.walls[0].rows == ["W-DWC-", "WWWWCW"]
    assert p.walls[2].rows == ["W-X-W-", "WWWBWW"]
    assert not ST.stand_together("liquid_store", b.style)


def test_tank_not_grain_bin():
    b = G.make("silo", 17, "liquid_store")
    p, = b.parts
    assert p.body == "round" and p.heights == [13]
    assert S.bbox(p.outline) == pytest.approx((0, 0, 36, 36), abs=.001)
    assert p.roof.pitch == 8
    assert len(p.outline) >= 48 and not any(B.openings(b, p, i) for i in range(len(p.walls)))


@pytest.mark.parametrize("kind,style,number,expected", [
    ("industry", "sheet_depot", 0, {"g5/dock": 4, "g5/skylights": 2}),
    ("office", "quay_office", 11, {"g5/visor": 4, "g5/watch": 1}),
    ("silo", "liquid_store", 1, {"g5/rim": 1, "g5/stair": 1, "g5/cover": 1}),
])
def test_shared_pieces_and_limits(kind, style, number, expected):
    from fresing_render.core import building_draw as D
    from fresing_render.core.building_pieces import g5_port as port, pieces

    b = G.make(kind, number, style)
    saved = B.to_data(b)
    assert pieces()["building/" + style] is port.dress
    for level in ("block", "light", "full"):
        d = port.draw(b, level)
        assert not d.said and d.triangles() <= D.MOST[D.LEVELS[level]]
        names = [put.key[0] for put in d.puts]
        for name, count in expected.items():
            if level != "block":
                assert names.count(name) == count
        if level == "block":
            assert next(iter(expected)) in names
        assert B.to_data(b) == saved


def test_gate_on_grade_and_a_hand_edited_access():
    from fresing_render.core.building_pieces import g5_port as port

    b = G.make("industry", 0, "sheet_depot", fixed={"plinth": 0})
    assert not any(x.key[0] == "g5/dock" for x in port.draw(b).puts)
    tank = G.make("silo", 5, "liquid_store", fixed={"layout": {"apron": True}})
    tank = G.change(tank, "openings/X/w", 1.1)
    names = {x.key[0] for x in port.draw(G.again(tank)).puts}
    assert "g5/cover" not in names and "door" in names and "g5/stair" in names


@pytest.mark.parametrize("kind,style,w,d", [
    ("industry", "sheet_depot", 48.6, 24),
    ("office", "quay_office", 15, 9),
    ("silo", "liquid_store", 36, 36),
])
def test_grown_drawings(monkeypatch, kind, style, w, d):
    """G5_CASES=500 repeats the long run. Ordinary CI keeps a sample of each case."""
    import os
    import random
    from types import SimpleNamespace
    from fresing_render.core import building_check as C, building_draw as D, building_grow as H, building_rows as R
    from fresing_render.core.building_pieces import g5_port as port
    from tests import test_building_draw_break as judge

    # Run 1018c's unmodified judge with the same entry point as the pictures.
    monkeypatch.setattr(judge, "D", SimpleNamespace(**{**vars(D), "draw": port.draw}))
    rng = random.Random(10185)
    for i in range(int(os.environ.get("G5_CASES", "5"))):
        n = rng.randrange(10**8)
        if i % 5 == 1:
            outline = [(0, 0), (w, 0), (w+rng.uniform(.2, 2), d), (0, d-rng.uniform(.1, 2))]
            b = G.make(kind, n, style, outline=outline, fronts=[0])
        elif i % 5 == 2:
            b, = R.row(n, kind, style, at=(i*80, 10), turn=13)
        else:
            b = G.make(kind, n, style, mirror=i % 5 == 3)
        house = H.grow(b)
        assert C.check(b) + C.check(house) + H.check(house) == [], (i, n)
        for level in ("block", "light", "full"):
            assert judge.judge(house, level, seed=n, rays=150) == [], (i, n, level)


@pytest.mark.parametrize("number,origin,ray", [
    (26707276, (10.527462, -9.248951, .14), (-.37813322, .89992714, .21713227)),
    (83498034, (4.72345, -5.705115, .123), (.13297482, .96292735, .23470966)),
])
def test_sightline_at_the_door_and_side_light(number, origin, ray):
    """The light panes sit 2–5 mm behind the frame. A rising ray must meet the seal."""
    from fresing_render.core import building_grow as H
    from fresing_render.core.building_pieces import g5_port as port
    from tests.test_building_draw_break import Faces

    house = H.grow(G.make("office", number, "quay_office"))
    faces = Faces(port.draw(house, "light"))
    face, distance, front = faces.hit(origin, ray)
    assert front and distance < 11
    assert faces.name(face) == "main/0/0/2:frame"
