"""Buttons of "Lift a cable over" (task 0870d; the step's box in 6 Animation).

* **Cables, rack, crane…** (``fresing.cable_lift``): click the cable on its rack, the rack, the crane's hook (any part of the crane) and
  the quadrant it is laid over. After that **Next cable…** (the same with ``next``): one click on the next cable; it goes to the
  farthest quadrant that is still free, or – when the list says otherwise – to the one picked in the row.
* The times the app proposes (``fresing.cable_lift_times``), a cable off the list (``fresing.cable_lift_remove``).

The work is in ``cable_lift.add`` / ``add_next``; a refusal leaves nothing behind."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty

from ..core.words import plural
from . import build, cable_lift, paths
from .ops_drawn import _Picker, _name, _say


def step_here(context):
    """(animation, the chosen step when it is one of these, its set)."""
    from . import animation
    a = animation.active(context.scene)
    if a is None or not 0 <= a.blocks_index < len(a.blocks):
        return a, None, None
    b = a.blocks[a.blocks_index]
    return (a, b, cable_lift.get(context.scene, b.cable_lift)) if b.kind == cable_lift.KIND else (a, None, None)


def said(scene, item, row) -> str:
    it = paths.find(scene, row.name)
    what = f"'{_name(row.part)}'" if row.part is not None else "The cable on the rack"
    return (f"{what} goes over the quadrant of '{paths.label(it)}': {plural(len(item.rows), 'cable')}, "
            f"{cable_lift.seconds(item):.0f} s. Press Build & play")


class FRESING_OT_cable_lift(_Picker, bpy.types.Operator):
    """A crane lifts a cable from a rack over the machine. Click the cable on its rack (or the rack where it lies), then the rack, then
    the crane's hook (also on a crane set up inside the machine), then the quadrant or wheel it is laid over. A cable from the ground must run over that quadrant already"""

    bl_idname = "fresing.cable_lift"
    bl_label = "Lift a cable over"

    next: BoolProperty(name="Next cable", default=False, options={"SKIP_SAVE"},
                       description="One more cable from the same rack with the same crane: only the cable is clicked")

    @classmethod
    def description(cls, context, properties):
        if properties.next:
            return ("One more cable: click it on the rack. It goes over the quadrant farthest from the rack that has none yet, so no "
                    "cable is lifted over one that lies already")
        return " ".join(cls.__doc__.split())

    def invoke(self, context, event):
        _a, b, item = step_here(context)
        if self.next and item is None:
            _say(context, self, "Lift the first cable first", "WARNING")
            return {"CANCELLED"}
        if self.next and len(item.rows) >= cable_lift.LO.MOST:
            _say(context, self, f"A step lifts at most {cable_lift.LO.MOST} cables: add another step for the rest", "WARNING")
            return {"CANCELLED"}
        self._set, self._step = item.name if item is not None else "", b is not None
        return self._begin(context, self._next_prompt(context))

    def _next_prompt(self, context) -> str:
        n = len(getattr(self, "_clicks", []))
        if self.next:
            return "Click the next cable on the rack"
        return ("Click the cable on its rack", "Click the rack it lies on", "Click the crane's hook, or any part of the crane",
                "Click the quadrant or wheel the cable is laid over")[min(n, 3)]

    def _take_back(self):
        if getattr(self, "_pending", None):
            self._pending = None
        else:
            super()._take_back()

    def _click(self, context, ob, index, loc, normal):
        self._pending = None
        n = len(self._clicks)
        try:
            if n == 2 and not self.next:
                if not cable_lift.lifting_root(context.scene, ob):
                    from . import quick_crane
                    try:
                        rows = quick_crane.chain(context.scene, ob)
                    except ValueError as exc:
                        self._status(context, str(exc), alert=True)
                        return {"RUNNING_MODAL"}
                    self._pending = (ob.name, index, loc, normal)
                    names = ", ".join(f"{r}: {j}" for j, r in rows)
                    self._status(context, names + ". Enter adds this crane to Lifting equipment without a chart. Esc cancels.")
                    return {"RUNNING_MODAL"}
            elif n == 3:
                cable_lift._check_cable(context.scene, None, ob, loc)
            elif build.model_root_of(ob) is not None and cable_lift.lifting_root(context.scene, ob):
                self._status(context, f"'{_name(ob)}' belongs to a crane. {self._next_prompt(context)}", alert=True)
                return {"RUNNING_MODAL"}
            elif n == 1:
                cable_lift.rack_at(context.scene, ob)
            elif cable_lift._of_machine(context.scene, ob):
                raise cable_lift.CableLiftError(f"'{_name(ob)}' belongs to the machine.")
        except cable_lift.CableLiftError as exc:
            self._status(context, f"{exc} {self._next_prompt(context)}", alert=True)
            return {"RUNNING_MODAL"}
        self._clicks.append((ob.name, index, loc, normal))
        if self.next or len(self._clicks) == 4:
            return self._finish(context)
        self._status(context, f"'{_name(ob)}' taken. " + self._next_prompt(context))
        return {"RUNNING_MODAL"}

    def _enter(self, context):
        if len(self._clicks) == 2 and getattr(self, "_pending", None):
            # Its own undo step: Esc at the quadrant cancels the cable, not the confirmed crane.
            try:
                if "FINISHED" not in bpy.ops.fresing.crane_from_hook("EXEC_DEFAULT", True, hook=self._pending[0]):
                    return {"RUNNING_MODAL"}
            except RuntimeError as exc:
                self._status(context, str(exc), alert=True)
                return {"RUNNING_MODAL"}
            self._clicks.append(self._pending)
            self._pending = None
            self._status(context, "Crane added. " + self._next_prompt(context))
            return {"RUNNING_MODAL"}
        self._status(context, "Not yet: " + self._next_prompt(context)[0].lower() + self._next_prompt(context)[1:])
        return {"RUNNING_MODAL"}

    def _make(self, context):
        scene = context.scene
        spots = []
        for name, _poly, loc, _normal in self._clicks:
            ob = scene.objects.get(name)
            if ob is None:
                raise paths.PathError("A part you clicked is gone: start again.")
            spots.append((ob, loc))
        a, b, _item = step_here(context)
        try:
            if self.next:
                item = cable_lift.get(scene, self._set)
                if item is None:
                    raise paths.PathError("The step is gone: add it again.")
                row, notes = cable_lift.add_next(scene, item, spots[0])
            else:
                cable, rack, hook, quad = spots
                item, notes = cable_lift.add(scene, cable, cable_lift.rack_at(scene, rack[0]), cable_lift.crane_at(scene, hook[0]), quad,
                                             (a, b) if b is not None and self._step else None)
                row = item.rows[0]
        except (cable_lift.CableLiftError, ValueError, RuntimeError) as exc:
            raise paths.PathError(str(exc)) from None
        message = said(scene, item, row)
        cable_lift.tidy(scene)
        for note in notes:
            self.report({"WARNING"}, note)
        _say(context, self, message)
        return {"FINISHED"}


class FRESING_OT_cable_lift_remove(bpy.types.Operator):
    """Takes the chosen cable off the list: it is not lifted any more and lies over its quadrant from the first picture. Nothing of the
    model is deleted"""

    bl_idname = "fresing.cable_lift_remove"
    bl_label = "Remove cable from the step"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        item = step_here(context)[2] if getattr(context.scene, "fresing", None) else None
        return item is not None and len(item.rows) > 0

    def execute(self, context):
        item = step_here(context)[2]
        cable_lift.remove_row(context.scene, item, item.rows_index)
        return {"FINISHED"}


class FRESING_OT_cable_lift_order(bpy.types.Operator):
    """Moves the chosen cable one place in the order they are lifted in"""

    bl_idname = "fresing.cable_lift_order"
    bl_label = "Lift earlier or later"
    bl_options = {"REGISTER", "UNDO"}

    up: BoolProperty(name="Earlier", default=True, options={"SKIP_SAVE"}, description="One place earlier; off: one place later")

    @classmethod
    def poll(cls, context):
        item = step_here(context)[2] if getattr(context.scene, "fresing", None) else None
        return item is not None and len(item.rows) > 1

    def execute(self, context):
        item = step_here(context)[2]
        i = item.rows_index
        j = i - 1 if self.up else i + 1
        if not 0 <= j < len(item.rows):
            return {"CANCELLED"}
        item.rows.move(i, j)
        item.rows_index = j
        cable_lift.retime_all(context.scene)
        cable_lift.changed(context.scene)
        return {"FINISHED"}


class FRESING_OT_cable_lift_times(bpy.types.Operator):
    """Works out how long the hook needs from the way it goes: about 2 m/s empty and 1.3 m/s with a cable, and writes those times into
    every row. Your own times are replaced"""

    bl_idname = "fresing.cable_lift_times"
    bl_label = "Propose the times again"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        item = step_here(context)[2] if getattr(context.scene, "fresing", None) else None
        return item is not None and len(item.rows) > 0

    def execute(self, context):
        item = step_here(context)[2]
        try:
            w = cable_lift.propose(context.scene, item)
        except (cable_lift.CableLiftError, ValueError, RuntimeError) as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        for note in w.notes:
            self.report({"WARNING"}, note)
        _say(context, self, f"{plural(len(item.rows), 'cable')} in {cable_lift.seconds(item):.0f} s. Press Build & play")
        return {"FINISHED"}


CLASSES = (FRESING_OT_cable_lift, FRESING_OT_cable_lift_remove, FRESING_OT_cable_lift_order, FRESING_OT_cable_lift_times)
