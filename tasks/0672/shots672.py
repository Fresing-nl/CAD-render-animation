"""Study 0672 (findings only): the prototype view cube + scheme switch in the real app – pictures and numbers.

    BLENDER_USER_RESOURCES=~/fr_user FRESING_WORKSPACE_START="All functions" \
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \
        --app-template fresing_render --enable-event-simulate --python tasks/0672/shots672.py

Env: P672_OUT (folder, default ~/p672). Writes PNG screenshots of the whole screen and ``info.json`` (checks, times).
"""

import importlib.util
import json
import math
import os
import subprocess
import sys
import time
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("P672_OUT", os.path.expanduser("~/p672"))
MODEL = os.path.join(HERE, "..", "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "log.txt"), "w")
INFO: dict = {"checks": {}, "shots": {}, "times": {}}

_spec = importlib.util.spec_from_file_location("view_cube_proto", os.path.join(HERE, "proto", "view_cube_proto.py"))
P = importlib.util.module_from_spec(_spec)
sys.modules["view_cube_proto"] = P
_spec.loader.exec_module(P)
C = P.C


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[P672]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    INFO["checks"][name] = {"ok": bool(ok), "detail": str(detail)}
    log("CHECK", "OK " if ok else "FAIL", name, detail)


def areas():
    win = next(w for w in bpy.context.window_manager.windows if w.screen and any(
        a.type == "VIEW_3D" for a in w.screen.areas))
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = areas()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def redraw():
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            a.tag_redraw()


def grab(name, crop=None):
    """The whole screen (2560 x 1440); ``crop`` = (x, y, w, h) in window pixels from the top-left: a 100 % crop too."""
    full = os.path.join(OUT, f"{name}.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    INFO["shots"][name] = {"crop": crop}
    if crop:
        x, y, w, h = crop
        subprocess.run(["convert", full, "-crop", f"{w}x{h}+{x}+{y}", "+repage",
                        os.path.join(OUT, f"{name}_crop.png")], check=False)
    log("shot", name)


def zone_px(signs, region, rv3d):
    """Window pixels (from the bottom-left, as event_simulate takes them) of a zone's middle on the cube."""
    cx, cy, s, home = P.geometry(region)
    if signs == "home":
        return region.x + home[0] + home[2] / 2, region.y + home[1] + home[3] / 2
    p = tuple(float(c) for c in signs)
    n = max(range(3), key=lambda i: C.to_screen(tuple(rv3d.view_rotation), tuple(1.0 if k == i else 0.0 for k in range(3)))[2] * (p[i] if p[i] else 0))
    # the zone's cell on the most-facing face that carries it: pull the point onto that face, the other sides to 0.78
    q = [0.0, 0.0, 0.0]
    best = None
    for i in range(3):
        if not p[i]:
            continue
        facing = C.to_screen(tuple(rv3d.view_rotation), tuple(p[i] if k == i else 0.0 for k in range(3)))[2]
        if best is None or facing > best[0]:
            best = (facing, i)
    i = best[1]
    for k in range(3):
        q[k] = p[k] if k == i else 0.78 * p[k]
    u, v, _ = C.to_screen(tuple(rv3d.view_rotation), tuple(q))
    del n
    return region.x + cx + s * u, region.y + cy + s * v


def cube_crop(win, region, pad=60):
    cx, cy, s, home = P.geometry(region)
    reach = s * math.sqrt(3)
    x0 = region.x + home[0] - pad
    x1 = region.x + cx + reach + pad
    y_top = region.y + cy + reach + pad
    y_bot = region.y + cy - reach - pad
    return [int(x0), int(win.height - y_top), int(x1 - x0), int(y_top - y_bot)]


def click(win, x, y, ctrl=False):
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x), y=int(y))
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=int(x), y=int(y), ctrl=ctrl)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=int(x), y=int(y), ctrl=ctrl)


def snap(rv3d):
    return tuple(rv3d.view_rotation), tuple(rv3d.view_location), float(rv3d.view_distance)


def turned(a, b):
    return C.angle_between(a[0], b[0])


def moved(a, b):
    return math.dist(a[1], b[1])


# ---------------------------------------------------------------------------
STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    win, area, region = areas()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    INFO["window"] = [win.width, win.height]
    return 1.0


@step
def s_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    INFO["import_started"] = time.time()
    log("import", res)
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    log("imported:", len(bpy.context.scene.objects), "objects")
    return 2.0


@step
def s_install():
    with override():
        P.install()
    win, area, region = areas()
    check("Blender's navigation gizmo is off while the cube is on", not area.spaces.active.show_gizmo_navigate)
    with override():
        P.start_turn(area, region, region.data, "home")
    return 1.5


@step
def s_home():
    win, area, region = areas()
    rv = region.data
    want = C.rotation_for(C.direction(C.HOME))
    check("Home: the view looks from the front-right, above", turned((want,), snap(rv)) < 1e-3,
          f"{math.degrees(turned((want,), snap(rv))):.3f}°")
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + region.width // 2, y=region.y + 200)
    redraw()
    return 1.0


@step
def s_shot_home():
    win, area, region = areas()
    grab("01_window_home", cube_crop(win, region))
    return 0.3


@step
def s_hover_edge():
    win, area, region = areas()
    x, y = zone_px((1, -1, 0), region, region.data)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x), y=int(y))
    INFO["hover_px"] = [x, y]
    redraw()
    return 1.0


@step
def s_shot_hover():
    win, area, region = areas()
    hov = P._S["hover"]
    check("hover on the front-right edge lights that zone", hov is not None and hov[1] == (1, -1, 0), hov)
    grab("02_hover_edge", cube_crop(win, region))
    return 0.3


@step
def s_click_corner():
    win, area, region = areas()
    INFO["before_corner"] = snap(region.data)
    x, y = zone_px((-1, -1, 1), region, region.data)
    click(win, x, y)
    INFO["click_t"] = time.perf_counter()
    return 1.5


@step
def s_after_corner():
    win, area, region = areas()
    rv = region.data
    want = C.rotation_for(C.direction((-1, -1, 1)))
    check("a click on the top-front-left corner turns the view there", turned((want,), snap(rv)) < 1e-3,
          f"{math.degrees(turned((want,), snap(rv))):.3f}°; turns {P.STATS['turns'][-1:]}")
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + region.width // 2, y=region.y + 200)
    redraw()
    return 1.0


@step
def s_shot_corner():
    win, area, region = areas()
    grab("03_after_corner_click", cube_crop(win, region))
    return 0.3


@step
def s_click_top():
    win, area, region = areas()
    x, y = zone_px((0, 0, 1), region, region.data)
    click(win, x, y)
    return 1.5


@step
def s_after_top():
    win, area, region = areas()
    rv = region.data
    want = C.rotation_for((0, 0, 1))
    check("a click on Top turns the view to the top view", turned((want,), snap(rv)) < 1e-3,
          f"{math.degrees(turned((want,), snap(rv))):.3f}°, {rv.view_perspective}")
    redraw()
    return 1.0


@step
def s_shot_top():
    win, area, region = areas()
    grab("04_after_top_click", cube_crop(win, region))
    return 0.3


@step
def s_drag_cube():
    win, area, region = areas()
    rv = region.data
    INFO["before_drag"] = snap(rv)
    x, y = zone_px((0, 0, 1), region, rv)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x), y=int(y))
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=int(x), y=int(y))
    for k in range(1, 9):
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=int(x) - 6 * k, y=int(y) - 4 * k)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=int(x) - 48, y=int(y) - 32)
    return 1.0


@step
def s_after_drag():
    win, area, region = areas()
    a = INFO.pop("before_drag")
    check("a drag on the cube turns the view (no click turn)", turned(a, snap(region.data)) > math.radians(5),
          f"{math.degrees(turned(a, snap(region.data))):.1f}°")
    return 0.5


@step
def s_view_key():
    win, area, region = areas()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + region.width // 2, y=region.y + 300)
    win.event_simulate(type="ONE", value="PRESS", x=region.x + region.width // 2, y=region.y + 300)
    win.event_simulate(type="ONE", value="RELEASE", x=region.x + region.width // 2, y=region.y + 300)
    return 1.5


@step
def s_after_key():
    win, area, region = areas()
    want = C.rotation_for((0, -1, 0))
    check("key 1 on the number row turns to the front", turned((want,), snap(region.data)) < 1e-3,
          f"{math.degrees(turned((want,), snap(region.data))):.3f}°")
    win.event_simulate(type="THREE", value="PRESS", x=region.x + region.width // 2, y=region.y + 300, ctrl=True)
    win.event_simulate(type="THREE", value="RELEASE", x=region.x + region.width // 2, y=region.y + 300, ctrl=True)
    return 1.5


@step
def s_after_ctrl_key():
    win, area, region = areas()
    want = C.rotation_for((-1, 0, 0))
    kc = bpy.context.window_manager.keyconfigs
    seen = []
    for cfg in ("addon", "user"):
        km = getattr(kc, cfg).keymaps.get("Object Mode")
        if km is not None:
            seen += [(cfg, i.idname, i.active) for i in km.keymap_items if i.type == "THREE" and i.ctrl == 1]
    INFO["ctrl3_items"] = seen
    log("Ctrl+3 items in order:", seen)
    check("Ctrl+3 on the number row turns to the left side", turned((want,), snap(region.data)) < 1e-3,
          f"{math.degrees(turned((want,), snap(region.data))):.3f}°")
    with override():
        P.start_turn(area, region, region.data, "home")
    return 1.5


# ---- the cost per redraw: cube on, Blender's gizmo on, neither -------------------------------------------------

def _redraws(n=15):
    win, area, region = areas()
    out = []
    with override():
        for _ in range(n):
            region.tag_redraw()
            t0 = time.perf_counter()
            bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            out.append((time.perf_counter() - t0) * 1000)
    out.sort()
    return {"median_ms": round(out[len(out) // 2], 2), "min_ms": round(out[0], 2), "max_ms": round(out[-1], 2)}


@step
def s_timing():
    win, area, region = areas()
    res = {}
    for label, cube, gizmo in (("cube", True, False), ("blender_gizmo", False, True), ("none", False, False),
                               ("cube_again", True, False), ("blender_gizmo_again", False, True)):
        P.show_cube(cube)
        area.spaces.active.show_gizmo_navigate = gizmo
        P.STATS["draw_ms"].clear()
        P.STATS["build_ms"] = []
        _redraws(3)
        res[label] = _redraws(15)
        d = sorted(P.STATS["draw_ms"])
        if d:
            res[label]["cube_draw_median_ms"] = round(d[len(d) // 2], 3)
            res[label]["cube_draw_max_ms"] = round(d[-1], 3)
            res[label]["cube_draws"] = len(d)
            b = sorted(P.STATS["build_ms"])
            if b:
                res[label]["cube_python_median_ms"] = round(b[len(b) // 2], 3)
    INFO["times"]["redraw"] = res
    log("redraw times", res)
    P.show_cube(False)
    area.spaces.active.show_gizmo_navigate = True
    redraw()
    return 1.0


@step
def s_shot_blender_gizmo():
    win, area, region = areas()
    grab("05_blender_gizmo_same_corner", cube_crop(win, region))
    P.show_cube(True)
    return 0.5


# ---- the scheme switch -----------------------------------------------------------------------------------------

def _middle_drag(win, region, shift=False, ctrl=False):
    x, y = region.x + region.width // 2 - 200, region.y + region.height // 2
    kw = {"shift": shift, "ctrl": ctrl}
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="MIDDLEMOUSE", value="PRESS", x=x, y=y, **kw)
    for k in range(1, 11):
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x + 12 * k, y=y + 5 * k, **kw)
    win.event_simulate(type="MIDDLEMOUSE", value="RELEASE", x=x + 120, y=y + 50, **kw)


def _scheme_steps(key):
    acts = (("plain", {}), ("shift", {"shift": True}), ("ctrl", {"ctrl": True}))
    st = {}

    def s_set():
        with override():
            items = P.apply_scheme(key)
        INFO.setdefault("schemes", {})[key] = {"items": [list(map(str, i)) for i in items]}
        return 0.5
    out = [s_set]
    for name, kw in acts:
        def s_do(name=name, kw=kw):
            win, area, region = areas()
            st[name] = snap(region.data)
            _middle_drag(win, region, **kw)
            return 1.0

        def s_read(name=name):
            win, area, region = areas()
            a, b = st[name], snap(region.data)
            # judged by the EYE: 0564's pivot step moves the pivot to the part's depth (the distance number changes,
            # the eye stays); a zoom moves the eye along the view, a pan sideways
            ea, eb = C.nav.eye(a[1], a[0], a[2]), C.nav.eye(b[1], b[0], b[2])
            f = C.nav.forward(a[0])
            dv = tuple(q - p for p, q in zip(ea, eb))
            along = sum(x * y for x, y in zip(dv, f))
            side = math.sqrt(max(0.0, sum(x * x for x in dv) - along * along))
            r = {"turn_deg": round(math.degrees(turned(a, b)), 2), "eye_along_m": round(along, 4),
                 "eye_sideways_m": round(side, 4)}
            got = ("turn" if r["turn_deg"] > 1 else "zoom" if abs(along) > max(side, 1e-4)
                   else "pan" if side > 1e-4 else "nothing")
            INFO["schemes"][key][name] = dict(r, did=got)
            binds = C.SCHEMES[key][2]
            want = next(w for w, m in binds.items() if tuple(sorted(m)) == (() if name == "plain" else (name,)))
            check(f"scheme {key}: {name} + middle drag {want}s", got == want, r)
            with override():
                P.start_turn(area, region, region.data, "home", fit=True)
            return 1.2
        out += [s_do, s_read]
    return out


for _k in ("B", "C", "A"):
    STEPS.extend(_scheme_steps(_k))


@step
def s_shot_scheme():
    win, area, region = areas()
    with override():
        P.apply_scheme("A")
    redraw()
    return 0.5


# ---- the Client view ------------------------------------------------------------------------------------------

@step
def s_client():
    try:
        with override():
            bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="Client view")
        INFO["client"] = "switched"
    except Exception as exc:  # noqa: BLE001
        INFO["client"] = repr(exc)
    return 2.0


@step
def s_client_click():
    win, area, region = areas()
    INFO["before_client"] = snap(region.data)
    x, y = zone_px((1, -1, 0), region, region.data)
    click(win, x, y)
    return 1.5


@step
def s_client_read():
    win, area, region = areas()
    want = C.rotation_for(C.direction((1, -1, 0)))
    check("Client view: a click on the cube still turns the view", turned((want,), snap(region.data)) < 1e-3,
          f"{math.degrees(turned((want,), snap(region.data))):.3f}°")
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + region.width // 2, y=region.y + 200)
    redraw()
    return 1.0


@step
def s_client_shot():
    win, area, region = areas()
    grab("06_client_view", cube_crop(win, region))
    return 0.3


@step
def s_quit():
    INFO.pop("import_started", None)
    INFO["turns"] = P.STATS["turns"]
    INFO["ui_scale"] = bpy.context.preferences.system.ui_scale
    INFO["smooth_view_ms"] = bpy.context.preferences.view.smooth_view
    with open(os.path.join(OUT, "info.json"), "w") as fh:
        json.dump(INFO, fh, indent=1, default=str)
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
    if r == "wait":
        if not _wait[0]:
            _wait[0] = time.time()
        if time.time() - _wait[0] > 600:
            log(fn.__name__, "timeout")
            _i[0] += 1
        return 2.0
    _wait[0] = 0.0
    _i[0] += 1
    return r


bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
