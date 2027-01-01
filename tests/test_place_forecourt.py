"""1035f, invented plots only."""

SECS = 3  # until a run has recorded it (task 1022)

import json
import math
import random
import runpy
from pathlib import Path

import pytest
from manifold3d import CrossSection, FillRule

from fresing_render.core import place_forecourt as fc
from fresing_render.core import world_check


def rect(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def lot(**kw):
    return dict(
        {
            "id": "lot",
            "plot": rect(0, 0, 22, 25),
            "street": [(0, 0), (22, 0)],
            "building": rect(5, 10, 12, 10),
            "door": (8, 10),
            "garage": (14, 10),
        },
        **kw,
    )


def test_front_door_and_garage():
    out = fc.build(lot(level=0.5), country="NL")
    assert not out["left_out"]
    kinds = {p["kind"] for p in out["pieces"]}
    assert {"drive", "walk", "drain", "kerb", "gutter", "mat", "ramp", "downpipe", "cellar", "margin"} <= kinds
    assert {e["level"] for e in out["ends"]} == {0, 0.5}


EXAMPLES = runpy.run_path(str(Path(__file__).parents[1] / "tasks" / "1035" / "f" / "plots.py"))["LOTS"]


def region(rings):
    return CrossSection(rings, FillRule.EvenOdd)


def pieces(out):
    return {p["id"]: p for p in out["pieces"]}


@pytest.mark.parametrize("country,row", EXAMPLES, ids=[r["id"] for _, r in EXAMPLES])
def test_examples(country, row):
    out = fc.build(row, country=country)
    assert not out["left_out"]
    assert len(pieces(out)) == len(out["pieces"])
    assert json.dumps(out, allow_nan=False)
    assert any(math.dist(e["line"][-1][:2], row["door"]) < 0.001 for e in out["ends"])
    allowed = region([row["plot"]]) - region([row["building"]])
    for ring in row.get("blocked", []):
        allowed -= region([ring])
    base = CrossSection()
    furniture = CrossSection()
    for piece in out["pieces"]:
        area = region(piece["rings"])
        assert (area - allowed).area() < 1e-6
        m = piece["mesh"]
        assert len(m["materials"]) == len(m["faces"]) > 0
        assert set(m["materials"]) <= fc.FINISH.keys()
        assert all(0 <= idx < len(m["verts"]) for f in m["faces"] for idx in f)
        if "line" in piece or piece["kind"] in {
            "apron",
            "playground",
            "farmyard",
            "forecourt",
            "drop_off",
            "delivery",
            "square",
            "filling",
            "margin",
            "drain",
        }:
            assert (area ^ base).area() < 1e-6
            base += area
        if piece["kind"] in {"island", "bins", "pump", "bike", "cellar", "downpipe", "bay"}:
            assert (area ^ furniture).area() < 1e-6
            furniture += area
    for turn in out["turns"]:
        clear = CrossSection.circle(12, 48).translate(turn["centre"])
        assert (clear ^ furniture).area() < 1e-6
        assert (clear - base).area() < 1e-6
    assert len(out["turns"]) == len(row.get("docks", []))


@pytest.mark.parametrize("seed", range(20))
def test_twenty_maps(seed):
    rng = random.Random(seed)
    t = rng.uniform(-math.pi, math.pi)
    c, s = math.cos(t), math.sin(t)

    def xy(x, y):
        return (35 + x * c - y * s, -18 + x * s + y * c)

    def ring(poly):
        return [xy(*p) for p in poly]

    wet = ring(rect(rng.uniform(9, 10), rng.uniform(1, 6), 2, 3))
    row = lot(
        plot=ring(rect(0, 0, 22, 25)),
        building=ring(rect(5, 10, 12, 10)),
        street=ring([(0, 0), (22, 0)])[:: rng.choice([-1, 1])],
        blocked=[wet],
        door=xy(8, 10),
        garage=xy(14, 10),
    )
    country = rng.choice(["NL", "JP", "DE", "US", "GB"])
    out = fc.build(row, seed=seed, country=country)
    assert not out["left_out"]
    assert out == fc.build(row, seed=seed, country=country)
    solid = [
        world_check.Piece("road", "road", line=((*xy(0, -3), 0), (*xy(22, -3), 0)), width=6),
        world_check.Piece("water", "water", (0, 0, 0.2), outline=wet),
        world_check.Piece("house", "building", (*xy(11, 15), 0), height=4, outline=row["building"]),
    ]
    for p in out["pieces"]:
        area = region(p["rings"])
        assert (area ^ region([wet])).area() < 1e-6
        assert (area - region([row["plot"]])).area() < 1e-6
        if p["kind"] in ("downpipe", "cellar", "wing", "drive", "walk"):
            for i, part in enumerate(area.decompose()):
                outline, *holes = [r.tolist() for r in part.to_polygons()]
                x, y, u, v = part.bounds()
                solid.append(
                    world_check.Piece(
                        p["id"] + str(i),
                        "surface" if "line" in p else "fixture",
                        ((x + u) / 2, (y + v) / 2, 0),
                        height=0.1,
                        outline=outline,
                        holes=holes,
                    )
                )
    assert not [f for f in world_check.check(pieces=solid) if f.severity == "wrong"]


def test_edits_outlive_remake_and_road_levels_match():
    way = {"id": "src", "line": [(14, 10), (14, 0)], "tags": {"surface": "sand", "width": "3.1 m"}}
    row = lot(drives=[way], level=0.55, street_z=0.1)
    original = fc.build(row, country="NL")
    name = "lot/map/src"
    p = pieces(original)[name]
    assert p["surface"] == "sand" and not p["guess"] and p["width"] == 3.1
    assert "lot/garage" not in pieces(original)
    edits = {
        name: {"surface": "asphalt", "width": 3.3},
        "lot/mat": {"delete": True},
        "lot/cellar": {"move": (0.3, 0)},
    }
    out = fc.build(row, country="NL", edits=edits)
    assert out == fc.build(json.loads(json.dumps(row)), country="NL", edits=edits)
    assert "lot/mat" not in pieces(out)
    assert pieces(out)["lot/cellar"]["rings"][0][0][0] == pytest.approx(
        pieces(original)["lot/cellar"]["rings"][0][0][0] + 0.3
    )
    assert p["surface"] == "sand"
    assert pieces(out)[name]["surface"] == "asphalt"
    ends = [e for e in out["ends"] if e["id"] == name]
    assert [e["level"] for e in ends] == [0.1, 0.55]
    assert [e["direction"] for e in ends] == [(0, -1), (0, 1)]
    assert all(e["cross_fall"] == 0 and e["width"] == 3.3 and e["surface"] == "asphalt" for e in ends)
    removed = fc.build(row, edits={name: {"delete": True}})
    assert all(p["kind"] != "drive" for p in removed["pieces"])


def test_soft_changes_of_grade():
    for rise in (1.1, -1.1):
        m = pieces(fc.build(lot(level=rise)))["lot/garage"]["mesh"]
        slopes = []
        for f in m["faces"]:
            vertices = [m["verts"][i] for i in f]
            low = min(vertices, key=lambda p: p[1])
            high = max(vertices, key=lambda p: p[1])
            slopes.append((high[2] - low[2]) / (high[1] - low[1]))
        assert 0.135 < max(map(abs, slopes)) <= 0.15
        assert max(abs(a - b) for a, b in zip([0] + slopes, slopes + [0])) < 0.04
    steep = fc.build(lot(level=2))
    assert steep["left_out"] and "lot/garage" not in pieces(steep)
    assert "lot/door" in pieces(steep)


def test_grade_obstacle_and_user_cannot_push_a_truck_into_water():
    country, row = EXAMPLES[11]
    key = row["id"] + "/dock/0"
    for barrier in [rect(22, 4, 1, 1), rect(12, 13, 2, 2)]:
        out = fc.build(dict(row, blocked=[barrier]), country=country)
        assert not out["turns"] and any(p["id"] == key for p in out["left_out"])
    out = fc.build(row, edits={key: {"move": (-21, 0)}})
    assert not out["turns"] and out["left_out"]


def test_walk_round_a_pond():
    out = fc.build(lot(blocked=[rect(7, 3, 2, 3)]))
    assert len(pieces(out)["lot/door"]["line"]) > 2
    assert not out["left_out"]
    shut = fc.build(lot(blocked=[rect(0, 4, 22, 1)]))
    assert not shut["ends"] and len(shut["left_out"]) >= 2


def test_details_and_sources():
    out = [fc.build(lot(), country="NL", detail=d) for d in ("near", "normal", "far")]
    n, m, f = [sum(len(p["mesh"]["faces"]) for p in plan["pieces"]) for plan in out]
    assert n > m > f > 0
    assert out[0]["ends"] == out[1]["ends"] == out[2]["ends"]
    assert {m["kind"] for m in out[0]["marks"]} == {"oil", "moss"}
    assert "burnt" in pieces(out[0])["lot/garage"]["mesh"]["materials"]
    assert pieces(out[1])["lot/garage"]["surface"] == "clinker"
    assert pieces(fc.build(lot(), country="US"))["lot/garage"]["width"] == 5.6
    row = lot(year=1935)
    del row["garage"]
    assert all(p["kind"] != "drive" for p in fc.build(row, country="NL")["pieces"])


def test_0863a_bad_map_outlines():
    import test_nasty_maps as nasty

    m = nasty.made._new(1)
    nasty.houses(m)
    nodes = list(m.nodes)
    seen = 0
    for ids, tags in m.ways:
        if not tags.get("building") or ids[0] != ids[-1]:
            continue
        ring = [nodes[i - 1] for i in ids[:-1]]
        a, b, c, d = region([ring]).bounds()
        poly = [(x - a + 5, y - b + 7) for x, y in ring]
        row = {
            "id": str(seen),
            "tags": tags,
            "building": poly,
            "plot": rect(0, 0, c - a + 10, d - b + 12),
            "street": [(0, 0), (c - a + 10, 0)],
        }
        out = fc.build(row)
        assert json.dumps(out, allow_nan=False)
        for p in out["pieces"]:
            assert (region(p["rings"]) ^ region([poly])).area() < 1e-6
        seen += 1
    assert seen >= 30


def test_mapped_diagonal_is_cut_to_wall_and_street():
    way = {"id": "way/90", "line": [(11, 0), (14, 10)], "tags": {"surface": "concrete:plates"}}
    out = fc.build(lot(drives=[way]), country="NL")
    assert not out["left_out"]
    p = pieces(out)["lot/map/way/90"]
    assert p["surface"] == "slabs" and p["guesses"] == ["width"]
    assert min(y for ring in p["rings"] for x, y in ring) == pytest.approx(0)
    assert max(y for ring in p["rings"] for x, y in ring) == pytest.approx(10)
    assert "lot/garage" not in pieces(out)


def test_delete_apron_removes_dependants():
    country, row = EXAMPLES[10]
    out = fc.build(row, country=country, edits={"Freight/yard": {"delete": True}})
    assert not out["turns"]
    assert not {"island", "bay", "truck", "bike", "bins"} & {p["kind"] for p in out["pieces"]}


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1e29])
def test_bad_points_are_reported(bad):
    out = fc.build(lot(door=(bad, 10)))
    assert out["left_out"] and not out["pieces"]
    assert json.dumps(out, allow_nan=False)


def test_dock_keys_survive_reordering():
    country, freight = EXAMPLES[10]
    lot1 = dict(freight, dock_ids=["north", "south"])
    lot2 = dict(freight, dock_ids=["south", "north"], docks=freight["docks"][::-1])
    for row in (lot1, lot2):
        out = fc.build(row, country=country, edits={"Freight/dock/south": {"delete": True}})
        assert not out["left_out"]
        assert [p["centre"] for p in out["turns"]] == [(21, 19.5)]
        assert "Freight/dock/north" in pieces(out)


def test_shop_keeps_the_rear_shutter_clear():
    country, row = EXAMPLES[16]
    out = fc.build(row, country=country)
    unloading = region([rect(18, 20, 7, 7)])
    assert "Store/service" in pieces(out)
    for p in out["pieces"]:
        if p["kind"] in {"bay", "island", "bins", "bike"}:
            assert (unloading ^ region(p["rings"])).area() < 1e-6
    fixtures = [region(p["rings"]) for p in out["pieces"] if p["kind"] in {"bins", "island", "bike"}]
    for p in out["pieces"]:
        if p["kind"] == "bay":
            a, b, _, _ = region(p["rings"]).bounds()
            aisle = region([rect(a, b + 5, 2.5, 5)])
            assert all((aisle ^ item).area() < 1e-6 for item in fixtures)


def test_recesses_are_open_through_the_paving():
    p = pieces(fc.build(lot(surface="gravel"), country="US", detail="near"))
    for lining, grate in [("lot/wall", "lot/cellar"), ("lot/garage", "lot/garage/drain")]:
        assert (region(p[lining]["rings"]) ^ region(p[grate]["rings"])).area() < 1e-6


def test_local_frontages_respect_space_map_and_user():
    assert len(fc.FRONTAGES) == 12
    for country, (finish, width, fittings) in fc.FRONTAGES.items():
        plan = fc.build(lot(), country=country)
        assert not plan["left_out"]
        by_id = pieces(plan)
        assert by_id["lot/garage"]["surface"] == finish
        assert by_id["lot/garage"]["width"] == (5.6 if country == "US" else width)
        assert "lot/letterbox" in by_id
        for p in plan["pieces"]:
            if p["kind"] in fittings.split() and p["kind"] != "carport":
                assert (region(p["rings"]) ^ region(by_id["lot/garage"]["rings"])).area() < 1e-6
        edits = {"lot/letterbox": {"delete": True}, "lot/garage": {"surface": "asphalt"}}
        edited = pieces(fc.build(lot(surface="gravel"), country=country, edits=edits))
        assert "lot/letterbox" not in edited and edited["lot/garage"]["surface"] == "asphalt"
    assert "lot/carport" in pieces(fc.build(lot(), country="DK"))
    assert "lot/garden" not in pieces(fc.build(lot(), country="JP"))
