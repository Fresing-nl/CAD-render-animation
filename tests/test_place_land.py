"""1020c – invented maps through the real reader and maker."""
import json
import math

import numpy as np
import pytest

from fresing_render.core import mapdata, place_land as land, real_place
from tools import make_test_places as made


def make(draw, size=160):
    m = made.Map(1)
    draw(m)
    data = mapdata.read(json.dumps(m.data()).encode())
    pl = real_place.make(data, made.LAT, made.LON, size, grass=False)
    return pl, data


def plot(**tags):
    return make(lambda m: m.area(m.box(0, 0, 108, 66), **tags))


def pieces(plan, role):
    return [p for p in plan if p["role"] == role]


def test_field_on_a_bearing_with_paired_tracks_and_a_free_turning_strip():
    pl, m = plot(landuse="farmland", crop="wheat", direction="90")
    plan = land.plan(pl, m, month=6)
    field, = pieces(plan, "field")
    assert field["source"] == "sure" and field["crop"] == "wheat"
    assert field["crop_source"] == "sure" and field["turn"] == 0
    assert pieces(plan, "headland")
    tracks = pieces(plan, "tramline")
    assert len(tracks) >= 4
    for a, b in zip(tracks[::2], tracks[1::2]):
        assert a["turn"] == b["turn"] == 0
        assert abs(b["place"][1] - a["place"][1]) == pytest.approx(1.8)
        assert 70 < a["size"][0] < 100
        assert a["source"] == "guess"
    assert json.loads(json.dumps(plan, allow_nan=False)) == plan


def test_season_country_seed_and_edits():
    pl, m = plot(landuse="farmland")
    plan = land.plan(pl, m, country="JP", seed=4)
    field, = pieces(plan, "field")
    assert field["crop"] == "rice" and field["crop_source"] == "guess"
    winter, = pieces(land.plan(pl, m, country="JP", month=1, seed=4), "field")
    assert winter["stage"] != field["stage"] and winter["id"] == field["id"]
    other, = pieces(land.plan(pl, m, country="NL"), "field")
    assert other["crop"] != field["crop"]
    a, b = pieces(plan, "tramline")[:2]
    edits = {a["id"]: None, b["id"]: {"place": [1, 2], "size": [5, 0.3, 0]}}
    again = land.plan(pl, m, country="JP", month=1, seed=4, edits=edits)
    by_id = {p["id"]: p for p in again}
    assert a["id"] not in by_id and by_id[b["id"]]["place"] == [1, 2, 0]
    assert by_id[b["id"]]["size"] == [5, 0.3, 0]


def test_real_hole_water_house_and_road_cut_through_the_field():
    def draw(m):
        outer = m.area(m.box(0, 0, 150, 100))
        hole = m.area(m.box(-40, 0, 18, 60))
        m.rel([(outer, "outer"), (hole, "inner")], landuse="farmland")
        m.area(m.box(38, 0, 14, 50), natural="water")
        m.area(m.box(0, 25, 16, 20), building="yes")
        m.way([(-90, 0), (90, 0)], highway="primary", width="10")
    pl, m = make(draw)
    plan = land.plan(pl, m)
    field, = pieces(plan, "field")
    cells = land.mask(pl.terrain, field)
    x, y = pl.terrain.grid(pl.terrain.whole())
    assert cells.sum() > 6000
    for cx, cy, w, h in [(-40, 0, 18, 60), (38, 0, 14, 50), (0, 25, 16, 20), (0, 0, 180, 10)]:
        assert not cells[(abs(x - cx) < w / 2) & (abs(y - cy) < h / 2)].any()
    assert pieces(plan, "tramline")
    for p in pieces(plan, "tramline"):
        px, py = p["place"][:2]
        cols = np.linspace(-0.5, 0.5, 100) * p["size"][0] + px
        assert cells[land.P.Grid.of(pl.terrain).cell(cols, py)].all()


def test_meadow_gate_fits_its_fence_and_opens_onto_worn_ground():
    from fresing_render.core import area_pieces
    pl, m = plot(landuse="meadow")
    plan = land.plan(pl, m)
    fences = pieces(plan, "fence")
    assert len(fences) == 4
    gate, = [f for f in fences if f["gates"]]
    for f in fences:
        area_pieces.Fence(**land.fence_settings(f)).check()
    a, b = np.array(land.fence_settings(gate)["points"])
    y, x = land.P.Grid.of(pl.terrain).cell(*((a+b)/2))
    assert land.mask(pl.terrain, pieces(plan, "worn_way")[0])[y, x]


@pytest.mark.parametrize("use,role", [("orchard", "fruit_tree"), ("vineyard", "vine_row")])
def test_rotated_rows_and_stable_names(use, role):
    pl, m = make(lambda m: m.area(m.box(0, 0, 112, 52, 0.41), landuse=use))
    a = land.plan(pl, m, seed=7)
    assert a == land.plan(pl, m, seed=7)
    rows = pieces(a, role)
    assert len(rows) >= 5 and len({p["id"] for p in a}) == len(a)
    for p in rows:
        assert p["turn"] == pytest.approx(0.41, abs=0.001)
        x, y = p["place"][:2]
        assert abs(x * math.cos(0.41) + y * math.sin(0.41)) < 56
        assert abs(y * math.cos(0.41) - x * math.sin(0.41)) < 26


def test_wood_has_separate_edges_a_ride_and_a_clearing():
    pl, m = plot(natural="wood", leaf_type="needleleaved")
    plan = land.plan(pl, m)
    masks = {r: land.mask(pl.terrain, pieces(plan, r)[0])
             for r in ("wood", "edge_shrubs", "edge_grass", "ride", "felled")}
    assert pieces(plan, "wood")[0]["plant"] == "douglas_fir"
    assert np.max(sum(masks.values())) == 1
    assert min(a.sum() for a in masks.values()) > 10
    assert masks["wood"].sum() > masks["edge_shrubs"].sum()
    assert land.plan(pl, m, seed=45) != plan


def test_heath_and_reed_only_on_the_bank():
    def draw(m):
        m.area(m.box(0, 0, 120, 110), natural="heath")
        m.area(m.box(0, 0, 56, 32), natural="water")
    pl, m = make(draw)
    a = land.plan(pl, m)
    assert pieces(a, "heath")[0]["plant"] == "heather"
    reed, = pieces(a, "reed")
    x, y = pl.terrain.grid(pl.terrain.whole())
    shore = np.maximum(abs(x)-28, abs(y)-16)[land.mask(pl.terrain, reed)]
    assert shore.min() >= 0 and shore.max() <= 5
    assert not pieces(land.plan(*plot(natural="heath")), "reed")


def test_one_boundary_per_pair_even_when_order_reverses():
    def draw(m):
        for x in (-48, 48):
            m.area(m.box(x, 0, 96, 100), landuse="farmland")
    pl, m = make(draw, 210)
    seen = set()
    for seed in range(12):
        result = land.plan(pl, m, seed=seed)
        edge, = [p for p in result if p["role"] in ("hedge", "ditch", "tree_row")]
        assert abs(edge["place"][0]) < 5
        seen.add(edge["role"])
        m.things.reverse()
        assert result == land.plan(pl, m, seed=seed)
    assert seen == {"hedge", "ditch", "tree_row"}


@pytest.mark.parametrize("tags,roles", [
    ({"leisure": "park"}, {"path", "park_tree"}),
    ({"leisure": "playground"}, {"playground", "shade_tree"}),
    ({"amenity": "school"}, {"schoolyard", "shade_tree", "court_line"}),
    ({"landuse": "allotments"}, {"bed", "garden_path"}),
    ({"amenity": "grave_yard"}, {"grave_plot", "avenue", "cemetery_tree"}),
])
def test_public_spaces(tags, roles):
    pl, m = plot(**tags)
    a = land.plan(pl, m)
    assert roles <= {p["role"] for p in a}
    assert len({p["id"] for p in a}) == len(a)
    for p in a:
        if p["kind"] == "plant":
            x, y = p["place"][:2]
            assert abs(x) < 54 and abs(y) < 33
            if p["role"] == "park_tree":
                assert p["size"][2] > 10
                path, = pieces(a, "path")
                assert not land.mask(pl.terrain, path)[land.P.Grid.of(pl.terrain).cell(x, y)]


def test_sports_field_lines_go_through_the_existing_mark_reader():
    from fresing_render.core import workshop_marks
    pl, m = plot(leisure="pitch", sport="soccer")
    records = pieces(land.plan(pl, m), "pitch_line")
    assert len(records) >= 5
    for p in records:
        mark = workshop_marks.Mark(land.mark_settings(p))
        assert mark.ok and not mark.bad and mark.look == "marking_white"
        assert all(abs(x) < 54 and abs(y) < 33 for x, y in mark.points)
    assert not pieces(land.plan(*plot(leisure="pitch", sport="baseball")), "pitch_line")


def test_parking_with_a_building_has_actual_bays_aisles_trees():
    from fresing_render.core import car_parks
    def draw(m):
        m.area(m.box(0, 0, 114, 78), amenity="parking")
        m.area(m.box(-45, 0, 20, 50), building="yes")
    pl, m = make(draw)
    p, = pieces(land.plan(pl, m), "car_park")
    park = car_parks.plan(land.parking_settings(p))
    assert park.bays and park.aisles and any(q[0] == "tree" for q in park.plants)
    assert p["place"][0] - p["size"][0]/2 > -35
    for tags in [dict(amenity="parking", parking="underground"), dict(amenity="parking", parking="multi-storey")]:
        assert not pieces(land.plan(*plot(**tags)), "car_park")


def test_unmarked_ground_depends_on_neighbours_and_never_overrides_an_explicit_use():
    def between(neighbour, centre):
        def draw(m):
            for x in (-52, 52):
                m.area(m.box(x, 0, 60, 90), landuse=neighbour)
            if centre:
                m.area(m.box(0, 0, 44, 90), landuse=centre)
        pl, m = make(draw)
        plan = land.plan(pl, m)
        return [p for p in plan if p["id"].startswith("land/gap/")]
    for what, role in (("farmland", "field"), ("forest", "wood")):
        gap = between(what, None)
        assert pieces(gap, role)
        assert all(p["source"] == "guess" and "neighbou" in p["why"] for p in gap)
        assert not between(what, "construction")


def test_no_land_in_holes_and_no_reeds_in_a_paved_yard():
    def draw(m):
        outer = m.area(m.box(0, 0, 150, 100))
        hole = m.area(m.box(-40, 0, 38, 60))
        m.rel([(outer, "outer"), (hole, "inner")], landuse="farmland")
        m.area(m.box(35, 0, 60, 80), landuse="industrial")
        m.area(m.box(35, 0, 30, 48), natural="water")
    a = land.plan(*make(draw))
    assert not any(p["id"].startswith("land/gap/") for p in a)
    assert not pieces(a, "reed")


@pytest.mark.parametrize("tags,wanted", [
    ({"leisure": "park"}, "bench"), ({"leisure": "pitch"}, "goal"),
    ({"landuse": "meadow"}, "trough"), ({"leisure": "playground"}, "swing")
])
def test_wanted_is_separate_from_pieces(tags, wanted):
    pl, m = plot(**tags)
    a = land.build(pl, source=m)
    dims, reason = a["wanted"][wanted]
    assert len(dims) == 3 and min(dims) > 0 and reason
    assert wanted in {q["kind"] for q in a["requests"]}
    assert not {p["kind"] for p in a["pieces"]}.intersection(a["wanted"])


def test_ten_nasty_maps_go_through_the_planner():
    import test_nasty_maps as nasty
    for name, (draw, _) in nasty.MAPS.items():
        pl = nasty.place(name)
        m = mapdata.read(nasty.answer(draw))
        before = pl.to_data()
        a = land.plan(pl, m)
        assert len({p["id"] for p in a}) == len(a), name
        json.dumps(a, allow_nan=False)
        assert before == pl.to_data(), name
        assert not nasty.map_faults.faults(pl), name


def test_moved_paint_and_original_are_independent():
    pl, m = plot(landuse="farmland", crop="maize")
    piece, = pieces(land.plan(pl, m), "field")
    a = land.mask(pl.terrain, piece)
    moved = piece | {"place": [piece["place"][0]+5, piece["place"][1]]}
    assert np.array_equal(land.mask(pl.terrain, moved), np.roll(a, 5, axis=1))
    turned = piece | {"turn": math.pi/2, "size": [40, 20, 0]}
    y, x = np.where(land.mask(pl.terrain, turned))
    assert np.ptp(x) == pytest.approx(20, abs=1) and np.ptp(y) == pytest.approx(40, abs=1)
    assert np.array_equal(land.mask(pl.terrain, piece), a)


def test_crop_changes_ground_and_direction_and_month_have_provenance():
    june = []
    for crop in ("maize", "potato", "wheat"):
        pl, m = plot(landuse="farmland", crop=crop, direction="35")
        field, = pieces(land.plan(pl, m, month=6), "field")
        assert field["turn"] == pytest.approx(math.radians(55))
        assert field["direction_source"] == "sure" and field["stage_source"] == "guess"
        june.append(field["shares"])
    assert len({tuple(sorted(x.items())) for x in june}) == 3
    with pytest.raises(ValueError):
        land.plan(pl, m, month=13)


def test_base_masks_replace_the_coarse_plants_even_in_a_ride_or_between_trees():
    from fresing_render.core import plant_sets, terrain
    for use in ("forest", "orchard", "vineyard", "park", "cemetery", "allotments", "heath"):
        pl, m = plot(landuse=use)
        a = land.plan(pl, m)
        patch, = [p for p in a if p.get("replace_scatter")]
        assert land.mask(pl.terrain, patch).sum() > 6500
        for p in a:
            if "plant" in p:
                assert p["plant"] in plant_sets.plants()
            if "shares" in p:
                assert set(p["shares"]) <= set(terrain.KINDS)
                assert sum(p["shares"].values()) == pytest.approx(1)


def test_mapped_play_surface_and_paths_win():
    def draw(m):
        m.area(m.box(0, 0, 90, 60), leisure="playground", surface="grass")
        m.way([(-50, 0), (50, 0)], highway="footway", width=3)
    pl, m = make(draw)
    a = land.plan(pl, m)
    patch, = pieces(a, "playground")
    assert patch["shares"] == {"grass": 1.0}
    assert not land.mask(pl.terrain, patch)[pl.terrain.shape[0]//2].any()


def test_full_edits_survive_when_the_map_stops_proposing_the_piece():
    pl, m = plot(landuse="orchard")
    tree = pieces(land.plan(pl, m), "fruit_tree")[0]
    moved = tree | {"place": [4, 5, 6], "turn": 1.5}
    edits = {tree["id"]: moved}
    a = land.plan(pl, mapdata.MapData(), edits=edits)
    assert a == [moved]
    a[0]["place"][0] = 9
    assert moved["place"] == [4, 5, 6]


def test_local_height_and_original_map_bytes():
    m = made.Map(1)
    m.area(m.box(0, 0, 60, 54), landuse="orchard")
    raw = json.dumps(m.data()).encode()
    pl = real_place.make(mapdata.read(raw), made.LAT, made.LON, 100, grass=False)
    t = pl.terrain
    x, y = t.grid(t.whole())
    t.base[:] = x*0.04 + y*0.09
    t.refresh_all()
    a = land.build(pl, source=raw)["pieces"]
    assert a == land.plan(pl, mapdata.read(raw))
    for p in a:
        x, y, z = p["place"]
        assert z == pytest.approx(x*0.04 + y*0.09)
