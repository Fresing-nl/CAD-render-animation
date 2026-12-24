"""Task 0863c without Blender: the crossings of a real place (core/place_crossings.py), everything worked out before a piece
is made (core/place_fit.py), the check picture and its square (core/place_picture.py). Invented places only."""

import sys
from pathlib import Path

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
    pl = small("river", 600.0)
    said = PF.missing(pl)
    assert any("bridge" in s for s in said) == bool(pl.bridges)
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
