from h import *
from fresing_render.blender import tracks, paths, animation, cameras, tour
sc = fresh("test_tracks.step"); made = tracks.set_up_test_model(sc)
a = sc.fresing.animations[made["animation"]]; sc.camera = cameras.add_camera(sc, "ISO", 35.0, "v")
info = animation.bake(sc, a); print("build warnings", info["warnings"][:2], "frames", sc.frame_start, sc.frame_end)
it = paths.find(sc, tracks.TEST_CABLE); r = it.diameter / 2
pads = [o for o in sc.objects if o.type == "MESH" and any(m.name == "FR track" for m in o.modifiers)]
print("cable Ø", round(it.diameter * 1000, 1), "mm; parts with FR track:", len(pads))
def seg_dist(Q, A, B):
    AB = B - A; t = np.clip(((Q[:, None, :] - A[None]) * AB[None]).sum(2) / np.maximum((AB * AB).sum(1), 1e-12)[None], 0, 1)
    C = A[None] + t[..., None] * AB[None]
    return np.linalg.norm(Q[:, None, :] - C, axis=2).min(1)
worst = (9, 0, ""); 
for f in range(sc.frame_start, sc.frame_end + 1, 10):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    P = np.asarray(paths.shape_now(sc, it), float); A, B = P[:-1], P[1:]
    for o in pads:
        ev = o.evaluated_get(dg)
        from mathutils.bvhtree import BVHTree
        from mathutils import Vector, Matrix
        M = ev.matrix_world; Mi = M.inverted()
        bvh = BVHTree.FromObject(ev, dg)
        Q = np.vstack([A + (B - A) * t for t in np.linspace(0, 1, 6)])
        dmin = 9.0
        for q in Q:
            hit = bvh.find_nearest(Mi @ Vector(q))
            if hit[0] is not None:
                dmin = min(dmin, (M @ hit[0] - Vector(q)).length - r)
        if dmin < worst[0]: worst = (dmin, f, o.name)
print(f"closest pad vertex to the cable's surface over the animation: {worst[0]*1000:.2f} mm (negative = inside the cable) at frame {worst[1]} ({worst[2]})")
print("tour check:", tour._check_tracks(sc))
