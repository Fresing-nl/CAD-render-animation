"""Port machines (task 0891e): every size, look and choice goes together and stays light, nothing stands in something else or hangs loose at both ends of
every movement, and the real sizes (``tasks/0891/REF-port.md``) come out."""
import math

import bpy                                                       # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, machine_frame as F, modular as M
from machine_hits import hits, loose

KINDS = ("reach_stacker", "empty_handler", "container_forklift", "log_handler", "terminal_tractor", "harbour_crane")
MOST = {"close": 200000, "near": 60000, "light": 6000}
DEEP = .020                                                      # as the tools' own test


def new(kind, **choices):
    d = V.design("machine_" + kind)
    sp = V.new(d.kind, design=d.id, **{k: v for k, v in choices.items() if k == "size"})
    for k, v in choices.items():
        if k != "size":
            sp = V.change(sp, **{k: v})
    return sp


def sizes(kind):
    return [k.id for k in F.module("machine", kind).sizes]


def looks_of(kind):
    """The machine as it is and once with every other module of its own."""
    m = F.module("machine", kind)
    return [{}] + [{r: i} for r in ("body", "run", "place", "arm", "tool") for i in m.has.get(r, ())[1:] if i]


def triangles(lay, level):
    return sum(len(p.T) for pc in lay.pieces() for p in M.model_of(pc, level, False, F.BUDGET).parts)


@pytest.mark.parametrize("kind", KINDS)
def test_every_size_and_look_goes_together_and_is_light(kind):
    for c in [*({"size": s} for s in sizes(kind)), *looks_of(kind)[1:]]:
        lay = F.FRAME.layout(new(kind, **c))
        assert not lay.clashes, (c, [q.text for q in lay.clashes])
        for level in ("near", "light"):
            assert triangles(lay, level) <= MOST[level], (c, level, triangles(lay, level))
    assert triangles(F.FRAME.layout(new(kind)), "close") <= MOST["close"]


@pytest.mark.parametrize("kind", KINDS)
def test_no_piece_is_thinned(kind):
    """Past its own limit ``modular.model_of`` thins a piece: every bevel then catches the light wrongly (found with 57 triangles too many)."""
    for c in looks_of(kind):
        lay, seen = F.FRAME.layout(new(kind, **c)), set()
        for pc in lay.pieces():
            m, b = pc.module, pc.module.budget or F.BUDGET[pc.kind]
            if m.id.startswith("port_") and (m.id, pc.v.key()) not in seen:
                seen.add((m.id, pc.v.key()))
                for i, level in enumerate(("close", "near")):
                    with kit.at_level(level):
                        n = sum(len(p.T) for p in m.make(pc.v.at(level, False)).parts)
                    assert n <= b[i], (c, m.id, level, n, b[i])


@pytest.mark.parametrize("kind", KINDS)
def test_nothing_stands_in_something_else_or_hangs_loose(kind):
    for c in [*({"size": s} for s in sizes(kind)), *looks_of(kind)[1:]]:
        lay = F.FRAME.layout(new(kind, **c))
        assert not hits(lay, nodes=True), (c, hits(lay, nodes=True))
        assert not [q for q in loose(lay) if "BEACON" not in q[0]], (c, loose(lay))


@pytest.mark.parametrize("kind", KINDS)
def test_every_movement_is_clear_at_both_ends(kind):
    sp = new(kind)
    for q in F.FRAME.layout(sp).rig.moves:
        for end in (q.lo, q.hi):
            lay = F.FRAME.layout({**sp, "to_" + q.id: end})
            got = [h for h in hits(lay, nodes=True) if h[1] > DEEP]
            assert not lay.clashes and not got, (q.id, end, [c.text for c in lay.clashes], got)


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
