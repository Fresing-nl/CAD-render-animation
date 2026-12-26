"""0829c, real app: 0786's fault (Blender's own buttons point into a list that has just moved) tried on the OTHER lists of
the side panel: animation steps, animations, joints' neighbours. A press that makes the list grow, then the mouse over the
panel in the same step (events Blender handles before it draws the panel again), the animation playing.

  LIST=blocks|dup|anims|poses|labels N=150 UITEST_OUT=<dir> BLENDER_USER_RESOURCES=<settings> xvfb-run -a -s "-screen 0 1800x1200x24" blender \
     -p 0 0 1800 1200 --app-template fresing_render --enable-event-simulate --python tasks/0829/c/app/grow_lists_app.py
"""
import importlib, os, sys, time, traceback
import bpy
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, *[".."] * 4, "tests", "data", "test_crane_a.step")
LIST, N = os.environ.get("LIST", "blocks"), int(os.environ.get("N", "150"))
S = {"n": 0, "i": 0}

def mod(name):
    import addon_utils
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)

def view():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width)
    return win, area, next(r for r in area.regions if r.type == "UI"), next(r for r in area.regions if r.type == "WINDOW")

def ov():
    win, area, _u, w = view()
    return bpy.context.temp_override(window=win, area=area, region=w)

def say(*a):
    print("[0829c]", *a, flush=True)

def s_esc():
    w = view()[0]
    for v in ("PRESS", "RELEASE"):
        w.event_simulate(type="ESC", value=v)
    return 1.0

def s_import():
    with ov():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    S["t"] = time.time()
    return 1.0

PANEL = {"blocks": "FRESING_PT_animation", "dup": "FRESING_PT_animation", "anims": "FRESING_PT_animation",
         "poses": "FRESING_PT_poses"}[LIST]

def s_setup():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0 and time.time() - S["t"] < 60:
        return "again"
    mod("blender.tour")._boom_joint(sc)
    with ov():
        bpy.ops.fresing.anim_add("EXEC_DEFAULT", True)
        bpy.ops.fresing.block_add("EXEC_DEFAULT", True, kind="JOINT")
        if LIST == "poses":
            bpy.ops.fresing.pose_save("EXEC_DEFAULT", True, name="A")
    p = mod("blender.panels")
    p.show_only([PANEL])
    view()[1].spaces.active.show_region_ui = True
    return 1.5

def s_grow():
    sc = bpy.context.scene
    win, area, ui, _w = view()
    s = sc.fresing
    if S["n"] == 0:
        say("panel", ui.width, "x", ui.height, "steps", len(s.animations[0].blocks))
        with ov():
            bpy.ops.screen.animation_play()
    # over the panel first, so its buttons are "under the mouse"
    x = ui.x + ui.width // 2
    ys = range(ui.y + ui.height - 30, ui.y + 20, -14)
    k = S["n"]
    y0 = ui.y + 40 + (k * 53) % (ui.height - 80)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y0)
    with ov():
        if LIST == "blocks":
            bpy.ops.fresing.block_add("EXEC_DEFAULT", True, kind=("JOINT", "CAMERA", "LEAD")[k % 3])
        elif LIST == "dup":
            bpy.ops.fresing.block_duplicate("EXEC_DEFAULT", True)
        elif LIST == "anims":
            bpy.ops.fresing.anim_add("EXEC_DEFAULT", True)
        elif LIST == "poses":
            bpy.ops.fresing.pose_save("EXEC_DEFAULT", True, name=f"P{k}")
    for y in ys:
        for dx in (-ui.width // 4, ui.width // 4):
            win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + dx, y=y)
    S["n"] = k + 1
    if S["n"] % 50 == 0:
        say(S["n"], "presses")
    return "again" if S["n"] < N else 0.5

def s_end():
    s = bpy.context.scene.fresing
    say("RESULT still running after", N, LIST, "| animations", len(s.animations), "steps", len(s.animations[0].blocks), "poses", len(s.poses))
    bpy.ops.wm.quit_blender()

STEPS = [s_esc, s_import, s_setup, s_grow, s_end]
def drive():
    try:
        r = STEPS[S["i"]]()
    except Exception:
        traceback.print_exc(); say("ERROR"); bpy.ops.wm.quit_blender(); return None
    if r == "again":
        return 0.12
    S["i"] += 1
    return r if S["i"] < len(STEPS) else None
bpy.app.timers.register(drive, first_interval=2.5, persistent=True)
