"""Count evaluated faces with instancing. Export only this public example's draw list for Workbench."""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path.cwd()))
import fresing_render
from fresing_render.blender import maker_terrain


def group(o):
    if 'fr_uid' in o or 'fr_pattern' in o:
        return "cars"
    if 'fr_vehicle' in o or 'fr_vehicle_part' in o:
        return "truck"
    if 'fr_far_land' in o:
        return "far"
    if 'fr_terrain_water' in o or o.name.startswith('FR Sea'):
        return "sea"
    if 'fr_scatter_layer' in o or o.get('fr_place_source') == 'Seasonal plants':
        return "plants"
    if 'fr_ws_part' in o or 'fr_house' in o.data.attributes:
        return "houses"
    return "ground"


def export(folder, dg):
    shapes, instances, materials, stats = {}, [], {}, Counter()
    seen = set()
    for i in dg.object_instances:
        obj = i.object
        if obj.type != "MESH" or not len(obj.data.polygons) or not i.show_self:
            continue
        owner = (i.parent if i.is_instance else obj).original
        me = obj.data
        k = me.as_pointer()
        g = group(owner)
        tag = tuple(sorted(owner.keys()))
        if tag not in seen:
            print(g, owner.name, tag, owner.get('fr_place_source'), len(me.polygons))
            seen.add(tag)
        if k not in shapes:
            v = np.empty((len(me.vertices), 3), 'f4')
            me.vertices.foreach_get("co", v.ravel())
            f = np.empty((len(me.loop_triangles), 3), 'i4')
            me.loop_triangles.foreach_get("vertices", f.ravel())
            shapes[k] = (v, f)
        materials.setdefault(g, set()).update(m.name for m in me.materials if m)
        stats[g] += len(shapes[k][1])
        instances.append((g, k, [list(r) for r in i.matrix_world], owner.name))
    for g, n in stats.items():
        rows = [r for r in instances if r[0] == g]
        print(g, len(set(r[3] for r in rows)), len(rows), len(set(r[1] for r in rows)), n, len(materials[g]))
    print("total", len(instances), len(shapes), sum(stats.values()), len(set.union(*materials.values())))
    np.savez(folder / "meshes.npz", **{a+str(k): b for k, pair in shapes.items() for a,b in zip('vf',pair)})
    (folder / "draw.json").write_text(json.dumps(instances))


def start(folder):
    fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=str(folder / 'coast.blend'))
    sc = bpy.context.scene
    maker_terrain.current(sc)
    sc.frame_set(1)
    print("objects",len(sc.objects))
    return sc


if __name__ == '__main__':
    folder = Path(sys.argv[1]).resolve()
    scene = start(folder)
    export(folder, bpy.context.evaluated_depsgraph_get())
    fresing_render.unregister()
