"""1006g. Count Blender's work and compare unrounded Build results.

For the longer comparison, use this test file on each revision with PYTHONPATH=.
and fresh output files, using the same tour.build_all(folder, '9.9.9') files.

    python tests/test_build_many_parts.py folder before.jsonl all
    python tests/test_build_many_parts.py folder after.jsonl all
    python tests/test_build_many_parts.py compare before.jsonl after.jsonl

Repeat with random instead of all for 200 seeded films and their rebuilds.
"""
from __future__ import annotations

SECS = 47      # until a run has recorded it (task 1022)

import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import bmesh  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation as A, build, drawn, flex, joints, machine_floor as floor, paths  # noqa: E402
import test_cable_runs_over_rollers_0835d as rollers  # noqa: E402
from test_film_check_0852h import checks, click, started  # noqa: E402,F401
from test_panel_cache import _model  # noqa: E402
from test_flex import steps  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def model(kind, n=10):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    root, groups, parts = _model(n + 2, 10)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=0.1)
    bm.to_mesh(parts[0].data)
    bm.free()
    for o in [root, *groups, *parts]:
        o[build.PROP_UID] = o[build.PROP_NAME] = o.name
    parts[0].location = (1, 0, 1)
    parts[-1].location.z = -1
    build.ensure_bases(sc)
    bpy.context.view_layer.update()
    rotate = kind == "rotate"
    axis = Vector((0, 0, 1) if rotate else (1, 0, 0))
    with joints._batch(sc, objs=parts[:n]):
        for i, o in enumerate(parts[:n]):
            joints.create(sc, "ROTATE" if rotate else "SLIDE", [o], o.location.copy(), axis, name=f"Travel {i}")
    if kind in ("chain", "hose"):
        a, b = [drawn.spot(o, -1, o.matrix_world.translation + Vector((0.05, 0, 0)), Vector((1, 0, 0)))
                for o in (parts[-2], parts[0])]
        if kind == "chain":
            flex.draw_chain(sc, a, b)
        else:
            flex.draw_hose(sc, [a, b])
    anim = steps(sc, [(j.name, 0, 1 if rotate else .24, 1 if rotate else .08) for j in sc.fresing.joints])
    return sc, anim, parts


def cable(folder):
    sc = rollers.carried(folder)
    a = sc.fresing.animations[0]
    b = a.blocks.add()
    b.kind, b.joint, b.duration, b.easing = "JOINT", "Travel", .24, "LINEAR"
    b.use_from, b.to_dist = True, .08
    return sc, a


def test_height_repeated_and_changed():
    sc, a, parts = model("slide", 1)
    A.bake(sc, a)
    old = A.stand_before(sc)
    count = floor.MEASURED[0]
    A.bake(sc, a)
    assert A.stand_before(sc) == old and old
    assert floor.MEASURED[0] == count
    A.clear_keys(sc)
    foot = parts[-1]

    def check():
        bpy.context.view_layer.update()
        want = floor._measure(sc, floor.roots(sc))
        got = floor.before_build(sc)
        assert {k: v[1] for k, v in got.items()} == want

    floor.before_build(sc)
    count = floor.MEASURED[0]
    sc.fresing["floor_offset"] = .01
    floor.before_build(sc)
    assert floor.MEASURED[0] == count + 1
    foot.location.z -= .01
    check()
    foot.hide_set(True)
    check()
    foot.hide_set(False)
    foot[build.PROP_EXCLUDED] = True
    check()
    del foot[build.PROP_EXCLUDED]
    foot.data.vertices[0].co.z -= .4
    foot.data.update()
    check()
    bpy.data.objects.remove(foot, do_unlink=True)
    check()


@pytest.mark.parametrize("kind", ["slide", "rotate", "chain", "hose", "cable"])
def test_repeat_build(kind, tmp_path):
    sc, a = cable(tmp_path) if kind == "cable" else model(kind, 10 if kind == "rotate" else 1)[:2]
    first = A.bake(sc, a)
    assert not first["warnings"]
    expected = snapshot(sc)
    actions = [j.motion.animation_data.action.session_uid for j in sc.fresing.joints if j.motion.animation_data.action]
    updates = []
    handlers = bpy.app.handlers

    def count(*args):
        updates.append(sc.frame_current)

    handlers.depsgraph_update_pre.append(count)
    handlers.frame_change_pre.append(count)
    try:
        assert A.bake(sc, a) == first
    finally:
        handlers.frame_change_pre.remove(count)
        handlers.depsgraph_update_pre.remove(count)
    if kind in ("slide", "rotate"):
        assert [j.motion.animation_data.action.session_uid for j in sc.fresing.joints if j.motion.animation_data.action] == actions
    else:
        assert updates == [1], updates
    assert snapshot(sc) == expected
    sc.frame_set(first["frames"])
    assert joints.get_value(joints.find(sc, a.blocks[0].joint)) == pytest.approx(1 if kind == "rotate" else .08)
    A.clear_keys(sc)
    assert not any(action.get(A.TAG) for action in bpy.data.actions)


def test_changed_joint_cannot_reuse_clean_film_check(tmp_path):
    """The same film, frame range and actions. Only the end of one arm changes."""
    from fresing_render.blender import clash, film_check
    from test_clash import arms, load
    sc = load(tmp_path)
    a = arms(sc)
    b = a.blocks[1]
    full = b.to_angle
    b.to_angle = full / 2

    def check():
        job = film_check.Job(sc, [(a.name, (0, 0))], "", {})
        for _ in film_check.work(sc, job):
            pass
        return job.result["n"]

    assert check() == 0
    actions = [act.session_uid for act in bpy.data.actions if act.get(A.TAG)]
    b.to_angle = full
    assert check() == 1
    assert [act.session_uid for act in bpy.data.actions if act.get(A.TAG)] == actions
    assert clash.state(sc)["checked"]
    if bpy.app.timers.is_registered(clash._stale_timer):
        bpy.app.timers.unregister(clash._stale_timer)
    b.to_angle = full / 2
    A.bake(sc, a)
    assert clash.state(sc)["stale"] and film_check.record_of(sc, a.name, fresh=True) is None
    assert bpy.app.timers.is_registered(clash._stale_timer)
    clash._stale_timer()
    assert not sc.fresing.clash.checked and not sc.fresing.clash.rows
    assert not any(m.name.startswith(clash.MARK) for m in sc.timeline_markers)


def test_edit_after_look_must_ask_before_render(tmp_path, started, checks):
    """The desktop film check sequence through the operators, with render starts counted."""
    from fresing_render.blender import film_check
    from test_clash import arms, load
    sc = load(tmp_path)
    a = arms(sc)
    click()
    assert bpy.ops.fresing.film_check_look() == {"FINISHED"}
    assert sc.frame_current == sc.frame_end
    a.blocks[1].to_angle *= .999
    click()
    assert not started and len(checks) == 2 and film_check.RUN["job"].phase == "ASK"
    assert bpy.ops.fresing.film_check_cancel() == {"FINISHED"}
    assert not started and not sc.fresing.queue
    click()
    assert not started and film_check.RUN["job"].phase == "ASK"
    assert bpy.ops.fresing.film_check_anyway() == {"FINISHED"}
    assert started == [[a.name]]
    sc.fresing.queue.clear()
    click()
    assert started == [[a.name], [a.name]] and film_check.RUN["job"] is None


def test_late_clash_result_for_same_film_is_rejected(tmp_path):
    from fresing_render.blender import clash
    from test_clash import arms, load
    sc = load(tmp_path)
    a = arms(sc)
    A.bake(sc, a)
    pending = clash.check(sc, store=False)
    assert not sc.fresing.clash.checked
    a.blocks[1].to_angle *= .5
    A.bake(sc, a)
    assert not clash.save(sc, pending)


def test_undo_redo_restore_the_clash_signature_of_the_keys():
    from fresing_render.blender import clash
    sc, a, _ = model("slide", 1)
    A.bake(sc, a)
    full = clash.build_signature(sc)
    bpy.ops.ed.undo_push(message="Full slide")
    a.blocks[0].to_dist *= .5
    A.bake(sc, a)
    bpy.ops.ed.undo_push(message="Half slide")
    half = clash.build_signature(sc)
    assert half != full
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert clash.build_signature(bpy.context.scene) == full
    assert bpy.ops.ed.redo() == {"FINISHED"}
    assert clash.build_signature(bpy.context.scene) == half


def test_interrupted_rebuild_drops_unused_actions(monkeypatch):
    sc, a, _ = model("rotate")
    A.bake(sc, a)
    expected = snapshot(sc)

    def fail(scene, anim):
        raise RuntimeError("interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(A, "_fresh_blur", fail)
        with pytest.raises(RuntimeError, match="interrupted"):
            A.bake(sc, a)
    assert not any(action.get(A.TAG) for action in bpy.data.actions)
    assert not A._NOTED
    A.bake(sc, a)
    assert snapshot(sc) == expected


def test_changed_motion_and_parent_read_again():
    sc, a, parts = model("chain", 1)
    A.bake(sc, a)
    for change in ("key", "parent"):
        before = flex._STATE["steps"]
        if change == "key":
            a.blocks[0].to_dist *= .5
        else:
            parts[-2].parent.location.z += .125
            bpy.context.view_layer.update()
        A.bake(sc, a)
        assert flex._STATE["steps"] - before == 7
        expected = snapshot(sc)
        A.bake(sc, a)
        assert flex._STATE["steps"] - before == 7 and snapshot(sc) == expected


def test_water_and_hose_read_together(monkeypatch):
    from fresing_render.blender import moving_water
    sc, a, parts = model("hose", 1)
    assert moving_water.add(sc, [parts[0]])
    result = []

    def read(scene):
        result.append(flex.read_places(scene, [parts[0]], 1, 7))
        return []

    monkeypatch.setattr(moving_water, "after_build", read)
    before = flex._STATE["steps"]
    A.bake(sc, a)
    assert flex._STATE["steps"] - before == 7
    flex.drop_read()
    read(sc)
    assert np.array_equal(result[0][parts[0].name], result[1][parts[0].name])


def test_interrupted_read(monkeypatch):
    from fresing_render.blender import logic
    sc, _, parts = model("slide", 1)
    ob = parts[-1]
    ob.keyframe_insert("location", frame=1)
    ob.keyframe_insert("hide_viewport", frame=1)
    sc.frame_set(4, subframe=.25)
    writes = []
    original = logic._write_switches

    def record(rows, *args, **kwargs):
        writes.extend(v for o, v in rows.get("hide_viewport", []) if o == ob)
        return original(rows, *args, **kwargs)

    monkeypatch.setattr(logic, "_write_switches", record)
    gen = flex.read_steps(sc, parts[:1], 1, 7)
    next(gen)
    assert ob.hide_viewport and flex._hide_curves(ob)[0].mute
    gen.close()
    assert not ob.hide_viewport and not flex._hide_curves(ob)[0].mute

    def fail(o):
        raise RuntimeError("interrupted")

    monkeypatch.setattr(flex, "_world", fail)
    with pytest.raises(RuntimeError, match="interrupted"):
        flex.read_places(sc, parts[:1], 1, 7)
    assert not ob.hide_viewport and not flex._hide_curves(ob)[0].mute
    assert sc.frame_current == 4 and sc.frame_subframe == .25
    assert writes == [True, False, True, False]


def snapshot(sc):
    """No rounding. Include all action channels, even on non-object IDs, and drivers with their targets."""
    from hashlib import sha256
    import json

    def digest(value):
        return sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()

    def curve(fc):
        points = [(tuple(k.co), tuple(k.handle_left), tuple(k.handle_right), k.handle_left_type, k.handle_right_type,
                   k.interpolation, k.easing, k.amplitude, k.back, k.period, k.type) for k in fc.keyframe_points]
        return (fc.data_path, fc.array_index, fc.extrapolation, fc.mute, len(points), digest(points))

    out = {}
    for prop in bpy.data.bl_rna.properties:
        if prop.type != 'COLLECTION':
            continue
        for ob in getattr(bpy.data, prop.identifier):
            ad = getattr(ob, 'animation_data', None)
            if not ad:
                continue
            curves = []
            if ad.action:
                for layer in ad.action.layers:
                    for strip in layer.strips:
                        for cb in strip.channelbags:
                            curves.extend(curve(fc) for fc in cb.fcurves)
            drivers = []
            for fc in ad.drivers:
                d = fc.driver
                variables = [(v.name, v.type, [(t.id.name if t.id else None, t.data_path, t.bone_target,
                                                t.transform_type, t.transform_space) for t in v.targets]) for v in d.variables]
                drivers.append((curve(fc), d.type, d.expression, variables))
            if curves or drivers:
                out[f"{prop.identifier}/{ob.name}"] = digest([sorted(curves), sorted(drivers)])
    for ob in sc.objects:
        if ob.type == "MESH" and ("flex shapes" in ob.name or "cable shapes" in ob.name):
            xyz = np.empty(len(ob.data.vertices) * 3, np.float32)
            ob.data.vertices.foreach_get("co", xyz)
            out["shape/" + ob.name] = sha256(xyz.tobytes()).hexdigest()
    out["floor"] = A.stand_before(sc)
    out["frames"] = sc.frame_end
    return out


def examples(folder, output, which):
    """Run on both revisions with the same folder of tour.build_all(folder, '9.9.9') files. Compare the JSON."""
    from fresing_render.blender import tour
    import random
    import json

    rng = random.Random(1040)
    with open(output, "a", encoding="utf-8") as file:
        def save(key, sc, a):
            sc.fresing.animations_index = list(sc.fresing.animations).index(a)
            info = A.bake(sc, a)
            got = snapshot(sc)
            if which == "random":
                # Compare the evaluated motion too. Equal curves alone cannot detect
                # a stale parent, roller or driver. Restore the first pose for Build.
                from hashlib import sha256
                parts = sorted(sc.objects, key=lambda ob: ob.name)
                places = sha256()
                for frame in range(sc.frame_start, sc.frame_end + 1):
                    sc.frame_set(frame)
                    places.update(np.asarray([ob.matrix_world for ob in parts], np.float32).tobytes())
                sc.frame_set(sc.frame_start)
                got.update(places=places.hexdigest(), result=info)
            print(json.dumps([key, a.name, got], sort_keys=True), file=file, flush=True)

        if which == "random":
            for i in range(200):
                kind = rng.choice(("slide", "rotate", "hose", "chain", "cable"))
                if kind == "cable":
                    sc, a = cable(folder)
                else:
                    sc, a, _ = model(kind, rng.randint(1, 15) if kind == "rotate" else 1)
                for b in a.blocks:
                    b.easing = rng.choice(("SMOOTH", "EASE_IN", "EASE_OUT", "LINEAR"))
                    b.duration = rng.uniform(.12, .48)
                    b.to_dist, b.to_angle = rng.uniform(.02, .10), rng.uniform(-3., 3.)
                if i % 11 == 0:                # a real warning on both paths
                    a.blocks.add().joint = "Missing joint"
                save(i, sc, a)
                save(i, sc, a)                  # identical Build
                if i % 2:
                    a.blocks[0].duration += .12
                else:                            # same length and action, new travel
                    a.blocks[0].to_dist *= .5
                    a.blocks[0].to_angle *= .5
                save(i, sc, a)
            return
        for key in tour.SETS:
            if which != "all" and key not in which.split(","):
                continue
            bpy.ops.wm.open_mainfile(filepath=tour.set_path(folder, '9.9.9', key))
            sc = bpy.context.scene
            if not sc.fresing.animations:
                # A tour example without a film can still have drivers.
                print(json.dumps([key, None, snapshot(sc)], sort_keys=True), file=file, flush=True)
            for a in list(sc.fresing.animations):
                save(key, sc, a)
                A.clear_keys(sc)


def compare(before, after):
    import json
    from itertools import zip_longest

    count = 0
    with open(before, encoding="utf-8") as old, open(after, encoding="utf-8") as new:
        for i, (a, b) in enumerate(zip_longest(old, new), 1):
            assert a and b, f"Missing Build at line {i}"
            key, name, wanted = json.loads(a)
            other, label, got = json.loads(b)
            assert (other, label) == (key, name), (i, key, name, other, label)
            assert wanted == got, (i, key, name, [k for k in wanted.keys() | got.keys() if wanted.get(k) != got.get(k)])
            count += 1
    assert count
    print(count, "snapshots match")


if __name__ == "__main__":
    if sys.argv[1] == "compare":
        compare(*sys.argv[2:])
        sys.exit(0)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    examples(*sys.argv[1:])
    fresing_render.unregister()
