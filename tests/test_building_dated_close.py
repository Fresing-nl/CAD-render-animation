"""1018r. At close each dated addition must survive the triangle limit."""

import numpy as np
import pytest
from test_building_grow import example

from fresing_render.core import building_draw as D, building_grow as H

SPLIT_FROM = "test_building_dated"


@pytest.mark.parametrize("key", sorted(H.rules()))
def test_dated_close(key):
    b = example(key)
    (item,) = H.items(b)
    slot = item["part"] or "growth/" + key
    d = D.draw(b, "close")
    assert d.level == D.CLOSE and not d.said
    assert d.mesh.triangles() <= D.MOST[D.CLOSE]
    assert all(put.pack.triangles() <= D.SHARED_MOST for put in d.puts)
    assert d.slots.count(slot) == 1
    selected = d.mesh.tag // D.STEP == d.slots.index(slot)
    points = d.mesh.V[np.repeat(selected, d.mesh.N)]
    assert len(points) and np.isfinite(points).all()
