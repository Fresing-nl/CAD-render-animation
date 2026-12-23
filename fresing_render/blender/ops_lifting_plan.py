"""Operators of 8 Lifting plan > Plan and drawings (task 0412): the 2D drawings as DXF; the printed plan (PDF) is the
Plan sheet button of ``ops_lifting`` (``fresing.lifting_plan_sheet``), which writes the PDF since this task."""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty, EnumProperty

from . import lifting

LAST: dict = {"pdf": "", "dxf": "", "files": 0}       # this session's last exports (the panel's Show in folder)


class FRESING_OT_lifting_plan_dxf(bpy.types.Operator):
    """Writes the lift's 2D drawings as DXF files for CAD (Inventor, AutoCAD, LibreCAD): a plan view and a side view
    for every step, to scale in mm, with the radius, the heights, the tail swing, the outrigger spread and the
    clearance measured. They go into a folder next to the project's outputs, which then opens. For a load in a
    multi-crane lift: a plan and a side view at each of the lift's events"""
    bl_idname = "fresing.lifting_plan_dxf"
    fr_try_gate = "writes the model out to a file"  # task 0777
    bl_label = "Drawings (DXF)…"
    bl_options = {"REGISTER"}

    show: BoolProperty(default=True, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        if context.scene is None or not lifting.understood():
            return False
        from . import lifting_multi_plan                           # task 0612: a multi-crane lift's load needs no
        return (lifting.active_crane(context.scene) is not None      # crane picked in the list
                or lifting_multi_plan.lift_of(context.scene) is not None)

    def execute(self, context):
        from . import files, lifting_plan
        try:
            got = lifting_plan.write_dxf(context.scene)
        except (ValueError, OSError, lifting.LR.ReachError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        LAST.update(dxf=got["folder"], files=len(got["files"]))
        n = len(got["files"])
        lifting.plan(context.scene).message = (f"Drawings: {n} DXF file{'s' if n != 1 else ''} "
                                               f"({lifting_plan.count_words(got)}) in {got['folder']}")
        if self.show and not bpy.app.background:
            files.show_in_folder(got["files"][0] if got["files"] else got["folder"])
        self.report({"INFO"}, f"{n} DXF drawings written to {os.path.basename(got['folder'])}")
        return {"FINISHED"}


class FRESING_OT_lifting_signoff_today(bpy.types.Operator):
    """Writes today's date into this sign-off box of the plan sheet (Prepared by, Checked by or Approved by). Change it by hand
    if you sign on another day"""
    bl_idname = "fresing.lifting_signoff_today"
    bl_label = "Today"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    role: EnumProperty(items=[("prepared", "Prepared", ""), ("checked", "Checked", ""), ("approval", "Approved by", "")],
                       options={"SKIP_SAVE"})

    def execute(self, context):
        import datetime
        setattr(lifting.plan(context.scene), f"{self.role}_on", datetime.date.today().isoformat())
        return {"FINISHED"}


KIND_ITEMS = [("power", "Power line", "Mark the selected parts as a power line: the power-line distance applies"),
              ("machine", "Machine", "Mark the selected parts as a machine (another crane, a vehicle): the machine "
                                     "distance applies"),
              ("structure", "Structure", "Mark the selected parts as a structure (a building, a wall, a stack): the "
                                         "load-to-structure distance applies"),
              ("AUTO", "By name", "Take the mark off: the app decides again – another crane's part is a machine, a "
                                  "part named like a power line (power line, overhead line, kV …) is a power line, "
                                  "everything else a structure")]


class FRESING_OT_lifting_clear_kind(bpy.types.Operator):
    """Marks the selected parts as a power line, a machine or a structure for the clearance check: each kind has its
    own distance needed (Clearance & zones). By name takes the mark off again"""
    bl_idname = "fresing.lifting_clear_kind"
    bl_label = "Mark as"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Kind", items=KIND_ITEMS, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return lifting.understood() and bool(context.selected_objects)

    def execute(self, context):
        from . import lifting_zones as LZ
        n = 0
        for ob in context.selected_objects:
            if ob.type != "MESH":
                continue
            if self.kind == "AUTO":
                if LZ.KIND_TAG in ob:
                    del ob[LZ.KIND_TAG]
            else:
                ob[LZ.KIND_TAG] = self.kind
            n += 1
        if not n:
            self.report({"WARNING"}, "Select the parts to mark first (in the view or under 2 Structure)")
            return {"CANCELLED"}
        LZ.changed(context.scene)
        words = dict((k, t) for k, t, _d in KIND_ITEMS)[self.kind].lower()
        msg = (f"{n} part{'s' if n != 1 else ''} marked as {words}" if self.kind != "AUTO"
               else f"{n} part{'s' if n != 1 else ''}: kind by name again")
        lifting.plan(context.scene).message = f"Clearance: {msg}."
        self.report({"INFO"}, msg)
        return {"FINISHED"}


CLASSES = (FRESING_OT_lifting_plan_dxf, FRESING_OT_lifting_signoff_today, FRESING_OT_lifting_clear_kind)
