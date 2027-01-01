"""Task 0860h: the last two of four batches of 250 quay numbers (core/area_gen.py; the rules: tests/test_area_gen.py).

    ~/venv/bin/python -m pytest -q tests/test_area_many_quay_more.py
"""

SECS = 177      # until a run has recorded it (task 1022)

import pytest

pytest.importorskip("bpy")
from test_area_gen import a_thousand  # noqa: E402

SPLIT_FROM = "test_area_gen"


@pytest.mark.parametrize("part", range(2, 4))
def test_a_thousand_numbers_are_never_wrong(part):
    a_thousand("quay", part)
