"""Operators for closed rings (task 0857f): the click on two parts that stay together, rods that close a ring, and whose each
joint is. The work: ``loops.py``; the panel: ``ui_loops.py`` (4 Motion > Closed rings)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, IntProperty, StringProperty

from ..core.words import plural
from . import cylinders, hover, loops
from .ops_motion import _redraw, over_panel


def _say(context, op, text: str, level: str = "INFO") -> None:
    context.scene.fresing.last_message = text
    op.report({level}, text)


def _kept(end: dict) -> dict:
    """A click without its object (its name instead): no pointer is kept across events (task 0681)."""
    return dict({k: v for k, v in end.items() if k != "ob"}, part=end["ob"].name)


def hold(context, op, first: dict, second: dict) -> set:
    """The two clicks (``_kept``) become a place where two parts stay together."""
    scene = context.scene
    ends = [dict(e, ob=scene.objects.get(e["part"])) for e in (first, second)]
    if None in (e["ob"] for e in ends):
        _say(context, op, "A part you clicked is not in the project any more: click the two parts again", "ERROR")
        return {"CANCELLED"}
    try:
        t, text = loops.add(scene, loops.meet(*ends))
    except RuntimeError as exc:
        _say(context, op, str(exc), "ERROR")
        return {"CANCELLED"}
    _say(context, op, f"{loops.words(scene, t)}. {text}")
    _redraw(context)
    return {"FINISHED"}


class FRESING_OT_loop_hold(bpy.types.Operator):
    """Two parts that meet stay together there, whatever moves: a pin in its hole, a ball in its socket, a pin or roller in
    its slot. Click the one, then the other. The app then works out the joints that must follow. Esc cancels"""

    bl_idname = "fresing.loop_hold"
    bl_label = "These two stay together here"
    bl_options = {"REGISTER", "UNDO"}

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        if not len(context.scene.fresing.joints):
            _say(context, self, "Add the joints of the ring first (4 Motion > Joints): every part that turns or slides "
                                "gets its joint as always", "WARNING")
            return {"CANCELLED"}
        self._first = None
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, "")
        self._status(context, "1 of 2: click the pin, the ball or the roller")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _status(self, context, text):
        hover.prompt(context, f"{text}.  Esc / right-click: cancel.  Middle mouse / scroll: move the view")

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)       # nothing is made before the second click
        if asked:
            self._end(context)
            return hover.passed(asked)
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            self._status(context, "Missed the model: click " + ("its hole, socket or slot on the other part" if self._first
                                                                else "the pin, the ball or the roller"))
            return {"RUNNING_MODAL"}
        end = _kept(loops.click_end(*res))
        if self._first is None:
            self._first = end
            self._status(context, f"That is {end['words']}. 2 of 2: now click the hole, the socket or the slot it sits in, on "
                                  "the other part")
            return {"RUNNING_MODAL"}
        self._end(context)
        return hold(context, self, self._first, end)


def add_rods(scene, names) -> tuple:
    """These rods close rings, as many as fit: one that does not yet is tried again after the others. (names added, the last
    message, [(name, why not)])."""
    left, done, text, why = list(names), [], "", {}
    while left:
        again = []
        for n in left:
            c = scene.fresing.cylinders.get(n)
            if c is None:
                continue
            try:
                _t, text = loops.add_rod(scene, c)
                done.append(n)
            except RuntimeError as exc:
                why[n] = str(exc)
                again.append(n)
        if len(again) == len(left):
            break
        left = again
    return done, text, [(n, why[n]) for n in left if n in why]


class FRESING_OT_loop_rod(bpy.types.Operator):
    """This rod keeps the two parts its ends sit in exactly its own length apart. The app then works out the joint that must
    follow. The rod itself comes from Cylinders > Add rod"""

    bl_idname = "fresing.loop_rod"
    bl_label = "A rod keeps two parts apart"
    bl_options = {"REGISTER", "UNDO"}

    rod: StringProperty(default="", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if not properties.rod:
            return ("Every rod that closes no ring yet keeps the two parts its ends sit in its own length apart. A rod that "
                    "cannot is left as it is and named")
        return (f"'{properties.rod}' keeps the two parts its ends sit in exactly its own length apart; the app works out the "
                "joint that must follow")

    @classmethod
    def poll(cls, context):
        return bool(loops.free_rods(context.scene))

    def execute(self, context):
        scene = context.scene
        names = [self.rod] if self.rod else [c.name for c in loops.free_rods(scene)]
        was = {j.name for j in scene.fresing.joints if loops.is_worked(j)}
        done, text, left = add_rods(scene, names)
        if not done:
            _say(context, self, left[0][1] if left else "No rod to add", "ERROR")
            return {"CANCELLED"}
        if len(names) > 1:
            now = [j.name for j in scene.fresing.joints if loops.is_worked(j) and j.name not in was]
            text = f"{plural(len(done), 'rod')} in the ring; the app works out {plural(len(now), 'more joint')}"
            if left:
                text += f". Not '{left[0][0]}': {left[0][1]}" + (f" (and {len(left) - 1} more)" if len(left) > 1 else "")
        _say(context, self, text, "WARNING" if left else "INFO")
        _redraw(context)
        return {"FINISHED"}


class FRESING_MT_loop_rods(bpy.types.Menu):
    """The rods that close no ring yet"""

    bl_idname = "FRESING_MT_loop_rods"
    bl_label = "Which rod?"

    def draw(self, context):
        rods = loops.free_rods(context.scene)
        self.layout.operator("fresing.loop_rod", text=f"All {len(rods)} rods", icon="SPHERE").rod = ""
        self.layout.separator()
        for c in rods[:30]:
            self.layout.operator("fresing.loop_rod", text=c.name, translate=False).rod = c.name


class FRESING_OT_loop_remove(bpy.types.Operator):
    """These two parts are not held together any more. The parts, their joints and the rod stay; a joint that nothing works
    out any more is yours again, where it stands"""

    bl_idname = "fresing.loop_remove"
    bl_label = "Open the ring here"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty(default=-1, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return loops.active(context.scene)

    def execute(self, context):
        s = context.scene.fresing
        text = loops.remove(context.scene, self.index if self.index >= 0 else s.loops_index)
        if not text:
            return {"CANCELLED"}
        _say(context, self, text)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_loop_whose(bpy.types.Operator):
    """Says who moves this joint of the closed ring: you, or the app. A ring leaves a fixed number of joints to you: when you
    take one, the app takes over another"""

    bl_idname = "fresing.loop_whose"
    bl_label = "Who moves this joint?"
    bl_options = {"REGISTER", "UNDO"}

    joint: StringProperty(options={"SKIP_SAVE"})
    mine: BoolProperty(default=True, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if properties.mine:
            return (f"You move '{properties.joint}' from now on (its slider, poses, steps); the app works out another joint of "
                    "the ring instead")
        return f"The app works out '{properties.joint}' from now on; another joint of the ring becomes yours"

    def execute(self, context):
        try:
            text = loops.keep(context.scene, self.joint, self.mine)
        except RuntimeError as exc:
            _say(context, self, str(exc), "ERROR")
            return {"CANCELLED"}
        if text:
            _say(context, self, text)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_loop_show(bpy.types.Operator):
    """Opens 4 Motion > Closed rings: which joints of this ring are yours, and which the app works out"""

    bl_idname = "fresing.loop_show"
    bl_label = "Show ring"
    bl_options = {"INTERNAL"}
    fr_client_view = "opens a fold of the side panel, changes nothing in the project"

    def execute(self, context):
        from . import panels
        panels.open_to("FRESING_PT_loops")
        _redraw(context)
        return {"FINISHED"}


CLASSES = (FRESING_OT_loop_hold, FRESING_OT_loop_rod, FRESING_MT_loop_rods, FRESING_OT_loop_remove, FRESING_OT_loop_whose,
           FRESING_OT_loop_show)
