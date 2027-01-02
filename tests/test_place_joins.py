"""1050a · Small controls from the twelve invented squares."""

import json
import sys
from pathlib import Path

import numpy as np
import pytest

from fresing_render.core import mapdata, place_details, place_fit, real_place, real_shapes

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_test_places as sample  # noqa: E402

SECS = 10


def fit(m, ways=True, street="OFF"):
    data = mapdata.read(json.dumps(m.data()).encode())
    options = place_details.Options(frozenset(place_details.PARTS) if ways else place_details.DEFAULTS)
    return place_fit.work_out(lambda: real_place.make(data, sample.LAT, sample.LON, 120), details=options, street=street)


def share(rd, x, y, kind):
    t = rd.place.terrain
    a = t.channels["s_grass"] if kind == "blades" else t.paint[next(i for i, s in enumerate(t.slots) if s.kind == kind)]
    return a[real_shapes.Grid.of(t).cell(x, y)]


def test_path_leaves_the_square_and_comes_back():
    m = sample._new(1)
    m.way([(-80, 0), (80, 0), (80, 20), (-80, 20)], highway="footway")
    paths = fit(m).details.meshes
    assert len({p.name for p in paths}) == len(paths) == 2
    assert sorted(round(np.mean(np.asarray(p.vertices)[:, 1])) for p in paths) == [0, 20]


def test_both_pavements_on_both_arms_of_a_split_street():
    m = sample._new(1)
    m.street([(-90, 0), (0, 0), (90, 0)], "residential", sidewalk="both")
    m.street([(0, -90), (0, 0), (0, 90)], "primary")
    paths = fit(m).details.meshes
    assert len({p.name for p in paths}) == len(paths) == 4
    assert len({tuple(np.sign(np.mean(p.vertices, axis=0)[:2])) for p in paths}) == 4


def test_referred_footbridge_keeps_its_paint_and_says_why():
    m = sample._new(1)
    m.way([(-47, -15), (47, -15)], highway="footway", bridge="yes", surface="concrete")
    m.way([(-47, 15), (47, 15)], highway="path", surface="sand")
    rd = fit(m)
    assert any("way/1" in note and "60 m" in note for note in rd.notes)
    assert not any("1035" in note for note in rd.notes)
    assert share(rd, 0, -15, "concrete") == 1
    assert share(rd, 0, 15, "grass") == 1
    assert [p.name for p in rd.details.meshes] == ["way/2"]


@pytest.mark.parametrize("tags", [dict(railway="rail"), dict(highway="service", service="driveway", surface="gravel")])
def test_lifting_a_path_does_not_remove_the_other_strip(tags):
    m = sample._new(1)
    m.way([(-90, 0), (90, 0)], highway="path", surface="sand")
    m.way([(0, -90), (0, 90)], **tags)
    rd = fit(m)
    assert share(rd, 0, 0, "gravel") == 1
    assert share(rd, 24, 0, "grass") == 1


def home(street="OFF"):
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "residential")
    m.put(m.box(1, 16, 10, 9), building="house")
    return fit(m, False, street)


def test_moving_the_path_to_the_door_also_moves_the_garden_threshold():
    rd = home()
    garden, = rd.extras.by_house.values()
    assert garden.path[0] == pytest.approx(rd.details.doors["way/2"])
    assert garden.door[:2] == pytest.approx(garden.path[0])


def test_grass_does_not_grow_through_the_forecourt():
    rd = home()
    drive, = [p for p in rd.details.meshes if p.name.endswith("/drive")]
    x, y = np.asarray(drive.vertices)[:, :2].mean(0)
    assert share(rd, x, y, "blades") == 0
    assert share(rd, -9, 10, "blades") == 1


def test_no_grass_on_gravel_shoulder():
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "secondary", width="7.5")
    rd = fit(m)
    # 3.75 m half road plus 1.5 m shoulder. Both vertices feed the last 25 cm.
    assert share(rd, 0, 5, "blades") == share(rd, 0, 6, "blades") == 0
    assert share(rd, 0, 8, "blades") == 1


def test_airfield_fence_uses_mesh_unless_the_map_says_otherwise():
    m = sample._new(1)
    m.area(m.box(0, 20, 160, 50), aeroway="aerodrome")
    m.way([(-70, 9), (70, 9)], barrier="fence")
    m.way([(-70, 18), (70, 18)], barrier="fence", material="wood")
    m.way([(-70, -18), (70, -18)], barrier="fence")
    rd = fit(m)
    assert {round(st.points[0][1]): st.style for st in rd.place.terrain.stamps} == {9: "mesh", 18: "wood", -18: "wood"}


def test_the_rail_note_counts_lines_not_rails():
    m = sample._new(1)
    for y in (0, 7):
        m.way([(-70, y), (70, y)], railway="rail")
    assert any("2 railway lines" in s and "gravel" in s for s in fit(m).notes)


@pytest.mark.parametrize("angle", [0.0, .6, 1.57, 2.4])
def test_runway_ink_follows_a_clipped_paved_strip(angle):
    m = sample._new(1)
    m.area(m.box(0, 0, 800, 36, angle), aeroway="runway", surface="asphalt")
    rd = fit(m, False)
    ink, = [p for p in rd.details.meshes if p.kind == "runway"]
    co = np.asarray(ink.vertices)
    assert ink.finishes == "white" and ink.faces
    assert np.abs(co[:, :2]).max() <= rd.place.terrain.rect[2]
    u, v = co[:, :2] @ (np.cos(angle), np.sin(angle)), co[:, :2] @ (-np.sin(angle), np.cos(angle))
    assert 16 < max(v) < 18 and -18 < min(v) < -16
    assert (np.abs(v) < .5).any()
    assert np.diff(np.sort(u[np.abs(v) < .5])).max() > 20  # centre dashes have gaps
    assert np.all((co[:, 2] > 0) & (co[:, 2] < .05))
    assert any("guess" in note and "runway" in note for note in rd.notes)


def test_no_stripes_guessed_over_grass_or_explicitly_unmarked_paving():
    m = sample._new(1)
    m.area(m.box(0, -20, 800, 30), aeroway="runway", surface="grass")
    m.area(m.box(0, 20, 800, 30), aeroway="runway", surface="concrete", markings="no")
    assert not fit(m).details.meshes


def test_made_truss_is_counted_and_no_longer_reported_as_a_gap():
    from fresing_render.blender.make_place import result_words
    from fresing_render.core import terrain

    m = sample._new(1)
    m.street([(-220, 0), (-125, 0)], "secondary")
    m.street([(-125, 0), (125, 0)], "secondary", bridge="yes", layer=1, bridge__structure="truss")
    m.street([(125, 0), (220, 0)], "secondary")
    m.way([(0, -220), (0, 0), (0, 220)], waterway="river", width=154)
    t = terrain.Terrain.new(320, 320, 1)
    x, y = t.grid(t.whole())
    z = 10 + 7*np.clip((abs(x)-78)/45, 0, 1) + .001*y
    data = mapdata.read(json.dumps(m.data()).encode())

    def draw(on):
        return place_fit.work_out(lambda: real_place.make(data, sample.LAT, sample.LON, 320, ground=z),
                                  details=place_details.Options(frozenset(on)))

    off = draw([])
    assert any("bridge left open" in note for note in off.notes)
    rd = draw(["bridges", "seams"])
    assert len(rd.details.bridges) == 1
    assert not any("bridge left open" in note for note in rd.notes)
    assert "1 bridge" in result_words(rd.place, rd)
    # The road hides only complete grid faces. Cover the last face on
    # either bank too. Its green top stands 8 cm through the asphalt.
    ground = rd.place.terrain
    ix = real_shapes.Grid.of(ground).cell
    mask = ground.channels["fr_road_openings"]
    for end in (-125, 125):
        for x in (end - 1, end):
            assert mask[ix(x, 2)] and mask[ix(x, -3)]
            assert not mask[ix(x, 4)]
    assert not mask[ix(0, 0)]  # keep the river bed


def test_a_second_gap_with_the_same_name_and_a_half_built_span_still_count():
    from fresing_render.core.place_extras import Extras

    e = Extras()
    for ids in ({"a"}, {"b"}, {"c", "d"}):
        e.bridge_gaps[len(e.left.get("bridge", ()))] = ids
        e.leave("bridge", "a bridge", "too long")
    e.covered({"a", "c"})
    assert len(e.left["bridge"]) == 2
    e.covered({"c", "d"})
    assert len(e.left["bridge"]) == 1


@pytest.mark.parametrize("reverse", [True, False])
def test_a_path_stopping_at_the_road_meets_its_pavement(reverse):
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "residential")
    line = [(0, -90), (0, -5), (0, -1), (0, 0)]
    m.way(line[::-1] if reverse else line, highway="footway")
    rd = fit(m)
    path, = rd.details.meshes
    assert np.max(np.asarray(path.vertices)[:, 1]) == pytest.approx(-4.55, abs=.05)
    assert np.min(np.asarray(path.vertices)[:, 1]) < -50


def test_a_marked_crossing_and_a_through_path_stay_whole():
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "residential")
    m.way([(0, -90), (0, 0)], highway="footway", footway="crossing")
    m.way([(15, -90), (15, 0), (15, 90)], highway="footway")
    a, b = fit(m).details.meshes
    assert abs(np.max(np.asarray(a.vertices)[:, 1])) < .01
    assert np.max(np.asarray(b.vertices)[:, 1]) > 50


def test_the_late_street_trees_respect_the_drive(monkeypatch):
    from fresing_render.core import place_street

    drive, = [p for p in home().details.meshes if p.name.endswith("/drive")]
    x, y = np.asarray(drive.vertices)[:, :2].mean(0)

    def plan(*args, **kwargs):
        return {"pieces": [dict(id=key, kind="tree", place=(u, y, 0), turn=0, variant=1, size=(2, 2, 6))
                           for key, u in (("drive", x), ("verge", x+15))]}

    monkeypatch.setattr(place_street, "build", plan)
    rd = home("MANY")
    assert [p.id for p in rd.things] == ["verge"]
    assert any("1 street tree" in note for note in rd.notes)


def test_a_path_continued_by_a_second_map_way_keeps_the_shared_end():
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "residential")
    m.way([(0, -90), (0, 0)], highway="footway")
    m.way([(0, 0), (0, 90)], highway="footway")
    a, b = fit(m).details.meshes
    assert abs(np.max(np.asarray(a.vertices)[:, 1])) < .01
    assert abs(np.min(np.asarray(b.vertices)[:, 1])) < .01


def test_runway_ink_follows_the_wear_switch():
    m = sample._new(1)
    m.area(m.box(0, 0, 800, 36), aeroway="runway", surface="asphalt")
    data = mapdata.read(json.dumps(m.data()).encode())
    opts = place_details.Options(place_details.DEFAULTS - {"wear"})
    rd = place_fit.work_out(lambda: real_place.make(data, sample.LAT, sample.LON, 120), details=opts)
    assert not rd.details.meshes
    assert not any("runway" in message for message in rd.notes)


def test_woodland_track_stops_at_asphalt_without_a_kerb():
    from fresing_render.core import roads

    m = sample._new(1)
    m.street([(-90, -17), (0, -17), (90, -17)], "unclassified")
    m.way([(0, -17), (0, 10), (20, 77)], highway="path", surface="gravel")
    rd = fit(m)
    path, = rd.details.meshes
    road = roads.roads(rd.place.terrain)[0]
    assert not road.kerb_h
    assert np.min(np.asarray(path.vertices)[:, 1]) == pytest.approx(-17 + road.half, abs=.05)
