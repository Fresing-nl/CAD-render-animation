"""Task 0760: the buttons Split into its bodies… and One part again… (right-click in the 3D view, a part's row in
2 Structure). Each opens a window that says what happens – and what cannot be carried – before OK; the work is
``bodies.run`` (a model update on the same stored import)."""

from __future__ import annotations

import bpy
from bpy.props import StringProperty

from ..core import bodies as B
from ..core.words import plural
from . import bodies, build, form_window


def _part_of(context, name: str):
    ob = bpy.data.objects.get(name) if name else context.active_object
    if ob is None or ob.name not in context.scene.objects:
        return None
    return ob


def _note(context, msg: str) -> None:
    context.scene.fresing.last_message = msg


TAKEN_OFF = "The built animation was taken off: Build again"


class _Body:
    part: StringProperty(name="Part", options={"SKIP_SAVE", "HIDDEN"})
    lines: StringProperty(options={"SKIP_SAVE", "HIDDEN"})     # the window's text, worked out once at invoke

    @classmethod
    def poll(cls, context):
        from . import lock
        if getattr(context.scene, "fresing", None) is None:
            return False
        if lock.ON[0]:
            cls.poll_message_set(lock.MESSAGE)
            return False
        return True

    def _wrap_lines(self, context, lines) -> None:
        from .ui import wrap
        for line in lines:
            wrap(self.layout, context, line)


NOT_CARRIED = "Not carried over: "
LOST = "Lost – it hangs on one body alone: "


def _split_lines(context, ob) -> list:
    name = ob.get(build.PROP_NAME, ob.name)
    solids = bodies.solid_count(ob)
    _parts, small = bodies.parts_made(ob)
    copies = len(bodies._copies(context.scene, ob))
    lines = []
    if small:                                    # the number first: a question, not a surprise
        lines.append(f"{name} has {solids:,} bodies. The {B.LIMIT:,} biggest become parts of their own, the "
                     f"{small:,} smallest one part \"{name} {B.SMALL}\". So many parts make the project "
                     "slower – Cancel keeps it one part.")
    lines.append(f"It becomes a sub-assembly of the same name, in the same place, with a part per body: the body's own "
                 f"name from the file, else \"{name} body 1\", \"… body 2\" …, biggest first; loose surfaces stay "
                 "together as one part")
    if copies > 1:
        lines.append(f"Every copy of it splits the same way ({plural(copies, 'copy', 'copies')})")
    lines.append("Its joints, cables, place, poses and steps stay on the sub-assembly; painted faces, logos and labels "
                 "go to the body under them")
    lost = bodies.losses(context.scene, ob, True)
    if lost:
        lines.append(NOT_CARRIED + "; ".join(lost))
    film = bodies.film_line(context.scene)
    if film:
        lines.append(film)
    return lines


def _join_lines(context, ob) -> list:
    lines = ["What is on the sub-assembly (joints, cables, place, poses, steps) goes to the one part; painted faces "
             "and logos go back onto it, labels too. Its bodies' own names and looks from the sorting rules go: the "
             "part is sorted as one again"]
    copies = len(bodies._copies(context.scene, ob))
    if copies > 1:
        lines.append(f"Every copy of it becomes one part again ({plural(copies, 'copy', 'copies')})")
    lost = bodies.losses(context.scene, ob, False)
    if lost:
        lines.append(LOST + "; ".join(lost))      # all of it, however long
    else:
        lines.append("Nothing hangs on one body alone: nothing of your work is lost")
    film = bodies.film_line(context.scene)
    if film:
        lines.append(film)
    return lines


class FRESING_OT_split_bodies(_Body, bpy.types.Operator):
    """Makes a part that is made of several bodies (a supplier's machine sent as one part) a sub-assembly of the same
    name with a part per body, each with its own look, joint or label. A window says how many parts it makes and what
    cannot come along first. One part again (right-click a body) undoes it; Ctrl+Z too"""

    bl_idname = "fresing.split_bodies"
    fr_form = "window"
    bl_label = "Split into its bodies…"
    bl_options = {"REGISTER", "UNDO"}

    def _target(self, context):
        ob = _part_of(context, self.part)
        if ob is not None and ob.get(build.PROP_KIND) != "part":
            ob = None
        return ob

    def invoke(self, context, event):
        ob = self._target(context)
        why = bodies.why_not(ob)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        self.part = ob.name
        n, _small = bodies.parts_made(ob)
        self.lines = "\n".join(_split_lines(context, ob))
        title = f"Split {ob.get(build.PROP_NAME, ob.name)} into {plural(n, 'part')}"
        return form_window.open(self, context, width=460, height=320, title=title, confirm="Split",
                                icon="MOD_EXPLODE")

    def draw(self, context):
        layout = self.layout
        ob = self._target(context)
        if ob is None:
            layout.label(text="It is not there any more: close this window")
            return
        name = ob.get(build.PROP_NAME, ob.name)
        layout.label(text=f"{name}: {plural(bodies.body_count(ob), 'body', 'bodies')}", icon="MOD_EXPLODE")
        self._wrap_lines(context, (self.lines or "\n".join(_split_lines(context, ob))).split("\n"))

    def execute(self, context):
        ob = self._target(context)
        why = bodies.why_not(ob)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        from . import reimport
        name = ob.get(build.PROP_NAME, ob.name)
        film = bodies.film_line(context.scene)
        lost = bodies.losses(context.scene, ob, True)          # asked before: afterwards it is not there to name
        try:
            bodies.run(context, ob, True)
        except reimport.UpdateFailed as exc:
            msg = f"Split into its bodies failed: {exc}"
            _note(context, msg)
            self.report({"ERROR"}, msg)
            return {"CANCELLED"}
        made = _first_split(context.scene, name)
        n = int(made.get(bodies.SPLIT, 0)) if made is not None else 0
        msg = f"{name} is split into {plural(n, 'part')}, one per body. One part again (right-click a body) undoes it"
        if film:
            msg += f". {TAKEN_OFF}"
        if lost:
            msg += f". {NOT_CARRIED}{'; '.join(lost)}"
        context.scene.fresing.report_title = msg
        _note(context, msg)
        self.report({"WARNING"} if lost else {"INFO"}, msg)
        return {"FINISHED"}


def _first_split(scene, name: str):
    return next((o for o in scene.objects if bodies.is_split(o) and o.get(build.PROP_NAME) == name), None)


class FRESING_OT_one_part_again(_Body, bpy.types.Operator):
    """Makes a part that was split into its bodies one part again, as the file has it. A window lists what hangs on
    one body alone (a joint, a cable, a label …) and is lost first; painted faces and logos go back onto the part.
    Ctrl+Z brings the split back"""

    bl_idname = "fresing.one_part_again"
    fr_form = "window"
    bl_label = "One part again…"
    bl_options = {"REGISTER", "UNDO"}

    def _target(self, context):
        ob = _part_of(context, self.part)
        if ob is None:
            return None
        return ob if bodies.is_split(ob) else bodies.split_parent(ob)

    def invoke(self, context, event):
        ob = self._target(context)
        if ob is None:
            self.report({"WARNING"}, "Pick a part that was split into its bodies (or the sub-assembly it became)")
            return {"CANCELLED"}
        why = bodies.why_not_join(ob)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        self.part = ob.name
        self.lines = "\n".join(_join_lines(context, ob))
        return form_window.open(self, context, width=460, height=300,
                                title=f"{ob.get(build.PROP_NAME, ob.name)}: one part again", confirm="One part",
                                icon="MESH_CUBE")

    def draw(self, context):
        layout = self.layout
        ob = self._target(context)
        if ob is None:
            layout.label(text="It is not there any more: close this window")
            return
        name = ob.get(build.PROP_NAME, ob.name)
        layout.label(text=f"{name}: {plural(int(ob.get(bodies.SPLIT, 0)), 'part')} become one", icon="MESH_CUBE")
        self._wrap_lines(context, (self.lines or "\n".join(_join_lines(context, ob))).split("\n"))

    def execute(self, context):
        ob = self._target(context)
        if ob is None:
            self.report({"WARNING"}, "It is not there any more")
            return {"CANCELLED"}
        why = bodies.why_not_join(ob)
        if why:
            self.report({"WARNING"}, why)
            return {"CANCELLED"}
        from . import reimport
        name = ob.get(build.PROP_NAME, ob.name)
        film = bodies.film_line(context.scene)
        lost = bodies.losses(context.scene, ob, False)
        try:
            out = bodies.run(context, ob, False)
        except reimport.UpdateFailed as exc:
            msg = f"One part again failed: {exc}"
            _note(context, msg)
            self.report({"ERROR"}, msg)
            return {"CANCELLED"}
        msg = f"{name} is one part again. Ctrl+Z brings the split back"
        if film:
            msg += f". {TAKEN_OFF}"
        if lost:
            msg += f". {LOST}{'; '.join(lost)}"
        if out["also_lost"]:                     # the comparison of before and after found more than the window named
            msg += f". {bodies.ALSO_LOST}{'; '.join(out['also_lost'])}"
        context.scene.fresing.report_title = msg
        _note(context, msg)
        self.report({"WARNING"} if lost or out["also_lost"] else {"INFO"}, msg)
        return {"FINISHED"}


CLASSES = (FRESING_OT_split_bodies, FRESING_OT_one_part_again)
