"""Task 0845b: "What turns with the drum?" – the window that asks when the app is not sure (``winch.question``): a tick per
part beside the drum on its axis (a brake disc, a coupling, a motor nobody named). It opens by itself after a route was
drawn from a winch or a drum was added, and from 4 Motion > Drums and carousels > What turns…, where every part near the
drum is listed. OK puts the ticked parts on the drum's one joint and takes the others off (``winch.set_turning``)."""

from __future__ import annotations

import bpy
from bpy.props import BoolProperty, BoolVectorProperty, StringProperty

from ..core.words import plural
from . import form_window, joints, spool, winch

MOST = 16                       # rows the window shows
SHOWN: dict = {}                # what the open window lists: key, rows [(name, object names, turns now)], sure (in words)
ASKED = [""]                    # the joint a question was opened for last (tests)


def rows_of(scene, joint: str, everything: bool) -> list:
    """[(name, objects, turns now)] the window asks about."""
    return winch.question(scene, joint, everything)[:MOST]


def _read(scene, joint: str, everything: bool) -> list:
    """``rows_of``, kept for the open window: its drawing and its OK go by the same rows, and a redraw reads no mesh."""
    rows = rows_of(scene, joint, everything)
    asked = {ob.name for _n, obs, _on in rows for ob in obs}
    sure = [ob for ob in winch.turns_with(scene, joints.find(scene, joint)) if ob.name not in asked]
    SHOWN.clear()
    SHOWN.update(key=(joint, everything), rows=[(n, [ob.name for ob in obs], on) for n, obs, on in rows],
                 sure=f"{winch.names_text(sure)} {'turns' if len(sure) == 1 else 'turn'} with joint '{joint}'" if sure
                 else "")
    return rows


def ask_later(context, joint: str) -> bool:
    """Opens the question a moment later when there is one (never in the call that added joints: CLAUDE.md 8). True when
    there is something to ask."""
    scene = context.scene
    j = joints.find(scene, joint) if joint else None
    if j is None or not rows_of(scene, joint, False):
        return False
    ASKED[0] = joint
    if not bpy.app.background and getattr(context, "window", None) is not None:
        bpy.app.timers.register(_open, first_interval=0.3)
    return True


def _open():
    if not ASKED[0]:
        return None
    try:
        bpy.ops.fresing.drum_turns("INVOKE_DEFAULT", joint=ASKED[0])
    except RuntimeError as exc:                 # (a window opening already: the panel's button asks the same)
        print("Fresing Render: What turns with the drum not asked:", exc)
    return None


def _say(context, op, text: str, level: str = "INFO") -> None:
    context.scene.fresing.last_message = text
    op.report({level}, text)


class FRESING_OT_drum_turns(bpy.types.Operator):
    """Shows what turns with the drum – barrel, flanges, shaft and wire are found by their shared axis – and lets you
    tick the parts beside it that turn too, such as a brake disc, and untick those that stand still, such as a motor.
    OK puts them right on the drum's one joint"""

    bl_idname = "fresing.drum_turns"
    bl_label = "What turns with the drum?"
    bl_options = {"REGISTER", "UNDO"}
    fr_form = "window"

    joint: StringProperty(name="Joint", options={"SKIP_SAVE", "HIDDEN"},
                          description="The drum's joint. Empty: the chosen drum's")
    everything: BoolProperty(default=False, options={"SKIP_SAVE", "HIDDEN"})
    turns: BoolVectorProperty(name="Turns", size=MOST, default=(False,) * MOST, options={"SKIP_SAVE"},
                              description="Ticked: this part turns with the drum. Not ticked: it stands still")

    @classmethod
    def poll(cls, context):
        from . import lock
        if getattr(context.scene, "fresing", None) is None:
            return False
        if lock.ON[0]:
            cls.poll_message_set(lock.MESSAGE)
            return False
        return True

    def _joint(self, context) -> str:
        if self.joint:
            return self.joint
        sp = spool.active(context.scene)
        return sp.joint if sp is not None else ""

    def invoke(self, context, event):
        name = self._joint(context)
        if joints.find(context.scene, name) is None:
            _say(context, self, "Choose a drum in the list first", "WARNING")
            return {"CANCELLED"}
        self.joint = name
        rows = _read(context.scene, name, self.everything)
        if not rows:
            _say(context, self, "Nothing else lies near this drum: only its own parts turn")
            return {"CANCELLED"}
        self.turns = [k < len(rows) and rows[k][2] for k in range(MOST)]
        _show(context, [ob for _n, obs, _on in rows for ob in obs])
        from . import ops_make
        high, sizes = 215 + 24 * len(rows), ops_make._kept()["sizes"]
        key = "form:fresing.drum_turns"
        if (sizes.get(key) or (0, high))[1] < high:     # (kept from a shorter list: OK would lie out of sight)
            sizes.pop(key)
        return form_window.open(self, context, width=440, height=high,
                                title="What turns with the drum?", confirm="OK", icon="DRIVER_ROTATIONAL_DIFFERENCE")

    def draw(self, context):
        from .ui import wrap
        layout, scene = self.layout, context.scene
        j = joints.find(scene, self.joint)
        if j is None:
            layout.label(text="The drum's joint is gone: close this window")
            return
        if SHOWN.get("key") != (self.joint, self.everything):       # (the script was loaded again under an open window)
            _read(scene, self.joint, self.everything)
        rows = SHOWN["rows"]
        if SHOWN["sure"]:
            wrap(layout, context, SHOWN["sure"], icon="CHECKMARK")
        wrap(layout, context, "Tick what turns with the drum too. These parts are selected in the 3D view.")
        col = layout.column(align=True)
        for k, (name, obs, _on) in enumerate(rows):
            col.prop(self, "turns", index=k, text=name + (f" ({plural(len(obs), 'part')})" if len(obs) > 1 else ""))

    def execute(self, context):
        scene = context.scene
        name = self._joint(context)
        if joints.find(scene, name) is None:
            _say(context, self, "The drum's joint is gone", "WARNING")
            return {"CANCELLED"}
        if SHOWN.get("key") != (name, self.everything):
            _read(scene, name, self.everything)
        rows = [(n, [ob for ob in map(scene.objects.get, obs) if ob is not None], t) for n, obs, t in SHOWN["rows"]]
        SHOWN.clear()
        on = [ob for k, (_n, obs, _t) in enumerate(rows) for ob in obs if self.turns[k]]
        off = [ob for k, (_n, obs, _t) in enumerate(rows) for ob in obs if not self.turns[k]]
        built = bool(scene.fresing.anim_baked)
        try:
            winch.set_turning(scene, name, on, off)
        except RuntimeError as exc:
            _say(context, self, str(exc), "WARNING")
            return {"CANCELLED"}
        now = winch.turns_with(scene, joints.find(scene, name))
        text = f"{plural(len(now), 'part')} {'turns' if len(now) == 1 else 'turn'} with the drum's joint '{name}'"
        if built and not scene.fresing.anim_baked:
            text += ". The Build was taken off: Build again"
        _say(context, self, text)
        return {"FINISHED"}


def _show(context, obs) -> None:
    """The parts asked about, selected in the view."""
    from .ops_flex import _select
    try:
        _select(context, [ob for ob in obs if ob.visible_get()])
    except (RuntimeError, AttributeError):
        pass


CLASSES = (FRESING_OT_drum_turns,)
