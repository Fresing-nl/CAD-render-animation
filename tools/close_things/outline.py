"""1034a - the thing's outline laid over the photo: ``python outline.py <thing> <0, 1 or 2> <photo file> <out.jpg>`` (camera from photos.PHOTOS)."""
import importlib
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as K          # noqa: E402  (Blender first)
import stage as S        # noqa: E402
import fit               # noqa: E402
import photos            # noqa: E402
import bpy               # noqa: E402
import numpy as np       # noqa: E402
from PIL import Image, ImageFilter  # noqa: E402


def main(thing, i, photo, out, wide=1600):
    S.fresh()
    K.LEVEL = 1
    k = dict(faces=("palm", "palm"), lay=(((0, 0, 0), 0, 1), ((148, 0, 0), 0, -1))) if thing == "gloves" else dict(tilt=0.) if thing == "radio" else {}
    r = importlib.import_module(thing).build(**k)
    if thing == "radio":                       # the photos show the set without a microphone in its clip
        for o in list(r.children_recursive):
            if o.type == "MESH" and any(o.name.startswith(q) for q in ("mic ", "cord", "talk", "key rib", "clip", "plug", "bracket", "thumb screw")):
                bpy.data.objects.remove(o)
    _, w, h, p = photos.PHOTOS[thing][i]
    q = fit.solve([a[1] for a in p], [a[2] for a in p], w, h, **photos.KNOWN.get(thing, {}))
    cam = fit.camera(q, w, h)
    if thing == "gloves":
        from mathutils import Matrix
        base = next(o for o in r.children_recursive if o.name.startswith("glove L") and o.type == "EMPTY")
        bpy.context.view_layer.update()
        cam.matrix_world = Matrix(base.matrix_world) @ cam.matrix_world
    sc = bpy.context.scene
    sc.world = bpy.data.worlds.new("empty")
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = 4, False, 0
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = wide, round(wide * h / w)
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    with tempfile.TemporaryDirectory() as t:
        sc.render.filepath = os.path.join(t, "o.png")
        bpy.ops.render.render(write_still=True)
        a = Image.open(sc.render.filepath).split()[3].point(lambda v: 255 * (v > 127))
    e = np.array(a.filter(ImageFilter.MaxFilter(5))) != np.array(a.filter(ImageFilter.MinFilter(3)))
    ph = np.array(Image.open(photo).convert("RGB").resize(a.size))
    ph[e] = (255, 0, 200)
    Image.fromarray(ph).save(out, quality=88)


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]), *sys.argv[3:5])
