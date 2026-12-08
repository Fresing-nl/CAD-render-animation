"""Task 0562 (findings only): the CAD-like mode drafts (``cad_modes.py``) applied to the running app at run time, the way
0549's modes would be (a base preset, then the fields from the mode's table, then the app colour as at every start) –
pictures and the switching cost.

    BLENDER_USER_RESOURCES=~/fr_user FRESING_WORKSPACE_START="All functions" P562_MODE=cool_light \
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \
        --app-template fresing_render --enable-event-simulate --python tasks/0562/shots562.py

Env: P562_OUT (folder), P562_MODE (a key of ``cad_modes.DRAFTS`` / ``REFERENCE``), P562_MODEL (a STEP file; default the
test crane), P562_TIME=1 (switch every draft in turn six times: ms, depsgraph updates, the project's dirty flag).
"""

import importlib.util
import json
import os
import subprocess
import sys
import time
import traceback

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("P562_OUT", os.path.expanduser("~/p562"))
MODE = os.environ.get("P562_MODE", "cool_light")
CRANE = os.path.join(HERE, "..", "..", "tests", "data", "test_crane_a.step")
MODEL = os.environ.get("P562_MODEL", CRANE)
IS_CRANE = os.path.abspath(MODEL) == os.path.abspath(CRANE)
TAG = MODE + ("" if IS_CRANE else "_stress")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, f"log_{TAG}.txt"), "w")
INFO: dict = {"mode": MODE, "model": os.path.basename(MODEL), "shots": {}}
PRESETS = os.path.join(bpy.utils.resource_path("LOCAL"), "scripts", "presets", "interface_theme")

_spec = importlib.util.spec_from_file_location("cad_modes", os.path.join(HERE, "cad_modes.py"))
M = importlib.util.module_from_spec(_spec)
sys.modules["cad_modes"] = M
_spec.loader.exec_module(M)
DRAFTS = {d.key: d for d in M.REFERENCE + M.DRAFTS}
BASES = M.bases()


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[P562]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def mod(name):
    import importlib
    for pkg in ("bl_ext.user_default.fresing_render", "fresing_render"):
        try:
            return importlib.import_module(pkg + "." + name)
        except ImportError:
            continue
    raise ImportError(name)


def areas():
    win = next(w for w in bpy.context.window_manager.windows if w.screen and any(
        a.type == "VIEW_3D" for a in w.screen.areas))
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    sidebar = next(r for r in area.regions if r.type == "UI")
    tools = next((r for r in area.regions if r.type == "TOOLS"), None)
    return win, area, region, sidebar, tools


def override(which="WINDOW"):
    win, area, region, sb, tools = areas()
    reg = {"WINDOW": region, "UI": sb, "TOOLS": tools}[which]
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=reg, scene=win.scene)


def redraw():
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            a.tag_redraw()


# ---------------------------------------------------------------------------------------------------------------------
# applying a draft: what 0549b / 0549c's blender/modes.py would do
# ---------------------------------------------------------------------------------------------------------------------

def _owner(th, path):
    *parts, last = path.split(".")
    o = th
    for p in parts:
        o = getattr(o, p)
    return o, last


def apply(key: str) -> dict:
    """Base preset, the draft's table, the app colour. Returns the times (ms) of the parts."""
    d = DRAFTS[key]
    t0 = time.perf_counter()
    bpy.ops.script.execute_preset(filepath=os.path.join(PRESETS, f"Blender_{d.base}.xml"),
                                  menu_idname="USERPREF_MT_interface_theme_presets")
    t1 = time.perf_counter()
    table = M.theme_of(d, BASES)
    th = bpy.context.preferences.themes[0]
    n = 0
    for path, v in table.items():
        try:
            o, last = _owner(th, path)
        except AttributeError:
            continue
        cur = getattr(o, last)
        if isinstance(v, str) and v.startswith("#"):
            rgb = M.C.floats(v)
            new = tuple(rgb) + tuple(cur)[3:]
            if tuple(round(x, 4) for x in cur) != tuple(round(x, 4) for x in new):
                setattr(o, last, new)
                n += 1
        elif cur != v:
            setattr(o, last, v)
            n += 1
    t2 = time.perf_counter()
    mod("blender.app_colour").apply(force=True)
    t3 = time.perf_counter()
    return dict(preset_ms=round((t1 - t0) * 1000, 1), table_ms=round((t2 - t1) * 1000, 2),
                app_colour_ms=round((t3 - t2) * 1000, 2), fields_set=n)


# ---------------------------------------------------------------------------------------------------------------------
# steps
# ---------------------------------------------------------------------------------------------------------------------

STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region, sb, tools = areas()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 1.0


@step
def s_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    INFO["import_started"] = time.time()
    log("import", MODEL, res)
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    INFO["import_s"] = round(time.time() - INFO["import_started"], 1)
    INFO["objects"] = len(bpy.context.scene.objects)
    log("imported in", INFO["import_s"], "s;", INFO["objects"], "objects")
    return 2.0


def _crane_parts(prefix):
    return [o for o in bpy.context.scene.objects if o.get("fr_name", "").startswith(prefix) and o.type == "MESH"]


@step
def s_state():
    sc = bpy.context.scene
    if IS_CRANE:
        mod("blender.tour")._boom_joint(sc)
        for o in sc.objects:
            o.select_set(o.get("fr_name", "").startswith(("BOOM", "PEDESTAL", "HYDRAULIC", "BASE")))
        with override():
            bpy.ops.view3d.view_selected()
        for o in bpy.context.selected_objects:
            o.select_set(False)
    else:
        with override():
            bpy.ops.view3d.view_all()
    return 1.0


@step
def s_timing():
    if os.environ.get("P562_TIME") != "1":
        return 0.1
    counts = {"n": 0, "ids": 0}

    def h(scene, depsgraph):
        counts["n"] += 1
        counts["ids"] += len(depsgraph.updates)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"timing_{TAG}.blend"))
    except Exception:  # noqa: BLE001
        log("save failed:", traceback.format_exc().splitlines()[-1])
    INFO["dirty_before"] = bool(bpy.data.is_dirty)
    bpy.app.handlers.depsgraph_update_post.append(h)
    rows = []
    try:
        for key in ("cool_light", "dark", "soft_light", "cool_dark", "fresing_light", "dark") * 2:
            counts.update(n=0, ids=0)
            t = apply(key)
            t1 = time.perf_counter()
            with override():
                bpy.ops.wm.redraw_timer(type="DRAW_WIN", iterations=1)
            t["redraw_ms"] = round((time.perf_counter() - t1) * 1000, 1)
            rows.append(dict(to=key, **t, depsgraph_updates=counts["n"], ids_updated=counts["ids"],
                             is_dirty=bool(bpy.data.is_dirty)))
            log("time", json.dumps(rows[-1]))
        # the gradient alone: SINGLE_COLOR <-> LINEAR on the same colours, redraw each (does a gradient cost a redraw?)
        g = bpy.context.preferences.themes[0].view_3d.space.gradients
        red = []
        for typ in ("SINGLE_COLOR", "LINEAR", "RADIAL") * 3:
            g.background_type = typ
            t1 = time.perf_counter()
            with override():
                bpy.ops.wm.redraw_timer(type="DRAW", iterations=3)
            red.append((typ, round((time.perf_counter() - t1) * 1000 / 3, 1)))
        INFO["redraw_by_background"] = red
        log("redraw by background", red)
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(h)
    INFO["times"] = rows
    return 0.5


@step
def s_mode():
    INFO["apply"] = apply(MODE)
    th = bpy.context.preferences.themes[0]
    g = th.view_3d.space.gradients
    INFO["live"] = dict(background_type=g.background_type, top=M.C.hexc(M.C.rgb(g.high_gradient)),
                        bottom=M.C.hexc(M.C.rgb(g.gradient)), selected=M.C.hexc(M.C.rgb(th.view_3d.object_selected)),
                        outline_width=th.view_3d.outline_width,
                        accent=mod("blender.app_colour").theme_colour())
    log("mode", MODE, json.dumps(INFO["apply"]), json.dumps(INFO["live"]))
    return 2.0


# ---------------------------------------------------------------------------------------------------------------------
# the shots
# ---------------------------------------------------------------------------------------------------------------------

def _region_box():
    win, area, region, sb, tools = areas()
    return dict(window=[win.width, win.height],
                ui=[sb.x, win.height - (sb.y + sb.height), sb.width, sb.height],
                tools=[tools.x, win.height - (tools.y + tools.height), tools.width, tools.height] if tools else None,
                view=[region.x, win.height - (region.y + region.height), region.width, region.height])


def _box_of(objs):
    """The objects' box on screen (window pixels, top-left origin)."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    win, area, region, sb, tools = areas()
    rv = area.spaces.active.region_3d
    pts = []
    for o in objs:
        for c in o.bound_box:
            p = location_3d_to_region_2d(region, rv, o.matrix_world @ Vector(c))
            if p is not None:
                pts.append((region.x + p.x, win.height - (region.y + p.y)))
    if not pts:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return [int(min(xs)), int(min(ys)), int(max(xs) - min(xs)), int(max(ys) - min(ys))]


def _grab(name, focus=None):
    full = os.path.join(OUT, f"{TAG}_{name}.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    INFO["shots"][name] = dict(_region_box(), focus=focus)
    log("shot", name, focus)


def _open(section=None):
    panels = mod("blender.panels")
    panels.OPEN.clear()
    panels.OPEN.update(panels.DEFAULT_OPEN)
    if section is not None:
        panels.open_to(panels.SECTIONS[section])


def _cleanup():
    for name, fn in (("blender.joint_show", "clear"), ("blender.clash", "hide_red")):
        try:
            getattr(mod(name), fn)()
        except Exception:  # noqa: BLE001
            pass
    try:
        mod("blender.measure").settings(bpy.context.scene).items.clear()
    except Exception:  # noqa: BLE001
        pass
    for o in bpy.context.selected_objects:
        o.select_set(False)


FOCUS = {}


def sel_part():
    sc = bpy.context.scene
    parts = _crane_parts("BOOM") if IS_CRANE else [o for o in sc.objects if o.type == "MESH"][200:260]
    for o in parts[:3] if IS_CRANE else parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    FOCUS["now"] = _box_of(parts[:3] if IS_CRANE else parts)


def joint_shown():
    sc = bpy.context.scene
    js = mod("blender.joint_show")
    if len(sc.fresing.joints):
        sc.fresing.joints_index = 0                         # the list's own row (joint_show.still_wanted)
        try:
            mod("blender.panels").open_to("FRESING_PT_joints")  # its panel open, or the show ends at once
        except Exception:  # noqa: BLE001
            log("open_to joints:", traceback.format_exc().splitlines()[-1])
        js.show(sc, "joint", sc.fresing.joints[0].name)
    FOCUS["now"] = _box_of(_crane_parts("BOOM")[:3]) if IS_CRANE else None


def measure_clash():
    sc = bpy.context.scene
    me = mod("blender.measure")
    cm = __import__(me.__name__.rsplit(".", 2)[0] + ".core.measure", fromlist=["Pick"])
    parts = _crane_parts("BASE") or [o for o in sc.objects if o.type == "MESH"]
    ob = parts[0]
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    a, b = min(bb, key=lambda v: (v.x, v.y, v.z)), max(bb, key=lambda v: (v.x, v.y, v.z))
    me.add(sc, "DISTANCE", [(ob, me.to_local(ob, cm.Pick(p=tuple(a), what="corner"))),
                            (ob, me.to_local(ob, cm.Pick(p=tuple(b), what="corner")))])
    red = (_crane_parts("HYDRAULIC") or parts)[:2]
    mod("blender.clash").show_red(sc, [o.name for o in red])
    FOCUS["now"] = _box_of([ob] + red)


def hover_pick():
    with override():
        bpy.ops.fresing.joint_pick_axis("INVOKE_DEFAULT")
    win, area, region, sb, tools = areas()
    boom = _crane_parts("BOOM")
    if boom:
        from bpy_extras.view3d_utils import location_3d_to_region_2d
        c = sum((boom[0].matrix_world @ Vector(v) for v in boom[0].bound_box), Vector()) / 8
        p = location_3d_to_region_2d(region, area.spaces.active.region_3d, c)
        if p is not None:
            x, y = int(region.x + p.x), int(region.y + p.y)
            FOCUS["now"] = [x - 260, win.height - y - 200, 520, 400]
            FOCUS["mouse"] = (x, y)
            for dx in (0, 2, 4, 6):
                win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + dx, y=y)


def hover_again():
    win = areas()[0]
    x, y = FOCUS.get("mouse", (0, 0))
    for dx in (7, 8):
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + dx, y=y + 1)


def hover_end():
    win, area, region, sb, tools = areas()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 50, y=region.y + 50)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 50, y=region.y + 50)


SHOTS = [("window", [], None, []), ("panel_step4", [], 3, [])]
ONLY = [x for x in os.environ.get("P562_ONLY", "").split(",") if x]
if IS_CRANE:
    SHOTS += [("selected", [sel_part], 1, []), ("joint", [joint_shown], 3, []),
              ("measure_clash", [measure_clash], None, []), ("hover", [hover_pick], 3, [hover_again])]
else:
    SHOTS += [("selected", [sel_part], 1, [])]
if ONLY:
    SHOTS = [x for x in SHOTS if x[0] in ONLY]
_k = [0]
PH = 4


@step
def s_shots():
    if _k[0] >= len(SHOTS) * PH:
        return 0.5
    i, phase = divmod(_k[0], PH)
    name, before, section, middle = SHOTS[i]
    win, area, region, sb, tools = areas()
    try:
        if phase == 0:
            FOCUS.clear()
            _open(section)
            for fn in before:
                fn()
        elif phase == 1:
            for fn in middle:
                fn()
        elif phase == 3:
            _grab(name, FOCUS.get("now"))
            if name == "hover":
                hover_end()
            _cleanup()
    except Exception:  # noqa: BLE001
        log("ERROR in shot", name, phase, traceback.format_exc())
    if name != "hover":
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + region.width - 40,
                           y=region.y + 40 + _k[0] % 3)
    redraw()
    _k[0] += 1
    return "again"


@step
def s_quit():
    INFO.pop("import_started", None)
    with open(os.path.join(OUT, f"info_{TAG}.json"), "w") as fh:
        json.dump(INFO, fh, indent=1)
    LOG.close()
    bpy.ops.wm.quit_blender()


_i = [0]
_wait = [0.0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        r = 0.5
    if r == "again":
        if _k[0] >= len(SHOTS) * PH:
            _i[0] += 1
        return 1.2
    if r == "wait":
        if not _wait[0]:
            _wait[0] = time.time()
        if time.time() - _wait[0] > 1500:
            log(fn.__name__, "timeout")
            _i[0] += 1
        return 2.0
    _wait[0] = 0.0
    _i[0] += 1
    return r


bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
