"""A – today's sea (task 0109) measured on an invented 124 m x 28 m hull: build time, mesh and node sizes, the cost per
frame (frame_set, whole scene) with and without the moving sea, and a Cycles / EEVEE render. bpy module, no window.

    ~/venv/bin/python tasks/0396/measure_today.py [--render]
"""
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

import bpy  # noqa: E402
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import surroundings, world  # noqa: E402

RENDER = "--render" in sys.argv


def hull_mesh(name, L=124.0, B=28.0, depth=10.0):
    me = bpy.data.meshes.new(name)
    x0, x1, y, z = -L / 2, L / 2, B / 2, depth
    v = [(x0, 0, 0), (x0 + 18, -y, 0), (x1, -y, 0), (x1, y, 0), (x0 + 18, y, 0),
         (x0 - 4, 0, z), (x0 + 18, -y, z), (x1, -y, z), (x1, y, z), (x0 + 18, y, z)]
    f = [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
    me.from_pydata(v, [], f)
    me.update()
    return me


def scene_with_hull():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    root = bpy.data.objects.new("Invented vessel", None)
    sc.collection.objects.link(root)
    root["fr_root"] = True
    root["fr_kind"] = "assembly"
    ob = bpy.data.objects.new("Hull", hull_mesh("Hull"))
    sc.collection.objects.link(ob)
    ob.parent = root
    ob["fr_kind"] = "part"
    ob["fr_uid"] = "hull"
    ob.location.z = -6.0
    deck = bpy.data.objects.new("Deckhouse", hull_mesh("Deckhouse", 20, 22, 14))
    sc.collection.objects.link(deck)
    deck.parent = root
    deck["fr_kind"] = "part"
    deck["fr_uid"] = "house"
    deck.location = (-35, 0, 4)
    bpy.context.view_layer.update()
    sc.fresing.background = "SEA"
    sc.fresing.water_level = 0.0
    sc.render.fps = 24
    return sc


def nodes_of(ob):
    out = {}
    for m in ob.modifiers:
        if m.type == "NODES" and m.node_group:
            out["gn_nodes"] = len(m.node_group.nodes)
    if ob.active_material and ob.active_material.node_tree:
        out["material_nodes"] = len(ob.active_material.node_tree.nodes)
    return out


def per_frame(sc, n=40):
    sc.frame_set(1)
    t0 = time.perf_counter()
    for f in range(2, 2 + n):
        sc.frame_set(f)
    return (time.perf_counter() - t0) / n * 1000.0


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    rows = []
    for detail in ("SIMPLE", "DETAILED"):
        for state in ("CALM", "ROUGH"):
            for vm in (False, True):
                sc = scene_with_hull()
                s = sc.fresing
                s.env_detail = detail
                s.sea_state = state
                s.vessel.enabled = vm
                t0 = time.perf_counter()
                world.apply(sc, s)
                bpy.context.view_layer.update()
                build = time.perf_counter() - t0
                sea = [o for o in bpy.data.objects if o.get(surroundings.TAG) == "sea"][0]
                ms = per_frame(sc)
                s.sea_moving = False
                world.apply(sc, s)
                ms_still = per_frame(sc)
                sea = [o for o in bpy.data.objects if o.get(surroundings.TAG) == "sea"][0]
                dg = bpy.context.evaluated_depsgraph_get()
                ev = sea.evaluated_get(dg).to_mesh()
                verts = len(ev.vertices)
                sea.evaluated_get(dg).to_mesh_clear()
                row = dict(detail=detail, state=state, vessel_motion=vm, build_s=round(build, 2),
                           sea_vertices=verts, frame_ms=round(ms, 2), frame_ms_still=round(ms_still, 2),
                           waves=len(surroundings._waves(state, ())), **nodes_of(sea))
                s.sea_moving = True
                world.apply(sc, s)
                if RENDER and vm is False:
                    row.update(render(sc, f"today_{detail.lower()}_{state.lower()}"))
                print(row, flush=True)
                rows.append(row)
    common.save("today", dict(model="invented box hull 124 x 28 m + deckhouse (no CAD), Blender 5.2.3 bpy module",
                              rows=rows, note="frame_ms = scene.frame_set averaged over 40 frames, whole scene; "
                                              "frame_ms_still = the same with Moving waves off"))


def camera(sc):
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    from mathutils import Vector
    eye, at = Vector((-150.0, -170.0, 28.0)), Vector((0.0, 0.0, 2.0))
    cam.location = eye
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (at - eye).to_track_quat("-Z", "Y")
    cam.data.lens = 35
    sc.camera = cam
    return cam


def render(sc, name):
    camera(sc)
    sc.frame_set(48)
    out = {}
    r = sc.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = 960, 540, 100
    r.image_settings.file_format = "JPEG"
    for eng in ("CYCLES", "BLENDER_EEVEE"):
        try:
            r.engine = eng
            if eng == "CYCLES":
                sc.cycles.device = "CPU"
                sc.cycles.samples = 32
                sc.cycles.use_denoising = True
            r.filepath = os.path.join(common.RESULTS, "..", "renders", f"{name}_{eng.lower()}.jpg")
            t0 = time.perf_counter()
            bpy.ops.render.render(write_still=True)
            out[f"render_{eng.lower()}_s"] = round(time.perf_counter() - t0, 1)
        except Exception as e:  # EEVEE needs a GL context
            out[f"render_{eng.lower()}_s"] = f"failed: {str(e)[:80]}"
    r.engine = "CYCLES"
    return out


if __name__ == "__main__":
    main()
