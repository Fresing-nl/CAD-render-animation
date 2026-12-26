"""Prep 0532g: the clip and stills. python clip.py make <file.blend> | render <file.blend> <out> <width> <samples> <frame> …"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
import bpy
from mathutils import Vector
if sys.argv[1] == "make":
    sc = S.start(); made = S.animate(sc, S.set_up(sc)); assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    from fresing_render.blender import build
    for o in list(sc.objects):          # (the app's own studio floor hides what is under water)
        if o.type == "MESH" and max(o.dimensions) > 60 and not o.get(build.PROP_KIND) and not o.name.startswith("FR cable"):
            print("left out:", o.name); o.hide_render = True
    def plane(name, z, x0, x1, y0, y1, rgba, alpha):
        me = bpy.data.meshes.new(name); me.from_pydata([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [], [(0, 1, 2, 3)])
        ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = rgba; b.inputs["Alpha"].default_value = alpha; b.inputs["Roughness"].default_value = .8
        me.materials.append(m)
    plane("Seabed", -20.04, -90, 40, -8, 60, (.38, .30, .20, 1), 1)
    plane("Water", 0.0, -90, 40, -8, 60, (.10, .32, .45, 1), .35)
    cam = bpy.data.cameras.new("Clip"); ob = bpy.data.objects.new("Clip", cam); sc.collection.objects.link(ob)
    cam.type, cam.ortho_scale, cam.clip_end = "ORTHO", 53.0, 500
    ob.location = (-2, -90, 11.0); ob.rotation_mode = "XYZ"; ob.rotation_euler = (math.radians(79), 0, 0)
    sc.camera = ob
    near = bpy.data.objects.new("Near", bpy.data.cameras.new("Near")); sc.collection.objects.link(near)
    near.location = (-13, -11, 9); near.rotation_mode = "QUATERNION"
    near.rotation_quaternion = (Vector((-1.5, 0.3, 2.6)) - near.location).to_track_quat("-Z", "Y"); near.data.lens = 34
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 3.5; sun.rotation_euler = (.7, -.35, .3); sc.collection.objects.link(sun)
    w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; w.node_tree.nodes.clear()
    bg = w.node_tree.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (.78, .84, .9, 1); bg.inputs[1].default_value = .7
    w.node_tree.links.new(bg.outputs[0], w.node_tree.nodes.new("ShaderNodeOutputWorld").inputs[0])
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[2])
else:
    import fresing_render; bpy.ops.wm.read_factory_settings(use_empty=True); fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=sys.argv[2]); sc = bpy.context.scene
    out, width, spp = sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
    sc.camera = bpy.data.objects[os.environ.get("CAM", "Clip")]
    r = sc.render; r.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = spp; sc.cycles.use_denoising = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, width * 9 // 16, 100; r.use_motion_blur = False
    r.image_settings.file_format = "PNG"; r.film_transparent = False; r.use_compositing = r.use_sequencer = False
    r.use_persistent_data = True; sc.view_settings.view_transform = "Standard"; r.threads_mode = "FIXED"; r.threads = int(os.environ.get("THREADS", 4))
    for f in map(int, sys.argv[6:]):
        sc.frame_set(f); r.filepath = f"{out}{f:04d}.png"; bpy.ops.render.render(write_still=True)
