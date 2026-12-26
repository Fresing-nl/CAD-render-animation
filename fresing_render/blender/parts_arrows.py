"""The green arrows of a selected library part in the 3D view (task 0859b): press on one and pull – the size follows in real sizes
(``Kind.pull``), a light outline shows the part as it will be, letting go makes it. No button first; Esc leaves it as it was.

Nothing is written while pulling; the release is one change with one undo step. The mouse, the text beside it and the colours are
those of ``drive_view`` (paths in the view)."""
from __future__ import annotations

import math
import time

import bpy
import numpy as np
from mathutils import Vector

from ..core import part_hand as H
from . import drive_view as V, hover, ops_parts as O, parts, parts_drives as D

LONG = 46                                 # px: an arrow on the screen
NEAR = 9                                  # px: the mouse this near is over it
FLAT = 14                                 # px: shorter than this on the screen = it points at the eye: not shown
STATE: dict = {"hover": None, "hold": None, "mouse": (0, 0)}
_H: list = []
_KEYS: list = []


class Seen:
    """An arrow as it is on the screen: from ``a`` to ``b`` (px); ``mm`` = how many of its mm one pixel along it is."""

    def __init__(self, arrow, a, b, mm):
        self.arrow, self.a, self.b, self.mm = arrow, np.asarray(a, float), np.asarray(b, float), mm


def seen(root, region, rv3d, s=None) -> list:
    """Its arrows on the screen now."""
    kind, now = O.now(root)
    M = D._still(root)
    out, k = [], V._scale()
    for ar in kind.arrows(s or now):
        p = M @ (Vector(ar.at) * parts.MM)
        u = (M.to_3x3() @ Vector(ar.along)).normalized()
        px = V.pixels(region, rv3d, [p, p + u * 0.001])
        if not np.isfinite(px).all():
            continue
        step = px[1] - px[0]                                             # px per mm, right here
        L = float(np.hypot(*step))
        up = (rv3d.view_rotation @ Vector((1, 0, 0)))
        flat = V.pixels(region, rv3d, [p, p + up * 0.001])
        full = float(np.hypot(*(flat[1] - flat[0]))) if np.isfinite(flat).all() else L
        if L < 1e-9 or L * LONG < FLAT * full:                           # it points at the eye
            continue
        out.append(Seen(ar, px[0], px[0] + step / L * LONG * k, 1.0 / L))
    return out


def shown(context):
    """(root, [its arrows]) in the main view now, or (None, [])."""
    if V._quiet(context) or V._busy() or V.STATE["hold"] is not None or O.RUNNING["hold"] is not None or hover._S.get("op") is not None:
        return None, []
    root = O.selected(context)
    if root is None:
        return None, []
    _w, area, region = V.view(context)
    rv3d = V.rv3d_of(area)
    if region is None or rv3d is None or not area.spaces.active.overlay.show_overlays:
        return None, []
    try:
        if D.cylinder_of(context.scene, root) is not None:              # it reaches from pin to pin: the machine sizes it
            return None, []
        return root, seen(root, region, rv3d)
    except parts.PartError:
        return None, []


def find(arrows, m):
    """The arrow under pixel ``m``, or None."""
    best = None
    for x in arrows:
        _row, e = V.nearest(np.stack([x.a, x.b]), m)
        if e <= NEAR * V._scale() and (best is None or e < best[0]):
            best = e, x
    return None if best is None else best[1]


def look(context, event):
    """One mouse move: (root, the arrow under the mouse) or None."""
    got = None
    region = V._here(context, event) if O.selected(context) is not None else None
    if region is not None:
        root, arrows = shown(context)
        STATE["mouse"] = m = (event.mouse_x - region.x, event.mouse_y - region.y)
        x = find(arrows, m) if arrows else None
        got = None if x is None else (root, x)
    was = STATE["hover"]
    STATE["hover"] = got
    if (was and was[1].arrow.key) != (got and got[1].arrow.key):
        V.redraw()
    return got


class Hold:
    """An arrow in the hand. Plain Python: the drawing reads it."""

    def __init__(self, area, root, x: Seen, at):
        self.root, self.x, self.area = root.name, x, area
        self.kind, self.was = O.now(root)
        self.s, self.note = dict(self.was), ""
        self.frame = D._still(root).copy()
        self.pressed = np.asarray(at, float)
        self.dir = (x.b - x.a) / np.linalg.norm(x.b - x.a)
        self.drawn = None                                                # the settings its outline shows
        self.cost = 0.0

    def to(self, m) -> None:
        """The mouse is at pixel ``m``."""
        d = float((np.asarray(m, float) - self.pressed) @ self.dir) * self.x.mm
        t = self.kind.pull(self.was, self.x.arrow.key, self.x.arrow.value + d * self.x.arrow.per)
        self.s, self.note = t.s, t.note

    def seen(self) -> Seen:
        """The arrow where the new size has it: it jumps with the sizes."""
        ar, now = self.x.arrow, self.s[self.x.arrow.key]
        d = (now - self.was[ar.key]) / (ar.per * self.x.mm) if isinstance(now, (int, float)) and ar.per else 0.0
        return Seen(ar, self.x.a + self.dir * d, self.x.b + self.dir * d, self.x.mm)

    def rows(self) -> list:
        ar = self.x.arrow
        return [self.kind.called(ar.key, self.s[ar.key], self.s), self.kind.text(self.s), *([self.note] if self.note else [])]


class FRESING_OT_part_arrow_hover(bpy.types.Operator):
    """Lights up the arrow under the mouse"""
    bl_idname = "fresing.part_arrow_hover"
    bl_label = "Arrow under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return getattr(context.scene, "fresing", None) is not None and (STATE["hover"] is not None or O.selected(context) is not None)

    def invoke(self, context, event):
        try:
            if STATE["hold"] is None:
                look(context, event)
        except Exception as exc:  # noqa: BLE001 - a mouse move never stops the app
            V._once("the arrow under the mouse was not found", exc)
        return {"PASS_THROUGH"}


class FRESING_OT_part_arrow(bpy.types.Operator):
    """Pull the arrow: the size follows in real sizes, letting go makes it"""
    bl_idname = "fresing.part_arrow"
    bl_label = "Pull a size"
    bl_options = {"UNDO"}

    @classmethod
    def poll(cls, context):
        return STATE["hover"] is not None and not V._quiet(context) and context.area is not None and context.area == V.view(context)[1]

    def invoke(self, context, event):
        try:
            got = look(context, event)
            if got is None:
                return {"PASS_THROUGH"}
            region = V._here(context, event)
            h = self.h = Hold(context.area, got[0], got[1], (event.mouse_x - region.x, event.mouse_y - region.y))
        except Exception as exc:  # noqa: BLE001 - then the click is somebody else's
            V._once("the arrow was not taken hold of", exc)
            return {"PASS_THROUGH"}
        hover.watch(self)
        STATE["hold"] = h
        self.timer = context.window_manager.event_timer_add(0.03, window=context.window)
        context.window_manager.modal_handler_add(self)
        V.redraw()
        return {"RUNNING_MODAL"}

    def _end(self, context, how: set) -> set:
        timer, self.timer = self.timer, None
        if timer is not None:
            context.window_manager.event_timer_remove(timer)
        if STATE["hold"] is self.h:
            STATE.update(hold=None, hover=None)
        V.redraw()
        return how

    def cancel(self, _context):
        if STATE["hold"] is self.h:
            STATE.update(hold=None, hover=None)

    def modal(self, context, event):
        h, t = self.h, event.type
        asked = hover.undo_asked(self, event)
        if asked or STATE["hold"] is not h:
            return self._end(context, hover.passed(asked or "done"))
        if event.value == "PRESS" and t in {"ESC", "RIGHTMOUSE"}:
            return self._end(context, {"CANCELLED"})
        region = next(r for r in h.area.regions if r.type == "WINDOW")
        m = (event.mouse_x - region.x, event.mouse_y - region.y)
        if t == "MOUSEMOVE":
            STATE["mouse"] = m
            h.to(m)
            V.redraw()
        if t == "LEFTMOUSE" and event.value == "RELEASE":
            h.to(m)
            if h.s == h.was:
                return self._end(context, {"CANCELLED"})
            root = context.scene.objects.get(h.root)
            try:
                O.change(context, root, h.s, h.note)
            except parts.PartError as exc:
                self.report({"WARNING"}, str(exc))
                O.S["note"][h.root] = (root[parts.TAG], str(exc))
                return self._end(context, {"CANCELLED"})
            O.ops_redraw()
            return self._end(context, {"FINISHED"})
        if t in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE"}:       # the arrow is held on the screen: the view stands still
            return {"RUNNING_MODAL"}
        return {"RUNNING_MODAL"}


# ---- drawing -----------------------------------------------------------------------------------------------------------------

def _ours(ctx) -> bool:
    return ctx.area is not None and ctx.area == V.view(ctx)[1]


def _draw_view() -> None:
    ctx = bpy.context
    h = STATE["hold"]
    if h is None or not _ours(ctx):
        return
    try:
        if h.s != h.was:
            t = time.perf_counter()
            if h.drawn is None or h.cost < 0.08 or t - h.drawn[1] > 4 * h.cost:      # a shape that takes long: not at every step
                H.drawing(h.kind, h.s)
                h.drawn, h.cost = (h.s, t), time.perf_counter() - t
            O.draw_part(h.kind, h.drawn[0], h.frame, fill=0.0, colour=V._c()["hot"])
    except Exception as exc:  # noqa: BLE001 - a drawing never breaks the view
        V._once("the outline of the new size could not be drawn", exc)


def _draw_arrow(x: Seen, col) -> None:
    import gpu
    from gpu_extras.batch import batch_for_shader
    k = V._scale()
    u = (x.b - x.a) / np.linalg.norm(x.b - x.a)
    n = np.array((-u[1], u[0]))
    neck = x.b - u * 13 * k
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    for grow, c in ((1.5 * k, (0.0, 0.0, 0.0, 0.6)), (0.0, (*col, 1.0))):
        w, hw = 1.6 * k + grow, 6.5 * k + grow
        flat.uniform_float("color", c)
        a, tip, nk = x.a - u * grow, x.b + u * grow * 1.6, neck - u * grow
        batch_for_shader(flat, "TRI_FAN", {"pos": [tuple(p) for p in (a - n * w, nk - n * w, nk + n * w, a + n * w)]}).draw(flat)
        batch_for_shader(flat, "TRIS", {"pos": [tuple(p) for p in (nk - n * hw, tip, nk + n * hw)]}).draw(flat)


def _draw_text() -> None:
    ctx = bpy.context
    if not _ours(ctx):
        return
    try:
        import gpu
        h, over = STATE["hold"], STATE["hover"]
        col = V._c()
        gpu.state.blend_set("ALPHA")
        if h is not None:
            _draw_arrow(h.seen(), col["hot"])
            V.text_box(h.rows(), *STATE["mouse"], ctx.region)
        else:
            _root, arrows = shown(ctx)
            for x in arrows:
                hot = over is not None and over[1].arrow.key == x.arrow.key
                _draw_arrow(x, col["hot"] if hot else col["line"])
            if arrows and over is not None:
                ar = over[1].arrow
                kind, s = O.now(over[0])
                V.text_box([f"{ar.label or kind.field(ar.key).label}: {kind.called(ar.key, s[ar.key], s)}", "Pull it: the size follows"], *STATE["mouse"], ctx.region)
        gpu.state.blend_set("NONE")
    except Exception as exc:  # noqa: BLE001
        V._once("the arrows of the part could not be drawn", exc)


CLASSES = (FRESING_OT_part_arrow_hover, FRESING_OT_part_arrow)


@bpy.app.handlers.persistent
def _forget(*_args) -> None:
    STATE.update(hover=None, hold=None)


_HANDLERS = ("load_pre", "load_post", "undo_post", "redo_post")


def register() -> None:
    for name in _HANDLERS:
        getattr(bpy.app.handlers, name).append(_forget)
    if bpy.app.background:
        return
    add = bpy.types.SpaceView3D.draw_handler_add
    _H.extend((add(_draw_view, (), "WINDOW", "POST_VIEW"), add(_draw_text, (), "WINDOW", "POST_PIXEL")))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is None:
        return
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    _KEYS.append((km, km.keymap_items.new(FRESING_OT_part_arrow_hover.bl_idname, "MOUSEMOVE", "ANY", head=True)))
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    for value in ("PRESS", "DOUBLE_CLICK"):
        _KEYS.append((km, km.keymap_items.new(FRESING_OT_part_arrow.bl_idname, "LEFTMOUSE", value, head=True)))


def unregister() -> None:
    _forget()
    for name in _HANDLERS:
        h = getattr(bpy.app.handlers, name)
        if _forget in h:
            h.remove(_forget)
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
        except ValueError:
            pass
