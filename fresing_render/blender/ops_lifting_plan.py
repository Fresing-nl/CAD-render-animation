"""Operators of 8 Lifting plan > Plan and drawings (task 0412): the 2D drawings as DXF; the printed plan (PDF) is the
Plan sheet button of ``ops_lifting`` (``fresing.lifting_plan_sheet``), which writes the PDF since this task."""

from __future__ import annotations

import os

import bpy
from bpy.props import BoolProperty

from . import lifting

LAST: dict = {"pdf": "", "dxf": "", "files": 0}       # this session's last exports (the panel's Show in folder)


class FRESING_OT_lifting_plan_dxf(bpy.types.Operator):
    """Writes the lift's 2D drawings as DXF files for CAD (Inventor, AutoCAD, LibreCAD): a plan view and a side view
    for every step, to scale in mm, with the radius, the heights, the tail swing, the outrigger spread and the
    clearance measured. They go into a folder next to the project's outputs, which then opens"""
    bl_idname = "fresing.lifting_plan_dxf"
    bl_label = "Drawings (DXF)…"
    bl_options = {"REGISTER"}

    show: BoolProperty(default=True, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context):
        return context.scene is not None and lifting.understood() and lifting.active_crane(context.scene) is not None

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
                                               f"({got['steps']} step{'s' if got['steps'] != 1 else ''}) in {got['folder']}")
        if self.show and not bpy.app.background:
            files.show_in_folder(got["files"][0] if got["files"] else got["folder"])
        self.report({"INFO"}, f"{n} DXF drawings written to {os.path.basename(got['folder'])}")
        return {"FINISHED"}


CLASSES = (FRESING_OT_lifting_plan_dxf,)
