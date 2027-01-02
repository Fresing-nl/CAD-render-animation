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
    with pytest.raises(ValueError):
        W.draw(wall, 'vine', (2, .8), (2, .095))


@pytest.mark.parametrize("kind", W.KINDS)
def test_detail(kind):
    m = W.draw(W.Wall(6, 6), kind, (.35, 3.2), (5.7, 5.8), depth=2.)
    p = m.pack()
    assert p.triangles() and np.isfinite(p.V).all()
    assert np.isfinite(p.UV).all()
    assert p.V[:, 2].min() >= -1e-6
    if kind in ('washing', 'ivy', 'span', 'awning', 'banner', 'tarp'):
        assert max(m.free.values()) > .001


def test_pavement():
    for kind in ('washing', 'span', 'awning', 'banner'):
        with pytest.raises(ValueError):
            W.draw(W.Wall(5, 6), kind, (.1, 1.), (4.9, 1.8))
    wall = W.Wall(6, 6, ((1.3, 2.6, 0, 2.31),))
    for k in ('scaffold', 'net', 'hoarding'):
        m = W.draw(wall, k, (.1, .2), (5.9, 5.8))
        x, y, z = np.array(m.V).T
        assert not ((1.3 < x) & (x < 2.6) & (z < 2.31)).any()
    span = W.draw(wall, 'span', (3, 5), (3, 5), across=-10.)
    assert min(p[2] for p in span.V) == pytest.approx(5-.085*9.86, abs=.013)
    assert min(p[1] for p in span.V) >= -10.00001
