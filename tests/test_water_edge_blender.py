"""The water's edge in the app (task 0864a): on and off without a trace, what gets a band and what a lace, a crate that dips
in and out, a hull that heaves, a tilted pile, 300 parts, and the group rendered by Cycles against the formula."""

SECS = 221      # until a run has recorded it (task 1022)

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, float_example as X, props_scale, surroundings as SU,  # noqa: E402,F401
                                    water_edge as E, water_edge_example as EX, world)
from fresing_render.core import water_edge as W  # noqa: E402

STEP = os.path.join(os.path.dirname(__file__), "data", "test_float.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _new(step=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if step:
        assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def _sea(scene):
    return next(o for o in SU._objects(scene) if o.get(SU.TAG) == "sea")


def _links(mat):
    return sorted((lk.from_node.name, lk.from_socket.name, lk.to_node.name, lk.to_socket.name) for lk in mat.node_tree.links)


def _box(name, size, at, mat=None):
    x, y, z = (v / 2.0 for v in size)
    P = [(a * x, b * y, c * z) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(P, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    me.materials.append(mat or bpy.data.materials.get("box") or bpy.data.materials.new("box"))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = at
    ob["fr_weather_target"] = 1
    return ob


def _edge(scene):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = _sea(scene).evaluated_get(dg)
    me = ev.to_mesh()
    a = me.attributes.get(E.ATTR)
    if a is None:
        return None, None
    v, p = np.empty(len(me.vertices) * 4, np.float32), np.empty(len(me.vertices) * 3, np.float32)
    a.data.foreach_get("color", v)
    me.vertices.foreach_get("co", p)
    return v.reshape(-1, 4), p.reshape(-1, 3) + np.array(_sea(scene).matrix_world.translation)


def test_on_and_off_leaves_nothing():
    scene = _new()
    X.looks(scene)
    s = scene.fresing
    s.background = "SEA"
    assert s.water_edge                                       # a sea that is picked has wet edges
    s.water_edge = False
    X.sea(scene, 5.0, level=X.PILE)
    assert not s.water_edge                                   # … and one who does not want them is not asked again
    davit = X.named(scene, "DAVIT")
    _box("caisson", (8, 8, 20), (20, 0, _sea(scene).matrix_world.translation.z - 4))
    world.apply(scene, s)
    mats = {m.name: _links(m) for m in bpy.data.materials if m.node_tree}
    keys = {o.name: sorted(o.keys()) for o in scene.objects}
    foam = next(o for o in scene.objects if o.get(SU.TAG) == "sea")
    assert not foam.modifiers.get(E.MOD)
    s.water_edge = True
    assert davit.get(E.ON) is not None and any(E.is_wrapped(sl.material) for sl in davit.material_slots)
    assert _sea(scene).modifiers[-1].name == E.MOD
    s.water_edge = False
    assert {m.name: _links(m) for m in bpy.data.materials if m.node_tree and m.name in mats} == mats
    assert {o.name: sorted(o.keys()) for o in scene.objects} == keys
    assert E.GROUP not in bpy.data.node_groups and E.SEA_GROUP not in bpy.data.node_groups
    assert not [o for o in bpy.data.objects if o.get(E.SKIN) is not None]
    s.water_edge = True
    s.background = "SKY"
    assert davit.get(E.ON) is None and E.GROUP not in bpy.data.node_groups


def test_a_project_from_before_keeps_its_picture(tmp_path):
    scene = _new()
    from fresing_render.blender import props
    keep, props.KEEP_LOOK[0] = props.KEEP_LOOK[0], True        # as a project that is read
    try:
        scene.fresing.background = "SEA"
    finally:
        props.KEEP_LOOK[0] = keep
    assert not scene.fresing.water_edge and "edge" not in SU._settings_key(scene.fresing, "SEA")


def test_the_look_is_made_again_with_the_band_in():
    """Rain over it, a new colour: one group of each, the rain's inside."""
    from fresing_render.blender import logic, weather_look
    scene = _new()
    X.looks(scene)
    X.sea(scene, 5.0, level=X.PILE)
    scene.fresing.weather.enabled = True
    scene.fresing.weather.preset = "HEAVY_RAIN" if "HEAVY_RAIN" in scene.fresing.weather.bl_rna.properties[
        "preset"].enum_items.keys() else scene.fresing.weather.preset
    scene.fresing.weather.wet = 0.8
    scene.fresing.groups["Grey steel"].color = "RAL 3020"
    logic.refresh_group_materials(scene)
    world.apply(scene, scene.fresing)
    m = X.named(scene, "DAVIT").material_slots[0].material
    assert sum(E._is(n) for n in m.node_tree.nodes) == 1
    if weather_look.is_wrapped(m):
        node = next(n for n in m.node_tree.nodes if E._is(n))
        assert E._is(node.inputs["Shader"].links[0].from_node, weather_look.GROUP)


def test_what_gets_a_lace():
    """A caisson and a tilted pile get one, a slim pile, a machine on the water and one above it do not."""
    scene = _new()
    for n in EX.LEFT_OUT + ("CRATE.ASM", "DAVIT"):
        for o in (X.named(scene, n), *X.named(scene, n).children_recursive):
            o.hide_render = True
    X.sea(scene, 5.0, level=X.PILE)
    z = _sea(scene).matrix_world.translation.z
    big = _box("caisson", (8, 8, 20), (20, 0, z - 4))
    tilted = _box("tilted", (3, 3, 30), (-20, 0, z))
    tilted.rotation_euler = (0.0, math.radians(25), 0.0)
    slim = _box("slim", (0.6, 0.6, 30), (0, 20, z))
    stands = _box("stands", (6, 6, 4), (0, -20, z + 2.0))
    over = _box("over", (6, 6, 2), (0, -40, z + 9.0))
    bpy.context.view_layer.update()
    world.apply(scene, scene.fresing)
    bpy.context.view_layer.update()
    v, p = _edge(scene)
    near = v[:, 2] > 0.5

    def at(ob):
        return near & (np.hypot(p[:, 0] - ob.location.x, p[:, 1] - ob.location.y) < 9.0)
    assert at(big).any() and at(tilted).any()
    assert not at(slim).any() and not at(stands).any() and not at(over).any()
    # the way from its skin is right: the caisson's faces stand at 4 m
    q = p[at(big)][:, :2] - np.array((20.0, 0.0))
    out = np.abs(q).max(1) > 4.0
    d = np.linalg.norm(np.maximum(np.abs(q) - 4.0, 0.0), axis=1)
    assert np.abs(np.linalg.norm(v[at(big)][:, :2], axis=1) - d)[out].max() < 0.02
    for ob, on in ((big, True), (tilted, True), (slim, True), (stands, True), (over, False)):
        assert (ob.get(E.ON) is not None) == on, ob.name


def test_a_crate_dips_in_and_out():
    scene = _new()
    out = EX.set_up(scene)
    assert EX.test_errors(scene, built=False) == []
    animation.bake(scene, out["animation"])
    assert EX.test_errors(scene) == []
    box = out["box"]
    rate = scene.render.fps
    scene.frame_set(1 + int(3.0 * rate))
    bpy.context.view_layer.update()
    v, p = _edge(scene)
    c = box.matrix_world.translation
    there = np.hypot(p[:, 0] - c.x, p[:, 1] - c.y) < 4.0
    low = min((box.matrix_world @ __import__("mathutils").Vector(q)).z for q in box.bound_box)
    assert low < _sea(scene).matrix_world.translation.z - W.THROUGH[0]
    assert (v[there][:, 2] > 0.5).any()                      # and it has its lace while it is in
    scene.fresing.water_edge = False                         # off and on while the film is built: it still comes out wet
    assert box.get(E.ON) is None
    scene.fresing.water_edge = True
    assert EX.test_errors(scene) == []
    animation.clear_keys(scene)
    assert box.get(E.LIFT) is None and box.get(E.HIGH) is None


def _lace(v):
    """How near the shader takes a point to be to a skin (``water_edge.foam``)."""
    return np.maximum(np.hypot(v[:, 0], v[:, 1]), v[:, 3] - E.CELL)


def test_nothing_halfway_and_nothing_over_what_lies_deep():
    """Between two legs no line, over a plate 1.5 m down no outline; a leg hidden and shown again has its lace again."""
    scene = _new()
    for n in EX.LEFT_OUT + ("CRATE.ASM", "DAVIT"):
        for o in (X.named(scene, n), *X.named(scene, n).children_recursive):
            o.hide_render = True
    X.sea(scene, 2.0, level=X.PILE)
    z = _sea(scene).matrix_world.translation.z
    legs = [_box(f"leg{i}", (3, 3, 12), (20 + 11 * i, 0, z + 1)) for i in range(2)]
    col = _box("column", (3, 3, 12), (-20, 0, z + 1))
    me = col.data                                              # a foot of 12 x 12 m, its top 1.5 m under the water
    foot = _box("foot", (12, 12, 1), (-20, 0, z - 2.0))
    bpy.context.view_layer.update()
    n0, n1 = len(me.vertices), len(foot.data.vertices)
    P = [tuple(v.co) for v in me.vertices] + [tuple(foot.matrix_world.translation - col.matrix_world.translation + v.co)
                                              for v in foot.data.vertices]
    F = [tuple(p.vertices) for p in me.polygons] + [tuple(n0 + i for i in p.vertices) for p in foot.data.polygons]
    bpy.data.objects.remove(foot)
    me.clear_geometry()
    me.from_pydata(P, [], F)
    assert len(me.vertices) == n0 + n1
    bpy.context.view_layer.update()
    world.apply(scene, scene.fresing)
    bpy.context.view_layer.update()
    v, p = _edge(scene)
    d = _lace(v)
    mid = (np.abs(p[:, 0] - 25.5) < 1.0) & (np.abs(p[:, 1]) < 1.0) & (v[:, 2] > 0.5)
    assert mid.sum() > 4 and d[mid].min() > 2.0
    rim = (np.abs(np.abs(p[:, 0] + 20) - 6.0) < 0.5) & (np.abs(p[:, 1]) < 5.0) & (v[:, 2] > 0.5)
    assert rim.sum() > 4 and d[rim].min() > 1.2                # (the lace of a wall there: 0)
    at = (np.abs(p[:, 0] + 20) < 1.9) & (np.abs(p[:, 0] + 20) > 1.5) & (np.abs(p[:, 1]) < 1.0) & (v[:, 2] > 0.5)
    assert at.any() and d[at].max() < 0.5
    near = (v[:, 2] > 0.5).sum()
    for o in (*legs, col):
        o.hide_render = True
    world.apply(scene, scene.fresing)
    assert _sea(scene).modifiers.get(E.MOD) is None
    for o in (*legs, col):
        o.hide_render = False
    world.apply(scene, scene.fresing)
    bpy.context.view_layer.update()
    assert (_edge(scene)[0][:, 2] > 0.5).sum() == near


def test_a_part_that_a_step_shows():
    """Hidden, then shown by a step: wet with its lace while it is there, no foam on the empty water before."""
    scene = _new()
    out = EX.set_up(scene, film=False)
    z = _sea(scene).matrix_world.translation.z
    big = _box("caisson", (8, 8, 20), (20, 0, z - 4))
    s = scene.fresing
    s.anim_baked = "a film"
    for f, h in ((1, True), (50, False)):
        big.hide_render = h
        big.keyframe_insert("hide_render", frame=f)
    assert E._shows(big) and not E._moves(big)
    n = {}
    for f in (10, 60):
        scene.frame_set(f)
        if f == 10:
            E.sync(scene)
        bpy.context.view_layer.update()
        v, p = _edge(scene)
        n[f] = ((v[:, 2] > 0.5) & (np.hypot(p[:, 0] - 20, p[:, 1]) < 9)).sum()
    assert big.get(E.ON) is not None and n[10] == 0 < n[60]
    assert out["davit"].get(E.ON) is not None


def test_a_saved_scene_of_the_studio_leaves_the_tick_open():
    from fresing_render.blender import states
    scene = _new()
    s = scene.fresing
    s.background = "STUDIO" if "STUDIO" in s.bl_rna.properties["background"].enum_items else s.background
    assert "water_edge" not in states.settings_json(s, states.WORLD_KEYS)
    s.background = "SEA"
    assert "water_edge" in states.settings_json(s, states.WORLD_KEYS)


def test_a_hull_that_heaves():
    """The band's height on the hull is the one in still water, whatever the ship does; the foam goes along."""
    scene = _new(step=False)
    s = scene.fresing
    step = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=step, quality="draft") == {"FINISHED"}
    s.env_detail = "DETAILED"
    s.background = "DECK"
    s.vessel.enabled = True
    world.apply(scene, s)
    hull = next(o for o in SU._objects(scene) if o.get(SU.TAG) == "structure" and o.get(E.ON) is not None)
    assert hull[E.ON][0] == 2.0
    row, at = np.array(hull[E.ROW]), []
    level = _sea(scene).matrix_world.translation.z
    for f in (1, 40, 90):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        M = np.array(hull.evaluated_get(dg).matrix_world)
        at.append(M[2, 3])
        c = np.array(hull.bound_box[0])
        assert row[:3] @ c + row[3] == pytest.approx(min(row[:3] @ np.array(q) for q in hull.bound_box) + row[3])
    assert np.ptp(at) > 0.01                                  # she does move
    assert row[3] == pytest.approx(np.array(hull[E.ROW])[3]) and abs(row[3] + level - at[0]) < 3.0
    v, p = _edge(scene)
    assert (v[:, 2] > 0.5).sum() > 100


def test_300_parts_at_the_water_line():
    import time
    scene = _new()
    X.sea(scene, 5.0, level=X.PILE)
    z = _sea(scene).matrix_world.translation.z
    for i in range(300):
        _box(f"leg {i}", (2.5, 2.5, 8), (15 + 5 * (i % 20), 5 * (i // 20), z))
    bpy.context.view_layer.update()
    t = time.process_time()
    world.apply(scene, scene.fresing)
    assert time.process_time() - t < 20.0
    assert sum(1 for o in scene.objects if o.get(E.ON) is not None) >= 300
    skin = next(o for o in bpy.data.objects if o.get(E.SKIN) is not None)
    assert len(skin.data.polygons) >= 300 * 8
    t = time.process_time()
    world.apply(scene, scene.fresing)                          # nothing changed: nothing is made again
    assert time.process_time() - t < 3.0


def test_cycles_draws_the_formula(tmp_path):
    """The group's own numbers rendered on an upright plane in the sea, against ``core.water_edge``."""
    scene = _new()
    X.sea(scene, 5.0, level=X.PILE)
    sea = _sea(scene)
    z = sea.matrix_world.translation.z
    wall = _box("wall", (12, 0.2, 12), (12.0, -6.0, z))
    bpy.context.view_layer.update()
    world.apply(scene, scene.fresing)
    m = wall.data.materials[0]
    node = next(n for n in m.node_tree.nodes if E._is(n))
    em = m.node_tree.nodes.new("ShaderNodeEmission")
    comb = m.node_tree.nodes.new("ShaderNodeCombineXYZ")
    m.node_tree.links.new(node.outputs["Film"], comb.inputs[0])
    m.node_tree.links.new(node.outputs["Wet"], comb.inputs[1])
    m.node_tree.links.new(comb.outputs[0], em.inputs["Color"])
    out = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    m.node_tree.links.new(em.outputs[0], out.inputs["Surface"])
    for o in scene.objects:
        if o is not wall and o.type != "CAMERA":
            o.hide_render = True
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", 8.0
    cam.matrix_world = Matrix.Translation((12.0, -12.0, z + 1.0)) @ Matrix.Rotation(math.pi / 2, 4, "X")
    scene.camera = cam
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 80, 80, 100
    scene.cycles.samples, scene.cycles.use_denoising = 1, False
    r.filter_size = 0.01
    r.image_settings.file_format = "OPEN_EXR"
    r.image_settings.color_depth = "32"
    r.filepath = str(tmp_path / "w.exr")
    q = (np.arange(80) + 0.5) / 80 * 8.0 - 4.0
    # The film writer keeps Cycles alive between pictures. The contact image
    # must change under that cache too, even if the wall itself never moves.
    r.use_persistent_data = True
    hits = []
    for frame in (1, 10, 25, 40, 60):
        if frame == 10:
            bpy.ops.render.render(write_still=True)
        scene.frame_set(frame)
        ob = sea.evaluated_get(bpy.context.evaluated_depsgraph_get())
        x0, y0, _ = ob.matrix_world.translation
        hits.append([ob.ray_cast((12.0 + u - x0, -6.1 - y0, 40), (0, 0, -1))[1].z for u in q])
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    px = np.array(img.pixels[:]).reshape(80, 80, img.channels)
    hits = np.asarray(hits)
    height = 1.0 + q[:, None]
    top = np.max(hits, axis=0) + W.RUN_UP * np.ptp(hits, axis=0)
    # The rays hit the actual rendered sea. Allow half a pixel for the
    # bilinear interpolation along the wall and Cycles' camera samples.
    wet, dry = height < hits[-1] - 0.05, height > top + 0.05
    assert wet.sum() > 100 and dry.sum() > 100
    assert px[..., :2][wet].min() > 0.9 and px[..., :2][dry].max() < 0.05
    exposed = (height > hits[-1] + 0.05) & (height < top - 0.10)
    assert exposed.sum() > 10
    assert (px[..., 1][exposed] > 0.1).mean() > 0.8
    assert np.any((px[..., 0] > 0.1) & (px[..., 0] < 0.9) & exposed)

    # 1041a: the same material can also be on a machine coming out of the water.
    # While the part carries its own local film, the sea must not paint it again.
    from fresing_render.blender import wading_look, wading_machine
    assert wading_look.wet_wire(m)
    wall[wading_machine.HIGH] = 1.0
    wall[wading_machine.WAY] = [0., 0., 1.]
    for film, active in ((1.0, False), (0.0, True)):
        wall[wading_machine.FILM] = film
        wall.update_tag()
        r.filepath = str(tmp_path / f"one-band-{film}.exr")
        bpy.ops.render.render(write_still=True)
        other = bpy.data.images.load(r.filepath)
        bands = np.array(other.pixels[:]).reshape(80, 80, other.channels)[..., :2]
        if active:
            assert bands[wet].min() > .9
        else:
            assert bands.max() < .01


def _pattern(tmp_path, draw, dist=0.0):
    """A plane 24 x 24 m seen from above, ``draw(b, x, y)`` its brightness: (240, 240), x to the right."""
    scene = _new(step=False)
    me = bpy.data.meshes.new("p")
    n = 97
    q = np.linspace(-12.0, 12.0, n)
    P = [(x, y, 0.0) for y in q for x in q]
    me.from_pydata(P, [], [(i, i + 1, i + n + 1, i + n) for j in range(n - 1) for i in range(j * n, j * n + n - 1)])
    at = me.attributes.new(E.ATTR, "FLOAT_COLOR", "POINT")          # a long skin at x = -12: the way from it, near, its distance
    at.data.foreach_set("color", np.array([(p[0] + 12.0, 0.0, 1.0, p[0] + 12.0) for p in P], np.float32).ravel())
    ob = bpy.data.objects.new("p", me)
    scene.collection.objects.link(ob)
    mat = bpy.data.materials.new("p")
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    me.materials.append(mat)
    b = SU._NB(mat.node_tree)
    xyz = b.sep(b.new("ShaderNodeNewGeometry").outputs["Position"])
    em = b.new("ShaderNodeEmission")
    b.put(em.inputs["Color"], b.comb(*[draw(b, xyz["X"], xyz["Y"])] * 3))
    b.put(b.new("ShaderNodeOutputMaterial").inputs["Surface"], em.outputs[0])
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    scene.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", 24.0, (0.0, 0.0, 10.0)
    scene.camera = cam
    r = scene.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filter_size = "CYCLES", 240, 240, 100, 0.01
    scene.cycles.samples, scene.cycles.use_denoising = 1, False
    r.image_settings.file_format, r.image_settings.color_depth, r.filepath = "OPEN_EXR", "32", str(tmp_path / "p.exr")
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(r.filepath)
    out = np.array(img.pixels[:]).reshape(240, 240, img.channels)[..., 0]
    bpy.data.images.remove(img)
    return out


def test_a_white_cap_is_torn_foam(tmp_path):
    """Its soft share goes 0 … 1 over the plane: nothing outside, mostly white with holes inside, crisp edges between; far
    away it is drawn as before."""
    share = lambda b, x: b.ramp(x, -10.0, 10.0, 0.0, 1.0)  # noqa: E731
    near = _pattern(tmp_path, lambda b, x, y: E.caps(b, share(b, x), 0.5, b.comb(x, y, 0.0), 3.0, 10.0))
    assert near[:, :20].max() < 0.02
    inside = near[:, 215:]
    assert 0.6 < (inside > 0.5).mean() < 0.98 and near[:, 130:170].std() > 0.15
    assert ((near > 0.1) & (near < 0.6)).mean() < 0.15         # (the soft ramp of before: half of it)
    far = _pattern(tmp_path, lambda b, x, y: E.caps(b, share(b, x), 0.5, b.comb(x, y, 0.0), 3.0, 900.0))
    assert np.abs(far - 0.5).max() < 1e-3


def test_foam_lets_go_and_drifts_off(tmp_path):
    """From a long wall: the lace stays at it, patches go out from it and are gone after a few metres."""
    import json
    text = json.dumps([W.strength(5.0), 0.0, 0.0, 0.0])
    P = [_pattern(tmp_path, lambda b, x, y, t=t: E.foam(b, text, x, y, t, None, 1.0)) for t in (10.0, 11.5, 13.0, 14.5)]
    m = (np.arange(240) + 0.5) / 10.0                          # m from the wall
    white = np.array([(p > 0.4).mean(0) for p in P])
    assert white[:, m < 0.5].mean() > 0.2                      # at the wall
    assert white[:, (m > 2.0) & (m < 4.0)].mean() > 0.02       # off it
    assert white[:, m > 7.0].max() == 0.0                      # not out at sea


def test_only_the_water_round_the_skins_is_worked_out():
    """At every frame of a film: the sea has 70,000 points, a hull is near a few (it took 107 ms a frame for all of them)."""
    scene = _new()
    X.sea(scene, 5.0, level=X.PILE)
    for ob in [o for o in scene.objects if o.type == "MESH" and o.get(SU.TAG) is None]:
        ob.hide_render = True
    _box("caisson", (8, 8, 20), (20, 0, _sea(scene).matrix_world.translation.z - 4))
    world.apply(scene, scene.fresing)
    v, p = _edge(scene)
    filled = np.abs(v).sum(1) > 0
    off = np.maximum(np.abs(p[:, 0] - 20.0), np.abs(p[:, 1])) - 4.0
    assert filled[off < E.NEAR].all() and not filled[off > 1.5 * E.NEAR + 1.0].any()
    assert (v[off < E.NEAR * 0.7, 2] > 0.5).all() and not filled.all()


def test_prop_follows_hand_and_parent_keys_without_build_or_refit(tmp_path, monkeypatch):
    """1026d: keys can be added after Fit. Read the contact itself, in both directions and after opening."""
    scene = _new(step=False)
    parent = bpy.data.objects.new("Tow", None)
    scene.collection.objects.link(parent)
    hull = _box("Barge", (24, 6, 2), (0, 0, 0))
    hull[SU.PROP_TAG] = "Barge"
    hull.parent = parent
    X.sea(scene, 2.0)
    scene.fresing.water_edge = True
    SU.ensure(scene, scene.fresing, replace=True)
    assert not scene.fresing.anim_baked

    def check(frame):
        scene.frame_set(frame)
        ob = scene.objects["Barge"]
        edge, p = _edge(scene)
        x = p[(np.linalg.norm(edge[:, :2], axis=1) < 0.45) & (edge[:, 2] > 0.9), 0]
        assert len(x) > 20
        assert (x.min() + x.max()) / 2 == pytest.approx(ob.matrix_world.translation.x, abs=0.16)
        assert ob[E.ON][0] == 1 and E.is_wrapped(ob.data.materials[0])

    check(1)
    hull.location.x = -3.0
    check(1)
    for f, x in ((1, 0), (13, 0), (25, 4), (37, 4)):
        parent.location.x = x
        parent.keyframe_insert("location", frame=f)
    for f in (37, 1, 19, 37, 19):
        check(f)
    path = str(tmp_path / "barge.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    check(37)
    check(1)

    # A bigger stationary prop must not displace a keyed one from the last live slot.
    monkeypatch.setattr(E, "MOVING_MOST", 1)
    pier = _box("Pier", (30, 6, 8), (0, 15, 0))
    pier[SU.PROP_TAG] = "Pier"
    bpy.context.view_layer.update()
    got = E.look(scene, _sea(scene))
    assert got["moving"] == ["Barge"]
    assert len(got["skins"]["", ""]) > 0


def test_cached_edge_restores_order_and_keeps_modifier_inputs():
    """1026d: a hit on the edge cache used to leave a newly added effect behind the contact."""
    scene = _new(step=False)
    _box("Pier", (6, 6, 8), (0, 0, 0))
    X.sea(scene, 2.0)
    scene.fresing.water_edge = True
    E.sync(scene)
    sea = _sea(scene)
    mods = sea.modifiers
    for name in (SU.VIEW_CUT, "Flood 10", "Moves", "Fast boat", "Shore", "Flood 2", "Wake waves"):
        mods.new(name, "NODES").show_viewport = False
    E.sync(scene)
    key = sea[E.KEY]
    mods.move(mods.find("Fast boat"), len(mods) - 1)
    E.sync(scene)
    assert sea[E.KEY] == key
    assert list(mods.keys()) == ["Horizon", "Waves", "Shore", "Wake waves", "Fast boat", "Moves",
                                 "Flood 2", "Flood 10", E.MOD, SU.VIEW_CUT]
    assert all(not mods[name].show_viewport for name in ("Fast boat", "Flood 2", "Moves"))


def test_harbour_foam_reads_the_edge_once():
    from fresing_render.blender import wading_look as look
    scene = _new(step=False)
    X.sea(scene, 2.0)
    scene.fresing.water_edge = True
    mat = _sea(scene).data.materials[0]
    links = _links(mat)
    look.attach(mat)
    look.attach(mat)
    node = mat.node_tree.nodes[look.NODE]
    assert node.inputs["Edge"].links[0].from_node.label == look.CONTACT
    look.detach(mat)
    assert _links(mat) == links


def test_bow_spray_touches_paint_only_where_a_live_drop_hits():
    from fresing_render.blender import water_contact as WC
    scene = _new(step=False)
    spray = SU._new_object("spray", bpy.data.meshes.new("drops"), "spray", SU._collection(scene), None)
    shape = np.array([[-12, -3], [-12, 3], [8, -3], [8, 3]])
    spray.modifiers.new("spray", "NODES").node_group = SU._spray_group(
        "drops", [(0.5, 1, 0, 0.3, 0.0)], 7, 45, (7, (1, 0)), shape, 60, True, True, bpy.data.materials.new("drop"))
    scene.frame_set(33)
    dg = bpy.context.evaluated_depsgraph_get()
    centres, radii = WC._spray(scene, dg)
    assert len(centres) and np.all((radii > 0) & (radii <= 0.101))
    assert np.abs(centres[:, :2]).max() < 30              # no whitecap spray in the far field
    spray.hide_render = True
    assert WC._spray(scene, dg) is None
    side = _box("bow", (8, 2, 8), (0, 0, 0))
    bpy.context.view_layer.update()
    drops = (np.array([[0, 1.02, 1.8], [1, 1.1, 2.4]]), np.array([0.05, 0.05]))
    at = np.array([[0, 1], [1, 1], [0, -1]])
    mark = WC._drops(side.evaluated_get(dg), at, np.eye(4), drops, np.zeros(3))
    assert mark == pytest.approx([1.8, 0, 0])


def test_measured_contacts_on_moving_and_fixed_surfaces():
    """Independent casts in Blender against the displaced triangles, with actual part transforms."""
    from mathutils import Vector

    from fresing_render.blender import water_contact as WC
    scene = _new()
    parts = {kind: _box(kind, (length, width, 16), (12, y, X.PILE)) for kind, length, width, y in (
        ("lying", 10, 4, 0), ("under way", 10, 4, 8), ("rolling", 10, 4, -8),
        ("quay", 44, 1, -14), ("pile", 1, 1, 14))}
    for wind in (0, 3, 6):
        for ob in parts.values():
            ob.location.x, ob.location.z, ob.rotation_euler.x = 12, X.PILE, 0
        scene.frame_set(1)
        X.sea(scene, wind, level=X.PILE, still=True)
        sea = _sea(scene)
        surface = WC.surface_for(scene)
        seen = {kind: [] for kind in parts}
        for frame in range(1, 15):
            parts["under way"].location.x += 0.21
            parts["rolling"].rotation_euler.x = 0.18 * math.sin(frame * 0.3)
            parts["rolling"].location.z = X.PILE + 0.6 * math.cos(frame * 0.3)
            scene.frame_set(frame)
            dg = bpy.context.evaluated_depsgraph_get()
            mesh = sea.evaluated_get(dg)
            for name, ob in parts.items():
                _, rest, xy, pixels, _ = next(t for t in surface.tiles if t[0] == ob.name)
                # Outboard face at its actual grid columns. Independently transform
                # each hit back into the hull to check the stored height and sign.
                pick = np.flatnonzero(xy[:, 1] == xy[:, 1].max())
                pick = pick[np.linspace(0, len(pick)-1, min(40, len(pick)), dtype=int)]
                assert len(pick) >= 5
                to_sea = mesh.matrix_world.inverted() @ ob.matrix_world @ Matrix(rest)
                hits = []
                for x, y in xy[pick]:
                    hit, p, _, _ = mesh.ray_cast(to_sea @ Vector((x, y, 15)), to_sea.to_3x3() @ Vector((0, 0, -1)))
                    assert hit
                    hits.append(((to_sea.inverted() @ p).z, p.z))
                seen[name].append(hits)
                body, wave = np.array(seen[name]).transpose(2, 0, 1)
                now, high, film, _ = surface.rgba[pixels][pick].T
                assert np.max(np.abs(now - body[-1])) < 2e-5
                assert np.all(film >= body[-1] - 2e-5)
                assert np.all(high >= film)
                assert np.all(high <= body.max(0) + W.RUN_UP * np.ptp(wave, axis=0) + 2e-5)


def test_stress_sea_counts_wet_shading_separately_and_still_catches_motion():
    from fresing_render.pccheck import stress
    scene = _new()
    X.looks(scene)
    scene.fresing.background = "SEA"
    X.sea(scene, 5., level=X.PILE)
    scene.fresing.sea_moving = True
    scene.fresing.water_edge = True
    world.apply(scene, scene.fresing)
    davit = X.named(scene, "DAVIT")
    mat = next(sl.material for sl in davit.material_slots if E.is_wrapped(sl.material))
    dry = _box("Above the water", (1, 1, 1), (10, 0, 100), mat)
    bpy.context.view_layer.update()
    wet = set()
    assert not any(name == dry.name for name, _ in stress._objects_updated(scene, wet))
    assert dry.name in wet
    dry.keyframe_insert("location", frame=1)
    dry.location.x += 1
    dry.keyframe_insert("location", frame=5)
    assert (dry.name, "move") in stress._objects_updated(scene)
