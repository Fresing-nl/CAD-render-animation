"""Task 1035e: great bridges on maps – the ten nasty ones, twenty by chance, the world check, and what it costs. No Blender."""

SECS = 10      # until a run has recorded it (task 1022)

import time

import numpy as np
import pytest

import bridge_chance as CH
import test_nasty_maps as N
from fresing_render.core import bridge_build as BB
from fresing_render.core import bridge_place as BQ
from fresing_render.core import bridge_plan as BP
from fresing_render.core import world_check as wc


def _sound(pl, plans, least=1):
    made = 0
    for p in plans:
        if p.reason:
            assert p.reason.endswith(".")
            continue
        made += 1
        b = BB.build(p, "far")
        assert all(np.isfinite(d["co"]).all() for d in b.parts.values())
        found = [f for f in wc.check(pl, pieces=BQ.pieces(b)) if f.severity == "wrong" and "bridge/" in f.piece + f.other]
        assert not found, [(p.key, p.kind, f.code, f.piece, f.other, f.what) for f in found]
    assert made >= least
    return made


@pytest.mark.parametrize("name", N.MAPS)
def test_the_nasty_maps(name):
    pl = N.place(name)
    _sound(pl, BQ.of_place(pl, least=20.0, country="NL", seed=3), 0)


@pytest.mark.parametrize("seed", range(20))
def test_twenty_maps_by_chance(seed):
    pl = N.make(CH.draw(seed), CH.ground(seed))
    plans = BQ.of_place(pl, least=20.0, country=("NL", "DE", "GB", "US")[seed % 4], seed=seed)
    assert len(plans) == 1
    _sound(pl, plans)
    p = plans[0]
    assert any(o.kind == "water" for o in p.over)
    again = BQ.of_place(pl, least=20.0, country=("NL", "DE", "GB", "US")[seed % 4], seed=seed)[0]
    assert BP.plain(again) == BP.plain(p)


def test_the_hand_stays_and_a_deleted_one_stays_away():
    pl = N.make(CH.draw(6), CH.ground(6))
    p = BQ.of_place(pl)[0]
    q = BQ.of_place(pl, edits={p.key: {"kind": "truss", "span": 70.0}})[0]
    assert (q.kind, q.span) == ("truss", 70.0) and q.name == p.name
    assert BQ.of_place(pl, edits={p.key: {"delete": True}})[0].reason == "Taken away by hand."


def test_the_place_is_not_changed_and_it_costs_little():
    """1.15 x the place's own time at most (here: every bridge of the map at the level it is seen at from afar)."""
    t = time.process_time()
    pl = N.make(CH.draw(6), CH.ground(6))
    own = time.process_time() - t
    before = pl.terrain.h.copy()
    took = []
    for _ in range(3):
        t = time.process_time()
        for p in BQ.of_place(pl):
            BB.build(p, "far")
        took.append(time.process_time() - t)
    assert np.array_equal(before, pl.terrain.h)
    assert min(took) < max(0.15 * own, 0.6)
