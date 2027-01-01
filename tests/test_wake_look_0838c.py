"""Task 0838c, the owner's pick of 29 Dec 2026: the milky water is pale, the foam along a hull ragged and narrow, the lines
beside the wake loose patches – measured on small renders and on the water's own colours."""
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import surroundings as S  # noqa: E402
from fresing_render.blender import wake  # noqa: E402
from fresing_render.core import sea as sea_core  # noqa: E402
from fresing_render.core import sea_types  # noqa: E402

PX = 160


@pytest.fixture(autouse=True, scope="module")
def app():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _light(c):
    return 0.25 * c[0] + 0.65 * c[1] + 0.10 * c[2]


def test_the_milky_water_is_paler_and_as_bright_as_before():
    """Before 0838c's pick the turquoise was deep + 3.4 x the light through a crest: 0.9 of its colour was colour."""
    deep, glow = sea_core.DEEP, sea_core.SCATTER
    old = tuple(min(d + wake.TURQUOISE * s, 0.6) for d, s in zip(deep, glow))
    new, lane = wake.lane_colours(deep, glow)
    colour = lambda c: (max(c) - min(c)) / max(c)                                                  # noqa: E731
    assert colour(new) < 0.65 * colour(old), (old, new)
    assert _light(new) == pytest.approx(_light(old), rel=0.06)
    assert lane == pytest.approx([d + wake.LANE * s for d, s in zip(deep, glow)])                 # (the calm lane stays)
    assert len(sea_types.TYPES) > 5


def _picture(mat, attr, size, tmp_path, name):
    """The see-through share (0 … 1) of ``mat`` on a flat square of ``size`` m, from straight above: (PX, PX)."""
    sc = bpy.data.scenes.new(name)
    n = 65
    x, y = np.meshgrid(np.linspace(0, size, n), np.linspace(0, size, n))
    me = bpy.data.meshes.new(name)
    i = np.arange((n - 1) * n).reshape(n - 1, n)[:, :-1].ravel()
    me.from_pydata(np.stack([x.ravel(), y.ravel(), 0 * x.ravel()], 1).tolist(), [], np.stack([i, i + 1, i + n + 1, i + n], 1).tolist())
    for k, v in attr(x.ravel(), y.ravel()).items():
        me.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.broadcast_to(v, x.size).astype("f"))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    ob["fr_foam_k"] = 1.0
    sc.collection.objects.link(ob)
    cam = bpy.data.objects.new(name + " cam", bpy.data.cameras.new(name))
    cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", size, (size / 2, size / 2, 10.0)
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.device, sc.cycles.use_denoising = 16, "CPU", False
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = PX
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    sc.render.filepath = str(tmp_path / (name + ".png"))
    bpy.ops.render.render(write_still=True, scene=sc.name)
    img = bpy.data.images.load(sc.render.filepath)
    px = np.empty(PX * PX * 4, "f")
    img.pixels.foreach_get(px)
    bpy.data.scenes.remove(sc)
    return px.reshape(PX, PX, 4)[..., 3]


def test_the_foam_along_a_hull_is_ragged_and_narrow(tmp_path):
    """fr_d runs 0 (hull) … 1 (the strip's edge) over 8 m. The old look was a see-through haze: 3 of 4
    pixels half white (0.75; now 0.33, the holes' edges)."""
    a = _picture(S._hull_foam_material(), lambda x, y: {"fr_d": y / 8.0, "fr_u": 0.0 * x}, 8.0, tmp_path, "belt")
    if a[: PX // 8].mean() < a[-PX // 8:].mean():
        a = a[::-1]
    near, mid, far = a[: PX // 8], a[PX // 4: PX // 2], a[int(0.8 * PX):]
    assert near.mean() > 0.6, near.mean()                                        # white at the hull
    assert far.mean() < 0.02, far.mean()                                         # narrower than its strip
    haze = float(np.mean((mid > 0.2) & (mid < 0.8)))
    assert haze < 0.45, haze                                                     # foam or water, hardly anything between
    assert 0.05 < float(np.mean(mid > 0.8)) < 0.8, float(np.mean(mid > 0.8))     # … and both are there: holes


def test_a_project_with_the_old_foam_gets_the_new_one():
    mat = S._hull_foam_material()
    del mat["fr_foam_v"]
    mat.node_tree.nodes.clear()
    assert S._hull_foam_material() == mat and len(mat.node_tree.nodes) > 10


def test_the_lines_beside_the_wake_are_loose_patches(tmp_path):
    """Along a band of white as torn as some lengths behind a boat: white here, none there – the first look was a stripe,
    grey all along. (Since 0838d the white is ``wake.Grain``'s, for every band and line.)"""
    mat = bpy.data.materials.new("arms")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = S._NB(nt)
    at = b.new("ShaderNodeSeparateXYZ")
    nt.links.new(b.new("ShaderNodeTexCoord").outputs["Object"], at.inputs[0])
    d = b.math("SUBTRACT", at.outputs[1], 10.0)
    line = b.math("MULTIPLY", b.ramp(b.math("ABSOLUTE", d), 1.0, 3.0, 1.0, 0.0, smooth=True), 0.45)
    white = wake.Grain(b, b.comb(at.outputs[0], at.outputs[1], 0.0), 1.4, 0.0).white(line)
    out, mix = b.new("ShaderNodeOutputMaterial"), b.new("ShaderNodeMixShader")
    b.put(mix.inputs[0], white)
    nt.links.new(b.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    nt.links.new(b.new("ShaderNodeBsdfDiffuse").outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    a = _picture(mat, lambda x, y: {}, 20.0, tmp_path, "arms")
    mid = a[PX // 2 - 8: PX // 2 + 8]                                             # the middle 2 m of the line
    along = mid.mean(axis=0)
    print("line", np.mean(mid > 0.35), np.mean(mid < 0.1), along.std() / along.mean())
    # white and clear water side by side, thick here and thin there: a stripe has no clear water and no change along it
    assert np.mean(mid > 0.35) > 0.12 and np.mean(mid < 0.1) > 0.3
    assert along.std() > 0.4 * along.mean() and along.min() < 0.05
    assert a[: PX // 3].max() < 0.02                                              # nothing beside it


def test_no_switch_of_the_trial_is_left():
    here = os.path.dirname(fresing_render.__file__)
    for f in ("blender/surroundings.py", "blender/wake.py"):
        with open(os.path.join(here, f), encoding="utf-8") as fh:
            text = fh.read()
        assert "FR_T\"" not in text and "FR_H\"" not in text
