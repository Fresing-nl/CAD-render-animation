"""Real-app test, task 0476a: a list row shows its parts in the 3D view (``blender/part_show.py``).

On the test crane (tests/data/test_crane_a.step), its orange group "Welded frames & structures #F9A800" (the boom and
the pedestal) shown through the test hook ``part_show.show_group`` (the lists are wired by task 0476b):

1. **Each look draws only on the row's parts:** a 3D-view picture with nothing shown, then one per look (Tint + edges,
   Edges only, Tint only, See-through, Rest faded): the pixels changed lie inside the row's parts' screen boxes (a
   margin for the lines) and the label's box – Rest faded greys everything else instead.
2. **Edges only keeps the paint true:** on the parts' visible faces, more than 4 px from any of their edges (the edges
   projected into the view), the pixels are within ΔE 2 of the picture with nothing shown.
3. **The green crane (RAL 6018):** the group painted #57A639 – Tint + edges and Edges only: the edges' pixels stand
   out (ΔE) from the paint.
4. **The label** "<row> · n parts" at the top of the view; the fallbacks (a low edge / triangle limit) say so in it.
5. **A joint** (the boom, clicked in the list) draws through part_show: Tint + edges + 0502's arrow.
6. **What ends it:** Esc over the view, a selection change, a render starting, another project opened.
7. **Never in outputs:** a Cycles F12 picture and an EEVEE frame of the animation are the same with and without a show
   (the render's own clear taken off for the test).
8. **The Client view:** a show draws there too and Esc ends it.
9. **The mill's guides under the way covers** (tests/data/test_mill.step, "LINEAR RAIL Y"): their edges show where the
   saddle and covers are in front of them, and fainter there than where nothing is in front.

UITEST_PICTURES=<folder>: also the owner's pictures – each look on the orange group, Tint + edges and Edges only on the
green crane, the mill's guides, the boom joint, the view 2560 px wide, 100 % crops – and ``contact_sheet.png`` (run with
a screen at least 2700 px wide).

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/ps xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_part_show.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "partshow",
    "checks": 53,
    "run": "app",
    "about": ('Real app: a list row shows its parts (task 0476a) – each of the five looks changes the view only on the '
              "row's parts and the label (Rest faded greys the rest), Edges only keeps the paint within dE 2 away from "
              "the edges, the edges read on a RAL 6018 crane, the mill's guides fainter under the way covers, the size "
              "fallbacks' label, a joint drawn through it, Esc / a selection / a render / another project end it, a "
              'Cycles and an EEVEE picture the same with it, the Client view (ui_test_part_show.py)'),
}

import importlib
import math
import os
import subprocess
import time
import traceback

import bpy
import numpy as np
from mathutils import Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_part_show"))
PICS = os.environ.get("UITEST_PICTURES", "")
GUIDE = os.environ.get("GUIDE_OUT", "")    # the guide's picture of the five looks (docs/img/view_part_show_looks.png)
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
MILL = os.path.join(HERE, "..", "tests", "data", "test_mill.step")
os.makedirs(OUT, exist_ok=True)
if PICS:
    os.makedirs(PICS, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_part_show.log"), "w")
RESULTS = []
S = {}
STEPS = []
KEPT = {}

GROUP = "Welded frames & structures #F9A800"
LOOKS = ("TINT_EDGES", "EDGES", "TINT", "SEE_THROUGH", "FADED")
TITLES = {"TINT_EDGES": "Tint + edges", "EDGES": "Edges only", "TINT": "Tint only", "SEE_THROUGH": "See-through",
          "FADED": "Rest faded"}
DIFF = 24                  # a pixel changed: the sum of its channels moved by more than this
MARGIN = 10                # px round the parts' screen boxes that may change (line widths, halo)
MIN_DRAWN = 400            # a look changes at least this many pixels
STRAY = 40                 # changed pixels allowed outside the parts and the label (noise)
PAINT_DE = 2.0             # Edges only: the paint within this ΔE (CIE76) of no show, more than 4 px from an edge
GREEN = "#57A639"          # RAL 6018 yellow green
VIEWS = {                  # eye, looked-at point (metres)
    "whole": ((14.0, -10.0, 9.0), (3.5, 1.5, 1.8)),
    "mill": ((1.9, -2.6, 1.0), (0.0, 0.1, -0.3)),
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
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def prefs():
    return mod("blender.prefs").get()


def ps():
    return mod("blender.part_show")


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def grab_view(name, folder=OUT):
    win, _area, region = ui()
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


def lab(px):
    """CIE Lab of (…, 3) sRGB 0 … 255 (D65)."""
    c = px.astype(np.float64) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def delta_e(a, b):
    return np.linalg.norm(lab(a) - lab(b), axis=-1)


def dilate(m, n):
    for _ in range(n):
        e = m.copy()
        e[1:, :] |= m[:-1, :]
        e[:-1, :] |= m[1:, :]
        e[:, 1:] |= m[:, :-1]
        e[:, :-1] |= m[:, 1:]
        m = e
    return m


def erode(m, n):
    return ~dilate(~m, n)


def set_view(key):
    eye, at = (Vector(x) for x in VIEWS[key])
    rv = ui()[1].spaces[0].region_3d
    rv.view_perspective = "PERSP"
    d = at - eye
    rv.view_rotation = d.to_track_quat("-Z", "Y")
    rv.view_location = at
    rv.view_distance = d.length


def project(points):
    """(n, 2) picture pixels (x right, y down) of world points; NaN where behind the eye."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    _w, area, region = ui()
    rv3d = area.spaces[0].region_3d
    out = []
    for p in points:
        q = location_3d_to_region_2d(region, rv3d, Vector(p))
        out.append((q.x, region.height - q.y) if q is not None else (np.nan, np.nan))
    return np.array(out, np.float64)


def parts_box_mask(shape, objs):
    """The union of the parts' projected boxes (their 8 corners), widened by ``MARGIN``."""
    h, w = shape
    m = np.zeros((h, w), bool)
    for ob in objs:
        xy = project([ob.matrix_world @ Vector(c) for c in ob.bound_box])
        xy = xy[~np.isnan(xy).any(1)]
        if not len(xy):
            continue
        x0, y0 = np.floor(xy.min(0) - MARGIN).astype(int)
        x1, y1 = np.ceil(xy.max(0) + MARGIN).astype(int)
        m[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = True
    return m


def label_mask(shape):
    h, w = shape
    m = np.zeros((h, w), bool)
    _w, _a, region = ui()
    lab_ = ps()._S["label_box"].get(region.as_pointer())
    if lab_:
        x, y, bw, bh, _t = lab_
        m[max(0, int(h - (y + bh)) - 2):min(h, int(h - y) + 2), max(0, int(x) - 2):min(w, int(x + bw) + 2)] = True
    return m


def edge_mask(shape, lines):
    """The shown edges (world line ends, pairs) drawn into a mask 1 px wide."""
    h, w = shape
    m = np.zeros((h, w), bool)
    if lines is None or not len(lines):
        return m
    xy = project(lines)
    a, b = xy[0::2], xy[1::2]
    ok = ~(np.isnan(a).any(1) | np.isnan(b).any(1))
    a, b = a[ok], b[ok]
    n = np.maximum(2, np.ceil(np.abs(b - a).max(1)).astype(int) + 1)
    for p, q, k in zip(a, b, n):
        t = np.linspace(0, 1, k)[:, None]
        pts = np.round(p + (q - p) * t).astype(int)
        good = (pts[:, 0] >= 0) & (pts[:, 0] < w) & (pts[:, 1] >= 0) & (pts[:, 1] < h)
        m[pts[good, 1], pts[good, 0]] = True
    return m


def group_parts():
    return mod("blender.logic").parts_in_group(bpy.context.scene, GROUP)


def show_group(look):
    with override():
        ps().show_group(bpy.context.scene, GROUP, look=look)
    redraw()


def clear():
    ps().clear()
    redraw()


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
    P = mod("core.part_show")
    KEPT.update(overlap=sysp.use_region_overlap, scale=bpy.context.preferences.view.ui_scale, aa=sysp.viewport_aa,
                looks={P.setting(k.key): getattr(p, P.setting(k.key)) for k in P.KINDS})
    sysp.use_region_overlap = False
    bpy.context.preferences.view.ui_scale = 1.0
    sysp.viewport_aa = "FXAA" if PICS or GUIDE else "OFF"
    got = {k.key: getattr(p, P.setting(k.key)) for k in P.KINDS}
    check("the owner's standards are the defaults", got == {k.key: k.standard for k in P.KINDS}, str(got))
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


@step
def s_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    _w, area, _r = ui()
    sp = area.spaces[0]
    sp.show_region_ui = False
    ov = sp.overlay
    ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_text = ov.show_cursor = False
    sp.shading.type = "SOLID"
    set_view("whole")
    clear()
    S["parts"] = [o.name for o in group_parts()]
    _r = ui()[2]
    S["esc_at"] = (_r.x + _r.width // 2, _r.y + _r.height // 2)
    check("the orange group has parts", len(S["parts"]) >= 2, str(S["parts"]))
    S["jobs"] = [("none", "")] + [("look", lk) for lk in LOOKS]
    return 1.2


def _judge_look(look, none, on, objs):
    shape = none.shape[:2]
    d = np.abs(on - none).sum(axis=2) > DIFF
    inside = parts_box_mask(shape, objs) | label_mask(shape)
    drawn = int(d[inside].sum())
    if look == "FADED":
        # the rest moves towards the sheet's own look: pixels of the other parts that stood out from it come closer
        rest = ~inside
        rest[:6, :] = rest[-6:, :] = rest[:, :6] = rest[:, -6:] = False       # the view's border lines
        rest[:520, -170:] = False                                             # its navigation gizmo, drawn over
        sheet = np.median(on[rest], axis=0)
        far = rest & (np.abs(none - sheet).sum(2) > 60)
        under = far & (np.abs(on - none).sum(2) > 0)          # the view's gizmos are drawn over the sheet
        closer = float((np.abs(on[under] - sheet).sum(1) < 0.8 * np.abs(none[under] - sheet).sum(1)).mean()) \
            if under.any() else 0.0
        share = float(under.sum() / max(1, far.sum()))
        check(f"{look}: the rest is under the grey sheet", under.sum() > 1000 and share > 0.8 and closer > 0.9,
              f"{closer:.3f} of {int(under.sum())} other parts' pixels faded ({share:.2f} of them under the sheet)")
    else:
        stray = int(d[~inside].sum())
        check(f"{look}: only the row's parts (and the label) change", stray <= STRAY,
              f"{stray} px changed outside, {drawn} inside")
    check(f"{look}: drawn", drawn >= MIN_DRAWN, f"{drawn} px")
    log(f"METRIC look_{look} drawn {drawn}")


@step
def s_look():
    job, look = S["jobs"][0]
    if job == "none":
        clear()
    else:
        show_group(look)
    return 1.0                              # past the 0.6 s pulse


@step
def s_look_grab():
    job, look = S["jobs"].pop(0)
    path = grab_view(f"crane_{look or 'none'}.png")
    if PICS:
        S.setdefault("pics", []).append((path, f"{TITLES.get(look, 'Nothing shown')} · orange group", "crane", look))
    if job == "look":
        try:
            a = ps().active()
            check(f"{look}: the label", a["text"] == f"{GROUP} · {len(S['parts'])} parts", a["text"])
            objs = [bpy.data.objects[n] for n in S["parts"]]
            none = pixels(os.path.join(OUT, "crane_none.png"))
            on = pixels(path)
            _judge_look(look, none, on, objs)
            if look == "TINT":
                S["tint_mask"] = (np.abs(on - none).sum(axis=2) > DIFF)
            if look == "EDGES":
                S["edges_lines"] = ps()._S["geo"]["main"]["edges"].copy()
            if GUIDE:
                box = parts_box_mask(on.shape[:2], objs)
                ys, xs = np.nonzero(box)
                S["guide_box"] = (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))
                S.setdefault("guide", []).append((path, TITLES[look]))
        except Exception:
            check(f"{look}: judged", False, traceback.format_exc()[-400:])
    if S["jobs"]:
        _i[0] -= 2
    return 0.3


@step
def s_paint_true():
    """Edges only keeps the paint: on the parts' visible faces (the Tint only picture's changed pixels), more than 4 px
    from any of their projected edges, the Edges only picture is within ΔE 2 of nothing shown."""
    try:
        none = pixels(os.path.join(OUT, "crane_none.png"))
        on = pixels(os.path.join(OUT, "crane_EDGES.png"))
        faces = erode(S["tint_mask"], 2) & ~label_mask(none.shape[:2])
        near = dilate(edge_mask(none.shape[:2], S["edges_lines"]), 4)
        far = faces & ~near
        de = delta_e(on[far], none[far])
        p99 = float(np.percentile(de, 99)) if len(de) else 99.0
        check("Edges only: the paint stays true away from the edges", len(de) > 500 and p99 <= PAINT_DE,
              f"{len(de)} px, ΔE 99th percentile {p99:.2f}, max {float(de.max()) if len(de) else 0:.2f}")
        log(f"METRIC paint_true_p99 {p99:.3f}")
    except Exception:
        check("paint true: judged", False, traceback.format_exc()[-400:])
    # the green crane: the group painted RAL 6018
    S["mat"] = {}
    for n in S["parts"]:
        for slot in bpy.data.objects[n].material_slots:
            m = slot.material
            if m is not None and m.name not in S["mat"]:
                S["mat"][m.name] = tuple(m.diffuse_color)
                c = mod("core.colours").floats(GREEN)
                lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
                m.diffuse_color = (*lin, 1.0)
    S["jobs"] = [("none", ""), ("look", "TINT_EDGES"), ("look", "EDGES")]
    return 0.2


@step
def s_green():
    job, look = S["jobs"][0]
    if job == "none":
        clear()
    else:
        show_group(look)
    return 1.0


@step
def s_green_grab():
    job, look = S["jobs"].pop(0)
    path = grab_view(f"green_{look or 'none'}.png")
    if PICS and job == "look":
        S.setdefault("pics", []).append((path, f"{TITLES[look]} · green crane (RAL 6018)", "green", look))
    if job == "look":
        try:
            none = pixels(os.path.join(OUT, "green_none.png"))
            on = pixels(path)
            lines = edge_mask(none.shape[:2], ps()._S["geo"]["main"]["edges"])
            de = delta_e(on[lines], none[lines])
            med = float(np.median(de)) if len(de) else 0.0
            check(f"green crane, {TITLES[look]}: the edges read on RAL 6018", med >= 10.0,
                  f"median ΔE {med:.1f} on {len(de)} edge px")
            log(f"METRIC green_{look}_edge_de {med:.2f}")
        except Exception:
            check(f"green {look}: judged", False, traceback.format_exc()[-400:])
    if S["jobs"]:
        _i[0] -= 2
    else:
        for name, c in S["mat"].items():
            bpy.data.materials[name].diffuse_color = c
    return 0.3


@step
def s_fallback():
    P = mod("core.part_show")
    S["limits"] = (P.EDGE_LIMIT, P.TRI_LIMIT)
    P.EDGE_LIMIT = 10
    show_group("TINT_EDGES")
    return 1.0


@step
def s_fallback_check():
    P = mod("core.part_show")
    _w, _a, region = ui()
    lab_ = ps()._S["label_box"].get(region.as_pointer())
    check("above the edge limit: tint + boxes, the label says so",
          lab_ is not None and lab_[4].endswith(P.TOO_MANY_EDGES) and ps()._S["plan"].boxes
          and ps()._S["plan"].tint, lab_[4] if lab_ else "no label drawn")
    path = grab_view("fallback_edges.png")
    S["fb1"] = path
    P.TRI_LIMIT = 10
    show_group("EDGES")
    return 1.0


@step
def s_fallback_check2():
    P = mod("core.part_show")
    _w, _a, region = ui()
    lab_ = ps()._S["label_box"].get(region.as_pointer())
    check("above the triangle limit: boxes, the label says so",
          lab_ is not None and lab_[4].endswith(P.TOO_MANY) and ps()._S["plan"].boxes and not ps()._S["plan"].tint,
          lab_[4] if lab_ else "no label drawn")
    none = pixels(os.path.join(OUT, "crane_none.png"))
    on = pixels(grab_view("fallback_boxes.png"))
    drawn = int((np.abs(on - none).sum(axis=2) > DIFF).sum())
    check("the boxes are drawn", drawn >= 200, f"{drawn} px")
    P.EDGE_LIMIT, P.TRI_LIMIT = S["limits"]
    clear()
    return 0.3


@step
def s_joint():
    mod("blender.panels").show_only(["FRESING_PT_joints"])        # the joint's show lasts while its panel is open
    sc = bpy.context.scene
    jb = mod("blender.tour")._boom_joint(sc)
    mod("blender.joints").set_value(sc.fresing.joints[jb.name], math.radians(25))
    S["boom"] = jb.name
    with override():
        sc.fresing.joints_index = [x.name for x in sc.fresing.joints].index(jb.name)    # as a click on the row
    redraw()
    return 1.2


@step
def s_joint_check():
    a = ps().active()
    check("a joint draws through part_show with the Joints look", a["kind"] == "joints"
          and a["source"] == ("joint", S["boom"]) and a["look"] == "TINT_EDGES", str((a["kind"], a["source"])))
    check("the joint's label at the top", a.get("text", "").startswith(S["boom"] + " · "), a.get("text"))
    path = grab_view("joint.png")
    if PICS:
        S.setdefault("pics", []).append((path, "A joint · Tint + edges + its arrow", "joint", "boom"))
    js = mod("blender.joint_show")
    check("the joint's arrow is drawn too", js.active()["kind"] == "joint" and js._arrow() is not None)
    # Esc over the view ends both
    ui()[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=S["esc_at"][0], y=S["esc_at"][1])
    return 0.3


@step
def s_esc1():
    ui()[0].event_simulate(type="ESC", value="PRESS", x=S["esc_at"][0], y=S["esc_at"][1])
    return 0.3


@step
def s_esc2():
    ui()[0].event_simulate(type="ESC", value="RELEASE", x=S["esc_at"][0], y=S["esc_at"][1])
    return 0.6


@step
def s_esc_check():
    js = mod("blender.joint_show")
    check("Esc over the view ends the show (and the joint's arrow)", ps().active()["kind"] == ""
          and js.active()["kind"] == "", str((ps().active()["kind"], js.active()["kind"])))
    show_group("TINT_EDGES")
    return 0.5


@step
def s_select():
    with override():
        bpy.data.objects[S["parts"][0]].select_set(True)
        bpy.context.view_layer.objects.active = bpy.data.objects[S["parts"][0]]
    redraw()
    return 0.8


@step
def s_select_check():
    check("a selection change ends the show", ps().active()["kind"] == "", ps().active()["kind"])
    with override():
        bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = None
    return 0.5


@step
def s_outputs():
    """A Cycles F12 picture and an EEVEE frame, with and without a show: the same pixels. The render's own clear is
    taken off for this, so the show really stands while it renders."""
    sc = bpy.context.scene
    r = sc.render
    S["render"] = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath,
                   r.image_settings.file_format)
    r.resolution_x, r.resolution_y, r.resolution_percentage = 160, 120, 100
    r.image_settings.file_format = "PNG"
    if sc.camera is None:
        cam = bpy.data.objects.new("Part show test camera", bpy.data.cameras.new("Part show test camera"))
        sc.collection.objects.link(cam)
        cam.matrix_world = ui()[1].spaces[0].region_3d.view_matrix.inverted()
        sc.camera = cam
    sc.cycles.samples = 4
    sc.cycles.seed = 1
    sc.cycles.device = "CPU"
    handlers = bpy.app.handlers.render_init
    S["kept_render_handler"] = ps()._on_render in handlers
    while ps()._on_render in handlers:
        handlers.remove(ps()._on_render)
    got = {}
    try:
        for engine in ("CYCLES", "BLENDER_EEVEE"):
            r.engine = engine
            for shown in (False, True):
                if shown:
                    show_group("TINT_EDGES")
                else:
                    clear()
                r.filepath = os.path.join(OUT, f"render_{engine}_{int(shown)}.png")
                with override():
                    bpy.ops.render.render(write_still=True)
                got[(engine, shown)] = pixels(r.filepath)
                if shown:
                    check(f"{engine}: the show stood while it rendered", ps().active()["kind"] == "groups")
            diff = int(np.abs(got[(engine, True)] - got[(engine, False)]).max())
            check(f"{engine}: the picture is the same with the show", diff <= 2, f"largest difference {diff}")
    except Exception:
        check("outputs: rendered", False, traceback.format_exc()[-400:])
    finally:
        if S["kept_render_handler"] and ps()._on_render not in handlers:
            handlers.append(ps()._on_render)
    # and with the render's own clear in place: a render start ends the show
    show_group("TINT_EDGES")
    r.engine = "CYCLES"
    with override():
        bpy.ops.render.render(write_still=False)
    check("a render starting ends the show", ps().active()["kind"] == "", ps().active()["kind"])
    (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath,
     r.image_settings.file_format) = S["render"]
    return 0.5


@step
def s_client():
    sc = bpy.context.scene
    S["ws"] = sc.get("fr_ws_name") or ""
    mod("blender.workspaces").switch(sc, "Client view")
    return 1.5


@step
def s_client_show():
    clear()
    S["client_none"] = grab_view("client_none.png")
    show_group("TINT_EDGES")
    return 1.0


@step
def s_client_check():
    none = pixels(S["client_none"])
    on = pixels(grab_view("client_on.png"))
    drawn = int((np.abs(on - none).sum(axis=2) > DIFF).sum())
    check("the Client view: the row's parts show", drawn >= MIN_DRAWN, f"{drawn} px")
    ui()[0].event_simulate(type="MOUSEMOVE", value="NOTHING", x=S["esc_at"][0], y=S["esc_at"][1])
    return 0.3


@step
def s_client_esc1():
    ui()[0].event_simulate(type="ESC", value="PRESS", x=S["esc_at"][0], y=S["esc_at"][1])
    return 0.3


@step
def s_client_esc2():
    ui()[0].event_simulate(type="ESC", value="RELEASE", x=S["esc_at"][0], y=S["esc_at"][1])
    return 0.6


@step
def s_client_esc_check():
    check("the Client view: Esc ends it", ps().active()["kind"] == "", ps().active()["kind"])
    return 0.3


# task 0476c: the zoom icon on the clicked row – shows the row's parts again and zooms the view to them

def _zoom_once(tag):
    from mathutils import Vector
    s = bpy.context.scene.fresing
    pr = mod("blender.part_rows")
    s.groups_index = -1
    s.groups_index = next(i for i, g in enumerate(s.groups) if g.name == GROUP)
    clear()                                                   # (the picture is gone: Esc / a click in the view)
    _w, _a, region = ui()
    rv = region.data
    rv.view_location = (60.0, 60.0, 60.0)
    pts = []
    for o in group_parts():
        pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    kind, name, path = pr._address(s)
    check(f"{tag}: the icon is drawn on the active row only",
          pr and mod("blender.ops_part_show").draw_icon(_L(), s, "groups_index", s.groups_index)
          and not mod("blender.ops_part_show").draw_icon(_L(), s, "groups_index", s.groups_index + 1))
    with override():
        r = bpy.ops.fresing.part_zoom(key="groups", id_kind=kind, id_name=name, path=path)
    redraw()
    check(f"{tag}: the zoom button ran", r == {"FINISHED"}, str(r))
    check(f"{tag}: the picture shows again after it had gone", ps().active()["kind"] != "", ps().active()["kind"])
    ctr = (lo + hi) / 2
    check(f"{tag}: the view's centre moved onto the parts' box", (Vector(rv.view_location) - ctr).length < 0.01,
          f"{tuple(round(x, 2) for x in rv.view_location)} vs {tuple(round(x, 2) for x in ctr)}")
    check(f"{tag}: the view zoomed in on them", rv.view_distance < 60.0 and rv.view_distance > 0.0,
          str(round(rv.view_distance, 2)))


class _L:
    def __init__(self):
        self.n = 0

    def operator(self, *a, **k):
        self.n += 1

        class Op:
            pass
        return Op()


@step
def s_zoom_client():
    _zoom_once("the Client view")
    clear()
    mod("blender.workspaces").switch(bpy.context.scene, "All functions")
    return 1.5


@step
def s_zoom_normal():
    _zoom_once("zoom icon")
    clear()
    return 0.3


# task 0476b: the lists themselves – a click on a row in the real app (the index's own setter, not the test hook)

@step
def s_rows_group():
    clear()
    S["rows_none"] = grab_view("rows_none.png")
    s = bpy.context.scene.fresing
    s.groups_index = -1
    s.groups_index = next(i for i, g in enumerate(s.groups) if g.name == GROUP)   # as a click on the row
    redraw()
    return 1.0


@step
def s_rows_group_check():
    a = ps().active()
    check("0476b: a click on the paint group shows its parts", a["source"] == ("row:groups", GROUP)
          and sorted(a["main"]) == sorted(S["parts"]), f"{a['source']} {len(a['main'])}")
    check("0476b: a paint group is Edges only by standard (no tint: the paint stays true)",
          a["look"] == "EDGES" and not ps()._S["plan"].tint, a["look"])
    on = pixels(grab_view("rows_group.png"))
    drawn = int((np.abs(on - pixels(S["rows_none"])).sum(axis=2) > DIFF).sum())
    check("0476b: its edges are drawn", drawn >= MIN_DRAWN, f"{drawn} px")
    s = bpy.context.scene.fresing
    for o in bpy.context.selected_objects:
        o.select_set(False)
    S["tree_row"] = next(i for i, it in enumerate(s.tree) if it.is_part)
    s.tree_index = -1
    s.tree_index = S["tree_row"]                    # 2 Structure: a click selects, as always
    return 0.5


@step
def s_rows_tree_check():
    s = bpy.context.scene.fresing
    part = s.tree[S["tree_row"]].obj
    check("0476b: 2 Structure still selects by standard", part.select_get() and ps().active()["kind"] == "",
          ps().active()["kind"])
    for o in bpy.context.selected_objects:
        o.select_set(False)
    prefs().part_show_structure = "TINT_EDGES"
    s.tree_index = -1
    s.tree_index = S["tree_row"]
    a = ps().active()
    check("0476b: 2 Structure with a look chosen shows the picture, selects nothing",
          a["kind"] == "structure" and a["main"] == [part.name] and not bpy.context.selected_objects, a["kind"])
    prefs().part_show_structure = "SELECTION"
    clear()
    return 0.5


@step
def s_reopen():
    path = os.path.join(OUT, "part show é.blend")
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=path)
    show_group("TINT_EDGES")
    S["blend"] = path
    return 0.5


@step
def s_reopen_open():
    with override():
        bpy.ops.wm.open_mainfile(filepath=S["blend"])
    return 2.0


@step
def s_reopen_check():
    check("opening a project ends the show", ps().active()["kind"] == "", ps().active()["kind"])
    with override():
        bpy.ops.wm.read_homefile()
    return 2.0


@step
def s_mill():
    with override():
        bpy.ops.fresing.import_step(filepath=MILL, quality="draft")
    return 1.0


@step
def s_mill_imported():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    _w, area, _r = ui()
    sp = area.spaces[0]
    sp.show_region_ui = False
    ov = sp.overlay
    ov.show_floor = ov.show_axis_x = ov.show_axis_y = ov.show_text = ov.show_cursor = False
    sp.shading.type = "SOLID"
    set_view("mill")
    clear()
    return 1.0


@step
def s_mill_none():
    S["mill_none"] = grab_view("mill_none.png")
    key = mod("blender.build").PROP_NAME
    rails = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.get(key) == "LINEAR RAIL Y"]
    S["rails"] = [o.name for o in rails]
    with override():
        ps().show(bpy.context.scene, rails, kind="single", label="Y guides", look="TINT_EDGES")
    redraw()
    return 1.0


@step
def s_mill_on():
    path = grab_view("mill_on.png")
    S["mill_on"] = path
    if PICS:
        S.setdefault("pics", []).append((path, "Tint + edges · the mill's Y guides under the covers", "mill", "guides"))
    # the same with everything but the guides hidden: how strong the edges are with nothing in front
    rails = set(S["rails"])
    S["mill_hidden"] = [o.name for o in bpy.context.scene.objects
                        if o.type == "MESH" and o.name not in rails and o.visible_get()]
    for n in S["mill_hidden"]:
        bpy.data.objects[n].hide_set(True)
    ps().clear()
    redraw()
    return 1.0


@step
def s_mill_free_none():
    S["mill_free_none"] = grab_view("mill_free_none.png")
    with override():
        ps().show(bpy.context.scene, [bpy.data.objects[n] for n in S["rails"]], kind="single", label="Y guides",
                  look="TINT_EDGES")
    redraw()
    return 1.0


@step
def s_mill_check():
    """Along the guides' edges: the change the show makes with the covers in front, against the change at the same
    pixels with nothing in front – there, but fainter."""
    try:
        none, on = pixels(S["mill_none"]), pixels(S["mill_on"])
        fnone, fon = pixels(S["mill_free_none"]), pixels(grab_view("mill_free_on.png"))
        h, w = none.shape[:2]
        lines = ps()._S["geo"]["main"]["edges"]
        m = edge_mask((h, w), lines)
        m[:3, :] = m[-3:, :] = False
        m[:, :3] = m[:, -3:] = False
        m &= ~label_mask((h, w))
        ys, xs = np.nonzero(m)

        def change(a, b):
            d = np.abs(a - b).sum(2)
            return np.max([d[ys + dy, xs + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0)

        covered, free = change(on, none), change(fon, fnone)
        cs, fs = float(np.median(covered)), float(np.median(free))
        check("the mill's guides show where the covers are in front of them", len(ys) >= 50 and cs > DIFF,
              f"median change {cs:.0f} on {len(ys)} edge px")
        check("… fainter than with nothing in front", cs < 0.8 * fs, f"covered {cs:.0f}, nothing in front {fs:.0f}")
        log(f"METRIC mill_covered {cs:.1f} free {fs:.1f}")
    except Exception:
        check("mill: judged", False, traceback.format_exc()[-400:])
    for n in S["mill_hidden"]:
        bpy.data.objects[n].hide_set(False)
    clear()
    return 0.3


@step
def s_guide():
    """GUIDE_OUT: the five looks side by side, each cropped round the orange group (the label left out)."""
    if not GUIDE or not S.get("guide"):
        return 0.1
    x0, y0, x1, y1 = S["guide_box"]
    tiles = []
    for i, (path, title) in enumerate(S["guide"]):
        tile = os.path.join(OUT, f"guide_{i}.png")
        subprocess.run(["convert", path, "-crop", f"{x1 - x0}x{y1 - y0}+{x0}+{y0}", "+repage", "-resize", "420x",
                        tile], check=False)
        tiles += ["-label", title, tile]
    out = os.path.join(GUIDE, "view_part_show_looks.png")
    subprocess.run(["montage", *tiles, "-tile", "5x", "-geometry", "+4+4", "-background", "#2b2b2b", "-fill",
                    "white", "-pointsize", "18", "-depth", "8", out], check=False)
    subprocess.run(["convert", out, "-depth", "8", "+dither", "-colors", "255", out], check=False)     # the guide's 250 kB
    log("guide picture", out)
    return 0.1


@step
def s_pictures():
    """UITEST_PICTURES: the 2560 px views, 100 % crops, the contact sheet."""
    if not PICS:
        return 0.1
    crops = []
    cw, ch = 1000, 640
    for path, title, kind, look in S.get("pics", []):
        big = os.path.join(PICS, f"view_{kind}_{look}.png")
        w, h = map(int, subprocess.run(["identify", "-format", "%w %h", path], capture_output=True,
                                       text=True).stdout.split())
        x0 = max(0, (w - 2560) // 2)
        subprocess.run(["convert", path, "-crop", f"2560x{h}+{x0}+0", "+repage", big], check=False)
        crop = os.path.join(PICS, f"crop_{kind}_{look}.png")
        cx, cy = max(0, (w - cw) // 2), max(0, (h - ch) // 2)
        subprocess.run(["convert", path, "-crop", f"{cw}x{ch}+{cx}+{cy}", "+repage", crop], check=False)
        crops.append((crop, title))
    args = ["montage"]
    for crop, title in crops:
        args += ["-label", title, crop]
    args += ["-tile", "3x", "-geometry", "+6+6", "-background", "#202020", "-fill", "white",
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
        for k, v in KEPT["looks"].items():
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
