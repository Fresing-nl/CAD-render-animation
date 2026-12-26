"""The buttons of the ready joints (task 0857c): 4 Motion > Joints > More kinds… (the clicks), and in a ready joint's box
its sliders, Turn by hand (a ball), what a screw moves, Take apart. The work is ``joint_sets.py``."""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, StringProperty
from mathutils import Matrix, Quaternion, Vector

from ..core import joint_sets as J
from . import ball_pick, build, hover, joint_sets, joints
from .ops_motion import SEP, _redraw, over_panel, selected_movers

KIND_ITEMS = [(k.key, k.name, k.line) for k in J.KINDS.values()]
ESC = ".  Esc / right-click: cancel.  Middle mouse / scroll: move the view"


def _say(context, op, text: str, level: str = "INFO") -> None:
    context.scene.fresing.last_message = text
    op.report({level}, text)


class FRESING_OT_joint_set_add(bpy.types.Operator):
    """Adds a ready joint: joints that belong together, set up from one, two or three clicks"""

    bl_idname = "fresing.joint_set_add"
    bl_label = "Add ready joint"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Kind", items=KIND_ITEMS, default=J.BALL, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        k = J.KINDS[properties.kind]
        first = "Select what should move first, then press this. " if k.moves_first else ""
        clicks = "; then ".join(_asks(c) for c in k.clicks)
        return f"{k.line}. {first}In the view: {clicks}. Esc cancels"

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        k = J.KINDS[self.kind]
        self._movers, self._clicks = "", []
        if k.moves_first:
            movers = selected_movers(context)
            why = "" if movers else "First click the subassembly (or subassemblies) that should move"
            why = why or joints.stack_info(context.scene, movers)[1] or joints.check_members(context.scene, movers, None)
            if why:                                  # (said before the clicks, not after)
                _say(context, self, why, "WARNING")
                return {"CANCELLED"}
            self._movers = SEP.join(o.name for o in movers)
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, k.clicks[0] + ESC)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def _wrong(self, res) -> str:
        """'' or why this click cannot be the one asked for (the pick goes on)."""
        ob, polygon, loc, _normal = res
        n, flat = len(self._clicks), ball_pick._round_face(ob.data, polygon) < 0 if ob.type == "MESH" else True
        if any(o == ob.name for o, *_c in self._clicks):
            return f"'{joint_sets.label(ob)}' was clicked already"
        if self.kind == J.BALL:
            end = ball_pick.at(ob, polygon, loc)
            return f"That is {end.words}, no ball" if end.kind == "PIN" else ""
        if self.kind == J.FLAT:
            return "" if flat else "That is a round face"
        needs_round = {J.UNIVERSAL: n < 2, J.SCREW: n == 0, J.CYLINDRICAL: True, J.SLOT: n == 0}[self.kind]
        return "That is no round face" if needs_round and joint_sets.round_at(ob, polygon) < 0 else ""

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)        # nothing is made before the last click
        if asked:
            self._end(context)
            return hover.passed(asked)
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        # (two quick clicks close together come as one double click: the second one counts too)
        if event.type != "LEFTMOUSE" or event.value not in {"PRESS", "DOUBLE_CLICK"} or over_panel(context, event):
            return {"PASS_THROUGH"}
        k = J.KINDS[self.kind]
        ask = k.clicks[len(self._clicks)]
        res = hover.pick(context, event)
        if res is None or res[0].get(build.PROP_KIND) != "part":
            hover.prompt(context, f"Missed the model (or hit the floor). {ask}{ESC}")
            return {"RUNNING_MODAL"}
        wrong = self._wrong(res)
        if wrong:
            hover.prompt(context, f"{wrong}. {ask}{ESC}")
            return {"RUNNING_MODAL"}
        c = joint_sets.click(*res)
        self._clicks.append((c.ob.name, c.polygon, tuple(c.loc), tuple(c.normal)))
        if len(self._clicks) < len(k.clicks):
            hover.prompt(context, k.clicks[len(self._clicks)] + ESC)
            return {"RUNNING_MODAL"}
        self._end(context)
        return self._make(context)

    def _make(self, context):
        scene = context.scene
        obs = [scene.objects.get(n) for n, *_c in self._clicks]
        movers = [scene.objects.get(n) for n in self._movers.split(SEP) if n]
        if None in obs or None in movers:
            _say(context, self, "A part you clicked is not in the project any more: add it again", "ERROR")
            return {"CANCELLED"}
        clicks = [joint_sets.Click(ob, p, Vector(loc), Vector(n)) for ob, (_o, p, loc, n) in zip(obs, self._clicks)]
        try:
            got = joint_sets.make(scene, self.kind, clicks, movers)
        except RuntimeError as exc:
            _say(context, self, str(exc), "ERROR")
            return {"CANCELLED"}
        if self.kind in (J.BALL, J.CYLINDRICAL, J.FLAT, J.SLOT):
            joints.note_rests(scene, joints.find(scene, got["joints"][-1]))
        scene.fresing.bounds_valid = False
        _say(context, self, ". ".join([f"'{got['name']}' added", *got["notes"]]))
        _redraw(context)
        return {"FINISHED"}


def _asks(text: str) -> str:
    """'1 of 2: click the pin' -> 'click the pin'."""
    text = text.split(": ", 1)[1] if text[:1].isdigit() else text
    return text[:1].lower() + text[1:]


def _set_named(context, name: str):
    """The ready joint called ``name``, or ('') the picked one."""
    scene = context.scene
    s = scene.fresing
    if name:
        return joint_sets.find(scene, name)
    return joint_sets.of(scene, s.joints[s.joints_index]) if 0 <= s.joints_index < len(s.joints) else None


class FRESING_OT_joint_set_slider(bpy.types.Operator):
    """Picks this slider: its limits, Key, real speed and what it follows are shown below"""

    bl_idname = "fresing.joint_set_slider"
    bl_label = "Pick slider"
    bl_options = {"INTERNAL"}
    fr_client_view = "picks a row of the panel; nothing in the project moves"

    joint: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        s = context.scene.fresing
        i = s.joints.find(self.joint)
        if i < 0:
            return {"CANCELLED"}
        s.joints_index = i
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_joint_set_apart(bpy.types.Operator):
    """Makes this ready joint into the ordinary joints it is made of: each gets its own row in the list, with its axis,
    type and order free to change. Nothing moves. Only Undo puts them together again"""

    bl_idname = "fresing.joint_set_apart"
    bl_label = "Take apart"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _set_named(context, "") is not None

    def execute(self, context):
        st = _set_named(context, "")
        name, names = st.name, joint_sets.take_apart(context.scene, st)
        _say(context, self, f"'{name}' is {len(names)} joints by themselves now: " + ", ".join(f"'{n}'" for n in names))
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_screw_moves(bpy.types.Operator):
    """What moves when the screw is turned"""

    bl_idname = "fresing.screw_moves"
    bl_label = "What the screw moves"
    bl_options = {"REGISTER", "UNDO"}

    moves: EnumProperty(name="Moves", default=J.NUT_SLIDES, items=[
        (J.NUT_SLIDES, "Both", "The spindle turns in its bearings and the nut slides along it: a machine's spindle"),
        (J.SPINDLE_MOVES, "Spindle", "The nut stands still, the spindle turns through it: a jack, a clamp"),
        (J.NUT_MOVES, "Nut", "The spindle stands still, the nut turns along it: a nut on a stud")])

    @classmethod
    def description(cls, context, properties):
        return {J.NUT_SLIDES: "The spindle turns where it is and the nut slides along it: the drive of a machine axis",
                J.SPINDLE_MOVES: "The nut stands still and the spindle turns through it, in and out: a jack, a clamp",
                J.NUT_MOVES: "The spindle stands still and the nut turns along it: a nut on a stud"}[properties.moves]

    @classmethod
    def poll(cls, context):
        st = _set_named(context, "")
        return st is not None and st.kind.key == J.SCREW

    def execute(self, context):
        try:
            got = joint_sets.set_moves(context.scene, _set_named(context, ""), self.moves)
        except RuntimeError as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        if got.get("notes"):
            _say(context, self, ". ".join(got["notes"]), "WARNING")
        context.scene.fresing.bounds_valid = False
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_ball_turn(bpy.types.Operator):
    """Turns the ball with the mouse, any way and as far as you like: move the mouse left, right, up and down; hold Ctrl to
    roll it about the way you look, Shift to go slowly. Click to keep it, Esc or right-click to put it back"""

    bl_idname = "fresing.ball_turn"
    bl_label = "Turn by hand"
    bl_options = {"REGISTER", "UNDO"}
    fr_with_try = "a pose: where the model stands – Reset puts the tried values back"

    @classmethod
    def poll(cls, context):
        st = _set_named(context, "")
        return st is not None and st.kind.key == J.BALL and not any(j.follows for _r, j in st.sliders)

    def invoke(self, context, event):
        area = context.area
        if area is None or area.type != "VIEW_3D" or area.spaces.active.region_3d is None:
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        st = _set_named(context, "")
        self._set, self._was = st.name, joint_sets.ball_values(st)
        self._last, self._changed = (event.mouse_x, event.mouse_y), False
        self._way = Matrix(joint_sets.ball_way(st))
        hover.watch(self)
        context.window.cursor_modal_set("SCROLL_XY")
        context.workspace.status_text_set("Move the mouse to turn it.  Ctrl: roll.  Shift: slowly.  Click: keep it.  "
                                          "Esc / right-click: put it back")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)
        context.scene.fresing.bounds_valid = False

    def modal(self, context, event):
        asked = hover.undo_asked(self, event)
        st = joint_sets.find(context.scene, self._set) if asked != "done" else None
        if asked or st is None:
            self._end(context)
            return hover.passed(asked or "done", self._changed)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            for key, v in zip(("tilt1", "tilt2", "turn"), self._was):
                joints.set_value(st.by[key], v)
            self._end(context)
            _redraw(context)
            return {"CANCELLED"}
        if event.type == "LEFTMOUSE" and event.value in {"PRESS", "DOUBLE_CLICK"}:
            self._end(context)
            return {"FINISHED"} if self._changed else {"CANCELLED"}
        if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            dx, dy = event.mouse_x - self._last[0], event.mouse_y - self._last[1]
            self._last = (event.mouse_x, event.mouse_y)
            if dx or dy:
                self._turn(context, st, dx, dy, event.ctrl, event.shift)
        return {"RUNNING_MODAL"} if event.type != "MIDDLEMOUSE" and not event.type.startswith("WHEEL") else {"PASS_THROUGH"}

    def _turn(self, context, st, dx, dy, roll: bool, slow: bool) -> None:
        view = context.area.spaces.active.region_3d.view_rotation
        k = math.radians(0.05 if slow else 0.4)
        if roll:
            q = Quaternion(view @ Vector((0.0, 0.0, 1.0)), -dx * k)
        else:
            q = Quaternion(view @ Vector((0.0, 1.0, 0.0)), dx * k) @ Quaternion(view @ Vector((1.0, 0.0, 0.0)), -dy * k)
        want = q.to_matrix() @ self._way
        if joint_sets.ball_to(st, want):
            self._way = want                         # (a limit holds: go on from where it stands, not from beyond it)
        else:
            self._way = Matrix(joint_sets.ball_way(st))
        self._changed = True
        _redraw(context)


CLASSES = (FRESING_OT_joint_set_add, FRESING_OT_joint_set_slider, FRESING_OT_joint_set_apart, FRESING_OT_screw_moves,
           FRESING_OT_ball_turn)
