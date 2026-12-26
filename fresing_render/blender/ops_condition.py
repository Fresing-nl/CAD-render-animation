"""The ready ones, Brand new to Old and rusty (tasks 0807b, 0921a): the button of 3 Looks > How worn, how dirty
(``ui_condition.py``) and the rows in 8 Lifting plan. What it does is in ``condition.py``."""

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


def _menu(layout, what: str, choice, where: str) -> None:
    """One row: what it is, and a list of the ready ones that shows the one that counts now."""
    row = layout.row(align=True)
    row.label(text=what, icon="BRUSH_DATA")
    row.operator_menu_enum("fresing.condition", "level", text=choice.words()).machine = where


def draw_crane(layout, crane) -> None:
    """The row in 8 Lifting plan > Equipment; the sliders are in 3 Looks."""
    root = crane.root
    if root is not None:
        _menu(layout, "How worn", condition.Chosen(_scene(crane)).of(root)[0], root.name)


def draw_gear(layout, load) -> None:
    """The row of a load's lifting gear in 8 Lifting plan."""
    _menu(layout, "Gear: how worn", condition.Chosen(_scene(load)).load(load)[0], f"load:{load.name}")


def _scene(item):
    return item.id_data


class FRESING_OT_condition(bpy.types.Operator):
    """Makes it look brand new, used, old and rusty, dusty or muddy"""

    bl_idname = "fresing.condition"
    bl_label = "How worn"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    level: EnumProperty(name="How worn", items=[(k, CO.LABELS[k], CO.TIPS[k]) for k in CO.LEVELS], options={"SKIP_SAVE"})
    machine: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, props):
        return (CO.TIPS[CO.clean(props.level)] + ". Sets the sliders so; other machines and the material groups stay as they are. "
                "Rendered pictures show chipped edges, the Material preview does not")

    def execute(self, context):
        scene = context.scene
        name = ""
        if self.machine == "PANEL":                       # what the panel in 3 Looks is about
            from . import ui_condition
            t = ui_condition.target(context)
            if t.kind:
                name = t.name
                ui_condition.put(scene, t, CO.ready(self.level, ui_condition.now(scene, t)[0].differ))
        elif self.machine.startswith("load:"):
            from . import lifting
            ld = lifting.plan(scene).loads.get(self.machine[5:])
            if ld is not None:
                name = f"Lifting gear of {ld.name}"
                condition.set_gear(scene, ld, self.level)
        else:
            root = scene.objects.get(self.machine) if self.machine else machine_of(context)
            if root is not None:
                name = name_of(scene, root)
                condition.set_machine(scene, root, self.level)
        if not name:
            self.report({"WARNING"}, "Click a part of the machine first, then press it again.")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{name}: {CO.LABELS[self.level].lower()}")
        return {"FINISHED"}


CLASSES = (FRESING_OT_condition,)
