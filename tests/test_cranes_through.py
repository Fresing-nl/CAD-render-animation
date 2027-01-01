"""Nothing of a crane goes through anything else of it (task 0897a): every kind, every size, folded, over the bed and at work, 3,000 chosen at random –
here the loader crane, in ``test_cranes_through_kinds.py`` the others."""
from __future__ import annotations

SECS = 1227      # until a run has recorded it (task 1022)

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core.vehicles import kit, modular, truck_frame as F                    # noqa: E402
import crane_through as X                                                                  # noqa: E402

M = F.module("crane", "loader")


def test_the_measurement_sees_a_boom_in_the_column():
    v = modular.values(M, {**{f.id: modular.first(f) for f in M.fields}}, {**X.ON_TRUCK, "crane_at": "behind_cab"})
    g = X.groups(v)
    assert {"stand", "column", "main", "outer", "hung"} <= set(g) and X.crossings(v) == set()
    a, b = kit.rbox("A", "steel", (1, .1, .1), (0, 0, 0), 0, 0), kit.rbox("B", "steel", (.1, 1, .1), (0, 0, .04), 0, 0)
    assert X.tree([a]).overlap(X.tree([b])) and not X.tree([a]).overlap(X.tree([b.moved(t=(0, 0, .2))]))


@pytest.mark.parametrize("seed", range(12))
def test_nothing_goes_through_anything(seed):
    bad = X.bad_at_random(M, 700 + seed, 100)
    assert bad == [], bad[:3]
