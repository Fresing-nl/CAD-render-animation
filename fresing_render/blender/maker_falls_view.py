"""The marks in the Surroundings maker's view where a river drops (task 0850b): a small blue drop-shaped mark, filled where
a waterfall, weir or rapid stands, the picked one orange with its height beside it. A click on a mark picks that drop.

Drawn on the Outdoor tab only, from ``ops_maker_falls.places`` (the rivers' own lists: nothing over the scene). Nothing here
is saved; the click pushes one undo step (as ``maker_roads_view``); not in the Client view."""

from __future__ import annotations

import bpy

from . import maker_window
from . import ops_maker_falls as OF
from . import ops_maker_water as OW

PX = 11                          # the mark's size and how near a click must be (pixels, at UI scale 1)
OVER = 0.5                       # m: the mark stands this far over the upper water
SHAPE = ((-0.8, 1.0), (0.8, 1.0), (0.0, -0.6))
_H: list = []
_KEYS: list = []


def _site():
    from . import maker_site_view
    return maker_site_view


def ready(scene) -> bool:
    return scene is not None and getattr(scene, "fresing", None) is not None and scene.fresing.maker.tab == "OUTDOOR"


def marks(context) -> list:
    """[(place, x, y)] in the view's pixels."""
    if not ready(context.scene) or not maker_window.is_view(context):
        return []
    out = []
    for p in OF.places(context.scene):
        q = _site()._pixel(context.area, (p.fall.x, p.fall.y, p.fall.top + OVER))
        if q is not None:
            out.append((p, float(q.x), float(q.y)))
    return out


def draw_pixel() -> None:
    ctx = bpy.context
    try:
        ms = marks(ctx)
        if not ms:
            return
        import blf
        import gpu
        from gpu_extras.batch import batch_for_shader
        S = _site()
        scale = ctx.preferences.system.ui_scale or 1.0
        mine = OF.picked(ctx.scene)
        sh = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        for p, x, y in ms:
            on = mine is not None and p.fall is mine.fall
            colour = S.WARM if on else S.LIGHT
            layers = [(1.45, (0.0, 0.0, 0.0, 0.7)), (1.0, (*colour, 1.0))]
            if p.choice is None:
                layers.append((0.55, (0.0, 0.0, 0.0, 0.7)))         # nothing stands there: a hollow mark
            for size, c in layers:
                # each smaller one round the same middle
                pts = [(x + a * PX * scale * size, y + PX * scale + (b - 0.33) * PX * scale * size) for a, b in SHAPE]
                sh.uniform_float("color", c)
                batch_for_shader(sh, "TRIS", {"pos": pts}).draw(sh)
            if on:
                blf.size(0, 12.0 * scale)
                for d, c in ((1, (0.0, 0.0, 0.0, 0.9)), (0, (*S.WHITE, 1.0))):
                    blf.color(0, *c)
                    blf.position(0, x + 1.5 * PX * scale + d, y + 0.6 * PX * scale - d, 0)
                    blf.draw(0, OF.show(p.fall.height))
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


class FRMAKER_OT_fall_mark(bpy.types.Operator):
    """The Surroundings maker: click on the mark of a river's drop to pick it"""
    bl_idname = "frmaker.fall_mark"
    bl_label = "Surroundings maker: pick a drop"
    bl_options = set()                   # no UNDO: a pick pushes its own step (task 0565)

    @classmethod
    def poll(cls, context):
        return maker_window.is_view(context) and ready(context.scene) and not OW.running() and not _site()._lock_on()

    def invoke(self, context, event):
        if _site()._spot(event, context.area) is None:
            return {"PASS_THROUGH"}
        region = maker_window.view_region(context.area)
        scale = context.preferences.system.ui_scale or 1.0
        mx, my = event.mouse_x - region.x, event.mouse_y - region.y
        ms = marks(context)
        near = sorted(((mx - x) ** 2 + (my - y - PX * scale) ** 2, i) for i, (_p, x, y) in enumerate(ms))
        if not near or near[0][0] > (1.4 * PX * scale) ** 2:
            return {"PASS_THROUGH"}
        OF.pick(context.scene, ms[near[0][1]][0])
        OW.say("")
        OW._push("Pick drop")
        maker_window.redraw()
        return {"FINISHED"}


CLASSES = (FRMAKER_OT_fall_mark,)
REGISTERS_ITSELF = True


def register():
    for c in CLASSES:
        c.__doc__ = " ".join((c.__doc__ or "").split())
        bpy.utils.register_class(c)
    if bpy.app.background:
        return
    _H.append(bpy.types.SpaceView3D.draw_handler_add(draw_pixel, (), "WINDOW", "POST_PIXEL"))
    kc = bpy.context.window_manager.keyconfigs.addon
    if kc is not None:
        km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
        _KEYS.append((km, km.keymap_items.new(FRMAKER_OT_fall_mark.bl_idname, "LEFTMOUSE", "PRESS", head=True)))


def unregister():
    while _KEYS:
        km, kmi = _KEYS.pop()
        try:
            km.keymap_items.remove(kmi)
        except (ReferenceError, RuntimeError):
            pass
    while _H:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_H.pop(), "WINDOW")
        except (ValueError, RuntimeError):
            pass
    for c in reversed(CLASSES):
        try:
            bpy.utils.unregister_class(c)
        except RuntimeError:
            pass
