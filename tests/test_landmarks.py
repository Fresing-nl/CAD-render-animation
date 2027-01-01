"""1035n. Test the returned points, including clearance holes and movable pieces."""
import numpy as np
import pytest

from fresing_render.core import landmarks as lm


def points(model):
    return np.vstack([p["co"] for p in model.parts.values()])


@pytest.mark.parametrize("key, size, height", [
    ("eiffel", 125, 330), ("khufu", 230.33, 138.5), ("golden", 2737, 227),
    ("erasmus", 802, 139), ("tower", 940*.3048, 213*.3048), ("forth", 2528, 110),
    ("sydney", 1149, 134), ("brandenburg", 62.5, 26), ("arc", 44.82, 49.54),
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


def test_hinges_raise_the_free_ends_without_moving_the_shore():
    for key, names, height in (("tower", ("leaf/-1", "leaf/1"), 40), ("erasmus", ("leaf",), 65)):
        closed = lm.build(key)
        raised = lm.build(key, opening=100)
        for name, p in raised.parts.items():
            v = p["co"]
            if name in names:
                assert v[:, 2].max() > height
                assert v[:, 2].min() < closed.site.deck[2]
                # Rigid transformation, including attached rails.
                d = np.linalg.norm(np.diff(v,axis=0),axis=1)
                np.testing.assert_allclose(d, np.linalg.norm(np.diff(closed.parts[name]["co"],axis=0),axis=1), atol=1e-8)
            else:
                np.testing.assert_array_equal(v, closed.parts[name]["co"])


def test_four_piers_reach_the_cornice_and_both_vaults_are_open():
    m = lm.build("arc")
    for s in (-1, 1):
        p = m.parts[f"pier/{s}"]["co"]
        for side in (-1, 1):
            assert p[(p[:,1]*side>10),2].max() >= 39
        assert np.min(np.abs(p[p[:,2]<14,1])) >= 4
        assert np.min(np.abs(p[p[:,2]<14,0])) >= 7
    assert m.parts["vault"]["co"][:,2].min() == pytest.approx(21.88)
