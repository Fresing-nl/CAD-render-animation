"""How high the tracks of a real place lie, and what meets them (task 0906a: ``core/real_rail_heights.py`` and the railway in
``core/real_place.py``)."""

import json

import numpy as np
import pytest
import rail_maps as RM
import steady
from rail_maps import T

from fresing_render.core import rail_types as RT
from fresing_render.core import real_place as RP
from fresing_render.core import real_rail_heights as RH
from fresing_render.core import real_tables as TB


@pytest.fixture(scope="module")
def places():
    return {n: RM.sample(n) for n in T.NAMES}


def slope(w):
    """(In a bend the middle of a leaning track rises a little more: that is no slope.)"""
    return float(np.abs(w.at(np.arange(0.0, w.length, 5.0)).slope).max())


def zs(r, i, m):
    return RH._z(r, i, np.asarray(m, float))


@pytest.mark.parametrize("name", T.NAMES)
def test_no_track_is_steeper_than_a_train_climbs(places, name):
    r = places[name].rails
    for i, w in r.worked.tracks.items():
        most = RT.USES[w.track.use].slope
        # a yard track beside a line on a slope goes with it
        assert slope(w) < max(most, 0.012) + 1e-4, (i, w.track.use, slope(w))


@pytest.mark.parametrize("name", T.NAMES)
def test_the_ground_carries_the_tracks(places, name):
    """Where a track is not on a bridge or in a tunnel, the ground lies right under its bed."""
    pl = places[name]
    r, t = pl.rails, pl.terrain
    for i, w in r.worked.tracks.items():
        if "/" in i or w.track.use == "tram" or w.type.bed == "street":
            continue
        m = np.arange(6.0, w.length - 6.0, 9.0)
        for a, b in [(a, b) for j, a, b in r.open if j == i]:
            m = m[(m < a - 6.0) | (m > b + 6.0)]
        if not len(m):
            continue
        q = w.at(m).mid
        k = (np.abs(q[:, :2]) < 0.5 * T.SIZE[name] - 3).all(1)
        for c in r.level_crossings:
            k &= np.hypot(*(q[:, :2] - c.at).T) > 14.0
        gap = q[k, 2] - np.array([t.height(x, y) for x, y in q[k, :2]])
        assert len(gap) == 0 or (gap.min() > 0.1 and gap.max() < 1.6 and np.median(gap) < 1.0), (i, gap.min(), gap.max())


def test_bridges_and_tunnels_are_high_and_deep_enough(places):
    pl = places["country"]
    r = pl.rails
    for q in r.passes:
        if not q.over or q.track not in r.worked.tracks:
            continue
        top = float(zs(r, q.track, [q.m])[0])
        need = TB.RAIL_CLEAR["path" if q.foot else "road"]
        assert top - pl.terrain.height(*q.at) > need - 0.25, (q.name, top, pl.terrain.height(*q.at))
    high = next(b for b in pl.bridges if b.name == "High Bridge Road")
    for q in r.passes:
        if q.name == "High Bridge Road" and not q.over:
            assert min(high.levels) - float(zs(r, q.track, [q.m])[0]) > TB.BRIDGE_CLEAR["rail"] - 0.1
    t = next(d for d in r.drawn.values() if any(s[2] == "tunnel" for s in d.spans))
    a, b, *_ = next(s for s in t.spans if s[2] == "tunnel")
    m = 0.5 * (a + b)
    x, y = r.worked.tracks[t.id].line.at(m)[0]
    assert pl.terrain.height(float(x), float(y)) - float(zs(r, t.id, [m])[0]) > RH.COVERED


@pytest.mark.parametrize("name", T.NAMES)
def test_what_is_joined_lies_at_one_height(places, name):
    """(At a turntable each stub came out at its own height: 32 mm of step.)"""
    assert not [p.words for p in places[name].rails.worked.problems if p.kind in ("height", "end", "overlap", "crossing")]


def test_streets_meet_the_rails_at_a_level_crossing(places):
    n = 0
    for name in ("country", "yard"):
        pl = places[name]
        r = pl.rails
        for c in r.level_crossings:
            if c.foot or c.track not in r.worked.tracks:
                continue
            top = float(zs(r, c.track, [c.m])[0])
            assert (c.road, c.at, top) in r.pins, (name, c.name)
            assert abs(pl.terrain.height(*c.at) - top) < 0.25, (name, c.name, pl.terrain.height(*c.at), top)
            n += 1
    assert n >= 3


def test_trams_lie_in_their_street(places):
    pl = places["port"]
    r = pl.rails
    tram = [w for i, w in r.worked.tracks.items() if w.track.use == "tram" and w.type.bed == "street" and "/" not in i]
    assert tram
    for w in tram:
        q = w.at(np.arange(20.0, w.length - 20.0, 25.0)).mid
        q = q[(np.abs(q[:, :2]) < 480).all(1)]
        z = np.array([pl.terrain.height(x, y) for x, y in q[:, :2]])
        assert np.abs(q[:, 2] - z).max() < 0.35, np.abs(q[:, 2] - z).max()


def test_facts_and_notes_reach_the_place(places):
    for name, pl in places.items():
        assert any("railway" in n for n in pl.notes), name
        assert pl.counts["guesses"] == pl.guesses
    assert any("metro" in k for k in places["port"].left_out)


@pytest.mark.parametrize("name", ["country", "port"])
def test_without_the_railway_a_place_is_what_it_was(name):
    """``rails=False`` (what 0863's page asks for): the gravel bed only, and none of this module's work."""
    data = json.loads((T.FOLDER / f"{name}.json").read_text(encoding="utf-8"))
    pl = RM.place(data, T.SIZE[name], lambda x, y: T.ground(name, x, y), "NL", False)
    assert pl.rails is None and not any("track" in s for s in pl.counts)


def test_a_steep_hill_a_train_goes_through():
    m = RM.new()
    m.way([(-460, 0), (460, 0)], **RM.RAIL, usage="main")
    pl = RM.place(m, 1000.0, lambda x, y: 25.0 * np.exp(-(x / 120.0) ** 2))
    r = pl.rails
    w = r.worked.tracks["t1"]
    assert slope(w) <= RT.USES["main"].slope + 1e-6
    q = w.at(np.arange(10.0, w.length - 10, 10.0)).mid
    gap = q[:, 2] - np.array([pl.terrain.height(x, y) for x, y in q[:, :2]])
    assert gap.min() > 0.1 and gap.max() < 1.6                      # a cutting, as the map says no tunnel


def test_a_track_over_a_track():
    m = RM.new()
    m.way([(-460, 0), (460, 0)], **RM.RAIL, usage="main")
    m.way([(0, -460), (0, -20)], **RM.RAIL, service="spur", embankment="yes")
    m.way([(0, -20), (0, 20)], **RM.RAIL, service="spur", bridge="yes", layer=1)
    m.way([(0, 20), (0, 460)], **RM.RAIL, service="spur", embankment="yes")
    pl = RM.place(m)
    r = pl.rails
    a, ma, b, mb = r.high[0]
    assert float(zs(r, a, [ma])[0] - zs(r, b, [mb])[0]) > TB.RAIL_CLEAR["rail"] - 0.1
    assert not r.net.points or all(RT.POINTS[p.row].shape != "diamond" for p in r.net.points)


def test_a_station_within_five_seconds():
    t, y = steady.best(lambda: RM.sample("station"), 2)
    assert steady.scaled(t, y) < 5.0, (t, y)


def test_25_km2_with_30_km_of_line_within_20_seconds():
    side = 5000.0
    m = RM.read(json.loads(json.dumps(T.big(30, side))))
    g = RM.ground_of(m, side, lambda x, y: 3.0 * np.sin(x / 400) + 2.0 * np.cos(y / 300))
    mark = steady.start()
    pl = RP.make(m, T.LAT, T.LON, side, ground=g, rails=True, country="NL")
    took = steady.since(mark)
    assert pl.rails.metres > 28000.0 and took < 20.0, took
    print("25 km2:", took)


def test_a_narrow_line_on_a_mountain_side_climbs_like_one():
    """No tag says how steep it is: the ground does. The words say that it is a guess."""
    m = RM.new()
    m.way([(0, -400), (0, 0), (0, 400)], railway="narrow_gauge", gauge="1000", usage="branch")
    pl = RM.place(m, 1000.0, lambda X, Y: 0.05 * Y, "")
    (w,) = pl.rails.worked.tracks.values()
    q = w.at(np.arange(0.0, w.length, 10.0)).mid
    assert w.track.use == "mountain" and np.abs(q[:, 2] + pl.zero - 0.05 * q[:, 1]).max() < 3.0
    assert [f[3] for f in pl.rails.facts if f[1] == "use"] == ["guess"]
    flat = RM.place(m, 1000.0, lambda X, Y: 0.0 * X, "").rails
    assert [w.track.use for w in flat.worked.tracks.values()] == ["industry"]


@pytest.mark.parametrize("tags, use", [(dict(rack="yes"), "rack"), (dict(rack="no", incline="-5,5 %"), "mountain"),
                                       (dict(incline="up"), "side"), (dict(incline="12‰"), "side"),
                                       (dict(incline="steep"), "side")])
def test_rack_and_incline_say_what_climbs(tags, use):
    m = RM.new()
    m.way([(0, -400), (0, 400)], railway="rail", usage="branch", **tags)
    assert [w.track.use for w in RM.rails(m).worked.tracks.values()] == [use]


def test_a_river_nobody_named_a_bridge_for_is_bridged_and_said():
    m = RM.new()
    m.way([(-600, 0), (600, 0)], waterway="river", width="30")
    m.way([(0, -400), (0, 400)], railway="rail", usage="branch")
    pl = RM.place(m)
    (bridge,) = pl.rails.bridges
    assert "water" in bridge[3] and bridge[1] < 385 and bridge[2] > 415
    assert any("does not name" in n for n in pl.notes)


def test_two_tracks_do_not_cross_at_one_height_on_a_mountain_side():
    m = RM.new()
    m.way([(0, -400), (0, 400)], railway="narrow_gauge", gauge="1000", rack="abt")
    m.way([(-400, 0), (400, 0)], railway="narrow_gauge", gauge="1000", usage="branch")
    steep = RM.place(m, 1000.0, lambda X, Y: 0.15 * Y, "").rails
    level = RM.place(m, 1000.0, lambda X, Y: 0.02 * Y, "").rails
    crossings = [[p for p in r.net.points if RT.POINTS[p.row].shape == "diamond"] for r in (steep, level)]
    assert [len(c) for c in crossings] == [0, 1] and len(steep.high) == 1 and any("too steep" in n for n in steep.notes)
    a, ma, b, mb = steep.high[0]
    over = steep.worked.tracks[a].height(np.array([ma]))[0][0] - steep.worked.tracks[b].height(np.array([mb]))[0][0]
    assert steep.worked.tracks[a].track.use == "rack" and over > 6.0
    assert not level.high


def test_a_fault_in_the_tracks_does_not_cost_the_place(monkeypatch):
    from fresing_render.core import real_rails as RR

    def broken(*a, **k):
        raise IndexError("list index out of range")
    monkeypatch.setattr(RR, "make", broken)
    pl = RM.sample("yard")
    assert pl.rails is None and any("IndexError" in w for w in pl.warnings)
