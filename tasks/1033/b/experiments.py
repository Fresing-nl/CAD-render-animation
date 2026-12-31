"""Small modelling studies. Run with bpy 5.2 in a disposable, empty directory."""
from math import exp, sin, cos, pi, dist
from time import perf_counter
from pathlib import Path
import bpy
import bmesh

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.samples = 1
s.gravity = (0,0,0)
def begin():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    s.frame_set(1)
    global start
    start = perf_counter()

def measure(tag, obj):
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    print(tag, round((perf_counter()-start)*1000, 2), "ms", len(me.vertices), "vertices",
          sum(len(f.vertices)-2 for f in me.polygons), "triangles",
          sum(not e.is_manifold for e in bm.edges), "nonmanifold edges",
          "span", tuple(round(n,5) for n in [max(v.co[i] for v in me.vertices)-min(v.co[i] for v in me.vertices) for i in range(3)]))
    bm.free()
    ev.to_mesh_clear()

def cube():
    bpy.ops.mesh.primitive_cube_add(size=.10)
    return bpy.context.object

def weight(obj,key):
    mesh = obj.data
    attr = mesh.attributes.new(key, 'FLOAT', 'EDGE')
    for edge in mesh.edges:
        if all(mesh.vertices[i].co.z > 0 for i in edge.vertices):
            attr.data[edge.index].value = .8

begin()
body = cube()
weight(body, "crease_edge")
body.modifiers.new("pinch rim",'SUBSURF').levels = 3
measure("cap",body)
begin()
body = cube()
weight(body,"bevel_weight_edge")
bev = body.modifiers.new("round rim",'BEVEL')
bev.limit_method, bev.width, bev.segments = 'WEIGHT', .003, 4
measure("bevel",body)

begin()
body = cube()
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=.012, depth=.15)
tool = bpy.context.object
mod = body.modifiers.new("bore","BOOLEAN")
mod.object,mod.operation,mod.solver = tool,'DIFFERENCE','EXACT'
measure("bore",body)
begin()
data = bpy.data.curves.new("lead","CURVE")
data.dimensions,data.bevel_depth,data.bevel_resolution = '3D', .002, 2
line = data.splines.new("BEZIER")
line.bezier_points.add(3)
for p, co in zip(line.bezier_points, [(0,0,0),(.03,.02,.01),(.09,-.02,0),(.14,.02,0)]):
    p.co, p.handle_left_type, p.handle_right_type = co, "AUTO", "AUTO"
data.use_fill_caps = True
ob = bpy.data.objects.new("flex",data)
s.collection.objects.link(ob)
measure("lead",ob)
bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.convert(target="MESH")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=.000001)
bpy.ops.object.mode_set(mode="OBJECT")
measure("welded lead",ob)

def settle(ob):
    mod = ob.modifiers.new("relax","CLOTH")
    mod.collision_settings.use_collision = False
    mod.settings.quality = 8
    return mod.settings

begin()
# Two facing strips, only loose edges across the opening.
v = [(x,y*.01,0) for x in (-.06,-.01,.01,.06) for y in range(11)]
me = bpy.data.meshes.new("seam")
me.from_pydata(v,[(i,i+11) for i in range(11,22)],
               [(i,i+11,i+12,i+1) for i in [*range(10),*range(22,32)]])
ob = bpy.data.objects.new("seam",me)
s.collection.objects.link(ob)
cfg = settle(ob)
cfg.use_sewing_springs, cfg.sewing_force_max = True, .15
for i in range(1,13):
    s.frame_set(i)
measure("sewing",ob)
v = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices
print("gap m",dist(v[16].co,v[27].co))

begin()
ob = cube()
for v in ob.data.vertices:
    v.co.z *= .12
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.subdivide(number_cuts=9)
bpy.ops.object.mode_set(mode='OBJECT')
cfg = settle(ob)
cfg.use_pressure, cfg.uniform_pressure_force = True, 2.
for i in range(1,16):
    s.frame_set(i)
measure("pressure",ob)

begin()
bpy.ops.mesh.primitive_grid_add(x_subdivisions=96,y_subdivisions=96,size=.1)
high = bpy.context.object
# Scripted sculpt stroke, a soft dent following a bowed line.
for v in high.data.vertices:
    x,y,z = v.co
    v.co.z -= .003 * exp(-((y-.008*cos(60*x))/.004)**2-(x/.032)**4)
measure("dent",high)
start = perf_counter()
disp = high.modifiers.new("grain","DISPLACE")
disp.texture = bpy.data.textures.new("cast","CLOUDS")
disp.texture.noise_scale = .005
disp.strength = .001
measure("grain",high)
start = perf_counter()
bpy.ops.mesh.primitive_plane_add(size=.1)
low = bpy.context.object
mat = bpy.data.materials.new("target")
mat.use_nodes = True
low.data.materials.append(mat)
nodes = mat.node_tree.nodes
nodes.active = tex = nodes.new("ShaderNodeTexImage")
tex.image = im = bpy.data.images.new("normal",256,256,alpha=False)
im.colorspace_settings.name = 'Non-Color'
high.select_set(True)
bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT',use_selected_to_active=True,
                    cage_extrusion=.005,max_ray_distance=.012, margin=2)
im.filepath_raw = str(Path.cwd()/"normal.png")
im.file_format = "PNG"
im.save()
measure("bake",low)
print("normal map bytes",Path("normal.png").stat().st_size,"green range",
      min(im.pixels[1::4]), max(im.pixels[1::4]))
