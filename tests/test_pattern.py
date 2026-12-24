"""Copies in a pattern in Blender (task 0798): light copies, working copies, changing, undoing by hand, model update,
save and reopen. Blender as a module; the window, the arrows and Ctrl+Z: tools/ui_test_pattern.py."""

import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, clash, hover, joints, lesson, logic, ops_pattern, pattern,  # noqa: E402
                                    place, reimport, remove, workspaces)

DATA = os.path.join(os.path.dirname(__file__), "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
CRANE_B = os.path.join(DATA, "test_crane_b.step")
MILL = os.path.join(DATA, "test_mill.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(path, name=""):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    if name:
        lesson.run(scene, name)
        from fresing_render.blender import animation
        animation.clear_keys(scene)
    return scene


@pytest.fixture()
def crane():
    return fresh(CRANE, "crane")


def root(scene):
    return build.model_roots(scene)[0]


def world_of(scene, name, r):
    o = next(o for o in logic.cached_tree(scene).members(r) if o.get(build.PROP_NAME) == name)
    return logic.world(o)


def near(a, b, tol=1e-4):
    return max(abs(a[r][c] - b[r][c]) for r in range(3) for c in range(4)) < tol


def drawn_at(scene, part) -> list:
    """The world places Blender draws ``part`` at (itself and through light copies)."""
    dg = bpy.context.evaluated_depsgraph_get()
    return [i.matrix_world.copy() for i in dg.object_instances if i.object.original == part]


LAYOUTS = {"ROW": {"layout": "ROW", "count": 4, "dist": 20.0},
           "GRID": {"layout": "GRID", "count": 2, "count2": 2, "dist": 20.0, "dist2": 15.0},
           "CIRCLE": {"layout": "CIRCLE", "count": 4, "radius": 30.0},
           "LINE": {"layout": "LINE", "count": 3, "measure": "TOTAL", "line": ((0, 30, 0), (60, 30, 0), (60, 90, 0))}}


@pytest.mark.parametrize("path", [CRANE, MILL], ids=["crane", "mill"])
def test_every_layout_with_both_kinds(path):
    scene = fresh(path)
    src = root(scene)
    part = max((o for o in logic.cached_tree(scene).members(src) if o.type == "MESH"),
               key=lambda o: len(o.data.polygons))
    n0 = len(scene.objects)
    for layout, s in LAYOUTS.items():
        foot, size = pattern.box(scene, src)
        slots = pattern.places_of(scene, pattern.settings_of(s), foot, size, False)
        want = [Matrix(pattern.core.matrix(k, foot)) for k in slots]
        light = pattern.make(scene, src, s, "LIGHT")
        got = drawn_at(scene, part)
        assert len(got) == len(want) + 1 and len(scene.objects) == n0 + len(want)
        for D in want:
            assert any(near(g, D @ part.matrix_world) for g in got), layout
        pattern.remove_pattern(scene, light)
        assert len(scene.objects) == n0 and len(drawn_at(scene, part)) == 1
        work = pattern.make(scene, src, s, "WORKING")
        assert len(work.copies) == len(want)
        name = part.get(build.PROP_NAME)
        for c, D in zip(work.copies, want):
            assert near(world_of(scene, name, c.ob), D @ world_of(scene, name, src)), layout
        assert not pattern.worked_on(scene, work)
        pattern.remove_pattern(scene, work)
        assert len(scene.objects) == n0 and not len(scene.fresing.patterns)


def test_working_copies_have_their_own_joints(crane):
    scene = crane
    src = root(scene)
    nj, nc = len(scene.fresing.joints), len(scene.fresing.cylinders)
    p = pattern.make(scene, src, {"count": 4, "dist": 20.0}, "WORKING")
    assert len(scene.fresing.joints) == 4 * nj and len(scene.fresing.cylinders) == 4 * nc
    boom = next(j for j in scene.fresing.joints if j.name.startswith("Boom") and j.name != "Boom")
    before = world_of(scene, "BOOM", src)
    joints.set_value(boom, math.radians(20))
    bpy.context.view_layer.update()
    assert near(world_of(scene, "BOOM", src), before)
    assert [c.key for c in pattern.worked_on(scene, p)] == ["1"]


def test_light_copies_follow_looks_pose_and_moves(crane):
    scene = crane
    src = root(scene)
    p = pattern.make(scene, src, {"count": 3, "dist": 20.0}, "LIGHT")
    boom = next(o for o in logic.cached_tree(scene).members(src) if o.get(build.PROP_NAME) == "BOOM")
    was = drawn_at(scene, boom)
    joints.set_value(joints.find(scene, "Boom"), math.radians(15))
    bpy.context.view_layer.update()
    now = drawn_at(scene, boom)
    assert len(now) == 3 and not any(near(a, b) for a in was for b in now)
    for k in (1, 2):
        assert any(near(g, Matrix.Translation((20.0 * k, 0, 0)) @ boom.matrix_world) for g in now)
    # the original is moved and turned: the row starts from it again
    place.move(scene, [src], Matrix.Translation((3, 4, 0)))
    bpy.context.view_layer.update()
    now = drawn_at(scene, boom)
    assert any(near(g, Matrix.Translation((40, 0, 0)) @ boom.matrix_world) for g in now)
    logic.set_hidden(boom, True)
    bpy.context.view_layer.update()
    assert not drawn_at(scene, boom)
    assert p.source == src


def test_change_keeps_work_and_asks_before_it_goes(crane):
    scene = crane
    src = root(scene)
    p = pattern.make(scene, src, {"count": 4, "dist": 20.0}, "WORKING")
    names = [c.ob.name for c in p.copies]
    place.move(scene, [p.copies[2].ob], Matrix.Translation((0, 1.5, 0)))      # moved by hand
    j = next(j for j in scene.fresing.joints if any(build.model_root_of(m) == p.copies[2].ob for m in joints.members(j)))
    joints.set_value(j, joints.get_value(j) + 0.1)
    p = pattern.change(scene, p, {**pattern.settings_of(p), "dist": 25.0})
    assert [c.ob.name for c in p.copies] == names
    d = p.copies[2].ob.matrix_basis.translation - src.matrix_basis.translation
    assert tuple(d) == pytest.approx((75, 1.5, 0), abs=1e-4)
    with pytest.raises(RuntimeError, match="your own work"):
        pattern.change(scene, p, {**pattern.settings_of(p), "count": 2})
    assert len(pattern.find(scene, p.key).copies) == 3
    p = pattern.change(scene, p, {**pattern.settings_of(p), "count": 2}, remove_worked=True)
    assert [c.ob.name for c in p.copies] == names[:1] and len(build.model_roots(scene)) == 2
    p = pattern.change(scene, p, {"layout": "CIRCLE", "count": 5, "radius": 30.0}, kind="LIGHT")
    assert pattern.tally(p) == {"LIGHT": 3, "WORKING": 1, "OUT": 0}


def test_one_copy_working_taken_out_left_out_and_back(crane):
    scene = crane
    src = root(scene)
    p = pattern.make(scene, src, {"count": 5, "dist": 20.0}, "LIGHT", out=["3"])
    assert pattern.tally(p) == {"LIGHT": 3, "WORKING": 0, "OUT": 1}
    place_was = pattern.shift(p.copies[0].ob) @ world_of(scene, "BASE", src)
    assert bpy.ops.fresing.pattern_working(name=p.copies[0].ob.name) == {"FINISHED"}
    p = scene.fresing.patterns[0]
    assert p.copies[0].kind == "WORKING" and near(world_of(scene, "BASE", p.copies[0].ob), place_was)
    ob = p.copies[1].ob.name
    assert bpy.ops.fresing.pattern_take_out(name=ob) == {"FINISHED"}
    assert len(build.model_roots(scene)) == 3 and scene.objects.get(ob) is None
    assert bpy.ops.fresing.pattern_skip(name=scene.fresing.patterns[0].copies[3].ob.name) == {"FINISHED"}
    assert pattern.tally(scene.fresing.patterns[0]) == {"LIGHT": 0, "WORKING": 1, "OUT": 3}
    assert scene.fresing.patterns[0].coll is None
    assert bpy.ops.fresing.pattern_put_back(key=scene.fresing.patterns[0].key) == {"FINISHED"}
    assert pattern.tally(scene.fresing.patterns[0]) == {"LIGHT": 3, "WORKING": 1, "OUT": 0}


def test_a_pattern_of_a_subassembly_and_of_a_part(crane):
    scene = crane
    src = next(o for o in logic.cached_tree(scene).members(root(scene)) if o.get(build.PROP_NAME) == "BOOM")
    joints.set_value(joints.find(scene, "Boom"), 0.0)
    bpy.context.view_layer.update()
    for kind in ("LIGHT", "WORKING"):
        p = pattern.make(scene, src, {"count": 3, "axis": "Y", "dist": 4.0}, kind)
        bpy.context.view_layer.update()
        if kind == "LIGHT":
            assert any(near(g, Matrix.Translation((0, 8, 0)) @ src.matrix_world) for g in drawn_at(scene, src))
        else:
            assert near(world_of(scene, "BOOM", p.copies[1].ob), Matrix.Translation((0, 8, 0)) @ src.matrix_world)
        pattern.remove_pattern(scene, p)


def test_what_other_functions_change(crane):
    scene = crane
    src = root(scene)
    p = pattern.make(scene, src, {"count": 4, "dist": 20.0}, "LIGHT")
    n = len(p.coll.objects)
    bpy.data.objects.remove(p.copies[0].ob)                          # Delete in Full access
    boom = next(o for o in logic.cached_tree(scene).members(src) if o.get(build.PROP_NAME) == "BOOM")
    bpy.context.view_layer.objects.active = boom
    for o in scene.objects:
        o.select_set(o == boom)
    assert bpy.ops.fresing.remove("EXEC_DEFAULT") == {"FINISHED"}    # a part of the original
    p = scene.fresing.patterns[0]
    assert pattern.tally(p) == {"LIGHT": 2, "WORKING": 0, "OUT": 1} and len(p.coll.objects) < n
    lines = remove.plan(scene, [p.source])["loses"]
    assert any("2 light copies go with the original" in x for x in lines)
    remove.remove(scene, [p.source])
    pattern.sync(scene)
    assert not len(scene.fresing.patterns) and not [o for o in scene.objects if o.get(pattern.TAG)]
    assert not [c for c in bpy.data.collections if c.name.startswith((pattern.SOURCE, pattern.FOLDER))]


def test_model_update_and_save_reopen(crane, tmp_path):
    scene = crane
    src = root(scene)
    p = pattern.make(scene, src, {"count": 3, "dist": 20.0}, "LIGHT")
    q = pattern.make(scene, src, {"count": 3, "axis": "Y", "dist": 25.0}, "WORKING")
    keys = (p.key, q.key)
    path = str(tmp_path / "pattern.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    p, q = (pattern.find(scene, k) for k in keys)
    assert pattern.tally(p)["LIGHT"] == 2 and pattern.tally(q)["WORKING"] == 2
    boom = next(o for o in logic.cached_tree(scene).members(p.source) if o.get(build.PROP_NAME) == "BOOM")
    assert len(drawn_at(scene, boom)) == 3
    before = [tuple(c.ob.matrix_basis.translation) for x in (p, q) for c in x.copies]
    # the other revision's cache: imported once, that model taken away again
    old = {r.name for r in build.model_roots(scene)}
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft") == {"FINISHED"}
    extra = next(r for r in build.model_roots(scene) if r.name not in old)
    cache = extra["fr_cache"]
    remove.remove(scene, [extra])
    reimport.update_model(bpy.context, pattern.find(scene, keys[0]).source, cache)
    scene = bpy.context.scene
    p, q = (pattern.find(scene, k) for k in keys)
    assert p.source in list(build.model_roots(scene)) and pattern.tally(q)["WORKING"] == 2
    assert {o.name for o in p.coll.objects} == {o.name for o in pattern.shown_objects(scene, p.source)}
    assert [tuple(c.ob.matrix_basis.translation) for x in (p, q) for c in x.copies] == [
        pytest.approx(b, abs=1e-5) for b in before]
    assert not pattern.worked_on(scene, q)
    p = pattern.change(scene, p, {**pattern.settings_of(p), "count": 4})
    assert pattern.tally(p)["LIGHT"] == 3


def test_the_pointer_meets_a_light_copy_not_the_original(crane):
    scene = crane
    src = root(scene)
    part = next(o for o in logic.cached_tree(scene).members(src) if o.get(build.PROP_NAME) == "BASE")
    p = pattern.make(scene, src, {"count": 3, "dist": 20.0}, "LIGHT")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = place.bounds(scene, part)
    # a spot of the base met from outside
    o, d = Vector((lo.x + 0.02, lo.y - 5, (lo.z + hi.z) / 2)), Vector((0, 1, 0))
    own = scene.ray_cast(dg, o, d)
    assert own[0]
    for k, c in enumerate(p.copies, 1):
        o2 = o + Vector((20.0 * k, 0, 0))
        for name, cast in (("Blender's ray", pattern.cast), ("the app's boxes", None)):
            if cast is None:
                assert hover.box_index(scene, dg, build_now=True) is not None
                got = hover.ray(scene, dg, o2, d)
            else:
                got = cast(scene, dg, o2, d)
            assert got[0] and got[4] == c.ob, (name, got)
            assert (got[1] - own[1] - Vector((20.0 * k, 0, 0))).length < 1e-4
    assert hover.ray(scene, dg, o, d)[4] == own[4].original


def test_left_out_places_say_so_and_the_clash_check_has_no_light_copies(crane):
    scene = crane
    src = root(scene)
    n = len(clash.parts(scene)) if hasattr(clash, "parts") else None
    pattern.make(scene, src, {"count": 3, "dist": 20.0}, "LIGHT")
    if n is not None:
        assert len(clash.parts(scene)) == n
    from fresing_render.blender import copy
    assert any("2 light copies stay with the original" in x for x in copy.plan(scene, [src])["left"])
    assert "2 light copies" in pattern.left_out_line(scene, "the web model")
    lo, hi = logic.update_bounds(scene)
    a, b = place.bounds(scene, src)
    assert hi[0] == pytest.approx(b.x + 40.0, abs=1e-3) and lo[0] == pytest.approx(a.x, abs=1e-3)


def test_the_operator_and_its_first_values(crane):
    scene = crane
    src = root(scene)
    for o in scene.objects:
        o.select_set(o == src)
    bpy.context.view_layer.objects.active = src
    assert bpy.ops.fresing.pattern(kind="LIGHT", count=3, dist=20.0, out="2") == {"FINISHED"}
    p = scene.fresing.patterns[0]
    assert pattern.tally(p) == {"LIGHT": 1, "WORKING": 0, "OUT": 1} and "row" in p.name
    assert bpy.ops.fresing.pattern(key=p.key, kind="LIGHT", count=3, dist=30.0) == {"FINISHED"}
    assert pattern.tally(scene.fresing.patterns[0])["LIGHT"] == 2
    assert pattern.proposed({"objects": 1000, "why": ""}, 4) == "WORKING"
    assert pattern.proposed({"objects": 1000, "why": ""}, 6) == "LIGHT"
    assert ops_pattern.out_keys("1 2,1") == {"1", "2,1"}
    assert bpy.ops.fresing.pattern_remove(key=p.key) == {"FINISHED"} and not len(scene.fresing.patterns)


def test_a_paste_that_fails_leaves_nothing(crane, monkeypatch):
    scene = crane
    src = root(scene)
    n = len(bpy.data.objects)
    from fresing_render.blender import linkages
    monkeypatch.setattr(linkages, "rebuild_from_specs", lambda *a, **k: 1 / 0)
    with pytest.raises(RuntimeError):
        pattern.make(scene, src, {"count": 3, "dist": 20.0}, "WORKING")
    assert len(bpy.data.objects) == n and not len(scene.fresing.patterns)
