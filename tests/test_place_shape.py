SECS = 2      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

from fresing_render.core.place_shape import Shape, from_json


def test_inlet():
    s = Shape("LINES", [(-100, -100), (-100, 100), (-20, 100), (-20, 0), (20, 0),
                        (20, 100), (100, 100), (100, -100)])
    assert not s.fault() and s.box() == (-100, -100, 100, 100)
    assert s.area_m2() == 36000
    assert s.inside(np.array([-100, -50, 0, 20, 101]), 50).tolist() == [True, True, False, True, False]
    np.testing.assert_allclose(s.cut_line([(-150, 50), (150, 50)]),
                               [[(-100, 50), (-20, 50)], [(20, 50), (100, 50)]])
    assert from_json(s.to_json()) == s
    assert from_json("", 500, 300).area_m2() == 150000


def test_disk():
    s = Shape("CIRCLE", (), 50)
    assert s.area_m2() == math.pi * 2500
    np.testing.assert_allclose(s.cut_line([(-60, 30), (0, 30), (80, 30)]), [[(-40, 30), (0, 30), (40, 30)]])
    assert not s.cut_line([(-60, 50), (80, 50)])
    assert s.inside(30, 40) and not s.inside(30, 41)


@pytest.mark.parametrize("s", [Shape("CIRCLE", (), 24), Shape("CIRCLE", (), 6001),
                               Shape("LINES", [(0, 0), (50, 50)]),
                               Shape("LINES", [(0, 0), (80, 80), (0, 50), (50, 0)]),
                               Shape("LINES", [(0, 0), (100, 0), (50, 0), (50, 100)])])
def test_bad(s):
    assert s.fault()
