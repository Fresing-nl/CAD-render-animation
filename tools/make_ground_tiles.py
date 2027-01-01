"""The pictures in 4 Motion > Look into the ground (task 0869b, round 2): the six ready-made grounds in the look the app draws them in,
and the four styles of marks on a piece of ground.

    ~/venv/bin/python tools/make_ground_tiles.py          # writes fresing_render/data/ground_tiles/<ID>.png (about 1 minute, 4 cores)
    ~/venv/bin/python tools/make_ground_tiles.py BEACH    # one of them

Rendered with Cycles from the app's own material and the app's own letters and lines (``ground_cut_draw.face_material``,
``ground_cut_marks``), so a picture shows what one gets."""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402

OUT = os.path.join(ROOT, "fresing_render", "data", "ground_tiles")
SIZE = 176                              # pixels
HIGH = 2.3                              # m of ground in a ground's picture
STYLE_HIGH = 1.15                       # ... in a style's: the letters must be read


def ground(scene, seen: float) -> None:
    """A flat piece of cut ground with its surface at 0, in the app's look."""
    from fresing_render.blender import ground_cut as C, ground_cut_draw as D
    mat = D.face_material(scene, C.layers(scene), 0.0, -1.0, None, C.settings(scene).borders)
    me = bpy.data.meshes.new("tile")
    w, d = seen, seen * 1.1
    me.from_pydata([(-w, -d, 0), (w, -d, 0), (w, 0, 0), (-w, 0, 0)], [], [(0, 1, 2, 3)])
    # (the material reads metres along, beside and down; the height is the object's z in a film, y here: turned up below)
    me.attributes.new("gc_su", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.array([(v.co.x + 7.0, 60.0, 0.0) for v in me.vertices], np.float32).ravel())
    me.attributes.new("gc_ref", "FLOAT", "POINT").data.foreach_set("value", np.zeros(4, np.float32))
    me.attributes.new("gc_dug", "FLOAT", "POINT").data.foreach_set("value", np.full(4, 1e5, np.float32))
    me.materials.append(mat)
    ob = bpy.data.objects.new("tile", me)
    ob.rotation_euler = (math.radians(90), 0.0, 0.0)
    scene.collection.objects.link(ob)


def marks(scene, style: str) -> None:
    """The scale, two names and a depth line in that style."""
    from fresing_render.blender import ground_cut as C, ground_cut_draw as D, ground_cut_marks as M, ground_cut_styles as ST
    ST.use_style(scene, style)
    s = C.settings(scene)
    f = M.Flat()
    pen = M.Pen(f, s, min(0.09 * (0.9 + float(s.mark_size) / 100.0), 0.158), M._font(scene))   # (all four must fit in)
    size = pen.size
    M._staff(pen, s, [0.0, 0.5, 1.5], 1.9, 1.0, "m", 1, True)
    n = len(f.k)
    for v, words in ((0.27, "Sand"), (0.80, "Clay")):
        pen.line((0.0, v, 0.0), (0.45 * size, v, 0.0), M.STAFF)
        pen.text(words, 0.75 * size, v, 0.0, M.STAFF)
    assert len(f.k) > n
    p = np.concatenate(f.p)
    me = bpy.data.meshes.new("marks")
    x = -0.47 * STYLE_HIGH + 0.03 + max(0.0, -float(p[:, 0].min()))
    me.from_pydata([(float(a) + x, float(-v + dz), 0.02 + u) for (a, v, dz), u in zip(p, f.u)], [], f.f)
    for name, c in zip(("lines", "behind", "text"), M.colours(scene)):
        me.materials.append(D.plain_material(f"tile {style} {name}", c))
    me.polygons.foreach_set("material_index", np.asarray(f.m, np.int32))
    ob = bpy.data.objects.new("marks", me)
    ob.rotation_euler = (math.radians(90), 0.0, 0.0)
    ob.visible_shadow = False
    scene.collection.objects.link(ob)


def draw(ident: str) -> None:
    from fresing_render.core import ground_marks as GM
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    scene = bpy.context.scene
    style = ident in GM.STYLES
    high = STYLE_HIGH if style else HIGH
    from fresing_render.blender import ground_cut_styles as ST
    ST.use_ground(scene, "SAND_CLAY" if style else ident)
    if style:                                                         # (a short piece: the clay must come into the picture)
        layers = scene.fresing.ground_cut.layers
        layers[0].thick, layers[1].thick = 0.02, 0.50
        marks(scene, ident)
    ground(scene, high)
    top = 0.10 * high
    ca = bpy.data.cameras.new("c")
    ca.type, ca.ortho_scale = "ORTHO", high
    cam = bpy.data.objects.new("c", ca)
    cam.location, cam.rotation_euler = (0.0, -10.0, top - 0.5 * high), (math.radians(90), 0.0, 0.0)
    if style:
        cam.location.z = 0.14 - 0.5 * high
    scene.collection.objects.link(cam)
    scene.camera = cam
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 5.5
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(50), 0.0, math.radians(-25))
    scene.collection.objects.link(so)
    R = scene.render
    R.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 32, False
    scene.view_settings.view_transform = "Standard"
    R.film_transparent = True
    R.resolution_x = R.resolution_y = SIZE
    R.resolution_percentage = 100
    R.image_settings.file_format, R.image_settings.color_mode, R.image_settings.compression = "PNG", "RGBA", 100
    R.filepath = os.path.join(OUT, ident + ".png")
    bpy.ops.render.render(write_still=True)
    fresing_render.unregister()


def main() -> int:
    from fresing_render.core import ground_cut as G, ground_marks as GM
    os.makedirs(OUT, exist_ok=True)
    every = [g.id for g in G.GROUNDS] + list(GM.STYLES)
    for ident in sys.argv[1:] or every:
        draw(ident)
        print(ident, os.path.getsize(os.path.join(OUT, ident + ".png")), "bytes", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
