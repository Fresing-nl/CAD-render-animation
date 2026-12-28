"""Whether anything passes through anything in the built film of a truck crane (task 0897b, a helper, no test): the drawn shapes of the crane, the things, their
slings' rings and what stands round, read from Blender's own frames. The app's clash check compares a machine's parts; a truck crane and a prop have none."""
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from crane_hits import joined
from fresing_render.blender import loader_crane as LC

FOLDED = {frozenset(("fold_barrel", "column")), frozenset(("fold_barrel", "lift_barrel")), frozenset(("fold_barrel", "lift_rod"))}      # (as the folded crane is drawn since task 0883j)


def _tree(dg, ob, sink=0.0):
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    if me is None or not me.polygons:
        ev.to_mesh_clear()
        return None
    me.calc_loop_triangles()
    P, T = np.empty(3 * len(me.vertices), "f4"), np.empty(3 * len(me.loop_triangles), "i4")
    me.vertices.foreach_get("co", P)
    me.loop_triangles.foreach_get("vertices", T)
    M = np.array(ob.matrix_world)
    P = P.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3] + (0, 0, sink)
    ev.to_mesh_clear()
    return P.min(0), P.max(0), BVHTree.FromPolygons(P.tolist(), T.reshape(-1, 3).tolist())


def rows(scene, a, step=40) -> list:
    """[(frame, one, other)] of everything that passes through something."""
    lifts = [b for b in LC.steps_of(a) if b.crane_job == "LIFT"]
    root = scene.objects[lifts[0].crane_truck]
    things = {b.crane_thing for b in lifts}
    round_ = [o for o in scene.objects if o.get("fr_prop") in ("wall", "slab") and o.type == "MESH"]
    out = []
    for f in range(1, scene.frame_end + 1, step):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        got = {("crane", n): _tree(dg, o) for n, o in LC.pieces_of(root).items() if not n.lower().startswith(("hose", "hoses"))}
        got |= {("thing", n): _tree(dg, scene.objects[n], .004) for n in things}
        got |= {("round", o.name): _tree(dg, o) for o in round_}
        its = [(k, v) for k, v in got.items() if v is not None]
        for i, (p, A) in enumerate(its):
            for q, B in its[i + 1:]:
                if p[0] == q[0] == "round" or (A[0] > B[1]).any() or (B[0] > A[1]).any():
                    continue
                if p[0] == q[0] == "crane" and (joined(p[1], q[1]) or frozenset((p[1], q[1])) in FOLDED):
                    continue
                if A[2].overlap(B[2]):
                    out.append((f, p[1], q[1]))
    return out
