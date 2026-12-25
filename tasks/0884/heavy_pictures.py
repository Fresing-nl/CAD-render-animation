"""The pictures of task 0884g: heavy and long trailers. ``~/venv/bin/python tasks/0884/heavy_pictures.py <out folder> [--width 1400] [--samples 16] [--part 1/2] [shot ...]``

A shot = a start with its choices, alone or behind a truck, and where the camera stands. ``--part k/n`` = every n-th shot from the k-th: run the parts side by side.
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
STARTS = ("semi_low_wells", "semi_low_wheels", "semi_low_neck", "semi_low_jeep", "semi_low_digger", "semi_long_three", "semi_long_dolly", "semi_long_beam", "semi_long_pipes", "semi_heavy_rows",
          "semi_heavy_line", "semi_heavy_vessel", "semi_heavy_spacer", "semi_heavy_girders", "semi_heavy_jeep", "trailer_drum_big", "trailer_drum_small", "semi_drum_three", "semi_drum_beam")


def truck_for(V, SP, trailer):
    """A truck that suits it: a tractor with three or four axles, or one with a flat bed in front of a drawbar."""
    semi = SP.trait(trailer, "hitch")[0] == "fifth_wheel"
    why = None
    for body, axles in (("tractor", "6x4"), ("tractor", "8x4_tractor"), ("flat", "8x4")) if semi else (("flat", "8x4"),):
        t = SP.new("truck", design="truck_long_round", dirt=0.0)
        t = SP.change(t, body=body, axles=axles, permit="yes", roof=["beacons"], front=["boards_front"], **({"rear": ["lamps", "drawbar"]} if body == "flat" else {"behind": []}))
        t = SP.change(t, paint=trailer["paint"])
        try:
            out, _said = SP.change_said(t, trailer=trailer)
        except ValueError as e:
            why = e
            continue
        if out["axles"] == axles and out["trailer"].get("design") == trailer.get("design"):
            return out
    raise why or ValueError("no truck")


def shots() -> dict:
    out = {}
    for i in STARTS:
        out[i + "-truck"] = {"start": i, "truck": True, "side": 1}
        out[i + "-corner"] = {"start": i, "truck": True, "corner": 1}
        out[i + "-alone"] = {"start": i, "corner": 1, "rear": i not in ("semi_heavy_jeep",)}
    for n, pull in enumerate((0.0, 13.0, 27.0)):
        out[f"length-{n}"] = {"start": "semi_long_three", "choices": {"load": "none", "pull": pull}, "span": 42.5, "shape": .10}
    for n in (6, 12, 20):
        out[f"lines-{n}"] = {"start": "semi_heavy_rows", "choices": {"load": "none", "axles": n}, "span": 36.0, "shape": .10}
    out["jeep-train"] = {"start": "semi_heavy_jeep", "behind": "semi_low_neck", "truck": True, "side": 1}
    out["under-long"] = {"start": "semi_long_three", "choices": {"load": "none", "pull": 13.0}, "eye": (-14.5, -4.4, .70), "aim": (-20.0, .3, .80), "lens": 28, "shape": .56}
    out["under-rows"] = {"start": "semi_heavy_rows", "choices": {"load": "none"}, "eye": (-1.5, -4.4, .50), "aim": (-7.0, 0, .6), "lens": 30, "shape": .56}
    out["ramps"] = {"start": "semi_low_wells", "open": ("ramps", "ramp_rams", "ramp_ends"), "corner": 1, "rear": True}
    out["arms-down"] = {"start": "trailer_drum_big", "open": ("drum_arms",), "corner": 1, "rear": True}
    out["old-rows"] = {"start": "semi_heavy_line", "choices": {"load": "none", "frame_build": "old"}, "corner": 1, "rear": True}
    for i in ("semi_low_wells", "semi_heavy_girders", "trailer_drum_big", "semi_long_three"):
        out["grey-" + i] = {"start": i, "corner": 1, "grey": True, "rear": i.startswith("trailer")}
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("out")
    p.add_argument("--width", type=int, default=1400)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--part", default="1/1")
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
    from fresing_render.core.vehicles import spec as SP
    fresing_render.register()
    B.FOLDER[0] = ""
    scene = bpy.context.scene
    cam, sun = vehicle_sheet._stage(scene)
    scene.objects["floor"].scale = (10, 10, 1)
    cam.data.clip_end = 9000
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", a.samples, True
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    os.makedirs(a.out, exist_ok=True)
    k, n = (int(q) for q in a.part.split("/"))
    for name in (a.only or list(S))[k - 1::n]:
        t, s = time.time(), S[name]
        d = V.design(s["start"])
        sp = V.new(d.kind, design=d.id, dirt=0.0)
        if s.get("choices"):
            sp = V.change(sp, **s["choices"])
        sp = V.change(sp, paint={"scheme": "one", "c1": GREY if s.get("grey") else d.colour})
        if s.get("behind"):
            sp = V.change(sp, trailer=V.new(V.design(s["behind"]).kind, design=s["behind"], dirt=0.0, paint=sp["paint"]))
        row = SP.train(truck_for(V, SP, sp) if s.get("truck") else sp)
        obs, x0, x1, high = [], 1e9, -1e9, 0.0
        for q, x in row:
            q = {f: w for f, w in q.items() if f != "trailer"}
            obs.append(B.add(scene, q, (x, 0, 0), lights=False, **({"parts": True} if s.get("open") else {})))
            B.set_level(obs[-1], s.get("level", "NEAR"))
            z = V.design_of(q).size(q)
            x0, x1, high = min(x0, x + z.rear), max(x1, x + z.front), max(high, z.height)
        for node in s.get("open", ()):                                # (turned to the end of its hinge)
            d = B.meta_of(B._library(sp, True))["doors"][node]
            ob = next(o for o in [obs[-1], *obs[-1].children_recursive] if o.get(B.PART) == node)
            turn = math.radians(d["far"]) if d["how"] != "slide" else 0.0
            ob.rotation_euler = {"y": (0.0, -turn, 0.0), "x": (turn, 0.0, 0.0)}.get(d["how"], (0.0, 0.0, turn))
        if s.get("grey"):
            m = bpy.data.materials.new("grey")
            m.use_nodes = True
            b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.30, .30, .30, 1), .75
            scene.view_layers[0].material_override = m
            for o in scene.objects:
                if "lamp glow" in o.name:
                    o.hide_render = True
        long, mid, lens, shape = x1 - x0, (x0 + x1) / 2, s.get("lens", 36), s.get("shape", .46)
        if "side" in s or "span" in s:
            x0 = x1 - s["span"] if "span" in s else x0                # (the same scale for each)
            lens, away = 85, (x1 - x0) / 2 * 1.04 / (18 / 85)
            shape = s.get("shape", max(.12, min(.5, (high + .8) / (x1 - x0))))
            aim = Vector(((x0 + x1) / 2, 0, high * .46))
            eye = Vector((aim.x, -away, aim.z * 1.02 + .4))
        elif "corner" in s:
            long = max(long, 3.7 * high)                              # (a tall one stays inside the picture)
            far = -1 if s.get("rear") else 1
            end = x0 if far < 0 else x1
            eye = Vector((end + far * (long * .16 + 3.2), -long * .33 - 3.5, 2.4 + long * .08))
            aim = Vector((mid + far * long * (.12 if long < 45 else .20), 0, high * (.28 if long > 3.8 * high else .42)))
        else:
            eye, aim = Vector(s["eye"]) + Vector((x1, 0, 0)), Vector(s["aim"]) + Vector((x1, 0, 0))   # (x from its foremost point)
        r.resolution_x, r.resolution_y = a.width, round(a.width * shape)
        cam.data.lens = lens
        cam.matrix_world = Matrix.Translation(eye) @ (eye - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        flat = Vector((eye.x - aim.x, eye.y - aim.y, 0)).normalized()
        low = .28 if s.get("grey") else .95                           # the grey picture: a low sun from the side
        sun.matrix_world = (Matrix.Rotation(math.radians(62 if s.get("grey") else 38), 3, "Z") @ flat + Vector((0, 0, low))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(a.out, name + ".jpg")
        bpy.ops.render.render(write_still=True)
        for ob in obs:
            B.remove(scene, ob)
        scene.view_layers[0].material_override = None
        print(name, round(time.time() - t), "s", flush=True)


if __name__ == "__main__":
    main()
