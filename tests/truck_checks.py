"""What every forklift and warehouse truck must keep (task 0891c), shared by ``test_machine_trucks*.py``: seen from afar, its signs, its weight in triangles."""
import sys
from pathlib import Path

import bpy  # noqa: F401 - brings mathutils
import numpy as np

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "tools")]
from fresing_render.core import vehicles as V                                                  # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, modular as M                      # noqa: E402

from test_machine_frame import STARTS  # noqa: E402

WAREHOUSE = ("reach_truck", "order_picker", "stacker", "stacker_agv", "pallet_walk", "pallet_ride", "pallet_hand", "tow_tractor")
SPECIAL = ("side_loader", "four_way", "carried", "bent_aisle")
SMALL = ("truck_e3", "truck_e4", "truck_ic", "truck_old")
BIG = ("truck_mid", "truck_heavy", "truck_steel", "rough")
POSES = (1, 2, 3, 4)                                              # random machines per kind, each a test of its own so that a job can take a share
KINDS = WAREHOUSE + SPECIAL + SMALL + BIG


def start(name, **more):
    d = STARTS[name][1]
    return V.change(d, **more) if more else d


def parts(sp, only=None, level="near"):
    return [p for pc in F.FRAME.layout(sp).pieces() if only is None or only(pc) for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts if len(p.V)]


def from_afar(kind):
    """The 300 triangles one sees from afar reach as far as the machine itself, tilted, slid out or steered too (they lost all that was turned)."""
    from fresing_render.core.vehicles import far as FAR
    name = next(i for i, (_l, sp) in STARTS.items() if sp["design"] == "machine_" + kind)
    moves = {q.id: q for q in F.FRAME.layout(start(name)).rig.moves}
    for pose in ({}, {"to_" + q: moves[q].hi for q in ("tilt", "reach") if q in moves}, {"to_steer": moves["steer"].hi * .6} if "steer" in moves else {}):
        sp = start(name, **pose)
        P = FAR.shell(F.make(sp, "near"), 300)[0]
        Q = np.concatenate([p.V for p in parts(sp)])
        assert len(P) <= 300
        assert np.abs(P.reshape(-1, 3).min(0) - Q.min(0)).max() < .25 and np.abs(P.reshape(-1, 3).max(0) - Q.max(0)).max() < .25, pose


def signs(kind):
    """Every badge, name and sign found ground under all its edges, in its smallest, usual and largest size (names hung over their hood's edge)."""
    from fresing_render.core.vehicles.machine_parts import _lift as L
    name = next(i for i, (_l, sp) in STARTS.items() if sp["design"] == "machine_" + kind)
    f = next(q for q in F.FRAME.fields(start(name)) if q.id == "size")
    ids = [o.id for o in f.options]
    for i in dict.fromkeys((ids[0], F.FRAME.read(start(name))["size"], ids[-1])):
        L.MISFITS.clear()
        parts(start(name, size=i), lambda pc: pc.kind not in ("tool", "line", "ram"), "near")
        assert not L.MISFITS, (i, L.MISFITS)


def dearest(kind):
    """The limits are for a machine with what it carries: the ready one and the largest size, with every load that fits."""
    d = next(sp for i, (_l, sp) in STARTS.items() if sp["design"] == "machine_" + kind)
    fields = {q.id: q for q in F.FRAME.fields(d)}
    for size in {F.FRAME.read(d)["size"], fields["size"].options[-1].id}:
        sp = V.change(d, size=size)
        load = next((q for q in F.FRAME.fields(sp) if q.id == "tool_load"), None)
        for o in load.options if load else ():
            if F.FRAME.why_not(F.FRAME.read(sp), "tool_load", o.id):
                continue
            t = V.change(sp, tool_load=o.id)
            for level, most in (("close", 200_000), ("near", 60_000)):
                n = sum(len(p.T) for p in parts(t, level=level))
                assert n <= most, (size, o.id, level, n)


def starts(kinds):
    return [i for i, (_l, sp) in STARTS.items() if sp["design"][len("machine_"):] in kinds]


def whole(name):
    """What ``test_machine_frame.py`` asks of every ready machine it draws: its triangles, one size at every level, nothing hanging in the air."""
    import test_machine_frame as T
    from test_machine_frame_whole import test_nothing_hangs_in_the_air
    T.every_level(name)
    test_nothing_hangs_in_the_air(name)
    smooth(name, *(75, 55 if name == "b_ship_25t" else 25) if name.startswith("b_") else ())


def smooth(name, most=60, painted=12):
    """``tools/smooth_check.py`` on the machine as one sees it from close by: no more uneven places than it had when it landed (the 3.5 t he approved has up to 75)."""
    import smooth_check
    P = [p for p in F.make(STARTS[name][1], "close").parts if p.name != "BAG"]             # (what it carries is 0891h's)
    got, _out = smooth_check.check(P)
    seen = [q for q in got if P[q.index].mat == "body"]
    assert len(got) <= most and len(seen) <= painted, "\n".join(q.text() for q in [*seen, *got][:20])


def stands(kind, seed):
    """A random machine of this kind in a random pose: nothing stands in something else."""
    import test_machine_frame as T
    T.nothing_stands_in_something_else("machine_" + kind, seed, 1)
