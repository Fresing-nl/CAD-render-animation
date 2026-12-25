"""Buttons of 4 Motion > Carries material (task 0898b): click a bed or a bucket, see the inside that was found, take it; what shuts
it, take one off, fill again. The work is in ``carried.py``."""

from __future__ import annotations

import uuid
from types import SimpleNamespace

import bpy
import numpy as np

from . import carried, soil
from .carried_settings import ID_OF
from .ops_soil import FRESING_OT_soil_group, pickable, picked

_TRY: dict = {}                    # scene.session_uid -> the part that was looked at and is not taken yet (this session only)
_DRAW: dict = {}


# ---------------------------------------------------------------------------------------------------- without a button

def choices(scene, ob, what=None) -> SimpleNamespace:
    """A part's choices as they are guessed: what it is, what shuts it, what usually lies in it."""
    got = carried.marked(scene, ob)
    d = carried.CM.read(got[1]) if got is not None else None
    what = d["kind"] if d is not None else what or carried.guess(scene, ob)
    usual = d["usual"] if d is not None else carried.CM.KINDS[what][1]
    c = SimpleNamespace(part=ob, uid=uuid.uuid4().hex[:8], what=what, kind=ID_OF.get(usual, "WET_SAND"),
                           full=0.0 if what in ("BUCKET", "GRAB") else 100.0, digs=False, gate=None, opens="AUTO", turns="PLUS")
    if d is None and what in ("BED", "HOPPER", "TANK"):
        most = 1.1 * look(scene, c).level
        for flap in carried.flaps_of(scene, ob)[:4]:
            c.gate = flap
            got = look(scene, c)
            if not got.said and got.level > most:
                return c
        c.gate = None
    return c


def look(scene, c) -> SimpleNamespace:
    """What was found for these choices: m3 up to the edge and heaped, its shape to draw – or the words why there is none."""
    out = SimpleNamespace(choices=c, level=0.0, heaped=0.0, said="", drawn=None)
    try:
        b = carried.body(scene, c, 0)
    except ValueError as exc:
        out.said = str(exc)
        return out
    out.level, out.heaped = b.shape.level, b.shape.heaped
    out.name = b.name
    return out


def inside(scene, c):
    """(points in the world, triangles) of a container filled to the brim, where it stands now."""
    b = carried.body(scene, c, 0)
    k = carried.K.Container(b.shape, "Wet sand", 1.0, None, b.gates, (), b.drum)
    M = np.array(soil._world(b.mover.top), np.float64)
    M[:3, :3] /= b.mover.size
    k._go(M @ b.on, 0.0)
    k._look(k._seen()[0])
    k.lay(k.holds / k.kind.swell)
    got = k.surface(closed=True)
    if got is None:
        return None
    p, f, _h = got
    p = p @ k.place[:3, :3].T + k.place[:3, 3]
    return p, np.concatenate([f[:, (0, 1, 2)], f[:, (0, 2, 3)]])


def add(scene, ob, **more):
    """``ob`` carries material from now on (``more``: choices other than those guessed). Returns its row; raises ``ValueError``
    in plain words when nothing would stay in it."""
    old = carried.row_of(scene, ob)
    if old is not None:
        return old
    c = choices(scene, ob, more.get("what"))
    for k, v in more.items():
        setattr(c, k, v)
    got = look(scene, c)
    if got.said:
        raise ValueError(got.said)
    return put(scene, c)


def put(scene, c):
    s = carried.settings(scene)
    first = not len(s.parts)
    it = s.parts.add()
    for k in ("uid", "part", "what", "gate", "opens", "turns", "kind"):
        setattr(it, k, getattr(c, k))
    it["full"] = float(c.full)
    it.name = soil.shown_name(c.part)
    s["parts_index"] = len(s.parts) - 1
    if first:
        from .carried_alone import measured_level
        s["level"] = measured_level(scene)
    if c.digs:
        it.digs = True                                         # (its part is ticked in the live ground too)
    carried.changed(scene)
    return it


def take_off(scene, index: int) -> None:
    from . import carried_draw
    s = carried.settings(scene)
    s.parts.remove(index)
    s["parts_index"] = max(0, min(int(s.parts_index), len(s.parts) - 1))
    carried_draw.tidy(scene, {it.uid for it in s.parts})
    carried.changed(scene)


# ---------------------------------------------------------------------------------------------------- the look before it is taken

def trying(scene):
    got = _TRY.get(scene.session_uid)
    if got is not None and not soil.alive(scene, got.choices.part):
        _TRY.pop(scene.session_uid)
        return None
    return got


def stop_trying(scene) -> None:
    _TRY.pop(scene.session_uid, None)
    if not _TRY and _DRAW.get("handle") is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW.pop("handle"), "WINDOW")
    soil.redraw()


def try_on(scene, c) -> SimpleNamespace:
    got = look(scene, c)
    if not got.said:
        try:
            got.drawn = inside(scene, c)
        except ValueError as exc:
            got.said = str(exc)
    _TRY[scene.session_uid] = got
    if _DRAW.get("handle") is None and not bpy.app.background:
        _DRAW["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
    soil.redraw()
    return got


def _draw() -> None:
    """The inside that was found, see-through over the model."""
    scene = bpy.context.scene
    got = _TRY.get(scene.session_uid)
    if got is None or got.drawn is None:
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    p, t = got.drawn
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    batch = batch_for_shader(shader, "TRIS", {"pos": np.ascontiguousarray(p, np.float32)}, indices=np.ascontiguousarray(t, np.int32))
    shader.bind()
    gpu.state.blend_set("ALPHA")
    from ..core import ui_colours as U
    from . import ui_colours
    ground = ui_colours.ground()
    for depth, much in (("GREATER", 0.10), ("LESS_EQUAL", 0.42)):
        gpu.state.depth_test_set(depth)
        shader.uniform_float("color", (*U.pick(ground, (0.55, 0.85, 0.10), (0.35, 0.62, 0.02))[:3], much))
        batch.draw(shader)
    gpu.state.depth_test_set("NONE")
    gpu.state.blend_set("NONE")


def _forget(_dummy=None) -> None:
    _TRY.clear()


# ---------------------------------------------------------------------------------------------------- the buttons

def _start(op, scene, ob):
    if carried.row_of(scene, ob) is not None:
        op.report({"INFO"}, f"{soil.shown_name(ob)} is in the list already")
        return {"CANCELLED"}
    c = choices(scene, ob)
    if carried.marked(scene, ob) is not None:                  # one of the app's own: it knows its inside
        stop_trying(scene)
        try:
            add(scene, ob)
        except ValueError as exc:
            op.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        op.report({"INFO"}, f"{soil.shown_name(ob)} carries material")
        return {"FINISHED"}
    got = try_on(scene, c)
    if got.said:
        op.report({"WARNING"}, got.said)
    return {"FINISHED"}


class FRESING_OT_carry_part(bpy.types.Operator):
    """Looks for the inside of the part you clicked: a bed, a bucket, a hopper, a drum or a tank. What was found is shown in the view, then you take it with Use it"""
    bl_idname = "fresing.carry_part"
    bl_label = "Carries material"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        if len(picked(context)) == 1:
            return True
        cls.poll_message_set("Click one part in the view first")
        return False

    def execute(self, context):
        return _start(self, context.scene, picked(context)[0])


class FRESING_OT_carry_group(bpy.types.Operator):
    """Looks for the inside of the whole sub-assembly the selected part belongs to: for a bed whose floor and walls are parts of their own"""
    bl_idname = "fresing.carry_group"
    bl_label = "Its whole sub-assembly"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return context.object is not None and FRESING_OT_soil_group.above(context.object) is not None

    def execute(self, context):
        return _start(self, context.scene, FRESING_OT_soil_group.above(context.object))


class FRESING_OT_carry_take(bpy.types.Operator):
    """Takes the inside shown in the view: the part carries material from now on"""
    bl_idname = "fresing.carry_take"
    bl_label = "Use it"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        got = trying(context.scene)
        return got is not None and not got.said

    def execute(self, context):
        scene = context.scene
        got = trying(scene)
        put(scene, got.choices)
        stop_trying(scene)
        self.report({"INFO"}, f"{soil.shown_name(got.choices.part)} carries up to {carried.m3(got.heaped)}")
        return {"FINISHED"}


class FRESING_OT_carry_cancel(bpy.types.Operator):
    """Leaves the part as it was"""
    bl_idname = "fresing.carry_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return trying(context.scene) is not None

    def execute(self, context):
        stop_trying(context.scene)
        return {"FINISHED"}


class FRESING_OT_carry_kind(bpy.types.Operator):
    """Looks at the part again as another kind of container"""
    bl_idname = "fresing.carry_kind"
    bl_label = "It is a"
    bl_options = {"INTERNAL"}
    what: bpy.props.EnumProperty(name="It is a", items=[(k, v[0], "") for k, v in carried.CM.KINDS.items()],
                                 description="What the part is")

    @classmethod
    def poll(cls, context):
        return trying(context.scene) is not None

    def execute(self, context):
        got = trying(context.scene)
        try_on(context.scene, choices(context.scene, got.choices.part, self.what))
        return {"FINISHED"}


class FRESING_OT_carry_gate(bpy.types.Operator):
    """The part you clicked in the view shuts the opening of the container picked in the list: a tailgate, a slide, a flap. When its joint opens it, the material runs out. Click this again to take it off"""
    bl_idname = "fresing.carry_gate"
    bl_label = "The clicked part shuts it"
    bl_options = {"UNDO", "INTERNAL"}

    @staticmethod
    def of(scene):
        """What it is for: the part that is looked at, else the picked row."""
        got = trying(scene)
        if got is not None:
            return got.choices
        s = carried.settings(scene)
        return s.parts[s.parts_index] if s is not None and 0 <= s.parts_index < len(s.parts) else None

    @classmethod
    def poll(cls, context):
        it = cls.of(context.scene)
        if it is None:
            return False
        if it.gate is not None:
            return True
        ob = context.object
        if ob is None or not ob.select_get() or not pickable(context.scene, ob) or ob == it.part:
            cls.poll_message_set("Click the flap in the view first")
            return False
        return True

    def execute(self, context):
        scene = context.scene
        it = self.of(scene)
        if trying(scene) is not None:
            it.gate = context.object if it.gate is None else None
            try_on(scene, it)
            return {"FINISHED"}
        if it.gate is not None:
            it.gate = None
        else:
            got = picked(context)
            ob = got[0] if len(got) == 1 else context.object
            c = SimpleNamespace(**{k: getattr(it, k) for k in ("part", "uid", "what", "kind", "full", "digs", "opens", "turns")}, gate=ob)
            said = look(scene, c).said
            if said:
                self.report({"WARNING"}, said)
                return {"CANCELLED"}
            it.gate = ob
        carried.changed(scene)
        return {"FINISHED"}


class FRESING_OT_carry_remove(bpy.types.Operator):
    """Takes the picked part out of the list: it carries nothing any more. The part itself stays"""
    bl_idname = "fresing.carry_remove"
    bl_label = "Remove"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        s = carried.settings(context.scene)
        return s is not None and 0 <= s.parts_index < len(s.parts)

    def execute(self, context):
        take_off(context.scene, carried.settings(context.scene).parts_index)
        return {"FINISHED"}


class FRESING_OT_carry_level(bpy.types.Operator):
    """Measures where the machine stands now: material lands at that height"""
    bl_idname = "fresing.carry_level"
    bl_label = "Under the machine"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        from .carried_alone import measured_level
        carried.settings(context.scene)["level"] = measured_level(context.scene)
        carried.changed(context.scene)
        return {"FINISHED"}


class FRESING_OT_carry_again(bpy.types.Operator):
    """Fills every part again as set in the list, and takes away the heaps that fell on the floor"""
    bl_idname = "fresing.carry_again"
    bl_label = "Fill again"
    bl_options = {"UNDO", "INTERNAL"}            # (the scene's number for this moment: Ctrl+Z gives back what was there)

    def execute(self, context):
        run = soil.run_of(context.scene, new=False)
        if run is None or not isinstance(run.sim, carried.Both) or run.film is not None:
            return {"CANCELLED"}
        run.refill(context.scene)
        soil.changed(context.scene)
        return {"FINISHED"}


CLASSES = (FRESING_OT_carry_part, FRESING_OT_carry_group, FRESING_OT_carry_take, FRESING_OT_carry_cancel, FRESING_OT_carry_kind,
           FRESING_OT_carry_gate, FRESING_OT_carry_remove, FRESING_OT_carry_level, FRESING_OT_carry_again)
