"""Task 0630b (rules from study 0756): moving a whole building by hand – ``core/site_move.py``, its light form and
what it stands on, and "a building moved away leaves the ground, plants, road and water exactly as before". Pure
Python.

    ~/venv/bin/python -m pytest -q tests/test_site_move.py
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import roads as R
from fresing_render.core import scatter as SC
from fresing_render.core import site_move as M
from fresing_render.core import terrain as T
from fresing_render.core import water as WA
from fresing_render.core import workshop as W
from fresing_render.core import workshop_site as S


def _site():
    ws = W.rectangle(26.0, 20.0, 7.0, "pitched", 10.0, name="Hall")
    S.add_building(ws, "office", at=(48.0, 8.0))
    S.add_building(ws, "store", at=(18.0, 52.0), turn=25.0)
    return ws


def _b(ws, name):
    return next(b for b in S.buildings(ws) if b.name == name)


# ------------------------------------------------------------------------------------------------ snapping rules

def test_turn_goes_in_15_degree_steps():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Office"))
    assert g.place(0, 0, 37.0, snap=True).turn == 30.0 or g.place(0, 0, 37.0).turn in (30.0, 45.0)
    assert g.place(0, 0, 37.0, snap=False).turn == 37.0


def test_turn_catches_a_neighbours_direction():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Store"))                     # stands 25° off the hall
    p = g.place(0, 0, -23.0)
    assert abs(p.turn - -25.0) < 1e-6 and "square to the Hall" in p.words


def test_facing_walls_catch_at_whole_metres():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Office"))                   # its west face is 13.85 m from the hall's east face
    p = g.place(-5.7, 0.0, 0.0, radius=0.6)
    west = 40.0 - 0.15 + p.dx
    assert abs((west - 26.15) - round(west - 26.15)) < 1e-6 and "from the Hall" in p.words


def test_in_line_with_a_neighbours_face():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Office"))                   # its south face at y = 2.85, the hall's at -0.15
    p = g.place(0.0, -2.8, 0.0, radius=0.5)
    assert abs((2.85 + p.dy) - -0.15) < 1e-6 and "in line with the Hall" in p.words


def test_ctrl_catches_nothing():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Office"))
    p = g.place(-5.7, -2.8, 7.0, radius=0.6, snap=False)
    assert (p.dx, p.dy, p.turn, p.snaps) == (-5.7, -2.8, 7.0, [])


def test_a_road_gives_direction_and_set_back():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Store"), roads=[("road 1", [(-20.0, 70.0), (80.0, 70.0)], 6.0)])
    p = g.place(0.0, 2.0, -23.0, radius=0.6)
    assert abs(p.turn - -25.0) < 1e-6                 # along the road (= square to the hall here)
    assert any("from road 1" in w for w in p.snaps)


def test_move_is_numbers():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Office"))
    for bad in (float("nan"), float("inf"), "6"):
        with pytest.raises(S.SiteError):
            g.place(bad, 0.0)


def test_typed_numbers():
    assert M.typed("6", (0.0, -3.0)) == ("shift", 0.0, -6.0)
    assert M.typed("-6; 0") == ("shift", -6.0, 0.0)
    assert M.typed("90°") == ("turn", 90.0)
    assert M.typed("r-15") == ("turn", -15.0)
    with pytest.raises(S.SiteError):
        M.typed("six")


def test_release_is_one_move_about_the_middle():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Store"))
    p = g.place(-6.0, 0.0, 90.0, snap=False)
    want = g.rings(p)
    g.apply(ws, p)
    b = _b(ws, "Store")
    out = M.outline(b.polys[0], b.wall_half)
    assert all(min(math.dist(q, r) for r in want[0]) < 1e-6 for q in out)     # lands on its outline


def test_a_building_only_moved_never_turns():
    ws = _site()
    st = _b(ws, "Store")
    S.move_building(ws, st, 0.0, 0.0, -23.0)                                  # now 2° off the hall
    assert M.Grab(ws, _b(ws, "Store")).place(3.0, 0.0, 0.0, radius=0.6).turn == 0.0


def test_the_light_form():
    ws = _site()
    S.set_level(ws, _b(ws, "Store"), 2.5)
    b = _b(ws, "Store")
    f = M.form(ws, b)
    zs = [p[2] for q in f.walls for p in q]
    assert len(f.walls) == 4 and min(zs) == pytest.approx(2.5 - M.FOOT) and max(zs) == pytest.approx(2.5 + 4.5)
    assert len(f.doors) == len(b.doors) > 0 and f.height == pytest.approx(4.5)
    got = M.ray_building([(b, f), (_b(ws, "Hall"), M.form(ws, _b(ws, "Hall")))],
                         (b.middle[0], b.middle[1], 50.0), (0.0, 0.0, -1.0))
    assert got[0] is b and got[1] == pytest.approx(43.0)                      # its eaves, 7 m up
    assert M.building_at(ws, *b.middle).id == b.id and M.building_at(ws, -40.0, -40.0) is None


def test_overlap_is_said_side_by_side_is_not():
    ws = _site()
    g = M.Grab(ws, _b(ws, "Office"))                                          # west face at 39.85, the hall's at 26.15
    assert g.overlaps(M.Placed(0.0, 0.0, 0.0)) == []
    assert g.overlaps(M.Placed(-13.7, 0.0, 0.0)) == []
    assert g.overlaps(M.Placed(-14.5, 0.0, 0.0)) == ["Hall"]
    assert g.overlaps(M.Placed(-35.0, 2.0, 0.0)) == ["Hall"]                  # wholly inside it


def test_what_it_stands_on_in_words():
    ws, t = _site(), _ground()
    b = _b(ws, "Store")
    assert M.stands_on(t, ws, b) == ""
    S.move_building(ws, b, 0.0, 23.0)
    assert M.stands_on(t, ws, _b(ws, "Store")) == "The Store stands on road 1."
    S.move_building(ws, _b(ws, "Store"), 58.0, -28.0)
    assert M.stands_on(t, ws, _b(ws, "Store")) == "The Store stands in pond 1."
    S.move_building(ws, _b(ws, "Store"), 48.0, 0.0)
    assert M.stands_on(t, ws, _b(ws, "Store")) == "The Store stands partly off the terrain."


def test_the_building_the_machine_stands_in_keeps_the_ground_under_its_floor():
    """The machine's pad is level with the hall's floor: under the floor the ground lies ``STEP_DOWN`` lower (no two
    faces in one plane), outside it the pad is as it was. Task 0834c: also when the machine has left the hall (its old
    pad came up through the floor), and a machine beside the hall on that pad keeps its ground."""
    ws, t = _site(), _ground()
    t.add_stamp(T.Pad(rect=(8.0, 5.0, 18.0, 15.0), z=0.0, id="pad"))
    hall = _b(ws, "Hall")
    assert float(t.height(13.0, 10.0)) == pytest.approx(0.0, abs=1e-6)
    S.sync(t, ws)
    assert float(t.height(13.0, 10.0)) == pytest.approx(-S.STEP_DOWN, abs=1e-6)
    S.sync(t, ws, machine={hall.id})
    assert float(t.height(13.0, 10.0)) == pytest.approx(-S.STEP_DOWN, abs=1e-6)
    assert S.sync(t, ws, machine={hall.id}) == {"added": [], "moved": [], "removed": []}
    assert T.Terrain.from_data(*t.to_data()).stamp(hall.stamp_id).order == S.ORDER_OVER_PAD


# ------------------------------------------------------------------------- moved away: everything as before

def _ground():
    t = T.Terrain.new(160.0, 160.0, 0.5, centre=(25.0, 20.0))
    t.hills(amp=4.0, scale=45.0, seed=4, keep_flat=18.0, centre=(13.0, 10.0))
    R.add(t, R.new("lane", [(-40.0, 75.0), (90.0, 75.0)], id="road 1"))
    t.add_stamp(WA.Pond(outline=((70.0, 40.0), (85.0, 40.0), (85.0, 55.0), (70.0, 55.0)), level=1.0, id="pond 1"))
    for x in range(-30, 80, 6):
        t.channel_dab("pl_trees", float(x), 30.0, 5.0, 1.0)
    return t


def _state(t):
    t.h  # noqa: B018 – worked out
    lay = SC.Layer("trees", "broadleaf")
    pts = SC.points(t, lay)
    return (t.h.copy(), t.shares.copy(), {k: v.copy() for k, v in t.channels.items()},
            {k: np.asarray(v).copy() for k, v in pts.items()})


def _same(a, b):
    assert np.array_equal(a[0], b[0]), "heights"
    assert np.array_equal(a[1], b[1]), "paint"
    assert a[2].keys() == b[2].keys() and all(np.array_equal(a[2][k], b[2][k]) for k in a[2]), "channels"
    assert all(np.array_equal(a[3][k], b[3][k]) for k in a[3]), "plants"


@pytest.mark.parametrize("to", [(0.0, 23.0), (55.0, -8.0), (-30.0, -20.0)],
                         ids=["onto the road", "into the pond", "into the trees"])
def test_moved_there_and_back_leaves_everything_as_before(to):
    t = _ground()
    ws = _site()
    S.sync(t, ws)
    before = _state(t)
    S.move_building(ws, _b(ws, "Store"), *to)
    S.sync(t, ws)
    moved = _state(t)
    assert not np.array_equal(before[0], moved[0])
    S.move_building(ws, _b(ws, "Store"), -to[0], -to[1])
    S.sync(t, ws)
    _same(before, _state(t))


def test_the_ground_it_left_is_the_users_ground():
    """Moved away for good: where it stood, the ground is what it would be had it never been there."""
    t = _ground()
    ws = _site()
    S.sync(t, ws)
    st = _b(ws, "Store")
    x0, y0, x1, y1 = S.building_stamp(st, t.step).bounds()
    S.move_building(ws, st, 0.0, -70.0)
    S.sync(t, ws)
    t2 = _ground()
    ws2 = _site()
    S.remove_building(ws2, _b(ws2, "Store"))
    S.sync(t2, ws2)
    xs = np.arange(t.shape[1]) * t.step + t.rect[0]
    ys = np.arange(t.shape[0]) * t.step + t.rect[1]
    cols = (xs >= x0) & (xs <= x1)
    rows = (ys >= y0) & (ys <= y1)
    a = t.h[np.ix_(rows, cols)]
    b = t2.h[np.ix_(rows, cols)]
    assert np.array_equal(a, b)


def test_there_and_back_with_the_level_fitted_at_each_release():
    """The release fits the floor level (cut ≈ fill) at every release: back on its spot it gets its old level."""
    t = _ground()
    ws = _site()
    st = _b(ws, "Store")
    S.set_level(ws, st, S.fit_level(t, st, own=st.stamp_id).level)
    S.sync(t, ws)
    before = _state(t)
    lv0 = _b(ws, "Store").level
    for d in ((55.0, -8.0), (-55.0, 8.0)):
        S.move_building(ws, _b(ws, "Store"), *d)
        b = _b(ws, "Store")
        S.set_level(ws, b, S.fit_level(t, b, own=b.stamp_id).level)
        S.sync(t, ws)
    assert _b(ws, "Store").level == lv0
    _same(before, _state(t))
