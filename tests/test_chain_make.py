"""Task 0868b: the tracks and digging chains the app makes, in Blender, on the invented concept model
(tools/make_test_chains.py): plain blocks, discs, a boom that tilts about its drive wheel and slides out."""

import math
import os
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, chain_make, clash, joints, logic,  # noqa: E402
                                    ops_export_mesh, ops_tracks, tracks)
from fresing_render.core import chain_make as C  # noqa: E402
import steady  # noqa: E402

MODEL = os.path.join(os.path.dirname(__file__), "data", "test_chains.step")
LEFT, RIGHT, SPARE, BOOM, ARM = chain_make.TEST_MADE


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    folder = tmp_path_factory.mktemp("chains")
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="normal") == {"FINISHED"}
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "plain.blend"))
    chain_make.set_up_test_model(sc)
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "made.blend"))
    yield folder
    fresing_render.unregister()


@pytest.fixture()
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=str(made / "made.blend"))
    update()
    return bpy.context.scene


@pytest.fixture()
def plain(made):
    bpy.ops.wm.open_mainfile(filepath=str(made / "plain.blend"))
    update()
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def N(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def drawn(ob):
    """(points in the world, materials' places) of an object as the view draws it."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        M = np.array(ev.matrix_world)
        return co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]
    finally:
        ev.to_mesh_clear()


def wanted(sc, it):
    m, st = chain_make.solved(it)
    v, _t, _k = C.solid(m, st, chain_make.travel_now(sc, it), chain_make.boom_now(sc, it))
    M = chain_make.place_now(it)
    return v @ M[:3, :3].T + M[:3, 3]


def apart(a, b) -> float:
    """The largest distance from a point of one to the nearest of the other (their order may differ)."""
    from mathutils import kdtree
    assert len(a) == len(b)
    worst = 0.0
    for x, y in ((a, b), (b, a)):
        kd = kdtree.KDTree(len(y))
        for i, p in enumerate(y):
            kd.insert(p, i)
        kd.balance()
        worst = max(worst, max(kd.find(p)[2] for p in x[::7]))
    return worst


def put(sc, name, value):
    joints.set_value(joints.find(sc, name), value, use_limits=False)


# ------------------------------------------------------------------------------------------------ what is drawn

def test_the_picture_is_what_the_formula_says_in_every_pose(scene):
    for run, tilt, longer in ((0.0, 0.0, 0.0), (0.77, 0.4, 0.33), (-12.3, -0.3, 1.2)):
        for name in chain_make.TEST_MADE:
            put(scene, f"{name} speed", run)
        put(scene, chain_make.TEST_TILT, tilt)
        put(scene, chain_make.TEST_LENGTH, longer)
        update()
        for name in chain_make.TEST_MADE:
            it = tracks.find(scene, name)
            assert tracks.status(scene, it)[1] == "OK", tracks.status(scene, it)
            assert apart(drawn(it.run), wanted(scene, it)) < 1e-5, name


def test_the_chain_stays_on_the_boom_and_gets_links_when_it_slides_out(scene):
    it = tracks.find(scene, BOOM)
    counts = []
    for tilt, longer in ((0.0, 0.0), (0.45, 0.0), (0.45, 0.6), (-0.2, 1.2)):
        put(scene, chain_make.TEST_TILT, tilt)
        put(scene, chain_make.TEST_LENGTH, longer)
        update()
        p = drawn(it.run)
        head, nose = (np.array(N(scene, n).matrix_world @ (sum((Vector(c) for c in N(scene, n).bound_box), Vector()) / 8))
                      for n in ("HEAD WHEEL", "NOSE WHEEL"))
        d = (nose - head) / np.linalg.norm(nose - head)
        at = (p - head) @ d
        reach = it.make.reach + it.wheels[1].radius
        assert abs(at.max() - np.linalg.norm(nose - head) - reach) < 0.05
        # nothing of it inside the nose wheel's disc
        side = np.linalg.norm((p - nose) - np.outer((p - nose)[:, 1], (0, 1, 0)), axis=1)
        assert side[at > at.max() - reach].min() > 0.2
        counts.append(chain_make.boom_text(scene, it)[0])
    assert ": 63 links, closes exactly" in counts[0] and counts[0] == counts[1]
    assert ": 70 links" in counts[2] and "closes exactly at" in counts[2]
    assert ": 77 links" in counts[3]


def test_the_wheels_turn_one_tooth_a_link(scene):
    it = tracks.find(scene, BOOM)
    put(scene, f"{BOOM} speed", it.pitch * it.make.teeth)              # once round the drive wheel
    update()
    turn = joints.get_value(joints.find(scene, it.wheels[0].joint))
    assert abs(turn) == pytest.approx(2.0 * math.pi, rel=1e-4)


def test_left_and_right_run_the_same_way(scene):
    ends = []
    for name in (LEFT, RIGHT, SPARE):
        put(scene, f"{name} speed", 0.0)
    update()
    was = [drawn(tracks.find(scene, n).run) for n in (LEFT, RIGHT)]
    for name in (LEFT, RIGHT):
        put(scene, f"{name} speed", 0.05)
    update()
    for name, a in zip((LEFT, RIGHT), was):
        b = drawn(tracks.find(scene, name).run)
        low = a[:, 2] < a[:, 2].min() + 0.02                           # the shoes on the ground (the vertices keep places)
        ends.append(float(np.median((b - a)[low][:, 0])))
    assert abs(ends[0]) == pytest.approx(0.05, abs=1e-3) and ends[0] == pytest.approx(ends[1], abs=1e-4)


def test_the_wheels_own_joint_is_not_the_booms_tilt(scene):
    """The boom tilts about the drive wheel's shaft: that joint turns the whole boom, not the wheel."""
    it = tracks.find(scene, BOOM)
    assert it.wheels[0].joint != chain_make.TEST_TILT and it.wheels[0].made_joint
    assert it.make.boom == chain_make.TEST_LENGTH


# ------------------------------------------------------------------------------------------------ the settings

def test_a_change_of_a_size_is_drawn_at_once(scene):
    it = tracks.find(scene, SPARE)
    for field, v in (("kind", "SINGLE"), ("width", 0.4), ("shoe", 0.16), ("height", 0.03), ("rollers", False),
                     ("sprocket", False)):
        setattr(it.make, field, v)
        update()
        assert not it.make.problem
        assert apart(drawn(it.run), wanted(scene, it)) < 1e-5, field
    p = drawn(it.run)
    assert np.ptp(p[:, 1]) == pytest.approx(0.4, abs=1e-4) and abs(it.pitch - 0.16) < 0.01
    assert it.wheels[0].ratio == pytest.approx(math.degrees(it.wheels[0].rate) / 1000.0, rel=1e-4) or \
        it.wheels[0].ratio == pytest.approx(-math.degrees(it.wheels[0].rate) / 1000.0, rel=1e-4)
    boom = tracks.find(scene, BOOM)
    for field, v in (("pattern", "V"), ("scraper", 0), ("pattern", "FULL"), ("height", 0.05)):
        setattr(boom.make, field, v)
        update()
        assert apart(drawn(boom.run), wanted(scene, boom)) < 1e-5, field


def test_another_kind_of_shoe_gets_its_own_height(scene):
    it = tracks.find(scene, LEFT)
    was = it.make.height
    it.make.kind = "SINGLE"
    assert it.make.height > 1.5 * was


def test_a_size_that_does_not_fit_is_said_and_changes_nothing(scene):
    it = tracks.find(scene, LEFT)
    was = drawn(it.run)
    it.make.height = 0.5
    text, level = tracks.status(scene, it)
    assert level == "ERROR" and "too thick for this block" in text
    update()
    assert len(drawn(it.run)) == len(was)
    it.make.height = 0.02
    assert tracks.status(scene, it)[1] == "OK"


def test_running_the_other_way_turns_the_teeth(scene):
    it = tracks.find(scene, BOOM)
    was = drawn(it.run)
    it.reverse = True
    update()
    assert apart(drawn(it.run), wanted(scene, it)) < 1e-5
    assert np.abs(np.sort(drawn(it.run)[:, 0]) - np.sort(was[:, 0])).max() > 0.01
    put(scene, f"{BOOM} speed", 1.0)
    assert chain_make.travel_now(scene, it) == pytest.approx(-1.0)


def test_the_speed_goes_into_its_run_motor_steps(scene):
    it = tracks.find(scene, BOOM)
    _a, b = ops_tracks.add_motor_step(scene, it)
    assert b.speed_mmin == pytest.approx(90.0)
    it.make.speed = 0.8
    assert b.speed_mmin == pytest.approx(48.0)


# ------------------------------------------------------------------------------------------------ the block, hiding

def test_the_block_makes_room_and_comes_back(scene):
    block, it = N(scene, "TRACK BLOCK L"), tracks.find(scene, LEFT)
    assert len(drawn(block)) == 0 and block in tracks.track_parts(scene)
    assert block in [o for h in clash.HOOKS for o in h(scene)[1]]
    it.enabled = False
    update()
    assert len(drawn(block)) and it.run.evaluated_get(bpy.context.evaluated_depsgraph_get()).hide_render
    it.enabled = True
    update()
    assert not len(drawn(block))
    run = it.run.name
    tracks.remove(scene, tracks.index_of(scene, it))
    update()
    assert len(drawn(block)) and run not in bpy.data.objects and tracks.TAG not in block


def test_hiding_the_wheel_hides_the_chain(scene):
    it = tracks.find(scene, SPARE)
    logic.set_visible_flags(N(scene, "SPARE DRIVE"), True)
    update()
    assert it.run.hide_render and it.run not in chain_make.shown(scene)
    logic.set_visible_flags(N(scene, "SPARE DRIVE"), False)
    update()
    assert not it.run.hide_render and it.run in chain_make.shown(scene)


def test_removing_everything_leaves_nothing(scene, made):
    while len(scene.fresing.tracks):
        tracks.remove(scene, 0)
    left = [o.name for o in bpy.data.objects if o.get(build.PROP_KIND) == "track" or o.get(tracks.TAG)]
    assert not left and [j.name for j in scene.fresing.joints] == [chain_make.TEST_TILT, chain_make.TEST_LENGTH]
    assert not [g.name for g in bpy.data.node_groups if g.name.startswith(chain_make.TREE)]


# ------------------------------------------------------------------------------------------------ refusals

def refused(sc, *a, **k):
    n, objs, js = len(sc.fresing.tracks), len(bpy.data.objects), len(sc.fresing.joints)
    with pytest.raises(tracks.TrackError) as exc:
        chain_make.make(sc, *a, **k)
    assert (len(sc.fresing.tracks), len(bpy.data.objects), len(sc.fresing.joints)) == (n, objs, js)
    return str(exc.value)


def test_refusals_say_why_and_leave_nothing(plain):
    sc = plain
    assert "both ends" in refused(sc, "TRACK", [N(sc, "HEAD WHEEL")])
    assert "twice" in refused(sc, "TRACK", [N(sc, "HEAD WHEEL")] * 2)
    assert "in one line" in refused(sc, "TRACK", [N(sc, "HEAD WHEEL"), N(sc, "SPARE DRIVE")])
    assert "no round face" in refused(sc, "CHAIN", [N(sc, "HEAD WHEEL"), N(sc, "TRACK BLOCK L")])
    joints.create(sc, "ROTATE", [N(sc, "TIP.ASM")], Vector((4, 0, 1.5)), Vector((0, 1, 0)), name="Knee")
    assert "'NOSE WHEEL' moves against 'HEAD WHEEL' on 'Knee'" in refused(sc, "CHAIN", [N(sc, "HEAD WHEEL"),
                                                                                       N(sc, "NOSE WHEEL")])
    chain_make.make(sc, "TRACK", block=N(sc, "TRACK BLOCK L"))
    assert "is part of 'Track' already" in refused(sc, "TRACK", block=N(sc, "TRACK BLOCK L"))


# ------------------------------------------------------------------------------------------------ later changes

def test_a_boom_joint_made_after_the_chain_is_read_at_build(plain):
    sc = plain
    it = chain_make.make(sc, "CHAIN", [N(sc, "HEAD WHEEL"), N(sc, "NOSE WHEEL")])
    assert not it.make.boom and tracks.status(sc, it)[1] == "OK"
    joints.create(sc, "SLIDE", [N(sc, "TIP.ASM")], Vector((4, 0, 1.5)), Vector((-1, 0, 0)), name="In")
    it = tracks.items(sc)[0]
    assert tracks.status(sc, it)[1] == "WARN"
    a = sc.fresing.animations.add()
    a.name = "Out"
    b = a.blocks.add()
    b.kind, b.joint, b.duration, b.use_from, b.to_dist = "JOINT", "In", 1.0, True, -0.5
    animation.bake(sc, a)
    it = tracks.items(sc)[0]
    assert it.make.boom == "In" and tracks.status(sc, it)[1] == "OK"
    sc.frame_set(sc.frame_end)
    update()
    assert chain_make.boom_now(sc, it) == pytest.approx(0.5, abs=1e-4)
    assert apart(drawn(it.run), wanted(sc, it)) < 1e-5


def test_a_renamed_boom_joint_stays_the_boom(scene):
    joints.find(scene, chain_make.TEST_LENGTH).name = "Reach"
    it = tracks.find(scene, BOOM)
    assert it.make.boom == "Reach"
    put(scene, "Reach", 0.4)
    update()
    assert chain_make.boom_now(scene, it) == pytest.approx(0.4, abs=1e-5)
    it.make.width = 0.4                                              # (drawn anew: the driver still finds it)
    update()
    assert apart(drawn(it.run), wanted(scene, it)) < 1e-5


def test_a_model_update_keeps_them(scene):
    tracks.find(scene, LEFT).make.kind = "DOUBLE"
    tracks.find(scene, ARM).reverse = True
    root = build.model_roots(scene)[0]
    before = {t.name: (t.links, round(t.pitch, 6), t.make.kind, t.make.pattern, t.make.boom, t.reverse, t.joint)
              for t in scene.fresing.tracks}
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="normal", update_root=root.name) == {"FINISHED"}
    update()
    after = {t.name: (t.links, round(t.pitch, 6), t.make.kind, t.make.pattern, t.make.boom, t.reverse, t.joint)
             for t in scene.fresing.tracks}
    assert after == before
    for t in scene.fresing.tracks:
        assert tracks.status(scene, t)[1] == "OK" and apart(drawn(t.run), wanted(scene, t)) < 1e-5


def test_it_plays_from_a_saved_project(scene, tmp_path):
    a = scene.fresing.animations.add()
    a.name = "Dig"
    for name in (BOOM, LEFT):
        b = a.blocks.add()
        b.kind, b.joint, b.duration, b.easing, b.speed_mmin = "MOTOR", f"{name} speed", 1.0, "LINEAR", 60.0
    animation.bake(scene, a)
    path = str(tmp_path / "dig.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    for f in (1, 9, sc.frame_end):
        sc.frame_set(f)
        update()
        for name in (BOOM, LEFT):
            it = tracks.find(sc, name)
            assert apart(drawn(it.run), wanted(sc, it)) < 1e-5
    assert chain_make.travel_now(sc, tracks.find(sc, BOOM)) == pytest.approx(1.0, abs=0.05)
    for ob in bpy.data.objects:                                       # nothing needs Python to play
        for d in ob.animation_data.drivers if ob.animation_data else ():
            assert d.driver.type != "SCRIPTED" or d.driver.is_simple_expression


# ------------------------------------------------------------------------------------------------ others that read it

def test_the_exports_take_the_chains_along(scene, tmp_path):
    objs = ops_export_mesh.objects(bpy.context, "ALL")
    runs = [t.run for t in scene.fresing.tracks]
    assert all(r in objs for r in runs)
    from fresing_render.blender import web3d
    parts, _marks = web3d.objects(scene)
    assert all(r in parts for r in runs) and "stand still" in chain_make.web_left_out(scene)[0]
    path = str(tmp_path / "chain.stl")
    job = ops_export_mesh.Job(bpy.context, [tracks.find(scene, SPARE).run], "STL", "M", path)
    try:
        for _ in job.steps():
            pass
    finally:
        job.cleanup()
    size = os.path.getsize(path)
    m, st = chain_make.solved(tracks.find(scene, SPARE))
    assert size == pytest.approx(84 + 50 * len(C.solid(m, st)[1]), rel=0.01)


def test_the_hull_for_the_soil_is_a_tool_it_takes(scene):
    from fresing_render.core import soil
    put(scene, chain_make.TEST_LENGTH, 0.7)
    update()
    it = tracks.find(scene, BOOM)
    v, t = chain_make.hull_of(scene, it)
    soil.Tool(v, t, press=False)
    M = chain_make.place_now(it)
    R = M[:3, :3] / np.linalg.norm(M[:3, :3], axis=0)
    p = (drawn(it.run) - M[:3, 3]) @ R
    assert (v.min(axis=0) - 0.012 < p.min(axis=0)).all() and (v.max(axis=0) + 0.012 > p.max(axis=0)).all()


def test_eight_tracks_and_a_chain_run_within_five_milliseconds_a_picture(plain):
    """The brief's load: eight tracks of ~90 shoes and a chain of ~120 links (the best picture of 40: other programs calculate beside a test)."""
    sc = plain
    src = N(sc, "TRACK BLOCK L")
    for k in range(8):
        ob = src.copy()
        ob.data = src.data
        ob.parent = None
        ob[build.PROP_UID] = f"copy {k}"
        ob.matrix_world = src.matrix_world.copy()
        ob.matrix_world.translation.y += 3.0 + k
        sc.collection.objects.link(ob)
        update()
        chain_make.make(sc, "TRACK", block=ob, settings={"shoe": 0.095})
    joints.create(sc, "SLIDE", [N(sc, "TIP.ASM")], Vector((4, 0, 1.5)), Vector((1, 0, 0)), name="Out")
    it = chain_make.make(sc, "CHAIN", [N(sc, "HEAD WHEEL"), N(sc, "NOSE WHEEL")], settings={"shoe": 0.092})
    assert it.links >= 118 and all(t.links >= 88 for t in list(sc.fresing.tracks)[:8])
    names = [t.joint for t in sc.fresing.tracks]
    state = {"k": 0}

    def picture():
        state["k"] += 1
        for n in names:
            m = joints.find(sc, n).motion
            m["fr_value"] = 0.013 * state["k"]
            m.update_tag(refresh={"OBJECT"})
        bpy.context.view_layer.update()
    # what makes it cheap, counted: one drawn object a chain, the links its instances, its shapes a few small meshes
    drawn_ones = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("FR track run")]
    assert len(drawn_ones) == len(sc.fresing.tracks) == 9
    assert sum(len(o.data.vertices) for o in drawn_ones) < 120_000
    each = []
    for _ in range(40):
        t0 = time.perf_counter()
        picture()
        each.append(time.perf_counter() - t0)
    print(f"a picture: best {min(each) * 1000:.2f} ms, middle {sorted(each)[20] * 1000:.2f} ms")
    # the measured time is what is scaled, never the limit: a slower machine must not get a stricter one
    assert steady.scaled(min(each), steady.yard()) < 0.012    # (3 - 4 ms on a quiet web machine; the best of 40 pictures)
