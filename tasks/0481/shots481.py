"""PROTOTYPE 0481 (findings only, never merged): pictures and timings of the side-panel look in the real app.

    BLENDER_USER_RESOURCES=~/fr_user FRESING_WORKSPACE_START="All functions" \
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \
        --app-template fresing_render --enable-event-simulate --python tasks/0481/shots481.py
Env: P481_OUT (folder), P481_TAG ("2560"), P481_MODEL (a STEP file; default the test crane), P481_QUALITY (draft),
P481_SHOTS=0 (no pictures), P481_TIME=1 (timings), P481_ONLY (comma list of shot names), P481_SCROLL=1 (scroll
lengths), P481_SCALE (UI scale).
"""

import json
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import look481 as L  # noqa: E402

OUT = os.environ.get("P481_OUT", os.path.expanduser("~/p481"))
TAG = os.environ.get("P481_TAG", "2560")
CRANE = os.path.join(HERE, "..", "..", "tests", "data", "test_crane_a.step")
MODEL = os.environ.get("P481_MODEL", CRANE)
IS_CRANE = os.path.abspath(MODEL) == os.path.abspath(CRANE)
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, f"log_{TAG}.txt"), "w")
ONLY = [s for s in os.environ.get("P481_ONLY", "").split(",") if s]
INFO: dict = {"shots": {}, "times": [], "scroll": {}, "model": os.path.basename(MODEL)}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[P481]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


mod = L.mod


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
    t0 = time.time()
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality=os.environ.get("P481_QUALITY", "draft"))
    INFO["import_started"] = t0
    log("import", MODEL, res)
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    INFO["import_s"] = round(time.time() - INFO["import_started"], 1)
    log("imported in", INFO["import_s"], "s;", len(bpy.context.scene.objects), "objects")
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
    log("joints", [j.name for j in sc.fresing.joints][:5], "cylinders", len(sc.fresing.cylinders))
    L.install()
    INFO["markers_check"] = L.check_markers()
    log("markers check", INFO["markers_check"] or "ok")
    win, area, region, sb, tools = areas()
    INFO["regions"] = dict(window=[win.width, win.height], ui=[sb.x, sb.y, sb.width, sb.height],
                           tools=[tools.x, tools.y, tools.width, tools.height] if tools else None)
    log("regions", INFO["regions"])
    return 1.0


# ---------------------------------------------------------------------------------------------------------------------
# the shots: (name, look switches, open panels, open folds, tab, extra)
# ---------------------------------------------------------------------------------------------------------------------

M, SC, CYL, J = "FRESING_PT_motion", "FRESING_PT_scene", "FRESING_PT_cylinders", "FRESING_PT_joints"
CNC, MILL = "FRESING_PT_cnc", "FRESING_PT_milling"
LEFTS = ("FRESING_PT_hub", "FRESING_PT_favourites")
NEW = dict(look="new", left="same")
SHOTS = [
    ("today_closed", dict(look="old"), [], [], {}),
    ("today_cyl", dict(look="old"), [M, CYL], ["fr_cylinder_setup"], {}),
    ("new_closed", NEW, [], [], {}),
    ("new_step4", NEW, [M], [], {}),
    ("new_cyl", NEW, [M, CYL], ["fr_cylinder_setup"], {}),
    ("new_cnc", NEW, [M, CNC, "FRESING_PT_cnc_rotary"], [], {}),
    ("new_three", dict(NEW, one_open=False), [M, J, CYL, "FRESING_PT_poses"], [], {}),
    ("new_step5", NEW, [SC, "FRESING_PT_camera"], [], {}),
    ("new_step3", NEW, ["FRESING_PT_looks", "FRESING_PT_find"], [], {}),
    ("new_tab4", NEW, [CYL], ["fr_cylinder_setup"], {"tab": "4"}),
    ("left_same", dict(look="new", left="same"), [M, CYL] + list(LEFTS), ["fr_cylinder_setup"], {}),
    ("left_quiet", dict(look="new", left="quiet"), [M, CYL] + list(LEFTS), ["fr_cylinder_setup"], {}),
    ("left_boxes", dict(look="new", left="boxes"), [M, CYL] + list(LEFTS), ["fr_cylinder_setup"], {}),
    ("blue", dict(NEW, colour="#3D8BEB", accent=True), [M, CYL], ["fr_cylinder_setup"], {}),
    ("green_accent", dict(NEW, accent=True), [M, CYL], ["fr_cylinder_setup"], {}),
    ("fallback", dict(look="fallback", left="quiet"), [M, CYL], ["fr_cylinder_setup"], {}),
    ("fallback_closed", dict(look="fallback", left="quiet"), [], [], {}),
    ("clicked_row", dict(NEW, accent=True), [M, J], [], {"click": True}),
    ("lesson_button", NEW, [M, J], [], {"lesson": "button"}),
    ("lesson_header", NEW, [], [], {"lesson": "header"}),
    ("lesson_left", NEW, [M], [], {"lesson": "left"}),
    ("lesson_header_two_reads", dict(NEW, shared=False), [], [], {"lesson": "header"}),
]
if ONLY:
    SHOTS = [s for s in SHOTS if s[0] in ONLY]
_k = [0]


def _base(look):
    base = dict(look="old", left="quiet", colour=L.C.DEFAULT, accent=False, one_open=True, overlay="strip",
                shared=True)
    base.update(look)
    return base


def _open(opened, folds, tab="ALL"):
    panels = mod("blender.panels")
    panels.OPEN.clear()
    panels.OPEN.update(n for n in panels.DEFAULT_OPEN if L.role(n) not in ("fn", "left"))
    panels.OPEN.update(opened)
    L.FOLDS.clear()
    L.FOLDS.update(folds)
    bpy.context.window_manager.fresing_tab = tab


def _scroll_top(which="UI"):
    win, area, region, sb, tools = areas()
    with override(which):
        for _ in range(60):
            bpy.ops.view2d.scroll_up(deltax=0, deltay=200)


def _grab(name):
    full = os.path.join(OUT, f"{name}_{TAG}_window.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    return full


def _shot(name):
    win, area, region, sb, tools = areas()
    _grab(name)
    INFO["shots"][name] = dict(window=[win.width, win.height],
                               ui=[sb.x, win.height - (sb.y + sb.height), sb.width, sb.height],
                               tools=[tools.x, win.height - (tools.y + tools.height), tools.width, tools.height]
                               if tools else None, stats=L.stats(reset=True), look=dict(L.S))
    log("shot", name, json.dumps(INFO["shots"][name]["stats"]))


def _extra(extra, phase):
    hl = mod("blender.highlight")
    sc = bpy.context.scene
    if phase == "before":
        hl.clear()
        mod("blender.joint_show").clear()
        if extra.get("click") and len(sc.fresing.joints):
            sc.fresing.joints_index = -1 if len(sc.fresing.joints) > 1 else sc.fresing.joints_index
            sc.fresing.joints_index = 0                # the list's own update shows the joint (0476's "clicked row")
        if extra.get("lesson") == "button":
            hl.set_look("button", "D")
            hl.point(panel=J, button="fresing.joint_pick_axis", text="Add rotate joint", parts=["BOOM.ASM"])
            hl.set_clock(0.75)
        elif extra.get("lesson") == "header":
            hl.set_look("section", "5")
            hl.point(panel=CYL, button="fresing.cylinder_remove")
            hl.set_clock(0.75)
        elif extra.get("lesson") == "left":
            hl.set_look("button", "D")
            hl.point(panel="FRESING_PT_hub", button="fresing.hub_mode")
            hl.set_clock(0.75)
    else:
        hl.clear()
        hl._S["clock"] = None


@step
def s_shots():
    if os.environ.get("P481_SHOTS") == "0" or _k[0] >= len(SHOTS) * 3:
        return 0.5
    i, phase = divmod(_k[0], 3)
    name, look, opened, folds, extra = SHOTS[i]
    win, area, region, sb, tools = areas()
    if phase == 0:
        L.set(**_base(look))
        _open(opened, folds, extra.get("tab", "ALL"))
        _extra(extra, "before")
    elif phase == 1:
        _scroll_top("UI")
        if tools is not None:
            _scroll_top("TOOLS")
        L.stats(reset=True)
    else:
        _shot(name)
        _extra(extra, "after")
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 600 + _k[0], y=region.y + 400)
    redraw()
    _k[0] += 1
    return "again" if _k[0] < len(SHOTS) * 3 else 0.5


@step
def s_blender_all():
    """Show all of Blender (0367) with the new look and its one theme field."""
    if os.environ.get("P481_SHOTS") == "0" or (ONLY and "blender_all" not in ONLY):
        return 0.1
    L.set(**_base(NEW))
    _open([M, CYL], ["fr_cylinder_setup"])
    try:
        with override():
            bpy.ops.fresing.blender_all()
    except Exception as e:  # noqa: BLE001
        log("blender_all failed:", e)
    return 3.0


@step
def s_blender_all_shot():
    if os.environ.get("P481_SHOTS") == "0" or (ONLY and "blender_all" not in ONLY):
        return 0.1
    win = bpy.context.window_manager.windows[0]
    for a in win.screen.areas:
        if a.type == "PROPERTIES":
            try:
                a.spaces[0].context = "RENDER"
            except Exception:  # noqa: BLE001
                pass
        a.tag_redraw()
    _shot("blender_all")
    try:
        with override():
            bpy.ops.fresing.blender_all()                   # back to the Fresing window (it toggles)
    except Exception as e:  # noqa: BLE001
        log("back failed:", e)
    return 3.0


# ---------------------------------------------------------------------------------------------------------------------
# the length of the scroll: step 4 open with 0 / 1 / 3 functions open (how far the side panel scrolls)
# ---------------------------------------------------------------------------------------------------------------------

def _content_height(which="UI"):
    """How tall the panel's content is: scroll to the bottom and see how far the view moved."""
    win, area, region, sb, tools = areas()
    reg = sb if which == "UI" else tools
    v2 = reg.view2d
    _scroll_top(which)
    top = v2.region_to_view(0, reg.height)[1]
    with override(which):
        for _ in range(400):
            before = v2.region_to_view(0, reg.height)[1]
            bpy.ops.view2d.scroll_down(deltax=0, deltay=60)
            if abs(v2.region_to_view(0, reg.height)[1] - before) < 0.5:
                break
    return round(top - v2.region_to_view(0, reg.height)[1] + reg.height)


SCROLLS = [
    ("all closed", [], []),
    ("step 4 open", [M], []),
    ("step 4 + 1 open (Cylinders, Set-up fold)", [M, CYL], ["fr_cylinder_setup"]),
    ("step 4 + Joints open", [M, J], []),
    ("step 4 + 3 open (Joints, Cylinders, Poses)", [M, J, CYL, "FRESING_PT_poses"], ["fr_cylinder_setup"]),
    ("step 4 + every function open", [M] + [n for n, p in []], []),
]
_s = [0]


@step
def s_scroll():
    if not os.environ.get("P481_SCROLL"):
        return 0.1
    panels = mod("blender.panels")
    every = [M] + [n for n, p in panels.PARENT.items() if p == M]
    rows = []
    for look in ("old", "new"):
        L.set(**_base(dict(look=look, one_open=False)))
        for title, opened, folds in SCROLLS:
            _open(every if title.endswith("every function open") else opened, folds)
            redraw()
            _scroll_top("UI")
            L.PTRS.clear()
            with override("UI"):
                bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=2)
            h = L.content_height(list(panels.SECTIONS))     # a section's Panel holds its sub-panels too
            rows.append(dict(look=look, case=title, height=h))
            log("scroll", look, title, h)
    win, area, region, sb, tools = areas()
    INFO["scroll"] = dict(region_height=sb.height, rows=rows,
                          counts={sec: sum(1 for n, p in panels.PARENT.items() if p == sec)
                                  for sec in panels.SECTIONS})
    return 0.5


# ---------------------------------------------------------------------------------------------------------------------
# timings: redraws of each panel (wm.redraw_timer DRAW_SWAP on the region: the overlay reads the real buffer)
# ---------------------------------------------------------------------------------------------------------------------

def _measure(which, n):
    L.stats(reset=True)
    tt = 0.0
    reg = {"UI": areas()[3], "TOOLS": areas()[4]}[which]
    prof = None
    if os.environ.get("P481_PY") and n > 5:      # the Python the redraws run (panel draws + overlay), profiled
        import cProfile
        prof = cProfile.Profile()
    with override(which):
        for _ in range(n):
            reg.tag_redraw()
            t0 = time.perf_counter()
            if prof:
                prof.enable()
            bpy.ops.wm.redraw_timer(type=os.environ.get("P481_KIND", "DRAW_SWAP"), iterations=1)
            if prof:
                prof.disable()
            tt += time.perf_counter() - t0
    if prof:
        import pstats
        st = pstats.Stats(prof).stats
        py = sum(v[2] for k, v in st.items()          # every Python and C call made from Python, not the op itself
                 if "bpy/ops.py" not in k[0] and not (k[0] == "~" and "ops" in k[2]) and "disable" not in k[2])
        own = sum(v[2] for k, v in st.items() if "look481" in k[0])
        log("python", which, json.dumps(dict(py_ms=round(py / n * 1000, 2), look481_ms=round(own / n * 1000, 2))))
        if os.environ.get("P481_PY") == "2":
            top = sorted(st.items(), key=lambda kv: -kv[1][2])[:12]
            log("pytop", which, json.dumps([(f"{os.path.basename(k[0])}:{k[1]}:{k[2]}", v[0] // n, round(v[2] / n * 1000, 3))
                                            for k, v in top]))
    st = L.stats()
    mine = st.get(which, {})
    own = st["highlight_own"]["side"]
    ov = mine.get("t", 0.0) / max(1, mine.get("n", 0)) * 1000
    hl_own = own[1] / max(1, own[0]) * 1000 if own[0] else 0.0
    log("stats", which, json.dumps({k: (round(v, 5) if isinstance(v, float) else v) for k, v in mine.items()}))
    return round(tt / n * 1000, 2), round(ov, 2), round(hl_own, 2), mine.get("found", 0)


CASES = [   # name, look, left
    ("today", dict(look="old")),
    ("fallback", dict(look="fallback", left="quiet")),
    ("new, left quiet", dict(look="new", left="quiet")),
    ("new, left same", dict(look="new", left="same")),
]
OPENS = {0: [M], 1: [M, CYL], 3: [M, J, CYL, "FRESING_PT_poses"]}


@step
def s_times():
    if not os.environ.get("P481_TIME"):
        return 0.1
    rows = []
    for rep in range(2):
        for cname, look in CASES:
            for k, opened in OPENS.items():
                L.set(**_base(dict(look, one_open=False)))
                _open(opened + list(LEFTS), ["fr_cylinder_setup"] if CYL in opened else [])
                _scroll_top("UI")
                _measure("UI", 3)
                ui_ms, ui_ov, _h, ui_found = _measure("UI", 20)
                tl_ms, tl_ov, _h, tl_found = _measure("TOOLS", 20)
                row = dict(rep=rep, case=cname, open=k, ui_ms=ui_ms, ui_overlay_ms=ui_ov, ui_found=ui_found,
                           tools_ms=tl_ms, tools_overlay_ms=tl_ov, tools_found=tl_found)
                rows.append(row)
                log("time", json.dumps(row))
        # the lesson pointing at the same time: one shared read vs two reads
        for shared in (True, False):
            L.set(**_base(dict(NEW, one_open=False, shared=shared)))
            _open(OPENS[1] + list(LEFTS), ["fr_cylinder_setup"])
            hl = mod("blender.highlight")
            hl.set_look("button", "D")
            hl.point(panel=CYL, button="fresing.cylinder_remove")
            _scroll_top("UI")
            _measure("UI", 3)
            ui_ms, ui_ov, hl_own, found = _measure("UI", 20)
            row = dict(rep=rep, case=f"new + lesson, {'one shared read' if shared else 'two reads'}", open=1,
                       ui_ms=ui_ms, ui_overlay_ms=ui_ov, highlight_own_ms=hl_own, ui_found=found)
            rows.append(row)
            log("time", json.dumps(row))
            hl.clear()
    # a whole redraw of the window while a joint is dragged (the 3D view + both panels), new look vs today
    if len(bpy.context.scene.fresing.joints):
        for cname, look in (("today", dict(look="old")), ("new, left same", NEW)):
            L.set(**_base(dict(look, one_open=False)))
            _open(OPENS[1] + list(LEFTS), ["fr_cylinder_setup"])
            joints = mod("blender.joints")
            jt = bpy.context.scene.fresing.joints[0]
            L.stats(reset=True)
            tt = 0.0
            for k in range(10):
                joints.set_value(jt, math.radians(2 + k))
                t0 = time.perf_counter()
                with override():
                    bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
                tt += time.perf_counter() - t0
            joints.set_value(jt, 0.0)
            st = L.stats(reset=True)
            ov = sum(v.get("t", 0.0) for k2, v in st.items() if k2 in ("UI", "TOOLS")) / 10 * 1000
            row = dict(case=f"drag a joint, whole window, {cname}", window_ms=round(tt / 10 * 1000, 1),
                       overlays_ms=round(ov, 2))
            rows.append(row)
            log("time", json.dumps(row))
    INFO["times"] = rows
    INFO["icon_make_ms"] = [round(x, 2) for x in L._ICONS["made_ms"]]
    win, area, region, sb, tools = areas()
    INFO["regions_at_times"] = dict(ui=[sb.width, sb.height], tools=[tools.width, tools.height] if tools else None)
    return 0.5


@step
def s_quit():
    with open(os.path.join(OUT, f"info_{TAG}.json"), "w") as fh:
        json.dump(INFO, fh, indent=1)
    try:
        L.uninstall()
    except Exception:  # noqa: BLE001
        log("uninstall:", traceback.format_exc())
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
        return 0.8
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


bpy.context.preferences.view.ui_scale = float(os.environ.get("P481_SCALE", "1.0"))
bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
