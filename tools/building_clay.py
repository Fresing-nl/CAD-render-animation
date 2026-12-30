"""A quick clay picture of a drawn building, every face seen from behind in red (task 1018c) – for whoever draws a piece.

    ~/venv/bin/python tools/building_clay.py <out> '[["row", 3, "nl_thirties", 2, [-3, -8, 1.7], [3, 0, 4], 24]]'
    -> <out>0.png …: kind, number, style, level (0 block, 1 light, 2 full), camera, what it looks at, lens (35), width, height
"""

import sys; sys.path.insert(0,'.')
import bpy, math, mathutils
from fresing_render.core import building_gen as G, building_draw as D
def pic(out,kind,num,style,lv,at,to,lens=35,w=700,h=500):
    bpy.ops.wm.read_homefile(use_empty=True); sc=bpy.context.scene
    b=G.make(kind,num,style=style); b.at=[0,0]; b.turn=0; b.level=0
    d=D.draw(b,lv); q=d.whole()
    import numpy as np
    me=bpy.data.meshes.new('m'); n=len(q.N)
    me.vertices.add(len(q.V)); me.vertices.foreach_set('co',q.V.astype('f').ravel()); me.loops.add(len(q.V)); me.loops.foreach_set('vertex_index',np.arange(len(q.V),dtype='i'))
    me.polygons.add(n); me.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(q.N)[:-1]]).astype('i')); me.update(calc_edges=True)
    cols={'wall':(.7,.45,.35),'roof':(.45,.3,.3),'ridge':(.6,.3,.2),'frame':(.85,.85,.8),'glass':(.15,.2,.3),'sill':(.7,.7,.6),'gutter':(.4,.45,.5),'door':(.2,.4,.25),'shutter':(.2,.45,.3),'plinth':(.5,.5,.5),'dark':(.03,.03,.03),'plant':(.2,.4,.1),'beam':(.3,.2,.12),'panel':(.1,.1,.3),'cloth':(.8,.3,.3),'grid':(.2,.3,.5)}
    mi=[]; names=[]
    for f,c in q.looks:
        if f not in names:
            names.append(f); m=bpy.data.materials.new(f); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
            a=nt.nodes.new('ShaderNodeBsdfDiffuse'); a.inputs[0].default_value=(*cols.get(f,(.6,.6,.6)),1); r=nt.nodes.new('ShaderNodeEmission'); r.inputs[0].default_value=(1,0,0,1)
            g=nt.nodes.new('ShaderNodeNewGeometry'); x=nt.nodes.new('ShaderNodeMixShader'); o=nt.nodes.new('ShaderNodeOutputMaterial')
            (f not in ('plant','cloth')) and nt.links.new(g.outputs['Backfacing'],x.inputs[0]) or x.inputs[0].__setattr__('default_value',0 if f in ('plant','cloth') else .5); nt.links.new(a.outputs[0],x.inputs[1]); nt.links.new(r.outputs[0],x.inputs[2]); nt.links.new(x.outputs[0],o.inputs[0]); me.materials.append(m)
        mi.append(names.index(f))
    me.polygons.foreach_set('material_index',np.asarray(mi,'i')[q.look])
    ob=bpy.data.objects.new('m',me); sc.collection.objects.link(ob)
    wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(.8,.9,1,1)
    s=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); s.data.energy=3; s.rotation_euler=(.8,.2,-.6); sc.collection.objects.link(s)
    c=bpy.data.objects.new('c',bpy.data.cameras.new('c')); c.data.lens=lens; c.data.clip_start=.02; c.location=at; c.rotation_euler=(mathutils.Vector(to)-mathutils.Vector(at)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(c); sc.camera=c
    sc.render.engine='CYCLES'; sc.cycles.samples=4; sc.cycles.use_denoising=True; sc.cycles.max_bounces=2; sc.render.resolution_x,sc.render.resolution_y=w,h; sc.view_settings.view_transform='Standard'; sc.render.filepath=out
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    import json
    for k,a in enumerate(json.loads(sys.argv[2])): pic(f"{sys.argv[1]}{k}.png",*a)
