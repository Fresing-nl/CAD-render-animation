"""Outdoor > Building from a shape. Wire preview only until the last click."""
from __future__ import annotations

import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty
from mathutils import Vector

from ..core import block_body as body, block_building as bb, building_styles as styles
from ..core.building import BuildingError
from . import maker_blocks as blocks, maker_site_view as view, maker_window as window
from .ops_maker_plan import _ViewTool
from . import units_fields as units

# Blender saves the enum by number. Adding a style file must not shift older choices.
STYLE_ORDER = ("coast_light", "es_andalucia", "field_shed", "gb_byelaw", "gb_thirties",
               "it_old_town", "liquid_store", "nl_seventies", "nl_thirties", "nl_today",
               "pt_azulejo", "quay_office", "round_store", "sheet_depot", "town_campus",
               "town_gallery", "town_ribbon")
STYLES = [(key, styles.raw(key)["name"], styles.raw(key)["about"])
          for key in (*STYLE_ORDER, *(s for s in styles.ids() if s not in STYLE_ORDER))]
FINISHES = [("auto", "As built", "Use the building's own style again"),
            ("blank", "Blank", "Close the openings on this storey"),
            ("glass", "Glass", "Use full height panes across this storey"),
            ("shop", "Shop", "Fit display windows on this storey"),
            ("gate", "Gate", "Fit loading gates on the ground floor"), *STYLES]
MAKER_PROPS = {
    "block_kind": EnumProperty(name="Kind", description="Choose the building use or let its size decide",
                               items=[("guess", "Kind", "Use the shape's size")] +
                               [(k, v, f"Use the storeys and bays of a {v.lower()}") for k, v in bb.KINDS.items()]),
    "block_style": EnumProperty(name="Style", description="Choose the windows and materials or use the place",
                                items=[("guess", "Style", "Use the kind and country"), *STYLES]),
    "block_pick": StringProperty(name="Building", description="The building to extend or remove"),
    "block_side": StringProperty(name="Side", description="The wall and floor picked in the view"),
    "block_radius": units.shown_in(FloatProperty(name="Round corner", min=0, max=200, unit="LENGTH",
                                  description="Round the lower right corner of the new footprint by this radius"), "distance"),
    "block_rise": units.shown_in(FloatProperty(name="Roof rise", min=0, max=50, unit="LENGTH",
                                description="Raise the back of the new roof by this much"), "distance"),
}


def draw(col, context, more):
    mk = context.scene.fresing.maker
    row = col.row(align=True)
    row = row.split(factor=.49, align=True)
    row.operator("fresing.shape_building_tool", text="Building from a shape", icon="GREASEPENCIL").action = "DRAW"
    row = row.row(align=True)
    row.prop(mk, "block_kind", text="")
    row.prop(mk, "block_style", text="")
    if not more:
        return
    row = col.row(align=True)
    units.prop(row, mk, "block_radius", text="Radius")
    units.prop(row, mk, "block_rise")
    row = col.row(align=True)
    for action, title in (("MESH", "Pick mesh"), ("MAP", "Replace map house")):
        row.operator("fresing.shape_building_tool", text=title).action = action
    row = col.row(align=True)
    for action, title in (("ADD", "Add block"), ("TOP", "On roof"), ("PULL", "Pull side"), ("SIDE", "Pick side")):
        row.operator("fresing.shape_building_tool", text=title).action = action
    ob = blocks.picked(context.scene)
    row = col.row(align=True)
    row.label(text=ob.name if ob else "Pick a side first")
    sub = row.row(align=True)
    sub.enabled = bool(ob and mk.block_side)
    sub.operator_menu_enum("fresing.shape_building_finish", "finish", text="Side and storey")
    sub = row.row(align=True)
    sub.enabled = bool(ob)
    sub.operator("fresing.shape_building_remove", text="", icon="TRASH")
    from . import ops_own_opening
    ops_own_opening.draw(col, context)


def _done(op, result):
    ob, notes = result
    op.report({"WARNING"} if notes else {"INFO"}, " ".join(notes) or f"{ob.name} is ready.")
    window.redraw()
    return {"FINISHED"}


class FRESING_OT_shape_building_finish(bpy.types.Operator):
    """Change this side on the picked floor. It keeps the choice when its size changes"""

    bl_idname = "fresing.shape_building_finish"
    bl_label = "Side and storey"
    bl_options = {"UNDO", "INTERNAL"}
    finish: EnumProperty(name="Finish", items=FINISHES, description="Choose the wall on this storey")

    def execute(self, context):
        scene = context.scene
        ob, key = blocks.picked(scene), scene.fresing.maker.block_side
        if not ob or not key:
            return {"CANCELLED"}
        try:
            data = blocks.read(ob)
            if self.finish == "auto":
                data["edits"].pop(key, None)
            else:
                data["edits"][key] = self.finish
            result = blocks.build(scene, data, ob)
            blocks.choose(scene, ob, key)
            return _done(self, result)
        except (ValueError, RuntimeError) as e:
            self.report({"WARNING"}, str(e))
            return {"CANCELLED"}


class FRESING_OT_shape_building_remove(bpy.types.Operator):
    """Remove this building and show its original mesh again if it had one"""

    bl_idname = "fresing.shape_building_remove"
    bl_label = "Remove building"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        ob = blocks.picked(context.scene)
        if not ob:
            return {"CANCELLED"}
        try:
            blocks.remove(context.scene, ob)
        except (ValueError, RuntimeError) as e:
            self.report({"WARNING"}, str(e))
            return {"CANCELLED"}
        return {"FINISHED"}


MESSAGES = {
    "DRAW": "Click two opposite ground corners, then lift the roof and click",
    "ADD": "Click two corners beside the picked building, then lift and click",
    "TOP": "Click a flat roof, then the opposite corner and the height",
    "MESH": "Click a closed mesh or STEP block. Remove the building to show the original again",
    "MAP": "Click an empty map house to replace it with an editable building. Ctrl+Z restores it",
    "SIDE": "Click a wall or window, then choose Side and storey",
    "PULL": "Click a side or roof, move it and click again",
}


def _preview(tool):
    if window.is_view(bpy.context) and tool.lines:
        view._lines(tool.lines, (*view.LIGHT, 1.), 2.)


def _wire(block, level):
    v = [tuple((x, y, z+level)) for x, y, z in block["v"]]
    return [v[i] for tri in block["t"] for i in (tri[0], tri[1], tri[1], tri[2], tri[2], tri[0])]


class FRESING_OT_shape_building_tool(_ViewTool, bpy.types.Operator):
    """Draw a building in the view. Click two opposite corners and pull up, then click to finish"""

    bl_idname = "fresing.shape_building_tool"
    bl_label = "Building from a shape"
    bl_options = {"UNDO", "INTERNAL"}
    action: EnumProperty(items=[(k, k.title(), v) for k, v in MESSAGES.items()], name="Action",
                         description="How to draw or change the building")

    @classmethod
    def description(cls, context, properties):
        return MESSAGES.get(properties.action, cls.__doc__)

    def invoke(self, context, event):
        self._area = window.area_of(window.window_of(context))
        if not self._area:
            return {"CANCELLED"}
        self.ob = blocks.picked(context.scene) if self.action == "ADD" else None
        if self.action == "ADD" and not self.ob:
            self.report({"INFO"}, "Pick a side of the building to extend first.")
            return {"CANCELLED"}
        self.data = blocks.read(self.ob) if self.ob else None
        self.start_point = self.end_point = self.side = None
        self.base, self.level_z = 0., self.ob.location.z if self.ob else 0.
        self.lines = []
        self.handler = bpy.types.SpaceView3D.draw_handler_add(_preview, (self,), "WINDOW", "POST_VIEW")
        context.window_manager.modal_handler_add(self)
        window.say(MESSAGES[self.action] + " · Esc stops")
        return {"RUNNING_MODAL"}

    def cancel(self, context):
        if self.handler:
            bpy.types.SpaceView3D.draw_handler_remove(self.handler, "WINDOW")
            self.handler = None
        window.done()

    def modal(self, context, event):
        if self.stops(event) or not window.window_of(context):
            self.cancel(context)
            return {"CANCELLED"}
        if self.passes(event):
            return {"PASS_THROUGH"}
        click = event.type == "LEFTMOUSE" and event.value == "PRESS"
        if not click and event.type != "MOUSEMOVE":
            return {"RUNNING_MODAL"}
        try:
            spot = view._spot(event, self._area)
            if spot is None:
                return {"RUNNING_MODAL"}
            result = self._event(context, event, view._ray(spot), click)
            if result:
                self.cancel(context)
                return _done(self, result)
        except (ValueError, RuntimeError, ReferenceError, KeyError, IndexError) as e:
            if click or isinstance(e, ReferenceError):
                self.cancel(context)
                self.report({"WARNING"}, str(e))
                return {"CANCELLED"}
            window.say(str(e), bad=True)
        return {"RUNNING_MODAL"}

    def _event(self, context, event, ray, click):
        scene = context.scene
        mk = scene.fresing.maker
        if self.action == "MAP":
            if click:
                hit = view.under(scene, ray)
                return blocks.from_map(scene, hit[0] if hit else None)
            return
        if self.action == "PULL" and self.side:
            return self._pull(scene, event, click)
        if self.action not in ("DRAW", "ADD") and self.start_point is None:
            if not click:
                return
            hit, loc, normal, face, ob, _ = scene.ray_cast(context.evaluated_depsgraph_get(), *ray)
            if not hit:
                raise BuildingError("Click a building or a block in the view.")
            if self.action == "MESH":
                return blocks.from_mesh(context, ob)
            if blocks.BODY not in ob:
                raise BuildingError("Click a building made from a shape.")
            self.ob, self.data, self.level_z = ob, blocks.read(ob), ob.location.z
            name, _ = blocks.buildings.place(ob, face)
            key = name.split("/")[0]
            self.side = ".".join(key.split(".")[:2])
            surface = next((f for f in body.envelope(self.data["blocks"]) if f.key == self.side), None)
            if surface is None:
                raise BuildingError("Pick a wall, window or roof of the building.")
            if self.action == "SIDE":
                if key.count(".") != 2:
                    raise BuildingError("Pick a full storey on the wall or one of its windows.")
                blocks.choose(scene, ob, key.split("~")[0], name if name.count("/") == 3 else "")
                return ob, ["Choose Side and storey to change this row."]
            if self.action == "PULL":
                self.axis, self.anchor = Vector(surface.normal), loc
                self.mouse = Vector((event.mouse_x, event.mouse_y))
                window.say("Move along the side's normal and click · Esc puts it back")
                return
            if surface.normal[2] < .99999:
                raise BuildingError("Start this block on a flat roof.")
            self.base = float(surface.centre[2])
            self.start_point = self._snap(loc[:2], event)
            window.say("Click the opposite corner on the roof")
            return

        if self.end_point is None:
            t = blocks.site.terrain(scene)
            hit = t.ray(*ray) if t and self.action != "TOP" else None
            xy = hit[:2] if hit else view._on_plane(ray, self.base+self.level_z)
            if xy is None:
                return
            xy = self._snap(xy, event)
            if self.start_point is None:
                if click:
                    if hit and not self.ob:
                        self.level_z = hit[2]
                    self.start_point = xy
                    window.say("Click the opposite corner · Ctrl skips snapping")
                return
            if click:
                body.box(*self.start_point, *xy, 1, radius=mk.block_radius)
                self.end_point, self.mouse_y = xy, event.mouse_y
            height = .25
        else:
            xy = self.end_point
            scale = view.metres_per_px(self._area, (*xy, self.base+self.level_z))
            height = max(.25, round((event.mouse_y-self.mouse_y)*scale, 2))
            if self.data and not event.ctrl:
                height = self._snap_value(height, 2, 10*scale)
        block = body.box(*self.start_point, *xy, self.base+height, base=self.base,
                         rise=mk.block_rise, radius=mk.block_radius)
        self.lines = _wire(block, self.level_z)
        if self.end_point:
            window.say(f"Lift the roof · {view._show(height)} · click to finish · Esc stops")
        window.redraw()
        if click and height > .25:
            if self.data:
                if mk.block_kind != "guess":
                    block["kind"] = mk.block_kind
                if mk.block_style != "guess":
                    block["style"] = mk.block_style
                self.data["blocks"].append(block)
            else:
                self.data = blocks.recipe(scene, [block])
            return blocks.build(scene, self.data, self.ob)

    def _snap_value(self, value, axis, distance):
        offset = self.base if axis == 2 else 0
        at = [p[axis]-offset for b in self.data["blocks"] for p in b["v"] if axis != 2 or p[axis] > offset]
        nearest = min(at, key=lambda x: abs(x-value), default=value)
        return nearest if abs(nearest-value) <= distance else value

    def _snap(self, xy, event):
        if not self.data or event.ctrl:
            return tuple(xy)
        distance = 12*view.metres_per_px(self._area, (*xy, self.base+self.level_z))
        return tuple(self._snap_value(x, i, distance) for i, x in enumerate(xy))

    def _pull(self, scene, event, click):
        a = view._pixel(self._area, self.anchor)
        b = view._pixel(self._area, self.anchor + self.axis)
        if a is None or b is None or (b-a).length < .5:
            raise BuildingError("Turn the view a little to see the direction of the pull.")
        delta = Vector((event.mouse_x, event.mouse_y))-self.mouse
        distance = round(delta.dot(b-a)/(b-a).length_squared, 2)
        moved = body.pull(self.data["blocks"], self.side, distance)
        self.lines = _wire(moved[int(self.side.split(".")[0])], self.level_z)
        window.say(f"Pull {view._show(distance)} · click to finish · Esc puts it back")
        if click:
            self.data["blocks"] = moved
            return blocks.build(scene, self.data, self.ob)


CLASSES = (FRESING_OT_shape_building_tool, FRESING_OT_shape_building_finish, FRESING_OT_shape_building_remove)
