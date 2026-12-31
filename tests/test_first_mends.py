"""1020j – small controls from the twelve invented places in tasks/1020/REF-judged.md."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

from fresing_render.core import mapdata, place_fit, real_place, roads, scatter, terrain

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_test_places as maps  # noqa: E402


def make(m, step=1.0, side=120):
    data = mapdata.read(json.dumps(m.data()).encode())
    t = terrain.Terrain.new(side, side, step)
    return real_place.make(data, maps.LAT, maps.LON, side, step=step, ground=maps.ground("farmland", *t.grid(t.whole())))


def test_motorway_has_a_divider_but_its_single_lane_slip_does_not():
    m = maps.Map(1020)
    for y, what, lanes in ((0, "motorway", 2), (25, "motorway_link", 1)):
        m.street([(-70, y), (70, y)], what, lanes=lanes, oneway="yes")
    assert {(r.lanes, r.markings) for r in roads.roads(make(m).terrain)} == {(2, "edges_centre"), (1, "edges")}


def canal(width, bridge="yes", house=False):
    m = maps.Map(1020)
    m.way([(-100, 0), (100, 0)], waterway="canal", name="Cut", width=width)
    for a, b in ((-100, -40), (-40, 40), (40, 100)):
        tags = dict(bridge=bridge, layer=1) if a == -40 else {}
        m.street([(0, a), (0, b)], "unclassified", name="North Lane", **tags)
    if house:
        m.area(m.box(40, 40, 10, 10), building="house")
    return make(m, side=160)


@pytest.mark.parametrize("width", [14, 19.9, 20])
def test_mapped_span_survives_on_both_sides_of_the_width_cutoff(width):
    pl = canal(width)
    assert [b.over for b in pl.bridges] == ["Cut"]
    assert pl.bridges[0].name == "North Lane"
    assert pl.terrain.stamp("North Lane") in roads.roads(pl.terrain)
    assert len(roads.roads(pl.terrain)) == 2


def test_a_layer_alone_does_not_invent_a_small_bridge():
    assert not canal(14, bridge="no").bridges


@pytest.mark.parametrize("house", [False, True])
def test_guessed_building_heights_exclude_the_deck(house):
    pl = canal(20, house=house)
    assert any(f.piece == pl.bridges[0].id and f.source == "guess" for f in pl.facts)
    notes = [s for s in place_fit.missing(pl) if "height of" in s and "building" in s]
    if house:
        assert len(notes) == 1 and "1 building is" in notes[0]
    else:
        assert not notes


@pytest.mark.parametrize("crop", ["wheat", "maize"])
def test_a_named_crop_is_a_map_fact_even_if_the_ground_mix_is_approximate(crop):
    m = maps.Map(1020)
    m.area(m.box(0, 0, 70, 70), landuse="farmland", crop=crop)
    pl = make(m, side=100)
    assert any(f.what == "crop" and f.value == crop and f.source == "map" and f.thing for f in pl.facts)
    assert not any("does not say what grows" in f.words for f in pl.facts)
    m.area(m.box(45, 0, 10, 70), landuse="farmland")
    mixed = make(m, side=100)
    guesses = [f for f in mixed.facts if f.what == "ground" and f.source == "guess"]
    assert len(guesses) == 1 and guesses[0].words.startswith("1 field ")


@pytest.mark.parametrize("step", terrain.STEPS)
@pytest.mark.parametrize("offset", [0.0, 0.5])
def test_path_centre_keeps_its_surface_between_grid_lines(step, offset):
    m = maps.Map(1020)
    x = offset * step
    m.street([(x, -65), (x, 65)], "path", surface="sand")
    t = make(m, step=step).terrain
    sand = t.shares[next(i for i, s in enumerate(t.slots) if s.kind == "sand")]
    assert t._bilinear(sand, x, 0) > 0.99
    edge = t._bilinear(sand, x + max(0.6, step), 0)
    assert 0 < edge < 1
    assert t._bilinear(sand, x + 4 * step + 1, 0) == 0


def test_scatter_and_dense_tile_share_the_walk_drive_and_paving_outline():
    m = maps.Map(1020)
    m.street([(-70, 0), (70, 0)], "residential", sidewalk="both")
    m.street([(15, 8), (15, 40)], "service", service="driveway")
    m.street([(30, 8), (30, 40)], "footway")
    m.area(m.box(44, 24, 10, 20), amenity="parking", surface="asphalt")
    pl = make(m)
    t = pl.terrain
    grass = pl.scatter.layer("grass")
    # The ribbon ends beyond the painted part of the walk. Test its last 5 cm and the edges of the strips.
    edge = roads.roads(t)[0].edge
    x = np.array([10, 16.45, 30.85, 39.05, 54])
    y = np.array([edge - 0.05, 20, 20, 20, 20])
    assert np.array_equal(scatter.density_at(t, grass, x, y), [0, 0, 0, 0, 1])
    tile = t.tile_arrays(0, 0)
    # Dense grass is interpolated on the tile faces. All four vertices touching the walk must be bare.
    ch = tile["c_" + grass.channel].reshape(terrain.TILE + 1, -1)
    for a, b in zip(x[:-1], y[:-1]):
        i, j = int(a), int(b)
        assert not ch[j:j + 2, i:i + 2].any()
    assert ch[20, 54] == 1


def test_a_painted_path_through_woods_stays_clear_of_point_scatter_and_dense_grass():
    m = maps.Map(1020)
    m.area(m.box(0, 0, 100, 100), landuse="forest")
    m.street([(-48, -48), (48, 48)], "path", surface="sand")
    pl = make(m)
    t = pl.terrain
    x = np.linspace(-40, 40, 161)
    for lid in ("woods", "scrub", "grass"):
        ly = pl.scatter.layer(lid)
        assert not scatter.density_at(t, ly, x, x).any(), lid
        assert scatter.density_at(t, ly, x, x + 7).max() > 0


def test_finished_junction_clears_the_grass_between_its_arms():
    m = maps.Map(1020)
    m.street([(-65, 0), (0, 0), (65, 0)], "residential")
    m.street([(0, -65), (0, 0), (0, 65)], "residential")
    pl = make(m)
    t = pl.terrain
    grass = t.channels[pl.scatter.layer("grass").channel]
    before = grass.copy()
    ready = place_fit.work_out(lambda: pl, country="NL", region="")
    assert ready.crossings.made
    junction = next(s for s in t.stamps if s.KIND == "junction")
    x, y = t.grid(t.whole())
    paved = junction.keep(x, y) == 0
    assert (paved & (before > 0)).any()
    assert not grass[paved].any()
    assert grass[(x == 30) & (y == 30)].item() == 1
