"""Task 0860b: the pictures of the seven kinds on the Generate… page (``fresing_render/data/generator/<kind>.jpg``, 256 x 256)
– each made by the app itself: the workshop of that kind on flat grass, "Outdoor sun", seen from the corner where its big
doors are. Run again when the kinds or their looks change. Venv's bpy, no graphics card (~40 s a picture on 4 cores).

    ~/venv/bin/python tools/make_generator_tiles.py [--kinds shed,small] [--out <folder>] [--px 256] [--samples 48]
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

# (size, number, seen from: degrees round the hall from its front's x axis)
SHOWN = {"shed": ("M", 2, -50), "small": ("M", 2, -50), "machine": ("M", 5, -50), "fabrication": ("M", 5, -135),
         "assembly": ("M", 5, -135), "warehouse": ("M", 2, -50), "shipyard": ("M", 5, -135)}


def picture(kind: str, path: str, px: int, samples: int) -> str:
    import bpy
    from mathutils import Vector

    import fresing_render
    from fresing_render.blender import cameras, maker_terrain, maker_workshop, ops_maker_generate as OG, world
    from fresing_render.core import studio
    if not hasattr(bpy.types.Scene, "fresing"):
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    scene = bpy.context.scene
    s = scene.fresing
    s.live_update = False
    for k, v in studio.look_settings("SUN", s.background).items():
        setattr(s, k, v)
    size, number, side = SHOWN[kind]
    OG.forget()
    OG.pick_kind(kind)
    OG.FORM["size"] = size
    scene.fresing.maker.tab = "OUTDOOR"
    far = 60.0 if kind in ("shed", "small") else 300.0
    maker_terrain.make(scene, far, far, 0.5 if far < 100 else 1.0)
    OG.generate(scene, str(number))
    world.apply(scene, s)
    ws = maker_workshop.get(scene)
    top = max(o.matrix_world.translation.z + max(c[2] for c in o.bound_box)
              for o in maker_workshop.objects(scene).values() if o.type == "MESH")
    xs, ys = [p[0] for p in ws.nodes.values()], [p[1] for p in ws.nodes.values()]
    lo, hi = Vector((min(xs), min(ys), 0.0)), Vector((max(xs), max(ys), top))
    cam = cameras.add_camera(scene, "HIGH", 40.0, "Tile")
    a, up = math.radians(side), math.radians(18.0)
    d = Vector((math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up)))
    q = (-d).to_track_quat("-Z", "Y")
    half = math.atan(18.0 / 40.0) * 0.92
    right, over = q @ Vector((1, 0, 0)), q @ Vector((0, 1, 0))
    mid = (lo + hi) / 2.0
    corners = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]

    def fits(r, mid):
        return max(max(abs((c - mid) @ right), abs((c - mid) @ over)) / max(r - (c - mid) @ d, 0.01)
                   for c in corners) <= math.tan(half)
    r = 1.0
    for _ in range(6):                                    # nearer and nearer, the outline in the middle
        r = 1.0
        while not fits(r, mid):
            r *= 1.01
        u = [(c - mid) @ right / (r - (c - mid) @ d) for c in corners]
        v = [(c - mid) @ over / (r - (c - mid) @ d) for c in corners]
        mid = mid + right * (max(u) + min(u)) / 2 * r + over * (max(v) + min(v)) / 2 * r
    m = q.to_matrix().to_4x4()
    m.translation = mid + d * r
    cam.matrix_world = m
    cam.data.sensor_width = cam.data.sensor_height = 36.0
    cam.data.clip_end = 5000.0
    scene.camera = cam
    s.live_update = False
    rd = scene.render
    rd.engine = "CYCLES"
    rd.resolution_x = rd.resolution_y = px
    rd.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.device = "CPU"
    rd.image_settings.file_format = "JPEG"
    rd.image_settings.quality = 88
    rd.filepath = path
    t0 = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return f"{kind}: {time.perf_counter() - t0:.0f} s, {os.path.getsize(path) // 1024} KB"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kinds", default=",".join(SHOWN))
    ap.add_argument("--out", default=os.path.join(ROOT, "fresing_render", "data", "generator"))
    ap.add_argument("--px", type=int, default=256)
    ap.add_argument("--samples", type=int, default=48)
    ap.add_argument("--numbers", default="")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for kind in a.kinds.split(","):
        for n in a.numbers.split(",") if a.numbers else [None]:
            if n:
                SHOWN[kind] = (SHOWN[kind][0], int(n), SHOWN[kind][2])
            print(picture(kind, os.path.join(a.out, f"{kind}{'_' + n if n else ''}.jpg"), a.px, a.samples), flush=True)


if __name__ == "__main__":
    main()
