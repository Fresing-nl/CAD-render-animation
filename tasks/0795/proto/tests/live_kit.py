"""Study 0795: the Live level (sand that follows a machine) in this PC's own 3D view - speed, then free to try."""
import os
import platform
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Quaternion  # noqa: E402
import demo_scene as D  # noqa: E402
import soil_live as SL  # noqa: E402

OUT = os.path.join(HERE, "live results.txt")
LINES, S = [], {"i": 0, "stamps": []}


def say(t):
    LINES.append(t)
    print(t, flush=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")


def view():
    w = bpy.context.window_manager.windows[0]
    a = next(a for a in w.screen.areas if a.type == "VIEW_3D")
    return w, a, next(r for r in a.regions if r.type == "WINDOW")


def over():
    w, a, r = view()
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=r, scene=w.scene)


def stamp(_sc, _dg=None):
    S["stamps"].append(time.perf_counter())


def play(sand):
    sc = bpy.context.scene
    sc.sync_mode, sc.render.fps = "NONE", 120
    sc.frame_set(30)
    S["stamps"].clear()
    for v in SL.LOG.values():
        v.clear()
    S["t"] = time.time()
    with over():
        bpy.ops.screen.animation_play()


def played(name):
    n, gone = len(S["stamps"]), time.time() - S["t"]
    if n < 140 and (gone < 8 or n < 25) and gone < 60:         # one time through the dig, not round again
        return "again"
    with over():
        bpy.ops.screen.animation_cancel(restore_frame=False)
    d = np.diff(S["stamps"][5:]) * 1000
    ms = SL.LOG["ms"][5:]
    say(f"{name}: {1000 / np.median(d):.0f} pictures a second ({np.median(d):.1f} ms each, slowest 5 % {np.percentile(d, 95):.1f} ms)"
        + (f"; the sand itself {np.median(ms):.1f} ms" if ms else ""))


def s_make():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    sc = bpy.context.scene
    d = S["d"] = D.set_up(sc, "trencher", "Dry sand", use_app=False, frames=170, speed=0.75)
    D.key_plain(sc, d)
    sc.frame_set(1)
    S["lv"] = SL.start(sc, d["tools"], kind="Dry sand", base=D.hills, press=d["press"], rect=(-12, -12, 17, 12),
                       material=SL.sand_material("Dry sand"))
    w, a, r = view()
    sp = a.spaces.active
    sp.shading.type, sp.shading.color_type, sp.shading.show_shadows = "SOLID", "MATERIAL", True
    sp.shading.show_object_outline = False
    v = sp.region_3d
    v.view_perspective, v.view_location, v.view_distance = "PERSP", (2.0, -0.1, 0.0), 8.0
    v.view_rotation = Quaternion((0, 0, 1), -0.9) @ Quaternion((1, 0, 0), 1.05)
    bpy.app.handlers.frame_change_post.append(stamp)
    say(f"Blender {bpy.app.version_string}, {platform.system()}, {os.cpu_count()} threads")
    try:
        import gpu
        say("Graphics: " + gpu.platform.renderer_get())
    except Exception:
        pass
    t = time.time()
    S["lv"].read_path(sc)
    say(f"Reading the machine's path (170 pictures): {time.time() - t:.1f} s")


def s_more():
    """11,000 plain parts beside it, as many as the app's big test model."""
    sc = bpy.context.scene
    me = bpy.data.meshes.new("BLOCK")
    vf = D.TS.box(0.2, 0.2, 0.2)
    me.from_pydata(np.asarray(vf[0]).tolist(), [], np.asarray(vf[1]).tolist())
    c = bpy.data.collections.new("11,000 PARTS")
    for i in range(11000):
        o = bpy.data.objects.new("BLOCK", me)
        o.location = (-10 + (i % 110) * 0.25, 9 + (i // 110 % 10) * 0.25, 0.4 + (i // 1100) * 0.25)
        c.objects.link(o)
    sc.collection.children.link(c)


def s_free():
    sc = bpy.context.scene
    sc.render.fps = 25
    c = bpy.data.collections.get("11,000 PARTS")
    c.hide_viewport = True
    bpy.app.handlers.frame_change_post.remove(stamp)
    sc.frame_set(1)
    say("")
    say("Finished. Send this file (live results.txt) to the chat. The window stays open to try it:")
    say("  Space = play / stop. Drag along the time line at the bottom = back and forth.")
    if os.name == "nt" and not os.environ.get("FR_TEST"):
        os.startfile(OUT)


STEPS = [s_make, lambda: play(1), lambda: played("The machine and the sand"), s_more, lambda: play(1),
         lambda: played("The same with 11,000 parts in the view"), s_free]


def drive():
    if S["i"] >= len(STEPS):
        return None
    try:
        r = STEPS[S["i"]]()
    except Exception:
        say("It stopped with an error:\n" + traceback.format_exc())
        return None
    if r == "again":
        return 0.3
    S["i"] += 1
    return 1.0


bpy.app.timers.register(drive, first_interval=2.0, persistent=True)
