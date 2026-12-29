"""Ready-made move: Orbit, Loop, Push in, Crane up … (task 0854b; number 19). The step keeps the choices only; the way is
worked out at every Build (``blender/camera_moves.py``, ``core/camera_moves.py``), after the loop over the steps with the
other camera steps (``animation._camera_track``)."""

from __future__ import annotations

from . import PLAY, Kind, OnTimeLine


def label(b) -> str:
    from .. import camera_moves
    name = camera_moves.kind_of(b).label
    if camera_moves.pulls(b) and b.aim_uid and b.far_uid:
        return f"{name}: {b.aim_name} to {b.far_name}"
    if camera_moves.part_uid(b):
        to = {"PUSH_IN": "to", "PULL_OUT": "from", "FOLLOW": "", "FOCUS_PULL": "from"}.get(b.mv_kind, "round")
        return " ".join(x for x in (name, to, b.aim_name) if x)
    return name


def bake(k, b, f0, f1) -> None:
    k.cam_blocks.append(b)


def draw(context, box, col, scene, a, b) -> None:
    """The move and only the options it has, what it goes round, and one row that says how it comes out."""
    from ...core import camera_moves as cm
    from .. import camera_moves
    from ..ui import split_props
    move_menu(box, b)
    kind = camera_moves.kind_of(b)
    col = split_props(box)
    if "turn" in kind.options:
        col.prop(b, "mv_turn")
        row = col.row(align=True)                   # (a row of their own: beside the number they are cut off)
        for t in kind.turns:
            row.operator("fresing.camera_move_turn", text=f"{t:.0f}°", depress=_is_turn(b, t)).turn = t
    for key in kind.options:
        if key in cm.OPTIONS and key != "pace":
            option_row(col, b, key)
    if camera_moves.has_side(b):
        row = col.row(align=True)
        row.prop(b, "mv_side_shown")
        row.operator("fresing.camera_move_side", text="", icon="HIDE_OFF")
        row.operator("fresing.camera_move_side", text="", icon="LOOP_BACK").own = True
    if camera_moves.pulls(b):                       # task 0854e: sharp on the first, then on the second
        part_row(box, b.aim_uid and f"Sharp first: {b.aim_name}", "Sharp first: pick a near part")
        part_row(box, b.far_uid and f"Then: {b.far_name}", "Then: pick a part further away", far=True)
    elif kind.part:
        part_row(box, b.aim_uid and b.aim_name, "Pick the part it follows" if b.mv_kind == "FOLLOW" else "The whole model")
    shake_rows(split_props(box), b)
    note_row(box, *camera_moves.row(camera_moves.words(scene, a, b)))


def option_row(col, b, key: str) -> None:
    """An option: a slider with its ready choices behind the arrow (task 0854e), or only the choices when it is no number."""
    from .. import camera_moves
    if key not in camera_moves.SLIDERS or camera_moves.own_of(b, key) == "EYE":       # (a person's eye is no angle)
        col.prop(b, "mv_" + key)
        return
    row = col.row(align=True)
    row.prop(b, f"mv_{key}_by", slider=True)
    row.prop(b, "mv_" + key, text="", icon_only=True)


def part_row(box, name: str, empty: str, far: bool = False) -> None:
    """The part a move works on: its name, X, and Use selected under it (the same rows with and without one)."""
    part = box.column(align=True)
    row = part.row(align=True)
    row.label(text=name or empty, icon="OBJECT_DATA" if name else "SCENE_DATA" if "whole" in empty else "QUESTION")
    op = part.operator("fresing.camera_move_part", text="Use selected", icon="EYEDROPPER")
    op.clear, op.far = False, far
    sub = row.row(align=True)
    sub.enabled = bool(name)
    op = sub.operator("fresing.camera_move_part", text="", icon="X")
    op.clear, op.far = True, far


def shake_rows(col, b) -> None:
    """The shake of a camera step, of every kind (task 0854e): three rows that are always there."""
    col.prop(b, "cam_shake")
    sub = col.column()
    sub.active = b.cam_shake != "NONE"
    sub.prop(b, "cam_shake_strength", slider=True)
    sub.prop(b, "cam_shake_speed", slider=True)


def note_row(box, short: str, text: str, bad: bool) -> None:
    """The one row that says how the move comes out: always there, the whole sentence as its tooltip."""
    from .. import camera_moves
    row = box.row()
    row.alert = bad
    row.active = bad or short != camera_moves.FINE
    row.operator("fresing.camera_move_note", text=short, emboss=False,
                 icon="ERROR" if bad else "CHECKMARK" if short == camera_moves.FINE else "INFO").note = text


def _is_turn(b, degrees: float) -> bool:
    import math
    return abs(math.degrees(b.mv_turn) - degrees) < 0.05


def move_menu(box, b) -> None:
    """"Ready-made ▾": the moves as picture tiles (the popover ``FRESING_PT_camera_tiles``)."""
    from .. import camera_moves
    ready = b.kind == camera_moves.KIND
    row = box.row(align=True)
    row.popover("FRESING_PT_camera_tiles", text=f"Ready-made: {camera_moves.kind_of(b).label}" if ready else "Ready-made",
                icon="CAMERA_DATA")


def add_menu(layout) -> None:
    """The + menu's step kinds, the ready-made moves as "Camera moves ▸" in place of their one row."""
    from . import all as kinds
    for k in kinds():
        if k.id == "CAMERA_MOVE":
            layout.menu("FRESING_MT_camera_moves_add", text="Camera moves", icon=k.icon)
        else:
            layout.operator("fresing.block_add", text=k.menu_label(), icon=k.icon).kind = k.id


def draw_motion(col, b) -> None:
    from .. import camera_moves
    option_row(col, b, "pace")
    row = col.row()
    row.active = b.mv_kind != "LOOP"               # (a round that starts again has one speed)
    row.prop(b, "mv_motion")
    col.prop(b, "mv_blend")


def add(context, a, b) -> None:
    from .. import camera_moves
    b.cam_blend = 0.0
    camera_moves.give_length(context.scene, a, b)


TIME_LINE = OnTimeLine(PLAY, ("camera",))

KINDS = (Kind("CAMERA_MOVE", 19, "Ready-made move", "A camera move that fits the machine by itself: Orbit, Loop, Push in, "
              "Crane up, Hero, Slide, Top-down, Follow …", "CAMERA_DATA", new_duration=6.0, label_of=label, bake=bake, draw=draw,
              draw_motion=draw_motion, add=add, camera=lambda b: "READY", time_line=TIME_LINE),)
