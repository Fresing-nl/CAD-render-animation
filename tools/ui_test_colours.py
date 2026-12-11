"""Real-app test, task 0477a: the app colour and the highlight colour.

On the test crane (tests/data/test_crane_a.step, its boom joint as the test tour makes it):

1. **The accent at start and after a change.** Blender's theme holds the app colour's ``fill`` shade at start, and the
   side panel's picked joint row is drawn in it (pixels read back); Blue picked → the theme field and the row's pixels
   are blue, no green left.
2. **The marker check** (study 0477's ``marker_check.py``): with a magenta and a teal own colour – both look like the
   lesson highlight's markers – the side panel shows no spot the highlight would take for a marker.
3. **The whole part tinted** (the joint display, ``tint_draw``): 3D-view pictures without and with the boom joint's
   show, objects drawn in flat colours for a mask (boom / everything else), viewport anti-aliasing off. Inside the
   boom's visible pixels ≥ 99 % changed towards the highlight colour; the pixels of the parts it does not move (the
   column in front of it) unchanged. The old drawing (at the parts' own depth) left stripes: 70-90 % – this check
   fails on it.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/col xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_colours.py
Pictures and the log go to $UITEST_OUT (default ~/fresing_ui_test_colours).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "colours",
    "checks": 14,
    "run": "app",
    "about": ("Real app: the app colour (task 0477a) – the theme's accent and the picked joint row in it at start and "
              'after Blue is picked; a magenta and a teal own colour give no false marker spot in the side panel; the '
              "boom joint's show tints >= 99 % of the boom's visible pixels, the other parts unchanged "
              '(ui_test_colours.py)'),
}

import importlib
import os
import subprocess
import time
import traceback

import bpy
import numpy as np
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_colours"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_colours.log"), "w")
RESULTS = []
S = {}
STEPS = []
KEPT = {}

TOL = 6                    # a side-panel pixel "is" a colour when every channel is within this
ROW_MIN = 150              # pixels of the picked joint row (a list row ~20 px high, ~200 px wide)
TINTED = 0.99              # share of the boom's visible pixels that must change
FRONT_MAX = 0.003          # share of the other parts' pixels that may change (edges)
ARROW_KEYS = ("joint_arrow_rotate", "joint_arrow_slide", "joint_arrow_edge", "joint_arrow_behind", "joint_arrow_label",
              "part_show_joints")
VIEWS = {                  # eye, looked-at point (metres): the whole crane, and the column in front of the boom
    "whole": ((14.0, -10.0, 9.0), (3.5, 1.5, 1.8)),
    "front": ((-3.2, 1.2, 1.5), (4.0, 1.5, 2.55)),
}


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


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    return (win, area, next(r for r in area.regions if r.type == "WINDOW"),
            next(r for r in area.regions if r.type == "UI"))


def override():
    win, area, region, _sb = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def prefs():
    return mod("blender.prefs").get()


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def grab(name, x, y_top, w, h):
    path = os.path.join(OUT, name)
    subprocess.run(["import", "-window", "root", "-crop", f"{int(w)}x{int(h)}+{int(x)}+{int(y_top)}", "+repage",
                    path], check=False)
    return path


def grab_side(name):
    win, _area, _region, sb = ui()
    return grab(name, sb.x, win.height - (sb.y + sb.height), sb.width, sb.height)


def grab_view(name):
    win, _area, region, _sb = ui()
    return grab(name, region.x, win.height - (region.y + region.height), region.width, region.height)


def pixels(path):
    """(h, w, 3) int16 of a PNG (ImageMagick: Blender's Python has no Pillow)."""
    raw = subprocess.run(["convert", path, "-depth", "8", "rgb:-"], capture_output=True).stdout
    w, h = map(int, subprocess.run(["identify", "-format", "%w %h", path], capture_output=True,
                                   text=True).stdout.split())
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.int16)


def count(px, hexc):
    rgb = np.array(mod("core.colours").rgb(hexc), np.int16)
    return int(np.all(np.abs(px - rgb) <= TOL, axis=2).sum())


def erode(m, n):
    for _ in range(n):
        e = m.copy()
        e[1:, :] &= m[:-1, :]
        e[:-1, :] &= m[1:, :]
        e[:, 1:] &= m[:, :-1]
        e[:, :-1] &= m[:, 1:]
        m = e
    return m


def one(name):
    key = mod("blender.build").PROP_NAME
    return sorted((o for o in bpy.context.scene.objects if o.get(key) == name), key=lambda o: o.name)[0]


# ---------------------------------------------------------------------------
# the steps
# ---------------------------------------------------------------------------

@step
def s_esc_press():
    ui()[0].event_simulate(type="ESC", value="PRESS", x=700, y=500)
    return 0.3


@step
def s_esc_release():
    ui()[0].event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 0.5


@step
def s_start():
    # put back at the end: Blender saves changed preferences when it closes (CLAUDE.md 8)
    sysp = bpy.context.preferences.system
    KEPT.update(overlap=sysp.use_region_overlap, scale=bpy.context.preferences.view.ui_scale, aa=sysp.viewport_aa)
    sysp.use_region_overlap = False                         # else the side panel is see-through
    bpy.context.preferences.view.ui_scale = 1.0
    sysp.viewport_aa = "OFF"                                # edges that settle over several redraws: none
    # task 0502: the joint arrow as before (lines over everything, no wedge, edge or label) – this test judges the tint
    p0 = prefs()
    KEPT["arrows"] = {k: getattr(p0, k) for k in ARROW_KEYS}
    p0.joint_arrow_rotate, p0.joint_arrow_slide, p0.joint_arrow_edge = "RING", "LINE", False
    p0.joint_arrow_behind, p0.joint_arrow_label = "OVER", "NONE"
    # task 0476a: the joint's parts as Tint only – Tint + edges draws the edges faintly through the column in front
    # (on purpose), which this test's "the column unchanged" would count; ui_test_part_show.py judges the edges
    p0.part_show_joints = "TINT"
    C = mod("core.colours")
    ac = mod("blender.app_colour")
    p = prefs()
    S["start"] = ac.app(p)
    log("app colour at start", S["start"], "highlight", ac.highlight_hex(p))
    want = C.shades(S["start"]).fill
    for path, field in ac.FIELDS:
        got = ac.theme_colour(path, field)
        if got != want:
            check("at start every accent field of the theme holds the app colour's button shade", False,
                  f"{path}.{field} {got}, not {want}")
            break
    else:
        check("at start every accent field of the theme holds the app colour's button shade", True,
              f"{len(ac.FIELDS)} fields, {want}")
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    sc = bpy.context.scene
    j = mod("blender.tour")._boom_joint(sc)
    S["joint"] = j.name
    _w, area, _r, _sb = ui()
    sp = area.spaces[0]
    sp.show_region_ui = True
    ov = sp.overlay
    ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_text = ov.show_cursor = False
    sp.shading.type = "SOLID"
    P = mod("blender.panels")
    P.show_only(["FRESING_PT_joints"])
    names = [x.name for x in sc.fresing.joints]
    with override():
        sc.fresing.joints_index = names.index(j.name)       # the list row's update shows the joint
    shown = mod("blender.joint_show").active()
    S["boom"] = set(shown["main"])
    check("the boom joint is shown (what it moves)", shown["kind"] == "joint" and len(S["boom"]) >= 2, str(shown)[:160])
    redraw()
    return 1.2


@step
def s_row_green():
    C = mod("core.colours")
    px = pixels(grab_side("side_start.png"))
    S["n_start"] = n = count(px, C.shades(S["start"]).fill)
    check("the picked joint row is drawn in the app colour's button shade", n >= ROW_MIN, f"{n} px of {C.shades(S['start']).fill}")
    mod("blender.app_colour").set_preset("app", "blue", prefs())
    redraw()
    return 1.0


@step
def s_row_blue():
    C = mod("core.colours")
    ac = mod("blender.app_colour")
    blue = C.shades(C.BY_KEY["blue"][1]).fill
    check("Blue picked: the theme's list row holds Blue's button shade", ac.theme_colour() == blue,
          f"{ac.theme_colour()} vs {blue}")
    px = pixels(grab_side("side_blue.png"))
    nb, ng = count(px, blue), count(px, C.shades(S["start"]).fill)
    check("…and the side panel draws the picked row in it, the old colour gone", nb >= ROW_MIN and ng < max(10, S.get("n_start", 0) // 10),
          f"{nb} px blue, {ng} px of the old colour")
    S["own"] = [("magenta", (1.0, 0.0, 1.0)), ("teal", (0x1E / 255, 0x9C / 255, 0x9F / 255))]
    return 0.3


def _marker_spots(px):
    """Every false marker spot in a side-panel picture: the lesson highlight's own test (and its greyed test), and the
    side panel's other markers (study 0477's marker_check)."""
    hl = mod("blender.highlight")
    C = mod("core.colours")
    rgba = np.zeros(px.shape[:2] + (4,), np.uint8)
    rgba[:, :, :3] = px[::-1]                                # y up, as the highlight reads them
    rgba[:, :, 3] = 255
    out = {}
    for name, m in hl.MARKS.items():
        spots = hl.find_marks(np.ascontiguousarray(rgba), m, greyed=list(m).count(255) == 2 and 0 in m)
        if spots:
            out["lesson " + name] = spots[:3]
    for name, m in C.MARKERS.items():
        if name.startswith("lesson"):
            continue
        spots = hl.find_marks(np.ascontiguousarray(rgba), m)
        if spots:
            out[name] = spots[:3]
    return out


@step
def s_own_colour():
    if not S["own"]:
        return 0.2
    name, rgb = S["own"][0]
    prefs().app_colour = rgb                                 # as the colour picker sets it (its update applies it)
    redraw()
    S["now"] = name
    return 1.0


@step
def s_own_checked():
    C = mod("core.colours")
    ac = mod("blender.app_colour")
    name, rgb = S["own"].pop(0)
    px = pixels(grab_side(f"side_{name}.png"))
    spots = _marker_spots(px)
    check(f"own colour {name} ({ac.app()}): the side panel shows no spot a marker test would take", not spots,
          str(spots)[:200])
    s = ac.shades()
    check(f"…its drawn shades are nudged off the markers", all(C.is_safe(getattr(s, k)) for k in ("fill", "line", "rider", "icon"))
          and C.is_safe(C.shades(ac.highlight_hex()).base), f"fill {s.fill}")
    if S["own"]:
        _i[0] -= 2                                           # the next own colour
    return 0.3


@step
def s_back():
    ac = mod("blender.app_colour")
    ac.back(prefs())
    check("Back to … puts the start colour back", ac.app() == mod("core.colours").DEFAULT and ac.is_back(),
          ac.app())
    S["jobs"] = []
    for v in VIEWS:
        S["jobs"] += [("view", v), ("mask", v), ("off", v), ("on", v)]
    return 0.5


def _set_view(key):
    eye, at = (Vector(x) for x in VIEWS[key])
    rv = ui()[1].spaces[0].region_3d
    rv.view_perspective = "PERSP"
    d = at - eye
    rv.view_rotation = d.to_track_quat("-Z", "Y")
    rv.view_location = at
    rv.view_distance = d.length


def _mask(on):
    sp = ui()[1].spaces[0]
    sc = bpy.context.scene
    if on:
        S["shade"] = (sp.shading.light, sp.shading.color_type, sp.overlay.show_overlays)
        sp.shading.light, sp.shading.color_type, sp.overlay.show_overlays = "FLAT", "OBJECT", False
        S["colour"] = {}
        for o in sc.objects:
            if o.type == "MESH":
                S["colour"][o.name] = tuple(o.color)
                o.color = (1, 0, 0, 1) if o.name in S["boom"] else (0, 0, 1, 1)
    else:
        sp.shading.light, sp.shading.color_type, sp.overlay.show_overlays = S["shade"]
        for n, c in S["colour"].items():
            sc.objects[n].color = c


def _judge(view):
    m = pixels(os.path.join(OUT, f"view_{view}_mask.png"))
    off = pixels(os.path.join(OUT, f"view_{view}_off.png"))
    on = pixels(os.path.join(OUT, f"view_{view}_on.png"))
    boom = erode((m[:, :, 0] > 200) & (m[:, :, 1] < 60) & (m[:, :, 2] < 60), 2)
    rest = erode((m[:, :, 2] > 200) & (m[:, :, 0] < 60) & (m[:, :, 1] < 60), 2)
    arrow = (on[:, :, 0] > 200) & (on[:, :, 1] > 150) & (on[:, :, 2] < 90)       # the joint's yellow arrow
    boom, rest = boom & ~arrow, rest & ~arrow
    d = np.abs(on - off).sum(axis=2)
    tinted = float((d[boom] > 8).mean()) if boom.any() else 0.0
    changed = float((d[rest] > 8).mean()) if rest.any() else 1.0
    toward = 0.0
    if boom.any():                                            # moved towards the highlight colour, not elsewhere
        h = np.array(mod("core.colours").rgb(mod("blender.app_colour").highlight_hex()), np.float64)
        a = np.abs(off[boom] - h).sum(axis=1)
        b = np.abs(on[boom] - h).sum(axis=1)
        toward = float((b < a).mean())
    log(f"METRIC tint_{view}_boom {tinted:.4f} rest {changed:.4f} toward {toward:.4f} "
        f"({int(boom.sum())} boom px, {int(rest.sum())} other px)")
    check(f"{view}: the boom's visible pixels are tinted whole (no stripes)", tinted >= TINTED and toward >= TINTED,
          f"{tinted:.4f} changed, {toward:.4f} towards the highlight colour of {int(boom.sum())} px")
    check(f"{view}: the parts it does not move (the column in front) are unchanged", changed <= FRONT_MAX,
          f"{changed:.4f} of {int(rest.sum())} px changed")


@step
def s_tint():
    if not S["jobs"]:
        return 0.2
    job, view = S["jobs"].pop(0)
    sc = bpy.context.scene
    js = mod("blender.joint_show")
    if job == "view":
        _set_view(view)
    elif job == "mask":
        _mask(True)
    elif job == "off":
        js.clear()
    elif job == "on":
        js.show(sc, "joint", S["joint"])
    redraw()
    S["pending"] = (job, view)
    return 1.2


@step
def s_tint_grab():
    job, view = S.pop("pending")
    if job != "view":
        grab_view(f"view_{view}_{job}.png")
    if job == "mask":
        _mask(False)
    if job == "on":
        try:
            _judge(view)
        except Exception:
            check(f"{view}: judged", False, traceback.format_exc()[-300:])
    if S["jobs"]:
        _i[0] -= 2
    redraw()
    return 0.6


@step
def s_guide_view():
    """GUIDE_OUT set: the joint display's guide picture (docs/img/view_joint_shown.png) – the boom shown, normal look."""
    if not os.environ.get("GUIDE_OUT"):
        return 0.1
    bpy.context.preferences.system.viewport_aa = KEPT.get("aa", "FXAA")
    for k, v in KEPT.get("arrows", {}).items():          # task 0502: the guide shows the arrow as the user has it
        setattr(prefs(), k, v)
    VIEWS["guide"] = ((8.0, -6.0, 4.6), (3.8, 1.4, 2.1))
    _set_view("guide")
    ui()[1].spaces[0].overlay.show_floor = False
    mod("blender.joint_show").show(bpy.context.scene, "joint", S["joint"])
    redraw()
    return 1.5


@step
def s_guide_grab():
    out = os.environ.get("GUIDE_OUT")
    if not out:
        return 0.1
    path = grab_view("guide_joint_shown.png")
    px = pixels(path)
    h, w = px.shape[:2]
    away = np.abs(px - px[h // 2, 4]).sum(axis=2) > 24          # what is not the view's background
    away[:, w - 160:] = False                                   # (the navigation buttons at the right)
    rows = np.nonzero(away.sum(axis=1) > 40)[0]                 # (thin lines – the horizon – left out)
    cols = np.nonzero(away.sum(axis=0) > 12)[0]
    pad = 30
    x0, x1 = max(0, cols[0] - pad), min(w, cols[-1] + pad)
    y0, y1 = max(0, rows[0] - pad), min(h, rows[-1] + pad)
    dst = os.path.join(out, "view_joint_shown.png")
    subprocess.run(["convert", path, "-crop", f"{x1 - x0}x{y1 - y0}+{x0}+{y0}", "+repage", "-resize", "760x>", "-gravity", "North", "-crop", "760x400+0+0", "+repage", dst],
                   check=False)
    log("guide picture", dst)
    return 0.2


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    if KEPT:
        sysp = bpy.context.preferences.system
        sysp.use_region_overlap = KEPT["overlap"]
        bpy.context.preferences.view.ui_scale = KEPT["scale"]
        sysp.viewport_aa = KEPT["aa"]
        for k, v in KEPT.get("arrows", {}).items():
            setattr(prefs(), k, v)
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_w = [0.0]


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
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 120:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
