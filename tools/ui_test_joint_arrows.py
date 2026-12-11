"""Real-app test, task 0502: the clicked joint's arrow in the user's style (Fresing Settings > Colours > Joint arrows).

On the test crane (tests/data/test_crane_a.step): the boom joint as the test tour makes it (rotate, limits -10° … 60°,
at 30°) and a trolley joint riding on it (slide, limits 0 … 1.5 m, at 0.6 m).

1. **Each style draws only near its arrow.** A 3D-view picture of the joint shown without its arrow, then one per
   style (4 rotate styles on the boom, 4 slide styles on the trolley): pixels changed – and enough of them – only
   inside the arrow's own drawing (its points projected into the view, a margin round them) and the label's box.
2. **The label** reads "Boom · 30.0°" / "Trolley · 600.0 mm" and its box is drawn dark.
3. **Fainter behind parts:** from in front of the column, "Fainter" draws the arrow where the column hides it at well
   under the strength of "Over all", and the same where nothing is in front.
4. **The settings round trip:** a style changed in the preferences is written to the settings file and read back.

UITEST_PICTURES=<folder>: also the owner's pictures – each of the 8 styles on the crane, the view 2560 px wide, 100 %
crops round each arrow, the dark edge on / off on the yellow boom, the label – and one contact sheet
``contact_sheet.png`` (run with a screen at least 2700 px wide).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/arr xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_joint_arrows.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "jointarrows",
    "checks": 24,
    "run": "app",
    "about": ("Real app: the clicked joint's arrow in each of the 8 styles (task 0502) changes the view only at the "
              "arrow and its label, the label reads the joint's name and value, Fainter draws it fainter behind the "
              'column, the settings are kept in the settings file (ui_test_joint_arrows.py)'),
}

import importlib
import json
import math
import os
import subprocess
import time
import traceback

import bpy
import numpy as np
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_joint_arrows"))
PICS = os.environ.get("UITEST_PICTURES", "")
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
if PICS:
    os.makedirs(PICS, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_joint_arrows.log"), "w")
RESULTS = []
S = {}
STEPS = []
KEPT = {}

DIFF = 30                  # a pixel changed: the sum of its channels moved by more than this
MARGIN = 28                # px round the arrow's projected points that may change (line widths, heads, dots, edge)
MIN_DRAWN = 150            # an arrow changes at least this many pixels
STRAY = 12                 # changed pixels allowed outside the arrow and the label (noise)
VIEWS = {                  # eye, looked-at point (metres)
    "whole": ((11.0, -8.0, 7.0), (3.0, 1.5, 2.6)),
    "front": ((-3.2, 1.2, 1.5), (4.0, 1.5, 2.55)),          # the column in front of the boom's pin
}
ROTATE = ("LIMITS", "CURVED", "RING", "SOLID")
SLIDE = ("LIMITS", "LINE", "SOLID", "BAR")
ROTATE_TITLES = {"LIMITS": "Curved + limits ★", "CURVED": "Curved arrow", "RING": "Axis arrow + ring (before)",
                 "SOLID": "Solid curved arrow"}
SLIDE_TITLES = {"LIMITS": "Both ways + limits ★", "LINE": "Line arrow (before)", "SOLID": "Solid 3D arrow",
                "BAR": "Travel bar"}
SETTINGS = ("joint_arrow_slide", "joint_arrow_rotate", "joint_arrow_edge", "joint_arrow_behind", "joint_arrow_label",
            "joint_arrow_size")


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


def grab_view(name, folder=OUT):
    win, _area, region, _sb = ui()
    path = os.path.join(folder, name)
    subprocess.run(["import", "-window", "root", "-crop",
                    f"{region.width}x{region.height}+{region.x}+{win.height - (region.y + region.height)}", "+repage",
                    path], check=False)
    return path


def pixels(path):
    raw = subprocess.run(["convert", path, "-depth", "8", "rgb:-"], capture_output=True).stdout
    w, h = map(int, subprocess.run(["identify", "-format", "%w %h", path], capture_output=True,
                                   text=True).stdout.split())
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.int16)


def one(name):
    key = mod("blender.build").PROP_NAME
    return sorted((o for o in bpy.context.scene.objects if o.get(key) == name), key=lambda o: o.name)[0]


def set_view(key):
    eye, at = (Vector(x) for x in VIEWS[key])
    rv = ui()[1].spaces[0].region_3d
    rv.view_perspective = "PERSP"
    d = at - eye
    rv.view_rotation = d.to_track_quat("-Z", "Y")
    rv.view_location = at
    rv.view_distance = d.length


def close_view(name):
    """The owner's pictures: a view of the joint's arrow from the front-right, its drawing a few hundred pixels across
    (the same view for every style of one joint)."""
    js = mod("blender.joint_show")
    key = ("close", name)
    if key not in S:
        p = prefs()
        was = (p.joint_arrow_rotate, p.joint_arrow_slide)
        p.joint_arrow_rotate = p.joint_arrow_slide = "LIMITS"
        sh = js._arrow()
        p.joint_arrow_rotate, p.joint_arrow_slide = was
        pts = [Vector(q) for q in sh.lines]
        mid = sum(pts, Vector()) / len(pts)
        ext = max((q - mid).length for q in pts)
        d = Vector((1.0, -1.25, 0.7)).normalized()
        S[key] = (mid + d * ext * 10.0, mid)
    VIEWS["close"] = S[key]
    set_view("close")


def show(name):
    sc = bpy.context.scene
    names = [x.name for x in sc.fresing.joints]
    with override():
        sc.fresing.joints_index = names.index(name)          # as a click on the list row


def arrow_off(off: bool):
    js = mod("blender.joint_show")
    if off:
        S["real_arrow"] = js._arrow
        js._arrow = lambda: None
    elif "real_arrow" in S:
        js._arrow = S.pop("real_arrow")


def set_style(**kw):
    p = prefs()
    for k, v in kw.items():
        setattr(p, "joint_arrow_" + k, v)


def projected_box():
    """(x0, y0, x1, y1) in picture pixels (top left = 0, 0) of the shown arrow's points, and the label's box."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    js = mod("blender.joint_show")
    sh = js._arrow()
    _win, _area, region, _sb = ui()
    rv3d = ui()[1].spaces[0].region_3d
    pts = sh.lines + sh.thick + sh.thin + sh.light + sh.dark + sh.fill + sh.dots
    xy = [location_3d_to_region_2d(region, rv3d, Vector(p)) for p in pts]
    xy = np.array([(q.x, region.height - q.y) for q in xy if q is not None])
    box = (xy[:, 0].min(), xy[:, 1].min(), xy[:, 0].max(), xy[:, 1].max())
    for nx, ny, nw, nh, _t in js._S.get("number_boxes", {}).get(region.as_pointer(), []):   # task 0551h: the limits' numbers
        box = (min(box[0], nx), min(box[1], region.height - (ny + nh)), max(box[2], nx + nw),
               max(box[3], region.height - ny))
    lab = js._S["label_box"].get(region.as_pointer())
    lbox = None
    if lab:
        x, y, w, h, _t = lab
        lbox = (x, region.height - (y + h), x + w, region.height - y)
    return box, lbox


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
    sysp = bpy.context.preferences.system
    p = prefs()
    KEPT.update(overlap=sysp.use_region_overlap, scale=bpy.context.preferences.view.ui_scale, aa=sysp.viewport_aa,
                arrows={k: getattr(p, k) for k in SETTINGS})
    sysp.use_region_overlap = False
    bpy.context.preferences.view.ui_scale = 1.0
    sysp.viewport_aa = "FXAA" if PICS else "OFF"
    defaults = {k: getattr(p, k) for k in SETTINGS}
    check("the owner's picks are the defaults", defaults == {
        "joint_arrow_slide": "LIMITS", "joint_arrow_rotate": "LIMITS", "joint_arrow_edge": True,
        "joint_arrow_behind": "FAINT", "joint_arrow_label": "NAME_VALUE", "joint_arrow_size": "AUTO"}, str(defaults))
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    sc = bpy.context.scene
    joints = mod("blender.joints")
    jb = mod("blender.tour")._boom_joint(sc)
    jb.use_limits = True
    jb.rot_min, jb.rot_max = math.radians(-10), math.radians(60)
    trolley = one("TROLLEY.ASM")
    joints.create(sc, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=one("BOOM.ASM"), name="Trolley")
    jt = sc.fresing.joints["Trolley"]
    jt.use_limits = True
    jt.slide_min, jt.slide_max = 0.0, 1.5
    jb = sc.fresing.joints[jb.name]
    joints.set_value(jb, math.radians(30))
    joints.set_value(jt, 0.6)
    S.update(boom=jb.name, trolley="Trolley")
    _w, area, _r, _sb = ui()
    sp = area.spaces[0]
    sp.show_region_ui = not PICS
    ov = sp.overlay
    ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_text = ov.show_cursor = False
    sp.shading.type = "SOLID"
    mod("blender.panels").show_only(["FRESING_PT_joints"])
    show(jb.name)
    check("the boom joint is shown", mod("blender.joint_show").active()["name"] == jb.name)
    # the jobs: (view, joint, kind of picture, style)
    jobs = []
    for view in ("whole",):
        jobs.append((view, S["boom"], "base", None))
        jobs += [(view, S["boom"], "rotate", st) for st in ROTATE]
        jobs.append((view, S["trolley"], "base", None))
        jobs += [(view, S["trolley"], "slide", st) for st in SLIDE]
    jobs += [("front", S["boom"], "base", None), ("front", S["boom"], "behind", "OVER"),
             ("front", S["boom"], "behind", "FAINT")]
    if PICS:
        jobs += [("close", S["boom"], "pic_rotate", st) for st in ROTATE]
        jobs += [("close", S["trolley"], "pic_slide", st) for st in SLIDE]
        jobs += [("close", S["boom"], "pic_edge", False), ("close", S["boom"], "pic_edge", True)]
        jobs += [("close", S["boom"], "pic_behind", "OVER"), ("close", S["boom"], "pic_behind", "FAINT")]
    S["jobs"] = jobs
    redraw()
    return 1.2


def _judge(job, path):
    view, name, kind, st = job
    on = pixels(path)
    base = pixels(S[("base", view, name)])
    changed = np.abs(on - base).sum(axis=2) > DIFF
    (x0, y0, x1, y1), lbox = S["boxes"]
    allowed = np.zeros(changed.shape, bool)
    h, w = changed.shape
    allowed[max(0, int(y0 - MARGIN)):min(h, int(y1 + MARGIN)), max(0, int(x0 - MARGIN)):min(w, int(x1 + MARGIN))] = True
    if lbox is not None:
        allowed[max(0, int(lbox[1] - 3)):min(h, int(lbox[3] + 3)), max(0, int(lbox[0] - 3)):min(w, int(lbox[2] + 3))] = True
    inside = int((changed & allowed).sum())
    outside = int((changed & ~allowed).sum())
    log(f"METRIC arrow_{kind}_{st} drawn {inside} px, outside {outside} px")
    check(f"{kind} style {st}: the picture changes only at the arrow and its label",
          inside >= MIN_DRAWN and outside <= STRAY, f"{inside} px at the arrow, {outside} elsewhere")
    if lbox is not None:
        box = on[int(lbox[1]) + 1:int(lbox[3]) - 1, int(lbox[0]) + 1:int(lbox[2]) - 1]
        dark = float((box.sum(axis=2) < 200).mean()) if box.size else 0.0
        log(f"label box {[round(v) for v in lbox]} dark {dark:.2f}")
        S.setdefault("label_dark", []).append(dark)


@step
def s_job():
    if not S["jobs"]:
        return 0.1
    job = S["jobs"].pop(0)
    view, name, kind, st = job
    if mod("blender.joint_show").active()["name"] != name:
        show(name)
    if view == "close":
        close_view(name)
    else:
        set_view(view)
    arrow_off(kind == "base")
    kind = kind.replace("pic_", "")
    if kind == "rotate":
        set_style(rotate=st, label="NAME_VALUE", behind="FAINT", edge=True)
    elif kind == "slide":
        set_style(slide=st, label="NAME_VALUE", behind="FAINT", edge=True)
    elif kind == "behind":
        set_style(rotate="LIMITS", behind=st, label="NONE")
    elif kind == "edge":
        set_style(rotate="LIMITS", behind="FAINT", label="NAME_VALUE", edge=st)
    if kind == "base":
        set_style(label="NAME_VALUE", behind="FAINT", edge=True)
    S["pending"] = job
    redraw()
    return 1.0


@step
def s_grab():
    job = S.pop("pending")
    view, name, kind, st = job
    js = mod("blender.joint_show")
    path = grab_view(f"{view}_{name}_{kind}_{st}.png")
    if kind == "base":
        S[("base", view, name)] = path
    elif kind.startswith("pic_"):
        S.setdefault("pics", []).append((job, path, projected_box()))
    else:
        try:
            S["boxes"] = projected_box()
            if kind in ("rotate", "slide"):
                _judge(job, path)
                want = f"{name} · 30.0°" if name == S["boom"] else f"{name} · 600.0 mm"
                lab = js._S["label_box"].get(ui()[2].as_pointer())
                check(f"{kind} style {st}: the label reads '{want}'", js.label() == want and lab and lab[4] == want,
                      f"{js.label()!r}, drawn {lab[4] if lab else None!r}")
            if kind == "behind":
                S[("behind", st)] = path
        except Exception:
            check(f"{kind} {st}: judged", False, traceback.format_exc()[-400:])
    arrow_off(False)
    if S["jobs"]:
        _i[0] -= 2
    redraw()
    return 0.4


@step
def s_behind():
    """Fainter: where the column hides the arrow, it is drawn at well under the strength of Over all."""
    base = pixels(S[("base", "front", S["boom"])])
    over = np.abs(pixels(S[("behind", "OVER")]) - base).sum(axis=2)
    faint = np.abs(pixels(S[("behind", "FAINT")]) - base).sum(axis=2)
    strong = over > 120
    fainter = int((strong & (faint < 0.6 * over)).sum())
    same = int((strong & (faint >= 0.85 * over)).sum())
    log(f"METRIC behind strong {int(strong.sum())} fainter {fainter} same {same}")
    check("Fainter: the arrow behind the column is fainter than Over all draws it", fainter >= 60,
          f"{fainter} of {int(strong.sum())} px fainter")
    check("Fainter: where nothing is in front it is as strong as Over all", same >= 60,
          f"{same} px as strong")
    dark = S.get("label_dark", [])
    check("the label's box is drawn dark", dark and min(dark) > 0.5, f"dark share {[round(x, 2) for x in dark]}")
    return 0.2


@step
def s_cost_start():
    """The arrow's cost per redraw: its shapes and its drawing (batches made and drawn), timed in the view's draw."""
    js = mod("blender.joint_show")
    set_style(rotate="LIMITS", slide="LIMITS", behind="FAINT", edge=True, label="NAME_VALUE")
    show(S["boom"])
    set_view("whole")
    S["times"], S["real_draw"] = [], js.draw_arrow

    def timed(*a, **k):
        t0 = time.perf_counter()
        S["real_draw"](*a, **k)
        S["times"].append((time.perf_counter() - t0) * 1000.0)
    js.draw_arrow = timed
    S["shape_ms"] = []
    for _ in range(20):
        t0 = time.perf_counter()
        js._arrow()
        S["shape_ms"].append((time.perf_counter() - t0) * 1000.0)
    for _ in range(10):
        redraw()
        bpy.ops.wm.redraw_timer(type="DRAW_WIN", iterations=1)
    return 0.5


@step
def s_cost():
    js = mod("blender.joint_show")
    js.draw_arrow = S.pop("real_draw")
    t = sorted(S["times"])
    a = sorted(S["shape_ms"])
    if t:
        log(f"METRIC arrow per redraw: shapes {a[len(a) // 2]:.2f} ms, drawn {t[len(t) // 2]:.2f} ms (median of "
            f"{len(t)} redraws)")
    check("the arrow costs little per redraw", t and t[len(t) // 2] < 15.0 and a[len(a) // 2] < 5.0,
          f"shapes {a[len(a) // 2]:.2f} ms, drawing {t[len(t) // 2] if t else None} ms")
    return 0.2


@step
def s_settings():
    """The settings round trip: a style changed is written to the settings file and read back."""
    st = mod("blender.settings_store")
    p = prefs()
    p.joint_arrow_rotate = "SOLID"
    p.joint_arrow_edge = False
    st.save(p)
    try:
        with open(st.path(), encoding="utf-8") as f:
            data = json.load(f)
        vals = data.get("settings", data)
        check("the arrow settings are written to the settings file",
              vals.get("joint_arrow_rotate") == "SOLID" and vals.get("joint_arrow_edge") is False,
              f"{vals.get('joint_arrow_rotate')}, {vals.get('joint_arrow_edge')}")
        p.joint_arrow_rotate = "CURVED"
        p.joint_arrow_edge = True
        st.load(p)
        check("the arrow settings are read back from it", p.joint_arrow_rotate == "SOLID" and not p.joint_arrow_edge,
              f"{p.joint_arrow_rotate}, {p.joint_arrow_edge}")
    except Exception:
        check("settings round trip", False, traceback.format_exc()[-300:])
    us = mod("blender.ui_settings")
    check("Settings > Colours draws (with Joint arrows)", "colours" in us.draw_all(bpy.context))
    return 0.2


@step
def s_pictures():
    """UITEST_PICTURES: the 2560 px views, 100 % crops round each arrow, the contact sheet."""
    if not PICS:
        return 0.1
    crops = []
    cw, ch = 900, 600                                         # 100 % crops, one size
    for (view, name, kind, st), path, (box, lbox) in S.get("pics", []):
        kind = kind.replace("pic_", "")
        if kind == "rotate":
            title = f"Rotate joint · {ROTATE_TITLES[st]}"
        elif kind == "slide":
            title = f"Slide joint · {SLIDE_TITLES[st]}"
        elif kind == "behind":
            title = f"Behind parts · {'Fainter ★' if st == 'FAINT' else 'Over all (before)'}"
        else:
            title = f"Dark edge {'on ★' if st else 'off'}"
        big = os.path.join(PICS, f"view_{kind}_{st}.png")
        w, h = map(int, subprocess.run(["identify", "-format", "%w %h", path], capture_output=True,
                                       text=True).stdout.split())
        x0 = max(0, (w - 2560) // 2)
        subprocess.run(["convert", path, "-crop", f"2560x{h}+{x0}+0", "+repage", big], check=False)
        x0, y0, x1, y1 = box
        if lbox is not None:
            x0, y0, x1, y1 = min(x0, lbox[0]), min(y0, lbox[1]), max(x1, lbox[2]), max(y1, lbox[3])
        cx, cy = int((x0 + x1) / 2 - cw / 2), int((y0 + y1) / 2 - ch / 2)
        cx, cy = min(max(cx, 0), w - cw), min(max(cy, 0), h - ch)
        crop = os.path.join(PICS, f"crop_{kind}_{st}.png")
        subprocess.run(["convert", path, "-crop", f"{cw}x{ch}+{cx}+{cy}", "+repage", crop], check=False)
        crops.append((crop, title))
    args = ["montage"]
    for crop, title in crops:
        args += ["-label", title, crop]
    args += ["-tile", "4x", "-geometry", "+6+6", "-background", "#202020", "-fill", "white",
             "-pointsize", "22", os.path.join(PICS, "contact_sheet.png")]
    subprocess.run(args, check=False)
    log("pictures in", PICS)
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
        p = prefs()
        for k, v in KEPT["arrows"].items():
            setattr(p, k, v)
        mod("blender.settings_store").save(p)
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
