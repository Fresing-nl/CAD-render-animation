"""Pictures of truck bodies for the owner's OK (task 0883h): each body on a truck that suits it, at Close-up or Normal, in colour or as the
grey picture (one mid-grey for everything, a low sun from the side: tasks/0885, the depth rule).

    ~/venv/bin/python tools/truck_body_sheet.py <list.json> <folder> [--only name,name] [--width 1200] [--samples 24]

The list: [{"name", "sp": {choice: value}, "cab": "long_round", "level": "close", "grey": false, "turn": 142, "colour": "RAL 5010", "aim": [x share, z], "zoom": 1.0}]. ``turn``: degrees
from the nose, + = the right side is seen; about 15 s a picture on 4 cores at the usual size.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
LENS, SENSOR = 50.0, 36.0


def truck(shot: dict) -> dict:
    """The choices of one picture's truck; the body first, so that the frame follows it."""
    from fresing_render.core import vehicles as V
    sp = V.new("truck", design="truck_" + shot.get("cab", "long_round"), dirt=0.0, seed=3)
    want = dict(shot["sp"])
    if "van" in shot:                                                     # (task 0887e: {"van": "chassis"} = its form; every choice at once, the frame settles them)
        sp = V.new("van", design="van_large", dirt=0.0, seed=3, form=shot["van"], **{k: x for k, x in want.items() if not k.startswith("body_")})
        sp = V.change(sp, **{k: x for k, x in want.items() if k.startswith("body_")}) if any(k.startswith("body_") for k in want) else sp
        bad = V.problems(sp)
        if bad:
            raise SystemExit(f"{shot['name']}: {bad[0]}")
        return sp
    sp = V.change(sp, body=want.pop("body"))
    for k in sorted(want, key=lambda k: k != "body_length"):
        sp = V.change(sp, **{k: want[k]})
    bad = V.problems(sp)
    if bad:
        raise SystemExit(f"{shot['name']}: {bad[0]}")
    return sp


def still(scene, sp, level):
    """The truck as one mesh without its lamps' light. (The app does not show Close-up yet, so it is made here.)"""
    import bpy
    from fresing_render.blender import vehicles as B
    from fresing_render.core.vehicles import bake, truck_frame, van_frame
    m = (van_frame if sp["kind"] == "van" else truck_frame).make(sp, level)
    a, names = bake._arrays(m.parts, m, {})
    ob = bpy.data.objects.new("still", B._mesh("still", a, names, bake.clear_of_nose(m)))
    scene.collection.objects.link(ob)
    B._paint(ob, sp, B._library(sp, False))
    return ob


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("list"), p.add_argument("folder")
    p.add_argument("--only", default=""), p.add_argument("--width", type=int, default=1200), p.add_argument("--samples", type=int, default=24)
    o = p.parse_args(argv)
    import bpy
    from mathutils import Matrix, Vector
    import vehicle_sheet
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    B.FOLDER[0] = ""
    scene = bpy.context.scene
    for ob in list(scene.objects):
        bpy.data.objects.remove(ob)
    cam, sun = vehicle_sheet._stage(scene)
    os.makedirs(o.folder, exist_ok=True)
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", o.samples, True
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 86
    grey = bpy.data.materials.new("grey")
    b = next(n for n in grey.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.22, .22, .22, 1), .6
    only = {n for n in o.only.split(",") if n}
    for shot in json.load(open(o.list, encoding="utf-8")):
        if only and shot["name"] not in only:
            continue
        t = time.time()
        sp = V.change(truck(shot), paint={"scheme": "one", "c1": shot.get("colour", "RAL 5010")})
        size = V.design_of(sp).size(sp)
        level = shot.get("level", "close")
        if level != "far":
            ob = still(scene, sp, level)
        else:
            ob = B.add(scene, sp, lights=False)
            B.set_level(ob, "FAR")
        shape = shot.get("shape", .56)
        r.resolution_x, r.resolution_y = o.width, round(o.width * shape)
        a, half = math.radians(shot.get("turn", 142)), SENSOR / LENS / 2
        across, deep = size.length * abs(math.sin(a)) + size.width * abs(math.cos(a)), (size.length * abs(math.cos(a)) + size.width * abs(math.sin(a))) / 2
        away = (max(across / 2, size.height / 2 / shape) * 1.06 / half + deep * .7) / shot.get("zoom", 1.0)
        share, high = shot.get("aim", (.5, size.height * .46))
        aim = Vector((size.front - (size.front - size.rear) * share, 0, high))
        at = Vector((aim.x + away * math.cos(a), -away * math.sin(a), shot.get("eye", 2.2)))
        cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        side = Vector((math.cos(a), -math.sin(a), 0))
        low = shot.get("grey", False)
        way = Matrix.Rotation(math.radians(78 if low else 38), 3, "Z") @ side + Vector((0, 0, .42 if low else .95))
        sun.matrix_world = way.to_track_quat("Z", "Y").to_matrix().to_4x4()
        next(n for n in scene.world.node_tree.nodes if n.bl_idname == "ShaderNodeBackground").inputs[1].default_value = .05 if low else .12
        scene.view_layers[0].material_override = grey if low else None
        r.filepath = os.path.join(o.folder, shot["name"] + ".jpg")
        bpy.ops.render.render(write_still=True)
        for q in [ob, *ob.children_recursive]:
            bpy.data.objects.remove(q)
        print(f"{shot['name']}: {time.time() - t:.0f} s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
