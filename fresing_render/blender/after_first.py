"""1052f. One optional decision after the first real import, separate from the import's undo step."""
from __future__ import annotations

import bpy
from bpy.props import BoolProperty, FloatProperty, StringProperty
from mathutils import Matrix

from . import build, cameras, samples


def bounds(scene, root):
    memo = {}
    parts = [p for p in build.iter_parts(scene) if build.model_root_of(p, memo) == root]
    return build.world_bounds(parts) if parts else None


def span(box):
    lo, hi = box
    return float(max(hi - lo))


def reference(scene):
    """The latest sample, or the width seen by a camera at the origin's distance."""
    pieces = samples.roots(scene)
    if pieces:
        box = bounds(scene, pieces[-1])
        if box:
            return pieces[-1].name, span(box)
    cam = scene.camera
    if cam:
        data = cam.data
        return "", data.ortho_scale if data.type == "ORTHO" else cam.location.length * data.sensor_width / data.lens
    return "", 0.


def mismatch(before, now):
    if min(before, now) > 0 and max(before, now) >= 10 * min(before, now):
        return f"Scene about {before:.3g} m across, model {now:.3g} m."
    return ""


def offer(context, root, previous):
    if not previous or bpy.app.background or not context.window:
        return
    from . import workspaces
    if workspaces.locked(context.scene):
        return
    sample, size, camera = previous
    box = bounds(context.scene, root)
    if not box:
        return
    bpy.ops.fresing.first_placement("INVOKE_DEFAULT", root=root.name, sample=sample, before=size,
                                   now=span(box), had_camera=camera)


def before(scene, first):
    if not first or not (scene.camera or samples.roots(scene)):
        return None
    return (*reference(scene), bool(scene.camera))


def foot(box):
    lo, hi = box
    return ((hi[0]+lo[0])/2, (hi[1]+lo[1])/2, lo[2])


def place(scene, root, sample):
    """Align the two footprints, even for an off-centre CAD origin. Keep other samples."""
    from mathutils import Vector
    old, new = bounds(scene, sample), bounds(scene, root)
    if not old or not new:
        return False
    delta = Vector(foot(old)) - Vector(foot(new))
    root.matrix_world = Matrix.Translation(delta) @ root.matrix_world
    build.set_mat(root, build.PROP_REST_BASIS, root.matrix_basis)
    samples.remove(scene, [sample])
    return True


class FRESING_OT_first_placement(bpy.types.Operator):
    """Use the test piece's position or frame the import with a new camera. Cancel keeps the imported model as it is"""
    bl_idname = "fresing.first_placement"
    bl_label = "Place the model"
    bl_options = {"UNDO", "INTERNAL"}
    fr_form = "popup"

    root: StringProperty(options={"HIDDEN"})
    sample: StringProperty(options={"HIDDEN"})
    before: FloatProperty(options={"HIDDEN"})
    now: FloatProperty(options={"HIDDEN"})
    had_camera: BoolProperty(options={"HIDDEN"})
    replace: BoolProperty(name="Put the model where the test piece stood?",
                          description="Move the model to the test piece’s footprint and take that piece out")
    look: BoolProperty(name="Look at the model", description="Add a fitted camera and keep the original camera too")
    fit: BoolProperty(name="Fit the scene", description="Frame the model in the view and a new camera and refresh the surroundings")

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=395, confirm_text="Apply")

    def draw(self, context):
        layout = self.layout
        if self.sample:
            ob = context.scene.objects.get(self.sample)
            name = ob.get("fr_model_name", "piece").lower() if ob else "piece"
            layout.prop(self, "replace", text=f"Put the model where the test {name.removeprefix('test ')} stood?")
        if self.had_camera:
            layout.label(text="Look at the model, or keep this camera?")
            layout.prop(self, "look", text="Look at the model with a new camera")
        note = mismatch(self.before, self.now)
        if note:
            layout.label(text=note, icon="INFO")
            layout.prop(self, "fit", toggle=True, icon="FULLSCREEN_ENTER")

    def execute(self, context):
        from . import compat, ops_import, world
        scene = context.scene
        root = scene.objects.get(self.root)
        if not root or not root.get(build.PROP_ROOT) or samples.TAG in root or compat.blocked(scene):
            return {"CANCELLED"}
        if self.replace:
            sample = scene.objects.get(self.sample)
            if sample not in samples.roots(scene) or not place(scene, root, sample):
                self.report({"WARNING"}, "The test piece is no longer there")
                return {"CANCELLED"}
        if self.fit or self.replace:
            world.apply(scene, scene.fresing)
            ops_import.frame_views(context, scene)
        if self.fit or self.look:
            cameras.add_camera(scene, "ISO", name="Imported model")
        elif self.replace and not self.had_camera and scene.camera:
            cameras.fit(scene.camera, scene)
        return {"FINISHED"}


CLASSES = (FRESING_OT_first_placement,)
