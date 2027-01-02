"""What AI may see of the open project (task 0781, owner's pick 2; the rules: ``core/ai_level.py``).

``of_project()`` is the one answer for the whole project: every scene's stored choices, the most closed one counts. The
choices are set in one window (``fresing.ai_level``: the top bar's button "AI: …" and Settings > General > AI apps) and
written to every scene. Ctrl+Z never changes them: the customer's answer is no step of the work (``_after_undo``).
"""

from __future__ import annotations

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, EnumProperty, StringProperty

from ..core import ai_level as core
from ..core import helper_tools as H

LEVELS = (
    (H.NO_AI, H.AI_LEVEL_WORDS[H.NO_AI], "AI apps get nothing of this project: the app refuses every question about it", 0),
    (H.TEXT, H.AI_LEVEL_WORDS[H.TEXT],
     "AI apps get words and numbers of this project, such as part names, sizes and settings. No picture leaves the app", 1),
    (H.PICTURES, H.AI_LEVEL_WORDS[H.PICTURES],
     "AI apps get words, numbers and small pictures of this project's 3D view, cameras and films", 2),
)
CUSTOMER_TIP = ("Marks the model as a customer's. The project then stays at No AI until you set another level with the date "
                "of the customer's written answer")
DATE_TIP = ("The day the customer said in writing what AI may see, for example 30-12-2026. It is kept in the project with "
            "the level")
LEVEL_TIP = "What an AI app on this PC may get of this project. The app itself refuses anything more"

SCENE_PROPS = {                                  # scene.fresing.… : the user's choices, unset in an older project
    "ai_level": EnumProperty(name="AI may see", items=LEVELS, default=core.START, description=LEVEL_TIP),
    "ai_customer": BoolProperty(name="Customer's model", default=False, description=CUSTOMER_TIP),
    "ai_answer": StringProperty(name="Date of the answer", default="", maxlen=10, description=DATE_TIP),
}
NAMES = tuple(SCENE_PROPS)


# ------------------------------------------------------------------------------------------------ reading

def _stored(scene) -> tuple | None:
    """(level, customer, date) as the scene stores them; None when nobody chose anything there."""
    s = getattr(scene, "fresing", None)
    if s is None or not any(s.is_property_set(n) for n in NAMES):
        return None
    return s.ai_level, bool(s.ai_customer), s.ai_answer     # (a level this app does not know reads as "")


def choices() -> tuple:
    """(level, customer, date) of the open project: what holds, whichever scene says it."""
    return chosen(bpy.data.scenes) or (core.START, False, "")


def chosen(scenes) -> tuple | None:
    """``choices`` of these scenes; None when nobody chose anything in them."""
    got = [t for t in map(_stored, scenes) if t is not None]
    if not got:
        return None
    now = (core.effective(*got[0]), got[0][1], core.mark(got[0][2]) if got[0][1] else "")
    for t in got[1:]:
        now = core.together(now, t)
    return now


def of_project() -> str:
    """The open project's AI level, asked at every call of a helper."""
    return choices()[0]


def write(level: str, customer: bool, date: str) -> None:
    """Into every scene of this project."""
    from . import review_ai
    if of_project() != core.effective(level, customer, date):
        review_ai.CURRENT.clear()
    for scene in bpy.data.scenes:
        s = getattr(scene, "fresing", None)
        if s is None or scene.library is not None:
            continue
        s.ai_level, s.ai_customer, s.ai_answer = level, customer, date
    _redraw()


def spread() -> None:
    """Every scene says what the project says – also one made after it was chosen: whichever scene is taken to another
    project brings it along (before a save, and before the clipboard's file)."""
    mine = [s for s in bpy.data.scenes if s.library is None and getattr(s, "fresing", None) is not None]
    now = chosen(mine)
    if now is not None and any(_stored(s) != now for s in mine):
        write(*now)


def for_listing() -> tuple | None:
    """What the project says, just before its list of models is written (``copy._before_save``: part of what the list
    depends on). A project without a model has no list: once somebody chose something it gets one, for this."""
    from . import models_listing
    now = chosen([s for s in bpy.data.scenes if s.library is None])
    if now is not None and not any(t.name == models_listing.NAME and t.library is None for t in bpy.data.texts):
        bpy.data.texts.new(models_listing.NAME).use_fake_user = True
    return now


def of_file(path: str) -> tuple | None:
    """What the project at ``path`` says (its saved list of models holds it: one small text is read); None: nothing."""
    from . import models_listing
    try:
        got = models_listing.read(path)
    except (OSError, RuntimeError):
        return None
    got = got.get("ai") if got else None
    if got is None:
        return None
    if isinstance(got, list) and len(got) == 3 and isinstance(got[1], bool) and all(isinstance(x, str) for x in got[::2]):
        return tuple(got)
    return H.NO_AI, True, ""                                # damaged: closed


def bring_along(path: str, *more) -> str:
    """Something of the project at ``path`` came in: this one becomes as closed (``take_over``). ``more``: what else is
    known of it (a scene's ``_stored``)."""
    new = [t for t in (of_file(path), *more) if t is not None]
    if not new:
        return ""
    theirs = new[0]
    for t in new[1:]:
        theirs = core.together(theirs, t)
    return take_over(theirs)


def take_over(theirs: tuple | None) -> str:
    """A model of another project came in, and ``theirs`` is what that project stored: this one becomes as closed.
    Returns the line that says so, "" when nothing changed."""
    if theirs is None:
        return ""
    mine = choices()
    new = core.together(mine, theirs)
    if new == mine:
        return ""
    write(*new)
    more = {core.PART: ": not every customer in it has answered yet", core.SEVERAL: ": its customers answered on different "
            "days, the lowest level holds"}.get(new[2], "")
    return f"{'A customer' + chr(39) + 's model came in: this' if new[1] and not mine[1] else 'This'} project is at " \
           f"{H.AI_LEVEL_WORDS[new[0]]} now{more} (AI, in the top bar)"


def _redraw() -> None:
    from . import lock, ops_setup
    if not bpy.app.background:
        ops_setup.redraw_all()
        lock._topbar_redraw()


# ------------------------------------------------------------------------------------------------ the window

class FRESING_OT_ai_level(bpy.types.Operator):
    """Opens a window with what an AI app may see of this project: nothing, words and numbers, or pictures too. Mark a
    customer's model here; the date of the customer's written answer is kept with it"""

    bl_idname = "fresing.ai_level"
    bl_label = "AI and this project"
    bl_options = {"UNDO", "INTERNAL"}            # (the step makes Blender ask to save; Ctrl+Z leaves the level as it is)
    fr_form = "window"

    customer: BoolProperty(name="Customer's model", default=False, description=CUSTOMER_TIP, options={"SKIP_SAVE"})
    level: EnumProperty(name="AI may see", items=LEVELS, default=core.START, description=LEVEL_TIP,
                        options={"SKIP_SAVE"})
    date: StringProperty(name="Date of the answer", default="", description=DATE_TIP, options={"SKIP_SAVE"})

    @classmethod
    def description(cls, context, props):
        return f"{core.line(*choices())}. Click to change it"

    def invoke(self, context, event):
        from . import form_window
        self.level, self.customer, date = choices()
        self.date = core.in_words(date)
        return form_window.open(self, context, width=440, height=300, title="AI and this project", confirm="Set",
                                icon="COMMUNITY")

    def draw(self, context):
        from . import ui
        col = self.layout.column()
        col.prop(self, "customer")
        col.separator()
        col.label(text="AI may see")
        row = col.row(align=True)
        row.scale_y = 1.2
        row.prop(self, "level", expand=True)
        row = col.row()
        row.enabled = self.customer                          # the row stays: nothing under it moves
        row.prop(self, "date", placeholder="30-12-2026")
        said = choices()[2]
        ui.hint(col, context, core.ALL_OF_THEM + (". Not all have answered yet" if said == core.PART else "")
                if said in core.MARKS else
                "A customer's model stays at No AI until the customer has answered in writing. The app itself "
                "refuses anything above the level; Ctrl+Z does not change it")

    def execute(self, context):
        was = choices()
        level = self.level
        if self.customer and not was[1] and not self.date.strip():
            level = H.NO_AI                                  # just marked: closed until there is an answer
        try:
            new = core.choose(level, self.customer, self.date, was=was)
        except ValueError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        write(*new)
        self.report({"INFO"}, core.line(*new))
        return {"FINISHED"}


CLASSES = (FRESING_OT_ai_level,)


def draw_button(layout, context) -> None:
    """The top bar's "AI: …" (``ui_topbar``), after the drop-downs so nothing moves for it."""
    if getattr(getattr(context, "scene", None), "fresing", None) is None:
        return
    from . import workspaces
    level = of_project()
    row = layout.row()
    if workspaces.locked(context.scene):                     # the Client view changes nothing: words only
        row.label(text=core.SHORT[level], icon="COMMUNITY")
        return
    row.operator("fresing.ai_level", text=core.SHORT[level], icon="COMMUNITY")


# ------------------------------------------------------------------------------------------------ undo

_KEPT: list = []


@persistent
def _before_undo(*_args) -> None:
    _KEPT[:] = [choices() if any(_stored(s) is not None for s in bpy.data.scenes) else None]


@persistent
def _after_undo(*_args) -> None:
    """Undo and redo leave the level as it was: a Ctrl+Z too many must not open a customer's model."""
    kept = _KEPT.pop() if _KEPT else None
    if kept is not None and any(_stored(s) != kept for s in bpy.data.scenes if s.library is None):
        write(*kept)


@persistent
def _before_save(*_args) -> None:
    try:
        spread()
    except Exception as exc:  # noqa: BLE001 - a save never fails for it
        print("Fresing Render (AI level):", exc)


_HANDLERS = (("save_pre", _before_save), ("undo_pre", _before_undo), ("redo_pre", _before_undo), ("undo_post", _after_undo),
             ("redo_post", _after_undo))


def register() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
