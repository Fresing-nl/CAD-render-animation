"""Areas in 3 Looks > How worn, how dirty. Only the machine and its parts store choices."""

from __future__ import annotations

import math

import bpy
from bpy.props import EnumProperty, FloatProperty, IntProperty
from mathutils import Matrix, Vector

from ..core import condition as CO
from ..core import wear_areas as WA
from . import compat, condition, ops_condition, units_fields as UF, wear_areas as areas


def _root():
    return ops_condition.machine_of(bpy.context)


def _number(key, label, tip, index=None, low=0.):
    slider = key in ("delta", "age", "finish")
    cm = key in ("soft", "ragged")
    scale = 100. if slider or cm else 1.

    def get(_s):
        a = areas.active(_root())
        if not a:
            return 0.
        if key == "age":
            return a.get("age", 0.) * scale
        if key == "finish":
            return WA.finish_values(a)[index] * scale
        return (a[key] if index is None else a[key][index]) * scale

    def change(s, v):
        root = _root()
        rows, i = areas.read(root)
        if rows and not compat.blocked(s.id_data):
            if key == "age":
                WA.set_age(rows[i], v / scale)
            elif key == "finish":
                WA.set_finish(rows[i], index, v / scale)
            elif index is None:
                rows[i][key] = v / scale
            else:
                if key == "delta":
                    rows[i].pop("age", None)
                    rows[i].pop("finish", None)
                rows[i][key][index] = v / scale
            areas.save(s.id_data, root, rows, i)

    kw = dict(name=label, description=tip, options={"SKIP_SAVE"}, get=get, set=change)
    if slider:
        return FloatProperty(**kw, subtype="PERCENTAGE", min=-100. if key == "delta" else 0., max=100., precision=0)
    return UF.shown_in(FloatProperty(**kw, min=low, precision=2 if cm else 3), "size" if cm else "distance",
                       "cm" if cm else "m")


SCENE_PROPS = {
    "wear_area_age": _number("age", "New to old", "Set the age of this area. Moving this replaces its individual settings"),
    **{"wear_area_" + k: _number("finish", label,
       f"Set {label.lower()} here. Start at zero age to show just this finish", k)
       for k, (label, _, _) in WA.FINISHES.items()},
    "wear_area_soft": _number("soft", "Soft edge", "Spread the change across this width. Zero gives a sharp edge"),
    "wear_area_ragged": _number("ragged", "Ragged edge", "Break up the edge by this much. Zero leaves it even"),
    "wear_area_radius": _number("radius", "Radius", "Set the distance from the centre to the edge of the ball", low=.001),
    **{"wear_area_" + k: _number("delta", CO.SLIDER_LABELS[k],
        f"Add or take away {CO.SLIDER_TIPS[k]}. This replaces the age settings. Zero leaves this slider alone", i)
       for i, k in enumerate(CO.SLIDERS)},
    **{"wear_area_" + axis: _number("centre", axis.upper(),
        "Place the centre on the machine as drawn. Z is height above its origin", i, -1.e6)
       for i, axis in enumerate("xyz")},
    **{"wear_area_span_" + axis: _number("size", "Size " + axis.upper(),
        "Set the full width of the box along this axis of the machine", i, .001)
       for i, axis in enumerate("xyz")},
}


ACTIONS = {
    **WA.KINDS, **{k: (v[0], v[4]) for k, v in WA.PRESETS.items()},
    "PICK": ("Edit area", "Show the settings of this area"),
    "UP": ("Earlier", "Move this area up. Where they overlap the last change to each slider wins"),
    "DOWN": ("Later", "Move this area down to give it priority over the one below it"),
    "REMOVE": ("Remove area", "Take this area off the machine. The other areas stay"),
    "READ": ("Read water again", "Measure this area again after changing the sea or building another animation"),
}


class FRESING_OT_wear_area(bpy.types.Operator):
    """Change wear in one place on this machine. Each slider adds to or takes away from the ordinary wear"""

    bl_idname = "fresing.wear_area"
    bl_label = "Wear in one area"
    bl_options = {"UNDO", "INTERNAL"}

    action: EnumProperty(items=[(k, *v) for k, v in ACTIONS.items()], options={"SKIP_SAVE", "HIDDEN"})
    index: IntProperty(options={"SKIP_SAVE", "HIDDEN"})

    @classmethod
    def description(cls, context, props):
        return ACTIONS[props.action][1]

    def execute(self, context):
        from .ui_condition import picked
        scene, root, key = context.scene, ops_condition.machine_of(context), self.action
        if not root or compat.blocked(scene):
            return {"CANCELLED"}
        rows, i = areas.read(root)
        try:
            if key in WA.KINDS:
                areas.add(scene, root, key, picked(context))
            elif not rows:
                return {"CANCELLED"}
            elif key == "REMOVE":
                areas.remove(scene, root)
            elif key == "READ" and rows[i]["kind"] == "SEA":
                areas.rescan(scene, root)
            elif key in WA.PRESETS:
                WA.preset(rows[i], key)
                areas.save(scene, root, rows, i)
            elif key == "PICK" and 0 <= self.index < len(rows):
                areas.save(scene, root, rows, self.index, redraw=False)
            elif key in ("UP", "DOWN"):
                j = i + (1 if key == "DOWN" else -1)
                if not 0 <= j < len(rows):
                    return {"CANCELLED"}
                rows.insert(j, rows.pop(i))
                areas.save(scene, root, rows, j)
            else:
                return {"CANCELLED"}
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


def _outline(a, lo, hi):
    """Wire preview in the same machine coordinates as the shader."""
    c = Vector(a["centre"])
    if a["kind"] == "LEVEL":
        x, y = lo[:2]
        u, v = hi[:2]
        z = c.z
        ring = [(x, y, z), (u, y, z), (u, v, z), (x, v, z)]
        return [Vector(p) for pair in zip(ring, ring[1:] + ring[:1]) for p in pair]
    if a["kind"] == "BALL":
        points = []
        for axis in range(3):
            for i in range(48):
                for j in (i, i + 1):
                    t = j * math.tau / 48
                    p = [math.cos(t), math.sin(t)]
                    p.insert(axis, 0.)
                    points.append(c + Vector(p) * a["radius"])
        return points
    corners = [c + Vector([v * (.5 if i & (1 << j) else -.5) for j, v in enumerate(a["size"])]) for i in range(8)]
    return [corners[k] for i in range(8) for j in (1, 2, 4) if not i & j for k in (i, i + j)]


class FRESING_OT_wear_place(bpy.types.Operator):
    """Drag the outline in the view. Click or release over the machine to keep it, Esc to leave it where it was"""

    bl_idname = "fresing.wear_place"
    bl_label = "Place in view"
    bl_options = {"UNDO", "INTERNAL"}

    def invoke(self, context, event):
        self.root = ops_condition.machine_of(context)
        self.rows, self.i = areas.read(self.root)
        if not self.rows or compat.blocked(context.scene):
            return {"CANCELLED"}
        self.a = self.rows[self.i]
        if self.a["kind"] not in ("LEVEL", "BOX", "BALL"):
            return {"CANCELLED"}
        self.bounds = areas.bounds(self.root, condition.parts_of(context.scene, self.root))
        self.base = self.root.matrix_world @ Matrix(areas.axes(self.root).T)
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self._draw, (), "WINDOW", "POST_VIEW")
        context.window_manager.modal_handler_add(self)
        context.window.cursor_modal_set("CROSSHAIR")
        context.area.header_text_set("Drag to place    •    Release to keep    •    Esc to cancel")
        return {"RUNNING_MODAL"}

    def _draw(self):
        from . import maker_site_view, ui_colours
        points = [self.base @ p for p in _outline(self.a, *self.bounds)]
        maker_site_view._lines(points, (*ui_colours.palette().tick, 1.), 2.)

    def cancel(self, context):
        bpy.types.SpaceView3D.draw_handler_remove(self.handle, "WINDOW")
        context.window.cursor_modal_restore()
        if context.area:
            context.area.header_text_set(None)
            context.area.tag_redraw()

    def modal(self, context, event):
        from . import build, ops_lifting
        from bpy_extras.view3d_utils import region_2d_to_location_3d
        if event.type in ("ESC", "RIGHTMOUSE") or not context.area:
            self.cancel(context)
            return {"CANCELLED"}
        if event.type not in ("MOUSEMOVE", "LEFTMOUSE"):
            return {"RUNNING_MODAL"}
        ray = ops_lifting._region_ray(context, event)
        if ray is None:
            return {"RUNNING_MODAL"}
        region = next(r for r in context.area.regions if r.type == "WINDOW")
        xy = (event.mouse_x - region.x, event.mouse_y - region.y)
        hit, p, _, _, ob, _ = context.scene.ray_cast(context.evaluated_depsgraph_get(), *ray)
        if hit and build.model_root_of(ob) == self.root:
            # Convert from the posed part back into the original machine.
            local = Matrix(areas.axes(self.root) @ condition._drawn_place(ob, self.root, {})) @ ob.matrix_world.inverted_safe() @ p
        else:
            p = region_2d_to_location_3d(region, region.data, xy, self.base @ Vector(self.a["centre"]))
            local = self.base.inverted_safe() @ p
        if self.a["kind"] == "LEVEL":
            self.a["centre"][2] = local.z
        else:
            self.a["centre"] = list(local)
        context.area.tag_redraw()
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            self.cancel(context)
            areas.save(context.scene, self.root, self.rows, self.i)
            return {"FINISHED"}
        return {"RUNNING_MODAL"}


def _button(layout, key, **kw):
    kw.setdefault("text", ACTIONS[key][0])
    op = layout.operator("fresing.wear_area", **kw)
    op.action = key
    return op


def draw(layout, context):
    from .ui import fold, gap, hint
    scene, root = context.scene, ops_condition.machine_of(context)
    rows, i = areas.read(root)
    gap(layout)
    col = fold(layout, "fr_wear_areas", "Wear in one area", state=str(len(rows)) if rows else "")
    if col is None:
        return
    if root is None:
        hint(col, context, "Click a part of the machine first")
        return
    s = scene.fresing
    col.label(text=ops_condition.name_of(scene, root), icon="OBJECT_DATA")
    _button(col, "SEA", icon="ADD")
    grid = col.grid_flow(columns=2, row_major=True, even_columns=True, align=True)
    for k in ("LEVEL", "PARTS", "BOX", "BALL"):
        _button(grid, k)
    if not rows:
        return
    gap(col)
    stack = col.column(align=True)
    for j, item in enumerate(rows):
        label = WA.KINDS[item["kind"]][0]
        _button(stack, "PICK", text=f"{j+1}. {label}", depress=i == j).index = j
    row = col.row(align=True)
    for key, icon, enabled in (("UP", "TRIA_UP", i > 0), ("DOWN", "TRIA_DOWN", i < len(rows)-1)):
        sub = row.row(align=True)
        sub.enabled = enabled
        _button(sub, key, text="", icon=icon)
    _button(row, "REMOVE", icon="X")
    a = rows[i]
    box = col.box()
    if a["kind"] == "SEA":
        _button(box, "READ", icon="FILE_REFRESH")
    elif a["kind"] != "PARTS":
        box.operator("fresing.wear_place", icon="ORIENTATION_GLOBAL")
        if a["kind"] == "LEVEL":
            UF.prop(box, s, "wear_area_z", text="Height")
        else:
            for axis in "xyz":
                row = box.row(align=True)
                UF.prop(row, s, "wear_area_" + axis)
                if a["kind"] == "BOX":
                    UF.prop(row, s, "wear_area_span_" + axis)
            if a["kind"] == "BALL":
                UF.prop(box, s, "wear_area_radius")
    box.prop(s, "wear_area_age", slider=True)
    more = fold(box, "fr_wear_finishes", "More")
    if more is not None:
        sliders = more.column(align=True)
        for k in WA.FINISHES:
            sliders.prop(s, "wear_area_" + k, slider=True)
    grid = box.grid_flow(columns=2, row_major=True, even_columns=True, align=True)
    for k in WA.PRESETS:
        _button(grid, k, depress=a["profile"] == k)
    if more is not None or any(a["delta"]) or "age" not in a:
        box.label(text="Less or more than the rest")
        sliders = box.column(align=True)
        for k in CO.SLIDERS:
            sliders.prop(s, "wear_area_" + k, slider=True)
    if a["kind"] != "PARTS":
        UF.prop(box, s, "wear_area_soft")
        UF.prop(box, s, "wear_area_ragged")
    if any(a["delta"]):
        hint(col, context, "Last change to each slider wins. Zero leaves it alone.")
    else:
        hint(col, context, "For one finish, set age to zero and open More.")


CLASSES = (FRESING_OT_wear_area, FRESING_OT_wear_place)
