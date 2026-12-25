"""The user's own model on the trailers the app proposes, for the owner's OK (task 0884k): made with the page's own functions.

    ~/venv/bin/python tasks/0884/make_pictures_k_own.py <folder> <test model> <tonnes> [--size x0,x1] [--offers 0,1,2] [--how auto] [--width 960] [--turn] [--dry]"""
import argparse
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("model")
    p.add_argument("tonnes", type=float)
    p.add_argument("--scale", type=float, default=1.0)
    p.add_argument("--offers", default="0,1,2")
    p.add_argument("--how", default="auto")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--side", type=int, default=-1)
    p.add_argument("--zoom", type=float, default=1.0)
    p.add_argument("--dry", action="store_true")
    p.add_argument("--notruck", action="store_true")
    a = p.parse_args()
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    import vehicle_sheet as S
    from mathutils import Matrix, Vector
    from fresing_render.blender import build, vehicle_loads as VL
    fresing_render.register()
    bpy.ops.fresing.import_step(filepath=os.path.join(ROOT, "tests", "data", f"test_{a.model}.step"), quality="normal")
    scene = bpy.context.scene
    root = build.model_roots(scene)[0]
    if a.scale != 1:
        root.scale = [q * a.scale for q in root.scale]
    scene.fresing.vehicle_load.tonnes, scene.fresing.vehicle_load.how = a.tonnes, a.how
    offers = VL.which(scene, root)
    size, t, _o, why = VL.offers(scene, root)
    print(a.model, [round(q, 2) for q in size], t, why)
    for k, o in enumerate(offers):
        print(k, o.title, o.size, o.gross, "\n    ".join(["", *o.why, *("OVER " + q for q in o.over)]))
    if a.dry:
        return
    os.makedirs(a.out, exist_ok=True)
    mine = {root, *root.children_recursive}
    for o in scene.objects:                                           # (the import's own floor)
        o.hide_render = o.hide_render or o.type == "MESH" and o not in mine
    cam, sun = S._stage(scene)
    scene.camera = cam
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", 16, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = a.width, a.width // 2, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 86
    for k in map(int, a.offers.split(",")):
        if k >= len(offers):
            continue
        VL.put_on(scene, root, offers[k], truck=not a.notruck)
        t = VL.on(root)
        VL.vehicles.set_level(t, "NEAR")
        obs = [t, *([t[VL.TRUCK]] if VL.TRUCK in t else [])]
        for o in obs:
            VL.vehicles.set_level(o, "NEAR")
        long = offers[k].size[0] if not a.notruck else VL.V.design_of(VL.vehicles.spec(t)).size(VL.vehicles.spec(t)).length
        M = t.matrix_world
        fwd, side = Vector(M.col[0][:3]).normalized(), Vector(M.col[1][:3]).normalized() * a.side
        first = VL.vehicles.spec(obs[-1])
        mid = obs[-1].matrix_world @ Vector((VL.V.design_of(first).size(first).front - long / 2, 0, 1.6))
        away = long * .5 / (S.SENSOR / S.LENS / 2) / a.zoom
        at = mid + side * away * .92 + fwd * away * .62 + Vector((0, 0, 1.2 + .1 * away))
        cam.matrix_world = Matrix.Translation(at) @ (at - mid).to_track_quat("Z", "Y").to_matrix().to_4x4()
        flat = Vector((at.x - mid.x, at.y - mid.y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ flat + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(a.out, f"own-{a.model}-{k}.jpg")
        bpy.ops.render.render(write_still=True)
        VL.take_off(scene, root)


if __name__ == "__main__":
    main()
