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


def lanes(W):
    """A day's parts for one turbine, parked in five lanes."""
    row, out, lane, x = W.day(), [], 0, None
    units = []
    for q in row:                                                     # (truck and trailer stay together)
        units[-1].append(q) if q.role == "trailer" else units.append([q])
    units = [u for u in units if u[0].role == "truck"]
    ends = [0.0] * 5
    for u in units:
        k = max(range(5), key=lambda i: ends[i])
        front, rear = u[0].x + W.SP.design_of(u[0].spec).size(u[0].spec).front, min(q.x + W.SP.design_of(q.spec).size(q.spec).rear for q in u)
        out += [W.Placed(q.spec, q.x - front + ends[k], q.name, q.role, 11.0 * k) for q in u]
        ends[k] -= front - rear + 6
    return out


def shots():
    """{name: {"cars": [(kind, choices, x = its foremost point, y, turn)] or "row": what ``wind_convoy`` gives, "eye", "aim", "lens", "shape", "grey"}}."""
    import bpy  # noqa: F401  (Blender first: the app reads mathutils)
    from fresing_render.core.vehicles import wind_convoy as W

    def one(design, **choices):
        return [("semi_wind", {"design": design, **choices}, 0, 0, 0)]
    alone = {"escorts": (0, 0)}
    out = {}
    for n, job, shape in (("flat", "blade", .17), ("dollies", "blade_dollies", .17), ("lifter", "blade_lifter", .17), ("tower", "tower", .19), ("foot", "tower_foot", .22), ("nacelle", "nacelle", .36), ("hub", "hub", .32)):
        out[n + "-side"] = {"row": lambda job=job: W.transport(job, **alone), "side": 1.0, "shape": shape}
        out[n + "-front"] = {"row": lambda job=job: W.transport(job, **alone), "eye": (7, -15.5, 3.2), "aim": (-11.5, 0, 2.4), "lens": 32, "shape": .56}
    for n in (40, 62, 85):
        out[f"length-{n}"] = {"row": lambda n=n: W.transport("blade", load_length=n, **alone), "span": 97.0, "shape": .085}
    out["flat-root"] = {"cars": one("semi_wind_flat"), "eye": (-2, -8.5, 2.4), "aim": (-6.0, 0, 2.0), "lens": 35, "shape": .62}
    out["flat-under"] = {"cars": one("semi_wind_flat"), "eye": (-31, -5, 1.0), "aim": (-24, 0, 1.0), "lens": 30, "shape": .62}
    out["dollies-root"] = {"cars": one("semi_wind_dollies"), "eye": (4.5, -7, 2.5), "aim": (-3.4, 0, 2.2), "lens": 35, "shape": .62}
    out["dollies-tip"] = {"cars": one("semi_wind_dollies"), "eye": (-67, -7.5, 2.6), "aim": (-58, 0, 1.7), "lens": 35, "shape": .62}
    out["lifter-root"] = {"cars": one("semi_wind_lifter"), "eye": (-4, -9.5, 3.2), "aim": (-8.8, 0, 2.6), "lens": 35, "shape": .62}
    for deg, high in ((0, 6), (30, 17), (60, 30)):
        out[f"lifter-{deg}"] = {"row": lambda deg=deg: W.transport("blade_lifter", body_raise=float(deg), **alone), "eye": (16, -92, 1.7), "aim": (-34, 0, 31), "lens": 34, "shape": .84}
    out["lifter-raised-close"] = {"cars": one("semi_wind_lifter", body_raise=45.0, body_turn=40.0), "eye": (-15.5, -9.5, 3.2), "aim": (-9.2, 0, 2.6), "lens": 30, "shape": .62}
    out["tower-front-close"] = {"cars": one("semi_wind_tower"), "eye": (3.5, -8, 2.6), "aim": (-5.8, 0, 2.1), "lens": 35, "shape": .62}
    out["tower-rear-close"] = {"cars": one("semi_wind_tower"), "eye": (-47, -8.5, 2.8), "aim": (-38.0, 0, 2.1), "lens": 33, "shape": .62}
    for n, load in (("generator", "generator"), ("transformer", "transformer"), ("ring", "foundation_ring"), ("counterweights", "counterweights"), ("boom", "boom_part")):
        out[n] = {"row": lambda load=load: W.transport(load, **alone), "eye": (-6, -13.5, 3.2), "aim": (-12.5, 0, 1.6), "lens": 32, "shape": .56}
    out["convoy"] = {"row": lambda: W.transport("blade_dollies"), "eye": (62, -21, 4.2), "aim": (-40, 2.0, 2.0), "lens": 85, "shape": .42}
    out["convoy-above"] = {"row": lambda: W.transport("blade_dollies"), "eye": (8, -62, 40), "aim": (-78, 6, 0), "lens": 38, "shape": .42}
    out["day"] = {"row": lambda: lanes(W), "eye": (44, -42, 42), "aim": (-48, 18, 0), "lens": 34, "shape": .52}
    out["grey-flat"] = {"cars": one("semi_wind_flat"), "eye": (4, -8, 2.2), "aim": (-6.5, 0, 1.8), "lens": 32, "shape": .56, "grey": True}
    out["grey-lifter"] = {"cars": one("semi_wind_lifter", body_raise=30.0), "eye": (-1, -11, 3.0), "aim": (-8.6, 0, 2.6), "lens": 32, "shape": .56, "grey": True}
    out["grey-tower"] = {"cars": one("semi_wind_tower"), "eye": (4, -8, 2.4), "aim": (-5.8, 0, 2.0), "lens": 32, "shape": .56, "grey": True}
    out["grey-nacelle"] = {"cars": one("semi_wind_nacelle"), "eye": (6, -12, 2.6), "aim": (-8.0, 0, 2.6), "lens": 32, "shape": .56, "grey": True}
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
    scene.objects["floor"].scale = (10, 10, 1)                        # (seen from above, its edge stays out of the picture)
    cam.data.clip_end = 9000
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", a.samples, True
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 90
    os.makedirs(a.out, exist_ok=True)
    for name in a.only or S:
        t, s = time.time(), S[name]
        obs, sizes = [], []
        for q in s["row"]() if "row" in s else ():
            sp = V.change(q.spec, dirt=0.0)
            obs.append(B.add(scene, sp, (q.x, q.y, 0), lights=False))
            B.set_level(obs[-1], s.get("level", "NEAR"))
            z = V.design_of(sp).size(sp)
            sizes.append((q.x + z.rear, q.x + z.front, q.y, z.height))
        for kind, choices, x, y, turn in s.get("cars", ()):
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
        grey = s.get("grey") or a.grey
        if grey:
            m = bpy.data.materials.new("grey")
            m.use_nodes = True
            b = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.30, .30, .30, 1), .75
            scene.view_layers[0].material_override = m
            for o in scene.objects:                                   # (a lamp's glow is a see-through shape: grey it would be a lump)
                if "lamp glow" in o.name:
                    o.hide_render = True
        shape = s.get("shape", .56)
        r.resolution_x, r.resolution_y = a.width, round(a.width * shape)
        lens = s.get("lens", 50)
        if "side" in s or "span" in s:
            x0, x1 = min(q[0] for q in sizes), max(q[1] for q in sizes)
            x0 = x1 - s["span"] if "span" in s else x0                # (the same scale for each)
            lens = 85
            away = (x1 - x0) / 2 * 1.04 / (18 / lens)
            aim = Vector(((x0 + x1) / 2, 0, max(q[3] for q in sizes) * .46))
            eye = Vector((aim.x, -away, aim.z * 1.02 + .4))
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
