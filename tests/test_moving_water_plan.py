"""Task 0862b: where moving water is laid and what is left out (``core/moving_water_plan.py``), on the test terrain's river,
pond and lake. No Blender objects: boxes go in, windows and words come out."""

from __future__ import annotations

import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import moving_water as M
from fresing_render.core import moving_water_plan as P

HALF = 0.4


@pytest.fixture(scope="module")
def blender_app():
    import fresing_render
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def waters(blender_app):
    import bpy

    from fresing_render.blender import maker_terrain as MT
    from fresing_render.blender import maker_water as MW
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    MT.set_up_test(scene)
    t = MW.set_up_test(scene)
    return P.Waters(t, MW.water(scene))


def pile(x, y, half=HALF, z0=-5.0, z1=5.0):
    return np.array([[x - half, y - half, z0, x + half, y + half, z1]])


def way(x0, y0, x1, y1, n=50, **kw):
    return np.concatenate([pile(x0 + (x1 - x0) * k / (n - 1), y0 + (y1 - y0) * k / (n - 1), **kw) for k in range(n)])


def on_grid(t, r):
    return all(abs((v - o) / t.step - round((v - o) / t.step)) < 1e-6 for v, o in zip(r, (t.rect[0], t.rect[1]) * 2))


def test_a_pile_in_the_river_gets_one_window_with_room_and_more_downstream(waters):
    wins, no = P.windows(waters, [("Pile", pile(-1.0, 22.1))])
    assert not no and len(wins) == 1
    w = wins[0]
    assert w.body == "river 1" and w.parts == [0] and not w.left and abs(w.dx - 0.10) < 1e-9
    assert on_grid(waters.t, w.rect)
    x0, y0, x1, y1 = w.rect
    assert -1.4 - x0 >= 2.4 and x1 + 0.6 >= 7.0 and (x1 + 1.0) > (-1.0 - x0), "more room down the stream than up"
    M.lay(waters.t, waters.w, w.body, w.rect, w.dx)                 # the core takes it as it is


def test_named_waters():
    assert P.title("river 1") == "River 1" and P.title("pond 12") == "Pond 12"


def test_beside_the_water_above_it_and_under_the_bed_move_nothing(waters):
    parts = [("Dry", pile(-1.0, 5.0)), ("High", pile(-1.0, 22.1, z0=4.0)), ("Deep", pile(-1.0, 22.1, z0=-9.0, z1=-6.0)),
             ("Hidden", pile(-1.0, 22.1) * np.nan)]
    wins, no = P.windows(waters, parts)
    assert wins == [] and no == {0: "", 1: "", 2: "", 3: ""}
    assert "'Dry' reaches no water" in P.none_words("Dry", no[0])


def test_a_way_through_the_river_is_held_whole_and_not_the_dry_part(waters):
    wins, no = P.windows(waters, [("Wheel", way(3.6, 5.0, 3.6, 45.0))])
    assert not no and len(wins) == 1
    x0, y0, x1, y1 = wins[0].rect
    assert y1 - y0 < 14.0, "the window follows the car over dry land"
    river = waters.w.body("river 1")
    assert waters._at(river, np.array([3.6]), np.array([y0 + 3.0])) is not None


def test_two_things_far_apart_get_two_windows_near_ones_share_one(waters):
    far, _ = P.windows(waters, [("A", pile(-20.0, 24.5)), ("B", pile(25.0, 25.3)), ("C", pile(-30.0, -31.0))])
    assert sorted(w.body for w in far) == ["pond 1", "river 1", "river 1"]
    assert not P._overlap(*[w.rect for w in far if w.body == "river 1"])
    near, _ = P.windows(waters, [("A", pile(-1.0, 22.1)), ("B", pile(3.0, 22.5))])
    assert len(near) == 1 and near[0].parts == [0, 1]


def test_fineness_and_downstream(waters):
    for want in (0.10, 0.05, 0.025):
        w = P.windows(waters, [("A", pile(-1.0, 22.1))], fine=want)[0][0]
        assert abs(w.dx - want) < 1e-9
    short = P.windows(waters, [("A", pile(-1.0, 22.1))], down=5.0)[0][0].rect
    long_ = P.windows(waters, [("A", pile(-1.0, 22.1))], down=20.0)[0][0].rect
    assert long_[2] - short[2] >= 13.0 and long_[0] == short[0]
    assert P.windows(waters, [("A", pile(-1.0, 22.1))], card=True)[0][0].dx < 0.051


def test_a_long_way_becomes_coarser_then_is_cut_and_says_so(waters):
    B = way(-50.0, 21.0, 50.0, 21.0, n=200)
    w = P.windows(waters, [("Boat", B)])[0][0]
    assert w.dx > 0.10 and not w.left and P.cells(w.rect, w.dx) <= P.SOFT_PLAIN * 1.01
    w = P.windows(waters, [("Boat", B)], fine=0.025)[0][0]
    assert P.cells(w.rect, w.dx) <= P.MOST_PLAIN and w.left and "River 1" in w.left[0] and "of " in w.left[0]
    assert on_grid(waters.t, w.rect)


def test_a_window_stays_where_it_lay_while_it_still_fits(waters):
    a = P.windows(waters, [("A", pile(-1.0, 22.1))])[0][0]
    before = [(a.body, a.rect, a.dx)]
    b = P.windows(waters, [("A", pile(-0.7, 22.3))], before=before)[0][0]
    assert b.rect == a.rect and b.dx == a.dx
    c = P.windows(waters, [("A", pile(6.0, 23.0))], before=before)[0][0]
    assert c.rect != a.rect
    d = P.windows(waters, [("A", pile(-0.7, 22.3))], fine=0.05, before=before)[0][0]
    assert abs(d.dx - 0.05) < 1e-9


def test_a_part_under_a_waterfall_is_refused_in_words(waters, monkeypatch):
    river = waters.w.body("river 1")

    class Fall:
        x, y, width, length, toward = -1.0, 22.1, 5.0, 2.0, 0.0

    monkeypatch.setattr(type(river), "falls", [Fall()], raising=False)
    try:
        object.__setattr__(river, "falls", [Fall()])
    except AttributeError:
        pass
    wins, no = P.windows(waters, [("A", pile(-1.0, 22.1)), ("B", pile(20.0, 25.0))])
    assert [w.parts for w in wins] == [[1]] and "falls here" in no[0]


def test_windows_never_overlap_and_hold_what_they_say(waters):
    rng = np.random.default_rng(5)
    river = waters.w.body("river 1")
    st = waters.t.stamp("river 1")
    pts = np.array(st.points if hasattr(st, "points") else [(-20, 24), (0, 22), (20, 25)], float)[:, :2]
    for _ in range(25):
        parts, before = [], []
        for k in range(int(rng.integers(1, 6))):
            i = int(rng.integers(0, len(pts) - 1))
            c = pts[i] + (pts[i + 1] - pts[i]) * rng.random()
            e = c + rng.normal(size=2) * 6.0
            parts.append((f"P{k}", way(*c, *e, n=int(rng.integers(2, 40)), half=float(rng.uniform(0.05, 2.0)))))
        wins, no = P.windows(waters, parts, float(rng.choice([0.0, 0.05, 0.1])), card=bool(rng.integers(0, 2)))
        for w in wins:
            assert on_grid(waters.t, w.rect) and P._inside(w.rect, waters.t.rect), w.rect
            n = waters.t.step / w.dx
            assert abs(n - round(n)) < 1e-6
            assert P.cells(w.rect, w.dx) <= P.MOST_CARD
        for i, a in enumerate(wins):
            assert not any(a.body == b.body and P._overlap(a.rect, b.rect) for b in wins[i + 1:])
        assert {k for w in wins for k in w.parts} | set(no) == set(range(len(parts))), "a part without a word"
        before = [(w.body, w.rect, w.dx) for w in wins]
        again, _ = P.windows(waters, parts, 0.0, before=before)
        assert len(again) <= len(wins) + 1
    assert river is not None and math.isfinite(waters.box(river)[0])
