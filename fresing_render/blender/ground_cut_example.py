"""The example of the look into the ground (task 0869b): the invented cable trencher of test_ground_cut.step
(tools/make_test_ground_cut.py) set up as a user would. Shared by the test tour, the PC check, the tests and the guide."""

from __future__ import annotations

import math

import bpy

from . import animation, joints
from .soil_example import named

MODEL = "test_ground_cut.step"
ANIMATION = "Look into the trench"
PIN = (-2.5, 1.15)                    # m, x and z the boom turns about (as in the model's maker)
FOOT = -1.9085                        # m, the slot's bottom under the ground
WAY = 7.0                             # m the machine drives


def add_joints(scene) -> list:
    """Trencher (slides along X), Boom (turns up and down)."""
    from mathutils import Vector
    m = named(scene, "TRENCHER.ASM").matrix_world
    joints.create(scene, "SLIDE", [named(scene, "TRENCHER.ASM")], m @ Vector((0, 0, 0)), m.to_3x3() @ Vector((1, 0, 0)),
                  name="Trencher")
    joints.create(scene, "ROTATE", [named(scene, "BOOM.ASM")], m @ Vector((PIN[0], 0, PIN[1])), m.to_3x3() @ Vector((0, 1, 0)),
                  name="Boom")
    bpy.context.view_layer.update()
    return ["Trencher", "Boom"]


def set_up(scene, length: float = 11.0) -> None:
    """The choices: the chain digs, the cable is what the depth line shows."""
    s = scene.fresing.ground_cut
    s["digger"], s["length"] = named(scene, "CHAIN"), length
    s["mark_part"], s["mark_text"] = named(scene, "CABLE 1"), "Cable"
    s.on = True


def add_animation(scene, seconds: float = 6.0):
    """The ground opens while the machine drives."""
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = ANIMATION, 0.0, "25"
    k = seconds / 6.0
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing, b.use_from, b.to_dist = "JOINT", "Trencher", 0.0, 6.0 * k, "LINEAR", True, WAY
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.easing, b.ground_from, b.ground_to = "GROUND", 0.5 * k, 2.0 * k, "SMOOTH", 0.0, 100.0
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    return a


def set_up_test(scene, seconds: float = 6.0):
    add_joints(scene)
    set_up(scene)
    return add_animation(scene, seconds)
