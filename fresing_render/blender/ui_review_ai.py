"""Film handoff in Review. Only the user's release opens the local link."""
import bpy
import bpy.utils.previews
from bpy.props import BoolProperty, StringProperty

from ..core import helper_tools as H, review_ai as A, review_store
from ..core.words import plural
from . import ai_level, animation, helper_link, review_ai as film, review_proposals as P, ui

VIEW = {}


def clear():
    if "icons" in VIEW:
        bpy.utils.previews.remove(VIEW["icons"])
    VIEW.clear()


@bpy.app.handlers.persistent
def forget(*_):
    clear()
    if bpy.context.window_manager:
        bpy.context.window_manager.fr_film_pictures = False
    film.CURRENT.clear()


def register_controls():
    bpy.types.WindowManager.fr_film_pictures = BoolProperty(
        name="Include pictures this time", options={"SKIP_SAVE"},
        description="Prepare small Solid camera views for this question. Check the totals before sharing them")
    bpy.app.handlers.load_pre.append(forget)


def unregister_controls():
    forget()
    if forget in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(forget)
    del bpy.types.WindowManager.fr_film_pictures


def controls(layout, context):
    scene, wm = context.scene, context.window_manager
    if not film.available(scene):
        return
    body = ui.fold(layout, "fr_film_ai", "Ask my AI to look", closed=True)
    if body is None:
        return
    q = film.CURRENT
    a = animation.active(scene)
    pictures = ai_level.of_project() == H.PICTURES
    if not a or q.get("identity") != film.identity(scene, a) or q["pictures"] and not pictures:
        if pictures:
            body.prop(wm, "fr_film_pictures")
        else:
            body.label(text="Text only")
        body.operator("fresing.film_ai", text="Prepare question", icon="VIEWZOOM")
        ui.wrap(body, context, "Prepare stays on this PC. Choose what to share afterwards.")
        return
    data = q["data"]
    ui.wrap(body, context, f'{a.name} · scenes, steps, joints, camera and part names, captions and '
            + plural(len(data["notes"]), "open note"))
    count = len(q["pictures"])
    size = len(q["raw"]) + sum(map(len, q["pictures"].values()))
    ui.wrap(body, context, f'{len(q["raw"]):,} bytes of text · {plural(count, "picture")} · {size:,} bytes in all')
    tokens = round(len(q["raw"])/4 + count*350)
    ui.wrap(body, context, f"About {tokens:,} input tokens. At $3 per million that would cost "
            f"${tokens*3/1_000_000:.3f}. Your app sets the price. Replies cost extra.")
    body.operator("fresing.film_ai_folder", icon="FILE_FOLDER")
    if q["folder"]:
        ui.wrap(body, context, "Give this folder to your AI app · " + q["folder"])
    if helper_link.is_open():
        if q["linked"]:
            ui.wrap(body, context, "Your linked app can read this question. Paste the request there.")
        else:
            body.operator("fresing.film_ai", text="Allow linked app and copy request").action = "LINK"
    body.operator("fresing.film_ai_file", icon="IMPORT")
    body.operator("fresing.film_ai", text="End request").action = "END"


class FRESING_OT_film_ai(bpy.types.Operator):
    """Prepare a question locally. Check what it includes before copying a folder or allowing the link"""
    bl_idname = "fresing.film_ai"
    bl_label = "Ask my AI to look"
    bl_options = {"INTERNAL", "UNDO"}
    action: StringProperty(default="PREPARE", options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        return {"LINK": "Allow your linked AI app to read this question. Paste the copied words there to begin",
                "END": "Stop sharing this question. Copies already made stay where you put them"}.get(props.action, cls.__doc__)

    def execute(self, context):
        scene, wm = context.scene, context.window_manager
        try:
            if self.action == "END":
                film.CURRENT.clear()
            elif self.action == "LINK":
                q = film.current(scene)
                if not helper_link.is_open():
                    raise H.Refused("Turn on the link in Settings > General > AI apps")
                wm.clipboard = ("Use review_film to read my prepared film. Look at its listed frames with "
                                "review_frame. Return your JSON with review_reply. Use only these tools.")
                q["linked"] = True
            else:
                pictures = wm.fr_film_pictures and ai_level.of_project() == H.PICTURES
                wm.fr_film_pictures = False
                if context.screen and context.screen.is_animation_playing:
                    raise H.Refused("Pause the film first")
                film.prepare(scene, pictures)
        except (H.Refused, review_store.Refused, OSError, RuntimeError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


class FRESING_OT_film_ai_folder(bpy.types.Operator):
    """Make a new folder containing this question. Inspect it and give it to your AI app by hand"""
    bl_idname = "fresing.film_ai_folder"
    bl_label = "Copy folder for my AI…"
    bl_options = {"INTERNAL"}
    directory: StringProperty(subtype="DIR_PATH", options={"SKIP_SAVE"}, description="Where to put the new folder")

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        try:
            root = film.folder(context.scene, bpy.path.abspath(self.directory))
        except (H.Refused, OSError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, "Give this folder to your AI app · " + root.name)
        return {"FINISHED"}


class FRESING_OT_film_ai_file(bpy.types.Operator):
    """Read up to twenty remarks for this film. Review the notes in Film and try the fixes in Changes"""
    bl_idname = "fresing.film_ai_file"
    bl_label = "Read AI answer…"
    bl_options = {"INTERNAL", "UNDO"}
    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"}, description="Choose the JSON film answer")
    filter_glob: StringProperty(default="*.json", options={"HIDDEN"})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        try:
            with open(bpy.path.abspath(self.filepath), "rb") as f:
                result = film.receive(context.scene, f.read(A.LIMIT+1))
        except (H.Refused, review_store.Refused, OSError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        self.report({"INFO"}, " · ".join((plural(result["added"], "new note"),
                    plural(result["proposals"], "proposal") + " in Changes", f'{result["skipped"]} skipped')))
        return {"FINISHED"}


class FRESING_OT_film_ai_try(bpy.types.Operator):
    """Compare the proposed timing or camera view with the original. Accept separately to keep the fix"""
    bl_idname = "fresing.film_ai_try"
    bl_label = "Try film fix"
    bl_options = {"INTERNAL"}
    card: StringProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        from . import ui_review_film
        clear()
        try:
            images = film.trial(context.scene, P.S["cards"][self.card], lambda: ui_review_film._picture(context))
            if images:
                icons = bpy.utils.previews.new()
                VIEW.update(icons=icons, card=self.card)
                for label, px in zip(("Current", "Proposed"), images):
                    p = icons.new(label)
                    p.image_size = (px.shape[1], px.shape[0])
                    p.image_pixels = px.view("int32").ravel().tolist()
        except (KeyError, H.Refused, review_store.Refused, P.No, RuntimeError, ValueError) as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        return {"FINISHED"}


def compare(layout, context, card):
    if not film.available(context.scene):
        return
    layout.operator("fresing.film_ai_try", icon="VIEWZOOM").card = card["id"]
    if card.get("tried"):
        ui.wrap(layout, context, card["trial_line"])
        if VIEW.get("card") == card["id"]:
            row = layout.row(align=True)
            for label, icon in VIEW["icons"].items():
                col = row.column()
                col.template_icon(icon_value=icon.icon_id, scale=4.5)
                col.label(text=label)


CLASSES = (FRESING_OT_film_ai, FRESING_OT_film_ai_folder, FRESING_OT_film_ai_file, FRESING_OT_film_ai_try)
