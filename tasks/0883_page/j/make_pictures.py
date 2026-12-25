"""The pictures of task 0883j's page: ``python tasks/0883_page/j/make_pictures.py <folder> [name …]`` (the venv's Python, ~10 s a picture; several
names of ``SHOTS`` side by side run faster in two calls). Every truck stands with the app's own materials, at Close-up or Normal."""
from __future__ import annotations

import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))

GREY, RED, BLUE, WHITE, GREEN, YELLOW = "#808080", "RAL 3020", "RAL 5010", "RAL 9010", "RAL 6018", "RAL 1007"


def truck(cab, axles="6x2", **own):
    return {"design": "truck_" + cab, "axles": axles, "crane": "loader", **own}


FLAT = dict(cab="long_round", body="flat", crane_size="m")
# name: (choices, colour, level, (azimuth, height above the ground, distance, aim x from the crane's front, y, z), lens)
SHOTS = {}


def shot(name, choices, colour=RED, level="close", view=(130, 1.75, 16, -2, 0, 1.6), lens=50, low=False):
    SHOTS[name] = (choices, colour, level, view, lens, low)


try:
    from shots import fill                       # (the list, in a file beside this one)
    fill(shot, truck, dict(GREY=GREY, RED=RED, BLUE=BLUE, WHITE=WHITE, GREEN=GREEN, YELLOW=YELLOW))
except ImportError:
    pass


def spec_of(choices: dict, colour: str) -> dict:
    from fresing_render.core import vehicles as V
    own = dict(choices)
    sp = V.change(V.new("truck", design=own.pop("design")), **own)
    for k, v in own.items():                     # what the truck changed by itself is said: a picture shows what its name says
        if sp.get(k) != v:
            print(f"   {k}: asked {v}, is {sp.get(k)}")
    sp["paint"] = {"scheme": "one", "c1": colour}
    return sp


def stand(scene, sp, level):
    """The whole truck as one mesh at a level (the scene itself shows Normal; Close-up has no switch yet)."""
    import bpy
    from fresing_render.blender import vehicles as B
    from fresing_render.core.vehicles import bake, modular, spec as SP, truck_frame as F
    lay = F.FRAME.layout(sp)
    m = modular.joined(lay.pieces(), lay.axle_list(), level, False, F.BUDGET)
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh("truck", a, names, m.lamps)
    ob = bpy.data.objects.new("truck", me)
    scene.collection.objects.link(ob)
    for k, v in B.numbers(sp).items():
        ob[k] = v
    if sp["paint"]["c1"] == GREY:                 # one grey for everything: the shape must do it alone (0885)
        m = bpy.data.materials.get("one grey") or bpy.data.materials.new("one grey")
        b = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.22, .22, .22, 1), .6
        for i in range(len(me.materials)):
            me.materials[i] = m
    ob["fr_v_sg"], ob["fr_v_at"] = (0.0, 0.0, 0.0), (0.0, 0.0, 0.0)
    return ob, lay


def render(folder: str, names: list, width: int = 1200, samples: int = 32) -> None:
    import bpy
    from mathutils import Matrix, Vector
    import fresing_render
    from tools.vehicle_sheet import _stage
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    os.makedirs(folder, exist_ok=True)
    scene = bpy.context.scene
    cam, sun = _stage(scene)
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, round(width * .625), 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 88
    for n in names:
        t = time.time()
        choices, colour, level, (az, height, far, ax, ay, azz), lens, low = SHOTS[n]
        ob, lay = stand(scene, spec_of(choices, colour), level)
        ob.location.x = -lay.crane_x                                   # the crane's front stands at 0
        a = math.radians(az)
        aim = Vector((ax, ay, azz))
        at = Vector((ax + far * math.cos(a), ay + far * math.sin(a), height))
        cam.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
        cam.data.lens = lens
        side = Vector((math.cos(a), math.sin(a), 0))
        sun.matrix_world = (Matrix.Rotation(math.radians(62 if low else 38), 3, "Z") @ side + Vector((0, 0, .42 if low else .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()
        r.filepath = os.path.join(folder, n + ".jpg")
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(ob)
        print(f"{n}: {time.time() - t:.0f} s", flush=True)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2:] or list(SHOTS))
