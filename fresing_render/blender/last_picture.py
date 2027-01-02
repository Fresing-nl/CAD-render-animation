"""The picture that was rendered last: was it saved, where, and if not why (task 0822).

A finished picture is never lost without a word. What happened to it is kept here for the session, per scene – not in
the project, so Ctrl+Z after a render does not take it back:

- **saved** (the file), **unsaved** (why not) or **stopped**. The picture's window (``quiet.render_words``), the line and
  the box under Render image (``ui.FRESING_PT_output``) read ``words`` / ``note`` / ``path``;
- the **recipe** of a picture that was not saved: its file type, background, bit depth, colour management, logo, labels
  and watermark as they were. **Save picture…** (``fresing.save_picture``) writes the picture that is still in memory
  with it, through the same function as the normal save (``render.write_picture``);
- ``COUNT``: every render of a scene counts, so Save picture… is only offered while Blender still holds that picture.

``log`` writes a line per render to ``fresing_pictures.log`` in the settings folder (the last ~``LOG_LINES``): when it
ended, when and where it was saved, or what refused it.
"""

from __future__ import annotations

import os
import re
import time

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, StringProperty
from bpy_extras.io_utils import ExportHelper

LAST: dict = {}              # scene session_uid -> {"state", "path", "why", "note", "recipe", "final", "count"}
COUNT: dict = {}             # scene session_uid -> how many renders of it started in this session
TESTS: dict = {}             # scene session_uid -> the count of its last small test render (``estimate.measure``)
LOG_FILE = "fresing_pictures.log"
LOG_LINES = 300
RENDERING = "Rendering"      # how a running render's line begins: stale once nothing renders


def uid(scene) -> int:
    return int(scene.session_uid)


def count(scene) -> int:
    return COUNT.get(uid(scene), 0)


@persistent
def _on_render_init(scene, *_args):
    if scene is not None:                                # (on the render's thread: only counted)
        COUNT[uid(scene)] = COUNT.get(uid(scene), 0) + 1


@persistent
def _on_load(*_args):
    LAST.clear()
    COUNT.clear()
    TESTS.clear()


def tested(scene) -> None:
    """The picture Blender holds now is a small test picture (the time estimate's), not the user's."""
    TESTS[uid(scene)] = count(scene)


def say(scene, text: str) -> None:
    """Another line under Render image (a render that did not start); the last picture stays what it was."""
    rec = LAST.get(uid(scene))
    if rec is not None:
        rec["note"] = text


def ended(scene, state: str, note: str, path: str = "", why: str = "", recipe: dict | None = None,
          final: str = "", held: bool = True, resave: bool = False) -> None:
    """``held``: Blender holds this picture (False: the render never began, what it holds is an older one)."""
    # Save picture can write the same Render Result again after the user removes
    # Life. Remember what was in that picture until a new render replaces it.
    settings = getattr(scene, "fresing", None)
    animals = getattr(settings, "life_on", False)
    if resave or not held:
        animals = LAST.get(uid(scene), {}).get("animals", getattr(settings, "life_picture", False))
    if state == "saved" and hasattr(settings, "life_picture"):
        settings.life_picture = animals
    LAST[uid(scene)] = {"state": state, "path": path, "why": why, "note": note, "recipe": recipe, "final": final, "held": held,
                        "count": count(scene), "animals": animals}


def path(scene) -> str:
    """The file of the last picture, '' when there is none (any more). This session's own knowledge first."""
    rec = LAST.get(uid(scene))
    p = rec["path"] if rec is not None else getattr(scene.fresing, "last_render", "")
    return p if p and os.path.exists(p) else ""


def note(scene) -> str:
    """The line under Render image."""
    from . import ops_main
    if ops_main.running():
        return scene.get("fr_render_note", "")
    rec = LAST.get(uid(scene))
    if rec is not None:
        return rec["note"]
    text = scene.get("fr_render_note", "")
    return "" if text.startswith(RENDERING) else text    # a project saved, or undone, to the middle of a render


def _others(scene) -> bool:
    """Blender holds a picture of this scene that the app's own buttons did not make."""
    rec = LAST.get(uid(scene))
    return count(scene) > (rec["count"] if rec is not None else 0)


def can_save(scene) -> bool:
    """There is a picture in memory that is in no file."""
    from . import ops_main
    if scene is None or ops_main.running() or bpy.app.is_job_running("RENDER") or not count(scene):
        return False
    if _others(scene):
        return TESTS.get(uid(scene)) != count(scene)
    rec = LAST[uid(scene)]
    return rec["state"] != "saved" and rec["held"]


def short(why: str, room: int = 60) -> str:
    why = " ".join(str(why).split())
    return why if len(why) <= room else why[:room - 1].rstrip() + "…"


def words(scene) -> tuple:
    """What the picture's window says: (text, icon, the saved file or '')."""
    from . import ops_main
    if bpy.app.is_job_running("RENDER"):
        return "Rendering – the picture is saved when it is done", "RENDER_STILL", ""
    if scene is None or getattr(scene, "fresing", None) is None:
        return "The rendered picture", "IMAGE", ""
    if ops_main.running():
        return "Saving the picture…", "FILE_TICK", ""
    if _others(scene):
        if TESTS.get(uid(scene)) == count(scene):
            return "A small test picture, for the time it takes", "SORTTIME", ""
        return "Not saved: made with Blender's own render", "ERROR", ""
    rec = LAST.get(uid(scene))
    p = path(scene)
    if p:
        return "Saved: " + os.path.basename(p), "CHECKMARK", p
    if rec is None:
        return "The rendered picture", "IMAGE", ""
    if rec["state"] == "saved":
        return "Saved, but the file is not there any more", "ERROR", ""
    if rec["state"] == "stopped":
        return "Stopped – nothing saved", "CANCEL", ""
    return "Not saved: " + short(rec["why"]), "ERROR", ""


def reason(exc) -> str:
    """Why a save failed, in a few plain words ("the disk is full")."""
    from ..core import picture_file
    return picture_file.words(exc)


def log(text: str) -> None:
    """A line in the settings folder's ``fresing_pictures.log`` (and the console). Never raises."""
    print("Fresing Render: picture:", text)
    try:
        where = os.path.join(bpy.utils.user_resource("CONFIG"), LOG_FILE)
        old = []
        if os.path.exists(where):
            with open(where, encoding="utf-8", errors="replace") as f:
                old = f.read().splitlines()[-(LOG_LINES - 1):]
        with open(where, "w", encoding="utf-8") as f:
            f.write("\n".join(old + [time.strftime("%Y-%m-%d %H:%M:%S ") + " ".join(text.split())]) + "\n")
    except (OSError, TypeError, ValueError):
        pass


def _support_message(message: str) -> str:
    """Rebuild the diagnostic from known words and numbers. Even a bare name can be private."""
    from ..core import picture_file
    saved = re.match(r"saved in ([0-9]{1,8}\.[0-9]) s, ([0-9]{1,8}\.[0-9]) s after the render: ", message)
    if saved:
        return f"saved in {saved[1]} s, {saved[2]} s after the render: [file]"
    if message.startswith("saved by hand: "):
        return "saved by hand: [file]"
    if message.startswith("Save picture… to "):
        return "Save picture… to [file] failed: [details removed]"
    if message.startswith("Stopped – nothing saved"):
        return "Stopped – nothing saved ([file])"
    if message.startswith("Not saved: "):
        known = (*picture_file._ERRNO, *picture_file._WINDOWS, "the render ended before it was done",
                 "the render did not start", "the PC refused to write there")
        why = next((w for w in known if message.startswith(f"Not saved: {w} (")), "[details removed]")
        return f"Not saved: {why} ([file])"
    if message.startswith("the scene is gone: not saved"):
        return "the scene is gone: not saved ([file])"
    if message.startswith("no logo, labels or watermark on it: "):
        return "no logo, labels or watermark on it: [details removed]"
    if " was refused" in message:
        return "[file] was refused: [details removed]"
    if message.startswith(("the timer that saves", "no timer came")):
        return "the save timer was late or missing"
    if message.startswith("Blender did not tell that the render was done"):
        return "Blender did not signal the end of the render"
    return ""


def support_excerpt() -> str:
    """Only the last log entry. Never look further back for a readable one."""
    try:
        with open(os.path.join(bpy.utils.user_resource("CONFIG"), LOG_FILE), encoding="utf-8", errors="replace") as f:
            last = next(reversed(f.read().splitlines()), "")
    except (OSError, TypeError, ValueError):
        return ""
    match = re.fullmatch(r"([0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}) (.+)", last)
    if not match:
        return ""
    message = _support_message(match[2])
    return f"{match[1]}\n{message}" if message else ""


def _picture_help(self, context):
    row = self.layout.row()
    row.operator_context = "INVOKE_DEFAULT"
    row.operator("fresing.picture_support", text="Last picture for support…", icon="COPYDOWN")


class FRESING_OT_picture_support(bpy.types.Operator):
    """Shows the last picture log entry with names, paths and private details removed.
    Check it and click Copy to put just these lines on the clipboard. Nothing is sent"""

    bl_idname = "fresing.picture_support"
    bl_label = "Last picture for support"
    bl_options = {"INTERNAL"}
    fr_form = "popup"  # two lines to check before copying

    def invoke(self, context, event):
        self._excerpt = support_excerpt()
        if not self._excerpt:
            self.report({"WARNING"}, "There is no readable last picture entry to copy")
            return {"CANCELLED"}
        return context.window_manager.invoke_props_dialog(self, width=480, confirm_text="Copy")

    def draw(self, context):
        for line in self._excerpt.splitlines():
            self.layout.label(text=line)

    def execute(self, context):
        if not getattr(self, "_excerpt", ""):
            return {"CANCELLED"}
        context.window_manager.clipboard = self._excerpt
        self.report({"INFO"}, "Last picture details copied")
        return {"FINISHED"}

    @classmethod
    def register(cls):
        bpy.types.TOPBAR_MT_help.append(_picture_help)

    @classmethod
    def unregister(cls):
        bpy.types.TOPBAR_MT_help.remove(_picture_help)


# ---------------------------------------------------------------------------
# where outputs are
# ---------------------------------------------------------------------------

def folder_to_show(scene) -> tuple[str, str]:
    """What "Show in folder" opens: (the last output's file or a folder that is there, a line to say or ''). Never makes
    a folder."""
    from . import queue, render
    files = [path(scene)]
    for j in scene.fresing.queue:
        if j.output and j.status == "DONE" and queue.is_own(scene, j) and os.path.exists(j.output):
            files.append(j.output)
    files = [f for f in files if f]
    if files:
        return max(files, key=os.path.getmtime), ""
    want = render.dir_for(scene, "STILL", scene.fresing.quality)
    there = want
    while there and not os.path.isdir(there):
        up = os.path.dirname(there)
        if up == there:
            return "", f"The folder is not there: {want}"
        there = up
    if there == want:
        return there, ""
    return there, f"Nothing is saved yet – the first picture makes the folder \"{os.path.relpath(want, there)}\" here"


def folders_line(scene) -> str:
    """Where files go, both folders by name when there are two."""
    from . import render
    done, work = render.finished_dir(scene), render.default_output_dir(scene)

    def name(p):
        return os.path.basename(os.path.normpath(p)) or p
    if os.path.normpath(done) == os.path.normpath(work):
        return f"Files go to \"{name(work)}\"."
    return f"Finished pictures and videos go to \"{name(done)}\", Drafts and Time tests to \"{name(work)}\"."


# ---------------------------------------------------------------------------
# Save picture…
# ---------------------------------------------------------------------------

class FRESING_OT_save_picture(bpy.types.Operator, ExportHelper):
    """Saves the rendered picture that is still in memory: pick a folder and a name. It gets its logo, labels and
    background as the normal save gives them. A picture of that name that is there already is only replaced when you say
    so. It is there until the next render, or until the project is closed"""

    bl_idname = "fresing.save_picture"
    fr_client_view = "saves a rendered picture to a file – changes nothing in the model"
    bl_label = "Save picture"

    filename_ext = ".png"
    check_extension = None                               # the ending is the picture's own (``_named``)
    fr_form = "popup"                                    # one question: that name is there – Keep both / Replace it (0835b)
    filter_glob: StringProperty(default="*.png;*.jpg", options={"HIDDEN"})
    ask: BoolProperty(options={"HIDDEN", "SKIP_SAVE"})
    over: EnumProperty(name="That name is there already", options={"SKIP_SAVE"}, default="ASK", items=[
        ("ASK", "Ask", "Nothing is written over a picture without asking"),
        ("KEEP", "Keep both", "The older picture stays; this one gets the next free number behind its name"),
        ("REPLACE", "Replace it", "The older picture goes, once the new one is written whole")],
        description="What happens to the older picture of that name")

    @classmethod
    def poll(cls, context):
        if not can_save(context.scene):
            cls.poll_message_set("There is no rendered picture in memory that still has to be saved")
            return False
        return True

    @staticmethod
    def _recipe(scene) -> tuple[dict, str]:
        """(the recipe, the file it was meant for)."""
        from . import render
        rec = LAST.get(uid(scene))
        if rec is not None and not _others(scene):
            return rec["recipe"] or render.recipe(scene, scene.fresing), rec["final"]
        rcp = render.recipe(scene, scene.fresing)
        rcp["background"] = "KEEP"                       # Blender's own render: the picture as it is
        return rcp, ""

    def invoke(self, context, event):
        from . import render
        if self.ask:
            return context.window_manager.invoke_props_dialog(
                self, width=420, title=f"{os.path.basename(self.filepath)} is there already", confirm_text="Save")
        scene = context.scene
        rcp, final = self._recipe(scene)
        if not final:
            final = render.view_output_path(scene, scene.fresing, quality="final")
        folder = os.path.dirname(final)
        if not os.path.isdir(folder):
            up = os.path.dirname(folder)
            folder = up if os.path.isdir(up) else render.pictures_dir()
        self.filepath = render.free_name(os.path.join(folder, os.path.splitext(os.path.basename(final))[0]
                                                      + render.ending(rcp)))
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    @staticmethod
    def _named(filepath: str, rcp: dict) -> str:
        """The typed name with the picture's own ending ('' without a name)."""
        from . import render
        base, ext = os.path.splitext(filepath)
        if not os.path.basename(base):
            return ""
        return (base if ext.lower() in (".png", ".jpg", ".jpeg") else base + ext) + render.ending(rcp)

    def check(self, context):
        """The ending is added while the file window is open: it then shows (red) that the name is there already."""
        named = self._named(self.filepath, self._recipe(context.scene)[0])
        if not named or named == self.filepath:
            return False
        self.filepath = named
        return True

    def draw(self, context):
        if not self.ask:                                 # (the file window's side)
            return
        from . import render
        col = self.layout.column()
        col.label(text=f"In {os.path.basename(os.path.dirname(self.filepath)) or os.path.dirname(self.filepath)}", icon="FILE_FOLDER")
        col.prop_enum(self, "over", "KEEP", text=f"Keep both: save as {os.path.basename(render.free_name(self.filepath))}")
        col.prop_enum(self, "over", "REPLACE")

    def _question(self, context, out: str) -> set:
        """``out`` is there already: ask. The file window is just closing, so the question opens from a timer."""
        name = os.path.basename(out)
        if bpy.app.background or context.window is None:
            self.report({"WARNING"}, f"Not saved: {name} is there already. Pick another name")
            return {"CANCELLED"}
        window = context.window.as_pointer()

        def show():
            from . import ops_setup
            wins = bpy.context.window_manager.windows
            win = next((w for w in wins if w.as_pointer() == window), None) or ops_setup.main_view(bpy.context)[0]
            with bpy.context.temp_override(window=win):
                if bpy.ops.fresing.save_picture.poll():
                    bpy.ops.fresing.save_picture("INVOKE_DEFAULT", filepath=out, ask=True, over="KEEP")
        bpy.app.timers.register(show, first_interval=0.2)
        return {"CANCELLED"}

    def execute(self, context):
        from ..core import picture_file
        from . import render
        scene = context.scene
        rcp, _final = self._recipe(scene)
        out = self._named(bpy.path.abspath(self.filepath), rcp)
        if not out:
            self.report({"WARNING"}, "Type a name for the picture first")
            return {"CANCELLED"}
        if self.over == "ASK" and os.path.lexists(out):
            return self._question(context, out)
        try:
            picture_file.make_folder(os.path.dirname(out))
            path_ = render.write_picture(scene, rcp, out, replace=self.over == "REPLACE")
        except Exception as exc:  # noqa: BLE001 - any refusal: said, and the picture stays in memory
            log(f"Save picture… to {out} failed: {exc!r}")
            self.report({"ERROR"}, f"Not saved: {reason(exc)}. Pick another folder")
            return {"CANCELLED"}
        scene.fresing.last_render = path_
        text = render.saved_note(path_)
        if self.over == "REPLACE" and path_ != out:      # Windows does not replace a file another program holds
            text = (f"Saved as {os.path.basename(path_)}: {os.path.basename(out)} could not be replaced (open in another "
                    "program, or write-protected) and is as it was")
        scene["fr_render_note"] = text
        ended(scene, "saved", text, path=path_, resave=True)
        log(f"saved by hand: {path_}")
        self.report({"INFO"}, text)
        from . import ops_main
        ops_main._redraw()
        return {"FINISHED"}

    @classmethod
    def register(cls):
        for lst, fn in ((bpy.app.handlers.render_init, _on_render_init), (bpy.app.handlers.load_pre, _on_load)):
            if fn not in lst:
                lst.append(fn)

    @classmethod
    def unregister(cls):
        for lst, fn in ((bpy.app.handlers.render_init, _on_render_init), (bpy.app.handlers.load_pre, _on_load)):
            while fn in lst:
                lst.remove(fn)
        _on_load()


CLASSES = (FRESING_OT_save_picture, FRESING_OT_picture_support)
