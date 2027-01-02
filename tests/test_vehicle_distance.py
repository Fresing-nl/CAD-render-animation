"""1048a – distance shapes are made from the exact near shape that goes into the file."""
import bpy
import numpy as np

from fresing_render.core.vehicles import bake, spec


def test_distance_shape_round_trip(tmp_path):
    sp = spec.new("van", design="van_draft")
    data = bake.cached(sp, str(tmp_path))
    near, distant = data["near"], data["distant"]
    assert 0 < len(distant["T"]) < len(near["T"])
    assert data["meta"]["names"]["near"] == data["meta"]["names"]["distant"]
    for a in (near, distant):
        assert a["T"].min() >= 0 and a["T"].max() < len(a["V"])
    for key in ("lamp", "zone", "mat"):
        assert set(distant[key]) == set(near[key])
    assert near["V"][:, 2].min() == distant["V"][:, 2].min()
    again = bake.load(str(tmp_path / bake.file_name(sp)))
    for k, v in distant.items():
        np.testing.assert_array_equal(again["distant"][k], v)
