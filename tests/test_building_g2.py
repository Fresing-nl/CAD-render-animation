"""1018g2 – southern street profiles, measured after fitting the openings."""

import random

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_check as C
from fresing_render.core import building_gen as G
from fresing_render.core import building_grow as H
from fresing_render.core import building_rows as R
from fresing_render.core import building_styles as ST


IT, ES, PT = "it_old_town", "es_andalucia", "pt_azulejo"


@pytest.mark.parametrize("style,kind,w,d,pattern", [
    (IT, "row", 5.6, 10, "DW BW WW qq"),
    (IT, "row", 7.2, 10, "aDa WBW WWW qqq"),
    (ES, "row", 7.8, 11, "WDW BBB WBW"),
    (ES, "shop", 6, 11, "DS BB WW"),
    (PT, "row", 6, 15, "DWW WBW WWW"),
    (PT, "shop", 6, 15, "DS WBW WWW WWW"),
])
def test_fronts(style, kind, w, d, pattern):
    rows = pattern.split()
    for n in range(300):
        b = G.make(kind, n, style, fixed=dict(w=w, d=d, storeys=len(rows)))
        p = b.parts[0]
        if p.walls[0].rows == rows:
            placed = B.openings(b, p, 0)
            assert len(placed) == sum(map(len, rows))
            balcony = next(o for o in placed if o.letter == "B")
            assert ST.piece(b, "B")["balcony"]["d"] == {IT: .8, ES: .35, PT: .5}[style]
            if style != IT:
                assert balcony.z1 - balcony.z0 == pytest.approx(2.35 if style == ES else 2.65)
            return
    pytest.fail(f"No {pattern} on {w} m")


@pytest.mark.parametrize("style", [IT, ES, PT])
def test_southern_neighbours(style):
    assert all(not ST.stand_together(style, s) for s in (IT, ES, PT, "nl_thirties", "gb_thirties") if s != style)
    for kind in ("row", "shop"):
        for b in R.row(286, kind, style, count=5):
            assert b.plot == {"front": 0, "fence": "none"}
            assert not C.check(b)
            assert not H.check(H.grow(b))


def sample(style, count):
    """Five skew plots followed by five attached houses. Keep the same lots for all styles."""
    rng = random.Random(10182)
    for i in range(count):
        kind = rng.choice(["row", "shop"])
        n = rng.randrange(10000000)
        if i % 10 < 5:
            w, d = round(rng.uniform(5.5, 8), 2), round(rng.uniform(9, 14), 2)
            outline = [(0, 0), (w, 0), (w + rng.choice([-.4, .4]), d), (.2, d - .35)]
            b = G.make(kind, n, style, outline=outline)
        else:
            if i % 10 == 5:
                row = R.row(n, kind, style, count=5)
            b = row[i % 10 - 5]
        assert not C.check(b), (style, i, C.check(b))
        grown = H.grow(b)
        assert not C.check(grown) and not H.check(grown), (style, i, C.check(grown), H.check(grown))
        yield grown


@pytest.mark.parametrize("style", [IT, ES, PT])
def test_grown_drawings(style):
    check_grown_drawings(style, 10)


def check_grown_drawings(style, count):
    import numpy as np

    from fresing_render.core import building_draw as D

    for b in sample(style, count):
        windows = sum(len(B.openings(b, p, i)) for p in b.parts for i in range(len(p.walls)))
        for level in ("block", "light", "full"):
            d = D.draw(b, level)
            limit = D.MOST[D.LEVELS[level]]
            if level == "light":
                limit = max(limit, D.WINDOW * windows)
            assert not d.said, d.said
            assert 0 < d.triangles() <= limit
            pack = d.whole()
            assert np.isfinite(pack.V).all() and np.isfinite(pack.UV).all()
            assert len(pack.V) == len(pack.UV) == pack.N.sum()


def test_high_light_and_bay_survive_fitting():
    high, glazed = False, False
    for n in range(80):
        for style, width in ((IT, 7.2), (ES, 7.8)):
            b = G.make("row", n, style, fixed={"w": width, "storeys": 4})
            p = b.parts[0]
            assert "D" in p.walls[0].rows[0]
            for o in B.openings(b, p, 0):
                if o.letter == "t":
                    high = True
                    assert o.storey == 0 and o.z0 == pytest.approx(1.8)
                    assert o.z1 - o.z0 == pytest.approx(.85)
                if o.letter == "v":
                    glazed = True
                    assert o.storey == 1 and o.bay == 1
                    assert ST.piece(b, "v")["box"]["d"] == .35
            if style == IT:
                for floor, row in enumerate(p.walls[0].rows):
                    if "B" in row:
                        assert floor == 1 and row.index("B") == p.walls[0].rows[0].index("D")
    assert high and glazed


def test_porto_three_files_above_a_shop_or_side_entrance():
    walls = set()
    for n in range(60):
        for kind in ("shop", "row"):
            b = G.make(kind, n, PT)
            walls.add(b.looks["wall"].split()[0])
            p = b.parts[0]
            ground, *upper = p.walls[0].rows
            assert ground in (("DS", "SD") if kind == "shop" else ("WWD", "DWW"))
            assert all(row in ("WWW", "WBW") for row in upper)
            assert all(o.z1 - o.z0 == pytest.approx(1.9) for o in B.openings(b, p, 0) if o.letter == "W")
    assert walls == {"wall_tiles", "render_smooth", "limewash"}


def test_cornice_and_plinth_profiles():
    from test_building_draw_break import judge

    for kind, style, n, level in (("shop", ES, 7000, "block"), ("school", IT, 14002, "light")):
        assert not judge(G.make(kind, n, style), level, seed=n, rays=150)
