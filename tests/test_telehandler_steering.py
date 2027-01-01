"""The site and the turning telehandlers steer with the frame's cylinder, tie rods and arms (task 0891d, round 2): the wheels turn on upright pins, nothing of it goes through the frame."""
import numpy as np
import pytest

import bpy                                                       # noqa: F401  (mathutils)
from mathutils.bvhtree import BVHTree

from fresing_render.core.vehicles import machine_frame as F, modular as M
from fresing_render.core.vehicles.machine_parts import telehandler_17 as T17
from test_machine_steering import link, test_rods_meet_the_arms as rods_meet

STARTS = ("site_17m", "site_14m", "rotating_16m", "rotating_30m")


@pytest.mark.parametrize("start", STARTS)
def test_the_rods_meet_and_the_inner_wheel_turns_42(start):
    rods_meet(start)
    lay = F.FRAME.layout(F.starts()[start][1])
    s = lay.rig.solve({"steer": lay.steer_move.hi})
    assert 22 < s.value["wheel_fr"] < s.value["wheel_fl"] - 5
    assert np.degrees(link(lay, "f")[1].off) < 8.5                 # so far off what rolls without rubbing: their tyres are wide, the rods short
    for steer in ("all", "front"):
        got = F.FRAME.layout({**F.starts()[start][1], "steer": steer})
        s = got.rig.solve({"steer": got.steer_move.hi})
        assert T17.MOST_TURN - 2 < s.value["wheel_fl"] <= T17.MOST_TURN + .1, steer
    k, _q, (_x, y, z), _g = link(lay, "f")
    axle = next(p for p in lay.pieces() if p.module.id == "axle")
    pins = [p for p in M.model_of(axle, "close", False, F.BUDGET).parts if p.name == "KINGPIN"]
    assert len(pins) == 4
    for p in pins:                                               # they stand upright on the line the wheel's node turns about, above and below its hub
        c = (p.V.max(0) + p.V.min(0)) / 2
        assert abs(c[0]) < 1e-3 and abs(abs(c[1]) - y) < 1e-3 and abs(p.V[:, 2]).min() > k.tall - .02


def _trees(lay, want, level="near"):
    out = {}
    for pc in lay.pieces():
        if want(pc):
            for p in M.placed(M.model_of(pc, level, True, F.BUDGET), pc).parts:
                if len(p.T):
                    out.setdefault((pc.module.id, p.name), []).append(BVHTree.FromPolygons(p.V.tolist(), p.T.tolist()))
    return out


@pytest.mark.parametrize("start", ("site_17m", "rotating_16m"))
@pytest.mark.parametrize("turn", (0.0, 1.0))
def test_nothing_of_it_goes_through_the_frame(start, turn):
    base = F.starts()[start][1]
    lay = F.FRAME.layout({**base, "to_steer": turn * F.FRAME.layout(base).steer_move.hi})
    moves = _trees(lay, lambda p: p.module.id in ("steer_barrel", "steer_rod", "steer_tie", "steer_knuckle"))
    fixed = _trees(lay, lambda p: p.module.id in ("boom_carrier", "cross_chassis", "wheel"))
    axle = {k: v for k, v in _trees(lay, lambda p: p.module.id == "axle").items() if k[1] != "AXLE"}               # (the cylinder's feet stand on its tube)
    hit = {(a, b) for a, A in moves.items() for b, B in {**fixed, **axle}.items() if not a[1].startswith("STEERING CYLINDER FOOT") and not (a[0] == "steer_knuckle" and b[0] in ("wheel", "axle")) and any(p.overlap(q) for p in A for q in B)}
    assert not hit, sorted(hit)
