"""A truck with a loader crane and boxes round it, for the tests of task 0897b (a helper, no test)."""
import math

import bpy
import numpy as np

from fresing_render.blender import loader_crane as LC, vehicles as B
from fresing_render.core import vehicles as V


def truck(scene, size="s", at="behind_cab", where=(0.0, 0.0, 0.0), heading=.3, ready=True, **own):
    sp = V.change(V.new("truck", design="truck_site"), axles="8x4" if size in ("l", "xl") else "4x2", body="flat", crane="loader", crane_at=at, crane_size=size, **own)
    root = B.add(scene, sp, where, heading)
    if ready:
        LC.make_ready(scene, root)
    bpy.context.view_layer.update()
    return root


def ground(scene, size=80.0):
    bpy.ops.mesh.primitive_plane_add(size=size)
    ob = bpy.context.object
    ob.name, ob["fr_prop"] = "Yard", "yard"
    return ob


def box(name, at, size, yaw=0.0):
    """A box that stands at a place: ``at`` = the middle of its underside."""
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.object
    ob.name, ob["fr_prop"] = name, "box"
    ob.dimensions, ob.location, ob.rotation_euler[2] = size, (at[0], at[1], at[2] + size[2] / 2), yaw
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.context.view_layer.update()
    return ob


def beside(root, x, y, z=None):
    """A place given from the crane's axis: ``x`` ahead, ``y`` to the left. ``z`` None: the ground."""
    t = LC.of(root)
    p = np.array(root.matrix_world) @ np.r_[t.at[:2, 3] + (x, y), 0.0 if z is None else z, 1.0]
    return tuple(float(q) for q in p[:3])


def on_bed(scene, root, ob, back):
    """The place on the truck's bed ``back`` m behind the crane."""
    x, y, _z = beside(root, -back, -LC.of(root).crane.y_mid)
    return x, y, LC.under(scene, ob, x, y, 2.5)


def middle(ob):
    """The middle of a box's underside now."""
    P = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])
    return np.r_[P[:, :2].mean(0), P[:, 2].min()]


def heading(ob):
    return math.atan2(ob.matrix_world[1][0], ob.matrix_world[0][0])
