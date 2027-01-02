"""Measure the 500-person street in a fresh Linux bpy process, from the checkout being measured.

Run with OPENBLAS_NUM_THREADS=1 python /path/to/bench.py /tmp/street.jpg.
The image and the timings use the same camera and light for either checkout.
"""
import os
import resource
import sys
import time

sys.path.insert(0, os.getcwd())

import bpy
import addon_utils
from mathutils import Vector

import fresing_render
from fresing_render.blender import props_scale


def add(scene, data, location):
    ob = bpy.data.objects.new(data.name, data)
    scene.collection.objects.link(ob)
    ob.location = location
    return ob


def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def street(scene, path):
    camera = add(scene, bpy.data.cameras.new("lens"), (0, -34, 3))
    scene.camera = camera
    aim(camera, (0, 5, 1))
    camera.data.lens = 48
    scene.render.engine = "CYCLES"
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.world = bpy.data.worlds.new("sky")
    scene.world.color = (.63, .69, .76)
    for location, size, power in [((-2, -3, 4), 3, 220), ((1, 1, 3), 2, 145)]:
        light = add(scene, bpy.data.lights.new("Soft", "AREA"), location)
        light.data.energy = power
        light.data.shape = "DISK"
        light.data.size = size
        aim(light, (0, 0, 1))
    bpy.ops.mesh.primitive_plane_add(size=200)
    mat = bpy.data.materials.new("floor")
    mat.diffuse_color = (.045, .065, .09, 1)
    bpy.context.object.data.materials.append(mat)

    start = time.monotonic()
    for i in range(500):
        settings = dict(height=1.75, look=i % 4, outfit=("WORKSHOP", "OFFSHORE")[i % 2],
                        gloves=True, helmet=True, pose="STANDING")
        person = add(scene, props_scale.make_mesh("PERSON", "person", settings), ((i % 25 - 12) * .85, 0, 0))
        person["fr_prop"] = "PERSON"
        props_scale.ensure_modifier(person, scene)
        person.location.y = i // 25 * 1.1
    bpy.context.view_layer.update()
    print("Build (s)", time.monotonic() - start, props_scale.visible_level(person), flush=True)
    start = time.monotonic()
    for i in range(12):
        camera.location.x = i * .1
        bpy.context.view_layer.update()
    print("Camera update (s)", (time.monotonic() - start) / 12, flush=True)
    start = time.monotonic()
    scene.cycles.samples = 2
    scene.render.resolution_x, scene.render.resolution_y = 640, 360
    camera.location = (0, -34, 3)
    aim(camera, (0, 5, 1))
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 91
    scene.render.filepath = os.path.abspath(path)
    bpy.ops.render.render(write_still=True)
    print("Render (s)", time.monotonic() - start, "Peak (KiB)", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    try:
        street(bpy.context.scene, sys.argv[1])
    finally:
        fresing_render.unregister()
