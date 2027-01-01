"""Task 0818a: which plants grow at a place – 40 places on earth and the region they should get, the poles, the date line and
the open sea; the mixes; what a map says; a layer in a region: places kept, neighbours never the same shape, patches,
heights given from outside. Pure Python.

    ~/venv/bin/python -m pytest -q tests/test_plant_regions_0818.py
"""
from __future__ import annotations

import json

import numpy as np
import pytest

from fresing_render.core import plant_regions as R
from fresing_render.core import plant_sets as PS
from fresing_render.core import scatter as S
from fresing_render.core import terrain as T

PLACES = [
    ("Rotterdam, Maasvlakte", 51.95, 4.02, "dunes"), ("Eemshaven", 53.44, 6.83, "dunes"), ("Esbjerg", 55.47, 8.43, "dunes"),
    ("Hamburg", 53.53, 9.95, "temperate"), ("Paris", 48.86, 2.35, "temperate"), ("New York", 40.67, -74.05, "temperate"),
    ("Seattle", 47.58, -122.35, "temperate"), ("Halifax", 44.65, -63.57, "temperate"), ("Oslo", 59.91, 10.75, "taiga"),
    ("Bergen", 60.39, 5.32, "taiga"), ("Fairbanks", 64.84, -147.72, "taiga"), ("Zermatt", 46.02, 7.75, "taiga"),
    ("Reykjavik", 64.15, -21.94, "tundra"), ("Lhasa", 29.65, 91.11, "tundra"), ("Genoa", 44.41, 8.92, "mediterranean"),
    ("Piraeus", 37.94, 23.63, "mediterranean"), ("Los Angeles, port", 33.74, -118.26, "mediterranean"),
    ("Cape Town", -33.91, 18.43, "mediterranean"), ("Taichung, port", 24.25, 120.52, "tropic_coast"),
    ("Kaohsiung, port", 22.60, 120.28, "tropic_coast"), ("Hong Kong", 22.33, 114.12, "tropic_coast"),
    ("Singapore", 1.26, 103.80, "tropic_coast"), ("Lagos", 6.43, 3.38, "tropic_coast"),
    ("Mombasa", -4.05, 39.65, "tropic_coast"), ("Santos", -23.96, -46.30, "tropic_coast"),
    ("Miami", 25.77, -80.17, "tropic_coast"), ("Honolulu", 21.31, -157.87, "tropic_coast"),
    ("Shanghai", 31.23, 121.47, "east_asia"), ("Busan", 35.10, 129.04, "east_asia"), ("Tokyo", 35.62, 139.79, "east_asia"),
    ("Dubai, Jebel Ali", 25.01, 55.06, "desert"), ("Jeddah", 21.48, 39.17, "desert"), ("Suez", 29.97, 32.55, "desert"),
    ("Phoenix", 33.45, -112.07, "desert_america"), ("Antofagasta", -23.65, -70.40, "desert_america"),
    ("Manaus", -3.10, -60.02, "rainforest"), ("Delhi", 28.61, 77.21, "monsoon"), ("Nairobi", -1.29, 36.82, "savanna"),
    ("Brasilia", -15.79, -47.88, "savanna"), ("Perth", -32.05, 115.74, "australia"),
    ("Alice Springs", -23.70, 133.88, "australia"), ("Denver", 39.74, -104.99, "steppe"), ("Odesa", 46.49, 30.74, "steppe"),
    ("Buenos Aires", -34.60, -58.37, "steppe"), ("Hollandse Kust, at sea", 52.60, 4.10, "dunes"),
    ("Klaipeda, port", 55.70, 21.13, "dunes"), ("Dongying", 37.60, 118.90, "east_asia"),
    ("Vladivostok, coast", 43.40, 132.00, "east_asia"), ("Kampala, Lake Victoria", 0.31, 32.58, "savanna"),
    ("Mwanza, Lake Victoria", -2.52, 32.90, "savanna"), ("Duluth, Lake Superior", 46.78, -92.10, "temperate"),
    ("Naha", 26.21, 127.67, "tropic_coast"), ("Djibouti", 11.60, 43.15, "desert"), ("Ankara", 39.93, 32.86, "steppe"),
    ("Ordos", 39.60, 109.80, "steppe"), ("Mexico City", 19.43, -99.13, "temperate"), ("Juneau", 58.30, -134.42, "taiga"),
    ("Taiwan Strait wind farm", 24.00, 119.95, "tropic_coast"),
]


@pytest.mark.parametrize("name,lat,lon,region", PLACES, ids=[p[0] for p in PLACES])
def test_a_place_gets_its_region(name, lat, lon, region):
    got = R.region_at(lat, lon)
    assert got.region == region, got
    assert R.REGIONS[region][0] in got.words


def test_the_poles_the_date_line_and_the_open_sea():
    assert R.region_at(-90, 0).region == "ice" and R.region_at(-90, 123.4).region == "ice"
    assert R.region_at(90, 0).region == "" and "Open sea" in R.region_at(90, 0).words
    for lat, lon in ((30, -40), (0, -140), (-50, 10)):
        p = R.region_at(lat, lon)
        assert p.region == "" and p.at_sea and "no plants" in p.words
    west, east = R.region_at(-18.1, 179.99), R.region_at(-18.1, -179.99)       # Fiji's sea, both sides of the line
    assert west.region == east.region == "tropic_coast" and abs(west.land_km - east.land_km) < 10
    assert R.region_at(51.95, 364.02) == R.region_at(51.95, 4.02) and R.region_at(0, 180) == R.region_at(0, -180)
    near = R.region_at(54.9, 2.2)                                              # the Dogger Bank: the nearest land says it
    assert near.at_sea and 100 < near.land_km < 300 and "km away" in near.words
    for lat, lon in ((90.01, 0), (-91, 0), ("north", 0), (0, None), (float("nan"), 0), (0, float("inf")),
                     (10 ** 400, 0), ("", "")):
        with pytest.raises(R.RegionError):
            R.region_at(lat, lon)


def test_the_file_is_small_and_whole():
    assert R.DATA.stat().st_size < 1_000_000
    d = R._data()
    assert len(d["ids"]) == len(d["names"]) == 847 and int(d["grid"].max()) == 847
    used = {R.base_region(int(e), int(b), R._REALMS[int(r)]) for e, b, r in zip(d["ids"], d["biomes"], d["realms"])}
    assert used == set(R.REGIONS) - {"dunes", "tropic_coast"} | {"tropic_coast"}
    named = [n for ids in R._NAMED.values() for n in ids]
    assert set(named) <= set(int(e) for e in d["ids"])
    twice = {n for n in named if named.count(n) > 1}
    assert not twice, f"named for two regions: {sorted(twice)}"
    text = (R.DATA.parents[2] / "tasks" / "0818" / "REGIONS.md").read_text(encoding="utf-8")
    assert text == R.table_text(), "write it again: tools/make_plant_regions.py --table"


def test_the_sets_fit_together():
    assert PS.problems() == []


def test_every_region_has_plants_for_every_place():
    for region in R.REGIONS:
        for place in ("", *R.PLACES):
            m = R.mix(region, place, "broadleaf")
            assert (m is None) == (region == "ice"), (region, place)
            if m:
                assert abs(sum(m.shares) - 1) < 1e-9 and list(m.shares) == sorted(m.shares, reverse=True)
                assert len(m.shapes) == sum(p.shapes for p in m.plants)
    assert R.mix("", "", "broadleaf") is None
    street, wood = R.mix("tropic_coast", "road", "broadleaf"), R.mix("tropic_coast", "wood", "broadleaf")
    assert street.key != wood.key and street.patch < wood.patch and R.mix("temperate", "yard").patch == 0
    for bad in (("mars", ""), ("taiga", "moon")):
        with pytest.raises(R.RegionError):
            R.mix(*bad)
    for own in ({"nothing": 1.0}, {"spruce": 1.0}, {"oak": -1.0}, {"oak": float("nan")}, {"oak": "much"}):
        with pytest.raises(R.RegionError):
            R.mix("temperate", "", "broadleaf", own)


# ------------------------------------------------------------------------------------------------- what a map says


@pytest.mark.parametrize("tags,cover,region,kind,plant,why", [
    ({"species": "Quercus robur"}, 10, "tropic_coast", "broadleaf", "oak", "species"),
    ({"species": "Betula pubescens"}, None, "tundra", "broadleaf", "mountain_birch", "species"),
    ({"genus": "Tilia"}, None, "temperate", "broadleaf", "lime", "genus"),
    ({"species": "Fagus sylvatica"}, None, "temperate", "broadleaf", "beech", "species"),
    ({"species": "Cocos nucifera L."}, None, "", "broadleaf", "coconut_palm", "species"),
    ({"genus": "Acacia"}, None, "australia", "broadleaf", "wattle", "genus"),       # one genus, two plants: the region's
    ({"genus": "Acacia"}, None, "savanna", "broadleaf", "umbrella_acacia", "genus"),
    ({"genus": "Acacia"}, None, "", "broadleaf", "umbrella_acacia", "genus"),
    ({"genus": "Bambusa"}, None, "monsoon", "broadleaf", "giant_bamboo", "genus"),
    ({"species": "Phoenix dactylifera"}, None, "desert", "broadleaf", "date_palm", "species"),
    ({"species": "Prosopis cineraria"}, 20, "", "broadleaf", "ghaf", "species"),
    ({"genus": "Betula"}, 10, "savanna", "broadleaf", "silver_birch", "genus"),
    ({"species": "Betula papyrifera"}, None, "taiga", "broadleaf", "silver_birch", "genus"),
    ({"genus": "Picea", "leaf_type": "broadleaved"}, None, "temperate", "conifer", "norway_spruce", "genus"),
    ({"species": "Nonsensia unknown", "leaf_type": "needleleaved"}, 10, "mediterranean", "conifer", "aleppo_pine",
     "leaf type"),
    ({"leaf_type": "needleleaved"}, 10, "", "conifer", None, "leaf type"),
    ({"leaf_type": "broadleaved", "leaf_cycle": "evergreen"}, None, "mediterranean", "broadleaf", "holm_oak", "leaf type"),
    ({"leaf_type": "mixed"}, None, "temperate", "broadleaf", None, "region"),
    ({"natural": "scrub"}, None, "temperate", "bush", None, "leaf type"),
    ({}, 95, "desert", "broadleaf", "red_mangrove", "cover"), ({}, 20, "taiga", "bush", None, "cover"),
    ({}, 90, "temperate", "grass", None, "cover"), ({}, 100, "tundra", "bush", None, "cover"),
    ({}, 80, "temperate", "", None, "cover"), ({}, 7, "temperate", "broadleaf", None, "region"),
    (None, None, "ice", "", None, "region"), ({"genus": 12, "species": ""}, "x", "taiga", "broadleaf", None, "region"),
])
def test_the_map_wins_over_the_region(tags, cover, region, kind, plant, why):
    got = R.pick(tags, cover, region)
    assert (got.kind, got.plant.id if got.plant else None, got.why) == (kind, plant, why)


# ---------------------------------------------------------------------------------------------- a layer in a region


def _wood(kind="broadleaf", size=400.0, region="", place="wood", layer=None):
    t = T.Terrain.new(size, size, 2.0)
    sc = S.Scatter()
    sc.add(t, S.Layer("a", kind, place=place, **(layer or {})))
    t.channels[sc.layers[0].channel][...] = 1.0
    t.touch()
    t.take_dirty()
    sc.set_region(t, region)
    sc.update(t)
    return t, sc


def _neighbours(p):
    """The nearest neighbour of each plant."""
    x, y = p["x"], p["y"]
    d = (x[:, None] - x[None]) ** 2 + (y[:, None] - y[None]) ** 2
    np.fill_diagonal(d, np.inf)
    return d.argmin(1)


@pytest.mark.parametrize("region", ["", "temperate", "tropic_coast", "savanna"])
def test_neighbours_never_share_a_shape(region):
    """In 1,000 trees: how often the nearest neighbour is the same shape at nearly the same turn and size."""
    _t, sc = _wood(region=region)
    p = {k: v[:1000] for k, v in sc.layer_points("a").items()}
    assert len(p["x"]) == 1000
    n = _neighbours(p)
    same = p["var"] == p["var"][n]
    turn = np.abs((p["yaw"] - p["yaw"][n] + np.pi) % (2 * np.pi) - np.pi) < np.radians(20)
    size = np.abs(p["scale"] / p["scale"][n] - 1) < 0.1
    assert not (same & turn & size).any()
    assert same.mean() == 0.0, f"{same.sum()} of 1,000 stand beside their own shape"
    assert 0.4 < (p["wide"] < 0).mean() < 0.6 and np.ptp(np.abs(p["wide"])) > 0.12 and np.ptp(p["age"]) > 0.7
    lean = np.degrees(np.arccos(np.clip(p["nz"], -1, 1)))
    assert 0.5 < np.median(lean) < 4 and lean.max() < 6


def test_a_row_and_a_thin_wood():
    """A row aslant never has one shape twice in a line; far apart the same shape may come back, turned and sized
    otherwise."""
    i, j = np.meshgrid(np.arange(24), np.arange(24), indexing="ij")
    for n, tile in ((4, 4), (5, 4), (6, 6), (9, 9), (12, 9)):
        no = S.shape_no(i, j, n)
        assert len(np.unique(no)) == tile and no.max() < n
        for a, b in ((1, 0), (0, 1), (1, 1), (1, 2), (2, 1)):
            assert not (no[a:, b:] == no[:24 - a, :24 - b]).any(), (n, a, b)
            assert not (no[a:, :24 - b] == no[:24 - a, b:]).any(), (n, a, -b)
    _t, sc = _wood(region="temperate", layer={"density": 0.3}, size=700.0)
    p = {k: v[:1000] for k, v in sc.layer_points("a").items()}
    n = _neighbours(p)
    turn = np.abs((p["yaw"] - p["yaw"][n] + np.pi) % (2 * np.pi) - np.pi) < np.radians(20)
    copy = (p["var"] == p["var"][n]) & turn & (np.abs(p["scale"] / p["scale"][n] - 1) < 0.1)
    assert copy.mean() <= 0.01


def test_a_region_without_conifers_shows_its_own_trees():
    m = R.mix("tropic_coast", "wood", "conifer")
    assert {p.id for p in m.plants} == {p.id for p in R.mix("tropic_coast", "wood", "broadleaf").plants} and m.kind == "conifer"
    _t, sc = _wood("conifer", region="tropic_coast")
    assert sc.count("a") > 100
    with pytest.raises(R.RegionError):
        R.mix("tropic_coast", "wood", "conifer", {"coconut_palm": 1.0})
    assert R.mix("temperate", None).key == R.mix("temperate", "").key


def test_a_region_keeps_every_place_and_older_projects_everything():
    t, sc = _wood()
    old = {k: v.copy() for k, v in sc.layer_points("a").items()}
    assert "region" not in sc.to_data() and sc.mix_of(sc.layers[0]) is None
    sc.layers[0].place = ""
    assert set(sc.to_data()["layers"][0]) & {"place", "mix"} == set()
    sc.layers[0].place = "wood"
    sc.set_region(t, "savanna")
    new = sc.layer_points("a")
    a, b = {(x, y) for x, y in zip(old["x"], old["y"])}, {(x, y) for x, y in zip(new["x"], new["y"])}
    assert len(a & b) > 0.95 * len(a)                           # (a wide acacia keeps further off a pad)
    again = S.Scatter.from_data(json.loads(json.dumps(sc.to_data())))
    assert again.region == "savanna" and again.layers[0].place == "wood"
    sc.set_region(t, "")
    back = sc.layer_points("a")
    assert all(np.array_equal(old[k], back[k]) for k in old)
    with pytest.raises(S.ScatterError):
        sc.set_region(t, "mars")
    sc.set_region(t, "ice")
    assert sc.count("a") == 0


def test_a_wood_has_patches_and_a_yard_none():
    def alike(place):
        _t, sc = _wood(region="temperate", place=place)
        p, m = sc.layer_points("a"), sc.mix_of(sc.layers[0])
        plant = np.searchsorted(np.array(m.firsts), p["var"], side="right") - 1
        share = np.bincount(plant, minlength=len(m.plants)) / len(plant)
        assert np.abs(share - np.array(m.shares)).max() < 0.13, share           # each kind keeps its share
        n = _neighbours(p)
        return (plant == plant[n]).mean() / (share ** 2).sum()
    assert alike("wood") > 1.6 and 0.85 < alike("yard") < 1.15


def test_heights_given_from_outside():
    t, sc = _wood(region="temperate")
    sc.heights = lambda x, y: np.where(x < 0, 8.0, np.where(x < 100, np.nan, 25.0))
    sc.update(t)
    p, m = sc.layer_points("a"), sc.mix_of(sc.layers[0])
    tall = p["tall"] * S.KINDS["broadleaf"].height
    assert np.allclose(tall[p["x"] < 0], 8.0) and np.allclose(tall[p["x"] >= 100], 25.0)
    free = tall[(p["x"] >= 0) & (p["x"] < 100)]
    assert np.ptp(free) > 5 and free.min() >= min(q.tall[0] for q in m.plants) - 1e-9
    for odd in (0.0, -3.0, float("inf")):
        sc.heights = lambda x, y, v=odd: np.full(np.shape(x), v)
        sc.update(t)
        assert np.ptp(sc.layer_points("a")["tall"]) > 0.3
    # a tree made taller keeps its crown off the pad all the same
    t.add_stamp(T.Pad(rect=(-60.0, -60.0, 60.0, 60.0), id="pad"))
    for region, high in (("temperate", 25.0), ("savanna", 25.0), ("", 40.0)):
        sc.set_region(t, region)
        sc.heights = lambda x, y, v=high: v
        sc.update(t)
        p, m = sc.layer_points("a"), sc.mix_of(sc.layers[0])
        off = np.hypot(np.maximum(np.abs(p["x"]) - 60.0, 0), np.maximum(np.abs(p["y"]) - 60.0, 0))
        if m:
            plant = np.searchsorted(np.array(m.firsts), p["var"], side="right") - 1
            crown = np.array([q.spread for q in m.plants])[plant] * p["scale"]
        else:
            crown = 5.6 * p["scale"]
        assert len(off) > 100 and (off - crown).min() > -0.3, region

    def fails(x, y):
        raise OSError("no map")
    want = None
    for odd in (fails, lambda x, y: np.zeros(3) + 9, lambda x, y: np.ones((len(x), 1)), lambda x, y: "tall", None):
        sc.heights = odd                                               # the region's own heights: the plants never go
        sc.update(t)
        got = sc.layer_points("a")["scale"]
        want = got if want is None else want
        assert np.array_equal(got, want)
    sc.heights = lambda x, y: 500.0
    sc.update(t)
    assert sc.layer_points("a")["scale"].max() <= S.TALL_MOST


def test_odd_layers_are_refused_in_words_and_newer_plants_left_out():
    for own in ({"place": "moon"}, {"place": 3}, {"mix": [1]}, {"mix": {"oak": -1.0}}, {"mix": {"oak": float("nan")}}):
        with pytest.raises(S.ScatterError):
            S.Layer("a", "broadleaf", **own)
    _t, sc = _wood(region="temperate", layer={"mix": {"a_plant_of_tomorrow": 1.0}})
    assert {p.id for p in sc.mix_of(sc.layers[0]).plants} == {p.id for p in R.mix("temperate", "", "broadleaf").plants}
    _t, sc = _wood(region="temperate", layer={"mix": {"baobab": 1.0, "a_plant_of_tomorrow": 1.0}})
    assert {p.id for p in sc.mix_of(sc.layers[0]).plants} == {"baobab"}
    _t, sc = _wood(region="temperate", layer={"mix": {"oak": np.float32(1)}})
    assert json.loads(json.dumps(sc.to_data()))["layers"][0]["mix"] == {"oak": 1.0}
    for own in ({"oak": 0.0}, {"a_plant_of_tomorrow": 1.0}):
        _t, sc = _wood(region="ice", layer={"mix": own})
        assert sc.count("a") == 0
    d = sc.to_data()
    d["layers"][0]["place"], d["region"] = "roof garden", "moon"             # what only a newer app knows
    again = S.Scatter.from_data(d)
    assert again.layers[0].place == "" and again.mix_of(again.layers[0]) is None


# ------------------------------------------------------------------------------------------ task 0818b: cold and temperate


NEW = ("taiga", "temperate", "dunes", "mediterranean", "east_asia", "tundra")


@pytest.mark.parametrize("region", NEW)
def test_the_cold_and_temperate_regions_have_their_own_plants(region):
    """No tree of 0814's Dutch set but its alder stands in for another kind, and a wood is no single kind of tree."""
    old = {"oak", "birch", "spruce", "scots_pine"}
    for kind in ("broadleaf", "conifer", "bush", "grass"):
        for place in ("", "wood", "road", "yard", "shore", "wet"):
            assert not {p.id for p in R.mix(region, place, kind).plants} & old, (kind, place)
    trees = {p.id for k in ("broadleaf", "conifer") for p in R.mix(region, "wood", k).plants}
    assert len(trees) >= (3 if region == "tundra" else 4)


def test_what_grows_in_norway_and_in_the_netherlands():
    def ids(region, place, kind):
        return {p.id for p in R.mix(region, place, kind).plants}
    assert {"norway_spruce", "forest_pine"} <= ids("taiga", "wood", "conifer")
    assert {"silver_birch", "aspen", "rowan"} <= ids("taiga", "wood", "broadleaf")
    assert "lime" in ids("temperate", "road", "broadleaf") and "elm" in ids("dunes", "road", "broadleaf")
    assert "pollard_willow" in ids("temperate", "wet", "broadleaf") & ids("dunes", "wet", "broadleaf")
    assert ids("dunes", "shore", "grass") == {"marram"} and "sea_buckthorn" in ids("dunes", "shore", "bush")


def test_wind_bent_trees_all_lean_the_same_way():
    _t, sc = _wood("conifer", region="dunes", layer={"mix": {"wind_pine": 1.0}})
    p = sc.layer_points("a")
    assert len(p["x"]) > 20 and (p["wide"] < 0).any() and (p["wide"] > 0).any()
    lean = p["yaw"] + np.where(p["wide"] < 0, np.pi, 0.0)            # (a mirrored one leans to its own -x)
    assert np.abs((lean - S.WIND_FROM + np.pi) % (2 * np.pi) - np.pi).max() < 0.5
    _t, sc = _wood(region="dunes", layer={"mix": {"silver_birch": 1.0}})
    assert np.ptp(sc.layer_points("a")["yaw"]) > 5.0                 # every other kind stands any way


# ------------------------------------------------------------------------------------ task 0818c: warm, dry and tropical


WARM = {"tropic_coast": {"coconut_palm", "casuarina", "sea_grape", "red_mangrove"},
        "rainforest": {"kapok", "meranti", "fan_palm", "banana", "tree_fern"},
        "monsoon": {"rain_tree", "teak", "giant_bamboo", "sugar_palm"},
        "savanna": {"umbrella_acacia", "baobab", "dry_grass"},
        "desert": {"date_palm", "tamarisk", "ghaf", "thorn_bush"},
        "desert_america": {"saguaro", "agave", "palo_verde"},
        "australia": {"river_red_gum", "ghost_gum", "wattle", "spinifex"},
        "steppe": {"cottonwood", "prairie_grass", "sagebrush"}}         # what the brief asks for at least


@pytest.mark.parametrize("region", WARM)
def test_the_warm_regions_have_their_own_plants(region):
    every = set()
    for kind in ("broadleaf", "conifer", "bush", "grass"):
        for place in ("", "wood", "road", "yard", "shore", "wet"):
            here = {p.id for p in R.mix(region, place, kind).plants}
            assert not here & {"oak", "birch", "alder", "spruce", "scots_pine", "hawthorn", "dogwood"}, (kind, place)
            every |= here
    assert WARM[region] <= every, WARM[region] - every


def test_a_mangrove_stands_in_shallow_water_and_a_palm_beside_it():
    from fresing_render.core import water as W
    t = T.Terrain.new(160.0, 160.0, 1.0)
    x0, y0, x1, y1 = t.rect
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    ring = tuple((cx + 55 * np.cos(a), cy + 55 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 24, endpoint=False))
    W.add_body(t, W.Pond(outline=ring, level=-0.3, depth=1.6, bank=8.0))
    W.sync(t)
    pond = t.stamps[-1]
    got = {}
    for pid in ("red_mangrove", "coconut_palm"):
        sc = S.Scatter()
        sc.add(t, S.Layer("a", "broadleaf", mix={pid: 1.0}))
        t.channels[sc.layers[0].channel][...] = 1.0
        t.touch()
        t.take_dirty()
        sc.update(t)
        p = sc.layer_points("a")
        got[pid] = pond.level - t.height(p["x"], p["y"])[np.hypot(p["x"] - cx, p["y"] - cy) < 55]      # m of water there
    wet = got["red_mangrove"]
    assert (wet > 0.1).sum() >= 3 and wet.max() < 0.7 + 0.15            # in the shallow edge, not in the deep middle
    assert not (got["coconut_palm"] > 0).any()
