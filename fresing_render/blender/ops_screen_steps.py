"""The Screens window's "When" (task 0579d, P1): the picked screen's Screen steps in the animation of 6 Animation –
a row per step (its time is a button that jumps there, its words, a remove X), the open step's settings under its row,
"Add a step at m:ss", "N more in other animations", a hint when that animation is not built.

The step kind itself is ``steps/screen.py`` (P0). Nothing here runs a pass over the file's screens at a redraw
(``screens.all_screens`` / ``find`` cost 227 / 109 ms at 100,000 objects): the rows come from the animation's own
steps, the labels from the step kind's kept name map. The window is not in the Client view (lead's L3): none of these
operators says ``fr_client_view``.
"""

from __future__ import annotations

import bpy
from bpy.props import IntProperty, StringProperty

from ..core import screens as core
from .steps import screen as S
from .steps.screen import _find, changed, elsewhere, init, label, steps_of

OPEN: dict = {}          # window state: screen key -> "<animation>#<index>" of the step opened under its row
MARK = [None]            # real-app test: the step index (or "add") whose button is drawn red, so it is found on screen


def _ref(a, index: int) -> str:
    return f"{a.name}#{index}"


def _shift_open(a, removed: int) -> None:
    """A step of ``a`` was removed: the opened steps after it move up one, the removed one is closed."""
    head = a.name + "#"
    for key, ref in list(OPEN.items()):
        if not ref.startswith(head):
            continue
        try:
            j = int(ref[len(head):])
        except ValueError:
            del OPEN[key]
            continue
        if j == removed:
            del OPEN[key]
        elif j > removed:
            OPEN[key] = _ref(a, j - 1)


def _fps(scene, a) -> int:
    from . import animation
    return animation.fps_of(a) if a is not None else 25           # (a new animation is 25 fps)


def playhead_time(scene, a) -> float:
    """The playhead's time in seconds in animation ``a`` (frame 1 = 0:00, as Build puts the steps)."""
    return max(0.0, (scene.frame_current - 1) / _fps(scene, a))


class FRESING_OT_screen_step_add(bpy.types.Operator):
    """Adds a Screen step for this screen at the playhead, in the animation picked in 6 Animation (a new animation
    when there is none). It guesses what the step does: pause a playing screen, go on with a paused one, else play
    from 0:00. Change it in the step's settings that open under it"""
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
            if a is None:
                return {"CANCELLED"}
        t = playhead_time(scene, a)
        b = a.blocks.add()
        b.kind = "SCREEN"
        b.name = ""
        init(scene, a, b, at=t, key=self.key)
        i = len(a.blocks) - 1
        a.blocks_index = i
        animation.resolve_times(a)                   # (the steps that follow another one follow, as block_add)
        changed(scene, b)                            # built: its screen's keys follow at once
        OPEN[self.key or a.blocks[i].scr_key] = _ref(a, i)
        return {"FINISHED"}


class FRESING_OT_screen_step_jump(bpy.types.Operator):
    """Moves the playhead to this step, so the picture above shows the screen at that moment, and picks the step in
    6 Animation. Its settings open under its row"""
    bl_idname = "fresing.screen_step_jump"
    bl_label = "Go to step"
    bl_options = {"INTERNAL"}                       # (only the time line moves: no undo step; L3: not in the Client view)

    anim: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    index: IntProperty(options={"SKIP_SAVE", "HIDDEN"})
    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import animation
        scene = context.scene
        a, b = _find(scene, self.anim, self.index)
        if b is None or b.kind != "SCREEN":
            return {"CANCELLED"}
        scene.frame_set(animation.frame_of(a, b.start))
        s = scene.fresing
        k = next((n for n, x in enumerate(s.animations) if x == a), None)
        if k is not None and s.animations_index != k:
            s.animations_index = k
        a.blocks_index = self.index
        OPEN[self.key or b.scr_key] = _ref(a, self.index)
        return {"FINISHED"}


class FRESING_OT_screen_step_remove(bpy.types.Operator):
    """Removes this Screen step from its animation. When that animation is built, the screen follows its other steps
    at once"""
    bl_idname = "fresing.screen_step_remove"
    bl_label = "Remove step"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    anim: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    index: IntProperty(options={"SKIP_SAVE", "HIDDEN"})

    def execute(self, context):
        from . import animation
        scene = context.scene
        a, b = _find(scene, self.anim, self.index)
        if b is None or b.kind != "SCREEN":
            return {"CANCELLED"}
        built = scene.fresing.anim_baked == a.name
        sel = a.blocks_index
        a.blocks.remove(self.index)
        if sel > self.index:
            sel -= 1                                   # the step picked in 6 Animation stays the picked one
        elif sel == self.index:
            sel = self.index - 1
        a.blocks_index = max(0, min(sel, len(a.blocks) - 1))
        _shift_open(a, self.index)
        animation.resolve_times(a)                     # (the steps that follow it follow, as block_remove)
        if built:
            from . import screens
            for _part, it in S._screens(scene):
                screens.write_keys(it, scene, anim=a)
        return {"FINISHED"}


_START_WORDS = {"OFF": "off", "STANDBY": "standby", "PICTURE": "picture"}


def _start_words(it) -> str:
    if it.start == "VIDEO":
        return f"plays from {core.mmss(it.start_at)}" + (f" × {it.speed:g}" if abs(it.speed - 1.0) > 1e-6 else "")
    return _START_WORDS.get(it.start, it.start.lower())


def _open_ref(a, key: str) -> str:
    """The step opened under its row: the one last jumped to / added, while it is still the one picked in 6
    Animation (a step removed or moved there closes it – never the fields of another step)."""
    ref = OPEN.get(key, "")
    if a is None or not ref or ref != _ref(a, a.blocks_index):
        return ""
    return ref


def draw_when(layout, context, it) -> None:
    """The Screens window's "When": this screen's Screen steps in the animation of 6 Animation."""
    from . import animation, ui
    scene = context.scene
    a = animation.active(scene)
    box = layout.box()
    box.label(text=f"When – in '{a.name}'" if a is not None else "When", icon="TIME")
    box.label(text=f"0:00  At the start: {_start_words(it)}", icon="BLANK1")
    got = steps_of(scene, a, it.key)
    opened = _open_ref(a, it.key)
    mark = MARK[0]
    for i, b in got:
        r = box.row()
        t = r.row(align=True)
        t.ui_units_x = 4.0                            # (the time is a short button; the words get the rest)
        t.alert = mark == i
        op = t.operator("fresing.screen_step_jump", text=core.mmss(b.start),
                        icon="PLAY" if b.enabled else "HIDE_ON", depress=opened == _ref(a, i))
        op.anim, op.index, op.key = a.name, i, it.key
        words = label(b, scene).split(": ", 1)[-1]
        r.label(text=words if b.enabled else f"{words} (off)")
        rm = r.operator("fresing.screen_step_remove", text="", icon="X")
        rm.anim, rm.index = a.name, i
        if opened == _ref(a, i):
            _draw_open(box, context, b)
    if a is None:
        box.label(text="No animation yet: adding a step makes one", icon="INFO")
    elif not got:
        box.label(text="No steps: it shows its start the whole animation", icon="INFO")
    r = box.row()
    r.alert = mark == "add"
    r.operator("fresing.screen_step_add", text=f"Add a step at {core.mmss(playhead_time(scene, a))}",
               icon="ADD").key = it.key
    # what may come and go stays at the bottom of the box (the panel stays still)
    n = elsewhere(scene, a, it.key)
    if n:
        box.label(text=f"{n} more in other animations", icon="INFO")
    if got:
        built = scene.fresing.anim_baked
        if not built:
            ui.hint(box, context, "Build & play to see these steps on the screen; until then it shows its start.")
        elif built != a.name:
            ui.hint(box, context, f"'{built}' is built: the screen follows its steps. Build & play this animation "
                                  "to see these.")


def _draw_open(box, context, b) -> None:
    """The open step's settings, under its row (as the step's box in 6 Animation, without the screen: it is this one)."""
    from . import animation, ui
    col = ui.split_props(box)
    col.prop(b, "scr_do", text="Does")
    if b.scr_do == "PLAY":
        col.prop(b, "scr_at", text="From")
        col.prop(b, "scr_speed", text="Speed")
    by_start, _by_length = animation.follows_rules(b)   # "Starts [At] [1.00]", as the step's box (task 0480b)
    row = col.row(align=True)
    row.prop(b, "start_rule", text="Starts")
    sub = row.row(align=True)
    sub.enabled = not by_start
    sub.ui_units_x = 2.6
    sub.prop(b, "start", text="")
    # always ONE line here, problem or not (the panel stays still): the screen is this one, so its name is left out
    note, bad = S.problem(b)
    name = f"'{getattr(S.screen_of(b)[1], 'name', '')}' "
    if note.startswith(name):
        note = note[len(name):]
    r = box.row()
    r.alert = bad
    r.label(text=note or "Lasts until the screen's next step", icon="ERROR" if bad else "INFO")


CLASSES = (FRESING_OT_screen_step_add, FRESING_OT_screen_step_jump, FRESING_OT_screen_step_remove)
