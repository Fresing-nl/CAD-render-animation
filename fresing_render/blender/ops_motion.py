"""Operators for phase 2: model update report, joints, poses, exploded views,
visibility sets, saved scenes, animation and the render queue."""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, EnumProperty, FloatProperty, StringProperty
from mathutils import Vector

from ..core import queue_words
from ..core.words import plural
from . import animation, build, files, hover, joints, logic, props, queue, states, steps

# =============================================================================
# helpers
# =============================================================================


def _redraw(context) -> None:
    for area in getattr(context.screen, "areas", []) if context.screen else []:
        area.tag_redraw()


def selected_movers(context) -> list:
    """Selected subassemblies/parts, reduced to the top-most ones (a selected subassembly
    selects all its parts too)."""
    sel = [ob for ob in context.selected_objects if ob.get(build.PROP_KIND) in build.MODEL_KINDS]
    names = {ob.name for ob in sel}
    out = []
    for ob in sel:
        p = build.logical_parent(ob)
        inside = False
        while p is not None:
            if p.name in names:
                inside = True
                break
            p = build.logical_parent(p)
        if not inside:
            out.append(ob)
    return out


SEP = "\x1f"          # between object names passed to the pick tool (names may contain commas)


def _drives_mechanism(context, op, j, what: str) -> bool:
    """True (and a warning) when ``j`` drives a mechanism: its axis, direction and type belong to the mechanism."""
    from . import linkages
    m = linkages.drives(context.scene, j) if j is not None else None
    if m is None:
        return False
    op.report({"WARNING"}, f"'{j.name}' drives mechanism '{m.name}': {what} it there (4 Motion > Mechanisms), "
                           "or remove the mechanism first")
    return True


def _active_joint(context):
    """The joint the panel shows (of a ready joint: one of its sliders, task 0857c)."""
    from . import joint_sets
    return joint_sets.picked(context.scene)


def _in_a_set(context, op, j, what: str) -> bool:
    """Task 0857c: True (and a warning) when ``j``'s axis, type or order belong to a ready joint."""
    from . import joint_sets
    why = joint_sets.why_not(context.scene, j, what) if j is not None else ""
    if why:
        context.scene.fresing.last_message = why
        op.report({"WARNING"}, why)
    return bool(why)


def _valid_joint(context) -> bool:
    j = _active_joint(context)
    return j is not None and joints.is_valid(j)


def _target_subassembly(context):
    """Active row of the structure list, else the active selection's subassembly, else the model."""
    s = context.scene.fresing
    ob = context.active_object
    if ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS and ob.select_get():
        return logic.pick_target(context.scene, ob)        # the app's one pick rule (task 0553a)
    if 0 <= s.tree_index < len(s.tree) and s.tree[s.tree_index].obj is not None:
        return s.tree[s.tree_index].obj
    roots = build.model_roots(context.scene)
    return logic.top_level(roots[0]) if roots else None


def _has_model(context) -> bool:
    return context.scene.fresing.model_count > 0


def _open_path(path: str) -> None:
    files.open_path(path)


# =============================================================================
# model update report
# =============================================================================


class FRESING_OT_report_select_new(bpy.types.Operator):
    """Select the parts that are new in this revision"""

    bl_idname = "fresing.report_select_new"
    fr_with_try = "looks or selects only – nothing of the project changes"  # task 0777
    bl_label = "Select new parts"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        uids = {line.uid for line in context.scene.fresing.report_new}
        for ob in context.selected_objects:
            ob.select_set(False)
        n = 0
        for ob in build.iter_parts(context.scene):
            if ob.get(build.PROP_UID) in uids and ob.visible_get():
                ob.select_set(True)
                n += 1
        self.report({"INFO"}, f"{n} new parts selected")
        return {"FINISHED"}


class FRESING_OT_report_clear(bpy.types.Operator):
    """Closes this model update report. The model and your work do not change"""

    bl_idname = "fresing.report_clear"
    fr_client_view = "clears the import's report text"
    bl_label = "Close report"
    reopen: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        return ("Shows the last model update and the motion to check" if properties.reopen else
                "Hides this report. Open it again under Import")

    def execute(self, context):
        s = context.scene.fresing
        from . import update_motion
        s.report_title = update_motion.report(context.scene).get("title", "") if self.reopen else ""
        return {"FINISHED"}


# =============================================================================
# joints
# =============================================================================

AXIS_ITEMS = [("PICK", "Pick on the model", "Click a hole, shaft or flat face"),
              ("X", "X axis", ""), ("Y", "Y axis", ""), ("Z", "Z axis (up)", "")]
KIND_ITEMS = [("ROTATE", "Rotate", ""), ("SLIDE", "Slide", "")]


def _centre_of(objs) -> Vector:
    tree = None
    parts = []
    for ob in objs:
        if ob.get(build.PROP_KIND) == "part":
            parts.append(ob)
        else:
            if tree is None:
                tree = logic.Tree()
            parts += [d for d in tree.descendants(ob) if d.get(build.PROP_KIND) == "part"]
    mn, mx = build.world_bounds(parts)
    return Vector(((mn + mx) / 2).tolist())


def _axis_vector(key: str) -> Vector:
    return Vector({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[key])


class FRESING_OT_joint_add(bpy.types.Operator):
    """Make the selected subassemblies move: rotate about or slide along an axis"""

    bl_idname = "fresing.joint_add"
    bl_label = "Add joint"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Type", items=KIND_ITEMS, default="ROTATE")
    axis: EnumProperty(name="Axis", items=AXIS_ITEMS, default="PICK")
    origin: EnumProperty(name="Through", default="CENTER", items=[
        ("CENTER", "Centre of the moving parts", ""), ("CURSOR", "3D cursor", "")])

    @classmethod
    def poll(cls, context):
        return _has_model(context)

    def invoke(self, context, event):
        movers = selected_movers(context)
        if not movers:
            self.report({"WARNING"}, "First click the subassembly (or subassemblies) that should move")
            return {"CANCELLED"}
        _below, reason = joints.stack_info(context.scene, movers)
        if reason:
            self.report({"WARNING"}, reason)
            return {"CANCELLED"}
        if self.axis == "PICK":
            names = SEP.join(ob.name for ob in movers)
            bpy.ops.fresing.joint_pick_axis("INVOKE_DEFAULT", mode="NEW", kind=self.kind, movers=names)
            return {"CANCELLED"}             # the pick tool finishes the job (and the undo step)
        return self.execute(context)

    def execute(self, context):
        movers = selected_movers(context)
        if not movers:
            self.report({"WARNING"}, "First click the subassembly that should move")
            return {"CANCELLED"}
        axis = "Z" if self.axis == "PICK" else self.axis
        origin = context.scene.cursor.location.copy() if self.origin == "CURSOR" else _centre_of(movers)
        try:
            j = joints.create(context.scene, self.kind, movers, origin, _axis_vector(axis))
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        joints.note_rests(context.scene, j)              # task 0558: parts that rest on another joint's parts
        self.report({"INFO"}, f"Joint '{j.name}' added")
        return {"FINISHED"}


def _inside(r, event) -> bool:
    return r.x <= event.mouse_x < r.x + r.width and r.y <= event.mouse_y < r.y + r.height


def over_panel(context, event) -> bool:
    """True when the mouse is over the side panel, header or toolbar (they overlap the 3D view)."""
    area = context.area
    if area is None:
        return False
    return any(r.type in ("UI", "HEADER", "TOOLS", "TOOL_HEADER", "ASSET_SHELF", "ASSET_SHELF_HEADER")
               and r.width > 1 and r.height > 1 and _inside(r, event) for r in area.regions)


def _raycast(context, event, copies: bool = False):
    """Ray-cast from the mouse into the scene. Returns (object, polygon, location, normal) or None. ``copies`` (task
    0798): a pattern's light copy is answered as its empty – else as nothing (it has no parts to work on)."""
    from bpy_extras import view3d_utils
    area = context.area
    if area is None or area.type != "VIEW_3D":
        return None
    region = next((r for r in area.regions if r.type == "WINDOW" and _inside(r, event)), None)
    if region is None:
        return None
    rv3d = region.data
    coord = (event.mouse_x - region.x, event.mouse_y - region.y)
    origin = view3d_utils.region_2d_to_origin_3d(region, rv3d, coord)
    direction = view3d_utils.region_2d_to_vector_3d(region, rv3d, coord)
    depsgraph = context.evaluated_depsgraph_get()
    from . import pattern
    hit, loc, normal, index, ob, _matrix = pattern.cast(context.scene, depsgraph, origin, direction)
    if not hit or ob is None or (ob.get(pattern.TAG) and not copies):
        return None
    ob = getattr(ob, "original", ob)
    return ob, index, loc, normal


class FRESING_OT_joint_pick_axis(bpy.types.Operator):
    """Click a hole, shaft or face on the model to set the joint axis"""

    bl_idname = "fresing.joint_pick_axis"
    bl_label = "Pick joint axis"
    bl_options = {"REGISTER", "UNDO"}

    for_joint: StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    mode: EnumProperty(items=[("NEW", "New", ""), ("EDIT", "Edit", "")], default="EDIT", options={"SKIP_SAVE"})
    kind: EnumProperty(items=KIND_ITEMS, default="ROTATE", options={"SKIP_SAVE"})
    movers: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        if properties.mode == "EDIT":
            return ("Gives this joint a new axis: click a hole or shaft, including its flat end (axis through its centre) or a flat face "
                    "(axis at right angles to it). Esc cancels")
        if properties.kind == "SLIDE":
            return ("Adds a joint that slides the selected subassembly. Then click a hole, shaft or flat face that "
                    "points the way it slides. Esc cancels")
        return ("Adds a joint that turns the selected subassembly. Then click its pivot on the model: a hole or "
                "shaft (also its flat end), or another flat face. Esc cancels")

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        if self.for_joint:
            s = context.scene.fresing
            index = s.joints.find(self.for_joint)
            if index < 0:
                self.report({"WARNING"}, "That joint is gone. Choose another in 4 Motion")
                return {"CANCELLED"}
            s.joints_index = index
        if self.mode == "EDIT" and not _valid_joint(context):
            self.report({"WARNING"}, "This joint is broken (its arrow was deleted): remove it and add it again")
            return {"CANCELLED"}
        if self.mode == "EDIT" and (_drives_mechanism(context, self, _active_joint(context), "change")
                                    or _in_a_set(context, self, _active_joint(context), "change its axis")):
            return {"CANCELLED"}
        if self.mode == "NEW" and not self.movers:
            movers = selected_movers(context)
            if not movers:
                self.report({"WARNING"}, "First click the subassembly (or subassemblies) that should move")
                return {"CANCELLED"}
            self.movers = SEP.join(ob.name for ob in movers)
        if self.mode == "NEW":
            movers = [bpy.data.objects.get(n) for n in self.movers.split(SEP) if n]
            _below, reason = joints.stack_info(context.scene, [m for m in movers if m])
            if reason:                               # say so before the click on the pivot, not after
                self.report({"WARNING"}, reason)
                return {"CANCELLED"}
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, "Click a hole or shaft, including its flat end (axis through its centre) or a flat face (axis at right "
                                   "angles to it).  Esc / right-click: cancel.  Middle mouse / scroll: move the view")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()
        context.workspace.status_text_set(None)

    def modal(self, context, event):
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"CANCELLED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event)
        if res is None:
            hover.prompt(context, "Missed the model (or hit the floor): click a part. Esc: cancel")
            return {"RUNNING_MODAL"}           # keep waiting
        ob, index, loc, normal = res
        origin, direction, desc = joints.axis_from_hit(ob, index, loc, normal)
        self._end(context)
        scene = context.scene
        try:
            if self.mode == "NEW":
                movers = [bpy.data.objects.get(n) for n in self.movers.split(SEP) if n]
                j = joints.create(scene, self.kind, [m for m in movers if m], origin, direction, ref=ob)
                msg = f"Joint '{j.name}' added on a {desc}"
                joints.note_rests(scene, j)              # task 0558: parts that rest on another joint's parts
            else:
                j = _active_joint(context)
                name = j.name
                joints.set_axis(scene, j, origin, direction, ref=ob)     # (may change the joint list)
                msg = f"Axis of '{name}' set on a {desc}"
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_joint_sits_on(bpy.types.Operator):
    """Makes this joint sit on the part it rests on, so it moves along with it (the trolley rides the boom up): the
    same as picking that part in the joint's Sits on field"""

    bl_idname = "fresing.joint_sits_on"
    bl_label = "Sits on"
    bl_options = {"REGISTER", "UNDO"}

    joint: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    onto: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return (f"'{properties.joint}' sits on '{properties.onto}' from now on and moves along with it – the same as "
                "picking it in the joint's Sits on field")

    def execute(self, context):
        scene = context.scene
        j = scene.fresing.joints.get(self.joint)
        onto = bpy.data.objects.get(self.onto)
        if j is None or onto is None:
            self.report({"WARNING"}, "That joint or part is no longer in the project")
            return {"CANCELLED"}
        try:
            joints.set_base(scene, j, onto)               # (may change the joint list)
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        name = onto.get(build.PROP_NAME, onto.name)
        msg = f"'{self.joint}' sits on {name} now and moves along with it"
        scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class FRESING_OT_joint_plus_way(bpy.types.Operator):
    """Which way a positive value moves this joint (up, down, left seen from above …). To swap it, turn the axis round
    with the ⇆ button beside Axis in its Set-up fold"""

    bl_idname = "fresing.joint_plus_way"
    bl_label = "Which way + is"
    bl_options = {"INTERNAL"}

    why: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        return properties.why or cls.__doc__.replace("\n    ", " ")

    def execute(self, context):
        self.report({"INFO"}, self.why or "A positive value moves the joint the way the note says")
        return {"FINISHED"}


class FRESING_OT_joint_remove(bpy.types.Operator):
    """Remove the joint. Its parts go back to the joint it rode on, or to their CAD position;
    joints riding on it move down"""

    bl_idname = "fresing.joint_remove"
    bl_label = "Remove joint"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _active_joint(context) is not None

    def execute(self, context):
        scene = context.scene
        j = _active_joint(context)
        if _drives_mechanism(context, self, j, "remove"):
            return {"CANCELLED"}
        from . import joint_sets
        st = joint_sets.of(scene, j)
        if st is not None:                                    # task 0857c: the whole ready joint
            return self._remove_set(context, st)
        name = j.name
        below = joints.rides_on(scene, j)
        below = below.name if below is not None else ""      # names only: removing shifts the list items
        above = [r.name for r in joints.riders(scene, j)]
        freed = joints.remove(scene, j)
        msgs = []
        if above:
            onto = f"'{below}'" if below else "what it sat on"
            listed = ", ".join("'" + a + "'" for a in above)
            msgs.append(f"{listed} now ride{'s' if len(above) == 1 else ''} on {onto}")
        if freed:
            listed = ", ".join("'" + a + "'" for a in freed)
            msgs.append(f"{listed} followed it and now move{'s' if len(freed) == 1 else ''} by "
                        f"{'itself' if len(freed) == 1 else 'themselves'}")
        if msgs:
            msg = f"Joint '{name}' removed; " + "; ".join(msgs)
            scene.fresing.last_message = msg
            self.report({"INFO"}, msg)
        return {"FINISHED"}


    def _remove_set(self, context, st):
        from . import joint_sets
        scene = context.scene
        for x in st.joints:
            if _drives_mechanism(context, self, x, "remove"):
                return {"CANCELLED"}
        name, own = st.name, set(st.names)
        above = [r.name for x in st.joints for r in joints.riders(scene, x) if r.name not in own]
        freed = [n for n in joint_sets.remove(scene, st) if n not in own]
        msg = f"'{name}' removed, with the {len(own)} joints it was made of"
        if above:
            msg += "; " + ", ".join(f"'{a}'" for a in above) + " now sit" + ("s" if len(above) == 1 else "") + " on what it sat on"
        if freed:
            msg += "; " + ", ".join(f"'{a}'" for a in freed) + " followed it and now move" + (
                "s by itself" if len(freed) == 1 else " by themselves")
        scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class FRESING_OT_joint_swap(bpy.types.Operator):
    """Swap the order of this joint and the one it rides on: the other one then rides on this one.
    With two slides nothing changes; with a rotation it does (turn then slide, or slide then turn)"""

    bl_idname = "fresing.joint_swap"
    bl_label = "Swap order"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _valid_joint(context) and joints.rides_on(context.scene, _active_joint(context)) is not None

    @classmethod
    def description(cls, context, properties):
        j = _active_joint(context)
        reason = joints.swap_check(context.scene, j) if j is not None and joints.is_valid(j) else ""
        return reason or " ".join(cls.__doc__.split())

    def execute(self, context):
        scene = context.scene
        j = _active_joint(context)
        name, below = j.name, joints.rides_on(scene, j).name
        try:
            joints.swap(scene, j)
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        msg = f"'{below}' now rides on '{name}'"
        scene.fresing.last_message = msg
        scene.fresing.bounds_valid = False
        self.report({"INFO"}, msg)
        return {"FINISHED"}


class FRESING_OT_joint_flip(bpy.types.Operator):
    """Reverse the direction of the joint (positive values turn / slide the other way)"""

    bl_idname = "fresing.joint_flip"
    bl_label = "Flip direction"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _valid_joint(context)

    def execute(self, context):
        if _drives_mechanism(context, self, _active_joint(context), "change") or \
                _in_a_set(context, self, _active_joint(context), "turn its axis round"):
            return {"CANCELLED"}
        joints.flip(context.scene, _active_joint(context))
        return {"FINISHED"}


class FRESING_OT_joint_axis_preset(bpy.types.Operator):
    """Point the joint axis along X, Y or Z (keeps the axis point)"""

    bl_idname = "fresing.joint_axis_preset"
    bl_label = "Axis direction"
    bl_options = {"REGISTER", "UNDO"}

    axis: EnumProperty(items=[("X", "X", ""), ("Y", "Y", ""), ("Z", "Z", "")], default="Z")

    @classmethod
    def poll(cls, context):
        return _valid_joint(context)

    def execute(self, context):
        j = _active_joint(context)
        if _drives_mechanism(context, self, j, "change") or _in_a_set(context, self, j, "change its axis"):
            return {"CANCELLED"}
        o, _d = joints.axis_world(j)
        joints.set_axis(context.scene, j, o, _axis_vector(self.axis), ref=None)
        return {"FINISHED"}


class FRESING_OT_joint_kind(bpy.types.Operator):
    """Switch between rotating and sliding"""

    bl_idname = "fresing.joint_kind"
    bl_label = "Joint type"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(items=KIND_ITEMS)

    @classmethod
    def description(cls, context, properties):
        if properties.kind == "SLIDE":
            return "Makes this joint slide along its axis (the arrow). It goes back to its CAD position first"
        return "Makes this joint turn about its axis (the arrow). It goes back to its CAD position first"

    @classmethod
    def poll(cls, context):
        return _valid_joint(context)

    def execute(self, context):
        if _drives_mechanism(context, self, _active_joint(context), "change") or \
                _in_a_set(context, self, _active_joint(context), "change its type"):
            return {"CANCELLED"}
        joints.set_kind(context.scene, _active_joint(context), self.kind)
        return {"FINISHED"}


class FRESING_OT_joint_members(bpy.types.Operator):
    """Add the selected subassemblies to the joint, or take them out"""

    bl_idname = "fresing.joint_members"
    bl_label = "Moving parts"
    bl_options = {"REGISTER", "UNDO"}

    action: EnumProperty(items=[("ADD", "Add selected", ""), ("REMOVE", "Remove selected", ""),
                                ("SELECT", "Select", "")], default="ADD")
    joint: StringProperty(options={"SKIP_SAVE", "HIDDEN"})          # task 0857c: one of a ready joint's; '' = the picked one

    @classmethod
    def description(cls, context, properties):
        return {
            "ADD": "Adds the selected parts or subassemblies to what this joint moves. Click them in the view first",
            "REMOVE": "Takes the selected parts or subassemblies out of what this joint moves; they go back to "
                      "their place",
            "SELECT": "Selects everything this joint moves, so you can see it in the view",
        }.get(properties.action, "")

    @classmethod
    def poll(cls, context):
        return _valid_joint(context)

    def execute(self, context):
        from . import joint_sets
        scene = context.scene
        j = joint_sets.holder(scene, scene.fresing.joints.get(self.joint) or _active_joint(context))
        if self.action == "SELECT":
            for ob in context.selected_objects:
                ob.select_set(False)
            tree = logic.Tree(scene)
            for m in joints.moved_objects(scene, j):          # also what rides on it in a stack
                for d in [m] + tree.descendants(m):
                    if d.visible_get() and not d.hide_select:
                        d.select_set(True)
            return {"FINISHED"}
        if self.action in ("ADD", "REMOVE") and _drives_mechanism(context, self, j, "it moves one link only: change"):
            return {"CANCELLED"}
        movers = selected_movers(context)
        try:
            if self.action == "ADD":
                n = joints.add_members(scene, j, movers)
            else:
                # parts that ride on this joint through a joint on top are removed there, not here
                via = [(ob, joints.joint_of_object(scene, ob)) for ob in movers if ob not in joints.members(j)]
                via = [(ob, o) for ob, o in via if o is not None and o.name in
                       {r.name for r in joints.all_riders(scene, j)}]
                n = joints.remove_members(scene, j, movers)
                if n == 0 and via:
                    ob, o = via[0]
                    msg = (f"'{ob.get(build.PROP_NAME, ob.name)}' moves with '{o.name}' (on top of this joint): "
                           f"select '{o.name}' in the list and remove it there")
                    scene.fresing.last_message = msg
                    self.report({"WARNING"}, msg)
                    return {"CANCELLED"}
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        done = "added" if self.action == "ADD" else "removed"
        self.report({"INFO"}, f"{plural(n, 'subassembly', 'subassemblies')} {done}")
        return {"FINISHED"}


class FRESING_OT_joint_value(bpy.types.Operator):
    """Set the joint to a value (0 = CAD position)"""

    bl_idname = "fresing.joint_value"
    fr_with_try = "a pose: where the model stands – Reset puts the tried values back"  # task 0777
    bl_label = "Joint to value"
    bl_options = {"REGISTER", "UNDO"}

    target: EnumProperty(items=[("ZERO", "0", ""), ("MIN", "Min", ""), ("MAX", "Max", "")], default="ZERO")

    @classmethod
    def poll(cls, context):
        from . import loops
        return _valid_joint(context) and not _active_joint(context).follows and not loops.is_worked(_active_joint(context))

    @classmethod
    def description(cls, context, properties):
        return {
            "ZERO": "Puts the joint back at 0: the position it has in the CAD file",
            "MIN": "Moves the joint to its lowest limit (switch Limits on below to set it)",
            "MAX": "Moves the joint to its highest limit (switch Limits on below to set it)",
        }.get(properties.target, "")

    def execute(self, context):
        j = _active_joint(context)
        lo, hi = joints.limits(j)
        joints.set_value(j, {"ZERO": 0.0, "MIN": lo, "MAX": hi}[self.target])
        context.scene.fresing.bounds_valid = False
        return {"FINISHED"}


class FRESING_OT_joint_follow(bpy.types.Operator):
    """Choose whether this joint moves by itself or follows another joint"""

    bl_idname = "fresing.joint_follow"
    bl_label = "How the joint moves"
    bl_options = {"REGISTER", "UNDO"}

    mode: EnumProperty(items=[("FREE", "Moves by itself", ""), ("FOLLOW", "Follows a joint", "")], default="FREE")

    @classmethod
    def poll(cls, context):
        return _valid_joint(context)

    @classmethod
    def description(cls, context, properties):
        if properties.mode == "FOLLOW":
            return ("Makes this joint follow another joint: when that one moves, this one moves with it (gears, "
                    "telescope sections, gripper jaws, spindles, wheels). Then pick the joint and the ratio below")
        return ("This joint moves by itself: by hand, in poses and in animation steps. It stops following and "
                "stays where it is")

    def execute(self, context):
        scene = context.scene
        j = _active_joint(context)
        if self.mode == "FREE":
            if j.follows:
                name = j.name
                joints.set_follows(scene, j, "")       # (may change the joint list)
                joints.find(scene, name)["_follow_error"] = ""
            return {"FINISHED"}
        if j.follows:
            return {"FINISHED"}
        name = j.name
        ok = [x.name for x in scene.fresing.joints if x.name != name and not joints.follow_check(scene, j, x.name)]
        if not ok:
            self.report({"WARNING"}, "Add the joint it should follow first (in this list)")
            return {"CANCELLED"}
        below = joints.rides_on(scene, j)            # telescope: a section follows the one it rides on
        free = [n for n in ok if not joints.find(scene, n).follows]
        from . import joint_sets
        st = joint_sets.of(scene, j)                 # task 0857c: a ready joint's slider rather follows one outside it
        if st is not None:
            out = [n for n in (free or ok) if n not in st.names]
            below, free = None, out or free
        pick = below.name if below is not None and below.name in ok else (free or ok)[0]
        joints.set_follows(scene, joints.find(scene, name), pick)
        joints.find(scene, name)["_follow_error"] = ""
        self.report({"INFO"}, f"'{name}' follows '{pick}'")
        return {"FINISHED"}


# =============================================================================
# poses & exploded views
# =============================================================================


class FRESING_OT_pose_save(bpy.types.Operator):
    """Save the current joint positions and moved subassemblies as a pose"""

    bl_idname = "fresing.pose_save"
    fr_form = "window"
    bl_label = "Save pose"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Name", default="")

    def invoke(self, context, event):
        self.name = states.unique_pose_name(context.scene)
        from . import form_window
        return form_window.open(self, context, width=340, height=150, title="Save pose", confirm="Save",
                                icon="ARMATURE_DATA")

    def execute(self, context):
        name = self.name.strip() or states.unique_pose_name(context.scene)
        states.save_pose(context.scene, name)
        self.report({"INFO"}, f"Pose '{name}' saved")
        return {"FINISHED"}


class FRESING_OT_pose_apply(bpy.types.Operator):
    """Move everything to this pose"""

    bl_idname = "fresing.pose_apply"
    fr_with_try = "a pose: where the model stands – Reset puts the tried values back"  # task 0777
    bl_label = "Use pose"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        left = states.pose_leaves(context.scene, context.scene.fresing.poses.get(self.name))
        if not states.apply_pose(context.scene, self.name):
            return {"CANCELLED"}
        for w in left:
            self.report({"WARNING"}, w)
        return {"FINISHED"}


class FRESING_OT_pose_update(bpy.types.Operator):
    """Overwrite the selected pose with the current positions"""

    bl_idname = "fresing.pose_update"
    bl_label = "Update pose"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if not (0 <= s.poses_index < len(s.poses)):
            return {"CANCELLED"}
        states.capture_pose(context.scene, s.poses[s.poses_index])
        return {"FINISHED"}


class FRESING_OT_pose_remove(bpy.types.Operator):
    """Removes the selected pose. The model does not move"""

    bl_idname = "fresing.pose_remove"
    bl_label = "Remove pose"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if 0 <= s.poses_index < len(s.poses):
            s.poses.remove(s.poses_index)
            s.poses_index = max(0, s.poses_index - 1)
        return {"FINISHED"}


class FRESING_OT_pose_reset(bpy.types.Operator):
    """Put every joint and subassembly back where the CAD file has it"""

    bl_idname = "fresing.pose_reset"
    fr_with_try = "a pose: where the model stands – Reset puts the tried values back"  # task 0777
    bl_label = "Back to CAD position"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        states.reset_pose(context.scene)
        return {"FINISHED"}


class FRESING_OT_explode(bpy.types.Operator):
    """Move the pieces of the selected subassembly apart (save it as a pose to keep it)"""

    bl_idname = "fresing.explode"
    bl_label = "Explode"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _has_model(context)

    def execute(self, context):
        s = context.scene.fresing
        target = _target_subassembly(context)
        if target is None:
            return {"CANCELLED"}
        n = states.explode(context.scene, target, s.explode_factor, s.explode_direction, s.explode_level)
        if n == 0:
            self.report({"WARNING"}, "Nothing to move apart: pick a subassembly with several pieces inside")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{plural(n, 'piece')} of {target.get(build.PROP_NAME, target.name)} moved apart")
        return {"FINISHED"}


# =============================================================================
# visibility sets
# =============================================================================


class FRESING_OT_vis_save(bpy.types.Operator):
    """Save which parts are hidden now as a visibility set"""

    bl_idname = "fresing.vis_save"
    fr_form = "window"
    bl_label = "Save visibility set"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Name", default="")

    def invoke(self, context, event):
        self.name = states.unique_visibility_name(context.scene)
        from . import form_window
        return form_window.open(self, context, width=340, height=150, title="Save visibility set", confirm="Save",
                                icon="HIDE_OFF")

    def execute(self, context):
        name = self.name.strip() or states.unique_visibility_name(context.scene)
        states.save_visibility(context.scene, name)
        return {"FINISHED"}


class FRESING_OT_vis_apply(bpy.types.Operator):
    """Show and hide parts as saved in this set. After Build it takes the built animation off: Build again"""

    bl_idname = "fresing.vis_apply"
    bl_label = "Use visibility set"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        if self.name not in context.scene.fresing.visibility_sets:
            return {"CANCELLED"}
        from .ops_main import _take_build_off
        _take_build_off(self, context)
        return {"FINISHED"} if states.apply_visibility(context.scene, self.name) else {"CANCELLED"}


class FRESING_OT_vis_update(bpy.types.Operator):
    """Overwrite the selected visibility set with what is hidden now"""

    bl_idname = "fresing.vis_update"
    bl_label = "Update visibility set"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if 0 <= s.visibility_index < len(s.visibility_sets):
            states.capture_visibility(context.scene, s.visibility_sets[s.visibility_index])
        return {"FINISHED"}


class FRESING_OT_vis_remove(bpy.types.Operator):
    """Removes the selected visibility set. What is hidden now stays hidden"""

    bl_idname = "fresing.vis_remove"
    bl_label = "Remove visibility set"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if 0 <= s.visibility_index < len(s.visibility_sets):
            s.visibility_sets.remove(s.visibility_index)
            s.visibility_index = max(0, s.visibility_index - 1)
        return {"FINISHED"}


# =============================================================================
# saved scenes
# =============================================================================


class FRESING_OT_shot_save(bpy.types.Operator):
    """Save colours, pose, visibility, camera, background and image size together as a scene"""

    bl_idname = "fresing.shot_save"
    fr_client_view = "camera views and saved scenes are the Client view's own (the new camera is locked like the rest, task 0213)"
    fr_form = "window"
    bl_label = "Save scene"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(name="Name", default="")
    scheme: EnumProperty(name="Colours", items=props._scheme_choices)
    pose: EnumProperty(name="Pose", items=props._pose_choices)
    visibility: EnumProperty(name="Visibility", items=props._vis_choices)

    def invoke(self, context, event):
        self.name = states.unique_shot_name(context.scene, context.scene.camera.name if context.scene.camera
                                            else "Scene")
        from . import form_window
        return form_window.open(self, context, width=380, height=250, title="Save scene", confirm="Save",
                                icon="SCENE_DATA")

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "name")
        layout.prop(self, "scheme")
        layout.prop(self, "pose")
        layout.prop(self, "visibility")
        cam = context.scene.camera
        layout.label(text=f"Camera: {cam.name if cam else 'none'} · background and image size: as now")

    def execute(self, context):
        scene = context.scene
        if scene.camera is None:
            self.report({"WARNING"}, "Add a camera first")
            return {"CANCELLED"}
        name = self.name.strip() or states.unique_shot_name(scene)
        keep = lambda v: "" if v in ("", "__keep__") else v   # noqa: E731
        states.save_shot(scene, name, keep(self.scheme), keep(self.pose), keep(self.visibility))
        self.report({"INFO"}, f"Scene '{name}' saved")
        return {"FINISHED"}


class FRESING_OT_shot_apply(bpy.types.Operator):
    """Switch to this scene: colours, pose, visibility, camera, background and image size"""

    bl_idname = "fresing.shot_apply"
    fr_client_view = "looks through a camera view / a saved scene"
    bl_label = "Use scene"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        warnings = states.apply_shot(context.scene, self.name)
        for w in warnings:
            self.report({"WARNING"}, w)
        return {"FINISHED"}


class FRESING_OT_shot_update(bpy.types.Operator):
    """Overwrite the selected scene with what is shown now (keeps its choice of pose/colours/visibility)"""

    bl_idname = "fresing.shot_update"
    bl_label = "Update scene"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if not (0 <= s.shots_index < len(s.shots)):
            return {"CANCELLED"}
        shot = s.shots[s.shots_index]
        states.save_shot(context.scene, shot.name, shot.scheme, shot.pose, shot.visibility)
        return {"FINISHED"}


class FRESING_OT_shot_remove(bpy.types.Operator):
    """Removes the selected saved scene. The model and the cameras do not change"""

    bl_idname = "fresing.shot_remove"
    bl_label = "Remove scene"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        if 0 <= s.shots_index < len(s.shots):
            s.shots.remove(s.shots_index)
            s.shots_index = max(0, s.shots_index - 1)
        return {"FINISHED"}


# =============================================================================
# animation
# =============================================================================


def _active_anim(context):
    return animation.active(context.scene)


def _active_block(context):
    a = _active_anim(context)
    if a is not None and 0 <= a.blocks_index < len(a.blocks):
        return a.blocks[a.blocks_index]
    return None


class FRESING_OT_anim_add(bpy.types.Operator):
    """Adds a new, empty animation. Then add its steps below with the + next to the steps"""

    bl_idname = "fresing.anim_add"
    bl_label = "New animation"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        name = animation.unique_name(context.scene)     # before adding: the new item is called "Animation"
        a = s.animations.add()
        a.name = name
        if s.active_shot and s.active_shot in s.shots:
            a.start_shot = s.active_shot
        s.animations_index = len(s.animations) - 1
        return {"FINISHED"}


class FRESING_OT_anim_remove(bpy.types.Operator):
    """Removes the selected animation and its steps. Joints, poses and scenes stay"""

    bl_idname = "fresing.anim_remove"
    bl_label = "Remove animation"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        s = context.scene.fresing
        a = _active_anim(context)
        if a is None:
            return {"CANCELLED"}
        if s.anim_baked == a.name:
            animation.clear_keys(context.scene, forget=True)
        animation.forget_edits(context.scene, a.name)      # its own key changes go with it (0380 row 2)
        animation.forget_hand(context.scene, a.name)       # … and the keys set with I (task 0527)
        s.animations.remove(s.animations_index)
        s.animations_index = max(0, s.animations_index - 1)
        return {"FINISHED"}


def first_free_joint(scene, anim):
    """Task 0480b (0305 point 4): the first joint in 4 Motion's order that no step of ``anim`` moves yet (a joint that
    follows another is left out: a step on it moves nothing), or None when every joint has a step."""
    from . import loops, paths
    used = {b.joint for b in anim.blocks if b.joint and getattr(steps.get(b.kind), "picks_joint", False)}
    return next((j for j in scene.fresing.joints if not j.follows and not loops.is_worked(j) and j.name not in used
                 and not paths.is_cable_joint(scene, j)), None)        # (a cable's speed is a Run motor step)


class FRESING_OT_block_add(bpy.types.Operator):
    """Adds a step to the animation; it starts after the step above it, and moves along when that one gets longer.
    Pick the kind of step in the list"""

    bl_idname = "fresing.block_add"
    bl_label = "Add step"
    bl_options = {"REGISTER", "UNDO"}

    # task 0585g: every kind of blender/steps/, by number, with the + menu's words
    kind: EnumProperty(items=[(k.id, k.menu_label(), k.description, k.icon, k.number) for k in steps.all()])

    def execute(self, context):
        a = _active_anim(context)
        if a is None:
            bpy.ops.fresing.anim_add()
            a = _active_anim(context)
        prev_end = max((animation.block_end(b) for b in a.blocks), default=0.0)
        b = a.blocks.add()
        b.kind = self.kind
        b.start = round(prev_end, 2)
        b.start_rule = "AFTER"                       # task 0480b: a new step follows the one above it
        kind = steps.get(self.kind)
        b.duration = kind.new_duration if kind is not None else 2.0
        if kind is not None and kind.add is not None:   # task 0585g: what the kind sets on a new step
            kind.add(context, a, b)
        a.blocks_index = len(a.blocks) - 1
        animation.resolve_times(a)
        return {"FINISHED"}


class FRESING_OT_block_remove(bpy.types.Operator):
    """Removes the selected step from this animation"""

    bl_idname = "fresing.block_remove"
    bl_label = "Remove step"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        a = _active_anim(context)
        if a is None or not (0 <= a.blocks_index < len(a.blocks)):
            return {"CANCELLED"}
        a.blocks.remove(a.blocks_index)
        a.blocks_index = max(0, a.blocks_index - 1)
        animation.resolve_times(a)                 # task 0480b: the steps under it follow
        from . import camera_path, sequence
        camera_path.tidy_paths(context.scene)      # a Fly a path step's line goes with it (task 0087)
        sequence.end_preview(context.scene)
        sequence.tidy_trails(context.scene)        # an Assembly sequence step's trail lines too (task 0100)
        animation.steps_changed(context.scene, a)  # task 0579d: a removed Screen step's screen follows at once
        return {"FINISHED"}


class FRESING_OT_block_move(bpy.types.Operator):
    bl_idname = "fresing.block_move"
    bl_label = "Move step"
    bl_options = {"REGISTER", "UNDO"}

    direction: EnumProperty(items=[("UP", "Up", ""), ("DOWN", "Down", "")])

    @classmethod
    def description(cls, context, properties):
        way = "up" if properties.direction == "UP" else "down"
        return (f"Moves the selected step {way} the list. A step that starts after or with the one above it "
                "follows its new neighbour; one at a time keeps its Start")

    def execute(self, context):
        a = _active_anim(context)
        if a is None:
            return {"CANCELLED"}
        i = a.blocks_index
        k = i - 1 if self.direction == "UP" else i + 1
        if 0 <= k < len(a.blocks):
            a.blocks.move(i, k)
            a.blocks_index = k
            animation.resolve_times(a)             # task 0480b: "the one above" changed
            animation.steps_changed(context.scene, a)   # task 0579d: a Screen step's new start
        return {"FINISHED"}


class FRESING_OT_block_duplicate(bpy.types.Operator):
    """Copy the step; the copy starts when the original ends"""

    bl_idname = "fresing.block_duplicate"
    bl_label = "Duplicate step"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        a = _active_anim(context)
        b = _active_block(context)
        if b is None:
            return {"CANCELLED"}
        src = a.blocks_index
        nb = a.blocks.add()
        b = a.blocks[src]                       # task 0809: add() may move the list, the step is taken again
        from . import camera_moves
        with camera_moves.quiet():              # task 0854b: a ready-made move's options key nothing half-way
            for key in b.bl_rna.properties.keys():
                if key in ("rna_type", "start_typed", "duration_typed", "ramp_typed"):    # other views of start / duration: setting
                    continue                                                 # one switches the rule it follows (0809)
                try:
                    setattr(nb, key, getattr(b, key))
                except (AttributeError, TypeError):
                    pass
        nb.start_rule = "AT"                    # it starts where the original ends, not after the last step
        nb.start = animation.block_end(b)
        kind = steps.get(nb.kind)
        if kind is not None and kind.duplicate is not None:     # task 0585g: what the copy must not share
            kind.duplicate(context, a, a.blocks[src], nb)
        # task 0851a: last – another setting's update may work the length out again (an Assembly sequence's part
        # time gave every kind of step 0 s)
        nb.duration = a.blocks[src].duration
        a.blocks_index = len(a.blocks) - 1
        animation.resolve_times(a)
        return {"FINISHED"}


class FRESING_OT_block_target(bpy.types.Operator):
    """Use the selected subassembly for this step"""

    bl_idname = "fresing.block_target"
    bl_label = "Use selected"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        b = _active_block(context)
        ob = _target_subassembly(context)
        if b is None or ob is None:
            return {"CANCELLED"}
        b.target_uid = ob.get(build.PROP_UID, ob.name)
        b.target_name = ob.get(build.PROP_NAME, ob.name)
        kind = steps.get(b.kind)
        if kind is not None and kind.picked is not None:        # task 0585g: Back to CAD, Assembly sequence
            kind.picked(context, b)
        return {"FINISHED"}


class FRESING_OT_anim_build(bpy.types.Operator):
    """Turn the steps into keyframes so the animation plays in the viewport (Space) and renders"""

    bl_idname = "fresing.anim_build"
    bl_label = "Build & play"
    bl_options = {"REGISTER", "UNDO"}

    play: BoolProperty(default=False, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        if _active_anim(context) is None:
            cls.poll_message_set("Make an animation first in 6 Animation")    # task 0260: the left panel's button
            return False
        return True

    def invoke(self, context, event):
        """Task 0527 (user tests B4 P4): a Build that would move or let go of keys you set with I asks first."""
        a = _active_anim(context)
        lines = animation.hand_moves(context.scene, a) if a is not None else []
        if lines:
            return context.window_manager.invoke_confirm(
                self, event, title="Build moves your own keys", confirm_text="Build & play",
                message="; ".join(lines) + ". Undo (Ctrl+Z) after the Build puts them back", icon="INFO")
        return self.execute(context)

    def execute(self, context):
        a = _active_anim(context)
        info = animation.bake(context.scene, a)
        for w in info["warnings"]:
            self.report({"WARNING"}, w)
        for w in info["notes"]:
            self.report({"INFO"}, w)
        kept = context.scene.get(animation.KEPT)
        gone = [w for w in info["warnings"] if w.startswith(animation.LOST_LINE)]   # hunt 10 row 25: said here too
        from . import video                        # task 0851b: the film's one length, cards included
        secs, frames, _cards = video.film_length(a)
        context.scene.fresing.last_message = (f"'{a.name}': {secs:.1f} s, {frames} frames"
                                              + (f" · your own keys of {kept} kept" if kept else "")
                                              + "".join(f" · {w}" for w in [*info["notes"], *gone]))
        if self.play and context.screen is not None and not context.screen.is_animation_playing:
            bpy.ops.screen.animation_play()
        return {"FINISHED"}


class FRESING_OT_anim_fit_camera(bpy.types.Operator):
    """Zooms the film's camera out so the model stays in view during the whole animation: the camera you look through,
    or the one its start scene or Camera steps start from (named under Video)"""

    bl_idname = "fresing.anim_fit_camera"
    bl_label = "Fit camera to the whole motion"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _active_anim(context) is not None

    def execute(self, context):
        from . import cameras
        scene = context.scene
        a = _active_anim(context)
        info = animation.bake(scene, a)
        cam = bpy.data.objects.get(scene.fresing.anim_restore_camera)     # (task 0852b: the one picked last)
        if a.start_shot and a.start_shot in scene.fresing.shots and scene.fresing.shots[a.start_shot].camera:
            cam = scene.fresing.shots[a.start_shot].camera
        if cam is None or cam.type != "CAMERA":
            animation.clear_keys(scene)
            self.report({"WARNING"}, "No start camera: pick a camera or a start scene first")
            return {"CANCELLED"}
        n = info["frames"]
        frames = sorted({1, n} | {1 + round(k * (n - 1) / 15) for k in range(16)})
        pts = cameras.points_over_frames(scene, frames)
        animation.clear_keys(scene)
        cameras.fit(cam, scene, points=pts)
        animation.bake(scene, a)
        # task 0698 (0665 #9): a camera that ends above the workshop's roof or inside a wall says so
        note = cameras.blocked_words(scene, cameras.camera_positions(scene, scene.camera or cam, frames))
        if note:
            self.report({"WARNING"}, f"'{cam.name}' fitted on {len(frames)} moments of the animation. {note}")
            return {"FINISHED"}
        self.report({"INFO"}, f"'{cam.name}' fitted on {len(frames)} moments of the animation")
        return {"FINISHED"}


class FRESING_OT_anim_graph(bpy.types.Operator):
    """Opens the Graph Editor over the whole window with the built keys, to change them by hand: those of the joints
    that move the selected parts are selected (every built joint when none is selected; the camera's when the
    animation moves no joint). Esc goes back. The next Build of this animation keeps your change, also when a step
    gets another time; Stop animation lets it go"""

    bl_idname = "fresing.anim_graph"
    bl_label = "Edit keys in the Graph Editor"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if context.scene is None or not animation.has_keys(context.scene):
            cls.poll_message_set("Build & play the animation first")
            return False
        return True

    def execute(self, context):
        scene = context.scene
        motions = animation.graph_targets(scene, context.selected_objects)
        targets = motions or animation.graph_cameras(scene)      # 0455 row 14: a camera-only animation too
        if not targets:
            self.report({"WARNING"}, "This animation has no keys of its own to change: it only shows and hides parts")
            return {"CANCELLED"}
        animation.show_for_graph(scene, targets)
        area = _graph_area(context)
        if area is not None:
            for space in area.spaces:
                if space.type == "GRAPH_EDITOR":
                    space.dopesheet.show_only_selected = False   # 0455 row 14: the keys show at once
                    space.dopesheet.show_hidden = True           # (they sit on hidden helpers)
            area = _maximise(context, area)                      # hunt 10 row 11: a size to work with
        if area is not None:
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is not None:
                try:
                    with context.temp_override(area=area, region=region):
                        bpy.ops.graph.view_all()
                except RuntimeError:
                    pass
        names = ", ".join([j.name for j in scene.fresing.joints if j.motion in targets]
                          + [ob.name for ob in targets if ob.type == "CAMERA"])
        where = ("in the Graph Editor (Esc or Back to Previous at the top goes back)" if area is not None
                 else "in a Graph Editor (any editor's type menu)")
        self.report({"INFO"}, f"The keys of {names} are {where}. Drag a key, then Space plays it")
        return {"FINISHED"}


_TURNED = [False]                  # the timeline strip was turned into the Graph Editor: Esc turns it back
# task 0558 (0550 row 7): which strip was turned, and from what – (screen name, x, y, width, ui_type before) – so Esc,
# Blender's own Back to Previous (top bar) and Show its keys again all put the timeline back. The area is known by its
# address for this session only (its size changes with its type; the record is dropped at every load)
_TURNED_FROM: list = []
_WATCH_S = 0.4


def _turned_area(screen):
    """The strip Show its keys turned into a Graph Editor, in ``screen`` (None: not this screen, or turned back)."""
    if not _TURNED_FROM or screen is None:
        return None
    name, ptr, _was = _TURNED_FROM[0]
    if screen.name != name:
        return None
    for a in screen.areas:
        if a.type == "GRAPH_EDITOR" and a.as_pointer() == ptr:
            return a
    return None


def turn_back(screen=None) -> bool:
    """Puts the turned strip back to what it was (the timeline). True when it did; forgets the strip either way when
    it is no longer a Graph Editor."""
    if not _TURNED_FROM:
        return False
    screens = [screen] if screen is not None else [w.screen for w in bpy.context.window_manager.windows]
    for sc in screens:
        a = _turned_area(sc)
        if a is not None:
            was = _TURNED_FROM[0][2]
            try:
                a.ui_type = was
            except (TypeError, ValueError):
                a.ui_type = "TIMELINE"
            _TURNED_FROM.clear()
            _TURNED[0] = False
            return True
    return False


def _watch():
    """Timer while the turned strip shows maximised: once the window is back (Esc, or Blender's Back to Previous in
    the top bar, which runs none of the app's code) the strip becomes the timeline again."""
    if not _TURNED_FROM:
        return None
    try:
        wins = list(bpy.context.window_manager.windows)
    except (AttributeError, ReferenceError):
        return None
    for win in wins:
        sc = win.screen
        if sc is not None and not sc.show_fullscreen and _turned_area(sc) is not None:
            turn_back(sc)
            return None
    if not any(w.screen is not None and w.screen.show_fullscreen for w in wins) and \
            not any(_turned_area(w.screen) is not None for w in wins):
        _TURNED_FROM.clear()                       # the strip was changed by hand: nothing to put back
        _TURNED[0] = False
        return None
    return _WATCH_S


def _graph_area(context):
    """A Graph Editor of this window, else the timeline turned into one (it comes back with its editor-type menu, or
    Esc in the maximised editor)."""
    screen = context.screen
    if screen is None:
        return None
    areas = list(screen.areas)
    for a in areas:
        if a.type == "GRAPH_EDITOR":
            return a
    for a in areas:
        if a.type == "DOPESHEET_EDITOR":
            was = a.ui_type
            a.ui_type = "FCURVES"
            _TURNED[0] = True
            _TURNED_FROM[:] = [(screen.name, a.as_pointer(), was)]
            return a
    return None


def _maximise(context, area):
    """The Graph Editor over the whole window (hunt 10 row 11: the timeline strip left ~25 px for the curves). Returns
    the area that shows it (maximising makes a new one), or ``area`` when it cannot."""
    screen = context.screen
    if screen is None or screen.show_fullscreen or bpy.app.background:
        return area
    try:
        with context.temp_override(area=area):
            bpy.ops.screen.screen_full_area()
    except RuntimeError as exc:
        print("Fresing Render: Graph Editor not maximised:", exc)
        return area
    if _TURNED_FROM and not bpy.app.timers.is_registered(_watch):
        bpy.app.timers.register(_watch, first_interval=_WATCH_S)      # task 0558: Back to Previous turns it back
    win = context.window
    screen = win.screen if win is not None else None
    return next((a for a in (screen.areas if screen is not None else ()) if a.type == "GRAPH_EDITOR"), area)


class FRESING_OT_graph_back(bpy.types.Operator):
    """Back to the window as it was: the maximised Graph Editor (Edit keys in the Graph Editor) goes back to its
    place, the timeline strip it came from is a timeline again"""

    bl_idname = "fresing.graph_back"
    bl_label = "Back"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        sc = context.screen
        area = context.area
        if sc is None or area is None or area.type != "GRAPH_EDITOR":
            return False
        return sc.show_fullscreen or _turned_area(sc) is not None      # task 0558: also when it was not maximised

    def execute(self, context):
        if context.screen.show_fullscreen:
            try:
                bpy.ops.screen.back_to_previous()
            except RuntimeError:
                return {"CANCELLED"}
        win = context.window
        if win is not None and not turn_back(win.screen) and _TURNED[0]:
            _TURNED[0] = False                                     # an older turn without a record: the old way
            for a in win.screen.areas:
                if a.type == "GRAPH_EDITOR" and a.height < 300:
                    a.ui_type = "TIMELINE"
        return {"FINISHED"}


_KEYMAPS: list = []


def register() -> None:
    """Esc in the maximised Graph Editor goes back (hunt 10 row 11)."""
    if _forget_on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_forget_on_load)
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    km = kc.keymaps.new(name="Graph Editor", space_type="GRAPH_EDITOR")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_graph_back.bl_idname, "ESC", "PRESS")))
    # task 0527: I / Alt+I over a joint's value field – first in "User Interface" (before the key lock's swallowing
    # of Blender's I outside Full access); anywhere else their poll is False and the key goes on
    km = kc.keymaps.new(name="User Interface", space_type="EMPTY")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_joint_key_here.bl_idname, "I", "PRESS", head=True)))
    kmi = km.keymap_items.new(FRESING_OT_joint_key_here.bl_idname, "I", "PRESS", alt=True, head=True)
    kmi.properties.delete = True
    _KEYMAPS.append((km, kmi))


def forget(*_a) -> None:
    """A project opened: the strip record named an area of the old window, the rest hints its joints."""
    joints.REST_HINTS.clear()
    _TURNED_FROM.clear()
    _TURNED[0] = False


@bpy.app.handlers.persistent
def _forget_on_load(*_a) -> None:
    forget()


def unregister() -> None:
    forget()
    if _forget_on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_forget_on_load)
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


class FRESING_OT_anim_clear(bpy.types.Operator):
    """Stops the built animation and clears it: the model goes back as it was before Build & play, and the joints
    can be moved by hand again. The keys you changed by hand in this animation (Graph Editor, Dope Sheet) go too;
    other animations keep theirs. Keys you set with I on a joint's value stay with the animation (Forget in
    6 Animation lets them go). Build & play (top left) builds it again"""

    bl_idname = "fresing.anim_clear"
    bl_label = "Stop animation"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def description(cls, context, properties):
        text = " ".join(cls.__doc__.split())
        try:
            scene = context.scene
            if scene is not None and scene.fresing.anim_baked:
                text = f"'{scene.fresing.anim_baked}' is built: the joints follow it. " + text
                ed = animation.edited_text(scene)         # 0380 row 27: say which of your own changes go
                if ed:
                    text += f". {ed}"
        except Exception:  # noqa: BLE001 - a tooltip never fails
            pass
        return text

    def execute(self, context):
        if context.screen is not None and context.screen.is_animation_playing:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        animation.clear_keys(context.scene, forget=True)      # the one action that lets your key changes go
        context.scene.frame_set(1)
        return {"FINISHED"}


class FRESING_OT_anim_forget(bpy.types.Operator):
    """Lets go of the keys you changed by hand in this animation (Graph Editor, Dope Sheet) and the keys you set with
    I on a joint's value: its next Build & play makes every key from the steps again. Other animations keep theirs"""

    bl_idname = "fresing.anim_forget"
    bl_label = "Forget"
    bl_options = {"REGISTER", "UNDO"}

    name: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        text = " ".join(cls.__doc__.split())
        try:
            kept = animation.kept_edits(context.scene, properties.name)
            if kept:
                text = f"Lets go of your own keys of {', '.join(kept)} in '{properties.name}'" + text[text.index(
                    " (Graph Editor"):]
        except Exception:  # noqa: BLE001 - a tooltip never fails
            pass
        return text

    def execute(self, context):
        kept = animation.kept_edits(context.scene, self.name)
        if not kept:
            return {"CANCELLED"}
        animation.forget_edits(context.scene, self.name)
        animation.forget_hand(context.scene, self.name)        # task 0527: the keys set with I too
        context.scene.fresing.last_message = f"'{self.name}': your own keys of {', '.join(kept)} are let go"
        self.report({"INFO"}, context.scene.fresing.last_message)
        return {"FINISHED"}


# ---------------------------------------------------------------------------
# task 0527 (user tests M1, M4): the animator's own keys and a joint's curves
# ---------------------------------------------------------------------------

KEY_DONE = [0]                     # keys set or taken away by I / Alt+I or the Key button (tests, the PC check)


def hovered_joint(context):
    """The joint whose value field is under the mouse (I / Alt+I in the side panel), or None."""
    scene = getattr(context, "scene", None)
    if scene is None or getattr(scene, "fresing", None) is None:
        return None
    owner, path = None, ""
    try:
        got = getattr(context, "property", None)            # (owner, data path, index) of the button under the mouse
        if got:
            owner, path = got[0], got[1]
    except (TypeError, ValueError, AttributeError):
        owner = None
    if owner is None:
        owner = getattr(context, "button_pointer", None)
        prop = getattr(context, "button_prop", None)
        path = f'["{prop.identifier}"]' if prop is not None else ""
    if owner is None or joints.VALUE not in (path or ""):
        return None
    for j in scene.fresing.joints:
        if j.motion is not None and j.motion == owner:
            return j
    return None


def _key_text(scene, j) -> str:
    keys = animation.hand_keys_of(scene, scene.fresing.anim_baked, j) if scene.fresing.anim_baked else []
    if not keys:
        return ""
    frames = ", ".join(f"{f:g}" for f, _v in keys[:8]) + (" …" if len(keys) > 8 else "")
    return f" Your keys on '{j.name}': frame {frames}"


def key_joint(op, context, j, delete: bool):
    ok, msg = animation.set_hand_key(context.scene, j, delete=delete)
    op.report({"INFO"} if ok else {"WARNING"}, msg)
    if ok:
        KEY_DONE[0] += 1
        context.scene.fresing.last_message = msg
        from . import panels
        panels.redraw()
    return {"FINISHED"} if ok else {"CANCELLED"}


class FRESING_OT_joint_key(bpy.types.Operator):
    """Sets your own key on this joint at the playhead, with the value its field shows: drag or type the value, then
    Key (or I with the mouse over the value). Build & play keeps it on top of the steps' keys; a step that gets
    another time takes it along (Build says so first). Alt+I or × takes the key at the playhead away. Only while the
    animation is built"""

    bl_idname = "fresing.joint_key"
    bl_label = "Key"
    bl_options = {"REGISTER", "UNDO"}

    joint: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    delete: BoolProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        scene = context.scene
        if scene is None or not animation.has_keys(scene):
            cls.poll_message_set("Build & play the animation first (6 Animation): a key goes into the built animation")
            return False
        return True

    @classmethod
    def description(cls, context, properties):
        text = " ".join(cls.__doc__.split())
        if properties.delete:
            text = "Takes your own key at the playhead away (Alt+I does the same). Build & play makes the steps' " \
                   "keys there again"
        try:
            j = context.scene.fresing.joints.get(properties.joint)
            if j is not None:
                text += "." + _key_text(context.scene, j)
        except Exception:  # noqa: BLE001 - a tooltip never fails
            pass
        return text

    def execute(self, context):
        j = context.scene.fresing.joints.get(self.joint)
        if j is None:
            self.report({"WARNING"}, f"No joint '{self.joint}'")
            return {"CANCELLED"}
        return key_joint(self, context, j, self.delete)


class FRESING_OT_joint_key_here(bpy.types.Operator):
    """I / Alt+I with the mouse over a joint's value field: sets or takes away your own key at the playhead (as the
    Key button next to the value)"""

    bl_idname = "fresing.joint_key_here"
    bl_label = "Key the joint"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    delete: BoolProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        return hovered_joint(context) is not None       # anywhere else I / Alt+I are Blender's (or the key lock's)

    def execute(self, context):
        j = hovered_joint(context)
        if j is None:
            return {"CANCELLED"}
        return key_joint(self, context, j, self.delete)


SHOWN_KEYS = [""]                  # the joint whose keys Show its keys showed last (tests)


class FRESING_OT_joint_keys(bpy.types.Operator):
    """Opens the Graph Editor over the whole window on this joint's curve only – the steps' keys and your own – to
    see or drag them; its parts are selected, so you see which they are when you go back (Esc, Back to Previous at
    the top, or Show its keys again: the timeline comes back). The next Build & play
    keeps a change while the steps stay the same; Stop animation lets it go"""

    bl_idname = "fresing.joint_keys"
    bl_label = "Show its keys"
    bl_options = {"REGISTER", "UNDO"}

    joint: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def poll(cls, context):
        scene = context.scene
        if scene is None or not animation.has_keys(scene):
            cls.poll_message_set("Build & play the animation first (6 Animation): the keys come from it")
            return False
        return True

    def execute(self, context):
        scene = context.scene
        j = scene.fresing.joints.get(self.joint)
        if j is None or j.motion is None:
            self.report({"WARNING"}, f"No joint '{self.joint}'")
            return {"CANCELLED"}
        if j.follows:
            top = joints.driver_of(scene, j)
            self.report({"WARNING"}, f"'{j.name}' follows '{top.name if top is not None else j.follows}': it has no "
                                     "keys of its own – show that joint's keys")
            return {"CANCELLED"}
        ad = j.motion.animation_data
        if ad is None or ad.action is None or not ad.action.get(animation.TAG):
            self.report({"WARNING"}, f"No step moves '{j.name}' and it has no key of yours yet: put the playhead "
                                     "where you want one, set its value and press Key (or I over the value)")
            return {"CANCELLED"}
        if SHOWN_KEYS[0] == j.name and turn_back(context.screen):    # task 0558: pressed again = the timeline back
            self.report({"INFO"}, "The timeline is back")
            return {"FINISHED"}
        animation.show_for_graph(scene, [j.motion])
        vl = context.view_layer
        for ob in joints.moved_objects(scene, j)[:50]:          # its parts, for orientation (the helper stays active)
            try:
                if not ob.hide_get(view_layer=vl):
                    ob.select_set(True, view_layer=vl)
            except RuntimeError:
                pass
        SHOWN_KEYS[0] = j.name
        area = _graph_area(context)
        if area is not None:
            for space in area.spaces:
                if space.type == "GRAPH_EDITOR":
                    space.dopesheet.show_only_selected = True    # this joint's curve, not every built one
                    space.dopesheet.show_hidden = True
            area = _maximise(context, area)
        if area is not None:
            region = next((r for r in area.regions if r.type == "WINDOW"), None)
            if region is not None:
                try:
                    with context.temp_override(area=area, region=region):
                        bpy.ops.graph.view_all()
                except RuntimeError:
                    pass
        where = ("in the Graph Editor (Esc goes back)" if area is not None
                 else "in a Graph Editor (any editor's type menu)")
        self.report({"INFO"}, f"The keys of '{j.name}' are {where}.{_key_text(scene, j)}")
        return {"FINISHED"}


class FRESING_OT_anim_value_note(bpy.types.Operator):
    """While an animation is built, its keys set where the joints are: the value shows here greyed"""

    bl_idname = "fresing.anim_value_note"
    bl_label = "Keys come from the steps"
    bl_options = {"INTERNAL"}

    joint: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, properties):
        try:
            built = context.scene.fresing.anim_baked
        except AttributeError:
            built = ""
        return (f"'{properties.joint}': while '{built}' is built, its keys set where this joint is (they come from "
                f"the steps). To move it by hand: Stop animation (the X in 6 Animation, or the button at the top of "
                f"4 Motion). To change the motion: the step in 6 Animation, or Edit keys in the Graph Editor")

    def execute(self, context):
        self.report({"INFO"}, f"'{self.joint}': keys come from the steps while the animation is built. Stop "
                              "animation to move it by hand")
        return {"FINISHED"}


# =============================================================================
# render queue
# =============================================================================


class FRESING_OT_queue_add(bpy.types.Operator):
    """Add a render to the queue"""

    bl_idname = "fresing.queue_add"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Add to queue"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(items=[("STILL", "Image", ""), ("ANIMATION", "Animation", ""),
                              ("SHOT", "Saved scene", ""), ("ALL_SHOTS", "Every saved scene", ""),
                              ("TEST", "Time test", "Render two frames of the animation to see how long "
                                                    "the whole animation will take")],
                       default="STILL")
    name: StringProperty(options={"SKIP_SAVE"})
    start: BoolProperty(name="Start now", default=False, options={"SKIP_SAVE"})
    # task 0445 (B4 row 4): with a delayed start set, Render animation asks first: now, or with the others at 22:00
    when: EnumProperty(items=[("ASK", "Ask", ""), ("NOW", "Now", ""), ("LATER", "With the others", "")],
                       default="ASK", options={"SKIP_SAVE", "HIDDEN"})
    again: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})
    # task 0513 (V3): True once its time was said (the question's Start): it is not measured again
    checked: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})
    film_ok: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})     # task 0852h: its films were checked for clashes

    @classmethod
    def description(cls, context, properties):
        start, when = getattr(properties, "start", True), getattr(properties, "when", "ASK")
        if properties.kind == "ANIMATION" and not start and when != "LATER":
            return ("Adds the animation selected in 6 Animation to the list without starting it: Start queue renders "
                    "it, or Start later with the others (for the night)")
        if properties.kind in ("ANIMATION", "TEST") and start and when == "NOW":
            return "Starts rendering this job now; the others keep waiting for their start time"
        if properties.kind in ("ANIMATION", "TEST") and when == "LATER":
            return "Adds this job to the list; it starts with the others at the time you set in 7 Render queue"
        return {
            "STILL": "Adds the current view with its camera position, lens and paint to the queue. "
                     "In a built animation it takes the frame you are on. Start queue renders it in the background",
            "SHOT": "Adds a picture of the selected scene to 7 Render queue. Start queue there renders it in the "
                    "background",
            "ALL_SHOTS": "Adds a picture of every saved scene to 7 Render queue. Start queue there renders them in "
                         "the background",
            "ANIMATION": "Renders this animation in the background: only this job starts, other jobs waiting in "
                         "7 Render queue stay waiting. Keep working, or close the app: it keeps going. With a later "
                         "start set in 7 Render queue, it asks first: now, or with the others",
            "TEST": "Renders 2 frames of this animation (only this job starts, other waiting jobs stay waiting), then "
                    "shows how long the whole video will take with these settings",
        }.get(properties.kind, "Adds a render to the queue")

    def invoke(self, context, event):
        from . import estimate                       # task 0513 (V3): about N min on this PC, a long one asks first
        make = None
        if self.kind == "ANIMATION" and self.when != "LATER":
            a = context.scene.fresing.animations.get(self.name) if self.name else _active_anim(context)
            if a is not None and self.start and not queue.is_running(context.scene):
                from . import film_check             # task 0852h: clashes are seen before the render
                if not film_check.before(self, context, [(a.name, queue.piece_of(a))], {
                        "kind": self.kind, "name": a.name, "start": True, "when": self.when, "again": self.again}):
                    return {"CANCELLED"}
            if a is not None:
                make = estimate.Make("VIDEO", self.bl_idname, {"kind": self.kind, "name": a.name,
                                                               "start": self.start, "when": self.when,
                                                               "film_ok": self.film_ok}, anim=a.name)
        elif self.kind == "STILL":
            make = estimate.Make("PICTURE", self.bl_idname, {"kind": self.kind, "start": self.start})
        if make is not None and not estimate.before(self, context, make):
            return {"CANCELLED"}
        if _asks(self, context.scene):
            _ask_now_or_later(self, context)
            return {"CANCELLED"}
        if self.start:
            return _confirm_second_runner(self, context, event)
        return self.execute(context)

    def execute(self, context):
        context.scene.fresing.rendered_once = True       # task 0062: the What's next card is done
        scene = context.scene
        s = scene.fresing
        from . import estimate
        took = estimate.said(self.bl_idname)             # task 0513: "about 14 min on this PC" ('' when quick)
        if self.when == "LATER":
            self.start = False
        before = {j.job_id for j in s.queue}
        note = ""
        if self.kind in ("ANIMATION", "TEST"):
            a = s.animations.get(self.name) if self.name else _active_anim(context)
            if a is None:
                self.report({"WARNING"}, "Make an animation in 6 Animation first")
                return {"CANCELLED"}
            same = None if self.again else queue.find_same(scene, self.kind, animation=a.name)
            if same is not None:                     # task 0445: a second click adds no second copy
                return self._already(context, same)
            queue.add_job(scene, self.kind, animation=a.name)
            if self.kind == "ANIMATION":             # a one-line note, it stops nothing (task 0065)
                from . import film_check
                note = film_check.note(scene, a)
                if note:
                    s.last_message = note
                    self.report({"WARNING"}, note)
        elif self.kind == "SHOT":
            name = self.name or (s.shots[s.shots_index].name if 0 <= s.shots_index < len(s.shots) else "")
            if not name:
                return {"CANCELLED"}
            same = None if self.again else queue.find_same(scene, "STILL", shot=name)
            if same is not None:
                return self._already(context, same)
            queue.add_job(scene, "STILL", shot=name)
        elif self.kind == "ALL_SHOTS":
            skipped = 0
            for shot in s.shots:
                if not shot.get(queue.QUEUE_ONLY):     # not the hidden scenes of earlier "Add image" clicks
                    if not self.again and queue.find_same(scene, "STILL", shot=shot.name) is not None:
                        skipped += 1                 # B4 row 18: already waiting – no second copy
                        continue
                    queue.add_job(scene, "STILL", shot=shot.name)
            if skipped:
                added = len(s.queue) - len(before)
                msg = (f"Added {plural(added, 'saved scene')}; {plural(skipped, 'scene')} already waiting in the "
                       f"queue {'was' if skipped == 1 else 'were'} left out")
                if not added:
                    msg = f"Every saved scene is already waiting in the queue ({plural(skipped, 'scene')})"
                s.last_message = msg
                self.report({"INFO"}, msg)
                queue.redraw()
                return {"FINISHED"}
        else:
            if scene.camera is None:
                self.report({"WARNING"}, "Add a camera first")
                return {"CANCELLED"}
            # the current view: saved as a hidden scene so the queue renders exactly this
            name = states.unique_shot_name(scene, f"Queue {scene.camera.name}")
            keep_index = s.shots_index
            # in a built animation: the pose, hiding and camera of the frame shown (bug hunt row 7)
            shot = states.save_shot(scene, name, camera=queue.view_camera(scene))
            queue.mark_view(scene, shot)
            s.shots_index = keep_index
            queue.add_job(scene, "STILL", shot=name)
        queue.redraw()                               # task 0445: the row shows at once, in every window
        new = [j for j in s.queue if j.job_id not in before]
        running = queue.is_running(scene)
        if new and (not self.start or running):
            # task 0445: where the job is, said where the user clicked (the status bar of that window)
            place = queue.place_of(scene, new[0])
            # (a running queue took its jobs when it started: this one waits for the next Start)
            msg = queue_words.added_words(place, place - 1, running, False,
                                          queue.delay_clock() if queue.delay_pending() else "")
            if took:
                msg += f" – {took}"
            s.last_message = f"{note} · {msg}" if note else msg      # a clash note of this click stays in front
            self.report({"INFO"}, msg)
        if self.start and not queue.is_running(scene):
            # task 0399 (owner 29 Nov, "only this job"): Render animation / Time test / Current view start only the job
            # they add, as F12 and Ctrl+F12 do (0388); the other waiting jobs stay waiting (a night's work, a delayed
            # start). The queue's own Start renders them all.
            new = {j.job_id for j in s.queue} - before
            try:
                qdir = queue.start(context, only=new)
            except (RuntimeError, OSError) as exc:
                self.report({"ERROR"}, str(exc))
                return {"CANCELLED"}
            others = sum(1 for j in s.queue if j.job_id not in new and j.status == "WAITING")
            room = queue.room_words(scene, new)         # task 0849: a warning, never a block
            msg = "Rendering this job only, in the background"      # task 0559: never a path in the strip
            if queue.delay_pending():
                msg = (f"Queue started with this job only. The other jobs still start at "
                       f"{queue.delay_clock()}")
            elif others:
                msg += f". {plural(others, 'other job')} in 7 Render queue still wait{'s' if others == 1 else ''}"
            if took:
                msg += f" – {took}"
            if room:
                msg += f". {room}"
            s.last_message = msg
            self.report({"WARNING"} if room else {"INFO"}, msg)
        return {"FINISHED"}

    def _already(self, context, job):
        """task 0445: the job is still in the queue – say where, add no copy. Render animation on a job that only
        waits (added before, not started) starts it."""
        scene = context.scene
        s = scene.fresing
        s.queue_index = list(s.queue).index(job)
        if self.start and job.status == "WAITING" and not queue.is_running(scene):
            try:
                qdir = queue.start(context, only={job.job_id})
            except (RuntimeError, OSError) as exc:
                self.report({"WARNING"}, str(exc))
                return {"CANCELLED"}
            msg = "It was waiting in the queue: rendering it now"
        else:
            msg = queue_words.already_words(queue.place_of(scene, job), job.status, job.progress)
        s.last_message = msg
        self.report({"INFO"}, msg)
        queue.redraw()
        return {"FINISHED"}


def _asks(op, scene) -> bool:
    """Render animation / Time test while a delayed start waits: ask now or with the others (B4 row 4)."""
    return (op.start and op.when == "ASK" and op.kind in ("ANIMATION", "TEST") and queue.delay_pending()
            and not queue.is_running(scene))


def _ask_now_or_later(op, context):
    """task 0445 (B4 row 4): a delayed start waits – render this video now, or with the others at 22:00?"""
    kind, name, clock = op.kind, op.name, queue.delay_clock()
    what = "time test" if kind == "TEST" else "video"

    def draw(menu, _context):
        layout = menu.layout
        layout.operator_context = "EXEC_DEFAULT"
        o = layout.operator("fresing.queue_add", text=f"Render this {what} now", icon="PLAY")
        o.kind, o.name, o.start, o.when = kind, name, True, "NOW"
        o = layout.operator("fresing.queue_add", text=f"With the others at {clock}", icon="TIME")
        o.kind, o.name, o.start, o.when = kind, name, False, "LATER"

    context.window_manager.popup_menu(draw, title=f"The queue starts at {clock}", icon="TIME")


def _confirm_second_runner(op, context, event):
    """Ask first when another project's queue of this session still renders: one graphics card (0068 row 4)."""
    note = queue.describe_others(context.scene)
    if not note or queue.is_running(context.scene):
        return op.execute(context)
    return context.window_manager.invoke_confirm(op, event, title="Start a second render queue?", message=note,
                                                 confirm_text="Start anyway", icon="WARNING")


def _films_checked(op, context) -> bool:
    """Task 0852h: Start queue / Start now / Start later look for clashes in this project's waiting films first."""
    if queue.is_running(context.scene):
        return True
    from . import film_check
    props = {"memory_ok": True} if hasattr(op, "memory_ok") else {}
    return film_check.before(op, context, film_check.queued(context.scene), props)


class FRESING_OT_queue_start(bpy.types.Operator):
    """Start rendering the queue in the background (keeps going when you close the app)"""

    bl_idname = "fresing.queue_start"
    fr_try_gate = "starts the render queue"  # task 0777
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Start queue"

    @classmethod
    def description(cls, context, properties):
        return ("Starts rendering the waiting jobs of the list in the background – every project's, from the top; it "
                "keeps going when you close the app. Stopped and failed jobs are left out until you press Render again "
                "on their row. While a delayed start waits, this starts them now and cancels the wait")

    checked: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})     # task 0513: its time was said
    film_ok: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})     # task 0852h: its films were checked for clashes
    memory_ok: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})   # task 0551a: "Start anyway"

    def invoke(self, context, event):
        from . import ops_queue_pc                   # task 0551a: the memory first – never into an out-of-memory kill
        asked = ops_queue_pc.ask_memory(self, context)
        if asked:
            return asked
        if not _films_checked(self, context):        # task 0852h
            return {"CANCELLED"}
        from . import estimate                       # task 0513 (V3): the whole queue's time, a long one asks first
        if not queue.is_running(context.scene) and not estimate.before(
                self, context, estimate.Make("QUEUE", self.bl_idname, {"film_ok": True})):
            return {"CANCELLED"}
        return _confirm_second_runner(self, context, event)

    def execute(self, context):
        from . import estimate
        took = estimate.said(self.bl_idname)
        if queue.is_running(context.scene):          # task 0445: no "Error" for a queue that runs
            msg = queue_words.running_words(queue.left_count(context.scene))
            context.scene.fresing.last_message = msg
            self.report({"INFO"}, msg)
            return {"CANCELLED"}
        waited = queue.delay_pending()
        try:
            qdir = queue.start_delayed_now(context) if waited else queue.start(context)
        except (RuntimeError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        msg = "Queue started"
        if waited:
            msg = f"Queue started now; the delayed start is cancelled"
        if took:
            msg += f" – {took}"
        for more in (queue.ready_words(context.scene), queue.left_out_words(context.scene)):   # task 0852g
            if more:
                msg += f". {more}"
        note = queue.describe_others(context.scene)
        if note:
            self.report({"WARNING"}, note)
        room = queue.room_words(context.scene)       # task 0849: a warning, never a block
        if room:
            msg += f". {room}"
            self.report({"WARNING"}, room)
        context.scene.fresing.last_message = msg
        return {"FINISHED"}


class FRESING_OT_queue_start_later(bpy.types.Operator):
    """Start the queue by itself later: in a few hours or at a clock time (keep the app open until then)"""

    bl_idname = "fresing.queue_start_later"
    fr_try_gate = "starts the render queue"  # task 0777
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Start later"

    seconds: FloatProperty(name="Seconds", default=-1.0, options={"HIDDEN", "SKIP_SAVE"},
                           description="Test only: wait this many seconds instead of the panel's setting")
    film_ok: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})     # task 0852h: its films were checked for clashes

    @classmethod
    def description(cls, context, properties):
        return ("Starts the queue by itself after the time you set: in a number of hours and minutes, or at a clock "
                "time. Every waiting job of every project starts then; opening another project keeps the start, and "
                "closing the app asks whether to keep it. Cancel stops the wait, Start now starts at once")

    def invoke(self, context, event):
        if not _films_checked(self, context):        # task 0852h: now, while you are here – not at 22:00
            return {"CANCELLED"}
        return self.execute(context)

    def execute(self, context):
        s = context.scene.fresing
        if self.seconds >= 0:
            wait = self.seconds
        elif s.queue_delay_mode == "AT":
            wait = queue.seconds_until_clock(s.queue_at_hour, s.queue_at_minute)
        else:
            wait = s.queue_delay_hours * 3600 + s.queue_delay_minutes * 60
        try:
            queue.schedule(context.scene, wait)
        except RuntimeError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        s.last_message = queue.describe_delay()
        return {"FINISHED"}


class FRESING_OT_queue_start_cancel(bpy.types.Operator):
    """Cancel the delayed start (the queue stays as it is)"""

    bl_idname = "fresing.queue_start_cancel"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Cancel"

    def execute(self, context):
        queue.cancel_delay()
        context.scene.fresing.last_message = "Delayed start cancelled"
        return {"FINISHED"}


class FRESING_OT_queue_start_now(bpy.types.Operator):
    """Start the queue now, without waiting for the delayed start time"""

    bl_idname = "fresing.queue_start_now"
    fr_try_gate = "starts the render queue"  # task 0777
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Start now"

    @classmethod
    def description(cls, context, properties):
        return (queue_words.start_now_words(queue.delay_clock()) + ": every waiting job renders now. To keep the "
                "plan, leave it and render one video with Render animation instead")

    memory_ok: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})   # task 0551a: "Start anyway"
    film_ok: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})     # task 0852h: its films were checked for clashes

    def invoke(self, context, event):
        from . import ops_queue_pc                   # task 0551a (0552 F7): the memory it needs, said first
        asked = ops_queue_pc.ask_memory(self, context)
        if asked:
            return asked
        if not _films_checked(self, context):        # task 0852h
            return {"CANCELLED"}
        return _confirm_second_runner(self, context, event)

    def execute(self, context):
        if queue.is_running(context.scene):
            msg = queue_words.running_words(queue.left_count(context.scene))
            context.scene.fresing.last_message = msg
            self.report({"INFO"}, msg)
            return {"CANCELLED"}
        clock = queue.delay_clock()
        try:
            qdir = queue.start_delayed_now(context)
        except (RuntimeError, OSError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        msg = f"Queue started now"
        if clock:                                    # B4 row 18: say that the plan goes
            msg = f"Queue started now – the start at {clock} is dropped"
        room = queue.room_words(context.scene)       # task 0849
        if room:
            msg += f". {room}"
        context.scene.fresing.last_message = msg
        self.report({"WARNING"} if room else {"INFO"}, msg)
        return {"FINISHED"}


class FRESING_OT_queue_stop(bpy.types.Operator):
    """Stop after the current frame or image (start again later to continue an animation)"""

    bl_idname = "fresing.queue_stop"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Stop queue"

    now: BoolProperty(name="Stop now", default=False, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        from . import ops_server
        if ops_server.server_runs(context.scene):       # task 0878b
            return ops_server.stop_tip(properties.now)
        if properties.now:
            return ("Stops the job that renders, at once; the frame being rendered is lost. The other jobs stay "
                    "waiting for Start queue. Render again on the stopped job's row goes on where a film stopped")
        return ("Stops the job that renders when its frame or picture is done. The other jobs stay waiting for Start "
                "queue. Render again on the stopped job's row goes on where a film stopped")

    def execute(self, context):
        if queue.stop_own(context.scene):              # task 0551a: the Client view stops its own jobs only
            msg = queue.OWN_STOP_WORDS
        elif self.now:
            queue.kill(context.scene)
            from . import ops_server
            if ops_server.server_runs(context.scene):    # task 0878b: the first press; it ends when the server heard it
                msg = "The server stops this job now. Stop now again: this PC does not wait for it"
                context.scene.fresing.last_message = msg
                self.report({"INFO"}, msg)
                queue.redraw()
                return {"FINISHED"}
            n = sum(1 for j in context.scene.fresing.queue if j.status == "WAITING")
            msg = "Stopped" + (f" – {plural(n, 'other job')} still {'waits' if n == 1 else 'wait'} for Start queue"
                               if n else "")
        else:
            queue.stop(context.scene)
            msg = "Stopping after this frame…"           # B4 row 18: the panel says so until it has stopped
        context.scene.fresing.last_message = msg
        self.report({"INFO"}, msg)
        queue.redraw()
        return {"FINISHED"}


class FRESING_OT_time_test_esc(bpy.types.Operator):
    """Esc over the side panel stops a Time test that renders (task 0559); anywhere else Esc is left alone"""

    bl_idname = "fresing.time_test_esc"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Stop the Time test"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        from . import ui_video
        region = getattr(context, "region", None)
        return (region is not None and region.type == "UI" and context.scene is not None
                and ui_video.time_test_running(context.scene))

    def execute(self, context):
        queue.kill(context.scene)
        context.scene.fresing.last_message = "Time test stopped"
        self.report({"INFO"}, "Time test stopped")
        queue.redraw()
        return {"FINISHED"}


class FRESING_OT_queue_remove(bpy.types.Operator):
    """Take the selected job out of the queue (its files stay)"""

    bl_idname = "fresing.queue_remove"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Remove from queue"
    bl_options = {"REGISTER", "UNDO"}

    finished: BoolProperty(default=False, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, properties):
        if properties.finished:
            return "Takes all finished jobs out of the list. Their files stay"
        return ("Takes the selected job out of the queue; a waiting job is left out even while the queue runs. "
                "Files it already rendered stay")

    def execute(self, context):
        s = context.scene.fresing
        if self.finished:
            for i in reversed(range(len(s.queue))):
                if s.queue[i].status == "DONE" and queue.may_change(context.scene, s.queue[i]):
                    s.queue.remove(i)
        elif 0 <= s.queue_index < len(s.queue):
            if s.queue[s.queue_index].status == "RUNNING":
                self.report({"WARNING"}, "Stop the queue first")
                return {"CANCELLED"}
            job = s.queue[s.queue_index]
            if not queue.may_change(context.scene, job):    # task 0551a: the Client view removes its own jobs only
                self.report({"INFO"}, queue.CLIENT_WORDS)
                return {"CANCELLED"}
            if job.status != "DONE":
                # the running queue leaves it out (bug hunt row 17a); after Stop now the list must not take it back
                # from the last queue's files either (B4 row 11) – so marked whether the queue runs or not
                queue.skip(context.scene, job.job_id)
            s.queue.remove(s.queue_index)
        s.queue_index = min(s.queue_index, max(0, len(s.queue) - 1))
        queue.tidy_queue_only(context.scene)
        return {"FINISHED"}


class FRESING_OT_queue_open(bpy.types.Operator):
    """Open the rendered file or folder"""

    bl_idname = "fresing.queue_open"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Open result"

    def execute(self, context):
        s = context.scene.fresing
        if not (0 <= s.queue_index < len(s.queue)):
            return {"CANCELLED"}
        out = s.queue[s.queue_index].output
        if not out or not os.path.exists(out):
            self.report({"WARNING"}, "Not rendered yet")
            return {"CANCELLED"}
        _open_path(out)
        return {"FINISHED"}


class FRESING_OT_open_file(bpy.types.Operator):
    """Opens the rendered picture or video in the program Windows uses for that kind of file"""

    bl_idname = "fresing.open_file"
    fr_client_view = "opens a file or a folder – changes nothing"
    bl_label = "Open"

    path: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        if not self.path or not os.path.exists(self.path):
            self.report({"WARNING"}, "The file is not there any more")
            return {"CANCELLED"}
        msg = files.open_path(self.path)              # task 0444: a plain line when no program opens it
        if msg:
            self.report({"WARNING"}, msg)
        return {"FINISHED"}


class FRESING_OT_show_in_folder(bpy.types.Operator):
    """Open the folder of this render, with the file selected"""

    bl_idname = "fresing.show_in_folder"
    fr_client_view = "opens a file or a folder – changes nothing"
    bl_label = "Show in folder"

    path: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        if not self.path or not os.path.exists(self.path):
            self.report({"WARNING"}, "The file is not there any more")
            return {"CANCELLED"}
        msg = files.show_in_folder(self.path)
        if msg:
            self.report({"WARNING"}, msg)
        return {"FINISHED"}


class FRESING_OT_queue_log(bpy.types.Operator):
    """Open the queue's log file (useful when a job failed)"""

    bl_idname = "fresing.queue_log"
    fr_client_view = "the render queue acts on the Client view's own project only (queue.may_change, own_only)"
    bl_label = "Open log"

    def execute(self, context):
        s = context.scene.fresing
        path = os.path.join(s.queue_dir, "log.txt") if s.queue_dir else ""
        if not path or not os.path.exists(path):
            return {"CANCELLED"}
        _open_path(path)
        return {"FINISHED"}


CLASSES = (
    FRESING_OT_report_select_new, FRESING_OT_report_clear,
    FRESING_OT_joint_add, FRESING_OT_joint_pick_axis, FRESING_OT_joint_remove, FRESING_OT_joint_swap,
    FRESING_OT_joint_flip,
    FRESING_OT_joint_axis_preset, FRESING_OT_joint_kind, FRESING_OT_joint_members, FRESING_OT_joint_value,
    FRESING_OT_joint_follow,
    FRESING_OT_pose_save, FRESING_OT_pose_apply, FRESING_OT_pose_update, FRESING_OT_pose_remove,
    FRESING_OT_pose_reset, FRESING_OT_explode,
    FRESING_OT_vis_save, FRESING_OT_vis_apply, FRESING_OT_vis_update, FRESING_OT_vis_remove,
    FRESING_OT_shot_save, FRESING_OT_shot_apply, FRESING_OT_shot_update, FRESING_OT_shot_remove,
    FRESING_OT_anim_add, FRESING_OT_anim_remove, FRESING_OT_block_add, FRESING_OT_block_remove,
    FRESING_OT_block_move, FRESING_OT_block_duplicate, FRESING_OT_block_target, FRESING_OT_anim_build,
    FRESING_OT_anim_fit_camera, FRESING_OT_anim_graph, FRESING_OT_anim_clear, FRESING_OT_anim_forget,
    FRESING_OT_anim_value_note, FRESING_OT_graph_back,
    FRESING_OT_joint_key, FRESING_OT_joint_key_here, FRESING_OT_joint_keys, FRESING_OT_joint_sits_on,
    FRESING_OT_joint_plus_way,
    FRESING_OT_queue_add, FRESING_OT_queue_start, FRESING_OT_queue_stop, FRESING_OT_time_test_esc, FRESING_OT_queue_remove,
    FRESING_OT_queue_start_later, FRESING_OT_queue_start_cancel, FRESING_OT_queue_start_now,
    FRESING_OT_queue_open, FRESING_OT_queue_log, FRESING_OT_open_file, FRESING_OT_show_in_folder,
)
