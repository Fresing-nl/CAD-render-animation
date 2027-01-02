"""1046b. Checks in the wall's local metre frame."""
import numpy as np
import pytest

from fresing_render.core import wall_details as W


def test_route():
    wall = W.Wall(5, 6, ((1, 3, 1, 3), (3.3, 4.5, 2, 4)))
    for kind in ('water', 'gas', 'rain', 'clips', 'ivy'):
        m = W.draw(wall, kind, (2, .22), (2, 5))
        x, y, z = np.array(m.V).T
        assert min(z) >= 0 and min(x) < 1 and max(z) > 4.9
        for a, b, c, d in wall.holes:
            assert not ((a < x) & (x < b) & (c < z) & (z < d)).any()
    with pytest.raises(ValueError):
        W.draw(wall, 'water', (2, .22), (2, 2))
    with pytest.raises(ValueError):
        W.draw(W.Wall(5, 5, ((0, 5, 2, 3),)), 'gas', (2, .2), (2, 4))


def test_growth():
    wall = W.Wall(6, 6)
    def plant(month, amount):
        return W.draw(wall, 'vine', (2, .8), (3, 4), month=month, density=amount)
    bare, thin, thick = plant(1, 1), plant(7, .2), plant(7, 1)
    assert 0 < len(bare.V) < len(thick.V) and len(thin.V) < len(thick.V)
    assert min(p[2] for p in thick.V) == pytest.approx(0, abs=.02)
    assert thick.V == plant(7, 1).V
