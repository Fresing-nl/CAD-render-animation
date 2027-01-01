"""Nothing of a crane goes through anything else of it (task 0897a): the timber crane, the stiff boom, the ones on rails and taken off at the rear, and
the three for vans; 1,800 at random, folded, over the bed and at work."""
from __future__ import annotations

SECS = 876      # until a run has recorded it (task 1022)

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core.vehicles import truck_frame, van_frame                            # noqa: E402
import crane_through as X                                                                  # noqa: E402

SPLIT_FROM = "test_cranes_through"  # a lane run that picks that file picks this one too
ALL = [(truck_frame, i) for i in X.KINDS["truck"][1:]] + [(van_frame, i) for i in X.KINDS["van"]]


def test_no_kind_is_forgotten():
    assert {m.id for m in truck_frame.modules("crane")} == set(X.KINDS["truck"]) and {m.id for m in van_frame.modules("crane")} == set(X.KINDS["van"])


@pytest.mark.parametrize("F,i", ALL, ids=[i for _f, i in ALL])
@pytest.mark.parametrize("seed", range(3))
def test_nothing_goes_through_anything(F, i, seed):
    bad = X.bad_at_random(F.module("crane", i), 40 + seed, 86)
    assert bad == [], bad[:3]
