"""Drag, stretch and scrub the step bars on the time line (task 0480d, study 0480 picks D + E).

A press on a bar in the time line (``fresing.anim_bar_drag``, first in Blender's "Dopesheet" keymap) selects that step
in 6 Animation and then, while the mouse is held:
- on the bar: moves the step (whole frames; Shift: its start or end jumps to another step's start or end),
- on its right end: changes its length,
- on the small handle at its left end: scrubs the frame inside that step only (``anim_bars.Scrub``).
A press anywhere else – or on a key diamond of a selected object – goes to Blender as before. Esc / right mouse puts
the step back. A move or a new length is one Ctrl+Z; a built animation is built again at once (0422's key remap
carries the user's own keys along), unless that would move keys set with I (Build asks first then) or the model is
very big (Build & play by hand).

``Drag`` holds the logic without the mouse (the tests drive it); ``fresing.anim_bar_hover`` (in the "Window" keymap,
every mouse move, passes it on) keeps the bar under the mouse for the hover line.
"""

from __future__ import annotations

import bpy

from ..core import anim_bars as core
from . import anim_bars

BIG = 20000            # objects: above this a drop does not build again by itself (0480c's stand-in limit)
KEY_PX = 5.0           # px: a press this near a key diamond of a selected object goes to Blender (select the key)
KEY_ROW = 16.0         # px under the frame numbers: where the time line draws the selected objects' key diamonds
KEY_OBJECTS = 64       # selected objects looked at for key diamonds (never a walk over the whole model)


def _anim(scene, name):
    return scene.fresing.animations.get(name)


class Drag:
    """One press on a bar until its release: ``to`` (mouse moved), ``finish``, ``cancel``. Works on the step's list
    row; the step is looked up again at every move (a collection item held across a change may go stale)."""

    def __init__(self, scene, a, index: int, part: str, px_per_s: float, scale: float = 1.0, bars=None):
        self.scene, self.anim, self.index, self.part = scene, a.name, index, part
        self.px_per_s, self.scale = px_per_s or 1.0, scale
        b = a.blocks[index]
        self.was = (b.start, b.duration, b.start_rule, b.length_rule, a.blocks_index)
        from . import animation
        self.was_stale = bool(scene.get(animation.STALE))       # Esc puts back "changed since Build" as it was too
        self.fps = int(a.fps)
        bars = anim_bars.bars_of(scene, a) if bars is None else bars
        self.targets = core.targets_of(bars, index)
        self.moved = False
        self.problem = ""
        self.scrub = None
        a.blocks_index = index                    # a press on a bar selects its step in 6 Animation
        if part == core.END:
            if b.kind in core.FIXED_LENGTH:
                self.problem = core.FIXED_LENGTH[b.kind]
            elif _instant(b):
                self.problem = f"'{_label(scene, b)}' {core.NO_LENGTH}"
        elif part == core.SCRUB:
            self.scrub = anim_bars.Scrub(scene, a, index)

    @property
    def block(self):
        a = _anim(self.scene, self.anim)
        return a.blocks[self.index] if a is not None and 0 <= self.index < len(a.blocks) else None

    def to(self, dx_px: float, shift: bool = False, frame: float | None = None) -> None:
        """The mouse is ``dx_px`` right of where it was pressed (``frame``: the frame under it, for a scrub)."""
        b = self.block
        if b is None or self.problem:
            return
        if not self.moved and abs(dx_px) < 3 * self.scale:
            return
        self.moved = True
        start, duration, start_rule, length_rule, _sel = self.was
        delta = dx_px / self.px_per_s
        if self.part == core.SCRUB:
            if self.scrub is not None and frame is not None:
                self.scrub.show(round(frame))
            return
        if self.part == core.BODY:
            new = core.moved(start, delta, self.fps, self.targets, shift, self.px_per_s, self.scale,
                             0.0 if _instant(b) else duration)
            if b.start_rule != "AT":
                b.start_rule = "AT"                # a dragged step starts at a time from now on (said on release)
            if abs(b.start - new) > 1e-9:
                b.start = new
        else:
            new = core.stretched(start, duration, delta, self.fps, self.targets, shift, self.px_per_s, self.scale)
            if b.length_rule != "OWN":
                b.length_rule = "OWN"
            if abs(b.duration - new) > 1e-9:
                b.duration = new

    def said(self) -> str:
        """What the step is now, for the hover line while dragging and the message row after."""
        b = self.block
        if b is None:
            return ""
        if self.problem:
            return self.problem
        name = _label(self.scene, b)
        start, duration, start_rule, length_rule, _sel = self.was
        if self.part == core.SCRUB:
            return f"{name} · frame {self.scene.frame_current}" + ("" if self.scrub is None or
                                                                   self.scrub.mode == "motion"
                                                                   else " · Build & play to see only its motion")
        if self.part == core.BODY:
            text = f"'{name}' starts at {core.seconds_text(b.start)}"
            if start_rule != "AT" and self.moved:
                text += " (it started " + {"AFTER": "after the one above", "WITH": "with the one above"}.get(
                    start_rule, "from the state before") + ")"
            return text
        text = f"'{name}' lasts {core.seconds_text(b.duration)}"
        if length_rule != "OWN" and self.moved:
            text += " (it lasted " + {"WHOLE": "to the end", "SAME": "as the one above"}.get(
                length_rule, "as long as the real machine needs") + ")"
        return text

    def finish(self, build: bool = True) -> tuple[str, bool]:
        """Released: (the message, whether anything to undo changed)."""
        if self.part == core.SCRUB:
            if self.scrub is not None:
                self.scrub.end(keep=True)
            return self.said(), False
        if self.problem:
            return self.problem, True
        if not self.moved:
            return "", True                       # a click: the step is selected
        text = self.said()
        a = _anim(self.scene, self.anim)
        if build and a is not None:
            text += rebuild(self.scene, a)
        return text, True

    def cancel(self) -> None:
        """Esc: the step and the frame as they were."""
        if self.scrub is not None:
            self.scrub.end(keep=False)
        b = self.block
        if b is None:
            return
        start, duration, start_rule, length_rule, sel = self.was
        if (b.start_rule, b.length_rule) != (start_rule, length_rule):
            b.start_rule, b.length_rule = start_rule, length_rule
        if abs(b.start - start) > 1e-9:
            b.start = start
        if abs(b.duration - duration) > 1e-9:
            b.duration = duration
        a = _anim(self.scene, self.anim)
        if a is not None:
            a.blocks_index = sel
        from . import animation
        if not self.was_stale and animation.STALE in self.scene:
            del self.scene[animation.STALE]                     # the steps are as Build left them again


def _instant(b) -> bool:
    from . import animation
    return animation.is_instant(b)


def _label(scene, b) -> str:
    from . import animation
    return animation.block_label(b, scene)


def rebuild(scene, a) -> str:
    """After a drop: a built animation is built again at once (the keys follow the bars). Returns what to add to the
    message ("" when it was not built)."""
    from . import animation
    if scene.fresing.anim_baked != a.name:
        return ""
    if animation.hand_moves(scene, a):
        return " · Build & play to carry your own keys along (it asks first)"
    if animation.object_count(scene) > BIG:
        return " · Build & play to see it"
    f = scene.frame_current
    animation.bake(scene, a)
    scene.frame_set(min(max(f, scene.frame_start), scene.frame_end))
    from . import video                                    # task 0851b: the film's one length, cards included
    return f" · built again ({video.film_length(a)[0]:.1f} s)"


def key_under(context, region, x: float, y: float) -> bool:
    """A key diamond of a selected object under a press in the time line's key row (Blender selects it)."""
    from . import animation
    s = anim_bars.scale()
    if y < region.height - (core.TOP + KEY_ROW) * s:
        return False
    view = region.view2d
    for ob in list(getattr(context, "selected_objects", None) or [])[:KEY_OBJECTS]:
        ad = ob.animation_data
        if ad is None or ad.action is None:
            continue
        try:
            bag = animation._bag(ob)
        except Exception:  # noqa: BLE001 - an action without a slot for it
            continue
        if bag is None:
            continue
        for fc in bag.fcurves:
            for k in fc.keyframe_points:
                kx, _ = view.view_to_region(k.co[0], 0, clip=False)
                if abs(kx - x) <= KEY_PX * s:
                    return True
    return False


def _can(context) -> bool:
    sc = context.scene
    if not anim_bars.is_timeline(context.area) or not anim_bars.is_on(sc):
        return False
    a = anim_bars.anim_of(sc)
    return a is not None and len(a.blocks) > 0


class FRESING_OT_anim_bar_drag(bpy.types.Operator):
    """Drag a step's bar on the time line to move the step, drag its right end to change how long it lasts, or drag
    the small handle at its left end to play only that step under the mouse. Shift while dragging: its start or end
    jumps to another step's start or end. Esc puts it back; Ctrl+Z undoes a move"""

    bl_idname = "fresing.anim_bar_drag"
    bl_label = "Move a step on the time line"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _can(context)

    def invoke(self, context, event):
        region = context.region
        if region is None or region.type != "WINDOW":
            return {"PASS_THROUGH"}
        x, y = event.mouse_region_x, event.mouse_region_y
        h = anim_bars.hit_at(region, context.scene, x, y)
        if h is None:
            return {"PASS_THROUGH"}
        a, placed, part, lay, view, bars = h
        if part != core.SCRUB and key_under(context, region, x, y):
            return {"PASS_THROUGH"}
        self.x0 = x
        self.view = view
        self.drag = Drag(context.scene, a, placed.bar.index, part, view.px_per_s, lay.scale, bars)
        anim_bars.STATE.update(busy=placed.bar.index, part=part, area=context.area.as_pointer(), mouse=(x, y),
                               frame=None, said="")
        if part == core.SCRUB:
            self._scrub_to(context, x)
        if self.drag.problem:
            anim_bars.STATE["said"] = self.drag.problem
        context.window_manager.modal_handler_add(self)
        context.area.tag_redraw()
        return {"RUNNING_MODAL"}

    def _scrub_to(self, context, x) -> None:
        f = self.view.frame_of_x(x)
        self.drag.moved = True
        self.drag.to(x - self.x0, frame=f)
        anim_bars.STATE["frame"] = context.scene.frame_current
        anim_bars.STATE["said"] = self.drag.said()

    def modal(self, context, event):
        if event.type == "MOUSEMOVE":
            x = event.mouse_region_x
            anim_bars.STATE["mouse"] = (x, event.mouse_region_y)
            if self.drag.part == core.SCRUB:
                self._scrub_to(context, x)
            else:
                self.drag.to(x - self.x0, shift=event.shift)
                if self.drag.moved:
                    anim_bars.STATE["said"] = self.drag.said()
            context.area.tag_redraw()
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            return self._end(context)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self.drag.cancel()
            self._clear(context)
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}

    def _end(self, context):
        text, changed = self.drag.finish()
        if text:
            context.scene.fresing.last_message = text
            if self.drag.problem:
                self.report({"WARNING"}, text)
        self._clear(context)
        return {"FINISHED"} if changed else {"CANCELLED"}

    def _clear(self, context) -> None:
        anim_bars.STATE.update(busy=None, part=None, frame=None, said="")
        anim_bars.redraw_timelines()
        for ar in context.screen.areas if context.screen is not None else ():
            if ar.type == "VIEW_3D":
                ar.tag_redraw()


class FRESING_OT_anim_bar_hover(bpy.types.Operator):
    """Shows a step's name, start and length while the mouse is over its bar on the time line"""

    bl_idname = "fresing.anim_bar_hover"
    bl_label = "Step bar under the mouse"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        st = anim_bars.STATE
        return st["busy"] is None and (st["hover"] is not None or anim_bars.is_timeline(context.area))

    def invoke(self, context, event):
        st = anim_bars.STATE
        area, region = context.area, context.region
        new = None
        if (anim_bars.is_timeline(area) and region is not None and region.type == "WINDOW"
                and _can(context)):
            x, y = event.mouse_x - region.x, event.mouse_y - region.y
            h = anim_bars.hit_at(region, context.scene, x, y)
            if h is not None:
                new = (h[1].bar.index, h[2])
                st["mouse"] = (x, y)
        old = (st["hover"], st["part"]) if st["hover"] is not None else None
        here = area.as_pointer() if area is not None else 0
        if new is None and old is None:
            return {"PASS_THROUGH"}
        win = context.window
        if new != old or (new is not None and st["area"] != here):
            if new is None:
                st.update(hover=None, part=None)
                if win is not None:
                    win.cursor_set("DEFAULT")
            else:
                st.update(hover=new[0], part=new[1], area=here)
                if win is not None:
                    win.cursor_set({core.BODY: "HAND", core.END: "MOVE_X", core.SCRUB: "SCROLL_X"}[new[1]])
            anim_bars.redraw_timelines()
        elif new is not None and area is not None:
            area.tag_redraw()                                 # the hover line follows the mouse
        return {"PASS_THROUGH"}


CLASSES = (FRESING_OT_anim_bar_drag, FRESING_OT_anim_bar_hover)
_KEYMAPS: list = []


def register() -> None:
    """The press on a bar first in "Dopesheet" (before Blender's key select); the hover in "Window"."""
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Dopesheet", space_type="DOPESHEET_EDITOR")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_anim_bar_drag.bl_idname, "LEFTMOUSE", "PRESS", head=True)))
    km = kc.keymaps.new(name="Window", space_type="EMPTY")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_anim_bar_hover.bl_idname, "MOUSEMOVE", "ANY")))


def unregister() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()
