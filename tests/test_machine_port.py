"""Port machines · dimensions and container handling (0891e). See port_checks.py for the shared tests."""

SECS = 38      # until a run has recorded it (task 1022)
import math

import bpy  # noqa: F401
import numpy as np

from fresing_render.core.vehicles import machine_frame as F, modular as M
from machine_hits import hits, loose
from port_checks import new


def box_of(kind, only=(), **choices):
    lay = F.FRAME.layout(new(kind, **choices))
    P = np.concatenate([p.V for pc in lay.pieces() if not only or pc.kind in only for p in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts])
    return P.min(0), P.max(0), lay


def test_the_reach_stacker_has_the_size_of_a_real_one():
    lo, hi, _lay = box_of("reach_stacker", size="45", to_raise=0.0)
    assert abs(hi[0] - lo[0] - 12.29) < .20 and abs(hi[2] - 4.66) < .08                   # length over all, boom down
    lo, hi, _lay = box_of("reach_stacker", ("body", "wheel", "tyre"), size="45")
    assert abs(hi[1] - lo[1] - 4.19) < .45                                                # its mirrors stand out of 4.19
    _lo, hi, _lay = box_of("reach_stacker", size="45", to_raise=65.0, to_extend=6.9)
    assert abs(hi[2] - 18.9) < .4


def test_the_container_hangs_level_whatever_the_boom_does():
    for a in (20.0, 45.0, 65.0):
        lay = F.FRAME.layout(new("reach_stacker", tool_load="c40", to_raise=a, to_extend=2.0))
        node, at = "frame_shift", np.zeros(3)
        up = lay.state.at(node, at + (0, 0, 1)) - lay.state.at(node, at)
        assert math.degrees(math.acos(min(1.0, float(up[2])))) < .01


def test_with_a_container_it_is_carried_clear_of_the_ground_and_of_the_machine():
    lay = F.FRAME.layout(new("reach_stacker", tool_load="c40"))
    low = min(p.V[:, 2].min() for pc in lay.pieces() if pc.kind == "tool" for p in M.placed(M.model_of(pc, "near", False, F.BUDGET), pc).parts)
    assert low > .02 and not hits(lay) and not lay.clashes


def test_the_frame_reaches_from_20_to_40_feet_and_its_beams_stay_in_each_other():
    q = next(m for m in F.FRAME.layout(new("reach_stacker")).rig.moves if m.id == "long")
    for long in (q.lo, q.hi):
        lay = F.FRAME.layout({**new("reach_stacker"), "to_long": long})
        y = [float(lay.state.at(f"lock_{s}_front", next(p.at for p in lay.rig.puts if p.on == f"lock_{s}_front"))[1]) for s in ("left", "right")]
        assert abs(y[0] - y[1] - long) < .02 and not [q for q in loose(lay) if "BEACON" not in q[0]]
