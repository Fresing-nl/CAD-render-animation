"""Study 0808: one plain light set-up for the clips (Cycles on the processor)."""
import math

import bpy
from mathutils import Vector


def light(sc, cam_at, look_at, lens=45.0, size=(960, 540), samples=20, floor=None, sky=(.72, .79, .86), strength=.55, sun=3.2):
    w = bpy.data.worlds.new("Clip sky")
    w.use_nodes = True
    n = w.node_tree.nodes["Background"].inputs
    n[0].default_value, n[1].default_value = (*sky, 1), strength
    sc.world = w
    so = bpy.data.objects.new("Clip sun", bpy.data.lights.new("Clip sun", "SUN"))
    so.data.energy, so.data.angle = sun, math.radians(6)
    so.rotation_euler = (math.radians(42), math.radians(8), math.radians(35))
    sc.collection.objects.link(so)
    if floor is not None:
        me = bpy.data.meshes.new("Clip floor")
        r = floor[1]
        me.from_pydata([(-r, -r, 0), (r, -r, 0), (r, r, 0), (-r, r, 0)], [], [(0, 1, 2, 3)])
        f = bpy.data.objects.new("Clip floor", me)
        f.location.z = floor[0]
        m = bpy.data.materials.new("Clip floor")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.36, .39, .42, 1)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = .7
        me.materials.append(m)
        sc.collection.objects.link(f)
    c = bpy.data.objects.new("Clip camera", bpy.data.cameras.new("Clip camera"))
    c.data.lens, c.data.clip_end = lens, 5000
    c.location = cam_at
    c.rotation_euler = (Vector(look_at) - Vector(cam_at)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(c)
    sc.camera = c
    r = sc.render
    r.engine, sc.cycles.device, sc.cycles.samples, sc.cycles.use_denoising = "CYCLES", "CPU", samples, True
    sc.cycles.max_bounces = 4
    r.resolution_x, r.resolution_y, r.resolution_percentage = *size, 100
    r.use_persistent_data = True
    r.image_settings.file_format = "PNG"
    for o in sc.objects:                                         # the joints' empties never render; nothing else to hide
        if o.type == "EMPTY":
            o.hide_render = True
    return c


