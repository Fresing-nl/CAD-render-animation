"""PROTOTYPE of task 0481 (findings only, never merged): 0244's side-panel look ported onto today's app (0.2.339+),
both panels (the right-hand Fresing tab and 0260's left panel), all 8 steps, 0477's colours, ONE pixel read shared
with the lesson highlight.

Loaded into the installed app at run time (no change to ``fresing_render/``): ``install()`` puts the look's pieces
round today's code, ``set(**switches)`` changes it while the app runs, so today's and the new look come from the same
app (like 0244's ``look244.set``):

* ``look``     "old" (today) · "new" (0244's look with the overlay) · "fallback" (0244's look without the overlay)
* ``left``     the left panel: "same" (the right panel's look: lighter bars with the coloured edge) · "quiet" (coloured
               arrows only: no boxes, no bars, no overlay) · "boxes" (today's grey boxes, coloured arrows)
* ``colour``   the app colour (0477): the arrows and lines use its ``line`` shade, nudged off the marker colours
* ``accent``   also set Blender's accent to the colour's ``fill`` shade (0477a: the picked list row, main buttons)
* ``one_open`` one function open at a time in a step
* ``overlay``  "strip" (read an 80 px strip of the panel's left) · "off"
* ``title``    "left" (0244's look: the title beside its icon; the rest of the row still opens / folds) · "centre"
               (today since 0335: the title button fills the row, its text centred)
* ``shared``   the look's overlay and the lesson highlight share ONE read of the region's pixels (one handler per
               region, UI and TOOLS); False = the highlight's own handler reads again (to measure the difference)

What it hooks (all put back by ``uninstall``): ``panels.draw_title`` (every title row of both panels goes through it),
the ``draw`` of each function of steps 1–8 (an open one is framed), ``panels.set_open`` (one open at a time),
``ui.fold`` (the app's own fold rows inside a function), ``highlight._draw_side`` (shared mode), one theme field
(``wcol_box.outline``) and, with ``accent``, 0477's accent fields; one POST_PIXEL draw handler on the 3D view's UI and
one on its TOOLS region.
"""

from __future__ import annotations

import os
import struct
import sys
import tempfile
import time
import zlib

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import colour477 as C  # noqa: E402  (0477's shades, copied: tasks/0481/colour477.py)

S = {"look": "old", "left": "quiet", "colour": C.DEFAULT, "accent": False, "one_open": True, "overlay": "strip",
     "shared": True, "title": "left"}

# The markers: a bar on the arrow icon's left edge, one exact colour each, painted over by the overlay. 0244's three
# + two new ones (a function that has sub-functions; a closed fold) – all kept off the lesson's markers and off every
# preset (0477's rule: checked by ``C.near_marker`` / ``check_markers``).
MARK_STEP = (255, 0, 128)
MARK_FN = (0, 128, 255)
MARK_FNK = (128, 0, 255)              # new: a function with sub-functions (CNC machine, Milling): its line runs on
MARK_FOLD = (128, 255, 0)
MARK_FOLDC = (255, 128, 0)            # new: a closed fold (an open fold's dashed line stops above the next fold)
MARKS = {"step": MARK_STEP, "fn": MARK_FN, "fnk": MARK_FNK, "fold": MARK_FOLD, "foldc": MARK_FOLDC}
FRAME = (0x57, 0x57, 0x57)            # the open function's frame (the one theme field: every box's outline)
LIGHTER = 13 / 255                    # the step bar: added over the panel's ground #303030 -> #3d3d3d
DARKER = 10 / 255                     # a closed function row: taken off -> #262626
STRIP = 80                            # px at UI scale 1: the strip of the panel's left that is read
FOLDS: set = set()                    # the app's own folds inside a function that are open ("key!" = closed by hand)
STATS: dict = {}                      # region type -> {n, t, read, found, lesson}
PTRS: dict = {}                       # panel name -> Blender's Panel (address) drawn last: the scroll length
ORIG: dict = {"draws": {}}
_ICONS = {"pc": None, "dir": tempfile.mkdtemp(prefix="fr481_"), "made_ms": []}
_HANDLES: list = []
_THEME_WAS: dict = {}


def mod(name):
    """A module of the app, whatever Blender named the package (``bl_ext.user_default.fresing_render`` in the real
    app, ``fresing_render`` in Blender as a Python module)."""
    import importlib
    got = _MODS.get(name)
    if got is not None and sys.modules.get(got.__name__) is got:
        return got
    _MODS[name] = got = _mod(name)
    return got


_MODS: dict = {}


def _mod(name):
    import importlib
    for key in list(sys.modules):
        if key.endswith("fresing_render") and hasattr(sys.modules[key], "_all_classes"):
            return importlib.import_module(key + "." + name)
    import addon_utils
    pkg = next(m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render"))
    return importlib.import_module(pkg + "." + name)


def line() -> str:
    """The arrows' and lines' colour: 0477's ``line`` shade of the app colour, nudged off the marker colours."""
    got = _LINE.get(S["colour"])
    if got is None:                     # worked out once per colour (the build: once per colour change, 0477a)
        got = _LINE[S["colour"]] = C.safe(C.shades(S["colour"]).line)
    return got


_LINE: dict = {}


def new() -> bool:
    return S["look"] in ("new", "fallback")


def overlay_on(region_type: str) -> bool:
    if S["look"] != "new" or S["overlay"] == "off":
        return False
    return region_type == "UI" or S["left"] == "same"


# ---------------------------------------------------------------------------------------------------------------------
# icons: arrows in the line shade, the marker bar on the left (NumPy, ~2 ms an icon; 0477's plain Python took 15–30)
# ---------------------------------------------------------------------------------------------------------------------

def _png(path, img):
    h, w = img.shape[:2]
    raw = b"".join(b"\x00" + img[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                 + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


def _arrow_img(rgb, down: bool, mark=None, chevron=True, w: int = 32):
    """0244's › / ⌄ (two strokes 4.2 px thick at 32 px, 4 x 4 samples a pixel); ``mark``: the marker bar (x < 5)."""
    import numpy as np
    s = w / 32.0
    if down:
        a, b, c = (9.5 * s, 11.5 * s), (18 * s, 20 * s), (26.5 * s, 11.5 * s)
    else:
        a, b, c = (13.5 * s, 7.5 * s), (22.5 * s, 16 * s), (13.5 * s, 24.5 * s)
    sub = (np.arange(w * 4) + 0.5) / 4
    qx, qy = np.meshgrid(sub, sub)

    def seg(ax, ay, bx, by):
        dx, dy = bx - ax, by - ay
        t = np.clip(((qx - ax) * dx + (qy - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        return np.hypot(qx - ax - t * dx, qy - ay - t * dy)
    hit = (np.minimum(seg(*a, *b), seg(*b, *c)) <= 2.1 * s) if chevron else np.zeros_like(qx, bool)
    cover = hit.reshape(w, 4, w, 4).mean(axis=(1, 3))
    img = np.zeros((w, w, 4), np.uint8)
    img[:, :, :3] = rgb
    img[:, :, 3] = (cover * 255).round().astype(np.uint8)
    if mark is not None:
        img[:, :5, :3] = mark
        img[:, :5, 3] = 255
    return img[::-1].copy()                          # PNG rows go down, Blender reads them from the bottom


def arrow_icon(opened: bool, kind: str = "", chevron: bool = True) -> int:
    """The arrow (``kind`` "" = no marker; step / fn / fnk / fold / foldc = with its marker)."""
    col = line()
    key = f"{'d' if opened else 'r'}_{col[1:]}_{kind or 'plain'}_{int(chevron)}"
    if _ICONS["pc"] is None:
        from bpy.utils import previews
        _ICONS["pc"] = previews.new()
    pc = _ICONS["pc"]
    if key not in pc:
        t0 = time.perf_counter()
        img = _arrow_img(C.rgb(col), opened, MARKS.get(kind), chevron)[::-1]    # rows from the bottom
        p = pc.new(key)                      # made in memory: ready at the first draw (a loaded file shows a
        f = img.astype("float32") / 255                   # spinner until Blender's job has read it)
        f[..., :3] *= f[..., 3:]                           # Blender wants the colour premultiplied by alpha
        flat = f.ravel()
        for size, pixels in (("icon_size", "icon_pixels_float"), ("image_size", "image_pixels_float")):
            setattr(p, size, img.shape[:2])
            getattr(p, pixels).foreach_set(flat)
        _ICONS["made_ms"].append((time.perf_counter() - t0) * 1000)
    return pc[key].icon_id


# ---------------------------------------------------------------------------------------------------------------------
# the theme: ONE field for the look (every box's outline), 0477's accent fields only with ``accent``
# ---------------------------------------------------------------------------------------------------------------------

ACCENT_FIELDS = (   # 0477's list (Blender 5.2.3: every widget colour that holds the accent #4772b3)
    ("wcol_regular", "inner_sel"), ("wcol_tool", "inner_sel"), ("wcol_toolbar_item", "inner_sel"),
    ("wcol_radio", "inner_sel"), ("wcol_option", "inner_sel"), ("wcol_toggle", "inner_sel"),
    ("wcol_num", "item"), ("wcol_numslider", "item"), ("wcol_menu", "inner_sel"), ("wcol_menu_back", "inner_sel"),
    ("wcol_pie_menu", "inner_sel"), ("wcol_tooltip", "inner_sel"), ("wcol_menu_item", "inner_sel"),
    ("wcol_progress", "inner_sel"), ("wcol_progress", "item"), ("wcol_list_item", "inner_sel"),
)
EXTRA_FIELDS = {("wcol_box", "outline"): (*[v / 255 for v in FRAME], 1.0)}   # what 0477a's ``EXTRA_FIELDS`` would hold


def theme() -> float:
    """Sets the fields this look needs (and puts back what it no longer needs); returns ms (0477a's one place)."""
    t0 = time.perf_counter()
    ui = bpy.context.preferences.themes[0].user_interface
    want = {}
    if new():
        want.update(EXTRA_FIELDS)
    if S["accent"]:
        fill = C.rgb(C.safe(C.shades(S["colour"]).fill))
        for wf in ACCENT_FIELDS:
            want[wf] = (*[v / 255 for v in fill], None)
    for wf in {*_THEME_WAS} - {*want}:
        setattr(getattr(ui, wf[0]), wf[1], _THEME_WAS.pop(wf))
    for wf, val in want.items():
        wc = getattr(ui, wf[0])
        if wf not in _THEME_WAS:
            _THEME_WAS[wf] = tuple(getattr(wc, wf[1]))
        if val[3] is None:
            val = (*val[:3], _THEME_WAS[wf][3])
        setattr(wc, wf[1], val)
    return (time.perf_counter() - t0) * 1000


# ---------------------------------------------------------------------------------------------------------------------
# the title rows (one place for both panels: ``panels.draw_title``)
# ---------------------------------------------------------------------------------------------------------------------

def role(name: str) -> str:
    """step (a section 1–8) · fn (a function of a step) · sub (a function's sub-function) · left (a section of the
    left panel) · other (the rest: Set-up window's panel, popovers …)."""
    panels = mod("blender.panels")
    if name in panels.LEFT:
        return "left"
    sec = panels.section_of(name)
    if not sec:
        return "other"
    lvl = panels.level_of(name)
    return "step" if lvl == 0 else "fn" if lvl == 1 else "sub"


def has_kids(name: str) -> bool:
    panels = mod("blender.panels")
    return any(p == name for p in panels.PARENT.values())


def draw_title(self, context, cls) -> bool:
    """Today's title row, or the new one for a step, a function, a sub-function and a left section."""
    panels = mod("blender.panels")
    name = cls.__name__
    try:
        PTRS[name] = self.as_pointer()
    except (AttributeError, ReferenceError):
        pass
    r = role(name)
    if not new() or r == "other" or (r == "left" and S["left"] == "boxes" and S["look"] == "old"):
        return ORIG["draw_title"](self, context, cls)
    marks = S["look"] == "new" and S["overlay"] != "off"
    if r == "left":
        marks = marks and S["left"] == "same"
        boxed = S["left"] == "boxes"
        kind = "step" if marks else ""
    else:
        boxed = r == "step" and S["look"] == "fallback"
        kind = "" if not marks else {"step": "step", "fn": "fnk" if has_kids(name) else "fn", "sub": "fold"}[r]
    section = name in panels.SECTIONS
    fixed = section and name == panels.tab_section()
    opened = panels.is_open(name)
    if r == "sub" and kind and not opened:
        kind = "foldc"
    layout = self.layout.box() if boxed else self.layout
    row = layout.row(align=True)
    if r in ("step", "left"):
        row.scale_y = 1.15
    left = row.row(align=True)
    left.alignment = "LEFT"
    if r == "fn":
        left.separator(factor=1.0)                 # the indent of a function row (~10 px)
    elif r == "sub":
        left.separator(factor=2.6)
    if fixed:                                      # the tab's own section cannot fold: no arrow, but its marker
        if kind:                                   # (a button: a label's icon is drawn dimmed – 0244's finding 3)
            left.operator("fresing.fold481", text="", emboss=False, icon_value=arrow_icon(True, kind, chevron=False))
        else:
            left.label(text="", icon="BLANK1")
    else:
        op = left.operator("fresing.panel_toggle", text="", emboss=False, icon_value=arrow_icon(opened, kind))
        op.name = name
    head = getattr(cls, "draw_header", None)
    if head is not None:
        head(panels._Stand(self, panels._Toggling(left, name, fixed)), context)
    ui = mod("blender.ui")
    hook = ui.HOOKS.get("header")
    if hook is not None:
        hook(left, name)
    title = panels.TITLE.get(name, getattr(cls, "bl_label", name))
    mid = row.row(align=True)
    if fixed:
        mid.alignment = "LEFT"
        mid.label(text=title)
    elif S["title"] == "left":                     # the title beside its icon, the rest of the row a blank toggle
        mid.alignment = "LEFT"
        op = mid.operator("fresing.panel_toggle", text=title, emboss=False)
        op.name = name
        op = row.row(align=True).operator("fresing.panel_toggle", text=" ", emboss=False)
        op.name = name
    else:
        op = mid.operator("fresing.panel_toggle", text=title, emboss=False)
        op.name = name
    right = row.row(align=True)
    right.alignment = "RIGHT"
    preset = getattr(cls, "draw_header_preset", None)
    if preset is not None:
        preset(panels._Stand(self, panels._Toggling(right, name, fixed)), context)
    return opened


def _function_draw(cls, orig):
    """A function of a step: open = its title row and body inside a frame (a box). Today's draw does the rest (the
    click's panel, the order fix of 0448, the workspace's title-only panels) – it gets the box as its layout."""
    panels = mod("blender.panels")
    name = cls.__name__

    def draw(self, context):
        if not new() or getattr(self, "is_popover", True) or not panels.is_open(name):
            return orig(self, context)
        return orig(panels._Stand(self, self.layout.box()), context)
    draw.__doc__ = orig.__doc__
    draw._fr_body = getattr(orig, "_fr_body", orig)
    return draw


class _Arrows:
    """A layout that turns Blender's white fold arrows (RIGHTARROW / DOWNARROW_HLT on an emboss-free button) into the
    coloured ones – for the panels that draw their own title row (Make, Workspace, What's next)."""

    def __init__(self, layout):
        object.__setattr__(self, "_l", layout)

    def __getattr__(self, name):
        real = getattr(object.__getattribute__(self, "_l"), name)
        if name in ("row", "column", "box", "split"):
            return lambda *a, **k: _Arrows(real(*a, **k))
        if name == "operator":
            def op(idname, *a, **k):
                ic = k.get("icon")
                if ic in ("RIGHTARROW", "DOWNARROW_HLT") and k.get("emboss") is False:
                    k = dict(k)
                    k.pop("icon")
                    k["icon_value"] = arrow_icon(ic == "DOWNARROW_HLT")
                return real(idname, *a, **k)
            return op
        return real

    def __setattr__(self, name, value):
        setattr(object.__getattribute__(self, "_l"), name, value)


OWN_ARROWS = ("FRESING_PT_make", "FRESING_PT_workspace", "FRESING_PT_next")


def _own_arrows_draw(orig):
    panels = mod("blender.panels")

    def draw(self, context):
        if not new():
            return orig(self, context)
        return orig(panels._Stand(self, _Arrows(self.layout)), context)
    draw.__doc__ = orig.__doc__
    if hasattr(orig, "_fr_body"):
        draw._fr_body = orig._fr_body
    return draw


# ---------------------------------------------------------------------------------------------------------------------
# a fold inside a function (``ui.fold``): the app's own fold row – coloured arrow, no frame, body indented
# ---------------------------------------------------------------------------------------------------------------------

def fold(layout, idname: str, title: str, icon: str = "NONE", closed: bool = True, state: str = ""):
    if not new():
        return ORIG["fold"](layout, idname, title, icon, closed, state)
    ui = mod("blender.ui")
    hl = mod("blender.highlight")
    forced = ui.HOOKS["fold"]
    forced = forced is not None and forced(idname)       # a lesson points into this fold: open, whatever it was
    if idname not in FOLDS and idname + "!" not in FOLDS and (not closed or ui._OPEN_FOLDS):
        FOLDS.add(idname)
    opened = forced or idname in FOLDS
    marks = S["look"] == "new" and S["overlay"] != "off"
    row = layout.row(align=True)
    row.alignment = "LEFT"
    op = row.operator("fresing.fold481", text="", emboss=False,
                      icon_value=arrow_icon(opened, ("fold" if opened else "foldc") if marks else ""))
    op.key = idname
    op = row.operator("fresing.fold481", text=title, emboss=False, icon=icon)
    op.key = idname
    if state:
        r = row.row()
        r.alignment = "RIGHT"
        r.active = False
        r.label(text=state)
    if not opened:
        return None
    split = layout.split(factor=0.06)
    split.label(text="")
    body = split.column()
    if isinstance(layout, hl._L):                         # the lesson's stand-in layout: say "inside the fold"
        inside = forced or object.__getattribute__(layout, "_in")
        body = hl._L(object.__getattribute__(body, "_l") if isinstance(body, hl._L) else body, inside)
    return body


class FRESING_OT_fold481(bpy.types.Operator):
    """Opens or folds this part (prototype 0481)"""

    bl_idname = "fresing.fold481"
    bl_label = "Open or fold"
    bl_options = {"INTERNAL"}

    key: bpy.props.StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        if self.key in FOLDS:
            FOLDS.discard(self.key)
            FOLDS.add(self.key + "!")
        else:
            FOLDS.add(self.key)
            FOLDS.discard(self.key + "!")
        mod("blender.panels").redraw()
        return {"FINISHED"}


# ---------------------------------------------------------------------------------------------------------------------
# one function open at a time (``panels.set_open``: the title's click, ``open_to`` of lessons and tests)
# ---------------------------------------------------------------------------------------------------------------------

def set_open(name: str, on: bool = True) -> None:
    panels = mod("blender.panels")
    ORIG["set_open"](name, on)
    if on and new() and S["one_open"] and role(name) == "fn":
        parent = panels.PARENT[name]
        for other, p in panels.PARENT.items():
            if p == parent and other != name:
                panels.OPEN.discard(other)


# ---------------------------------------------------------------------------------------------------------------------
# the overlay: ONE read of the region's pixels per draw, shared by the look and the lesson highlight
# ---------------------------------------------------------------------------------------------------------------------

def find_all(px, tol: int = 4) -> dict:
    """Every marker's spots in ONE pass: a marker has a channel at 0 and one at 255 (MARKS), the panel's greys and
    0477's shades never do (``safe``); only those few pixels are compared with each marker."""
    import numpy as np
    rgb = px[:, :, :3]
    r, g, b = px[:, :, 0], px[:, :, 1], px[:, :, 2]     # element-wise: a reduce over a 3-long axis is ~10 x slower
    a, z = 255 - tol, tol
    ys, xs = np.nonzero(((r <= z) | (g <= z) | (b <= z)) & ((r >= a) | (g >= a) | (b >= a)))
    out = {k: [] for k in MARKS}
    if len(ys) < 3:
        return out
    cand = rgb[ys, xs].astype(np.int16)
    w = px.shape[1]
    for k, m in MARKS.items():
        hit = (np.abs(cand - np.array(m, np.int16)) <= tol).all(axis=1)
        if hit.sum() < 3:
            continue
        order = np.argsort(ys[hit] * w + xs[hit], kind="stable")
        yy, xx = ys[hit][order], xs[hit][order]
        cuts = np.nonzero(np.diff(yy) > 2)[0] + 1
        spots = []
        for a, b in zip([0, *cuts], [*cuts, len(yy)]):
            if b - a >= 3:
                spots.append((int(xx[a:b].min()), int(yy[a]), int(xx[a:b].max()), int(yy[b - 1])))
        out[k] = spots[::-1]
    return out


def find(px, rgb, tol: int = 4):
    """Spots of one colour (each channel within ``tol``) as (x0, y0, x1, y1), highest on screen first."""
    import numpy as np
    p = px[:, :, :3].astype(np.int16)
    m = (np.abs(p - np.array(rgb, np.int16)) <= tol).all(axis=2)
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
    """The frame round an open function's title row: left from the marker to the frame's edge, then down that edge
    while it has the frame's colour. (edge x, bottom y) or None (no frame: the function is closed)."""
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


def _look(px, region, s):
    """Draws the look over the region; returns the title rows it found: [(kind, x0, y0, x1, y1, delta)] – what the
    lesson highlight takes as a header's row and how much lighter / darker the row was made."""
    import numpy as np
    g = (*[v / 255 for v in C.rgb(line())], 1.0)
    w = px.shape[1]
    right = region.width - (round(30 * s) if region.type == "UI" else round(6 * s))
    lw = max(2, round(3 * s))
    half = round(10 * s)
    bar = round(11.5 * s)
    found = find_all(px)
    fns = sorted(found["fn"] + found["fnk"], key=lambda m: -m[1])
    kids = {m for m in found["fnk"]}
    frames = [_frame_of(px, m[0], (m[1] + m[3]) // 2) for m in fns]
    rows = []
    import gpu
    gpu.state.blend_set("ADDITIVE")
    for (x0, y0, x1, y1) in found["step"]:
        cy = (y0 + y1) // 2
        _rect(round(8 * s), cy - bar, right, cy + bar, (LIGHTER, LIGHTER, LIGHTER, 1.0))
        rows.append(("step", round(8 * s), cy - bar, right, cy + bar, LIGHTER))
    gpu.state.blend_set("SUBTRACT")
    for (x0, y0, x1, y1), fr in zip(fns, frames):
        cy = (y0 + y1) // 2
        if fr is None:
            _rect(x0 - round(4 * s), cy - half, right, cy + half, (DARKER, DARKER, DARKER, 1.0))
            rows.append(("fn", x0 - round(4 * s), cy - half, right, cy + half, -DARKER))
        else:
            rows.append(("fn", fr[0], cy - half, right, cy + half, 0.0))
    gpu.state.blend_set("ALPHA")
    for kind, spots in found.items():                    # the markers painted over with the row's own ground
        for (x0, y0, x1, y1) in spots:
            cy = (y0 + y1) // 2
            ground = px[cy, min(x1 + 2, w - 1), :3] / 255.0
            d = next((r[5] for r in rows if r[2] <= cy <= r[4]), 0.0)
            _rect(x0 - 1, y0 - 1, x1 + 2, y1 + 2, (*np.clip(ground + d, 0, 1), 1.0))
    for (x0, y0, x1, y1) in found["step"]:
        cy = (y0 + y1) // 2
        _rect(round(8 * s), cy - bar, round(8 * s) + lw, cy + bar, g)
    for i, ((x0, y0, x1, y1), fr) in enumerate(zip(fns, frames)):
        if fr is None:
            continue
        ex, bottom = fr
        if fns[i] in kids:                               # sub-functions sit below the frame: on to the next row
            below = [m for m in fns[i + 1:]] + [m for m in found["step"] if m[1] < y0]
            bottom = max((m[3] for m in below), default=0) + round(14 * s)
        _rect(ex, bottom + round(3 * s), ex + lw, (y0 + y1) // 2 + half, g)
    dash = (0.45, 0.45, 0.45, 1.0)
    stops = sorted(found["fold"] + found["foldc"] + fns + found["step"], key=lambda m: -m[1])
    for (x0, y0, x1, y1) in found["fold"]:              # an open fold: a dashed line down its body, to the next fold
        fr = next(((f, m) for f, m in zip(frames, fns) if f is not None and f[1] < y0 < m[1]), None)
        floor = fr[0][1] + round(8 * s) if fr else 0
        nxt = [m for m in stops if m[1] < y0 - 2]
        if nxt:
            floor = max(floor, nxt[0][3] + round(6 * s))
        if not fr and not nxt:
            continue
        x = (x0 + x1) // 2 + round(10 * s)
        y = y0 - round(4 * s)
        while y > floor:
            _rect(x, max(y - round(4 * s), floor), x + 1, y, dash)
            y -= round(8 * s)
    gpu.state.blend_set("NONE")
    STATS.setdefault(region.type, {}).update(found=sum(len(v) for v in found.values()))
    return rows


def _lesson(px, rows, region, s):
    """The lesson highlight's own drawing (``highlight._draw_side``) on the pixels already read: a header the lesson
    marks takes the look's row as its box (today it walks the box's colour – the new rows have no box), and a marker
    it paints over takes that row's tint."""
    import gpu
    import numpy as np
    hl = mod("blender.highlight")
    t = hl._S["target"]
    kind = "field" if t["prop"] or hl._S.get("menu") else "button" if t["button"] else ""
    seen = hl.locate(px, kind, clear=bool(hl._S["clear"]))
    if seen["hmark"] is not None:
        cy = (seen["hmark"][1] + seen["hmark"][3]) // 2
        r = next((r for r in rows if r[2] <= cy <= r[4]), None)
        if r is not None:
            seen["header"] = (r[1], r[2], r[3], r[4])
    seen["region"] = (region.x, region.y, region.width, region.height)
    hl._S["seen"] = seen
    col = hl.colour()
    gpu.state.blend_set("ALPHA")
    for m in seen["cover"]:
        x0, y0, x1, y1 = m
        cy = min(max((y0 + y1) // 2, 0), px.shape[0] - 1)
        d = next((r[5] for r in rows if r[2] <= cy <= r[4]), 0.0)
        c = np.clip(px[cy, max(x0 - 3, 0), :3] / 255.0 + d, 0, 1)
        _rect(x0 - 1, y0 - 1, x1 + 2, y1 + 2, (*c, 1.0))
    if seen["button"] is not None:
        hl._cover(px, seen["mark"])
        hl._BUTTON[hl.look("button")](px, seen, region.width, region.height, col, s)
        hl._sign(seen["mark"], col)
    elif seen["header"] is not None:
        hl._SECTION[hl.look("section")](px, seen, region.width, region.height, col, s)
    gpu.state.blend_set("NONE")


def _read(width):
    import gpu
    import numpy as np
    fb = gpu.state.active_framebuffer_get()
    vp = gpu.state.viewport_get()
    w = min(vp[2], width)
    buf = fb.read_color(vp[0], vp[1], w, vp[3], 4, 0, "UBYTE")
    buf.dimensions = w * vp[3] * 4
    return np.frombuffer(buf, dtype=np.uint8).reshape(vp[3], w, 4)


def _lesson_here(region) -> bool:
    hl = mod("blender.highlight")
    t = hl._S["target"]
    return bool(t is not None and t["panel"] and region.type == hl._target_region())


_PROF = {"n": 0}


def _draw_region():
    if os.environ.get("P481_PROF") and _PROF["n"] < 40 and S["look"] == "new":
        import cProfile
        _PROF.setdefault("p", cProfile.Profile())
        _PROF["n"] += 1
        _PROF["p"].runcall(_draw_region1)
        if _PROF["n"] == 40:
            _PROF["p"].dump_stats(os.environ["P481_PROF"])
        return
    _draw_region1()


def _draw_region1():
    """THE handler (one on UI, one on TOOLS): one read, then the look, then the lesson."""
    region = bpy.context.region
    if region is None:
        return
    look = overlay_on(region.type)
    lesson = S["shared"] and _lesson_here(region)
    if not (look or lesson):
        return
    t0 = time.perf_counter()
    st = STATS.setdefault(region.type, {"n": 0, "t": 0.0, "read": 0.0, "found": 0, "lesson": 0})
    try:
        s = bpy.context.preferences.system.ui_scale or 1.0
        px = _read(region.width if lesson else round(STRIP * s))
        st["read"] = st.get("read", 0.0) + time.perf_counter() - t0
        if os.environ.get("P481_DUMP"):
            import numpy as np
            np.save(os.environ["P481_DUMP"] + f"_{region.type}.npy", px)
        rows = _look(px[:, :round(STRIP * s)], region, s) if look else []
        if lesson:
            _lesson(px, rows, region, s)
            st["lesson"] = st.get("lesson", 0) + 1
    except Exception as e:  # noqa: BLE001 - drawing must never break the panel
        import traceback
        print("[0481] overlay:", e, traceback.format_exc(limit=3))
    st["n"] = st.get("n", 0) + 1
    st["t"] = st.get("t", 0.0) + time.perf_counter() - t0


def gpu_vp():
    import gpu
    return gpu.state.viewport_get()


def _side_off():
    """Shared mode: the lesson highlight's own handler does nothing (``_draw_region`` draws it)."""
    return None


def content_height(names) -> int:
    """How tall the side panel's content is (px): from Blender's own Panel records of the panels drawn last
    (``ofsy`` at 108, ``sizey`` at 116 in Blender 5.2.3 – the same layout ``panels.shown_order`` reads; each panel is
    checked by its name first)."""
    import ctypes
    tops, bottoms = [], []
    for name in names:
        addr = PTRS.get(name)
        if not addr or addr % 8 or ctypes.string_at(addr + 32, 64).split(b"\0")[0] != name.encode():
            continue
        ofsy = ctypes.c_int.from_address(addr + 108).value
        sizey = ctypes.c_int.from_address(addr + 116).value
        if 0 < sizey < 100000:
            bottoms.append(ofsy)
            tops.append(ofsy + sizey)
    return (max(tops) - min(bottoms)) if tops else 0


def stats(reset=False) -> dict:
    out = {k: dict(v) for k, v in STATS.items()}
    if reset:
        STATS.clear()
    hl = mod("blender.highlight")
    out["highlight_own"] = {k: list(v) for k, v in hl._S["stats"].items()}
    if reset:
        for v in hl._S["stats"].values():
            v[0], v[1] = 0, 0.0
    return out


# ---------------------------------------------------------------------------------------------------------------------
# install, switch
# ---------------------------------------------------------------------------------------------------------------------

def install():
    if ORIG.get("installed"):
        return
    panels, ui, hl = mod("blender.panels"), mod("blender.ui"), mod("blender.highlight")
    ORIG.update(draw_title=panels.draw_title, set_open=panels.set_open, fold=ui.fold, side=hl._draw_side)
    panels.draw_title = draw_title
    panels.set_open = set_open
    ui.fold = fold
    for key, m in list(sys.modules.items()):
        if "fresing_render.blender." in key and getattr(m, "fold", None) is ORIG["fold"]:
            m.fold = fold
            ORIG.setdefault("fold_mods", []).append(m)
    for name, parent in panels.PARENT.items():
        if role(name) != "fn":
            continue
        cls = getattr(bpy.types, name, None)
        if cls is None:
            continue
        ORIG["draws"][name] = cls.draw
        cls.draw = _function_draw(cls, cls.draw)
    for name in OWN_ARROWS:
        cls = getattr(bpy.types, name, None)
        if cls is not None:
            ORIG["draws"][name] = cls.draw
            cls.draw = _own_arrows_draw(cls.draw)
    bpy.utils.register_class(FRESING_OT_fold481)
    for rt in ("UI", "TOOLS"):
        _HANDLES.append((bpy.types.SpaceView3D.draw_handler_add(_draw_region, (), rt, "POST_PIXEL"), rt))
    ORIG["installed"] = True


def uninstall():
    if not ORIG.get("installed"):
        return
    panels, ui, hl = mod("blender.panels"), mod("blender.ui"), mod("blender.highlight")
    for h, rt in _HANDLES:
        bpy.types.SpaceView3D.draw_handler_remove(h, rt)
    _HANDLES.clear()
    panels.draw_title, panels.set_open, ui.fold, hl._draw_side = (ORIG["draw_title"], ORIG["set_open"], ORIG["fold"],
                                                                 ORIG["side"])
    for m in ORIG.pop("fold_mods", []):
        m.fold = ORIG["fold"]
    for name, d in ORIG["draws"].items():
        getattr(bpy.types, name).draw = d
    ORIG["draws"].clear()
    S["look"], S["accent"] = "old", False
    theme()
    bpy.utils.unregister_class(FRESING_OT_fold481)
    ORIG["installed"] = False


def set(**kw) -> dict:  # noqa: A001
    """Change the switches while the app runs; returns ms per part (theme, icons)."""
    S.update(kw)
    hl = mod("blender.highlight")
    hl._draw_side = _side_off if S["shared"] else ORIG["side"]
    t = {"theme_ms": theme()}
    t0 = time.perf_counter()
    for opened in (False, True):
        for kind in ("", "step", "fn", "fnk", "fold", "foldc"):
            arrow_icon(opened, kind)
    t["icons_ms"] = (time.perf_counter() - t0) * 1000
    mod("blender.panels").redraw()
    for win in bpy.context.window_manager.windows:
        for a in win.screen.areas:
            a.tag_redraw()
    return t


def check_markers() -> list:
    """0477's rule: no marker colour near another marker, a lesson marker, or any preset's shades."""
    out = []
    for k, m in MARKS.items():
        for name, other in C.MARKERS.items():
            if max(abs(m[i] - other[i]) for i in range(3)) <= C.MARK_TOL and name.split()[-1] != k:
                if not (name.startswith("0244") and other == m):
                    out.append(f"{k} near {name}")
        for _k, _t, h, _w in C.PRESETS:
            sh = C.shades(h)
            for shade in (sh.base, sh.fill, C.safe(sh.line), sh.rider, sh.icon):
                c = C.rgb(shade)
                if max(abs(m[i] - c[i]) for i in range(3)) <= C.MARK_TOL:
                    out.append(f"{k} near preset {_k} shade {shade}")
    return out
