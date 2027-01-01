"""Edges that catch the light (task 0855b): how wide they are, in which qualities, and that a look is exactly as it was
once the picture is made."""

SECS = 43      # until a run has recorded it (task 1022)

import os

import pytest

from fresing_render.core import materials_lib
from fresing_render.core import round_edges as core

bpy = pytest.importorskip("bpy")

HERE = os.path.dirname(__file__)


# ---- the width (no Blender) -----------------------------------------------------------------

def test_the_width_follows_the_picture():
    angle = 36.0 / 50.0 / 2560                               # Final at 2560 px, 50 mm lens
    near, far = core.radius(1.0, angle, (2, 1, 1)), core.radius(20.0, angle, (2, 1, 1))
    assert near == core.MIN_RADIUS == 0.001                  # close up: a real broken edge
    assert far == pytest.approx(core.PIXELS * 20.0 * angle) and far > 0.005      # a whole crane: as wide as the picture shows
    assert core.radius(20.0, angle) == far                   # a part that does not know its box


def test_small_and_thin_parts_get_less():
    assert core.radius(1.0, 1e-4, (0.05, 0.05, 0.05)) == pytest.approx(0.001)
    assert core.radius(1.0, 1e-4, (0.02, 0.013, 0.013)) == pytest.approx(0.0004)       # an M8 bolt
    assert core.radius(50.0, 1e-3, (0.02, 0.013, 0.013)) == pytest.approx(0.0004)      # … also far away
    assert core.radius(20.0, 1e-3, (1.0, 0.5, 0.002)) == pytest.approx(0.0008)         # a 2 mm sheet
    assert core.radius(1.0, 1e-4, (1.0, 0.5, 0.0)) == 0.0                                # a loose patch: nothing


def test_final_and_best_only():
    assert [q for q in ("draft", "preview", "final", "best", "eevee") if core.wanted(True, q)] == ["final", "best"]
    assert not any(core.wanted(False, q) for q in ("draft", "preview", "final", "best"))


# ---- in Blender -----------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(app):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    yield bpy.context.scene
    from fresing_render.blender import round_edges
    round_edges.off()


def _shape(nt) -> tuple:
    """Every node with its settings and every link of a tree: what a look is."""
    nodes = []
    for n in nt.nodes:
        vals = []
        for i in n.inputs:
            v = getattr(i, "default_value", None)
            try:
                v = tuple(v) if v is not None and not isinstance(v, (int, float, str)) else v
            except TypeError:
                v = str(v)
            vals.append((i.identifier, v))
        nodes.append((n.name, n.bl_idname, tuple(vals), tuple(sorted(n.keys()))))
    links = [(l.from_node.name, l.from_socket.identifier, l.to_node.name, l.to_socket.identifier) for l in nt.links]
    return sorted(map(repr, nodes)), sorted(links)


def test_every_look_is_exactly_as_it_was_after_the_picture(scene):
    from fresing_render.blender import condition, materials, render, round_edges
    scene.fresing.round_edges = True
    mats = []
    for i, mid in enumerate(materials_lib.MATERIALS):
        mats.append(materials.ensure_material(f"T {mid}", mid, "RAL 1003"))
        if i % 4 == 0:
            mats.append(materials.ensure_material(f"W {mid}", mid, "RAL 3020", wear=0.5, rust=0.4))
        if i % 5 == 0:
            m = materials.ensure_material(f"C {mid}", mid, "RAL 5010")
            condition.ensure(m)
            mats.append(m)
    before = {m.name: (_shape(m.node_tree), sorted(m.keys())) for m in mats}
    render.apply_quality(scene, "final", use_gpu=False)
    got = {m.name for m in mats if any(n.get(round_edges.TAG) for n in m.node_tree.nodes)}
    for m in mats:
        spec = materials_lib.get(m["fr_material"])
        clear = any(spec.get(k) for k in ("transmission", "emission", "cable"))
        assert (m.name in got) == (not clear and m["fr_material"] != "blender_material"), m.name
        if m.name in got:
            bevels = [n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBevel" and n.get(round_edges.TAG)]
            assert len(bevels) == 1, m.name                                       # the rays are paid once
            bsdf = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
            assert bsdf.inputs["Normal"].links[0].from_node.get(round_edges.TAG) == "out"
            if bsdf.inputs["Coat Weight"].is_linked or bsdf.inputs["Coat Weight"].default_value > 0:
                assert bsdf.inputs["Coat Normal"].links[0].from_node.get(round_edges.TAG) == "out", m.name
    assert len(got) > 40
    render.apply_quality(scene, "best", use_gpu=False)                            # again: not twice
    render.apply_quality(scene, "draft", use_gpu=False)                           # Live preview
    for m in mats:
        assert (_shape(m.node_tree), sorted(m.keys())) == before[m.name], m.name


def test_an_older_project_stays_as_it_was(scene):
    from fresing_render.blender import materials, render
    assert scene.fresing.round_edges is False and not scene.fresing.is_property_set("round_edges")
    m = materials.ensure_material("T", "paint_satin", "RAL 1003")
    before = _shape(m.node_tree)
    render.apply_quality(scene, "final", use_gpu=False)
    assert _shape(m.node_tree) == before


def test_a_new_project_starts_with_them(scene, monkeypatch):
    from fresing_render.blender import round_edges
    assert round_edges.new_project() == 0 and not scene.fresing.round_edges       # (a background run makes nobody's project)
    monkeypatch.setattr(round_edges, "_in_background", lambda: False)
    scene["fr_format"] = 1                                                        # one that was saved before
    assert round_edges.new_project() == 0 and not scene.fresing.round_edges
    del scene["fr_format"]
    assert round_edges.new_project() == 1 and scene.fresing.round_edges
    scene.fresing.round_edges = False                                             # the user's own answer stays
    assert round_edges.new_project() == 0 and not scene.fresing.round_edges


def test_a_look_made_during_the_picture_gets_them_too(scene):
    from fresing_render.blender import materials, render, round_edges
    scene.fresing.round_edges = True
    render.apply_quality(scene, "final", use_gpu=False)
    m = materials.ensure_material("Cut", "aluminium_machined", "")
    assert m.get(round_edges.MARK)
    materials.build_nodes(m, "steel_machined")                                    # built anew: once, not twice
    assert sum(1 for n in m.node_tree.nodes if n.get(round_edges.TAG) == "out") >= 1
    assert sum(1 for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBevel") == 1
    round_edges.off()
    assert not any(n.get(round_edges.TAG) for n in m.node_tree.nodes)


def test_a_material_of_the_users_is_never_touched(scene):
    from fresing_render.blender import render
    m = bpy.data.materials.new("Mine")
    m.use_nodes = True
    scene.fresing.round_edges = True
    before = _shape(m.node_tree)
    render.apply_quality(scene, "final", use_gpu=False)
    assert _shape(m.node_tree) == before


def _picture(scene, tmp_path, name, on):
    import numpy as np

    from fresing_render.blender import render, round_edges
    scene.fresing.round_edges = on
    path = str(tmp_path / f"{name}.png")
    render.render_still(scene, scene.fresing, "final", filepath=path, watermark=False)
    assert not any(round_edges.MARK in m for m in bpy.data.materials)             # out again with the picture
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(h, w, 4)[:, :, :3].mean(axis=2)


def test_a_line_of_light_on_the_edge_and_only_there(scene, tmp_path, monkeypatch):
    """A dark box seen on its upright edge: the picture changes in a few pixels round the edge, not on the faces."""
    import math

    import numpy as np

    from fresing_render.blender import materials, render
    monkeypatch.setitem(render.QUALITY, "final", (48, 100, 0.0))
    s = scene.fresing
    bpy.ops.mesh.primitive_cube_add(size=1.0, rotation=(0, 0, math.radians(45)))
    materials.assign(bpy.context.object, materials.ensure_material("Box", "paint_gloss", "RAL 9005"), force=True)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    cam.location, cam.rotation_euler = (0, -3, 0), (math.radians(90), 0, 0)
    s.lighting = "PRODUCT"
    scene.camera = cam
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.floor = "custom", 160, 120, False, "NONE"
    off, on = _picture(scene, tmp_path, "off", False), _picture(scene, tmp_path, "on", True)
    diff = np.abs(on - off)[50:70].mean(axis=0)
    mid = 80
    assert diff[mid - 3:mid + 3].max() > 0.01, diff[mid - 6:mid + 6]
    assert diff[mid - 40:mid - 8].max() < 0.003 and diff[mid + 8:mid + 40].max() < 0.003, diff
