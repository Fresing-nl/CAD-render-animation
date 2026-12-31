"""The port styles must survive the generator's kind defaults, trimming and entrance rules."""

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_gen as G
from fresing_render.core import building_shape as S
from fresing_render.core import building_styles as ST


def test_bank_and_staff_doors():
    b = G.make("industry", 17, "sheet_depot")
    hall, office = b.parts
    assert hall.walls[0].rows == ["D-GGGG-X"]
    assert not hall.walls[1].rows and not hall.walls[3].rows
    assert office.walls[0].rows == ["WWD", "WWW"]
    gates = [g for g in B.openings(b, hall, 0) if g.kind == "gate"]
    assert len(gates) == 4
    for g in gates:
        assert (g.u1-g.u0, g.z0, g.z1) == pytest.approx((2.7, 1.25, 4.25))


def test_road_and_water():
    b = G.make("office", 17, "quay_office")
    p, = b.parts
    assert p.heights == [3.6, 3.3]
    assert p.walls[0].rows == ["W-DWC-", "WWWWCW"]
    assert p.walls[2].rows == ["W-X-W-", "WWWWWW"]
    assert not ST.stand_together("liquid_store", b.style)


def test_tank_not_grain_bin():
    b = G.make("silo", 17, "liquid_store")
    p, = b.parts
    assert p.body == "round" and p.heights == [13]
    assert S.bbox(p.outline) == pytest.approx((0, 0, 36, 36), abs=.001)
    assert p.roof.pitch == 8
    assert [o.letter for i in range(len(p.walls)) for o in B.openings(b, p, i)] == ["X"]
