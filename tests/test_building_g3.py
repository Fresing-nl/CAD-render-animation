"""1018g3 – measure the built fronts after kind defaults, fit and growth.

Repeat the longer check from the repository root with Blender's Python module installed:
    PYTHONPATH=.:tests python tests/test_building_g3.py
"""
import numpy as np
import pytest

from fresing_render.core import building as B, building_check as C, building_draw as D
from fresing_render.core import building_gen as G, building_grow as H, building_rows as R, building_styles as ST


@pytest.mark.parametrize("style,ground,upper,height,sill", [
    ("town_ribbon", "SSSSSSDSSSSS", "WWWWWWCWWWWW", 1.65, .9),
    ("town_campus", "SSSSSSDSSSSS", "WWWWWWWWWWWW", 2.55, .45),
])
def test_office(style, ground, upper, height, sill):
    b = G.make("office", 6, style, fixed={"w": 36, "plan": "rect"})
    p = b.parts[0]
    assert p.walls[0].rows == [ground] + [upper] * (len(p.heights) - 1)
    assert p.walls[2].rows[0].count("X") == 1
    w = next(o for o in B.openings(b, p, 0) if o.storey == 1)
    assert (w.u1 - w.u0, w.z1 - w.z0, w.z0 - p.base - p.heights[0]) == pytest.approx((2.7, height, sill))
    assert ST.piece(b, "W")["leaves"] == 2
    assert ST.piece(b, "S")["glass"] == "mirror"  # office interior, no shop shelves
    assert b.openings["S"].h == (3.85 if style == "town_campus" else 2.65)
    assert p.heights[1] == (3.8 if style == "town_campus" else 3.2)
    assert ST.piece(b, "D")["recess"] == (1.2 if style == "town_campus" else .6)


def test_separate_access_and_balconies():
    b = G.make("gallery", 6, "town_gallery", fixed={"w": 60})
    p = b.parts[0]
    assert p.walls[0].rows[0] == "DNNN" + "GNNN" * 4
    assert set(p.walls[0].rows[1:]) == {"AW" * 10}
    assert set(p.walls[2].rows[1:]) == {"BW" * 10}
    assert ST.piece(b, "A")["balcony"] == {"form": "gallery", "rail": "glass", "d": 1.45}
    assert ST.piece(b, "B")["balcony"]["d"] == 1.35
    assert ST.piece(b, "B")["balcony"]["rail"] == "parapet"
    assert len(next(q for q in b.parts if q.id == "stairs").heights) == len(p.heights) + 1


def check_drawing(b):
    openings = sum(len(row) - row.count("-") for p in b.parts for wall in p.walls for row in wall.rows)
    for level in ("block", "light", "full"):
        d = D.draw(b, level)
        cap = D.MOST[D.LEVELS[level]]
        if level == "light":
            cap = max(cap, D.WINDOW * openings)
        assert not d.said and 10 < d.triangles() <= cap, (level, d.triangles(), cap, d.said)
        mesh = d.whole()
        assert len(mesh.V) == len(mesh.UV) == mesh.N.sum()
        assert np.isfinite(mesh.V).all() and np.isfinite(mesh.UV).all()
        assert (mesh.tag // D.STEP < len(d.slots)).all()
        assert (mesh.tag % D.STEP < len(D.WHATS)).all()


def cases(style, count):
    kind = "gallery" if style == "town_gallery" else "office"
    for n in range(count):
        seed = 10183000 + n
        if n % 5 == 0:
            # Free-standing kinds make one building even if a pair is requested.
            row = R.row(seed, kind, style, count=2)
            assert len(row) == 1
            yield row[0]
        elif n % 5 in (1, 2):
            w = (54 if kind == "gallery" else 32) + n % 13 + .35
            d = (12 if kind == "gallery" else 15) + n % 3 * .15
            cut = 2 + n % 5
            plot = [(0, 0), (w, 0), (w, d - 2), (w - cut, d), (0, d)]
            yield G.make(kind, seed, style, outline=plot, fronts=[0])
        elif n % 5 == 4:
            street = R.street([(0, 0), (500, 0)], seed, kinds={kind: 1}, styles=style, sides=(1,))
            assert len(street.buildings) >= 3
            yield street.buildings[1]
        else:
            yield G.make(kind, seed, style)


def verify(b):
    assert not C.check(b), C.check(b)
    grown = H.grow(b)
    assert not H.check(grown), H.check(grown)
    assert not C.check(grown), C.check(grown)
    check_drawing(grown)
    return grown


STYLES = ("town_ribbon", "town_campus", "town_gallery")


@pytest.mark.parametrize("style", STYLES)
def test_grown_rows_and_odd_plots(style):
    for b in cases(style, 5):
        verify(b)


if __name__ == "__main__":
    from test_building_draw_break import judge

    for style in STYLES:
        for i, building in enumerate(cases(style, 500)):
            grown = verify(building)
            # Same sampling as 1018c's independent judge, in addition to all three meshes above.
            for level, selected in (("block", True), ("light", i % 4 == 0), ("full", i % 19 == 3)):
                if selected:
                    faults = judge(grown, level, seed=i, rays=150)
                    assert not faults, (style, i, level, faults)
        print(style, i + 1, "checked")
