"""Camera: cut, move, orbit, ride, fly a path, aim (task 0585g; number 2). Its keys are written after the loop over the
steps (``animation._bake``: the camera track of all camera steps at once)."""

from __future__ import annotations

from . import PLAY, STATE, Kind, OnTimeLine
from ._common import easing_row

NEW_MODES = ("RIDE", "PATH", "AIM")       # a ride, a path or an aim follows its part (task 0087)


def label(b) -> str:
    if b.camera_mode in NEW_MODES:
        from .. import camera_path
        return camera_path.label(b)
    from ...core import units
    cam = b.camera.name if b.camera else "?"
    return {"CUT": f"Cut to {cam}", "MOVE": f"Camera to {cam}",
            "ORBIT": f"Orbit {units.show(b.orbit_angle, 'angle', mdec=0)}"}.get(b.camera_mode, "Camera")


def instant(b) -> bool:
    return b.camera_mode == "CUT"


def bake(k, b, f0, f1) -> None:
    k.cam_blocks.append(b)


def _pick_row(layout, context, name: str, empty: str, op: str) -> None:
    """The part a step works on, with the button that takes the selected one under it. Nothing picked yet: the
    prompt in the name's place (beside the button it was cut off). The same rows either way (task 0422, 0457 row 11:
    the rows under it moved up when a part was picked, and the next click landed in Duration)."""
    from ..ui import wrap
    if not name:
        wrap(layout, context, empty, icon="ERROR", inset=12)
    else:
        layout.label(text=name, icon="OBJECT_DATA")
    layout.operator(op, text="Use selected", icon="EYEDROPPER")


def draw(context, box, col, scene, a, b) -> None:
    """The settings of a Camera step: the six modes in two rows, then the mode's own settings (task 0087)."""
    from ...core.words import plural
    from ..ui import big, split_props
    for modes in (("CUT", "MOVE", "ORBIT"), ("RIDE", "PATH", "AIM")):
        row = box.row(align=True)
        for m in modes:
            row.prop_enum(b, "camera_mode", m)
    from .camera_move import move_menu, shake_rows          # task 0854b: "Ready-made ▾"; 0854e: Shake
    move_menu(box, b)
    mode = b.camera_mode
    if mode == "ORBIT":
        split_props(box).prop(b, "orbit_angle", text="Turn")
    elif mode in ("CUT", "MOVE"):
        col = split_props(box)
        col.prop(b, "camera", text="To camera")
        row = col.row()
        row.active = mode == "MOVE"                         # (always drawn: the rows under it stay still)
        row.prop(b, "cam_arc")
    elif mode == "RIDE":
        box.label(text="Ride on:")
        _pick_row(box, context, b.target_name, "Pick the part it rides on", "fresing.block_target")
        col = split_props(box)
        col.prop(b, "ride_camera", text="Seat camera")
        col.prop(b, "ride_look", text="Look")
        if b.ride_look == "WITH":
            col.prop(b, "ride_level", text="Keep level")
    elif mode == "PATH":
        n = len(b.path_points)
        box.label(text=f"Path: {plural(n, 'point')}" + ("" if n else " – make it below"), icon="CURVE_PATH")
        big(box, "fresing.path_from_cameras", "Make path from saved cameras", "OUTLINER_OB_CAMERA")
        row = box.row(align=True)
        row.operator("fresing.path_add_view", text="Add this view", icon="ADD")
        row.operator("fresing.path_remove_point", text="", icon="REMOVE")
        row.operator("fresing.path_clear", text="", icon="TRASH")
        box.operator("fresing.path_edit", text="Edit in the view", icon="CURVE_BEZCURVE")   # task 0528
        col = split_props(box)
        col.prop(b, "path_from_here", text="From where it is")
        col.prop(b, "path_closed", text="Closed loop")              # task 0551d
        col.prop(b, "path_look", text="Look")
    if mode in ("MOVE", "ORBIT", "RIDE"):                   # task 0528: a built step's camera as a curve to edit
        box.operator("fresing.path_make_curve", text="Make it a curve", icon="CURVE_BEZCURVE")
    if mode == "AIM" or (mode == "RIDE" and b.ride_look == "PART") or (mode == "PATH" and b.path_look == "PART"):
        box.label(text="Keep in the middle:")
        _pick_row(box, context, b.aim_name, "Pick the part to keep in the middle", "fresing.aim_target")
    shake_rows(split_props(box), b)


def draw_motion(col, b) -> None:
    new_cam = b.camera_mode in NEW_MODES
    if new_cam and b.camera_mode == "PATH":            # task 0528: even speed, two ticks for the ramps
        row = col.row(align=True)
        row.prop(b, "path_slow_start", toggle=True)
        row.prop(b, "path_slow_stop", toggle=True)
        sub = col.row()
        sub.active = b.easing != "LINEAR"               # (always drawn: the rows under it stay still)
        sub.prop(b, "ramp", text="Ramp (s)")
    elif not new_cam:                                  # a ride or a turn follows its part
        easing_row(col, b)
    if new_cam:
        col.prop(b, "cam_blend", text="Blend in (s)")


def add(context, a, b) -> None:
    """Task 0767 (0757 point 8), 0851a: every new camera step cuts. The first one to the camera you look through (a
    film opens on a view); a later one to the next camera – the one you look through when the step above did not use
    it yet, else the next one in the camera list. **Move to** is a click away."""
    scene = context.scene
    above = [x for x in a.blocks if x != b and x.kind == "CAMERA"]
    cams = _cameras(scene)
    now = scene.camera if scene.camera is not None and scene.camera in cams else None
    b.camera_mode = "CUT"
    if not above:
        b.camera = now
        return
    last = next((x.camera for x in reversed(above) if x.camera_mode in ("CUT", "MOVE") and x.camera is not None),
                None)
    if now is not None and now != last:
        b.camera = now
    elif last is not None and last in cams and len(cams) > 1:
        b.camera = cams[(cams.index(last) + 1) % len(cams)]
    else:
        b.camera = now


def _cameras(scene) -> list:
    """The cameras a step may go to, in the camera list's order (not the animation's own camera)."""
    from .. import cameras
    return [c for c in cameras.fr_cameras(scene) if not c.get("fr_anim_camera")]


def duplicate(context, a, src, nb) -> None:
    if nb.camera_mode == "PATH":
        from .. import camera_path               # its own points and its own line (task 0087)
        camera_path.copy_path(context.scene, src, nb)


def _role(scene, b) -> str:
    return STATE if b.camera_mode in ("CUT", "MOVE") else PLAY


def _check(scene, b) -> str:
    mode = b.camera_mode
    if mode in ("CUT", "MOVE") and b.camera is None:
        return "pick a camera first"
    if mode == "RIDE" and not b.target_uid:
        return "pick the part the camera rides on first"
    if mode == "PATH" and not len(b.path_points):
        return "give the path its points first"
    return "pick the part to keep in the middle first" if mode == "AIM" and not b.aim_uid else ""


def _name(b) -> str:
    return b.camera.name if b.camera_mode in ("CUT", "MOVE") and b.camera is not None else ""


TIME_LINE = OnTimeLine(_role, ("camera",), check=_check, name_of=_name)

KINDS = (Kind("CAMERA", 2, "Camera", "Cuts to a camera, flies to it, or turns around the model", "VIEW_CAMERA",
              label_of=label, instant=instant, bake=bake, draw=draw, draw_motion=draw_motion, add=add,
              time_line=TIME_LINE,
              duplicate=duplicate, camera=lambda b: b.camera_mode),)
