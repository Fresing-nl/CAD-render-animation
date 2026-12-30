"""1018m – the edge of a café, in metres in the opening's own frame."""
import numpy as np
import pytest

from fresing_render.core import building_pieces as P


def check(pack):
    assert 0 < pack.triangles() <= 40000
    assert np.isfinite(pack.V).all() and np.isfinite(pack.UV).all()
    assert len(pack.V) == len(pack.UV) == pack.N.sum()
    assert (pack.N >= 3).all()


@pytest.mark.parametrize('which', range(4))
def test_parasol(which):
    def make(shut):
        return P.single('life/parasol', 2.4, 2.6, which, shut, level=P.CLOSE)[1].shared
    a, b = make(False), make(True)
    for p in (a, b):
        check(p)
        assert p.V[:, 2].min() == 0
        assert p.V[:, 2].max() == pytest.approx(2.6)
    assert np.ptp(b.V[:, 0]) < .75
    x, y, z = a.V.T
    assert np.ptp(x) == pytest.approx(2.4, abs=.05)
    # A gore bows below the chord joining its tips.
    tips = z[(x > 1.19) & (z > 2.1)]
    middle = z[(abs(x - 1.024) < .01) & (abs(y - .424) < .01)]
    assert middle.min() < tips.max() - .02
    assert not P.single('life/parasol', 2.4, 2.6, which, False, level=P.FULL)[1].shared.triangles()
