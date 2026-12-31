"""Reproduce the views with the project's bpy Python. Run from each checkout with an output folder argument."""
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path.cwd()
sys.path[:0] = [str(root), str(root / "tests"), str(root / "tools")]
from fresing_render.blender import maker_extras as ME, maker_roads as MR
from fresing_render.core import place_far as F, terrain as T, roads as R
import test_place_extras as P
import test_place_far_break as far

out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
wanted = sys.argv[2:]
palette = np.array([[.15,.235,.056], [.28,.24,.185], [.46,.33,.2], [.085,.081,.077],
                    [.36,.34,.31], [.19,.18,.16], [.117,.072,.036], [.9,.9,.9]])


def mesh(name, co, faces, colors):
    me = bpy.data.meshes.new(name)
    me.from_pydata(co.tolist(), [], faces)
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    attr = me.color_attributes.new(name="Ground", type='FLOAT_COLOR', domain='POINT')
    attr.data.foreach_set("color", np.column_stack([colors, np.ones(len(co))]).astype('f').ravel())
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    col = tree.nodes.new("ShaderNodeVertexColor")
    col.layer_name = "Ground"
    bsdf = tree.nodes.get("Principled BSDF")
    tree.links.new(col.outputs[0], bsdf.inputs[0])
    bsdf.inputs["Roughness"].default_value = .18 if name == 'Water' else .83
    me.materials.append(mat)
    return ob


def start():
    global scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.cycles.samples = 5
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 3
    scene.render.resolution_x, scene.render.resolution_y = 760, 474
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.color = (.54,.69,.9)
    bpy.ops.object.light_add(type='SUN')
    sun = bpy.context.object
    sun.rotation_euler = (.68, -.63, -.32)
    sun.data.energy = 3.6
    sun.data.angle = .095
    sun.data.color = (1,.89,.73)
    bpy.ops.object.camera_add()
    scene.camera = bpy.context.object
    scene.camera.data.clip_end = 50000


def view(name, eye, high, target, lens=33):
    for suffix, pos in (("eye", eye), ("10m", high)):
        camera = scene.camera
        camera.location = pos
        camera.data.lens = lens
        camera.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath = str(out / f"{name}-{suffix}.jpg")
        bpy.ops.render.render(write_still=True)


def ground(t, show_gravel=False):
    x,y = t.grid(t.whole())
    a = np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
    w = x.shape[1]
    colors = t.shares.reshape(T.SLOTS, -1).T @ palette
    ob = mesh("Ground", np.stack([x,y,t.h],-1).reshape(-1,3), np.column_stack([a,a+1,a+w+1,a+w]).tolist(), colors)
    if show_gravel:
        # Keep the small stones visible in the close-up. The weight is the actual gravel slot.
        weight = ob.data.attributes.new("Gravel", "FLOAT", "POINT")
        weight.data.foreach_set("value", t.shares[1].astype("f").ravel())
        tree = ob.data.materials[0].node_tree
        attr = tree.nodes.new("ShaderNodeAttribute")
        attr.attribute_name = "Gravel"
        texture = tree.nodes.new("ShaderNodeTexVoronoi")
        texture.inputs["Scale"].default_value = 47
        pos = tree.nodes.new("ShaderNodeNewGeometry")
        tree.links.new(pos.outputs["Position"], texture.inputs["Vector"])
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (.035,.03,.021,1)
        ramp.color_ramp.elements[1].color = (.81,.78,.74,1)
        tree.links.new(texture.outputs["Color"], ramp.inputs[0])
        mix = tree.nodes.new("ShaderNodeMixRGB")
        tree.links.new(attr.outputs["Fac"], mix.inputs[0])
        tree.links.new(next(n for n in tree.nodes if n.type == "VERTEX_COLOR").outputs[0], mix.inputs[1])
        tree.links.new(ramp.outputs[0], mix.inputs[2])
        tree.links.new(mix.outputs[0], tree.nodes.get("Principled BSDF").inputs[0])


def place(draw, h=None):
    start()
    ready = P.work(draw,h)
    t = ready.place.terrain
    print('Pieces',[(s.id,s.points[:2],getattr(s,'top',None)) for s in P.X.pieces(t)],flush=True)
    ground(t, draw is yard)
    coll = scene.collection
    for road in R.roads(t):
        if road.id in ready.ribbons:
            ob = MR._new_ribbon(coll,road,MR.materials())
            MR._write_one(ob,t,road,[],ready.ribbons[road.id])
    for key, s in ready.pieces.items():
        ME.new_object(coll,t,t.stamp(key),s)
    return t


def basin(m):
    m.area([(-100,20),(100,20),(100,80),(-100,80)],natural="water",name="Basin")
    m.way([(-70,20),(70,20)],man_made="quay")
    m.way([(8,21),(8,46)],man_made="jetty",width=3)


def yard(m):
    m.area([(-30,-25),(45,-25),(45,0),(-30,0)],landuse="industrial",surface="concrete")
    m.way([(-14,8),(20,8)],barrier="retaining_wall",height=1.2)


def want(name):
    return not wanted or name in wanted


if want("bridge") or want("bank"):
    t = place(P.over)
    if want("bridge"):
        view("bridge",(-2,-36,6.8),(-5,-41,15.0),(0,-28,5.25),37)
    # Illuminate the underside from the lower road for both bank views.
    bpy.ops.object.light_add(type="AREA", location=(4, -17, 3.5))
    light = bpy.context.object
    light.data.energy = 1150
    light.data.size = 7
    light.rotation_euler = (Vector((0,-28,3)) - light.location).to_track_quat('-Z','Y').to_euler()
    view("bank",(7,-18,1.65),(13,-19,10),(0,-28,3.35),35)
if want("tunnel"):
    t = place(P.tunnel,P.hill)
    z = t.stamp("tunnel mouth 1").levels[-1]
    view("tunnel",(-72,-2,z+2.35),(-76,-7,z+10),(-59,0,z+1.35),31)
if want("quay"):
    t = place(basin)
    z = t.stamp("quay 1").level
    mesh("Water",np.array([[-100,20,z],[100,20,z],[100,80,z],[-100,80,z]]),[(0,1,2,3)],np.tile([.025,.11,.14],(4,1)))
    view("quay",(77,26,z+1.65),(80,29,z+10),(69,20,z+.4))
    view("jetty",(4,26,z+1.65),(1,29,z+10),(8,20,z+.55))
if want("yard"):
    t = place(yard,lambda x,y: 2.3*np.clip((y-7)/2,0,1))
    view("wall",(-18,4,1.65),(-19,1,10),(-12,8,1.3))
    view("yard",(-2,2.4,1.65),(-4,4,10),(0,.85,0),45)
if want("edge"):
    start()
    t = T.Terrain.new(128,128,1)
    x,y = t.grid(t.whole())
    t.base[:] = .4*np.sin(x*.23) + .065*(y-64)
    t.paint[0] = (abs(x)>3)
    t.paint[1] = (abs(x)<=3)
    t.refresh_all()
    ground(t)
    b = F.Border.of(t,palette)
    land = F.work_out(far.Land(lambda x,y: x*0),b)
    g = land.ground
    rgba = F.edge_colours(b,g.u[:land.edge],g.u,g.d)
    color = rgba[:,:3]*rgba[:,3:] + palette[0]*(1-rgba[:,3:])
    mesh("Far",np.column_stack([g.xy,g.z]),[f[f>=0].tolist() for f in g.face],color)
    view("edge",(7,55,1.45),(9,53,10),(0,65,.2),34)
