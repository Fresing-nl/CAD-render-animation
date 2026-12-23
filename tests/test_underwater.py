"""Task 0841: the camera under water – the sea as a camera in it sees it, by itself; nothing changes for one above it."""

import json
import math

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

from test_sea_cutaway import addon, scene  # noqa: E402,F401
from fresing_render.blender import surroundings, underwater, world  # noqa: E402
from fresing_render.core import sea as sea_core  # noqa: E402
from fresing_render.core import underwater as U  # noqa: E402


# ---- the numbers ---------------------------------------------------------------------------------------------------

def test_numbers():
    assert U.colour(None) == pytest.approx(sea_core.UNDERWATER)
    assert U.seen_to(12.0) == pytest.approx(7.6, abs=0.6) and U.seen_to(30.0) > 2.4 * U.seen_to(12.0)
    assert U.daylight(0.0, 12.0) == 1.0
    assert 0.5 < U.daylight(10.0, 12.0) < 0.65 and 0.1 < U.daylight(30.0, 12.0) < 0.25
    # a sun on the horizon still comes down steeply: never flatter than 41 degrees under water
    assert math.degrees(U.sun_height(0.0)) == pytest.approx(41.4, abs=0.2)
    assert math.degrees(U.sun_height(math.pi / 2)) == pytest.approx(90.0)


def test_is_under():
    assert U.is_under(0, 0, -1.0, 0.0, []) and not U.is_under(0, 0, 1.0, 0.0, [])
    assert U.is_under(0, 0, 0.5, 0.0, [])                                     # the ball of air touches the water
    rows = sea_core.geometry_rows(sea_core.drawn(sea_core.study_sea("NORTH_SEA")).rows)
    h = [U.water_height(3.0, 4.0, t, rows, 0.4) for t in range(12)]
    assert max(h) - min(h) > 0.4
    for t, z in enumerate(h):
        assert U.is_under(3.0, 4.0, z + 0.3, t, rows, 0.4) and not U.is_under(3.0, 4.0, z + 0.9, t, rows, 0.4)
    assert U.trough(rows) > -min(h) + 0.5


# ---- in the scene --------------------------------------------------------------------------------------------------

def _sea(scene, kind="NORTH_SEA"):
    s = scene.fresing
    s.background, s.env_detail, s.sea_moving, s.sea_foam = "SEA", "DETAILED", True, True
    s.sea_cutaway = False
    s.sea.type = kind
    world.apply(scene, s)
    scene.render.engine = "CYCLES"
    if scene.camera is None:
        cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
        scene.collection.objects.link(cam)
        scene.camera = cam
    return underwater.sea_object()


def _look(scene, dz, x=-30.0, y=-20.0):
    """The camera ``dz`` m from the still water, looking level."""
    level = underwater.sea_object().matrix_world.translation.z
    scene.camera.matrix_world = Matrix.LocRotScale(Vector((x, y, level + dz)),
                                                   Vector((1.0, 0.4, 0.0)).to_track_quat("-Z", "Y"), None)
    bpy.context.view_layer.update()


def _outputs(ob):
    nt = ob.data.materials[0].node_tree
    return {n.name: (n.target, n.is_active_output) for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial"}


def _drawn(ob, engine):
    return ob.data.materials[0].node_tree.get_output_node(engine)


def test_on_and_off_by_itself(scene):
    ob = _sea(scene)
    _look(scene, 20.0)
    before = len(ob.data.materials[0].node_tree.nodes)
    assert not underwater.under(scene) and not underwater.helpers()           # above: nothing of it exists
    assert not ob.visible_shadow
    _look(scene, -6.0)
    assert underwater.under(scene) and ob.get(underwater.KEY)
    assert _drawn(ob, "CYCLES").name == underwater.OUT and _drawn(ob, "EEVEE").name == underwater.OUT_E
    assert {o[underwater.ROLE]: o.hide_render for o in underwater.helpers()} == {"wall": False, "fog": True,
                                                                                  "specks": False}
    assert ob.visible_shadow
    scene.render.engine = "BLENDER_EEVEE"
    bpy.context.view_layer.update()
    assert not underwater._helper("fog").hide_render                          # EEVEE's own water
    scene.render.engine = "CYCLES"
    bpy.context.view_layer.update()
    assert underwater._helper("fog").hide_render
    _look(scene, 20.0)
    assert _drawn(ob, "CYCLES").name not in (underwater.OUT, underwater.OUT_E)
    assert _drawn(ob, "EEVEE") == _drawn(ob, "CYCLES")
    assert all(o.hide_render for o in underwater.helpers()) and not ob.visible_shadow
    assert len(ob.data.materials[0].node_tree.nodes) == before + 3
    _look(scene, -6.0)
    assert len(underwater.helpers()) == 3 and len(ob.data.materials[0].node_tree.nodes) == before + 3


def test_every_look_ends_in_water(scene):
    """The wall goes with the camera and its rim lies under the troughs (a gap was a white line at the horizon)."""
    ob = _sea(scene)
    _look(scene, -1.2, x=300.0, y=40.0)
    wall = underwater._helper("wall")
    ev = wall.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts = [ev.matrix_world @ v.co for v in ev.data.vertices]
    top = max(p.z for p in pts) - ob.matrix_world.translation.z
    assert top == pytest.approx(-U.trough(json.loads(ob.data.materials[0]["fr_waves"])), abs=1e-3)
    near = min(math.hypot(p.x - 300.0, p.y - 40.0) for p in pts)
    far = max(math.hypot(p.x - 300.0, p.y - 40.0) for p in pts)
    assert near == pytest.approx(U.WALL, rel=0.01) and far == pytest.approx(U.LID, rel=0.01)


def test_settings_reach_the_water(scene):
    ob = _sea(scene)
    _look(scene, -6.0)
    node = ob.data.materials[0].node_tree.nodes[underwater.NODE]
    s = scene.fresing
    deep = node.inputs["Light"].default_value
    s.sea_clarity = 30.0
    node = underwater.sea_object().data.materials[0].node_tree.nodes[underwater.NODE]
    assert node.inputs["Absorb"].default_value == pytest.approx(sea_core.absorption(30.0))
    bpy.context.view_layer.update()
    assert node.inputs["Light"].default_value > deep
    assert node.inputs["Dance"].default_value == pytest.approx(1.0)
    s.sea_dancing_light = False
    assert underwater.sea_object().data.materials[0].node_tree.nodes[underwater.NODE].inputs["Dance"].default_value == 0.0
    assert underwater._helper("shafts") is None                               # off from the start
    s.sea_light_shafts = True
    assert not underwater._helper("shafts").hide_render
    s.sea_light_shafts = False
    assert underwater._helper("shafts") is None or underwater._helper("shafts").hide_render


def test_the_looks_numbers():
    assert [k.key for k in U.LOOKS] == ["REAL", "CLEAR", "CINEMA", "BRIGHT", "MURKY", "PLAIN"]      # stored by number
    real = U.look("REAL")
    assert (real.keep, real.down, real.up, real.clear, real.bright, real.deep, real.dance, real.specks, real.colour) == \
        (U.RED, U.LOOK[0], U.LOOK[2], 1.0, 1.0, 1.0, 1.0, 1.0, None)
    assert U.clarity_of("REAL", 12.0) == 12.0 and U.clarity_of("CLEAR", 12.0) == 36.0
    assert U.clarity_of("MURKY", 30.0) == 11.0 and U.clarity_of("MURKY", 6.0) == 6.0


def test_every_look_reaches_the_water(scene):
    _sea(scene)
    _look(scene, -6.0)
    s = scene.fresing
    many = bpy.data.node_groups["FR under water specks"].nodes["fr_many"]
    seen, lights = {}, {}
    for k in U.LOOKS:
        s.sea_under_look = k.key
        bpy.context.view_layer.update()
        mat = underwater.sea_object().data.materials[0]
        i = mat.node_tree.nodes[underwater.NODE].inputs
        want = k.colour or U.colour(mat.get("fr_scatter"))
        assert tuple(i["Colour"].default_value)[:3] == pytest.approx([c * k.bright for c in want])
        assert i["Absorb"].default_value == pytest.approx(sea_core.absorption(U.clarity_of(k.key, s.sea_clarity)))
        assert i["Dance"].default_value == pytest.approx(k.dance) and many.integer == round(U.SPECKS * k.specks)
        assert tuple(i["Keep"].default_value) == pytest.approx(k.keep)
        seen[k.key], lights[k.key] = tuple(i["Colour"].default_value), i["Light"].default_value
    assert len(set(seen.values())) == 6
    assert lights["PLAIN"] > lights["CLEAR"] > lights["REAL"]                 # Plain does not get darker with depth
    s.sea_dancing_light = False                                               # the tick stays the user's
    s.sea_under_look = "CINEMA"
    assert underwater.sea_object().data.materials[0].node_tree.nodes[underwater.NODE].inputs["Dance"].default_value == 0.0


def test_a_look_changes_nothing_above_the_water(scene):
    ob = _sea(scene)
    _look(scene, 15.0)
    was = [n.name for n in ob.data.materials[0].node_tree.nodes]
    scene.fresing.sea_under_look = "CINEMA"
    ob = underwater.sea_object()
    assert [n.name for n in ob.data.materials[0].node_tree.nodes] == was
    assert _drawn(ob, "CYCLES").name not in (underwater.OUT, underwater.OUT_E)


def test_a_saved_scene_keeps_its_look(scene):
    from fresing_render.blender import states
    _sea(scene)
    _look(scene, -6.0)
    s = scene.fresing
    for key in ("CINEMA", "PLAIN"):
        s.sea_under_look = key
        states.save_shot(scene, key)
    states.apply_shot(scene, "CINEMA")
    assert s.sea_under_look == "CINEMA"
    assert [c[1] for c in states.start_scene_changes(scene, "PLAIN")] == ["Look under water"]      # said beside the setting


def test_another_ocean_type_keeps_the_look(scene):
    _sea(scene)
    _look(scene, -6.0)
    was = tuple(underwater.sea_object().data.materials[0].node_tree.nodes[underwater.NODE].inputs["Colour"].default_value)
    scene.fresing.sea.type = "TROPICAL"
    bpy.context.view_layer.update()
    ob = underwater.sea_object()
    assert underwater.under(scene) and _drawn(ob, "CYCLES").name == underwater.OUT
    now = tuple(ob.data.materials[0].node_tree.nodes[underwater.NODE].inputs["Colour"].default_value)
    assert now != was and now[2] > was[2]
    assert len(underwater.helpers()) == 3


def test_drivers_run_without_scripts(scene):
    ob = _sea(scene)
    _look(scene, -6.0)
    ad = ob.data.materials[0].node_tree.animation_data
    mine = [f for f in ad.drivers if underwater.NODE in f.data_path and "time" not in f.data_path]
    assert mine and all(f.driver.is_simple_expression for f in mine)


def test_the_background_taken_off(scene):
    _sea(scene)
    _look(scene, -6.0)
    assert underwater.helpers()
    scene.fresing.background = "COLOR"
    world.apply(scene, scene.fresing)
    bpy.context.view_layer.update()
    assert underwater.sea_object() is None and not underwater.helpers()


def test_a_dry_cut_away_stays_dry(scene):
    s = scene.fresing
    _sea(scene)
    s.sea_cutaway = True
    world.apply(scene, s)
    ob = underwater.sea_object()
    o, u, size = ob["fr_seacut_o"], ob["fr_seacut_u"], ob["fr_seacut_s"]
    _look(scene, -2.0, o[0] + u[0] * size[0] / 2, o[1] + u[1] * size[0] / 2)
    assert not underwater.under(scene) and not ob.get(underwater.KEY)
    _look(scene, -2.0, o[0] - u[0] * 40.0, o[1] - u[1] * 40.0)
    assert underwater.under(scene)
    cut = [x for x in surroundings._objects(scene) if x.get("fr_env") == "sea_cut"]
    assert all(x.hide_render for x in cut)
    _look(scene, 15.0)
    assert not any(x.hide_render for x in cut)


def test_the_words_beside_clarity(scene):
    from fresing_render.blender import ui_sea
    scene.fresing.sea_clarity = 12.0
    assert "8 m" in ui_sea.clarity_words(scene.fresing) or "7" in ui_sea.clarity_words(scene.fresing)
    scene.fresing.sea_under_look = "CLEAR"
    assert "23" in ui_sea.clarity_words(scene.fresing) or "22" in ui_sea.clarity_words(scene.fresing)


def test_pixels(scene, tmp_path):
    """Down in the water a level look is water all over (no white line), its colour the type's; above it is not."""
    _sea(scene)
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.device = "CYCLES", 2, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 48, 32, 100
    r.image_settings.file_format = "PNG"
    r.filepath = str(tmp_path / "u.png")
    scene.camera.data.lens, scene.camera.data.clip_end = 20.0, 26000.0
    import numpy as np

    def shot():
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(r.filepath, check_existing=False)
        px = np.array(img.pixels[:]).reshape(32, 48, 4)[:, :, :3]
        bpy.data.images.remove(img)
        return px
    _look(scene, -5.0, x=-120.0, y=-90.0)
    px = shot()
    mid = px[10:20]
    assert (mid[:, :, 1] > 1.2 * mid[:, :, 0]).all()                          # blue-green everywhere round the horizon
    assert mid.max() < 0.75 and mid.mean() > 0.05
    _look(scene, 12.0, x=-120.0, y=-90.0)
    assert shot()[20:].mean() > 1.5 * mid.mean()                              # the sky again
