"""The side panel's look in Blender (task 0481a; the rules and the pure parts: ``core/side_look.py``).

* **Arrows** in the app colour's ``line`` shade (``arrow`` / ``arrow_kw``): icons made in memory
  (``bpy.utils.previews`` + ``icon_pixels_float``, the colour premultiplied by alpha – icons loaded from files show
  Blender's spinner for the first draws, study 0481), made again when the app colour changes. A title row of the
  right side panel carries a **marker** on its arrow's left edge (``kind``); the left panel, popovers and the app's own
  windows get plain arrows (``marks_here``).
* **The overlay**: ONE ``POST_PIXEL`` handler on the side panel (region UI of a 3D view in the main window – never the
  left panel, pick A, nor the Set-up / output / Settings windows). It reads the panel's pixels once – a ``STRIP`` px
  strip, the whole width while a lesson points here – draws the look (``core.side_look.plan``) and hands the same
  pixels to the lesson highlight (``highlight.draw_shared``): read alone, a lesson pointing at a folded step found no
  box round its title and lit nothing (study 0481). The look owns the read because it runs at every draw; the lesson
  only while one points – and it needs the look's rows as its header boxes.
* **A safe way back**: an error in the overlay, or no marker found on two draws running while rows are drawn and the
  panel's top is in view, switches the overlay off for this session (``off()``) with one System Console line
  ``Fresing Render: side panel look off: <why>``; the panel then draws the fallback (steps in boxes, the frame, the
  arrows). Settings > Side panel "Lines and shaded rows" off gives the same fallback by choice.
* **The theme field** ``user_interface.wcol_box.outline`` = the open function's frame, through 0477a's one place
  (``app_colour.EXTRA_FIELDS`` asks ``frame_field``), relative to the theme's ground; put back at ``unregister``.
"""

from __future__ import annotations

import time

import bpy

from ..core import side_look as L

_S: dict = {"pc": None, "line": None, "look": None, "look_key": None, "off": "", "misses": 0, "handle": None,
            "expect": {}, "theme_was": None, "probe": False, "shot": None, "error_test": False,
            "stats": {"n": 0, "t": 0.0, "found": 0, "left": 0}}
_BODIES: list = []           # the open folds' bodies of the panel being drawn: each gets an end marker (``close_folds``)
GROUND_FIELD = ("regions.sidebars", "back")        # Blender 5.2.3: the side panels' ground (#303030 in the dark theme)
FRAME_FIELD = ("user_interface.wcol_box", "outline")


def _prefs():
    try:
        from . import prefs
        return prefs.get()
    except Exception:  # noqa: BLE001 - while Blender starts or quits
        return None


def one_open() -> bool:
    """Settings > Side panel "One function open at a time" (on without settings)."""
    p = _prefs()
    return bool(getattr(p, "side_one_open", True)) if p is not None else True


def lines_on() -> bool:
    """The overlay draws (Settings "Lines and shaded rows" ticked, not switched off this session)."""
    if _S["off"] or bpy.app.background:
        return False
    p = _prefs()
    return bool(getattr(p, "side_lines", True)) if p is not None else True


def off(why: str) -> None:
    """The safe way back: the overlay off for this session, one line in the System Console, the fallback drawn."""
    if _S["off"]:
        return
    _S["off"] = why or "unknown"
    print(f"Fresing Render: side panel look off: {_S['off']}")
    _redraw()


def is_off() -> str:
    return _S["off"]


def reset() -> None:
    """Tests: the overlay on again after ``off``."""
    _S["off"] = ""
    _S["misses"] = 0
    _redraw()


# ---------------------------------------------------------------------------
# where the markers go
# ---------------------------------------------------------------------------

def _in_side_panel(context) -> bool:
    region = getattr(context, "region", None)
    area = getattr(context, "area", None)
    if region is None or area is None or region.type != "UI" or area.type != "VIEW_3D":
        return False
    from . import panels
    return not panels.side_window(getattr(context, "window", None))


def marks_here(context=None) -> bool:
    """Title rows and folds drawn now carry markers: the overlay is on and this is the main window's side panel
    (not a popover – the Make list draws its panels' bodies there –, not the left panel, not an app window)."""
    if not lines_on():
        return False
    context = context or bpy.context
    try:
        from . import ui
        if ui._POPOVER["units"]:
            return False
    except Exception:  # noqa: BLE001
        pass
    return _in_side_panel(context)


def expect(context) -> None:
    """A title row with a marker was drawn in this region now (the overlay then must find one)."""
    try:
        key = context.region.as_pointer()
    except (AttributeError, ReferenceError):
        return
    _S["expect"][key] = _S["expect"].get(key, 0) + 1


# ---------------------------------------------------------------------------
# colours
# ---------------------------------------------------------------------------

def _theme_owner(path: str):
    obj = bpy.context.preferences.themes[0]
    for part in path.split("."):
        obj = getattr(obj, part)
    return obj


def ground() -> tuple:
    """The side panel's ground from the theme in use, (r, g, b) 0 … 255 (#303030 in Blender's dark theme)."""
    try:
        c = getattr(_theme_owner(GROUND_FIELD[0]), GROUND_FIELD[1])
        return tuple(int(round(v * 255)) for v in tuple(c)[:3])
    except Exception:  # noqa: BLE001 - another Blender: the dark theme's
        from ..core import colours
        return colours.rgb(colours.PANEL)


def line_hex() -> str:
    try:
        from . import app_colour
        return app_colour.shades().line
    except Exception:  # noqa: BLE001
        from ..core import colours
        return colours.shades(colours.DEFAULT).line


def current() -> L.Look:
    """The look's colours now: from the theme's ground and the app colour (worked out again when either changes)."""
    from ..core import colours
    key = (ground(), line_hex())
    if key != _S["look_key"]:
        _S["look_key"] = key
        _S["look"] = L.look(key[0], colours.rgb(key[1]))
    return _S["look"]


def frame_field(_shades=None) -> tuple:
    """``app_colour.EXTRA_FIELDS``: the open function's frame (Blender's box outline), 0 … 1. The theme's value
    before it was first set is kept, so ``unregister`` puts it back."""
    if _S["theme_was"] is None:
        try:
            _S["theme_was"] = tuple(getattr(_theme_owner(FRAME_FIELD[0]), FRAME_FIELD[1]))
        except Exception:  # noqa: BLE001
            _S["theme_was"] = ()
    return tuple(v / 255.0 for v in current().frame)


def put_back_theme() -> None:
    was = _S["theme_was"]
    if not was or bpy.app.background:
        return
    try:
        setattr(_theme_owner(FRAME_FIELD[0]), FRAME_FIELD[1], was)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the box outline not put back:", exc)
    _S["theme_was"] = None


# ---------------------------------------------------------------------------
# arrow icons
# ---------------------------------------------------------------------------

def arrow_image(rgb, down: bool, mark=None, chevron: bool = True, w: int = 32):
    """0244's › / ⌄ as RGBA bytes (rows from the top): two strokes 4.2 px thick at 32 px, 4 x 4 samples a pixel;
    ``mark``: the marker bar on its left edge."""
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
        img[:, :L.MARK_W, :3] = mark
        img[:, :L.MARK_W, 3] = 255
    return img


def arrow(opened: bool, kind: str = "", chevron: bool = True) -> int:
    """The icon id of an arrow in the line shade; ``kind`` "" = no marker, else one of ``core.side_look.MARKS``."""
    from ..core import colours
    # The first marked arrow reads all nine theme fields. The others in the
    # same layout use its shade. POST_PIXEL consumes this region's count.
    region = bpy.context.region if kind and _S["handle"] is not None else None
    again = region is not None and _S["expect"].get(region.as_pointer(), 0) > 1
    col = _S["line"] if again and _S["pc"] is not None else line_hex()
    if _S["line"] != col and _S["pc"] is not None:      # another app colour: the old icons go
        _free()
    _S["line"] = col
    key = f"{'d' if opened else 'r'}_{kind or 'plain'}_{int(chevron)}"
    if _S["pc"] is None:
        from bpy.utils import previews
        _S["pc"] = previews.new()
    pc = _S["pc"]
    if key not in pc:
        img = arrow_image(colours.rgb(col), opened, L.MARKS.get(kind), chevron)[::-1]   # Blender: rows from below
        p = pc.new(key)                                 # made in memory: ready at the first draw
        f = img.astype("float32") / 255
        f[..., :3] *= f[..., 3:]                        # Blender wants the colour premultiplied by alpha
        flat = f.ravel()
        for size, pixels in (("icon_size", "icon_pixels_float"), ("image_size", "image_pixels_float")):
            setattr(p, size, img.shape[:2])
            getattr(p, pixels).foreach_set(flat)
    return pc[key].icon_id


def arrow_kw(opened: bool, kind: str = "", chevron: bool = True) -> dict:
    """The keyword for a button's icon: the coloured arrow, or Blender's own white one when icons cannot be made."""
    try:
        if not bpy.app.background:
            return {"icon_value": arrow(opened, kind, chevron)}
    except Exception as exc:  # noqa: BLE001 - never break a panel over an icon
        if not _S.get("icon_note"):
            _S["icon_note"] = True
            print("Fresing Render: side panel arrows not made:", exc)
    return {"icon": "DOWNARROW_HLT" if opened else "RIGHTARROW"}


def _free() -> None:
    if _S["pc"] is not None:
        from bpy.utils import previews
        try:
            previews.remove(_S["pc"])
        except Exception:  # noqa: BLE001
            pass
        _S["pc"] = None


# ---------------------------------------------------------------------------
# a fold's end
# ---------------------------------------------------------------------------

def opened_fold(body, key: str) -> None:
    """``ui.fold`` drew an open fold with markers: its body gets an end marker once the panel is drawn."""
    _BODIES.append((body, key))


def start_panel() -> int:
    return len(_BODIES)


def close_folds(start: int = 0) -> None:
    """After a panel's body was drawn: each open fold drawn in it gets a thin row with the end marker at its end, where
    the dashed line stops (not beside buttons drawn after the fold)."""
    rows = _BODIES[start:]
    del _BODIES[start:]
    if not rows:
        return
    kw = arrow_kw(False, "end", chevron=False)
    for body, key in reversed(rows):                   # the inner folds first (any order works: each its own column)
        try:
            r = body.row()
            r.scale_y = 0.35
            op = r.operator("fresing.fold_toggle", text="", emboss=False, **kw)
            op.key = key
        except Exception:  # noqa: BLE001 - a body that is gone: no end marker, the line stops at the next row
            pass


# ---------------------------------------------------------------------------
# the overlay
# ---------------------------------------------------------------------------

ARROW_KINDS = ("step", "fn", "fnk", "fold", "foldc")      # the markers that are a row's fold arrow


def owns(region) -> bool:
    """Does the look read this region's pixels (and draw the lesson highlight there)? The lesson's own handler then
    leaves it alone."""
    try:
        return bool(region is not None and region.type == "UI" and lines_on() and _S["handle"] is not None
                    and _in_side_panel(bpy.context))
    except Exception:  # noqa: BLE001
        return False


def _read(width: int):
    import gpu
    import numpy as np
    fb = gpu.state.active_framebuffer_get()
    vp = gpu.state.viewport_get()
    w = max(1, min(vp[2], width))
    buf = fb.read_color(vp[0], vp[1], w, vp[3], 4, 0, "UBYTE")
    buf.dimensions = w * vp[3] * 4
    return np.frombuffer(buf, dtype=np.uint8).reshape(vp[3], w, 4)


def _rects(rects) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    mode = None
    by: dict = {}
    order = []
    for r in rects:                                     # one batch per blend mode and colour, in drawing order
        k = (r.blend, r.rgba)
        if k not in by:
            by[k] = []
            order.append(k)
        by[k].append(r)
    for blend, rgba in order:
        want = {"ADD": "ADDITIVE", "SUB": "SUBTRACT", "ALPHA": "ALPHA"}[blend]
        if want != mode:
            gpu.state.blend_set(want)
            mode = want
        pts = []
        for r in by[(blend, rgba)]:
            pts += [(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y0), (r.x1, r.y1), (r.x0, r.y1)]
        sh.uniform_float("color", rgba)
        batch_for_shader(sh, "TRIS", {"pos": pts}).draw(sh)
    gpu.state.blend_set("NONE")


def _at_top(region) -> bool:
    """The panel is scrolled to its top (its first step's row is in view when the panel is tall enough)."""
    try:
        return region.view2d.region_to_view(0, region.height - 1)[1] > -40 and region.height > 600
    except Exception:  # noqa: BLE001
        return False


def _draw() -> None:
    """THE handler of the side panel: one read, the look, then the lesson highlight on the same pixels."""
    context = bpy.context
    region = context.region
    if region is None or region.type != "UI" or not _in_side_panel(context):
        return
    key = region.as_pointer()
    expected = _S["expect"].pop(key, 0)
    if not lines_on():
        return
    from . import highlight
    lesson = highlight.points_into(region)
    if not expected and not lesson:
        return
    t0 = time.perf_counter()
    st = _S["stats"]
    try:
        if _S["error_test"]:
            raise RuntimeError("a forced error (test)")
        import gpu
        s = context.preferences.system.ui_scale or 1.0
        strip = round(L.STRIP * s)
        px = _read(region.width if lesson else strip)
        part = px[:, :strip]
        found = L.find_all(part)
        n = L.count(found)
        rows = []
        if n:
            rects, rows = L.plan(part, found, region.width, s, current())
            _rects(rects)
            _S["misses"] = 0
        elif expected and _at_top(region):
            _S["misses"] += 1
            if _S["misses"] >= 2:
                off(f"no title row found in the side panel's pixels ({expected} drawn)")
        st["found"] = n
        if lesson:
            mid = _read(region.width) if highlight._S.get("probe") else None    # tests: the look drawn, not the lesson
            highlight.draw_shared(px, rows, region, s,
                                  arrows=[b for k in ARROW_KINDS for b in found.get(k, ())])
            if mid is not None:                         # the lesson's tests: the pixels before and after the lesson
                highlight._S["shot"] = (mid, _read(region.width).copy())
        if _S["probe"]:
            after = _read(region.width if lesson else strip)
            _S["shot"] = (px.copy(), after.copy(), found)
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001 - drawing must never break the panel: the fallback from now on
        off(f"{type(exc).__name__}: {exc}")
    st["n"] += 1
    st["t"] += time.perf_counter() - t0


def stats(reset: bool = False) -> dict:
    """{"n": draws, "ms": the overlay's ms per draw, "found": markers found at the last draw}."""
    st = _S["stats"]
    out = {"n": st["n"], "ms": 1000.0 * st["t"] / st["n"] if st["n"] else 0.0, "found": st["found"]}
    if reset:
        st.update(n=0, t=0.0)
    return out


def probe(on: bool = True) -> None:
    """Tests: keep the pixels before and after the overlay of the next draws (``shot()``)."""
    _S["probe"] = bool(on)
    _S["shot"] = None


def shot():
    return _S["shot"]


def _redraw() -> None:
    try:
        for w in bpy.context.window_manager.windows:
            for a in w.screen.areas:
                if a.type == "VIEW_3D":
                    for r in a.regions:
                        r.tag_redraw()
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# the fold toggle, register
# ---------------------------------------------------------------------------

class FRESING_OT_fold_toggle(bpy.types.Operator):
    """Opens or closes this part of the panel. Its settings stay as they are while it is closed"""

    bl_idname = "fresing.fold_toggle"
    bl_label = "Open or close"
    bl_options = {"INTERNAL"}

    key: bpy.props.StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        if not self.key:
            return {"CANCELLED"}
        from . import ui
        ui.fold_set(self.key, not ui.fold_is_open(self.key))
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_fold_toggle,)


def register() -> None:
    _S.update(off="", misses=0, look_key=None, expect={})
    if _S["handle"] is None and not bpy.app.background:
        _S["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "UI", "POST_PIXEL")


def unregister() -> None:
    if _S["handle"] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_S["handle"], "UI")
        except (ValueError, RuntimeError):
            pass
        _S["handle"] = None
    put_back_theme()
    _free()
    _BODIES.clear()
