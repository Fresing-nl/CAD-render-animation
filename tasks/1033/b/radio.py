"""Study only. Run in an empty working directory with Blender 5.2 bpy and numpy.
Pass 'before' with the extracted 1017s root on PYTHONPATH to draw the original.
"""
import math as m
from pathlib import Path
import sys
import time
import bpy
from mathutils import Vector
from skill.camera import match

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
start = time.perf_counter()
cam, errors = match(s, (602,600),
    [(x,y,z) for y,z in [(0,.04),(0,0),(.125,.04)] for x in (-.075,.075)],
    [(26,121),(354,123),(31,203),(349,205),(66,46),(322,49)],
    (.05,-.36,.17,1.15,0,0), 52, True)
print("camera seconds", time.perf_counter()-start)
from math import sin,cos,pi
import numpy as np
from mathutils import Matrix

light_mesh = "light" in sys.argv

def link(name,data,at):
    ob = bpy.data.objects.new(name,data)
    s.collection.objects.link(ob)
    ob.location = Vector(at)*.001
    return ob

def material(name,rgb,rough=.4,metal=0,grain=False,glow=0):
    mat = bpy.data.materials.new(name)
    nodes = mat.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb,1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    if glow:
        shader.inputs["Emission Color"].default_value = (*rgb,1)
        shader.inputs["Emission Strength"].default_value = glow
    if grain:
        tex = nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = 2400
        coord = nodes.new("ShaderNodeTexCoord")
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = .00007
        bump.inputs["Strength"].default_value = .45
        for a,b in [(coord.outputs["Object"],tex.inputs[0]),(tex.outputs[0],bump.inputs["Height"]),
                    (bump.outputs[0],shader.inputs["Normal"])]:
            mat.node_tree.links.new(a,b)
    return mat

shell = material("graphite",(.024,.027,.032),.39,0,True)
key = material("buttons",(.013,.015,.019),.26)
lid = material("coat",(.028,.031,.034),.51,.27,True)
dark = material("opening",(.002,.002,.003),.85)
grip = material("grip",(.012,.012,.014),.47,0,True)
silver = material("metal",(.41,.44,.47),.24,.92)
ink = material("print",(.71,.69,.62),.51)
amber = material("amber",(1,.23,.025),.24,0,1.9)
glass = material("display",(.035,.016,.009),.16)
cable = material("PVC",(.012,.013,.017),.28)
rot = pi/2

def obj(name,mat,v,f,at=(0,0,0),radius=0,tilt=0):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(np.asarray(v)*.001,[],f)
    ob = link(name,mesh,at)
    ob.rotation_euler.x = tilt
    mesh.materials.append(mat)
    if radius:
        mod = ob.modifiers.new("edge",'BEVEL')
        mod.width,mod.segments,mod.harden_normals = radius*.001,(1 if name=="knurl" else 2) if light_mesh else 3,True
        ob.modifiers.new("planes",'WEIGHTED_NORMAL')
    return ob

def box(name,mat,x,y,z,w,d,h,r=0):
    return obj(name,mat,[(a*w/2,b*d/2,c*h/2) for c in (-1,1)
               for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]],
               [(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],
               (x,y,z),r)

def disk(mat,x,y,z,r,h,bev=0,tilt=rot,n=32,name="dial"):
    if light_mesh and name in ("speaker","port"):
        return obj(name,mat,[(r*cos(a*pi/4),r*sin(a*pi/4),h/2) for a in range(8)],
                   [tuple(range(8))],(x,y,z),0,tilt)
    if light_mesh and n==32:
        n = 20
    v = [(r*cos(a*2*pi/n),r*sin(a*2*pi/n),zz) for zz in (-h/2,h/2) for a in range(n)]
    return obj(name,mat,v,[tuple(reversed(range(n))),tuple(range(n,n*2))]+
               [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],(x,y,z),bev,tilt)

def label(text,x,y,z,size,mat=ink):
    data = bpy.data.curves.new("legend",'FONT')
    data.body,data.size,data.align_x,data.align_y = text,size*.001,'CENTER','CENTER'
    data.materials.append(mat)
    link("legend",data,(x,y,z)).rotation_euler.x = rot

def case():
    box("chassis",shell,0,63,20,149,123,39,1)
    box("lid",lid,0,67,39,150,116,2,.75)
    for x in (-74.6,74.6):
        box("return",lid,x,67,27,1,116,23,.4)
        for y in (22,111):
            screw = disk(silver,x*1.01,y,21,2.4,.85,.25,0)
            screw.rotation_euler.y = rot
    box("parting",dark,0,9,20,149,1,39, .35)
    box("surround",shell,0,4.4,20,150,8.8,40,1.65)
    box("inset",dark,-28,-.05,20,90,.32,35,.12)
    box("panel",shell,-28,-.31,20,89,.35,34,.15)
    for i in range(18):
        for j in range(10):
            disk(dark,21+i*2.85,-.06,8+j*2.85,1.01,.18,0,rot,10,"speaker")
    for x in (-31,-11,7):
        z = 13
        disk(dark,x,-.6,z,8.3,.65,.25)
        disk(silver,x,-1.25,z,7.3,1,.28)
        disk(grip,x,-7,z,6.6,11.8,.72)
        disk(key,x,-13,z,5.9,1.2,.38)
        for i in range(26):
            a = i*2*pi/26
            rib=box("knurl",key,x+6.53*sin(a),-7,z+6.53*cos(a),.77,9.3,.58,.21)
            rib.rotation_euler.y = a
        box("index",ink,x,-13.65,17.4,.52,.15,2.2)
    for x,word in [(-31,"VOL"),(-11,"SQ"),(7,"CH")]:
        label(word,x,-.52,23,2.65)
    for x,word in [(-66,"NB"),(-55,"PA"),(-44,"AM"),(-33,"DIM")]:
        label(word,x,-.52,34,2.25)
        box("recess",dark,x,-.65,29,9,.6,5,.25)
        box("button",key,x,-2,29,7.7,3.8,4,.65)
        box("dot",amber if x==-44 else grip,x,-4,29,2.4,.18,.7)
    box("gasket",dark,-6,-.65,30,37,.9,11,.4)
    box("window",glass,-6,-1.16,30,35,.45,9,.2)
    label("19",3,-1.42,30,10,amber)
    for i in range(9):
        box("meter",amber if i < 6 else grip,-21+i*1.8,-1.42,29,1.1,.15,2+.25*i)
    label("RF",-19,-1.42,32.4,1.8)
    label("MIC",-62,-.52,22,2.6)
    for y,r,h,mat in [(-1,8,1.2,dark),(-3,7,3,silver),(-8,6.6,8,silver),
                      (-13,5.5,4,silver),(-17,4.4,5,grip)]:
        disk(mat,-62,y,12,r,h,.36)
    for i in range(28):
        a = i*pi/14
        disk(silver,-62+6.6*cos(a),-8,12+6.6*sin(a),.32,6,0,rot,6)
    for i in range(5):
        disk(grip,-62,-20-i*1.5,12,4-.31*i,1.3,.22)

def handset():
    existing = set(s.objects)
    # Each ring runs around the cross-section of the grip. Broader at the head.
    rings = [(-51,10,7,15),(-50,16,12,15),(-47,19,14,15),(-40,20,15,15),
             (-21,22,16,16),(-6,26,17,17),(14,30,19,19),(28,29,19,19),
             (39,26,18,19),(46,21,15,19),(50,14,10,19),(51,7,5,19)]
    def power(x):
        return m.copysign(abs(x)**.68,x)
    n = 40
    v = [(w*power(cos(a)),y,z+h*power(sin(a))) for y,w,h,z in rings
         for a in np.arange(n)*2*pi/n]
    end = len(v)-n
    f = [(i*n+j,(i+1)*n+j,(i+1)*n+(j+1)%n,i*n+(j+1)%n)
         for i in range(len(rings)-1) for j in range(n)]
    ob = obj("grip shell",shell,v,f+[tuple(range(n)),tuple(reversed(range(end,end+n)))])
    for p in ob.data.polygons:
        p.use_smooth = True
    sub = ob.modifiers.new("blend","SUBSURF")
    sub.levels = sub.render_levels = 1 if light_mesh else 2
    for side in (-1,1):
        path("split",dark,[(side*w,y,z) for y,w,h,z in rings],.43,True)
    box("PTT seat",dark,-24,-8,17,9,39,19,4)
    box("PTT",grip,-28,-9,17,7,35,16,3.2)
    for y in range(-19,3,3):
        box("key ribs",key,-31.5,y,17,.75,1,11,.33)
    disk(dark,0,20,36.3,21,3.4,.9,0,64)
    disk(key,0,20,37.7,20.6,2.2,1,0,64)
    for j in range(-5,6):
        for i in range(-5,6):
            if i*i+j*j<=30:
                disk(dark,i*3.1,20+j*3.1,38.82,1,.12,0,0,10,"port")
    for i in range(4):
        box("thumb",grip,0,-13-i*4,33.2-i*.43,18-2*i,1.7,1.6,.68)
    disk(key,0,-51,15,8.4,5,1.1)
    disk(grip,0,-57,15,5.5,11,.9)
    for i in range(6):
        disk(grip,0,-62-2*i,15,5.2-i*.43,1.7,.37)
    transform = Matrix.Translation(Vector((.107,-.039,0))) @ Matrix.Rotation(-.395,4,'Z')
    bpy.context.view_layer.update()
    for part in set(s.objects)-existing:
        part.matrix_world = transform @ part.matrix_world

def path(name,mat,pts,r,smooth=False):
    data = bpy.data.curves.new(name,"CURVE")
    data.dimensions,data.bevel_depth,data.bevel_resolution = "3D",r*.001,1 if light_mesh else 2
    data.resolution_u = 6
    spline = data.splines.new("BEZIER" if smooth else "POLY")
    if smooth:
        spline.bezier_points.add(len(pts)-1)
        for point,p in zip(spline.bezier_points,pts):
            point.co = Vector(p)*.001
            point.handle_left_type = point.handle_right_type = "AUTO"
    else:
        spline.points.add(len(pts)-1)
        for point,p in zip(spline.points,pts):
            point.co = (*[x*.001 for x in p],1)
    data.materials.append(mat)
    link(name,data,(0,0,0))

def cord():
    from mathutils.geometry import interpolate_bezier
    knots = [(-11,-98),(-46,-129),(-32,-187),(34,-218),(87,-222),
             (107,-185),(65,-154)]
    line = []
    for i in range(len(knots)-1):
        a,b = map(Vector,knots[i:i+2])
        t = (b-Vector(knots[max(0,i-1)]))*.17
        u = (Vector(knots[min(len(knots)-1,i+2)])-a)*.17
        line.extend(interpolate_bezier(a,a+t,b-u,b,120)[1:])
    xy = np.array(line)
    length = np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
    turns = int(length[-1]/5.25)
    d = np.linspace(0,length[-1],(12 if light_mesh else 18)*turns+1)
    px,py = [np.interp(d,length,q) for q in xy.T]
    a = np.arctan2(np.gradient(py),np.gradient(px))
    p = d*turns*2*pi/length[-1]
    amp = 6.7*np.clip(np.minimum(d,length[-1]-d)/10,0,1)
    path("coil",cable,list(zip(px-amp*np.sin(a)*np.sin(p),py+amp*np.cos(a)*np.sin(p),9+amp*np.cos(p))),2.15)
    path("lead",cable,[(-62,-25,12),(-61,-37,9),(-32,-63,4),(-10,-88,7),(-11,-98,9)],2.15,True)
    path("lead",cable,[(80,-103,15),(69,-132,6),(62,-151,8),(65,-154,9)],2.15,True)
def original():
    from fresing_render.blender import vehicles as B
    from fresing_render.core.vehicles import bake,cab_things,kit,paint,spec
    from fresing_render.core.vehicles.cab_things_list._draw import Drawing
    d = Drawing("cab_ocean")
    cab_things.catalogue()["radio"].draw(d)
    a,names = bake._arrays(d.parts,kit.Model(d.parts),{})
    a["lamp"][:] = 0
    ob = link("original",B._mesh("Sample",a,names,[]),(-32,60.5,0))
    ob.rotation_euler.z = rot
    truck = spec.new("truck", design="truck_long_round", quality="full")
    for k,v in paint.numbers(paint.worn("washed",truck)).items():
        ob["fr_v_"+k] = v

def aim(ob,at):
    ob.rotation_euler = (Vector(at)-ob.location).to_track_quat("-Z","Y").to_euler()

def render(name,samples=8):
    s.cycles.samples = samples
    s.render.filepath = str(Path.cwd()/(name+".png"))
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    print(name, "seconds",round(time.perf_counter()-t,3),Path(name+".png").stat().st_size)

before = "before" in sys.argv
start = time.perf_counter()
if before:
    original()
else:
    case()
    handset()
    cord()
deps = bpy.context.evaluated_depsgraph_get()
from collections import Counter
counts = Counter()
for ob in s.objects:
    if ob != cam:
        ev = ob.evaluated_get(deps)
        me = ev.to_mesh()
        counts[ob.name.split('.')[0]] += len(me.loop_triangles)
        ev.to_mesh_clear()
print("geometry seconds",round(time.perf_counter()-start,3),sum(counts.values()),counts)
s.render.engine = 'CYCLES'
s.cycles.max_bounces = 4
s.cycles.use_denoising = True
s.world = bpy.data.worlds.new("Room")
s.world.color = (.30,.32,.35)
for xyz,w,size in [((-320,-290,440),5,.38),((260,-140,230),1.6,.24),((200,350,240),2,.20)]:
    light = bpy.data.lights.new("Box",'AREA')
    light.energy,light.size = w,size
    aim(link("Box",light,xyz),(0,0,.02))
s.render.image_settings.file_format = "PNG"
if not before and not light_mesh:
    s.render.film_transparent = True
    s.render.image_settings.color_mode = 'RGBA'
    render("aligned")
s.render.film_transparent = False
floor = material("desk",(.25,.22,.19),.73,0,True)
box("floor",floor,0,0,-5,3000,3000,10)
target = Vector((.018,-.073,.022))
cam.location = target+Vector((-.14,-1,.92)).normalized()*.3
aim(cam,target)
cam.data.lens = 23
s.render.resolution_x,s.render.resolution_y = 920,880
if not light_mesh:
    render("before" if before else "after",12)
target = Vector((.009,0,.033))
cam.location = target+Vector((.35,-1,.39)).normalized()*.3
aim(cam,target)
cam.data.lens = 35
s.render.resolution_x,s.render.resolution_y = 1200,520
render("light" if light_mesh else ("front1" if before else "front2"),16)
