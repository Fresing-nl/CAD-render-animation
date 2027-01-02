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
