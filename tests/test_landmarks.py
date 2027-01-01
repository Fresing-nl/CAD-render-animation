"""1035n. Test the returned points, including clearance holes and movable pieces."""
import numpy as np
import pytest

from fresing_render.core import landmarks as lm


def points(model):
    return np.vstack([p["co"] for p in model.parts.values()])


@pytest.mark.parametrize("key, size, height", [
    ("eiffel", 125, 330), ("khufu", 230.33, 138.5),
    ("brandenburg", 62.5, 26), ("arc", 44.82, 49.54),
    ("pisa", None, 56.67), ("atomium", None, 102), ("colosseum", 189, 48)])
def test_extents_and_mesh(key, size, height):
    counts = []
    for detail in ("far", "normal", "near"):
        m = lm.build(key, detail)
        v = points(m)
        assert np.isfinite(v).all() and m.notice and "\n" not in m.notice
        assert v[:, 2].max() == pytest.approx(height, rel=.01)
        if size:
            assert np.ptp(v[:, 0]) == pytest.approx(size, rel=.01)
        for p in m.parts.values():
            assert p["loops"].size == p["counts"].sum()
            assert 0 <= p["loops"].min() <= p["loops"].max() < len(p["co"])
            assert 0 <= p["mat"].min() <= p["mat"].max() < len(m.materials)
            assert len(p["smooth"]) == len(p["mat"]) == len(p["counts"])
        counts.append(m.triangles)
    assert 0 < counts[0] < counts[1] < counts[2]
