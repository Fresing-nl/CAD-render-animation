"""1035h. Invented reaches in local metres. No requests."""
import numpy as np
import pytest

from fresing_render.core import river_data as data, river_shape as river


def test_runoff_and_flow():
    y, x = np.indices((5, 5))
    assert data.catchment(abs(x - 2) + y, 100, (0, 2)) == pytest.approx(.25)
    assert data.flow(None, 31.536, 1000).q == pytest.approx(1)
    assert data.flow({"DIS_AV_CMS": "0"}, 1, 100).q == 0
    assert data.flow({"DIS_AV_CMS": "nan"}, 1, 100).source == "catchment guess"


def test_map_and_lake():
    r = river.build("a", [(0, 0), (50, 0), (100, 0)], [14, 15, 2],
                    widths=[5, 6, 8], tags={"width": "4"}, lake=4,
                    features=[dict(id="f", xy=(50, 0), tags={"waterway": "waterfall", "height": "30 ft"})])
    assert np.all(np.diff(r.levels) <= 0)
    assert r.levels[-1] == 4
    assert r.widths[[0, -1]].tolist() == [5, 8]
    assert len(r.drops) == 1
    assert r.drops[0].height == pytest.approx(9.144)
