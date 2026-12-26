"""Task 0686 (study 0669 G2): the scoped forms of the core passes – an edit of one model touches only that model.

A project with two models: the test crane (a joint "Boom" on it at 30°, so that model is NOT in its CAD pose) and a
library AT-40 placed beside it (19 joints, telescopes and outriggers that follow, one cylinder) in its "Working" pose.
Every scoped form is run against the old whole-model way and must give the same project; and each is checked to read
only the objects it was given (the objects read are counted).
"""

import contextlib
import math
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.blender import build, joints, logic, materials, states  # noqa: E402

registered = T.registered
CRANE = os.path.join(T.DATA, "test_crane_a.step")
AT40 = os.path.join(T.DATA, "lifting", "AT-40")
BLEND = "/tmp/fr_0686/two_models.blend"
Y = Vector((0, 1, 0))
TOL = 2e-5


def _update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def _ob(sc, name, n=0):
    hits = sorted((o for o in sc.objects if o.get(build.PROP_NAME) == name), key=lambda o: o.get(build.PROP_UID))
    return hits[n]


@pytest.fixture(scope="module")
def project():
    """The two-model project, made once and saved; each test opens it."""
    BL = T._mods()[0]
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    sc = T._new(step=CRANE)
    boom, pin = _ob(sc, "BOOM.ASM"), _ob(sc, "BOOM.PIN")
    joints.create(sc, "ROTATE", [boom], pin.matrix_world.translation.copy(), Y, name="Boom", ref=pin)
    _update()
    joints.set_value(joints.find(sc, "Boom"), math.radians(30), use_limits=False)
    c = BL.place(bpy.context, AT40, (12.0, -14.0, 0.0), 0.3, "Mobile")
    BL.apply_pose(sc, c, "Working")
    _update()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    return BLEND


def _open(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    from fresing_render.blender import lifting
    lifting.forget()
    _update()
    sc = bpy.context.scene
    crane = logic.subtree(_crane_root(sc))
    return sc, crane


def _crane_root(sc):
    return next(r for r in build.model_roots(sc) if r.get("fr_lifting") == "Mobile")


def _other_root(sc):
    return next(r for r in build.model_roots(sc) if not r.get("fr_lifting"))


def _deep_part(sc):
    """A part at the end of the crane's longest chain (the hook block, below slew, luff, telescopes, hook swing)."""
    root = _crane_root(sc)
    parts = [o for o in logic.subtree(root) if o.get(build.PROP_KIND) == "part"]

    def depth(o):
        n = 0
        while o.parent is not None:
            n += 1
            o = o.parent
        return n
    return max(parts, key=depth)


@contextlib.contextmanager
def whole_way():
    """The old way: chains never in their CAD pose, no model scope – the whole model."""
    real = joints.chain_reason
    joints.chain_reason = lambda scene, on: "forced by the test"
    joints.MODEL_SCOPE[0] = False
    try:
        yield
    finally:
        joints.chain_reason = real
        joints.MODEL_SCOPE[0] = True


@contextlib.contextmanager
def no_chain():
    """Chains never in their CAD pose (the model scope is what is tested)."""
    real = joints.chain_reason
    joints.chain_reason = lambda scene, on: "forced by the test"
    try:
        yield
    finally:
        joints.chain_reason = real


@contextlib.contextmanager
def set_values_logged(log):
    real = joints.set_value

    def logged(j, v, *a, **k):
        log.append(j.name)
        return real(j, v, *a, **k)
    joints.set_value = logged
    try:
        yield
    finally:
        joints.set_value = real


def _m(m):
    return [v for row in m for v in row]


def _close(a, b, tol=TOL):
    return max(abs(p - q) for p, q in zip(_m(a), _m(b))) < tol


def _values(sc):
    return {j.name: round(joints.get_value(j), 7) for j in sc.fresing.joints}


def _places(sc):
    _update()
    return {o.name: o.matrix_world.copy() for o in sc.objects
            if o.get(build.PROP_KIND) in build.MODEL_KINDS or o.get(build.PROP_KIND) in build.JOINT_KINDS}


# ---------------------------------------------------------------------------
# the CAD pose of one model (joints.cad_pose, joints._batch)
# ---------------------------------------------------------------------------

def test_a_cad_pose_on_the_crane_poses_the_crane_only_and_reads_the_same_places(project):
    """Failed before 0686: the crane's chains hold followers (its telescopes), so ``cad_pose`` sent the WHOLE project
    into its CAD pose – the other model's Boom went to 0 and back, every object of both models was looked at."""
    got = {}
    for way in ("scope", "whole"):
        sc, crane = _open(project)
        part = _deep_part(sc)
        before = _values(sc)
        log = []
        joints.CHAIN_STATS.clear()
        with (no_chain() if way == "scope" else whole_way()), set_values_logged(log):
            with joints.cad_pose(sc, objs=[part]):
                got[way] = part.matrix_world.copy()
                inside = _values(sc)
        assert _values(sc) == before                              # every joint back where it was
        if way == "scope":
            st = joints.CHAIN_STATS[-1]
            assert st["scope"] == "model", st
            assert 0 < st["objects"] <= len(crane) + 2, st        # the crane's objects, not the other model's
            own = {j.name for j in sc.fresing.joints if j.name.startswith("Mobile · ")}
            assert log and set(log) <= own, set(log) - own        # the other model's Boom is never set
            assert abs(inside["Boom"] - math.radians(30)) < 1e-6  # … and stays at 30° inside
            assert all(abs(inside[n]) < 1e-6 for n in own)        # the crane in its CAD pose
        else:
            assert "Boom" in log
    assert _close(got["scope"], got["whole"])


def test_a_cad_pose_nested_in_a_model_scope_poses_nothing_again(project):
    sc, crane = _open(project)
    part = _deep_part(sc)
    with no_chain():
        with joints.cad_pose(sc, objs=[part]):
            log = []
            n = len(joints.SCOPE_STATS)
            with set_values_logged(log), joints.cad_pose(sc, objs=[part.parent]):
                pass
            assert not log and len(joints.SCOPE_STATS) == n      # already in the CAD pose of that model


def test_a_cad_pose_reaching_into_the_other_model_takes_both(project):
    sc, crane = _open(project)
    part = _deep_part(sc)
    other = [o for o in logic.subtree(_other_root(sc)) if o.get(build.PROP_KIND) == "part"][-1]
    with no_chain(), joints.cad_pose(sc, objs=[part, other]):
        st = joints.SCOPE_STATS[-1]
        assert st["roots"] == 2 and not st["why"], st
        assert abs(joints.get_value(joints.find(sc, "Boom"))) < 1e-9


def _batch_work(sc, objs, other=None):
    """A sheet-like batch on the crane: two new joints on a hook-block part, one follows the other."""
    part = _deep_part(sc)
    with joints._batch(sc, objs=objs):
        at = joints.world_of(sc, part).translation
        joints.create(sc, "ROTATE", [part], at, Vector((0, 0, 1)), name="Mobile · Test turn")
        if other is not None:                                 # a part of the other model met inside
            joints.world_of(sc, other)
        joints.create(sc, "SLIDE", [part], at, Vector((0, 0, 1)), name="Mobile · Test lift")
        joints.set_follows(sc, joints.find(sc, "Mobile · Test lift"), "Mobile · Test turn", ratio=1.0)


def _same_project(a, b):
    assert set(a) == set(b)
    bad = [n for n in a if not _close(a[n], b[n])]
    assert not bad, bad[:5]


def test_a_batch_on_the_crane_is_the_same_as_the_whole_way_and_leaves_the_other_model(project):
    """Failed before 0686: ``_batch(objs=…)`` on chains with followers went the whole-model way."""
    snaps = {}
    for way in ("scope", "whole"):
        sc, crane = _open(project)
        log = []
        joints.BATCH_STATS.clear()
        with (no_chain() if way == "scope" else whole_way()), set_values_logged(log):
            _batch_work(sc, crane)
        if way == "scope":
            st = joints.BATCH_STATS[-1]
            assert st["scope"] == "model" and st["whole_at"] == -1, st
            assert "Boom" not in log
        for name, v in (("Mobile · Test turn", 0.4), ("Mobile · Slew", 0.2)):
            joints.set_value(joints.find(sc, name), v, use_limits=False)
        snaps[way] = (_values(sc), _places(sc))
    assert snaps["scope"][0] == snaps["whole"][0]
    _same_project(snaps["scope"][1], snaps["whole"][1])


def test_a_batch_that_meets_a_part_of_another_model_turns_whole_and_is_still_the_same(project):
    snaps = {}
    for way in ("scope", "whole"):
        sc, crane = _open(project)
        other = [o for o in logic.subtree(_other_root(sc)) if o.get(build.PROP_KIND) == "part"][-1]
        joints.BATCH_STATS.clear()
        with (no_chain() if way == "scope" else whole_way()):
            _batch_work(sc, crane, other=other)
        if way == "scope":
            st = joints.BATCH_STATS[-1]
            assert st["scope"] == "whole" and st["whole_at"] >= 2, st
        snaps[way] = (_values(sc), _places(sc))
    assert snaps["scope"][0] == snaps["whole"][0]
    _same_project(snaps["scope"][1], snaps["whole"][1])


def test_free_moves_of_some_objects_read_only_those(project, monkeypatch):
    sc, crane = _open(project)
    part = _deep_part(sc)
    part.matrix_basis = Matrix.Translation((0.0, 0.0, 0.05)) @ part.matrix_basis      # a hand move
    read = []
    real = build.rest_basis
    monkeypatch.setattr(build, "rest_basis", lambda ob: read.append(ob.name) or real(ob))
    got = joints.free_moves(sc, objs=crane)
    assert set(got) == {part.name}
    names = {o.name for o in crane}
    assert read and set(read) <= names
    assert set(joints.free_moves(sc)) == {part.name}           # the whole way finds the same
    read.clear()
    joints.apply_free_moves(sc, {}, reset_others=True, objs=crane)
    assert set(read) <= names and not joints.free_moves(sc)


def test_refresh_couplings_of_named_joints_writes_only_them_and_their_followers(project, monkeypatch):
    sc, crane = _open(project)
    written = []
    real = joints._write_one
    monkeypatch.setattr(joints, "_write_one", lambda scene, j: written.append(j.name) or real(scene, j))
    joints.refresh_couplings(sc, names=["Mobile · Telescope"], update=False)
    assert set(written) == {"Mobile · Telescope", "Mobile · Telescope 3", "Mobile · Telescope 4"}
    exprs = {j.name: [fc.driver.expression for fc in joints._coupling_fcurves(j)] for j in sc.fresing.joints}
    written.clear()
    joints.refresh_couplings(sc)
    assert len(written) == len(sc.fresing.joints)
    assert exprs == {j.name: [fc.driver.expression for fc in joints._coupling_fcurves(j)] for j in sc.fresing.joints}


# ---------------------------------------------------------------------------
# poses (states.capture_pose / save_pose)
# ---------------------------------------------------------------------------

def test_a_models_own_pose_reads_no_free_moves_and_holds_its_joints_only(project, monkeypatch):
    sc, crane = _open(project)
    own = [j.name for j in sc.fresing.joints if j.name.startswith("Mobile · ")]
    calls = []
    real = joints.free_moves
    monkeypatch.setattr(joints, "free_moves", lambda scene, objs=None: calls.append(objs) or real(scene, objs=objs))
    pose = states.save_pose(sc, "Mobile · Test", joints=own, places=False)
    assert not calls                                            # no walk for free moves
    assert pose.joints_only and not len(pose.places)
    want = {n for n in own if not joints.find(sc, n).follows}
    assert {v.joint for v in pose.joints} == want
    # the old way (sheet.make_poses before 0686): every joint, then the others taken out – the same pose
    old = states.save_pose(sc, "Mobile · Old")
    for i in reversed(range(len(old.joints))):
        if old.joints[i].joint not in set(own):
            old.joints.remove(i)
    assert [(v.joint, round(v.value, 7)) for v in old.joints] == [(v.joint, round(v.value, 7)) for v in pose.joints]
    part = _deep_part(sc)
    part.matrix_basis = Matrix.Translation((0.0, 0.05, 0.0)) @ part.matrix_basis
    p3 = states.save_pose(sc, "Mobile · Moved", objs=crane)
    assert calls[-1] is not None and len(p3.places) == 1 and not p3.joints_only


# ---------------------------------------------------------------------------
# the sorting (logic.apply_rules), locks, group materials, waking hidden parts
# ---------------------------------------------------------------------------

def _second_model(sc):
    """The AT-40's model built again from the import cache, not sorted yet (as ``lifting.finish_cache`` has it)."""
    from fresing_render.blender.ops_import import cache_root
    from fresing_render.importer.runner import ImportJob
    import time
    step = os.path.join(AT40, "AT-40.step")
    job = ImportJob(step, "normal", cache_root())
    if not job.cached:
        job.start()
        while not job.poll():
            time.sleep(0.1)
    root = build.build(job.cache_dir)
    _update()
    return root


def _sorting(sc):
    s = sc.fresing
    parts = {o.name: (o.get(build.PROP_GROUP), tuple(sl.material.name if sl.material else "" for sl in o.material_slots),
                      o.get("fr_face_groups", ""))
             for o in build.iter_parts(sc)}
    groups = {g.name: (g.count, g.faces, g.by_rules, g.material) for g in s.groups}
    return parts, groups, s.unmatched, [r.count for r in s.rules]


def test_sorting_the_new_models_parts_only_is_the_same_as_sorting_everything(project, monkeypatch):
    """Failed before 0686 (no ``objs``): the sorting of a library crane's parts walked every part of the project 3 x
    (study 0669: 297,429 ``facts_for_object`` at 100k)."""
    got = {}
    for way in ("scoped", "whole"):
        sc, _crane = _open(project)
        root = _second_model(sc)
        new = logic.subtree(root)
        n_parts = sum(1 for o in new if o.get(build.PROP_KIND) == "part")
        if way == "scoped":
            read = []
            real = logic.facts_for_object
            monkeypatch.setattr(logic, "facts_for_object", lambda ob, shapes=None: read.append(ob.name) or real(ob, shapes))
            out = logic.apply_rules(sc, objs=new)
            monkeypatch.setattr(logic, "facts_for_object", real)
            assert len(read) == n_parts and set(read) <= {o.name for o in new}
            assert out["parts"] == n_parts
        else:
            logic.apply_rules(sc)
        got[way] = _sorting(sc)
    assert got["scoped"] == got["whole"]


def test_sorting_one_part_again_is_the_same_as_sorting_everything(project):
    """``paths._apply_look``'s case: a part (a crane's rope) put into a group by hand, sorted again."""
    got = {}
    for way in ("scoped", "whole"):
        sc, crane = _open(project)
        part = _deep_part(sc)
        part["fr_group_manual"] = "Wire ropes"
        logic.ensure_group(sc.fresing, "Wire ropes")
        if way == "scoped":
            logic.apply_rules(sc, objs=[part])
            assert logic.SCOPED_SORTS[-1] == {"parts": 1, "new": 0, "again": 1}
        else:
            logic.apply_rules(sc)
        got[way] = _sorting(sc)
    assert got["scoped"] == got["whole"]


def test_locks_group_materials_and_waking_touch_only_the_objects_given(project, monkeypatch):
    sc, crane = _open(project)
    other = [o for o in logic.subtree(_other_root(sc)) if o.get(build.PROP_KIND) == "part"]
    for o in other:
        o.lock_location = (False,) * 3
    logic.lock_all(sc, objs=crane)
    assert not any(o.lock_location[0] for o in other)
    assert all(o.lock_location[0] for o in crane if o.get(build.PROP_KIND) == "part")
    assigned = []
    real = materials.assign
    monkeypatch.setattr(materials, "assign", lambda ob, m: assigned.append(ob.name) or real(ob, m))
    logic.refresh_group_materials(sc, objs=crane)
    names = {o.name for o in crane}
    assert assigned and set(assigned) <= names
    logic.set_hidden(other[0], True)
    logic.set_hidden(crane[-1], True) if crane[-1].get(build.PROP_KIND) == "part" else None
    looked = []
    real_d = logic.app_disabled
    monkeypatch.setattr(logic, "app_disabled", lambda ob: looked.append(ob.name) or real_d(ob))
    with logic.awake(sc, objs=crane):
        assert other[0].hide_viewport                           # the other model's hidden part stays disabled
    assert set(looked) <= names


# ---------------------------------------------------------------------------
# the model's size (logic.update_bounds)
# ---------------------------------------------------------------------------

def _bounds(sc):
    return [round(v, 6) for v in list(sc.fresing.bounds_min) + list(sc.fresing.bounds_max)]


def test_the_size_of_one_moved_or_removed_model_is_the_same_as_measuring_everything(project):
    sc, crane = _open(project)
    root = _crane_root(sc)
    n_crane = sum(1 for o in crane if o.get(build.PROP_KIND) == "part" and o.type == "MESH")
    logic.update_bounds(sc)
    assert logic.BOUNDS_STATS[-1]["whole"]
    root.matrix_basis = Matrix.Translation((25.0, 4.0, 0.0)) @ root.matrix_basis          # the crane moved
    logic.update_bounds(sc, roots=[root])
    st = logic.BOUNDS_STATS[-1]
    assert not st["whole"] and st["measured"] == n_crane, st
    scoped = _bounds(sc)
    logic.update_bounds(sc)
    assert scoped == _bounds(sc)
    for o in reversed(crane):                                   # the crane taken out
        bpy.data.objects.remove(o, do_unlink=True)
    logic.update_bounds(sc, roots=[])
    st = logic.BOUNDS_STATS[-1]
    assert not st["whole"] and st["measured"] == 0, st
    scoped = _bounds(sc)
    logic.update_bounds(sc)
    assert scoped == _bounds(sc)


def test_the_size_after_opening_a_project_grows_by_a_new_model_only(project):
    sc, crane = _open(project)
    logic.update_bounds(sc)
    name = sc.name
    assert name in logic._BOXES
    _open(project)
    assert name not in logic._BOXES                          # an open drops the kept boxes (handlers._on_load)
    sc = bpy.context.scene
    logic.update_bounds(sc)                                     # (as saved: valid)
    logic.forget_bounds()                                       # a project just opened: nothing kept
    root = _second_model(sc)
    root.matrix_basis = Matrix.Translation((-40.0, 0.0, 0.0)) @ root.matrix_basis
    n_new = sum(1 for o in logic.subtree(root) if o.get(build.PROP_KIND) == "part")
    logic.update_bounds(sc, roots=[root])
    st = logic.BOUNDS_STATS[-1]
    assert not st["whole"] and st["measured"] == n_new, st
    scoped = _bounds(sc)
    logic.update_bounds(sc)
    assert scoped == _bounds(sc)
    sc.fresing.bounds_valid = False                             # not valid: measured again, all of it
    logic.update_bounds(sc, roots=[root])
    assert logic.BOUNDS_STATS[-1]["whole"]
    assert scoped == _bounds(sc)
