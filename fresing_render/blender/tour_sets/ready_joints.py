"""Test tour set "ready_joints": a ball, a universal joint, a screw, a shaft that turns and slides, a part on a flat face, a pin
in a slot (task 0857c) – its build and its stop."""

from __future__ import annotations

import math

from ..tour import Build, MOTION, _animation, _camera, _check, _look, _shot, _surround, _update, stop, tour_set


@tour_set("ready_joints", "Six ready joints", "test_ready_joints.step", added="0.2.688", order=118)
def build_ready_joints(b: Build):
    from .. import ready_joints_example
    sc = b.scene
    _look("PRODUCT")
    ready_joints_example.set_up_test_model(sc)
    _update()
    _surround(b, "FACTORY")
    _camera(b, "FRONT", "Tour view")
    shot = _shot(b, "Tour: ready joints")
    a = _animation(b, "Six ready joints", shot.name)

    def step(joint, start, seconds, name, deg=None, mm=None):
        blk = a.blocks.add()
        blk.kind, blk.joint, blk.start, blk.duration = "JOINT", joint, start, seconds
        if deg is not None:
            blk.to_angle = math.radians(deg)
        else:
            blk.to_dist = mm / 1000.0
        blk.name = name
    step("Hook: tilt 1", 0.0, 2.0, "The hook swings", deg=25)
    step("Hook: tilt 2", 1.0, 2.0, "… and sideways", deg=20)
    step("Hook: tilt 1", 4.0, 2.0, "Back", deg=0)
    step("Hook: tilt 2", 4.0, 2.0, "Back", deg=0)
    step("Hook: turn", 0.0, 6.0, "It turns", deg=180)
    step("Drive shaft: shaft", 0.0, 6.0, "The shaft turns", deg=720)
    step("Spindle: turn", 0.0, 6.0, "The spindle turns", deg=-3600)
    step("Quill: slide", 0.0, 3.0, "Quill down", mm=-30)
    step("Quill: slide", 3.0, 3.0, "Quill up", mm=30)
    step("Quill: turn", 0.0, 6.0, "The quill turns", deg=360)
    step("Block: slide 1", 0.0, 2.0, "The block slides", mm=70)
    step("Block: slide 2", 2.0, 2.0, "… and across", mm=60)
    step("Block: turn", 3.0, 3.0, "… and turns", deg=90)
    step("Lever: slide", 0.0, 3.0, "Along its slot", mm=75)
    step("Lever: slide", 3.0, 3.0, "Back", mm=0)
    step("Lever: turn", 0.0, 6.0, "The lever turns", deg=60)


def _check_ready_joints(scene):
    from .. import joint_sets, ready_joints_example
    _check(len(joint_sets.every(scene)) == 6, f"{len(joint_sets.every(scene))} ready joints, not 6")
    worst = {}
    last = max(2, scene.frame_end)
    for k in range(9):
        scene.frame_set(1 + round(k * (last - 1) / 8))
        _update()
        for kind, off in ready_joints_example.test_errors(scene).items():
            worst[kind] = max(worst.get(kind, 0.0), off)
    _check(len(worst) == 6 and max(worst.values()) < 0.02, f"a part stands beside its joint (mm): {worst}")
    return f"6 ready joints, each part where its machine would hold it to {max(worst.values()):.4f} mm"


stop("ready_joints", MOTION, "ready_joints", "Six ready joints",
     "Left to right: a hook that swings and turns on a ball, two shafts with a universal joint, a spindle that moves its nut, "
     "a quill that slides and turns, a block that goes anywhere on its table, a lever whose pin runs in a slot. Each is one "
     "row in the joint list, made with one to three clicks.",
     where="4 Motion > Joints > More kinds…", animation="Six ready joints", play=True, check=_check_ready_joints, auto="clip",
     since="0.2.688", order=497.5)
