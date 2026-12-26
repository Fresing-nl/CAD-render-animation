"""Task 0488a: the other joint callers pose only their own chain; the part tree is kept through a joint.

Each caller runs twice – the chain way and the old whole-model way (forced, as in ``test_joint_own_chain.py``) – and
the projects must come out the same. Then: what was posed does not grow with parts the edit does not touch, and the
kept part tree (``logic.cached_tree``) survives a joint's move but never a re-parent, a new / removed / renamed object
or a model update that keeps the object count.
"""

import math

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

from fresing_render.blender import build, copy, cylinders, joints, linkages, logic, place  # noqa: E402
from test_joint_own_chain import (CRANE, LINKAGE, LUFFER, X, Y, _big, _luffer_obs, _move_some, addon, both,  # noqa: E402,F401
                                  fast_all, fresh, ob, pos, update)


def _cyl(sc):
    from test_cylinders import B0, R00, at, first_of  # noqa: PLC0415 - the cylinder test's own set-up
    rb, rr = _luffer_obs(sc, "BASE.PIN")[0], _luffer_obs(sc, "ARM.ROD.PIN")[0]
    c, _notes = cylinders.create(sc, [first_of(sc, "CYL.BARREL", 0.24)], [first_of(sc, "CYL.ROD", 0.24)],
                                 (at(B0, 0.0), Y, rb), (at(R00, 1.2), -Y, rr))
    return c


def _luff(sc):
    from test_cylinders import P0, at  # noqa: PLC0415
    return joints.create(sc, "ROTATE", _luffer_obs(sc, "ARM.ASM"), at(P0, 0.6), Y, name="Luff")


# ---------------------------------------------------------------------------------------------------------------------
# joints: remove and set_base
# ---------------------------------------------------------------------------------------------------------------------

def _remove_and_rebase(sc):
    boom, pin, tr = ob(sc, "BOOM.ASM"), ob(sc, "BOOM.PIN"), ob(sc, "TROLLEY.ASM")
    joints.create(sc, "ROTATE", [boom], pos(pin), Y, name="Boom", ref=pin)
    joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley", base=ob(sc, "BOOM"))
    joints.create(sc, "SLIDE", [tr], pos(tr), Vector((0, 0, 1)), name="Lift")         # rides on Trolley
    w = ob(sc, "WHEEL", 1)
    joints.create(sc, "ROTATE", [w], pos(w), Y, name="Wheel", ref=w)
    joints.CHAIN_STATS.clear()
    joints.set_base(sc, joints.find(sc, "Wheel"), ob(sc, "BOOM"))
    joints.remove(sc, joints.find(sc, "Trolley"))                   # Lift goes down onto the boom
    joints.remove(sc, joints.find(sc, "Wheel"))


def test_remove_and_set_base_are_the_same_and_touch_only_their_chain():
    stats, (js, _obs) = both(_remove_and_rebase, moved=_move_some)
    ok, why = fast_all(stats)
    assert ok, why
    assert len(stats) == 3 and max(s["chain"] for s in stats) < 25
    assert set(js) == {"Boom", "Lift"}
    assert js["Lift"][2] == "BOOM"


def test_removing_a_joint_not_at_zero_takes_the_whole_way():
    def work(sc):
        tr = ob(sc, "TROLLEY.ASM")
        joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley")
        joints.set_value(joints.find(sc, "Trolley"), 0.2, use_limits=False)
        update()
        joints.CHAIN_STATS.clear()
        joints.remove(sc, joints.find(sc, "Trolley"))
    stats, _ = both(work)
    assert [s["fast"] for s in stats] == [False] and "not at 0" in stats[0]["why"]


# ---------------------------------------------------------------------------------------------------------------------
# cylinders and mechanisms
# ---------------------------------------------------------------------------------------------------------------------

def _cylinder_work(sc):
    _luff(sc)
    update()
    joints.CHAIN_STATS.clear()
    c = _cyl(sc)
    update()
    name = c.name
    with joints.cad_pose(sc, objs=cylinders.pose_objs(cylinders.find(sc, name))):
        cylinders.estimate(sc, cylinders.find(sc, name))
    c = cylinders.rebuild(sc, cylinders.find(sc, name), rod_carrier=cylinders.find(sc, name).pin.parent)
    update()


def test_a_cylinder_is_made_rebuilt_the_same_and_touches_only_its_chain():
    stats, _ = both(_cylinder_work, path=LUFFER,
                    moved=lambda sc: joints.set_value(joints.find(sc, "Luff"), math.radians(-15), use_limits=False))
    ok, why = fast_all(stats)
    assert ok, why
    assert len(stats) >= 3 and max(s["chain"] for s in stats) < 40
    sc = bpy.context.scene
    c = sc.fresing.cylinders[0]
    assert c.full_stroke > 0.1


def test_removing_a_cylinder_is_the_same():
    def work(sc):
        _luff(sc)
        c = _cyl(sc)
        update()
        joints.CHAIN_STATS.clear()
        cylinders.remove(sc, c)
    stats, (_js, obs) = both(work, path=LUFFER, moved=_move_some)
    assert stats and all(s["fast"] for s in stats), stats
    assert not bpy.context.scene.fresing.cylinders


def test_a_cylinder_in_drive_mode_takes_the_whole_way():
    sc = fresh(LUFFER)
    _luff(sc)
    c = _cyl(sc)
    update()
    cylinders.set_mode(sc, c, "DRIVE")
    assert cylinders.pose_objs(sc.fresing.cylinders[0]) is None


def test_a_mechanism_is_made_and_removed_the_same_and_touches_only_its_chain():
    def work(sc):
        crank = ob(sc, "FOURBAR.CRANK.ASM")
        m = linkages.create(sc, "FOURBAR", [[ob(sc, "FOURBAR.COUPLER.ASM")], [ob(sc, "FOURBAR.ROCKER.ASM")],
                                            [crank]], base=ob(sc, "FOURBAR.BASE.ASM"), drive=crank)
        update()
        c = ob(sc, "CRANK.CRANK.ASM")
        linkages.remove(sc, m)
        update()
        joints.create(sc, "ROTATE", [c], pos(c), Y, name="Other crank")
    stats, (js, _obs) = both(work, path=LINKAGE, moved=_move_some)
    ok, why = fast_all(stats)
    assert ok, why
    assert max(s["chain"] for s in stats) < 60
    assert not bpy.context.scene.fresing.mechanisms and set(js) == {"Other crank"}


# ---------------------------------------------------------------------------------------------------------------------
# Place and copy
# ---------------------------------------------------------------------------------------------------------------------

def test_place_moving_a_joint_with_its_parts_is_the_same():
    def work(sc):
        tr = ob(sc, "TROLLEY.ASM")
        joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley")
        update()
        joints.CHAIN_STATS.clear()
        place.move(sc, [tr], Matrix.Translation((0.0, 0.2, 0.05)))
    stats, (_js, obs) = both(work, moved=_move_some)
    assert stats and all(s["fast"] for s in stats), stats
    assert max(s["chain"] for s in stats) < 25


def test_a_copy_is_the_same_and_touches_only_its_chain():
    def work(sc):
        tr = ob(sc, "TROLLEY.ASM")
        joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley")
        update()
        joints.CHAIN_STATS.clear()
        copy.paste(sc, [tr])
    stats, (js, obs) = both(work, moved=_move_some)
    assert stats and stats[0]["fast"], stats
    assert any(n.startswith("Trolley") and n != "Trolley" for n in js)


def test_posing_does_not_grow_with_parts_it_does_not_touch():
    """A cylinder, a mechanism-free copy and a removal on a scene with 5,000 more parts pose as few objects as on the
    plain model."""
    sizes = []
    for extra in (0, 5000):
        sc = fresh()
        if extra:
            _big(sc, extra)
        _remove_and_rebase(sc)
        tr = ob(sc, "TROLLEY.ASM")
        copy.paste(sc, [tr])
        sizes.append(sorted(s["chain"] for s in joints.CHAIN_STATS))
        assert all(s["fast"] for s in joints.CHAIN_STATS), joints.CHAIN_STATS
    assert sizes[0] == sizes[1]


# ---------------------------------------------------------------------------------------------------------------------
# the part tree kept through a joint
# ---------------------------------------------------------------------------------------------------------------------

def _kept(sc):
    logic.drop_tree_cache()
    t = logic.cached_tree(sc)
    assert logic.tree_kept()
    return t


def test_the_part_tree_is_kept_through_a_joint_move_and_dropped_on_a_re_parent():
    sc = fresh()
    tr = ob(sc, "TROLLEY.ASM")
    j = joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley")
    update()
    t = _kept(sc)
    gen = logic._TREE["gen"]
    for v in (0.1, 0.2, -0.1):
        joints.set_value(joints.find(sc, j.name), v, use_limits=False)
        update()
    assert logic.cached_tree(sc) is t, "a joint's move keeps the tree"
    assert logic._TREE["gen"] > gen, "answers that depend on places are still made again"
    w = ob(sc, "WHEEL", 0)
    w.parent = ob(sc, "BOOM")                      # a re-parent (in Blender by hand)
    update()
    assert not logic.tree_kept()
    assert w in logic.cached_tree(sc).children(ob(sc, "BOOM"))


def test_the_part_tree_is_dropped_by_a_new_removed_or_renamed_object():
    sc = fresh()
    root = ob(sc, "TEST.CRANE")
    _kept(sc)
    o = bpy.data.objects.new("Extra", None)
    o[build.PROP_KIND] = "part"
    o.parent = root
    root.users_collection[0].objects.link(o)
    update()
    assert not logic.tree_kept()
    t = _kept(sc)
    assert o in t.children(root)
    o.name = "Renamed extra"
    update()
    assert not logic.tree_kept()
    _kept(sc)
    bpy.data.objects.remove(o)
    update()
    assert not logic.tree_kept()


def test_one_in_one_out_with_the_same_name_and_count_drops_the_tree():
    """0482's open point: a model update that keeps the object count (one part out, another in under its name)."""
    sc = fresh()
    root = ob(sc, "TEST.CRANE")
    cover = ob(sc, "COVER")
    parent, name, col = cover.parent, cover.name, cover.users_collection[0]
    n = len(sc.objects)
    t = _kept(sc)
    assert cover in t.children(parent)
    bpy.data.objects.remove(cover)
    new = bpy.data.objects.new(name, None)
    new[build.PROP_KIND] = "part"
    new.parent = parent
    col.objects.link(new)
    update()
    assert len(sc.objects) == n and new.name == name
    assert not logic.tree_kept()
    kids = logic.cached_tree(sc).children(parent)
    assert new in kids
    for k in kids:
        k.name                                      # no freed object kept
    assert root is not None


def test_a_cylinder_on_a_big_scene_is_fast():
    """The cylinder's whole make on a scene with 20,000 more parts: no whole-model pose."""
    sc = fresh(LUFFER)
    root = next(o for o in sc.objects if o.get(build.PROP_ROOT))
    col = root.users_collection[0]
    for i in range(20000):
        o = bpy.data.objects.new(f"Filler {i}", None)
        o[build.PROP_KIND] = "part"
        o.parent = root
        build.set_mat(o, build.PROP_CAD_BASIS, o.matrix_basis)
        col.objects.link(o)
    update()
    _luff(sc)
    update()
    joints.CHAIN_STATS.clear()
    _cyl(sc)
    assert joints.CHAIN_STATS and all(s["fast"] for s in joints.CHAIN_STATS), joints.CHAIN_STATS
    assert max(s["chain"] for s in joints.CHAIN_STATS) < 40
