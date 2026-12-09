"""Task 0580: what one click on a camera costs in the real app on a big project (findings only).

Three ways to look through a camera, each followed by one full redraw of the window:
  a. the scene's active camera switched (what Blender's "Set active camera" does) – the scene's relations change,
  b. a camera of the 3D view's own (``SpaceView3D.use_local_camera`` + ``camera``) – the scene is not touched,
  c. the 3D view moved to the camera's eye and lens (no camera view at all) – the scene is not touched.

Run (real Blender under xvfb, the project given in FRESING_0580_BLEND):
  FRESING_0580_BLEND=/tmp/w/stress.blend xvfb-run -a -s "-screen 0 1920x1080x24" <blender> -p 0 0 1920 1080 \
      --factory-startup --python tasks/0580/click_real.py
Prints one JSON line "[0580] CLICK {...}" and quits.
"""
import json
import os
import statistics
import time

import bpy
from mathutils import Vector

BLEND = os.environ["FRESING_0580_BLEND"]
OUT = {}


def view3d():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                return win, area, [r for r in area.regions if r.type == "WINDOW"][0]


def redraw(win, area, region):
    with bpy.context.temp_override(window=win, area=area, region=region):
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)


def ms(t0):
    return round((time.perf_counter() - t0) * 1000, 2)


def step():
    win, area, region = view3d()
    sc = bpy.context.scene
    space = area.spaces.active
    rv3d = space.region_3d
    obs = [o for o in sc.objects if o.type == "MESH"]
    mn = Vector((min(o.matrix_world.translation.x for o in obs), min(o.matrix_world.translation.y for o in obs),
                 min(o.matrix_world.translation.z for o in obs)))
    mx = Vector((max(o.matrix_world.translation.x for o in obs), max(o.matrix_world.translation.y for o in obs),
                 max(o.matrix_world.translation.z for o in obs)))
    c, size = (mn + mx) / 2, max((mx - mn).length, 1.0)
    cams = []
    for k, d in enumerate(((1, -1.4, 0.6), (-1.2, -1, 0.4), (0.2, -1.6, 1.2), (1.3, 0.8, 0.5))):
        data = bpy.data.cameras.new(f"Cam {k}")
        ob = bpy.data.objects.new(f"Cam {k}", data)
        sc.collection.objects.link(ob)
        eye = c + Vector(d) * size
        ob.matrix_world = (c - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        ob.location = eye
        cams.append(ob)
    bpy.context.view_layer.update()
    redraw(win, area, region)
    OUT["objects"] = len(bpy.data.objects)
    t = []
    for _ in range(3):
        t0 = time.perf_counter()
        redraw(win, area, region)
        t.append(ms(t0))
    OUT["redraw_only_ms"] = statistics.median(t)
    # a. the scene's camera
    rv3d.view_perspective = "CAMERA"
    t = []
    for ob in cams * 2:
        t0 = time.perf_counter()
        sc.camera = ob
        redraw(win, area, region)
        t.append(ms(t0))
    OUT["a_scene_camera_ms"] = [statistics.median(t), max(t)]
    # b. the view's own camera
    space.use_local_camera = True
    t = []
    for ob in cams * 2:
        t0 = time.perf_counter()
        space.camera = ob
        redraw(win, area, region)
        t.append(ms(t0))
    OUT["b_view_camera_ms"] = [statistics.median(t), max(t)]
    OUT["b_scene_camera_kept"] = sc.camera.name
    space.use_local_camera = False
    # c. the view moved to the camera's eye
    rv3d.view_perspective = "PERSP"
    t = []
    for ob in cams * 2:
        t0 = time.perf_counter()
        m = ob.matrix_world
        rv3d.view_rotation = m.to_quaternion()
        rv3d.view_distance = size * 0.5
        rv3d.view_location = m.translation + m.to_quaternion() @ Vector((0, 0, -size * 0.5))
        space.lens = ob.data.lens
        redraw(win, area, region)
        t.append(ms(t0))
    OUT["c_view_to_eye_ms"] = [statistics.median(t), max(t)]
    print("[0580] CLICK " + json.dumps(OUT), flush=True)
    bpy.ops.wm.quit_blender()


def start():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    bpy.app.timers.register(step, first_interval=2.0)


bpy.app.timers.register(start, first_interval=0.5)
