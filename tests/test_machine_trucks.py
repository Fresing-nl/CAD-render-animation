"""Forklifts and warehouse trucks (task 0891c): what only they do. (Parts through each other, loose parts, weights: ``test_machine_frame.py`` for every kind.)"""
import sys
from pathlib import Path

import bpy  # noqa: F401 - brings mathutils
import numpy as np
import pytest

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[1] / "tools")]
from fresing_render.core import vehicles as V                                                  # noqa: E402
from fresing_render.core.vehicles import machine_frame as F, modular as M                      # noqa: E402

KINDS = ("reach_truck", "order_picker", "stacker", "stacker_agv", "pallet_walk", "pallet_ride", "pallet_hand", "tow_tractor", "side_loader", "four_way", "carried", "bent_aisle", "truck_e3", "truck_e4",
         "truck_ic", "truck_old", "truck_mid", "truck_heavy", "truck_steel", "truck_rough")


def start(name, **more):
    d = F.starts()[name][1]
    return V.change(d, **more) if more else d


def parts(sp, only=None, level="near"):
    return [p for pc in F.FRAME.layout(sp).pieces() if only is None or only(pc) for p in M.placed(M.model_of(pc, level, False, F.BUDGET), pc).parts if len(p.V)]


def test_every_kind_is_there_with_two_ready_ones_and_waits_for_the_owner():
    have = F.starts()
    for k in KINDS:
        got = [i for i, (_l, sp) in have.items() if sp["design"] == "machine_" + k]
        assert len(got) >= 2, k
        assert not getattr(V.design("machine_" + k), "offered", False), k


@pytest.mark.parametrize("name,lift", [("pallet_walk_1_6t", .125), ("pallet_ride_2t", .125), ("pallet_hand_2_5t", .12)])
def test_a_pallet_truck_s_forks_rise_on_their_rollers(name, lift):
    """The forks go up because their rollers are pushed down: the rocker still holds the roller and hangs in the fork at both ends."""
    tops = []
    for z in (0.0, lift):
        sp = start(name, to_lift=z)
        fork, rocker = (np.concatenate([p.V for p in parts(sp) if p.name == n]) for n in ("FORK", "ROLLER ROCKER"))
        axle = F.FRAME.layout(sp).axles[0]
        assert np.hypot(rocker[:, 0] - axle.x, rocker[:, 2] - axle.r).min() < .035           # (its round end, drawn about the axle)
        assert rocker[:, 2].max() < fork[:, 2].max() and rocker[:, 2].max() > fork[:, 2].min()
        tops.append(fork[:, 2].max())
    assert tops[1] - tops[0] == pytest.approx(lift, abs=.001)


def test_a_reach_truck_carries_a_wide_load_over_its_legs():
    narrow, wide = start("reach_1_6t", tool_load="cartons"), start("reach_1_6t", tool_load="big_bag")
    up = lambda sp: F.FRAME.layout(sp).pose["lift"]                                                         # noqa: E731
    legs = max(p.V[:, 2].max() for p in parts(wide) if p.name == "LEG")
    assert up(narrow) < .15 and up(wide) > legs - .02


def test_trolleys_follow_one_behind_the_other():
    sp = start("tow_tractor_6t", arm_count_=4)
    at = lambda sp: [F.FRAME.layout(sp).state.at(f"trolley_{k}", next(n for n in F.FRAME.layout(sp).rig.nodes.values() if n.id == f"trolley_{k}").at) for k in range(1, 5)]        # noqa: E731
    line, bent = at(sp), at(V.change(sp, to_curve=20))
    step = lambda P: [np.linalg.norm(np.subtract(a, b)) for a, b in zip(P, P[1:])]                          # noqa: E731
    assert all(b[0] < a[0] for a, b in zip(line, line[1:])) and np.ptp([p[1] for p in line]) < 1e-6
    assert max(step(line)) - min(step(line)) < 1e-6 and step(bent) == pytest.approx(step(line), abs=.12) and abs(bent[-1][1]) > .5


def test_a_four_way_drives_sideways_and_a_bent_one_swings():
    lay = F.FRAME.layout(start("x_four_4t", to_steer=90))
    ways = [lay.state.M[n][:3, 0] for a in lay.axles for n in a.wheels.values()]
    assert len(ways) >= 3 and all(abs(d[0]) < 1e-6 for d in ways)
    a, b = (F.FRAME.layout(start("x_bent_2t", to_steer=s)) for s in (0.0, 90.0))
    head = lambda q: q.state.at(*q.rig.head)                                                                # noqa: E731
    assert head(a)[1] == pytest.approx(0, abs=1e-6) and abs(head(b)[1]) > .6


def test_the_page_shows_every_kind_at_both_ends():
    import truck_page as P
    used = set()
    for _i, _t, _a, shots, sizes, _l in P.KINDS:
        used |= {F.starts()[q[1]][1]["design"].removeprefix("machine_") for q in shots}
        assert len(shots) >= 6 and sizes
        assert any("to_lift" in q[2] or "to_curve" in q[2] for q in shots)
    assert set(KINDS) <= used


@pytest.mark.parametrize("kind", KINDS)
def test_from_afar_it_keeps_its_mast_and_forks_when_they_are_turned(kind):
    """The 300 triangles one sees from afar reach as far as the machine itself, tilted, slid out or steered too (they lost all that was turned)."""
    from fresing_render.core.vehicles import far as FAR
    name = next(i for i, (_l, sp) in F.starts().items() if sp["design"] == "machine_" + kind)
    moves = {q.id: q for q in F.FRAME.layout(start(name)).rig.moves}
    for pose in ({}, {"to_" + q: moves[q].hi for q in ("tilt", "reach") if q in moves}, {"to_steer": moves["steer"].hi * .6} if "steer" in moves else {}):
        sp = start(name, **pose)
        P = FAR.shell(F.make(sp, "near"), 300)[0]
        Q = np.concatenate([p.V for p in parts(sp)])
        assert len(P) <= 300
        assert np.abs(P.reshape(-1, 3).min(0) - Q.min(0)).max() < .25 and np.abs(P.reshape(-1, 3).max(0) - Q.max(0)).max() < .25, pose


@pytest.mark.parametrize("kind", KINDS)
def test_signs_and_names_lie_on_a_sheet(kind):
    """Every badge, name and sign found ground under all its edges, in every size (names hung over their hood's edge)."""
    from fresing_render.core.vehicles.machine_parts import _lift as L
    name = next(i for i, (_l, sp) in F.starts().items() if sp["design"] == "machine_" + kind)
    f = next(q for q in F.FRAME.fields(start(name)) if q.id == "size")
    for o in f.options:
        L.MISFITS.clear()
        parts(start(name, size=o.id), lambda pc: pc.kind not in ("tool", "line", "ram"), "near")
        assert not L.MISFITS, (o.id, L.MISFITS)


@pytest.mark.parametrize("kind", KINDS)
def test_with_its_dearest_load_it_stays_within_the_limits(kind):
    """The limits are for a machine with what it carries: the ready one and the largest size, with every load that fits."""
    d = next(sp for i, (_l, sp) in F.starts().items() if sp["design"] == "machine_" + kind)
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
