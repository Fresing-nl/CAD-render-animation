"""1035j. Only invented land, through the real reader."""

SECS = 18      # until a run has recorded it (task 1022)
from dataclasses import replace
import json

import numpy as np
import pytest

from fresing_render.core import green_kinds as kinds, green_plan as green, mapdata, plant_sets, real_place, world_check
from tools import make_test_places as made


def make(draw, size=120):
    m = made.Map(1)
    draw(m)
    data = mapdata.read(json.dumps(m.data()).encode())
    return real_place.make(data, made.LAT, made.LON, size, grass=False), data


def plot(**tags):
    return make(lambda m: m.area(m.box(0, 0, 96, 80), **tags))


def test_recipes_and_shapes():
    assert len(kinds.LAND) >= 30 and len(kinds.PARKS) == 8
    for name in kinds.LAND:
        for layer in kinds.layers(name):
            assert sum(layer["mix"].values()) == pytest.approx(1)
            assert layer["count"] > 0 and 0 < layer["height"][0] <= layer["height"][1]
            for pid in layer["mix"]:
                assert plant_sets.plants()[pid].source


def test_seasons_and_map():
    pl, m = plot(natural="wood", species="Fagus sylvatica")
    seasons = []
    for month in (1, 4, 8, 10):
        patches = green.plan(pl, m, month=month)
        assert json.loads(json.dumps(patches, allow_nan=False)) == patches
        plants = green.expand(pl.terrain, patches, bounds=(-25, -25, 25, 25))
        trees = {p["id"]: p for p in plants if p["role"] == "trees"}
        assert trees and all(p["plant"] == "beech" for p in trees.values())
        seasons.append(trees)
    assert len({tuple(s) for s in seasons}) == 1
    key = next(iter(seasons[0]))
    assert len({tuple(s[key]["place"]) for s in seasons}) == 1
    assert [s[key]["season"] for s in seasons] == ["bare", "spring", "summer", "autumn"]


def test_park_styles_keep_paths_and_water_free():
    layouts = set()
    for style in kinds.PARKS:
        pl, data = plot(leisure="park", **{"garden:style": style})
        patches = green.plan(pl, data)
        layout = [(p["role"], p.get("plant"), len(p.get("runs", []))) for p in patches]
        layouts.add(tuple(layout))
        assert set(p["landscape"] for p in patches) == {style}
        plants = green.expand(pl.terrain, patches, bounds=(-50, -42, 50, 42), level="far")
        clear = [green.land.mask(pl.terrain, p) for p in patches if p["kind"] == "paint"]
        assert clear and plants
        xy = np.array([p["place"][:2] for p in plants])
        cells = green.P.Grid.of(pl.terrain).cell(*xy.T)
        assert not any(mask[cells].any() for mask in clear)
        if style == "cemetery":
            assert any(p["plant"] == "yew" for p in plants)
        if style == "french":
            assert {"pond", "path", "flowers", "hedge", "avenue"} <= {p["role"] for p in patches}
    assert len(layouts) == 8


def test_window_edits_and_lod():
    pl, m = plot(landuse="forest")
    rows = green.plan(pl, m)
    t = pl.terrain
    whole = (-24, -23, 24, 23)

    def points(box, **options):
        return {p["id"]: p for p in green.expand(t, rows, bounds=box, **options)}

    normal = points(whole)
    assert normal == points((-24, -23, 0, 23)) | points((0, -23, 24, 23))
    assert points(whole, level="far").keys() <= normal.keys() <= points(whole, level="near").keys()
    assert {p["role"] for p in normal.values()} >= {"young", "trees", "shrubs", "herbs", "dead"}
    a, b, c = list(normal)[:3]
    edits = {a: None, b: {"place": [4, 6]}, c: {"place": [1, 2, 8]}}
    result = points(whole, edits=edits)
    assert a not in result and result[b]["place"] == [4, 6, 0] and result[c]["place"] == [1, 2, 8]
    assert edits[b]["place"] == [4, 6]
    assert green.plan(pl, m, edits={p["id"]: None for p in rows}) == []
    assert green.plan(pl, mapdata.MapData(), edits={rows[0]["id"]: rows[0]}) == rows[:1]
    assert green.plan(pl, m, seed=3) != rows
    with pytest.raises(ValueError):
        green.plan(pl, m, month=13)


def test_edges_and_clearance():
    def draw(m):
        m.area(m.box(0, 0, 108, 108), natural="wood")
        m.way([(-50, 20), (50, 20)], waterway="ditch")
        m.way([(-50, -37), (50, -37)], barrier="hedge")
        m.way([(-50, -22), (50, -22)], barrier="wall")
        m.way([(-50, 0), (50, 0)], highway="footway")
        m.way([(-50, 35), (50, 35)], highway="residential", bridge="yes", width="8")
        m.area(m.box(-20, -10, 10, 10), building="yes")
        m.area(m.box(20, -10, 10, 10), natural="water")
    pl, m = make(draw)
    patches = green.plan(pl, m)
    assert {"wood_edge", "wall_foot", "ditch_foot", "hedge_foot", "reed_bed"} <= {p["role"] for p in patches}
    plants = green.expand(pl.terrain, patches, bounds=(-48, -45, 48, 47))
    assert plants and any(p["plant"] == "nettle" for p in plants)
    for p in plants:
        x, y, z = p["place"]
        assert abs(y) > .65 and abs(y-35) > 4
        assert abs(abs(x)-20) >= 5 or abs(y+10) >= 5


def test_heights_side_wind_and_calendar():
    pl, m = plot(natural="wood")
    x, y = pl.terrain.grid(pl.terrain.whole())
    line = np.broadcast_to(16*x, pl.terrain.shape)
    coast = np.broadcast_to(y < -20, pl.terrain.shape)
    rows = green.plan(pl, m, treeline=line, coast=coast)
    assert {"tundra", "alpine_meadow", "dwarf_shrubs", "coastal_wood"} <= {p["role"] for p in rows}
    pl.terrain.h[:] = .1*x*x+.4*y
    assert "river_wood" in [p["role"] for p in green.plan(pl, m)]
    pl.terrain.h[:] = .4*y
    assert "pine" in [p["role"] for p in green.plan(pl, m)]
    pl.lat = -44
    assert all(p["month"] == 7 for p in green.plan(pl, m, month=1))
    assert kinds.season("meadow", 8)[0] == "dry"
    assert kinds.season("poppy", 5)[2] and not kinds.season("poppy", 1)[2]
    assert kinds.season("yew", 1)[0] != "bare"
    assert kinds.choose("garden", {}, "", "JP", None)[0] == "japanese"
    assert kinds.choose("park", {}, "", "NL", 1974)[0] == "estate_1970"


def check_feet(pl, points, name):
    """Replace coarse scatter as the maker will. Keep all existing obstacles."""
    solids = [world_check.Piece(p["id"], "tree" if p["role"] in ("dead", "trees", "young") else "bush",
                                tuple(p["place"]), p["size"][2], radius=p["size"][0]/2) for p in points]
    findings = world_check.check(replace(pl, scatter=None), pieces=solids)
    assert not [(name, f.code, f.point, f.piece, f.other) for f in findings if f.code in
                ("street", "overlap", "roof", "water", "buried", "floating")
                and (f.piece.startswith("green/") or f.other.startswith("green/"))]


def test_twenty_invented_maps():
    for seed in range(20):
        rng = np.random.default_rng(seed)
        y = float(rng.uniform(-15, 15))
        def draw(m):
            m.area(m.box(0, 0, 85, 75), natural="wood")
            m.way([(-60, y), (60, y+5)], highway="residential", width="6")
            m.area(m.box(float(rng.uniform(-20, 20)), -27, 9, 8), natural="water")
            m.area(m.box(float(rng.uniform(-20, 20)), 27, 7, 8), building="yes")
        pl, data = make(draw)
        patches = green.plan(pl, data, seed=seed)
        points = green.expand(pl.terrain, patches, bounds=(-42, -38, 42, 38), level="far")
        assert len({p["id"] for p in points}) == len(points) > 50
        check_feet(pl, points, seed)


def test_ten_0863_maps_with_a_wood():
    import test_nasty_maps as nasty
    from fresing_render.core import water
    for name, (draw, ground) in nasty.MAPS.items():
        def wooded(m):
            draw(m)
            m.area(m.box(0, 0, 266, 266), natural="wood")
        raw = nasty.answer(wooded)
        source = mapdata.read(raw)
        pl = nasty.make(raw, ground)
        patches = green.plan(pl, source, waters=water.sync(pl.terrain))
        assert patches, name
        points = green.expand(pl.terrain, patches, bounds=(-50, -50, 50, 50), level="far")
        check_feet(pl, points, name)


def test_shape_follows_the_month_without_changing_shared_0818_plants():
    for pid, material, month in [("beech", "leaf_beech", 1), ("poppy", "petal_scarlet", 8)]:
        row = dict(plant=pid, role="trees" if pid == "beech" else "herbs", month=month, variant=0)
        dormant = green.shape(green._appearance(row, "normal"))
        assert material not in dormant.m and dormant.tris
        row["month"] = 5
        assert material in green.shape(green._appearance(row, "normal")).m
        assert material in plant_sets.shape(pid, 0, "LIGHT").m


def test_map_units_and_extra_keepouts():
    pl, m = plot(landuse="forest", height="50 ft", leaf_type="broadleaved")
    x, y = pl.terrain.grid(pl.terrain.whole())
    clear = np.broadcast_to(abs(x) < 6, pl.terrain.shape)
    patches = green.plan(pl, m, country="NL", region="taiga", excluded=clear)
    trees = [p for p in green.expand(pl.terrain, patches, bounds=(-24, -23, 24, 23)) if p["role"] == "trees"]
    assert trees and all(p["size"][2] == pytest.approx(15.24) and abs(p["place"][0]) > 5 for p in trees)
    assert all(plant_sets.plants()[p["plant"]].leaf == "broadleaved" for p in trees)
    with pytest.raises(ValueError):
        green.plan(pl, m, coast=np.zeros((4, 3)))


def test_all_recipes_on_the_same_map():
    pl, data = plot(natural="grassland")
    for name in kinds.LAND:
        data.of("land")[0].tags["green_kind"] = name
        patches = green.plan(pl, data, country="NL")
        points = green.expand(pl.terrain, patches, bounds=(-16, -16, 16, 16), level="far")
        assert points and {p["why"] for p in points} == {name}
        assert json.loads(json.dumps(points, allow_nan=False)) == points


def test_rows_clustering_and_gaps():
    pl, m = plot(landuse="forest", plantation="yes", direction="90")
    patches = green.plan(pl, m)
    plants = green.expand(pl.terrain, patches, bounds=(-48, -40, 48, 40), level="far")

    def xy(role):
        return np.asarray([p["place"][:2] for p in plants if p["role"] == role])

    canopy, young, snags = xy("trees"), xy("young"), xy("dead")
    assert len(canopy) > 180 and len(young) and len(snags)
    pitch = 10 / np.sqrt(5)
    centre = next(p["place"][1] for p in patches if p["role"] == "plantation")
    row = (canopy[:, 1]-centre)/pitch
    assert abs(row - np.rint(row)).max() <= .035

    def closest(others):
        return np.linalg.norm(others[:, None]-canopy[None, :], axis=2).min(axis=1)
    assert closest(young).max() <= 4 and closest(snags).min() > 4.8


def test_native_wetland_tags_and_plant_names():
    for value, name in (("bog", "moor"), ("saltmarsh", "salt_marsh"), ("mangrove", "mangrove")):
        pl, m = plot(natural="wetland", wetland=value)
        assert {p["landscape"] for p in green.plan(pl, m)} == {name}
    pl, m = plot(natural="wood", genus="Fagus")
    assert {p["landscape"] for p in green.plan(pl, m, region="rainforest")} == {"beech"}
