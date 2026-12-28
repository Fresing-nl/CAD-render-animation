"""Buttons of 5 Scene & Render > Moving water (task 0862b). The work is ``moving_water.py``'s."""

from __future__ import annotations

import bpy

from ..core.words import plural
from . import moving_water as MW


def picked(context) -> list:
    """What is selected and may move water; a part whose sub-assembly is selected with it is that sub-assembly's."""
    obs = [o for o in context.selected_objects if MW.may(o)]
    ob = context.view_layer.objects.active
    if ob is not None and MW.may(ob) and ob not in obs and (ob.select_get() or not obs):
        obs.append(ob)
    names = {o.name for o in obs}
    return [o for o in obs if not any(x.name in names for x in list(MW._above(o))[1:])]


def active(context):
    """The object the panel speaks about."""
    ob = context.view_layer.objects.active if context.view_layer is not None else None
    if ob is not None and (ob.select_get() or MW.ticked(context.scene, ob) is not None):
        return ob
    got = picked(context)
    return got[0] if got else None


def _poll(cls, context) -> bool:
    from . import lock
    if getattr(context.scene, "fresing", None) is None or context.mode != "OBJECT":
        return False
    if lock.ON[0]:
        cls.poll_message_set(lock.MESSAGE)
        return False
    return True


def _look(scene) -> None:
    """The windows laid and the drawn objects made inside the button's own undo step; the pictures follow in the timer."""
    MW.runtime(scene).paused = False
    MW.plan(scene)
    MW.sweep(scene)
    from . import surroundings                          # task 0874: no hull foam round what makes its own in the sea
    surroundings.outline_again(scene)
    MW.wake(scene)


class FRESING_OT_moving_water_tick(bpy.types.Operator):
    """The water of a pond, lake or river moves round the selected parts: it rises before them, flows round them and foams
    behind them, also while they move. Click again to take it off"""

    bl_idname = "fresing.moving_water_tick"
    bl_label = "Moves the water"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        if not _poll(cls, context):
            return False
        if not picked(context):
            cls.poll_message_set("Select a part, a sub-assembly or a prop first")
            return False
        return True

    def execute(self, context):
        scene = context.scene
        obs = picked(context)
        ob = active(context)
        if MW.ticked(scene, ob if ob in obs else obs[0]) is not None:
            tops = {MW.ticked(scene, o) for o in obs} - {None}
            MW.remove(scene, obs)
            _look(scene)
            names = ", ".join(sorted(f"'{MW.shown_name(o)}'" for o in tops))
            self.report({"INFO"}, f"The water no longer moves round {names}")
            return {"FINISHED"}
        MW.add(scene, obs)
        try:
            _look(scene)
        except Exception as exc:  # noqa: BLE001 - said, not a traceback in the user's face; the tick stays
            import traceback
            traceback.print_exc()
            self.report({"WARNING"}, f"The water could not be worked out: {exc}")
            return {"FINISHED"}
        text, icon, _plain = MW.words_for(scene, ob)
        self.report({"WARNING"} if icon == "ERROR" else {"INFO"}, text)
        return {"FINISHED"}


class FRESING_OT_moving_water_select(bpy.types.Operator):
    """Selects every part that moves the water, so you can see which they are or take the tick off"""

    bl_idname = "fresing.moving_water_select"
    bl_label = "Select them"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return _poll(cls, context) and bool(len(context.scene.fresing.moving_water.parts))

    def execute(self, context):
        obs = [o for o in MW.nodes(context.scene) if context.view_layer.objects.get(o.name) is not None]
        for o in context.selected_objects:
            o.select_set(False)
        for o in obs:
            o.select_set(True)
        if obs:
            context.view_layer.objects.active = obs[0]
        self.report({"INFO"}, f"{plural(len(obs), 'part')} selected")
        return {"FINISHED"}


class FRESING_OT_moving_water_work(bpy.types.Operator):
    """Stops working the water out ahead, or goes on with it. After a change of a long movement it reads that movement first:
    the film runs through once"""

    bl_idname = "fresing.moving_water_work"
    bl_label = "Work the water out"
    bl_options = {"INTERNAL"}                     # (nothing in the project changes: no undo step)

    @classmethod
    def poll(cls, context):
        return _poll(cls, context) and bool(len(context.scene.fresing.moving_water.parts))

    def execute(self, context):
        from . import live_made
        scene = context.scene
        rt = MW.runtime(scene)
        got, n = MW.frames(scene)
        if rt.stale or rt.failed:
            rt.paused = False
            with live_made.updating():
                MW.plan(scene, read=True)
        else:
            rt.paused = not rt.paused if got < n else False
        MW.wake(scene)
        return {"FINISHED"}


CLASSES = (FRESING_OT_moving_water_tick, FRESING_OT_moving_water_select, FRESING_OT_moving_water_work)
