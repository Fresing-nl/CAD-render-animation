"""The buttons of 5 Scene & Render > Sprays water (task 0898c)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import jets as J
from . import animation, jets

BUILT_OFF = "The built animation was taken off: press Build & play again."
_ITEMS: list = []                       # (kept: Blender needs the strings of a changing list to stay alive)
_ROWS: list = []


def _redraw(context) -> None:
    for area in getattr(context.screen, "areas", []) if context.screen else []:
        area.tag_redraw()


def _take_build_off(scene) -> str:
    if animation.has_keys(scene):
        animation.clear_keys(scene)
        return " " + BUILT_OFF
    return ""


def part_for(context):
    """The part or prop a nozzle goes on: the active one of what is selected."""
    from . import build, ground_drag
    scene = context.scene
    ob = context.view_layer.objects.active if context.view_layer is not None else None
    if ob is None or not ob.select_get():
        ob = next(iter(context.selected_objects), None)
    if ob is None or ob.name not in scene.objects:
        return None
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS or ob.get(J.MARK):
        return ob
    return ground_drag._top_prop(ob) or (ob if ob.type == "MESH" and not ob.name.startswith("FR ") else None)


def _own_marks(context) -> list:
    ob = part_for(context)
    if ob is None:
        return []
    top = ob
    while top.parent is not None:
        top = top.parent
    have = {(it.part, it.made_by) for it in jets.items(context.scene)}
    return [q for q in jets.named_on(top) if (q[0], str(q[1])) not in have]


def _kinds(self, context):
    _ITEMS[:] = [(k.id, k.label, k.text, i) for i, k in enumerate(J.KINDS.values())]
    n = len(_own_marks(context)) if context is not None and context.scene is not None else 0
    if n:
        _ITEMS.append(("OWN", f"Its own nozzles ({n})", "The nozzles this vehicle has: they are put in the list, shut. Turn them on in "
                       "the list, or with a step Spray water", len(J.KINDS)))
    return _ITEMS


class FRESING_OT_jet_add(bpy.types.Operator):
    """The selected part sprays water: pick what kind of jet. It comes out of the part's end; then drag the dot where the
    water lands, or set it below"""

    bl_idname = "fresing.jet_add"
    bl_label = "Sprays water"
    bl_options = {"REGISTER", "UNDO"}

    kind: EnumProperty(name="Kind", items=_kinds, description="What kind of jet it is", options={"SKIP_SAVE"})
    here: BoolProperty(default=False, options={"HIDDEN", "SKIP_SAVE"}, description="Where the part was right-clicked, not at its end")

    part: StringProperty(default="", options={"HIDDEN", "SKIP_SAVE"}, description="Which part; empty: the selected one")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and context.mode == "OBJECT"

    @classmethod
    def description(cls, context, properties):
        if properties.is_property_set("kind"):
            if properties.kind == "OWN":
                return "Puts the nozzles this vehicle came with in the list, shut: turn them on there or with a step Spray water"
            return J.KINDS[properties.kind].text + ". A click makes it"
        return " ".join(cls.__doc__.split())

    def _part(self, context):
        return context.scene.objects.get(self.part) if self.part else part_for(context)

    def invoke(self, context, event):
        ob = self._part(context)
        if ob is None:
            return self.execute(context)
        here, part = self.here, self.part
        title = f"What does {_name_of(ob)} spray?"

        def draw(menu, _context):
            col = menu.layout.column()
            col.operator_context = "EXEC_DEFAULT"
            for it in _kinds(None, context):
                op = col.operator("fresing.jet_add", text=it[1], icon="IMPORT" if it[0] == "OWN" else "MOD_FLUIDSIM")
                op.kind, op.here, op.part = it[0], here, part
        context.window_manager.popup_menu(draw, title=title)
        return {"CANCELLED"}

    def execute(self, context):
        scene = context.scene
        ob = self._part(context)
        if ob is None:
            self.report({"WARNING"}, "Select the part the water comes out of first: click it in the view")
            return {"CANCELLED"}
        off = _take_build_off(scene)
        if self.kind == "OWN":
            top = ob
            while top.parent is not None:
                top = top.parent
            names = jets.from_marks(scene, top)
            self.report({"INFO"}, (f"{', '.join(names)}: in the list, shut. Turn them on there or with a step Spray water." if names else
                                   "Its nozzles are in the list already.") + off)
            _redraw(context)
            return {"FINISHED"}
        at = way = across = None
        if self.here:
            at, way, across = _clicked(ob, self.kind)
        try:
            it = jets.add(scene, ob, self.kind or "MONITOR", at=at, way=way, across=across)
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        text = f"{it.name}: {jets.words(scene, it)}"
        scene.fresing.last_message = text + off
        self.report({"INFO"}, text + off)
        _redraw(context)
        return {"FINISHED"}


def _name_of(ob) -> str:
    from . import ground_drag
    return ground_drag.name_of(ob)


def _clicked(ob, kind):
    """(place, direction, across) for the point that was right-clicked: the part's own direction, or straight off the face
    when that would go into the part."""
    import numpy as np
    from . import context_menu, logic
    p = context_menu.HIT.get("point")
    _at, way, across, _w = jets.place_on(ob, kind)
    if p is None:
        return None, None, None
    way = np.array(way, float)
    if ob.type == "MESH":
        M = logic.world(ob)
        ok, _q, n, _i = ob.closest_point_on_mesh(M.inverted() @ p)
        if ok:
            n = np.array((M.to_3x3().inverted().transposed() @ n).normalized(), float)
            if way @ n < 0.2 and J.KINDS[kind].shape != J.BAR:
                way, across = n, None
    return tuple(np.array(p, float) + 0.01 * way), way, across


class FRESING_OT_jet_remove(bpy.types.Operator):
    """Takes the picked nozzle and its water away; the part stays"""

    bl_idname = "fresing.jet_remove"
    bl_label = "Remove the nozzle"
    bl_options = {"REGISTER", "UNDO"}

    key: StringProperty(default="", options={"HIDDEN", "SKIP_SAVE"}, description="Which nozzle; empty: the one picked in the list")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and jets.active(context.scene) is not None

    def execute(self, context):
        scene = context.scene
        key = self.key or jets.active(scene).key
        name, off = jets.get(scene, key).name, _take_build_off(scene)
        jets.remove(scene, [jets.get(scene, key)])
        self.report({"INFO"}, f"{name} is off the list.{off}")
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_jet_select(bpy.types.Operator):
    """Selects the part the picked nozzle is on"""

    bl_idname = "fresing.jet_select"
    bl_label = "Show its part"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    key: StringProperty(default="", options={"HIDDEN", "SKIP_SAVE"}, description="Which nozzle; empty: the one picked in the list")

    @classmethod
    def poll(cls, context):
        it = jets.active(context.scene) if context.scene is not None else None
        return it is not None and jets.alive(it)

    def execute(self, context):
        it = jets.get(context.scene, self.key) or jets.active(context.scene)
        if not jets.alive(it):
            return {"CANCELLED"}
        ob = it.part
        for o in context.selected_objects:
            o.select_set(False)
        ob.select_set(True)
        context.view_layer.objects.active = ob
        return {"FINISHED"}


def _nozzles(self, context):
    _ROWS[:] = [(it.key, it.name, "This step is about this nozzle", int(it.key)) for it in jets.items(context.scene)] if context else []
    return _ROWS


def _step(context):
    s = context.scene.fresing
    if not 0 <= s.animations_index < len(s.animations):
        return None
    a = s.animations[s.animations_index]
    b = a.blocks[a.blocks_index] if 0 <= a.blocks_index < len(a.blocks) else None
    return b if b is not None and b.kind == "JET" else None


class FRESING_OT_jet_step_nozzle(bpy.types.Operator):
    """Picks the nozzle this step is about"""

    bl_idname = "fresing.jet_step_nozzle"
    bl_label = "Pick a nozzle"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    nozzle: EnumProperty(name="Nozzle", items=_nozzles, description="The nozzles of 5 Scene & Render > Sprays water")

    @classmethod
    def poll(cls, context):
        return context.scene is not None and _step(context) is not None

    def execute(self, context):
        b, it = _step(context), jets.get(context.scene, self.nozzle)
        if it is None:
            return {"CANCELLED"}
        b.jet = it.key
        if b.jet_do != "SWING":
            b.jet_turn, b.jet_rise = it.turn, it.rise
        animation.timing_changed(context.scene, b)
        _redraw(context)
        return {"FINISHED"}


class FRESING_OT_jet_step_here(bpy.types.Operator):
    """The step ends where the nozzle points now: turn the nozzle in the view (drag its dot), press this, then turn it back"""

    bl_idname = "fresing.jet_step_here"
    bl_label = "Take the nozzle's direction"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        b = _step(context) if context.scene is not None else None
        return b is not None and jets.get(context.scene, b.jet) is not None

    def execute(self, context):
        b = _step(context)
        it = jets.get(context.scene, b.jet)
        b.jet_turn, b.jet_rise = it.turn, it.rise
        animation.timing_changed(context.scene, b)
        self.report({"INFO"}, f"It swings to {it.turn:.0f}° left / right, {it.rise:.0f}° up")
        _redraw(context)
        return {"FINISHED"}


CLASSES = (FRESING_OT_jet_add, FRESING_OT_jet_remove, FRESING_OT_jet_select, FRESING_OT_jet_step_nozzle, FRESING_OT_jet_step_here)
