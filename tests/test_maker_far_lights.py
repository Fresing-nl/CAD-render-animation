"""0820c – Lighting, cleanup and the picture of a joined hall."""

SECS = 66      # until a run has recorded it (task 1022)

import bpy
import numpy as np
import pytest

from test_maker_far import mods, site
from test_maker_far import _registered  # noqa: F401 – autouse fixture

SPLIT_FROM = "test_maker_far"


def lit(scene) -> int:
    from fresing_render.blender import maker_workshop as MW
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    return sum(1 for i in dg.object_instances if i.is_instance and i.object.type == "LIGHT" and i.parent
               and i.parent.name == MW.lamp_object(scene).name)


@pytest.mark.parametrize("edited", [False, True])
def test_removing_a_site_releases_only_untouched_lamp_pairs(edited):
    _, MW, _ = mods()
    sc = site()
    lights = MW._lamp_light()
    assert len(lights.objects) == 2
    quick = lights.objects[1]
    if edited:
        quick["note"] = "Keep this light"
    MW.remove(sc)
    if edited:
        assert bpy.data.collections[MW.LAMP_LIGHT].objects[1]["note"] == "Keep this light"
    else:
        assert MW.LAMP_LIGHT not in bpy.data.collections
        assert not any(light.name.startswith("FR ws lamp") for light in bpy.data.lights)


def test_the_lamps_are_as_cheap_as_they_can_be():
    from fresing_render.blender import maker_lamps as ML
    MF, MW, _LF = mods()
    sc = site()
    s = sc.fresing
    s.live_update = False
    s.lighting = "SKY"
    s.sun_elevation = 40.0
    first, second = [ob.data for ob in MW._lamp_light().objects if ob.type == "LIGHT"]
    assert first.cycles.use_multiple_importance_sampling and not second.cycles.use_multiple_importance_sampling
    assert (first.energy, first.shadow_soft_size) == (second.energy, second.shadow_soft_size)
    rooms = MW._CACHE["lamps"]
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    p = rooms["b1r1"][0]
    cam.location = (p[0], p[1], p[2] - 2.0)
    bpy.context.view_layer.update()
    ML.sync_for_render(sc)
    assert not sc.cycles.use_light_tree and ML._around(MW.lamp_object(sc), [cam.location]) == len(rooms["b1r1"])
    g = MW.lamp_object(sc).modifiers[0].node_group
    assert ML.is_new(g)
    cam.location = (0.0, 0.0, 200.0)
    bpy.context.view_layer.update()
    ML.sync_for_render(sc)
    assert sc.cycles.use_light_tree
    assert lit(sc) == sum(map(len, rooms.values()))
def _instanced_lights(sc) -> dict:
    """{light data name: how many of it the lamps put into the scene}."""
    out: dict = {}
    dg = bpy.context.evaluated_depsgraph_get()
    for i in dg.object_instances:
        if i.is_instance and i.object.type == "LIGHT":
            out[i.object.data.name] = out.get(i.object.data.name, 0) + 1
    return out


def test_near_halls_keep_the_light_a_small_site_has(monkeypatch):
    """Far from the camera the lamps hang on the quick light, near it (and on a small site all) on the one of before."""
    from fresing_render.blender import maker_lamps as ML
    MF, MW, _LF = mods()
    sc = site()
    ob = MW.lamp_object(sc)
    n = len(ob.data.vertices)
    first, second = [o.data.name for o in MW._lamp_light().objects]
    monkeypatch.setattr(ML, "SMALL", n)
    ML._hang(ob.data, ML._far(ob.data, [(1e4, 0.0, 0.0)]))
    bpy.context.view_layer.update()
    assert _instanced_lights(sc) == {first: n}
    monkeypatch.setattr(ML, "SMALL", 3)
    monkeypatch.setattr(ML, "CLOSE", 5.0)
    rooms = MW._CACHE["lamps"]
    p, q = rooms["b1r1"][0], rooms["b2r1"][0]
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (p[0], p[1], 60.0)
    bpy.context.view_layer.update()
    ML.sync_for_render(sc)
    bpy.context.view_layer.update()
    near = len(rooms["b1r1"])
    assert _instanced_lights(sc) == {first: near, second: n - near}
    ML.sync_for_render(sc, [p, q])                            # a film: near at any frame is near for all of it
    bpy.context.view_layer.update()
    assert _instanced_lights(sc)[first] == near + len(rooms["b2r1"])


def test_the_picture_is_the_same_joined_and_in_parts(tmp_path, monkeypatch):
    """The faces, looks and randoms can all agree and the picture still differ (a look that read the random one bit off drew
    another pattern on the gate and the slab): a small Cycles picture of a hall's front, both ways."""
    from mathutils import Vector

    from fresing_render.blender import world
    from fresing_render.core import studio
    MF, MW, _LF = mods()

    def picture(name):
        sc = site()
        s = sc.fresing
        s.live_update = False
        for k, v in studio.look_settings("SUN", s.background).items():
            setattr(s, k, v)
        world.apply(sc, s)
        ws = MW.get(sc)
        w = ws.wall("b1wAB")
        a, b = (Vector((*ws.nodes[k], 0.0)) for k in (w.a, w.b))
        room = next(r for r in ws.rooms if r.id == "b1r1")
        out = ((a + b) / 2 - sum((Vector((*ws.nodes[k], 0.0)) for k in room.nodes), Vector()) / len(room.nodes)).normalized()
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        sc.collection.objects.link(cam)
        sc.camera, cam.data.lens, cam.data.clip_end = cam, 28.0, 2000.0
        m = (-out).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        m.translation = (a + b) / 2 + out * 22.0 + Vector((0.0, 0.0, 3.0))
        cam.matrix_world = m
        r, c = sc.render, sc.cycles
        r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 320, 160, 100
        r.filepath = str(tmp_path / f"{name}.exr")
        r.image_settings.file_format = "OPEN_EXR"
        c.device, c.samples, c.use_adaptive_sampling, c.use_denoising, c.seed = "CPU", 8, False, False, 0
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(r.filepath)
        px = np.empty(len(img.pixels), np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(-1, img.channels)[:, :3], len(MW.objects(sc))
    one, n = picture("one")
    monkeypatch.setattr(MF, "choose", lambda *a, **k: set())
    parts, many = picture("parts")
    assert many > 10 * n and parts.mean() > 0.05
    off = np.abs(one - parts).max(axis=1) > 0.05 * parts.mean()
    assert off.mean() < 1e-3
