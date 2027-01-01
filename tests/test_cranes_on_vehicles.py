"""A crane goes through nothing of the vehicle it stands on (task 0897a): whole trucks at random, folded, over the bed and at work, on the
drawn shapes – and what the app says about it."""
from __future__ import annotations

SECS = 305      # until a run has recorded it (task 1022)

import random
import re

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                              # noqa: E402
from fresing_render.core.vehicles import truck_frame                            # noqa: E402
import crane_through as X                                                                  # noqa: E402


def refused(e):
    t = str(e)
    assert 12 < len(t) < 260 and "\n" not in t and (t[0].isupper() or t[0].isdigit()) and not re.search(r"\b(None|dict|_[a-z]+_)\b", t), t


@pytest.mark.parametrize("seed", range(4))
def test_on_a_whole_truck(seed):
    F, rnd, n, seen, bad = truck_frame, random.Random(900 + seed), 0, set(), []
    while n < 45:
        M = F.module("crane", rnd.choice(X.KINDS["truck"]))
        ch = X.choices_at_random(rnd, M, skip=("turn", "reach", "lift"))
        try:
            sp = V.change(V.new("truck", design="truck_site"), body=rnd.choice(("flat", "flat", "tractor", "tipper")))
            sp = V.change(sp, axles=rnd.choice(("4x2", "6x2", "6x4", "8x4", "10x4")), **ch)
        except ValueError as e:
            refused(e)
            continue
        if sp.get("crane") != M.id:
            continue
        n += 1
        seen.add(M.id)
        got = X.through_vehicle(F.FRAME.layout(sp))
        if got:
            bad.append((M.id, sorted(got)[:4], {k: x for k, x in sp.items() if k.startswith("crane") or k in ("body", "axles")}))
    assert bad == [], (len(bad), bad[:3])
    assert len(seen) >= 4
