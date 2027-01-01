"""Locomotive shapes and options at each level of detail (0905c1)."""
from __future__ import annotations

SECS = 197      # until a run has recorded it (task 1022)

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import modular, train_frame as F
from fresing_render.core.vehicles.kit import triangles
from test_train_locos import LOCOS, MINE

SPLIT_FROM = "test_train_locos"


@pytest.mark.parametrize("design", [*LOCOS, "diesel_hood", "diesel_dutch", "shunter_three", "shunter_two", "shunter_battery", "us_six"])
def test_no_broken_shape_and_no_shape_too_heavy(design):
    lay = F.FRAME.layout(V.new("rail_loco", design=f"rail_{design}"))
    assert not lay.clashes
    whole = dict.fromkeys(("close", "near", "light"), 0)
    for p in lay.pieces():
        was = None
        for level in whole:
            m = modular.model_of(p, level, False, F.BUDGET)
            whole[level] += triangles(m.parts)
            if p.module.id not in MINE:
                continue
            Q = np.concatenate([q.V for q in m.parts])
            assert np.isfinite(Q).all() and all(np.isfinite(q.N).all() and len(q.T) and q.T.max() < len(q.V) for q in m.parts), (p.module.id, level)
            box = np.concatenate([Q.min(0), Q.max(0)])                                    # coarser, not smaller: the outline does not jump when the level changes
            assert was is None or np.abs(box - was).max() < (.16 if level == "near" else .60), (p.module.id, level, (box - was).round(2))
            was = box if was is None else was
    assert whole["close"] <= 300_000 and whole["near"] <= 60_000 and whole["light"] <= 6_000, whole


@pytest.mark.parametrize("design,choices", [
    ("shunter_new", {"body_cab": "middle"}), ("shunter_new", {"body_cab": "end"}), ("shunter_new", {"body_cab": "front", "body_skirt": "flat"}), ("shunter_new", {"body_hood_high": .45}), ("shunter_new", {"body_hood_wide": 2.6}),
    ("shunter_new", {"body_cab_long": 3.2}), ("shunter_new", {"gear_axles": "4"}), ("shunter_new", {"front": "auto"}), ("diesel_six", {"head_cooler": "no"}), ("diesel_six", {"length": 22.5}), ("diesel_six", {"front": "screw"}),
    ("electric_six", {"body_side": "filters"}), ("electric_six", {"length": 20.5}), ("electric_six", {"front": "auto"})])
def test_what_one_can_choose_is_drawn(design, choices):
    sp = V.change(V.new("rail_loco", design=f"rail_{design}"), **choices)
    lay = F.FRAME.layout(sp)
    for p in lay.pieces():
        if p.module.id in MINE:
            for level in ("close", "light"):
                m = modular.model_of(p, level, False, F.BUDGET)
                assert m.parts and all(np.isfinite(q.V).all() for q in m.parts), (p.module.id, level)
