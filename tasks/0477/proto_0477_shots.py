"""PROTOTYPE 0477 (findings only, never merged): the app colour and the highlight colour in real Blender.

Loads into the installed app (no change to fresing_render/): 0244's side-panel look for step 4 Motion with its
arrows, lines and Blender's theme accent in one colour picked from ``colour477.PRESETS``; the joint shown in the 3D
view in the same colour; the lesson highlight; a mock-up of a Settings tab "Colours"; timings.

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 \
        --app-template fresing_render --enable-event-simulate --python tasks/0477/proto_0477_shots.py
Env: P477_OUT (folder for the pictures), P477_ONLY (comma list of preset keys), P477_TIME=1 (timings).
"""

import json
import os
import struct
import subprocess
import sys
import tempfile
import time
import traceback
import zlib

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import colour477 as C  # noqa: E402

OUT = os.environ.get("P477_OUT", os.path.expanduser("~/p477"))
CRANE = os.path.join(HERE, "..", "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "log.txt"), "w")
ONLY = [s for s in os.environ.get("P477_ONLY", "").split(",") if s]
PRESETS = [p for p in C.PRESETS if not ONLY or p[0] in ONLY]
INFO: dict = {"shots": {}, "times": {}}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[P477]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def mod(name):
    import importlib

    import addon_utils
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def areas():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    sidebar = next(r for r in area.regions if r.type == "UI")
    return win, area, region, sidebar


def override(sidebar=False):
    win, area, region, sb = areas()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=sb if sidebar else region,
                                     scene=win.scene)


def f3(h, a=None):
    c = tuple(v / 255 for v in C.rgb(h))
    return c if a is None else (*c, a)


# =====================================================================================================================
# the colour in use, and the theme accent
# =====================================================================================================================

S = {"colour": C.DEFAULT, "shades": C.shades(C.DEFAULT), "look": True}

# Blender 5.2.3: every widget colour that holds the accent (#4772b3) – measured by theme_probe.py "list"
ACCENT_FIELDS = (
    ("wcol_regular", "inner_sel"), ("wcol_tool", "inner_sel"), ("wcol_toolbar_item", "inner_sel"),
    ("wcol_radio", "inner_sel"), ("wcol_option", "inner_sel"), ("wcol_toggle", "inner_sel"),
    ("wcol_num", "item"), ("wcol_numslider", "item"), ("wcol_menu", "inner_sel"), ("wcol_menu_back", "inner_sel"),
    ("wcol_pie_menu", "inner_sel"), ("wcol_tooltip", "inner_sel"), ("wcol_menu_item", "inner_sel"),
    ("wcol_progress", "inner_sel"), ("wcol_progress", "item"), ("wcol_list_item", "inner_sel"),
)
_THEME_WAS: dict = {}


def theme_accent(h):
    """Sets Blender's accent (the blue) to ``h`` (None = back to Blender's own). Returns ms."""
    t0 = time.perf_counter()
    ui = bpy.context.preferences.themes[0].user_interface
    for (w, f) in ACCENT_FIELDS:
        wc = getattr(ui, w)
        if (w, f) not in _THEME_WAS:
            _THEME_WAS[(w, f)] = tuple(getattr(wc, f))
        val = _THEME_WAS[(w, f)] if h is None else (*f3(h), _THEME_WAS[(w, f)][3])
        setattr(wc, f, val)
    key = ("panel_active",)
    if key not in _THEME_WAS:
        _THEME_WAS[key] = tuple(ui.panel_active)
    ui.panel_active = _THEME_WAS[key] if h is None else (*f3(h), _THEME_WAS[key][3])
    return (time.perf_counter() - t0) * 1000


# =====================================================================================================================
# 0244's look for step 4, in the colour (port of tasks/0244 look244.py: arrows with markers + the overlay)
# =====================================================================================================================

STEPS = ("FRESING_PT_motion",)
MARK_STEP, MARK_FN = (255, 0, 128), (0, 128, 255)
FRAME = (0x57, 0x57, 0x57)
LIGHTER, DARKER = 13 / 255, 10 / 255
_ICONS = {"pc": None, "dir": tempfile.mkdtemp(prefix="fr477_"), "made_ms": []}
STATS = {"n": 0, "t": 0.0, "found": 0}


def _png(path, w, fn):
    px = bytearray(w * w * 4)
    for y in range(w):
        for x in range(w):
            c = fn(x + 0.5, y + 0.5)
            if c is not None:
                px[(y * w + x) * 4:(y * w + x) * 4 + 4] = bytes(c)
    raw = b"".join(b"\x00" + bytes(px[y * w * 4:(y + 1) * w * 4]) for y in range(w))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, w, 8, 6, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _chevron(rgb, down, w=32):
    import math

    def seg_d(px, py, ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
        return math.hypot(px - ax - t * dx, py - ay - t * dy)
    s = w / 32.0
    if down:
        a, b, c = (9.5 * s, 11.5 * s), (18 * s, 20 * s), (26.5 * s, 11.5 * s)
    else:
        a, b, c = (13.5 * s, 7.5 * s), (22.5 * s, 16 * s), (13.5 * s, 24.5 * s)
    half = 2.1 * s

    def fn(x, y):
        hit = 0
        for i in range(4):
            for j in range(4):
                qx, qy = x - 0.5 + (i + 0.5) / 4, y - 0.5 + (j + 0.5) / 4
                if min(seg_d(qx, qy, *a, *b), seg_d(qx, qy, *b, *c)) <= half:
                    hit += 1
        return None if not hit else (*rgb, int(255 * hit / 16))
    return fn


def _marked(rgb, chevron):
    def fn(x, y):
        return (*rgb, 255) if x < 5 else chevron(x, y)
    return fn


def swatch(h):
    """A colour swatch icon (the Settings mock-up's presets)."""
    pc = _pc()
    key = "sw_" + h
    if key not in pc:
        path = os.path.join(_ICONS["dir"], key[1:] + ".png")
        rgb = C.rgb(h)
        _png(path, 32, lambda x, y: (*rgb, 255) if 3 <= x <= 29 and 3 <= y <= 29 else None)
        pc.load(key, path, "IMAGE")
    return pc[key].icon_id


def _pc():
    if _ICONS["pc"] is None:
        from bpy.utils import previews
        _ICONS["pc"] = previews.new()
    return _ICONS["pc"]


def arrow(opened, kind):
    """The arrow in the ``line`` shade of the colour in use, with its marker (made once per colour: 4 PNGs)."""
    line = S["shades"].line
    key = f"{'d' if opened else 'r'}_{line}_{kind}"
    pc = _pc()
    if key not in pc:
        t0 = time.perf_counter()
        path = os.path.join(_ICONS["dir"], key.replace("#", "") + ".png")
        mark = MARK_STEP if kind == "step" else MARK_FN
        _png(path, 32, _marked(mark, _chevron(C.rgb(line), opened)))
        pc.load(key, path, "IMAGE")
        _ICONS["made_ms"].append((time.perf_counter() - t0) * 1000)
    return pc[key].icon_id


def draw_title(self, context, cls) -> bool:
    panels = mod("blender.panels")
    name = cls.__name__
    if not S["look"] or not (name in STEPS or panels.PARENT.get(name) in STEPS):
        return ORIG["draw_title"](self, context, cls)
    step = name in STEPS
    opened = panels.is_open(name)
    fixed = step and name == panels.tab_section()
    layout = self.layout
    row = layout.row(align=True)
    if step:
        row.scale_y = 1.15
    left = row.row(align=True)
    left.alignment = "LEFT"
    if not step:
        left.separator(factor=1.0)
    if fixed:
        left.label(text="", icon="BLANK1")
    else:
        op = left.operator("fresing.panel_toggle", text="", emboss=False,
                           icon_value=arrow(opened, "step" if step else "fn"))
        op.name = name
    head = getattr(cls, "draw_header", None)
    if head is not None:
        head(panels._Stand(self, panels._Toggling(left, name, fixed)), context)
    title = panels.TITLE.get(name, getattr(cls, "bl_label", name))
    mid = row.row(align=True)
    if fixed:
        mid.alignment = "LEFT"
        mid.label(text=title)
    else:
        op = mid.operator("fresing.panel_toggle", text=title, emboss=False)
        op.name = name
    right = row.row(align=True)
    right.alignment = "RIGHT"
    preset = getattr(cls, "draw_header_preset", None)
    if preset is not None:
        preset(panels._Stand(self, panels._Toggling(right, name, fixed)), context)
    return opened


def _function_draw(cls, body):
    """An open function of step 4 sits in a frame (a box) holding its title row and its body (0244)."""
    panels = mod("blender.panels")

    def draw(self, context):
        if getattr(self, "is_popover", True) or not S["look"]:
            return ORIG["draws"][cls.__name__](self, context)
        try:
            self.layout.context_string_set("fr_panel", cls.__name__)
        except Exception:  # noqa: BLE001
            pass
        opened = panels.is_open(cls.__name__)
        outer = self.layout.box() if opened else self.layout
        stand = panels._Stand(self, outer)
        draw_title(stand, context, cls)
        if opened:
            body(panels._Stand(self, outer.column()), context)
    return draw


ORIG: dict = {"draws": {}}


def install_look():
    panels = mod("blender.panels")
    ORIG["draw_title"] = panels.draw_title
    panels.draw_title = draw_title
    import addon_utils  # noqa: F401
    for name, parent in panels.PARENT.items():
        if parent in STEPS:
            cls = getattr(bpy.types, name, None)
            if cls is None:
                continue
            ORIG["draws"][name] = cls.draw
            cls.draw = _function_draw(cls, cls.draw._fr_body)
    bpy.types.SpaceView3D.draw_handler_add(_overlay, (), "UI", "POST_PIXEL")
    log("look installed on", len(ORIG["draws"]), "functions")


def find(px, rgb, tol=4):
    import numpy as np
    m = (np.abs(px[:, :, 0].astype(np.int16) - rgb[0]) <= tol) & (np.abs(px[:, :, 1].astype(np.int16) - rgb[1]) <= tol) \
        & (np.abs(px[:, :, 2].astype(np.int16) - rgb[2]) <= tol)
    w = px.shape[1]
    ys, xs = np.divmod(np.flatnonzero(m.ravel()), w)
    if len(ys) < 3:
        return []
    cuts = np.nonzero(np.diff(ys) > 2)[0] + 1
    out = []
    for a, b in zip([0, *cuts], [*cuts, len(ys)]):
        if b - a >= 3:
            out.append((int(xs[a:b].min()), int(ys[a]), int(xs[a:b].max()), int(ys[b - 1])))
    return out[::-1]


def _rect(x0, y0, x1, y1, rgba):
    import gpu
    from gpu_extras.batch import batch_for_shader
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    sh.uniform_float("color", rgba)
    batch_for_shader(sh, "TRIS", {"pos": [(x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1)]}).draw(sh)


def _frame_of(px, x, y):
    import numpy as np
    row = px[y, :max(x, 1), :3].astype(np.int16)
    hit = np.nonzero(np.abs(row - np.array(FRAME)).max(axis=1) <= 1)[0]
    if not len(hit):
        return None
    ex = int(hit[-1])
    col = px[:y + 1, ex, :3].astype(np.int16)
    on = np.abs(col - np.array(FRAME)).max(axis=1) <= 1
    off = np.nonzero(~on[::-1])[0]
    n = int(off[0]) if len(off) else y + 1
    return ex, y - n + 1


def _overlay():
    """0244's overlay (the 80 px strip way): the step bar lighter with a coloured edge, closed functions darker, the
    open function's coloured line. The colour is a uniform: any colour costs the same."""
    if not S["look"]:
        return
    t0 = time.perf_counter()
    try:
        import gpu
        import numpy as np
        region = bpy.context.region
        fb = gpu.state.active_framebuffer_get()
        vp = gpu.state.viewport_get()
        s = bpy.context.preferences.system.ui_scale or 1.0
        strip = min(vp[2], int(80 * s))
        buf = fb.read_color(vp[0], vp[1], strip, vp[3], 4, 0, "UBYTE")
        buf.dimensions = strip * vp[3] * 4
        px = np.frombuffer(buf, dtype=np.uint8).reshape(vp[3], strip, 4)
        right = region.width - round(30 * s)
        g = f3(S["shades"].line, 1.0)
        lw = max(2, round(3 * s))
        half = round(10 * s)
        steps, fns = find(px, MARK_STEP), find(px, MARK_FN)
        STATS["found"] = len(steps) + len(fns)
        frames = [_frame_of(px, x0, (y0 + y1) // 2) for (x0, y0, x1, y1) in fns]
        gpu.state.blend_set("ADDITIVE")
        for (x0, y0, x1, y1) in steps:
            cy = (y0 + y1) // 2
            _rect(round(8 * s), cy - round(11.5 * s), right, cy + round(11.5 * s), (LIGHTER, LIGHTER, LIGHTER, 1.0))
        gpu.state.blend_set("SUBTRACT")
        for (x0, y0, x1, y1), fr in zip(fns, frames):
            if fr is None:
                cy = (y0 + y1) // 2
                _rect(x0 - round(4 * s), cy - half, right, cy + half, (DARKER, DARKER, DARKER, 1.0))
        gpu.state.blend_set("ALPHA")
        for spots, tint in ((steps, LIGHTER), (fns, None)):
            for (x0, y0, x1, y1), fr in zip(spots, frames if spots is fns else [None] * len(spots)):
                ground = px[(y0 + y1) // 2, min(x1 + 2, strip - 1), :3] / 255.0
                if tint:
                    ground = np.minimum(ground + tint, 1.0)
                elif fr is None:
                    ground = np.maximum(ground - DARKER, 0.0)
                _rect(x0 - 1, y0 - 1, x1 + 2, y1 + 2, (*ground, 1.0))
        for (x0, y0, x1, y1) in steps:
            cy = (y0 + y1) // 2
            _rect(round(8 * s), cy - round(11.5 * s), round(8 * s) + lw, cy + round(11.5 * s), g)
        for (x0, y0, x1, y1), fr in zip(fns, frames):
            if fr is not None:
                ex, bottom = fr
                _rect(ex, bottom + round(3 * s), ex + lw, (y0 + y1) // 2 + half, g)
        gpu.state.blend_set("NONE")
    except Exception as e:  # noqa: BLE001
        log("overlay:", e)
    STATS["n"] += 1
    STATS["t"] += time.perf_counter() - t0


# =====================================================================================================================
# the colour switch: everything at once
# =====================================================================================================================

def use_colour(h, highlight=None):
    """The app colour ``h`` and the highlight colour (None = the same). Returns ms per part."""
    t = {}
    S["colour"], S["shades"] = h, C.shades(h)
    t["theme_ms"] = theme_accent(S["shades"].fill)
    hl = C.shades(highlight or h)
    t0 = time.perf_counter()
    js = mod("blender.joint_show")
    js.GREEN, js.LIGHT = f3(hl.base), f3(hl.rider)        # read at every draw: a changed colour costs nothing
    mod("blender.highlight").set_colour(hl.base)
    t["highlight_ms"] = (time.perf_counter() - t0) * 1000
    t0 = time.perf_counter()
    for opened in (False, True):
        for kind in ("step", "fn"):
            arrow(opened, kind)
    t["icons_ms"] = (time.perf_counter() - t0) * 1000
    redraw()
    return t


def redraw():
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            a.tag_redraw()


# =====================================================================================================================
# the Settings mock-up: a tab "Colours" (window-manager properties stand in for the preferences)
# =====================================================================================================================

_ITEMS: list = []        # Blender keeps only pointers to a dynamic enum's strings: hold them (else garbled labels)


def _items(_self, _context):
    if _ITEMS:
        return _ITEMS
    out = [(k, t + (" ★" if h == C.DEFAULT else ""), why, swatch(h), i) for i, (k, t, h, why) in enumerate(C.PRESETS)]
    out.append(("own", "Own colour", "Pick any colour below", "EYEDROPPER", len(out)))
    _ITEMS.extend(out)
    return _ITEMS


def _wm_props():
    wm = bpy.types.WindowManager
    wm.fr477_app = bpy.props.EnumProperty(name="App colour", items=_items)
    wm.fr477_app_own = bpy.props.FloatVectorProperty(name="Own colour", subtype="COLOR_GAMMA", size=3, min=0, max=1,
                                                     default=f3(C.DEFAULT))
    wm.fr477_same = bpy.props.BoolProperty(name="Highlight in the app colour", default=True,
                                           description="Parts shown in the 3D view (a joint, a lesson, a list row) "
                                                       "take the app colour")
    wm.fr477_hl = bpy.props.EnumProperty(name="Highlight colour", items=_items)


def draw_colours(layout, context):
    """The mock-up of Settings > Colours."""
    wm = context.window_manager
    ui = mod("blender.ui")
    col = layout.column()
    col.label(text="App colour", icon="COLOR")
    ui.hint(col, context, "The main buttons, ticked boxes, the picked list row, menus and the side panel's arrows.")
    grid = col.grid_flow(columns=2, even_columns=True, align=True)
    grid.prop(wm, "fr477_app", expand=True)
    row = col.row()
    row.enabled = wm.fr477_app == "own"
    row.prop(wm, "fr477_app_own", text="Own colour")
    h = next((p[2] for p in C.PRESETS if p[0] == wm.fr477_app), C.hexc([v * 255 for v in wm.fr477_app_own]))
    s = C.shades(h)
    r = col.row()
    r.active = False
    r.label(text=f"In use: {h}   (buttons {s.fill}, arrows {s.line})")
    box = col.box()
    r = box.row()
    r.label(text=f"Reads well on the dark panel ({C.contrast(s.line, C.ROW_DARK):.1f} : 1)", icon="CHECKMARK")
    r = box.row()
    r.label(text=f"White text on its buttons ({C.contrast(s.fill, C.WHITE):.1f} : 1)", icon="CHECKMARK")
    for p in C.problems(h):
        r = box.row()
        r.alert = True
        r.label(text=p, icon="ERROR")
    if C.cvd_notes(h):
        r = box.row()
        r.active = False
        r.label(text="Red-green colour blind? Near clash red there – Blue stays apart", icon="HIDE_OFF")
    col.separator()
    col.label(text="Highlight colour", icon="SHADING_SOLID")
    ui.hint(col, context, "Parts shown in the 3D view: a joint's parts, a lesson's part, a list row's parts.")
    col.prop(wm, "fr477_same")
    if not wm.fr477_same:
        grid = col.grid_flow(columns=2, even_columns=True, align=True)
        grid.prop(wm, "fr477_hl", expand=True)
    col.separator()
    ui.hint(col, context, "Clash red, warnings, the picking magenta and the joint's yellow arrow keep their colours: "
                          "they mean something.")
    r = col.row()
    r.active = False
    r.label(text="Your company's set-up: Fresing Green", icon="COMMUNITY")
    col.separator()
    col.operator("fresing.panel_toggle", text="Back to Fresing Green", icon="LOOP_BACK")


def install_settings_tab():
    us = mod("blender.ui_settings")
    tabs = list(us.TABS)
    at = next(i for i, t in enumerate(tabs) if t[0] == "panel") + 1
    tabs.insert(at, ("colours", "Colours", "COLOR", draw_colours))
    us.TABS = tuple(tabs)
    us.KEYS = tuple(t[0] for t in us.TABS)
    _wm_props()


# =====================================================================================================================
# steps
# =====================================================================================================================

STEPS_RUN = []


def step(fn):
    STEPS_RUN.append(fn)
    return fn


@step
def s_start():
    win, area, region, sb = areas()
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 1.0


@step
def s_import():
    with override():
        res = bpy.ops.fresing.import_step(filepath=CRANE, quality="normal")
    log("import", res)
    return 1.0


@step
def s_wait():
    return "wait" if bpy.context.scene.fresing.model_count == 0 else 1.0


@step
def s_state():
    sc = bpy.context.scene
    tour = mod("blender.tour")
    tour._boom_joint(sc)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in sc.objects:
        o.select_set(o.get("fr_name", "").startswith(("BOOM", "PEDESTAL", "HYDRAULIC", "BASE")))
    with override():
        bpy.ops.view3d.view_selected()
    for o in bpy.context.selected_objects:
        o.select_set(False)
    log("joints", [j.name for j in sc.fresing.joints], "cylinders", len(sc.fresing.cylinders))
    install_look()
    install_settings_tab()
    panels = mod("blender.panels")
    panels.OPEN.clear()
    panels.OPEN.update(panels.DEFAULT_OPEN)
    for n in panels.PARENT:
        if panels.PARENT[n] in STEPS:
            panels.OPEN.discard(n)
    panels.OPEN.update({"FRESING_PT_motion", "FRESING_PT_joints"})
    return 1.0


@step
def s_joint():
    sc = bpy.context.scene
    sc.fresing.joints_index = 0                 # the list's own update shows the joint (joint_show.joint_clicked)
    js = mod("blender.joint_show")
    if not js.active().get("kind"):
        js.show(sc, "joint", sc.fresing.joints[0].name)
    log("joint shown", js.active().get("kind"), js.active().get("name"))
    return 1.0


def _scroll_to(px_at_1):
    win, area, region, sb = areas()
    v2 = sb.view2d
    with override(sidebar=True):
        for _ in range(60):
            bpy.ops.view2d.scroll_up(deltax=0, deltay=200)
        y0 = v2.region_to_view(0, sb.height)[1]
        for _ in range(300):
            bpy.ops.view2d.scroll_down(deltax=0, deltay=10)
            if y0 - v2.region_to_view(0, sb.height)[1] >= px_at_1:
                break


def _grab(name):
    full = os.path.join(OUT, f"{name}_window.png")
    subprocess.run(["import", "-window", "root", full], check=False)
    return full


def _shot(name):
    win, area, region, sb = areas()
    full = _grab(name)
    top = win.height - (sb.y + sb.height)
    subprocess.run(["convert", full, "-crop", f"{sb.width}x{sb.height}+{sb.x}+{top}", "+repage",
                    os.path.join(OUT, f"{name}_panel.png")], check=False)
    rt = win.height - (region.y + region.height)
    INFO["shots"][name] = dict(window=[win.width, win.height], sidebar=[sb.x, top, sb.width, sb.height],
                               view=[region.x, rt, region.width, region.height], found=STATS["found"])
    log("shot", name, INFO["shots"][name])


SEQ = []
for _k, _t, _h, _w in PRESETS:
    SEQ += [("colour", _k, _h), ("scroll", _k, 0), ("shot", f"preset_{_k}", None)]
SEQ += [("colour", "magenta_raw", "#FF00FF"), ("scroll", "", 0), ("shot", "test_magenta_raw", None)]
SEQ += [("colour", "red", "#D93A2B"), ("scroll", "", 0), ("shot", "test_red", None)]
SEQ += [("off", "", None), ("scroll", "", 0), ("shot", "today", None)]
_i = [0]


@step
def s_shots():
    if _i[0] >= len(SEQ):
        return 0.5
    what, key, val = SEQ[_i[0]]
    win, area, region, sb = areas()
    if what == "colour":
        S["look"] = True
        if key == "magenta_raw":            # the accent set straight to a marker colour: does the overlay still read?
            t = use_colour("#FF00FF")
            theme_accent("#FF00FF")
        else:
            t = use_colour(val)
        INFO["times"][key] = t
        log("colour", key, val, t)
    elif what == "off":
        S["look"] = False
        theme_accent(None)
        js = mod("blender.joint_show")
        js.GREEN, js.LIGHT = f3("#479B29"), (0.62, 0.85, 0.55)
    elif what == "scroll":
        _scroll_to(0)
    else:
        _shot(key)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 300 + _i[0], y=region.y + 300)
    redraw()
    _i[0] += 1
    return "again"


@step
def s_lesson():
    """The lesson highlight (look D: a bar + tint on the button, look 1: the part glows) in the preset colours."""
    hl = mod("blender.highlight")
    use_colour(C.DEFAULT)
    S["look"] = False            # today's side panel: 0244's overlay and the lesson's both read the pixels – the build
    theme_accent(None)           # shares one read (0244's plan); the lesson pictures show the lesson colour only
    try:
        hl.set_look("button", "D")
        hl.set_look("part", "1")
        hl.point(panel="FRESING_PT_joints", button="fresing.joint_pick_axis", parts=["BOOM.ASM"])
    except Exception as e:  # noqa: BLE001
        log("lesson point failed:", e)
    js = mod("blender.joint_show")
    js.clear()
    return 1.5


LESSON = list(PRESETS)
_j = [0]


@step
def s_lesson_shots():
    if _j[0] >= len(LESSON) * 2:
        return 0.5
    i, ph = divmod(_j[0], 2)
    k, _t, h, _w = LESSON[i]
    if ph == 0:
        use_colour(h)
        S["look"] = False
        theme_accent(None)
        mod("blender.highlight").set_clock(0.75)        # the breath at its fullest
    else:
        _shot(f"lesson_{k}")
    win, area, region, sb = areas()
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 310 + _j[0], y=region.y + 300)
    redraw()
    _j[0] += 1
    return "again"


@step
def s_settings():
    mod("blender.highlight").clear()
    S["look"] = True
    use_colour(C.DEFAULT)
    mod("blender.ops_settings").SIZE = (520, 860)
    try:
        bpy.ops.fresing.settings(tab="colours")
    except Exception as e:  # noqa: BLE001
        log("settings failed:", e, traceback.format_exc())
    return 3.0


@step
def s_settings_shot():
    _grab("settings_colours")
    wm = bpy.context.window_manager
    wm.fr477_app = "violet"
    wm.fr477_same = False
    use_colour("#8E6FD1", highlight="#479B29")
    return 1.5


@step
def s_settings_shot2():
    _grab("settings_colours_violet")
    wm = bpy.context.window_manager
    wm.fr477_app = "own"
    wm.fr477_app_own = f3("#D93A2B")
    wm.fr477_same = True
    use_colour("#D93A2B")
    return 1.5


@step
def s_settings_shot3():
    _grab("settings_colours_red")
    use_colour(C.DEFAULT)
    return 0.5


def _measure(n):
    STATS.update(n=0, t=0.0, found=0)
    tt = 0.0
    with override(sidebar=True):
        for _ in range(n):
            t0 = time.perf_counter()
            bpy.ops.wm.redraw_timer(type="DRAW_SWAP", iterations=1)
            tt += time.perf_counter() - t0
    return round(tt / n * 1000, 2), round(STATS["t"] / max(1, STATS["n"]) * 1000, 2), STATS["found"]


@step
def s_times():
    if not os.environ.get("P477_TIME"):
        return 0.1
    rows = []
    for rep in range(2):
        for k, _t, h, _w in C.PRESETS:
            t = use_colour(h)
            _measure(3)
            redraw_ms, ov_ms, found = _measure(20)
            rows.append(dict(rep=rep, preset=k, redraw_ms=redraw_ms, overlay_ms=ov_ms, found=found, **{
                kk: round(v, 3) for kk, v in t.items()}))
            log("time", rows[-1])
        S["look"] = False
        theme_accent(None)
        rows.append(dict(rep=rep, preset="today", redraw_ms=_measure(20)[0]))
        S["look"] = True
    # switching the theme accent alone, 50 times
    t0 = time.perf_counter()
    for i in range(50):
        theme_accent(C.PRESETS[i % 4][2])
    INFO["theme_switch_ms"] = round((time.perf_counter() - t0) / 50 * 1000, 3)
    INFO["icon_make_ms"] = [round(x, 2) for x in _ICONS["made_ms"]]
    INFO["timings"] = rows
    return 0.5


@step
def s_quit():
    with open(os.path.join(OUT, "info.json"), "w") as fh:
        json.dump(INFO, fh, indent=1)
    theme_accent(None)
    LOG.close()
    bpy.ops.wm.quit_blender()


_n = [0]
_wait = [0.0]


def driver():
    if _n[0] >= len(STEPS_RUN):
        return None
    fn = STEPS_RUN[_n[0]]
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        r = 0.5
    if r == "again":
        return 0.6
    if r == "wait":
        if not _wait[0]:
            _wait[0] = time.time()
        if time.time() - _wait[0] > 180:
            log(fn.__name__, "timeout")
            _n[0] += 1
        return 1.0
    _wait[0] = 0.0
    _n[0] += 1
    return r


bpy.context.preferences.view.show_splash = False
bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
