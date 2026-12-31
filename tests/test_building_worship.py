"""1035l. Invented buildings only."""
import numpy as np
import pytest

from fresing_render.core.building_kinds import worship as W


@pytest.mark.parametrize("kind", W.TYPES)
def test_street_and_close(kind):
    sizes = []
    for level in ("block", "light", "full"):
        d = W.draw(kind, level=level)
        p = d.whole()
        assert np.isfinite(p.V).all() and np.isfinite(p.UV).all()
        assert p.V[:, 2].min() == 0
        assert p.V[:, 2].max() > 3
        assert all(d.place(tag)[0] for tag in set(p.tag))
        sizes.append(d.triangles())
    assert 0 < sizes[0] < sizes[1] < sizes[2]
