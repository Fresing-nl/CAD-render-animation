"""Probe the evaluated joins in double precision. PYTHONPATH=.:tests python tasks/1052/b/seam.py"""
import bpy
import numpy as np

import fresing_render
from fresing_render.blender import ground_view, maker_terrain as mt, place_outline
from fresing_render.core.place_outline import ring
from edges import mp, mapdata, real_place, terrain, Q
from test_place_outline import CIRCLE, INLET, HAND, RIVER


def probes(shape):
    p = ring(shape)
    samples, offsets = [], []
    for a, b in zip(p, np.roll(p, -1, axis=0)):
        length = np.linalg.norm(b-a)
        n = int(np.ceil(length*8))
        samples.extend(a + np.outer((np.arange(n)+.4)/n, b-a))
        offsets.extend([np.array([a[1]-b[1], b[0]-a[0]]) * (.0002/length)] * n)
    return np.array(samples), np.array(offsets)


def surface(obs):
    dg = bpy.context.evaluated_depsgraph_get()
    chunks = []
    for ob in obs:
        mesh = ob.evaluated_get(dg).data
        if not len(mesh.polygons):
            continue
        v = np.empty((len(mesh.vertices),3), np.float32)
        mesh.vertices.foreach_get("co", v.ravel())
        w = np.array(ob.matrix_world, float)
        tri = np.empty((len(mesh.loop_triangles),3), np.int32)
        mesh.loop_triangles.foreach_get("vertices", tri.ravel())
        chunks.append((v.astype(float) @ w[:3,:3].T + w[:3,3])[tri])
    return np.vstack(chunks)


def cross(a, b):
    return a[:,0]*b[:,1] - a[:,1]*b[:,0]


def cell(p):
    # This fixture has a 1 m grid. Every triangle belongs to a single cell.
    return np.floor(p[:,:2]).astype(int) @ [1,512]


def check(triangles, samples, offsets):
    a,b,c = triangles.transpose(1,0,2)
    area = np.abs(cross(b-a, c-a)).sum()*.5
    assert abs(area - 256**2) < .01, area
    cells = cell(triangles.mean(axis=1))
    order = cells.argsort()
    points = np.vstack((samples+offsets, samples-offsets))
    start = np.searchsorted(cells[order], cell(points))
    stop = np.searchsorted(cells[order], cell(points), side="right")
    count = stop - start
    which = np.repeat(np.arange(len(points)), count)
    idx = np.arange(len(which)) + (stop - np.cumsum(count))[which]
    faces = triangles[order[idx]]
    a,b,c = faces[:,:,:2].transpose(1,0,2) - points[which]
    weights = np.stack((cross(b,c), cross(c,a), cross(a,b)), axis=1)
    total = weights.sum(axis=1)
    keep = (total > 1e-14) & (weights.min(axis=1) >= -1e-12)
    z = np.full(len(points), np.nan)
    z[which[keep]] = (faces[keep,:,2] * weights[keep]).sum(axis=1) / total[keep]
    assert np.isfinite(z).all(), points[~np.isfinite(z)][:5]
    hits = np.bincount(which[weights.min(axis=1)>1e-12], minlength=len(points))
    assert hits.max() <= 1, points[hits>1][:5]
    dz = abs(np.subtract(*np.split(z, 2)))
    print(len(samples), "pairs, area error", area-256**2, "m², maximum difference", dz.max()*1000, "mm", flush=True)


def run():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    sc = bpy.context.scene
    t = terrain.Terrain.new(200,200,1.)
    x,y = t.grid(t.whole())
    z = x*.24+y*.17+4*np.sin(y*.25)*np.cos(x*.25)
    for shape,label in zip((CIRCLE,INLET,HAND,RIVER), ("Circle","Seven","Hand","River")):
        sc.fresing.maker["place_shape"] = shape.to_json()
        mp.make_now(sc, lambda: real_place.make(mapdata.MapData(),51,4,200,ground=z), Q, approved=mp._stamp(sc))
        far = bpy.data.collections.new("Outside")
        sc.collection.children.link(far)
        place_outline.extend(sc,far)
        obs = [*mt.tiles(sc), *far.objects]
        for mode in ("viewport", "render"):
            if mode == "render":
                for ob in obs:
                    if mod := ob.modifiers.get(ground_view.MOD):
                        mod.show_viewport = False
            print(label, mode, end=" ", flush=True)
            check(surface(obs), *probes(shape))
        bpy.data.batch_remove(list(far.objects))
        bpy.data.collections.remove(far)
    fresing_render.unregister()


if __name__ == "__main__":
    run()
