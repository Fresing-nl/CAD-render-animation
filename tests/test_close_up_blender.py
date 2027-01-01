"""Task 0918: Close-up forms in Blender – shown in renders only, at their places, taken out without a trace; by hand, in a
film shot by shot, after a save, an undo, a copy and a change; the load's gear; the page's levels."""

SECS = 138      # until a run has recorded it (task 1022)

import json
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402

KINDS = ("objects", "meshes", "materials", "node_groups", "collections", "images")


@pytest.fixture(scope="module", autouse=True)
def app():
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    yield


def counts():
    return {k: len(getattr(bpy.data, k)) for k in KINDS}


def camera(scene, at, to):
    cam = scene.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.location = at
    cam.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    return cam


def shackle_mesh(places):
    """One mesh with a shackle at each of ``places``, as the gear's drawers write it."""
    from fresing_render.blender import gear_looks, lifting_wrap
    from fresing_render.core import gear_hardware as HW
    from fresing_render.core import lifting_shapes as SH
    rows = []
    for p in places:
        M = np.eye(4)
        M[:3, 3] = p
        rows += [(1, k, q.moved(M)) for k, q in HW.by_look(SH.shackle(.022, .032, .1, .02))]
    me = lifting_wrap.mesh_of("shackles", rows)
    for k in (0, 1):
        m = gear_looks.mats("shackle")[k]
        me.materials.append(m() if callable(m) else m)
    return me


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    from fresing_render.blender import close_up, surroundings as sur
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1920, 1080, 100
    near, far = sur.add_prop(sc, "TOOL_TROLLEY"), sur.add_prop(sc, "TOOL_TROLLEY")
    near.name, far.name = "near", "far"
    near.location, far.location = (0, 0, 0), (3, 60, 0)
    sh = bpy.data.objects.new("shackles", shackle_mesh([(0, 0, 0), (0.2, 0, 0), (0, 40, 0)]))
    sc.collection.objects.link(sh)
    sh.location = (0.6, -0.6, 0.9)
    camera(sc, (0.5, -2.2, 1.2), (0.4, 0, 0.7))
    yield sc
    close_up.drop()


def shown(depsgraph=None):
    """{object name: how many forms it shows}."""
    from fresing_render.blender import close_up as CU
    out = {}
    for ob, m in CU._hosts_now(CU._groups()):
        out[ob.name] = sum(1 for n in m.node_group.nodes if n.bl_idname == "GeometryNodeObjectInfo")
    return out


def in_view(ob):
    """(faces of its own, the forms' instances) the 3D view draws of it."""
    dg = bpy.context.evaluated_depsgraph_get()
    n = sum(1 for i in dg.object_instances if i.is_instance and i.parent is not None and i.parent.original == ob)
    ev = ob.evaluated_get(dg)
    return (len(ev.data.polygons) if ev.data is not None else 0), n


def test_shown_in_renders_only_and_gone_without_a_trace(scene):
    from fresing_render.blender import close_up as CU
    before, obs = counts(), {o.name: in_view(o) for o in scene.objects if o.type == "MESH"}
    assert CU.still(scene) == 3
    assert shown() == {"near": 1, "shackles": 2}
    for name, was in obs.items():
        assert in_view(bpy.data.objects[name]) == was, "the 3D view shows Normal"
    assert all(not f.users_scene for f in CU.forms().values())
    assert len(CU.forms()) == 2, "the two shackles share one form"
    CU.drop()
    assert counts() == before
    assert not any(m.name.startswith(CU.MODIFIER) for o in scene.objects for m in o.modifiers)


def test_the_forms_stand_in_the_things_places(scene):
    from fresing_render.blender import close_up as CU
    sh = scene.objects["shackles"]
    normal = in_view(sh)[0]

    def points():
        ev = sh.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        co = np.empty(len(ev.vertices) * 3, np.float32)
        ev.vertices.foreach_get("co", co)
        return co.reshape(-1, 3)
    was = points()
    CU.still(scene, in_view=True)
    form = next(f for f in CU.forms().values() if "gear" in f.name).data
    faces, n = in_view(sh)
    assert n == 0 and faces == normal // 3 + 2 * len(form.polygons), "the far one stays as it is"
    now = points()
    for lo, hi in ((-0.1, 0.1), (0.1, 0.3)):                         # each of the two near ones in its own place
        a, b = (q[(q[:, 0] > lo) & (q[:, 0] < hi) & (q[:, 1] < 1)] for q in (was, now))
        assert np.allclose(a.min(0), b.min(0), atol=4e-3) and np.allclose(a.max(0), b.max(0), atol=4e-3)
    assert CU.in_view()
    CU.drop()
    assert not CU.in_view() and in_view(sh) == (normal, 0)


def _require_context(engine):
    # A display or an explicitly configured surfaceless EGL context can run the EEVEE comparisons.
    if engine == "BLENDER_EEVEE" and not os.environ.get("DISPLAY") and os.environ.get("EGL_PLATFORM") != "surfaceless":
        pytest.skip("EEVEE cannot start here (no GL context)")


@pytest.mark.parametrize("engine", ["CYCLES", "BLENDER_EEVEE"])
def test_both_engines_render_the_same_level(scene, engine, tmp_path):
    """A picture with the form differs from one without it; the 3D view's choice does not matter."""
    from fresing_render.blender import close_up as CU
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    scene.collection.objects.link(sun)
    r = scene.render
    r.engine, r.resolution_percentage = engine, 12
    scene.cycles.samples, scene.cycles.device, scene.eevee.taa_render_samples = 8, "CPU", 4

    def shot(name):
        r.filepath = str(tmp_path / f"{name}.png")
        try:
            bpy.ops.render.render(write_still=True)
        except RuntimeError as exc:
            pytest.skip(f"no {engine} on this machine: {exc}")
        im = bpy.data.images.load(r.filepath)
        a = np.array(im.pixels[:])
        bpy.data.images.remove(im)
        return a

    _require_context(engine)
    plain = shot("a")
    assert CU.still(scene, (1920, 1080)) == 3
    near = shot("b")
    CU.drop()
    again = shot("c")
    assert np.abs(plain - near).mean() > 2 * np.abs(plain - again).mean() + 0.002


def test_by_hand(scene):
    from fresing_render.blender import close_up as CU
    near, far = scene.objects["near"], scene.objects["far"]
    near.fresing_detail, far.fresing_detail = "NORMAL", "CLOSE"
    CU.still(scene)
    assert set(shown()) == {"far", "shackles"}
    near.fresing_detail = "LIGHT"
    light = in_view(near)[0]
    near.fresing_detail = "NORMAL"
    assert light < in_view(near)[0]
    scene.fresing.close_best = "NORMAL"
    assert CU.still(scene) == 0 and shown() == {}
    scene.fresing.close_best = "CLOSE"
    near.fresing_detail = "AUTO"
    scene.fresing.props_detail = "LIGHT"                    # everything light: a slow PC; the one by hand stays
    CU.still(scene)
    assert set(shown()) == {"far"}


def test_what_the_user_changed_on_a_thing_stays(scene):
    from fresing_render.blender import close_up as CU
    near = scene.objects["near"]
    near.modifiers.new("mine", "BEVEL")
    CU.still(scene)
    assert "near" not in shown()
    near.modifiers.remove(near.modifiers["mine"])
    near.hide_render = True
    CU.still(scene)
    assert "near" not in shown(), "a hidden thing is not made"


def film(scene, keys, last=80, **kw):
    """The film's levels with the camera at these places (frame -> (at, to))."""
    from fresing_render.blender import close_up as CU
    cam = scene.camera
    for f, (at, to) in keys.items():
        camera(scene, at, to)
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
    return CU.Film(scene, None, last, (1920, 1080), **kw)


def test_a_camera_that_flies_past_shows_one_level_for_the_whole_shot(scene):
    scene.frame_set(7)
    fl = film(scene, {1: ((0.5, -30, 1.2), (0.4, 0, 0.7)), 40: ((0.5, -2.2, 1.2), (0.4, 0, 0.7)), 80: ((30, -20, 1.2), (30, 0, 1))})
    assert scene.frame_current == 7
    assert len(fl.shots) == 1
    for f in (1, 40, 80):
        fl.at(f)
        assert set(shown()) == {"near", "shackles"}, f
    fl.end()
    assert shown() == {}


def test_two_cameras_two_levels(scene):
    a = scene.camera
    b = bpy.data.objects.new("b", bpy.data.cameras.new("b"))
    scene.collection.objects.link(b)
    b.location = (3, 57.5, 0.8)
    b.rotation_euler = (math.radians(90), 0, 0)
    for f, c in ((1, a), (31, b)):
        scene.timeline_markers.new(c.name, frame=f).camera = c
    from fresing_render.blender import close_up as CU
    fl = CU.Film(scene, None, 60, (1920, 1080))
    assert fl.shots == [(1, 30), (31, 60)]
    fl.at(30)
    assert set(shown()) == {"near", "shackles"}
    fl.at(31)
    assert set(shown()) == {"far"}
    fl.at(2)                                              # a piece rendered again, another order
    assert set(shown()) == {"near", "shackles"}
    CU.drop()                                             # a save, another picture between two frames
    fl.at(3)
    assert set(shown()) == {"near", "shackles"}
    fl.end()


def test_nothing_changes_from_normal_to_light_within_a_shot(scene):
    from fresing_render.blender import props_scale as PS
    far = scene.objects["far"]
    away = 60 - scene.fresing.props_far
    fl = film(scene, {1: ((3, away - 5, 1), (3, 60, 1)), 80: ((3, away + 5, 1), (3, 60, 1))})
    fl.at(1)
    m = far.modifiers[PS.MODIFIER]

    def mode():
        return getattr(m.properties.inputs, next(i.identifier for i in m.node_group.interface.items_tree if i.name == "Mode")).value
    assert mode() == PS.MODES["DETAILED"]
    fl.end()
    assert mode() == PS.MODES["AUTO"]


def test_copied_deleted_changed_while_the_forms_are_there(scene):
    from fresing_render.blender import close_up as CU
    before = counts()
    CU.still(scene, in_view=True)
    near = scene.objects["near"]
    twin = near.copy()
    scene.collection.objects.link(twin)
    bpy.data.objects.remove(scene.objects["shackles"])
    CU.drop()
    assert not any(m.name.startswith(CU.MODIFIER) for m in twin.modifiers)
    now = counts()
    assert now["node_groups"] == before["node_groups"] and now["materials"] == before["materials"]
    CU.still(scene)
    bpy.data.objects.remove(near)
    twin.data = bpy.data.meshes.new("other")
    CU.still(scene)
    CU.drop()
    assert counts()["node_groups"] == before["node_groups"]


def test_a_saved_file_holds_none_of_it(scene, tmp_path):
    from fresing_render.blender import close_up as CU
    CU.still(scene)
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert shown() == {}
    with bpy.data.libraries.load(path) as (src, _dst):
        assert not [n for n in src.node_groups + src.objects + src.meshes + src.materials if "close-up" in n.lower()]


def test_a_file_saved_while_a_picture_renders_is_swept(scene, tmp_path):
    from fresing_render.blender import close_up as CU
    before = counts()
    CU.still(scene)
    path = str(tmp_path / "p.blend")
    bpy.app.handlers.save_pre.remove(CU._before_save)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path)
    finally:
        bpy.app.handlers.save_pre.append(CU._before_save)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert shown() == {} and not CU.forms()
    now = counts()
    assert {k: now[k] for k in ("objects", "meshes", "collections")} == {
        k: before[k] for k in ("objects", "meshes", "collections")}
    assert not [m for m in bpy.data.materials if m.name.startswith("FR close-up")]


def test_a_form_that_cannot_be_made_leaves_the_thing_normal(scene, monkeypatch, capsys):
    from fresing_render.blender import close_up as CU
    from fresing_render.core import props_detail as P
    import dataclasses
    row = P.CLOSE["TOOL_TROLLEY"]

    def broken():
        raise ValueError("no")
    monkeypatch.setitem(P.CLOSE, "TOOL_TROLLEY", dataclasses.replace(row, shape=broken))
    before = counts()
    assert CU.still(scene) == 2
    assert set(shown()) == {"shackles"} and "no Close-up form" in capsys.readouterr().out
    CU.drop()
    assert counts() == before


def test_the_users_paint_stays_on_the_gear(scene):
    from fresing_render.blender import close_looks, close_up as CU
    m = bpy.data.materials.new("mine")
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.1, 0.5, 0.2, 1)
    assert np.allclose(close_looks.painted(m)[0], (0.1, 0.5, 0.2))
    sh = scene.objects["shackles"]
    sh.data.materials[0] = m
    CU.still(scene)
    form = next(f for f in CU.forms().values() if "gear" in f.name)
    assert form.data.materials[0].name.startswith(close_looks.MADE)
    CU.drop()
    b.inputs["Metallic"].default_value = 1.0                 # a look of his own: his material itself
    CU.still(scene)
    form = next(f for f in CU.forms().values() if "gear" in f.name)
    assert form.data.materials[0] == m
    CU.drop()
    assert m.name == "mine"


def test_marks_survive_and_bad_ones_do_no_harm(scene):
    from fresing_render.blender import close_up as CU
    sh = scene.objects["shackles"]
    assert len(CU.marks(sh.data)) == 3
    for text in ("", "nonsense", json.dumps([1, {"k": "gear"}]), json.dumps([{"k": "gone", "r": {}, "b": [0] * 6}]),
                 json.dumps([{"k": "gear", "r": {"f": "os.system", "a": []}, "b": [0, 0, 0, 1, 1, 1]}])):
        sh.data[CU.MARK] = text
        assert CU.still(scene) == 1, text
    CU.drop()


def test_the_pages_level_by_hand(scene):
    from fresing_render.blender import web3d_drawn as W
    near, far = scene.objects["near"], scene.objects["far"]
    assert W.by_hand(scene, near) is None
    near.fresing_detail, far.fresing_detail = "LIGHT", "CLOSE"
    assert (W.by_hand(scene, near), W.by_hand(scene, far)) == (2, 1)


def test_client_preview_keeps_the_lock(scene):
    from fresing_render.blender import lock, workspaces
    before = workspaces.name_of(scene)
    workspaces.switch(scene, "Client view")
    try:
        assert lock.ON[0] and lock.allowed("fresing.close_up_view")
        _check_button(scene)
        assert lock.ON[0]
    finally:
        workspaces.switch(scene, before)


def test_the_button(scene):
    _check_button(scene)


def _check_button(scene):
    from fresing_render.blender import close_up as CU
    assert bpy.ops.fresing.close_up_view() == {"FINISHED"} and CU.in_view()
    assert bpy.ops.fresing.close_up_view() == {"FINISHED"} and not CU.in_view()
    assert Matrix.Identity(4) == Matrix(scene.objects["near"].matrix_basis)


def wear(ob, k):
    from fresing_render.core import condition as CO
    for p, v in CO.vectors(dict.fromkeys(CO.KEYS, k)).items():
        ob[p] = v


@pytest.mark.parametrize("engine", ["CYCLES", "BLENDER_EEVEE"])
def test_a_things_own_wear_reaches_its_form(scene, engine, tmp_path):
    """Task 0921: two copies share one form, each as worn as its own numbers say; a copy just made has its form at once."""
    _require_context(engine)
    from fresing_render.blender import close_up as CU
    for o in ("far", "shackles"):
        bpy.data.objects.remove(scene.objects[o])
    a = scene.objects["near"]
    b = a.copy()
    scene.collection.objects.link(b)
    a.location, b.location = (-0.6, 0, 0), (0.6, 0, 0)
    a.fresing_detail = b.fresing_detail = "CLOSE"
    wear(a, 0.0)
    wear(b, 1.0)
    camera(scene, (0, -4, 0.8), (0, 0, 0.5))
    light = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    light.rotation_euler, light.data.energy = (0.8, 0, 0), 4.0
    scene.collection.objects.link(light)
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y = engine, 240, 120
    if engine == "CYCLES":
        scene.cycles.samples, scene.cycles.device = 8, "CPU"
    r.filepath = str(tmp_path / "p.png")
    assert CU.still(scene) == 2 and len(CU.forms()) == 1

    def look():
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r.filepath)
        px = np.array(im.pixels[:]).reshape(120, 240, 4)[:, :, :3]
        bpy.data.images.remove(im)
        return px
    one = look()
    wear(a, 1.0)
    a.update_tag(refresh={"OBJECT"})
    two = look()
    left, right = np.abs(one - two)[:, :120].mean(), np.abs(one - two)[:, 120:].mean()
    assert left > 0.004 and left > 4 * right, (left, right)
    CU.drop()


def test_brand_new_has_no_mark(scene):
    """Task 0921: no material of a form has wear of its own: each amount is one of the numbers."""
    from fresing_render.blender import close_looks as CL
    from fresing_render.core import condition as CO
    from fresing_render.blender import condition
    for m in (CL.paint("t", (0.5, 0.1, 0.1)), CL.zinc("t"), CL.steel("t"), CL.rubber("t"), CL.paper("t")):
        groups = [n for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree.name == condition.NUMBERS]
        assert len(groups) == 1
        assert set() < {k.name for k in groups[0].outputs if k.is_linked} <= set(CO.KEYS)
        names = {n.attribute_name for n in groups[0].node_tree.nodes if n.type == "ATTRIBUTE" and n.attribute_type == "INSTANCER"}
        assert {CO.EDGE, CO.RUST, CO.USED, CO.VARY} <= names
        bpy.data.materials.remove(m)


def test_a_worn_machines_shackle_keeps_its_paint(scene):
    """``condition`` puts a node into the material of a worn thing: its paint is still found under it."""
    from fresing_render.blender import close_looks as CL
    from fresing_render.blender import condition
    m = bpy.data.materials.new("orange")
    bsdf = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value, bsdf.inputs["Metallic"].default_value = (0.8, 0.2, 0.02, 1.0), 0.0
    was = CL.painted(m)
    assert condition.wire(m, {}, True) and CL.painted(m) == was


def test_a_thing_the_user_edited_stays_what_he_made_of_it(scene):
    """Task 0918, found by the tester: applied scale, a joined cube, a shape key came out as the app's own shape."""
    from fresing_render.blender import close_up as CU
    near, sh = scene.objects["near"], scene.objects["shackles"]
    assert CU.still(scene) == 3
    CU.drop()
    was = [v.co.copy() for v in near.data.vertices]
    near.data.transform(Matrix.Diagonal((1, 1, 0.5, 1)))
    sh.data.transform(Matrix.Translation((0, 0, 0.1)))
    assert CU.still(scene) == 0
    for v, co in zip(near.data.vertices, was):
        v.co = co
    assert CU.still(scene) == 1
    CU.drop()
    near.shape_key_add(name="Basis")
    assert CU.still(scene) == 0


def test_x_ray_and_his_own_colours_stay(scene):
    from fresing_render.blender import close_up as CU, fade
    near, sh = scene.objects["near"], scene.objects["shackles"]
    fade.apply_look(scene, [near, sh])
    assert CU.still(scene) == 0
    fade.remove_look(scene, [near, sh])
    assert CU.still(scene) == 3
    CU.drop()
    near.data.materials[0] = bpy.data.materials.new("mine")
    assert CU.still(scene) == 2
    CU.drop()
    mine = bpy.data.materials.new("my bolts")
    sh.data.materials[1] = mine
    CU.still(scene)
    assert mine in list(next(f for f in CU.forms().values() if "gear" in f.name).data.materials)


def test_a_new_colour_gives_a_new_form(scene):
    from fresing_render.blender import close_up as CU
    bpy.ops.fresing.close_up_view()
    m = scene.objects["shackles"].data.materials[0]
    b = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    keys = set(CU.forms())
    b.inputs["Base Color"].default_value = (0.02, 0.1, 0.6, 1.0)
    CU.still(scene)
    assert len(set(CU.forms()) - keys) == 1 and len(CU.forms()) == 2


def test_automatic_stays_automatic(scene):
    """A copy made while the forms are there, a file saved meanwhile: held on Normal by nobody afterwards."""
    from fresing_render.blender import close_up as CU, props_scale as PS

    def mode(ob):
        mod = ob.modifiers[PS.MODIFIER]
        ident = next(i.identifier for i in mod.node_group.interface.items_tree if i.name == "Mode")
        return getattr(mod.properties.inputs, ident).value
    near = scene.objects["near"]
    CU.still(scene)
    assert mode(near) == 1
    c = near.copy()
    scene.collection.objects.link(c)
    CU._STATE["held"] = []                      # (as after opening a file)
    CU.drop()
    assert (mode(near), mode(c)) == (0, 0)


def test_a_pasted_form_goes_again(scene, tmp_path):
    from fresing_render.blender import close_up as CU
    before = counts()
    CU.still(scene, in_view=True)
    path = str(tmp_path / "clip.blend")
    bpy.data.libraries.write(path, {scene.objects["near"]})
    CU.drop()
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = src.objects
    for o in dst.objects:
        scene.collection.objects.link(o)
    assert bpy.app.timers.is_registered(CU._clean_up_paste) or not hasattr(bpy.app.handlers, "blend_import_post")
    CU._clean_up_paste()
    assert not CU._strays() and not CU._groups()
    assert counts()["objects"] == before["objects"] + 1, "the pasted trolley, without a form"


def test_a_form_that_fails_leaves_nothing(scene, monkeypatch):
    from fresing_render.blender import close_looks, close_up as CU
    before = counts()

    def bad(*_a):
        raise RuntimeError("no")
    with monkeypatch.context() as mp:
        mp.setattr(close_looks, "wear", bad)
        assert CU.still(scene) == 0
        assert counts()["meshes"] == before["meshes"] and counts()["materials"] == before["materials"]
    CU.drop()
    assert not CU._STATE["bad"] and CU.still(scene) == 3


def test_convert_to_mesh_in_the_view_keeps_a_shape(scene):
    from fresing_render.blender import close_up as CU
    CU.still(scene, in_view=True)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(scene.objects["near"].evaluated_get(dg))
    assert len(me.polygons) > 50000


def test_a_short_visit_in_a_long_film():
    from fresing_render.core import close_up as C
    for f in C.moments([(1, 6000)]):
        assert max(b - a for a, b in zip(f, f[1:])) <= C.EVERY + 1


def test_the_camera_is_framed_for_a_square_film_and_back(scene):
    from fresing_render.blender import close_up as CU
    from fresing_render.core import brand
    d = scene.camera.data
    was = d.sensor_fit, d.sensor_height
    with CU._framed(scene, brand.FIT_CROP, "square"):
        assert d.sensor_fit == "VERTICAL"
    assert (d.sensor_fit, d.sensor_height) == was
