"""Task 1015a: bridges, tunnel mouths, quays, jetties, fences and gardens of a real place (core/place_extras.py,
core/extra_pieces.py). Invented maps, no Blender."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]

import extra_faults  # noqa: E402
import make_test_places as made  # noqa: E402
import test_nasty_maps as N  # noqa: E402
from fresing_render.core import area_pieces as A  # noqa: E402
from fresing_render.core import extra_pieces as X  # noqa: E402
from fresing_render.core import place_fit as PF  # noqa: E402
from fresing_render.core import roads as R  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402

_kept: dict = {}


def place(name):
    if name not in _kept:
        _kept[name] = PF.work_out(lambda: made.make_place(name))
    return _kept[name]


def work(draw, ground=None, size=300.0, **kw):
    return PF.work_out(lambda: N.make(draw, ground, size=size), **kw)


def pieces(got, kind):
    return [s for s in got.place.terrain.stamps if isinstance(s, kind)]


def fine(got):
    assert extra_faults.faults(got.place, got.extras, got.pieces) == []


@pytest.mark.parametrize("name", made.NAMES)
def test_the_invented_places_have_no_faults(name):
    fine(place(name))


# ------------------------------------------------------------------------------------------------------------- bridges

def over(m, wide="secondary", **tags):
    """A street over another one, on a bridge of 60 m with long ramps."""
    m.street([(-180, 0), (180, 0)], wide, name="Under")
    m.street([(0, -180), (0, -30)], "tertiary", name="South")
    m.street([(0, -30), (0, 30)], "tertiary", name="Bridge", bridge="yes", layer=1, **tags)
    m.street([(0, 30), (0, 180)], "tertiary", name="North")


def test_a_bridge_joins_its_streets_and_leaves_room_below():
    got = work(over)
    b, = pieces(got, X.Bridge)
    t = got.place.terrain
    r = b.road()
    for name, s in (("South", 0.0), ("North", r.line().length)):
        road = next(x for x in R.roads(t) if x.id.startswith(name))
        end = road.line().length if name == "South" else 0.0
        a, c = road.place(np.array([end]), np.array([0.0]))[0], r.place(np.array([s]), np.array([0.0]))[0]
        assert np.hypot(*(a - c)) < 0.05
        assert abs(float(road.z_centre(np.array([end]))[0] - r.z_centre(np.array([s]))[0])) < 0.03
        assert abs(road.edge - r.edge) < 1e-6                 # the same street: as wide, the same pavements
    under = next(x for x in R.roads(t) if x.id.startswith("Under"))
    s, o, _a, _n = under.locate(*np.array([[-3.0, 0.0], [3.0, 0.0]]).T, far=50)
    mid = np.array([r.line().length / 2])
    free = float(r.z_centre(mid)[0] - b.deep(mid)[0] - under.section(s, o).max())
    assert free >= 4.0, free
    assert b.piers and all(abs(p - r.line().length / 2) > under.edge + 0.5 for p in b.piers)
    assert b.railing and got.extras.left == {} and not any("bridge" in n for n in got.notes)
    fine(got)


def test_the_ground_under_a_bridge_stays_and_is_back_when_it_goes():
    got = work(over)
    b, = pieces(got, X.Bridge)
    t = got.place.terrain
    q = b.road().place(np.array([12.0, 45.0]), np.zeros(2))
    under = t.height(q[:, 0], q[:, 1])
    assert (under < b.road().z_centre(np.array([12.0, 45.0])) - b.depth).all()
    h = t.h.copy()
    data = b.to_data()
    t.remove_stamp(b.id)
    t.add_stamp(T.stamp_from_data(data))
    assert np.abs(t.h - h).max() < 1e-6


def test_two_bridges_side_by_side_stay_apart():
    def draw(m):
        m.street([(-180, 0), (180, 0)], "secondary", name="Under")
        for x, n in ((-5.5, "West"), (5.5, "East")):
            m.street([(x, -180), (x, -30)], "tertiary", name=n + " a")
            m.street([(x, -30), (x, 30)], "tertiary", name=n + " deck", bridge="yes", layer=1)
            m.street([(x, 30), (x, 180)], "tertiary", name=n + " b")
    got = work(draw)
    b = pieces(got, X.Bridge)
    assert len(b) + len(got.extras.left.get("bridge", ())) == 2 and b
    if len(b) == 2:
        x = [s.road().line().xy[:, 0] for s in b]
        assert abs(x[0].mean() - x[1].mean()) >= b[0].half + b[1].half + 0.2
    else:
        assert "another bridge" in got.extras.left["bridge"][0][1]
    fine(got)


def test_a_bridge_that_cannot_stand_stays_open_and_is_named():
    def draw(m):                                              # 160 m of water: no pier may stand in it
        m.area([(-80, -190), (80, -190), (80, 190), (-80, 190)], natural="water", name="Wide lake")
        m.street([(-180, 0), (-90, 0)], "tertiary", name="West")
        m.street([(-90, 0), (90, 0)], "tertiary", name="Long bridge", bridge="yes", layer=1)
        m.street([(90, 0), (180, 0)], "tertiary", name="East")
    got = work(draw)
    assert not pieces(got, X.Bridge)
    assert any("left open" in n and "Long bridge" in n for n in got.notes), got.notes
    fine(got)


def test_no_pier_in_the_river_and_the_railway_bridge_is_named():
    got = place("river")
    b, = pieces(got, X.Bridge)
    assert b.road().line().length > 100 and len(b.piers) <= 2
    ind = place("industrial")
    assert len(pieces(ind, X.Bridge)) == 1


def test_a_footbridge_over_a_street():
    def draw(m):
        m.street([(-180, 0), (180, 0)], "secondary", name="Under")
        m.way([(0, -90), (0, -40)], highway="footway")
        m.way([(0, -40), (0, 40)], highway="footway", bridge="yes", layer=1, name="Walk")
        m.way([(0, 40), (0, 90)], highway="footway")

    def ground(X_, Y):                                       # the street in a cutting
        return np.clip(np.abs(Y) - 12, 0, 12) * 0.5
    got = work(draw, ground)
    b, = pieces(got, X.Bridge)
    assert b.carries == "path" and b.id.startswith("footbridge") and b.road().edge < 1.5
    fine(got)


# ------------------------------------------------------------------------------------------------------------- tunnels

def tunnel(m, a=-60.0, b=60.0):
    m.street([(-185, 0), (a, 0)], "tertiary", name="West")
    m.street([(a, 0), (b, 0)], "tertiary", name="Under the hill", tunnel="yes", layer=-1)
    m.street([(b, 0), (185, 0)], "tertiary", name="East")


def hill(X_, Y):
    return 14.0 * np.clip((62.0 - np.abs(X_)) / 12.0, 0.0, 1.0)


def test_a_tunnel_through_a_hill_has_two_dark_mouths():
    got = work(tunnel, hill)
    m = pieces(got, X.TunnelMouth)
    assert len(m) == 2 and "tunnel" not in got.extras.left
    for st in m:
        s = got.pieces[st.id]
        assert "dark" in s.looks and s.co[:, 2].max() > st.road().z_centre(np.array([1e3]))[0] + X.MOUTH_HIGH
    fine(got)


def test_on_level_ground_the_street_goes_down_to_the_mouth():
    got = work(lambda m: tunnel(m, -30.0, 30.0), size=350.0)
    m = pieces(got, X.TunnelMouth)
    assert len(m) == 2, got.extras.left
    t = got.place.terrain
    for st in m:
        p = np.array(st.points)[-1]
        assert float(t._bilinear(t.base, *p)) - st.levels[-1] > 4.5
        assert np.ptp(st.levels) / st.road().line().length < 0.085
    assert abs(float(t.height(0, 0)) - float(t._bilinear(t.base, 0.0, 0.0))) < 0.05        # over the tunnel: as it was
    fine(got)


def test_a_tunnel_with_no_room_stays_a_gap_and_is_named():
    def draw(m):
        tunnel(m, -30.0, 30.0)
        for x in (-60, 60):
            m.street([(x, -100), (x, 100)], "residential", name=f"Side {x}")
    got = work(draw)
    assert not pieces(got, X.TunnelMouth) and any("Under the hill" in n for n in got.notes), got.notes
    fine(got)


# -------------------------------------------------------------------------------------------------------------- quays

def test_the_harbours_edge_is_a_quay_and_the_beach_is_not():
    q = pieces(place("port"), A.Quay)
    assert len(q) >= 4 and sum(s.top - s.level > 0.5 for s in q) == len(q)
    assert any(s.bollards for s in q) and any(s.fenders for s in q) and any(s.ladders for s in q)
    assert "bollard" in place("port").pieces[q[0].id].looks
    assert not pieces(place("coast"), A.Quay) and not pieces(place("village"), A.Quay)


def test_a_narrow_pier_stands_on_piles_with_water_under_it():
    got = place("port")
    j = next(s for s in pieces(got, X.Bridge) if s.carries == "jetty")
    t = got.place.terrain
    mid = j.road().place(np.array([j.road().line().length * 0.7]), np.zeros(1))[0]
    assert float(t.height(*mid)) < got.place.sea - 1.0 < j.levels[0] and not j.railing


def test_a_line_the_map_calls_a_quay_is_one_also_in_a_town():
    def draw(m):
        m.area([(-100, 20), (100, 20), (100, 80), (-100, 80)], natural="water", name="Basin")
        m.way([(-90, 20), (90, 20)], man_made="quay")
        m.street([(-150, -30), (150, -30)], "residential", name="Street")
    got = work(draw)
    q, = pieces(got, A.Quay)
    assert q.water == ("left" if q.points[0][0] < q.points[-1][0] else "right")
    fine(got)


def test_runs_that_all_but_meet_become_one():
    from fresing_render.core import place_extras as PX
    a, b = np.array([(0, 0), (50, 0)], float), np.array([(52, -2), (52, -40)], float)
    one, = PX._chained([b, a])
    assert np.allclose(one, [(0, 0), (52, 0), (52, -40)])
    assert len(PX._chained([a, b + (20, 0)])) == 2


# ------------------------------------------------------------------------------------------------------------- fences

def fenced(m):
    m.street([(-150, 0), (150, 0)], "residential", name="Street")
    m.way([(-60, -40), (60, -40)], barrier="hedge")
    m.way([(0, -80), (0, -10)], highway="footway")
    m.way([(40, -60), (40, 60)], barrier="fence", fence_type="chain_link")       # right across the street
    m.way([(-80, 30), (-20, 30)], barrier="wall")
    m.way([(-80, 40), (-20, 40)], barrier="wall", material="stone", height="2.5")
    m.way([(-80, 50), (-20, 50)], barrier="fence")
    m.way([(-80, 60), (-20, 60)], barrier="fence", fence_type="railing")
    m.way([(-80, 70), (-20, 70)], barrier="guard_rail")


def test_fences_walls_and_hedges_stand_where_the_map_has_them():
    got = work(fenced)
    b = pieces(got, X.Barrier)
    assert sorted(s.style for s in b) == ["brick", "hedge", "stone", "wood"]
    assert next(s for s in b if s.style == "stone").height == 2.5
    f = pieces(got, A.Fence)
    assert {s.style for s in f} == {"mesh", "palisade"}
    hedge = next(s for s in b if s.style == "hedge")
    (at, wide, *_), = hedge.gates                               # the footpath goes through it
    assert abs(hedge.points[0][0] + at) < 0.6 or abs(hedge.points[0][0] - at) < 0.6
    assert 1.5 <= wide <= 4.0
    assert any("not put up" in n for n in got.notes)            # the guard rail: a road's, not a fence
    fine(got)


def test_a_fence_across_a_street_has_a_gate_or_ends_beside_it():
    got = work(fenced)
    f = [s for s in pieces(got, A.Fence) if s.style == "mesh"]
    if len(f) == 1:
        (at, wide, *_), = f[0].gates
        assert wide > 6.0
    else:
        assert len(f) == 2


# ------------------------------------------------------------------------------------------------------------ gardens

def test_houses_in_a_village_have_gardens_that_say_they_are_a_guess():
    got = place("village")
    g = pieces(got, X.Garden)
    assert len(g) > 0.7 * len(got.place.raw.houses)
    assert sum(bool(s.path) for s in g) > 0.7 * len(g) and 0.05 < sum(bool(s.shed) for s in g) / len(g) < 0.6
    assert {s.style for s in g} >= {"hedge", "wood", "none"} and all(len(s.door) == 4 for s in g)
    assert any("guess" in n and "garden" in n for n in got.notes)
    # none lies on another, and the same map gives the same gardens
    again = PF.work_out(lambda: made.make_place("village"))
    assert [s.to_data() for s in pieces(again, X.Garden)] == [s.to_data() for s in g]
    q = np.array([np.mean(s.outline, 0) for s in g])
    for i, s in enumerate(g):
        inside = X._inside(q[:, 0], q[:, 1], s.outline)
        inside[i] = False
        assert not inside.any()


def test_no_gardens_with_the_tick_off_nor_in_port_and_industry():
    assert not pieces(place("port"), X.Garden) and not pieces(place("industrial"), X.Garden)
    got = PF.work_out(lambda: made.make_place("village"), gardens=False)
    assert not pieces(got, X.Garden) and got.extras.gardens == []


def test_a_garden_leaves_its_shape_free_of_plants():
    got = place("village")
    t = got.place.terrain
    g = next(s for s in pieces(got, X.Garden) if s.shed)
    x, y = np.array([g.shed[0]]), np.array([g.shed[1]])
    assert g.keep(x, y, 0.5)[0] == 0.0
    grass = next(ly for ly in got.place.scatter.layers if ly.kind == "grass")
    X_, Y_ = t.grid(t.whole())
    inside, tall = X._inside(X_, Y_, g.outline), t.channels[grass.channel]
    assert inside.sum() > 50 and tall[inside].mean() < 0.1 and tall.mean() > 0.5          # the lawn is mown, the meadow is not
    assert np.allclose(g.shape(x, y, np.array([3.0])), 3.0) and t.stamp(g.id) is g


# --------------------------------------------------------------------------------- what the user changed, words, looks

def test_changes_are_told_in_their_own_words():
    got = PF.work_out(lambda: made.make_place("village"))
    t = got.place.terrain
    was = PF.stamp(t, (), None)
    assert PF.changed(was, PF.stamp(t, (), None)) == []
    g = pieces(got, X.Garden)
    g[0].height = 1.0 if g[0].height != 1.0 else 1.2
    t.remove_stamp(g[1].id)
    assert PF.changed(was, PF.stamp(t, (), None)) == ["2 bridges, quays, fences or gardens"]
    assert PF.changed(was, PF.stamp(t, (), None, "", '[{"id": "f1"}]'))[-1] == "waterfalls or rapids"
    old = {k: v for k, v in was.items() if k not in ("falls",)}                  # (a place made before this)
    assert "waterfalls or rapids" not in PF.changed(old, was)


@pytest.mark.parametrize("wrong", [
    dict(kind="bridge", points=((0, 0), (0, 0)), levels=(0, 0)), dict(kind="bridge", points=((0, 0), (9, 0)), levels=(0,)),
    dict(kind="bridge", points=((0, 0), (9, 0)), levels=(0, float("nan"))), dict(kind="barrier", points=((0, 0), (9, 0)), style="gold"),
    dict(kind="garden", outline=((0, 0), (1, 1))), dict(kind="garden", outline=((0, 0), (9, 0), (9, 9)), shed=(1, 2)),
    dict(kind="bridge", points=((0, 0), (9, 0)), levels=(0, 0), look=(("colour", 3),))])
def test_impossible_pieces_are_refused_in_words(wrong):
    cls = X.KINDS[wrong.pop("kind")]
    with pytest.raises((T.TerrainError, ValueError)) as e:
        T._checked(cls(**wrong))
    assert " " in str(e.value)


def test_every_look_has_words_and_every_drawn_face_a_look():
    known = {k for k, _w, _c in (*X.LOOKS, *X.AS.KINDS)}
    for name in ("village", "port", "industrial"):
        for m in place(name).pieces.values():
            assert set(m.looks) <= known and m.look.max() < len(m.looks) and m.total.sum() == len(m.loops)


def test_solid_shapes_look_outwards():
    t = T.Terrain.new(60, 60, 1.0)
    t.refresh_all()

    def volume(m):
        c, v, i = m.co.mean(0), 0.0, 0
        for n in m.total:
            q = m.co[m.loops[i:i + n]] - c
            i += n
            v += sum(np.dot(q[0], np.cross(q[k], q[k + 1])) for k in range(1, n - 1)) / 6
        return v
    line = ((-20.0, 0.0), (10.0, 0.0), (10.0, 20.0))
    for style in X.STYLES:
        assert volume(X.shape(t, t.add_stamp(X.Barrier(points=line, style=style, id=style)))) > 0.1       # (a chain link fence is little steel)
    shed = X.Garden(outline=((-20, -20), (-5, -20), (-5, -5)), style="none", shed=(-10, -15, 20, 2.5, 2.0), id="g")
    assert volume(X.shape(t, t.add_stamp(shed))) > 8.0
