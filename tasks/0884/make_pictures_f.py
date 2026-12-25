"""Pictures of trailers for the owner's OK (task 0884f), one process, one light: see ``SHOTS`` at the end, or name some:

    ~/venv/bin/python tasks/0884/make_pictures_f.py <folder> [--width 960] [--samples 16] [--only name,name] [--shot "design:field=choice+field=choice@view"] …
A view: front | side | rear | left | below | top | near:<metres behind the front>,<height>,<away>[,<side -1 | 1>[,<camera's height>]]; a "#" before the design = grey; "&truck" pulls it."""
import argparse
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--shape", type=float, default=.5)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--only", default="")
    p.add_argument("--shot", nargs="*", default=[])
    p.add_argument("--level", default="NEAR")
    a = p.parse_args()
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    import fresing_render
    import vehicle_sheet as S
    from mathutils import Matrix, Vector
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    fresing_render.register()
    B.FOLDER[0] = ""
    scene = bpy.context.scene
    os.makedirs(a.out, exist_ok=True)
    cam, sun = S._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", a.samples, True
    r.resolution_x, r.resolution_y = a.width, round(a.width * a.shape)
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 86
    shots = {str(k): t for k, t in enumerate(a.shot)} if a.shot else {k: v for k, v in SHOTS.items() if not a.only or k in a.only.split(",")}
    for name, text in shots.items():
        text, _, truck = text.partition("&")
        grey, text = text.startswith("#"), text.lstrip("#")
        text, _, view = text.partition("@")
        d, _, rest = text.partition(":")
        wish = {}
        for w in filter(None, rest.split("+")):
            k, v = w.split("=")
            wish[k] = v if not v.replace(".", "").isdigit() or V.field_of(V.new(V.design(d).kind, design=d), k).sort == "one" else float(v)
        try:
            sp, said = V.spec.change_said(V.new(V.design(d).kind, design=d, seed=3), **wish)
        except ValueError as e:
            print(name, d, wish, "REFUSED", e)
            continue
        if said:
            print(name, "gave way:", said)
        sp = V.change(sp, paint={"scheme": "one", "c1": S.GREY if grey else V.design_of(sp).colour})
        if truck:
            k, _, more = truck.partition(":")
            t = V.new(V.design(k).kind, design=k, **dict(w.split("=") for w in filter(None, more.split("+"))))
            sp = V.change(t, trailer=V.change(sp, legs="up") if "legs" in sp else sp, paint={"scheme": "one", "c1": S.GREY if grey else V.design_of(sp).colour})
        size = V.design_of(sp).size(sp)
        long, x = size.front - size.rear, (size.front + size.rear) / 2
        if truck:
            row = V.train(sp)
            rear = min(q + V.design_of(z).size(z).rear for z, q in row)
            long, x = size.front - rear, (size.front + rear) / 2
        ob = B.add(scene, sp, (-x, 0, 0), lights=False)
        for o in [ob, *ob.children_recursive]:
            try:
                B.set_level(o, a.level)
            except Exception:                                        # noqa: BLE001 – not a vehicle
                pass
        mid, h = Vector((0, 0, size.height * .47)), size.height
        half = S.SENSOR / S.LENS / 2
        if view.startswith("near:"):
            q = [float(z) for z in view[5:].split(",")]
            back, z, away = q[:3]
            side = q[3] if len(q) > 3 else -1
            aim = Vector((size.front - x - back, .6 * side, z))
            at = aim + Vector((away * .35, side * away, 0))
            at.z = q[4] if len(q) > 4 else z + away * .25
        else:
            turn, up = {"front": (-36, 1.65), "side": (-90, 1.65), "rear": (-146, 1.65), "left": (36, 1.65), "leftrear": (146, 1.65), "below": (-50, .28), "top": (-128, h + .55 * long)}[view or "front"]
            t = math.radians(turn)
            across = long * abs(math.sin(t)) + size.width * abs(math.cos(t))
            deep = (long * abs(math.cos(t)) + size.width * abs(math.sin(t))) / 2
            away = max(across / 2, h / 2 / a.shape * 1.1) * 1.06 / half + deep * .72
            at, aim = Vector((away * math.cos(t), away * math.sin(t), up)), mid
        cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        flat = Vector((at.x, at.y, 0)).normalized()
        sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ flat + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(a.out, f"{name}.jpg")
        bpy.ops.render.render(write_still=True)
        B.remove(scene, ob)
        print(name, d, round(long, 2), size.width, round(size.height, 2), flush=True)


SHOTS = {}
if __name__ == "__main__":
    main()
