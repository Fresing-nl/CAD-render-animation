"""Task 0579e: the report's pictures of the ready-made screens, rendered with Cycles (bpy as a module).

    ~/venv/bin/python tools/screen_models_pictures.py <out folder> [--width 2560] [--samples 96] [--only lineup,desk]

Pictures: ``lineup`` (the five styles side by side, each its usual size), ``sizes`` (an HMI at 7″ / 21″ and a wall TV at
55″, one row), ``desk`` (the control desk with 3 monitors), ``wall`` (a 3 × 3 video wall, one video over it); each
with a 100 % crop of its middle. Every screen plays the app's test video (frame 25) except where a standby picture is
shown on purpose. Invented shapes only."""
import argparse
import math
import os
import sys

import bpy  # noqa: I001 - bpy first: it brings addon_utils
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.blender import ops_import, screen_models as SM, screens, world  # noqa: E402
from fresing_render.core import screen_models as core, screens as S  # noqa: E402


def setup(scratch):
    ops_import._ROOT_OVERRIDE[:] = [scratch]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.fresing.background = "COLOR"
    sc.fresing.background_color = (0.82, 0.83, 0.85)
    world.apply(sc, sc.fresing)
    sc.frame_start, sc.frame_end = 1, 50
    return sc


def floor(sc):
    me = bpy.data.meshes.new("floor")
    s = 30
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("floor", me)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new("floor")
    mat.use_nodes = True
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.42, 0.43, 0.45, 1)
    b.inputs["Roughness"].default_value = 0.6
    me.materials.append(mat)
    return ob


def wall_behind(sc, y, h=4.0):
    me = bpy.data.meshes.new("wall")
    me.from_pydata([(-20, y, 0), (20, y, 0), (20, y, h), (-20, y, h)], [], [(0, 3, 2, 1)])
    ob = bpy.data.objects.new("wall", me)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new("wallm")
    mat.use_nodes = True
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.62, 0.63, 0.62, 1)
    me.materials.append(mat)


def play(ob, video=True):
    for it in ob.fresing_screens:
        if video:
            screens.set_video(it, screens.test_video())
        else:
            it.start = "STANDBY"


def camera(sc, at, look, lens=50):
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens
    ob = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(ob)
    d = (Vector(look) - Vector(at)).normalized()
    ob.matrix_world = Matrix.Translation(at) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.camera = ob


def sun(sc):
    L = bpy.data.lights.new("sun", "SUN")
    L.energy = 2.2
    L.angle = math.radians(8)
    ob = bpy.data.objects.new("sun", L)
    ob.rotation_euler = (math.radians(50), 0, math.radians(-30))
    sc.collection.objects.link(ob)


def render(sc, path, width, height, samples, crop=None):
    sc.render.resolution_x, sc.render.resolution_y = width, height
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.frame_set(26)
    sc.render.image_settings.file_format = "JPEG"
    sc.render.image_settings.quality = 90
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    if crop:
        import subprocess
        x, y, w, h = crop
        subprocess.run(["convert", path, "-crop", f"{w}x{h}+{x}+{y}", "+repage", path.replace(".jpg", "_crop.jpg")],
                       check=True)


def lineup(sc):
    """The five styles side by side on the floor, each on its stand, its usual size."""
    obs = [SM.put(sc, "MONITOR", (0, 0, 0), (0, 0, 1), (0, 1, -0.2), style=st, mount=core.STAND)
           for st in (S.STATUS, S.PENDANT, S.HMI, S.DESKTOP, S.TV)]
    spans = []
    for ob in obs:
        xs = [v.co.x for v in ob.data.vertices]
        spans.append((min(xs), max(xs)))
    total = sum(hi - lo for lo, hi in spans) + 0.18 * (len(obs) - 1)
    x = -total / 2
    for ob, (lo, hi) in zip(obs, spans):
        SM.set_place(ob, Matrix.Translation((x - lo, 0, 0)))
        x += hi - lo + 0.18
    play(obs[0], False)
    for ob in obs[1:]:
        play(ob)
    return obs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--width", type=int, default=2560)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--only", default="lineup,sizes,desk,wall")
    a = ap.parse_args([x for x in sys.argv[1:]])
    os.makedirs(a.out, exist_ok=True)
    only = a.only.split(",")
    W = a.width
    H = W * 9 // 16
    scratch = os.path.join(a.out, "_cache")
    for name in only:
        sc = setup(scratch)
        sun(sc)
        if name == "lineup":
            lineup(sc)
            camera(sc, (0.0, -4.2, 1.25), (0.0, 0.0, 0.45), lens=40)
            render(sc, os.path.join(a.out, "lineup.jpg"), W, H, a.samples, crop=(W // 2 - 400, H // 2 - 300, 800, 600))
        elif name == "sizes":
            wall_behind(sc, 0.0)
            obs = []
            for x, st, d in ((-1.35, S.HMI, 7.0), (-0.75, S.HMI, 21.0), (0.55, S.TV, 55.0)):
                ob = SM.add(sc, core.Choices(what=core.MONITOR, style=st, diagonal_in=d, mount=core.FLAT),
                            SM.placement((x, 0.0, 1.3), (0, -1, 0))[0])
                play(ob)
                obs.append(ob)
            camera(sc, (-0.2, -3.6, 1.35), (-0.2, 0.0, 1.3), lens=40)
            render(sc, os.path.join(a.out, "sizes.jpg"), W, H, a.samples, crop=(W // 5, H // 3, 800, 600))
        elif name == "desk":
            ob = SM.put(sc, "DESK", (0, 0, 0), (0, 0, 1), (0, 1, -0.3))
            ob.fresing_screen_model.monitors = 3
            play(ob)
            camera(sc, (-1.2, -2.4, 1.65), (0.0, 0.0, 0.95), lens=35)
            render(sc, os.path.join(a.out, "desk.jpg"), W, H, a.samples, crop=(W // 2 - 400, H // 2 - 300, 800, 600))
        elif name == "wall":
            wall_behind(sc, 0.0)
            ob = SM.add(sc, core.Choices(what=core.WALL, style=S.TV, diagonal_in=55.0, mount=core.FLAT, cols=3,
                                         rows=3), SM.placement((0.0, 0.0, 1.85), (0, -1, 0))[0])
            play(ob)
            camera(sc, (0.6, -6.5, 1.7), (0.0, 0.0, 1.85), lens=35)
            render(sc, os.path.join(a.out, "wall.jpg"), W, H, a.samples, crop=(W // 2 - 400, H // 2 - 300, 800, 600))
        fresing_render.unregister()


if __name__ == "__main__":
    main()
