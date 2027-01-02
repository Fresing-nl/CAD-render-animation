"""Operators of 8 Lifting plan > Rigging (task 0232): lift points, gear, Hang on the hook, Set down, Remove, go to a
leg, and Reeve the rope (8 Lifting plan > Equipment)."""

from __future__ import annotations

import bpy
from bpy.props import EnumProperty, FloatVectorProperty, IntProperty, StringProperty

from ..core import units_text as ut
from . import build, hover, lifting, lifting_rig as RG, lifting_rope as RP
from .ops_lifting import _ok, _redraw

_ITEMS: dict = {}          # kind -> the enum items (kept alive: Blender holds only pointers to their strings)


def _load(context):
    return lifting.active_load(context.scene)


def _items(kind: str, context=None) -> list:
    from ..core import lifting_own as LO
    scene = getattr(context, "scene", None)
    got = [(p, n, n) for p, n in RG.gear_choices(kind, scene)]
    if kind == "spreader":
        mine = [x for x in got if LO.is_project_ref(x[0])]           # task 0607: the project's own gear first
        if mine:
            mine = [("", "In this project", "")] + [(p, n, f"{n} – kept in this project (Use once)") for p, n, _d in mine]
            got = mine + [("", "Library and built-ins", "")] + [x for x in got if not LO.is_project_ref(x[0])]
        got = [("NONE", "No spreader", "The legs run from the hook to the lift points")] + got
    if not got:
        got = [("NONE", "(none)", "")]
    _ITEMS[kind] = got
    return got


class FRESING_OT_lifting_point_add(bpy.types.Operator):
    """Click on the load where a sling leg is fixed (a padeye's hole, a lug, a casting): a lift point. A click in a
    hole puts the point on the hole's axis, where the shackle's pin goes. Esc: done"""
    bl_idname = "fresing.lifting_point_add"
    bl_label = "Add lift point"
    bl_options = {"REGISTER", "UNDO"}

    part: StringProperty(options={"SKIP_SAVE"}, description="For scripts: the part's object name")
    point: FloatVectorProperty(size=3, options={"SKIP_SAVE"}, description="For scripts: the point (world, m)")

    @classmethod
    def poll(cls, context):
        return _ok(context) and _load(context) is not None

    def execute(self, context):
        ob = bpy.data.objects.get(self.part)
        try:
            RG.add_point(context.scene, _load(context), ob, tuple(self.point))
        except ValueError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        _redraw()
        return {"FINISHED"}

    def _also_point(self, ob):
        return ob.name in self._mine and bool(ob.get("fr_load_box"))

    def invoke(self, context, event):
        if context.area is None or context.area.type != "VIEW_3D":
            self.report({"WARNING"}, "Use this from the 3D view")
            return {"CANCELLED"}
        ld = _load(context)
        self._mine = {o.name for o in lifting.load_parts(ld)}

        def refuse(ob, *_a):
            return "" if ob.name in self._mine else "not part of the load"

        self._added = 0
        context.window.cursor_modal_set("EYEDROPPER")
        hover.start(context, self, f"{ld.name}: click a lift point (a padeye's hole, a lug, a casting). Esc: done",
                    point=True, refuse=refuse, also=self._also_point,
                    note=lambda ob, name, *_a: f"Lift point on {name}")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _end(self, context):
        hover.end(self, context)
        context.window.cursor_modal_restore()

    def modal(self, context, event):
        from .ops_motion import over_panel
        asked = hover.undo_asked(self, event)       # task 0681: Ctrl+Z ends the pick (its points one step), then undoes
        if asked:
            self._end(context)
            return hover.passed(asked, changed=self._added > 0)
        hover.on_event(self, context, event)
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            self._end(context)
            return {"FINISHED"}
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or over_panel(context, event):
            return {"PASS_THROUGH"}
        res = hover.pick(context, event, also=self._also_point)
        if res is None or res[0].name not in self._mine:
            hover.prompt(context, "Not the load: click on one of its parts. Esc: done")
            return {"RUNNING_MODAL"}
        ob, index, loc, normal = res
        try:
            p = RG.add_point(context.scene, _load(context), ob, RG.point_of_click(ob, index, loc, normal))
            self._added += 1
            hover.prompt(context, f"Lift point {p.name} on {ob.get(build.PROP_NAME, ob.name)}. Click the next one; "
                                  "Esc: done")
        except ValueError as exc:
            hover.prompt(context, f"{exc} Esc: done")
        _redraw()
        return {"RUNNING_MODAL"}


class FRESING_OT_lifting_points_find(bpy.types.Operator):
    """Finds the load's lift points by their parts' names – padeyes, lifting lugs and eyes, a container's top corner
    castings – and puts one on each (in a padeye's hole, on a casting's top)"""
    bl_idname = "fresing.lifting_points_find"
    bl_label = "Find lift points"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _ok(context) and _load(context) is not None

    def execute(self, context):
        n = RG.find_named(context.scene, _load(context))
        if not n:
            self.report({"WARNING"}, "No parts named like a lift point (padeye, lifting lug, corner casting …): use "
                                     "Add lift point and click them")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{n} lift point{'s' if n != 1 else ''} found")
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_point_remove(bpy.types.Operator):
    """Removes this lift point (the others are lettered again: A, B, C …)"""
    bl_idname = "fresing.lifting_point_remove"
    bl_label = "Remove lift point"
    bl_options = {"REGISTER", "UNDO"}

    index: IntProperty(default=0)

    @classmethod
    def poll(cls, context):
        ld = _load(context)
        return _ok(context) and ld is not None and ld.rig_state != "HUNG"

    def execute(self, context):
        RG.remove_point(context.scene, _load(context), self.index)
        _redraw()
        return {"FINISHED"}


def _sling_items(self, context):
    return _items("sling")


def _shackle_items(self, context):
    return _items("shackle")


def _spreader_items(self, context):
    return _items("spreader", context)


class _GearPick:
    bl_options = {"REGISTER", "UNDO"}
    _field = ""

    @classmethod
    def poll(cls, context):
        return _ok(context) and _load(context) is not None

    def execute(self, context):
        ld = _load(context)
        setattr(ld, self._field, "" if self.item == "NONE" else self.item)
        lifting._READ.clear()
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_sling(_GearPick, bpy.types.Operator):
    """Picks the sling set the load hangs on: chain (grade 8), wire rope or round slings, 1, 2 or 4 legs, its WLL per
    leg. Your own sling files in 'Lifting equipment' come first. Hang on the hook again after a change"""
    bl_idname = "fresing.lifting_sling"
    bl_label = "Sling set"
    bl_property = "item"
    _field = "sling"
    item: EnumProperty(items=_sling_items, name="Sling set")


class FRESING_OT_lifting_shackle(_GearPick, bpy.types.Operator):
    """Picks the shackle at each lift point (bow shackles 2–150 t). Hang on the hook again after a change"""
    bl_idname = "fresing.lifting_shackle"
    bl_label = "Shackle"
    bl_property = "item"
    _field = "shackle"
    item: EnumProperty(items=_shackle_items, name="Shackle")


class FRESING_OT_lifting_spreader(_GearPick, bpy.types.Operator):
    """Picks a spreader beam, lifting frame or your own lifting gear between the hook and the load (or none): top legs
    from the hook to it, a leg from each of its bottom padeyes straight down to a lift point. Gear kept in this project
    comes first"""
    bl_idname = "fresing.lifting_spreader"
    bl_label = "Spreader"
    bl_property = "item"
    _field = "spreader"
    item: EnumProperty(items=_spreader_items, name="Spreader")


class FRESING_OT_lifting_hang(bpy.types.Operator):
    """Hangs the load on the active crane's hook: it comes to rest with its centre of gravity straight under the hook
    and tilts as its lift points make it; each leg's angle and force are worked out and checked (C2–C4). It then
    follows the hook (Hook to here, poses, joint steps, Build)"""
    bl_idname = "fresing.lifting_hang"
    bl_label = "Hang on the hook"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        ld = _load(context)
        if ld is not None:                       # task 0610: a load in a multi-crane lift is lifted there
            from . import lifting_multi
            no = lifting_multi.refusal(context.scene, ld)
            if no:
                cls.poll_message_set(no)
                return False
        return _ok(context) and ld is not None and (len(ld.points) > 0 or RG.has_wraps(ld)) and \
            lifting.active_crane(context.scene) is not None

    def execute(self, context):
        scene = context.scene
        try:
            h = lifting.hang(scene, lifting.active_crane(scene), _load(context))
        except (ValueError, RuntimeError, lifting.LR.ReachError) as exc:
            lifting.say(scene, str(exc), "rig", warn=True)   # task 0490: next to Hang on the hook
            self.report({"WARNING"}, str(exc))
            _redraw()
            return {"CANCELLED"}
        ld = _load(context)
        g = RG.ground_gap(scene, ld)
        above = f", {ut.m(g['gap'], 2)} above {RG.where_words(g)}" if g is not None else ""
        lifting.say(scene, f"{ld.name} hangs on the hook, tilted {ut.deg(h.tilts[0], 1)}{above}"
                    + (": " + h.notes[0] if h.notes else "."), "rig")
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_set_down(bpy.types.Operator):
    """Puts the load down on what is under it – the ground, a deck, a truck bed: the hook goes down (or up) until the
    load's lowest point stands on it – and takes it off the hook; the slings and the spreader are taken off"""
    bl_idname = "fresing.lifting_set_down"
    bl_label = "Set down"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        ld = _load(context)
        return _ok(context) and ld is not None and ld.rig_state == "HUNG"

    def execute(self, context):
        scene = context.scene
        try:
            msg = lifting.set_down(scene, _load(context))
        except (ValueError, RuntimeError, lifting.LR.ReachError) as exc:
            lifting.say(scene, str(exc), "rig", warn=True)
            self.report({"WARNING"}, str(exc))
            _redraw()
            return {"CANCELLED"}
        lifting.say(scene, msg, "rig")
        self.report({"INFO"}, msg)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_rig_remove(bpy.types.Operator):
    """Takes the rigging off the load: its parts stand where they stood before it was hung; the lift points stay"""
    bl_idname = "fresing.lifting_rig_remove"
    bl_label = "Remove rigging"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        ld = _load(context)
        # task 0546: also the gear Put on the load drew (the load not hung yet)
        return _ok(context) and ld is not None and (ld.rig_state != "NONE" or len(ld.rig_objects) > 0)

    def execute(self, context):
        ld = _load(context)
        if ld.rig_state == "NONE":
            RG._delete_drawn(ld)
            if "fr_gear_put" in ld.keys():
                del ld["fr_gear_put"]
        RG.remove(context.scene, ld)
        _redraw()
        return {"FINISHED"}


class FRESING_OT_lifting_leg_go(bpy.types.Operator):
    """Shows this sling leg: selects it and turns the view to it"""
    bl_idname = "fresing.lifting_leg_go"
    bl_label = "Go to the leg"
    bl_options = {"REGISTER"}

    leg: StringProperty()

    @classmethod
    def poll(cls, context):
        ld = _load(context)
        return _ok(context) and ld is not None and ld.rig_state == "HUNG"

    def execute(self, context):
        ld = _load(context)
        from . import lifting_wrap as LW
        names = (f"{RG.SLING}{ld.name} {self.leg}", f"{LW.WRAP}{ld.name} {self.leg}")   # (0604e: a sling round a part)
        ob = next((r.obj for r in ld.rig_objects if r.obj is not None and r.obj.name in names), None)
        if ob is None:
            return {"CANCELLED"}
        for o in context.view_layer.objects.selected:
            o.select_set(False)
        was = ob.hide_select
        ob.hide_select = False
        ob.select_set(True)
        context.view_layer.objects.active = ob
        if context.area is not None and context.area.type == "VIEW_3D":
            try:
                bpy.ops.view3d.view_selected()
            except RuntimeError:
                pass
        ob.hide_select = was
        return {"FINISHED"}


class FRESING_OT_lifting_reeve(bpy.types.Operator):
    """Reeves the crane's hoist rope in its falls: from the winch drum over the head's sheaves and down and up through
    the hook block's (14 falls over 7 + 7 sheaves on the AT-100). The drum then winds falls x the hook's travel and the
    line pull is checked (C10). New cranes are reeved when placed"""
    bl_idname = "fresing.lifting_reeve"
    bl_label = "Reeve the rope"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def description(cls, context, properties):
        """Task 0490 (0483 B7 row 10): the tooltip names the selected crane and its falls."""
        c = lifting.active_crane(context.scene) if context is not None and context.scene is not None else None
        if c is None:
            return ("Reeves the crane's hoist rope in its falls: from the winch drum over the head's sheaves and down "
                    "and up through the hook block's. The drum then winds falls x the hook's travel and the line pull "
                    "is checked (C10). New cranes are reeved when placed")
        try:
            n = RP.falls_of(lifting.item_at(lifting.path_of(c)).data)
        except Exception:  # noqa: BLE001
            n = 0
        falls = f" ({n} fall{'s' if n != 1 else ''} on the {c.name})" if n else f" (the {c.name})"
        return ("Reeves the hoist rope of the selected crane in its falls" + falls + ": from the winch drum over the "
                "head's sheaves and down and up through the hook block's. The drum then winds falls x the hook's "
                "travel and the line pull is checked (C10). New cranes are reeved when placed")

    @classmethod
    def poll(cls, context):
        return _ok(context) and lifting.active_crane(context.scene) is not None

    def execute(self, context):
        scene = context.scene
        c = lifting.active_crane(scene)
        try:
            r = RP.reeve(scene, c)
        except (ValueError, RuntimeError, KeyError, lifting.LR.ReachError) as exc:
            lifting.say(scene, f"The rope cannot be reeved: {exc}", "equip", warn=True)
            self.report({"WARNING"}, f"The rope cannot be reeved: {exc}")
            return {"CANCELLED"}
        msg = (f"{c.name}: rope reeved in {r['falls']} falls over {r['head']} + {r['block']} sheaves, dead end on "
               f"the {r['dead_end']}")
        if r["guessed"]:
            msg += " (sheave and drum sizes guessed: the crane's file has none)"
        lifting.say(scene, msg + ".", "equip")
        self.report({"INFO"}, msg)
        _redraw()
        return {"FINISHED"}


CLASSES = (FRESING_OT_lifting_point_add, FRESING_OT_lifting_points_find, FRESING_OT_lifting_point_remove,
           FRESING_OT_lifting_sling, FRESING_OT_lifting_shackle, FRESING_OT_lifting_spreader,
           FRESING_OT_lifting_hang, FRESING_OT_lifting_set_down, FRESING_OT_lifting_rig_remove,
           FRESING_OT_lifting_leg_go, FRESING_OT_lifting_reeve)
