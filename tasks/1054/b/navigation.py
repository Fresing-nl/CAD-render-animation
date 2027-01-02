"""Blender with --enable-event-simulate on window.blend. No hardware 3D mouse required."""
import bpy
import traceback
import time
import sys
from pathlib import Path
from mathutils import Vector, Euler

sys.path.insert(0,str(Path.cwd()))
sys.path.append(str(Path.home() / "venv/lib/python3.13/site-packages"))
from fresing_render.blender import view_level

bpy.context.preferences.view.show_splash = False
bpy.context.preferences.inputs.use_zoom_to_mouse = True
bpy.context.preferences.view.smooth_view = 0


def run():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == 'VIEW_3D')
    reg = next(r for r in area.regions if r.type == 'WINDOW')
    space = area.spaces.active
    rv = space.region_3d
    space.clip_end = 145
    rv.view_distance = 42
    rv.view_location = (0,-95,5)
    rv.view_rotation = Vector((0,42,-10)).to_track_quat('-Z','Y')
    live = 'live' in sys.argv
    if live:
        sc = win.scene
        sc.render.engine = 'CYCLES'
        sc.cycles.preview_samples = 13
        sc.cycles.use_preview_denoising = True
        sc.cycles.preview_denoising_use_gpu = False
        sc.render.preview_pixel_size = 'AUTO'
        initial = view_level.preview(sc)
        write = view_level._write
        def record(scene, values):
            print("preview", round(time.monotonic(), 3), values, flush=True)
            write(scene, values)
        view_level._write = record
        space.shading.type = 'RENDERED'
    view_level.register()
    x, y = reg.x + int(.62 * reg.width), reg.y + reg.height//2
    def move(event, value):
        win.event_simulate(type=event,value=value,x=x,y=y)
    def log(title):
        rv.update()
        print(title, tuple(round(v,3) for v in rv.view_location), round(rv.view_distance,3),
              tuple(round(v,3) for v in rv.view_rotation), flush=True)
    yield .4
    log("start")
    with bpy.context.temp_override(window=win,area=area,region=reg):
        print(bpy.ops.view3d.view_orbit(type='ORBITRIGHT',angle=.08))
    yield .3
    log("orbit")
    move("MOUSEMOVE", "NOTHING")
    yield .1
    move("WHEELUPMOUSE", "PRESS")
    yield .3
    log("wheel to mouse")
    # Replay the two simultaneous changes delivered by a six-axis controller.
    rv.view_location += Vector((1,2,.5))
    rv.view_rotation = Euler((.02,.01,.03)).to_quaternion() @ rv.view_rotation
    area.tag_redraw()
    yield .3
    log("six axes")
    with bpy.context.temp_override(window=win,area=area,region=reg):
        print(bpy.ops.view3d.fly("INVOKE_DEFAULT"),flush=True)
    yield .1
    move('W','PRESS')
    yield .4
    move('W','RELEASE')
    move('RET','PRESS')
    yield .3
    log("fly")
    if live:
        yield .5
        print("rest", view_level.preview(sc), flush=True)
        assert view_level.preview(sc) == initial
    view_level.unregister()


steps = run()
def test():
    try:
        return next(steps)
    except StopIteration:
        pass
    except Exception:
        traceback.print_exc()
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(test,first_interval=.1)
