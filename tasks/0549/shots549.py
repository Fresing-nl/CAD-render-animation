"""Task 0549 (findings only): the real app in Blender Light (and Dark, and a mid-grey test theme) – pictures and pixel
numbers of what breaks when the theme is light.

    BLENDER_USER_RESOURCES=~/fr_user FRESING_WORKSPACE_START="All functions" P549_THEME=light \
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \
        --app-template fresing_render --enable-event-simulate --python tasks/0549/shots549.py

Env: P549_OUT (folder), P549_THEME dark | light | mid, P549_MODEL (a STEP file; default the test crane),
P549_ONLY (comma list of shot names), P549_TIME=1 (the switch timings: Dark → Light → Dark, ms, depsgraph updates).

The theme is loaded the way a user would load it (Blender's own preset, Preferences > Themes), then the app colour is
painted over it as it is at every start (``app_colour.apply``). Mid = Blender Light with every ground mixed halfway
towards Dark (a theme a user could make that is neither): the app must not assume one of the two.
"""

import json
import os
import subprocess
import time
import traceback

import bpy
from mathutils import Vector

OUT = os.environ.get("P549_OUT", os.path.expanduser("~/p549"))
THEME = os.environ.get("P549_THEME", "light")
HERE = os.path.dirname(os.path.abspath(__file__))
CRANE = os.path.join(HERE, "..", "..", "tests", "data", "test_crane_a.step")
MODEL = os.environ.get("P549_MODEL", CRANE)
IS_CRANE = os.path.abspath(MODEL) == os.path.abspath(CRANE)
ONLY = [s for s in os.environ.get("P549_ONLY", "").split(",") if s]
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, f"log_{THEME}.txt"), "w")
INFO: dict = {"theme": THEME, "model": os.path.basename(MODEL), "shots": {}}
PRESETS = os.path.join(bpy.utils.resource_path("LOCAL"), "scripts", "presets", "interface_theme")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[P549]", msg, flush=True)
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
# the theme
# ---------------------------------------------------------------------------------------------------------------------

GROUND_WORDS = ("inner", "back", "header", "gradient", "panel_back", "panel_header", "editor_border")


def _walk(obj, fn, depth=0):
    if depth > 5:
        return
    for p in obj.bl_rna.properties:
        if p.identifier in ("rna_type", "name", "filepath"):
            continue
        try:
            v = getattr(obj, p.identifier)
        except Exception:  # noqa: BLE001
            continue
        if p.type == "POINTER" and v is not None:
            _walk(v, fn, depth + 1)
        elif p.type == "FLOAT" and p.subtype in ("COLOR_GAMMA", "COLOR") and p.array_length in (3, 4):
            fn(obj, p.identifier, tuple(v))


def theme_values() -> dict:
    out = {}
    cnt = [0]

    def fn(obj, ident, v):
        cnt[0] += 1
        out[f"{cnt[0]}:{ident}"] = v
    _walk(bpy.context.preferences.themes[0], fn)
    return out


def load_theme(which: str) -> None:
    def preset(name):
        bpy.ops.script.execute_preset(filepath=os.path.join(PRESETS, name),
                                      menu_idname="USERPREF_MT_interface_theme_presets")
    if which == "dark":
        preset("Blender_Dark.xml")
    elif which == "light":
        preset("Blender_Light.xml")
    elif which == "mid":
        preset("Blender_Dark.xml")
        dark = theme_values()
        preset("Blender_Light.xml")
        cnt = [0]

        def fn(obj, ident, v):
            cnt[0] += 1
            d = dark.get(f"{cnt[0]}:{ident}")
            if d is None or not any(w in ident for w in GROUND_WORDS):
                return
            setattr(obj, ident, tuple((a + b) / 2 for a, b in zip(v, d)))
        _walk(bpy.context.preferences.themes[0], fn)
    ac = mod("blender.app_colour")
    ac.apply(force=True)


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
    """Dark → Light → Dark on this scene: the time of the theme change + app colour, and what Blender updates."""
    if os.environ.get("P549_TIME") != "1":
        return 0.1
    counts = {"n": 0, "ids": 0}

    def h(scene, depsgraph):
        counts["n"] += 1
        counts["ids"] += len(depsgraph.updates)
    try:   # a saved project: does a theme switch mark it as changed?
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"timing_{THEME}.blend"))
    except Exception:  # noqa: BLE001
        log("save failed:", traceback.format_exc().splitlines()[-1])
    INFO["dirty_before_switch"] = bool(bpy.data.is_dirty)
    bpy.app.handlers.depsgraph_update_post.append(h)
    rows = []
    try:
        for which in ("light", "dark", "light", "dark", "mid", "dark"):
            counts.update(n=0, ids=0)
            t0 = time.perf_counter()
            load_theme(which)
            t1 = time.perf_counter()
            with override():
                bpy.ops.wm.redraw_timer(type="DRAW_WIN", iterations=1)
            t2 = time.perf_counter()
            rows.append(dict(to=which, switch_ms=round((t1 - t0) * 1000, 1), redraw_ms=round((t2 - t1) * 1000, 1),
                             depsgraph_updates=counts["n"], ids_updated=counts["ids"],
                             is_dirty=bool(bpy.data.is_dirty)))
            log("time", json.dumps(rows[-1]))
        # only the field-setting part (what the app would do: set ~600 values from a table, no preset file read)
        vals = theme_values()
        th = bpy.context.preferences.themes[0]
        t0 = time.perf_counter()
        cnt = [0]

        def fn(obj, ident, v):
            cnt[0] += 1
            setattr(obj, ident, vals[f"{cnt[0]}:{ident}"])
        _walk(th, fn)
        INFO["set_all_fields_ms"] = round((time.perf_counter() - t0) * 1000, 2)
        INFO["fields"] = cnt[0]
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(h)
    INFO["times"] = rows
    return 0.5


@step
def s_theme():
    load_theme(THEME)
    th = bpy.context.preferences.themes[0]
    INFO["ground"] = dict(sidebar=tuple(th.regions.sidebars.back)[:3], panel=tuple(th.user_interface.panel_back)[:3],
                          view3d=tuple(th.view_3d.space.gradients.gradient)[:3],
                          text=tuple(th.user_interface.wcol_regular.text)[:3],
                          accent=mod("blender.app_colour").theme_colour())
    log("theme", THEME, json.dumps(INFO["ground"]))
    return 2.0


# ---------------------------------------------------------------------------------------------------------------------
# the shots
# ---------------------------------------------------------------------------------------------------------------------

def _grab(name):
    full = os.path.join(OUT, f"{THEME}_{name}.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    win, area, region, sb, tools = areas()
    INFO["shots"][name] = dict(window=[win.width, win.height],
                               ui=[sb.x, win.height - (sb.y + sb.height), sb.width, sb.height],
                               tools=[tools.x, win.height - (tools.y + tools.height), tools.width, tools.height]
                               if tools else None,
                               view=[region.x, win.height - (region.y + region.height), region.width, region.height])
    log("shot", name)


def _scroll_top():
    for which in ("UI", "TOOLS"):
        try:
            with override(which):
                for _ in range(60):
                    bpy.ops.view2d.scroll_up(deltax=0, deltay=200)
        except Exception:  # noqa: BLE001
            pass


def _open(section=None):
    panels = mod("blender.panels")
    panels.OPEN.clear()
    panels.OPEN.update(panels.DEFAULT_OPEN)
    if section:
        panels.open_to(section)


def _crane_parts(prefix):
    return [o for o in bpy.context.scene.objects if o.get("fr_name", "").startswith(prefix) and o.type == "MESH"]


def _cleanup():
    for name, fn in (("blender.joint_show", "clear"), ("blender.clash", "hide_red"), ("blender.highlight", "clear")):
        try:
            getattr(mod(name), fn)()
        except Exception:  # noqa: BLE001
            pass
    try:
        mod("blender.lesson").stop()
    except Exception:  # noqa: BLE001
        pass
    try:
        mod("blender.hub_progress").dismiss()
    except Exception:  # noqa: BLE001
        pass
    try:
        mod("blender.measure").settings(bpy.context.scene).items.clear()
    except Exception:  # noqa: BLE001
        pass
    for w in list(bpy.context.window_manager.windows)[1:]:
        try:
            with bpy.context.temp_override(window=w):
                bpy.ops.wm.window_close()
        except Exception:  # noqa: BLE001
            pass


def sec(i):
    return mod("blender.panels").SECTIONS[i]


def set_overlays():
    sc = bpy.context.scene
    # the joint display (the boom joint shown: whole parts tinted + its arrow)
    js = mod("blender.joint_show")
    if len(sc.fresing.joints):
        js.show(sc, "joint", sc.fresing.joints[0].name)
    # a measurement (blue line + its label)
    me = mod("blender.measure")
    cm = __import__(me.__name__.rsplit(".", 2)[0] + ".core.measure", fromlist=["Pick"])
    parts = _crane_parts("BASE") or [o for o in sc.objects if o.type == "MESH"]
    ob = parts[0]
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    a, b = min(bb, key=lambda v: (v.x, v.y, v.z)), max(bb, key=lambda v: (v.x, v.y, v.z))
    me.add(sc, "DISTANCE", [(ob, me.to_local(ob, cm.Pick(p=tuple(a), what="corner"))),
                            (ob, me.to_local(ob, cm.Pick(p=tuple(b), what="corner")))])
    # the clash check's red overlay on two parts
    cl = mod("blender.clash")
    red = [o.name for o in (_crane_parts("HYDRAULIC") or parts)[:2]]
    cl.show_red(sc, red)


def set_lesson():
    sc = bpy.context.scene
    hl = mod("blender.highlight")
    try:
        mod("blender.lesson").start(sc, "crane", "SHOW")
        log("lesson started")
    except Exception:  # noqa: BLE001
        log("lesson start failed:", traceback.format_exc().splitlines()[-1])
    hl.set_look("button", "D")
    hl.point(panel="FRESING_PT_joints", button="fresing.joint_pick_axis", text="Add rotate joint",
             parts=[o.name for o in _crane_parts("BOOM")][:1])
    hl.set_clock(0.75)


def set_hub_progress():
    mod("blender.hub_progress").begin(OUT, "crane", 60.0)


def open_settings(tab):
    def go():
        p = mod("blender.prefs").get()
        p.settings_tab = tab
        if not mod("blender.ops_settings").settings_windows():
            with override():
                bpy.ops.fresing.settings("INVOKE_DEFAULT")
    return go


def open_op(idname):
    def go():
        cat, name = idname.split(".")
        with override():
            getattr(getattr(bpy.ops, cat), name)("INVOKE_DEFAULT")
    return go


def client_view():
    mod("blender.workspaces").switch(bpy.context.scene, "Client view")


def back_all():
    mod("blender.workspaces").switch(bpy.context.scene, "All functions")


def hover_pick():
    with override():
        bpy.ops.fresing.joint_pick_axis("INVOKE_DEFAULT")
    win, area, region, sb, tools = areas()
    boom = _crane_parts("BOOM")
    if boom:
        from bpy_extras.view3d_utils import location_3d_to_region_2d
        c = sum((boom[0].matrix_world @ Vector(v) for v in boom[0].bound_box), Vector()) / 8
        rv = area.spaces.active.region_3d
        p = location_3d_to_region_2d(region, rv, c)
        if p is not None:
            x, y = int(region.x + p.x), int(region.y + p.y)
            for dx in (0, 3, 6):
                win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + dx, y=y)


def hover_end():
    win, area, region, sb, tools = areas()
    win.event_simulate(type="ESC", value="PRESS", x=region.x + 50, y=region.y + 50)
    win.event_simulate(type="ESC", value="RELEASE", x=region.x + 50, y=region.y + 50)


SHOTS = [   # name, before (callables), section to open
    ("closed", [], None),
]
SHOTS += [(f"step{i + 1}", [], i) for i in range(8)]
SHOTS += [
    ("overlays", [set_overlays], 3),
    ("lesson", [set_lesson], 3),
    ("hub_progress", [set_hub_progress], None),
    ("hover", [hover_pick], 3),
    ("settings_colours", [open_settings("colours")], None),
    ("settings_general", [open_settings("general")], None),
    ("settings_panel", [open_settings("panel")], None),
    ("settings_lessons", [open_settings("lessons")], None),
    ("settings_about", [open_settings("about")], None),
    ("form_pose_save", [open_op("fresing.pose_save")], None),
    ("learn_window", [open_op("fresing.learn_window")], None),
    ("client_view", [client_view], None),
]
if ONLY:
    SHOTS = [s for s in SHOTS if s[0] in ONLY]
_k = [0]


@step
def s_shots():
    if _k[0] >= len(SHOTS) * 3:
        return 0.5
    i, phase = divmod(_k[0], 3)
    name, before, section = SHOTS[i]
    win, area, region, sb, tools = areas()
    try:
        if phase == 0:
            _open(sec(section) if section is not None else None)
            for fn in before:
                fn()
        elif phase == 1:
            _scroll_top()
        else:
            _grab(name)
            if name == "hover":
                hover_end()
            if name == "client_view":
                back_all()
            _cleanup()
    except Exception:  # noqa: BLE001
        log("ERROR in shot", name, phase, traceback.format_exc())
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + region.width - 40, y=region.y + 40 + _k[0] % 3)
    redraw()
    _k[0] += 1
    return "again"


@step
def s_quit():
    INFO.pop("import_started", None)
    with open(os.path.join(OUT, f"info_{THEME}.json"), "w") as fh:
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
        if _k[0] >= len(SHOTS) * 3:
            _i[0] += 1
        return 1.5
    if r == "wait":
        if not _wait[0]:
            _wait[0] = time.time()
        if time.time() - _wait[0] > 900:
            log(fn.__name__, "timeout")
            _i[0] += 1
        return 2.0
    _wait[0] = 0.0
    _i[0] += 1
    return r


bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
