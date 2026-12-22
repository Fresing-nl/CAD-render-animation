"""Prep 0803: the invented scenes of the clips (and of tests/test_swing_app.py)."""
import math
import os

import bpy
import numpy as np

from fresing_render.blender import joints, lifting, lifting_rig
from fresing_render.core import lifting_library as LL


def anim(scene, fps="30"):
    a = scene.fresing.animations.add()
    a.name, a.fps = "Lift", fps
    return a


def step(a, j, t, d, to):
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration = "JOINT", j.name, t, d
    if j.kind == "SLIDE":
        b.to_dist = to
    else:
        b.to_angle = to


def mobile(scene, style, crane="AT-40", slew=60.0, seconds=5.0, rest=7.0, size=(2.4, 1.6, 1.4)):
    c = lifting.place(bpy.context, os.path.join(LL.BUILTIN_DIR, crane), (0, 0, 0), 0.0)
    lifting.apply_pose(scene, c, "Set up")
    ld = lifting.new_box(scene, size, 3.0, location=(5.5, 8.0, 0.0), name="Crate")
    lifting._update()
    P = lifting_rig.load_points(ld)
    lo, hi = P.min(axis=0), P.max(axis=0)
    box = ld.box or ld.parts[0].obj
    for x in (lo[0] + 0.1, hi[0] - 0.1):
        for y in (lo[1] + 0.1, hi[1] - 0.1):
            lifting_rig.add_point(scene, ld, box, (x, y, hi[2]))
    ld.sling_length = 2.0
    ld.leg_length = 2.0
    r = lifting.hook_to(scene, c, lifting.above_load(scene, ld, rigging=True, crane=c), ld)
    assert r.ok, r.reason
    lifting._update()
    lifting_rig.hang(scene, c, ld)
    g = lifting_rig.ground_gap(scene, ld)["gap"]
    rig = lifting.rig_of(c)
    J = lambda k: joints.find(scene, lifting.prefix(c) + rig.role[k])       # noqa: E731
    h = joints.get_value(J("hoist"))
    joints.set_value(J("hoist"), h + g)                                      # standing on the ground
    lifting._update()
    h, s = joints.get_value(J("hoist")), joints.get_value(J("slew"))
    a = anim(scene)
    step(a, J("hoist"), 0.0, 2.0, h - 1.9)
    step(a, J("slew"), 2.0, seconds, s + math.radians(slew))
    step(a, J("hoist"), 2.0 + seconds + rest, 2.5, h)
    name = J("hoist").name
    J("hoist").swing = style
    return c, ld, a, name


def lookat(cam, eye, to):
    from mathutils import Vector
    d = Vector(to) - Vector(eye)
    cam.matrix_world = __import__("mathutils").Matrix.Translation(eye) @ d.to_track_quat("-Z", "Y").to_matrix().to_4x4()


def np3(v):
    return np.asarray(v, float)
