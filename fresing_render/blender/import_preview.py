"""A STEP import's temporary view. Nothing added to the project or undo history."""
from __future__ import annotations

import numpy as np

# Two triangles on each face. Face shading gives depth even in an empty scene.
_FACES = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6],
                   [0, 2, 6, 4], [1, 5, 7, 3]])[:, [0, 1, 2, 0, 2, 3]]
_SHADE = (.46, .71, .66, .52, .33, .95)
_active = None


def geometry(boxes, axis):
    points = np.asarray(boxes, dtype=np.float32).reshape(-1, 8, 3)
    if axis == "Y":
        points = points[:, :, [0, 2, 1]]
        points[:, :, 1] *= -1
    pos = points[:, _FACES].reshape(-1, 3)
    rgba = np.ones((6, 4), dtype=np.float32)
    rgba[:, :3] = np.outer(_SHADE, (.33, .72, .87))
    return pos, np.tile(rgba.repeat(6, axis=0), (len(points), 1))


class _View:
    def __init__(self, area, job):
        import bpy
        self.area, self.job = area, job
        self.batch = None
        self.space = area.spaces.active
        view = self.space.region_3d
        self.saved = (view.view_location.copy(), view.view_distance, view.view_rotation.copy(),
                      view.view_perspective, self.space.clip_end)
        self.handle = bpy.types.SpaceView3D.draw_handler_add(self.draw, (), "WINDOW", "POST_VIEW")

    def draw(self):
        import bpy
        import gpu
        from gpu_extras.batch import batch_for_shader
        if bpy.context.area != self.area or not self.job.boxes or self.job.done:
            return
        try:
            if self.batch is None:
                self.shader = gpu.shader.from_builtin("FLAT_COLOR")
                pos, colors = geometry(self.job.boxes, self.axis)
                self.batch = batch_for_shader(self.shader, "TRIS", {"pos": pos, "color": colors})
            depth, mask = gpu.state.depth_test_get(), gpu.state.depth_mask_get()
            try:
                gpu.state.depth_test_set("LESS_EQUAL")
                gpu.state.depth_mask_set(True)
                self.batch.draw(self.shader)
            finally:
                gpu.state.depth_mask_set(mask)
                gpu.state.depth_test_set(depth)
        except Exception:  # no graphics context or an unsupported driver
            self.job.boxes = None

    def update(self, axis):
        self.axis = axis
        if self.batch is None:
            points = np.asarray(self.job.boxes).reshape(-1, 3)
            if axis == "Y":
                points = points[:, [0, 2, 1]]
                points[:, 1] *= -1
            lo, hi = points.min(axis=0), points.max(axis=0)
            view = self.space.region_3d
            if view.view_perspective == "CAMERA":
                view.view_perspective = "PERSP"
            view.view_location = (lo + hi) / 2
            view.view_distance = max(.1, float(np.linalg.norm(hi - lo))) * 1.15
            self.space.clip_end = max(self.space.clip_end, 20 * view.view_distance)
        self.batch = None
        self.area.tag_redraw()


def show(context, job, axis):
    global _active
    try:
        if _active is None or _active.job is not job:
            clear()
            area = max((a for a in context.screen.areas if a.type == "VIEW_3D"),
                       key=lambda a: a.width * a.height, default=None)
            if area is None:
                return
            _active = _View(area, job)
        _active.update(axis)
    except Exception:
        clear()


def clear(job=None, keep_rotation=False):
    global _active
    import bpy
    if _active is None or (job is not None and _active.job is not job):
        return
    old, _active = _active, None
    try:
        bpy.types.SpaceView3D.draw_handler_remove(old.handle, "WINDOW")
        view = old.space.region_3d
        (view.view_location, view.view_distance, rotation,
         view.view_perspective, old.space.clip_end) = old.saved
        if not keep_rotation:
            view.view_rotation = rotation
        old.area.tag_redraw()
    except (ReferenceError, ValueError, RuntimeError, AttributeError):
        pass  # the area or the file closed
