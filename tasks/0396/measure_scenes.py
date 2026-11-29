"""A – today's sea on the public demo ("Vessel in a wind park", small form as the tests make it) and on the PC check's
stress model (invented substation topside, ~11,000 parts, Draft): playback cost per frame with the sea moving, still,
Simple, and without a sea. bpy module, no window, so "playback" = scene.frame_set averaged (no drawing).

    ~/venv/bin/python tasks/0396/measure_scenes.py demo <made folder>      (tests/demo_made.py <folder> first)
    ~/venv/bin/python tasks/0396/measure_scenes.py stress <work folder>
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

import bpy  # noqa: E402
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import surroundings, world  # noqa: E402


def per_frame(sc, n=48, start=None):
    """The smaller of two passes of n frames (ms a frame)."""
    f0 = sc.frame_start if start is None else start
    best = 1e9
    for _ in range(2):
        sc.frame_set(f0)
        t0 = time.perf_counter()
        for f in range(f0 + 1, f0 + 1 + n):
            sc.frame_set(f)
        best = min(best, (time.perf_counter() - t0) / n * 1000.0)
    return round(best, 2)


def variants(sc, label):
    s = sc.fresing
    rows = []
    sea = [o for o in bpy.data.objects if o.get(surroundings.TAG) == "sea"]
    verts = 0
    if sea:
        dg = bpy.context.evaluated_depsgraph_get()
        me = sea[0].evaluated_get(dg).to_mesh()
        verts = len(me.vertices)
        sea[0].evaluated_get(dg).to_mesh_clear()
    rows.append(dict(case="as made", background=s.background, detail=s.env_detail, sea=s.sea_state,
                     moving=bool(s.sea_moving), vessel=bool(s.vessel.enabled), sea_vertices=verts, frame_ms=per_frame(sc)))
    print(label, rows[-1], flush=True)
    for name, setter in (("moving waves off", lambda: setattr(s, "sea_moving", False)),
                         ("Simple detail", lambda: (setattr(s, "sea_moving", True), setattr(s, "env_detail", "SIMPLE"))),
                         ("plain sky, no sea", lambda: setattr(s, "background", "SKY"))):
        setter()
        world.apply(sc, s)
        bpy.context.view_layer.update()
        rows.append(dict(case=name, frame_ms=per_frame(sc)))
        print(label, rows[-1], flush=True)
    return rows


def demo(folder):
    info = json.load(open(os.path.join(folder, "made.json"), encoding="utf-8"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=info["out"]["path"])
    sc = bpy.context.scene
    parts = sum(1 for o in sc.objects if o.get("fr_kind") == "part")
    rows = variants(sc, "demo")
    common.save("scenes_demo", dict(model="public demo 'Vessel in a wind park', small form (tests/demo_made.py)",
                                    parts=parts, frames=sc.frame_end - sc.frame_start + 1, rows=rows,
                                    note="frame_ms = scene.frame_set averaged over 48 frames, no drawing"))


def stress(work):
    from fresing_render.pccheck import stress as st
    os.makedirs(work, exist_ok=True)
    step = os.path.join(work, "stress_topside.step")
    t0 = time.time()
    if not os.path.isfile(step):
        st.make_model(step)
    made = time.time() - t0
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    from fresing_render.blender import workspaces
    workspaces.use_all(bpy.context.scene)
    t0 = time.time()
    res = bpy.ops.fresing.import_step(filepath=step, quality="draft")
    imp = time.time() - t0
    sc = bpy.context.scene
    s = sc.fresing
    sc.frame_end = 200
    base = per_frame(sc)
    s.background = "SEA"
    s.env_detail = "DETAILED"
    s.sea_state = "ROUGH"
    world.apply(sc, s)
    bpy.context.view_layer.update()
    rows = [dict(case="no sea, import as is", frame_ms=base)] + variants(sc, "stress")
    common.save("scenes_stress", dict(model="PC check stress model (invented topside), Draft", import_result=str(res),
                                      make_s=round(made), import_s=round(imp),
                                      parts=sum(1 for o in sc.objects if o.get("fr_kind") == "part"), rows=rows,
                                      note="frame_ms = scene.frame_set averaged over 48 frames, no drawing; nothing "
                                           "animated in the model, so the frame cost is the scene update + the sea"))


if __name__ == "__main__":
    {"demo": demo, "stress": stress}[sys.argv[1]](sys.argv[2])
