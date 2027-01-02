"""Fresh process per choice. PYTHONPATH=.:tests python tasks/1052/b/measure.py square|circle|river|legacy"""
import hashlib
import resource
import sys
import time

import bpy
import numpy as np

import fresing_render
from fresing_render.blender import make_place as mp
from fresing_render.core import geo, mapdata, place_store, real_place


def town():
    loc = geo.Local(51, 4)

    def coordinates(points):
        return np.column_stack(loc.ll(*np.array(points).T))

    things = [mapdata.Thing("w1", "river", "river", {"waterway":"river", "width":"12"},
                            coordinates([(-240,0), (0,0), (240,0)]), (1,2,3))]
    for y in range(-171, 172, 18):
        for x in range(-171, 172, 18):
            if abs(y) < 15:
                continue
            ring = coordinates(np.array([(-6,-5),(6,-5),(6,5),(-6,5)]) + [x,y])
            things.append(mapdata.Thing(f"w{10+len(things)}", "building", "house", {"building":"house"}, rings=[ring]))
    return real_place.make(mapdata.MapData(things), 51, 4, 384, step=1.)


def digest(scene):
    h = hashlib.sha256()
    count = 0
    for ob in sorted(scene.objects, key=lambda ob: ob.name):
        if ob.type != "MESH":
            continue
        me = ob.data
        count += 1
        for seq, key, width, dtype in ((me.vertices,"co",3,np.float32), (me.loops,"vertex_index",1,np.int32),
                                       (me.polygons,"loop_start",1,np.int32)):
            a = np.empty(width*len(seq), dtype)
            seq.foreach_get(key, a)
            h.update(len(a).to_bytes(8, "little"))
            h.update(a.tobytes())
    return count, h.hexdigest()


def peak():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)


def run(choice):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    sc = bpy.context.scene
    if choice == "legacy":
        from test_make_place import make
        np.random.seed(0)
        make()
        print(choice, *digest(sc), flush=True)
    else:
        from fresing_render.core.place_shape import Shape
        shape = dict(square=Shape.square(384), circle=Shape("CIRCLE", radius=192),
                     river=Shape("LINES", ((-192,-43),(192,-43),(192,43),(-192,43))))[choice]
        sc.fresing.maker["place_shape"] = shape.to_json()
        baseline = peak()
        start = time.perf_counter()
        cpu = time.process_time()
        result = mp.make_now(sc, town, place_store.Square.of(51,4,384))
        bpy.context.view_layer.update()
        print(choice, shape.area_m2(), result["counts"]["buildings"], round(time.perf_counter()-start,2),
              baseline, peak(), len(sc.objects), round(time.process_time()-cpu,2), flush=True)
    fresing_render.unregister()


if __name__ == "__main__":
    run(sys.argv[1])
