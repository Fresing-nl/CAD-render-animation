"""Test tour set "drive": Drive along a path (task 0846c) – its build and its stops.

The tool trolley drives off the test crane's pad and up the hillside of the made-up terrain, with a stop on its way
(``drive.set_up_test``, shared with the PC check's motion.drive)."""

from __future__ import annotations

import math

from ...core import places
from ..tour import Build, MOTION, _camera, _check, _shot, _update, stop, tour_set

DRIVE_ANIM = "Trolley drives"


@tour_set("drive", "Drive along a path", "test_crane_a.step", added="0.2.652", changed="0.2.685", order=617)
def build_drive(b: Build):
    """Task 0846c: the trolley's path with a stop and a speed dot, and its Drive step."""
    from mathutils import Vector

    from .. import drive
    item, a, _b = drive.set_up_test(b.scene)
    _update()
    cam = _camera(b, "ISO", "Tour view")
    x, y = (sum(p[k] for p in drive.TEST_WAY) / len(drive.TEST_WAY) for k in (0, 1))
    look = Vector((x, y, 0.0))
    at = look + Vector((9.0, -19.0, 11.0))
    m = (look - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    m.translation = at
    cam.matrix_world = m
    shot = _shot(b, "Tour: drive")
    a.name, a.start_shot = DRIVE_ANIM, shot.name
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"


def _check_drive(scene):
    from .. import animation, drive
    a = scene.fresing.animations[DRIVE_ANIM]
    item = drive.active(scene)
    keep = scene.frame_current
    try:
        got = drive.test_check(scene, item, a, a.blocks[0])
    finally:
        scene.frame_set(keep)
    _check(got["end"] < 0.05, f"the trolley ends {got['end']:.2f} m from the end of its path")
    _check(got["lean"] > 2.0, f"it leans {got['lean']:.1f}° on the hillside: it must lean with the ground")
    _check(got["stands"] > 1.9, f"it stands {got['stands']:.1f} s at its stop, not 2 s")
    _check(got["step"] < 0.05, "the Drive step is not as long as the drive")
    return f"{animation.block_label(a.blocks[0])}: {drive.summary(scene, item)}, leans {got['lean']:.1f}° at the end"


def _check_drive_dots(scene):
    from .. import drive, drive_dots
    item = drive.active(scene)
    ln = drive_dots.line_of(scene, item, True)
    _check(ln is not None, "the path has no line")
    kinds = sorted({d.kind for d in ln.dots})
    _check(kinds == ["point", "speed", "stop"], f"the path's dots are {', '.join(kinds)}")
    label = next(d.label for d in ln.dots if d.kind == "speed")
    _check(math.isfinite(float(ln.way.sum())) and label.startswith("10 "), f"the speed dot says '{label}'")
    return f"{len(ln.dots)} dots, {label}, {ln.foot}"


def _check_drive_live(scene):
    from .. import drive, drive_live
    item = drive.active(scene)
    got = drive_live.test_check(scene, item)
    _check(got["metres"] > 3.0 and got["turn"] > 20.0, f"made keys drove the trolley {got['metres']:.1f} m and turned it {got['turn']:.0f}°")
    _check(got["as_driven"] and got["off"] < 0.02, f"the take plays {got['off']:.3f} m beside the drive")
    _check(got["back"] < 1e-6, "the trolley did not go back to its place")
    return f"made keys: {got['metres']:.1f} m in {got['seconds']:.1f} s, {got['head'][0]} at the end, plays as driven"


def _check_drive_device(scene):
    from .. import devices, drive
    got = devices.test_check(scene, drive.active(scene))
    _check(got["waited"], "the drive began before the controller was touched")
    _check(got["metres"] > 2.0 and got["turned"] > 20.0,
           f"a made-up controller drove the trolley {got['metres']:.1f} m and turned it {got['turned']:.0f}° to the left")
    _check(got["gone"] and got["keys"] > 0.5, "with the controller pulled out the arrow keys did not go on")
    _check(got["as_driven"], "the take is not kept as driven")
    return f"a made-up controller: {got['metres']:.1f} m, {got['turned']:.0f}° to the left, pulled out, the arrow keys went on"


stop("drive", MOTION, "drive", "Drive: a trolley up the hill",
     "Press Build & play. The tool trolley drives off the pad, stands still for 2 s at its stop, goes on faster and leans "
     "with the hillside. The Drive step took its length from the path.",
     where=places.where("FRESING_PT_drive"), animation=DRIVE_ANIM, play=True, since="0.2.652", check=_check_drive, order=987)

stop("drive_dots", MOTION, "drive", "Drive: change it in the view",
     "The path lies on the ground with its dots. Press on a point and drag it, press on the line for a new point, turn the "
     "wheel over the green speed dot, right-click for a stop. Every change is one Ctrl+Z.",
     where=places.where("FRESING_PT_drive"), shot="Tour: drive", since="0.2.652", check=_check_drive_dots, order=988)

stop("drive_live", MOTION, "drive", "Drive it yourself: five things",
     "Press Drive it yourself… and try: 1. the arrow keys – the view goes with the trolley, its keys light up on the screen; "
     "2. Shift for slow, Space to stop; 3. C to look from above, the mouse wheel for nearer; 4. Backspace – the last 5 s never "
     "happened; 5. Enter – the panel lists Drawn path and Take 1: click one, then Build & play. Esc throws a drive away.",
     where=places.where("FRESING_PT_drive"), shot="Tour: drive", since="0.2.667", check=_check_drive_live, order=989)

stop("drive_device", MOTION, "drive", "Drive with a game controller",
     "For a PC with a game controller (Xbox type). 1. Plug it in; Fresing > Settings…, tab Controllers: it is listed, and the bars "
     "move with its sticks and triggers. 2. Press Drive it yourself…: the right trigger goes, the left one brakes, the left stick "
     "steers. 3. Pull it out while you drive: the trolley rolls on and the arrow keys take over.",
     where=places.where("FRESING_PT_drive"), shot="Tour: drive", since="0.2.682", check=_check_drive_device, order=989.5)
