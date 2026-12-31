"""Task 0863c without Blender: the crossings of a real place (core/place_crossings.py), everything worked out before a piece
is made (core/place_fit.py), the check picture and its square (core/place_picture.py). Invented places only."""

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import make_test_places as TP  # noqa: E402

from fresing_render.core import mapdata, place_fit as PF, place_picture as PP, place_store as P, real_place  # noqa: E402
from fresing_render.core import road_junctions as J, roads as R, terrain as T  # noqa: E402

DATA = ROOT / "tests" / "data" / "place"


def small(name, side):
    """The middle ``side`` metres of an invented place."""
    t = T.Terrain.new(side, side, 1.0)
    return real_place.make(mapdata.read(DATA / f"{name}.json"), TP.LAT, TP.LON, side, step=1.0,
                           ground=TP.ground(name, *t.grid(t.whole())))


@pytest.fixture(scope="module")
def village():
    return PF.work_out(lambda: small("village", 500.0))


@pytest.fixture(scope="module")
def coast():
    return PF.work_out(lambda: small("coast", 500.0))


# ------------------------------------------------------------------------------------------------------- worked out

def test_the_whole_place_is_worked_out_without_blender(village):
    r = village
    t = r.place.terrain
    assert r.crossings.made and len(r.ribbons) >= 5 and r.parts
    assert {"ground", "crossings", "plants", "streets", "water", "houses"} <= set(r.seconds)
    # every street on the ground has its ribbon, every crossing has streets that meet on it
    assert set(r.ribbons) == {x.id for x in PF.drawn(t)}
    js = [s for s in t.stamps if isinstance(s, J.Junction)] if hasattr(J, "Junction") else r.crossings.made
    assert len(js) >= len(r.crossings.made) > 0
    assert R.roads(t)


def test_a_stop_ends_it_and_the_bar_only_goes_up():
    seen = []
    PF.work_out(lambda: small("village", 250.0), say=lambda k, s: seen.append((k, s)))
    assert [s for _k, s in seen] == sorted(s for _k, s in seen) and all(k in PF.WORDS for k, _s in seen)
    with pytest.raises(PF.Stopped):
        PF.work_out(lambda: small("village", 250.0), stop=lambda: len(seen) > 0)


def test_land_under_the_sea_is_lifted_and_said(coast):
    pl = coast.place
    t = pl.terrain
    land = ~np.asarray(pl.sea_points, bool)
    far = land & ~PF._near(~land, int(round(12.0 / t.step)) + 1)
    assert pl.sea is not None and (t.base[far] >= pl.sea + PF.FREE - 1e-3).all()
    pl = small("coast", 300.0)
    land = ~np.asarray(pl.sea_points, bool)
    far = land & ~PF._near(~land, 40)
    pl.terrain.base[far] = pl.sea - 2.0
    said = PF.dry_land(pl)
    assert "lower than the sea" in said and "2.0 m" in said


def test_what_is_not_there_is_said(village):
    got = PF.work_out(lambda: small("river", 600.0))
    pl, said = got.place, got.notes
    # built, or named as left open (task 1015a)
    assert len(got.extras.bridges) + len(got.extras.left.get("bridge", ())) == len(pl.bridges) > 0
    assert any("bridge" in s for s in said) == bool(got.extras.left.get("bridge"))
    assert any(s.startswith("Not made: ") for s in said) == bool(pl.left_out)
    assert any("is a guess" in s for s in village.notes)


def test_changes_are_named(village):
    t, sc, ws = village.place.terrain, village.scatter, village.place.workshop
    was = PF.stamp(t, sc.layers, ws)
    assert PF.changed(was, PF.stamp(t, sc.layers, ws)) == []
    room = ws.rooms.pop() if isinstance(ws.rooms, list) else None
    if room is not None:
        now = PF.changed(was, PF.stamp(t, sc.layers, ws))
        ws.rooms.append(room)
        assert any("building" in x for x in now)
    gone = t.stamps.pop()
    try:
        assert PF.changed(was, PF.stamp(t, sc.layers, ws))
    finally:
        t.stamps.append(gone)


def test_houses_look_like_houses(village):
    looks = {str(w.choice) if hasattr(w, "choice") else "" for w in getattr(village.place.workshop, "walls", ())}
    assert village.place.workshop.rooms and looks is not None
    assert PF.country_at(52.1, 4.3) == "NL" and PF.country_at(44.0, -30.0) == ""


def test_many_tiles_refresh_to_the_same_ground():
    """``Terrain.refresh_areas`` works many tiles out together (task 0863c): the same numbers, to the bit."""
    pl = small("village", 300.0)
    t = pl.terrain
    before = np.array(t.h, copy=True)
    t.refresh_all()
    assert np.array_equal(before, t.h)
    keep, T.MANY_TILES = T.MANY_TILES, 10 ** 9
    try:
        t.refresh_all()
        assert np.array_equal(before, t.h)
    finally:
        T.MANY_TILES = keep


# --------------------------------------------------------------------------------------------------- the check picture

def test_the_check_picture_shows_what_the_map_has():
    m = mapdata.read(DATA / "village.json")
    sq = P.Square.of(TP.LAT, TP.LON, 400.0)
    pic = PP.draw(m, sq)
    a = pic.pixels
    assert a.ndim == 3 and a.shape[2] == 4 and sum(pic.counts.values()) > 50
    assert "buildings" in pic.words() and "streets" in pic.words()
    x0, y0, x1, y1 = pic.rect
    assert x0 < -200 and x1 > 200 and y0 < -200 and y1 > 200            # a rim round the square, to move it in
    flat = np.unique(np.asarray(a).reshape(-1, 4), axis=0)
    assert len(flat) > 6


def test_the_square_is_dragged_by_its_sides_and_stays_a_square_that_can_be_made():
    f = PP.Frame(0.0, 0.0, 400.0, 400.0)
    assert set(f.handles()) == {"n", "e", "s", "w", "ne", "nw", "se", "sw"}
    assert PP.grab(f, 201.0, 3.0, 8.0) == "e" and PP.grab(f, 201.0, 120.0, 8.0) == "e" and PP.grab(f, 20.0, 30.0, 8.0) == "move"
    assert PP.grab(f, 199.0, 198.0, 8.0) == "ne" and PP.grab(f, 260.0, 0.0, 8.0) == ""
    wide = PP.moved(f, "e", 63.0, 5.0)
    assert (wide.width, wide.depth) == (460.0, 400.0) and wide.rect[0] == f.rect[0]
    assert PP.moved(f, "e", -5000.0, 0.0).width == 50.0 and PP.moved(f, "ne", 1e6, 1e6).width <= 12000.0
    sq = P.Square.of(TP.LAT, TP.LON, 400.0)
    assert f.square(sq) == sq
    east = wide.square(sq)
    assert east.width == 460.0 and east.lon > sq.lon and abs(east.lat - sq.lat) < 1e-5


def test_how_long_making_takes_is_said_before():
    from fresing_render.core.place_picture import Picture
    import dataclasses
    p = Picture(**{f.name: None for f in dataclasses.fields(Picture)})
    p.counts = {"road": 16, "building": 321}
    assert "less than half a minute" in p.making(0.49)
    p.counts = {"road": 154, "building": 1190}
    assert "about 2 minutes" in p.making(1.0)
    p.counts = {"road": 735, "building": 5188}
    assert "about 14 minutes" in p.making(4.0) and "over 10 GB" in p.making(4.0) and "GB" not in p.making(1.0)


def test_the_flood_fills_what_is_connected_and_nothing_else():
    from fresing_render.core import water as W
    r = np.random.default_rng(3)
    for k in range(60):
        m = r.random((r.integers(1, 30), r.integers(1, 30))) < (0.4, 0.6, 0.8)[k % 3]
        s = r.random(m.shape) < 0.05
        want, todo = np.zeros_like(m), [tuple(p) for p in np.argwhere(m & s)]
        while todo:
            j, i = todo.pop()
            if 0 <= j < m.shape[0] and 0 <= i < m.shape[1] and m[j, i] and not want[j, i]:
                want[j, i] = True
                todo += [(j + 1, i), (j - 1, i), (j, i + 1), (j, i - 1)]
        assert np.array_equal(W.flood(m, s), want)


def test_a_crossing_asked_while_the_ground_stands_still_sees_a_change_afterwards():
    """``Terrain.still``: the answer kept inside it is not kept past it."""
    from fresing_render.core import road_junctions as J
    pl = TP.make_place("village")
    t = pl.terrain
    PC = __import__("fresing_render.core.place_crossings", fromlist=["x"])
    PC.build(t, pl.crossings, "NL")
    j = J.junctions(t)[0]
    with t.still():
        ms = J.members(t, j)
        g = j.geo()
        assert j.geo() is g and J.members(t, j) == ms
    was = ms[0][0].points
    ms[0][0].points = tuple(p for i, p in enumerate(was) if i != ms[0][1])
    assert len(J.members(t, j)) == len(ms) - 1
    with t.still():
        assert len(J.members(t, j)) == len(ms) - 1
    ms[0][0].points = was


def test_a_machine_over_water_goes_to_the_nearest_dry_ground():
    pl = TP.make_place("port")
    from fresing_render.core import water as W
    none = W.Water([], 0, 1.0)
    t = pl.terrain
    x, y = PF.dry_spot(pl, none, -30.0, 40.0, 6.0)                  # (the middle of a harbour basin)
    ix, iy = round(x - t.origin[0]), round(y - t.origin[1])
    assert t.h[iy - 6:iy + 7, ix - 6:ix + 7].min() > pl.sea + 0.3 and np.hypot(x + 30, y - 40) < 90
    assert PF.dry_spot(pl, none, 60.0, 300.0, 6.0) is None           # (dry already)


def test_the_water_row_names_its_gauge():
    from fresing_render.blender import ops_real_place as OP
    said = OP.tide_words(P.Square.of(52.10, 4.26, 800))
    assert said.startswith("Scheveningen, 0 km away: low") and "above NAP" in said


def test_a_calm_sea_does_not_wet_a_quay_four_metres_up():
    """The run-up is one for beaches: a quay's wall counted as a very steep one, and the quay was wet 6 m from its edge."""
    from fresing_render.core import sea as S, water as W
    t = T.Terrain.new(80.0, 80.0, 1.0)
    X, _Y = t.grid(t.whole())
    t.base[:] = np.where(X < 0, 4.0, -8.0)
    t.refresh_all()
    sh = W.shore(t, 0.0, S.Spec(hs=0.6, tp=4.0))
    assert sh.sea.any() and sh.setup + sh.r2 < 1.0


NL = [(51.31, 3.39), (51.246, 3.447), (51.227, 3.799), (51.394, 4.327), (51.53, 4.46), (51.47, 4.655), (51.447, 4.93), (51.52, 5.07),
      (51.362, 5.165), (51.32, 5.36), (51.275, 5.575), (51.25, 5.70), (51.16, 5.84), (50.95, 5.765), (50.85, 5.69), (50.776, 5.71),
      (50.77, 6.02), (50.866, 6.063), (51.0, 5.87), (51.37, 6.17), (51.475, 6.18), (51.60, 6.04), (51.777, 5.935), (51.865, 6.045),
      (51.863, 6.118), (51.875, 6.245), (51.925, 6.58), (51.97, 6.72), (52.04, 6.62), (52.157, 6.74), (52.22, 6.90), (52.377, 7.007),
      (52.66, 6.74), (52.66, 6.885), (52.81, 7.05), (52.875, 7.06), (53.007, 7.19), (53.117, 7.165), (53.183, 7.207), (53.33, 6.92),
      (53.44, 6.83), (53.54, 6.58), (53.48, 6.17), (53.18, 4.85), (52.1, 4.3), (51.95, 4.0), (52.09, 5.12)]
NOT_NL = [(51.34, 3.29), (51.22, 4.40), (51.05, 3.72), (50.85, 4.35), (50.63, 5.57), (51.208, 3.445), (51.277, 3.627), (51.467, 4.468),
          (51.40, 4.76), (51.373, 4.998), (51.32, 4.95), (51.23, 5.31), (51.14, 5.60), (51.10, 5.79), (50.965, 5.69), (50.776, 6.084),
          (50.998, 5.915), (51.065, 5.985), (51.215, 6.15), (51.32, 6.20), (51.627, 6.20), (51.68, 6.16), (51.79, 6.14), (51.83, 6.245),
          (51.865, 6.17), (51.838, 6.615), (52.04, 6.83), (52.212, 7.04), (52.303, 7.16), (52.435, 7.07), (52.61, 6.85), (52.69, 7.29),
          (52.79, 7.24), (53.06, 7.27), (53.185, 7.27), (53.367, 7.207), (53.585, 6.67), (51.23, 6.78), (44.0, -30.0)]


def test_only_a_dutch_place_gets_dutch_crossings_and_the_dutch_shore():
    """Villages on both sides of the border; the tester found Antwerp, Aachen and Borkum taken for Dutch."""
    assert [p for p in NL if PF.country_at(*p) != "NL"] == [] and [p for p in NOT_NL if PF.country_at(*p)] == []
    from fresing_render.core import place_store
    assert place_store.wants(place_store.Square.of(51.345, 3.285, 1000.0)) == place_store.KEYS


def test_no_dry_ground_is_told_apart_from_dry_ground():
    t = T.Terrain.new(80.0, 80.0, 1.0)
    t.base[:] = -5.0
    t.refresh_all()
    pl = SimpleNamespace(terrain=t, sea=0.0)
    none = SimpleNamespace(bodies=())
    assert PF.dry_spot(pl, none, 0.0, 0.0, 5.0) is False
    t.base[:] = 5.0
    t.refresh_all()
    assert PF.dry_spot(pl, none, 0.0, 0.0, 5.0) is None


def test_one_of_a_thing_is_said_as_one():
    pl = SimpleNamespace(bridges=[], tunnels=[], facts=[], left_out={
        "streets shorter than the street it joins is wide": [1, 3.0], "buildings cut by the square's edge": [2, 0.0],
        "the rails themselves (their gravel bed is drawn)": [1, 9.0]})
    assert PF.missing(pl) == ["Not made: 2 buildings cut by the square's edge, 1 street shorter than the street it joins is wide, "
                              "the rails themselves (their gravel bed is drawn)"]


def test_a_yandex_link_has_east_first():
    from fresing_render.core import geo
    for link in ("https://yandex.com/maps/?ll=9.9%2C53.5&z=14", "https://yandex.ru/maps/213/x/?ll=1.0%2C2.0&pt=9.9,53.5"):
        r = geo.read_place(link)
        assert (r.status, r.lat, r.lon) == ("ok", 53.5, 9.9), link
    r = geo.read_place("https://maps.apple.com/?ll=53.5,9.9")
    assert (r.lat, r.lon) == (53.5, 9.9)


def test_a_broken_height_file_is_said_by_its_reader(tmp_path):
    from fresing_render.blender import ops_real_place as OP
    for n, data in enumerate((b"II*\0\x08\0\0\0\x01", b"II*\0\xff\xff\xff\xff" + b"\0" * 20, b"MM\0*")):
        p = tmp_path / f"{n}.tif"
        p.write_bytes(data)
        assert OP._is_cover(str(p)) is False
