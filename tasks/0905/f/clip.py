"""0905f • render the actual Build on the CPU. python tasks/0905/f/clip.py OUT [frame numbers]"""
import math
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
import bpy
import addon_utils
import numpy as np
from mathutils import Vector
import fresing_render
from fresing_render.blender import animation as A, joints, rail_drive as T, rail_work as W, rails, workshop_crane as WC, vehicles as V
from fresing_render.core import rail_make as M, rail_net as N, workshop_crane as CC
from fresing_render.core.vehicles import consist as C, modular, train_frame, bake

FPS = 16
out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
s = bpy.context.scene


def obj(name, data, parent=None):
    ob = bpy.data.objects.new(name, data)
    s.collection.objects.link(ob)
    ob.parent = parent
    return ob


def slab(name, pos, size, colour, parent=None, edge=.01):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x*size[0]/2, y*size[1]/2, z*size[2]/2) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)], [],
                     [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (1, 3, 7, 5), (3, 2, 6, 7), (2, 0, 4, 6)])
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*colour, 1.)
    mesh.materials.append(mat)
    ob = obj(name, mesh, parent)
    ob.location = pos
    if edge:
        bev = ob.modifiers.new("Edge", "BEVEL")
        bev.width, bev.segments = edge, 2
    return ob


def rope(p, q, parent):
    cu = bpy.data.curves.new("Sling", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution = "3D", .023, 2
    sp = cu.splines.new("POLY")
    sp.points.add(1)
    sp.points[0].co, sp.points[1].co = (*p, 1), (*q, 1)
    cu.materials.append(bpy.data.materials["Cable"])
    return obj("Sling", cu, parent)


net = N.Net("NL", (N.Track("t1", ((-300, 0), (300, 0)), use="side"),))
net, tracks, _ = M.yard(net, "t1", 190, 2, 170)
w = rails.put(s, net)
siding = tracks[-1]
engine = T.put(s, C.new({**C.vehicle("shunter_new"), "dirt": .40, "paint": {"scheme":"cab","c1":"RAL 5009","c2":"RAL 1028"}})["cars"], N.Place(siding, 99, -1))
loco = T.cars(s, engine)[0]
flat = {**C.vehicle("container_60"), "loads": [], "paint": {"scheme":"one","c1":"RAL 6005"}}
row = T.put(s, C.new(flat, "container_60")["cars"], N.Place(siding, 118, -1))
first, last = T.cars(s, row)
unit = C.new(("unit", "regional"))["cars"]
for car in unit:
    car["v"]["paint"] = {"scheme":"swoosh","c1":"RAL 9010","c2":"RAL 5010","c3":"RAL 1021"}
passengers = T.put(s, unit, N.Place("t1", 445, 1))
coach = T.cars(s, passengers)[0]
for item in T.items(s):
    for root in T.cars(s, item):
        V.set_level(root, "NEAR")
bpy.context.view_layer.update()
x, y, z = first.matrix_world.translation
print("Wagon", x, y, z, "junction", first.matrix_world.translation.x - 9.87)
# A separate 20-foot box, at the wagon's centre pins. The other wagon has its own two boxes.
p = [p for p in C.Row(C.new("container_60")).cars[0].lay.pieces() if p.module.id == "c20"][0]
m = modular.model_of(p, "near", True, train_frame.BUDGET)
data, names = bake._arrays(m.parts, m, {})
cargo = obj("Oxide red · 20 ft", V._mesh("Box", data, names, []))
cargo.location = (x, y, 1.155)
cargo.rotation_euler.z = math.pi
yellow, dark = (.96, .44, .016), (.043, .048, .052)
slab("Trackside", (0, 0, -.54), (1300, 650, .22), (.088, .091, .065), edge=0)
slab("Apron", (x, y+7, -.34), (82, 9.6, .22), (.32, .32, .305))
for i in range(-10, 11):
    slab("Expansion joint", (x+4*i, y+7, -.225), (.017, 9.6, .01), dark, edge=0)
    slab("Safety line", (x+4*i, y+3, -.222), (2.1, .14, .01), yellow, edge=0)
for i in range(19):
    h = 5.2 + 1.8*math.sin(1.7*i)
    slab("Industrial estate", (-150+18*i, 62+i%3*3, h/2-.4), (17.95, 12, h), (.31, .37, .39))
    slab("Fascia", (-150+18*i, 56+i%3*3, h-.6), (17.95, .18, .4), (.13, .18, .23))
    for j in range(4):
        slab("High windows", (-156+18*i+4*j, 55.96+i%3*3, h-1.6), (3.85, .09, 1), (.07, .13, .17))
# The platform ends before the yard. Only the near side opens.
slab("Platform", (127, -4.65, .041), (105, 5.96, 1.4), (.29, .28, .265))
for i in range(105):
    slab("Edge stone", (75+i, -1.87, .722), (.991, .46, .078), (.68, .68, .62), edge=.005)
    slab("Tactile paving", (75+i, -2.35, .747), (.99, .42, .026), (.55, .51, .42), edge=.002)
    for j in range(4):
        slab("Rib", (75+i, -2.2-.09*j, .763), (.966, .031, .01), (.63, .59, .50), edge=.004)
    slab("Keep clear", (75+i, -2.82, .748), (.78, .10, .016), (.94, .94, .88), edge=0)

# Real overhead crane and its hook modifier. The spreader hangs from the hook seat.
crane = CC.Crane(span=21, length=43, rail_z=11.2, capacity_t=32, supports="COLUMNS", control="RADIO", bay=10.75)
cr = WC.make(s, crane, at=(x-21.5, y+1, -.4))
hook = WC.objects(cr)["hook"]
bridge, trolley, down = CC.joint_values(crane, (21.5, -1, 1.155+2.591+2.65+.4))
for j, value in (("bridge", bridge), ("trolley", trolley+5.4), ("hoist", down-2.2)):
    joints.set_value(WC.joint(s, cr, j), value)
px, py, pz = CC.hook_point(crane)
frame = obj("20 ft spreader", None, hook)
frame.location = (px, py, pz-2.65)
for sign in (-1, 1):
    slab("Spreader beam", (0, sign*.89, .22), (5.88, .22, .35), yellow, frame)
    slab("Spreader end", (sign*2.91, 0, .185), (.23, 2.44, .32), yellow, frame)
    for side in (-1, 1):
        slab("Cable", (sign*2.91, side*1.11, .047), (.19, .19, .095), dark, frame)
        rope((0, 0, 2.65), (sign*2.46, side*.89, .35), frame)
a, couple = W.add(s, "COUPLE", loco, first, time=3.1)
c = couple.duration
_, load = W.add(s, "LOAD", first, tool=hook, cargo=cargo, time=10., share=.70)
_, move = W.add(s, "MOVE", loco, track="t1", metre=150, speed=24)
_, op = W.add(s, "OPEN", coach, side="RIGHT", time=2.1)
door = op.start
_, close = W.add(s, "CLOSE", coach, side="RIGHT", time=2.1)
close.start_rule, close.start = "AT", door + 3.1
for joint, start, duration, target in (("trolley", c, 3.6, trolley), ("hoist", c+3.6, 3.4, down), ("hoist", c+7.25, 2.5, down-2.4)):
    b = a.blocks.add()
    b.kind, b.joint, b.start_rule = "JOINT", WC.joint(s, cr, joint).name, "AT"
    b.start, b.duration, b.use_from, b.to_dist = start, duration, True, target
print("Build", A.bake(s, a)["warnings"], [(b.kind, b.start, b.duration) for b in a.blocks])
fps = A.fps_of(a)
cam = obj("Camera", bpy.data.cameras.new("Camera"))
s.camera = cam
cam.data.clip_end = 2000.
sun = obj("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.data.angle, sun.rotation_euler = 3.8, .055, (math.radians(49), 0., math.radians(-38))
s.world = bpy.data.worlds.new("Sky")
nt = s.world.node_tree
nt.nodes.clear()
world, bg, ramp, sep, co = [nt.nodes.new("ShaderNode"+q) for q in ("OutputWorld", "Background", "ValToRGB", "SeparateXYZ", "TexCoord")]
nt.links.new(co.outputs["Generated"], sep.inputs[0])
nt.links.new(sep.outputs[2], ramp.inputs[0])
e = ramp.color_ramp.elements
for i, (at, col) in enumerate([(0, (.5, .52, .56, 1)), (.03, (.93, .95, .98, 1)), (.28, (.39, .62, .97, 1)), (1, (.13, .3, .71, 1))]):
    q = e[i] if i < 2 else e.new(at)
    q.position, q.color = at, col
nt.links.new(ramp.outputs[0], bg.inputs[0])
bg.inputs[1].default_value = .88
nt.links.new(bg.outputs[0], world.inputs[0])
r = s.render
r.engine = "CYCLES"
s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = int(os.getenv("SAMPLES", 2)), True, 3
r.resolution_x = int(os.getenv("WIDTH", 640))
r.resolution_y, r.resolution_percentage, r.use_persistent_data = r.resolution_x*9//16, 100, True
r.image_settings.file_format, r.image_settings.quality = "JPEG", 94
s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = "AgX", "AgX - Medium High Contrast", .02
station = coach.matrix_world.translation.x - 8.645
for ob in s.objects:
    if ob.name.startswith(("Platform", "Tactile paving", "Edge stone", "Rib", "Keep clear")) and not ob.parent:
        ob.location += Vector((0, -.075, -.088))
lamp = obj("Vestibule", bpy.data.lights.new("Vestibule", "AREA"))
lamp.data.energy, lamp.data.size, lamp.location = 105, .62, (station, -.54, 2.67)
for i in range(19):
    slab("Roller door", (-150+18*i, 55.8+i%3*3, 1.15), (3.85, .19, 3.1), (.085,.102,.127))
    slab("Canopy", (-150+18*i, 55.5+i%3*3, 2.79), (4.1, 1.12, .14), (.19,.24,.25))
for i in map(int, sys.argv[2:]) if sys.argv[2:] else range(25*FPS):
    path = out / f"{i:04d}.jpg"
    if path.exists():
        continue
    t = i/FPS
    # Cut the waits, keep contact and door motion at their real speed.
    u = np.interp(t, [0, 4, 7, 14, 17, 17.001, 20, 20.001, 25],
                  [2, c-3.1, c, c+10, c+19, c+34, c+38, door, door+5.3])
    f = 1+fps*u
    s.frame_set(int(f), subframe=f-int(f))
    bpy.context.view_layer.update()
    focus = Vector((x, y, 0))
    if t < 3.5:
        here, aim, lens = focus+Vector((-24+t, -32, 7)), focus+Vector((-11, 0, 2.6)), 32
    elif t < 7:
        here, aim, lens = focus+Vector((-9.96, -1.78, .31)), focus+Vector((-9.87, 0, .811)), 42
    elif t < 14:
        here, aim, lens = focus+Vector((9-(t-7)*.34, -17, 6.4)), focus+Vector((0, 1.6, 3.8)), 39
    elif t <= 17:
        here, aim, lens = focus+Vector((-25, -39, 12)), first.matrix_world.translation+Vector((0, 0, 2)), 37
    elif t < 20:
        here, aim, lens = Vector((-93, -14, 3.6)), loco.matrix_world.translation+Vector((8, 0, 1.65)), 43
    else:
        focus = Vector((station, 0, 0))
        here, aim, lens = focus+Vector((2.7-.24*(t-20), -6.9, 2.96)), focus+Vector((0, -1.35, 1.65)), 40
    cam.location, cam.rotation_euler, cam.data.lens = here, (aim-here).to_track_quat("-Z", "Y").to_euler(), lens
    r.filepath = str(path)
    before = time.monotonic()
    bpy.ops.render.render(write_still=True)
    print("shot", i, round(u, 2), "box", cargo.matrix_world.translation[:], "spreader", frame.matrix_world.translation[:], "took", round(time.monotonic()-before, 2), flush=True)
