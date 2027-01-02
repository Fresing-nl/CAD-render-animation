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


def fit(m, ways=True):
    data = mapdata.read(json.dumps(m.data()).encode())
    options = place_details.Options(frozenset(place_details.PARTS) if ways else place_details.DEFAULTS)
    return place_fit.work_out(lambda: real_place.make(data, sample.LAT, sample.LON, 120), details=options)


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


def home():
    m = sample._new(1)
    m.street([(-90, 0), (90, 0)], "residential")
    m.put(m.box(1, 16, 10, 9), building="house")
    return fit(m, False)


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
