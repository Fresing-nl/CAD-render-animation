"""1020k. The handovers on small, wholly invented places."""

SECS = 20      # until a run has recorded it (task 1022)
import json
import math

import numpy as np
import pytest

from tools import make_test_places as maps
from fresing_render.core import (mapdata, place_fit, place_land, place_region, place_street, real_place,
                                 roads, terrain, water, world_check, world_edits, world_rules)


def make(m, lat=maps.LAT, lon=maps.LON, size=160, **options):
    source = mapdata.read(json.dumps(m.data(lat, lon)).encode())
    return real_place.make(source, lat, lon, size, step=1., grass=False, **options)


@pytest.mark.parametrize("lat,lon,side,gauge,pattern", [
    (53.35, -6.26, "left", 1.600, "dashes"), (35.68, 139.76, "left", 1.067, "dashes"),
    (40.42, -3.70, "right", 1.668, "blocks"), (38.72, -9.13, "right", 1.668, "dashes"),
    (51.50, -0.13, "left", 1.435, "double"), (-33.87, 151.21, "left", 1.435, "dashes"),
    (52.37, 4.90, "right", 1.435, "teeth"),
])
def test_local_defaults(lat, lon, side, gauge, pattern):
    m = maps.Map(1)
    m.street([(-152, 0), (152, 0)], "residential", width=7)
    m.node((90, 0), highway="give_way")
    m.way([(-152, 40), (152, 40)], railway="rail", usage="main")
    pl = make(m, lat, lon, size=304, rails=True)
    rd = place_fit.work_out(lambda: pl, street="USUAL")
    road, = roads.roads(pl.terrain)
    track, = pl.rails.worked.tracks.values()
    assert (road.drive, track.gauge) == (side, gauge)
    assert track.type.id == place_region.for_place(pl)["rail_kinds"]["main"]
    assert any(f[1] == "gauge" and f[3] == "guess" for f in pl.rails.facts)
    assert any("guess" in line and pattern in line for line in rd.notes)
    mark, = [p for p in place_street.plan(rd) if p["kind"] == "give_line"]
    assert mark["pattern"] == pattern and (mark["place"][1] > 0) == (side == "left")
    paint = next(th for th in rd.things if th.id == mark["id"])
    depth = np.ptp(np.asarray(paint.shape[2])[:, 0])
    assert depth == pytest.approx({"double": .7, "dashes": .2, "blocks": .5, "teeth": .6}[pattern])


def test_map_wins_in_tokyo():
    m = maps.Map(1)
    m.street([(-90, 0), (90, 0)], "residential", driving_side="right", lane_markings="yes", width=7)
    m.way([(-90, 40), (90, 40)], railway="rail", usage="main", gauge="1435")
    pl = make(m, 35.68, 139.76, rails=True)
    place_fit.work_out(lambda: pl)
    road, = roads.roads(pl.terrain)
    track, = pl.rails.worked.tracks.values()
    assert (road.drive, road.markings, track.gauge) == ("right", "centre", 1.435)
    assert any(f[1] == "gauge" and f[3] == "map" for f in pl.rails.facts)


def test_track_crossing_and_clearance():
    m = maps.Map(1)
    m.way([(-95, 0), (0, 0), (95, 0)], railway="rail")
    m.street([(0, -95), (0, 0), (0, 95)], "residential")
    m.node((0, 0), railway="level_crossing")
    pl = make(m, rails=True)
    book = world_edits.catalogue(pl, pl.raw.map)
    rules = world_rules.Rules(book)
    assert "rail" in rules.why_not_thing("CONTAINER", 35, 0)
    assert "rail" in rules.why_not_thing("CONTAINER", 35, 5, 90)
    assert "crossing" in rules.why_not_thing("TREE", 8, 8)
    assert "rail" in rules.why_not_fence([(35, -8), (35, 8)])
    assert not rules.why_not_thing("CONTAINER", 35, 7)
    boxes = [dict(kind="container", id=str(i), place=[x, y, z], turn=math.pi/2, size=[6.06, 2.44, 2.59])
             for i, (x, y, z) in enumerate([(35, 0, 0), (55, 5, 0), (-8, 8, 0), (-30, 0, 12)])]
    findings = world_check.check(pl, pieces=world_check.planned(boxes))
    assert {f.piece for f in findings if f.code == "rail"} == {"0", "1", "2"}


def test_read_once_and_keep_the_fixed_part(monkeypatch):
    m = maps.Map(1)
    m.street([(-95, 0), (95, 0)], "residential")
    m.node((30, 3.5), highway="street_lamp")
    m.node((-40, 4), highway="bus_stop")
    pl = make(m)
    rd = place_fit.work_out(lambda: pl)
    def unexpected(*args, **kwargs):
        pytest.fail("read again")
    monkeypatch.setattr(mapdata, "_load", unexpected)
    monkeypatch.setattr(water, "sync", unexpected)
    got = place_street.build(rd)
    assert any(p["source"] == "sure" and p["kind"] == "lamp" for p in got["pieces"])
    assert any(p["kind"] == "stop_flag" for p in got["requests"])
    assert world_check.inspect(pl).findings == world_check.inspect(rd).findings
    base = world_check.prepare(rd)
    monkeypatch.setattr(world_check, "pieces_of", unexpected)
    first = world_check.inspect(base, seed=17)
    second = world_check.inspect(base, seed=17, pieces=world_check.planned(got["pieces"]))
    assert len(first.samples) == 100
    assert [s.eye for s in first.samples] == [s.eye for s in second.samples]
    assert first.samples != second.samples
    assert first == world_check.inspect(base, seed=17)


def test_standing_count_and_single_tree_priority():
    m = maps.Map(1)
    m.area(m.box(0, 0, 110, 75), landuse="orchard")
    m.node((0, 0), natural="tree")
    pl = make(m)
    rd = place_fit.work_out(lambda: pl, land=True)
    fruit = [p for p in rd.things if "/fruit_tree/" in p.id]
    assert fruit and rd.scatter.count("trees") == 1
    singles = rd.scatter.layer_points("trees")
    assert min(math.dist(p.at[:2], (singles["x"][0], singles["y"][0])) for p in fruit) > 2
    assert not rd.scatter.count("woods")
    assert pl.counts["trees"] == len(fruit) + 1


def ribbon_height(mesh, x, y):
    """Independent vertical ray. Solve for the two coordinates on each candidate triangle."""
    faces = mesh["co"][mesh["faces"]]
    near = ((faces[:, :, :2].min(1) <= (x, y)) & (faces[:, :, :2].max(1) >= (x, y))).all(1)
    levels = []
    for face in faces[near]:
        for i in range(1, len(face)-1):
            a, b, c = face[[0, i, i+1]]
            try:
                u, v = np.linalg.solve(np.array([b[:2]-a[:2], c[:2]-a[:2]]).T, [x-a[0], y-a[1]])
            except np.linalg.LinAlgError:
                continue
            if min(u, v, 1-u-v) >= -1e-8:
                levels.append(a[2] + u*(b[2]-a[2]) + v*(c[2]-a[2]))
    return max(levels, default=None)


def test_both_pavements_and_drawn_feet():
    m = maps.Map(1)
    m.street([(-118, 0), (118, 0)], "primary", sidewalk="both")
    t = terrain.Terrain.new(200, 200, 1.)
    x, y = t.grid(t.whole())
    pl = make(m, size=200, ground=60 + .10*y + 14*np.sin(x/65)*np.cos(y/80))
    rd = place_fit.work_out(lambda: pl, street="USUAL")
    plan = place_street.build(rd)
    drawn = {p.id: p for p in rd.things}
    sides = set()
    for p in plan["pieces"]:
        if p["kind"] not in ("lamp", "bollard"):
            continue
        x, y, z = p["place"]
        h = ribbon_height(rd.ribbons[p["road"]], x, y)
        assert h is not None
        assert abs(z-h) <= .010
        assert abs(drawn[p["id"]].at[2]-h) <= .010
        sides.add(y > 0)
    assert len(sides) == 2
    lamp = next(p for p in plan["pieces"] if p["kind"] == "lamp")
    x, y, z = lamp["place"]
    bad = lamp | {"place": [x, y, z+.03]}
    limits = {"floating": .01, "buried": .01}
    errors = world_check.check(rd, pieces=world_check.planned([bad]), limits=limits)
    assert any(f.piece == lamp["id"] and f.code == "floating" for f in errors)


def test_move_and_blocked_patch():
    m = maps.Map(1)
    m.street([(-110, 0), (110, 0)], "residential", name="A")
    pl = make(m)
    lamps = [p for p in place_street.plan(pl) if p["kind"] == "lamp"]
    original = min(lamps, key=lambda p: abs(p["place"][0]))
    x, y, _ = original["place"]
    m.way([(x, -100), (x, 0), (x, 100)], railway="rail")
    m.node((x, 0), railway="level_crossing")
    pl = make(m, rails=True)
    for edit in (original, {"turn": 0}):
        plan = place_street.build(pl, edits={original["id"]: edit})
        assert {"id": original["id"], "why": "level crossing"} in plan["left"]
    moved = original | {"place": [70., 12., 1.], "turn": 1.}
    assert moved in place_street.plan(pl, edits={original["id"]: moved})
    assert place_street.build(pl, edits={"missing": {"turn": 0}})["left"] == [
        {"id": "missing", "why": "no matching street piece"}]


def test_accepted_placement_beats_automatic_pieces():
    m = maps.Map(1)
    m.street([(-110, 0), (110, 0)], "residential", name="A")
    pl = make(m)
    tree = next(p for p in place_street.plan(pl) if p["kind"] == "tree")
    x, y, _ = tree["place"]
    book = world_edits.catalogue(pl, pl.raw.map)
    row = world_edits.make_row(book, None, "thing/t1", "put", {"what": "TREE", "x": x, "y": y},
                               "seen", "photo", "likely")
    layer = world_edits.Layer()
    layer.add([row], "trial")
    written = world_edits.write(world_edits.lay(book, layer), pl)
    assert len(written.things) == 1
    rd = place_fit.work_out(lambda: pl, street="USUAL", placed=written.things)
    assert tree["id"] not in [p.id for p in rd.things]
    assert all(math.dist(p["place"][:2], (x, y)) > .5 for p in place_street.plan(rd))


def test_land_move_onto_rail_is_reported():
    m = maps.Map(1)
    m.area(m.box(0, 0, 150, 100), landuse="orchard")
    m.way([(-95, 0), (95, 0)], railway="rail")
    pl = make(m, rails=True)
    plan = place_land.plan(pl)
    tree = next(p for p in plan if p["role"] == "fruit_tree")
    patch = next(p for p in plan if "orchard" in p)
    x, y, _ = patch["place"]
    got = place_land.build(pl, edits={patch["id"]: {"place": [x, y+20]}})
    assert {"id": patch["id"], "why": "rail"} in got["left"]
    bad = tree | {"place": [0., 0., 0.]}
    got = place_land.build(pl, edits={tree["id"]: bad})
    assert {"id": tree["id"], "why": "rail"} in got["left"]
    assert all(abs(p["place"][1]) > 2.6 for p in got["pieces"] if p["kind"] == "plant")


def test_preview_replaces_only_the_coarse_orchard():
    m = maps.Map(1)
    m.area(m.box(0, 0, 145, 110), landuse="orchard")
    m.node((0, 0), natural="tree")
    rd = place_fit.work_out(lambda: make(m))
    base = world_check.prepare(rd)
    coarse = next(p for p in base.solids.items if p.name.startswith("woods/") and abs(p.at[0]) < 60)
    single = next(p for p in base.solids.items if p.name.startswith("trees/"))
    orchard = next(p for p in place_land.plan(rd) if "orchard" in p)
    additions = [dict(kind="plant", id=str(i), place=p.at, turn=0., size=[4, 4, 5])
                 for i, p in enumerate((coarse, single))]
    def overlaps(rows):
        extra = world_check.planned(rows, rd.place.terrain)
        return {f.piece for f in world_check.check(base, pieces=extra) if f.code == "overlap"}
    assert overlaps(additions) == {"0", "1"}
    assert overlaps([orchard, *additions]) == {"1"}
    assert overlaps(additions) == {"0", "1"}
