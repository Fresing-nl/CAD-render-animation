"""Film review files, outside Client view. Only explicit button presses create files."""
import os
import tempfile

import bpy
from bpy.props import BoolProperty, EnumProperty, StringProperty
from bpy_extras.io_utils import ImportHelper, ExportHelper

from ..core import picture_file, review_intake
from . import review_notes, review_page, ui_review_film

_HIDDEN = {"HIDDEN", "SKIP_SAVE"}


class FRESING_OT_film_share(bpy.types.Operator):
    """Makes one offline page beside your MP4. Check what it contains before choosing the film"""

    bl_idname = "fresing.film_share"
    bl_label = "For a colleague or client…"
    bl_options = {"INTERNAL", "UNDO"}
    fr_form = "popup"  # Privacy summary and two choices before picking the video.

    width: EnumProperty(name="Maximum width", description="Smaller pictures make a smaller file for a phone",
                        items=[(str(n), f"{n} px", "") for n in (640, 960, 1280, 1920)],
                        default="960", options={"SKIP_SAVE"})
    names: BoolProperty(name="Include part names", description="Offer the unique part names in a list on the page",
                        options={"SKIP_SAVE"})

    def invoke(self, context, event):
        self.names = False
        return context.window_manager.invoke_props_dialog(self, width=400, confirm_text="Choose MP4…")

    def draw(self, context):
        col = self.layout.column()
        col.label(text="Send only the HTML page beside the MP4.", icon="INFO")
        col.label(text="It holds a silent copy of the film and a timing stamp.")
        col.label(text="The model, notes and project stay here.")
        col.label(text="Check names and logos visible in the pictures.")
        col.prop(self, "width")
        col.prop(self, "names")
        col.label(text="Pick the full MP4 of the selected animation.")

    def execute(self, context):
        if review_notes.locked(context.scene):
            return {"CANCELLED"}
        bpy.ops.fresing.film_page("INVOKE_DEFAULT", width=int(self.width), names=self.names)
        return {"FINISHED"}


class FRESING_OT_film_page(bpy.types.Operator, ImportHelper):
    """Choose the complete MP4. Makes a new film-review.html beside it and leaves existing files alone"""

    bl_idname = "fresing.film_page"
    bl_label = "Make review page"
    bl_options = {"INTERNAL", "UNDO"}
    filename_ext = ".mp4"
    filter_glob: StringProperty(default="*.mp4", options=_HIDDEN)
    width: bpy.props.IntProperty(default=960, options=_HIDDEN)
    names: BoolProperty(options=_HIDDEN)

    def execute(self, context):
        try:
            path = review_page.export(context.scene, bpy.path.abspath(self.filepath), self.width, self.names)
        except (ValueError, RuntimeError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Send only " + path)
        return {"FINISHED"}


class FRESING_OT_film_take(bpy.types.Operator, ImportHelper):
    """Adds checked .frnotes to the selected film. You can also drop the file on the 3D view"""

    bl_idname = "fresing.film_take"
    bl_label = "Take in notes…"
    bl_options = {"INTERNAL", "UNDO"}
    filename_ext = ".frnotes"
    filter_glob: StringProperty(default="*.frnotes", options=_HIDDEN)
    filepath: StringProperty(subtype="FILE_PATH", description="The notes file to read", options={"SKIP_SAVE"})
    directory: StringProperty(subtype="DIR_PATH", options=_HIDDEN)

    def invoke(self, context, event):
        if self.filepath:
            return self.execute(context)
        return ImportHelper.invoke(self, context, event)

    def execute(self, context):
        if review_notes.locked(context.scene):
            return {"CANCELLED"}
        try:
            path = bpy.path.abspath(self.filepath)
            if not os.path.isfile(path) or not path.lower().endswith(self.filename_ext):
                raise ValueError("Choose a .frnotes file")
            with open(path, "rb") as f:
                data = f.read(review_intake.LIMIT + 1)
            ui_review_film._stop(context)
            message = review_page.take(context.scene, data)
            review_notes.refresh(context.scene)
            ui_review_film._open(context)
        except (ValueError, RuntimeError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, message)
        return {"FINISHED"}


class FRESING_FH_film_notes(bpy.types.FileHandler):
    bl_idname = "FRESING_FH_film_notes"
    bl_label = "Film notes"
    bl_import_operator = "fresing.film_take"
    bl_file_extensions = ".frnotes"

    @classmethod
    def poll_drop(cls, context):
        return bool(context.area and context.area.type == "VIEW_3D" and not review_notes.locked(context.scene))


class FRESING_OT_film_reply(bpy.types.Operator, ExportHelper):
    """Saves that reviewer’s words, arrows, times and answers with reasons. Send the file back yourself"""

    bl_idname = "fresing.film_reply"
    bl_label = "Save answers"
    bl_options = {"INTERNAL"}
    filename_ext = ".franswers"
    filter_glob: StringProperty(default="*.franswers", options=_HIDDEN)
    key: StringProperty(options=_HIDDEN)

    def invoke(self, context, event):
        self.filepath = "film-answers.franswers"
        return ExportHelper.invoke(self, context, event)

    def execute(self, context):
        try:
            data = review_page.answers(context.scene, self.key)
            with tempfile.TemporaryDirectory() as work:
                tmp = os.path.join(work, "answers")
                with open(tmp, "wb") as out:
                    out.write(data)
                path = picture_file.put(tmp, bpy.path.ensure_ext(bpy.path.abspath(self.filepath), self.filename_ext))
        except (ValueError, RuntimeError, OSError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Answers saved in " + path)
        return {"FINISHED"}


CLASSES = (FRESING_OT_film_share, FRESING_OT_film_page, FRESING_OT_film_take, FRESING_FH_film_notes,
           FRESING_OT_film_reply)
