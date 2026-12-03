"""Task 0480: the exploded-views window prototype in the real app – clicks, a drag, Ctrl+Z, the slider, pictures.

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \
        --app-template fresing_render --enable-event-simulate --python tasks/0480/proto_app.py

Env: FLOW=crane|spindle|merged (one per run), XV_OUT (folder, default /tmp/xv0480). Writes full-screen pictures
(2560 x 1440) and ``flow_<flow>.json`` (what was checked, the times). Everything the user does is a simulated event
(a click in the main 3D view, mouse moves for the drag, Ctrl+Z) or the button's own operator.
"""
import json
import os
import subprocess
import sys
import time
import traceback

import bpy
from mathutils import Vector

FLOW = os.environ.get("FLOW", "crane")
OUT = os.environ.get("XV_OUT", "/tmp/xv0480")
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
DATA = os.path.join(HERE, "..", "..", "fresing_render", "data")
MODEL = {"crane": "test_crane_a.step", "merged": "test_crane_a.step", "spindle": "test_sequence.step"}[FLOW]
RES = {"flow": FLOW, "checks": {}, "times": {}}
LOG = open(os.path.join(OUT, f"flow_{FLOW}.log"), "w")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[XV]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def pkg():
    import addon_utils
    return next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def main_win():
    return bpy.context.window_manager.windows[0]


def main_view():
    w = main_win()
    area = max((a for a in w.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return w, area, region


def override():
    w, area, region = main_view()
    return bpy.context.temp_override(window=w, screen=w.screen, area=area, region=region, scene=w.scene)


def xv_windows():
    return [w for w in bpy.context.window_manager.windows if w.screen.get("fr_form") == "fresing.xv_window"]


def draw_all():
    for _ in range(3):
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                a.tag_redraw()
        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        time.sleep(0.05)


def shot(name):
    draw_all()
    p = os.path.join(OUT, f"{FLOW}_{name}.png")
    subprocess.run(["import", "-window", "root", p], check=False)
    log("shot", p)
    return p


def ob(name):
    return next(o for o in bpy.context.scene.objects if o.get("fr_name") == name)


def screen_xy(o):
    """The window coordinates of a part's middle in the main 3D view."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    bpy.context.view_layer.update()          # places set by the window this tick
    w, area, region = main_view()
    me = o.data
    import numpy as np
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    c = Vector(co.reshape(-1, 3).mean(axis=0).tolist())
    p = location_3d_to_region_2d(region, area.spaces.active.region_3d, o.matrix_world @ c)
    return int(region.x + p.x), int(region.y + p.y)


def click(x, y, win=None):
    win = win or main_win()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)


# ---------------------------------------------------------------------------------------------------------------
# a list of steps run one per timer tick (events are handled between ticks)
# ---------------------------------------------------------------------------------------------------------------

STEPS = []


def step(delay=0.6):
    def deco(fn):
        STEPS.append((fn, delay))
        return fn
    return deco


def run_steps():
    if not STEPS:
        finish()
        return None
    fn, delay = STEPS.pop(0)
    try:
        log("step", fn.__name__)
        again = fn()
        if again:                       # a step that waits returns True: run it again later
            STEPS.insert(0, (fn, delay))
    except Exception:
        log(traceback.format_exc())
        RES["error"] = traceback.format_exc().splitlines()[-1]
        finish()
        return None
    return delay


XV = {}


def frame(scale=1.0, names=None, rot=(1.13, 0.0, 0.70)):
    """The main view on the model (or on the parts under these names): a three-quarter view from the front right."""
    import numpy as np
    from mathutils import Euler
    sc = bpy.context.scene
    bpy.context.view_layer.update()
    pts = []
    keep = None
    if names:
        keep = set()
        stack = [ob(n) for n in names]
        while stack:
            o = stack.pop()
            keep.add(o.name)
            stack.extend(o.children)
    for o in sc.objects:
        if o.type == "MESH" and o.get("fr_kind") == "part" and (keep is None or o.name in keep):
            m = np.array(o.matrix_world)
            pts.append(np.array([c[:] for c in o.bound_box]) @ m[:3, :3].T + m[:3, 3])
    p = np.concatenate(pts)
    lo, hi = p.min(axis=0), p.max(axis=0)
    w, area, region = main_view()
    rv = area.spaces.active.region_3d
    rv.view_perspective = "PERSP"
    rv.view_rotation = Euler(rot).to_quaternion()
    rv.view_location = Vector(((lo + hi) / 2).tolist())
    rv.view_distance = float(np.linalg.norm(hi - lo)) * 1.25 * scale


@step(1.0)
def s_start():
    w = main_win()
    w.event_simulate(type="ESC", value="PRESS", x=1200, y=700)
    w.event_simulate(type="ESC", value="RELEASE", x=1200, y=700)
    bpy.context.preferences.system.use_region_overlap = False
    mod("blender.workspaces").use_all(bpy.context.scene)


@step(1.0)
def s_import():
    kw = {"merge": True, "merge_level": 1} if FLOW == "merged" else {}
    path = os.path.abspath(os.path.join(DATA, MODEL))
    if kw:                          # what the import window's "One object per sub-assembly" leaves for the build (0341)
        IS = mod("blender.import_settings")
        data = IS.defaults()
        data.update({"picked": [], "paint_look_changed": False})
        data.update(kw)
        data["leave"] = IS.leave_of(data)
        IS.PENDING[IS.path_key(path)] = data
    with override():
        res = bpy.ops.fresing.import_step(filepath=path, quality="draft")
    log("import", res, kw)


@step(0.5)
def s_wait_import():
    if bpy.context.scene.fresing.model_count == 0:
        return True
    import xviews
    xviews.register(pkg())
    XV["m"] = xviews
    sc = bpy.context.scene
    frame()
    sc.fresing.last_message = ""


@step(0.2)
def s_open_window():
    XV["t_open"] = time.perf_counter()
    with override():
        res = bpy.ops.fresing.xv_window("INVOKE_DEFAULT")
    log("open window", res)


@step(0.1)
def s_wait_window():
    if not xv_windows():
        if time.perf_counter() - XV["t_open"] > 20:
            raise RuntimeError("the window never opened")
        return True
    RES["times"]["window_open_s"] = round(time.perf_counter() - XV["t_open"], 2)
    RES["checks"]["window_opened"] = True
    w = xv_windows()[0]
    RES["window_px"] = [w.x, w.y, w.width, w.height]
    log("window", RES["window_px"], RES["times"]["window_open_s"])


def new_view(name, **kw):
    sc = bpy.context.scene
    with override():
        bpy.ops.fresing.xv_new()
    v = XV["m"].active_view(sc)
    v.name = name
    sc.fr_xv.quiet = True
    for k, val in kw.items():
        setattr(v, k, val)
    sc.fr_xv.quiet = False
    t = time.perf_counter()
    with override():
        bpy.ops.fresing.xv_explode()
    return v, time.perf_counter() - t


# ---------------------------------------------------------------------------------------------------------------
# the crane: by assembly level, a click, a level down, a drag, Ctrl+Z, a sub-assembly moved, the slider
# ---------------------------------------------------------------------------------------------------------------

if FLOW == "crane":
    @step(0.8)
    def c_explode():
        _v, dt = new_view("Crane – by level", kind="LEVELS", spread=0.8)
        RES["times"]["explode_s"] = round(dt, 4)
        new_view("Crane – radial", kind="RADIAL", spread=0.6)
        sc = bpy.context.scene
        sc.fr_xv.index = 0
        frame(1.35)
        shot("01_after_explode")

    @step(0.8)
    def c_click():
        sc = bpy.context.scene
        XV["n_win"] = len(bpy.context.window_manager.windows)
        x, y = screen_xy(ob("WHEEL"))
        XV["wheel_xy"] = (x, y)
        log("click wheel at", x, y)
        click(x, y)

    @step(0.8)
    def c_after_click():
        sc = bpy.context.scene
        x = sc.fr_xv
        log("clicked", x.clicked, "current", x.current, "active", bpy.context.view_layer.objects.active)
        RES["checks"]["click_reached_the_view"] = x.clicked.endswith("WHEEL#1") or x.clicked.endswith("WHEEL#2")
        RES["checks"]["one_click_picks"] = x.current
        RES["checks"]["window_still_open_after_click"] = bool(xv_windows()) and \
            len(bpy.context.window_manager.windows) == XV["n_win"]
        RES["checks"]["selected_after_click"] = len(bpy.context.selected_objects)
        shot("02_clicked_subassembly")
        # one level down: the wheel itself (the window's Level row)
        uid = x.clicked
        with override():
            bpy.ops.fresing.xv_level(uid=uid)
        shot("03_level_down_wheel")

    @step(0.3)
    def c_drag_start():
        x, y = XV["wheel_xy"]
        w = main_win()
        w.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
        XV["m"].STATS["drag_steps"] = []
        w2, area, region = main_view()
        with bpy.context.temp_override(window=w2, screen=w2.screen, area=area, region=region):
            res = bpy.ops.fresing.xv_drag("INVOKE_DEFAULT")
        log("drag", res)
        XV["drag_i"] = 0

    @step(0.05)
    def c_drag_moves():
        x, y = XV["wheel_xy"]
        i = XV["drag_i"]
        if i < 30:
            main_win().event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 2 * (i + 1), y=y + 1 * (i + 1))
            XV["drag_i"] = i + 1
            if i == 22:
                shot("04_dragging")
            return True
        sc = bpy.context.scene
        r = XV["m"].row_of(XV["m"].active_view(sc), sc.fr_xv.current)
        XV["drag_offset"] = tuple(r.offset) if r else None
        main_win().event_simulate(type="LEFTMOUSE", value="PRESS", x=x + 60, y=y + 30)
        main_win().event_simulate(type="LEFTMOUSE", value="RELEASE", x=x + 60, y=y + 30)

    @step(0.6)
    def c_drag_done():
        st = XV["m"].STATS.get("drag_steps", [])
        RES["times"]["drag_steps"] = len(st)
        RES["times"]["drag_step_ms_median"] = round(1000 * sorted(st)[len(st) // 2], 3) if st else None
        sc = bpy.context.scene
        r = XV["m"].row_of(XV["m"].active_view(sc), sc.fr_xv.current)
        RES["checks"]["drag_kept_offset_mm"] = [round(c * 1000, 1) for c in r.offset] if r else None
        # Ctrl+Z over the main view: the drag goes back
        w, area, region = main_view()
        x0, y0 = region.x + region.width // 2, region.y + region.height // 2
        main_win().event_simulate(type="MOUSEMOVE", value="NOTHING", x=x0, y=y0)
        main_win().event_simulate(type="Z", value="PRESS", x=x0, y=y0, ctrl=True)
        main_win().event_simulate(type="Z", value="RELEASE", x=x0, y=y0, ctrl=True)

    @step(0.8)
    def c_after_undo():
        sc = bpy.context.scene
        XV["m"].forget()
        v = XV["m"].active_view(sc)
        r = XV["m"].row_of(v, sc.fr_xv.current) if v else None
        RES["checks"]["ctrl_z_undoes_the_drag"] = (r is None) or (tuple(r.offset) != XV.get("drag_offset"))
        log("after undo: row", tuple(r.offset) if r else None, "views", len(sc.fr_xv.views))
        with override():
            bpy.ops.ed.redo()

    @step(0.8)
    def c_subassembly():
        sc = bpy.context.scene
        m = XV["m"]
        m.forget()
        m.show(sc)
        tro = ob("TROLLEY.ASM")
        ent = m._PLAN["plan"].get(tro, (Vector(), ""))[0]
        m.move_piece(sc, tro["fr_uid"], ent + Vector((0, 0, 0.5)))
        for w in [o for o in sc.objects if o.get("fr_name") == "WHEEL"]:      # both wheels out along their axles,
            _n, way = m.way_of(w)                                             # inside the trolley
            rl = m.rest_local(w).translation
            side = 1.0 if rl.dot(way) >= 0 else -1.0
            m.move_piece(sc, w["fr_uid"], way * side * 0.25)
        for name, d in (("BOOM.PIN", 0.45), ("BOOM.LUFF.PIN", -0.45)):
            pin = ob(name)
            _n, way = m.way_of(pin)
            m.move_piece(sc, pin["fr_uid"], (way or Vector((1, 0, 0))) * d)
        sc.fr_xv.clicked = next(o for o in sc.objects if o.get("fr_name") == "WHEEL")["fr_uid"]
        sc.fr_xv.current = tro["fr_uid"]
        m._DRAW["key"] = None
        frame(0.62, ["BOOM.ASM", "TROLLEY.ASM"], rot=(1.05, 0.0, 0.55))
        RES["checks"]["rows_after_moves"] = len(m.active_view(sc).parts)

    @step(0.8)
    def c_sub_shot():
        shot("05_moved_inside_subassembly")
        bpy.context.scene.fr_xv.current = ""
        shot("05b_moved_inside_no_overlay")

    @step(0.5)
    def c_slider():
        sc = bpy.context.scene
        for pc in (0, 50, 100):
            t = time.perf_counter()
            sc.fr_xv.position = pc
            RES["times"][f"slider_{pc}_s"] = round(time.perf_counter() - t, 4)
            shot(f"06_slider_{pc:03d}")
        sc.fr_xv.current = ""
        shot("07_final")

# ---------------------------------------------------------------------------------------------------------------
# the spindle unit: along the stack, three named views in the list, reopen = edit
# ---------------------------------------------------------------------------------------------------------------

if FLOW == "spindle":
    @step(0.8)
    def p_views():
        unit = ob("SPINDLE.UNIT")
        _v, dt = new_view("Spindle – along the stack", target=unit["fr_uid"], kind="STACK", spread=1.0)
        RES["times"]["explode_s"] = round(dt, 4)
        new_view("Spindle – radial", target=unit["fr_uid"], kind="RADIAL", spread=0.8)
        v, _dt = new_view("Service: bearings out", target=unit["fr_uid"], kind="STACK", spread=0.6)
        sc = bpy.context.scene
        for name in ("HOUSING", "COVER", "BASE PLATE"):
            try:
                o = ob(name)
            except StopIteration:
                continue
            r = v.parts.add()
            r.uid, r.keep = o["fr_uid"], True
        XV["m"].forget()
        sc.fr_xv.index = 0
        frame(1.5)
        shot("01_list_after_explode")
        sc.fr_xv.index = 2
        shot("02_service_view")
        sc.fr_xv.index = 0
        x, y = screen_xy(ob("PULLEY"))
        sc.fresing.pick_mode = "PART"
        click(x, y)
        XV["xy"] = (x, y)

    @step(0.8)
    def p_after_click():
        shot("03_clicked_pulley")

    @step(0.3)
    def p_check():
        sc = bpy.context.scene
        RES["checks"]["part_mode_click_picks"] = sc.fr_xv.current
        sc.fr_xv.current = ""
        sc.fr_xv.clicked = ""
        frame(1.2)

    @step(0.6)
    def p_slider():
        sc = bpy.context.scene
        for pc in (0, 50, 100):
            sc.fr_xv.position = pc
            shot(f"04_slider_{pc:03d}")

# ---------------------------------------------------------------------------------------------------------------
# a crane imported with "One object per sub-assembly" (0341): what the window shows for a merged one
# ---------------------------------------------------------------------------------------------------------------

if FLOW == "merged":
    @step(0.8)
    def m_explode():
        sc = bpy.context.scene
        merged = [o for o in sc.objects if o.get("fr_merged")]
        RES["merged_objects"] = [(o.get("fr_name"), o.get("fr_merged")) for o in merged]
        _v, dt = new_view("Crane – by level", kind="LEVELS", spread=0.8)
        RES["times"]["explode_s"] = round(dt, 4)
        RES["checks"]["pieces_placed"] = len(list(filter(None, sc.fr_xv.touched.split("\n"))))
        frame(1.35)
        shot("00_merged_exploded")

    @step(0.8)
    def m_click():
        sc = bpy.context.scene
        merged = [o for o in sc.objects if o.get("fr_merged")]
        boom = next((o for o in merged if "BOOM" in (o.get("fr_name") or "")), merged[0] if merged else None)
        x, y = screen_xy(boom)
        click(x, y)

    @step(0.8)
    def m_after():
        sc = bpy.context.scene
        RES["checks"]["merged_click_current"] = sc.fr_xv.current
        shot("01_merged_row")


def finish():
    RES["stats"] = {k: (v if not isinstance(v, list) else len(v)) for k, v in XV.get("m").STATS.items()} \
        if XV.get("m") else {}
    with open(os.path.join(OUT, f"flow_{FLOW}.json"), "w") as fh:
        json.dump(RES, fh, indent=1, default=str)
    log("done", json.dumps(RES, default=str))
    bpy.ops.wm.quit_blender()


bpy.app.timers.register(run_steps, first_interval=2.0)
