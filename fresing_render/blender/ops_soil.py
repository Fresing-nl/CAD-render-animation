"""Buttons of the live ground (task 0861b): tick the selected parts, take one off, measure the bed's height, smooth again.
The work is in ``soil.py``."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import build, soil


def pickable(scene, ob) -> bool:
    return ob is not None and (ob.type == "MESH" or ob.get(build.PROP_KIND) in build.MODEL_KINDS) and not ob.get(soil.D.TAG)


def picked(context) -> list:
    """What the user means by the selection. A click selects the part's whole sub-assembly at the level the user picks with,
    with the clicked part active (``pick.py``): that one part. More than one thing selected: each of them, whole."""
    scene, ob = context.scene, context.object
    obs = [o for o in context.selected_objects if pickable(scene, o)]
    names = {o.name for o in obs}

    def top(o):
        got, up = o, build.above(o)
        while up is not None:
            got = up if up.name in names else got
            up = build.above(up)
        return got
    tops = list({t.name: t for t in map(top, obs)}.values())
    if len(tops) == 1 and ob is not None and ob.name in names and pickable(scene, ob):
        return [ob]
    return tops


def tick(scene, obs, press: bool = False, on: bool = True, slot: bool = False) -> int:
    """These parts move the ground (or no longer do); ``slot``: they dig a narrow slot. Returns how many changed."""
    s = soil.settings(scene)
    n, first = 0, not len(s.parts) or (press and not any(it.press for it in s.parts))      # (what it stands on tells its height)
    for ob in obs:
        k = next((i for i, it in enumerate(s.parts) if it.part == ob), None)
        if on and k is None and pickable(scene, ob):
            it = s.parts.add()
            it.name, it.part = soil.shown_name(ob), ob
            it["press"] = bool(press)
            it["slot"] = bool(slot)
            s["parts_index"] = len(s.parts) - 1
            n += 1
        elif not on and k is not None:
            s.parts.remove(k)
            s["parts_index"] = max(0, min(int(s.parts_index), len(s.parts) - 1))
            n += 1
    if n and on and first:
        s["level"] = soil.measured_level(scene)
    if n:
        soil.changed(scene)
    return n


def chain_of(scene, ob):
    """The track or digging chain the app made (4 Motion > Tracks and belts) that runs on the clicked part – one of its wheels,
    the joint arrow or the block it stands for."""
    from . import chain_make, tracks
    if ob is None:
        return None
    for item in tracks.items(scene):
        if chain_make.is_made(item) and tracks._alive(scene, item.run) and (
                ob in (item.run, item.make.block) or any(ob == w.part for w in item.wheels)):
            return item
    return None


def tick_chain(scene, item, slot: bool | None = None, on: bool = True) -> int:
    """The chain or track the app made moves the ground (its drawn links cannot be clicked). ``slot`` None: a digging chain
    digs a narrow slot, a track presses."""
    chain = item.make.what == "CHAIN"
    return tick(scene, [item.run], press=not chain, on=on, slot=chain if slot is None else slot)


class FRESING_OT_soil_tick(bpy.types.Operator):
    """The part you clicked moves the ground: it cuts and pushes the soil wherever it goes. Shift+click more parts to tick them all; click this again to take them off"""
    bl_idname = "fresing.soil_tick"
    bl_label = "Moves the ground"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        if picked(context):
            return True
        cls.poll_message_set("Click a part in the view first")
        return False

    def execute(self, context):
        scene = context.scene
        obs = picked(context)
        off = all(soil.row_of(scene, ob) is not None for ob in obs)
        if off:
            n = tick(scene, obs, on=False)
        else:
            n, why = 0, ""
            for ob in obs:
                press = soil.looks_pressed(ob)
                no = "" if press or soil.row_of(scene, ob) is not None else soil.stands_in(scene, ob)
                why = why or no
                n += 0 if no else tick(scene, [ob], press=press)
            if why:
                self.report({"ERROR"}, why)
                if not n:
                    return {"CANCELLED"}
        self.report({"INFO"}, f"{plural(n, 'part')} {'no longer ' if off else ''}"
                              f"{'move' if n != 1 or off else 'moves'} the ground")
        return {"FINISHED"}


class FRESING_OT_soil_group(bpy.types.Operator):
    """The whole sub-assembly the selected part belongs to moves the ground, for example a complete bucket with its teeth"""
    bl_idname = "fresing.soil_group"
    bl_label = "Its whole sub-assembly"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        ob = context.object
        return ob is not None and cls.above(ob) is not None

    @staticmethod
    def above(ob):
        up = build.above(ob)
        while up is not None and up.get(build.PROP_KIND) in build.JOINT_KINDS:
            up = build.above(up)
        return up if up is not None and up.get(build.PROP_KIND) in build.MODEL_KINDS and up != build.model_root_of(ob) else None

    def execute(self, context):
        scene = context.scene
        up = self.above(context.object)
        row = soil.row_of(scene, context.object)
        if row is not None:
            tick(scene, [context.object], on=False)
        if not tick(scene, [up], press=soil.looks_pressed(up)):
            self.report({"INFO"}, f"{soil.shown_name(up)} moves the ground already")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{soil.shown_name(up)} moves the ground")
        return {"FINISHED"}


class FRESING_OT_soil_chain(bpy.types.Operator):
    """The digging chain or track that runs on the part you clicked moves the ground: click one of its wheels first. A digging chain digs a narrow slot, a track presses"""
    bl_idname = "fresing.soil_chain"
    bl_label = "The chain on it"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        if chain_of(context.scene, context.object) is not None:
            return True
        cls.poll_message_set("Click a wheel of a digging chain or track the app made (4 Motion > Tracks and belts) first")
        return False

    def execute(self, context):
        scene = context.scene
        item = chain_of(scene, context.object)
        name = soil.shown_name(item.run)
        if not tick_chain(scene, item):
            self.report({"INFO"}, f"{name} moves the ground already")
            return {"CANCELLED"}
        self.report({"INFO"}, f"{name} digs a narrow slot" if item.make.what == "CHAIN" else f"{name} moves the ground")
        return {"FINISHED"}


class FRESING_OT_soil_remove(bpy.types.Operator):
    """Takes the picked part out of the list: it no longer moves the ground. The part itself stays"""
    bl_idname = "fresing.soil_remove"
    bl_label = "Remove"
    bl_options = {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        s = soil.settings(context.scene)
        return s is not None and 0 <= s.parts_index < len(s.parts)

    def execute(self, context):
        s = soil.settings(context.scene)
        s.parts.remove(s.parts_index)
        s["parts_index"] = max(0, min(int(s.parts_index), len(s.parts) - 1))
        soil.changed(context.scene)
        return {"FINISHED"}


class FRESING_OT_soil_level(bpy.types.Operator):
    """Measures where the machine stands now and puts the bed of soil at that height"""
    bl_idname = "fresing.soil_level"
    bl_label = "Under the machine"
    bl_options = {"UNDO", "INTERNAL"}

    def execute(self, context):
        s = soil.settings(context.scene)
        s["level"] = soil.measured_level(context.scene)
        soil.changed(context.scene)
        return {"FINISHED"}


class FRESING_OT_soil_smooth(bpy.types.Operator):
    """Makes the ground smooth again, as it was before you dug by hand"""
    bl_idname = "fresing.soil_smooth"
    bl_label = "Smooth again"
    bl_options = {"UNDO", "INTERNAL"}            # (the scene's number for this moment: Ctrl+Z gives back what was dug)

    def execute(self, context):
        run = soil.run_of(context.scene, new=False)
        if run is None:
            return {"CANCELLED"}
        run.smooth(context.scene)
        soil.changed(context.scene)
        return {"FINISHED"}


CLASSES = (FRESING_OT_soil_tick, FRESING_OT_soil_group, FRESING_OT_soil_chain, FRESING_OT_soil_remove, FRESING_OT_soil_level, FRESING_OT_soil_smooth)
