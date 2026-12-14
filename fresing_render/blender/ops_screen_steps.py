"""The Screens window's "When" (prep 0579d – prototype): a screen's Screen steps, each with a jump; Add a step here.
The step kind itself is ``steps/screen.py`` (no bpy there at import: 0585g's rule)."""

from __future__ import annotations

import bpy
from bpy.props import IntProperty, StringProperty

from ..core import screens as core
from .steps import screen as S
from .steps.screen import _find, changed, elsewhere, init, label, steps_of


class FRESING_OT_screen_step_add(bpy.types.Operator):
    """Adds a Screen step for this screen at the frame shown (to the animation of 6 Animation): pause it here, play it
    from here, or switch it. Then pick what it does below"""
    bl_idname = "fresing.screen_step_add"
    bl_label = "Add a step here"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import animation
        scene = context.scene
        a = animation.active(scene)
        if a is None:
            bpy.ops.fresing.anim_add()
            a = animation.active(scene)
        b = a.blocks.add()
        b.kind = "SCREEN"
        b.name = ""
        t = (scene.frame_current - 1) / animation.fps_of(a)
        init(scene, a, b, at=t, key=self.key)
        a.blocks_index = len(a.blocks) - 1
        changed(scene, b)
        OPEN[self.key] = f"{a.name}#{len(a.blocks) - 1}"
        return {"FINISHED"}


class FRESING_OT_screen_step_jump(bpy.types.Operator):
    """Goes to this step on the time line (the picture above shows the screen there) and picks it in 6 Animation"""
    bl_idname = "fresing.screen_step_jump"
    bl_label = "Go to step"
    bl_options = {"INTERNAL"}
    fr_client_view = "moves the time line only (prep 0579d)"

    anim: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    index: IntProperty(options={"SKIP_SAVE", "HIDDEN"})
    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import animation
        a, b = _find(context.scene, self.anim, self.index)
        if b is None:
            return {"CANCELLED"}
        context.scene.frame_set(animation.frame_of(a, b.start))
        a.blocks_index = self.index
        OPEN[self.key] = f"{a.name}#{self.index}"
        return {"FINISHED"}


class FRESING_OT_screen_step_remove(bpy.types.Operator):
    """Removes this Screen step from its animation"""
    bl_idname = "fresing.screen_step_remove"
    bl_label = "Remove step"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    anim: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    index: IntProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        a, b = _find(context.scene, self.anim, self.index)
        if b is None or b.kind != "SCREEN":
            return {"CANCELLED"}
        built = context.scene.fresing.anim_baked == a.name
        a.blocks.remove(self.index)
        a.blocks_index = min(a.blocks_index, len(a.blocks) - 1)
        if built:
            from . import screens
            for _part, it in S._screens():
                screens.write_keys(it, context.scene, anim=a)
        return {"FINISHED"}


OPEN: dict = {}          # window state: screen key -> "<animation>#<index>" of the step opened under the list


def draw_when(layout, context, it) -> None:
    """The Screens window's "When": this screen's steps in the animation of 6 Animation, each with a jump; the one
    opened shows its fields; Add a step here."""
    from . import animation, ui
    scene = context.scene
    a = animation.active(scene)
    box = layout.box()
    head = box.row()
    head.label(text=f"When – in '{a.name}'" if a is not None else "When", icon="TIME")
    got = steps_of(scene, a, it.key)
    built = a is not None and scene.fresing.anim_baked == a.name
    start_words = {"OFF": "off", "STANDBY": "standby", "VIDEO": f"plays from {core.mmss(it.start_at)}",
                   "PICTURE": "picture"}[it.start]
    r = box.row()
    r.label(text=f"0:00  At the start: {start_words}", icon="BLANK1")
    opened = OPEN.get(it.key, "")
    for i, b in got:
        r = box.row(align=True)
        op = r.operator("fresing.screen_step_jump", text=core.mmss(b.start), icon="PLAY" if b.enabled else "HIDE_ON",
                        depress=opened == f"{a.name}#{i}")
        op.anim, op.index, op.key = a.name, i, it.key
        r.label(text=label(b, scene).split(": ", 1)[-1])
        rm = r.operator("fresing.screen_step_remove", text="", icon="X")
        rm.anim, rm.index = a.name, i
        if opened == f"{a.name}#{i}":
            sub = box.column()
            col = ui.split_props(sub)
            col.prop(b, "scr_do", text="Does")
            if b.scr_do == "PLAY":
                col.prop(b, "scr_at", text="From")
                col.prop(b, "scr_speed", text="Speed")
            col.prop(b, "start", text="At (s)")
    if not got:
        box.label(text="No steps: it shows its start the whole animation", icon="INFO")
    t = (scene.frame_current - 1) / (animation.fps_of(a) if a is not None else 25)
    box.operator("fresing.screen_step_add", text=f"Add a step at {core.mmss(t)}", icon="ADD").key = it.key
    n = elsewhere(scene, a, it.key)
    if n:
        box.label(text=f"{n} more in other animations", icon="INFO")
    if got and not built:
        ui.hint(box, context, "Build & play to see the steps on the screen; until then it shows its start.")


CLASSES = (FRESING_OT_screen_step_add, FRESING_OT_screen_step_jump, FRESING_OT_screen_step_remove)
