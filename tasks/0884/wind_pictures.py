"""The pictures of task 0884n: wind turbine parts on the road. ``~/venv/bin/python tasks/0884/wind_pictures.py <out folder> [--width 1400] [--samples 24] [shot ...]``

A shot = the vehicles, where they stand, where the camera stands and looks. All in one light, the camera at eye height unless it says otherwise.
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
GREY = "#808080"


def shots():
    """{name: {"cars": [(kind, choices, x, y, turn)], "eye", "aim", "lens", "shape", "grey"}}; x = its foremost point, forward."""
    flat = ("semi_wind", {"design": "semi_wind_flat"})
    dollies = ("semi_wind", {"design": "semi_wind_dollies"})
    lifter = ("semi_wind", {"design": "semi_wind_lifter"})
    tower = ("semi_wind", {"design": "semi_wind_tower"})
    out = {}
    for n, car, long in (("flat", flat, 66), ("dollies", dollies, 78), ("lifter", lifter, 82), ("tower", tower, 48)):
        out[n + "-side"] = {"cars": [(*car, 0, 0, 0)], "side": 1.0, "shape": .20 if n != "lifter" else .24}
        out[n + "-front"] = {"cars": [(*car, 0, 0, 0)], "eye": (16, -13, 2.2), "aim": (-7, 0, 2.2), "lens": 35, "shape": .56}
    out["flat-root"] = {"cars": [(*flat, 0, 0, 0)], "eye": (-2, -8.5, 2.4), "aim": (-6.0, 0, 2.0), "lens": 35, "shape": .62}
    out["flat-bogie"] = {"cars": [(*flat, 0, 0, 0)], "eye": (-60, -9, 2.4), "aim": (-51.5, 0, 1.6), "lens": 40, "shape": .62}
    out["flat-under"] = {"cars": [(*flat, 0, 0, 0)], "eye": (-31, -5, 1.0), "aim": (-24, 0, 1.0), "lens": 30, "shape": .62}
    out["dollies-root"] = {"cars": [(*dollies, 0, 0, 0)], "eye": (4.5, -7, 2.5), "aim": (-2.8, 0, 2.2), "lens": 35, "shape": .62}
    out["dollies-tip"] = {"cars": [(*dollies, 0, 0, 0)], "eye": (-67, -7.5, 2.6), "aim": (-58, 0, 1.7), "lens": 35, "shape": .62}
    out["lifter-root"] = {"cars": [(*lifter, 0, 0, 0)], "eye": (-4, -9.5, 3.2), "aim": (-8.6, 0, 2.6), "lens": 35, "shape": .62}
    for deg in (30, 60):
        up = ("semi_wind", {"design": "semi_wind_lifter", "body_raise": deg})
        out[f"lifter-{deg}"] = {"cars": [(*up, 0, 0, 0)], "eye": (18, -70, 1.7), "aim": (-32, 0, 14 if deg < 45 else 26), "lens": 30, "shape": .75}
    out["lifter-raised-close"] = {"cars": [("semi_wind", {"design": "semi_wind_lifter", "body_raise": 45, "body_turn": 40}, 0, 0, 0)], "eye": (-15, -9.5, 3.2), "aim": (-8.6, 0, 2.6), "lens": 30, "shape": .62}
    out["tower-front-close"] = {"cars": [(*tower, 0, 0, 0)], "eye": (3.5, -8, 2.6), "aim": (-5.5, 0, 2.1), "lens": 35, "shape": .62}
    out["tower-rear-close"] = {"cars": [(*tower, 0, 0, 0)], "eye": (-46, -8.5, 2.8), "aim": (-37.5, 0, 2.1), "lens": 33, "shape": .62}
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--width", type=int, default=1400)
    p.add_argument("--samples", type=int, default=24)
    p.add_argument("--grey", action="store_true")
    p.add_argument("--list", action="store_true")
    p.add_argument("only", nargs="*")
    a = p.parse_args()
    S = shots()
    if a.list:
        print("\n".join(S))
        return
    import bpy
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from mathutils import Matrix, Vector
    import fresing_render
    import vehicle_sheet
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    fresing_render.register()
    B.FOLDER[0] = ""
    scene = bpy.context.scene
    cam, sun = vehicle_sheet._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", a.samples, True
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    os.makedirs(a.out, exist_ok=True)
    for name in a.only or S:
        t, s = time.time(), S[name]
        obs, sizes = [], []
        for kind, choices, x, y, turn in s["cars"]:
            choices = dict(choices)
            sp = V.new(kind, **{"design": choices.pop("design"), "dirt": 0.0}) if "design" in choices else V.new(kind, dirt=0.0)
            sp = V.change(sp, **choices) if choices else sp
            grey = s.get("grey") or a.grey
            if "paint" not in choices:
                sp = V.change(sp, paint={"scheme": "one", "c1": GREY if grey else V.design_of(sp).colour})
            q = V.design_of(sp).size(sp)
            x -= q.front                                              # (x = its foremost point)
            ob = B.add(scene, sp, (x, y, 0), **({"heading": turn} if turn else {}), lights=False)
            B.set_level(ob, s.get("level", "NEAR"))
            obs.append(ob)
            sizes.append((x + q.rear, x + q.front, y, q.height))
        if grey:
            m = bpy.data.materials.new("grey")
            m.use_nodes = True
            b = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.30, .30, .30, 1), .75
            scene.view_layers[0].material_override = m
        shape = s.get("shape", .56)
        r.resolution_x, r.resolution_y = a.width, round(a.width * shape)
        lens = s.get("lens", 50)
        if "side" in s:
            x0, x1 = min(q[0] for q in sizes), max(q[1] for q in sizes)
            lens = 85
            away = (x1 - x0) / 2 * 1.04 / (18 / lens)
            aim = Vector(((x0 + x1) / 2, 0, max(q[3] for q in sizes) * .46))
            eye = Vector((aim.x, -away * s["side"], aim.z * 1.02 + .4))
        else:
            eye, aim = Vector(s["eye"]), Vector(s["aim"])
        cam.data.lens = lens
        cam.matrix_world = Matrix.Translation(eye) @ (eye - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        side = Vector((eye.x - aim.x, eye.y - aim.y, 0)).normalized()
        low = .28 if grey else .95                                    # the grey picture: a low sun from the side
        sun.matrix_world = (Matrix.Rotation(math.radians(62 if grey else 38), 3, "Z") @ side + Vector((0, 0, low))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(a.out, name + ".jpg")
        bpy.ops.render.render(write_still=True)
        for ob in obs:
            B.remove(scene, ob)
        scene.view_layers[0].material_override = None
        print(name, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    main()
