"""Render the still and two animation frames as lossless images with the same seed."""
import sys
from pathlib import Path
from bench import bpy, start, group
from fresing_render.blender import pattern

folder = Path(sys.argv[1]).resolve()
scene = start(folder)
scene.view_settings.exposure = 0
scene.world.use_nodes = True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value = (.78,.85,1,1)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 4
sun.rotation_euler = (.63, .3, .15)
scene.collection.objects.link(sun)
dg = bpy.context.evaluated_depsgraph_get()
if len(sys.argv) > 2:
    from fresing_render.blender import view_level
    import time
    from collections import Counter
    types, tris = Counter(), Counter()
    patterns = {p.key: max(p.size) for p in scene.fresing.patterns}
    start_time = time.monotonic()
    eyes = [(scene.camera.matrix_world.inverted(), 2203., True)]
    for ob in scene.objects:
        ev = ob.evaluated_get(dg)
        if view_level.set_detail(ob, ev, bpy.context.view_layer, eyes, patterns, sys.argv[2] == "smooth"):
            types[group(ob)] += 1
    print("changed",types,time.monotonic()-start_time)
    assert types["truck"] == 1 and types["cars"] == 108 and types["houses"] > 0
    solid = blocks = 0
    for i in dg.object_instances:
        if i.object.type != "MESH" or not len(i.object.data.polygons) or not i.show_self:
            continue
        ev = i.parent if i.is_instance else i.object
        if ev.display_type == 'BOUNDS':
            blocks += 1
        else:
            solid += 1
            tris[group(ev.original)] += len(i.object.data.loop_triangles)
    print("solid",solid,"bounds",blocks,"triangles",sum(tris.values()),tris)
    view_level.moving(scene, 4)
    bpy.app.handlers.render_pre.append(view_level.reset)
for ob in [pattern.light_objects(scene)[-1],
           next(o for o in scene.objects if o.get('fr_ws_part','').startswith('roof'))]:
    from mathutils import Vector
    centre = ob.matrix_world @ (sum((Vector(x) for x in ob.bound_box), Vector()) / 8)
    hit = pattern.cast(scene, dg, (centre.x, centre.y, 350), (0,0,-1))
    print("pick", ob.name, centre[:], hit[4], hit[1], ob.evaluated_get(dg).display_type)
    assert hit[4] == ob
scene.render.filepath = str(folder / (("after" if len(sys.argv)>2 else "before") + ".png"))
bpy.ops.render.render(write_still=True)
scene.render.filepath = scene.render.filepath[:-4] + "-film-"
bpy.ops.render.render(animation=True)
