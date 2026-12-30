"""Task 0936: a few of the random lifts of ``two_cranes_agree.py`` (200 of them were run by hand: the report of 0936)."""

from __future__ import annotations

import random

import pytest

pytest.importorskip("bpy")

import multi_sea_scenes as M  # noqa: E402
import two_cranes_agree as A  # noqa: E402
from test_lifting_sea import registered  # noqa: E402,F401

SPLIT_FROM = "test_two_cranes_agree_0936"


@pytest.mark.parametrize("kind", A.KINDS)
def test_panel_check_sheet_and_film_say_the_same(kind):
    sc, _it = A.scene(kind)
    rnd, bad = random.Random(936 + A.KINDS.index(kind)), []
    for _ in range(2 if kind in ("quay", "one") else 1):
        print(A.one(sc, M.first(sc), kind, rnd, bad))
    assert not bad, bad
