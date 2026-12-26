"""Task 0532a: ``joints._batch(scene, objs=…)`` – several joints in the CAD pose of their own chains.

When the chains of the parts a batch touches already stand in their CAD pose (0488's ``chain_reason``), the batch poses
nothing: one scene update on the way out instead of the whole model into its CAD pose and back (two updates of
0.85 s each beside the stress model). A part read later in the batch whose chain is not in its CAD pose turns the
batch into the whole-model pose there. Every case runs the chain way and the old whole-model way (forced) and the
projects must come out the same (``test_joint_own_chain.both``).
"""

import math
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from test_joint_own_chain import LINKAGE, Y, X, Z, addon, both, fresh, ob, pos, update  # noqa: E402,F401

from fresing_render.blender import joints, linkages  # noqa: E402


@pytest.fixture()
def updates(monkeypatch):
    n = {"n": 0}
    real = joints._update

    def counted(scene):
        n["n"] += 1
        real(scene)
    monkeypatch.setattr(joints, "_update", counted)
    return n


def _stack_batch(sc):
    boom, pin, tr = ob(sc, "BOOM.ASM"), ob(sc, "BOOM.PIN"), ob(sc, "TROLLEY.ASM")
    w = ob(sc, "WHEEL", 1)
    with joints._batch(sc, objs=[boom, pin, tr, w]):
        joints.create(sc, "ROTATE", [boom], pos(pin), Y, name="Boom", ref=pin)
        joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley", base=ob(sc, "BOOM"))
        joints.create(sc, "ROTATE", [w], pos(w), Y, name="Wheel", ref=w)
        joints.create(sc, "SLIDE", [tr], pos(tr), Z, name="Lift")          # rides on Trolley (a stack, made inside)
        joints.create(sc, "ROTATE", [ob(sc, "WHEEL", 0)], pos(ob(sc, "WHEEL", 0)), Y, name="Wheel 2")  # (met later)
        joints.set_follows(sc, joints.find(sc, "Wheel 2"), "Wheel", ratio=1.0)
        w2 = joints.world_of(sc, joints.find(sc, "Lift").frame)
        sc["fr_test_lift_world"] = [v for row in w2 for v in row]


def _move(sc):
    for name, v in (("Boom", math.radians(25)), ("Trolley", 0.4), ("Wheel", math.radians(90)), ("Lift", 0.15)):
        joints.set_value(joints.find(sc, name), v, use_limits=False)


def test_a_batch_of_joints_on_their_own_chains_is_the_same_with_one_update(updates):
    joints.BATCH_STATS.clear()
    both(_stack_batch, moved=_move)
    chain, forced = joints.BATCH_STATS[-2], joints.BATCH_STATS[-1]
    assert chain["chain"] and chain["whole_at"] == -1, chain
    assert chain["grown"] > 0                              # (WHEEL 0 was checked when first met)
    assert not forced["chain"]
    sc = fresh()
    updates["n"] = 0
    _stack_batch(sc)
    assert updates["n"] == 1                               # (the whole pose: in and out = 2, plus what it sets)
    lift = joints.find(sc, "Lift")
    update()
    got = [v for row in lift.frame.matrix_world for v in row]
    assert max(abs(a - b) for a, b in zip(got, sc["fr_test_lift_world"])) < 2e-5   # world_of in the batch = after


def test_a_part_met_later_whose_chain_is_moved_turns_the_batch_whole():
    def work(sc):
        boom, pin = ob(sc, "BOOM.ASM"), ob(sc, "BOOM.PIN")
        joints.create(sc, "ROTATE", [boom], pos(pin), Y, name="Boom", ref=pin)
        update()
        joints.set_value(joints.find(sc, "Boom"), math.radians(20), use_limits=False)
        update()
        w = ob(sc, "WHEEL", 1)
        with joints._batch(sc, objs=[w]):
            joints.create(sc, "ROTATE", [w], pos(w), Y, name="Wheel", ref=w)
            tr = ob(sc, "TROLLEY.ASM")                     # on the boom, which is not at 0
            joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley", base=ob(sc, "BOOM"))
    joints.BATCH_STATS.clear()
    both(work, moved=_move_two)
    st = joints.BATCH_STATS[0]
    assert st["chain"] and st["whole_at"] == 2 and "Boom" in st["why"], st


def _move_two(sc):
    joints.set_value(joints.find(sc, "Trolley"), 0.3, use_limits=False)
    joints.set_value(joints.find(sc, "Wheel"), 1.0, use_limits=False)


def test_a_batch_on_a_mechanism_link_takes_the_whole_pose():
    def work(sc):
        crank = ob(sc, "FOURBAR.CRANK.ASM")
        linkages.create(sc, "FOURBAR", [[ob(sc, "FOURBAR.COUPLER.ASM")], [ob(sc, "FOURBAR.ROCKER.ASM")], [crank]],
                        base=ob(sc, "FOURBAR.BASE.ASM"), drive=crank)
        update()
        m = sc.fresing.mechanisms[0]
        link = next(ln.empty for ln in m.links if ln.empty is not None)
        rocker = ob(sc, "FOURBAR.ROCKER.ASM")
        other = ob(sc, "CRANK.CRANK.ASM")
        with joints._batch(sc, objs=[link, rocker]):
            joints.create(sc, "ROTATE", [other], pos(other), Y, name="Other crank")
    joints.BATCH_STATS.clear()
    both(work, path=LINKAGE)
    st = joints.BATCH_STATS[0]
    assert not st["chain"] and "mechanism" in st["why"], st


def test_tracks_and_reels_set_up_the_same():
    from fresing_render.blender import spool, tracks

    def work_tracks(sc):
        tracks.set_up_test_model(sc)

    def work_spool(sc):
        spool.set_up_test_model(sc)
    for work, path in ((work_tracks, "test_tracks.step"), (work_spool, "test_spool.step")):
        joints.BATCH_STATS.clear()
        both(work, path=os.path.join(os.path.dirname(__file__), "data", path))
        assert joints.BATCH_STATS and joints.BATCH_STATS[0]["chain"], joints.BATCH_STATS
