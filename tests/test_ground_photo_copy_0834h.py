"""Task 0834h (report 0829b, B13): a photo ground copies every setting of the material's nodes – what is typed into a
Value or Colour node, curves, colour ramps, muted nodes, node groups. One material of each, rendered small as the
material and as the ground's group, must look the same; what cannot come along is named.

    ~/venv/bin/python -m pytest -q tests/test_ground_photo_copy_0834h.py
"""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from test_ground_photo_blender import KEY, MT, _picker_material, _scene, registered  # noqa: E402,F401

SIDE_PX = 32


def GPB():
    from fresing_render.blender import ground_photo
    return ground_photo


def _material():
    """A made material: a picture read by object coordinates into the Principled BSDF's colour; the tests put their
    nodes between."""
    img = bpy.data.images.new("copy_0834h", 16, 16)
    px = np.ones((16, 16, 4), np.float32)
    px[..., :3] = np.random.default_rng(834).random((16, 16, 3)) * 0.6 + 0.2
    img.pixels.foreach_set(px.reshape(-1))
    img.pack()
    mat = bpy.data.materials.new("FRM hand made")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.links.new(tc.outputs["Object"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return mat, nt, tex, bsdf


def _value(nt, tex, bsdf):
    v = nt.nodes.new("ShaderNodeValue")
    v.outputs[0].default_value = 0.9
    nt.links.new(v.outputs[0], bsdf.inputs["Roughness"])
    m = nt.nodes.new("ShaderNodeHueSaturation")
    nt.links.new(v.outputs[0], m.inputs["Value"])
    nt.links.new(tex.outputs["Color"], m.inputs["Color"])
    nt.links.new(m.outputs["Color"], bsdf.inputs["Base Color"])


def _colour(nt, tex, bsdf):
    rgb = nt.nodes.new("ShaderNodeRGB")
    rgb.outputs[0].default_value = (1.0, 0.15, 0.1, 1.0)
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs[6])
    nt.links.new(rgb.outputs[0], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])


def _curves(nt, tex, bsdf):
    cu = nt.nodes.new("ShaderNodeRGBCurve")
    c = cu.mapping.curves[3]
    c.points[1].location = (1.0, 0.4)
    c.points.new(0.4, 0.35).handle_type = "VECTOR"
    cu.mapping.update()
    nt.links.new(tex.outputs["Color"], cu.inputs["Color"])
    fc = nt.nodes.new("ShaderNodeFloatCurve")
    fc.mapping.curves[0].points[0].location = (0.0, 0.7)
    fc.mapping.update()
    sep = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(tex.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs[0], fc.inputs["Value"])
    nt.links.new(fc.outputs[0], bsdf.inputs["Roughness"])
    nt.links.new(cu.outputs[0], bsdf.inputs["Base Color"])


def _ramp(nt, tex, bsdf):
    r = nt.nodes.new("ShaderNodeValToRGB")
    ramp = r.color_ramp
    ramp.color_mode, ramp.hue_interpolation = "HSV", "FAR"
    ramp.elements[0].color = (0.8, 0.1, 0.1, 1.0)
    ramp.elements[1].color = (0.1, 0.1, 0.8, 1.0)
    ramp.elements.new(0.45).color = (0.1, 0.7, 0.1, 1.0)
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    nt.links.new(tex.outputs["Color"], bw.inputs[0])
    nt.links.new(bw.outputs[0], r.inputs[0])
    nt.links.new(r.outputs[0], bsdf.inputs["Base Color"])


def _muted(nt, tex, bsdf):
    inv = nt.nodes.new("ShaderNodeInvert")
    nt.links.new(tex.outputs["Color"], inv.inputs["Color"])
    nt.links.new(inv.outputs[0], bsdf.inputs["Base Color"])
    inv.mute = True
    v = nt.nodes.new("ShaderNodeValue")
    v.outputs[0].default_value = 0.2
    lk = nt.links.new(v.outputs[0], bsdf.inputs["Roughness"])
    lk.is_muted = True
    bsdf.inputs["Roughness"].default_value = 0.65


def _group(nt, tex, bsdf):
    g = bpy.data.node_groups.new("tint 0834h", "ShaderNodeTree")
    g.interface.new_socket("Color", in_out="INPUT", socket_type="NodeSocketColor")
    g.interface.new_socket("Gamma", in_out="INPUT", socket_type="NodeSocketFloat")
    g.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
    gi, go = g.nodes.new("NodeGroupInput"), g.nodes.new("NodeGroupOutput")
    gm = g.nodes.new("ShaderNodeGamma")
    g.links.new(gi.outputs["Color"], gm.inputs["Color"])
    g.links.new(gi.outputs["Gamma"], gm.inputs["Gamma"])
    g.links.new(gm.outputs[0], go.inputs["Color"])
    use = nt.nodes.new("ShaderNodeGroup")
    use.node_tree = g
    use.inputs["Gamma"].default_value = 2.5
    nt.links.new(tex.outputs["Color"], use.inputs["Color"])
    nt.links.new(use.outputs["Color"], bsdf.inputs["Base Color"])


CASES = {"value": _value, "colour": _colour, "curves": _curves, "ramp": _ramp, "muted": _muted, "group": _group}


def _render(mat) -> np.ndarray:
    """A 2 m plane at the origin seen from above with ``mat`` (object coordinates = world coordinates)."""
    sc = bpy.context.scene
    me = bpy.data.meshes.new("p")
    me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(mat)
    plane = bpy.data.objects.new("p", me)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", 1.8, (0, 0, 5)
    for ob in (plane, cam):
        sc.collection.objects.link(ob)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 4, False, "CPU"
    sc.cycles.filter_width, sc.cycles.seed = 0.01, 0
    sc.view_settings.view_transform = "Standard"
    r.resolution_x = r.resolution_y = SIDE_PX
    r.resolution_percentage, r.dither_intensity = 100, 0.0
    bpy.ops.render.render()
    path = os.path.join(bpy.app.tempdir, "copy_0834h.png")
    bpy.data.images["Render Result"].save_render(filepath=path)
    img = bpy.data.images.load(path, check_existing=False)
    px = np.array(img.pixels[:], np.float32).reshape(SIDE_PX, SIDE_PX, 4)[..., :3]
    bpy.data.images.remove(img)
    bpy.data.objects.remove(plane)
    bpy.data.objects.remove(cam)
    bpy.data.meshes.remove(me)
    return px


def _emission(tree):
    """``tree`` drawing only what goes into the emission's colour."""
    em = tree.nodes.new("ShaderNodeEmission")
    out = next((n for n in tree.nodes if n.bl_idname == "ShaderNodeOutputMaterial"), None)
    out = out or tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(em.outputs[0], out.inputs["Surface"])
    return em.inputs["Color"]


def _material_picture(mat, socket: str) -> np.ndarray:
    """What the material's Principled BSDF reads at ``socket``, drawn."""
    copy = mat.copy()
    t = copy.node_tree
    bsdf = next(n for n in t.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    s, to = bsdf.inputs[socket], _emission(t)
    if s.is_linked and not s.links[0].is_muted:
        t.links.new(s.links[0].from_socket, to)
    else:
        v = s.default_value
        to.default_value = (v, v, v, 1.0) if socket == "Roughness" else tuple(v)
    px = _render(copy)
    bpy.data.materials.remove(copy)
    return px


def _ground_picture(group, output: str) -> np.ndarray:
    mat = bpy.data.materials.new("ground")
    mat.use_nodes = True
    t = mat.node_tree
    t.nodes.clear()
    use = t.nodes.new("ShaderNodeGroup")
    use.node_tree = group
    t.links.new(use.outputs[output], _emission(t))
    px = _render(mat)
    bpy.data.materials.remove(mat)
    return px


def _build(mat):
    g = bpy.data.node_groups.new("built", "ShaderNodeTree")
    GPB().build(g, mat, "own:x", False)
    return g


@pytest.mark.parametrize("case", sorted(CASES))
def test_the_ground_looks_as_the_material(case):
    _scene()
    mat, nt, tex, bsdf = _material()
    CASES[case](nt, tex, bsdf)
    g = _build(mat)
    assert g["fr_ground_left_out"] == ""
    for socket, output in (("Base Color", "Color"), ("Roughness", "Roughness")):
        want, got = _material_picture(mat, socket), _ground_picture(g, output)
        assert want.max() > 0.05, "nothing drawn"
        assert np.abs(want - got).max() < 0.02, f"{case}, {output}: off by {np.abs(want - got).max():.3f}"


def test_a_muted_bump_gives_no_relief_of_its_own():
    _scene()
    mat, nt, tex, bsdf = _material()
    bump = nt.nodes.new("ShaderNodeBump")
    nt.links.new(tex.outputs["Color"], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    bump.mute = True
    g = _build(mat)
    # not black: the ground takes its relief from the colour, as for a material without a Bump
    assert _ground_picture(g, "Normal")[..., 2].min() > 0.5
    assert g.nodes and all(not n.mute or not n.outputs[0].is_linked for n in g.nodes if n.bl_idname == "ShaderNodeBump")


def test_what_cannot_come_along_is_named():
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    mat, nt, tex, bsdf = _material()
    other = nt.nodes.new("ShaderNodeBsdfDiffuse")
    to_rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    to_rgb.label = "Toon shade"
    nt.links.new(other.outputs[0], to_rgb.inputs[0])
    nt.links.new(to_rgb.outputs[0], bsdf.inputs["Roughness"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    out = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    mat.use_fake_user = True
    pm = sc.fresing.project_materials.add()
    pm.name, pm.title, pm.blend_mat = KEY, "Hand made", mat.name
    assert MT().set_look(sc, 1, KEY)
    said = MT().look_info(sc, 1)["problem"]
    assert "left out" in said and "Mix Shader" in said and "Shader" in said
    g = GPB().group(sc, KEY)
    assert "Mix Shader" in g["fr_ground_left_out"]


def test_picking_again_takes_the_values_as_they_are_now(tmp_path):
    """An existing group is left as it is; only a new pick copies the material again."""
    sc = _scene()
    MT().make(sc, 40.0, 40.0, 1.0)
    src = _picker_material(sc, str(tmp_path))
    nt = src.node_tree
    bsdf = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    v = nt.nodes.new("ShaderNodeValue")
    v.outputs[0].default_value = 0.9
    nt.links.new(v.outputs[0], bsdf.inputs["Roughness"])
    assert MT().set_look(sc, 0, KEY)
    value = lambda: next(n for n in GPB().group(sc, KEY).nodes if n.bl_idname == "ShaderNodeValue")
    v.outputs[0].default_value = 0.3
    assert value().outputs[0].default_value == pytest.approx(0.9)
    GPB().refresh(sc, KEY)
    MT()._slots_changed(sc, MT().current(sc))
    assert value().outputs[0].default_value == pytest.approx(0.3)
    mat = MT().tiles(sc)[0].data.materials[0]
    group = GPB().group(sc, KEY)
    trees = [mat.node_tree]
    for t in trees:
        trees += [n.node_tree for n in t.nodes if n.bl_idname == "ShaderNodeGroup" and n.node_tree not in trees]
    uses = [n for t in trees for n in t.nodes if n.bl_idname == "ShaderNodeGroup" and n.node_tree == group]
    assert uses and all(any(s.is_linked for s in n.outputs) for n in uses)         # the terrain reads the new group
