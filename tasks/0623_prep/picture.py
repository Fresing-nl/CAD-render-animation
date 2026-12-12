import sys, time, math
import bpy
import fresing_render
fresing_render.register()
from fresing_render.blender import maker_cranes as MC, maker_workshop as MW, workspaces, workshop_crane as WC, joints
from fresing_render.core import workshop as W
MC.register()
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene
workspaces.use_all(sc)
MW.forget()
ws = W.rectangle(30, 18, eaves=9.0, roof="pitched", pitch=8)
ws.rooms[0].columns = "walls"; ws.rooms[0].lamps = "highbay"
MW.new_from(sc, ws)
MC.add(sc, "r1", capacity_t=10, girders=2)
r = MC.roots(sc)["k1"]
joints.set_value(WC.joint(sc, r, "bridge"), 9.0)
joints.set_value(WC.joint(sc, r, "trolley"), -3.0)
joints.set_value(WC.joint(sc, r, "hoist"), 3.5)
# a camera inside, near a corner, looking along the hall
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
from mathutils import Vector
eye, at = Vector((27.5, 2.0, 2.0)), Vector((10.0, 11.0, 5.5))
cam.location = eye
cam.rotation_euler = (at - eye).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 18
sc.camera = cam
w = bpy.data.worlds.new("w"); sc.world = w; w.color = (0.6, 0.65, 0.7)
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.rotation_euler = (0.6, 0.3, 0.8)
# light through: the roof hides the sun – a big area light inside as the hall's own light
area = bpy.data.objects.new("area", bpy.data.lights.new("area", "AREA")); sc.collection.objects.link(area)
area.data.energy = 2500; area.data.size = 20; area.location = (15, 9, 8.5)
sc.render.engine = "CYCLES"; sc.cycles.samples = int(sys.argv[-2]); sc.cycles.device = "CPU"
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.cycles.use_denoising = True
sc.render.filepath = sys.argv[-1]
t = time.time(); bpy.ops.render.render(write_still=True); print("render s", round(time.time() - t, 1))
