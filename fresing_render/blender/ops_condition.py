"""New, Slightly worn, Worn out (task 0807b): the button, in 3 Looks for any machine and in 8 Lifting plan > Equipment for
the crane picked there. What it does is in ``condition.py``."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, StringProperty

from ..core import condition as CO
from . import build, condition


def machine_of(context):
    """The machine the buttons in 3 Looks are about: the model of the picked part, else the only model there is."""
    ob = context.active_object
    if ob is not None and (ob.get(build.PROP_KIND) or ob.get(build.PROP_ROOT)):
        root = build.model_root_of(ob)
        if root is not None:
            return root
    from . import panel_cache
    roots = panel_cache.model_roots(context.scene)
    return roots[0] if len(roots) == 1 else None


def name_of(scene, root) -> str:
    from . import lifting
    c = lifting.crane_of_root(scene, root)
    return c.name if c is not None else str(root.get(build.PROP_NAME) or root.name)


def buttons(layout, root) -> None:
    now = condition.level_of(root)
    row = layout.row(align=True)
    row.enabled = root is not None
    for level in CO.LEVELS:
        op = row.operator("fresing.condition", text=CO.LABELS[level], depress=root is not None and level == now)
        op.level, op.machine = level, root.name if root is not None else ""


def draw_looks(layout, context) -> None:
    """The row in 3 Looks: always there, always as high."""
    root = machine_of(context)
    col = layout.column(align=True)
    what = name_of(context.scene, root) if root is not None else "click a part of the machine first"
    col.label(text=f"Condition: {what}", icon="BRUSH_DATA")
    buttons(col, root)


def draw_crane(layout, crane) -> None:
    col = layout.column(align=True)
    col.label(text="Condition")
    buttons(col, crane.root)


class FRESING_OT_condition(bpy.types.Operator):
    """Makes the whole machine look new, slightly worn or worn out"""

    bl_idname = "fresing.condition"
    bl_label = "Condition"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    level: EnumProperty(name="Condition", items=[(k, CO.LABELS[k], CO.TIPS[k]) for k in CO.LEVELS], options={"SKIP_SAVE"})
    machine: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, props):
        return (CO.TIPS[CO.clean(props.level)] + ". For the whole machine; other machines and the material groups stay as they "
                "are. Rendered pictures show chipped edges, the Material preview does not")

    def execute(self, context):
        root = context.scene.objects.get(self.machine) if self.machine else machine_of(context)
        if root is None:
            self.report({"WARNING"}, "Click a part of the machine first, then press it again.")
            return {"CANCELLED"}
        condition.set_machine(context.scene, root, self.level)
        self.report({"INFO"}, f"{name_of(context.scene, root)}: {CO.LABELS[self.level].lower()}")
        return {"FINISHED"}


CLASSES = (FRESING_OT_condition,)
