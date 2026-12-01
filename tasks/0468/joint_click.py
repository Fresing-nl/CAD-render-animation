"""Study 0468: one turning joint on the overboarding wheel of 0465's ship, made the way the owner made it.

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 1800x1200x24" blender <ship.blend> \
        --app-template fresing_render --enable-event-simulate --python tasks/0468/joint_click.py -- <out dir> [opts]

The project comes from ``prep.py`` (the ship imported, sorted, no joint). The steps, each a timer step of the real
app with a window (as ``tools/ui_test_app.py``):

1. the view looks at the wheel's hub; a click on the hub selects its subassembly (the selection handler);
2. Add rotate joint = ``fresing.joint_pick_axis`` INVOKE_DEFAULT (what the button runs); the mouse moves onto the hub's
   round side ("Shaft Ø800 mm – axis through its centre", the hover highlight measured per move);
3. the click: cProfile runs from the step that queues the click until the next timer step (the window is back) –
   every Python function on the way (the modal, ``joints.create``, handlers, panel draws), plus the wall clock; the
   rest is Blender's own (undo push, scene updates, drawing);
4. options: ``noundo`` (global undo off), ``second`` (a second joint on the A-frame the same way), ``everyday`` (the
   everyday actions after the joint, one line each).

Writes ``<out>/joint_<parts>.json`` (times) and ``<out>/joint_<parts>.prof.txt`` (the profile, by cumulative time).
"""
import cProfile
import io
import json
import os
import pstats
import sys
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "/tmp/joint_click")
OPTS = set(argv[1:])
os.makedirs(OUT, exist_ok=True)
R: dict = {"steps": {}, "notes": []}
LOGF = open(os.path.join(OUT, "joint_click.log"), "a")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[0468]", msg, flush=True)
    LOGF.write(msg + "\n")
    LOGF.flush()


def pkg():
    import addon_utils
    for m in addon_utils.modules():
        if m.__name__.endswith("fresing_render"):
            return m.__name__
    return None


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def part(name, n=0):
    hits = sorted((o for o in bpy.context.scene.objects if o.get("fr_name") == name), key=lambda o: o.name)
    return hits[n]


def to_window(world_pt):
    win, area, region = ui()
    co = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(world_pt))
    return int(region.x + co.x), int(region.y + co.y)


def ray_at(x, y):
    win, area, region = ui()
    co = (x - region.x, y - region.y)
    o = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
    d = view3d_utils.region_2d_to_vector_3d(region, region.data, co)
    return o, d


def move_to(x, y):
    bpy.context.window_manager.windows[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)


def click(x, y):
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


# ---------------------------------------------------------------------------------------------------------------------
# timing helpers: handlers, the modal, joints.create
# ---------------------------------------------------------------------------------------------------------------------

HT: dict = {}            # handler name -> [calls, seconds]


def wrap_handlers():
    for lst_name in ("depsgraph_update_pre", "depsgraph_update_post", "undo_pre", "undo_post", "redo_pre",
                     "redo_post", "frame_change_pre", "frame_change_post", "save_pre", "save_post"):
        lst = getattr(bpy.app.handlers, lst_name)
        for i, fn in enumerate(list(lst)):
            if getattr(fn, "_0468", False):
                continue
            name = f"{lst_name}:{getattr(fn, '__module__', '?')}.{getattr(fn, '__name__', '?')}"

            def w(*a, _fn=fn, _name=name):
                t0 = time.perf_counter()
                try:
                    return _fn(*a)
                finally:
                    c = HT.setdefault(_name, [0, 0.0])
                    c[0] += 1
                    c[1] += time.perf_counter() - t0
            w._0468 = True
            w._persistent = True
            lst[i] = bpy.app.handlers.persistent(w)


DRAWS: list = []


def _draw_mark():
    DRAWS.append(time.perf_counter())


SPANS: dict = {}


def time_fn(modname, fname):
    m = mod(modname)
    real = getattr(m, fname)

    def w(*a, **k):
        t0 = time.perf_counter()
        try:
            return real(*a, **k)
        finally:
            SPANS.setdefault(f"{modname}.{fname}", []).append(round(time.perf_counter() - t0, 4))
    setattr(m, fname, w)


def prof_text(pr, n=60):
    out = io.StringIO()
    st = pstats.Stats(pr, stream=out)
    st.sort_stats("cumulative").print_stats(n)
    out.write("\n\n==== by own time ====\n")
    st.sort_stats("tottime").print_stats(40)
    return out.getvalue()


def prof_total(pr):
    st = pstats.Stats(pr)
    return st.total_tt


# ---------------------------------------------------------------------------------------------------------------------
# steps
# ---------------------------------------------------------------------------------------------------------------------

STEPS = []
S: dict = {}


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="ESC", value="PRESS", x=900, y=600)
    win.event_simulate(type="ESC", value="RELEASE", x=900, y=600)
    bpy.context.preferences.system.use_region_overlap = False
    try:
        P = mod("blender.panels")
        P.open_to("FRESING_PT_joints")          # 4 Motion > Joints open, as when the owner pressed Add rotate joint
    except Exception:  # noqa: BLE001
        log("open_to failed", traceback.format_exc()[-300:])
    if "noundo" in OPTS:
        bpy.context.preferences.edit.use_global_undo = False
    fx = [o for o in OPTS if o == "fix" or o.startswith("fix=")]
    if fx:
        import importlib.util
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proto_fix.py")
        spec = importlib.util.spec_from_file_location("proto_fix_0468", path)
        pf = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(pf)
        S["proto"] = pf
        R["fixes"] = pf.install(pkg(), fx[0].split("=", 1)[1] if "=" in fx[0] else "A,B,C")
        log("prototype fixes", R["fixes"])
    sc = bpy.context.scene
    R["parts"] = sum(1 for o in sc.objects if o.get("fr_kind") == "part")
    R["objects"] = len(bpy.data.objects)
    R["opts"] = sorted(OPTS)
    R["undo_steps"] = bpy.context.preferences.edit.undo_steps
    R["global_undo"] = bpy.context.preferences.edit.use_global_undo
    log("start", R["parts"], "parts", R["objects"], "objects", "opts", OPTS)
    return 3.0


def aim_at(target, normal_dir, dist=7.0):
    """The view looks at ``target`` from ``normal_dir`` (world), ``dist`` m away."""
    win, area, region = ui()
    rv3d = region.data
    d = Vector(normal_dir).normalized()
    rv3d.view_perspective = "PERSP"
    rv3d.view_location = Vector(target)
    rv3d.view_distance = dist
    rv3d.view_rotation = (d).to_track_quat("Z", "Y")
    region.tag_redraw()


HUB_DIRS = [(0.0, 1.0, 1.0), (1.0, 1.0, 1.0), (-1.0, 1.0, 1.0), (0.0, -1.0, 1.0), (1.0, -1.0, 1.0), (0.3, 1.0, 0.4)]


@step
def s_aim():
    hub = part("WHEEL HUB WH-800")
    c = hub.matrix_world.translation.copy()
    S["hub"] = hub.name
    S["dir_i"] = S.get("dir_i", -1) + 1
    d = Vector(HUB_DIRS[S["dir_i"] % len(HUB_DIRS)]).normalized()
    # a point on the hub's round side, 0.4 m from its middle along its axis (clear of the spokes), towards the camera
    ax = (hub.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
    side = 1.0 if d.dot(ax) >= 0 else -1.0
    radial = d - ax * d.dot(ax)
    radial.normalize()
    S["spot"] = c + ax * (0.4 * side) + radial * 0.4
    aim_at(S["spot"], d, 6.0)
    return 0.5


@step
def s_check_aim():
    x, y = to_window(S["spot"])
    o, d = ray_at(x, y)
    hover = mod("blender.hover")
    h = hover.look(bpy.context.scene, bpy.context.evaluated_depsgraph_get(), o, d)
    log("aim", S["dir_i"], h.part, h.text, round(h.ms, 1), "ms")
    if h.part != S["hub"] or "Shaft" not in h.text:
        if S["dir_i"] < len(HUB_DIRS) - 1:
            return ("goto", s_aim)
        R["notes"].append(f"no clean view of the hub's side: {h.text}")
    S["xy"] = (x, y)
    R["steps"]["hover look (no window) ms"] = round(h.ms, 1)
    return 0.3


@step
def s_select():
    x, y = S["xy"]
    S["t0"] = time.perf_counter()
    click(x, y)
    return 0.0


@step
def s_selected():
    R["steps"]["select a part (click -> window back) s"] = round(time.perf_counter() - S["t0"], 3)
    act = bpy.context.view_layer.objects.active
    if (act is None or act.name != S["hub"]) and "asclicked" not in OPTS:
        # Blender's own selection (drawn ids) took another part than the ray: select the hub as that click would
        R["notes"].append(f"the click selected {act.get('fr_name', act.name) if act else None}; the hub selected instead")
        for o in bpy.context.selected_objects:
            o.select_set(False)
        hub = bpy.data.objects[S["hub"]]
        hub.select_set(True)
        bpy.context.view_layer.objects.active = hub          # the selection handler (msgbus) takes its subassembly
        return ("goto", s_selected_again)
    return s_selected_log()


def s_selected_log():
    movers = mod("blender.ops_motion").selected_movers(bpy.context)
    R["movers"] = [m.get("fr_name", m.name) for m in movers]
    tm = mod("blender.tree_maps").Maps()
    R["mover parts"] = sum(1 for m in movers for d in [m, *tm.children_recursive(m)] if d.get("fr_kind") == "part")
    n = len([o for o in bpy.context.selected_objects])
    log("selected", R["movers"], n, "objects selected", R["steps"]["select a part (click -> window back) s"])
    return 0.5


@step
def s_selected_again():
    return s_selected_log()


def start_picker():
    S["t0"] = time.perf_counter()
    with override():
        res = bpy.ops.fresing.joint_pick_axis("INVOKE_DEFAULT", mode="NEW", kind="ROTATE")
    return res


@step
def s_picker():
    res = start_picker()
    R["steps"]["Add rotate joint button (picker starts) s"] = round(time.perf_counter() - S["t0"], 3)
    log("picker", res)
    return 0.3


HOVERS: list = []


@step
def s_hover():
    x, y = S["xy"]
    S["hover_moves"] = S.get("hover_moves", 0) + 1
    move_to(x + (S["hover_moves"] % 3) - 1, y)
    S["t0"] = time.perf_counter()
    return 0.0


@step
def s_hover_after():
    hover = mod("blender.hover")
    h = hover._S.get("hover")
    HOVERS.append((round(time.perf_counter() - S["t0"], 3), round(getattr(h, "ms", -1), 1), getattr(h, "text", "")))
    if S["hover_moves"] < 6:
        return ("goto", s_hover)
    log("hover", HOVERS)
    R["steps"]["hover move -> window back s (each)"] = [x[0] for x in HOVERS]
    R["steps"]["hover look ms (each)"] = [x[1] for x in HOVERS]
    R["hover_text"] = HOVERS[-1][2]
    return 0.3


def instrument():
    wrap_handlers()
    for m, f in (("blender.joint_show", "_draw"), ("blender.joint_show", "joint_parts"), ("blender.joints", "create"), ("blender.joints", "cad_pose"), ("blender.hover", "pick"),
                 ("blender.joints", "axis_from_hit"), ("blender.joints", "stack_info")):
        try:
            time_fn(m, f)
        except Exception:  # noqa: BLE001
            log("cannot time", m, f)
    win, area, region = ui()
    S["dh"] = bpy.types.SpaceView3D.draw_handler_add(_draw_mark, (), "WINDOW", "POST_PIXEL")


@step
def s_click():
    instrument()
    HT.clear()
    DRAWS.clear()
    x, y = S["xy"]
    pr = cProfile.Profile()
    S["pr"] = pr
    S["joints_before"] = len(bpy.context.scene.fresing.joints)
    S["t0"] = time.perf_counter()
    pr.enable()
    win = bpy.context.window_manager.windows[0]
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    return 0.0


def finish_click(label):
    t = time.perf_counter() - S["t0"]
    pr = S["pr"]
    pr.disable()
    py = prof_total(pr)
    sc = bpy.context.scene
    made = len(sc.fresing.joints) - S["joints_before"]
    first_draw = round(DRAWS[0] - S["t0"], 3) if DRAWS else None
    made_at = round(S.get("t_made", 0) - S["t0"], 3)
    try:
        j = sc.fresing.joints[-1]
        tm = mod("blender.tree_maps").Maps()
        R["joint members"] = [m.obj.get("fr_name", m.obj.name) for m in j.members if m.obj]
        R["joint moves parts"] = sum(1 for m in j.members if m.obj for d in [m.obj, *tm.children_recursive(m.obj)]
                                     if d.get("fr_kind") == "part")
    except Exception:  # noqa: BLE001
        log("members", traceback.format_exc()[-300:])
    row = {"click -> window back s": round(t, 3), "python (profiled) s": round(py, 3),
           "blender's own s (rest)": round(t - py, 3), "joints made": made, "joint there (timer saw it) s": made_at, "first 3D-view draw after s": first_draw,
           "draws": len(DRAWS), "spans s": {k: v for k, v in SPANS.items()},
           "handlers s": {k: [v[0], round(v[1], 3)] for k, v in sorted(HT.items(), key=lambda kv: -kv[1][1]) if v[1] > 0.001},
           "message": sc.fresing.last_message}
    R["steps"][label] = row
    with open(os.path.join(OUT, f"{label.replace(' ', '_')}_{R['parts']}.prof.txt"), "w") as fh:
        fh.write(prof_text(pr))
    pr.dump_stats(os.path.join(OUT, f"{label.replace(' ', '_')}_{R['parts']}.prof"))
    SPANS.clear()
    if S.get("proto") is not None:
        row["prototype B"] = list(S["proto"].STATE.get("b", []))
    log(label, json.dumps(row)[:900])


@step
def s_clicked():
    done = len(bpy.context.scene.fresing.joints) > S["joints_before"]
    if done and "t_made" not in S:
        S["t_made"] = time.perf_counter()
    drawn = any(t > S.get("t_made", 1e30) for t in DRAWS)
    if (not done or not drawn) and time.perf_counter() - S["t0"] < 1800:
        S["waits"] = S.get("waits", 0) + 1
        return ("goto", s_clicked)        # the click not handled yet: look again
    R["steps"]["timer looks before the joint was there"] = S.get("waits", 0)
    finish_click("joint click")
    return 1.0


# after the click, a person moves the mouse: over the view (to look) and over the side panel (to the joint's value).
# Each move is its own step; we count the 3D view's redraws and how long each move keeps the window busy.
AFTER = []


@step
def s_after_move():
    win, area, region = ui()
    k = S.get("after_k", 0)
    S["after_k"] = k + 1
    if k < 6:
        x, y = region.x + 200 + 180 * k, region.y + 300 + 60 * k          # across the view
        where = "view"
    else:
        side = next(r for r in area.regions if r.type == "UI")
        x, y = side.x + side.width // 2, side.y + side.height - 200 - 40 * (k - 6)
        where = "side panel"
    S["d0"] = len(DRAWS)
    S["sp0"] = len(SPANS.get("blender.joint_show._draw", []))
    S["t0"] = time.perf_counter()
    move_to(x, y)
    S["where"] = where
    return 0.0


@step
def s_after_moved():
    t = time.perf_counter() - S["t0"]
    draws = SPANS.get("blender.joint_show._draw", [])[S["sp0"]:]
    AFTER.append({"where": S["where"], "busy s": round(t, 3), "3D view draws": len(DRAWS) - S["d0"],
                  "joint highlight draw s": draws})
    if S["after_k"] < 10:
        return ("goto", s_after_move)
    R["steps"]["mouse moves after the joint"] = AFTER
    R["steps"]["mouse moves after: total busy s"] = round(sum(a["busy s"] for a in AFTER), 2)
    log("after", json.dumps(AFTER))
    return 0.2


# ---- a second joint the same way (the A-frame), when asked ----------------------------------------------------------

@step
def s_second_aim():
    if "second" not in OPTS:
        return ("goto", s_everyday)
    try:
        ob = part("A-FRAME LEG AF-1")
    except IndexError:
        names = sorted({o.get("fr_name", "") for o in bpy.context.scene.objects if "A-FRAME" in o.get("fr_name", "")})
        log("A-frame names", names[:20])
        R["notes"].append("second joint: no A-frame leg found")
        return ("goto", s_everyday)
    S["second"] = ob
    return 0.1


@step
def s_everyday():
    if "everyday" not in OPTS:
        return ("goto", s_end)
    ev = importlib_everyday()
    try:
        import types
        ev.run(R, S, types.SimpleNamespace(**globals()))
    except Exception:  # noqa: BLE001
        R["notes"].append("everyday failed: " + traceback.format_exc()[-800:])
        log(traceback.format_exc())
    return 0.5


def importlib_everyday():
    import importlib.util
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "everyday.py")
    spec = importlib.util.spec_from_file_location("everyday_0468", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@step
def s_end():
    with open(os.path.join(OUT, f"joint_{R['parts']}{'_' + '_'.join(sorted(OPTS)) if OPTS else ''}.json"), "w") as fh:
        json.dump(R, fh, indent=1)
    log("DONE")
    bpy.context.preferences.system.use_region_overlap = True
    bpy.context.preferences.edit.use_global_undo = True
    bpy.ops.wm.quit_blender()
    return None


def runner():
    i = S.get("i", 0)
    if i >= len(STEPS):
        return None
    try:
        res = STEPS[i]()
    except Exception:  # noqa: BLE001
        log("FAILED in", STEPS[i].__name__, traceback.format_exc())
        R["notes"].append(f"failed in {STEPS[i].__name__}: {traceback.format_exc()[-600:]}")
        S["i"] = STEPS.index(s_end)
        return 0.5
    if isinstance(res, tuple) and res[0] == "goto":
        S["i"] = STEPS.index(res[1])
        return 0.05
    S["i"] = i + 1
    return res


__file__ = os.path.abspath(sys.argv[sys.argv.index("--python") + 1]) if "--python" in sys.argv else __file__
bpy.app.timers.register(runner, first_interval=4.0)
