"""Farm poses and pasture checks, without Blender."""
import numpy as np
import pytest

from fresing_render.core import life_herd as herd


@pytest.mark.parametrize("species", herd.SIZE)
def test_sections(species):
    for code in (0, 144, 40031):
        meshes = [herd.shape(code, far, species) for far in (True, False)]
        assert len(meshes[0][0]) < len(meshes[1][0])*.65
        for points, faces, colours in meshes:
            assert points.shape == colours.shape
            assert np.isfinite(points).all() and points[:, 2].min() == 0
            assert np.min(colours) >= 0 and np.max(colours) <= 1
            assert all(len(set(f)) == len(f) and 0 <= min(f) <= max(f) < len(points) for f in faces)


def test_rump_rises_before_shoulders():
    def height(code, x):
        p = herd.shape(code, False, "cow")[0]
        return p[abs(p[:, 0]-x) < .1, 2].max()
    half = herd.RISE+34
    assert height(half, -.55) > height(herd.REST, -.55)+.45
    assert height(half, .5) < height(herd.LOOK, .5)-.45
