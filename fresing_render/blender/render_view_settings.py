"""Render this view's settings window (task 0467): the values, the drawing, and the one picture's own settings.

Make > **Render this view** opens a small function window (``form_window``) – Quality, Size, Shape, Light, Denoise,
File, Save to – with Render and Cancel. The choice is used for that picture only and put back afterwards: the Picture's
settings (Make > Picture), its cameras and the scene's light stay as they were. The last choice is kept in the project
(``scene.fresing.view_render``); a project without one (also one made before 0467) starts from the Picture's settings.
Shift-click renders at once with the last choice.

``Borrow`` does the work around the render: what the Picture's code reads (its file type, the scene's light) is set for
the moment of the render, the render's size and denoise are set after the Picture's own preparation, and ``put_back``
returns all of it – after the render, a stop, a refusal and an error.
"""

from __future__ import annotations

import os

import bpy

from ..core import view_render as vr

KEYS = ("quality", "size", "shape", "light", "denoise", "file_type", "folder")
INTRO = "What the 3D view shows, as a picture. Your Picture settings are not changed."


def picture_defaults(scene) -> dict:
    """The window's values before a first choice: the Picture's own settings."""
    s = scene.fresing
    return {"quality": s.quality, "size": vr.PICTURE, "shape": vr.VIEW, "light": vr.SCENE, "denoise": True,
            "file_type": s.out_file_type, "folder": ""}


def last_choice(scene) -> dict:
    """The last choice in this project, else the Picture's settings."""
    v = getattr(scene.fresing, "view_render", None)
    if v is None or not v.used:
        return picture_defaults(scene)
    return {k: getattr(v, k) for k in KEYS}


def remember(scene, choice: dict) -> None:
    v = scene.fresing.view_render
    for k in KEYS:
        if k in choice and getattr(v, k) != choice[k]:
            setattr(v, k, choice[k])
    v.used = True


def picture_full(scene) -> tuple:
    from . import render
    size = render.picture_size(scene.fresing)
    return size.width, size.height


def full_size(scene, choice: dict, rv3d=None) -> tuple:
    """(width, height) before the quality's percentage. In camera view the picture has the Picture's shape."""
    aspect = None
    if rv3d is not None and getattr(rv3d, "view_perspective", "") != "CAMERA":
        aspect = vr.view_aspect(rv3d.window_matrix)
    return vr.full_size(choice["size"], choice["shape"], picture_full(scene), aspect)


def saved_size(scene, choice: dict, rv3d=None) -> tuple:
    return vr.saved_size(full_size(scene, choice, rv3d), choice["quality"])


def folder_of(scene, choice: dict) -> str:
    """Task 0717 (row 16): the folder this picture goes to – the typed one, else where a picture of ITS quality goes
    (a finished one: the "for the customer" folder). The window's "Saved in" line and the file both ask here."""
    from . import render
    typed = bpy.path.abspath(choice.get("folder") or "")
    return typed or render.dir_for(scene, "VIEW", choice.get("quality") or scene.fresing.quality)


def output_path(scene, choice: dict) -> str:
    """``<project>_View_<date>_<time>`` (task 0308) in the chosen folder, else where the Picture's pictures go."""
    from . import render
    # its ending follows the borrowed file type; its folder follows the window's quality (task 0717)
    path = render.view_output_path(scene, scene.fresing, quality=choice.get("quality"))
    folder = bpy.path.abspath(choice.get("folder") or "")
    if not folder:
        return path
    os.makedirs(folder, exist_ok=True)
    base, ext = os.path.splitext(os.path.basename(path))
    out = os.path.join(folder, base + ext)
    n = 2
    while os.path.exists(out):
        out = os.path.join(folder, f"{base}_{n:03d}{ext}")
        n += 1
    return out


class Borrow:
    """The one picture's settings, and putting everything back."""

    def __init__(self, scene, choice: dict, size: tuple):
        self.scene_name = scene.name
        self.choice = dict(choice)
        self.size = tuple(size)
        r, s = scene.render, scene.fresing
        self.kept = {"file_type": s.out_file_type, "lighting": s.lighting,
                     "res": (r.resolution_x, r.resolution_y, r.resolution_percentage),
                     "denoise": bool(scene.cycles.use_denoising) if hasattr(scene, "cycles") else None}
        self.done = False

    def before(self, scene) -> None:
        """Before the Picture's preparation: what it reads from the project (file type, light)."""
        s = scene.fresing
        if s.out_file_type != self.choice["file_type"]:
            s.out_file_type = self.choice["file_type"]
        light = self.choice["light"]
        if light != vr.SCENE and s.lighting != light:
            s.lighting = light
        self.size_now(scene)

    def size_now(self, scene) -> None:
        r = scene.render
        if (r.resolution_x, r.resolution_y) != self.size:
            r.resolution_x, r.resolution_y = self.size

    def after_prepare(self, scene) -> None:
        """After the Picture's preparation (which sets its own size and denoise): this picture's."""
        self.size_now(scene)
        if hasattr(scene, "cycles") and scene.cycles.use_denoising != bool(self.choice["denoise"]):
            scene.cycles.use_denoising = bool(self.choice["denoise"])

    def put_back(self, scene=None) -> None:
        if self.done:
            return
        self.done = True
        scene = scene or bpy.data.scenes.get(self.scene_name)
        if scene is None:
            return
        s, r = scene.fresing, scene.render
        try:
            if s.out_file_type != self.kept["file_type"]:
                s.out_file_type = self.kept["file_type"]
            if s.lighting != self.kept["lighting"]:
                s.lighting = self.kept["lighting"]
            x, y, pct = self.kept["res"]
            if (r.resolution_x, r.resolution_y, r.resolution_percentage) != (x, y, pct):
                r.resolution_x, r.resolution_y, r.resolution_percentage = x, y, pct
            if self.kept["denoise"] is not None and scene.cycles.use_denoising != self.kept["denoise"]:
                scene.cycles.use_denoising = self.kept["denoise"]
        except ReferenceError:
            pass


def draw(op, layout, context) -> None:
    """The window: one line, then the choices (the operator's own properties), then the size it gives."""
    from . import ui
    ui.wrap(layout, context, INTRO, icon="INFO")
    ui.gap(layout)
    col = ui.split_props(layout)
    col.prop(op, "quality", text="Quality")
    col.prop(op, "size", text="Size")
    col.prop(op, "shape", text="Shape")
    col.prop(op, "light", text="Light")
    col.prop(op, "denoise", text="Denoise")
    col.prop(op, "file_type", text="File")
    col.prop(op, "folder", text="Save to")
    choice = {k: getattr(op, k) for k in KEYS}
    try:
        from . import ops_render_view, render
        _a, _r, rv3d = ops_render_view.the_view(context)
        w, h = saved_size(context.scene, choice, rv3d)
        where = folder_of(context.scene, choice)
    except Exception:  # noqa: BLE001 - a line in a window must never break it
        return
    ui.gap(layout)
    layout.label(text=f"{w} × {h} px, {vr.QUALITY_NAMES.get(choice['quality'], '')}", icon="IMAGE_DATA")
    ui.hint(layout, context, f"Saved in {where}")
