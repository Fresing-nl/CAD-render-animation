"""Task 0488: a joint touches only its own chain.

``joints.cad_pose(scene, objs=…)`` leaves the model alone when the chains of the parts an edit touches already stand
in their CAD pose (no scene update, places from the parent chains); otherwise the whole model goes into its CAD pose
as before. Every case here runs twice – the chain way and the old whole-model way (forced) – and the projects must
come out the same: joints (name, kind, members, seat, axis, value), every part's parent, place and rest place, and the
places after the joints are moved.
"""

import contextlib
import math
import os
import time

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, cylinders, joints, linkages, logic  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
LUFFER = os.path.join(HERE, "data", "test_cylinder_a.step")
LINKAGE = os.path.join(HERE, "data", "test_linkage_a.step")
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
TOL = 2e-5


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(path=CRANE, tmp=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    if tmp is not None:
        sc.fresing.out_folder = str(tmp)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    update()
    joints.CHAIN_STATS.clear()
    return sc


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def ob(sc, name, n=0):
    hits = sorted((o for o in sc.objects if o.get(build.PROP_NAME) == name), key=lambda o: o.get(build.PROP_UID))
    return hits[n]


def pos(o):
    return o.matrix_world.translation.copy()


@contextlib.contextmanager
def whole():
    """The old way: every edit puts the whole model into its CAD pose (task 0686: the model scope off too)."""
    real = joints.chain_reason
    joints.chain_reason = lambda scene, on: "forced by the test"
    joints.MODEL_SCOPE[0] = False
    try:
        yield
    finally:
        joints.chain_reason = real
        joints.MODEL_SCOPE[0] = True


def _m(m):
    return [round(v, 5) for row in m for v in row]


def snap(sc):
    """What the project stores and shows: joints and every model / joint object's parent, place and rest place."""
    update()
    js = {}
    for j in sc.fresing.joints:
        js[j.name] = (j.kind, sorted(m.obj.name for m in j.members if m.obj is not None),
                      j.frame.parent.name if j.frame.parent else None, _m(j.frame.matrix_world),
                      round(joints.get_value(j), 6), j.follows)
    obs = {}
    for o in sc.objects:
        if o.get(build.PROP_KIND) in build.MODEL_KINDS or o.get(build.PROP_KIND) in build.JOINT_KINDS:
            rest = build.get_mat(o, build.PROP_REST_BASIS)
            obs[o.name] = (o.parent.name if o.parent else None, _m(o.matrix_world),
                           _m(rest) if rest is not None else None)
    return js, obs


def same(a, b, tol=TOL):
    ja, oa = a
    jb, ob_ = b
    assert set(ja) == set(jb)
    for n in ja:
        x, y = ja[n], jb[n]
        assert x[0] == y[0] and x[1] == y[1] and x[2] == y[2] and x[5] == y[5], (n, x, y)
        assert abs(x[4] - y[4]) < 1e-6, (n, x[4], y[4])
        assert max(abs(p - q) for p, q in zip(x[3], y[3])) < tol, (n, x[3], y[3])
    assert set(oa) == set(ob_)
    for n in oa:
        x, y = oa[n], ob_[n]
        assert x[0] == y[0], (n, x[0], y[0])
        assert max(abs(p - q) for p, q in zip(x[1], y[1])) < tol, (n, "world", x[1], y[1])
        assert (x[2] is None) == (y[2] is None), n
        if x[2] is not None:
            assert max(abs(p - q) for p, q in zip(x[2], y[2])) < tol, (n, "rest", x[2], y[2])


def both(work, path=CRANE, moved=None):
    """``work(sc)`` the chain way and the old way; returns (chain stats, snapshot, snapshot after ``moved``)."""
    out = []
    for forced in (False, True):
        sc = fresh(path)
        with (whole() if forced else contextlib.nullcontext()):
            work(sc)
        stats = list(joints.CHAIN_STATS)
        a = snap(sc)
        b = None
        if moved is not None:
            moved(sc)
            b = snap(sc)
        out.append((stats, a, b))
    (st, a1, b1), (_st, a2, b2) = out
    same(a1, a2)
    if moved is not None:
        same(b1, b2)
    return st, a1


def fast_all(stats):
    return all(s["fast"] for s in stats), [s["why"] for s in stats if not s["fast"]]


# ---------------------------------------------------------------------------------------------------------------------
# stacks and the five edits
# ---------------------------------------------------------------------------------------------------------------------

def _stack(sc):
    boom = ob(sc, "BOOM.ASM")
    pin = ob(sc, "BOOM.PIN")
    tr = ob(sc, "TROLLEY.ASM")
    joints.create(sc, "ROTATE", [boom], pos(pin), Y, name="Boom", ref=pin)
    joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley", base=ob(sc, "BOOM"))
    w = ob(sc, "WHEEL", 1)
    joints.create(sc, "ROTATE", [w], pos(w), Y, name="Wheel", ref=w)
    joints.create(sc, "SLIDE", [tr], pos(tr), Z, name="Lift")          # rides on Trolley (a stack)
    joints.set_axis(sc, joints.find(sc, "Lift"), pos(tr) + Vector((0.1, 0, 0)), Vector((0, 0.2, 1)))
    joints.set_kind(sc, joints.find(sc, "Lift"), "ROTATE")
    joints.set_kind(sc, joints.find(sc, "Lift"), "SLIDE")
    joints.swap(sc, joints.find(sc, "Lift"))
    joints.add_members(sc, joints.find(sc, "Boom"), [ob(sc, "COVER")])
    joints.remove_members(sc, joints.find(sc, "Boom"), [ob(sc, "COVER")])
    joints.add_members(sc, joints.find(sc, "Wheel"), [ob(sc, "WHEEL", 0)])
    joints.remove_members(sc, joints.find(sc, "Wheel"), [ob(sc, "WHEEL", 0)])


def _move_all(sc):
    for name, v in (("Boom", math.radians(25)), ("Trolley", 0.4), ("Wheel", math.radians(90)), ("Lift", 0.15)):
        joints.set_value(joints.find(sc, name), v, use_limits=False)


def test_stacks_and_the_five_edits_are_the_same_and_touch_only_their_chain():
    stats, (js, _obs) = both(_stack, moved=_move_all)
    ok, why = fast_all(stats)
    assert ok, why
    assert len(stats) == 12
    assert max(s["chain"] for s in stats) < 20             # a few objects, never the model
    assert js["Trolley"][2] == "Joint Lift (motion)"        # swapped: Trolley rides on Lift
    assert js["Lift"][2] == "BOOM"


def test_a_new_joint_answers_its_place_at_once():
    """No scene update after the chain way: the new joint's frame and motion still give their world place."""
    sc = fresh()
    pin = ob(sc, "BOOM.PIN")
    j = joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], pos(pin), Y, name="Boom", ref=pin)
    assert joints.CHAIN_STATS[-1]["fast"]
    o, d = joints.axis_world(j)
    assert (o - pos(pin)).length < 1e-6 and (d - Y).length < 1e-6
    assert (j.motion.matrix_world.translation - pos(pin)).length < 1e-6
    update()
    o2, d2 = joints.axis_world(j)
    assert (o2 - o).length < 1e-6 and (d2 - d).length < 1e-6
    jn = j.name
    joints.set_axis(sc, joints.find(sc, jn), pos(pin) + Vector((0.2, 0, 0)), Z)
    o3, d3 = joints.axis_world(joints.find(sc, jn))
    assert (o3 - pos(pin) - Vector((0.2, 0, 0))).length < 1e-6 and (d3 - Z).length < 1e-6


# ---------------------------------------------------------------------------------------------------------------------
# what sends an edit the old way
# ---------------------------------------------------------------------------------------------------------------------

def test_a_joint_not_at_zero_on_the_chain_takes_the_whole_way():
    def work(sc):
        pin = ob(sc, "BOOM.PIN")
        joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], pos(pin), Y, name="Boom", ref=pin)
        joints.set_value(joints.find(sc, "Boom"), math.radians(20), use_limits=False)
        update()
        tr = ob(sc, "TROLLEY.ASM")
        joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Free trolley")             # not on the boom: chain way
        w = ob(sc, "WHEEL", 1)
        joints.create(sc, "ROTATE", [ob(sc, "COVER")], pos(w), Y, name="On the boom", base=ob(sc, "BOOM"))
    stats, (js, _o) = both(work, moved=_move_some)
    assert [s["fast"] for s in stats] == [True, True, False]
    assert "not at 0" in stats[2]["why"]
    assert abs(js["Boom"][4] - math.radians(20)) < 1e-6      # the value it had is kept


def _move_some(sc):
    for j in sc.fresing.joints:
        joints.set_value(j, joints.get_value(j) + (0.3 if j.kind == "SLIDE" else 0.4), use_limits=False)


def test_a_part_moved_by_hand_on_the_chain_takes_the_whole_way_elsewhere_it_stays():
    def work(sc):
        cover = ob(sc, "COVER")
        cover.matrix_basis = Matrix.Translation((0.0, 0.3, 0.0)) @ cover.matrix_basis
        ped = ob(sc, "PEDESTAL")
        ped.matrix_basis = Matrix.Translation((0.0, 0.0, 0.05)) @ ped.matrix_basis
        update()
        pin = ob(sc, "BOOM.PIN")
        joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], pos(pin), Y, name="Boom", ref=pin)   # chain way
        joints.create(sc, "SLIDE", [cover], pos(cover), X, name="Cover")                   # moved: whole way
    stats, (_js, obs) = both(work, moved=_move_some)
    assert [s["fast"] for s in stats] == [True, False]
    assert "by hand" in stats[1]["why"]
    sc = bpy.context.scene
    ped = ob(sc, "PEDESTAL")
    assert not joints._same(ped.matrix_basis, build.rest_basis(ped))    # its free move is kept


def test_a_follower_on_the_chain_takes_the_whole_way():
    def work(sc):
        tr = ob(sc, "TROLLEY.ASM")
        joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley")
        for n in (0, 1):
            w = ob(sc, "WHEEL", n)
            joints.create(sc, "ROTATE", [w], pos(w), Y, name=f"Wheel {n + 1}", ref=w)
        joints.set_follows(sc, joints.find(sc, "Wheel 1"), "Trolley")
        joints.set_axis(sc, joints.find(sc, "Wheel 1"), pos(ob(sc, "WHEEL", 0)), -Y)    # a follower: whole way
        joints.set_kind(sc, joints.find(sc, "Wheel 2"), "SLIDE")                         # no coupling: chain way
    stats, _ = both(work, moved=lambda sc: joints.set_value(joints.find(sc, "Trolley"), 0.25, use_limits=False))
    assert [s["fast"] for s in stats] == [True, True, True, False, True]
    assert "follows" in stats[3]["why"]


def test_a_built_animation_takes_the_whole_way_and_comes_off():
    sc = fresh()
    pin = ob(sc, "BOOM.PIN")
    joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], pos(pin), Y, name="Boom", ref=pin)
    sc.fresing.anim_baked = "x"                     # as after Build
    tr = ob(sc, "TROLLEY.ASM")
    joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley")
    assert not joints.CHAIN_STATS[-1]["fast"] and "animation" in joints.CHAIN_STATS[-1]["why"]
    assert not animation.has_keys(sc)


# ---------------------------------------------------------------------------------------------------------------------
# cylinders, mechanisms, vessel motion
# ---------------------------------------------------------------------------------------------------------------------



def _luffer_obs(sc, name):
    return sorted((o for o in sc.objects if o.get(build.PROP_NAME) == name),
                  key=lambda o: (o.matrix_world @ Vector(o.bound_box[0])).y if o.type == "MESH"
                  else o.matrix_world.translation.y)


def test_a_cylinder_driving_the_joint_is_the_same():
    from test_cylinders import B0, P0, R00, at, first_of  # noqa: PLC0415 - the cylinder test's own set-up

    def work(sc):
        arm = _luffer_obs(sc, "ARM.ASM")
        joints.create(sc, "ROTATE", arm, at(P0, 0.6), Y, name="Luff")
        rb, rr = _luffer_obs(sc, "BASE.PIN")[0], _luffer_obs(sc, "ARM.ROD.PIN")[0]
        c, _notes = cylinders.create(sc, [first_of(sc, "CYL.BARREL", 0.24)], [first_of(sc, "CYL.ROD", 0.24)],
                                     (at(B0, 0.0), Y, rb), (at(R00, 1.2), -Y, rr))
        update()
        cylinders.set_mode(sc, sc.fresing.cylinders[0], "DRIVE")
        update()
        joints.set_axis(sc, joints.find(sc, "Luff"), at(P0, 0.6), -Y)
        joints.set_kind(sc, joints.find(sc, "Luff"), "ROTATE")
    stats, _ = both(work, path=LUFFER,
                    moved=lambda sc: joints.set_value(joints.find(sc, "Luff"), math.radians(-15), use_limits=False))
    assert stats[0]["fast"]


def test_a_mechanism_elsewhere_keeps_the_chain_way_on_it_the_whole_way():
    def work(sc):
        crank = ob(sc, "FOURBAR.CRANK.ASM")
        linkages.create(sc, "FOURBAR", [[ob(sc, "FOURBAR.COUPLER.ASM")], [ob(sc, "FOURBAR.ROCKER.ASM")], [crank]],
                        base=ob(sc, "FOURBAR.BASE.ASM"), drive=crank)
        update()
        joints.CHAIN_STATS.clear()
        c = ob(sc, "CRANK.CRANK.ASM")
        joints.create(sc, "ROTATE", [c], pos(c), Y, name="Other crank")
        joints.set_kind(sc, joints.find(sc, "Other crank"), "SLIDE")
    stats, _ = both(work, path=LINKAGE)
    assert stats and all(s["fast"] for s in stats)
    sc = fresh(LINKAGE)
    crank = ob(sc, "FOURBAR.CRANK.ASM")
    m = linkages.create(sc, "FOURBAR", [[ob(sc, "FOURBAR.COUPLER.ASM")], [ob(sc, "FOURBAR.ROCKER.ASM")], [crank]],
                        base=ob(sc, "FOURBAR.BASE.ASM"), drive=crank)
    update()
    link = next(ln.empty for ln in m.links if ln.empty is not None)
    assert joints.chain_reason(sc, joints.chain_objects([link]))      # a link on the chain: the whole way


def test_vessel_motion_on_gives_the_same_joint():
    def work(sc):
        s = sc.fresing
        s.env_detail = "DETAILED"
        s.background = "DECK"
        s.vessel.enabled = True
        update()
        sc.frame_set(80)
        update()
        pin = ob(sc, "BOOM.PIN")
        joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], pos(pin), pin.matrix_world.to_3x3() @ Y, name="Boom",
                      ref=pin)
        tr = ob(sc, "TROLLEY.ASM")
        joints.create(sc, "SLIDE", [tr], pos(tr), tr.matrix_world.to_3x3() @ X, name="Trolley", base=ob(sc, "BOOM"))
        joints.set_axis(sc, joints.find(sc, "Trolley"), pos(tr), tr.matrix_world.to_3x3() @ Vector((1, 0, 0.1)))
    stats, _ = both(work, moved=_move_some)
    assert all(s["fast"] for s in stats), stats
    sc = bpy.context.scene
    from fresing_render.blender import vessel_motion as VM
    root = ob(sc, "TEST.CRANE")
    assert any(c.type == "CHILD_OF" for c in root.constraints)           # the vessel really carried the model
    with VM.at_rest(sc):
        update()
        o, d = joints.axis_world(joints.find(sc, "Boom"))
        assert (o - Vector((0.5, 1.5, 2.4))).length < 1e-4 and abs(abs(d.y) - 1) < 1e-4


# ---------------------------------------------------------------------------------------------------------------------
# save / reopen, a big scene
# ---------------------------------------------------------------------------------------------------------------------

def test_save_and_reopen(tmp_path):
    sc = fresh(tmp=tmp_path)
    _stack(sc)
    assert all(s["fast"] for s in joints.CHAIN_STATS)
    a = snap(sc)
    path = str(tmp_path / "chain.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    same(snap(sc), a)
    _move_all(sc)
    b = snap(sc)
    sc = fresh()
    with whole():
        _stack(sc)
    _move_all(sc)
    same(snap(sc), b)


def _big(sc, n):
    """``n`` more parts under the model (empties of kind part: the model's size without meshes)."""
    root = ob(sc, "TEST.CRANE")
    col = root.users_collection[0]
    for i in range(n):
        o = bpy.data.objects.new(f"Filler {i}", None)
        o[build.PROP_KIND] = "part"
        o[build.PROP_NAME] = f"FILLER {i}"
        o.parent = root
        o.location = (i % 100 * 0.01, i // 100 * 0.01, -1.0)
        build.set_mat(o, build.PROP_CAD_BASIS, o.matrix_basis)
        col.objects.link(o)
    update()


def test_a_joint_on_a_25k_scene_touches_only_its_chain():
    sc = fresh()
    _big(sc, 25000)
    before = {o.name: (o.parent, _m(o.matrix_basis)) for o in sc.objects}
    calls = []
    real = {n: getattr(joints, n) for n in ("model_objects", "_update")}
    real_clear, real_awake = animation.clear_keys, logic.awake

    def spy(name, f):
        def g(*a, **k):
            calls.append(name)
            return f(*a, **k)
        return g
    for n, f in real.items():
        setattr(joints, n, spy(n, f))
    animation.clear_keys = spy("clear_keys", real_clear)
    logic.awake = spy("awake", real_awake)
    try:
        pin = ob(sc, "BOOM.PIN")
        t = time.perf_counter()
        joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], pos(pin), Y, name="Boom", ref=pin)
        jn = "Boom"
        joints.set_axis(sc, joints.find(sc, jn), pos(pin), -Y)
        joints.set_kind(sc, joints.find(sc, jn), "SLIDE")
        joints.add_members(sc, joints.find(sc, jn), [ob(sc, "COVER")])
        joints.remove_members(sc, joints.find(sc, jn), [ob(sc, "COVER")])
        fast = time.perf_counter() - t
    finally:
        for n, f in real.items():
            setattr(joints, n, f)
        animation.clear_keys, logic.awake = real_clear, real_awake
    assert calls == [], calls                             # no pass over the model, no scene update
    assert all(s["fast"] and s["chain"] < 15 for s in joints.CHAIN_STATS), joints.CHAIN_STATS
    j = joints.find(sc, "Boom")
    mine = {j.frame.name, j.motion.name, "BOOM.ASM"}
    mine |= {o.name for o in sc.objects if o.get(build.PROP_NAME) in ("BOOM.ASM", "COVER")}
    after = {o.name: (o.parent, _m(o.matrix_basis)) for o in sc.objects}       # (one pass: a name lookup is O(n))
    changed = [n for n, was in before.items() if n not in mine and after.get(n) != was]
    assert changed == []
    t = time.perf_counter()
    with whole():
        joints.set_kind(sc, joints.find(sc, jn), "ROTATE")
    one_whole = time.perf_counter() - t
    assert fast < one_whole, (fast, one_whole)            # five chain edits cost less than one the old way


def test_the_cad_matrices_are_stored_once_per_project():
    """Study 0468 row 5: ``build.ensure_bases`` walks every object; it runs at the project's first joint only."""
    sc = fresh()
    calls = []
    real = build.ensure_bases
    build.ensure_bases = lambda scene: calls.append(1) or real(scene)
    try:
        pin = ob(sc, "BOOM.PIN")
        joints.create(sc, "ROTATE", [ob(sc, "BOOM.ASM")], pos(pin), Y, name="Boom", ref=pin)
        tr = ob(sc, "TROLLEY.ASM")
        joints.create(sc, "SLIDE", [tr], pos(tr), X, name="Trolley")
    finally:
        build.ensure_bases = real
    assert calls == [1] and sc.get(joints.BASES_OK)
