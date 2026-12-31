"""Task 1018b: the looks for buildings in Blender (blender/building_looks.py) – every look builds new and run down, one
material per key and age, nothing depends on where a house stands or which mesh it is joined to, two numbers give two
houses, the room behind a pane moves with the eye and its lamp burns by the clock.

    ~/venv/bin/python -m pytest -q tests/test_building_looks_blender.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))

import house_look_model as M  # noqa: E402

from fresing_render.blender import building_looks as L  # noqa: E402
from fresing_render.blender import weather_look  # noqa: E402
from fresing_render.core import building_looks as BL  # noqa: E402


@pytest.fixture(autouse=True)
def empty():
    bpy.ops.wm.read_homefile(use_empty=True)
    yield


@pytest.mark.parametrize("age", ["new", "rundown"])
def test_every_look_builds(age):
    assert {lk.recipe for lk in BL.LOOKS} == set(L.RECIPES)
    for lk in BL.LOOKS:
        m = L.material(lk.fits[0], lk.id, age)
        nodes = m.node_tree.nodes
        out = [n for n in nodes if n.bl_idname == "ShaderNodeOutputMaterial"]
        assert out and out[0].inputs["Surface"].is_linked, lk.id
        assert not [n for n in nodes if n.bl_idname in ("ShaderNodeTexImage", "ShaderNodeObjectInfo")], lk.id
        for n in nodes:                                        # only the UVs and the number: a town's tiles may be joined
            if n.bl_idname == "ShaderNodeTexCoord":
                assert not n.outputs["Object"].is_linked and not n.outputs["Generated"].is_linked, lk.id
        assert nodes.get(L.GATE_NODE) is not None, lk.id
        assert weather_look.porous(m) == pytest.approx(lk.porous)
        assert L.material(lk.fits[0], lk.id, age) is m           # … and only once
        if lk.recipe in L.LIT_RECIPES:
            assert (getattr(m.cycles, "emission_sampling", None) or m.emission_sampling) == "NONE"


def _picture(cam, look, size=(72, 48), samples=24, lens=35.0, exposure=0.0):
    import mathutils
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.seed = samples, False, 3
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.view_settings.view_transform = "Raw"
    sc.view_settings.exposure = exposure
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
    ob = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(ob)
    ob.data.lens = lens
    ob.location = cam
    ob.rotation_euler = (mathutils.Vector(look) - mathutils.Vector(cam)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = ob
    path = str(Path(bpy.app.tempdir) / "look.exr")
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(path, check_existing=False)
    px = np.array(im.pixels[:], np.float32).reshape(size[1], size[0], 4)[..., :3]
    bpy.data.images.remove(im)
    return px


def test_a_house_looks_the_same_wherever_it_stands_and_two_numbers_differ():
    a = M.sample("a", "wall", "limewash", number=0.31, age="old")
    here = _picture((1.5, -3, 1), (1.5, 0, 1))
    a.location = (500.0, 0, 0)
    there = _picture((501.5, -3, 1), (501.5, 0, 1))
    same = np.abs(here - there).mean()                             # the renderer's own noise and rounding
    assert same < 0.005
    a.hide_render = True
    M.sample("b", "wall", "limewash", number=0.62, age="old")
    assert np.abs(here - _picture((1.5, -3, 1), (1.5, 0, 1))).mean() > max(4 * same, 0.01)


def test_the_room_moves_with_the_eye():
    """The same spot of the pane shows another part of the room from the side: a picture painted on the pane would not."""
    M.sample("p", "glass", "glass_shop", size=(3.0, 2.0), number=0.4)
    L.set_hour(bpy.context.scene, 11)                              # an open shop, its lamps on
    a = _picture((0.3, -4, 1.4), (1.5, 0, 1.4), (48, 32), lens=60)
    b = _picture((2.7, -4, 1.4), (1.5, 0, 1.4), (48, 32), lens=60)
    a, b = a[8:24, 14:34], b[8:24, 14:34]
    assert np.abs(a - b).mean() > 0.15 * a.mean()


def test_lamps_burn_by_the_clock():
    for i in range(12):
        M.sample(f"p{i}", "glass", "glass_home", at=(i % 4 * 1.2, 0, i // 4 * 1.2), size=(1.0, 1.0), number=(i + .5) / 12)
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("dark")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.0
    sc["fr_wx_sun_el"] = -30.0

    def lit(hour):
        L.set_hour(sc, hour)
        px = _picture((2.3, -6, 1.7), (2.3, 0, 1.7), (64, 48), 8, 40).max(-1)
        return float((px > 0.02).mean())

    evening, night = lit(20), lit(3)
    assert evening > 0.12 and night < evening / 3
    assert tuple(round(x, 3) for x in sc[BL.LIT]) == tuple(round(x, 3) for x in BL.lit(3, -30))


def test_a_house_wears_few_materials_and_carries_what_the_looks_read():
    a = M.house("h1", number=0.2)
    n = len(bpy.data.materials)
    b = M.house("h2", (12, 0, 0), number=0.7)
    assert len(bpy.data.materials) == n <= 12                     # the second house brings none
    for me in (a.data, b.data):
        assert not me.validate()
        for name, dom in ((BL.HOUSE, "FACE"), (BL.WINDOW, "FACE"), (BL.DRIP, "CORNER"), (BL.PANE, "CORNER")):
            at = me.attributes[name]
            assert at.domain == dom and at.data_type == "FLOAT_VECTOR"
    v = np.empty(len(b.data.polygons) * 3, np.float32)
    b.data.attributes[BL.HOUSE].data.foreach_get("vector", v)
    assert np.allclose(v[::3], 0.7)
    L.put(b.data, (0.5, 3.0, 0.0))                                  # written again in place
    b.data.attributes[BL.HOUSE].data.foreach_get("vector", v)
    assert np.allclose(v[::3], 0.5)


def test_a_look_stays_light():
    """Every noise and cell pattern of a look is 2D: a third axis cost rubble stone a third more render time."""
    from fresing_render.blender import building_looks as L
    from fresing_render.core import building_looks as BL
    for lk in BL.LOOKS:
        for n in L.material(lk.fits[0], lk.id, "old").node_tree.nodes:
            if n.type == "TEX_VORONOI":
                assert n.voronoi_dimensions == "2D", lk.id
            elif n.type == "TEX_NOISE":
                assert n.noise_dimensions in ("1D", "2D"), (lk.id, n.name)
