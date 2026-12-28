"""The clip of task 0889d, round 2: a support is moved by hand in the real app and its height follows. Every picture is the window itself, the mouse is simulated and drawn in afterwards.

    BLENDER_USER_RESOURCES=~/fr_user CLIP_OUT=/tmp/clip FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" xvfb-run -a -s "-screen 0 1600x1000x24" \\
        blender -p 0 0 1600 1000 --app-template fresing_render --enable-event-simulate --python tools/support_clip.py
    python tools/support_clip.py --film /tmp/clip out.mp4          # the pictures into a film (PIL, ffmpeg)
"""
import json
import math
import os
import subprocess
import sys
import time

OUT = os.environ.get("CLIP_OUT", "/tmp/clip")


def film(folder, out):
    from PIL import Image, ImageDraw, ImageFont
    rows = json.load(open(os.path.join(folder, "frames.json")))
    font = next((p for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf") if os.path.exists(p)), None)
    font = ImageFont.truetype(font, 26) if font else ImageFont.load_default(26)
    work = os.path.join(folder, "film")
    os.makedirs(work, exist_ok=True)
    n = 0
    for name, (x, y), words, times in rows:
        im = Image.open(os.path.join(folder, name)).convert("RGB")
        d = ImageDraw.Draw(im)
        y = im.height - y
        d.polygon([(x, y), (x, y + 25), (x + 6, y + 19), (x + 11, y + 30), (x + 15, y + 28), (x + 10, y + 18), (x + 18, y + 18)], fill="white", outline="black")
        if words:
            w = d.textlength(words, font=font)
            cx = 640
            d.rounded_rectangle((cx - w / 2 - 18, 62, cx + w / 2 + 18, 108), 8, fill=(18, 20, 24))
            d.text((cx - w / 2, 69), words, font=font, fill="white")
        for _k in range(times):
            im.save(os.path.join(work, f"{n:04d}.png"), compress_level=1)
            n += 1
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15", "-i", os.path.join(work, "%04d.png"), "-c:v", "libx264", "-crf", "22", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
    print(f"{out}: {n} pictures, {n / 15:.0f} s")


if "--film" in sys.argv:
    k = sys.argv.index("--film")
    film(sys.argv[k + 1], sys.argv[k + 2])
    sys.exit(0)

import importlib  # noqa: E402

import bpy  # noqa: E402

os.makedirs(OUT, exist_ok=True)
FRAMES, S = [], {}


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def view():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def over():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def press(op, **kw):
    with over():
        a, b = op.split(".")
        return getattr(getattr(bpy.ops, a), b)("EXEC_DEFAULT", True, **kw)


def ev(t, v, xy):
    view()[0].event_simulate(type=t, value=v, x=int(xy[0]), y=int(xy[1]))


def tap(t, xy):
    ev(t, "PRESS", xy)
    ev(t, "RELEASE", xy)


def SU():
    return mod("blender.vehicle_supports")


def top():
    return SU().tops(bpy.context.scene)[0]


def pixel(x, y, z):
    from bpy_extras import view3d_utils
    from mathutils import Vector
    r = view()[2]
    q = view3d_utils.location_3d_to_region_2d(r, r.data, top().matrix_world @ Vector((x, y, z)))
    return r.x + q.x, r.y + q.y


def shot(words, times=1):
    name = f"{len(FRAMES):04d}.png"
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name)], check=False)
    FRAMES.append([name, [S["xy"][0], S["xy"][1]], words, times])


def play():
    """The clip as a list of steps; each yields how long Blender gets before the next."""
    from mathutils import Euler, Vector
    bpy.context.preferences.system.use_region_overlap = False
    _w, area, _r = view()
    tap("ESC", (area.x + 30, area.y + 30))
    yield 1.0
    press("fresing.workspace_pick", name="All functions")
    scene = bpy.context.scene
    for o in [o for o in scene.objects if o.type == "MESH"]:
        bpy.data.objects.remove(o)
    press("fresing.import_step", filepath=os.path.join(os.path.dirname(mod("blender").__path__[0]), "data", "test_cams.step"), quality="draft")
    t = time.time()
    while not mod("blender.build").model_roots(bpy.context.scene) and time.time() - t < 60:
        yield .5
    yield 1.5
    scene = bpy.context.scene
    root = mod("blender.build").model_roots(scene)[0]
    root.location.y -= 200
    press("fresing.supports_load", kind="separator")
    press("fresing.supports_carry")
    for o in scene.objects:
        if o.type in ("LIGHT", "CAMERA") or "FR lamp" in o.name:
            o.hide_set(True)
    _w, area, region = view()
    sp = area.spaces.active
    sp.shading.type, sp.shading.color_type = "SOLID", "MATERIAL"
    sp.shading.show_cavity, sp.shading.show_shadows = True, False
    sp.overlay.show_floor = sp.overlay.show_axis_x = sp.overlay.show_axis_y = sp.overlay.show_cursor = False
    sp.overlay.show_extras = False
    r = region.data
    r.view_perspective = "PERSP"
    c = top().matrix_world @ Vector((-6.3, 0, 2.35))
    r.view_location, r.view_distance, r.view_rotation = c, 7.6, Euler((math.radians(85), 0, math.radians(-38))).to_quaternion()
    mod("blender.panels").open_to("FRESING_PT_vehicle_supports")
    S["xy"] = (area.x + 300, area.y + 300)
    for o in list(bpy.context.selected_objects):
        o.select_set(False)
    new = SU().add_piece(scene, top(), "stool", -6.4, 0.0)[0]
    new.select_set(False)
    with over():
        bpy.ops.ed.undo_push(message="Ready")
    yield 2.0
    names = [new.name]
    _w, area, _r = view()
    side = next(q for q in area.regions if q.type == "UI")
    over_panel = (side.x + side.width / 2, side.y + side.height / 2)
    ev("MOUSEMOVE", "NOTHING", over_panel)
    yield .5
    for _k in range(int(os.environ.get("CLIP_SCROLL", "26"))):
        ev("WHEELDOWNMOUSE", "PRESS", over_panel)
        yield .05

    def at_of(ob, z=.4):
        p = ob.matrix_local.translation
        return pixel(p.x, p.y, p.z + z)
    ob = bpy.data.objects[names[0]]
    S["xy"] = at_of(ob, 0.0)
    ev("MOUSEMOVE", "NOTHING", S["xy"])
    yield .5
    bpy.context.view_layer.objects.active = scene.objects[SU().load_of(scene, top()).name]
    yield .5
    if os.environ.get("CLIP_TRY"):
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        yield 1.0
        shot("")
        return
    shot("Beams, stools and a saddle came by themselves; one stool was added by a click", 40)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    yield .8
    shot("Click a support …", 14)
    tap("G", S["xy"])
    yield .5
    shot("… press G and move the mouse", 12)
    p0 = ob.matrix_local.translation.copy()
    way = [(p0.x, p0.y + .95 * math.sin(k / 26 * math.pi / 2)) for k in range(1, 27)] + [(p0.x, p0.y + .95 - 1.9 * (1 - math.cos(k / 40 * math.pi)) / 2) for k in range(1, 41)]
    way += [(p0.x + .9 * k / 20, p0.y - .95 + .95 * k / 20) for k in range(1, 21)]
    x0, y0 = S["xy"]
    q0 = pixel(p0.x, p0.y, p0.z)
    for x, y in way:
        q = pixel(x, y, p0.z)
        S["xy"] = (x0 + q[0] - q0[0], y0 + q[1] - q0[1])
        ev("MOUSEMOVE", "NOTHING", S["xy"])
        yield .22
        shot("Its height follows the load, the tonnes change with it", 1)
    tap("LEFTMOUSE", S["xy"])
    yield .8
    shot("Click: it stays there. It is marked as yours", 30)
    press("fresing.supports_set", what="body", value="blocks")
    yield .8
    shot("Another material: stacked blocks …", 22)
    now = bpy.context.scene.fresing.vehicle_support.now
    for v in (.55, .65, .75, .85, .95, 1.05):
        now.wide = now.long = v
        yield .4
        shot("… and another size", 3)
    shot("… and another size", 14)
    press("fresing.supports_carry")
    yield 1.2
    shot("Carry my model pressed again: yours stays, the others come anew", 40)
    json.dump(FRAMES, open(os.path.join(OUT, "frames.json"), "w"))


_P = play()


def driver():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()
    try:
        return next(_P)
    except StopIteration:
        pass
    except Exception:  # noqa: BLE001
        import traceback
        traceback.print_exc()
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
