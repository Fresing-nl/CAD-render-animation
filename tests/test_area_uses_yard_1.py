"""1037f – 200 layouts per use of a yard (core/area_gen.py, core/area_gen_uses)."""

SECS = 158      # until a run has recorded it (task 1022)

import pytest

pytest.importorskip("bpy")
from test_area_gen import work_numbers  # noqa: E402

SPLIT_FROM = "test_area_gen"


@pytest.mark.parametrize("use", "building cable concrete containers council".split())
def test_goods_belong_to_work(use):
    work_numbers("yard", use)
