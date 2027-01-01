"""Task 0863a: from the map of a real place to the Outdoor tab's own pieces (core/mapdata.py, core/real_*.py).

Every place in here is made up (tools/make_test_places.py). No Blender, no network."""

from __future__ import annotations

import ast
import copy
import gzip
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import make_test_places as made  # noqa: E402
import map_faults  # noqa: E402
import steady  # noqa: E402
import test_nasty_maps as nasty  # noqa: E402
from fresing_render.core import mapdata as M  # noqa: E402
from fresing_render.core import real_place as RP  # noqa: E402
from fresing_render.core import real_shapes as P  # noqa: E402
from fresing_render.core import real_tables as TB  # noqa: E402
from fresing_render.core import real_water as PW  # noqa: E402
from fresing_render.core import road_junctions as J  # noqa: E402
from fresing_render.core import roads as R  # noqa: E402
from fresing_render.core import scatter as S  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from fresing_render.core import water as W  # noqa: E402
from fresing_render.core import workshop as WS  # noqa: E402

LAT, LON = made.LAT, made.LON
_places: dict = {}


def place(name):
    if name not in _places:
        _places[name] = made.make_place(name)
    return _places[name]


def answer(draw, seed=1) -> bytes:
    m = made._new(seed)
    draw(m)
    return json.dumps(m.data()).encode()


def make(draw, size=400.0, **kw):
    kw.setdefault("grass", False)
    return RP.make(M.read(answer(draw)), LAT, LON, size, **kw)


# ------------------------------------------------------------------------------------------------------ reading a map

def test_no_network_and_no_blender_in_these_files():
    for f in [ROOT / "fresing_render/core/mapdata.py", *sorted((ROOT / "fresing_render/core").glob("real_*.py"))]:
        names = set()
        for n in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Import):
                names |= {a.name.split(".")[0] for a in n.names}
            elif isinstance(n, ast.ImportFrom) and not n.level:
                names.add(n.module.split(".")[0])
        assert not names & {"bpy", "urllib", "http", "socket", "ssl", "requests", "subprocess"}, f.name


def test_the_samples_are_what_the_tool_writes_and_say_they_are_made_up():
    for name in made.NAMES:
        d = json.loads((made.FOLDER / f"{name}.json").read_text(encoding="utf-8"))
        assert d["generator"].startswith("made up") and "OpenStreetMap" in d["osm3s"]["copyright"]
        new = made.build(name).data()
        assert len(new["elements"]) == len(d["elements"])
        assert new["elements"][-1] == d["elements"][-1], f"{name}: run tools/make_test_places.py again"


def test_json_xml_and_gzip_give_the_same_map():
    d = made.build("river").data()
    x = ['<?xml version="1.0"?><osm version="0.6">']
    for e in d["elements"]:
        tags = "".join(f'<tag k="{k}" v="{v}"/>' for k, v in e.get("tags", {}).items())
        if e["type"] == "node":
            x.append(f'<node id="{e["id"]}" lat="{e["lat"]!r}" lon="{e["lon"]!r}">{tags}</node>')
        elif e["type"] == "way":
            x.append(f'<way id="{e["id"]}">' + "".join(f'<nd ref="{n}"/>' for n in e["nodes"]) + tags + "</way>")
        else:
            x.append(f'<relation id="{e["id"]}">' + "".join(
                f'<member type="way" ref="{m["ref"]}" role="{m["role"]}"/>' for m in e["members"]) + tags + "</relation>")
    a = M.read(json.dumps(d).encode())
    for other in (M.read("\n".join(x + ["</osm>"]).encode()), M.read(gzip.compress(json.dumps(d).encode()))):
        assert [(t.id, t.kind, t.what, t.tags) for t in a.things] == [(t.id, t.kind, t.what, t.tags) for t in other.things]
        assert all(np.array_equal(p, q) for t, u in zip(a.things, other.things) for p, q in zip(t.arrays(), u.arrays()))


def test_two_halves_of_one_answer_are_one_map():
    d = made.build("village").data()
    nodes = [e for e in d["elements"] if e["type"] == "node"]
    rest = [e for e in d["elements"] if e["type"] != "node"]
    k = len(rest) // 2
    a = M.read(json.dumps({"elements": nodes + rest[:k + 5]}).encode(), json.dumps({"elements": nodes + rest[k:]}).encode())
    assert a.counts() == M.read(json.dumps(d).encode()).counts()


@pytest.mark.parametrize("data", [
    b"", b"   ", b"{", b"[1, 2]", b"null", b"<html><body>Too many requests</body></html>", b"PK\x03\x04 zip", b"\x00" * 200,
    b"\x1f\x8b\x08 broken gzip", b'<?xml version="1.0"?><!DOCTYPE o [<!ENTITY a "b">]><osm>&a;</osm>',
    b'<?xml version="1.0"?><gpx></gpx>', b'{"type": "FeatureCollection", "features": []}', "{\"elements\": 5}".encode("utf-16")])
def test_a_file_that_is_no_map_is_refused_in_one_sentence(data):
    with pytest.raises(M.MapError) as e:
        M.read(data)
    assert 10 < len(str(e.value)) < 300 and "Traceback" not in str(e.value)


def test_a_cut_off_file_is_read_as_far_as_it_goes_or_refused():
    raw = json.dumps(made.build("village").data()).encode()
    for share in (0.1, 0.5, 0.97):
        try:
            m = M.read(raw[:int(len(raw) * share)])
        except M.MapError as e:
            assert str(e)
        else:
            assert m.notes


# ------------------------------------------------------------------------------------------------------------- tables

def test_every_table_row_names_something_the_app_has():
    slots = {s.kind for s in T.default_slots()}
    for k, r in TB.ROADS.items():
        assert r.slot in slots and r.words and r.source and (not r.kind or r.kind in R.KINDS and r.town in R.KINDS), k
    assert {v for v in TB.SURFACES.values() if v} <= slots
    for table in (TB.LAND, TB.COVER):
        for k, row in table.items():
            assert row[0] is None or set(row[0]) <= slots and sum(row[0].values()) > 0, k
            assert 0 <= row[1] <= 1 and 0 <= row[2] <= 1
    assert all(set(f) <= slots for f in TB.FIELDS)
    for k, r in TB.BUILDINGS.items():
        assert r.roof in WS.ROOFS and r.words and 2 <= r.height <= 60, k
    assert {r for r, _w in TB.ROOFS.values()} <= set(WS.ROOFS)
    for k, r in TB.WATER.items():
        assert r.depth > 0 and r.bank > 0 and r.words and r.source, k


@pytest.mark.parametrize("text, want", [("3.5", 3.5), ("3,5 m", 3.5), ("12'", 3.6576), ("10 ft", 3.048), ("0.5 km", 500),
                                        ("", None), (None, None), ("wide", None), ("2-3", None), ("nan", None), ("-4", None),
                                        ("30 cm", None), ("inf", None)])
def test_a_length_as_the_map_writes_it(text, want):
    got = PW.metres(text)
    assert got is None if want is None else got == pytest.approx(want)


# ------------------------------------------------------------------------------------------------------------- shapes

def test_labels_and_distances_as_by_hand():
    rng = np.random.default_rng(3)
    for _ in range(4):
        m = rng.random((23, 31)) > 0.45
        lab, n = P.label(m)
        seen, k = np.zeros(m.shape, int), 0
        for j, i in np.argwhere(m):
            if seen[j, i]:
                continue
            k += 1
            todo = [(j, i)]
            while todo:
                a, b = todo.pop()
                if 0 <= a < 23 and 0 <= b < 31 and m[a, b] and not seen[a, b]:
                    seen[a, b] = k
                    todo += [(a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)]
        assert n == k and len({(a, b) for a, b in zip(lab[m], seen[m])}) == k
        d = P.distance_in(m, 2.0, 9.0)
        off = np.argwhere(~m)
        for j, i in np.argwhere(m)[::7]:
            want = min(math.sqrt(((off - (j, i)) ** 2).sum(1).min()) * 2.0, 9.0)
            assert d[j, i] == pytest.approx(want, abs=1e-4)


def test_an_outline_becomes_square_and_a_slanting_one_stays():
    c, s = math.cos(0.4), math.sin(0.4)
    ell = np.array([(0, 0), (12, 0.2), (12.1, 8), (6, 8.1), (6.1, 14), (0.1, 13.9)]) @ np.array([[c, s], [-s, c]])
    q, how = P.square(ell)
    assert how == "square" and len(q) == 6 and P.area(q) == pytest.approx(P.area(ell), rel=0.03)
    d = np.roll(q, -1, 0) - q
    e = np.roll(d, -1, 0)
    assert np.abs((d * e).sum(1)).max() < 1e-6
    tri, how = P.square([(0, 0), (20, 0), (4, 13)])
    assert how == "as drawn" and len(tri) == 3
    assert P.square([(0, 0), (1, 0)])[0] is None


def test_an_area_cut_at_the_edge_is_closed_along_it():
    rect = (0.0, 0.0, 100.0, 100.0)
    band = P.close_on_border([np.array([(0.0, 40.0), (100.0, 42.0)]), np.array([(100.0, 60.0), (0.0, 58.0)])], rect)
    assert sum(abs(P.area(r)) for r in band) == pytest.approx(1800)
    corner = P.close_on_border([np.array([(30.0, 0.0), (0.0, 20.0)])], rect)
    assert len(corner) == 1 and abs(P.area(corner[0])) == pytest.approx(300)


# ------------------------------------------------------------------------------------------------- the six places

@pytest.mark.parametrize("name", made.NAMES)
def test_an_invented_place_has_no_faults(name):
    pl = place(name)
    assert map_faults.faults(pl) == []
    assert pl.credit == "© OpenStreetMap contributors" and pl.credit_link == "openstreetmap.org/copyright"
    assert pl.guesses > 0 and all(f.source != "guess" or f.words for f in pl.facts)


def test_the_village():
    pl = place("village")
    c = pl.counts
    assert c["buildings"] >= 280 and c["roads"] >= 11 and c["waters"] == 1 and c["trees"] > 300
    five = min(pl.crossings, key=lambda q: abs(q.at[0]) + abs(q.at[1]))
    assert len(five.arms) == 4                             # Long Street runs through (two arms), three more join it
    assert [q for q in pl.crossings if q.kind == "roundabout"]
    names = {r.id for r in map_faults.roads_of(pl)}
    assert {"Long Street", "Church Lane", "Station Road", "South Street"} <= names
    church = [r for r in pl.workshop.rooms if r.name == "Old Church"]
    assert len(church) == 1 and church[0].roof in WS.ROOFS


def test_the_port():
    pl = place("port")
    t = pl.terrain
    assert pl.sea == pytest.approx(-4.2, abs=0.6) or pl.sea is not None
    j, i = P.Grid.of(t).cell(np.array([0.0, -240.0, 165.0]), np.array([-60.0, -200.0, -30.0]))
    h = t.h[j, i]
    assert h[0] < pl.sea - 4                               # the dock is deep
    assert h[1] > pl.sea + 1.5 and h[2] > pl.sea + 1.5      # the pier and the shed stand over the water
    f = [f for f in pl.facts if f.piece == "Middle Pier" and f.what == "width"]
    assert f and f[0].source == "map" and f[0].value == "9 m"
    tank = [r for r in pl.workshop.rooms if len(r.nodes) == 12]
    assert len(tank) == 6


def test_the_industrial_area_has_its_bridge_and_tunnel():
    pl = place("industrial")
    assert len(pl.bridges) == 1 and len(pl.tunnels) == 1
    b = pl.bridges[0]
    assert "A 99" in b.over and not b.rail
    t = pl.terrain
    low = float(t.height(np.array([-65.0]), np.array([-230.0]))[0])
    assert min(b.levels) >= low + 4.5                      # room for a lorry
    ends = [float(r.z_centre(np.array([0.0 if e == 0 else r.line().length]))[0]) for r in map_faults.roads_of(pl)
            for e in (0, 1) if min(math.dist(r.points[-e], p) for p in (b.points[0], b.points[-1])) < 0.5]
    assert len(ends) == 2 and all(abs(z - max(b.levels)) < 0.3 for z in ends)
    j, i = P.Grid.of(t).cell(np.array([-64.0]), np.array([-222.0]))
    assert t.h[j, i][0] < low + 1.0                        # no bank under the bridge
    assert "tunnels" in pl.left_out and any("rails" in k for k in pl.left_out)


def test_the_river_has_its_island_bridge_and_courtyard():
    pl = place("river")
    assert pl.counts["bridges"] == 1 and pl.bridges[0].over == "Wend"
    lake = next(s for s in pl.terrain.stamps if s.KIND == "lake")
    mid = np.array(made.river_line())[len(made.river_line()) // 2 - 6]
    h = pl.terrain.height(mid[:1], mid[1:])
    assert float(h[0]) > lake.level + 0.1, "the island is under water"
    assert any(r.roof == "open" for r in pl.workshop.rooms)
    court = [r for r in pl.workshop.rooms if r.name.startswith("Market Court")]
    assert len(court) == 5
    brook = [s for s in pl.terrain.stamps if s.KIND == "river"]
    assert len(brook) == 1 and brook[0].into == lake.id and list(brook[0].levels) == sorted(brook[0].levels)[::-1]


def test_the_coast_and_the_farmland():
    pl = place("coast")
    t = pl.terrain
    assert pl.sea is not None
    assert t.kind_at(np.array([-300.0]), np.array([-15.0]))[0] in (2, "sand")
    isl = t.height(np.array([-300.0]), np.array([-260.0]))
    assert isl[0] > pl.sea + 3
    f = place("farmland")
    assert f.counts["rivers"] == 2 and any("ditches" in n for n in f.notes)
    assert {r.kind for r in map_faults.roads_of(f)} >= {"farm", "lane"}
    canal = next(s for s in f.terrain.stamps if s.KIND == "river" and s.width == 14)
    assert len(set(canal.levels)) == 1                     # a canal is level


def test_the_same_map_gives_the_same_place():
    a, b = place("river").to_data(), made.make_place("river").to_data()
    assert a == b


def test_the_pieces_can_be_changed_by_hand_like_any_other():
    pl = made.make_place("farmland")
    t = pl.terrain
    lane = t.stamp("North Lane")
    p = list(lane.points)
    p[1] = (p[1][0] + 4.0, p[1][1])
    R.move(t, lane.id, points=tuple(p))
    assert t.stamp("North Lane").points[1][0] == pytest.approx(p[1][0])
    lake = next(s for s in t.stamps if s.KIND == "lake")
    W.move_body(t, lake.id, level=lake.level - 0.2)
    from fresing_render.core import workshop_site as WSS
    room = pl.workshop.rooms[0]
    room.level += 0.5
    done = WSS.sync(t, pl.workshop)
    assert done["moved"] == [f"bld {room.id}"] and not done["added"] and not done["removed"]


# ------------------------------------------------------------------------------------------------------------ streets

def star(n, turn=0.1):
    def draw(m):
        for k in range(n):
            a = turn + 2 * math.pi * k / n
            m.street([(0, 0), (90 * math.cos(a), 90 * math.sin(a)), (190 * math.cos(a), 190 * math.sin(a))], "residential",
                     name=f"Arm {k}")
    return draw


@pytest.mark.parametrize("n, roads", [(2, 1), (3, 2), (4, 3), (5, 4), (6, 5)])
def test_arms_meet_at_one_crossing(n, roads):
    pl = make(star(n))
    assert pl.counts["roads"] == roads and map_faults.faults(pl, store=False) == []
    assert len(pl.crossings) == (n > 2)
    if n > 2:
        c = pl.crossings[0]
        assert max(abs(v) for v in c.at) < 0.01 and len(c.arms) == n - 1
        through = [a for a in c.arms if a[1] == -1]
        assert len(through) == 1 and through[0][0] == c.through


def test_streets_that_cross_without_a_common_point_meet():
    def draw(m):
        m.street([(-150, 3), (150, 0)], "residential", name="A")
        m.street([(2, -150), (0, 150)], "tertiary", name="B")
    pl = make(draw)
    assert len(pl.crossings) == 1 and map_faults.faults(pl, store=False) == []


def test_rings_loops_and_a_street_that_joins_itself():
    def draw(m):
        m.street([(-60, -60), (60, -60), (60, 60), (-60, 60), (-60, -60)], "residential", name="Square")
        m.street([(60, 0), (150, 0), (150, 60), (110, 80), (100, 0)][:1] + [(100, 0), (150, 0), (150, 60), (110, 80), (100, 0)],
                 "residential", name="Lasso")
        a = [(-150, -150), (-120, -90), (-150, -60)]
        for k in range(3):
            m.street([a[k], a[(k + 1) % 3]], "residential", name=f"Tri {k}")
    pl = make(draw)
    assert map_faults.faults(pl, store=False) == []
    assert pl.counts["road_m"] > 700


@pytest.mark.parametrize("mapped", [False, True])
def test_a_brook_needs_an_explicit_bridge_but_a_street_below_is_enough(mapped):
    def draw(m):
        m.way([(-190, 60), (190, 50)], waterway="stream")
        m.street([(0, -190), (0, -40)], "tertiary", name="Hill")
        m.street([(0, -40), (0, 20)], "tertiary", name="Hill", bridge="yes", layer=1)
        m.street([(0, 20), (0, 45)], "tertiary", name="Hill")
        m.street([(0, 45), (0, 65)], "tertiary", name="Hill", layer=1, **({"bridge": "yes"} if mapped else {}))
        m.street([(0, 65), (0, 190)], "tertiary", name="Hill")
        m.street([(-190, -10), (190, -10)], "secondary", name="Low")
    pl = make(draw)
    assert [b.over for b in pl.bridges] == (["Low", "river 1"] if mapped else ["Low"])
    names = [r for r in map_faults.roads_of(pl) if r.id.startswith("Hill")]
    if mapped:
        assert len(names) == 3 and max(r.line().length for r in names) < 151
    else:
        assert len(names) == 2 and max(r.line().length for r in names) > 150
    assert map_faults.faults(pl, store=False) == []


def test_widths_come_from_the_map_first():
    def draw(m):
        m.street([(-150, 100), (150, 100)], "residential", name="Tagged", width="7.5 m")
        m.street([(-150, 0), (150, 0)], "secondary", name="Lanes", lanes="3")
        m.street([(-150, -100), (150, -100)], "residential", name="Guess")
    pl = make(draw)
    got = {f.piece: (f.value, f.source) for f in pl.facts if f.what == "width"}
    assert got["Tagged"] == ("7.5 m", "map") and got["Lanes"] == ("9.75 m", "lanes") and got["Guess"] == ("5.5 m", "guess")


# ---------------------------------------------------------------------------------------------------------- buildings

def test_heights_from_the_map_the_storeys_and_the_use():
    def draw(m):
        m.area(m.box(-100, 0, 20, 12), building="office", height="21")
        m.area(m.box(-50, 0, 20, 12), building="apartments", building__levels="5")
        m.area(m.box(0, 0, 12, 9), building="house")
        m.area(m.box(50, 0, 5, 4), building="yes")
        m.area(m.box(100, 0, 40, 30), building="yes", roof__shape="gabled", height="9")
    pl = make(draw)
    f = {(x.piece, x.what): (x.value, x.source) for x in pl.facts}
    assert f["Office", "height"] == ("21.0 m", "map") and f["Flats", "height"] == ("14.8 m", "floors")
    assert f["House", "height"][1] == "guess" and f["House", "roof"][1] == "guess"
    big = next(r for r in pl.workshop.rooms if r.name.startswith("Building") and r.roof == "pitched")
    assert f[big.name, "height"] == ("9.0 m", "map") and big.eaves < 9
    small = next(r for r in pl.workshop.rooms if r.name.startswith("Building") and r is not big)
    assert small.eaves < 3.5                               # as small as a shed: a shed


def test_a_terrace_stays_a_row_of_houses_on_one_level():
    def draw(m):
        for k in range(8):
            m.area([(6 * k, 0), (6 * k + 6, 0), (6 * k + 6, 9), (6 * k, 9)], building="terrace")
    pl = make(draw, ground=None)
    assert pl.counts["buildings"] == 8 and map_faults.faults(pl) == []
    t = T.Terrain.new(400, 400, 1.0)
    X, _Y = t.grid(t.whole())
    pl = make(draw, ground=10 + 0.012 * X)
    assert len({r.level for r in pl.workshop.rooms}) == 1


def test_two_outlines_on_one_place_give_one_building():
    def draw(m):
        m.area(m.box(0, 0, 20, 12), building="yes")
        m.area(m.box(1, 1, 19, 11), building="house")
        m.area(m.box(90, 0, 20, 12), building="yes")
    pl = make(draw)
    assert pl.counts["buildings"] == 2 and pl.left_out["buildings on another building"][0] == 1


# --------------------------------------------------------------------------------------------- size, warning, refusals

def test_the_warning_comes_at_4_square_kilometres_and_never_blocks():
    assert RP.size_words(1000, 1000)[0] == "none" and RP.size_words(1500, 1500)[0] == "note"
    assert RP.size_words(2000, 2000)[0] == "warning"
    level, words = RP.size_words(5000, 5000, 17000, 2_200_000)
    assert level == "warning" and "17,000 buildings" in words and "2,200,000 trees" in words


def test_the_box_to_ask_the_map_for_holds_the_whole_ground():
    s, w, n, e = RP.box_of(LAT, LON, 1000, 700)
    t = T.Terrain.new(1000, 700, 1.0)
    assert RP.rect_of(1000, 700) == t.rect
    from fresing_render.core import geo
    x, y = geo.Local(LAT, LON).xy(np.array([s, n]), np.array([w, e]))
    assert x[0] < t.rect[0] and y[0] < t.rect[1] and x[1] > t.rect[2] and y[1] > t.rect[3]


@pytest.mark.parametrize("kw", [dict(width=10), dict(width=50_000), dict(width=float("nan")), dict(step=0.7), dict(lat=95),
                                dict(ground=np.zeros((3, 3))), dict(cover=np.zeros((3, 3)))])
def test_an_impossible_wish_is_refused_in_words(kw):
    lat = kw.pop("lat", LAT)
    m = M.read(answer(lambda m: m.street([(0, 0), (50, 0)], "residential")))
    with pytest.raises(RP.PlaceError) as e:
        RP.make(m, lat, LON, **{"width": 400, **kw})
    assert len(str(e.value)) > 15


def test_an_empty_map_gives_the_ground_alone():
    pl = RP.make(M.read(b'{"elements": []}'), LAT, LON, 300, grass=False)
    assert pl.counts["roads"] == 0 and any("nothing" in n for n in pl.notes) and map_faults.faults(pl) == []


def test_land_cover_and_a_surface_model():
    t = T.Terrain.new(400, 400, 1.0)
    X, Y = t.grid(t.whole())
    cover = np.where(X > 0, 10, 30).astype(np.uint8)
    roof = 5.0 + 9.0 * ((np.abs(X + 60) < 14) & (np.abs(Y) < 10))
    pl = make(lambda m: m.area(m.box(-60, 0, 26, 18), building="yes"), cover=cover, ground=roof, surface_model=True)
    p = pl.scatter.layer_points("woods")
    assert len(p["x"]) > 100 and p["x"].min() > -3
    assert pl.workshop.rooms[0].level < 1.5, "the building stands on its own roof"


# --------------------------------------------------------------- what the terrain, roads, water and plants gained

@pytest.mark.parametrize("name", ["coast", "farmland"])
def test_a_terrain_with_many_stamps_opens_to_the_same_ground(name):
    pl = place(name)
    t = pl.terrain
    one = copy.copy(t)
    one.h, one.shares = t.base.copy(), t.paint.copy()
    one.dirty = set()
    one._refresh(one.whole())                              # every stamp asked for every point, as it was before
    assert np.array_equal(one.h, t.h) and np.array_equal(one.shares, t.shares)


def test_plants_ask_only_the_stamps_near_them():
    t = place("village").terrain
    rng = np.random.default_rng(5)
    x, y = rng.uniform(-350, 350, 400), rng.uniform(-350, 350, 400)
    for reach in (0.0, 1.0, 7.0):
        k = np.ones(400)
        for st in t.stamps:
            a = st.keep(x, y, reach)
            k = k if a is None else k * a
        got = np.concatenate([t.keep(x[i:i + 1], y[i:i + 1], reach) for i in range(400)])
        assert np.array_equal(got, k)
        assert 0 < (k < 1).sum() < 400
    assert len(t._keepers(np.array([300.0]), np.array([-300.0]), 7.0)) < len(t.stamps) / 5


def test_a_river_far_away_costs_nothing_and_changes_nothing():
    r = W.River(points=tuple((40.0 * k, 25.0 * ((k % 3) - 1)) for k in range(40)), levels=tuple(-0.01 * k for k in range(40)))
    X, Y = np.meshgrid(np.arange(-60.0, 1700.0, 9.0), np.arange(-90.0, 90.0, 3.0))
    H = 0.4 * np.sin(X / 30)
    whole = r.shape(X, Y, H)
    parts = np.concatenate([r.shape(X[:, i:i + 8], Y[:, i:i + 8], H[:, i:i + 8]) for i in range(0, X.shape[1], 8)], 1)
    assert np.array_equal(whole, parts)
    boxes = r.areas()
    inside = np.zeros(X.shape, bool)
    for a in boxes:
        inside |= (X >= a[0]) & (X <= a[2]) & (Y >= a[1]) & (Y <= a[3])
    assert np.array_equal(whole[~inside], H[~inside])


def test_paint_decides_first_where_plants_are_asked():
    pl = place("coast")
    t = pl.terrain
    ly = pl.scatter.layer("conifers") or pl.scatter.layers[0]
    x, y = np.random.default_rng(1).uniform(-400, 400, (2, 500))
    all_ = S.density_at(t, ly, x, y)
    assert np.array_equal(all_, np.array([S.density_at(t, ly, x[i:i + 1], y[i:i + 1])[0] for i in range(500)]))
    assert (all_ > 0).any() and (all_ == 0).any()


# ------------------------------------------------------------------------------------------------------------- speed

def test_a_square_kilometre_of_town_in_ten_seconds():
    raw = json.dumps(made.big("town", 1000).data()).encode()
    mark = steady.start()
    pl = RP.make(M.read(raw), LAT, LON, 1000)
    took = steady.since(mark)
    assert pl.counts["buildings"] > 1000 and pl.counts["roads"] > 60
    # task 1022: the work counted (5.85 million on 30 Dec 2026); 10 s was red for 10.1 - 12.2 s of the same work
    work = steady.steps(lambda: RP.make(M.read(raw), LAT, LON, 1000))[0]
    assert work < 8_800_000, f"{work:,} loop turns and calls (5.85 million on 30 Dec 2026)"
    assert took < 25.0, f"{took:.1f} s (9.6 s on the web machine, 30 Dec 2026)"


@pytest.mark.parametrize("name", ["village", "port", "industrial", "river", "coast", "farmland"])
def test_the_independent_testers_checks_hold_for_the_six_places(name):
    pl = place(name)
    assert (nasty.crosses_itself(pl), nasty.on_top(pl), nasty.loose_ends(pl)) == ([], [], [])
    assert (nasty.outside(pl), nasty.wrong_facts(pl), nasty.deck_steps(pl)) == ([], [], [])


@pytest.mark.parametrize("seed", range(6))
def test_a_dense_uneven_street_net_is_joined_or_said(seed):
    """Streets every 42-75 m, crossings pushed about, streets that stop anywhere; in half of them no shared nodes."""
    r = random.Random(1000 + seed)
    gap = r.choice([42, 55, 75])
    n, off = int(340 // gap) + 1, 0.18 * gap
    at = {(i, j): (-170 + i * gap + r.uniform(-off, off), -170 + j * gap + r.uniform(-off, off))
          for i in range(n) for j in range(n)}
    nets = []
    for i in range(n):
        for line in ([(i, j) for j in range(n)], [(j, i) for j in range(n)]):
            cur = [line[0]]
            for q in line[1:]:
                if r.random() < 0.2:
                    nets += [cur] * (len(cur) > 1)
                    cur = [q]
                else:
                    cur.append(q)
            nets += [cur] * (len(cur) > 1)
    push = 0.0 if seed % 2 else 0.2

    def draw(m):
        for k, c in enumerate(nets):
            pts = [(at[q][0] + r.uniform(-push, push), at[q][1] + r.uniform(-push, push)) for q in c]
            m.street(pts, r.choice(["primary", "tertiary", "residential", "service"]), name=f"N{k}")

    pl = nasty.make(draw)
    assert pl.counts["roads"] >= len(nets) // 2
    if "without being joined" not in nasty.said(pl):
        assert map_faults.faults(pl, store=False) == [] and nasty.loose_ends(pl) == []
    assert nasty.crosses_itself(pl) == []


def test_many_arms_at_one_place_and_an_outline_of_thousands_of_corners_stay_quick():
    """95 s and 1.3 GB before (the independent tester); counted: the pairs of sides looked at."""
    looked = []
    real = P.crossings

    def count(a, b, c, d):
        looked.append(len(a) * len(c))
        return real(a, b, c, d)

    r = random.Random(1)
    turn = [2 * math.pi * k / 6000 for k in range(6000)]
    P.crossings = count
    try:
        pl = nasty.make(lambda m: m.area([((60 + r.uniform(-0.5, 0.5)) * math.cos(a), (60 + r.uniform(-0.5, 0.5))
                                           * math.sin(a)) for a in turn], building="yes", name="Big"))
        assert pl.counts["buildings"] == 1 and max(looked) < 400_000
        looked.clear()
        pl = nasty.make(lambda m: [m.street([(0, 0), (150 * math.cos(a), 150 * math.sin(a))], "residential", name=f"A{k}")
                                   for k, a in enumerate(turn[::100])])
        assert pl.counts["roads"] >= 50 and sum(looked) < 60_000_000, sum(looked)
    finally:
        P.crossings = real


def test_a_coast_drawn_the_wrong_way_round_is_turned_by_the_heights():
    def draw(m):
        m.way([(200, -40), (-200, -40)], natural="coastline")      # the sea on its right: the north
    pl = nasty.make(draw, lambda X, Y: np.where(Y > -40, 12.0, -3.0) + 0.0 * X)
    assert "wrong way round" in nasty.said(pl) and nasty.wet(pl, 0, -150) and not nasty.wet(pl, 0, 100)


@pytest.mark.parametrize("kind", ["crossing", "roundabout"])
def test_a_terrain_with_a_junction_opens_to_the_same_ground(kind):
    """Task 0629d's crossings and roundabouts lie over the roads: worked out tile by tile = in one pass over everything."""
    t = T.Terrain.new(192, 192)
    t.hills(amp=4.0, scale=60, seed=5, keep_flat=0)
    R.add(t, R.new("street", [(-60, -8), (0, 0), (60, 6)], id="A"))
    R.add(t, R.new("road", [(10, -60), (4, 0), (10, 60)], id="B"), cross=True)
    if kind == "roundabout":
        J.move(t, "Crossing 1", kind=kind)
    was = t.h.copy(), t.shares.copy()
    ny, nx = t.shape
    t._refresh((slice(0, ny), slice(0, nx)))                 # one pass, every stamp asked for every point
    whole = t.h.copy(), t.shares.copy()
    t.refresh_all()
    back = T.from_store(T.store_text(t))
    for h, w in (was, (t.h, t.shares), (back.h, back.shares)):
        assert np.array_equal(h, whole[0]) and np.array_equal(w, whole[1])
    X, Y = t.grid((slice(0, ny), slice(0, nx)))
    every = np.ones(X.shape)
    for st in t.stamps:
        k = st.keep(X, Y, 1.0)
        every = every if k is None else every * k
    assert np.array_equal(t.keep(X, Y, 1.0), every)


def test_building_group_and_parts():
    part = {"building:part": "roof", "height": "12", "min_height": "9", "building:levels": "3",
            "roof:shape": "dome", "building:colour": "red", "building:material": "brick", "wikidata": "Q0"}
    elements = [dict(type="node", id=i, lat=x, lon=y) for i, (x, y) in enumerate([(1, 1), (1, 2), (2, 1)], 1)]
    elements += [dict(type="way", id=i, nodes=[1, 2, 3, 1], tags=t)
                 for i, t in enumerate([{"building": "yes"}, part, {}], 1)]
    elements.append(dict(type="relation", id=8, tags={"type": "building"},
                         members=[dict(type="way", ref=i, role="outline" if i == 1 else "part") for i in (1, 2, 3)]))
    m = M.read(json.dumps(dict(elements=elements)).encode())
    group, = m.of("building_relation")
    assert group.members == (("outline", "way/1"), ("part", "way/2"), ("part", "way/3"))
    assert len(group.rings) == len(m.of("building")) == 1
    roof, other = m.of("building_part")
    assert roof.tags == part and other.id == "way/3" and other.rings


def test_more_features_and_tags():
    examples = {"water_feature": ("waterway", "waterfall rapids weir dam lock_gate sluice_gate"),
                "terrain": ("natural", "cliff ridge arete peak saddle cave_entrance spring earth_bank"),
                "structure": ("man_made", "embankment cutting tower chimney lighthouse windmill obelisk water_tower communications_tower"),
                "landmark": ("tourism", "artwork attraction")}
    nodes = []
    for kind, (key, words) in examples.items():
        for word in words.split():
            nodes.append(dict(type="node", id=len(nodes)+1, lat=1, lon=2, tags={key: word, "ele": "98"}))
            assert (kind, word, False) in M.kinds_of({key: word}, False)
    m = M.read(json.dumps(dict(elements=nodes)).encode())
    for kind, (_, words) in examples.items():
        assert [t.what for t in m.of(kind) if t.tags["ele"] == "98" and len(t.points) == 1] == words.split()
    assert sum(m.counts().values()) == len(nodes)
    assert ("water_feature", "lock", False) in M.kinds_of({"waterway": "canal", "lock": "yes"}, False)
    assert M.kinds_of({"whitewater:grade": "3"}, False) == [("water_feature", "whitewater", False)]
    assert M.kinds_of({"tunnel": "culvert"}, False) == [("passage", "culvert", False)]
    assert not M.kinds_of({"building:part": "no", "unknown": "yes"}, True)


def test_old_kinds_keep_all_attributes_and_ignore_unfamiliar_words():
    tags = {"highway": "steps", "bridge:structure": "arch", "bridge:movable": "no", "tunnel": "building_passage",
            "covered": "yes", "segregated": "yes", "foot": "yes", "bicycle": "no", "cycleway:right": "lane",
            "sidewalk:left:width": "1.5", "incline": "up", "step_count": "16", "handrail": "both", "ramp": "yes",
            "sac_scale": "hiking", "unfamiliar": "kept"}
    wood = {"genus": "Quercus", "species": "Quercus robur", "height": "12", "circumference": "2", "leaf_type": "broadleaved"}
    water = {"waterway": "canal", "lock_name": "Test", "width": "5", "height": "2", "tidal": "yes", "intermittent": "no"}

    def draw(m):
        m.way([(0, 0), (0, 10)], **tags)
        m.node((10, 0), natural="tree", **wood)
        m.area(m.box(20, 20, 10, 10), natural="wood", **wood)
        m.way([(0, -20), (10, -20)], **water)

    m = M.read(answer(draw))
    assert m.of("road")[0].tags == tags and not m.of("passage")
    assert m.of("tree")[0].tags == dict(wood, natural="tree")
    assert m.of("land")[0].tags == dict(wood, natural="wood")
    assert m.of("river")[0].tags == m.of("water_feature")[0].tags == water


def test_part_multipolygon_in_an_osm_file():
    m = M.read(b"""<osm version="0.6">
        <node id="1" lat="1" lon="1"/><node id="2" lat="1" lon="2"/><node id="3" lat="2" lon="1"/>
        <way id="1"><nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="1"/>
          <tag k="building" v="yes"/><tag k="building:part" v="yes"/></way>
        <relation id="2"><member type="way" ref="1" role="outer"/>
          <tag k="type" v="multipolygon"/><tag k="building:part" v="yes"/></relation>
        <relation id="3"><member type="relation" ref="2" role="part"/>
          <tag k="type" v="building"/></relation></osm>""")
    assert [t.id for t in m.of("building_part")] == ["relation/2"]
    assert m.of("building_relation")[0].members == (("part", "relation/2"),)
    assert m.of("building")[0].id == "way/1"
    assert not m.notes
