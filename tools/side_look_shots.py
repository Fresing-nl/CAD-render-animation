"""Pictures and timings of the side panel's look in the real app (task 0481a).

    BLENDER_USER_RESOURCES=~/fr_user FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \\
        --app-template fresing_render --enable-event-simulate --python tools/side_look_shots.py

Env: SL_OUT (folder, default ~/sl_shots), SL_TAG ("2560"), SL_MODEL (a STEP file; default the test crane),
SL_ONLY (comma list of shot names), SL_SHOTS=0 (no pictures), SL_TIME=1 (timings: crane / any model),
SL_SCALE (UI scale, e.g. 1.25). Each picture is the whole window (``<name>_<tag>_window.png``); ``crops`` in
``info_<tag>.json`` say where the side panel and the left panel are.
"""

import json
import os
import subprocess
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("SL_OUT", os.path.expanduser("~/sl_shots"))
TAG = os.environ.get("SL_TAG", "2560")
CRANE = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
MODEL = os.environ.get("SL_MODEL", CRANE)
IS_CRANE = os.path.abspath(MODEL) == os.path.abspath(CRANE)
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, f"log_{TAG}.txt"), "w")
ONLY = [s for s in os.environ.get("SL_ONLY", "").split(",") if s]
INFO: dict = {"shots": {}, "times": [], "model": os.path.basename(MODEL)}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[SL]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def mod(name):
    import importlib
    import sys
    for key in list(sys.modules):
        if key.endswith("fresing_render") and hasattr(sys.modules[key], "_all_classes"):
            return importlib.import_module(key + "." + name)
    raise ImportError(name)


def areas():
    win = bpy.context.window_manager.windows[0]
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
            for r in a.regions:
                r.tag_redraw()


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region, sb, tools = areas()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    if os.environ.get("SL_SCALE"):
        bpy.context.preferences.view.ui_scale = float(os.environ["SL_SCALE"])
    return 1.0


@step
def s_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    INFO["t_import"] = time.time()
    log("import", MODEL, res)
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    log("imported in", round(time.time() - INFO["t_import"], 1), "s;", len(bpy.context.scene.objects), "objects")
    return 2.0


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
        try:
            mod("blender.tour").set_up_cylinder(sc) if hasattr(mod("blender.tour"), "set_up_cylinder") else None
        except Exception as exc:  # noqa: BLE001
            log("cylinder set-up:", exc)
    else:
        with override():
            bpy.ops.view3d.view_all()
    win, area, region, sb, tools = areas()
    INFO["regions"] = dict(window=[win.width, win.height], ui=[sb.x, sb.y, sb.width, sb.height],
                           tools=[tools.x, tools.y, tools.width, tools.height] if tools else None)
    log("regions", INFO["regions"], "joints", len(sc.fresing.joints), "cylinders", len(sc.fresing.cylinders))
    return 1.0


M, SC, CYL, J = "FRESING_PT_motion", "FRESING_PT_scene", "FRESING_PT_cylinders", "FRESING_PT_joints"
CNC, MILL = "FRESING_PT_cnc", "FRESING_PT_milling"
LEFTS = ("FRESING_PT_hub", "FRESING_PT_favourites")
#        name, settings, open panels, open folds, extra
SHOTS = [
    ("closed", {}, [], [], {}),
    ("step4", {}, [M], [], {}),
    ("cyl", {}, [M, CYL] + list(LEFTS), ["fr_cylinder_setup"], {}),
    ("cnc", {}, [M, CNC, "FRESING_PT_cnc_rotary"], [], {}),
    ("three", {"side_one_open": False}, [M, J, CYL, "FRESING_PT_poses"], [], {}),
    ("step5", {}, [SC, "FRESING_PT_camera"], [], {}),
    ("step3", {}, ["FRESING_PT_looks", "FRESING_PT_find"], [], {}),
    ("tab4", {}, [CYL], ["fr_cylinder_setup"], {"tab": "4"}),
    ("blue", {"app_colour": (0.239, 0.545, 0.922)}, [M, CYL], ["fr_cylinder_setup"], {}),
    ("fallback", {"side_lines": False}, [M, CYL], ["fr_cylinder_setup"], {}),
    ("fallback_closed", {"side_lines": False}, [], [], {}),
    ("clicked_row", {}, [M, J], [], {"click": True}),
    ("lesson_button", {}, [M, J], [], {"lesson": "button"}),
    ("lesson_header", {}, [], [], {"lesson": "header"}),
]
if ONLY:
    SHOTS = [s for s in SHOTS if s[0] in ONLY]
_k = [0]
DEFAULTS = {"side_one_open": True, "side_lines": True, "app_colour": (0.278, 0.608, 0.161)}


def _settings(values):
    p = mod("blender.prefs").get()
    for k, v in {**DEFAULTS, **values}.items():
        setattr(p, k, v)


def _open(opened, folds, tab="ALL"):
    panels, ui = mod("blender.panels"), mod("blender.ui")
    panels.OPEN.clear()
    panels.OPEN.update(n for n in panels.DEFAULT_OPEN if panels.role(n) not in ("fn", "left"))
    panels.OPEN.update(opened)
    ui.FOLDS.clear()
    ui.FOLDS.update({k: True for k in folds})
    bpy.context.window_manager.fresing_tab = tab


def _scroll_top(which="UI"):
    with override(which):
        for _ in range(60):
            bpy.ops.view2d.scroll_up(deltax=0, deltay=200)


def _grab(name):
    full = os.path.join(OUT, f"{name}_{TAG}_window.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    return full


def _extra(extra, phase):
    hl = mod("blender.highlight")
    sc = bpy.context.scene
    if phase == "before":
        hl.clear()
        if extra.get("click") and len(sc.fresing.joints):
            try:
                sc.fresing.joints_index = -1
            except (ValueError, TypeError):
                pass
            sc.fresing.joints_index = 0                 # a clicked joint row: its parts shown (0476a)
        if extra.get("lesson") == "button":
            hl.set_look("button", "D")
            hl.point(panel=J, button="fresing.joint_pick_axis", text="Add rotate joint")
            hl.set_clock(0.75)
        elif extra.get("lesson") == "header":
            hl.set_look("section", "5")
            hl.point(panel=CYL, button="fresing.cylinder_remove")
            hl.set_clock(0.75)
    else:
        hl.clear()
        hl._S["clock"] = None
        if extra.get("click"):
            mod("blender.part_show").clear()


@step
def s_shots():
    if os.environ.get("SL_SHOTS") == "0" or _k[0] >= len(SHOTS) * 3:
        return 0.5
    i, phase = divmod(_k[0], 3)
    name, values, opened, folds, extra = SHOTS[i]
    win, area, region, sb, tools = areas()
    sl = mod("blender.side_look")
    if phase == 0:
        _settings(values)
        _open(opened, folds, extra.get("tab", "ALL"))
        _extra(extra, "before")
    elif phase == 1:
        _scroll_top("UI")
        if tools is not None:
            _scroll_top("TOOLS")
        sl.stats(reset=True)
    else:
        _grab(name)
        INFO["shots"][name] = dict(window=[win.width, win.height],
                                   ui=[sb.x, win.height - (sb.y + sb.height), sb.width, sb.height],
                                   tools=[tools.x, win.height - (tools.y + tools.height), tools.width, tools.height]
                                   if tools else None, stats=sl.stats(reset=True), off=sl.is_off())
        log("shot", name, json.dumps(INFO["shots"][name]["stats"]), sl.is_off())
        _extra(extra, "after")
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 600 + _k[0], y=region.y + 400)
    redraw()
    _k[0] += 1
    return "again" if _k[0] < len(SHOTS) * 3 else 0.5


def _time_region(which, n=20):
    """ms per redraw of one region (tagged before each redraw: an untagged redraw draws nothing – study 0481)."""
    win, area, region, sb, tools = areas()
    reg = {"UI": sb, "TOOLS": tools}[which]
    sl = mod("blender.side_look")
    sl.stats(reset=True)
    t0 = time.perf_counter()
    with override(which):
        for _ in range(n):
            reg.tag_redraw()
            bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
    ms = (time.perf_counter() - t0) * 1000 / n
    return ms, sl.stats(reset=True)


@step
def s_times():
    if not os.environ.get("SL_TIME"):
        return 0.1
    cases = [("lines", {}, 0), ("lines", {}, 1), ("lines", {}, 3), ("fallback", {"side_lines": False}, 0),
             ("fallback", {"side_lines": False}, 1), ("fallback", {"side_lines": False}, 3)]
    for look, values, n_open in cases:
        _settings({**values, "side_one_open": False})
        opened = [M] + [J, CYL, "FRESING_PT_poses"][:n_open] if n_open != 1 else [M, CYL]
        _open(opened, ["fr_cylinder_setup"] if n_open == 1 else [])
        _scroll_top("UI")
        _time_region("UI", 3)
        rounds = [_time_region("UI") for _ in range(2)]
        ms = sum(r[0] for r in rounds) / 2
        ov = sum(r[1]["ms"] for r in rounds) / 2
        INFO["times"].append({"look": look, "open": n_open, "redraw_ms": round(ms, 1), "overlay_ms": round(ov, 2),
                              "found": rounds[-1][1]["found"]})
        log("time", INFO["times"][-1])
    _settings({})
    return 0.1


@step
def s_done():
    with open(os.path.join(OUT, f"info_{TAG}.json"), "w") as fh:
        json.dump(INFO, fh, indent=1)
    log("done")
    bpy.ops.wm.quit_blender()
    return None


def _run():
    if not STEPS:
        return None
    try:
        res = STEPS[0]()
    except Exception:  # noqa: BLE001
        log("ERROR", traceback.format_exc())
        STEPS.pop(0)
        return 0.5
    if res == "wait":
        return 0.5
    if res == "again":
        return 0.4
    STEPS.pop(0)
    return res


bpy.app.timers.register(_run, first_interval=3.0)
