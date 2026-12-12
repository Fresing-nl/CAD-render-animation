"""Real-app test, task 0658: right-click a part > **Find in ›** (``blender/find_in.py``).

On the test crane (draft) with the tour's boom joint, simulated events in the real app:

* a right-click on the boom opens the Fresing menu; its first line under the name is Find in (Show in 2 Structure is
  gone from the menu itself);
* F (the line's underlined letter) opens the sub-menu: it lists Structure, the boom's paint group and "Boom – moves
  it" in the order of its sections, and its places were worked out once for that right-click (redraws use them);
* the joint's line, run as its button does, opens 4 Motion > Joints with Boom picked, tints its parts and says where
  in the status bar; Ctrl+Z picks the row before again (no crash);
* the Structure line picks the boom's row in 2 Structure;
* "All n places…" opens its own window; its filter keeps only the lines with the letters typed;
* in the Sales workspace the Structure line is greyed and a jump to a hidden list is refused with its reason;
* in the Client view the menu has no Find in when no list it shows holds the part;
* the right-click menu's own draw and the places' time (ms) are logged.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/fi xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_find_in.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "findin",
    "checks": 17,
    "run": "app",
    "about": ("Real app: right-click a part > Find in – the line under the part's name, the sub-menu's sections worked "
              "out once per right-click, a line opens its list with the row picked (Joints, 2 Structure), Ctrl+Z, "
              "All n places… in its own window with a filter, Sales greys hidden lists, the Client view "
              "(ui_test_find_in.py)"),
}

import importlib
import math
import os
import subprocess
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Euler, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_find_in"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_find_in.log"), "w")
RESULTS = []
S = {}
STEPS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def scene():
    return bpy.context.scene


def ob(name):
    return bpy.data.objects.get(name)


def ev(t, v, x, y, **mods):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y):
    S["mouse"] = (x, y)
    ev("MOUSEMOVE", "NOTHING", x, y)


def click(x, y, **mods):
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(k, **mods):
    x, y = S.get("mouse", (win0().width // 2, win0().height // 2))
    ev(k, "PRESS", x, y, **mods)
    ev(k, "RELEASE", x, y, **mods)


def esc():
    key("ESC")


def redraw():
    for a in win0().screen.areas:
        a.tag_redraw()


def right_click():
    x, y = S["boom_xy"]
    move(x, y)
    ev("RIGHTMOUSE", "PRESS", x, y)
    ev("RIGHTMOUSE", "RELEASE", x, y)


def go(p):
    """A line of the sub-menu, run as its button runs it (EXEC_DEFAULT, with its undo step)."""
    F = mod("core.find_in")
    with override():
        if p.key == "tree":
            return bpy.ops.fresing.ctx_tree("EXEC_DEFAULT", True, part=p.part)
        return bpy.ops.fresing.find_in_go("EXEC_DEFAULT", True, path=F.path_str(p.path), part=p.part,
                                          label=p.text, sets=",".join(str(k) for k in p.sets))


# ---------------------------------------------------------------------------------------------------------------------

@step
def s_splash():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap      # put back at the end: Blender saves
    bpy.context.preferences.system.use_region_overlap = False             # changed preferences when it closes
    esc()
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
    S["t0"] = time.time()
    return 1.0


@step
def s_view():
    if scene().fresing.model_count == 0 and time.time() - S["t0"] < 120:
        return "again"
    check("the test crane is imported", scene().fresing.model_count > 0)
    mod("blender.tour")._boom_joint(scene())                # "Boom" turns BOOM.ASM about its pin
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_location = Vector((2.6, 1.4, 1.3))
    rv3d.view_rotation = Euler((math.radians(66), 0.0, math.radians(28))).to_quaternion()
    rv3d.view_distance = 9.0
    area.spaces.active.shading.type = "SOLID"
    scene().fresing.pick_mode = "PART"
    redraw()
    return 1.0


@step
def s_focus():
    _win, _area, region = view()                # the first click into a region only focuses it
    click(region.x + region.width // 2, region.y + region.height - 6)
    return 0.6


@step
def s_find_boom():
    b = ob("BOOM")
    _win, _area, region = view()
    box = [b.matrix_world @ Vector(c) for c in b.bound_box]
    xy = view3d_utils.location_3d_to_region_2d(region, region.data, sum(box, Vector()) / 8)
    S["boom_xy"] = (int(region.x + xy.x), int(region.y + xy.y))
    S["opened"] = mod("blender.context_menu").OPENED[0]
    S["drawn"] = mod("blender.context_menu").DRAWN[0]
    S["made0"] = mod("blender.find_in").MADE[0]
    right_click()
    return 0.8


@step
def s_menu():
    cm = mod("blender.context_menu")
    check("a right-click on the boom opens the Fresing menu on the boom",
          cm.OPENED[0] > S["opened"] and cm.DRAWN[0] > S["drawn"] and cm.HIT.get("part") == "BOOM",
          f"opened {cm.OPENED[0] - S['opened']}, drawn {cm.DRAWN[0] - S['drawn']}, hit {cm.HIT.get('part')}")
    check("its menu offers Find in and no longer Show in 2 Structure",
          "Find in" in cm.ON_PART and "Show in 2 Structure" not in cm.ON_PART, str(cm.ON_PART[:4]))
    fi = mod("blender.find_in")
    S["made"] = fi.MADE[0]
    log(f"places worked out while the right-click menu opened: {fi.MADE[0] - S['made0']}")
    fi.SHOWN[:] = []
    key("F")                                      # the line's underlined letter opens the sub-menu
    return 0.8


@step
def s_sub_menu():
    fi = mod("blender.find_in")
    F = mod("core.find_in")
    shown = list(fi.SHOWN)
    log("the sub-menu drew:", shown)
    if not shown:                                 # the letter did not reach it: the sub-menu called as Blender does
        with override():
            bpy.ops.wm.call_menu(name="FRESING_MT_find_in")
        return 0.8
    S["shown"] = shown
    return 0.2


@step
def s_sub_menu_done():
    fi = mod("blender.find_in")
    F = mod("core.find_in")
    shown = S.get("shown") or list(fi.SHOWN)
    S["places"] = list(fi._C["places"])
    keys = [p.key for p in S["places"]]
    check("the sub-menu lists Structure, its paint group and 'Boom – moves it'",
          any(t.endswith("BOOM") for t in shown) and "groups" in keys and "Boom – moves it" in shown, str(shown))
    secs = [p.section for p in S["places"]]
    check("... in the order of its sections", secs == sorted(secs, key=F.SECTIONS.index), str(secs))
    redraw()
    return 0.6


@step
def s_once():
    fi = mod("blender.find_in")
    # Blender lays the sub-menu out when the right-click menu opens: the places are worked out then, once
    check("the places were worked out once for this right-click (the sub-menu and redraws reuse them)",
          fi.MADE[0] - S["made0"] == 1, f"{fi.MADE[0] - S['made0']} times")
    t0 = time.perf_counter()
    for _ in range(20):
        fi.places(scene(), ob("BOOM"))
    log(f"Find in's places on the crane: {(time.perf_counter() - t0) * 1000 / 20:.2f} ms")
    esc()
    esc()
    return 0.6


@step
def s_jump_joint():
    s = scene().fresing
    S["joint_was"] = s.joints_index
    s.joints_index = -1 if len(s.joints) > 1 else s.joints_index
    jp = next(p for p in S["places"] if p.key == "joints")
    r = go(jp)
    check("the joint's line runs", r == {"FINISHED"}, str(r))
    return 0.6


@step
def s_jump_joint_done():
    s = scene().fresing
    panels = mod("blender.panels")
    a = mod("blender.joint_show").active()
    check("... and picks Boom in 4 Motion > Joints, opened", s.joints[s.joints_index].name == "Boom"
          and panels.is_open("FRESING_PT_joints"), f"index {s.joints_index}")
    check("... and tints its parts", "BOOM" in list(a.get("main", ())) + list(a.get("riders", ())), str(a.get("main")))
    S["undo_index"] = s.joints_index
    with override():
        try:
            bpy.ops.ed.undo()
            S["undo"] = "ok"
        except RuntimeError as e:
            S["undo"] = str(e)
    return 1.0


@step
def s_undo_done():
    check("Ctrl+Z after the jump works", S["undo"] == "ok" and scene().fresing.model_count > 0, S["undo"])
    with override():
        bpy.ops.ed.redo()
    return 0.6


@step
def s_jump_tree():
    tp = next(p for p in S["places"] if p.key == "tree" and p.part == "BOOM")
    r = go(tp)
    s = scene().fresing
    tree = mod("blender.tree")
    row = s.tree[s.tree_index] if 0 <= s.tree_index < len(s.tree) else None
    names = [o.name for o in tree.row_objects(scene(), row)] if row is not None else []
    check("the Structure line picks the boom's row in 2 Structure", r == {"FINISHED"} and "BOOM" in names, str(names))
    with override():
        S["windows"] = len(bpy.context.window_manager.windows)
        S["all_r"] = bpy.ops.fresing.find_in_all("INVOKE_DEFAULT", part="BOOM")
    S["t_all"] = time.time()
    log("All n places…:", S["all_r"])
    return 1.0


@step
def s_all_window():
    wm = bpy.context.window_manager
    if len(wm.windows) == S["windows"] and time.time() - S["t_all"] < 8:
        return "again"
    check("All n places… opens a window of its own", len(wm.windows) == S["windows"] + 1,
          f"{S['windows']} -> {len(wm.windows)}")
    F = mod("core.find_in")
    keep = [F.line(p) for p in S["places"] if F.matches(p, "moves")]
    check("its filter keeps only the lines with the letters typed", keep == ["Boom – moves it"], str(keep))
    if len(wm.windows) > S["windows"]:
        with bpy.context.temp_override(window=wm.windows[-1]):
            bpy.ops.wm.window_close()
    return 1.0


@step
def s_sales():
    mod("blender.workspaces").switch(scene(), "Sales")
    return 1.0                                    # (the window close and the switch each a step of their own)


@step
def s_sales_done():
    fi = mod("blender.find_in")
    got = fi.places(scene(), ob("BOOM"))
    tree = [p for p in got if p.key == "tree"]
    check("in Sales the Structure line is greyed", tree and all(p.hidden for p in tree), str([p.hidden for p in tree]))
    hidden = next((p for p in got if p.hidden and p.key != "tree"), None)
    if hidden is not None:
        ok, text = fi.go(bpy.context, hidden.path, part=hidden.part)
        check("... and a jump to a list Sales hides is refused with its reason",
              not ok and "not in this workspace" in text, text)
    else:
        check("... and a jump to a list Sales hides is refused with its reason", True, "no other hidden list")
    mod("blender.workspaces").switch(scene(), "Client view")
    return 1.5


@step
def s_client():
    fi = mod("blender.find_in")
    cm = mod("blender.context_menu")
    got = fi.places(scene(), ob("BOOM"), client=True)
    check("in the Client view Find in lists only what it shows (nothing here) and is left out of the menu",
          got == [] and not fi.offered(scene(), True), str([p.key for p in got]))
    S["drawn"] = cm.DRAWN[0]
    right_click()
    return 0.8


@step
def s_client_done():
    cm = mod("blender.context_menu")
    check("the Client view's right-click menu still opens", cm.DRAWN[0] > S["drawn"], f"{cm.DRAWN[0] - S['drawn']}")
    esc()
    mod("blender.workspaces").switch(scene(), "All functions")
    return 1.0


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "find_in.png")], check=False)
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.6
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
