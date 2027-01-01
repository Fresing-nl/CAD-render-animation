"""Task 0875a, by an independent tester: is what the panels keep ever old? After every kind of change the kept answers
(``panel_cache``) and the address of a list row (``item_path``) are compared with the ones worked out afresh."""

import os
import random
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, handlers, item_path, joint_show, joints,  # noqa: E402
                                    lead_motions, lesson, logic, panel_cache, panels, weather_sky, web3d_film)

DATA = os.path.join(os.path.dirname(__file__), "data")
REGION = types.SimpleNamespace(region=object())                 # what a panel sees while Blender draws a region


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    panel_cache.drop()
    logic.drop_tree_cache()
    joint_show.clear()
    return bpy.context.scene


def _link(ob, scene=None):
    (scene or bpy.context.scene).collection.objects.link(ob)
    return ob


def _model(n_parts=24, per_asm=6, name="Model"):
    me = bpy.data.meshes.new("m")
    root = bpy.data.objects.new(name, None)
    root[build.PROP_ROOT], root[build.PROP_KIND] = 1, "assembly"
    _link(root)
    asms, parts = [], []
    for i in range(n_parts // per_asm):
        a = bpy.data.objects.new(f"{name} ASM {i}", None)
        a[build.PROP_KIND], a.parent = "assembly", root
        asms.append(_link(a))
    for i in range(n_parts):
        o = bpy.data.objects.new(f"{name} P {i}", me)
        o[build.PROP_KIND], o.parent = "part", asms[i % len(asms)]
        parts.append(_link(o))
    bpy.context.view_layer.update()
    return root, asms, parts


def _camera(scene):
    return next((o for o in scene.objects if o.get("fr_anim_camera") and o.type == "CAMERA"), None)


def _parts_of(scene, j):
    main, riders = joint_show.joint_parts(scene, j)
    return main + riders


def _compare(after, scene=None, only_joint=None):
    """One redraw after Blender's own update: every kept answer against the fresh one."""
    bpy.context.view_layer.update()
    sc = scene or bpy.context.scene
    with panel_cache.drawing(REGION):
        assert panel_cache.model_roots(sc) == build.model_roots(sc), after
        assert panel_cache.part_count(sc) == sum(1 for _ in build.iter_parts(sc)), after
        assert panel_cache.film_camera(sc) == _camera(sc), after
        assert panel_cache.work_lights(sc) == weather_sky.work_lights(sc), after
        for j in ([only_joint] if only_joint is not None else sc.fresing.joints):
            assert panel_cache.joint_parts(sc, j) == _parts_of(sc, j), after


# ---------------------------------------------------------------------------
# faults
# ---------------------------------------------------------------------------

def test_a_joint_that_takes_another_one_s_old_name_shows_its_own_parts():
    """A is renamed C, then B is renamed A: the panel must say what the new A moves (kept by the joint's name only; a
    rename tells the keeping nothing)."""
    sc = _fresh()
    _root, asms, parts = _model()
    joints.create(sc, "ROTATE", [asms[0]], (0, 0, 0), (0, 0, 1), name="A")
    joints.create(sc, "ROTATE", [asms[1]], (0, 0, 0), (0, 0, 1), name="B")
    J = sc.fresing.joints
    parts[1].hide_set(True)                                      # one of B's
    joint_show.clear()
    bpy.context.view_layer.update()
    assert (joint_show.hidden_count(sc, J["A"]), joint_show.hidden_count(sc, J["B"])) == (0, 1)
    for old, new in (("A", "C"), ("B", "A")):
        J[old].name = new
        bpy.context.view_layer.update()                          # Blender's update before each redraw
    assert panel_cache.joint_parts(sc, J["A"]) == _parts_of(sc, J["A"])
    assert joint_show.hidden_count(sc, J["A"]) == 1


def test_a_joint_s_freed_part_is_noticed_as_the_others_are():
    """One part out and one in, not yet told to the keeping: roots, camera and lights notice a freed object and look
    again; the joint's parts must too (``hidden_count`` swallows the error and says 0)."""
    sc = _fresh()
    _root, asms, parts = _model()
    joints.create(sc, "ROTATE", [asms[0]], (0, 0, 0), (0, 0, 1), name="A")
    j = sc.fresing.joints["A"]
    mine = [p for p in parts if p.parent == asms[0]]
    mine[1].hide_set(True)
    joint_show.clear()
    bpy.context.view_layer.update()
    assert joint_show.hidden_count(sc, j) == 1
    with handlers.pause_live():
        _link(bpy.data.objects.new("other", None))
        bpy.data.objects.remove(mine[0])
        bpy.context.view_layer.update()
    assert joint_show.hidden_count(sc, j) == 1


# ---------------------------------------------------------------------------
# found right
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("seed", (1, 2))
def test_random_changes_with_undo_and_redo_never_leave_an_old_answer(seed, capsys):
    rnd = random.Random(seed)
    _fresh()
    _model()
    for m in "ab":                                               # Undo needs two steps to be there
        bpy.ops.ed.undo_push(message=m)

    def scene():
        return bpy.context.scene

    def of(kind):
        return [o for o in scene().objects if o.get(build.PROP_KIND) == kind and not o.get(build.PROP_ROOT)]

    def swap():
        p = rnd.choice(of("part"))
        q = bpy.data.objects.new("in its place", p.data)
        q[build.PROP_KIND], q.parent = "part", p.parent
        _link(q)
        bpy.data.objects.remove(p)

    def reparent():
        rnd.choice(of("part")).parent = rnd.choice(of("assembly"))

    def joint():
        joints.create(scene(), "ROTATE", [rnd.choice(of("assembly") + of("part"))], (0, 0, 0), (0, 0, 1),
                      name=f"J{rnd.randrange(9)}")

    def follow():
        a, b = rnd.sample(list(scene().fresing.joints), 2)
        if not b.follows:
            a.follows = b.name

    def camera():
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam["fr_anim_camera"] = True
        _link(cam)

    def unlink():
        o = rnd.choice(of("part"))
        for c in list(o.users_collection):
            c.objects.unlink(o)

    def hide():
        o = rnd.choice(of("part"))
        o.hide_viewport = not o.hide_viewport

    def scenes():
        if len(bpy.data.scenes) < 3:
            bpy.ops.scene.new(type=rnd.choice(["LINK_COPY", "FULL_COPY"]))
        else:
            bpy.context.window.scene = rnd.choice(list(bpy.data.scenes))

    def scene_out():
        if len(bpy.data.scenes) > 1:
            bpy.data.scenes.remove(rnd.choice(list(bpy.data.scenes)))

    def lists():
        for rows in (scene().fresing.animations, scene().fresing.lead_motions):
            row = rows.add()
            if hasattr(row, "rows"):
                row.rows.add(), row.rows.add(), row.stops.add()
            rows.move(len(rows) - 1, 0)
            if len(rows) > 3:
                rows.remove(1)
    changes = [(f.__name__, f) for f in (swap, reparent, joint, follow, camera, unlink, hide, scenes, scene_out, lists)]
    changes += [
        ("add model", lambda: _model(6, 3, name="More")),
        ("remove part", lambda: bpy.data.objects.remove(rnd.choice(of("part")))),
        ("remove joint", lambda: joints.remove(scene(), rnd.choice(list(scene().fresing.joints)))),
        ("add light", lambda: weather_sky.add_work_light(scene(), rnd.choice(of("part")), "SPOT")),
        ("remove light", lambda: weather_sky.remove_work_light(scene(), rnd.choice(weather_sky.work_lights(scene())))),
        ("remove camera", lambda: bpy.data.objects.remove(rnd.choice([o for o in bpy.data.objects if o.type == "CAMERA"])))]
    steps = [("undo", bpy.ops.ed.undo)] * 5 + [("redo", bpy.ops.ed.redo)] * 3 + [("tree", lambda: logic.cached_tree(scene()))]
    done = 0
    for k in range(350):
        action = rnd.choice(changes + steps)
        name, fn = action
        with capsys.disabled():                   # a native crash loses pytest's captured output
            print(f"seed {seed}, step {k}: {name}", flush=True)
        try:
            fn()
            done += 1
            if action in changes:
                bpy.ops.ed.undo_push(message=str(k))
        except (IndexError, ValueError, RuntimeError):           # nothing there to change, nothing to undo
            pass
        js = list(scene().fresing.joints)
        _compare(f"{k}: {name}", only_joint=rnd.choice(js) if js else None)
        s = scene().fresing
        for row in [*s.animations, *s.lead_motions, *(r for m in s.lead_motions for r in [*m.rows, *m.stops])]:
            assert item_path.path_of(row) == row.path_from_id()
    assert done > 200


def test_a_model_update_and_build_stop_build_on_the_crane():
    """Another revision of the model, the film's camera made, left by Stop, moved to another camera, gone; a file opened
    twice (same names, same counts); a full copy of the scene."""
    _fresh()
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_a.step"), quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    lesson.run(sc, "crane")
    animation.clear_keys(sc)
    _compare("the crane")
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_b.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    _compare("model update")
    cam = next(o for o in sc.objects if o.type == "CAMERA")
    other = cam.copy()
    other.location.x += 1.0
    _link(other)
    b = sc.fresing.animations[0].blocks.add()
    b.kind, b.camera_mode, b.camera = "CAMERA", "MOVE", other
    for what in ("anim_build", "anim_clear", "anim_build"):
        assert getattr(bpy.ops.fresing, what)() == {"FINISHED"}
        _compare(what)
        assert (web3d_film.camera(sc) is not None) == (what == "anim_build")
    was = panel_cache.film_camera(sc)
    new = was.copy()
    del was["fr_anim_camera"]
    _link(new)
    _compare("the tag on another camera")
    assert panel_cache.film_camera(sc) == new
    bpy.data.objects.remove(new)
    _compare("that camera gone")
    n = panel_cache._CHANGED[0]
    for f in range(1, 20):
        sc.frame_set(f)
    assert panel_cache._CHANGED[0] == n                          # playing makes nothing again
    bpy.ops.scene.new(type="FULL_COPY")
    _compare("a full copy")
    _compare("the first scene again", sc)


def test_a_file_opened_twice_gives_its_own_objects(tmp_path):
    sc = _fresh()
    _root, asms, parts = _model()
    joints.create(sc, "ROTATE", [asms[0]], (0, 0, 0), (0, 0, 1), name="A")
    weather_sky.add_work_light(sc, parts[0], "SPOT")
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    for _ in range(2):
        _compare("before")
        bpy.ops.wm.open_mainfile(filepath=path)
        _compare("opened")


def test_rows_held_across_changes_of_their_lists_get_blender_s_answer():
    """Rows added, moved, removed while Python still holds some: the same text or the same error as Blender's."""
    rnd = random.Random(3)
    s = _fresh().fresing
    held = []

    def answer(fn):
        try:
            return fn()
        except ValueError:
            return ValueError
    for _ in range(500):
        subs = [c for m in s.lead_motions for c in (m.rows, m.stops)] + [v.axles for v in s.vehicle_rigs] \
            + [t.sets for t in s.track_rides]
        rows = rnd.choice([rnd.choice([s.animations, s.lead_motions, s.vehicle_rigs, s.track_rides, s.lifting.loads]),
                           rnd.choice(subs or [s.animations])])
        what = rnd.random()
        if what < 0.5 or not len(rows):
            held.append(rows.add())
        elif what < 0.7:
            rows.remove(rnd.randrange(len(rows)))
        else:
            rows.move(rnd.randrange(len(rows)), rnd.randrange(len(rows)))
        held = held[-20:]
        for row in held:
            assert answer(lambda: item_path.path_of(row)) == answer(row.path_from_id)


def test_two_scenes_with_the_same_lists_and_a_scene_that_went():
    sc = _fresh()
    for _ in range(2):
        m = sc.fresing.lead_motions.add()
        m.rows.add(), m.rows.add()
    two = sc.copy()
    for x in (sc, two):
        for m in x.fresing.lead_motions:
            for r in m.rows:
                assert item_path.path_of(r) == r.path_from_id()
                assert lead_motions.owner_of(r) == m and lead_motions.owner_of(r).id_data == x
    row = two.fresing.lead_motions[1].rows[1]
    bpy.data.scenes.remove(two)
    with pytest.raises((ValueError, ReferenceError)):
        item_path.path_of(row)
    assert lead_motions.owner_of(sc.fresing.lead_motions[1].rows[1]) == sc.fresing.lead_motions[1]


def test_a_panel_that_fails_while_drawing_leaves_the_count_asked_again():
    def body(_self, _context):
        with panel_cache.drawing(REGION):
            raise RuntimeError("a fault in a panel")
    draw = panels._make_draw(type("FRESING_PT_none", (), {}), body)
    for _ in range(3):
        with pytest.raises(RuntimeError):
            draw(types.SimpleNamespace(is_popover=True), REGION)
    assert panel_cache._DRAWING[0] == 0
    n = panel_cache.STATS["counted"]
    panel_cache.model_roots(bpy.context.scene)
    panel_cache.model_roots(bpy.context.scene)
    assert panel_cache.STATS["counted"] == n + 2
