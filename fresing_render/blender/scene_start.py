"""1052f. A personal project template with Saved scenes' weather, size and active camera."""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile

import bpy
from mathutils import Matrix

from ..core.template import Template
from . import cameras, compat, ops_main, states


def path():
    return Path(bpy.utils.user_resource("CONFIG")) / "fresing_render" / "start_scene.json"


def save(scene):
    template = ops_main._template_from_scene(scene)
    template.name = "My start scene"
    template.decals = []    # attachments belong to the imported parts
    template.workspace = None
    data = template.to_dict()
    s = scene.fresing
    data["finishes"] = {g.name: [g.mat_key, g.wear, g.rust] for g in s.groups}
    data["world"] = states.settings_json(s, states.WORLD_KEYS)
    data["picture"] = states.settings_json(s, states.OUTPUT_KEYS)
    cam = scene.camera
    if cam:
        bpy.context.view_layer.update()
        data["camera"] = dict(name=cam.name, matrix=[list(row) for row in cam.matrix_world],
                              lens=cam.data.lens, type=cam.data.type, scale=cam.data.ortho_scale,
                              shift_x=cam.data.shift_x, shift_y=cam.data.shift_y,
                              near=cam.data.clip_start, far=cam.data.clip_end)
    dest = path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
        name = tmp.name
    try:
        Path(name).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        os.replace(name, dest)
    finally:
        Path(name).unlink(missing_ok=True)


def apply(scene):
    data = json.loads(path().read_text(encoding="utf-8"))
    template = Template.from_dict(data)
    ops_main.apply_template(scene, template)
    # A rule set only restores groups filled by a rule. The current scheme has hand-made ones too.
    from . import logic, props
    with props.held_looks():
        for scheme in template.schemes:
            if scheme.name == "Current":
                for name, look in scheme.looks.items():
                    group = logic.ensure_group(scene.fresing, name)
                    group.material, group.color = look.material, look.color
                    if name in data.get("finishes", {}):
                        group.mat_key, group.wear, group.rust = data["finishes"][name]
                break
    states.apply_settings_json(scene, data["picture"])
    states.apply_settings_json(scene, data["world"])
    c = data.get("camera")
    if c:
        cam = cameras.add_camera(scene, lens=c["lens"], name=c["name"])
        cam.matrix_world = Matrix(c["matrix"])
        cam.data.type, cam.data.ortho_scale = c["type"], c["scale"]
        cam.data.shift_x, cam.data.shift_y = c["shift_x"], c["shift_y"]
        cam.data.clip_start, cam.data.clip_end = c["near"], c["far"]
    scene.fresing.last_message = "Started with your scene"


class FRESING_OT_scene_start_save(bpy.types.Operator):
    """Offer this light, background, weather, camera, looks and picture settings in New project. Leaves models and steps here"""
    bl_idname = "fresing.scene_start_save"
    bl_label = "Save this as my start scene…"
    bl_options = {"UNDO", "INTERNAL"}
    fr_form = "popup"

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=400, confirm_text="Save")

    def draw(self, context):
        self.layout.label(text="Replace my start scene?" if path().is_file() else "Use with New project on this PC")
        self.layout.label(text="Light, weather, background, active camera, looks and size")
        self.layout.label(text="Objects and animation stay in this project.")

    def execute(self, context):
        if compat.blocked(context.scene):
            self.report({"WARNING"}, compat.blocked(context.scene))
            return {"CANCELLED"}
        try:
            save(context.scene)
        except (OSError, ValueError, TypeError) as exc:
            self.report({"WARNING"}, f"Could not save your start scene: {exc}")
            return {"CANCELLED"}
        self.report({"INFO"}, "New project now offers your start scene")
        return {"FINISHED"}


class FRESING_OT_scene_start_apply(bpy.types.Operator):
    """Apply the saved picture settings in the newly opened project as its first undo step"""
    bl_idname = "fresing.scene_start_apply"
    bl_label = "Use my start scene"
    bl_options = {"INTERNAL", "UNDO"}

    def execute(self, context):
        if compat.blocked(context.scene):
            return {"CANCELLED"}
        try:
            apply(context.scene)
        except (OSError, KeyError, TypeError, ValueError, RuntimeError) as exc:
            context.scene.fresing.last_message = f"Could not use your start scene: {exc}"
            self.report({"WARNING"}, context.scene.fresing.last_message)
        return {"FINISHED"}


CLASSES = (FRESING_OT_scene_start_save, FRESING_OT_scene_start_apply)
