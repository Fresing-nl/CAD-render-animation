"""Reproduce the 5.2 evaluated triangles on an older Workbench window. Run with blender -p 0 0 3840 2160."""
from collections import defaultdict
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Vector

bpy.context.preferences.view.show_splash = False
sys.path.insert(0, str(Path.cwd()))
sys.path.append(str(Path.home() / "venv/lib/python3.13/site-packages"))
folder = Path(sys.argv[sys.argv.index('--')+1])


def build(sc):
    from fresing_render.blender import vehicle_pieces
    archive = np.load(folder / 'meshes.npz')
    mesh = {}
    owners = defaultdict(list)
    for group, k, mat, name in json.loads((folder / 'draw.json').read_text()):
        if k not in mesh:
            me = bpy.data.meshes.new(group)
            v, f = archive['v'+str(k)], archive['f'+str(k)]
            me.vertices.add(len(v))
            me.vertices.foreach_set('co', v.ravel())
            me.loops.add(f.size)
            me.loops.foreach_set('vertex_index', f.ravel())
            me.polygons.add(len(f))
            me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype='i4'))
            me.update()
            mesh[k] = me
        if name.startswith('FR Sea'):
            group = 'sea'
        owners[group,name].append((k, Matrix(mat)))
    for (group,name), rows in owners.items():
        coll = bpy.data.collections.get(group)
        if coll is None:
            coll = bpy.data.collections.new(group)
            sc.collection.children.link(coll)
        if len(rows) == 1:
            k, m = rows[0]
            ob = bpy.data.objects.new(name, mesh[k])
            ob.matrix_world = m
        else:
            source = bpy.data.collections.new("Source")
            ids = {}
            locs, scales, rotations, indices = [], [], [], []
            for k, m in rows:
                if k not in ids:
                    ids[k] = len(ids)
                    source.objects.link(bpy.data.objects.new(f"shape {ids[k]:03}", mesh[k]))
                indices.append(ids[k])
                loc, rot, scale = m.decompose()
                locs.append(loc)
                scales.append(scale)
                rotations.append(rot.to_euler())
            me = bpy.data.meshes.new(name)
            me.from_pydata(locs, [], [])
            for attr, a in [('turn', scales), ('lean', rotations)]:
                me.attributes.new(attr,'FLOAT_VECTOR','POINT').data.foreach_set('vector',np.array(a,'f4').ravel())
            me.attributes.new('idx','INT','POINT').data.foreach_set('value',np.array(indices,'i4'))
            ob = bpy.data.objects.new(name,me)
            mod = ob.modifiers.new("Instances", "NODES")
            mod.node_group = vehicle_pieces.node_group()
            mod['Socket_1'] = source
        coll.objects.link(ob)
        if group == 'cars' and len(rows)>1:
            ob["fr_pattern"] = 'car'
        elif group == 'truck':
            ob['fr_vehicle'] = 'truck'
        elif name == 'FR place Seasonal plants':
            ob['fr_place_source'] = 'Seasonal plants'
        elif group == 'houses':
            ob['fr_ws_part'] = name
        elif name.startswith('FR terrain'):
            ob['fr_terrain_tile'] = [0,0]
        elif name.startswith('FR piece'):
            ob['fr_extra'] = name
        ob.color = {'ground':(.27,.34,.19,1), 'sea':(.09,.27,.39,1), 'houses':(.76,.64,.50,1),
                    'cars':(.34,.38,.48,1), 'truck':(.77,.31,.05,1), 'far':(.36,.43,.32,1),
                    'plants':(.08,.26,.09,1)}[group]
    sc['fr_real_made'] = 'example'


def run():
    sc = bpy.context.scene
    if not sc.get("fr_real_made"):
        bpy.data.batch_remove(list(sc.objects))
        build(sc)
        bpy.ops.wm.save_as_mainfile(filepath=str(folder / 'window.blend'))
    area = next(a for a in bpy.context.screen.areas if a.type=='VIEW_3D')
    space = area.spaces.active
    space.clip_end = 20000
    space.shading.color_type = "OBJECT"
    space.lens = 50
    region = next(r for r in area.regions if r.type=='WINDOW')
    rv = space.region_3d
    rv.view_distance = 1000
    rv.view_location = (0,30,30)
    direction = Vector((0,730,-350))
    rv.view_rotation = direction.to_track_quat('-Z','Y')
    print("SIZE", bpy.context.window.width,bpy.context.window.height,region.width,region.height,flush=True)
    dg = bpy.context.evaluated_depsgraph_get()
    print("DRAWS",sum(1 for i in dg.object_instances if i.object.type=='MESH' and len(i.object.data.polygons)), flush=True)
    def draw(dx):
        rv.view_rotation = Vector((dx,730,-350)).to_track_quat('-Z','Y')
        start = time.perf_counter()
        bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=1)
        return round(1000*(time.perf_counter()-start))
    def shot(name):
        subprocess.run(["import","-window","root","-crop",f"{region.width}x{region.height}+{region.x}+{2160-region.y-region.height}",
                        "-resize","1100x","-quality","82",str(folder / (name+".jpg"))], check=True)
    if "reduced" in sys.argv:
        from fresing_render.blender import view_level
        for choice in ('sharp', 'balanced', 'smooth'):
            rv.view_rotation = direction.to_track_quat('-Z','Y')
            rv.update()
            eyes = [(rv.view_matrix.copy(), region.width * abs(rv.window_matrix[0][0])*.5, True)]
            if choice != 'sharp':
                for o in sc.objects:
                    view_level.set_detail(o, o.evaluated_get(dg), bpy.context.view_layer, eyes,
                                          {'car':4.85}, choice == 'smooth')
            draw(0)
            shot(choice)
            times = [draw(dx) for dx in (-10,0,10)]
            print("TIME",choice,times,statistics.median(times),flush=True)
            print("BOXES",sum(o.evaluated_get(dg).display_type == "BOUNDS" for o in sc.objects), flush=True)
        return
    draw(0)
    for kind in ('all','ground','plants','cars','truck','houses','far','sea','overlays','all'):
        if kind == 'overlays':
            space.overlay.show_overlays = False
            space.show_gizmo = False
        elif kind != 'all':
            bpy.data.collections[kind].hide_viewport = True
        draw(0)
        if kind == 'all':
            shot(kind)
        times = [draw(dx) for dx in (-10,0,10)]
        print("TIME",kind,times,statistics.median(times),flush=True)
        if kind == 'overlays':
            space.overlay.show_overlays = True
            space.show_gizmo = True
        elif kind != 'all':
            bpy.data.collections[kind].hide_viewport = False


def main():
    try:
        run()
    except Exception:
        traceback.print_exc()
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(main,first_interval=.1)
