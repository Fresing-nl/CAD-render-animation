"""The foam on moving water (task 0862b): seen from above on a flat square, drawn small with Cycles. More foam covers more, thin
foam is lace and no veil, none leaves the river as it was, and the pattern goes where the water goes."""

from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

N, SIDE = 96, 2.4             # pixels, metres


@pytest.fixture(scope="module")
def draw(tmp_path_factory):
    """(foam, first drift, second drift, first one's share) -> the picture's green, 0 … 1, (N, N), y upwards."""
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import moving_water_look as L
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    me = bpy.data.meshes.new("Water")
    me.from_pydata([(x * SIDE / 2, y * SIDE / 2, 0) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
    for name, _one, _two in MW.LAYERS:
        me.uv_layers.new(name=name, do_init=False)
    sc.collection.objects.link(bpy.data.objects.new("Water", me))
    river = bpy.data.materials.new("River")
    river.use_nodes = True
    b = river.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Specular IOR Level"].default_value = (0, 0, 0, 1), 0.0
    nm = river.node_tree.nodes.new("ShaderNodeBump")
    river.node_tree.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    me.materials.append(L.water(river, "Water look"))
    w = bpy.data.worlds.new("White")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
    sc.world = w
    cam = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", SIDE, (0, 0, 5)
    sc.collection.objects.link(cam)
    sc.camera, sc.render.engine = cam, "CYCLES"
    sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = "CPU", 16, False, 1
    sc.render.resolution_x = sc.render.resolution_y = N
    sc.view_settings.view_transform = "Raw"
    sc.render.image_settings.file_format = "PNG"
    path = str(tmp_path_factory.mktemp("foam") / "f.png")

    def go(foam, c1=(0, 0), c2=(0, 0), mix=1.0):
        for name, v in (("fr_df", (1.0, foam)), ("fr_c1", c1), ("fr_c2", c2), ("fr_mix", (mix, mix))):
            me.uv_layers[name].uv.foreach_set("vector", np.tile(np.array(v, np.float32), 4))
        me.update()
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(path)
        im.colorspace_settings.name = "Non-Color"
        A = np.empty(N * N * 4, np.float32)
        im.pixels.foreach_get(A)
        bpy.data.images.remove(im)
        return A.reshape(N, N, 4)[..., 1]
    return go


def test_no_foam_is_the_river(draw):
    a, me = draw(0.0), bpy.data.meshes["Water"]
    look, me.materials[0] = me.materials[0], bpy.data.materials["River"]
    try:
        assert np.abs(a.mean() - draw(0.0).mean()) < 0.002
    finally:
        me.materials[0] = look


def test_every_shiny_layer_has_the_ripples(draw):
    """The muddy water once had none: it showed the sun as glowing sticks."""
    nt = bpy.data.materials["Water look"].node_tree
    shiny = [n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]
    river = nt.nodes["Principled BSDF"]
    assert len(shiny) >= 3                                # the river's, the mud, the foam
    if river.inputs["Normal"].is_linked:
        assert all(n.inputs["Normal"].is_linked for n in shiny)


def test_thin_foam_is_lace_and_much_foam_is_dense(draw):
    thin, some, much = (draw(f) for f in (0.2, 0.4, 0.75))
    cover = [float((A > 0.45).mean()) for A in (thin, some, much)]
    print("covered", cover)
    assert 0.02 < cover[0] < 0.45 < cover[2] and cover[0] < cover[1] < cover[2], cover
    assert cover[2] > 0.85
    # torn: white froth and open water beside each other, no even veil (the water between is lighter: bubbles under it)
    assert (some > 0.55).mean() > 0.15 and (some < 0.4).mean() > 0.15, cover
    assert np.percentile(some, 90) > 2 * np.percentile(some, 10)


def test_the_pattern_goes_where_the_water_goes(draw):
    a = draw(0.4)
    k = 16                                               # pixels, as metres of drift
    b = draw(0.4, c1=(k * SIDE / N, 0.0))
    same, moved = np.corrcoef(a.ravel(), b.ravel())[0, 1], np.corrcoef(a[:, :-k].ravel(), b[:, k:].ravel())[0, 1]
    print("stayed", same, "moved along", moved)
    assert moved > 0.9 > same + 0.3


def test_a_phase_starts_afresh_unseen_and_the_foam_does_not_pulse(draw):
    # the second drift jumps back while only the first one shows: nothing to see
    assert np.abs(draw(0.4, c2=(1.3, 0.4)) - draw(0.4)).max() < 0.08
    cover = [float((draw(0.4, mix=m) > 0.45).mean()) for m in (1.0, 0.75, 0.5, 0.25, 0.0)]
    print("covered over a phase", cover)
    assert max(cover) - min(cover) < 0.15, cover
