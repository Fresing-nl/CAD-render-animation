"""1020d – invented sites. No network or Blender."""
import json
from pathlib import Path

import pytest

from fresing_render.core import place_region as regions, plant_regions, rail_types, roads, road_look  # noqa: F401 - roads loads road_junctions first

SITES = {
    "NL": (52.22, 5.42), "BE": (50.91, 4.65), "DE": (51.1, 10.1), "DK": (55.7, 12.5),
    "NO": (59.93, 10.71), "SE": (59.3, 18.1), "GB": (52.8, -1.7), "IE": (53.3, -6.3),
    "FR": (47.4, 2.3), "ES": (40.4, -3.8), "PT": (38.8, -9.1), "IT": (41.9, 12.5),
    "PL": (52.2, 21.1), "US": (40.7, -74.0), "JP": (35.7, 139.7), "AU": (-33.8, 151.2),
}


@pytest.mark.parametrize("code", SITES)
def test_site(code):
    lat, lon = SITES[code]
    row = regions.region_at(lat, lon)
    assert row["country"] == row["profile"] == code
    assert row["confidence"] == "guess"
    assert row["driving_side"] == ("left" if code in ("GB", "IE", "JP", "AU") else "right")
    assert row["plant_region"] == plant_regions.region_at(lat, lon).region
    assert row["rail_country"] == (code if code in rail_types.COUNTRIES else "")
    assert row["rail_kinds"].keys() == dict(rail_types.COUNTRIES[""].types).keys()
    assert set(row["rail_kinds"].values()) <= rail_types.TYPES.keys()
    if code in road_look.COUNTRIES:
        road = road_look.country(code)
        assert row["markings"] == {"centre": road.line, "give_way": road.give}
        assert row["driving_side"] == road.drive


def test_neighbour():
    row = regions.for_country(" ca ")
    assert (row["country"], row["profile"], row["confidence"]) == ("CA", "US", "guess")
    assert "CA" in row["why"] and "US" in row["why"]
    assert regions.for_country("NZ")["profile"] == "AU"
    assert regions.for_country("ZZ")["profile"] == "default"
    assert regions.for_country("UK") == regions.for_country("GB")


def test_complete_tables():
    folder = Path(regions.__file__).with_name("place_regions")
    assert {p.stem for p in folder.glob("*.json")} == set(SITES) | {"default"}
    for code in [*SITES, ""]:
        row = regions.for_country(code)
        for key in ("driving_side", "markings", "sign_family", "lamp", "pole", "kerb", "paving", "fence",
                    "hedge", "bin", "bus_stop", "plant_region", "rail_kinds"):
            assert row[key] and row["sources"][key]
        assert type(row["overhead_power"]) is bool
        assert row["rail_country"] in rail_types.COUNTRIES
        table = json.loads((folder / (row["profile"] + ".json")).read_text())
        assert all(v["source"] for k, v in table.items() if k != "houses")
        start = 1
        for period in row["houses"]:
            assert period["source"] and start == period["first"] <= period["last"]
            for year in (start, period["last"]):
                selected = regions.for_country(code, year)
                assert selected["house_style"] == period["style"]
                assert selected["wanted"] == period["wanted"]
                if code and period["style"] == "plain":
                    assert selected["wanted"]
            start = period["last"] + 1
        assert start == 10000


@pytest.mark.parametrize("code,first,last,style", [
    ("NL", 1922, 1940, "nl_thirties"), ("GB", 1920, 1939, "gb_thirties"), ("IT", 1650, 1890, "it_old_town"),
])
def test_1018a_ranges(code, first, last, style):
    for year in (first, last):
        row = regions.for_country(code, year)
        assert row["house_style"] == style and not row["wanted"]
    for year in (first - 1, last + 1):
        assert regions.for_country(code, year)["house_style"] == "plain"


def test_changes_stay_local():
    before = regions.for_country("NL", 1933)
    changed = regions.for_country("NL", 1933)
    changed["markings"].clear()
    changed["houses"][0].clear()
    changed["rail_kinds"].clear()
    assert before == regions.for_country("nl", 1933)


@pytest.mark.parametrize("year", [0, -1, 10000, 1.2, True, "1933"])
def test_bad_year(year):
    with pytest.raises(ValueError, match="year"):
        regions.for_country("GB", year)


@pytest.mark.parametrize("lat,lon,code", [
    (54.58, -5.95, "GB"), (53.5, -8, "IE"), (41.15, -8.6, "PT"), (41.4, 2.1, "ES"),
    (60.4, 5.3, "NO"), (55.6, 13, "SE"), (56.1, 10.2, "DK"), (38.1, 13.4, "IT"),
    (43.1, 141.3, "JP"), (-42.9, 147.3, "AU"), (61.2, -149.9, "US"), (21.3, -157.8, "US"),
])
def test_islands_and_near_neighbours(lat, lon, code):
    assert regions.region_at(lat, lon)["country"] == code


def test_overrides_and_local_plants():
    from types import SimpleNamespace
    place = SimpleNamespace(lat=52.22, lon=5.42)
    row = regions.for_place(place, "gb", 1921)
    assert row["house_style"] == "gb_thirties"
    assert row["driving_side"] == "left"
    assert row["sources"]["country"] == "given"
    assert row["plant_region"] == plant_regions.region_at(place.lat, place.lon).region
    assert regions.region_at(35.7, -220.3) == regions.region_at(35.7, 139.7)


def test_no_profile():
    nearby = regions.region_at(47.3, 8.5)
    assert nearby["profile"] == "DE" and "neighbour" in nearby["why"]
    sea = regions.region_at(44, -30)
    assert sea["profile"] == "default" and sea["plant_region"] == ""
    assert regions.region_at(-90, 180)["profile"] == "default"
    with pytest.raises(ValueError):
        regions.region_at(float("nan"), 0)


def test_borrowing_does_not_reverse_traffic():
    for country, profile, side in (("KR", "JP", "right"), ("MT", "IT", "left"), ("NZ", "AU", "left"),
                                   ("CH", "DE", "right"), ("IN", "GB", "left"), ("BR", "US", "right")):
        row = regions.for_country(country)
        assert row["profile"] == profile and row["driving_side"] == side
        assert row["sources"]["driving_side"] == "guess"
    assert regions.for_country("AQ")["profile"] == "default"


def test_dated_fence():
    assert regions.for_country("GB", 1900)["fence"] == "iron"
    assert regions.for_country("GB", 1930)["fence"] == "low wall"
    assert regions.for_country("GB", 2000)["fence"] == "none"


def test_rail_gauges():
    for code, gauge in (("ES", 1.668), ("PT", 1.668), ("IE", 1.6), ("JP", 1.067)):
        tracks = regions.for_country(code)["rail_kinds"]
        assert rail_types.TYPES[tracks["main"]].gauge == gauge
        assert tracks["tram"] == ("jp_street" if code == "JP" else "tram_street")


def test_every_borrower_has_a_real_table():
    codes = [c for group in regions._NEIGHBOURS.values() for c in group.split()]
    assert len(codes) == len(set(codes))
    for code in codes:
        row = regions.for_country(code)
        assert row["profile"] in SITES
        assert row["profile"] in row["why"] and code in row["why"]
        assert row["sources"]["profile"] == "guess"


def test_plain_and_malformed_codes_cannot_choose_a_path():
    for code in ("", " ", None, "../NL", "DE/../GB"):
        assert regions.for_country(code)["profile"] == "default"


def test_fences_and_style_names_fit_1018a():
    for code in [*SITES, ""]:
        row = regions.for_country(code)
        for period in row["houses"]:
            assert period["style"] in ("nl_thirties", "it_old_town", "gb_thirties", "plain")
            assert period["fence"] in ("none", "hedge", "low wall", "wall", "iron", "timber", "mesh", "kerb")
            assert period["fence_source"]
