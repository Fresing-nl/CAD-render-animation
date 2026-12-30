"""The detailed metro cars and trams have the real ones' sizes (task 0905d2; cut from ``test_city_looks.py``, which took ten minutes on GitHub)."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

import city_measure as C                                                               # noqa: E402

SPLIT_FROM = "test_city_looks"                                                         # a lane run that picks that file picks this one too


@pytest.mark.parametrize("design", list(C.CARS))
def test_a_car_has_the_real_one_s_sizes(design):
    assert not [r[:4] for r in C.table(design) if not r[5]]
