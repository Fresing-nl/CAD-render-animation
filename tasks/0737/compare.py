"""Task 0737: the page beside the app: the same eye and angle in the app's own render (Cycles, few samples).

    ~/venv/bin/python tasks/0737/compare.py samples <out folder>     boards with a chequer, planks, brick, sheet: exports the
                                                                     page (after), app_samples.png
    ~/venv/bin/python tasks/0737/compare.py mill <out folder>        the example workshop: app_outside.png, app_inside.png
    ~/venv/bin/python tasks/0737/compare.py shots <page.html> <out prefix> samples|mill     the page in a real browser
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.environ.get("FR_SRC") or os.path.join(HERE, "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests"), os.path.join(ROOT, "tasks", "0736")]
FOV = 30
VIEWS = {"samples": {"samples": ([1.6, 2.0, 9.5], [3.9, 1.05, 0])},         # three's coordinates: x, up, -y
         "mill": {"outside": ([25, 9, 25], [12.5, 2.4, -3]), "inside": ([4, 2.4, -2], [12, 1.6, -8])}}


def picture(path, kind, n=1024):
    """Made-up pictures: a chequer 4 x 4, upright planks."""
    import numpy as np
    from fresing_render.core import web3d as core
    j, i = np.mgrid[0:n, 0:n] / n
    if kind == "chequer":
        a = np.where(((i * 4).astype(int) + (j * 4).astype(int)) % 2, .85, .08)[..., None] * np.ones(3)
    else:
        k = (i * 5).astype(int)
        tone = np.array([.9, 1.1, .82, 1.0, 1.16])[k]
        grain = 1 + .10 * np.sin(2 * np.pi * (i * 40 + .5 * np.sin(2 * np.pi * (j + k * .3)))) * np.sin(2 * np.pi * i * 15)
        gap = np.where(np.abs(i * 5 - np.round(i * 5)) < .02, .25, 1.0)
        a = np.array([.50, .33, .19]) * (tone * grain * gap)[..., None]
    with open(path, "wb") as f:
        f.write(core.png(core.to_bytes(a.astype(np.float32))))
    return path


def samples(out):
    import addon_utils
    import bpy
    from fresing_render.blender import build, maker_looks, texture_material, workspaces
    from fresing_render.core import workshop_looks as WL
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    mats = [texture_material.build("Chequer", {"colour": picture(os.path.join(out, "chequer.png"), "chequer")}, 1.0),
            texture_material.build("Planks", {"colour": picture(os.path.join(out, "planks.png"), "planks")}, 0.7)]
    mats += [maker_looks.material(WL.resolve("wall_out", name)) for name in ("brick", "trapezoid")]
    for k, mat in enumerate(mats):
        x0, w, h = 2.0 * k, 1.8, 2.1
        v = [(x, y, z) for x in (0, w) for y in (0, .3) for z in (0, h)]
        me = bpy.data.meshes.new(mat.name)
        me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        uv = me.uv_layers.new(name="metres")
        for lo in me.loops:
            x, y, z = v[lo.vertex_index]
            uv.data[lo.index].uv = (x + y, z)
        me.materials.append(mat)
        ob = bpy.data.objects.new(mat.name, me)
        ob[build.PROP_KIND], ob[build.PROP_NAME] = "part", mat.name
        ob.location = (x0, 0, 0)
        sc.collection.objects.link(ob)
    sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (.8, .8, .8, 1)
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 2.5, (.9, -.3, -.4)
    sc.collection.objects.link(sun)
    bpy.context.view_layer.update()
    return sc


def render(sc, out, which):
    import bpy
    from mathutils import Vector
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising = 16, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1100, 650, 70
    cam = bpy.data.objects.new("compare", bpy.data.cameras.new("compare"))
    sc.collection.objects.link(cam)
    cam.data.sensor_fit, cam.data.clip_end, cam.data.angle_y = "VERTICAL", 1000.0, math.radians(FOV)
    sc.camera = cam
    for name, (eye, at) in VIEWS[which].items():
        e, t = (Vector((v[0], -v[2], v[1])) for v in (eye, at))
        cam.location, cam.rotation_euler = e, (t - e).to_track_quat("-Z", "Y").to_euler()
        r.filepath = os.path.join(out, f"app_{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if sys.argv[1] == "shots":
        from test_web_player import probe
        page, out, which = sys.argv[2:5]
        steps = []
        for name, (eye, at) in VIEWS[which].items():
            steps += [{"eval": f"frPage.setCamera({eye}, {at}), 0"}, {"wait": 1200}, {"shot": f"{out}_{name}.png"}]
        print({k: v for k, v in probe(page, steps, query="soft=0", size="1100x650").items() if k in ("ok", "errors")})
        sys.exit()
    which, folder = sys.argv[1], os.path.abspath(sys.argv[2])
    os.makedirs(folder, exist_ok=True)
    import fresing_render
    fresing_render.register()
    if which == "mill":
        import measure
        measure.OUT = folder
        scene = measure.scene("mill")
    else:
        from fresing_render.blender import web3d
        scene = samples(folder)
        got = web3d.Job(scene, os.path.join(folder, "samples.glb"), size=1024, light="LIVE", hide_names=False).run()
        print("RES", got["page_bytes"], got.get("looks_sized"))
    if "--page-only" not in sys.argv:
        render(scene, folder, which)
