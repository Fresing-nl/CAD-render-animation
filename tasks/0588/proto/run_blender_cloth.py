"""Task 0588: the same strap and box with Blender 5.2.3's own cloth (bpy module, one process, CPU).
The load row is pinned and moved by a hook (the same swing and pull as EndDriver), the first row pinned in place.
    ~/venv/bin/python run_blender_cloth.py <case> [quality=10]
"""
import json, os, sys, time
import numpy as np
import bpy
from mathutils import Matrix
from scene import Scene
from measure import judge

cases = {
    "blender_driven_sharp_2t": dict(edge_r=0.002, load=2000.0, driven=True),
    "blender_driven_round_2t": dict(edge_r=0.015, load=2000.0, driven=True),
    "blender_driven_sharp_slack": dict(edge_r=0.002, load=0.0, driven=True),
    "blender_driven_sharp_2t_slant30": dict(edge_r=0.002, load=2000.0, driven=True, slant_deg=30.0),
}
opts = dict(quality=10, tension=1000, cq=2)
args = [a for a in sys.argv[1:] if "=" not in a]
for a in sys.argv[1:]:
    if "=" in a:
        k, v = a.split("="); opts[k] = int(v)

res = {}
for name in args or list(cases):
    sc = Scene(**cases[name])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scn = bpy.context.scene
    scn.render.fps = sc.fps
    frames = int(sc.fps * sc.seconds)
    scn.frame_start, scn.frame_end = 1, frames + 1
    # the box: a cube with its edges rounded by a bevel (as the distance field's rounded box)
    hx, hy, hz = sc.box_half
    me = bpy.data.meshes.new("box")
    V = np.array([[sx * hx, sy * hy, sz * hz] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(V.tolist(), [], F)
    box = bpy.data.objects.new("box", me)
    scn.collection.objects.link(box)
    box.location = tuple(sc.box_centre())
    if sc.edge_r > 0:
        bv = box.modifiers.new("bevel", "BEVEL"); bv.width = sc.edge_r; bv.segments = 8
    box.modifiers.new("coll", "COLLISION")
    box.collision.thickness_outer = 0.001
    box.collision.cloth_friction = sc.mu * 10      # Blender's 0 .. 80 scale (5 = default)
    # the strap
    P, tris, m, pinned, (nu, nv) = sc.grid()
    sm = bpy.data.meshes.new("strap")
    sm.from_pydata(P.tolist(), [], tris.tolist())
    strap = bpy.data.objects.new("strap", sm)
    scn.collection.objects.link(strap)
    idx = np.arange(nu * nv).reshape(nu, nv)
    vg = strap.vertex_groups.new(name="pin")
    vg.add(idx[0].tolist(), 1.0, "REPLACE"); vg.add(idx[-1].tolist(), 1.0, "REPLACE")
    hg = strap.vertex_groups.new(name="end")
    hg.add(idx[-1].tolist(), 1.0, "REPLACE")
    # the hook: an empty at the edge line, turned about y, then moved along the face
    em = bpy.data.objects.new("drive", None); scn.collection.objects.link(em)
    hook = strap.modifiers.new("hook", "HOOK"); hook.object = em; hook.vertex_group = "end"
    hook.matrix_inverse = Matrix.Identity(4)
    drv = sc.driver(P[idx[-1]])
    a = np.radians(sc.slant_deg)
    for f in range(frames + 1):
        t = f / sc.fps
        # same as EndDriver.at: the turn about the edge (y axis through the origin), then the pull
        s = min(1.0, t); ang = (0.5 - 0.5 * np.cos(np.pi * s)) * 0.5 * np.pi
        if t > 1.0:
            drv.pulled = min(drv.target, drv.pulled + drv.speed / sc.fps)
        M = Matrix.Translation(tuple(drv.pulled * drv.d)) @ Matrix.Rotation(ang, 4, "Y")
        em.matrix_world = M
        em.keyframe_insert("location", frame=f + 1); em.keyframe_insert("rotation_euler", frame=f + 1)
    cl = strap.modifiers.new("cloth", "CLOTH")
    st = cl.settings
    st.quality = opts["quality"]
    st.mass = sc.lin_mass * sc.length / (nu * nv)          # per vertex (Blender's cloth: one mass for all)
    st.tension_stiffness = st.compression_stiffness = float(opts["tension"])
    st.shear_stiffness = 50.0
    st.bending_stiffness = 0.05
    st.vertex_group_mass = "pin"
    st.pin_stiffness = 1.0
    st.use_internal_springs = False
    cs = cl.collision_settings
    cs.distance_min = sc.h
    cs.use_self_collision = False
    cs.collision_quality = opts["cq"]
    cl.point_cache.frame_start, cl.point_cache.frame_end = 1, frames + 1
    t0 = time.perf_counter()
    for f in range(1, frames + 2):
        scn.frame_set(f)
    wall = time.perf_counter() - t0
    dg = bpy.context.evaluated_depsgraph_get()
    ev = strap.evaluated_get(dg)
    x = np.array([(strap.matrix_world @ v.co)[:] for v in ev.data.vertices])
    r = judge(sc, x, tris, (nu, nv))
    r.update(options=opts, points=len(x), triangles=len(tris), frames=frames, wall_s=round(wall, 2),
             frames_per_s=round(frames / wall, 2), pulled_mm=round(drv.pulled * 1000, 1))
    res[name] = r
    np.savez_compressed(f"out_{name}.npz", x=x, tris=tris, shape=(nu, nv))
    print(name, json.dumps(r), flush=True)
