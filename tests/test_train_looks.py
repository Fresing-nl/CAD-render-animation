"""The detailed trains (task 0905b): real sizes, steps in depth, the three levels, one shape for equal parts."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")

import train_measure as T                                                              # noqa: E402
from fresing_render.core import vehicles as V                                          # noqa: E402
from fresing_render.core.vehicles import modular, train_frame as F                     # noqa: E402
from fresing_render.core.vehicles.trains import _look                                  # noqa: E402

MADE = (("head", "loco_cab"), ("body", "loco_box"), ("gear", "electric"), ("end", "screw"), ("thing", "pantograph"), ("thing", "gear_box"), ("thing", "plough"), ("thing", "battery"))


@pytest.fixture(scope="module")
def loco():
    return T.loco()


def test_the_locomotive_has_the_real_one_s_sizes():
    wrong = [r[:4] for r in T.table() if not r[5]]
    assert not wrong


def test_nothing_is_a_line_on_paint():
    """The owner's rule of depth (0885): every piece stands before or behind its neighbour."""
    wrong = [s for s in T.steps() if s[1] is None or s[1] < s[2]]
    assert not wrong


def test_white_in_front_red_behind_at_both_ends(loco):
    lay, ps = loco
    heads = sorted(((p.at[0], m) for p, m in ps if p.module.id == "loco_cab"), key=lambda q: -q[0])
    for (_x, m), end in zip(heads, ("front", "rear")):
        want = {F.LAMPS[end, "white"]: 3, F.LAMPS[end, "red"]: 2}
        assert {f: sum(q.function == f for q in m.lamps) for f in want} == want, end
    assert all(q.at[0] > 8 for q in heads[0][1].lamps) and all(q.at[0] < -8 for q in heads[1][1].lamps)


def test_no_broken_shape_at_any_level(loco):
    lay, _ps = loco
    for p in lay.pieces():
        if (p.module.role, p.module.id) in MADE:
            was = None
            for level in ("close", "near", "light"):
                m = modular.model_of(p, level, False, F.BUDGET)
                Q = np.concatenate([q.V for q in m.parts])
                assert np.isfinite(Q).all() and all(np.isfinite(q.N).all() and len(q.T) and q.T.max() < len(q.V) for q in m.parts), (p.module.id, level)
                box = np.concatenate([Q.min(0), Q.max(0)])                                # coarser, not smaller: the outline does not jump when the level changes
                assert was is None or p.module.id in ("screw", "battery") or np.abs(box - was).max() < (.16 if level == "near" else .55), (p.module.id, level, (box - was).round(2))
                was = box if was is None else was


def test_equal_pieces_are_drawn_once_and_nobody_s_copy_changes_another(loco):
    lay, _ps = loco
    p = next(q for q in lay.pieces() if q.module.id == "wheelset")
    a, b = (p.module.make(p.v.at("near", False)) for _ in range(2))
    assert a.parts[0] is not b.parts[0] and a.parts[0].V is b.parts[0].V
    a.parts[0].mat = "other"
    a.parts.pop()
    c = p.module.make(p.v.at("near", False))
    assert len(c.parts) == len(b.parts) and c.parts[0].mat == b.parts[0].mat != "other"


def test_thinning_keeps_the_limit_and_the_shape():
    from fresing_render.core.vehicles import machine_kit as M
    ball = M.ball_box((-1, -1, -1), (1, 1, 1), .4)
    was, M.DETAIL[0] = M.DETAIL[0], "close"
    try:
        full = M.cast("BALL", "castiron", ball, .02)
        n = len(full.T)
        got = _look.within([full], n // 3)
    finally:
        M.DETAIL[0] = was
    P = np.concatenate([q.V for q in got])
    assert sum(len(q.T) for q in got) <= n // 3 and np.abs(np.abs(P).max(0) - 1).max() < .03
    assert _look.within([full], n) == [full]


def test_the_raised_pantograph_reaches_the_wire():
    sp = V.new(F.module("start", "electric").kind, design="rail_electric")
    q = F.FRAME.layout(sp)
    p = next(x for x in q.pieces() if x.module.id == "pantograph")
    for reach in (1.2, 1.95, 2.6):
        v = modular.values(p.module, {**{f.id: getattr(p.v, f.id) for f in p.module.fields}, "up": "yes", "reach_up": reach}, {n: getattr(p.v, n) for n in p.module.asks})
        m = p.module.make(v.at("close", False))
        top = max(x.V[:, 2].max() for x in m.parts if x.name.startswith(("CONTACT", "PANTO HORN")))
        assert abs(top - p.module.high(v)) < .06, reach
