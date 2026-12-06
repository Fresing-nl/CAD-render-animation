"""Where a prop for scale goes when you add one (task 0362: 0440 row 9, 0455 row 12).

A prop added with its button stands next to the model **on the camera's side** – beside the model as the active camera
sees it, at the model's front edge, turned to face the camera – and **inside the camera's frame**: when it would be cut
off (or, beside a small product, fill the picture) the camera moves back along its own direction until the model and
the prop fit (the shot is scaled, never the person). Without a camera the prop keeps today's spot (a row along the
model's right-hand side, ``surroundings.add_prop``); scripts and tests that call ``add_prop`` keep that spot too.
"""

from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

GAP = 0.5                    # m between the model's box and the prop
STEPS = 8                    # further out along the side while another prop stands there


BOX = "fr_box"                # task 0508: a library prop's instance empty keeps its box (lo x y z, hi x y z) here


def _box(ob):
    """(lo, hi) of the prop in its own space: its mesh, or a library prop's stored box; None when it has neither."""
    box = ob.get(BOX)
    if box is not None and len(box) == 6:
        b = np.array(list(box), float)
        return b[:3], b[3:]
    me = ob.data
    if me is None or not hasattr(me, "vertices") or not len(me.vertices):
        return None
    co = np.zeros(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    return co.min(axis=0), co.max(axis=0)


def _corners(ob, matrix) -> np.ndarray:
    """World corners of the prop's mesh box at ``matrix`` (its own world matrix may not be updated yet)."""
    box = _box(ob)
    if box is None:
        return np.zeros((0, 3))
    lo, hi = box
    box = np.array([[x, y, z, 1.0] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    return (np.array(matrix) @ box.T).T[:, :3]


def in_frame(scene, cam, pts, pad: float = 0.0) -> bool:
    """Every point in front of the camera and inside its picture (``pad`` = share of the picture kept free)."""
    from bpy_extras.object_utils import world_to_camera_view
    if cam is None or not len(pts):
        return False
    for p in pts:
        v = world_to_camera_view(scene, cam, Vector(p))
        if v.z <= 0 or not (pad <= v.x <= 1 - pad and pad <= v.y <= 1 - pad):
            return False
    return True


def _radius(ob) -> float:
    box = _box(ob)
    if box is None:
        return 0.5
    lo, hi = box
    return 0.5 * float(np.hypot(*(np.asarray(hi) - np.asarray(lo))[:2])) * max(ob.scale[0], ob.scale[1], 1e-9)


def spot(scene, ob):
    """(matrix, side) where ``ob`` stands beside the model on the camera's side, facing the camera; None without a
    camera. Tries the camera's right first, then its left; the first spot whose prop is whole in the frame wins."""
    from . import logic, surroundings
    cam = scene.camera
    if cam is None:
        return None
    bpy.context.view_layer.update()
    mn, mx = (np.asarray(v, float) for v in logic.cached_bounds(scene))
    c = (mn + mx) / 2
    p = np.array(cam.matrix_world.translation)
    v = p[:2] - c[:2]
    if float(np.hypot(*v)) < 1e-6:                             # straight above: the camera's own down direction
        d = np.array(cam.matrix_world.to_quaternion() @ Vector((0.0, 1.0, 0.0)))[:2]
        v = -d if float(np.hypot(*d)) > 1e-6 else np.array([0.0, -1.0])
    v = v / float(np.hypot(*v))
    right = np.array([-v[1], v[0]])                            # the camera's right, looking at the model
    size = mx - mn

    def half(u):
        return 0.5 * (abs(u[0]) * size[0] + abs(u[1]) * size[1])

    r = _radius(ob)
    turn = math.atan2(v[0], -v[1])                            # the prop's front (-y) towards the camera
    z = surroundings.floor_height(scene)
    others = [(np.array(o.location[:2]), _radius(o)) for o in surroundings.props(scene) if o != ob]
    first = None
    for side in (1.0, -1.0):
        out = half(right) + GAP + r
        for _ in range(STEPS):
            xy = c[:2] + side * right * out + v * max(0.0, half(v) - r)
            if all(float(np.hypot(*(xy - q))) >= r + rq + 0.2 for q, rq in others):
                break
            out += 2 * r + 0.3
        M = Matrix.Translation((float(xy[0]), float(xy[1]), z)) @ Matrix.Rotation(turn, 4, "Z")
        if first is None:
            first = (M, side)
        if in_frame(scene, cam, _corners(ob, M)):
            return M, side
    return first


def movable(cam) -> bool:
    """A camera Add prop may move: not keyed (a built animation's camera), not riding on a parent or a constraint
    (a turntable, a camera ride) – those would be put back or thrown off."""
    ad = cam.animation_data
    return not ((ad is not None and (ad.action is not None or len(ad.drivers))) or cam.parent is not None
                or len(cam.constraints))


def frame_in(scene, obs, partly: bool = False) -> bool:
    """When a prop is not whole in the active camera's picture, the camera moves along its own direction until the
    model and the props fit (the Space around of 5 Scene & Render). ``partly``: only when some of it is in the picture
    already (a person clicked wholly outside it walks in later). Returns whether the camera moved."""
    from bpy_extras.object_utils import world_to_camera_view

    from . import cameras
    cam = scene.camera
    if cam is None or cam.type != "CAMERA" or not movable(cam):
        return False
    bpy.context.view_layer.update()
    pts = [_corners(ob, ob.matrix_world) for ob in obs]
    pts = np.concatenate(pts) if pts else np.zeros((0, 3))
    if not len(pts) or in_frame(scene, cam, pts):
        return False
    if partly:
        seen = [world_to_camera_view(scene, cam, Vector(p)) for p in pts]
        if not any(v.z > 0 and 0 <= v.x <= 1 and 0 <= v.y <= 1 for v in seen):
            return False
    model = cameras.frame_points(scene, "MODEL")[0]
    margin = cameras.SPACE.get(scene.fresing.view_space, 1.06)
    cameras.fit(cam, scene, margin=margin, points=np.concatenate([model, pts]))
    return True


def place(scene, ob) -> bool:
    """Put a just-added prop beside the model on the camera's side and see that it is in the frame. Returns whether
    the camera moved."""
    at = spot(scene, ob)
    if at is not None:
        ob.matrix_world = at[0]
    return frame_in(scene, [ob])
