"""Buttons of 5 Scene & Render > Screens (task 0579b1): add a screen with a click on a flat face, place a screen
again after a model update, pick one in the list, turn it 90°, remove it. The screen itself is ``screens.py``'s
(task 0579b0); the video's buttons are 0579b3's, the Screens window 0579b2's."""

from __future__ import annotations

import bpy
from bpy.props import StringProperty
from mathutils import Vector

from . import build, decals, hover, screens
from .ops_panels import _region_under_mouse

# the screen picked in the side panel's list: window state only – never saved, never undone (0580's rule)
_PICKED = [""]


def picked() -> str:
    return _PICKED[0]


def set_picked(key: str) -> None:
    _PICKED[0] = key or ""


def _view_up(rv3d):
    return tuple(rv3d.view_rotation @ Vector((0.0, 1.0, 0.0))) if rv3d is not None else None


def _redraw(context):
    for area in context.window.screen.areas if context.window else ():
        if area.type in ("VIEW_3D", "PROPERTIES"):
            area.tag_redraw()


def _status(context, text):
    try:
        context.workspace.status_text_set(text)
    except Exception:  # noqa: BLE001 - the status bar is a nicety
        pass


def flat_note(part, name, face, _loc, _normal) -> str:
    """The hover note of Add screen: which part, and whether a screen can go on that face."""
    if face >= 0 and decals.wraps_round(part, face):
        return f"{name}: round – screens go on flat faces"
    return f"Screen on {name} – lies flat"


def spot_of(context, event):
    """(part, CAD face, part-local point, part-local normal, view up) of the click, or None (not a part)."""
    got = hover.pick(context, event)
    if got is None:
        return None
    spot = decals.surface_hit(*got)
    if spot is None or spot[1] < 0:
        return None
    _region, rv3d = _region_under_mouse(context, event)
    return (*spot, _view_up(rv3d))


def place_again(item, part, face: int, point, normal, view_up=None) -> None:
    """A screen whose face changed in a model update (``lost``) – or any screen – put on this flat face of a part it
    is on, as large as fits. Raises ValueError with a plain reason (another part, a round face, no room)."""
    if part.name not in {p.name for p in screens.users(item)}:
        owner = screens.users(item)
        name = owner[0].get(build.PROP_NAME, owner[0].name) if owner else "its part"
        raise ValueError(f"'{item.name}' is on {name}: click a flat face of that part")
    if decals.wraps_round(part, face):
        raise ValueError("Screens go on flat faces – this face is round")
    up = decals.upright_up(part, tuple(normal), view_up)
    old = {a: tuple(getattr(item, a)) for a in ("anchor", "normal", "up")}
    old_face = item.face
    fr = screens.G.frame(tuple(point), tuple(normal), up, None)
    screens._set_quiet(item, "face", face)
    screens._set_quiet(item, "anchor", tuple(point))
    screens._set_quiet(item, "normal", tuple(fr["normal"]))
    screens._set_quiet(item, "up", tuple(up))
    r = screens.fit_rect(item, part)
    if r is None:
        screens._set_quiet(item, "face", old_face)
        for a, v in old.items():
            screens._set_quiet(item, a, v)
        raise ValueError("There is no room for a screen on this face")
    screens._set_quiet(item, "rect", (r.x0, r.y0, r.x1, r.y1))
    screens._set_quiet(item, "lost", False)
    screens.rebuild(item)
    screens.sync_item(item)


# =============================================================================
# adding (and placing again)
# =============================================================================


class FRESING_OT_screen_add(bpy.types.Operator):
    """Puts a screen on the model: after pressing, click a flat face of a part. The screen is made as large as fits
    on that face (16:9, upright, clear of holes) and plays its video from the animation's start. Esc or right-click
    cancels"""

    bl_idname = "fresing.screen_add"
    bl_label = "Add screen"
    bl_options = {"REGISTER", "UNDO"}         # 0565's rule: it changes the project only at its end – one undo step

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"},
                        description="A screen to place again (its face changed in a model update)")

    _HINT = "Add screen: click a flat face of a part  ·  Esc / right-click: cancel"
    _HINT_AGAIN = "Place the screen again: click a flat face of its part  ·  Esc / right-click: cancel"

    @classmethod
    def poll(cls, context):
        return context.window is not None and context.scene.fresing.model_count > 0

    def invoke(self, context, event):
        s = context.scene.fresing_screen
        if s.placing:                                   # pressed again: stop
            s.placing = False
            return {"CANCELLED"}
        if self.key and screens.find(self.key)[1] is None:
            return {"CANCELLED"}
        s.placing = True
        context.window_manager.modal_handler_add(self)
        hover.start(context, self, self._HINT_AGAIN if self.key else self._HINT, point=True, note=flat_note)
        context.window.cursor_modal_set("CROSSHAIR")
        _redraw(context)
        return {"RUNNING_MODAL"}

    def _end(self, context, result):
        context.scene.fresing_screen.placing = False
        hover.end(self, context)
        _status(context, None)
        context.window.cursor_modal_restore()
        _redraw(context)
        return result

    def modal(self, context, event):
        s = context.scene.fresing_screen
        hover.on_event(self, context, event)
        if not s.placing:
            return self._end(context, {"CANCELLED"})
        if event.value == "PRESS" and event.type in {"ESC", "RIGHTMOUSE"}:
            region, _rv3d = _region_under_mouse(context, event)
            if event.type == "ESC" or region is not None:
                return self._end(context, {"CANCELLED"})
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
            region, _rv3d = _region_under_mouse(context, event)
            if region is None:
                return {"PASS_THROUGH"}                  # buttons in the side panel keep working
            spot = spot_of(context, event)
            if spot is None:
                self.report({"WARNING"}, "Click on a flat face of a part of the model")
                return {"RUNNING_MODAL"}
            ok, text = click(context, spot, self.key)
            if not ok:
                self.report({"WARNING"}, text)
                return {"RUNNING_MODAL"}                # try another face
            self.report({"INFO"}, text)
            return self._end(context, {"FINISHED"})
        return {"PASS_THROUGH"}                         # turn, pan and zoom the view as usual


def click(context, spot, key: str = "") -> tuple[bool, str]:
    """What a click of Add screen does (the modal and the tests call it): a new screen on the clicked face, or the
    screen ``key`` placed there again. (done, the words for the status line)."""
    part, face, point, normal, view_up = spot
    who = part.get(build.PROP_NAME, part.name)
    s = context.scene.fresing_screen
    try:
        if key:
            _p, item = screens.find(key)
            if item is None:
                return False, "That screen is gone"
            place_again(item, part, face, point, normal, view_up)
            set_picked(item.key)
            return True, f"'{item.name}' placed again on {who}"
        item = screens.add(part, face, point, normal, only_copy=s.only_copy, view_up=view_up)
    except ValueError as exc:
        return False, str(exc)
    set_picked(item.key)
    where = "this copy of " if s.only_copy else ""
    what = "pick its video below" if item.video is None and not item.video_beside else "it plays from the start"
    return True, f"'{item.name}' put on {where}{who}: {what}"


class FRESING_OT_screen_add_cancel(bpy.types.Operator):
    """Stop adding a screen (Esc or right-click in the view does the same)"""

    bl_idname = "fresing.screen_add_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        context.scene.fresing_screen.placing = False
        return {"FINISHED"}


# =============================================================================
# the list's buttons
# =============================================================================


class _OnScreen:
    bl_options = {"REGISTER", "UNDO"}
    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def item(self):
        return screens.find(self.key)[1]


class FRESING_OT_screen_row(_OnScreen, bpy.types.Operator):
    """Opens this screen's settings in the box under the list"""

    bl_idname = "fresing.screen_row"
    bl_label = "Show this screen"
    bl_options = {"INTERNAL"}                 # the list's pick: window state only, no undo step

    def execute(self, context):
        set_picked(self.key)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_screen_turn(_OnScreen, bpy.types.Operator):
    """Turns the screen 90° on its face: a landscape screen becomes a portrait one (and back). It is made as large as
    fits again; the video stays upright"""

    bl_idname = "fresing.screen_turn"
    bl_label = "Turn 90°"

    def execute(self, context):
        item = self.item()
        if item is None:
            return {"CANCELLED"}
        item.turned = not item.turned           # its update fits the screen again
        return {"FINISHED"}


class FRESING_OT_screen_remove(_OnScreen, bpy.types.Operator):
    """Removes this screen from the part (from every copy when it is on every copy), with its video when no other
    screen plays it. Ctrl+Z brings it back"""

    bl_idname = "fresing.screen_remove"
    bl_label = "Remove screen"

    def execute(self, context):
        item = self.item()
        if item is None:
            return {"CANCELLED"}
        name = item.name
        if picked() == item.key:
            set_picked("")
        screens.remove(item)
        self.report({"INFO"}, f"'{name}' removed")
        return {"FINISHED"}


# =============================================================================
# Pause / Play of all screens (task 0579f, 0579 pick 13: the Client view)
# =============================================================================


def pause_text() -> str:
    return "Play the screens" if screens.paused() else "Pause the screens"


class FRESING_OT_screen_pause_all(bpy.types.Operator):
    """Holds every screen's video on the picture it shows now, while the model and the animation go on. Pressed
    again: the screens play on as the animation says. Never saved: the project always opens playing"""

    bl_idname = "fresing.screen_pause_all"
    fr_client_view = "it only holds or frees the screens' pictures, and that is never saved (task 0579f)"
    bl_label = "Pause the screens"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None and screens._has_screens()

    def execute(self, context):
        if screens.paused():
            screens.go_on_all()
            self.report({"INFO"}, "The screens play on")
        else:
            n = screens.pause_all(context.scene)
            self.report({"INFO"}, f"{n} screen{'' if n == 1 else 's'} paused")
        _redraw(context)
        return {"FINISHED"}


def draw_pause(layout, context) -> None:
    """The Lead motions drop-down's row (every workspace, the Client view): one Pause / Play of all screens. Nothing
    without screens."""
    if context.scene is None or not screens._has_screens():
        return
    held = screens.paused()
    layout.operator("fresing.screen_pause_all", text=pause_text(), icon="PLAY" if held else "PAUSE")


CLASSES = (FRESING_OT_screen_add, FRESING_OT_screen_add_cancel, FRESING_OT_screen_row, FRESING_OT_screen_turn,
           FRESING_OT_screen_remove, FRESING_OT_screen_pause_all)
